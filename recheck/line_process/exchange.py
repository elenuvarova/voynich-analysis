"""Compete two allocations of exactly the same forms. See plan.md. No outcome-dependent sampling."""

import itertools
import math
import random
import sys
import time
from collections import Counter, defaultdict
from functools import cache
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import corpus
import pagecov as pc
import voy
from analysis_utils import (
    choice_rate,
    fit,
    meta,
    print_stats,
    relative,
    save,
    summarize,
)

BINS = [(i, i) for i in range(1, 11)] + [(11, 14), (15, 20), (21, 32), (33, 48)]
SIM = [
    "exact",
    "near",
    "same_length",
    "prefix2",
    "suffix2",
    "stem",
    "same_start",
    "same_end",
]
LAYOUT = ["start_para", "line_n", "relpos", "inside", "page_y"]


def adjacency(words):
    """Induce, inside one page, the graph of exact one-edit neighbours of length >=3."""
    valid = {s: j for j, s in enumerate(words) if len(s) >= 3}
    g = np.zeros((len(words), len(words)), np.float64)
    by = defaultdict(list)
    for x, i in valid.items():
        for j in range(len(x)):
            k = x[:j] + x[j + 1 :]
            if k in valid:
                g[i, valid[k]] = g[valid[k], i] = 1
            for y in by[j, k]:
                g[i, y] = g[y, i] = 1
            by[j, k].append(i)
    return g


def sim(words):
    def eq(keys):
        arr = np.array(keys)
        return (arr[:, None] == arr[None, :]).astype(np.float64)

    # Interior skeleton ignores the outer two signs. Very short forms have no skeleton.
    return np.stack(
        [
            np.eye(len(words)),
            adjacency(words),
            eq(list(map(len, words))),
            eq([w[:2] for w in words]),
            eq([w[-2:] for w in words]),
            eq([w[1:-1] for w in words])
            * np.array([len(w) >= 4 for w in words])[:, None],
            eq([w[0] for w in words]),
            eq([w[-1] for w in words]),
        ],
        axis=2,
    )


def matrix(p, mode="main", bins=BINS):
    """Return all pairs of distinct interior positions, complete without edge or page leakage."""
    words = []
    ids = []
    clean = []
    layout = []
    for j, (line, seps) in enumerate(zip(p["lines"], p["seps"], strict=True)):
        for t, w in enumerate(line):
            n = len(line)
            words.append(w)
            ids.append(j)
            inside = 0 < t < n - 1
            clean.append(inside and seps[t] == seps[t + 1] == ".")
            layout.append(
                (
                    p["starts"][j],
                    n,
                    t / max(1, n - 1),
                    min(t, n - t - 1),
                    j / max(1, len(p["lines"]) - 1),
                )
            )
    ids = np.array(ids)
    layout = np.array(layout)
    valid = np.array(clean) if mode == "clear" else layout[:, 3] > 0
    pos = np.flatnonzero(valid)
    types, u = np.unique(words, return_inverse=True)
    u = u.ravel()
    left, right = np.triu_indices(len(pos), k=1)
    i, j = pos[left], pos[right]
    diff = u[i] != u[j]

    def ends(w):
        s = pc.glyphs(w) if mode == "glyph" else w
        return s[0], s[-1]

    sig = [ends(w) for w in types]
    edge = np.array([k[0] + "#" + k[1] for k in sig])
    inside = ids[i] == ids[j]
    matching = edge[u[i]] == edge[u[j]]
    keep = diff & (inside | matching)
    i, j, inside = i[keep], j[keep], inside[keep]
    a, b = u[i], u[j]
    if not len(i):
        return None
    d = np.array(list(map(len, types)))
    style = (layout[i] - layout[j]) * (d[a] - d[b])[:, None]
    sim0 = sim(types)
    # Sum similarities of candidate forms with all eligible neighbours, via prefix sums.
    prefix = np.zeros((len(types), len(u) + 1, len(SIM)), dtype=np.float64)
    prefix[:, 1:, :] = np.cumsum(sim0[:, u, :] * valid[None, :, None], axis=1)
    diag = sim0[a, a] + sim0[b, b] - 2 * sim0[a, b]

    def contrast(index):
        return (
            prefix[a, index[i]]
            - prefix[b, index[i]]
            - prefix[a, index[j]]
            + prefix[b, index[j]]
        )

    start = np.repeat(np.cumsum(np.r_[0, np.bincount(ids)[:-1]]), np.bincount(ids))
    stop = np.repeat(np.cumsum(np.bincount(ids)), np.bincount(ids))
    # Remove the two proposed slots. Both are in the same bag in the order task.
    bag = contrast(stop) - contrast(start) - diag * (~inside)[:, None]
    assert np.allclose(bag[inside], 0)
    distance = []
    positions = np.arange(len(words))

    def cm(offset):
        return contrast(np.clip(positions + offset, 0, len(words)))

    for low, high in bins:
        x = cm(1 + high) - cm(low) + cm(1 - low) - cm(-high)
        x += diag * ((j - i >= low) & (j - i <= high))[:, None]
        distance.append(x)
    return {
        "words": words,
        "i": i,
        "j": j,
        "inside": inside,
        "layout": style,
        "bag": bag,
        "distance": np.concatenate(distance, axis=1),
        "valid": valid,
    }


def junction(train, clear=False):
    """A 20-observation smoothed boundary table trained on unequal neighbours."""
    first, last, pairs = Counter(), Counter(), Counter()
    for p in train:
        for line, seps in zip(p["lines"], p["seps"]):
            for t, (w, v) in enumerate(itertools.pairwise(line)):
                if w == v or (clear and seps[t + 1] != "."):
                    continue
                a, b = w[-1], v[0]
                first[b] += 1
                last[a] += 1
                pairs[a, b] += 1
    den = sum(first.values()) + len(first) + 1

    @cache
    def score(a, b):
        bg = (first[b] + 1) / den
        return math.log((pairs[a, b] / bg + 20) / (last[a] + 20))

    return score


def delta(words, i, j, score):
    """Natural log odds actual vs swapped. Handle adjacent slots exactly once."""
    x, y = words[i], words[j]
    a, d = words[i - 1][-1], words[j + 1][0]
    change = score(a, x[0]) - score(a, y[0]) + score(y[-1], d) - score(x[-1], d)
    if i + 1 == j:
        return change + score(x[-1], y[0]) - score(y[-1], x[0])
    b, c = words[i + 1][0], words[j - 1][-1]
    return change + score(x[-1], b) - score(y[-1], b) + score(c, y[0]) - score(c, x[0])


def alter(pp, kind):
    """Surrogates shift no edge markers and preserve page composition exactly."""
    rng = random.Random(310789)
    new = []
    for p in pp:
        lines = [l.copy() for l in p["lines"]]
        bins = defaultdict(list)
        for t, line in enumerate(lines):
            for i, w in enumerate(line[1:-1], 1):
                key = t if kind == "order_null" else (w[0], w[-1])
                bins[key].append((t, i))
        priority = [rng.random() for _ in lines]
        for slots in bins.values():
            values = [lines[t][i] for t, i in slots]
            rng.shuffle(values)
            if kind == "plant":
                slots = sorted(slots, key=lambda item: priority[item[0]])
                values.sort(key=len)
            for (t, i), v in zip(slots, values, strict=True):
                if kind != "order_null":
                    assert (lines[t][i][0], lines[t][i][-1]) == (v[0], v[-1])
                lines[t][i] = v
        new.append({**p, "lines": lines})
    return new


def prepare(pp, mode):
    data = {"bag": [], "order": []}
    tables = {
        (f, g): junction(
            [p for p in pp if p["fold"] != f and p["lang"] == g], mode == "clear"
        )
        for g in "AB"
        for f in range(3)
    }
    for p in pp:
        m = matrix(p, mode)
        if m is None:
            continue
        for kind, parts in data.items():
            order = kind == "order"
            if (mode == "order_null" and not order) or (
                order and mode in ("glyph", "plant", "bag_null")
            ):
                continue
            mask = m["inside"] == order
            if not np.any(mask):
                continue
            chunk = {k: m[k][mask] for k in ("layout", "bag", "distance")}
            if order:
                for key, g in [
                    ("edge", p["lang"]),
                    ("cross", "A" if p["lang"] == "B" else "B"),
                ]:
                    score = tables[p["fold"], g]
                    chunk[key] = np.array(
                        [
                            delta(m["words"], int(i), int(j), score)
                            for i, j in zip(m["i"][mask], m["j"][mask])
                        ]
                    )
            parts.append((meta(p), chunk))
    return data


def estimate(chunks, kind):
    m = {k: np.concatenate([chunk[k] for p, chunk in chunks]) for k in chunks[0][1]}
    sizes = [len(chunk["layout"]) for _, chunk in chunks]
    folds = np.repeat([p["fold"] for p, _ in chunks], sizes)
    langs = np.repeat([p["lang"] for p, _ in chunks], sizes)
    scores = {}
    weights = []
    order = kind == "order"
    if order:
        scores["edge"] = m["edge"]
        scores["cross"] = m["cross"]
    for label, components in (
        {"layout": ["layout"], "distance": ["layout", "distance"]}
        | (
            {"bag": ["layout", "bag"], "joint": ["layout", "distance", "bag"]}
            if not order
            else {}
        )
    ).items():
        val = np.empty(len(folds))
        for g in "AB":
            for f in range(3):
                train = (folds != f) & (langs == g)
                test = (folds == f) & (langs == g)
                # No edge score from a test sheet goes into a fitted coefficient.
                x = np.hstack([m[k][train] for k in components])
                z = np.hstack([m[k][test] for k in components])
                val[test], b = fit(x, z)
                weights.append(
                    {"model": label, "lang": g, "fold": f, "coefficients": b}
                )
        scores[label] = val
    if order:
        # Fixed table, no additional fitting, so any improvement is measured on unseen sheets.
        scores["add_edge"] = scores["distance"] + scores["edge"]
    metrics = {f"{name}_bits": relative(x) for name, x in scores.items()}
    for name, x in scores.items():
        metrics[name + "_acc"] = choice_rate(x)
    if order:
        metrics["edge_gain"] = metrics["add_edge_bits"] - metrics["distance_bits"]
        metrics["transfer_cost"] = metrics["edge_bits"] - metrics["cross_bits"]
    else:
        metrics["bag_gain"] = metrics["bag_bits"] - metrics["layout_bits"]
        metrics["distance_gain"] = metrics["distance_bits"] - metrics["layout_bits"]
        metrics["specific"] = metrics["joint_bits"] - metrics["distance_bits"]
    pages = []
    left = 0
    for (p, _), n in zip(chunks, sizes):
        pages.append(
            {
                **p,
                "n": n,
                "sums": {
                    k: float(v[left : left + n].sum()) for k, v in metrics.items()
                },
            }
        )
        left += n
    return {"pages": pages, "summary": summarize(pages), "fit": weights}


def checks():
    # A naive, direct enumeration checks the context sums, exclusions and adjacent-swap correction.
    l = [
        ["ka", "abca", "abca", "aced", "asra", "t"],
        ["j", "alda", "ar", "s", "o"],
        ["y", "acca", "a", "xa", "xy", "xi"],
    ]
    p = {
        "lines": l,
        "seps": [["."] * len(line) for line in l],
        "starts": [True, False, False],
    }
    m = matrix(p)
    words = m["words"]
    ids = np.repeat(range(len(l)), list(map(len, l)))
    unique, u = np.unique(words, return_inverse=True)
    s = sim(unique)[u[:, None], u[None, :]]
    assert all(
        (s[i, j, 1] == 1) == voy.near(x, y)
        for i, x in enumerate(words)
        for j, y in enumerate(words)
    )
    score = junction([p])

    def weight(text):
        return sum(
            score(x[-1], y[0])
            for n, (x, y) in enumerate(itertools.pairwise(text))
            if ids[n] == ids[n + 1]
        )

    for n, (i, j) in enumerate(zip(m["i"], m["j"])):
        perm = words.copy()
        perm[i], perm[j] = perm[j], perm[i]
        val = delta(words, i, j, score)
        assert abs(weight(words) - weight(perm) - val) < 1e-10
        if ids[i] != ids[j]:
            assert abs(val) < 1e-10

        def exact(allow, i=i, j=j):
            v = np.zeros(len(SIM))
            for t in range(len(words)):
                if not m["valid"][t] or t in (i, j):
                    continue
                v += (s[i, t] - s[j, t]) * (int(allow(i, t)) - int(allow(j, t)))
            return v

        assert np.allclose(exact(lambda a, b: ids[a] == ids[b]), m["bag"][n])
        for k, (lo, hi) in enumerate(BINS):
            assert np.allclose(
                exact(lambda a, b, lo=lo, hi=hi: lo <= abs(a - b) <= hi),
                m["distance"][n].reshape(-1, len(SIM))[k],
            )


def run(name, mode):
    pp = corpus.load(name)
    if mode in ("order_null", "plant", "bag_null"):
        pp = alter(pp, mode)
    t0 = time.monotonic()
    data = prepare(pp, mode)
    out = {}
    for kind, chunks in data.items():
        if not chunks:
            continue
        out[kind] = r = estimate(chunks, kind)
        keys = (
            ["layout_bits", "bag_gain", "distance_gain", "specific", "joint_acc"]
            if kind == "bag"
            else ["edge_bits", "edge_acc", "edge_gain", "transfer_cost"]
        )
        print_stats(name + " " + mode + " " + kind, r["summary"], keys)
    save("exchange_" + name + "_" + mode, out)
    print(round(time.monotonic() - t0, 2), "seconds", flush=True)


if __name__ == "__main__":
    checks()
    if len(sys.argv) > 1:
        for mode in sys.argv[1:]:
            run("ZL", mode)
    else:
        for mode in ("bag_null", "plant", "order_null"):
            run("ZL", mode)
        for name in corpus.FILES:
            run(name, "main")
            run(name, "clear")
        run("ZL", "glyph")

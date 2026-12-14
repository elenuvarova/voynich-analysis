"""Exploratory controls for overlap, overfitting, distance and the line break."""

import itertools
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import corpus
import exchange as X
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


def aggregate(rows):
    return {"pages": rows, "summary": summarize(rows)}


def append(rows, p, metrics, even=False):
    n = len(next(iter(metrics.values())))
    if n:
        rows.append(
            {
                **meta(p),
                "n": 1 if even else n,
                "sums": {
                    k: float(v.mean() if even else v.sum()) for k, v in metrics.items()
                },
            }
        )


def compare(pp, name):
    parts = []
    glyph_order = []

    def glyph(w):
        a = pc.glyphs(w)
        return a[0], a[-1]

    tables = {
        (f, g): X.junction(
            [
                {**p, "lines": [[glyph(w) for w in line] for line in p["lines"]]}
                for p in pp
                if p["fold"] != f and p["lang"] == g
            ]
        )
        for f in range(3)
        for g in "AB"
    }
    for p in pp:
        m = X.matrix(p)
        if m is None:
            continue
        order = m["inside"]
        if np.any(order):
            words = list(map(glyph, m["words"]))
            score = tables[p["fold"], p["lang"]]
            d = np.array(
                [
                    X.delta(words, int(i), int(j), score)
                    for i, j in zip(m["i"][order], m["j"][order])
                ]
            )
            append(glyph_order, p, {"bits": relative(d), "acc": choice_rate(d)})
        keep = ~order
        if not np.any(keep):
            continue
        ids = np.repeat(range(len(p["lines"])), list(map(len, p["lines"])))
        adjacent = (ids[m["j"]] - ids[m["i"]] == 1)[keep]
        parts.append(
            (p, adjacent, m["layout"][keep], m["bag"][keep], m["distance"][keep])
        )
    n = [len(t[1]) for t in parts]
    folds = np.repeat([t[0]["fold"] for t in parts], n)
    langs = np.repeat([t[0]["lang"] for t in parts], n)
    layout, bag, distance = [np.vstack([t[k] for t in parts]) for k in (2, 3, 4)]
    compact = distance.reshape(len(distance), len(X.BINS), len(X.SIM))
    compact = np.hstack(
        [
            compact[:, a:b, :].sum(axis=1)
            for a, b in [(0, 1), (1, 2), (2, 3), (3, 5), (5, 8), (8, 11), (11, 14)]
        ]
    )
    variants = [
        ("original", distance, 0.002),
        ("ridge02", distance, 0.02),
        ("ridge2", distance, 0.2),
        ("compact", compact, 0.02),
        ("compact2", compact, 0.2),
    ]
    out = {"glyph": aggregate(glyph_order)}
    for label, dist, penalty in variants:
        z = np.empty(len(folds))
        z0 = np.empty(len(folds))
        for g in "AB":
            for f in range(3):
                train = (folds != f) & (langs == g)
                test = (folds == f) & (langs == g)
                xt = np.hstack([layout[train], dist[train]])
                xv = np.hstack([layout[test], dist[test]])
                z0[test], _ = fit(xt, xv, ridge=penalty)
                z[test], _ = fit(
                    np.hstack([xt, bag[train]]),
                    np.hstack([xv, bag[test]]),
                    ridge=penalty,
                )
        metrics = {
            "before": relative(z0),
            "after": relative(z),
            "specific": relative(z) - relative(z0),
            "acc_before": choice_rate(z0),
            "acc_after": choice_rate(z),
        }
        rows = []
        adjacent_rows = []
        even = []
        a = 0
        for p, is_adj, *_ in parts:
            b = a + len(is_adj)
            page = {k: v[a:b] for k, v in metrics.items()}
            append(rows, p, page)
            append(even, p, page, True)
            append(adjacent_rows, p, {k: v[is_adj] for k, v in page.items()})
            a = b
        out[label] = aggregate(rows)
        out[label + "_adjacent"] = aggregate(adjacent_rows)
        out[label + "_even"] = aggregate(even)
    old = json.loads((corpus.OUT / f"exchange_{name}_main.json").read_text())
    for g in ("AB", "A", "B"):
        a = old["bag"]["summary"][g]["stats"]["specific"]["mean"]
        b = out["original"]["summary"][g]["stats"]["specific"]["mean"]
        assert abs(a - b) < 1e-8
    return out


def triplets(pp):
    allrows = []
    same = []
    for p in pp:
        words = [
            (w, n, 0 < j < len(l) - 1)
            for n, l in enumerate(p["lines"])
            for j, w in enumerate(l)
        ]
        q = []
        matched = []
        for i, (w, n, v) in enumerate(words):
            if not v:
                continue
            for d in range(3, 10):
                if i < d or i + d >= len(words):
                    continue
                a, t, ok = words[i - d]
                b, u, ok2 = words[i + d]
                if not (ok and ok2 and int(t == n) + int(u == n) == 1):
                    continue
                x, y = (a, b) if t == n else (b, a)
                row = (
                    int(w == x),
                    int(w == y),
                    int(voy.near(w, x)),
                    int(voy.near(w, y)),
                )
                q.append(row)
                if x != y and x[0] == y[0] and x[-1] == y[-1]:
                    matched.append(row)
        for pairs, rows in ((q, allrows), (matched, same)):
            if not pairs:
                continue
            u, v, x, y = np.array(pairs).T * 1000
            append(
                rows,
                p,
                {
                    "same_exact": u,
                    "other_exact": v,
                    "exact_diff": u - v,
                    "same_near": x,
                    "other_near": y,
                    "near_diff": x - y,
                },
            )
    return {"equidistant": aggregate(allrows), "equidistant_matched": aggregate(same)}


def break_test(pp, strict):
    """Two preceding ends X1, X2 and two beginnings Y1, Y2. Which pairing occurred?
    Uniformly enumerate pairs of edges from different lines within the same page.
    """
    tables = {
        (f, g): X.junction([p for p in pp if p["fold"] != f and p["lang"] == g], strict)
        for g in "AB"
        for f in range(3)
    }
    internal = []
    across = []
    paired = []
    for p in pp:
        score = tables[p["fold"], p["lang"]]
        inner = []
        cross = []
        for j, (line, seps) in enumerate(zip(p["lines"], p["seps"])):
            for t, (a, b) in enumerate(itertools.pairwise(line)):
                if strict and seps[t + 1] != ".":
                    continue
                inner.append((j, a[-1], b[0]))
            if j and not p["starts"][j]:
                prev = p["lines"][j - 1]
                cross.append((j, prev[-1][-1], line[0][0]))
        if len(cross) < 2:
            continue

        def contrasts(vals, score=score):
            # Compress the table with boundary identities. The counts still include ties.
            end = {x: i for i, x in enumerate(sorted({x for _, x, y in vals}))}
            start = {y: i for i, y in enumerate(sorted({y for _, x, y in vals}))}
            a = np.array([[score(x, y) for y in start] for x in end])
            ids, x, y = np.array([(j, end[x], start[y]) for j, x, y in vals]).T
            i, j = np.triu_indices(len(vals), k=1)
            ok = ids[i] != ids[j]
            i = i[ok]
            j = j[ok]
            return a[x[i], y[i]] + a[x[j], y[j]] - a[x[i], y[j]] - a[x[j], y[i]]

        if not inner:
            continue
        di, dc = contrasts(inner), contrasts(cross)
        if not len(di) or not len(dc):
            continue
        for d, target in ((di, internal), (dc, across)):
            append(
                target,
                p,
                {
                    "bits": relative(d),
                    "acc": choice_rate(d),
                    "ties": np.abs(d) < 1e-10,
                    "logodds": d / np.log(2),
                },
            )
        # Same pages and equal page weight for the direct comparison.
        i, c = choice_rate(di).mean(), choice_rate(dc).mean()
        a, b = relative(di).mean(), relative(dc).mean()
        paired.append(
            {
                **meta(p),
                "n": 1,
                "sums": {
                    "inner_acc": float(i),
                    "cross_acc": float(c),
                    "gap": float(i - c),
                    "inner_bits": float(a),
                    "cross_bits": float(b),
                    "bits_gap": float(a - b),
                },
            }
        )
    return {
        "inner": aggregate(internal),
        "across": aggregate(across),
        "contrast": aggregate(paired),
    }


def run(name):
    pp = corpus.load(name)
    result = {**triplets(pp), **break_test(pp, False), **compare(pp, name)}
    for k, r in result.items():
        if k.startswith("equidistant"):
            keys = ["exact_diff", "near_diff"]
        elif k in ("inner", "across", "glyph"):
            keys = ["bits", "acc"]
        elif k == "contrast":
            keys = ["inner_acc", "cross_acc", "gap"]
        else:
            keys = ["specific"]
        print_stats(name + " " + k, {"AB": r["summary"]["AB"]}, keys)
    save("robust_" + name, result)


if __name__ == "__main__":
    for name in corpus.FILES:
        run(name)

"""Cross-fitted interior glyph prediction with a query-specific edge embargo."""

import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ID, KEY, OUT, R2, R3, A, F, P, fit, save_weights, words

DIST = {1: (2, 3, 4), 2: (2, 3)}
ALL = P.BASE[: len(P.SIMPLE) + 8]
assert set(ALL) == set(P.SIMPLE + R2 + R3)
ZERO = np.zeros(A.G, dtype=np.int32)
GRADES = ["base", "pair", "joint"]


def specs(d):
    base = P.SIMPLE + (R2 if d >= 3 else []) + (R3 if d >= 4 else [])
    ext = [
        f"{s}{d}_{t}"
        for s in "LR"
        for t in (["skip", "near", "both"] + (["run"] if d >= 3 else []))
    ]
    names = base + ext
    return names, {
        "base": base,
        "pair": base + [t for t in ext if t.endswith("_skip")],
        "joint": names,
    }


def side(w, j, d, s):
    t = j + s * d
    if not 0 <= t < len(w):
        return [None] * (3 + (d >= 3))
    c = w[t]
    v = [c, (c, w[j + s]), (c, w[j - 1], w[j + 1])]
    if d >= 3:
        v.append(tuple(w[j + s * z] for z in range(1, d + 1)))
    return v


def features(w, j, g, d, k):
    n = len(w)
    base = P.contexts(w, j, g)
    ctx = [base[i] for i in POSITIONS[d]]
    for s in [-1, 1]:
        vals = side(w, j, d, s)
        ctx.extend(vals if k <= j + s * d < n - k else [None] * len(vals))
    return ctx


POSITIONS = {d: [P.BASE.index(t) for t in specs(d)[1]["base"]] for d in DIST[1]}


class Tables:
    def width(self, d):
        return len(specs(d)[0])

    def __init__(self, train, k):
        self.k = k
        self.ref = F.lexicon(train)
        self.counts = Counter(
            (F.gl(w), p["lang"]) for p in train for line in p["lines"] for w in line
        )
        self.names = ALL + [x for d in DIST[k] for x in specs(d)[0] if x not in ALL]
        self.ids = {d: [self.names.index(t) for t in specs(d)[0]] for d in DIST[k]}
        self.tab = [{} for _ in self.names]
        self.total = sum(self.counts.values())
        self.exclude = Counter()
        for (w, g), num in self.counts.items():
            a, b = w[:k], w[-k:]
            tags = ((a, None), (None, b), (a, b))
            self.exclude.update({t: num for t in tags})
            for j in range(1, len(w) - 1):
                y = A.INDEX[w[j]]
                ctx = list(P.contexts(w, j, g)[: len(ALL)])
                for d in DIST[k]:
                    for s in (-1, 1):
                        ctx.extend(side(w, j, d, s))
                for table, v in zip(self.tab, ctx, strict=True):
                    if v is None:
                        continue
                    if v not in table:
                        table[v] = (ZERO.copy(), {})
                    main, by = table[v]
                    main[y] += num
                    for t in tags:
                        if t not in by:
                            by[t] = ZERO.copy()
                        by[t][y] += num

    def lookup(self, w, j, g, d):
        k = self.k
        a, b = w[:k], w[-k:]
        ctx = features(w, j, g, d, k)
        out = np.zeros((len(ctx), A.G), dtype=np.int32)
        for h, (i, v) in enumerate(zip(self.ids[d], ctx, strict=True)):
            if v is None or v not in self.tab[i]:
                continue
            main, by = self.tab[i][v]
            out[h] = (
                main
                - by.get((a, None), ZERO)
                - by.get((None, b), ZERO)
                + by.get((a, b), ZERO)
            )
        assert out.min() >= 0
        kept = (
            self.total
            - self.exclude[a, None]
            - self.exclude[None, b]
            + self.exclude[a, b]
        )
        return out, kept

    def check(self, w, j, g, d):
        # Independent literal filter, without using the subtraction tables.
        k = self.k
        query = features(w, j, g, d, k)
        masked = w[:j] + ("?",) + w[j + 1 :]
        actual, n = self.lookup(masked, j, g, d)
        assert np.array_equal(actual, self.lookup(w, j, g, d)[0])
        direct = np.zeros_like(actual)
        kept = 0
        for (v, lang), num in self.counts.items():
            if v[:k] == w[:k] or v[-k:] == w[-k:]:
                continue
            kept += num
            for i in range(1, len(v) - 1):
                ctx = features(v, i, lang, d, 0)
                for h, (u, t) in enumerate(zip(ctx, query, strict=True)):
                    if t is not None and u == t:
                        direct[h, A.INDEX[v[i]]] += num
        assert np.array_equal(direct, actual) and kept == n

    def samples(self, test, d, verify=False):
        k = self.k
        info = []
        x = []
        y = []
        ok = []
        weight = []
        cache = {}
        for p in test:
            g = p["lang"]
            for row, line in enumerate(p["lines"], 1):
                for pos, word in enumerate(line[1:-1], 2):
                    w = F.gl(word)
                    n = len(w)
                    if word in self.ref or not 5 <= n <= 10:
                        continue
                    at = [j for j in range(k, n - k) if j - d >= k or j + d < n - k]
                    for j in at:
                        key = (w, g, j)
                        if key not in cache:
                            if verify and len(cache) in (0, 23):
                                self.check(w, j, g, d)
                            cnt, kept = self.lookup(w, j, g, d)
                            u = len(x)
                            x.append(cnt.T)
                            y.append(A.INDEX[w[j]])
                            candidates = [w[:j] + (c,) + w[j + 1 :] for c in A.LETTERS]
                            ok.append([F.gl("".join(v)) == v for v in candidates])
                            assert ok[-1][y[-1]] and sum(ok[-1]) >= 2
                            weight.append(0.0)
                            cache[key] = u, kept
                        u, kept = cache[key]
                        weight[u] += 1 / len(at)
                        info.append(
                            dict(
                                **F.meta(p),
                                line=row,
                                position=pos,
                                word=word,
                                length=n,
                                index=j + 1,
                                glyph=w[j],
                                left=w[j - d] if j - d >= k else "",
                                right=w[j + d] if j + d < n - k else "",
                                kept=kept,
                                total=self.total,
                                u=u,
                            )
                        )
        x = np.log(np.array(x, dtype=np.float32) + 0.25)
        x -= x.mean(axis=1, keepdims=True)
        assert x.shape == (len(y), A.G, self.width(d))
        return (x, np.array(ok), np.array(y), np.array(weight)), pd.DataFrame(info)


def score(sample, info, coef):
    x, ok, y, w = sample
    logits = x @ coef
    logits[~ok] = -np.inf
    probs = (logits - P.logsumexp(logits, axis=1, keepdims=True)) / np.log(2)
    assert np.allclose(np.exp2(probs).sum(1), 1) and np.isfinite(probs[ok]).all()
    true = probs[np.arange(len(y)), y]
    guesses = probs.argmax(axis=1)
    u = info.pop("u").values
    for i, model in enumerate(GRADES):
        info[model] = true[u, i]
        info[model + "_hit"] = (guesses[u, i] == y[u]).astype(int)
        info[model + "_guess"] = np.array(A.LETTERS)[guesses[u, i]]
    for tag in GRADES[1:]:
        info[tag + "_gain"] = info[tag] - info.base
    info["extra"] = info.joint - info.pair
    assert np.isclose(w.sum(), len(info.drop_duplicates(KEY)))
    return info


def run(job):
    name, k = job
    blocks = F.split(name)
    inner = {}
    frames = {d: [] for d in DIST[k]}
    for f, group in blocks.items():
        tables = Tables(group, k)
        for v in blocks:
            if v == f:
                continue
            for d in DIST[k]:
                inner[f, v, d] = tables.samples(blocks[v], d)[0]
        del tables
    for f, test in blocks.items():
        train = F.training(blocks, f)
        assert {p["sheet"] for p in train}.isdisjoint(p["sheet"] for p in test)
        tables = Tables(train, k)
        i, j = [x for x in blocks if x != f]
        for d in DIST[k]:
            names, models = specs(d)
            coef = fit(names, models, inner.pop((i, j, d)), inner.pop((j, i, d)))
            save_weights(f"{name}_{k}_{d}", f, coef, names, models)
            df = score(*tables.samples(test, d, verify=True), coef)
            frames[d].append(df)
            print(name, k, d, f, len(df), flush=True)
        del tables
    old = pd.read_csv(P.OUT / f"masks_{name}.csv.gz", keep_default_na=False)
    for d, fr in frames.items():
        df = pd.concat(fr, ignore_index=True)
        t = old["index"]
        keep = old[
            (t > k) & (t <= old.length - k) & ((t - k > d) | (old.length - k - t >= d))
        ]
        fields = ID + ["word", "glyph", "group", "fold", "sheet", "length"]
        assert (
            len(df)
            == len(keep)
            == len(df.merge(keep[fields], on=fields, validate="1:1"))
        )
        assert not df.isna().any().any()
        df.to_csv(OUT / f"test_{name}_{k}_{d}.csv.gz", compression=P.ZIP, index=False)
        fields = ["pair_gain", "joint_gain", "base_hit", "pair_hit", "joint_hit"]
        print(
            name, k, d, words(df, fields)[fields].mean().round(6).to_dict(), flush=True
        )


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=6) as pool:
        list(pool.map(run, product(F.READINGS, (2, 1))))

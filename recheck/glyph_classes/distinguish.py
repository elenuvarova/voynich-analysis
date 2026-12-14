"""Exploratory ranking of two glyphs using profiles learned on herbal words alone."""

import sys
from collections import Counter, defaultdict
from itertools import product
from math import log
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata

sys.path.insert(0, str(Path(__file__).resolve().parent))
import inventory as I

PAIRS = [("ch", "sh"), ("k", "t")]


def compare(x, y):
    return float(x > y) + 0.5 * float(x == y)


def inside(train, test, x, y):
    ct = I.counts(train)
    scores = defaultdict(list)
    for (a, b), vals in sorted(test.items()):
        context = a[-1], b[0]
        u = ct[x][context]
        v = ct[y][context]
        score = (2 * u + 1) / (2 * v + 1)
        for c in (x, y):
            if c in vals:
                scores[len(a), len(b)].append((score, c == x))
    reps = 20000
    rng = np.random.default_rng(20261214)
    sim = np.zeros(reps)
    total = 0
    observed = 0
    used = 0
    for group in scores.values():
        u = [s for s, g in group if g]
        v = [s for s, g in group if not g]
        if not u or not v:
            continue
        a, b = len(u), len(v)
        used += len(group)
        ranks = rankdata(u + v)
        offset = a * (a + 1) / 2
        value = ranks[:a].sum() - offset
        assert np.isclose(value, sum(compare(i, j) for i in u for j in v))
        observed += value
        total += a * b
        for start in range(0, reps, 500):
            ind = np.argpartition(rng.random((500, a + b)), a, axis=1)[:, :a]
            sim[start : start + 500] += ranks[ind].sum(axis=1) - offset
    assert total > 0
    return {
        "used": used,
        "comparisons": total,
        "auc": observed / total,
        "lo": np.quantile(sim, 0.025) / total,
        "hi": np.quantile(sim, 0.975) / total,
    }


def outside(train, test, src, s, pages, pair):
    def context(key, c, section):
        words = src[section][I.fill(key, c)]
        contexts = []
        for pid, i, j, *_ in words:
            line = pages[pid]["lines"][i - 1]
            assert I.F.gl(line[j - 1]) == I.fill(key, c)
            contexts.append((I.F.gl(line[j - 2])[-1], I.F.gl(line[j])[0]))
        return contexts

    profiles = {c: [Counter(), Counter()] for c in pair}
    for k, v in sorted(train.items()):
        if not set(pair) <= set(v):
            continue
        for c in pair:
            ctx = context(k, c, "H")
            for pos, counts in enumerate(profiles[c]):
                counts.update(
                    {l: n / len(ctx) for l, n in Counter(t[pos] for t in ctx).items()}
                )
    x, y = pair

    def score(ctx):
        return round(
            sum(
                log((profiles[x][j][u] + 0.5) / (profiles[y][j][u] + 0.5))
                for j, u in enumerate(ctx)
            ),
            12,
        )

    rows = []
    for k, v in sorted(test.items()):
        if not set(pair) <= set(v):
            continue
        a = [score(t) for t in context(k, x, s)]
        b = [score(t) for t in context(k, y, s)]
        correct = [compare(i, j) for i, j in product(a, b)]
        rows.append(
            {
                "mask": I.masked_key(k),
                "cx": len(a),
                "cy": len(b),
                "n": len(correct),
                "auc": np.mean(correct),
            }
        )
    assert rows
    return rows


if __name__ == "__main__":
    data = []
    details = []
    for read in I.F.READINGS:
        src = I.source(read)
        pages = {p["pid"]: p for p in I.F.corpus.load(read)}
        train = I.frames(src["H"])
        for s in I.TEST:
            test = {k: v for k, v in I.frames(src[s]).items() if k not in train}
            for x, y in PAIRS:
                meta = {"reading": read, "section": s, "x": x, "y": y}
                inner = inside(train, test, x, y)
                outer = outside(train, test, src, s, pages, (x, y))
                data.append(
                    dict(
                        **meta,
                        **inner,
                        shared=len(outer),
                        matches=sum(z["n"] for z in outer),
                        outer_auc=np.mean([z["auc"] for z in outer]),
                    )
                )
                details.extend([{**meta, **z} for z in outer])
    df = pd.DataFrame(data)
    df.to_csv(I.OUT / "choice.csv", index=False)
    pd.DataFrame(details).to_csv(I.OUT / "choice_masks.csv", index=False)
    print(df.round(4).to_string(index=False))

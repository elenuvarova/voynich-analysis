"""Directed check on the remaining bifolia, excluding previously seen masks."""

import sys
from collections import Counter, defaultdict
from math import comb
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import inventory as I


def holdout(read):
    src = I.source(read)
    pages = I.F.corpus.load(read)
    old = {p["sheet"] for p in pages if p["section"] in I.SECTIONS}
    assert {p["sheet"] for p in pages} - old == {"O-2", "S-1", "S-2", "N-1"}
    reserve = defaultdict(set)
    for p in pages:
        if p["sheet"] in old:
            continue
        block = "P" if p["section"] == "P" else "N-1"
        assert (block == "P") == (p["sheet"] != "N-1")
        reserve[block].update(
            I.F.gl(w)
            for line in p["lines"]
            for w in line[1:-1]
            if 3 <= len(I.F.gl(w)) <= 10
        )
    seen = set().union(*(I.frames(src[s]).keys() for s in I.SECTIONS))
    return {s: I.frames(words) for s, words in reserve.items()}, seen


def exact(tables):
    dist = np.ones(1)
    actual = 0
    expected = 0
    used = mutable = matched = 0
    for a, b, c, d in tables:
        n = a + b + c + d
        if not (a + b) * (c + d):
            continue
        matched += n
        if not (a + c) * (b + d):
            continue
        mutable += 1
        used += n
        actual += a
        expected += (a + b) * (a + c) / n
        p = np.zeros(min(a + b, a + c) + 1)
        for q in range(max(0, a + b - (b + d)), len(p)):
            p[q] = comb(a + c, q) * comb(b + d, a + b - q) / comb(n, a + b)
        dist = np.convolve(dist, p)
    assert np.isclose(dist.sum(), 1) and np.isclose(
        dist @ np.arange(len(dist)), expected
    )
    return {
        "matched": matched,
        "mutable": mutable,
        "used": used,
        "actual": actual,
        "expected": expected,
        "excess": actual - expected,
        "tail": dist[actual:].sum() if mutable else None,
    }


if __name__ == "__main__":
    rows = []
    counts = []
    examples = []
    for read in I.F.READINGS:
        pool, seen = holdout(read)
        for x, y, l1, l2 in [("k", "t", "l", "o"), ("ch", "sh", "p", "l")]:
            for mode in ("new", "all"):
                meta = {
                    "reading": read,
                    "x": x,
                    "y": y,
                    "l1": l1,
                    "l2": l2,
                    "sample": mode,
                }
                tables = []
                for name, raw in sorted(pool.items()):
                    groups = defaultdict(Counter)
                    joint = 0
                    ct = Counter()
                    for k, v in sorted(raw.items()):
                        if mode == "new" and k in seen:
                            continue
                        a, b = k
                        if {x, y} <= v:
                            joint += 1
                        if a[-1] in (l1, l2) and b[0] == "e":
                            for c in sorted({x, y} & v):
                                label = (a[-1], c)
                                groups[len(a), len(b)][label] += 1
                                ct[label] += 1
                                examples.append(
                                    dict(
                                        **meta,
                                        block=name,
                                        mask=I.masked_key(k),
                                        glyph=c,
                                        word="".join(I.fill(k, c)),
                                    )
                                )
                    tables.extend(
                        (t[l1, x], t[l1, y], t[l2, x], t[l2, y])
                        for t in groups.values()
                    )
                    counts.append(
                        dict(
                            **meta,
                            block=name,
                            first_x=ct[l1, x],
                            first_y=ct[l1, y],
                            second_x=ct[l2, x],
                            second_y=ct[l2, y],
                            shared=joint,
                        )
                    )
                rows.append(dict(**meta, **exact(tables)))
    res = pd.DataFrame(rows)
    out = pd.DataFrame(counts)
    print(res.round(5).to_string(index=False))
    print(out[out.reading == "ZL"].to_string(index=False))
    res.to_csv(I.OUT / "reserve.csv", index=False)
    out.to_csv(I.OUT / "reserve_counts.csv", index=False)
    pd.DataFrame(examples).to_csv(I.OUT / "reserve_cases.csv", index=False)

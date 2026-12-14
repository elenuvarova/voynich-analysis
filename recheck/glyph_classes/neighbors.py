"""Descriptive context contrasts, matched on length and position, within a pair."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import inventory as I


def tally(fr, x, y):
    ct = defaultdict(Counter)
    for (a, b), v in fr.items():
        for g in [x, y]:
            if g in v:
                ct[a[-1], b[0]][g] += 1
    return ct


def contrast(fr, x, y, l1, l2):
    rows = [
        (k, g)
        for k, v in sorted(fr.items())
        for g in (x, y)
        if g in v and k[0][-1] in (l1, l2) and k[1][0] == "e"
    ]
    suffix = Counter(I.fill(k, g)[-2:] for k, g in rows).most_common(1)[0][0]
    for remove in (None, suffix):
        ct = defaultdict(Counter)
        counts = Counter()
        for k, g in rows:
            if I.fill(k, g)[-2:] == remove:
                continue
            a, b = k
            ct[len(a), len(b)][a[-1], g] += 1
            counts[a[-1], g] += 1
        left = []
        right = []
        weights = []
        size = 0
        for c in ct.values():
            n, m = [c[u, x] + c[u, y] for u in (l1, l2)]
            if n * m:
                left.append(c[l1, x] / n)
                right.append(c[l2, x] / m)
                weights.append(n * m / (n + m))
                size += n + m
        yield {
            "x": x,
            "y": y,
            "l1": l1,
            "l2": l2,
            "omit": " ".join(remove) if remove else "none",
            "first_x": counts[l1, x],
            "first_y": counts[l1, y],
            "second_x": counts[l2, x],
            "second_y": counts[l2, y],
            "common": len(left),
            "positions": size,
            "adjusted": np.average(np.subtract(left, right), weights=weights)
            if weights
            else None,
        }


if __name__ == "__main__":
    data = []
    details = []
    for read in I.F.READINGS:
        src = I.source(read)
        train = I.frames(src["H"])
        for s in I.SECTIONS:
            fr = (
                train
                if s == "H"
                else {k: v for k, v in I.frames(src[s]).items() if k not in train}
            )
            for x, y, l1, l2 in [("k", "t", "l", "o"), ("ch", "sh", "p", "l")]:
                for (a, b), ct in tally(fr, x, y).items():
                    data.append(
                        {
                            "reading": read,
                            "section": s,
                            "x": x,
                            "y": y,
                            "left": a,
                            "right": b,
                            "nx": ct[x],
                            "ny": ct[y],
                        }
                    )
                details.extend(
                    [
                        dict(reading=read, section=s, **d)
                        for d in contrast(fr, x, y, l1, l2)
                    ]
                )
    t = pd.DataFrame(details)
    t.to_csv(I.OUT / "contrasts.csv", index=False)
    pd.DataFrame(data).to_csv(I.OUT / "neighbors.csv", index=False)
    print(t.round(4).to_string(index=False))

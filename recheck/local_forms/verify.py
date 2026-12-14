"""Recount opportunities independently, using Levenshtein's DP instead of voy.near."""

import hashlib
import json
import sys
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frames as F


@lru_cache(maxsize=200000)
def hit(x, y):
    if abs(len(x) - len(y)) > 1:
        return False
    row = list(range(len(y) + 1))
    for k, c in enumerate(x, 1):
        prev, row = row, [k]
        for j, d in enumerate(y, 1):
            row.append(min(prev[j] + 1, row[-1] + 1, prev[j - 1] + int(c != d)))
    return row[-1] == 1


def recount(name):
    pages = F.corpus.load(name)
    data = pd.read_csv(F.OUT / f"triples_{name}.csv.gz", keep_default_na=False)
    forecast = pd.read_csv(F.OUT / f"vocabulary_{name}.csv.gz")
    # Use raw positions and the other folds' words. Do not call Frame or its helpers.
    counts = defaultdict(list)
    opportunities = {}
    for f in (0, 1, 2):
        vocab = {
            w for p in pages if p["fold"] != f for line in p["lines"] for w in line
        }
        for p in pages:
            if p["fold"] != f:
                continue
            words = {}
            targets = {}
            pools = defaultdict(list)
            pos = 0
            for line in p["lines"]:
                for k, word in enumerate(line):
                    if k and k + 1 < len(line) and len(word) >= 3:
                        if word in vocab:
                            words[pos] = word
                            pools[word[0], word[-1]].append(word)
                        else:
                            targets[pos] = word
                    pos += 1
            for i, y in targets.items():
                key = (p["pid"], i)
                counts[key] = [sum(j < i for j in words), sum(j < i - 8 for j in words)]
                for d in range(1, 9):
                    if i - d not in words or i + d not in words:
                        continue
                    a, b = words[i - d], words[i + d]
                    nulls = []
                    for x in (a, b):
                        pool = pools[x[0], x[-1]]
                        nulls.append(sum(hit(x2, y) for x2 in pool) / len(pool))
                    opportunities[key + (d,)] = (
                        a,
                        y,
                        b,
                        int(hit(a, y)),
                        int(hit(b, y)),
                        *nulls,
                    )
    for r in data.itertuples():
        v = opportunities.pop((r.pid, r.i, r.d))
        assert v[:5] == (r.X_left, r.Y, r.X_right, r.left, r.right)
        assert np.allclose(v[5:], [r.null_l, r.null_r], atol=1e-12, rtol=0)
    assert not opportunities
    for r in forecast.itertuples():
        assert counts.pop((r.pid, r.i)) == [r.n_prior, r.n_far]
    assert not counts
    for f in (0, 1, 2):
        co = pd.read_csv(F.OUT / "vocabulary_weights.csv")
        co = co[(co.reading == name) & (co.fold == f)]
        sub = forecast[forecast.fold == f]
        keys = list(co.columns[3:])
        for _, r in co.iterrows():
            w = r[keys].to_numpy(float)
            assert np.isclose(w.sum(), 1.0) and (w >= 0).all()
            assert np.allclose(
                np.log2(sub[keys].values @ w), sub[r.model], rtol=1e-7, atol=1e-9
            )
    z = pd.read_csv(F.OUT / "direction.csv")
    v = z[
        (z.reading == name)
        & (z["mode"] == "main")
        & (z.group == "AB")
        & (z.band == "1-8")
    ].iloc[0]
    for k in ("left", "right", "null_l", "null_r", "informative", "both"):
        assert np.isclose(data[k].sum(), v[k])
    assert len(data) == v.n and len(forecast) == v.targets
    assert np.isclose(
        1000 * ((v.left - v.null_l) - (v.right - v.null_r)) / len(data), v.direction
    )
    a = pd.read_csv(F.OUT / "influence.csv")
    a = a[a.reading == name]
    assert len(a) == 48 and min(a.excess) > 0
    return {
        "triples": len(data),
        "targets": len(forecast),
        "cases": int(v.centers8),
        "pairs": int(v.left + v.right),
        "unique_centers_with_hit": len(
            data.loc[data.left + data.right > 0, ["pid", "i"]].drop_duplicates()
        ),
        "ambiguous_triples": int(v.both),
        "influence_excess": [a.excess.min(), a.excess.max()],
        "influence_direction": [a.direction.min(), a.direction.max()],
    }


def audit():
    for name in ("plan", "plan_extra", "plan_vocab", "inputs"):
        for line in (F.OUT / (name + ".sha256")).read_text().splitlines():
            h, fn = line.split(maxsplit=1)
            assert hashlib.sha256((F.ROOT / fn).read_bytes()).hexdigest() == h, fn
    for suffix, reps in (("", 200), ("_extra", 1000)):
        rows = pd.read_csv(F.OUT / ("simulations" + suffix + ".csv.gz"))
        table = pd.read_csv(F.OUT / ("calibration" + suffix + ".csv"))
        assert not rows.duplicated(["replicate", "rate", "arm"]).any()
        assert rows.groupby(["replicate", "rate"]).draws.nunique().max() == 1
        assert (
            rows[rows.rate == 0].groupby("replicate").direction.nunique() == 1
        ).all()
        assert len(rows) == len(table) * reps
        for r in table.itertuples():
            sub = rows[(rows.rate == r.rate) & (rows.arm == r.arm)]
            assert len(sub) == reps and np.isclose(r.direction, sub.direction.mean())
            assert np.isclose(r.excess, sub.excess.mean())
            assert np.allclose(
                sub.direction.quantile([0.025, 0.975]), [r.direction_lo, r.direction_hi]
            )
    result = {name: recount(name) for name in F.READINGS}
    result["checks"] = (
        "independent recount, permutations, mixture reconstruction and file digests passed"
    )
    F.save("verification.json", result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    audit()

"""Finite conditional distribution via convolution, including score ties."""

import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from math import comb, lcm
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import controls as C
import inventory as I


def convolution(fr, bins, links, seed, check=False):
    units = lcm(*{comb(len(v), 2) for v in fr.values() if len(v) > 1})
    prob = np.ones(1)
    actual = n = fixed = 0
    for k, pool in C.blocks(fr, bins, seed):
        n += 1
        m = len(fr[k])

        def score(v, m=m):
            return sum(p in links for p in combinations(sorted(v), 2)) * (
                units // comb(m, 2)
            )

        actual += score(fr[k])
        opts, total = C.distribution(pool, m)
        pm = defaultdict(int)
        for v, count in opts:
            pm[score(v)] += count
        if check:
            # Distinct labelled copies. Count all subsets of slots directly.
            independent = Counter(
                score(t) for t in combinations(pool, m) if len(set(t)) == m
            )
            assert independent == pm
        if len(pm) == 1:
            fixed += next(iter(pm))
        else:
            old = prob
            prob = np.zeros(len(old) + max(pm))
            for val, count in pm.items():
                prob[val : val + len(old)] += old * (count / total)
    assert np.isclose(prob.sum(), 1, rtol=0, atol=1.0e-10)
    outcomes = (np.arange(len(prob)) + fixed) / (n * units)
    lo, hi = outcomes[np.searchsorted(np.cumsum(prob), [0.025, 0.975])]
    index = actual - fixed
    assert 0 <= index < len(prob) and prob[index] > 0
    return {
        "n": n,
        "actual": actual / (n * units),
        "expected": prob @ outcomes,
        "lo": lo,
        "hi": hi,
        "tail": prob[index:].sum(),
        "tied": prob[index],
        "above": int(actual / (n * units) > hi + 1e-10),
    }


def run(read):
    abc, fixed = I.frozen()
    links = I.edges(fixed[0.6])
    sec = I.source(read)
    train = I.frames(sec["H"])
    rows = []
    for s in I.TEST:
        fr = I.selected(I.frames(sec[s]), train, abc)
        for mode in ("place", "near", "both"):
            bins = C.strata(fr, abc, mode)
            for i in range(101 if mode == "near" else 1):
                seed = f"20261214/{read}/{s}/{mode}/{i}"
                for ver, graph in [
                    ("original", links),
                    ("without_kt", links - {("k", "t")}),
                ]:
                    if ver != "original" and i:
                        continue
                    info = convolution(
                        fr, bins, graph, seed, check=(not i and ver == "original")
                    )
                    rows.append(
                        dict(
                            reading=read,
                            section=s,
                            mode=mode,
                            iteration=i,
                            version=ver,
                            **info,
                        )
                    )
    return rows


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=3) as pool:
        out = pd.DataFrame([r for group in pool.map(run, I.F.READINGS) for r in group])
    obs = pd.read_csv(I.OUT / "comparison.csv")
    keys = ["reading", "section", "mode"]
    primary = out[(out.iteration == 0) & (out.version == "original")]
    df = primary.merge(
        obs[obs.version.isin(["primary", "combined"])], on=keys, validate="1:1"
    )
    assert len(df) == 18
    for tag in ("actual", "expected", "n"):
        assert np.allclose(df[tag + "_x"], df[tag + "_y"], atol=1.0e-10, rtol=0)
    out.to_csv(I.OUT / "exact.csv", index=False)
    print(primary.round(6).to_string(index=False))
    print(
        out[out.iteration > 0].groupby(["reading", "section"]).above.sum().to_string()
    )

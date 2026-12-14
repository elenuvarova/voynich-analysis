"""Inject known, directional one-edit links into the same matched test. ZL only."""

import random
import sys
from bisect import bisect_right
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frames as F
from edits import Editor

RATES = (0, 0.01, 0.025, 0.05, 0.1, 0.2)
ARMS = ("left", "balanced", "right")
REPS = 200
COLS = ["left", "right", "null_l", "null_r", "draws", "changed"]


def contribution(fr, ws, l, r, y):
    return np.array(
        [
            sum(F.related(y, ws[j]) for j in l),
            sum(F.related(y, ws[j]) for j in r),
            sum(fr.mean(j, y) for j in l),
            sum(fr.mean(j, y) for j in r),
            0,
            0,
        ],
        dtype=float,
    )


def work(arg):
    train, pages, group, rates, reps, seed = arg
    ref = F.lexicon(train)
    ed = Editor(train, group, ref)
    changes = np.zeros((reps, len(rates), len(ARMS), len(COLS)))
    eligible = triples = 0
    for p in pages:
        fr = F.Frame(p, ref)
        rng = random.Random(seed + p["pid"])
        info = []
        vocabulary = {fr.words[j] for j in fr.source}
        for i in fr.target:
            pairs = list(fr.pairs(i))
            if not pairs:
                continue
            _, l, r = zip(*pairs)
            y = fr.words[i]
            hits = {x for x in vocabulary if F.related(x, y)}
            info.append((y, l, r, hits))
            changes[:, 0, :, 2] += sum(fr.mean(j, y) for j in l)
            changes[:, 0, :, 3] += sum(fr.mean(j, y) for j in r)
            eligible += 1
            triples += len(pairs)
        if not info:
            continue
        pools = [
            (idx, [fr.words[j] for j in idx])
            for k, idx in fr.groups.items()
            if len(fr.count[k]) > 1
        ]
        ws = fr.words.copy()
        for rep in range(reps):
            for idx, words in pools:
                rng.shuffle(words)
                for j, w in zip(idx, words, strict=True):
                    ws[j] = w
            nl = nr = 0
            for y, l, r, hits in info:
                a = sum(ws[j] in hits for j in l)
                b = sum(ws[j] in hits for j in r)
                nl += a
                nr += b
                # Couple rates and arms with common draws, then accumulate across rates.
                k = bisect_right(rates, rng.random())
                if k == len(rates):
                    continue
                d = rng.randrange(len(l))
                xl, xr = ws[l[d]], ws[r[d]]
                s, t = ed.draw(xl, rng), ed.draw(xr, rng)
                assert (
                    s not in ref
                    and t not in ref
                    and F.related(s, xl)
                    and F.related(t, xr)
                )
                old = contribution(fr, ws, l, r, y)
                assert (a, b) == tuple(old[:2])
                v, u = (
                    contribution(fr, ws, l, r, s) - old,
                    contribution(fr, ws, l, r, t) - old,
                )
                v[4:] = 1, s != y
                u[4:] = 1, t != y
                changes[rep, k, 0] += v
                changes[rep, k, 1] += rng.choice((v, u))
                changes[rep, k, 2] += u
            changes[rep, 0, :, 0] += nl
            changes[rep, 0, :, 1] += nr
    return changes, eligible, triples


def simulate(rates=RATES, reps=REPS, seed="20261214-v1-"):
    blocks = F.split("ZL")
    jobs = [
        (
            F.training(blocks, f),
            [p for p in test if p["lang"] == g],
            g,
            rates,
            reps,
            seed,
        )
        for f, test in blocks.items()
        for g in "AB"
    ]
    with ProcessPoolExecutor(max_workers=5) as pool:
        result = list(pool.map(work, jobs))
    arrays, ns, ts = zip(*result)
    totals = np.cumsum(np.sum(arrays, axis=0), axis=1)
    n, m = sum(ns), sum(ts)
    assert (n, m) == (3006, 7890)
    idx = pd.MultiIndex.from_product(
        [range(reps), rates, ARMS], names=["replicate", "rate", "arm"]
    )
    df = pd.DataFrame(
        totals.reshape(-1, len(COLS)), index=idx, columns=COLS
    ).reset_index()
    df["centers"], df["triples"] = n, m
    l, r = (df.left - df.null_l) * 1000 / m, (df.right - df.null_r) * 1000 / m
    df["direction"], df["excess"] = l - r, (l + r) / 2
    assert (df.changed <= df.draws).all() and (df.changed >= 0).all()
    return df


def results(df, real, reps=REPS, seed="20261214-v1-"):
    rows = []
    null = df[(df.rate == 0) & (df.arm == "balanced")]
    checks = {"replicates": len(null), "seed": seed + "<pid>"}
    for side in ("left", "right"):
        key = "null_" + side[0]
        z = (null[side].mean() - real[key]) / (null[side].std() / np.sqrt(reps))
        assert abs(z) < 5 and np.allclose(null[key], real[key])
        checks[side] = {
            "expected": real[key],
            "simulated_mean": null[side].mean(),
            "standard_errors": z,
        }
    for (rate, arm), sub in df.groupby(["rate", "arm"]):
        rec = {
            "arm": arm,
            "rate": rate,
            "reps": len(sub),
            "draws": sub.draws.mean(),
            "changed": sub.changed.mean(),
        }
        assert len(sub) == reps
        for key in ["direction", "excess"]:
            lo, hi = np.quantile(sub[key], [0.025, 0.975])
            rec.update(
                {
                    key: sub[key].mean(),
                    key + "_lo": lo,
                    key + "_hi": hi,
                    key + "_covers_real": bool(lo <= real[key] <= hi),
                }
            )
            if rate == 0.1:
                if key == "excess" or arm == "left":
                    assert lo > 0
                elif arm == "balanced":
                    assert lo <= 0 <= hi
                else:
                    assert hi < 0
        rows.append(rec)
    if 0.1 in set(df.rate):
        checks["direction_and_excess_at_10_percent"] = "passed"
    return pd.DataFrame(rows), checks


if __name__ == "__main__":
    real = pd.read_csv(F.OUT / "direction.csv")
    primary = real[
        (real.reading == "ZL")
        & (real["mode"] == "main")
        & (real.band == "1-8")
        & (real.group == "AB")
    ].iloc[0]
    df = simulate()
    table, checks = results(df, primary)
    df.to_csv(
        F.OUT / "simulations.csv.gz",
        index=False,
        compression={"method": "gzip", "mtime": 0},
    )
    table.to_csv(F.OUT / "calibration.csv", index=False)
    F.save("calibration_checks.json", checks)
    print(checks)
    print(table.round(3).to_string(index=False))

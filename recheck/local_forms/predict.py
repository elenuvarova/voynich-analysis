"""Nested mixture fitting for matched left/right spelling predictions and a separate past-only task."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frames as F
from edits import Editor


def features(train, test, extended=False):
    assert not {p["sheet"] for p in train} & {p["sheet"] for p in test}
    ref = F.lexicon(train)
    rows = []
    for group in "AB":
        ed = Editor(train, group, ref)
        donors = set()
        for p in test:
            if p["lang"] != group:
                continue
            fr = F.Frame(p, ref)
            ws = fr.words
            donors.update(ws[i] for i in fr.source)
            for i in fr.target:
                y = ws[i]
                prob = ed.prob(y)
                assert y not in ref and len(y) >= 3
                prior = prob / ed.unseen_mass
                memo = {}

                def value(x, memo=memo, ed=ed, y=y, prob=prob):
                    if x not in memo:
                        memo[x] = ed.ratio(x, y, prob)
                    return memo[x]

                # This channel uses only the actual left context, including empty histories.
                past = [j for j in range(max(0, i - 8), i) if j in fr.source]
                online = sum(value(ws[j]) for j in past) / len(past) if past else 1.0
                pairs = list(fr.pairs(i))
                raw = {
                    **F.meta(p),
                    "i": i,
                    "line": fr.rows[i] + 1,
                    "word": fr.slots[i] + 1,
                    "target": y,
                    "n": len(pairs),
                    "past_n": len(past),
                    "prior": prior,
                    "online": online,
                }
                if extended:
                    history = [j for j in range(i) if j in fr.source]
                    raw["history_n"] = len(history)
                    raw["history"] = (
                        sum(value(ws[j]) for j in history) / len(history)
                        if history
                        else 1.0
                    )
                if pairs:

                    def side(ix, ws=ws, value=value, pairs=pairs):
                        return sum(value(ws[pair[ix]]) for pair in pairs) / len(pairs)

                    # Compare the same number of conditional donors on each side.
                    expected = []
                    for _, a, b in pairs:
                        for j in (a, b):
                            key = fr.key[j]
                            expected.append(
                                sum(value(x) * n for x, n in fr.count[key].items())
                                / len(fr.groups[key])
                            )
                    raw.update(
                        {
                            "left": side(1),
                            "right": side(2),
                            "page": sum(expected) / len(expected),
                        }
                    )
                rows.append(raw)
        ed.check(donors)
    return pd.DataFrame(rows)


def fit(ratio):
    r = np.asarray(ratio)

    def cost(a):
        return -np.log1p(a * (r - 1)).mean()

    res = minimize_scalar(
        cost, method="bounded", bounds=(0.0, 1.0 - 1e-10), options={"xatol": 1e-12}
    )
    assert res.success
    opt = min([0.0, res.x, 1.0 - 1e-10], key=cost)
    deriv = np.mean((r - 1) / (1 + opt * (r - 1)))
    assert max((1 - opt) * deriv, -opt * deriv) < 1e-5
    return float(opt)


def weights(df):
    v = df[df.n > 0]
    return {
        "matched": fit(np.r_[v.left.to_numpy(), v.right.to_numpy()]),
        "page": fit(v.page),
        "online": fit(df.online),
    }


def run(name):
    blocks = F.split(name)
    # One single-fold training dictionary can be reused for each of the other validation folds.
    training = {}
    for f, train in blocks.items():
        tab = features(train, F.training(blocks, f))
        for h in blocks:
            if h != f:
                training[f, h] = tab.loc[tab.fold == h]
    results = []
    for f, held in blocks.items():
        x, y = [k for k in blocks if k != f]
        inner = pd.concat([training[x, y], training[y, x]])
        assert not inner.fold.eq(f).any()
        co = weights(inner)
        tab = features(F.training(blocks, f), held)
        tab["base_loss"] = -np.log2(tab.prior)
        tab["both"] = (tab.left + tab.right) / 2
        for k in ("left", "right", "both", "page", "online"):
            a = co.get(k, co["matched"])
            tab[k + "_mix"] = a
            tab[k + "_gain"] = np.log2(1 + a * (tab[k] - 1))
        tab["direct"] = tab.left_gain - tab.right_gain
        tab["near_over_page"] = tab.both_gain - tab.page_gain
        tab["balanced_page"] = np.log2(1 + co["matched"] * (tab.page - 1))
        results.append(tab)
    df = pd.concat(results, ignore_index=True)
    ref = pd.read_csv(F.OUT / f"triples_{name}.csv.gz")
    assert len(ref) == df.n.sum()
    assert len(df[df.n > 0]) == len(ref[["pid", "i"]].drop_duplicates())
    assert np.allclose(
        df.left.fillna(0) > 0,
        df.set_index(["pid", "i"]).index.isin(
            pd.MultiIndex.from_frame(ref.loc[ref.left == 1, ["pid", "i"]])
        ),
    )
    assert np.allclose(
        df.right.fillna(0) > 0,
        df.set_index(["pid", "i"]).index.isin(
            pd.MultiIndex.from_frame(ref.loc[ref.right == 1, ["pid", "i"]])
        ),
    )
    df.to_csv(
        F.OUT / f"forecast_{name}.csv.gz",
        index=False,
        compression={"method": "gzip", "mtime": 0},
    )
    return name, summary(df)


def summary(df):
    rows = []
    for group in ("AB", "A", "B", "fold0", "fold1", "fold2"):
        sub = (
            df[df.group.isin(list(group))]
            if group in ("AB", "A", "B")
            else df[df.fold == int(group[-1])]
        )
        for k in (
            "left_gain",
            "right_gain",
            "direct",
            "both_gain",
            "page_gain",
            "near_over_page",
            "balanced_page",
            "online_gain",
        ):
            t = sub if k == "online_gain" else sub[sub.n > 0]
            block = t.groupby(["group", "sheet"], as_index=False)[k].agg(
                ["sum", "count"]
            )
            a = block[["sum", "count"]].to_numpy()
            boot = F.bootstrap(block, 5000) @ a
            lo, hi = np.quantile(boot[:, 0] / boot[:, 1], [0.025, 0.975])
            rows.append(
                {
                    "group": group,
                    "measure": k,
                    "n": len(t),
                    "base_loss": t.base_loss.mean(),
                    "gain": t[k].mean(),
                    "lo": lo,
                    "hi": hi,
                    "sheets": len(block),
                    "positive": (t[k] > 0).sum(),
                }
            )
    return rows


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=3) as pool:
        result = pd.DataFrame(
            [
                {"reading": name, **r}
                for name, rows in pool.map(run, F.READINGS)
                for r in rows
            ]
        )
    result.to_csv(F.OUT / "prediction.csv", index=False)
    print(
        result[(result.group == "AB")][["reading", "measure", "n", "gain", "lo", "hi"]]
        .round(5)
        .to_string(index=False),
        flush=True,
    )

"""Estimate paired contrasts on matched pools and permute intact donor pages."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pairs as P

REPS = 9999
KEY = ["group", "sheet", "pid", "section", "direction", "i"]


def shuffle(df, scope):
    rng = np.random.default_rng(20261214)
    draws = np.zeros(REPS)
    observed = 0
    count = 0
    for _, data in df.groupby(
        ["stratum", "sheet"] if scope == "sheet" else ["stratum"]
    ):
        if scope == "sheet":
            data = data[data.link != "other"]
        mat = data.groupby(["pid", "donor"]).score.sum().unstack()
        if mat.shape[1] < 2:
            continue
        assert not mat.isna().any().any()
        n = mat.shape[1]
        nt = data[data.link == "own"].nt.sum()
        assert (data.groupby("donor").nt.sum() == nt).all()
        m = mat.reindex(mat.columns, fill_value=0.0).to_numpy()
        obs = np.trace(m)
        draws += (
            (
                m[np.arange(n), rng.random((REPS, n)).argsort(axis=1)].sum(axis=1)
                - m.sum() / n
            )
            * n
            / (n - 1)
        )
        observed += (obs - m.sum() / n) * n / (n - 1)
        count += nt
    return {
        "scope": scope,
        "n": int(count),
        "gain": observed / count,
        "random_mean": draws.mean() / count,
        "p": (1 + (draws >= observed - 1e-10).sum()) / (REPS + 1),
    }


def contrast(name, t, scope, filter_name):
    s = t.groupby(["group", "sheet"], as_index=False).agg(
        total=("gain", "sum"), n=("gain", "size"), difference=("near", "sum")
    )
    x = P.F.bootstrap(s) @ s[["total", "n", "difference"]].values
    x = x[x[:, 1] > 0]
    lo, hi = np.quantile(x[:, 0] / x[:, 1], [0.0125, 0.9875])
    lo2, hi2 = np.quantile(x[:, 2] / x[:, 1], [0.0125, 0.9875])
    loo = (s.total.sum() - s.total) / (s.n.sum() - s.n)
    return {
        "reading": name,
        "scope": scope,
        "subset": filter_name,
        "n": len(t),
        "pages": t.pid.nunique(),
        "sheets": len(s),
        "gain": t.gain.mean(),
        "lo": lo,
        "hi": hi,
        "near": t.near.mean(),
        "near_lo": lo2,
        "near_hi": hi2,
        "omit_min": loo.min(),
        "omit_max": loo.max(),
        "positive_sheets": int((s.total > 0).sum()),
    }


def calc(name):
    df = pd.read_csv(P.OUT / f"pairs_{name}.csv.gz")
    t = df.groupby(KEY + ["link"], as_index=False)[
        ["own", "foreign", "gain", "near", "k"]
    ].mean()
    t.to_csv(P.OUT / f"centers_{name}.csv", index=False)
    a = t[t.link == "sheet"].drop(columns="link").set_index(KEY)
    b = t[t.link == "other"].drop(columns="link").set_index(KEY)
    shared = a.index.intersection(b.index)
    sets = {
        "sheet": a,
        "other": b,
        "sheet_common": a.loc[shared],
        "other_common": b.loc[shared],
        "sheet_benefit": b.loc[shared] - a.loc[shared],
    }
    result = []
    for scope, tab in sets.items():
        tab = tab.reset_index()
        for subset, subsetdf in {
            "all": tab,
            "forward": tab[tab.direction == "forward"],
            "backward": tab[tab.direction == "backward"],
            "herbal": tab[tab.section == "H"],
            "rest": tab[tab.section != "H"],
            "A": tab[tab.group == "A"],
            "B": tab[tab.group == "B"],
            "recipes": tab[tab.section == "S"],
            "baths": tab[tab.section == "B"],
            "pharma": tab[tab.section == "P"],
        }.items():
            if subsetdf.sheet.nunique() >= 3:
                result.append(contrast(name, subsetdf, scope, subset))
    return result


if __name__ == "__main__":
    df = pd.DataFrame([r for name in P.F.READINGS for r in calc(name)])
    df.to_csv(P.OUT / "halves.csv", index=False)
    print(
        df[
            (
                df.scope.isin(["sheet", "other"])
                & (df.subset.isin(["all", "herbal", "rest", "forward", "backward"]))
            )
            | ((df.subset == "all") & (df.scope == "sheet_benefit"))
        ]
        .round(5)
        .to_string(index=False)
    )
    perm = pd.DataFrame(
        [
            dict(
                reading=name, **shuffle(pd.read_csv(P.OUT / f"cross_{name}.csv"), scope)
            )
            for name in P.F.READINGS
            for scope in ("sheet", "all")
        ]
    )
    perm.to_csv(P.OUT / "swaps.csv", index=False)
    print(perm.to_string(index=False))

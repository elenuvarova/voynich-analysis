"""Aggregate matching real/synthetic pages. Bootstrap whole sheets with fixed training."""

import sys
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine as E
from score import FIELDS

PRIMARY = (
    "order",
    "inner",
    "gap",
    "seen",
    "unknown",
    "gain",
    "rep1",
    "step",
    "near1",
    "anynear",
)
GROUPS = ("AB", "A", "B", "fold0", "fold1", "fold2")


def metrics(raw):
    x = dict(zip(FIELDS, np.moveaxis(raw, -1, 0), strict=True))
    assert np.min(x["trials"]) > 0
    v = {
        "order": 100 * x["right"] / x["trials"],
        "inner": 100 * x["inner"] / x["paired"],
        "cross": 100 * x["cross"] / x["paired"],
        "seen": 100 * x["seen"] / x["after"],
        "unknown": 100 * x["unknown"] / x["target"],
        "basehit": 100 * x["basehit"] / x["eligible"],
        "pagehit": 100 * x["pagehit"] / x["eligible"],
        "core_rep1": 1000 * x["core_same"] / x["core_n"],
        "core_near1": 1000 * x["core_near"] / x["core_n"],
        "anynear": 1000 * x["anynear"] / x["pairs"],
        "anysame": 1000 * x["anysame"] / x["pairs"],
        "types": 100 * x["forms"] / x["horizon"],
        "single": 100 * x["once"] / x["forms"],
        "last_m": 100 * x["last_m"] / x["linecount"],
        "first_q": 100 * x["first_q"] / x["linecount"],
    }
    for k in ("1", "2", "10", "30"):
        v["rep" + k] = 1000 * x["same" + k] / x["n" + k]
        v["near" + k] = 1000 * x["near" + k] / x["n" + k]
    v["gap"] = v["inner"] - v["cross"]
    v["step"] = v["rep2"] - v["rep1"]
    v["gain"] = v["pagehit"] - v["basehit"]
    return v


def load(name, check=True):
    df = pd.concat(
        [pd.read_csv(E.OUT / f"metrics_{name}_{f}.csv.gz") for f in range(3)],
        ignore_index=True,
    )
    if check:
        with (
            (E.OUT / f"metrics_audit_{name}.txt").open("w") as stream,
            redirect_stdout(stream),
        ):
            print(df.shape, df.head().to_string(index=False))
            df.info()
            print(df.describe(include="all").T.to_string())
            print(
                "Nulls",
                df.isna().sum().sum(),
                "duplicate keys",
                df.duplicated(["mode", "rep", "pid"]).sum(),
            )
            print(df.groupby(["mode", "group"]).size())
    assert not df.isna().any().any() and not df.duplicated(["mode", "rep", "pid"]).any()
    assert (df[FIELDS] >= 0).all().all() and (df.seen <= df.after).all()
    real = df.loc[df["mode"] == "real"]
    assert (
        real["sheet"].nunique() == 48
        and real.groupby("sheet").group.nunique().max() == 1
    )
    assert real.groupby("sheet").fold.nunique().max() == 1
    assert set(df["mode"]) == {"real", *E.experiments(name)}
    for mode, n in E.experiments(name).items():
        sub = df[df["mode"] == mode]
        assert sub.rep.nunique() == n and sub.rep.min() == 0 and sub.rep.max() == n - 1
        assert len(sub) == n * len(real) and set(sub.pid) == set(real.pid)
    assert (
        df.groupby("pid")[
            [
                "group",
                "fold",
                "sheet",
                "horizon",
                "target",
                "eligible",
                "n1",
                "n2",
                "after",
            ]
        ]
        .nunique()
        .max()
        .max()
        == 1
    )
    return df


def sample(meta):
    rng = np.random.default_rng(20261214)
    draws = []
    for g in "AB":
        n = (meta["group"] == g).sum()
        if n:
            draws.append(rng.multinomial(n, [1 / n] * n, 20000))
    return np.concatenate(draws, axis=1).astype(float)


def check_original(name, group, values):
    for filename, tag, columns in [
        ("exchange_" + name + "_main", "order", {"order": "edge_acc"}),
        (
            "robust_" + name,
            "contrast",
            {"inner": "inner_acc", "cross": "cross_acc", "gap": "gap"},
        ),
        ("novel_" + name, "all", {"seen": "seen"}),
        ("forecast_" + name, "word", {"unknown": "oov"}),
        (
            "forecast_" + name,
            "line",
            {"basehit": "base", "pagehit": "page", "gain": "gain"},
        ),
    ]:
        orig = E.read_old(filename)[tag]["summary"][group]["stats"]
        for a, b in columns.items():
            assert abs(values[a] - 100 * orig[b]["mean"]) < 1e-8, (
                name,
                group,
                a,
                values[a],
                orig[b],
            )


def subset(df, g):
    if g == "AB":
        return df
    if g in ("A", "B"):
        return df[df.group == g]
    return df[df.fold == int(g[-1])]


def summarize(name, df, arms=None):
    rows = []
    for group in GROUPS:
        part = subset(df, group)
        keys = ["group", "sheet"]
        ref = (
            part[part["mode"] == "real"]
            .groupby(keys, as_index=False)[FIELDS]
            .sum()
            .sort_values(keys)
        )
        real = ref[FIELDS].values
        truth = metrics(real.sum(axis=0))
        if group in ("AB", "A", "B"):
            check_original(name, group, truth)
            boot = sample(ref)
            original = metrics(boot @ real)
        for mode, n in (arms or E.experiments(name)).items():
            means = (
                part[part["mode"] == mode]
                .groupby(["rep", *keys], as_index=False)[FIELDS]
                .sum()
                .sort_values(["rep", *keys])
            )
            assert len(means) == n * len(real)
            raw = means[FIELDS].values.reshape(n, len(real), len(FIELDS))
            sims = metrics(raw.sum(axis=1))
            pred = metrics(raw.mean(axis=0).sum(axis=0))
            do_boot = group in ("A", "B", "AB") and (group == "AB" or mode == "full")
            if do_boot:
                generated = metrics(boot @ raw.mean(axis=0))
            for k, actual in truth.items():
                lo, hi = np.quantile(sims[k], [0.025, 0.975])
                avg = sims[k].mean()
                z = {
                    "reading": name,
                    "group": group,
                    "mode": mode,
                    "measure": k,
                    "primary": k in PRIMARY,
                    "books": n,
                    "real": actual,
                    "model": avg,
                    "pooled": pred[k],
                    "low": lo,
                    "high": hi,
                    "gap": actual - avg,
                    "outside": actual < lo or actual > hi,
                }
                if do_boot:
                    delta = original[k] - generated[k]
                    z["dlo"], z["dhi"] = np.quantile(delta, [0.0025, 0.9975])
                    z["dlo95"], z["dhi95"] = np.quantile(delta, [0.025, 0.975])
                rows.append(z)
    return rows


def certify(df):
    df["robust"] = False
    sub = df[(df.group == "AB") & (df["mode"] == "full")].set_index(
        ["reading", "measure"]
    )
    for k in PRIMARY:
        z = sub.loc[("ZL", k)]
        same = all(z.gap * sub.loc[(a, k)].gap > 0 for a in ("RF", "IT"))
        if z.outside and same and z.dlo * z.dhi > 0 and z.gap * z.dlo > 0:
            df.loc[
                (df.reading == "ZL")
                & (df.group == "AB")
                & (df["mode"] == "full")
                & (df.measure == k),
                "robust",
            ] = True
    return df


def run():
    rows = []
    for name in E.READINGS:
        df = load(name)
        rows += summarize(name, df)
        print(name, len(df), flush=True)
    result = certify(pd.DataFrame(rows))
    result.to_csv(E.OUT / "results.csv", index=False)
    main = result[
        (result.group == "AB") & (result["mode"] == "full") & (result.reading == "ZL")
    ]
    print(
        main[["measure", "real", "model", "low", "high", "gap", "dlo", "dhi", "robust"]]
        .round(3)
        .to_string(index=False)
    )
    primary = main.set_index("measure").loc[list(PRIMARY)].reset_index()
    primary.to_csv(E.OUT / "primary.csv", index=False)
    print("robust", primary.robust.sum())
    print(
        result[(result.group == "AB") & (result.reading == "ZL")]
        .pivot(index="measure", columns="mode", values="model")
        .round(3)
        .to_string()
    )


if __name__ == "__main__":
    run()

"""Summarise matched choices, accounting for shared folios and shared spellings."""

import sys
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data_pairs as D
from transfer import MODES

VALUES = ["bits0", "bits1", "bits2", "acc0", "acc1", "acc2", "direct", "beyond"]
INDEX = ["group", "sheet", "fold", "pid", "x", "y"]


def load(name, mode):
    d = pd.read_csv(D.OUT / f"positions_{name}_{mode}.csv.gz", keep_default_na=False)
    ident = ["rule", "pid", "x", "y", "j1", "t1", "j2", "t2"]
    if mode == "main":
        with (D.OUT / f"audit_{name}.txt").open("w") as stream, redirect_stdout(stream):
            print(d.shape)
            print(d.head().to_string(index=False))
            d.info()
            print(d.describe(include="all").T.to_string())
            print(
                "Nulls",
                d.isna().sum().sum(),
                "duplicate keys",
                d.duplicated(ident).sum(),
            )
            print(d.groupby(["rule", "group"]).size())
    assert not d.duplicated(ident).any() and not d.isna().any().any()
    assert d.same.dtype == bool and (d.j1 != d.j2).all() and (d.x != d.y).all()
    assert np.allclose(d.groupby(["pid", "rule", "x", "y"]).weight.sum(), 1)
    assert np.allclose(d.bits2 - d.bits1, d.beyond) and np.allclose(
        d.bits1 - d.bits0, d.direct
    )
    assert d.groupby(["sheet"]).fold.nunique().max() == 1
    return d


def collapsed(d):
    cells = d.groupby(INDEX, as_index=False)[VALUES + ["weight"]].mean()
    cells["n"] = np.rint(1 / cells.weight).astype(int)
    return cells


def intervals(cells, measure, draws=20000):
    alpha = 0.05 / (8 if measure == "beyond" else 3)
    rng = np.random.default_rng(20261214)
    sids, sheets = pd.factorize(
        pd.MultiIndex.from_frame(cells[["group", "sheet"]]), sort=True
    )
    ids, bases = pd.factorize(pd.MultiIndex.from_frame(cells[["x", "y"]]), sort=True)
    n, m = len(sheets), len(bases)
    na = sum(t[0] == "A" for t in sheets)
    w = np.concatenate(
        [rng.multinomial(t, [1 / t] * t, draws) for t in [na, n - na] if t], axis=1
    ).astype(float)
    v = rng.multinomial(m, [1 / m] * m, draws).astype(float)
    num = np.zeros((n, m))
    den = np.zeros_like(num)
    np.add.at(num, (sids, ids), cells[measure].values)
    np.add.at(den, (sids, ids), 1)

    def rates(a):
        return w @ a.sum(axis=1), v @ a.sum(axis=0), ((w @ a) * v).sum(axis=1)

    result = {}
    for tag, a, b in zip(("sheet", "base", "both"), rates(num), rates(den)):
        assert np.min(b) > 0
        z = a / b
        result[tag + "_lo"], result[tag + "_hi"] = np.quantile(
            z, [alpha / 2, 1 - alpha / 2]
        )
        result[tag + "_l95"], result[tag + "_h95"] = np.quantile(z, [0.025, 0.975])
    leave = (num.sum() - num.sum(axis=0)) / (den.sum() - den.sum(axis=0))
    result["drop_min"], result["drop_max"] = leave.min(), leave.max()
    return result


def estimate(name, mode, d):
    for k in D.RULES:
        by = d[d.rule == k]
        original = collapsed(by)
        for group in (
            "AB",
            "A",
            "B",
            "fold0",
            "fold1",
            "fold2",
            "matched",
            "bybase",
            "bychoice",
        ):
            c = original
            if group == "matched":
                c = collapsed(by[by.same])
            if group in ("A", "B"):
                c = c[c.group == group]
            if group.startswith("fold"):
                c = c[c.fold == int(group[-1])]
            if c.empty:
                continue
            base = c.groupby(["x", "y"])
            z = {
                "reading": name,
                "mode": mode,
                "rule": k,
                "group": group,
                "choices": c.n.sum(),
                "cells": len(c),
                "bases": base.ngroups,
                "pages": c.pid.nunique(),
                "sheets": c.sheet.nunique(),
            }
            weights = np.ones(len(c))
            if group == "bychoice":
                weights = c.n.values
            if group == "bybase":
                weights = 1 / base.pid.transform("size").values
            z.update(
                dict(zip(VALUES, np.average(c[VALUES].values, axis=0, weights=weights)))
            )
            if mode == "main" and group == "AB":
                for metric in ("beyond", "direct"):
                    if metric == "direct" and k not in D.SIDE:
                        continue
                    vals = intervals(c, metric)
                    z.update({metric + "_" + u: a for u, a in vals.items()})
            yield z


def select(df):
    result = []
    t = df.set_index(["reading", "mode", "rule", "group"])
    for k in D.RULES:
        row = t.loc[("ZL", "main", k, "AB")]
        for m in ["direct", "beyond"] if k in D.SIDE else ["beyond"]:
            s = {
                "rule": k,
                "effect": m,
                "pairs": row.bases,
                "cells": row.cells,
                "choices": row.choices,
                "sheets": row.sheets,
                "pages": row.pages,
                "gain": row[m],
            }
            for metric in (
                "sheet_lo",
                "sheet_hi",
                "base_lo",
                "base_hi",
                "both_lo",
                "both_hi",
                "both_l95",
                "both_h95",
                "drop_min",
                "drop_max",
            ):
                s[metric] = row[m + "_" + metric]
            j = int(m == "beyond")
            s["before"] = 100 * row["acc" + str(j)]
            s["after"] = 100 * row["acc" + str(j + 1)]
            for reading in D.NAMES[1:]:
                s[reading] = t.loc[(reading, "main", k, "AB"), m]
            for mode in MODES[1:]:
                s[mode] = t.loc[("ZL", mode, k, "AB"), m]
            for g in (
                "A",
                "B",
                "matched",
                "bybase",
                "bychoice",
                "fold0",
                "fold1",
                "fold2",
            ):
                s[g] = t.loc[("ZL", "main", k, g), m]
            s["passed"] = min(s["both_lo"], s["RF"], s["IT"]) > 0 and (
                m == "direct" or s["matched"] > 0
            )
            result.append(s)
    return pd.DataFrame(result)


def run():
    rows = []
    for name in D.NAMES:
        for mode in MODES:
            d = load(name, mode)
            rows.extend(estimate(name, mode, d))
    df = pd.DataFrame(rows)
    df.to_csv(D.OUT / "transfer.csv", index=False)
    z = select(df)
    z.to_csv(D.OUT / "primary.csv", index=False)
    print(
        z[
            [
                "rule",
                "effect",
                "before",
                "after",
                "gain",
                "both_lo",
                "both_hi",
                "matched",
                "RF",
                "IT",
                "passed",
            ]
        ]
        .round(5)
        .to_string(index=False)
    )
    print(
        z[
            [
                "rule",
                "effect",
                "A",
                "B",
                "clear",
                "glyph",
                "cross",
                "bybase",
                "drop_min",
                "fold0",
                "fold1",
                "fold2",
            ]
        ]
        .round(4)
        .to_string(index=False)
    )


if __name__ == "__main__":
    run()

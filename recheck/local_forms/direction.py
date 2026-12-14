"""Measure excess and direction relative to exact expectations conditional on the page."""

import sys
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frames as F

VALS = [
    "n",
    "left",
    "right",
    "null_l",
    "null_r",
    "movable",
    "informative",
    "only_l",
    "only_r",
    "both",
]
BANDS = {d: f"{a}-{b}" for a, b in F.BANDS for d in range(a, b + 1)}


def details(fr):
    ws = fr.words
    for i in fr.target:
        y = ws[i]
        cached = {}
        for d, a, b in fr.pairs(i, 80 if fr.mode == "main" else 8):
            left = F.related(y, ws[a])
            right = F.related(y, ws[b])
            for j in (a, b):
                if fr.key[j] not in cached:
                    cached[fr.key[j]] = fr.mean(j, y)
            l, r = (cached[fr.key[j]] for j in (a, b))
            var = 0 < l < 1 or 0 < r < 1
            mov = any(len(fr.count[fr.key[j]]) >= 2 for j in (a, b))
            yield (
                i,
                d,
                a,
                b,
                (
                    1,
                    int(left),
                    int(right),
                    l,
                    r,
                    int(mov),
                    int(var),
                    int(left and not right),
                    int(right and not left),
                    int(left and right),
                ),
            )


def calculate(fr, export=False):
    totals = {"1-8": np.zeros(len(VALS))}
    if fr.mode == "main":
        totals.update({f"{a}-{b}": np.zeros(len(VALS)) for a, b in F.BANDS})
    data = []
    centers = set()
    for i, d, a, b, v in details(fr):
        if fr.mode == "main":
            totals[BANDS[d]] += v
        if d <= 8:
            centers.add(i)
            totals["1-8"] += v
            if export:
                data.append(
                    {
                        **F.meta(fr.p),
                        "i": i,
                        "line": fr.rows[i] + 1,
                        "word": fr.slots[i] + 1,
                        "d": d,
                        "X_left": fr.words[a],
                        "Y": fr.words[i],
                        "X_right": fr.words[b],
                        **dict(zip(VALS, v)),
                    }
                )
    rows = [
        {
            **F.meta(fr.p),
            "mode": fr.mode,
            "band": key,
            "targets": len(fr.target),
            "centers8": len(centers),
            **dict(zip(VALS, vec)),
        }
        for key, vec in totals.items()
    ]
    return rows, data


def metrics(x):
    v = dict(zip(VALS, np.moveaxis(x, -1, 0), strict=True))
    t = 1000 / v["n"]
    l = (v["left"] - v["null_l"]) * t
    r = (v["right"] - v["null_r"]) * t
    return {
        "direction": l - r,
        "excess": (l + r) / 2,
        "excess_l": l,
        "excess_r": r,
        "raw": (v["left"] - v["right"]) * t,
    }


def summarize(df):
    for (m, band), part in df.groupby(["mode", "band"]):
        groups = ["AB", "A", "B"] + (
            ["fold0", "fold1", "fold2"] if band == "1-8" and m == "main" else []
        )
        for group in groups:
            sub = (
                part[part.fold == int(group[-1])]
                if group.startswith("fold")
                else part[part.group.isin(list(group))]
            )
            counts = sub.groupby(["group", "sheet"], as_index=False)[VALS].sum()
            x = counts[VALS].values
            if x[:, 0].sum() == 0:
                continue
            total = x.sum(axis=0)
            z = {
                "mode": m,
                "band": band,
                "group": group,
                "targets": sub.targets.sum(),
                "centers8": sub.centers8.sum(),
                "pages": int((sub.n > 0).sum()),
                "sheets": int((counts.n > 0).sum()),
                **dict(zip(VALS, total)),
                **metrics(total),
            }
            boot = F.bootstrap(counts) @ x
            scores = metrics(boot[boot[:, 0] > 0])
            for k, v in scores.items():
                z[k + "_lo"], z[k + "_hi"] = np.quantile(v, [0.0125, 0.9875])
                z[k + "_lo95"], z[k + "_hi95"] = np.quantile(v, [0.025, 0.975])
            yield z


def audit(name, df):
    with (F.OUT / f"positions_{name}.txt").open("w") as stream, redirect_stdout(stream):
        print(df.shape)
        print(df.head().to_string(index=False))
        df.info()
        print(df.describe(include="all").T.to_string())
        print(
            "Nulls",
            df.isna().sum().sum(),
            "duplicate triples",
            df.duplicated(["pid", "i", "d"]).sum(),
        )
        print(df.groupby(["group", "fold"]).size())
    assert not df.duplicated(["pid", "i", "d"]).any() and not df.isna().any().any()
    assert ((df.left == df.only_l + df.both) & (df.right == df.only_r + df.both)).all()
    assert (
        (df.null_l >= 0) & (df.null_l <= 1) & (df.null_r >= 0) & (df.null_r <= 1)
    ).all()


def run(name):
    blocks = F.split(name)
    rows = []
    data = []
    for f, test in blocks.items():
        train = F.training(blocks, f)
        assert {p["sheet"] for p in test}.isdisjoint(p["sheet"] for p in train)
        ref = F.lexicon(train)
        for p in test:
            for mode in F.MODES:
                fr = F.Frame(p, ref, mode)
                entries, triples = calculate(fr, mode == "main")
                if mode == "main":
                    back, _ = calculate(F.Frame(fr.reversed(), ref))
                    for r, s in zip(entries, back, strict=True):
                        for x, y in (
                            ("n", "n"),
                            ("left", "right"),
                            ("right", "left"),
                            ("null_l", "null_r"),
                            ("null_r", "null_l"),
                        ):
                            assert abs(r[x] - s[y]) < 1e-8
                rows.extend(entries)
                data.extend(triples)
    raw = pd.DataFrame(data)
    audit(name, raw)
    raw.to_csv(
        F.OUT / f"triples_{name}.csv.gz",
        index=False,
        compression={"method": "gzip", "mtime": 0},
    )
    df = pd.DataFrame(rows)
    df.to_csv(F.OUT / f"pagecounts_{name}.csv", index=False)
    tab = pd.DataFrame(summarize(df))
    tab.insert(0, "reading", name)
    main = tab[
        (tab.band == "1-8") & (tab["mode"] == "main") & (tab.group == "AB")
    ].iloc[0]
    assert main.n == len(raw) == {"ZL": 7890, "RF": 6568, "IT": 8264}[name]
    print(
        name,
        main[
            [
                "targets",
                "centers8",
                "n",
                "left",
                "right",
                "null_l",
                "null_r",
                "direction",
                "direction_lo",
                "direction_hi",
                "excess",
                "excess_lo",
                "excess_hi",
            ]
        ].to_dict(),
        flush=True,
    )
    return tab


if __name__ == "__main__":
    d = pd.concat([run(n) for n in F.READINGS], ignore_index=True)
    d.to_csv(F.OUT / "direction.csv", index=False)

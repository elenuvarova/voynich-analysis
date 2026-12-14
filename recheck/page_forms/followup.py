"""Common-size contrasts, paragraph and singleton sensitivity, and artificial shifts."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import halves as H
from pairs import OUT, F


def compare(name):
    t = (
        pd.read_csv(OUT / f"extra_{name}.csv.gz")
        .sort_values(["pid", "donor", "i"])
        .reset_index(drop=True)
    )
    z = (
        pd.read_csv(OUT / f"pairs_{name}.csv.gz")
        .sort_values(["pid", "donor", "i"])
        .reset_index(drop=True)
    )
    assert t[["pid", "donor", "i"]].equals(z[["pid", "donor", "i"]])
    t["initial"] = z.gain
    t["near"] = z.near
    assert t.groupby(["pid", "i"]).k_common.nunique().max() == 1
    within = t[t.link == "sheet"]
    keep = within.dropna(subset=["paragraph"])
    rows = []
    for scope, group, val in [
        ("single", within[within.single == 1], "initial"),
        ("eligible_par", keep, "initial"),
        ("paragraph", keep, "paragraph"),
        ("paragraph_single", keep[keep.single == 1], "paragraph"),
        ("lost_sources", keep[keep.removed > 0], "paragraph"),
        ("intact", keep[keep.removed == 0], "paragraph"),
    ]:
        g = group.groupby(H.KEY, as_index=False)[
            [val, "near_par" if val == "paragraph" else "near"]
        ].mean()
        g.columns = H.KEY + ["gain", "near"]
        if len(g):
            rows.append(H.contrast(name, g, scope, "all"))
    for scope, other in (
        ("common", t[t.link == "other"]),
        ("quire", t[(t.link == "other") & (t.quire == 1)]),
    ):
        left = within.groupby(H.KEY)[["common", "near"]].mean()
        right = other.groupby(H.KEY)[["common", "near"]].mean()
        idx = left.index.intersection(right.index)
        for k, r in [
            ("own_sheet", left.loc[idx]),
            ("own_other", right.loc[idx]),
            ("sheet_other", right.loc[idx] - left.loc[idx]),
        ]:
            frame = r.reset_index().rename(columns={"common": "gain"})
            for tag, w in (
                ("all", frame),
                ("herbal", frame[frame.section == "H"]),
                ("rest", frame[frame.section != "H"]),
            ):
                if w.sheet.nunique() >= 3:
                    rows.append(H.contrast(name, w, scope + "_" + k, tag))
    return rows


if __name__ == "__main__":
    df = pd.DataFrame([r for name in F.READINGS for r in compare(name)])
    df.to_csv(OUT / "followup.csv", index=False)
    print(df[df.subset == "all"].iloc[:, :9].round(5).to_string(index=False))
    shifts = []
    for name in F.READINGS:
        v = pd.read_csv(OUT / f"permutations_{name}.csv.gz").slope.values[1:]
        threshold = np.quantile(v, 0.975)
        for gain in [0, 0.01, 0.025, 0.05, 0.06, 0.075, 0.1, 0.25]:
            shifts.append(
                {
                    "reading": name,
                    "shift": gain,
                    "threshold": threshold,
                    "fraction": (v + gain > threshold).mean(),
                }
            )
    pd.DataFrame(shifts).to_csv(OUT / "sensitivity.csv", index=False)

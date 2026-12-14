"""Crossed sheet × spelling resampling. Other rows and pair profiles are descriptive."""

import functools
import operator
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

import decompose as dec
from common import OUT, F, words
from pairs import DIST


def interval(t, fields, reps):
    sheet = pd.factorize(t.group + "_" + t.sheet, sort=True)[0]
    form = pd.factorize(t.word, sort=True)[0]
    ns = t.sheet.nunique()
    na = t[t.group == "A"].sheet.nunique()
    nf = t.word.nunique()
    assert ns == max(sheet) + 1
    rng = np.random.default_rng(20261214)
    out = []
    values = t[fields].values
    for start in range(0, reps, 250):
        size = min(250, reps - start)
        x = np.concatenate(
            [rng.multinomial(n, [1 / n] * n, size) for n in (na, ns - na) if n], axis=1
        )
        y = rng.multinomial(nf, [1 / nf] * nf, size)
        w = (x[:, sheet] * y[:, form]).astype(float)
        w = w[w.sum(axis=1) > 0]
        out.append((w @ values) / w.sum(axis=1)[:, None])
    return np.quantile(
        np.concatenate(out), [0.05 / 6, 1 - 0.05 / 6, 0.025, 0.975], axis=0
    )


def estimates(df, contrasts, meta):
    fields = list(contrasts)
    table = words(
        df,
        fields
        + list(dict.fromkeys(z + "_hit" for pair in contrasts.values() for z in pair)),
    )
    q = interval(table, fields, 20000)
    out = []
    for i, (tag, (a, b)) in enumerate(contrasts.items()):
        avg = table[tag].mean()
        sh = table.groupby("sheet")[tag].agg(["sum", "size"])
        leave = (table[tag].sum() - sh["sum"]) / (len(table) - sh["size"])
        out.append(
            dict(
                **meta,
                metric=tag,
                n=len(table),
                positions=len(df),
                types=table.word.nunique(),
                sheets=len(sh),
                gain=avg,
                lo=q[0, i],
                hi=q[1, i],
                lo95=q[2, i],
                hi95=q[3, i],
                before=table[b + "_hit"].mean(),
                after=table[a + "_hit"].mean(),
                min_drop=leave.min(),
                max_drop=leave.max(),
            )
        )
    return out


def subsets(df, meta):
    left = df.left != ""
    right = df.right != ""
    assert (left | right).all()
    repeat = (df.glyph == df.left) | (df.glyph == df.right)
    d = meta["distance"]

    def different(r):
        w = F.gl(r.word)
        j = r["index"] - 1
        return all(
            len(set(w[min(j, t) : max(j, t) + 1])) == d + 1
            for t in (j - d, j + d)
            if meta["cut"] <= t < len(w) - meta["cut"]
        )

    keep = df.apply(different, axis=1)
    common = df.glyph.value_counts().index[0]
    fields = ["pair_gain", "joint_gain", "base_hit", "pair_hit", "joint_hit"]
    cases = {
        "A": df[df.group == "A"],
        "B": df[df.group == "B"],
        "left_only": df[left & ~right],
        "right_only": df[right & ~left],
        "both": df[left & right],
        "distinct": df[keep],
        "diff_pair": df[~repeat],
        "repeat": df[repeat],
        "no_common_pair": df[~df[["left", "right", "glyph"]].eq(common).any(axis=1)],
        "no_common_partner": df[~df[["left", "right"]].eq(common).any(axis=1)],
        "common_partner": df[df[["left", "right"]].eq(common).any(axis=1)],
    }
    for v in range(3):
        cases[f"fold{v}"] = df[df.fold == v]
    for v, block in df.groupby("length"):
        cases[f"n{v}"] = block
    out = []
    for label, block in list(cases.items()) + [("unique", df)]:
        if block.empty:
            continue
        table = words(block, fields)
        if label == "unique":
            table = table.groupby("word", as_index=False)[fields].mean()
        out.append(
            dict(
                **meta,
                subset=label,
                common=common,
                n=len(table),
                positions=len(block),
                types=table.word.nunique(),
                **table[fields].mean().to_dict(),
            )
        )
    return out


def motifs(df, name):
    # Exclusive one-sided cases avoid assigning a gain to either of two partners.
    s = df[(df.left == "") | (df.right == "")].copy()
    s["direction"] = np.where(s.left == "", "right", "left")
    s["partner"] = s.left + s.right
    s["middle"] = [
        F.gl(w)[i - 2 if a else i]
        for w, i, a in zip(s.word, s["index"], s.left, strict=True)
    ]
    rows = []
    for (direction, x, y), t in s.groupby(["direction", "partner", "glyph"]):
        a, b = (x, y) if direction == "left" else (y, x)
        rows.append(
            {
                "reading": name,
                "direction": direction,
                "partner": x,
                "target": y,
                "pattern": f"{a} · {b}",
                "n": len(t),
                "types": t.word.nunique(),
                "sheets": t.sheet.nunique(),
                "bridges": t.middle.nunique(),
                "most": t.middle.value_counts().index[0],
                "most_count": t.middle.value_counts().iloc[0],
                "mean": t.pair_gain.mean(),
                "total": t.pair_gain.sum(),
                "joint": t.joint_gain.mean(),
                "example": t.word.iloc[0],
            }
        )
    return rows


def run(name):
    old = pd.read_csv(OUT / f"windows_{name}.csv.gz", keep_default_na=False)
    vals = estimates(old, dec.DIFF, {"reading": name, "cut": 0, "distance": 0})
    sub = []
    motifs_out = []
    for k in DIST:
        for d in DIST[k]:
            df = pd.read_csv(OUT / f"test_{name}_{k}_{d}.csv.gz", keep_default_na=False)
            meta = {"reading": name, "cut": k, "distance": d}
            comp = {
                "pair_gain": ("pair", "base"),
                "joint_gain": ("joint", "base"),
                "extra": ("joint", "pair"),
            }
            vals.extend(estimates(df, comp, meta))
            sub.extend(subsets(df, meta))
            if k == 2 and d == 2:
                motifs_out.extend(motifs(df, name))
    return vals, sub, motifs_out


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(run, F.READINGS))
    for label, blocks in zip(
        ["comparison", "subgroups", "motifs"], zip(*results, strict=True), strict=True
    ):
        t = pd.DataFrame(functools.reduce(operator.iadd, blocks, []))
        t.to_csv(OUT / f"{label}.csv", index=False)
        if label == "comparison":
            print(t[t.reading == "ZL"].round(5).to_string(index=False))

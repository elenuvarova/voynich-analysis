"""Exploratory localisation of ch-/sh- vs the following q; condition on one or both spellings."""

import itertools
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import hypergeom

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data_pairs as D

REPS = 5000


def records(pp):
    for p in pp:
        for j, (line, seps) in enumerate(zip(p["lines"], p["seps"])):
            n = len(line)
            for i in range(1, n - 1):
                u, v = line[i : i + 2]
                if not u.startswith(("ch", "sh")) or len(u) < 3:
                    continue
                q = v.startswith("q")
                right = v[1:] if q else v
                ok = right.startswith("o") and len(right) >= 3 and i + 1 < n - 1
                yield {
                    "pid": p["pid"],
                    "sheet": p["sheet"],
                    "group": p["lang"],
                    "section": p["section"],
                    "fold": p["fold"],
                    "j": j,
                    "t": i,
                    "u": u,
                    "v": v,
                    "end": u[-1],
                    "end2": u[-2:],
                    "pre": line[i - 1][-1],
                    "leftbase": u[2:],
                    "rightbase": right,
                    "sh": int(u[0] == "s"),
                    "q": int(q),
                    "ok": ok,
                    "center": 1 < i < n - 2,
                    "quarter": i * 4 // n,
                    "n": n,
                    "para": int(p["starts"][j]),
                    "clear": seps[i] == seps[i + 1] == ".",
                    "clear_pair": i + 2 < n
                    and seps[i] == seps[i + 1] == seps[i + 2] == ".",
                    **{
                        f"q{k}": int(line[i + k].startswith("q"))
                        if 0 <= i + k < n
                        else -1
                        for k in (-2, -1, 1, 2)
                    },
                }


def draws(d):
    idx, keys = pd.factorize(pd.MultiIndex.from_frame(d[["group", "sheet"]]), sort=True)
    na = sum(z[0] == "A" for z in keys)
    rng = np.random.default_rng(20261214)
    b = np.concatenate(
        [rng.multinomial(n, [1 / n] * n, REPS) for n in (na, len(keys) - na) if n],
        axis=1,
    )
    return idx, b


def rates(table):
    a, b, c, d = np.moveaxis(table, -1, 0)
    n = a + b + c + d
    u = np.sum((d * a - c * b) / np.maximum(n, 1), axis=-1)
    v = np.sum(((c + d) * (a + b)) / np.maximum(n, 1), axis=-1)
    return 100 * u / np.maximum(v, 1e-12)


def conditional(d, cols, signal):
    assert set(d[signal].unique()) <= {0, 1}
    ids, keys = pd.factorize(pd.MultiIndex.from_frame(d[cols]), sort=True)
    idx = ids * 4 + d.sh.to_numpy() * 2 + d[signal].to_numpy()
    table = np.bincount(idx, minlength=4 * len(keys)).reshape(-1, 4)
    a, b, c, e = table.T
    changes = ((a + b) > 0) & ((c + e) > 0)
    both = changes & ((b + e) > 0) & ((a + c) > 0)
    informative = table[both]
    base = 0
    pmf = np.array([1.0])
    expected = 0
    for A, B, C, Q in informative:
        n = A + B + C + Q
        y = C + Q
        x = B + Q
        lo, hi = max(x + y - n, 0), min(x, y)
        probs = hypergeom.pmf(np.arange(lo, hi + 1), n, x, y)
        assert abs(probs.sum() - 1) < 1e-10
        pmf = np.convolve(pmf, probs)
        base += lo
        expected += x * y / n
    obs = int(informative[:, 3].sum())
    assert (
        abs(pmf.sum() - 1) < 1e-9
        and abs((np.arange(len(pmf)) + base) @ pmf - expected) < 1e-8
    )
    tail = min(1.0, 2 * min(np.sum(pmf[obs - base :]), np.sum(pmf[: obs - base + 1])))
    # A joint draw can contain multiple copies of a leaf; each copy carries the same evidence.
    sheet, boots = draws(d)
    if "pid" in cols:
        wt = np.zeros((boots.shape[1], 2))
        n = a + b + c + e
        one = np.zeros(len(keys), int)
        one[ids] = sheet
        assert np.all(one[ids] == sheet)
        np.add.at(wt[:, 0], one, (a * e - c * b) / n)
        np.add.at(wt[:, 1], one, (a + b) * (c + e) / n)
        delta = boots @ wt
        valid = delta[:, 1] > 0
        vals = 100 * delta[valid, 0] / delta[valid, 1]
    else:
        reps = []
        m = 4 * len(keys)
        for block in np.array_split(boots, 50):
            w = np.bincount(
                (idx[None, :] + m * np.arange(len(block))[:, None]).ravel(),
                weights=block[:, sheet].ravel(),
                minlength=len(block) * m,
            )
            reps.append(rates(w.reshape(len(block), -1, 4)))
        vals = np.concatenate(reps)
    lo, hi = np.quantile(vals, [0.025, 0.975]) if len(vals) else (np.nan, np.nan)
    return {
        "tokens": len(d),
        "ch": int((1 - d.sh).sum()),
        "sh": int(d.sh.sum()),
        "ch_pct": 100 * d[d.sh == 0][signal].mean(),
        "sh_pct": 100 * d[d.sh == 1][signal].mean(),
        "sets": len(table),
        "changing": int(changes.sum()),
        "eligible": int(table[changes].sum()),
        "informative": int(both.sum()),
        "both_n": int(informative.sum()),
        "observed": obs,
        "expected": expected,
        "tail": tail,
        "pp": rates(table),
        "lo": lo,
        "hi": hi,
        "sheets": d.sheet.nunique(),
    }


def same_line(df):
    rows = []
    for (_, j), g in df.groupby(["pid", "j"]):
        for r, t in itertools.product(
            g[g.sh == 0].itertuples(), g[g.sh == 1].itertuples()
        ):
            if abs(r.t - t.t) < 2:
                continue
            rows.append(
                {
                    "pid": r.pid,
                    "sheet": r.sheet,
                    "group": r.group,
                    "right": t.q,
                    "left": r.q,
                    "base": r.leftbase == t.leftbase,
                    "matched": r.end == t.end and r.pre == t.pre,
                    "clear": r.clear and t.clear,
                }
            )
    comparisons = pd.DataFrame(rows)
    for k in ("all", "matched", "base", "exact", "clear"):
        sub = comparisons
        if k in ("matched", "exact", "clear"):
            sub = sub[sub.matched]
        if k in ("exact", "base"):
            sub = sub[sub.base]
        if k == "clear":
            sub = sub[sub.clear]
        y = sub[(sub.right == 1) & (sub.left == 0)]
        z = sub[(sub.right == 0) & (sub.left == 1)]
        if len(y) + len(z) == 0:
            continue
        w = sub[sub.right != sub.left]
        ids, boot = draws(w)
        num = boot @ np.bincount(ids, weights=w.right.values)
        den = boot @ np.bincount(ids)
        lo, hi = np.quantile(100 * num[den > 0] / den[den > 0], [0.025, 0.975])
        yield {
            "test": k,
            "pairs": len(sub),
            "wins": len(y),
            "losses": len(z),
            "pct": len(y) * 100 / len(w),
            "lo": lo,
            "hi": hi,
            "sheets": w.sheet.nunique(),
            "pages": w.pid.nunique(),
        }


def run(name):
    df = pd.DataFrame(records(D.corpus.load(name)))
    assert not df.duplicated(["pid", "j", "t"]).any()
    df.to_csv(D.OUT / f"prefix_{name}.csv.gz", index=False)
    m = ["pid", "pre", "leftbase"]
    z = df[df.ok]
    checks = []
    for group in ("AB", "A", "B"):
        d = df[df.group.isin(list(group))]
        y = z[z.group.isin(list(group))]
        for label, sub, keys in [
            ("page", d, m),
            ("position", d, m + ["quarter"]),
            ("clear", d[d.clear], m),
            ("two", y, ["group", "section", "leftbase", "rightbase"]),
            ("lang", y, ["group", "leftbase", "rightbase"]),
            ("bothpage", y, ["pid", "leftbase", "rightbase"]),
            ("leftpage", y, ["pid", "leftbase"]),
            ("rightpage", y, ["pid", "end", "rightbase"]),
            (
                "two_clear",
                y[y.clear_pair],
                ["group", "section", "leftbase", "rightbase"],
            ),
        ]:
            if len(sub) > 0:
                checks.append(
                    {
                        "reading": name,
                        "group": group,
                        "test": label,
                        **conditional(sub, keys, "q"),
                    }
                )
        for dist in (-2, -1, 1, 2):
            checks.append(
                {
                    "reading": name,
                    "group": group,
                    "test": "lag" + str(dist),
                    **conditional(d[d.center], m, "q" + str(dist)),
                }
            )
    tab = pd.DataFrame(checks)
    tab.to_csv(D.OUT / f"context_{name}.csv", index=False)
    lines = pd.DataFrame(same_line(df))
    lines.insert(0, "reading", name)
    lines.to_csv(D.OUT / f"line_{name}.csv", index=False)
    print(
        name,
        tab[(tab.group == "AB")][
            [
                "test",
                "tokens",
                "ch_pct",
                "sh_pct",
                "eligible",
                "informative",
                "observed",
                "expected",
                "pp",
                "lo",
                "hi",
                "tail",
            ]
        ]
        .round(4)
        .to_string(index=False),
        flush=True,
    )
    print(lines.round(2).to_string(index=False), flush=True)


if __name__ == "__main__":
    for name in D.NAMES:
        run(name)

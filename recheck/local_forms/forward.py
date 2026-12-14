"""Incremental value of proximity given coverage of the page, with nested estimation."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frames as F
import predict

sys.path.insert(0, str(F.ROOT / "recheck/line_process"))
import forecast


def features(train, test):
    t = predict.features(train, test, extended=True)
    t["one"] = 1.0
    t["both"] = (t.left + t.right) / 2
    assert (t.history_n >= t.past_n).all()
    assert ((t.online <= 0) | (t.history > 0) | (t.past_n == 0)).all()
    assert np.allclose(
        t.loc[t.history_n == t.past_n, "online"],
        t.loc[t.history_n == t.past_n, "history"],
    )
    return t


def run(name):
    blocks = F.split(name)
    training = {}
    for f, train in blocks.items():
        tab = features(train, F.training(blocks, f))
        for h in blocks:
            if h != f:
                training[f, h] = tab.loc[tab.fold == h]
    results = []
    coef = []
    for f, held in blocks.items():
        x, y = [k for k in blocks if k != f]
        inner = pd.concat([training[x, y], training[y, x]])
        tab = features(F.training(blocks, f), held)
        assert not inner.fold.eq(f).any()
        for target, cols in {
            "recent": ["one", "online"],
            "all_past": ["one", "history"],
            "recency_mix": ["one", "history", "online"],
            "page_control": ["one", "page"],
            "local_mix": ["one", "page", "both"],
        }.items():
            matched = "page" in cols
            train = inner[inner.n > 0] if matched else inner
            test = tab[tab.n > 0] if matched else tab
            b = forecast.mixture(train[cols].values)
            coef.append(
                {
                    "reading": name,
                    "fold": f,
                    "model": target,
                    "n_train": len(train),
                    "n_test": len(test),
                    **dict(zip(cols, b, strict=True)),
                }
            )
            tab.loc[test.index, target] = np.log2(test[cols].values @ b)
        tab["recent_over_all"] = tab.recency_mix - tab.all_past
        tab["all_over_recent"] = tab.recency_mix - tab.recent
        tab["local_over_page"] = tab.local_mix - tab.page_control
        results.append(tab)
    df = pd.concat(results, ignore_index=True)
    # Check order and reproduce both standalone models from the main analysis independently.
    old = pd.read_csv(F.OUT / f"forecast_{name}.csv.gz")
    assert old.pid.equals(df.pid) and old.i.equals(df.i)
    assert np.allclose(old.online_gain, df.recent, atol=2e-6)
    assert np.allclose(old.page_gain, df.page_control, atol=2e-6, equal_nan=True)
    cols = [
        "recent",
        "all_past",
        "recency_mix",
        "recent_over_all",
        "all_over_recent",
        "page_control",
        "local_mix",
        "local_over_page",
    ]
    df[F.METAS + ["i", "n", "past_n", "history_n", "online", "history"] + cols].to_csv(
        F.OUT / f"forward_{name}.csv.gz",
        index=False,
        compression={"method": "gzip", "mtime": 0},
    )
    rows = []
    for group in ("AB", "A", "B", "fold0", "fold1", "fold2"):
        sub = (
            df[df.group.isin(list(group))]
            if group in ("AB", "A", "B")
            else df[df.fold == int(group[-1])]
        )
        for k in cols:
            t = sub.dropna(subset=[k])
            blocks = t.groupby(["group", "sheet"], as_index=False)[k].agg(
                ["sum", "count"]
            )
            boot = F.bootstrap(blocks) @ blocks[["sum", "count"]].values
            lo, hi = np.quantile(boot[:, 0] / boot[:, 1], [0.025, 0.975])
            rows.append(
                {
                    "reading": name,
                    "group": group,
                    "measure": k,
                    "n": len(t),
                    "gain": t[k].mean(),
                    "lo": lo,
                    "hi": hi,
                    "positive": (t[k] > 0).sum(),
                }
            )
    return rows, coef


def influence(name):
    t = pd.read_csv(F.OUT / f"pagecounts_{name}.csv")
    t = t[(t["mode"] == "main") & (t.band == "1-8")]
    a = t.groupby(["group", "sheet"])[["n", "left", "right", "null_l", "null_r"]].sum()
    assert len(a) == 48
    b = a.apply(lambda x: x.sum() - x)
    l, r = (b.left - b.null_l) * 1000 / b.n, (b.right - b.null_r) * 1000 / b.n
    b["direction"] = l - r
    b["excess"] = (l + r) / 2
    b["reading"] = name
    return b.reset_index().rename(
        columns={"sheet": "excluded", "group": "excluded_group"}
    )


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=3) as pool:
        rows, weights = zip(*pool.map(run, F.READINGS))
    df = pd.DataFrame([x for r in rows for x in r])
    df.to_csv(F.OUT / "forward.csv", index=False)
    pd.DataFrame([x for w in weights for x in w]).fillna(0).to_csv(
        F.OUT / "mixtures.csv", index=False
    )
    leave_out = pd.concat([influence(n) for n in F.READINGS], ignore_index=True)
    leave_out.to_csv(F.OUT / "influence.csv", index=False)
    print(df[df.group == "AB"].round(5).to_string(index=False))
    print(leave_out.groupby("reading")[["direction", "excess"]].agg(["min", "max"]))

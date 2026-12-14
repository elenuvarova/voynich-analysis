"""Predict qo vs o after ch/sh. Both alternative spellings of the right-hand word are supplied."""

import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.sparse import csr_matrix, hstack
from scipy.special import expit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data_pairs as D
from analysis_utils import samples


def vector(row, mode, freq):
    numeric = {
        "const": 1.0,
        "len": row.n / 10,
        "slot": (row.t + 1) / (row.n - 1),
        "paragraph": row.para,
        "edge": int(row.t + 1 == row.n - 2),
        "second": int(row.t == 1),
    }
    cats = {
        "end": row.end,
        "group": row.group,
        "section": row.section,
        "hand": row.hand,
    }
    if mode in ("full", "short"):
        cats["end2"] = row.end2
        cats["group_end"] = row.group + row.end
    if mode in ("full", "basic"):
        numeric["count"] = math.log1p(freq[row.rightbase])
        cats["v"] = row.rightbase
    if mode == "full":
        cats["u"] = row.leftbase
    return {**numeric, **{f"{k}={v}": 1.0 for k, v in cats.items()}}


def matrix(train, test, mode):
    freq = Counter(train.rightbase)
    vocab = {}

    def transform(d, fit):
        rows = []
        cols = []
        values = []
        for i, row in enumerate(d.itertuples()):
            for k, v in vector(row, mode, freq).items():
                if fit and k not in vocab:
                    vocab[k] = len(vocab)
                if k in vocab:
                    rows.append(i)
                    cols.append(vocab[k])
                    values.append(v)
        return csr_matrix((values, (rows, cols)), shape=(len(d), len(vocab)))

    x = transform(train, True)
    y = transform(test, False)
    assert vocab["const"] == 0 and test.sheet.isin(train.sheet).sum() == 0
    return x, y


def fit(x, truth):
    # Two units of ridge curvature for each slope, unpenalised intercept.
    penalty = np.full(x.shape[1], 2.0)
    penalty[0] = 0

    def loss(b):
        z = x @ b
        return float(
            np.sum(np.logaddexp(0, z) - truth * z) + 0.5 * (penalty * b) @ b
        ), x.T @ (expit(z) - truth) + penalty * b

    r = minimize(
        loss,
        np.zeros(x.shape[1]),
        method="L-BFGS-B",
        jac=True,
        options={"ftol": 1e-14, "gtol": 1e-9, "maxiter": 500},
    )
    assert np.max(abs(r.jac)) < 0.002
    return r.x


def compare(d, fold, mode):
    train = d[d.fold != fold]
    held = d[d.fold == fold].copy()
    a, b = matrix(train, held, mode)
    before = b @ fit(a, train.q.to_numpy())
    extra = fit(
        hstack([a, train.sh.to_numpy()[:, None]], format="csr"), train.q.to_numpy()
    )
    after = b @ extra[:-1] + extra[-1] * held.sh.to_numpy()
    held["coef"] = extra[-1]
    held["prob0"] = expit(before)
    held["prob1"] = expit(after)
    held["contrast"] = expit(b @ extra[:-1] + extra[-1]) - expit(b @ extra[:-1])
    y = held.q.to_numpy()
    for key, z in enumerate([before, after]):
        held[f"loss{key}"] = (np.logaddexp(0, z) - y * z) / np.log(2)
        held[f"acc{key}"] = np.where(np.abs(z) < 1e-10, 0.5, (z > 0) == y)
    held["gain"] = held.loss0 - held.loss1
    old = set(zip(train.leftbase, train.rightbase))
    held["novel"] = [(u, v) not in old for u, v in zip(held.leftbase, held.rightbase)]
    held["model"] = mode
    return held


def summary(d):
    cols = ["q", "gain", "loss0", "loss1", "acc0", "acc1", "contrast"]
    table = d.groupby(["group", "sheet"])[cols].sum()
    n = d.groupby(["group", "sheet"]).size().to_numpy()
    na = (table.index.get_level_values(0) == "A").sum()
    b = samples(na, len(table) - na)
    z = (b @ table.to_numpy()) / (b @ n)[:, None]
    low, high = np.quantile(z, [0.025, 0.975], axis=0)
    out = {"n": len(d), "pages": d.pid.nunique(), "sheets": len(n)}
    for k, j in enumerate(cols):
        out[j] = d[j].mean()
        out[j + "_lo"] = low[k]
        out[j + "_hi"] = high[k]
    for f in range(3):
        part = d[d.fold == f]
        out[f"coef{f}"] = part.coef.mean()
        out[f"gain{f}"] = part.gain.mean()
    return out


def run(name):
    meta = {p["pid"]: p for p in D.corpus.load(name)}
    df = pd.read_csv(D.OUT / f"prefix_{name}.csv.gz", keep_default_na=False)
    df = df[df.ok].copy()
    df["hand"] = [str(meta[p]["hand"]) for p in df.pid]
    assert (df.q == (df.v.str.startswith("qo"))).all()
    assert (df.v.str.replace("^q", "", regex=True) == df.rightbase).all()
    if name == "ZL":
        assert len(df) == 2397
    values = []
    metrics = []
    for mode in ("basic", "full", "short"):
        d = pd.concat([compare(df, f, mode) for f in range(3)])
        assert sorted(d.index) == sorted(df.index)
        values.append(d)
        for tag, part in (
            ("AB", d),
            ("A", d[d.group == "A"]),
            ("B", d[d.group == "B"]),
            ("novel", d[d.novel]),
            ("clear", d[d.clear_pair]),
        ):
            metrics.append(
                {"reading": name, "model": mode, "subset": tag, **summary(part)}
            )
    pd.concat(values).to_csv(D.OUT / f"forecasts_{name}.csv.gz", index=False)
    return metrics


if __name__ == "__main__":
    result = pd.DataFrame([one for name in D.NAMES for one in run(name)])
    result.to_csv(D.OUT / "forward.csv", index=False)
    print(
        result[
            (result.subset == "AB")
            | ((result.reading == "ZL") & (result.model == "basic"))
        ][
            [
                "reading",
                "model",
                "subset",
                "n",
                "acc0",
                "acc1",
                "gain",
                "gain_lo",
                "gain_hi",
                "contrast",
                "gain0",
                "gain1",
                "gain2",
            ]
        ]
        .round(5)
        .to_string(index=False)
    )

"""Same other-bridge diagnostic on the exact same synthetic samples."""

import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import chain, product
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bridges import MODELS, NAMES, Bridge
from common import OUT, F, P, words
from synthetic import simulations


def run(job):
    mode, f = job
    blocks = F.split("ZL")
    train = F.training(blocks, f)
    tables = Bridge(train, 2)
    coef = pd.read_csv(OUT / f"weights_bridge_ZL_{f}.csv", index_col=0)
    assert list(coef.index) == NAMES and list(coef) == list(MODELS)
    out = []
    for rep, pages in simulations(mode, f, train, blocks):
        (x, ok, y, _), info = tables.samples(pages, 2)
        logits = x @ coef.values
        logits[~ok] = -np.inf
        logs = (logits - P.logsumexp(logits, axis=1, keepdims=True)) / np.log(2)
        assert np.allclose(np.exp2(logs).sum(1), 1)
        u = info.u.values
        for c, model in enumerate(MODELS):
            info[model + "_gain"] = logs[u, y[u], c] - logs[u, y[u], 0]
        fields = ["all_gain", "other_gain", "same_gain", "scaled_gain"]
        avg = words(info, fields)
        out.append(
            dict(mode=mode, fold=f, rep=rep, n=len(avg), **avg[fields].mean().to_dict())
        )
    return out


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=5) as pool:
        data = pd.DataFrame(
            chain.from_iterable(
                pool.map(run, product(("chain1", "chain2", "full"), range(3)))
            )
        )
    old = pd.read_csv(OUT / "synthetic_parts.csv")
    check = data.merge(
        old[old.distance == 2], on=["mode", "rep", "fold", "n"], validate="1:1"
    )
    assert len(check) == len(data) and np.allclose(
        check.all_gain, check.pair_gain, rtol=0, atol=1e-10
    )
    data.to_csv(OUT / "transfer_parts.csv", index=False)
    grouped = []
    for (mode, rep), g in data.groupby(["mode", "rep"]):
        assert len(g) == 3
        grouped.append(
            dict(
                mode=mode,
                rep=rep,
                n=g.n.sum(),
                **{t: np.average(g[t], weights=g.n) for t in data.columns[4:]},
            )
        )
    t = pd.DataFrame(grouped)
    t.to_csv(OUT / "transfer.csv", index=False)
    print(
        t.groupby("mode")[["n", "all_gain", "other_gain"]]
        .agg(["mean", "min", "max"])
        .round(5)
        .to_string()
    )

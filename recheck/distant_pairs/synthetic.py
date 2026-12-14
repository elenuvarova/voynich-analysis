"""Frozen out-of-sample diagnostics for independently drawn texts and earlier simulations."""

import functools
import gzip
import json
import operator
import random
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import OUT, ROOT, F, words
from controls import markov
from pairs import DIST, Tables, score, specs

REPS = 12


def second_order(train):
    transitions = defaultdict(Counter)
    for text, num in F.lexicon(train).items():
        w = ("^", "^", *F.gl(text), "$")
        for i in range(2, len(w)):
            transitions[w[i - 2 : i]][w[i]] += num
    draws = {
        k: (list(v), np.cumsum(list(v.values())).tolist())
        for k, v in transitions.items()
    }

    def draw(n, rng):
        out = []
        while len(out) < n:
            x = ["^", "^"]
            while len(x) <= 12:
                options, cum = draws[tuple(x[-2:])]
                c = rng.choices(options, cum_weights=cum)[0]
                if c == "$":
                    if F.gl("".join(x[2:])) == tuple(x[2:]):
                        out.append("".join(x[2:]))
                    break
                x.append(c)
        return out

    return draw


def simulations(mode, f, train, blocks):
    if mode == "full":
        full = {}
        with gzip.open(
            ROOT / f"data/sequential-2026-12-14/raw/ZL-{f}.jsonl.gz", "rt"
        ) as source:
            for line in source:
                name, r, pages = json.loads(line)
                if name == mode and r < REPS:
                    full[r] = pages
                if len(full) == REPS:
                    break
        assert len(full) == REPS
    else:
        func = markov if mode == "chain1" else second_order
        generators = {g: func([p for p in train if p["lang"] == g]) for g in "AB"}
    for rep in range(REPS):
        rng = random.Random(f"20261214:{mode}:{f}:{rep}")
        pages = []
        for p in blocks[f]:
            n = sum(max(0, len(line) - 2) for line in p["lines"])
            if mode == "full":
                text = [word for line in full[rep][p["pid"]] for word in line[1:-1]]
            else:
                text = generators[p["lang"]](n, rng)
            assert len(text) == n
            pages.append({**p, "lines": [["", *text, ""]]})
        yield rep, pages


def sample(job):
    mode, f = job
    blocks = F.split("ZL")
    train = F.training(blocks, f)
    tables = Tables(train, 2)
    weights = {}
    for d in DIST[2]:
        par = pd.read_csv(OUT / f"weights_ZL_2_{d}_{f}.csv", index_col=0)
        keys, models = specs(d)
        assert list(par.index) == keys and list(par) == list(models)
        weights[d] = par.values
    records = []
    for rep, pages in simulations(mode, f, train, blocks):
        for d in DIST[2]:
            df = score(*tables.samples(pages, d), weights[d])
            fields = ["pair_gain", "joint_gain", "base_hit", "joint_hit"]
            avg = words(df, fields)
            records.append(
                dict(
                    mode=mode,
                    fold=f,
                    rep=rep,
                    distance=d,
                    n=len(avg),
                    **avg[fields].mean().to_dict(),
                )
            )
    print(mode, f, len(records), flush=True)
    return records


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=5) as pool:
        data = pd.DataFrame(
            functools.reduce(
                operator.iadd,
                pool.map(sample, product(("chain1", "chain2", "full"), range(3))),
                [],
            )
        )
    data.to_csv(OUT / "synthetic_parts.csv", index=False)
    grouped = []
    for (mode, rep, d), g in data.groupby(["mode", "rep", "distance"]):
        assert len(g) == 3
        grouped.append(
            dict(
                mode=mode,
                rep=rep,
                distance=d,
                n=g.n.sum(),
                **{t: np.average(g[t], weights=g.n) for t in data.columns[5:]},
            )
        )
    t = pd.DataFrame(grouped)
    t.to_csv(OUT / "synthetic.csv", index=False)
    print(
        t.groupby(["mode", "distance"])[["n", "pair_gain", "joint_gain"]]
        .agg(["mean", "min", "max"])
        .round(5)
        .to_string()
    )

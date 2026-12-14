"""Diagnostic artificial corpora, scored using frozen predictors learned on the manuscript."""

import gzip
import json
import random
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import predict as P
from predict import OUT, A, F, slotgen

REPS = 8


def load(name, f, train):
    m = pd.read_csv(OUT / f"profile_{name}_{f}.csv")
    assert list(m) == A.LETTERS + ["skip"]
    param = np.column_stack([m.values, np.zeros(A.K)])
    weights = pd.read_csv(OUT / f"weights_{name}_{f}.csv", index_col=0)
    assert list(weights.index) == P.NAMES and list(weights) == list(P.MODELS)
    return P.Fold(train, param), weights.values


def markov(train):
    table = defaultdict(Counter)
    for word, n in F.lexicon(train).items():
        w = F.gl(word)
        for a, b in zip(("^", *w), (*w, "$"), strict=True):
            table[a][b] += n
    choices = {
        k: (list(v), np.cumsum(list(v.values())).tolist()) for k, v in table.items()
    }

    def draw(num, rng):
        out = []
        while len(out) < num:
            w = []
            last = "^"
            while last != "$" and len(w) <= 10:
                keys, cum = choices[last]
                last = rng.choices(keys, cum_weights=cum)[0]
                if last != "$":
                    w.append(last)
            if len(w) <= 10 and F.gl("".join(w)) == tuple(w):
                out.append("".join(w))
        return out

    return draw


def sample(job):
    f, mode = job
    blocks = F.split("ZL")
    train = F.training(blocks, f)
    test = blocks[f]
    fold, w = load("ZL", f, train)
    pools = {}
    for g in "AB":
        group = [p for p in train if p["lang"] == g]
        _, a, b = slotgen.fit([x for p in group for line in p["lines"] for x in line])
        pools[g] = (a, b, markov(group))
    texts = {}
    if mode == "full":
        with gzip.open(
            P.ROOT / f"data/sequential-2026-12-14/raw/ZL-{f}.jsonl.gz", "rt"
        ) as s:
            for line in s:
                kind, i, pages = json.loads(line)
                if kind == mode and i < REPS:
                    texts[i] = pages
                if len(texts) == REPS:
                    break
    results = []
    for rep in range(REPS):
        rng = random.Random(f"20261214-{f}-{mode}-{rep}")
        eligible = []
        for p in test:
            a, b, gen = pools[p["lang"]]
            n = sum(max(0, len(l) - 2) for l in p["lines"])
            if mode == "full":
                words = [x for line in texts[rep][p["pid"]] for x in line[1:-1]]
            elif mode == "independent":
                words = slotgen.gen_indep(a, n, rng)
            elif mode == "chain":
                words = slotgen.gen_chain(b, n, rng)
            else:
                words = gen(n, rng)
            assert len(words) == n
            eligible.extend(
                (p["pid"], word)
                for word in words
                if word not in fold.ref and 5 <= len(F.gl(word)) <= 10
            )
        keep = defaultdict(list)
        for pid, x in rng.sample(eligible, min(len(eligible), 500)):
            keep[pid].append(x)
        pages = [
            {**p, "lines": [["", *keep[p["pid"]], ""]]}
            for p in test
            if p["pid"] in keep
        ]
        df = P.evaluate(fold, pages, w)
        target = df.groupby(["pid", "position"])[["covered", *P.DIFF]].mean()
        assert len(target) == min(500, len(eligible))
        results.append(
            dict(
                fold=f,
                mode=mode,
                rep=rep,
                available=len(eligible),
                n=len(target),
                **target.sum().to_dict(),
            )
        )
    print(f, mode, flush=True)
    return results


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = [
            r
            for part in pool.map(
                sample,
                [
                    (f, m)
                    for f in range(3)
                    for m in ("full", "independent", "chain", "markov")
                ],
            )
            for r in part
        ]
    data = pd.DataFrame(rows)
    data.to_csv(OUT / "synthetic_folds.csv", index=False)
    t = data.groupby(["mode", "rep"])[["available", "n", "covered", *P.DIFF]].sum()
    t[["covered", *P.DIFF]] = t[["covered", *P.DIFF]].div(t.n, axis=0)
    t.to_csv(OUT / "synthetic.csv")
    print(t.groupby("mode").mean().round(5).to_string())

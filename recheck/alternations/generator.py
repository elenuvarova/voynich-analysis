"""One extra cue on the previous word, evaluated on real prefixes and fresh sequences."""

import gzip
import json
import math
import random
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import nullcontext
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data_pairs as D

sys.path.insert(1, str(D.ROOT / "recheck/sequential"))
import engine as E
import joint as J
from analysis_utils import samples


def eligible(w):
    return len(w) >= 3 and w.startswith(("ch", "sh"))


def learn(train):
    data = defaultdict(Counter)
    for p in train:
        for l in p["lines"]:
            for a, b in pairwise(l[:-1]):
                if eligible(a):
                    data[p["lang"], a[-1]][a[0], int(b[0] == "q")] += 1
    weights = {}
    for (g, k), d in data.items():
        bg = (d["c", 1] + d["s", 1] + 1) / (sum(d.values()) + 2)
        for tag in "cs":
            y = d[tag, 1]
            n = y + d[tag, 0]
            m = (y + 30 * bg) / (n + 30)
            weights[g, k, tag] = m / (1 - m) * (1 - bg) / bg
    return weights


def factor(g, w, co):
    return co.get((g, w[-1], w[0]), 1.0) if eligible(w) else 1.0


def forecast(train, test, wt, co):
    tab = J.Tables(train)
    qi = J.IDX["q"]
    assert tab.book.sheets.isdisjoint([p["sheet"] for p in test])
    for p in test:
        g = p["lang"]
        b = np.array(wt[g]["windows"])
        memory = [J.History(tab, k) for k in (None, 3, 8, 20)]
        n = active = 0
        total = loss = 0.0
        for line, start in zip(p["lines"], p["starts"]):
            keys = tab.book.info(p, len(line), start)
            prior_first = [tab.first[k] for k in [("char", g), *keys]]
            for j, w in enumerate(line):
                if 0 < j < len(line) - 1:
                    n += 1
                    prev = line[j - 1]
                    active += int(eligible(prev))
                    r = factor(g, prev, co)
                    lift = tab.r[g][J.IDX[prev[-1]]]
                    probs = tab.book.prior(g, w, keys)
                    first = prior_first.copy()
                    for ctx in memory:
                        v, q = ctx.view(w, probs[2], first[2])
                        probs.extend(v)
                        first.extend(q)
                    first = np.stack(first)
                    den = first @ lift
                    assert np.all(den > 0)
                    q_event = (first[:, qi] * lift[qi] / den) @ b
                    normal = 1 + (r - 1) * q_event
                    actual = (np.array(probs) * lift[J.IDX[w[0]]] / den) @ b
                    loss -= math.log2(actual)
                    gain = math.log2((r if w[0] == "q" else 1.0) / normal)
                    total += gain
                    assert 0 < q_event < 1 and actual * 2**gain <= 1 + 1e-10
                    if n <= 5:
                        v = first * lift[None, :] / den[:, None]
                        v[:, qi] *= r
                        assert abs((b @ v).sum() / normal - 1) < 1e-9
                for ctx in memory:
                    ctx.push(w)
        yield {
            "pid": p["pid"],
            "sheet": p["sheet"],
            "group": g,
            "fold": p["fold"],
            "n": n,
            "active": active,
            "loss": loss,
            "gain": total,
        }


def write(name, gen, shape, co, rep):
    assert "lines" not in shape and shape["edges"] is None
    g = shape["lang"]
    r = random.Random(E.seed(name, "full", rep, shape["pid"]))
    accept = random.Random(E.seed(name, "accept", rep, shape["pid"]))
    history = []
    text = []
    for n, start in zip(shape["sizes"], shape["starts"]):
        keys = gen.book.info(shape, n, start)
        line = []
        for j in range(n):
            mult = factor(g, line[-1], co) if j else 1.0
            a = line[-1][-1] if j else None
            while True:
                w = gen.token(g, a, keys, history, False, r)
                if mult == 1 or accept.random() * max(1.0, mult) < (
                    mult if w.startswith("q") else 1.0
                ):
                    break
            line.append(w)
            history.append(w)
        text.append(line)
    return text


def measure(text):
    total = Counter()
    for lines in text.values():
        local = defaultdict(lambda: [0, 0, 0, 0])
        for line in lines:
            total["pairs"] += len(line) - 1
            total["near"] += sum(D.voy.near(u, v) for u, v in pairwise(line))
            total["word"] += max(0, len(line) - 2)
            total["q"] += sum(w[0] == "q" for w in line[1:-1])
            for i in range(1, len(line) - 1):
                u = line[i]
                if not eligible(u):
                    continue
                prefix = u[0]
                for d in (1, 2):
                    if i + d >= len(line):
                        continue
                    y = int(line[i + d][0] == "q")
                    k = (u[2:], line[i - 1][-1], d)
                    local[k][int(prefix == "s") * 2 + y] += 1
                v = line[i + 1]
                rest = v[1:] if v[0] == "q" else v
                if i + 2 < len(line) and len(rest) >= 3 and rest[0] == "o":
                    total[prefix + "_n"] += 1
                    total[prefix + "_q"] += int(v[0] == "q")
        for (_, _, k), (a, b, c, d) in local.items():
            n = a + b + c + d
            total["num" + str(k)] += (a * d - b * c) / n
            total["den" + str(k)] += (a + b) * (c + d) / n
    return total


def run(job):
    name, f = job
    pp = D.corpus.load(name)
    train = [p for p in pp if p["fold"] != f]
    test = [p for p in pp if p["fold"] == f]
    co = learn(train)
    gen, held = E.model(name, f)
    assert [p["pid"] for p in test] == [p["pid"] for p in held]
    wt = gen.weights
    actual = list(forecast(train, test, wt, co))
    shapes = [E.layout(p) for p in test]
    source = E.RAW / f"{name}-{f}.jsonl.gz"
    checks = 0
    data = [
        {
            "mode": "real",
            "rep": 0,
            "fold": f,
            **measure({p["pid"]: p["lines"] for p in test}),
        }
    ]
    with gzip.open(source, "rt") if source.is_file() else nullcontext() as prior:
        for rep in range(40 if name == "ZL" else 20):
            for mode, weight in (("plain", {}), ("plus", co)):
                text = {p["pid"]: write(name, gen, p, weight, rep) for p in shapes}
                if mode == "plain" and prior is not None:
                    m, j, sample = json.loads(next(prior))
                    assert m == "full" and j == rep and text == sample
                    checks += len(text)
                data.append({"mode": mode, "rep": rep, "fold": f, **measure(text)})
    print(name, f, checks, "pages matched", flush=True)
    return name, actual, data


def summary(name, actual, records):
    d = pd.DataFrame(actual)
    d.to_csv(D.OUT / f"prefix_gain_{name}.csv", index=False)
    old = E.read_old("joint_" + name)["summary"]["AB"]
    assert abs(d.loss.sum() / d.n.sum() - old["stats"]["windows_loss"]["mean"]) < 1e-9
    assert old["n"] == d.n.sum()
    metrics = []
    for g in ("AB", "A", "B"):
        sub = d[d.group.isin(list(g))]
        a = sub.groupby(["group", "sheet"])[["n", "active", "gain"]].sum()
        na = (a.index.get_level_values(0) == "A").sum()
        boot = samples(na, len(a) - na) @ a.to_numpy()
        for col, j in (("n", 0), ("active", 1)):
            lo, hi = np.quantile(boot[:, 2] / boot[:, j], [0.025, 0.975])
            metrics.append(
                {
                    "reading": name,
                    "group": g,
                    "denominator": col,
                    "words": sub[col].sum(),
                    "total": sub.gain.sum(),
                    "gain": sub.gain.sum() / sub[col].sum(),
                    "lo": lo,
                    "hi": hi,
                }
            )
    results = pd.DataFrame(records)
    results.to_csv(D.OUT / f"generated_{name}.csv", index=False)
    agg = results.groupby(["mode", "rep"]).sum()
    a = pd.DataFrame(
        {
            "first": 100 * agg.num1 / agg.den1,
            "second": 100 * agg.num2 / agg.den2,
            "q": 100 * agg.q / agg.word,
            "diff": 100 * (agg.s_q / agg.s_n - agg.c_q / agg.c_n),
            "near": 1000 * agg.near / agg.pairs,
        }
    ).reset_index()
    orig = pd.read_csv(D.OUT / f"context_{name}.csv")
    assert (
        abs(
            a[a["mode"] == "real"]["first"].iloc[0]
            - orig[orig.test == "page"].pp.iloc[0]
        )
        < 1e-9
    )
    for mode in ("plain", "plus", "real"):
        for k in ["first", "second", "q", "diff", "near"]:
            x = a[a["mode"] == mode][k]
            yield {
                "reading": name,
                "mode": mode,
                "measure": k,
                "mean": x.mean(),
                "lo": x.quantile(0.025),
                "hi": x.quantile(0.975),
                "n": len(x),
            }
    pd.DataFrame(metrics).to_csv(D.OUT / f"gain_{name}.csv", index=False)
    print(name, metrics[:2], flush=True)


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=5) as pool:
        out = list(pool.map(run, [(n, f) for n in D.NAMES for f in range(3)]))
    rows = []
    for name in D.NAMES:
        rows.extend(
            summary(
                name,
                [p for n, a, b in out if n == name for p in a],
                [q for n, a, b in out if n == name for q in b],
            )
        )
    table = pd.DataFrame(rows)
    table.to_csv(D.OUT / "synthetic.csv", index=False)
    print(
        table.pivot(index=["reading", "mode"], columns="measure", values="mean")
        .round(3)
        .to_string()
    )

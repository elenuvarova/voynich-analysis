"""Exploratory edge modelling and two additional controls given the true page inventory."""

import csv
import gzip
import json
import random
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine as E
import score as S
import summary as R


def arms(name):
    return {k: (40 if name == "ZL" else 20) for k in ("roles", "uniform", "bag")}


def roles(gen, name, fold):
    for p in E.corpus.load(name):
        if p["fold"] == fold:
            continue
        assert p["sheet"] in gen.book.sheets
        g = p["lang"]
        for line, start in zip(p["lines"], p["starts"]):
            gen.book.count["first", g, start][line[0]] += 1
            if len(line) > 1:
                gen.book.count["last", g][line[-1]] += 1


def write_roles(gen, name, shape, rep):
    assert "lines" not in shape and shape["edges"] is None
    r = random.Random(E.seed(name, "roles", rep, shape["pid"]))
    hist = []
    result = []
    g = shape["lang"]
    for n, start in zip(shape["sizes"], shape["starts"]):
        keys = gen.book.info(shape, n, start)
        line = [gen.empirical(g, None, ("first", g, start), r)]
        hist.extend(line)
        for t in range(1, n):
            a = line[-1][-1]
            if t == n - 1:
                w = gen.empirical(g, a, ("last", g), r)
            else:
                w = gen.token(g, a, keys, hist, False, r)
            line.append(w)
            hist.append(w)
        result.append(line)
    return result


def pack(p):
    return {
        **E.layout(p, True),
        "pool": sorted(w for line in p["lines"] for w in line[1:-1]),
    }


def write_bag(gen, name, shape, mode, rep):
    r = random.Random(E.seed(name, mode, rep, shape["pid"]))
    words = shape["pool"].copy()
    lift = gen.lift[shape["lang"]]
    result = []
    assert "lines" not in shape
    for (first, last), n in zip(shape["edges"], shape["sizes"]):
        line = [first]
        for j in range(1, n - 1):
            if mode == "uniform":
                index = r.randrange(len(words))
            else:
                s = lift[line[-1][-1]]
                if j == n - 2:
                    weights = [s[w[0]] * lift[w[-1]][last[0]] for w in words]
                else:
                    weights = [s[w[0]] for w in words]
                index = E.choice(range(len(words)), weights, r)
            line.append(words.pop(index))
        if n > 1:
            line.append(last)
        result.append(line)
    assert not words
    assert shape["pool"] == sorted(w for line in result for w in line[1:-1])
    return result


def run(job):
    t0 = time.monotonic()
    name, f, quick = job
    gen, test = E.model(name, f)
    scorer = S.Scorer(gen, name, f)
    roles(gen, name, f)
    shapes = [E.layout(p) for p in test]
    supplied = [pack(p) for p in test]
    for p, q in zip(test, supplied):
        # Remove original order even when all other information is supplied.
        rev = {
            **p,
            "lines": [
                [l[0], *l[1:-1][::-1], l[-1]] if len(l) > 2 else l for l in p["lines"]
            ],
        }
        assert pack(rev) == q
    prefix = "demo-" if quick else ""
    target = E.OUT / f"{prefix}extra_{name}_{f}.csv.gz"
    temp = target.with_suffix(".tmp")
    with gzip.open(temp, "wt", encoding="utf-8", compresslevel=4, newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["mode", "rep", "pid", "sheet", "group", "fold", *S.FIELDS])
        for mode, reps in arms(name).items():
            for rep in range(2 if quick else reps):
                example = {}
                for p, q in zip(shapes, supplied):
                    pid = p["pid"]
                    lines = (
                        write_roles(gen, name, p, rep)
                        if mode == "roles"
                        else write_bag(gen, name, q, mode, rep)
                    )
                    stats = scorer.page(p, lines)
                    writer.writerow(
                        [mode, rep, pid, p["sheet"], p["lang"], f, *stats.values()]
                    )
                    if rep == 0:
                        example[pid] = lines
                if rep == 0:
                    with gzip.open(
                        E.RAW / f"{prefix}example-{mode}-{name}-{f}.json.gz", "wt"
                    ) as dest:
                        json.dump(example, dest, separators=(",", ":"))
            print(name, f, mode, rep + 1, round(time.monotonic() - t0, 1), flush=True)
    temp.replace(target)


def summarize():
    rows = []
    for name in E.READINGS:
        regular = R.load(name, check=False)
        real = regular[regular["mode"] == "real"]
        extra = pd.concat(
            [pd.read_csv(E.OUT / f"extra_{name}_{f}.csv.gz") for f in range(3)]
        )
        assert len(extra) == len(real) * sum(arms(name).values())
        assert (
            not extra.duplicated(["mode", "pid", "rep"]).any()
            and not extra.isna().any().any()
        )
        both = pd.concat([real, extra], ignore_index=True)
        same = both[both["mode"] != "roles"].groupby("pid")
        for k in (
            "target",
            "unknown",
            "forms",
            "anynear",
            "anysame",
            "first_q",
            "last_m",
            "cross",
        ):
            assert same[k].nunique().max() == 1, k
        rows.extend(R.summarize(name, both, arms(name)))
    d = pd.DataFrame(rows)
    d.to_csv(E.OUT / "explore.csv", index=False)
    m = d[d.group == "AB"]
    print(
        m[m.reading == "ZL"]
        .pivot(index="measure", columns="mode", values="model")
        .round(3)
        .to_string()
    )
    print(
        m[m.measure.isin(["gain", "near1", "step", "gap", "seen"])]
        .pivot(index=["reading", "mode"], columns="measure", values="gap")
        .round(3)
        .to_string()
    )


if __name__ == "__main__":
    if "--summary" in sys.argv:
        summarize()
    else:
        E.execute(run)

"""Adjacency at fixed line inventory, before and after conditioning on every junction count."""

import random
import sys
from collections import Counter
from functools import lru_cache
from itertools import pairwise, permutations
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data_pairs as D

sys.path.insert(1, str(D.ROOT / "recheck/heldout_codes"))
from analysis_utils import samples
from conditional import trails


@lru_cache(maxsize=60000)
def kind(a, b):
    if not D.voy.near(a, b):
        return None
    for k, x, y in D.variants(a):
        if b in (x, y):
            assert (k, x, y) in D.variants(b)
            return k, 1 if a == x else -1
    return "other", 0


def edges(line, whole=False):
    """Probability of a pair of labelled positions being consecutive, in the indicated order."""
    n = len(line)
    candidates = [
        (i, j)
        for i in range(n - 1)
        for j in range(1, n)
        if i != j
        and (n == 2 or i != 0 or j != n - 1)
        and (whole or kind(line[i], line[j]))
    ]
    if not candidates:
        return
    tokens = [("s" + w[0], "e" + w[-1]) for w in line]
    tokens[0] = ("start", tokens[0][1])
    tokens[-1] = (tokens[-1][0], "end")
    gaps = Counter((a[1], b[0]) for a, b in pairwise(tokens))
    den = trails(tokens, gaps, "end")
    assert den > 0
    cache = {}
    for i, j in candidates:
        a, b = tokens[i], tokens[j]
        if (a, b) not in cache:
            key = a[1], b[0]
            m = gaps[key]
            if not m:
                cache[a, b] = 0.0
            else:
                rem = gaps.copy()
                rem[key] -= 1
                reduced = [t for k, t in enumerate(tokens) if k not in (i, j)] + [
                    (a[0], b[1])
                ]
                cache[a, b] = m * trails(reduced, rem, "end") / den
        prob = cache[a, b]
        assert 0 <= prob <= 1 and (i + 1 != j or prob > 0)
        yield i, j, 1 / max(1, n - 2), prob


def check():
    rng = random.Random(14122026)
    choices = [
        "qoy",
        "oy",
        "qoy",
        "chedy",
        "shedy",
        "qol",
        "chol",
        "shal",
        "qor",
        "chey",
        "daiin",
        "dain",
    ]
    tests = 0
    for n in range(2, 9):
        for _ in range(12):
            line = rng.choices(choices, k=n)
            want = Counter((a[-1], b[0]) for a, b in pairwise(line))
            freq = Counter()
            same = Counter()
            u = k = 0
            for slots in permutations(range(1, n - 1)):
                ls = (0, *slots, n - 1)
                u += 1
                freq.update(pairwise(ls))
                if Counter((line[i][-1], line[j][0]) for i, j in pairwise(ls)) == want:
                    k += 1
                    same.update(pairwise(ls))
            got = {(i, j): (v, w) for i, j, v, w in edges(line, True)}
            assert set(got) == set(freq) and k > 0
            for key, (a, b) in got.items():
                assert abs(a - freq[key] / u) < 1e-12 and abs(b - same[key] / k) < 1e-12
            tests += 1
    return tests


def per_page(p):
    rows = Counter()
    for line in p["lines"]:
        n = len(line)
        for part, count in [("all", n - 1), ("core", max(0, n - 3))]:
            rows[part, "N", "pairs"] += count
        for i, j, u, c in edges(line):
            k, sign = kind(line[i], line[j])
            obs = int(j == i + 1)
            for part in ["all", "core"] if i and j < n - 1 else ["all"]:
                for key in ("total", k):
                    for tag, value in [("real", obs), ("uniform", u), ("junction", c)]:
                        rows[part, key, tag] += value
                        if key != "total":
                            rows[part, key, tag + "_dir"] += value * sign
                    rows[part, key, "fixed"] += int(c == 1)
                    rows[part, key, "variable"] += int(0 < c < 1)
    for part in ("all", "core"):
        for key in ("total", *D.RULES, "other"):
            yield {
                "pid": p["pid"],
                "sheet": p["sheet"],
                "group": p["lang"],
                "fold": p["fold"],
                "part": part,
                "rule": key,
                "pairs": rows[part, "N", "pairs"],
                **{
                    tag: rows[part, key, tag]
                    for tag in (
                        "real",
                        "uniform",
                        "junction",
                        "real_dir",
                        "uniform_dir",
                        "junction_dir",
                        "fixed",
                        "variable",
                    )
                },
            }


def summary(df):
    rows = []
    for group in ("AB", "A", "B"):
        sub = df[df.group.isin(list(group))]
        for (part, rule), table in sub.groupby(["part", "rule"]):
            s = table.groupby(["group", "sheet"])[
                [
                    "pairs",
                    "real",
                    "uniform",
                    "junction",
                    "real_dir",
                    "uniform_dir",
                    "junction_dir",
                    "fixed",
                    "variable",
                ]
            ].sum()
            a = (s.index.get_level_values(0) == "A").sum()
            draws = samples(a, len(s) - a) @ s.values.astype(float)
            tot = s.sum()
            record = {"group": group, "part": part, "rule": rule, **tot.to_dict()}
            for j, tag in [(2, "uniform"), (3, "junction"), (6, "junction_dir")]:
                target = 4 if j == 6 else 1
                v = 1000 * (draws[:, target] - draws[:, j]) / draws[:, 0]
                record[tag + "_diff"] = (
                    1000 * (tot.iloc[target] - tot.iloc[j]) / tot.iloc[0]
                )
                record[tag + "_lo"], record[tag + "_hi"] = np.quantile(
                    v, [0.025, 0.975]
                )
            rows.append(record)
    return pd.DataFrame(rows)


def run(name):
    pages = D.corpus.load(name)
    df = pd.DataFrame([row for p in pages for row in per_page(p)])
    df.to_csv(D.OUT / f"adjacent_{name}.csv.gz", index=False)
    out = summary(df)
    total = out[(out.group == "AB") & (out.rule == "total")]
    prior = pd.read_csv(D.ROOT / "data/sequential-2026-12-14/results.csv")
    prior = prior[
        (prior.reading == name) & (prior.group == "AB") & (prior["mode"] == "full")
    ]
    for _, r in total.iterrows():
        val = prior.loc[
            prior.measure == ("near1" if r.part == "all" else "core_near1"), "real"
        ].iloc[0]
        assert abs(1000 * r.real / r.pairs - val) < 1e-8
    for p in ("all", "core"):
        one = out[(out.group == "AB") & (out.part == p)]
        for col in ("real", "uniform", "junction"):
            assert (
                abs(
                    one[one.rule == "total"][col].sum()
                    - one[one.rule != "total"][col].sum()
                )
                < 1e-7
            )
    out.insert(0, "reading", name)
    out.to_csv(D.OUT / f"order_{name}.csv", index=False)
    print(
        name,
        total[
            [
                "part",
                "pairs",
                "real",
                "uniform",
                "junction",
                "fixed",
                "junction_diff",
                "junction_lo",
                "junction_hi",
            ]
        ]
        .round(4)
        .to_string(index=False),
        flush=True,
    )


if __name__ == "__main__":
    print("brute force checks", check(), flush=True)
    for name in D.NAMES:
        run(name)

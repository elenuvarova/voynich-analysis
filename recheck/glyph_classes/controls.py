"""Conditional randomization of glyphs in disjoint matched sets of masked word types."""

import random
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from itertools import combinations
from math import comb, prod
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import inventory as I

N = 20000


def strata(fr, abc, mode):
    groups = defaultdict(list)
    for k, v in sorted(fr.items()):
        a, b = k
        possible = tuple(
            c for c in abc if I.F.gl("".join(I.fill(k, c))) == I.fill(k, c)
        )
        assert set(v) <= set(possible)
        at = (len(a), len(b))
        near = (a[-1], b[0])
        key = {"place": at, "near": near, "both": (at, near)}[mode]
        groups[key, possible].append(k)
    return list(groups.values())


def blocks(fr, bins, seed):
    rng = random.Random(seed)
    used = set()
    for keys in bins:
        multi = [k for k in keys if len(fr[k]) > 1]
        one = [k for k in keys if len(fr[k]) == 1]
        if not multi:
            continue
        rng.shuffle(multi)
        rng.shuffle(one)
        for t, k in enumerate(multi):
            matched = one[t :: len(multi)][:8]
            assert k not in used and not used.intersection(matched)
            used.update([k, *matched])
            pool = tuple(sorted((*fr[k], *(fr[u][0] for u in matched))))
            yield k, pool
    assert {k for k, v in fr.items() if len(v) > 1} <= used


@lru_cache(maxsize=60000)
def distribution(pool, m):
    counts = Counter(pool)
    options = list(combinations(sorted(counts), m))
    weights = [prod(counts[u] for u in vals) for vals in options]
    return tuple(zip(options, weights, strict=True)), sum(weights)


def contributions(vals, links):
    mass = 1 / comb(len(vals), 2)
    return {p: mass for p in combinations(vals, 2) if p in links}


def estimate(fr, bins, links, seed, reps=0):
    obs = Counter()
    exp = Counter()
    records = []
    rng = np.random.default_rng(20261214)
    sim = np.zeros(reps)
    for k, pool in blocks(fr, bins, seed):
        v = fr[k]
        opts, total = distribution(pool, len(v))
        outcomes = Counter()
        real = contributions(v, links)
        obs.update(real)
        for alt, weight in opts:
            vec = contributions(alt, links)
            outcomes[sum(vec.values())] += weight
            for key, score in vec.items():
                exp[key] += score * weight / total
        if reps:
            if len(outcomes) == 1:
                sim += next(iter(outcomes))
            else:
                x = np.array(list(outcomes))
                p = np.array(list(outcomes.values())) / total
                sim += rng.choice(x, reps, p=p)
        avg = sum(val * w for val, w in outcomes.items()) / total
        records.append(
            {
                "mask": I.masked_key(k),
                "answers": " ".join(v),
                "pool": " ".join(pool),
                "choices": len(opts),
                "variable": int(len(outcomes) > 1),
                "actual": sum(real.values()),
                "expected": avg,
            }
        )
    n = len(records)
    a = sum(obs.values()) / n
    b = sum(exp.values()) / n
    assert np.isclose(b, np.mean([r["expected"] for r in records]))
    summary = {
        "n": n,
        "mutable": sum(t["choices"] > 1 for t in records),
        "variable": sum(t["variable"] for t in records),
        "actual": a,
        "expected": b,
        "excess": a - b,
    }
    if reps:
        sims = sim / n
        lo, hi = np.quantile(sims, [0.025, 0.975])
        assert abs(b - sims.mean()) < max(0.0001, 6 * sims.std() / np.sqrt(reps))
        summary.update(
            lo=lo,
            hi=hi,
            tail=(1 + np.sum(sims >= a - 1e-10)) / (reps + 1),
            above=int(a > hi + 1e-10),
        )
    cont = [
        {
            "x": x,
            "y": y,
            "actual": obs[x, y] / n,
            "expected": exp[x, y] / n,
            "excess": (obs[x, y] - exp[x, y]) / n,
        }
        for x, y in sorted(links)
    ]
    return summary, cont, records


def run(read):
    abc, fixed = I.frozen()
    links = I.edges(fixed[0.6])
    sec = I.source(read)
    omit = set(I.frames(sec["H"]))
    pools = {s: I.selected(I.frames(sec[s]), omit, abc) for s in I.TEST}
    tests = []
    contributions = []
    audit = []
    repeats = []
    for s in I.TEST:
        other = "B" if s == "S" else "S"
        for mode in ("place", "near", "both"):
            meta = {"reading": read, "section": s, "mode": mode}
            fr = pools[s]
            bins = strata(fr, abc, mode)
            seed = f"20261214/{read}/{s}/{mode}/0"
            base, parts, details = estimate(fr, bins, links, seed, N)
            tests.append(
                dict(
                    **meta, version="primary" if mode != "both" else "combined", **base
                )
            )
            audit.extend([{**meta, **r} for r in details])
            contributions.extend([{**meta, **r} for r in parts])
            if mode == "both":
                continue
            top = max(parts, key=lambda x: x["excess"])
            for t in [0.5, 0.7]:
                scores = estimate(fr, bins, I.edges(fixed[t]), seed, N)[0]
                tests.append(dict(**meta, version=f"threshold_{t}", **scores))
            # Remove that edge from the class graph but retain all test opportunities.
            less = links - {(top["x"], top["y"])}
            scores = estimate(fr, bins, less, seed, N)[0]
            tests.append(
                dict(**meta, version="without_" + top["x"] + "_" + top["y"], **scores)
            )
            for tag, remove in [
                ("novel_words", set(sec[other])),
                ("novel_masks", set()),
            ]:
                if tag == "novel_words":
                    reduced = I.selected(I.frames(set(sec[s]) - remove), omit, abc)
                else:
                    reduced = {k: v for k, v in fr.items() if k not in pools[other]}
                scores = estimate(reduced, strata(reduced, abc, mode), links, seed, N)[
                    0
                ]
                tests.append(dict(**meta, version=tag, **scores))
            for iteration in range(1, 101):
                sample = estimate(
                    fr, bins, links, f"20261214/{read}/{s}/{mode}/{iteration}"
                )[0]
                repeats.append(dict(**meta, iteration=iteration, **sample))
    return tests, contributions, audit, repeats


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(run, I.F.READINGS))
    for title, items in zip(
        ["comparison", "contributions", "blocks", "repeats"],
        zip(*results, strict=True),
        strict=True,
    ):
        df = pd.DataFrame([r for table in items for r in table])
        df.to_csv(I.OUT / (title + ".csv"), index=False)
        if title == "comparison":
            print(
                df[df.version.isin(["primary", "combined"])]
                .round(5)
                .to_string(index=False)
            )
        if title == "repeats":
            print(
                df.groupby(["reading", "section", "mode"])
                .excess.agg(["min", "median", "max"])
                .round(5)
                .to_string()
            )

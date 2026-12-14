"""Exact within-line permutation control, preserving every boundary count.

Use one directed labelled edge first-sign -> last-sign per token, and a labelled
reverse edge last-sign -> first-sign per observed junction. These two alphabets
are disjoint. A valid permutation is an Euler trail. For any admissible ordering
of token IDs the multiplicity from labels of identical junctions is constant.
Fixing the first and last tokens uses private outer vertices on their edges.

For the first two moments, contract the required adjacent token IDs and their
intervening junctions. Multiply by the number of ordered choices of those junction
labels. The contracted graph counts exactly the trails with those adjacencies.
No Markov chain, convergence threshold or approximate inference is used.
"""

import math
import random
import sys
from collections import Counter, defaultdict
from itertools import combinations, pairwise, permutations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import experiment as e
import repeat_context as rc


def det(a):
    """Integer determinant, fraction-free elimination."""
    prev = sign = 1
    n = len(a)
    for k in range(n - 1):
        if not a[k][k]:
            i = next((i for i in range(k + 1, n) if a[i][k]), None)
            if i is None:
                return 0
            a[k], a[i] = a[i], a[k]
            sign = -sign
        pivot = a[k][k]
        for i in range(k + 1, n):
            x = a[i][k]
            for j in range(k + 1, n):
                a[i][j] = (a[i][j] * pivot - x * a[k][j]) // prev
        prev = pivot
    return sign * a[-1][-1] if n else 1


def trails(tokens, gaps, sink):
    """The last exit of each nonterminal vertex must form a tree towards sink.
    All orders of the remaining exits work. At sink there is no reserved exit.
    The out-Laplacian minor counts trees, including parallel-edge multiplicity.
    """
    arcs = Counter(tokens)
    arcs.update(gaps)
    out = Counter()
    for (x, y), c in arcs.items():
        if c:
            out[x] += c
    ids = {v: j for j, v in enumerate(x for x in out if x != sink)}
    a = [[0] * len(ids) for _ in ids]
    for v, i in ids.items():
        a[i][i] = out[v]
    for (x, y), c in arcs.items():
        if c and x != sink and y != sink:
            a[ids[x]][ids[y]] -= c
    return det(a) * math.prod(
        math.factorial(c - int(x != sink)) for x, c in out.items()
    )


def line_counts(line, fixed):
    """Return exact numerator counts by token type, for X and X*Y (factorial when X=Y)."""
    tok = [("s" + w[0], "e" + w[-1]) for w in line]
    if fixed:
        tok[0] = ("START", tok[0][1])
        tok[-1] = (tok[-1][0], "END")
    sink = tok[-1][1]
    gaps = Counter((x[1], y[0]) for x, y in pairwise(tok))
    den = trails(tok, gaps, sink)
    assert den > 0

    def contract(joins):
        nxt = dict(joins)
        incoming = set(nxt.values())
        if len(nxt) != len(joins) or len(incoming) != len(joins):
            return 0
        left = gaps.copy()
        ways = 1
        for i, j in joins:
            if nxt.get(j) == i:
                return 0
            key = (tok[i][1], tok[j][0])
            if not left[key]:
                return 0
            ways *= left[key]
            left[key] -= 1
        reduced = []
        for i, (start, end) in enumerate(tok):
            if i in incoming:
                continue
            j = i
            while j in nxt:
                j = nxt[j]
            reduced.append((start, tok[j][1]))
        return ways * trails(reduced, left, sink)

    one, two = Counter(), Counter()
    options = []
    ids = defaultdict(list)
    for i, w in enumerate(line):
        ids[w].append(i)
    for w, pos in ids.items():
        for edge in permutations(pos, 2):
            k = contract([edge])
            if k:
                options.append((w, edge))
                one[w] += k
    for (x, a), (y, b) in combinations(options, 2):
        k = contract([a, b])
        if k:
            two[x, y] += k
            two[y, x] += k
    return den, one, two


def brute(line, fixed):
    def edges(ls):
        return Counter((x[-1], y[0]) for x, y in pairwise(ls))

    target = edges(line)
    count = 0
    one, two = Counter(), Counter()
    samples = permutations(line)
    if fixed:
        samples = ((line[0], *p, line[-1]) for p in permutations(line[1:-1]))
    for p in samples:
        if edges(p) != target:
            continue
        count += 1
        hits = [x for x, y in pairwise(p) if x == y]
        one.update(hits)
        two.update(permutations(hits, 2))
    multiplier = math.prod(math.factorial(c) for c in target.values())
    d, a, b = line_counts(line, fixed)
    assert count * multiplier == d, (line, fixed, count, multiplier, d)
    assert Counter({k: v * multiplier for k, v in one.items()}) == a
    assert Counter({k: v * multiplier for k, v in two.items()}) == b


def check():
    rng = random.Random(920)
    n = 0
    for fixed in (False, True):
        for size in range(2, 8):
            for _ in range(18):
                line = rng.choices(
                    ["ax", "ay", "ax", "bx", "by", "bx", "zx", "aay"], k=size
                )
                brute(line, fixed)
                n += 1
        for line in (
            ["a"] * 6,
            ["qa", "qy", "qy", "qa", "qy", "qy"],
            ["x", "x", "xx", "xxx", "x", "xxx"],
        ):
            brute(line, fixed)
            n += 1
    return n


def qy(w):
    return w[0] == "q" and w[-1] == "y"


def contributions(line, score, fixed):
    obs = Counter(x for x, y in pairwise(line) if x == y)
    den, one, two = line_counts(line, fixed)
    d = {}
    for key, sel in [
        ("all", lambda w: True),
        ("qy", qy),
        ("rest", lambda w: not qy(w)),
    ]:
        n = sum(c for w, c in obs.items() if sel(w))
        t = sum(c * score(w) for w, c in obs.items() if sel(w))
        c = sum(k for w, k in one.items() if sel(w))
        b = sum(k * score(w) for w, k in one.items() if sel(w))
        r = sum(k * score(w) ** 2 for w, k in one.items() if sel(w))
        cc = c
        cb = b
        for (x, y), k in two.items():
            if sel(x) and sel(y):
                cc += k
                cb += k * score(y)
                r += k * score(x) * score(y)
        var = (den * cc - c * c) / (den * den)
        assert var >= 0
        d[key] = [
            n,
            t,
            c / den,
            b / den,
            var,
            cb / den - (c / den) * (b / den),
            r / den - (b / den) ** 2,
            int(var > 0),
            int(var > 0) * n,
            int(var > 0) * c / den,
        ]
    return d


def summarize(rows):
    n, t, mu, b, var, cov, varb, variable, n_variable, mu_variable = rc.join(rows)
    baseline = b / mu if mu else None
    contrast = t - n * baseline if mu else None
    v = varb - 2 * baseline * cov + baseline**2 * var if mu else None
    return {
        "observed": n,
        "expected": mu,
        "sd": math.sqrt(var),
        "z": (n - mu) / math.sqrt(var) if var else None,
        "score": t / n if n else None,
        "expected_score": baseline,
        "difference": contrast / n if n and mu else None,
        "score_z": contrast / math.sqrt(v) if v and v > 1e-10 else None,
        "lines_with_count_variation": variable,
        "observed_variable": n_variable,
        "expected_variable": mu_variable,
    }


def compute(data, split, trained, fixed):
    rows = []
    for sheet, lines in data.items():
        f, g = split[sheet]
        for line in lines:
            if len(set(line)) == len(line):
                continue
            rows.append((g, contributions(line, trained[f, g], fixed)))
    return {
        group: {
            key: summarize([r[key] for g, r in rows if g in group])
            for key in ("all", "qy", "rest")
        }
        for group in ("AB", "A", "B")
    }


def main():
    n = check()
    ms = e.manuscript()
    split = {p["sheet"]: (p["fold"], p["lang"]) for p in ms}
    result = {}
    for name in rc.FILES:
        for clear in (False, True):
            key = name + ("_clear" if clear else "")
            data = rc.read(name, clear, split)
            if not clear:
                for lines in data.values():
                    for line in lines:
                        if 2 <= len(line) <= 7 and len(set(line)) < len(line):
                            for fixed in (False, True):
                                brute(line, fixed)
                                n += 1
            trained = rc.scorers(data, split)
            result[key] = {}
            for fixed in (False, True):
                flag = "fixed" if fixed else "free"
                d = compute(data, split, trained, fixed)
                result[key][flag] = d
                for group, v in d.items():
                    a = v["all"]
                    print(
                        key,
                        flag,
                        group,
                        *(
                            round(a[k], 3)
                            for k in (
                                "observed",
                                "expected",
                                "sd",
                                "z",
                                "score",
                                "expected_score",
                                "difference",
                                "score_z",
                                "lines_with_count_variation",
                                "observed_variable",
                                "expected_variable",
                            )
                        ),
                        "qy",
                        *(round(v["qy"][k], 2) for k in ("observed", "expected")),
                        "rest",
                        round(v["rest"]["difference"], 3),
                        flush=True,
                    )
    print("Compared exactly with brute force on", n, "cases")
    e.save("conditional.json", {"checks": n, "results": result})


if __name__ == "__main__":
    main()

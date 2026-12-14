"""Counts for disjoint page groups. Imported by experiment.py from the project root."""

import itertools
import math
from collections import Counter, defaultdict
from statistics import mean, pvariance

import naibbe
import sandhi
import voy


def line_moments(line):
    """Mean and variance of the number of equal neighbouring words after permutation."""
    n = len(line)
    if n < 2:
        return 0.0, 0.0
    fs = list(Counter(line).values())
    q = [f * (f - 1) for f in fs]
    a = sum(q)
    mu = a / n
    # In E[X^2] the two ordered edges can coincide, share a vertex or be disjoint.
    second = mu
    if n >= 3:
        second += 2 * sum(t * (f - 2) for t, f in zip(q, fs)) / (n * (n - 1))
    if n >= 4:
        separate = (
            a * a
            - sum(t * t for t in q)
            + sum(t * (f - 2) * (f - 3) for t, f in zip(q, fs))
        )
        second += separate / (n * (n - 1))
    return mu, second - mu * mu


def repeats(lines):
    edges = sum(len(line) - 1 for line in lines)
    hits = sum(x == y for line in lines for x, y in itertools.pairwise(line))
    mu, var = map(math.fsum, zip(*(line_moments(line) for line in lines)))
    sd = math.sqrt(max(0.0, var))
    return {
        "adjacent": edges,
        "copies": hits,
        "copies_per_1000": 1000 * hits / edges,
        "expected": mu,
        "expected_per_1000": 1000 * mu / edges,
        "sd": sd,
        "z": (hits - mu) / sd if sd else None,
        "obs_expected": hits / mu if mu else None,
    }


def graph(types, minlen=3):
    """All (symmetric) neighbours at edit distance one. Include short forms only for looking."""
    words = {w for w in types if len(w) >= minlen}
    g = defaultdict(set)
    bins = defaultdict(list)
    for x in sorted(words):
        for i in range(len(x)):
            k = x[:i] + x[i + 1 :]
            if k in words:
                g[x].add(k)
                g[k].add(x)
            for y in bins[i, k]:
                g[x].add(y)
                g[y].add(x)
            bins[i, k].append(x)
    return {x: tuple(sorted(ys)) for x, ys in g.items()}


def near_counts(c, forward):
    for x, n in c.items():
        for y in forward.get(x, ()):
            if y in c:
                yield (x, y), n * c[y]


def pairs(pages, groups, forward, counts):
    """Numerators and denominators for all unordered pairs on and off the page."""
    n = sum(counts.values())
    cumul = 0
    for halfcut in sorted(counts.values(), reverse=True):
        cumul += halfcut
        if cumul * 2 >= n:
            break
    cuts = (20, math.ceil(n * 20 / 34857), halfcut)
    same, total = Counter(), Counter()
    bygroup = defaultdict(Counter)
    s = t = l = lh = 0
    for page, lang in zip(pages, groups, strict=True):
        bag = Counter(w for line in page for w in line)
        bygroup[lang].update(bag)
        s += math.comb(sum(bag.values()), 2)
        same.update(dict(near_counts(bag, forward)))
        for line in page:
            l += math.comb(len(line), 2)
            lh += sum(v for _, v in near_counts(Counter(line), forward))
    for bag in bygroup.values():
        t += math.comb(sum(bag.values()), 2)
        total.update(dict(near_counts(bag, forward)))
    total.subtract(same)
    t -= s

    def parts(bag):
        a = [0] * 5
        for (x, y), v in bag.items():
            f = min(counts[x], counts[y])
            a[0] += v
            if f <= 2:
                a[1] += v
            for i, cut in enumerate(cuts, 2):
                if f >= cut:
                    a[i] += v
        return a

    sh, oh = parts(same), parts(total)
    delta = [1000 * (x / s - y / t) for x, y in zip(sh, oh)]
    out = {
        "same_hits": sh[0],
        "same_total": s,
        "other_hits": oh[0],
        "other_total": t,
        "same": 1000 * sh[0] / s,
        "other": 1000 * oh[0] / t,
        "difference": delta[0],
        "ratio": sh[0] * t / (s * oh[0]) if oh[0] else None,
        "line": 1000 * lh / l,
        "line_ratio": lh * (s - l) / (l * (sh[0] - lh)) if sh[0] > lh else None,
        "scaled_cut": cuts[1],
        "half_cut": cuts[2],
    }
    for key, v in zip(("rare", "FF20", "FFscaled", "FF50"), delta[1:]):
        out[key + "_absolute"] = v
        out[key] = v / delta[0] if delta[0] > 0 else None
    return out


def evaluate(pages, groups, starts):
    """The layout is held fixed across texts. No paragraph crosses a page boundary."""
    vocab = {w for pg in pages for line in pg for w in line}
    forward = {x: [y for y in ys if y > x] for x, ys in graph(vocab).items()}
    output = {}
    for group in ("AB", "A", "B"):
        idx = [j for j, g in enumerate(groups) if g in group]
        sub = [pages[j] for j in idx]
        lines = [line for p in sub for line in p]
        ws = [w for line in lines for w in line]
        f = Counter(ws)
        chs = []
        for j in idx:
            assert starts[j][0]
            for first, line in zip(starts[j], pages[j], strict=True):
                if first:
                    chs.append([])
                chs[-1].append(line)
        # Keep the convention of § 85. The smaller number of permutations limits runtime.
        cross, _, nc = sandhi.across(chs, n_perm=20)
        output[group] = dict(
            n=len(ws),
            pages=len(sub),
            lines=len(lines),
            types=len(f),
            hapax=sum(x == 1 for x in f.values()) / len(f),
            h2=voy.h2(ws),
            length=sum(map(len, ws)) / len(ws),
            mi=naibbe.junction(lines, n_shuf=20),
            across=cross,
            across_n=nc,
            **repeats(lines),
            **pairs(sub, [groups[j] for j in idx], forward, f),
        )
    return output


def checks():
    for s in ("a", "aa", "aaa", "aaba", "aabbc", "aaaaaa", "abcbbca"):
        counts = [
            sum(x == y for x, y in itertools.pairwise(p))
            for p in itertools.permutations(s)
        ]
        mu, var = line_moments(s)
        assert abs(mu - mean(counts)) < 1e-10 and abs(var - pvariance(counts)) < 1e-10
    p = [
        [["ab", "abc", "abc", "aba"], ["abb", "cbb"]],
        [["ab", "aabc", "abc"]],
        [["abc", "abcd", "abd"]],
        [["abd", "abcd", "d", "abbb"]],
    ]
    langs = "AABB"
    flat = [(i, w) for i, pg in enumerate(p) for line in pg for w in line]
    f = Counter(w for _, w in flat)
    for cutoff, test in ((1, voy.ed1), (3, voy.near)):
        g = graph(f, cutoff)
        for x, y in itertools.product(f, repeat=2):
            assert (y in g.get(x, ())) == test(x, y)
    a = pairs(p, langs, {x: [y for y in ys if y > x] for x, ys in g.items()}, f)
    for label in ("same", "other"):
        pairs0 = [
            (x, y)
            for (i, x), (j, y) in itertools.combinations(flat, 2)
            if langs[i] == langs[j] and (i == j) == (label == "same")
        ]
        assert a[label + "_hits"] == sum(voy.near(x, y) for x, y in pairs0)
        assert a[label + "_total"] == len(pairs0)

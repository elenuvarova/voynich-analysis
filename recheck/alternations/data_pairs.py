"""Prespecified alternations and matched comparisons, independent of neighbouring text."""

import itertools
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "data/alternations-2026-12-14"
OUT.mkdir(exist_ok=True, parents=True)
sys.path.insert(0, str(ROOT / "recheck/line_process"))
import corpus
import pagecov as pc  # noqa: F401
import voy

RULES = ("qo", "ch", "kt", "e", "i", "ao", "lr", "dy")
CODES = {
    "qo": "o- / qo-",
    "ch": "ch- / sh-",
    "kt": "k / t",
    "e": "e / ee",
    "i": "i / ii",
    "ao": "a / o",
    "lr": "-l / -r",
    "dy": "-y / -dy",
}
SIDE = {"qo": -1, "ch": -1, "lr": 1}
NAMES = ("ZL", "RF", "IT")


def variants(w):
    if len(w) < 3:
        return
    if w.startswith("o"):
        yield ("qo", w, "q" + w)
    if w.startswith("qo") and len(w) > 3:
        yield ("qo", w[1:], w)
    if w.startswith(("ch", "sh")):
        yield ("ch", "c" + w[1:], "s" + w[1:])
    for a, b in (("k", "t"), ("a", "o")):
        for j, c in enumerate(w[1:-1], 1):
            if c in (a, b):
                yield (a + b, w[:j] + a + w[j + 1 :], w[:j] + b + w[j + 1 :])
    for c in ("e", "i"):
        for run in re.finditer(c + "+", w):
            a, b = run.span()
            if a and b < len(w) and b - a <= 2 and len(w) - (b - a) + 1 >= 3:
                yield (c, w[:a] + c + w[b:], w[:a] + c + c + w[b:])
    if w[-1] in "lr":
        yield ("lr", w[:-1] + "l", w[:-1] + "r")
    if w.endswith("dy"):
        if len(w) > 3 and w[-3] != "d":
            yield ("dy", w[:-2] + "y", w)
    elif w.endswith("y"):
        yield ("dy", w, w[:-1] + "dy")


def cells(p, clear=False):
    idx = defaultdict(lambda: [[], []])
    for j, (line, seps) in enumerate(zip(p["lines"], p["seps"])):
        for t in range(1, len(line) - 1):
            if clear and not (seps[t] == "." and seps[t + 1] == "."):
                continue
            w = line[t]
            for k, x, y in variants(w):
                assert w in (x, y) and x != y and voy.near(x, y)
                if line[t - 1] in (x, y) or line[t + 1] in (x, y):
                    continue
                idx[k, x, y][int(w == y)].append((j, t))
    for (k, x, y), (l, r) in idx.items():
        pairs = [(a, b) for a, b in itertools.product(l, r) if a[0] != b[0]]
        if pairs:
            yield k, x, y, pairs


def volumes():
    for name in NAMES:
        pp = corpus.load(name)
        summary = defaultdict(list)
        for p in pp:
            for k, x, y, pairs in cells(p):
                summary[k].append(
                    (p["fold"], p["lang"], p["pid"], p["sheet"], x, y, len(pairs))
                )
        for k in RULES:
            v = summary[k]
            print(
                name,
                k,
                "bases",
                len({a[4:6] for a in v}),
                "pages",
                len({a[2] for a in v}),
                "sheets",
                len({a[3] for a in v}),
                "cells",
                len(v),
                "choices",
                sum(a[-1] for a in v),
                "by group",
                dict(Counter(a[1] for a in v)),
            )
        print(
            name,
            "pairs",
            sum(len(l) * (len(l) - 1) // 2 for p in pp for l in p["lines"]),
        )


if __name__ == "__main__":
    volumes()

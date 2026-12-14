"""Normalised predictions of one-edit words not attested in the training vocabulary."""

import math
import string
import sys
from bisect import bisect_right
from itertools import accumulate, product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frames as F

sys.path.insert(0, str(F.ROOT / "scripts"))
import ceiling

LETTERS = string.ascii_lowercase + "'"
END = ceiling.END
START = ceiling.WS


def candidates(w):
    opts = set()
    for i in range(len(w) + 1):
        a, b = w[:i], w[i:]
        opts.update(a + c + b for c in LETTERS)
        if b:
            opts.update(a + c + b[1:] for c in LETTERS)
            if len(w) > 3:
                opts.add(a + b[1:])
    opts.discard(w)
    return opts


class Editor:
    def __init__(self, train, g, ref):
        self.ref = ref
        self.chain = ceiling.Chain(
            [p for p in train if p["lang"] == g], LETTERS, "W", 5
        )
        self.steps = {}
        self.ends = {}
        self.norm = {}
        self.tables = {}
        self.unseen_mass = 1 - math.fsum(
            self.prob(w)
            for w in [
                "",
                *LETTERS,
                *("".join(c) for c in product(LETTERS, repeat=2)),
                *sorted(w for w in ref if len(w) >= 3),
            ]
        )
        assert 0 < self.unseen_mass < 1

    def prob(self, w):
        v = START
        p = 1.0
        for c in w:
            key = v, c
            if key not in self.steps:
                nxt = (v + c)[-5:]
                while nxt and nxt not in self.chain.n:
                    nxt = nxt[1:]
                self.steps[key] = self.chain.p(v, c), nxt
            q, v = self.steps[key]
            p *= q
        if v not in self.ends:
            self.ends[v] = self.chain.p(v, END)
        return p * self.ends[v]

    def distribution(self, x):
        words = sorted(candidates(x).difference(self.ref.keys()))
        probs = [math.sqrt(self.prob(w)) for w in words]
        return words, probs

    def denominator(self, x):
        if x not in self.norm:
            _, p = self.distribution(x)
            self.norm[x] = math.fsum(p)
        return self.norm[x]

    def ratio(self, x, y, p):
        # If no candidate is possible the component falls back to the character prior.
        # Every eligible donor has at least one unused insertion, checked for all donors.
        if not F.related(x, y):
            return 0.0
        norm = self.denominator(x)
        assert norm > 0
        return self.unseen_mass / (math.sqrt(p) * norm)

    def draw(self, x, rng):
        if x not in self.tables:
            words, p = self.distribution(x)
            assert words
            self.tables[x] = (words, list(accumulate(p)))
        words, cdf = self.tables[x]
        return words[bisect_right(cdf, rng.random() * cdf[-1], hi=len(cdf) - 1)]

    def check(self, donors):
        # This quick existence check makes ratio()'s sparse evaluation exact.
        for w in donors:
            assert (
                len(w) >= 3
                and w in self.ref
                and any(w + c not in self.ref for c in LETTERS)
            )
        tests = 0
        for w in sorted(donors)[:10]:
            words, _ = self.distribution(w)
            assert len(set(words)) == len(words) and not set(words).intersection(
                self.ref
            )
            assert all(len(v) >= 3 and F.voy.near(w, v) for v in words)
            assert (
                abs(
                    sum(
                        self.prob(v) / self.unseen_mass * self.ratio(w, v, self.prob(v))
                        for v in words
                    )
                    - 1
                )
                < 1e-10
            )
            for v in words[::13]:
                prob = 1.0
                for j, c in enumerate(v + END):
                    prob *= self.chain.p((START + v[:j])[-5:], c)
                assert math.isclose(self.prob(v), prob, rel_tol=1e-11)
                tests += 1
        return tests

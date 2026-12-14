"""Generate from the frozen line_process windows distribution. No held-out tokens in a layout."""

import argparse
import bisect
import gzip
import hashlib
import itertools
import json
import math
import random
import sys
import time
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "data/sequential-2026-12-14"
RAW = OUT / "raw"
sys.path.insert(0, str(ROOT / "recheck/line_process"))
sys.path.insert(1, str(ROOT / "scripts"))
import ceiling
import corpus
import exchange as X
import forecast as F

LETTERS = F.ALPHABET
SYMS = LETTERS + ceiling.END
CONTROLS = ("static", "neutral", "carry", "edges")
READINGS = ("ZL", "RF", "IT")


def experiments(name):
    if name == "ZL":
        return {"full": 100, **{c: 40 for c in CONTROLS}}
    return {"full": 48}


def read_old(key):
    return json.loads((corpus.OUT / (key + ".json")).read_text())


def layout(p, fixed=False):
    return {
        **{
            k: p[k]
            for k in ("pid", "lang", "section", "hand", "fold", "sheet", "starts")
        },
        "sizes": [len(line) for line in p["lines"]],
        "edges": [(line[0], line[-1]) for line in p["lines"]] if fixed else None,
    }


def seed(name, mode, rep, pid):
    msg = f"20261214/{name}/{mode}/{rep}/{pid}".encode()
    return int.from_bytes(hashlib.sha256(msg).digest()[:16], "big")


def cdf(pairs):
    values, weights = zip(*pairs)
    cum = tuple(itertools.accumulate(weights))
    assert 0 < cum[-1] < math.inf
    return values, cum


def draw(table, r):
    keys, cum = table
    return keys[bisect.bisect_right(cum, r.random() * cum[-1], 0, len(cum) - 1)]


def choice(items, weights, r):
    cum = list(itertools.accumulate(weights))
    if not cum or cum[-1] <= 0:
        return None
    return items[bisect.bisect_right(cum, r.random() * cum[-1], 0, len(cum) - 1)]


class Generator:
    def __init__(self, train, weights):
        self.book = F.Book(train)
        self.weights = weights
        self.unrestricted = 1.0
        self.lift = {}
        self.channels = {}
        self.rules = {}
        for g in "AB":
            s = X.junction([p for p in train if p["lang"] == g])
            self.rules[g] = s
            self.lift[g] = {
                a: {b: math.exp(s(a, b)) if a else 1.0 for b in LETTERS}
                for a in [None, *LETTERS]
            }
            w = weights[g]["windows"]
            assert len(w) == 16 and abs(sum(w) - 1) < 1e-8
            for static, n in [(True, 8), (False, 16)]:
                self.channels[g, static] = cdf(enumerate(w[:n]))
        self.chars = {}
        self.initials = {}
        self.freqs = {}
        self.near = lru_cache(maxsize=100000)(self.neighbour_table)

    def neighbour_table(self, g, a, word):
        nb = self.book.neighbours(word)
        if not nb:
            return None
        lift = self.lift[g][a]
        return cdf((v, q * lift[v[0]]) for v, q in nb)

    def markov(self, g, a, r):
        """Generate first sign conditioned on nonempty and edge, then ordinary suffix."""
        key = (g, a)
        chain = self.book.chains[g]
        if key not in self.initials:
            lift = self.lift[g][a]
            self.initials[key] = cdf(
                (ch, chain.p(ceiling.WS, ch) * lift[ch]) for ch in LETTERS
            )
        w = draw(self.initials[key], r)
        ctx = ceiling.WS + w
        while True:
            key = g, ctx
            if key not in self.chars:
                self.chars[key] = cdf((ch, chain.p(ctx, ch)) for ch in SYMS)
            ch = draw(self.chars[key], r)
            if ch == ceiling.END:
                return w
            w += ch
            ctx = (ctx + ch)[-5:]
            # Unseen leading context signs cannot affect back-off at any future step.
            while ctx and ctx not in chain.n:
                ctx = ctx[1:]
            assert len(w) < 500

    def empirical(self, g, a, source, r):
        key = g, a, source
        if key not in self.freqs:
            lift = self.lift[g][a]
            self.freqs[key] = cdf(
                (v, n * lift[v[0]]) for v, n in self.book.count[source].items()
            )
        return draw(self.freqs[key], r)

    def token(self, g, a, keys, history, static, r):
        component = draw(self.channels[g, static], r)
        if component == 0:
            return self.markov(g, a, r)
        if component <= 7:
            return self.empirical(g, a, keys[component - 1], r)
        window = (0, 3, 8, 20)[(component - 8) // 2]
        pool = history[-window:] if window else history
        if pool:
            if component % 2 == 0:
                if self.unrestricted < 1 and r.random() >= self.unrestricted:
                    pool = [w for w in pool if w in self.book.index]
                    if not pool:
                        return self.empirical(g, a, keys[1], r)
                lift = self.lift[g][a]
                return choice(pool, [lift[w[0]] for w in pool], r)
            # P(donor) after tilting is proportional to the sum of tilted neighbour weights.
            candidates = [self.near(g, a, w) for w in pool]
            table = choice(candidates, [t[1][-1] if t else 0 for t in candidates], r)
            if table is not None:
                return draw(table, r)
        return self.empirical(g, a, keys[1], r)

    def page(self, name, pg, mode, rep):
        assert pg["sheet"] not in self.book.sheets and "lines" not in pg
        assert (pg["edges"] is not None) == (mode == "edges")
        r = random.Random(seed(name, mode, rep, pg["pid"]))
        history = []
        text = []
        for j, (n, start) in enumerate(zip(pg["sizes"], pg["starts"], strict=True)):
            keys = self.book.info(pg, n, start)
            line = []
            for t in range(n):
                if mode == "edges" and t in (0, n - 1):
                    w = pg["edges"][j][int(t > 0)]
                else:
                    a = None
                    if history and (t or mode == "carry") and mode != "neutral":
                        a = history[-1][-1]
                    w = self.token(pg["lang"], a, keys, history, mode == "static", r)
                line.append(w)
                history.append(w)
            text.append(line)
        return text


def model(name, f):
    pages = corpus.load(name)
    train = [p for p in pages if p["fold"] != f]
    test = [p for p in pages if p["fold"] == f]
    assert not {p["sheet"] for p in train} & {p["sheet"] for p in test}
    weights = read_old("joint_" + name)["weights"][str(f)]
    return Generator(train, weights), test


def write_part(job):
    name, f, quick = job
    t0 = time.monotonic()
    gen, test = model(name, f)
    RAW.mkdir(exist_ok=True, parents=True)
    file = RAW / f"{name}-{f}.jsonl.gz"
    if quick:
        file = RAW / f"demo-{name}-{f}.jsonl.gz"
    target = file.with_suffix(".tmp")
    with gzip.open(target, "wt", encoding="utf-8", compresslevel=2) as stream:
        for mode, reps in experiments(name).items():
            shapes = [layout(p, mode == "edges") for p in test]
            for rep in range(2 if quick else reps):
                pages = {p["pid"]: gen.page(name, p, mode, rep) for p in shapes}
                stream.write(
                    json.dumps([mode, rep, pages], separators=(",", ":")) + "\n"
                )
            print(name, f, mode, rep + 1, round(time.monotonic() - t0, 1), flush=True)
    target.replace(file)


def execute(fn):
    from concurrent.futures import ProcessPoolExecutor

    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--readings", nargs="+", choices=READINGS, default=READINGS)
    args = ap.parse_args()
    jobs = [(name, f, args.quick) for name in args.readings for f in range(3)]
    if args.jobs == 1:
        for job in jobs:
            fn(job)
    else:
        with ProcessPoolExecutor(max_workers=args.jobs) as pool:
            list(pool.map(fn, jobs))


if __name__ == "__main__":
    execute(write_part)

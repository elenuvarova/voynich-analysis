"""Predict every interior word of a line BEFORE seeing any of the line's words.
All candidates, history and forecasts are invariant to order within earlier lines.
"""

import math
import string
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(Path(__file__).resolve().parents[2] / "scripts"))
import ceiling
import corpus
import voy
from analysis_utils import meta, print_stats, save, summarize

ALPHABET = string.ascii_lowercase + "'"
COMPONENTS = [
    "char",
    "all",
    "lang",
    "section",
    "hand",
    "section_hand",
    "length",
    "paragraph",
    "copy",
    "near",
    "copy2",
    "near2",
]
MODELS = {"base": 8, "page": 10, "recent": 12}


def attributes(p, n, start):
    g, h, s = p["lang"], p["hand"], p["section"]
    return [
        ("*",),
        ("L", g),
        ("S", g, s),
        ("H", g, h),
        ("B", g, s, h),
        ("N", g, min(n // 3, 5)),
        ("P", g, start),
    ]


def mixture(x):
    """Fit a convex mixture. A linear penalty on total mass sets the optimum sum to 1.
    For normalised b, the largest directional derivative towards a vertex bounds
    the remaining log-likelihood improvement by concavity (in nats per target).
    """
    assert np.all(x >= 0) and np.all(x[:, 0] > 0) and np.isfinite(x).all()

    def loss(b):
        px = x @ b
        return float(b.sum() - np.log(px).mean()), 1.0 - np.mean(
            x / px[:, None], axis=0
        )

    k = x.shape[1]
    result = minimize(
        loss,
        np.ones(k) / k,
        method="L-BFGS-B",
        jac=True,
        bounds=[(1e-8, None)] + [(0.0, None)] * (k - 1),
        options={"ftol": 1e-14, "gtol": 1e-9, "maxiter": 600, "maxls": 100},
    )
    b = result.x / result.x.sum()
    gap = float(np.max(np.mean(x / (x @ b)[:, None], axis=0)) - 1)
    assert gap < 1e-5 and abs(b.sum() - 1) < 1e-9, (gap, result)
    return b


class Memory:
    def __init__(self, model):
        self.model = model
        self.n = 0
        self.donor = 0
        self.values = defaultdict(lambda: [0.0, 0.0])

    def add(self, words):
        for u, n in sorted(Counter(words).items()):
            self.values[u][0] += n
            self.n += n
            nb = self.model.neighbours(u)
            if nb:
                self.donor += n
                for w, v in nb:
                    self.values[w][1] += n * v

    def raw(self, w):
        return self.values.get(w, (0.0, 0.0))

    def probabilities(self, w, prior):
        c, s = self.raw(w)
        return (
            c / self.n if self.n else prior,
            s / self.donor if self.donor else prior,
        )


class Book:
    def __init__(self, pp):
        self.pages = {p["pid"] for p in pp}
        self.sheets = {p["sheet"] for p in pp}
        self.chains = {
            g: ceiling.Chain([p for p in pp if p["lang"] == g], ALPHABET, "W", 5)
            for g in "AB"
        }
        self.count = defaultdict(Counter)
        self.memo = {}
        self.charmemo = {}
        self.vocab = Counter(w for p in pp for line in p["lines"] for w in line)
        self.types = sorted(self.vocab)
        self.index = {w: i for i, w in enumerate(self.types)}
        for p in pp:
            for line, start in zip(p["lines"], p["starts"]):
                for key in attributes(p, len(line), start):
                    self.count[key].update(line[1:-1])
        self.mass = {k: sum(v.values()) for k, v in self.count.items()}
        self.deletions = defaultdict(list)
        self.replacements = defaultdict(list)
        for w in self.types:
            if len(w) >= 3:
                for i in range(len(w)):
                    k = w[:i] + w[i + 1 :]
                    self.deletions[k].append(w)
                    self.replacements[i, k].append(w)
        self.static = {}
        self.arrays = {}

    def neighbours(self, u):
        """Training lexicon only. For each donor distribute one unit among one-edit neighbours."""
        if u not in self.memo:
            options = set()
            if len(u) >= 3:
                options.update(self.deletions.get(u, ()))
                for i in range(len(u)):
                    k = u[:i] + u[i + 1 :]
                    if len(k) >= 3 and k in self.vocab:
                        options.add(k)
                    options.update(self.replacements.get((i, k), ()))
                options.discard(u)
            root = [(w, math.sqrt(self.vocab[w])) for w in sorted(options)]
            z = math.fsum(t for w, t in root)
            self.memo[u] = [(w, t / z) for w, t in root]
        return self.memo[u]

    def char(self, g, w):
        if (g, w) not in self.charmemo:
            chain = self.chains[g]
            assert set(w) <= set(ALPHABET)
            q = 1 / (1 - chain.p(ceiling.WS, ceiling.END))
            for i, ch in enumerate(w + ceiling.END):
                q *= chain.p((ceiling.WS + w[:i])[-5:], ch)
            self.charmemo[g, w] = q
        return self.charmemo[g, w]

    def info(self, p, n, start):
        keys = attributes(p, n, start)
        for i, k in enumerate(keys):
            if not self.mass.get(k, 0) or (k[0] in ("H", "B") and p["hand"] is None):
                keys[i] = keys[1]
        return tuple(keys)

    def prior(self, g, w, keys):
        return [self.char(g, w), *[self.count[k][w] / self.mass[k] for k in keys]]

    def vector(self, g, w, keys, mem, recent):
        base = self.prior(g, w, keys)
        return [
            *base,
            *mem.probabilities(w, base[2]),
            *recent.probabilities(w, base[2]),
        ]

    def static_candidates(self, keys, g, coef):
        cache = (keys, tuple(coef))
        if cache not in self.static:
            names = [("char", g), *keys]
            for k in names:
                if k not in self.arrays:
                    if k[0] == "char":
                        self.arrays[k] = np.array([self.char(g, w) for w in self.types])
                    else:
                        self.arrays[k] = np.array(
                            [self.count[k][w] / self.mass[k] for w in self.types]
                        )
            prob = sum(c * self.arrays[k] for k, c in zip(names, coef[:8]))
            self.static[cache] = prob
        return self.static[cache]

    def top5(self, g, keys, memory, coef):
        # Ranking over the training vocabulary plus forms already seen on this page.
        c = coef.copy()
        if len(c) > 8:
            if not memory.n:
                c[2] += c[8]
            if not memory.donor:
                c[2] += c[9]
        prob = self.static_candidates(keys, g, c).copy()
        other = []
        if len(c) > 8:
            a, b = c[8] / max(1, memory.n), c[9] / max(1, memory.donor)
            for w, (x, y) in memory.values.items():
                if w in self.index:
                    prob[self.index[w]] += x * a + y * b
                else:
                    other.append((c[0] * self.char(g, w) + x * a + y * b, w))
        best = np.argpartition(-prob, 4)[:5]
        return [
            w
            for v, w in sorted(
                other + [(prob[i], self.types[i]) for i in best],
                key=lambda t: (-t[0], t[1]),
            )[:5]
        ]


def proposals(book, pages, weights=None):
    """For matched pages the alternative uses exactly the same number of earlier words."""
    assert book.sheets.isdisjoint(p["sheet"] for p in pages)
    streams = {p["pid"]: [w for line in p["lines"] for w in line] for p in pages}
    for p in pages:
        g = p["lang"]
        own = Memory(book)
        donors = []
        if weights is not None and p["hand"] is not None:
            donors = [
                q
                for q in pages
                if q["sheet"] != p["sheet"]
                and all(p[k] == q[k] for k in ("section", "lang", "hand"))
            ]
        # An alternative page with adequate length is chosen without inspecting its vocabulary.
        donor = (
            max(donors, key=lambda q: (len(streams[q["pid"]]), q["pid"]))
            if donors
            else None
        )
        fake = Memory(book)
        for j, (line, start) in enumerate(zip(p["lines"], p["starts"])):
            if len(line) > 2:
                recent = Memory(book)
                for earlier in p["lines"][max(j - 2, 0) : j]:
                    recent.add(earlier)
                keys = book.info(p, len(line), start)
                match = donor is not None and 0 < own.n <= len(streams[donor["pid"]])
                if match:
                    fake.add(streams[donor["pid"]][fake.n : own.n])
                    assert fake.n == own.n
                guesses = {}
                if weights is not None:
                    for m in ["base", "page"]:
                        guesses[m] = book.top5(g, keys, own, weights[g][m])
                # Reveal the target tokens only after building the distributions and shortlists.
                x = np.array([book.vector(g, w, keys, own, recent) for w in line[1:-1]])
                alt = None
                if match:
                    alt = x[:, :10].copy()
                    alt[:, 8:] = [
                        fake.probabilities(w, prior)
                        for w, prior in zip(line[1:-1], x[:, 2])
                    ]
                yield p, j, x, alt, guesses
            own.add(line)


def fit_weights(blocks, f):
    acc = defaultdict(list)
    other = [j for j in blocks if j != f]
    for a, b in (other, other[::-1]):
        model = Book(blocks[a])
        for p, _, x, _, _ in proposals(model, blocks[b]):
            acc[p["lang"]].append(x)
    return {
        g: {k: mixture(np.vstack(rows)[:, :n]) for k, n in MODELS.items()}
        for g, rows in acc.items()
    }


def totals(ps, fields):
    out = []
    for p in ps.values():
        if p["n"]:
            out.append({**p, "sums": {k: float(p["sums"][k]) for k in fields}})
    return {"pages": out, "summary": summarize(out)}


def test(book, pages, weights):
    rows = []

    def record(d, p, vals, n):
        row = d.setdefault(p["pid"], {**meta(p), "n": 0, "sums": Counter()})
        row["n"] += n
        row["sums"].update(vals)

    words = {}
    matched = {}
    lines = {}
    novel = {}
    for p, j, x, alt, guesses in proposals(book, pages, weights):
        co = weights[p["lang"]]
        actual = p["lines"][j][1:-1]
        n = len(actual)
        scores = {m: np.log2(x[:, : len(b)] @ b) for m, b in co.items()}
        base = scores["base"]
        page = scores["page"]
        recent = scores["recent"]
        sums = {
            "base_loss": -base.sum(),
            "page_loss": -page.sum(),
            "recent_loss": -recent.sum(),
            "page_gain": (page - base).sum(),
            "recent_gain": (recent - page).sum(),
            "total_gain": (recent - base).sum(),
            "oov": sum(w not in book.index for w in actual),
            "seen_here": int((x[:, 8] > 0).sum()) if j else 0,
        }
        record(words, p, sums, n)
        if j:
            new = x[:, 8] == 0
            if new.sum():
                record(
                    novel, p, {"page_gain": (page - base)[new].sum()}, int(new.sum())
                )
        if alt is not None:
            other = np.log2(alt @ co["page"])
            record(
                matched,
                p,
                {
                    "over_other": (page - other).sum(),
                    "over_base": (page - base).sum(),
                    "other_over_base": (other - base).sum(),
                },
                n,
            )
        line_scores = {
            k: int(bool(set(actual) & set(guess))) for k, guess in guesses.items()
        }
        line_scores["gain"] = line_scores["page"] - line_scores["base"]
        record(lines, p, line_scores, 1)
        rows.append(
            {
                "pid": p["pid"],
                "index": j,
                "fold": p["fold"],
                "lang": p["lang"],
                "n": n,
                "expected": guesses,
                "hit": line_scores,
                "matched": alt is not None,
            }
        )
    return {"word": words, "line": lines, "matched": matched, "novel": novel}, rows


def run(name):
    pp = corpus.load(name)
    blocks = {f: [p for p in pp if p["fold"] == f] for f in range(3)}
    result = {"weights": {}, "components": COMPONENTS}
    full = defaultdict(dict)
    predictions = []
    for f, held in blocks.items():
        train = [p for p in pp if p["fold"] != f]
        wt = fit_weights(blocks, f)
        result["weights"][f] = {
            g: {m: b.tolist() for m, b in by.items()} for g, by in wt.items()
        }
        model = Book(train)
        data, rows = test(model, held, wt)
        for key, d in data.items():
            full[key].update(d)
        predictions.extend(rows)
        if f == 0:
            checks(model, held)
    for key, fields in [
        ("word", ["base_loss", "page_gain", "recent_gain", "oov"]),
        ("line", ["base", "page", "gain"]),
        ("matched", ["over_other", "over_base", "other_over_base"]),
        ("novel", ["page_gain"]),
    ]:
        d = full[key]
        result[key] = r = totals(d, list(next(iter(d.values()))["sums"]))
        print_stats(name + " " + key, r["summary"], fields)
    assert result["word"]["summary"]["AB"]["n"] == sum(
        max(len(l) - 2, 0) for p in pp for l in p["lines"]
    )
    save("forecast_" + name, result)
    save("guesses_" + name, predictions)


def checks(model, pages):
    # Donors and neighbours define proper distributions even when a spelling is unseen.
    for p in pages[:4]:
        history = Memory(model)
        for line in p["lines"]:
            history.add(line)
        assert abs(sum(v[0] for v in history.values.values()) - history.n) < 1e-6
        assert abs(sum(v[1] for v in history.values.values()) - history.donor) < 1e-6
        for word in p["lines"][0]:
            assert {w for w, _ in model.neighbours(word)} == {
                w for w in model.types if voy.near(w, word)
            }
        reverse = {**p, "lines": [l[::-1] for l in p["lines"]]}
        x0 = list(proposals(model, [p]))
        x1 = list(proposals(model, [reverse]))
        for a, b in zip(x0, x1, strict=True):
            assert np.allclose(a[2], b[2][::-1], rtol=1e-10, atol=1e-15)


if __name__ == "__main__":
    for name in corpus.FILES:
        run(name)

"""One-sided, normalised word forecasts for the 2x2 test and the additional line-memory comparison."""

import json
import math
import sys
from collections import Counter, defaultdict, deque
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(1, str(Path(__file__).resolve().parents[2] / "scripts"))
import ceiling
import corpus
import exchange as X
import forecast as F
from analysis_utils import meta, print_stats, save

LETTERS = F.ALPHABET
IDX = {x: i for i, x in enumerate(LETTERS)}
MODES = {
    "all": list(range(10)),
    "all_line": list(range(10)) + [16, 17],
    "windows": list(range(16)),
    "windows_line": list(range(18)),
}


class Tables:
    def __init__(self, train):
        self.book = F.Book(train)
        self.r = {}
        self.first = {}
        self.near = {}
        self.eye = np.eye(len(LETTERS))
        for g in "AB":
            score = X.junction([p for p in train if p["lang"] == g])
            self.r[g] = np.array(
                [[math.exp(score(a, b)) for b in LETTERS] for a in LETTERS]
            )
            chain = self.book.chains[g]
            nonempty = 1 - chain.p(ceiling.WS, ceiling.END)
            self.first["char", g] = np.array(
                [chain.p(ceiling.WS, b) / nonempty for b in LETTERS]
            )
        for k, c in self.book.count.items():
            a = np.zeros(len(LETTERS))
            for w, n in c.items():
                a[IDX[w[0]]] += n
            if a.sum() > 0:
                self.first[k] = a / a.sum()
        assert all(abs(q.sum() - 1) < 1e-10 for q in self.first.values())

    def donor(self, w):
        if w not in self.near:
            a = np.zeros(len(LETTERS))
            ns = self.book.neighbours(w)
            for x, v in ns:
                a[IDX[x[0]]] += v
            self.near[w] = (self.eye[IDX[w[0]]], ns, a)
        return self.near[w]


class History:
    def __init__(self, tab, limit=None):
        self.tab = tab
        self.limit = limit
        self.queue = deque()
        self.copies = Counter()
        self.neighbours = Counter()
        self.exact_mass = np.zeros(len(LETTERS))
        self.near_mass = np.zeros(len(LETTERS))
        self.donor_count = 0

    def change(self, w, delta):
        q, ns, a = self.tab.donor(w)
        self.copies[w] += delta
        self.exact_mass += delta * q
        if ns:
            self.near_mass += delta * a
            self.donor_count += delta
            for v, s in ns:
                self.neighbours[v] += delta * s

    def push(self, w):
        self.change(w, 1)
        self.queue.append(w)
        if self.limit and len(self.queue) > self.limit:
            self.change(self.queue.popleft(), -1)

    def view(self, w, prior, first):
        n = len(self.queue)
        m = self.donor_count
        c = self.copies[w] / n if n else prior
        s = max(self.neighbours[w], 0.0) / m if m else prior
        q = self.exact_mass / n if n else first
        a = self.near_mass / m if m else first
        return [c, s], [q, a]


def features(tab, pages, do_pair):
    assert tab.book.sheets.isdisjoint(p["sheet"] for p in pages)
    result = []
    for p in pages:
        g = p["lang"]
        prefix = History(tab)
        memory = [History(tab, k) for k in (None, 3, 8, 20)]
        n = 0
        for line, start in zip(p["lines"], p["starts"]):
            local = History(tab)
            keys = tab.book.info(p, len(line), start)
            prior_first = [tab.first[k] for k in [("char", g), *keys]]
            for j, w in enumerate(line):
                if 0 < j < len(line) - 1:
                    n += 1
                    prev = IDX[line[j - 1][-1]]
                    lift = tab.r[g][prev]
                    r = lift[IDX[w[0]]]
                    probs = tab.book.prior(g, w, keys)
                    first = prior_first.copy()
                    if do_pair:
                        v, q = prefix.view(w, probs[2], first[2])
                        raw = np.array(probs + v)
                        normal = np.stack(first + q) @ lift
                    else:
                        raw = normal = None
                    for ctx in [*memory, local]:
                        v, q = ctx.view(w, probs[2], first[2])
                        probs.extend(v)
                        first.extend(q)
                    first_arr = np.stack(first)
                    den = first_arr @ lift
                    assert np.all(den > 0)
                    if n <= 5:
                        assert np.allclose(first_arr.sum(axis=1), 1)
                        assert np.allclose((first_arr * lift).sum(axis=1) / den, 1)
                    x = (np.array(probs) * r) / den
                    result.append((p, x, raw, normal, r))
                for ctx in [*memory, local]:
                    ctx.push(w)
            if do_pair:
                for w in line:
                    prefix.push(w)
    return result


def selection(blocks, f, cache):
    train = [i for i in blocks if i != f]
    rows = defaultdict(list)
    for a, b in (train, train[::-1]):
        if (a, b) not in cache:
            samples = features(Tables(blocks[a]), blocks[b], False)
            cache[a, b] = {
                g: np.stack([t[1] for t in samples if t[0]["lang"] == g]) for g in "AB"
            }
        for g in "AB":
            rows[g].append(cache[a, b][g])
    return {
        g: {k: F.mixture(np.vstack(v)[:, cols]) for k, cols in MODES.items()}
        for g, v in rows.items()
    }


def run(name):
    old = json.loads((corpus.OUT / f"forecast_{name}.json").read_text())
    pages = corpus.load(name)
    blocks = {f: [p for p in pages if p["fold"] == f] for f in range(3)}
    cache = {}
    weights = {}
    allrows = []
    for f, held in blocks.items():
        fitted = selection(blocks, f, cache)
        weights[f] = {
            g: {k: b.tolist() for k, b in dd.items()} for g, dd in fitted.items()
        }
        tab = Tables([p for p in pages if p["fold"] != f])
        rows = features(tab, held, True)
        grouped = defaultdict(list)
        for p, *rest in rows:
            grouped[p["pid"]].append(rest)
        for p in held:
            g = p["lang"]
            if p["pid"] not in grouped:
                continue
            corrected, x, z, r = map(np.array, zip(*grouped[p["pid"]]))
            prob = {}
            for m in ["base", "page"]:
                b = np.array(old["weights"][str(f)][g][m])
                n = len(b)
                prob[m] = np.log2(x[:, :n] @ b)
                prob[m + "_edge"] = prob[m] + np.log2(r / (z[:, :n] @ b))
            for m, cols in MODES.items():
                prob[m] = np.log2(corrected[:, cols] @ fitted[g][m])
            metrics = {k + "_loss": -v for k, v in prob.items()}
            for before, after, key in [
                ("base", "page", "page"),
                ("base", "base_edge", "edge"),
                ("page", "page_edge", "edge_over_page"),
                ("base_edge", "page_edge", "page_over_edge"),
                ("base", "page_edge", "joint"),
                ("all", "all_line", "line_no_windows"),
                ("all", "windows", "window_gain"),
                ("windows", "windows_line", "line_after_windows"),
            ]:
                metrics[key] = prob[after] - prob[before]
            metrics["interaction"] = (
                metrics["joint"] - metrics["page"] - metrics["edge"]
            )
            allrows.append(
                {
                    **meta(p),
                    "n": len(x),
                    "sums": {k: float(v.sum()) for k, v in metrics.items()},
                }
            )
    out = {"pages": allrows, "summary": F.summarize(allrows), "weights": weights}
    for g in ("AB", "A", "B"):
        prev = old["word"]["summary"][g]
        current = out["summary"][g]
        assert current["n"] == prev["n"]
        for k in ("base_loss", "page_loss"):
            assert abs(current["stats"][k]["mean"] - prev["stats"][k]["mean"]) < 1e-9
    print_stats(
        name + " joint",
        out["summary"],
        ["page", "edge", "joint", "page_over_edge", "edge_over_page", "interaction"],
    )
    print_stats(
        name + " time",
        out["summary"],
        ["line_no_windows", "window_gain", "line_after_windows"],
    )
    save("joint_" + name, out)


if __name__ == "__main__":
    for name in corpus.FILES:
        run(name)

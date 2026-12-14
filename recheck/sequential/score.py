"""Page numerators and denominators for both synthetic and actual texts."""

import csv
import gzip
import itertools
import json
import sys
import time
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine as E
import voy
from engine import F, X


@lru_cache(maxsize=65000)
def holes(w):
    return tuple(w[:j] + w[j + 1 :] for j in range(len(w)))


def page_near(counts):
    """Count each pair once, with token multiplicities and deduplicated deletion sites."""
    words = {w: n for w, n in counts.items() if len(w) >= 3}
    seen = defaultdict(int)
    pairs = 0
    for w, n in words.items():
        keys = holes(w)
        pairs += n * sum(words.get(s, 0) for s in set(keys))
        for key in enumerate(keys):
            pairs += n * seen[key]
            seen[key] += n
    return pairs


ABC = {c: i for i, c in enumerate(E.LETTERS)}
N = len(ABC)


def contrasts(rule):
    """Precompute which of two junction pairings wins, including ties."""
    v = np.array([[rule(a, b) for b in ABC] for a in ABC])
    x, y = np.divmod(np.arange(N * N), N)
    d = (
        v[x, y][:, None]
        + v[x, y][None, :]
        - v[x[:, None], y[None, :]]
        - v[x[None, :], y[:, None]]
    )
    return ((d > 1e-10).astype(np.int8) - (d < -1e-10).astype(np.int8)) + 1


@lru_cache(maxsize=256)
def indices(lengths):
    row = np.repeat(np.arange(len(lengths)), lengths)
    i, j = np.triu_indices(len(row), 1)
    ok = row[i] != row[j]
    return i[ok].astype(np.int32), j[ok].astype(np.int32)


def break_test(table, lines, starts):
    inner = [
        N * ABC[w[-1]] + ABC[v[0]]
        for line in lines
        for w, v in itertools.pairwise(line)
    ]
    cross = [
        N * ABC[lines[i - 1][-1][-1]] + ABC[line[0][0]]
        for i, line in enumerate(lines)
        if i and not starts[i]
    ]
    if len(cross) < 2:
        return None

    def measure(seq, sizes):
        a, b = indices(sizes)
        if not len(a):
            return None
        seq = np.asarray(seq, dtype=np.int32)
        return table[seq[a], seq[b]].mean() / 2

    i = measure(inner, tuple(len(line) - 1 for line in lines))
    c = measure(cross, (1,) * len(cross))
    if i is not None:
        return float(i), float(c)
    return None


class Scorer:
    def __init__(self, gen, name, fold):
        self.book = gen.book
        self.rules = gen.rules
        self.tables = {g: contrasts(rule) for g, rule in self.rules.items()}
        weights = E.read_old("forecast_" + name)["weights"][str(fold)]
        self.weights = {
            g: {k: np.array(v) for k, v in w.items()} for g, w in weights.items()
        }
        self.base = {}

    def page(self, p, lines):
        assert len(lines) == len(p["sizes"]) and [len(l) for l in lines] == p["sizes"]
        book = self.book
        g = p["lang"]
        score = self.rules[g]
        coef = self.weights[g]
        history = F.Memory(book)
        seen = set()
        s = Counter()
        for j, line in enumerate(lines):
            mid = line[1:-1]
            if mid:
                s["eligible"] += 1
                s["target"] += len(mid)
                s["unknown"] += sum(w not in book.index for w in mid)
                if j:
                    s["after"] += len(mid)
                    s["seen"] += sum(w in seen for w in mid)
                keys = book.info(p, len(line), p["starts"][j])
                if (g, keys) not in self.base:
                    self.base[g, keys] = book.top5(g, keys, history, coef["base"])
                guess = book.top5(g, keys, history, coef["page"])
                true = set(mid)
                s["basehit"] += int(bool(true.intersection(self.base[g, keys])))
                s["pagehit"] += int(bool(true.intersection(guess)))
                for a, b in itertools.combinations(range(1, len(line) - 1), 2):
                    if line[a] == line[b]:
                        continue
                    d = X.delta(line, a, b, score)
                    s["trials"] += 1
                    s["right"] += 0.5 if abs(d) < 1e-10 else int(d > 0)
            history.add(line)
            seen.update(line)
            for lag in (1, 2):
                suffix = str(lag)
                pairs = list(zip(line, line[lag:]))
                s["n" + suffix] += len(pairs)
                s["same" + suffix] += sum(a == b for a, b in pairs)
                s["near" + suffix] += sum(voy.near(a, b) for a, b in pairs)
            s["core_n"] += max(0, len(mid) - 1)
            s["core_same"] += sum(a == b for a, b in itertools.pairwise(mid))
            s["core_near"] += sum(voy.near(a, b) for a, b in itertools.pairwise(mid))
            s["first_q"] += int(line[0].startswith("q"))
            s["last_m"] += int(line[-1].endswith("m"))
            s["horizon"] += len(line)
        s["linecount"] = len(lines)
        edge = break_test(self.tables[g], lines, p["starts"])
        s["paired"] = int(edge is not None)
        s["inner"], s["cross"] = edge or (0, 0)
        stream = list(itertools.chain.from_iterable(lines))
        n = len(stream)
        counts = Counter(stream)
        s["pairs"] = n * (n - 1) // 2
        s["anynear"] = page_near(counts)
        s["anysame"] = sum(k * (k - 1) // 2 for k in counts.values())
        s["forms"] = len(counts)
        s["once"] = sum(k == 1 for k in counts.values())
        for d in (10, 30):
            label = str(d)
            s["n" + label] = max(n - d, 0)
            s["same" + label] = sum(a == b for a, b in zip(stream, stream[d:]))
            s["near" + label] = sum(voy.near(a, b) for a, b in zip(stream, stream[d:]))
        return {key: s[key] for key in FIELDS}


FIELDS = [
    "eligible",
    "target",
    "unknown",
    "after",
    "seen",
    "basehit",
    "pagehit",
    "trials",
    "right",
    "n1",
    "same1",
    "near1",
    "n2",
    "same2",
    "near2",
    "core_n",
    "core_same",
    "core_near",
    "first_q",
    "last_m",
    "horizon",
    "linecount",
    "paired",
    "inner",
    "cross",
    "pairs",
    "anynear",
    "anysame",
    "forms",
    "once",
    "n10",
    "same10",
    "near10",
    "n30",
    "same30",
    "near30",
]


def texts(name, f, test, quick=False):
    yield "real", 0, {p["pid"]: p["lines"] for p in test}
    marker = "demo-" if quick else ""
    with gzip.open(E.RAW / f"{marker}{name}-{f}.jsonl.gz", "rt") as source:
        for line in source:
            yield json.loads(line)


def run(job):
    name, f, quick = job
    t0 = time.monotonic()
    gen, test = E.model(name, f)
    scorer = Scorer(gen, name, f)
    shapes = [E.layout(p) for p in test]
    prefix = "demo-" if quick else ""
    target = E.OUT / f"{prefix}metrics_{name}_{f}.csv.gz"
    temp = target.with_suffix(".tmp")
    with gzip.open(temp, "wt", encoding="utf-8", compresslevel=4, newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["mode", "rep", "pid", "sheet", "group", "fold", *FIELDS])
        ids = {p["pid"] for p in test}
        for mode, rep, written in texts(name, f, test, quick):
            assert ids == set(written)
            for p in shapes:
                pid = p["pid"]
                stats = scorer.page(p, written[pid])
                writer.writerow(
                    [mode, rep, pid, p["sheet"], p["lang"], f, *stats.values()]
                )
            if rep == 0 or (rep + 1) % 20 == 0:
                print(
                    name, f, mode, rep + 1, round(time.monotonic() - t0, 1), flush=True
                )
    temp.replace(target)


if __name__ == "__main__":
    E.execute(run)

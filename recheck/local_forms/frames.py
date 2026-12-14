"""Fixed train/test splits and symmetric opportunities. The centre never supplies a donor."""

import json
import sys
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "data/local-forms-2026-12-14"
OUT.mkdir(exist_ok=True, parents=True)
sys.path.insert(0, str(ROOT / "recheck/line_process"))
import corpus
import pagecov as pc
import voy

READINGS = ("ZL", "RF", "IT")
BANDS = ((1, 1), (2, 2), (3, 4), (5, 8), (9, 20), (21, 40), (41, 80))
MODES = ("main", "unrestricted", "clear", "glyph", "rare", "single", "within", "across")
METAS = ["pid", "sheet", "group", "fold"]


def split(name):
    pp = corpus.load(name)
    return {f: [p for p in pp if p["fold"] == f] for f in range(3)}


def training(blocks, fold):
    return [p for f, group in blocks.items() if f != fold for p in group]


def lexicon(train):
    return Counter(w for p in train for line in p["lines"] for w in line)


def meta(p):
    return {"pid": p["pid"], "sheet": p["sheet"], "fold": p["fold"], "group": p["lang"]}


@lru_cache(maxsize=60000)
def gl(w):
    return tuple(pc.glyphs(w))


@lru_cache(maxsize=300000)
def related(u, v):
    return voy.near(u, v)


class Frame:
    def __init__(self, p, ref, mode="main"):
        self.p = p
        self.mode = mode
        self.words = []
        self.rows = []
        self.slots = []
        self.source = []
        self.target = []
        self.groups = defaultdict(list)
        self.key = {}
        cnt = Counter(w for l in p["lines"] for w in l)
        a, b = (2, 5) if mode == "rare" else (0, 1)
        for j, (line, seps) in enumerate(zip(p["lines"], p["seps"], strict=True)):
            for t, w in enumerate(line):
                i = len(self.words)
                x = gl(w) if mode == "glyph" else w
                self.words.append(x)
                self.rows.append(j)
                self.slots.append(t)
                if len(x) < 3 or not 0 < t < len(line) - 1:
                    continue
                if mode == "clear" and not seps[t] == seps[t + 1] == ".":
                    continue
                if ref[w] >= b:
                    self.source.append(i)
                    key = (x[0], x[-1]) if mode != "unrestricted" else None
                    self.key[i] = key
                    self.groups[key].append(i)
                elif ref[w] <= a and (mode != "single" or cnt[w] == 1):
                    self.target.append(i)
        self.source = set(self.source)
        assert not self.source.intersection(self.target)
        self.count = {
            k: Counter(self.words[i] for i in idx) for k, idx in self.groups.items()
        }

    def pairs(self, i, limit=8):
        for d in range(1, min(i + 1, len(self.words) - i, limit + 1)):
            a, b = i - d, i + d
            if a not in self.source or b not in self.source:
                continue
            if self.mode == "within" and self.rows[a] != self.rows[b]:
                continue
            if self.mode == "across" and (
                self.rows[a] == self.rows[i] or self.rows[b] == self.rows[i]
            ):
                continue
            yield d, a, b

    def mean(self, i, y):
        key = self.key[i]
        return sum(n for x, n in self.count[key].items() if related(y, x)) / len(
            self.groups[key]
        )

    def reversed(self):
        rev = {**self.p, "lines": [l[::-1] for l in self.p["lines"][::-1]]}
        rev["seps"] = [[".", *s[1:][::-1]] for s in self.p["seps"][::-1]]
        return rev


def bootstrap(df, reps=20000):
    """Weights over the provided sheet totals; input is sorted by group then sheet."""
    assert (
        not df.duplicated(["group", "sheet"]).any() and df.group.is_monotonic_increasing
    )
    rng = np.random.default_rng(20261214)
    n = (df.group == "A").sum()
    return np.concatenate(
        [rng.multinomial(t, [1 / t] * t, reps) for t in (n, len(df) - n) if t], axis=1
    ).astype(float)


def save(name, value):
    (OUT / name).write_text(
        json.dumps(value, ensure_ascii=False, allow_nan=False, indent=1) + "\n"
    )

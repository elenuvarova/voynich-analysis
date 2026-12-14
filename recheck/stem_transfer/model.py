"""Predict a masked edge on a familiar stem. Supports do not use the target boundary glyph."""

import math
import sys
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import logsumexp

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "data/stem-transfer-2026-12-14"
OUT.mkdir(exist_ok=True, parents=True)
sys.path.insert(0, str(ROOT / "recheck/local_forms"))
import frames as F

TASKS = ("R1", "L1", "R2", "L2")
BASE = [f"{g}_{d}" for g in ("token", "type", "group") for d in range(6)] + [
    "one",
    "near",
    "outer",
    "inner",
]
EXTRA = ["max_co", "mean_co", "max_lift", "mean_lift", "weighted_lift", "seen_pair"]
ZIP = {"method": "gzip", "mtime": 0}


@lru_cache(maxsize=500000)
def parts(w, task, unit):
    v = F.gl(w) if unit == "glyph" else tuple(w)
    k = int(task[1])
    if task[0] == "L":
        v = v[::-1]
    return v[:-k], v[-k:]


def show(s, task):
    return "".join(s if task[0] == "R" else s[::-1])


class Dictionary:
    def __init__(self, train, task, unit):
        self.task = task
        self.unit = unit
        self.names = defaultdict(Counter)
        self.counts = defaultdict(Counter)
        self.cache = {}
        self.profiles = {}
        for p in train:
            for line in p["lines"]:
                for w in line:
                    s, e = parts(w, task, unit)
                    if len(s) < 3:
                        continue
                    self.names[s][e] += 1
                    for i in range(min(5, len(s)) + 1):
                        z = s[-i:] if i else ()
                        for g in ("*", p["lang"]):
                            self.counts[g, z][e] += 1
                        if self.names[s][e] == 1:
                            self.counts["type", z][e] += 1
        kinds = self.counts["type", ()]
        self.edges = [
            e for e in sorted(kinds, key=lambda e: (-kinds[e], e))[:32] if kinds[e] >= 4
        ]
        self.members = defaultdict(set)
        for s, forms in self.names.items():
            for e in forms:
                self.members[e].add(s)
        self.boundaries = defaultdict(set)
        for s in self.names:
            self.boundaries[s[-1]].add(s)
        self.co = {}

    def split(self, w):
        return parts(w, self.task, self.unit)

    def options(self, s):
        if s not in self.cache:
            self.cache[s] = [
                e
                for e in self.edges
                if e not in self.names[s]
                and self.split(show(s + e, self.task)) == (s, e)
            ]
        return self.cache[s]

    def association(self, s, a, e):
        z = s[-1]
        key = (z, a, e)
        if key not in self.co:
            banned = self.boundaries[z]
            x, y = self.members[a], self.members[e]
            n = len(self.names) - len(banned)
            cx = len(x) - len(x & banned)
            cy = len(y) - len(y & banned)
            joint = len((x & y) - banned)
            # Five pseudo-stems at background prevalence, and half-count smoothing.
            bg = (cy + 0.5) / (n + 1)
            lift = math.log((joint + 5 * bg + 0.5) / (cx + 6) / bg) if cx else 0.0
            self.co[key] = (joint, lift)
        return self.co[key]

    def features(self, s, g):
        if (s, g) in self.profiles:
            return self.profiles[s, g]
        edges = self.options(s)
        known = self.names[s]
        scores = []
        supports = []
        for e in edges:
            base = [
                math.log(self.counts[src, s[-i:] if i else ()][e] + 0.5)
                for src in ("*", "type", g)
                for i in range(6)
            ]
            close = [
                a for a in known if sum(l != r for l, r in zip(a, e, strict=True)) == 1
            ]
            base.extend(
                [
                    float(bool(close)),
                    math.log1p(sum(known[a] for a in close)),
                    math.log1p(sum(known[a] for a in known if a[-1] == e[-1])),
                    math.log1p(sum(known[a] for a in known if a[0] == e[0])),
                ]
            )
            assoc = [(self.association(s, a, e), a) for a in known]
            supports.append(max(assoc))
            co = [math.log1p(j) for (j, _), a in assoc]
            lift = [v for (_, v), a in assoc]
            extra = [
                max(co),
                sum(co) / len(co),
                max(lift),
                sum(lift) / len(lift),
                sum(known[a] * v for (_, v), a in assoc) / known.total(),
                float(max(co) > 0),
            ]
            scores.append(base + extra)
        arr = np.array(scores)
        self.profiles[s, g] = (arr - arr.mean(axis=0), supports)
        return self.profiles[s, g]

    def valid(self, w):
        s, e = self.split(w)
        if s not in self.names or e in self.names[s] or e not in self.edges:
            return None
        cand = self.options(s)
        if len(cand) < 2 or e not in cand:
            return None
        return s, e, cand.index(e)

    def queries(self, test):
        for p in test:
            for i, line in enumerate(p["lines"], 1):
                for j, w in enumerate(line[1:-1], 2):
                    v = self.valid(w)
                    if v:
                        yield p, i, j, w, v


def fit(rows, widths=None):
    # Each row contains centred logits for a genuine conditional choice.
    x = np.concatenate([a for a, _ in rows])
    ix = np.cumsum([0] + [len(a) for a, _ in rows])
    y = ix[:-1] + np.array([j for _, j in rows])
    owner = np.repeat(np.arange(len(rows)), np.diff(ix))
    weights = []
    for n in widths or (len(BASE), len(BASE) + len(EXTRA)):
        z = x[:, :n].copy()
        target = z[y].sum(axis=0)

        def loss(w, z=z, target=target):
            pred = z @ w
            top = np.maximum.reduceat(pred, ix[:-1])
            exp = np.exp(pred - top[owner])
            total = np.add.reduceat(exp, ix[:-1])
            return float((top + np.log(total)).sum() - target @ w + 5 * w @ w), z.T @ (
                exp / total[owner]
            ) - target + 10 * w

        r = minimize(
            loss,
            np.zeros(n),
            jac=True,
            method="L-BFGS-B",
            options={"ftol": 1e-12, "gtol": 1e-7, "maxiter": 500},
        )
        assert r.success and np.max(np.abs(r.jac)) / len(rows) < 1e-5, r.message
        weights.append(np.pad(r.x, (0, x.shape[1] - n)))
    return np.stack(weights, axis=1)


def predict(model, s, g, weights, cache):
    if (s, g) not in cache:
        x, supports = model.features(s, g)
        logits = x @ weights
        pred = (logits - logsumexp(logits, axis=0)) / np.log(2)
        assert np.allclose(np.exp2(pred).sum(axis=0), 1) and np.isfinite(pred).all()
        cache[s, g] = (pred, supports)
    return cache[s, g]

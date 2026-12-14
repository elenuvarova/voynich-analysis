"""Cross-fitted masked-glyph estimates. All candidate constraints use only visible glyphs."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import logsumexp

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "data/word-slots-2026-12-14"
OUT.mkdir(exist_ok=True, parents=True)
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "recheck/local_forms"))
import alignment as A
import frames as F
import slotgen

LOCAL = [
    "all",
    "left",
    "right",
    "pair",
    "group",
    "group_left",
    "group_right",
    "group_pair",
]
POS = [
    "index",
    "reverse",
    "length",
    "place",
    "place_left",
    "place_right",
    "index_left",
    "reverse_right",
]
WIDE = [
    "left2",
    "right2",
    "left3",
    "right3",
    "two_two",
    "three_three",
    "one_two",
    "two_one",
    "first",
    "last",
    "edges",
    "first_left",
    "last_right",
]
SIMPLE = LOCAL + POS
BASE = SIMPLE + WIDE
NAMES = BASE + ["profile", "template"]
MODELS = {
    "local": LOCAL,
    "place": SIMPLE,
    "wide": BASE,
    "profile": BASE + ["profile"],
    "template": BASE + ["template"],
    "both": NAMES,
}
DIFF = {
    "pos_gain": ("place", "local"),
    "far": ("wide", "place"),
    "aligned": ("profile", "wide"),
    "fixed": ("template", "wide"),
    "joint": ("both", "wide"),
    "profile_added": ("both", "template"),
    "template_added": ("both", "profile"),
}
ZIP = {"method": "gzip", "mtime": 0}


def contexts(w, j, g):
    a, b = w[j - 1], w[j + 1]
    n = len(w)
    r = n - j - 1
    x = w[max(0, j - 2) : j]
    y = w[j + 1 : j + 3]
    u = w[max(0, j - 3) : j]
    v = w[j + 1 : j + 4]
    return (
        0,
        a,
        b,
        (a, b),
        g,
        (g, a),
        (g, b),
        (g, a, b),
        j,
        r,
        n,
        (n, j),
        (n, j, a),
        (n, j, b),
        (j, a),
        (r, b),
        x,
        y,
        u,
        v,
        (x, y),
        (u, v),
        (a, y),
        (x, b),
        w[0],
        w[-1],
        (w[0], w[-1]),
        (w[0], a),
        (w[-1], b),
    )


class Fold:
    def __init__(self, train, param=None):
        self.ref = F.lexicon(train)
        self.counts = [defaultdict(lambda: np.zeros(A.G)) for name in BASE]
        symbols = Counter()
        for (text, g), num in Counter(
            (w, p["lang"]) for p in train for line in p["lines"] for w in line
        ).items():
            w = F.gl(text)
            symbols[w] += num
            for j in range(1, len(w) - 1):
                for d, k in zip(self.counts, contexts(w, j, g), strict=True):
                    d[k][A.INDEX[w[j]]] += num
        if param is None:
            self.param, self.trace = A.fit(symbols)
        else:
            self.param = param
        self.cache = {}

    def features(self, pages):
        obs = []
        index = {}
        for p in pages:
            for i, line in enumerate(p["lines"], 1):
                for z, word in enumerate(line[1:-1], 2):
                    if word in self.ref:
                        continue
                    w = F.gl(word)
                    if not 5 <= len(w) <= 10:
                        continue
                    key = (word, p["lang"])
                    index.setdefault(key, len(index))
                    obs.append((p, i, z, word, key))
        m = sum(len(F.gl(x)) - 2 for x, g in index)
        scores = np.zeros((m, A.G, len(NAMES)), dtype=np.float32)
        allowed = np.zeros((m, A.G), bool)
        answer = np.zeros(m, int)
        slot = A.masked(self.param, [F.gl(x) for x, g in index])
        rows = {}
        cursor = 0
        zero = np.zeros(A.G)
        for t, (text, g) in enumerate(index):
            w = F.gl(text)
            rows[text, g] = []
            for j in range(1, len(w) - 1):
                u = cursor
                cursor += 1
                rows[text, g].append(u)
                answer[u] = A.INDEX[w[j]]
                scores[u, :, : len(BASE)] = np.log(
                    np.array(
                        [
                            d.get(k, zero)
                            for d, k in zip(self.counts, contexts(w, j, g), strict=True)
                        ]
                    ).T
                    + 0.25
                )
                scores[u, :, -2] = np.log(slot[t, j])
                hole = (w[:j], w[j + 1 :])
                if hole not in self.cache:
                    cand = [w[:j] + (c,) + w[j + 1 :] for c in A.LETTERS]
                    words = ["".join(z) for z in cand]
                    self.cache[hole] = (
                        [
                            v not in self.ref and F.gl(v) == z
                            for v, z in zip(words, cand, strict=True)
                        ],
                        [bool(slotgen.G.fullmatch(v)) for v in words],
                    )
                allowed[u], scores[u, :, -1] = self.cache[hole]
                assert allowed[u, answer[u]]
        assert (allowed.sum(axis=1) >= 2).all() and np.isfinite(scores).all()
        scores -= scores.mean(axis=1, keepdims=True)
        return scores, allowed, answer, obs, rows


def samples(fold, pages):
    x, ok, y, obs, rows = fold.features(pages)
    w = np.zeros(len(y))
    for _, _, _, _, key in obs:
        w[rows[key]] += 1 / len(rows[key])
    return x, ok, y, w


def fit(first, second):
    x, ok, y, w = [np.concatenate([a, b]) for a, b in zip(first, second, strict=True)]
    i, j = np.where(ok)
    ix = np.r_[0, np.flatnonzero(np.diff(i)) + 1]
    features = x[i, j].astype(float)
    target = w @ x[np.arange(len(y)), y]
    weights = {}
    for name, keys in MODELS.items():
        subset = [NAMES.index(k) for k in keys]
        z = features[:, subset].copy()
        t = target[subset]

        def loss(a, z=z, t=t):
            logit = z @ a
            top = np.maximum.reduceat(logit, ix)
            exp = np.exp(logit - top[i])
            denom = np.add.reduceat(exp, ix)
            return w @ (top + np.log(denom)) - t @ a + 2 * a @ a, z.T @ (
                exp * (w / denom)[i]
            ) - t + 4 * a

        res = minimize(
            loss,
            np.zeros(len(keys)),
            jac=True,
            method="L-BFGS-B",
            options={"maxiter": 400, "ftol": 1.0e-12, "gtol": 1.0e-7},
        )
        assert res.success and np.max(np.abs(res.jac)) / w.sum() < 1.0e-5, (
            name,
            res.message,
        )
        vector = np.zeros(len(NAMES))
        vector[subset] = res.x
        weights[name] = vector
    return np.stack(list(weights.values()), axis=1)


def evaluate(fold, pages, weights):
    x, ok, y, obs, rows = fold.features(pages)
    logits = x @ weights
    logits[~ok] = -np.inf
    probs = (logits - logsumexp(logits, axis=1, keepdims=True)) / np.log(2)
    assert np.allclose(np.exp2(probs).sum(axis=1), 1)
    true = probs[np.arange(len(y)), y]
    guess = probs.argmax(axis=1)
    result = []
    for p, line, pos, word, k in obs:
        for j, r in enumerate(rows[k], 1):
            glyphs = F.gl(word)
            entry = dict(
                **F.meta(p),
                line=line,
                position=pos,
                word=word,
                length=len(glyphs),
                index=j + 1,
                glyph=glyphs[j],
                covered=int(bool(slotgen.G.fullmatch(word))),
                options=int(ok[r].sum()),
            )
            for c, model in enumerate(MODELS):
                entry[model] = true[r, c]
                entry[model + "_hit"] = int(guess[r, c] == y[r])
                entry[model + "_guess"] = A.LETTERS[guess[r, c]]
            result.append(entry)
    df = pd.DataFrame(result)
    for k, (a, b) in DIFF.items():
        df[k] = df[a] - df[b]
    return df


def run(name):
    parts = F.split(name)
    inside = {}
    history = {}
    for f, group in parts.items():
        inner = Fold(group)
        history[f"inner{f}"] = inner.trace
        for h in parts:
            if h != f:
                inside[f, h] = samples(inner, parts[h])
    result = []
    for f, held in parts.items():
        i, j = [q for q in parts if q != f]
        coef = fit(inside.pop((i, j)), inside.pop((j, i)))
        train = parts[i] + parts[j]
        assert {p["sheet"] for p in train}.isdisjoint(p["sheet"] for p in held)
        fold = Fold(train)
        history[f"outer{f}"] = fold.trace
        n = A.check(fold.param)
        df = evaluate(fold, held, coef)
        print(name, f, len(df), "exhaustive checks", n, flush=True)
        result.append(df)
        pd.DataFrame(coef, index=NAMES, columns=list(MODELS)).to_csv(
            OUT / f"weights_{name}_{f}.csv"
        )
        pd.DataFrame(fold.param[:, :-1], columns=A.LETTERS + ["skip"]).to_csv(
            OUT / f"profile_{name}_{f}.csv", index=False
        )
    (OUT / f"trace_{name}.json").write_text(json.dumps(history))
    df = pd.concat(result, ignore_index=True)
    assert len(df) == {"ZL": 11520, "RF": 10583, "IT": 11698}[name]
    assert not df.duplicated(["pid", "line", "position", "index"]).any()
    df.to_csv(OUT / f"masks_{name}.csv.gz", compression=ZIP, index=False)
    print(
        name,
        df.groupby(["pid", "line", "position"])[list(DIFF)]
        .mean()
        .mean()
        .round(5)
        .to_dict(),
        flush=True,
    )


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor

    with ProcessPoolExecutor(max_workers=3) as pool:
        list(pool.map(run, F.READINGS))

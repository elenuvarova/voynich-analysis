"""Logistic placement of a supplied pair on other bifolia and for other spellings."""

import argparse
import string
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data_pairs as D

MODES = ("main", "clear", "glyph", "cross")
LETTERS = tuple(string.ascii_lowercase + "'") + ("ch", "sh", "cth", "ckh", "cfh", "cph")
ID = {c: i for i, c in enumerate(LETTERS)}
P = len(LETTERS)
LAY = 6
RIDGE = 0.02


@lru_cache(maxsize=30000)
def ends(w, glyph):
    v = D.pc.glyphs(w) if glyph else w
    return (v[0], v[-1])


def position(p, pos, glyph):
    j, t = pos
    line = p["lines"][j]
    n = len(line)
    x = np.zeros(LAY + 2 * P)
    x[:LAY] = [
        t / (n - 1),
        j / max(1, len(p["lines"]) - 1),
        n / 10,
        int(p["starts"][j]),
        int(t == 1),
        int(t == n - 2),
    ]
    a = ends(line[t - 1], glyph)[1]
    b = ends(line[t + 1], glyph)[0]
    x[LAY + ID[a]] = 1
    x[LAY + P + ID[b]] = 1
    return x, a, b


def extract(pp, mode):
    glyph = mode == "glyph"
    buckets = {k: [] for k in D.RULES}
    for p in pp:
        lookup = {}
        for rule, x, y, pairs in D.cells(p, mode == "clear"):
            a, b = ends(x, glyph)
            c, d = ends(y, glyph)
            if not glyph:
                assert (a != c) == (D.SIDE.get(rule) == -1)
                assert (b != d) == (D.SIDE.get(rule) == 1)
            for s, t in pairs:
                for q in (s, t):
                    if q not in lookup:
                        lookup[q] = position(p, q, glyph)
                l, u, v = lookup[s]
                r, w, z = lookup[t]
                vec = l - r
                touch = vec.copy()
                if a == c:
                    touch[LAY : LAY + P] = 0
                if b == d:
                    touch[LAY + P :] = 0
                assert (p["lines"][s[0]][s[1]], p["lines"][t[0]][t[1]]) == (x, y)
                assert s[0] != t[0]
                meta = (
                    p["pid"],
                    p["sheet"],
                    p["fold"],
                    p["lang"],
                    x,
                    y,
                    1 / len(pairs),
                    not touch[LAY:].any(),
                    s[0],
                    s[1],
                    t[0],
                    t[1],
                    u,
                    v,
                    w,
                    z,
                )
                buckets[rule].append((meta, touch, vec))
    for rule in D.RULES:
        info, touch, vec = zip(*buckets[rule])
        m = pd.DataFrame(
            info,
            columns=[
                "pid",
                "sheet",
                "fold",
                "group",
                "x",
                "y",
                "weight",
                "same",
                "j1",
                "t1",
                "j2",
                "t2",
                "left1",
                "right1",
                "left2",
                "right2",
            ],
        )
        assert np.allclose(m.groupby(["pid", "x", "y"]).weight.sum(), 1)
        yield rule, m, np.stack(touch), np.stack(vec)


def fit(x, wt):
    """Signed rows are truth minus reversed. Equivalent to random orientation without intercept."""
    useful = np.any(x != 0, axis=0)
    out = np.zeros(x.shape[1])
    if not useful.any():
        return out
    a = np.ascontiguousarray(x[:, useful])
    v = wt / wt.sum()

    def f(b):
        z = a @ b
        return float(v @ np.logaddexp(0, -z) + RIDGE * (b @ b) * 0.5), RIDGE * b - (
            v * expit(-z)
        ) @ a

    res = minimize(
        f,
        np.zeros(a.shape[1]),
        method="L-BFGS-B",
        jac=True,
        options={"ftol": 1e-12, "gtol": 1e-8, "maxiter": 120},
    )
    assert np.max(abs(res.jac)) < 1e-5
    out[useful] = res.x
    return out


def predict(df, touch, full, cross=False):
    """Cache only fits with identical training exclusions. Never share across a change of training set."""
    n = len(df)
    pred = np.full((n, 3), np.nan)
    w = df.weight.values
    f = df.fold.values
    a = (df.group == "A").values
    bidx, bases = pd.factorize(pd.MultiIndex.from_frame(df[["x", "y"]]), sort=True)
    exclusions = [
        {j for j, pair in enumerate(bases) if set(z) & set(pair)} for z in bases
    ]
    same = np.array_equal(touch, full)
    noextra = not np.any(touch[:, LAY:])
    for fold in (0, 1, 2):
        for g in (0, 1) if cross else (None,):
            permit = f != fold
            test = f == fold
            if cross:
                permit &= a != g
                test &= a == g
            available = set(bidx[permit])
            cache = {}
            for b in np.unique(bidx[test]):
                key = tuple(sorted(exclusions[b] & available))
                ii = np.flatnonzero(test & (bidx == b))
                if key not in cache:
                    train = permit & ~np.isin(bidx, key)
                    assert train.any()
                    assert not set(f[train]) & set(f[ii])
                    if cross:
                        assert not set(a[train]) & set(a[ii])
                    wt = w[train]
                    z = fit(full[train, :LAY], wt)
                    h = (
                        np.pad(z, (0, full.shape[1] - LAY))
                        if noextra
                        else fit(touch[train], wt)
                    )
                    r = h if same else fit(full[train], wt)
                    cache[key] = (
                        z,
                        h,
                        r,
                        {word for k in set(bidx[train]) for word in bases[k]},
                    )
                z, h, r, train_words = cache[key]
                assert not train_words.intersection(bases[b])
                pred[ii, 0] = full[ii, :LAY] @ z
                pred[ii, 1] = touch[ii] @ h
                pred[ii, 2] = full[ii] @ r
                assert np.allclose((-full[ii]) @ r, -pred[ii, 2], atol=1e-12)
    assert np.isfinite(pred).all()
    return pred


def stats(pred):
    bits = 1 - np.logaddexp(0, -pred) / np.log(2)
    acc = np.where(abs(pred) < 1e-10, 0.5, (pred > 0).astype(float))
    return np.column_stack(
        [bits, acc, bits[:, 1] - bits[:, 0], bits[:, 2] - bits[:, 1]]
    )


def self_check():
    rng = np.random.default_rng(20261214)
    n = 3600
    base = np.arange(n) % 120
    frame = pd.DataFrame(
        {
            "x": ["a" + str(t) for t in base],
            "y": ["b" + str(t) for t in base],
            "group": rng.choice(["A", "B"], n),
            "fold": rng.integers(0, 3, n),
            "weight": np.ones(n),
        }
    )
    extra = rng.choice([-1.0, 1.0], n)
    style = rng.normal(size=(n, LAY)) * 0.6
    vec = np.column_stack([style, rng.choice([-1.0, 1.0], n), extra])
    out = []
    for p in (0.5, 0.85):
        target = extra * np.where(rng.random(n) < p, 1.0, -1.0)
        full = vec * target[:, None]
        touch = full.copy()
        touch[:, -1] = 0.0
        pred = predict(frame, touch, full)
        out.append(float(stats(pred)[:, -1].mean()))
        held = frame.fold.values == 0
        reverse = np.where(held, -1.0, 1.0)[:, None]
        swapped = predict(frame, touch * reverse, full * reverse)
        assert np.allclose(pred[held], -swapped[held], atol=1e-10)
    assert out[0] < 0.005 and out[1] > 0.2
    print("noise and signal controls", out, flush=True)


def run(job):
    name, mode = job
    pp = D.corpus.load(name)
    rows = []
    for k, m, touch, full in extract(pp, mode):
        predictions = predict(m, touch, full, cross=(mode == "cross"))
        data = stats(predictions)
        m[["logit0", "logit1", "logit2"]] = predictions
        m[["bits0", "bits1", "bits2", "acc0", "acc1", "acc2", "direct", "beyond"]] = (
            data
        )
        m.insert(0, "rule", k)
        rows.append(m)
    path = D.OUT / f"positions_{name}_{mode}.csv.gz"
    df = pd.concat(rows, ignore_index=True)
    df.to_csv(path, index=False)
    print(name, mode, len(df), "placements", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=5)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    self_check()
    if not args.check:
        with ProcessPoolExecutor(max_workers=args.jobs) as pool:
            list(pool.map(run, [(n, m) for m in MODES for n in D.NAMES]))

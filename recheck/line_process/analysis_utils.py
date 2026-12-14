"""Logarithmic score, aggregation and paired block resampling for the two tasks."""

import json
from functools import lru_cache

import numpy as np
from corpus import OUT
from scipy.optimize import minimize
from scipy.special import expit


def save(name, value):
    (OUT / f"{name}.json").write_text(
        json.dumps(value, ensure_ascii=False, indent=1, allow_nan=False) + "\n"
    )


def relative(logodds):
    """Bits gained over chance for the correct order. The unit is a single two-way choice."""
    return 1 - np.logaddexp(0.0, -logodds) / np.log(2)


def choice_rate(logodds):
    return np.where(np.abs(logodds) < 1e-10, 0.5, (np.sign(logodds) + 1) / 2)


def fit(train, test, ridge=0.002):
    """Each row is actual minus reversed, no intercept. Equivalent to balanced random order.
    Normalise by RMS on training rows only. A zero feature contributes nothing.
    """
    scale = np.sqrt(np.einsum("ij,ij->j", train, train) / len(train))
    scale[scale < 1e-10] = 1.0
    x = train / scale

    def objective(b):
        z = x @ b
        return float(np.mean(np.logaddexp(0, -z)) + 0.5 * ridge * b @ b), -(
            (expit(-z) @ x) / len(x)
        ) + ridge * b

    r = minimize(
        objective,
        np.zeros(x.shape[1]),
        method="L-BFGS-B",
        jac=True,
        options={"ftol": 1e-11, "gtol": 1e-7, "maxiter": 200},
    )
    assert r.success or np.max(np.abs(r.jac)) < 1e-5, r.message
    return test @ (r.x / scale), (r.x / scale).tolist()


@lru_cache(maxsize=12)
def samples(na, nb):
    rng = np.random.default_rng(20261213)
    # Bootstrap the observed (sheet count, language) structure, never the number of word pairs.
    return np.concatenate(
        [rng.multinomial(n, [1 / n] * n, size=5000) for n in (na, nb) if n], axis=1
    )


def summarize(pages):
    out = {}
    for group in ("AB", "A", "B"):
        rows = [r for r in pages if r["lang"] in group and r["n"] > 0]
        if not rows:
            continue
        sheets = sorted({(r["lang"], r["sheet"]) for r in rows})
        na = sum(s[0] == "A" for s in sheets)
        cols = list(rows[0]["sums"])
        total = np.zeros((len(sheets), 1 + len(cols)))
        for r in rows:
            total[sheets.index((r["lang"], r["sheet"]))] += np.array(
                [r["n"], *[r["sums"][k] for k in cols]]
            )
        draws = samples(na, len(sheets) - na) @ total
        vals = draws[:, 1:] / draws[:, 0, None]
        mid = total.sum(axis=0)[1:] / total[:, 0].sum()
        low, high = np.quantile(vals, [0.025, 0.975], axis=0)
        byfold = {}
        for f in (0, 1, 2):
            sub = [r for r in rows if r["fold"] == f]
            if sub:
                byfold[f] = {
                    c: sum(r["sums"][c] for r in sub) / sum(r["n"] for r in sub)
                    for c in cols
                }
        out[group] = {
            "n": int(total[:, 0].sum()),
            "pages": len(rows),
            "sheets": len(sheets),
            "stats": {
                c: {"mean": float(m), "lo": float(l), "hi": float(h)}
                for c, m, l, h in zip(cols, mid, low, high)
            },
            "folds": byfold,
        }
    return out


def meta(p):
    return {k: p[k] for k in ("pid", "sheet", "fold", "lang", "section", "hand")}


def print_stats(tag, res, keys):
    for g, r in res.items():
        print(
            tag,
            g,
            r["n"],
            *(
                k
                + " "
                + ",".join(f"{r['stats'][k][j]:+.5f}" for j in ("mean", "lo", "hi"))
                for k in keys
            ),
            flush=True,
        )

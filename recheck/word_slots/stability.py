"""Sensitivity of the slot feature under fixed masked-prediction coefficients."""

import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import logsumexp

sys.path.insert(0, str(Path(__file__).resolve().parent))
import controls
from predict import MODELS, OUT, A, F


def run(f):
    b = F.split("ZL")
    train = F.training(b, f)
    fold, w = controls.load("ZL", f, train)
    x, ok, y, obs, rows = fold.features(b[f])
    keys = list(rows)
    words = [F.gl(t) for t, g in keys]
    main = x @ w[:, list(MODELS).index("wide")]
    main[~ok] = -np.inf
    idx = np.arange(len(y))
    prior = main[idx, y] - logsumexp(main, axis=1)
    expected = pd.read_csv(OUT / "words_ZL.csv.gz")
    expected = expected[expected.fold == f].set_index(["pid", "line", "position"])
    c = Counter()
    for word, n in F.lexicon(train).items():
        c[F.gl(word)] += n
    result = []
    for k, steps in [(12, 40), (10, 40), (14, 40), (12, 120)]:
        A.K = k
        if (k, steps) != (12, 40):
            param, _trace = A.fit(c, iterations=steps)
            z = A.masked(param, words)
            raw = np.log(
                np.concatenate(
                    [v[1 : len(word) - 1] for v, word in zip(z, words, strict=True)]
                )
            )
            x[:, :, -2] = raw - raw.mean(axis=1, keepdims=True)
        scores = x @ w[:, list(MODELS).index("profile")]
        scores[~ok] = -np.inf
        gain = (scores[idx, y] - logsumexp(scores, axis=1) - prior) / np.log(2)
        hit = scores.argmax(axis=1) == y
        values = []
        accuracy = []
        for p, i, j, word, key in obs:
            avg = gain[rows[key]].mean()
            if (k, steps) == (12, 40):
                assert np.isclose(
                    avg, expected.loc[(p["pid"], i, j), "aligned"], atol=2.0e-6
                )
            values.append(avg)
            accuracy.append(hit[rows[key]].mean())
        result.append(
            {
                "fold": f,
                "k": k,
                "steps": steps,
                "n": len(values),
                "gain": np.mean(values),
                "accuracy": np.mean(accuracy),
            }
        )
        print(f, k, steps, np.mean(values), flush=True)
    return result


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=3) as pool:
        r = pd.DataFrame([v for part in pool.map(run, range(3)) for v in part])
    r.to_csv(OUT / "stability.csv", index=False)
    print(
        r.groupby(["k", "steps"])
        .apply(lambda t: np.average(t.gain, weights=t.n))
        .to_string()
    )

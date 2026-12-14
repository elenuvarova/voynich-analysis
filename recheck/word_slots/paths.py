"""Illustrate uncertainty in latent positions using posterior paths after revealing a word."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import controls
from predict import OUT, ZIP, A, F


def best(param, words):
    raw, length = A.pack(words)
    _, _, p = A.fb(param, raw, length)
    score = np.zeros((len(words), raw.shape[1] + 1))
    score[:, 0] = 1.0
    take = []
    for row in param:
        emit = np.zeros_like(score)
        emit[:, 1:] = score[:, :-1] * row[raw]
        skip = score * row[A.G]
        take.append(emit > skip)
        score = np.maximum(emit, skip)
    result = []
    for u, n in enumerate(length):
        best_mass = score[u, n] / p[u]
        seq = [""] * A.K
        j = n
        for k in reversed(range(A.K)):
            if take[k][u, j]:
                seq[k] = words[u][j - 1]
                j -= 1
        assert j == 0 and 0 < best_mass <= 1 + 1e-10
        assert tuple(x for x in seq if x) == words[u]
        result.append((seq, best_mass))
    return result


def gather():
    frames = []
    for name in F.READINGS:
        parts = F.split(name)
        table = pd.read_csv(OUT / f"words_{name}.csv.gz", keep_default_na=False)
        for f in range(3):
            values = pd.read_csv(OUT / f"profile_{name}_{f}.csv")
            param = np.column_stack([values.values, np.zeros(A.K)])
            t = table.loc[table.fold == f].copy()
            ws = [F.gl(w) for w in t.word]
            examples = best(param, ws)
            t["path"] = ["|".join(z) for z, _ in examples]
            t["mass"] = [min(1, p) for _, p in examples]
            t["reading"] = name
            frames.append(
                t[
                    [
                        "reading",
                        "pid",
                        "line",
                        "position",
                        "fold",
                        "word",
                        "covered",
                        "path",
                        "mass",
                    ]
                ]
            )
            if name == "ZL":
                # Independent full-word marginal for visible variants of one mask per test page.
                fold, weights = controls.load(name, f, F.training(parts, f))
                masks = pd.read_csv(OUT / f"masks_{name}.csv.gz", keep_default_na=False)
                sample = masks[masks.fold == f].drop_duplicates("pid")
                for r in sample.to_dict("records"):
                    seq = F.gl(r["word"])
                    j = r["index"] - 1
                    masks1 = A.masked(param, [seq])[0, j]
                    w2 = seq[:j] + ("a",) + seq[j + 1 :]
                    assert np.allclose(
                        masks1, A.masked(param, [w2])[0, j], atol=0, rtol=1.0e-10
                    )
                    assert fold.param.shape == param.shape
                    assert np.array_equal(param, fold.param)
                    assert np.isclose(weights[-1, 0], 0.0)
    df = pd.concat(frames, ignore_index=True)
    df.to_csv(OUT / "paths.csv.gz", index=False, compression=ZIP)
    stats = df.groupby("reading").mass.agg(
        [
            "count",
            "mean",
            "median",
            lambda x: (x > 0.5).mean(),
            lambda x: (x > 0.9).mean(),
        ]
    )
    stats.columns = ["n", "mean", "median", "above50", "above90"]
    stats.to_csv(OUT / "uncertainty.csv")
    print(stats.round(4).to_string())
    for name in F.READINGS:
        trace = json.loads((OUT / f"trace_{name}.json").read_text())
        print(name, [round(x[-1] - x[-2], 4) for x in trace.values()])


if __name__ == "__main__":
    gather()

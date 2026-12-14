"""Check the old scores, add intermediate models, including reversed order."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import EDGE, ID, OUT, R2, R3, A, F, P, fit, save_weights, words

MODELS = {
    "place": P.SIMPLE,
    "radius2": P.SIMPLE + R2,
    "radius3": P.SIMPLE + R2 + R3,
    "edge": P.SIMPLE + EDGE,
    "edge2": P.SIMPLE + EDGE + R2,
    "wide": P.BASE,
}
DIFF = {
    "second": ("radius2", "place"),
    "third": ("radius3", "radius2"),
    "edge_last": ("wide", "radius3"),
    "edge_first": ("edge", "place"),
    "second_after": ("edge2", "edge"),
    "third_after": ("wide", "edge2"),
    "overall": ("wide", "place"),
}


def build(pages):
    # Profile and template columns have zero weight throughout this analysis.
    dummy = np.full((12, A.G + 2), 1 / (A.G + 1))
    dummy[:, -1] = 0
    return P.Fold(pages, dummy)


def run(name):
    parts = F.split(name)
    inside = {}
    for i, pages in parts.items():
        tables = build(pages)
        for j in parts:
            if i != j:
                inside[i, j] = P.samples(tables, parts[j])
    frames = []
    for f, test in parts.items():
        i, j = [x for x in parts if x != f]
        coef = fit(P.NAMES, MODELS, inside.pop((i, j)), inside.pop((j, i)))
        save_weights(name + "_old", f, coef, P.NAMES, MODELS)
        tables = build(parts[i] + parts[j])
        x, ok, y, obs, rows = tables.features(test)
        scores = x @ coef
        scores[~ok] = -np.inf
        scores = (scores - P.logsumexp(scores, axis=1, keepdims=True)) / np.log(2)
        assert np.allclose(np.exp2(scores).sum(1), 1)
        true = scores[np.arange(len(y)), y]
        hits = (scores.argmax(1) == y[:, None]).astype(int)
        data = []
        for p, line, pos, word, k in obs:
            for index, r in enumerate(rows[k], 2):
                data.append(
                    dict(
                        **F.meta(p),
                        line=line,
                        position=pos,
                        word=word,
                        length=len(F.gl(word)),
                        index=index,
                        **{s: true[r, t] for t, s in enumerate(MODELS)},
                        **{s + "_hit": hits[r, t] for t, s in enumerate(MODELS)},
                    )
                )
        frames.append(pd.DataFrame(data))
    d = pd.concat(frames, ignore_index=True)
    old = pd.read_csv(P.OUT / f"masks_{name}.csv.gz", keep_default_na=False)
    m = d.merge(
        old[ID + ["word", "place", "wide", "far"]],
        on=ID + ["word"],
        validate="1:1",
        suffixes=("", "_old"),
    )
    assert len(m) == len(old) == len(d) and not d.isna().any().any()
    error = max(abs(m[s] - m[s + "_old"]).max() for s in ("place", "wide"))
    for tag, (a, b) in DIFF.items():
        d[tag] = d[a] - d[b]
    assert error < 1e-5, error
    d.to_csv(OUT / f"windows_{name}.csv.gz", compression=P.ZIP, index=False)
    print(
        name,
        len(d),
        "max error",
        error,
        words(d, list(DIFF))[list(DIFF)].mean().round(6).to_dict(),
        flush=True,
    )


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=3) as pool:
        list(pool.map(run, F.READINGS))

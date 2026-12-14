"""Partial association of drawing labels with rare-form prediction on different bifolia."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pairs as P

REPS = 9999
TYPES = {"plant": P.G.PLANT, "style": P.G.MANNER, "all": P.G.PLANT | P.G.MANNER}


def run(name):
    matrix = pd.read_csv(P.OUT / f"matrix_{name}.csv")
    d = matrix[
        (matrix.link == "other")
        & (matrix.section == "H")
        & matrix.pid.isin(P.TAGS)
        & matrix.donor.isin(P.TAGS)
    ].copy()
    assert (d.sheet != d.donor_sheet).all()
    for feature, keys in TYPES.items():
        d[feature] = [
            P.G.jacc(P.TAGS[a] & keys, P.TAGS[b] & keys)
            for a, b in zip(d.pid, d.donor, strict=True)
        ]
    d.to_csv(P.OUT / f"drawings_{name}.csv", index=False)
    info = pd.read_csv(P.OUT / f"coverage_{name}.csv").set_index("pid")
    results = []
    for scope in ("default", "within_quire", "nonempty"):
        part = d.copy()
        if scope == "nonempty":
            has = {p for p in P.TAGS if P.TAGS[p] & P.G.PLANT}
            part = part[part.pid.isin(has) & part.donor.isin(has)]
        pages = sorted(set(part.pid) | set(part.donor))
        a = pd.Index(pages).get_indexer(part.pid)
        b = pd.Index(pages).get_indexer(part.donor)
        keys = info.loc[pages, "stratum"]
        if scope == "within_quire":
            keys = keys + "-" + info.loc[pages, "sheet"].str.split("-").str[0]
        groups = [np.where(keys.values == k)[0] for k in sorted(keys.unique())]
        x = np.column_stack(
            [
                pd.get_dummies(part.pid),
                pd.get_dummies(part.donor),
                part.quire,
                part.distance,
            ]
        ).astype(float)
        u, s, _ = np.linalg.svd(x, full_matrices=False)
        q = u[:, s > s[0] * 1.0e-10]
        y = part.score.to_numpy()
        ry = y - q @ (q.T @ y)
        assert np.max(np.abs(x.T @ ry)) < 1.0e-7
        rng = np.random.default_rng(3122026)
        order = np.tile(np.arange(len(pages)), (REPS + 1, 1))
        for g in groups:
            order[1:, g] = g[rng.random((REPS, len(g))).argsort(axis=1)]
        for feature in TYPES if scope == "default" else ["plant"]:
            feats = [P.TAGS[p] & TYPES[feature] for p in pages]
            sim = np.array([[P.G.jacc(f, h) for h in feats] for f in feats])
            assert np.allclose(sim[a, b], part[feature])
            obs = part[feature].to_numpy()
            r = obs - q @ (q.T @ obs)
            known = ry + 0.25 * r
            slopes = []
            pos = []
            for j in range(0, len(order), 250):
                ix = order[j : j + 250]
                z = sim[ix[:, a], ix[:, b]]
                den = (z * z).sum(axis=1) - np.square(z @ q).sum(axis=1)
                assert den.min() > 1e-10
                slopes.extend((z @ ry) / den)
                pos.extend((z @ known) / den)
            slopes = np.array(slopes)
            assert np.isclose(pos[0] - slopes[0], 0.25)
            # Direct least-squares check, including fixed effects.
            assert np.isclose(
                np.linalg.lstsq(np.column_stack([x, obs]), y, rcond=None)[0][-1],
                slopes[0],
            )
            p = (1 + np.sum(slopes[1:] >= slopes[0] - 1e-12)) / (REPS + 1)
            pp = (1 + np.sum(np.array(pos[1:]) >= pos[0] - 1e-12)) / (REPS + 1)
            lo, hi = np.quantile(slopes[1:], [0.025, 0.975])
            if scope == "default" and feature == "plant":
                pd.DataFrame({"slope": slopes, "positive_control": pos}).to_csv(
                    P.OUT / f"permutations_{name}.csv.gz",
                    index=False,
                    compression=P.ZIP,
                )
                assert pp < 0.025
            results.append(
                {
                    "reading": name,
                    "scope": scope,
                    "feature": feature,
                    "pages": len(pages),
                    "targets": part.pid.nunique(),
                    "pairs": len(part),
                    "shared": int((obs > 0).sum()),
                    "score_mean": y.mean(),
                    "beta": slopes[0],
                    "p": p,
                    "null_lo": lo,
                    "null_hi": hi,
                    "positive_beta": pos[0],
                    "positive_p": pp,
                }
            )
    return results


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=3) as pool:
        out = pd.DataFrame([r for part in pool.map(run, P.F.READINGS) for r in part])
    out.to_csv(P.OUT / "pictures.csv", index=False)
    print(out.round(5).to_string(index=False))

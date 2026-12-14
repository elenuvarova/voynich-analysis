"""Constrained randomisation of donor ownership within each bifolium."""

import hashlib
from collections import defaultdict

import numpy as np
import pandas as pd

REPS = 4999
MODES = ("free", "length", "ends", "interior", "frequency")


def key(x, n):
    return [
        (),
        (len(x),),
        (x[0], x[-1]),
        (len(x), x[0], x[-1]),
        (len(x), x[0], x[-1], sum(n >= v for v in [2, 5, 20])),
    ]


def trial(a, cache, wt, name, ref, halves, meta, dist, rows, details):
    for d in (0, 1):
        pool = [p for p, di in cache if di == d and p.p["sheet"] == a.p["sheet"]]
        if a not in pool or len(pool) < 2:
            continue
        obs, base, indices = cache[a, d]
        words = [p.words[j] for p in pool for j in halves(p)[d]]
        owner = np.repeat(np.arange(len(pool)), [cache[p, d][0].shape[1] for p in pool])
        here = pool.index(a)
        mat = np.concatenate([cache[p, d][0] for p in pool], axis=1)
        assert np.array_equal(mat[:, owner == here], obs)
        coef = wt / obs.shape[1] / base
        actual = np.log2(1 + coef * obs.sum(axis=1))
        keys = [key(x, ref[x]) for x in words]
        ids = tuple(p.p["pid"] for p in pool)
        for k, mode in enumerate(MODES):
            parts = defaultdict(list)
            for j, attrs in enumerate(keys):
                parts[attrs[k]].append(j)
            delta = np.zeros((len(indices), REPS))
            for part, ii in parts.items():
                dest = owner[ii]
                if here not in dest or np.all(dest == here):
                    continue
                vals = mat[:, ii]
                which = np.where(np.ptp(vals, axis=1) > 0)[0]
                if not len(which):
                    continue
                seed = hashlib.sha256(
                    repr((name, ids, d, mode, part)).encode()
                ).digest()[:8]
                rng = np.random.default_rng(int.from_bytes(seed, "big"))
                # Assign a random destination slot to each donor token, jointly across pages.
                active = vals[which]
                v = np.flatnonzero(active.any(axis=0))
                # Only tokens whose allocation can affect a score need their destination.
                # Ranks are the same for every target page sharing this pool.
                slots = np.tile(dest, (REPS, 1))
                rng.permuted(slots, axis=1, out=slots)
                for j in v:
                    delta[which] += active[:, j, None] * (
                        (slots[:, j] == here).astype(float) - float(dest[j] == here)
                    )
            sums = obs.sum(axis=1)[:, None] + delta
            # Reconstruct affected zero cells without cancellation from large likelihood ratios.
            sums[np.abs(sums) < 1.0e-6] = 0
            assert np.min(sums) >= 0
            random = np.log2(1 + coef[:, None] * sums)
            changes = actual[:, None] - random
            if mode == "interior":
                for u, i in enumerate(indices):
                    own_examples = []
                    other_examples = []
                    for v in np.flatnonzero(mat[u] > 0):
                        j = halves(pool[owner[v]])[d][
                            np.count_nonzero(owner[:v] == owner[v])
                        ]
                        link = f"{ids[owner[v]]} {j + 1} {words[v]}"
                        (own_examples if owner[v] == here else other_examples).append(
                            link
                        )
                    details.append(
                        dict(
                            **meta(a.p),
                            i=i,
                            position=i + 1,
                            Y=a.words[i],
                            own="|".join(own_examples),
                            other="|".join(other_examples),
                            actual=actual[u],
                            expected=random[u].mean(),
                            gain=changes[u].mean(),
                            active=int(np.ptp(random[u]) > 1.0e-8),
                        )
                    )
            entry = {
                "reading": name,
                **meta(a.p),
                "section": a.p["section"],
                "d": d,
                "mode": mode,
                "n": len(indices),
                "active": int((np.ptp(random, axis=1) > 1.0e-8).sum()),
                "actual": actual.sum(),
                "expected": random.mean(axis=1).sum(),
                "total": changes.sum() / REPS,
            }
            rows.append(entry)
            dist.append(changes.sum(axis=0))


def collect(P):
    rows = []
    for name in P.F.READINGS:
        df = pd.read_csv(P.OUT / f"ownership_{name}.csv")
        sims = np.load(P.OUT / f"ownership_{name}.npz")["diff"]
        assert np.allclose(df.total, sims.mean(axis=1))
        cases = pd.read_csv(P.OUT / f"cases_{name}.csv.gz")
        assert not cases.duplicated(["pid", "i"]).any()
        assert np.isclose(cases.gain.sum(), df[df["mode"] == "interior"].total.sum())
        for mode in MODES:
            t = df[df["mode"] == mode]
            assert t.n.sum() == {"ZL": 3032, "RF": 2769, "IT": 3081}[name]
            for label, sub in (
                ("all", t),
                ("herbal", t[t.section == "H"]),
                ("rest", t[t.section != "H"]),
            ):
                count = sub.n.sum()
                dist = sims[sub.index].sum(axis=0) / count
                l = sub.groupby(["group", "sheet"], as_index=False)[
                    ["total", "n"]
                ].sum()
                b = P.F.bootstrap(l) @ l[["total", "n"]].values
                lo, hi = np.quantile(b[:, 0] / b[:, 1], [0.025, 0.975])
                page = sub.groupby("pid")[["total", "n"]].sum()
                omit = (sub.total.sum() - page.total) / (count - page.n)
                sheet_omit = (sub.total.sum() - l.total) / (count - l.n)
                rows.append(
                    {
                        "omit_min": omit.min(),
                        "omit_max": omit.max(),
                        "sheet_min": sheet_omit.min(),
                        "sheet_max": sheet_omit.max(),
                        "reading": name,
                        "scope": mode,
                        "subset": label,
                        "n": count,
                        "active": sub.active.sum(),
                        "original": sub.actual.sum() / count,
                        "shuffled": sub.expected.sum() / count,
                        "gain": dist.mean(),
                        "lo": lo,
                        "hi": hi,
                        "p": (1 + (dist <= 1.0e-10).sum()) / (REPS + 1),
                    }
                )
    out = pd.DataFrame(rows)
    out.to_csv(P.OUT / "interior.csv", index=False)
    print(out[out.subset == "all"].round(6).to_string(index=False))


if __name__ == "__main__":
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import pairs

    collect(pairs)

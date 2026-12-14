"""Audit matched positions and test linked synthetic words against exchangeable labels."""

import hashlib
import random
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import marks
import pairs as P


def check(name):
    t = pd.read_csv(P.OUT / f"pairs_{name}.csv.gz")
    t = t[t.link == "sheet"]
    c = pd.read_csv(P.OUT / f"coverage_{name}.csv")
    meta = c.set_index("pid")
    assert (t.sheet == t.donor_sheet).all() and (t.pid != t.donor).all()
    assert (t.stratum == t.donor.map(meta.stratum)).all()
    assert np.allclose(t.gain, t.own - t.foreign)
    entries = pd.read_csv(P.OUT / f"extra_{name}.csv.gz")
    entries = entries[entries.link == "sheet"].set_index(["pid", "donor", "i"])
    flags = marks.flags(P.F, name)
    hx = 0
    for fold, held in (b := P.F.split(name)).items():
        ref = P.F.lexicon(P.F.training(b, fold))
        frames = {p["pid"]: P.F.Frame(p, ref) for p in held}
        for pid, a in frames.items():
            pars = np.cumsum(flags[pid])
            for row in t[t.pid == pid].itertuples():
                rr = entries.loc[pid, row.donor, row.i]
                y = a.words[row.i]
                assert y == row.Y and y not in ref

                def donor_indices(page, forward=row.direction == "forward"):
                    mid = len(page.words) // 2
                    return [
                        i
                        for i in page.source
                        if (i < mid - 4 if forward else i >= mid + 4)
                    ]

                ids = donor_indices(a)
                o = frames[row.donor]
                js = donor_indices(o)
                assert min(abs(row.i - i) for i in ids) >= 9 and row.k == min(
                    len(ids), len(js)
                )
                diff = [i for i in ids if pars[a.rows[i]] != pars[a.rows[row.i]]]
                assert np.isfinite(rr.paragraph) == bool(diff)
                if diff:
                    assert rr.k_par == min(len(diff), len(js))
                rate = sum(P.F.voy.near(y, a.words[i]) for i in ids) / len(ids) - sum(
                    P.F.voy.near(y, o.words[j]) for j in js
                ) / len(js)
                assert abs(row.near - 1000 * rate) < 1e-8
                hx += 1
    assert len(t) == hx == len(entries)
    return {
        "pairs": hx,
        "coarse": int(c.coarse.sum()),
        "inline": int(c.inline.sum()),
        "targets": int(c.Y.sum()),
    }


def artificial():
    rng = random.Random(14122026)
    b = P.F.split("ZL")
    gaps = []
    for f, group in b.items():
        train = P.F.training(b, f)
        ref = P.F.lexicon(train)
        for g in "AB":
            ed = P.Editor(train, g, ref)
            frames = [P.F.Frame(p, ref) for p in group if p["lang"] == g and p["hand"]]
            for a in frames:
                other = [
                    x
                    for x in frames
                    if x is not a
                    and x.p["sheet"] == a.p["sheet"]
                    and P.stratum(x.p) == P.stratum(a.p)
                ]
                if not other:
                    continue
                for _, d in P.targets(a):
                    o = rng.choice(other)
                    i, j = P.halves(a)[d], P.halves(o)[d]
                    n = min(len(i), len(j))
                    if not n:
                        continue
                    own = [a.words[v] for v in rng.sample(i, n)]
                    outside = [o.words[v] for v in rng.sample(j, n)]
                    x = rng.choice(own)
                    y = ed.draw(x, rng)
                    assert y not in ref and P.F.related(x, y)
                    py = ed.prob(y)
                    values = np.array(
                        [[ed.ratio(w, y, py) for w in ws] for ws in (own, outside)]
                    )
                    scores = P.balanced(values, np.array([0.92, 0.92]), 0.08, n, 0)
                    gaps.append(scores[0] - scores[1])
    rng = np.random.default_rng(20261214)
    v = np.array(gaps)
    null = rng.choice([-1, 1], (2000, len(v))) @ v / len(v)
    lo, hi = np.quantile(null, [0.025, 0.975])
    assert lo < 0 < hi < v.mean() and len(v) == 3032
    return {
        "centers": len(v),
        "gain": v.mean(),
        "swapped": -v.mean(),
        "random_lo": lo,
        "random_hi": hi,
    }


if __name__ == "__main__":
    for key in ["inputs", "plan", "followup", "boundaries"]:
        for line in (P.OUT / (key + ".sha256")).read_text().splitlines():
            sha, path = line.split(maxsplit=1)
            assert hashlib.sha256((P.ROOT / path).read_bytes()).hexdigest() == sha
    report = {name: check(name) for name in P.F.READINGS}
    report["artificial"] = artificial()
    P.save("checks.json", report)
    print(report)

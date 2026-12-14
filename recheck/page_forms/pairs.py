"""Cross-score pages with independent vocabulary and frozen mixtures from local_forms."""

import hashlib
import json
import re
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "data/page-forms-2026-12-14"
OUT.mkdir(exist_ok=True, parents=True)
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "recheck/local_forms"))
import extra
import frames as F
import interior
import marks
import pagerates_drawings as G
from edits import Editor, candidates

TAGS = G.load_feats(ROOT / "data/drawings_gr.json")
assert set.union(*TAGS.values()) == G.PLANT | G.MANNER
assert not G.PLANT.intersection(G.MANNER)
ZIP = {"method": "gzip", "mtime": 0}


def save(name, d):
    (OUT / name).write_text(
        json.dumps(d, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    )


def halves(fr):
    i = len(fr.words) // 2
    return [
        [j for j in sorted(fr.source) if j < i - 4],
        [j for j in sorted(fr.source) if j >= i + 4],
    ]


def targets(fr):
    n = len(fr.words) // 2
    return [(j, 1 if j < n - 4 else 0) for j in fr.target if j < n - 4 or j >= n + 4]


def stratum(p):
    return "-".join(map(str, (p["fold"], p["lang"], p["section"], p["hand"])))


def fid(name):
    return int(re.match(r"f(\d+)", name).group(1))


def desc(fr, other):
    a, b = fr.p, other.p
    s, t = a["pid"], b["pid"]
    assert stratum(a) == stratum(b)
    return dict(
        **F.meta(a),
        section=a["section"],
        hand=a["hand"],
        stratum=stratum(a),
        donor=t,
        donor_sheet=b["sheet"],
        link="own" if s == t else "sheet" if a["sheet"] == b["sheet"] else "other",
        distance=abs(fid(s) - fid(t)),
        quire=int(a["sheet"].split("-")[0] == b["sheet"].split("-")[0]),
    )


def balanced(raw, base, weight, n, seed):
    # All rows are targets on one page. Columns are known words on the donor.
    m = raw.shape[1]
    assert 0 < n <= m
    if n == m:
        return np.log2(1 + weight * raw.mean(axis=1) / base)
    rng = np.random.default_rng(seed)
    ix = (
        (np.arange(n)[None, :] + (np.arange(32)[:, None] + rng.random()) / 32) * m / n
    ).astype(int)
    assert np.all(np.diff(ix, axis=1) > 0) and ix.max() < m
    return np.log2(1 + weight * raw[:, ix].mean(axis=2) / base[:, None]).mean(axis=1)


def calc(name):
    blocks = F.split(name)
    weights = pd.read_csv(F.OUT / "vocabulary_weights.csv")
    v = pd.read_csv(F.OUT / f"vocabulary_{name}.csv.gz").set_index(["pid", "i"])
    cols = ["one", "types", "tokens", "section_types", "section_tokens"]
    cross = []
    secondary = []
    dist, rows, details = [], [], []
    matrix = []
    raw = []
    audit = []
    inline = marks.flags(F, name)
    for f, test in blocks.items():
        w = weights[
            (weights.reading == name)
            & (weights.fold == f)
            & (weights.model == "ref_page")
        ].iloc[0]
        wt = float(w.history)
        train = F.training(blocks, f)
        ref = F.lexicon(train)
        groups = defaultdict(list)
        for p in test:
            p["inline"] = inline[p["pid"]]
            assert len(p["inline"]) == len(p["lines"])
            fr = F.Frame(p, ref)
            h = halves(fr)
            audit.append(
                dict(
                    **F.meta(p),
                    section=p["section"],
                    hand=p["hand"],
                    stratum=stratum(p),
                    coarse=sum(p["starts"]),
                    inline=sum(p["inline"]),
                    words=len(fr.words),
                    X=len(fr.source),
                    Y=len(fr.target),
                    first=len(h[0]),
                    second=len(h[1]),
                    eligible=len(targets(fr)),
                    tags=len(TAGS.get(p["pid"], [])) if p["pid"] in TAGS else -1,
                )
            )
            if p["hand"] is not None:
                groups[stratum(p)].append(fr)
        for g in "AB":
            ed = Editor(train, g, ref)
            for frames in groups.values():
                if len(frames) < 2 or frames[0].p["lang"] != g:
                    continue
                for a in frames:
                    pid = a.p["pid"]
                    if not a.target:
                        continue
                    ys = a.target
                    data = v.loc[[(pid, i) for i in ys]]
                    base = data[cols].values @ w[cols].values.astype(float)
                    assert np.allclose(np.log2(base + wt * data.history), data.ref_page)
                    ratios = []
                    for i in ys:
                        y = a.words[i]
                        prob = ed.prob(y)
                        ratios.append(
                            {
                                x: ed.ratio(x, y, prob)
                                for x in sorted(candidates(y).intersection(ref.keys()))
                            }
                        )
                    cache = {}
                    for b in frames:
                        src = sorted(b.source)
                        if not src:
                            continue
                        mat = np.array(
                            [[r.get(b.words[j], 0.0) for j in src] for r in ratios]
                        )
                        ix = {j: k for k, j in enumerate(src)}
                        score = np.log2(1 + wt * mat.mean(axis=1) / base)
                        meta = desc(a, b)
                        matrix.append(
                            dict(
                                **meta,
                                nt=len(ys),
                                nx=len(src),
                                score=score.mean(),
                                near=(mat > 0).mean() * 1000,
                            )
                        )
                        for direction, h in enumerate(halves(b)):
                            if not h:
                                continue
                            idx = [ys.index(i) for i, d in targets(a) if d == direction]
                            if not idx:
                                continue
                            if a is b:
                                assert min(abs(ys[u] - j) for u in idx for j in h) >= 9
                            vals = mat[np.ix_(idx, [ix[j] for j in h])]
                            cache[b, direction] = (vals, base[idx], np.array(ys)[idx])
                            cross.append(
                                dict(
                                    **meta,
                                    direction=direction,
                                    nt=len(idx),
                                    nx=len(h),
                                    score=np.log2(
                                        1 + wt * vals.mean(axis=1) / base[idx]
                                    ).sum(),
                                    near=(vals > 0).mean(axis=1).sum() * 1000,
                                )
                            )
                    interior.trial(
                        a, cache, wt, name, ref, halves, F.meta, dist, rows, details
                    )
                    secondary.extend(extra.checks(a, cache, wt, name, balanced, desc))
                    scores = {}
                    for (b, d), (values, prior, positions) in cache.items():
                        if a is b or (a, d) not in cache:
                            continue
                        own = cache[a, d][0]
                        n = min(own.shape[1], values.shape[1])

                        def score_for(
                            page,
                            d=d,
                            n=n,
                            prior=prior,
                            cache=cache,
                            scores=scores,
                            wt=wt,
                        ):
                            k = page, d, n
                            if k not in scores:
                                seed = int.from_bytes(
                                    hashlib.sha256(
                                        f"{name}-{page.p['pid']}-{d}-{n}-14".encode()
                                    ).digest()[:8],
                                    "big",
                                )
                                scores[k] = balanced(
                                    cache[page, d][0], prior, wt, n, seed
                                )
                            return scores[k]

                        mine = score_for(a)
                        other = score_for(b)
                        meta = desc(a, b)
                        for i, j in enumerate(positions):
                            raw.append(
                                dict(
                                    **meta,
                                    i=j,
                                    Y=a.words[j],
                                    direction="forward" if d == 0 else "backward",
                                    k=n,
                                    own=mine[i],
                                    foreign=other[i],
                                    gain=mine[i] - other[i],
                                    near=((own[i] > 0).mean() - (values[i] > 0).mean())
                                    * 1000,
                                )
                            )
    pd.DataFrame(details).to_csv(
        OUT / f"cases_{name}.csv.gz", index=False, compression=ZIP
    )
    pd.DataFrame(rows).to_csv(OUT / f"ownership_{name}.csv", index=False)
    np.savez_compressed(OUT / f"ownership_{name}.npz", diff=np.stack(dist))
    df = pd.DataFrame(raw)
    assert not df.duplicated(["pid", "i", "donor"]).any() and not df.isna().any().any()
    assert len(v) == sum(r["Y"] for r in audit)
    df.to_csv(OUT / f"pairs_{name}.csv.gz", index=False, compression=ZIP)
    pd.DataFrame(secondary).to_csv(
        OUT / f"extra_{name}.csv.gz", index=False, compression=ZIP
    )
    pd.DataFrame(cross).to_csv(OUT / f"cross_{name}.csv", index=False)
    pd.DataFrame(matrix).to_csv(OUT / f"matrix_{name}.csv", index=False)
    pd.DataFrame(audit).to_csv(OUT / f"coverage_{name}.csv", index=False)
    print(name, len(raw), len(matrix), flush=True)


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=3) as pool:
        list(pool.map(calc, F.READINGS))

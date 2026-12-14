"""Exploratory paired-initial comparison without selecting on the answer."""

import gzip
import json
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model as M
import summarize as S
from model import OUT, F

ALPHABET = list("abcdefghijklmnopqrstuvwxyz'") + [
    "cth",
    "ckh",
    "cph",
    "cfh",
    "ch",
    "sh",
]
N = len(M.BASE) + len(ALPHABET)
WIDTHS = (N, N + 1, N + 1 + len(M.EXTRA))


class Direct(M.Dictionary):
    def __init__(self, train):
        super().__init__(train, "L1", "glyph")
        self.memo = {}

    def features(self, s, g):
        if (s, g) in self.memo:
            return self.memo[s, g]
        x, _ = super().features(s, g)
        opts = self.options(s)
        hot = np.eye(len(ALPHABET))[[ALPHABET.index(e[0]) for e in opts]]
        a = self.names[s]
        pair = np.array(
            [
                (e == ("ch",) and ("sh",) in a) or (e == ("sh",) and ("ch",) in a)
                for e in opts
            ],
            float,
        )
        assert pair.sum() <= 1
        z = np.column_stack([x[:, : len(M.BASE)], hot, pair, x[:, len(M.BASE) :]])
        self.memo[s, g] = (z - z.mean(axis=0), pair)
        return self.memo[s, g]


def run(name):
    b = F.split(name)
    inside = {}
    for f, train in b.items():
        d = Direct(train)
        for h in b:
            if h != f:
                inside[f, h] = [
                    (d.features(s, p["lang"])[0], k)
                    for p, _, _, _, (s, e, k) in d.queries(b[h])
                ]
    rows = []
    sim = []
    for f, held in b.items():
        i, j = [x for x in b if x != f]
        w = M.fit(inside[i, j] + inside[j, i], WIDTHS)
        d = Direct(b[i] + b[j])
        cache = {}
        for p, l, pos, word, (s, e, k) in d.queries(held):
            scores, flags = M.predict(d, s, p["lang"], w, cache)
            rows.append(
                dict(
                    **F.meta(p),
                    line=l,
                    position=pos,
                    word=word,
                    stem=M.show(s, "L1"),
                    opportunity=flags.sum(),
                    hit=flags[k],
                    weight=w[N, 1],
                    p0=flags @ np.exp2(scores[:, 0]),
                    p1=flags @ np.exp2(scores[:, 1]),
                    direct=scores[k, 1] - scores[k, 0],
                    rest=scores[k, 2] - scores[k, 1],
                )
            )
        pg = {p["pid"]: p for p in held}
        with gzip.open(
            M.ROOT / f"data/sequential-2026-12-14/raw/{name}-{f}.jsonl.gz", "rt"
        ) as fp:
            for line in fp:
                mode, rep, text = json.loads(line)
                if mode != "full":
                    continue
                tot = Counter()
                for (g, x), n in Counter(
                    (pg[pid]["lang"], x)
                    for pid, lines in text.items()
                    for line in lines
                    for x in line[1:-1]
                ).items():
                    r = d.valid(x)
                    if not r:
                        continue
                    s, _, k = r
                    scores, flags = M.predict(d, s, g, w, cache)
                    tot.update(
                        {
                            "n": n,
                            "active": n * flags.sum(),
                            "correct": n * flags[k],
                            "direct": n * (scores[k, 1] - scores[k, 0]),
                            "rest": n * (scores[k, 2] - scores[k, 1]),
                        }
                    )
                sim.append(dict(fold=f, rep=rep, **tot))
    df = pd.DataFrame(rows)
    prior = pd.read_csv(OUT / f"choices_{name}_glyph_L1.csv.gz")
    assert df.word.equals(prior.word) and df.pid.equals(prior.pid)
    df.to_csv(OUT / f"focus_{name}.csv", index=False)
    s = pd.DataFrame(sim).groupby("rep").sum()
    assert len(s) == (100 if name == "ZL" else 48)
    s.to_csv(OUT / f"focus_generator_{name}.csv")
    result = []
    for k in ("direct", "rest"):
        for tag, t in (("all", df), ("eligible", df[df.opportunity > 0])):
            _, _, lo, hi = S.interval(t.assign(gain=t[k]), 5000)
            v = s[k] / s.n
            result.append(
                {
                    "reading": name,
                    "scope": tag,
                    "metric": k,
                    "n": len(t),
                    "active": t.opportunity.sum(),
                    "hits": t.hit.sum(),
                    "expected0": t.p0.sum(),
                    "expected1": t.p1.sum(),
                    "gain": t[k].mean(),
                    "lo": lo,
                    "hi": hi,
                    "gen_mean": v.mean() if tag == "all" else None,
                    "gen_lo": v.quantile(0.025) if tag == "all" else None,
                    "gen_hi": v.quantile(0.975) if tag == "all" else None,
                }
            )
    return result


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=3) as pool:
        x = pd.DataFrame([r for part in pool.map(run, F.READINGS) for r in part])
    x.to_csv(OUT / "focus.csv", index=False)
    print(x.round(4).to_string(index=False))

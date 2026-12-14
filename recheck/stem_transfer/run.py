"""Outer held-out scores, nested training and common rules across other stems."""

import gzip
import json
import random
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model as M
from model import OUT, F


def books(name):
    if name in F.READINGS:
        return F.split(name)
    if name == "Latin":
        words = iter((M.ROOT / "data/ref/latin.words").read_text().split())
        pp = F.corpus.load("ZL")
        for p in pp:
            p["lines"] = [[next(words) for _ in line] for line in p["lines"]]
        return {f: [p for p in pp if p["fold"] == f] for f in range(3)}
    # Four latent groups. Every stem has one observation per fold.
    rng = random.Random(14122026)
    letters = "abcdefgijklmnorutv"
    endings = "abcdefgiklmnortu"
    forms = {f: [] for f in range(3)}
    for j in range(2400):
        s = "".join(letters[j // len(letters) ** k % len(letters)] for k in range(3))
        category = rng.randrange(4)
        for i in range(6 if name.endswith("2") else 3):
            f = i % 3
            block = category if name.startswith("Class") else rng.randrange(4)
            e = endings[block * 4 + rng.randrange(4)]
            forms[f].append(s + e)
    return {
        f: [
            {
                "pid": f"p{f}_{i}",
                "sheet": f"{f}_{i}",
                "lang": "A" if i % 2 else "B",
                "fold": f,
                "lines": [
                    [
                        "xx",
                        *forms[f][
                            len(forms[f]) // 16 * i : len(forms[f]) // 16 * (i + 1)
                        ],
                        "xx",
                    ]
                ],
            }
            for i in range(16)
        ]
        for f in range(3)
    }


def run(args):
    name, unit, task = args
    blocks = books(name)
    inner = {}
    audit = []
    for f, train in blocks.items():
        d = M.Dictionary(train, task, unit)
        audit.append(
            {
                "fold": f,
                "stems": len(d.names),
                "multi": sum(len(v) > 1 for v in d.names.values()),
                "edges": len(d.edges),
            }
        )
        for h, valid in blocks.items():
            if h != f:
                inner[f, h] = [
                    (d.features(s, p["lang"])[0], k)
                    for p, _, _, _, (s, e, k) in d.queries(valid)
                ]
    rows = []
    weights = []
    models = []
    for f, held in blocks.items():
        u, v = [k for k in blocks if k != f]
        train = blocks[u] + blocks[v]
        assert {p["sheet"] for p in train}.isdisjoint(p["sheet"] for p in held)
        w = M.fit(inner[u, v] + inner[v, u])
        weights.extend(
            {"fold": f, "feature": key, "baseline": a, "analogy": b}
            for key, (a, b) in zip(M.BASE + M.EXTRA, w, strict=True)
        )
        d = M.Dictionary(train, task, unit)
        cache = {}
        types = set(F.lexicon(train))
        known = set()

        def show(s, task=task):
            return M.show(s, task)

        for p, i, j, word, (s, e, k) in d.queries(held):
            assert word not in types and show(s + e) == word
            scores, supports = M.predict(d, s, p["lang"], w, cache)
            (support, _), a = supports[k]
            if (s, e) not in known:
                assert support == sum(
                    int(a in c and e in c) for t, c in d.names.items() if t[-1] != s[-1]
                )
                known.add((s, e))
            pred = d.options(s)
            first, second = np.argmax(scores, axis=0)
            rows.append(
                dict(
                    **F.meta(p),
                    line=i,
                    position=j,
                    word=word,
                    stem=show(s),
                    edge=show(e),
                    from_edge=show(a),
                    source=show(s + a),
                    exemplars=support,
                    forms=len(d.names[s]),
                    frequency=d.names[s].total(),
                    choices=len(pred),
                    base=scores[k, 0],
                    analog=scores[k, 1],
                    gain=scores[k, 1] - scores[k, 0],
                    base_hit=int(first == k),
                    analog_hit=int(second == k),
                    base_guess=show(s + pred[first]),
                    analog_guess=show(s + pred[second]),
                )
            )
        if name == "ZL" and unit == "glyph":
            models.append((d, w, cache))
    prefix = f"{name}_{unit}_{task}"
    pd.DataFrame(audit).to_csv(OUT / f"fit_{prefix}.csv", index=False)
    df = pd.DataFrame(rows)
    assert not df.duplicated(["pid", "line", "position"]).any()
    assert df.source.ne(df.word).all() and (df.choices >= 2).all()
    df.to_csv(OUT / f"choices_{prefix}.csv.gz", index=False, compression=M.ZIP)
    pd.DataFrame(weights).to_csv(OUT / f"weights_{prefix}.csv", index=False)
    print(
        prefix,
        len(df),
        round(df.gain.mean(), 5),
        round(df.base_hit.mean(), 4),
        round(df.analog_hit.mean(), 4),
        flush=True,
    )
    if models:
        controls = []
        for f, (d, w, cache) in enumerate(models):
            pg = {p["pid"]: p for p in blocks[f]}
            with gzip.open(
                M.ROOT / f"data/sequential-2026-12-14/raw/ZL-{f}.jsonl.gz", "rt"
            ) as s:
                for line in s:
                    mode, rep, text = json.loads(line)
                    if mode != "full":
                        continue
                    assert text.keys() == pg.keys()
                    counts = Counter(
                        (pg[pid]["lang"], x)
                        for pid, lines in text.items()
                        for l in lines
                        for x in l[1:-1]
                    )
                    tot = 0
                    gain = 0.0
                    for (g, x), n in counts.items():
                        z = d.valid(x)
                        if not z:
                            continue
                        stem, _, k = z
                        pred, _ = M.predict(d, stem, g, w, cache)
                        gain += n * (pred[k, 1] - pred[k, 0])
                        tot += n
                    controls.append({"fold": f, "rep": rep, "n": tot, "total": gain})
        assert len(controls) == 300
        pd.DataFrame(controls).to_csv(OUT / f"generator_{task}.csv", index=False)


if __name__ == "__main__":
    jobs = [(n, "char", "R1") for n in ("Class", "Random", "Class2", "Random2")] + [
        (n, u, k)
        for n, u in [
            ("ZL", "glyph"),
            ("RF", "glyph"),
            ("IT", "glyph"),
            ("ZL", "char"),
            ("Latin", "char"),
        ]
        for k in M.TASKS
    ]
    with ProcessPoolExecutor(max_workers=5) as pool:
        list(pool.map(run, jobs))

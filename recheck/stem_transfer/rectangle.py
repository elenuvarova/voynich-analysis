"""Look for combinations of two familiar edges on exactly the same core."""

import gzip
import json
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model as M
import summarize as S
from model import OUT, F


def unpack(w, left, right):
    x = F.gl(w)
    return x[:left], x[left:-right], x[-right:]


def corners(a, b, seen):
    start = {y for x, y in seen if x == a}
    end = {x for x, y in seen if y == b}
    keys = [(x, y) for x, y in seen if x in end and y in start]
    return int(bool(start and end)), int(bool(keys)), min(keys) if keys else None


def measure(job):
    name, f = job
    blocks = F.split(name)
    train = F.lexicon(F.training(blocks, f))
    rivals = defaultdict(Counter)
    count = 0
    with gzip.open(
        M.ROOT / f"data/sequential-2026-12-14/raw/{name}-{f}.jsonl.gz", "rt"
    ) as s:
        for line in s:
            mode, _rep, text = json.loads(line)
            if mode != "full":
                continue
            count += 1
            for p in blocks[f]:
                rivals[p["lang"]].update(
                    w for l in text[p["pid"]] for w in l[1:-1] if w not in train
                )
    assert count == (100 if name == "ZL" else 48)
    rows = []
    for left, right in [(1, 1), (1, 2), (2, 1), (2, 2)]:
        forms = defaultdict(set)
        for w in train:
            a, s, b = unpack(w, left, right)
            if len(s) >= 2:
                forms[s].add((a, b))
        generated = defaultdict(Counter)
        for g, counts in rivals.items():
            for w, n in counts.items():
                a, s, b = unpack(w, left, right)
                if s not in forms:
                    continue
                both, full, _ = corners(a, b, forms[s])
                generated[g, s].update({"total": n, "both": both * n, "full": full * n})
        for p in blocks[f]:
            for i, line in enumerate(p["lines"], 1):
                for j, w in enumerate(line[1:-1], 2):
                    if w in train:
                        continue
                    a, s, b = unpack(w, left, right)
                    if len(s) < 2:
                        continue
                    both, full, choice = corners(a, b, forms.get(s, ()))
                    example = ["", "", ""]
                    if full:
                        x, y = choice
                        example = [
                            "".join(z) for z in (a + s + y, x + s + y, x + s + b)
                        ]
                        assert (
                            set(example) <= train.keys()
                            and len(set(example)) == 3
                            and both
                        )
                    totals = generated[p["lang"], s]
                    rows.append(
                        dict(
                            reading=name,
                            cut=f"{left}+{right}",
                            **F.meta(p),
                            line=i,
                            position=j,
                            word=w,
                            stem="".join(s),
                            left="".join(a),
                            right="".join(b),
                            seen=int(s in forms),
                            both=both,
                            full=full,
                            training_forms=len(forms.get(s, ())),
                            aY=example[0],
                            bY=example[1],
                            bX=example[2],
                            sim_known=totals["total"],
                            sim_both=totals["both"],
                            sim_full=totals["full"],
                        )
                    )
    return pd.DataFrame(rows)


def aggregate(t):
    rows = []
    for (name, cut), sub in t.groupby(["reading", "cut"]):
        for support in [20, 5]:
            for start, end, den in [
                ("seen", "both", "sim_known"),
                ("seen", "full", "sim_known"),
                ("both", "full", "sim_both"),
            ]:
                included = sub[sub[start] == 1]
                x = included[included[den] >= support].copy()
                if len(x) < 4:
                    continue
                x["expected"] = x["sim_" + end] / x[den]
                x["gain"] = x[end] - x.expected
                _, _, lo, hi = S.interval(
                    x, 5000 if cut == "1+1" and support == 20 else 1500
                )
                rows.append(
                    {
                        "reading": name,
                        "cut": cut,
                        "comparison": start + "_" + end,
                        "support": support,
                        "new": len(sub),
                        "seen": int(sub.seen.sum()),
                        "both": int(sub.both.sum()),
                        "full": int(sub.full.sum()),
                        "available": len(included),
                        "n": len(x),
                        "stems": x.stem.nunique(),
                        "vary": int(
                            x.expected.between(0, 1, inclusive="neither").sum()
                        ),
                        "hits": x[end].sum(),
                        "actual": x[end].mean(),
                        "generator": x.expected.mean(),
                        "gap": x.gain.mean(),
                        "lo": lo,
                        "hi": hi,
                    }
                )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=4) as pool:
        t = pd.concat(
            pool.map(measure, [(name, f) for name in F.READINGS for f in range(3)]),
            ignore_index=True,
        )
    t.to_csv(OUT / "corners.csv.gz", index=False, compression=M.ZIP)
    out = aggregate(t)
    out.to_csv(OUT / "rectangles.csv", index=False)
    print(
        out[(out.support == 20) & ((out.cut == "1+1") | (out.reading == "ZL"))]
        .round(4)
        .to_string(index=False)
    )

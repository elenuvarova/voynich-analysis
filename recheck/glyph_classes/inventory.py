"""Learn glyph sets from H alone and check shared exact masked spellings elsewhere."""

import json
import sys
from collections import Counter, defaultdict
from itertools import combinations
from math import fsum, sqrt
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "data/glyph-classes-2026-12-14"
OUT.mkdir(exist_ok=True, parents=True)
sys.path.insert(0, str(ROOT / "recheck/local_forms"))
import frames as F

SECTIONS = "HBS"
TEST = "BS"
LEVELS = (0.50, 0.60, 0.70)
ZIP = {"method": "gzip", "mtime": 0}


def source(read):
    sections = {s: defaultdict(list) for s in SECTIONS}
    sheets = {s: set() for s in SECTIONS}
    for p in F.corpus.load(read):
        s = p["section"]
        if s not in sections:
            continue
        sheets[s].add(p["sheet"])
        for i, line in enumerate(p["lines"], 1):
            for j, text in enumerate(line[1:-1], 2):
                w = F.gl(text)
                if 3 <= len(w) <= 10:
                    assert "".join(w) == text
                    sections[s][w].append((p["pid"], i, j, p["sheet"], p["lang"]))
    assert all(sheets[a].isdisjoint(sheets[b]) for a, b in combinations(SECTIONS, 2))
    return sections


def frames(words):
    fr = defaultdict(set)
    for w in sorted(words):
        for j in range(1, len(w) - 1):
            fr[w[:j], w[j + 1 :]].add(w[j])
    return dict(fr)


def masked_key(key):
    a, b = key
    return " ".join((*a, "□", *b))


def fill(key, c):
    a, b = key
    return a + (c,) + b


def selected(fr, omit, abc):
    return {
        k: tuple(sorted(v.intersection(abc)))
        for k, v in fr.items()
        if k not in omit and v.intersection(abc)
    }


def counts(fr):
    ct = defaultdict(Counter)
    for (a, b), answers in fr.items():
        for c in answers:
            ct[c][a[-1], b[0]] += 1
    return ct


def alphabet(raw):
    return tuple(sorted(c for c, d in counts(raw).items() if d.total() >= 40))


def similarities(ct, abc):
    result = {}
    for x, y in combinations(abc, 2):
        a, b = ct[x], ct[y]
        denominator = sqrt(a.total() * b.total())
        result[x, y] = (
            fsum(sqrt(a[k] * b[k]) for k in sorted(a.keys() & b.keys())) / denominator
            if denominator
            else 0.0
        )
    return result


def groupings(sim, abc, threshold=0.6):
    groups = sorted((c,) for c in abc)
    while len(groups) > 1:
        choices = []
        for a, b in combinations(groups, 2):
            s = min(sim[tuple(sorted((x, y)))] for x in a for y in b)
            choices.append((-s, a, b))
        neg, a, b = min(choices)
        if -neg < threshold:
            break
        groups.remove(a)
        groups.remove(b)
        groups.append(tuple(sorted(a + b)))
        groups.sort()
    return tuple(g for g in groups if len(g) > 1)


def edges(groups):
    return {p for g in groups for p in combinations(g, 2)}


def frozen():
    h = frames(source("ZL")["H"])
    abc = alphabet(h)
    sim = similarities(counts(h), abc)
    return abc, {t: groupings(sim, abc, t) for t in LEVELS}


def wordinfo(words, key, g):
    seq = fill(key, g)
    hits = words[seq]
    pid, line, pos, sheet, lang = hits[0]
    return [
        "".join(seq),
        pid,
        line,
        pos,
        len(hits),
        len({h[3] for h in hits}),
        sheet,
        lang,
    ]


def inventory():
    abc, fixed = frozen()
    links = edges(fixed[0.6])
    print("H ZL", abc, fixed)
    stats = []
    results = []
    examples = []
    groups = []
    for read in F.READINGS:
        src = source(read)
        train = frames(src["H"])
        own = alphabet(train)
        learned = groupings(similarities(counts(train), own), own)
        print(read, "own", learned)
        for s, words in src.items():
            raw = frames(words)
            omit = set() if s == "H" else set(train)
            fr = selected(raw, omit, abc)
            ct = counts(fr)
            sim = similarities(ct, abc)
            multi = {k: v for k, v in fr.items() if len(v) > 1}
            assert all(len(k[0]) and len(k[1]) for k in fr)
            assert not set(fr).intersection(omit)
            stats.append(
                {
                    "reading": read,
                    "section": s,
                    "tokens": sum(map(len, words.values())),
                    "types": len(words),
                    "raw_masks": len(raw),
                    "seen_masks": len(omit.intersection(raw)),
                    "kept": len(fr),
                    "multi": len(multi),
                    "positions": sum(map(len, fr.values())),
                    "pair_instances": sum(
                        len(v) * (len(v) - 1) // 2 for v in multi.values()
                    ),
                }
            )
            n = Counter()
            for k, v in multi.items():
                for x, y in combinations(v, 2):
                    n[x, y] += 1
                    m = wordinfo(words, k, x)
                    r = wordinfo(words, k, y)
                    examples.append(
                        [
                            read,
                            s,
                            x,
                            y,
                            masked_key(k),
                            len(v),
                            int((x, y) in links),
                            *m,
                            *r,
                        ]
                    )
            for (x, y), z in sim.items():
                results.append(
                    {
                        "reading": read,
                        "section": s,
                        "x": x,
                        "y": y,
                        "nx": ct[x].total(),
                        "ny": ct[y].total(),
                        "shared": n[x, y],
                        "similarity": z,
                        "same_class": int((x, y) in links),
                        "own_h": int((x, y) in edges(learned)),
                    }
                )
            for t in LEVELS:
                for g in groupings(sim, abc, t):
                    groups.append(
                        {
                            "reading": read,
                            "section": s,
                            "threshold": t,
                            "members": " ".join(g),
                        }
                    )
    df = pd.DataFrame(results)
    base = df[df.reading == "ZL"]
    passed = {
        p
        for p, block in base.groupby(["x", "y"])
        if block.same_class.all()
        and (block[block.section != "H"].shared >= 3).all()
        and (block[block.section != "H"].similarity >= 0.5).all()
    }
    df["passes"] = [int((x, y) in passed) for x, y in zip(df.x, df.y, strict=True)]
    df.to_csv(OUT / "pairs.csv", index=False)
    col = ["reading", "section", "x", "y", "mask", "options", "same_class"]
    col.extend(
        f"{name}_{side}"
        for side in ["x", "y"]
        for name in ["word", "page", "line", "pos", "count", "sheets", "sheet", "group"]
    )
    ex = pd.DataFrame(examples, columns=col)
    assert not ex.duplicated(["reading", "section", "mask", "x", "y"]).any()
    ex.to_csv(OUT / "examples.csv.gz", index=False, compression=ZIP)
    pd.DataFrame(groups).to_csv(OUT / "groups.csv", index=False)
    pd.DataFrame(stats).to_csv(OUT / "coverage.csv", index=False)
    (OUT / "classes.json").write_text(
        json.dumps(
            {"alphabet": abc, "groups": fixed, "accepted": sorted(passed)}, indent=1
        )
        + "\n"
    )
    print(pd.DataFrame(stats).to_string(index=False))
    print(
        df[(df.reading == "ZL") & (df.same_class == 1)].round(3).to_string(index=False)
    )
    print("consistent", sorted(passed))


if __name__ == "__main__":
    inventory()

"""Descriptive decomposition after finding both more repeats and more unseen forms."""

import itertools
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine as E
import score as S


def run(job):
    name, f, quick = job
    pp = E.corpus.load(name)
    test = [p for p in pp if p["fold"] == f]
    known = {w for p in pp if p["fold"] != f for line in p["lines"] for w in line}
    rows = []
    for mode, rep, book in S.texts(name, f, test, quick):
        if mode not in ("real", "full"):
            continue
        for p in test:
            lines = book[p["pid"]]
            s = Counter()
            past = set()
            for j, line in enumerate(lines):
                if j:
                    for w in line[1:-1]:
                        s["words"] += 1
                        tag = ("known" if w in known else "unknown") + (
                            "_repeat" if w in past else "_fresh"
                        )
                        s[tag] += 1
                past.update(line)
                for a, b in itertools.pairwise(line):
                    s["pairs"] += 1
                    if S.voy.near(a, b):
                        s[
                            "near_known" if a in known and b in known else "near_other"
                        ] += 1
            rows.append(
                dict(
                    mode=mode,
                    rep=rep,
                    pid=p["pid"],
                    group=p["lang"],
                    fold=f,
                    sheet=p["sheet"],
                    **s,
                )
            )
    with (E.OUT / f"lexicon_{name}_{f}.csv.gz").open("wb") as stream:
        pd.DataFrame(rows).fillna(0).to_csv(stream, compression="gzip", index=False)


def combine():
    parts = []
    for name in E.READINGS:
        df = pd.concat(
            pd.read_csv(E.OUT / f"lexicon_{name}_{f}.csv.gz") for f in range(3)
        ).fillna(0)
        terms = ["known_repeat", "known_fresh", "unknown_repeat", "unknown_fresh"]
        assert (df[terms].sum(axis=1) == df.words).all()
        for g in ("AB", "A", "B"):
            part = df if g == "AB" else df[df.group == g]
            for mode in ("real", "full"):
                sub = part[part["mode"] == mode]
                r = {
                    "reading": name,
                    "group": g,
                    "mode": mode,
                    "n": int(sub.words.sum() / sub.rep.nunique()),
                }
                r.update({k: 100 * sub[k].sum() / sub.words.sum() for k in terms})
                r.update(
                    {
                        k: 1000 * sub[k].sum() / sub.pairs.sum()
                        for k in ("near_known", "near_other")
                    }
                )
                parts.append(r)
    result = pd.DataFrame(parts)
    print(result[result.group == "AB"].round(3).to_string(index=False))
    result.to_csv(E.OUT / "lexicon.csv", index=False)


if __name__ == "__main__":
    E.execute(run)
    combine()

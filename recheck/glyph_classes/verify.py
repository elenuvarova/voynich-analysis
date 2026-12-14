"""Reconcile rows with source pages. Sensitivity to omitting one bifolium."""

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import inventory as I


def run():
    abc, fixed = I.frozen()
    links = I.edges(fixed[0.6])
    detail = pd.read_csv(I.OUT / "examples.csv.gz", keep_default_na=False)
    assert not detail.isna().any().any()
    assert not detail.duplicated(["reading", "section", "x", "y", "mask"]).any()
    pairs = pd.read_csv(I.OUT / "pairs.csv")
    cov = pd.read_csv(I.OUT / "coverage.csv")
    outcomes = pd.read_csv(I.OUT / "comparison.csv")
    choice = pd.read_csv(I.OUT / "choice.csv")
    assert json.loads((I.OUT / "classes.json").read_text())["accepted"] == [
        ["ch", "sh"],
        ["k", "t"],
    ]
    overlap = []
    sensitivity = []
    for read in I.F.READINGS:
        src = I.source(read)
        pages = {p["pid"]: p for p in I.F.corpus.load(read)}
        omit = set(I.frames(src["H"]))
        for s, words in src.items():
            raw = I.frames(words)
            exclude = set() if s == "H" else omit
            chosen = I.selected(raw, exclude, abc)
            rows = detail[(detail.reading == read) & (detail.section == s)]
            by = Counter()
            for r in rows.itertuples(index=False):
                w = I.F.gl(r.word_x)
                v = I.F.gl(r.word_y)
                assert len(w) == len(v)
                (j,) = [i for i in range(len(w)) if w[i] != v[i]]
                assert 0 < j < len(w) - 1 and w[j] == r.x and v[j] == r.y
                k = w[:j], w[j + 1 :]
                assert I.masked_key(k) == r.mask and k not in exclude
                assert (
                    len(chosen[k]) == r.options
                    and ((r.x, r.y) in links) == r.same_class
                )
                by[r.x, r.y] += 1
                for side in ["x", "y"]:
                    p = pages[getattr(r, "page_" + side)]
                    line = p["lines"][getattr(r, "line_" + side) - 1]
                    pos = getattr(r, "pos_" + side)
                    assert 1 < pos < len(line) and p["section"] == s
                    assert line[pos - 1] == getattr(r, "word_" + side)
            evidence = pairs[(pairs.reading == read) & (pairs.section == s)]
            for r in evidence.itertuples(index=False):
                assert by[r.x, r.y] == r.shared
            assert len(rows) == int(
                cov[(cov.reading == read) & (cov.section == s)].pair_instances.iloc[0]
            )
            if s != "H":
                m = rows.groupby("mask").same_class.mean()
                cond = outcomes[
                    (outcomes.reading == read)
                    & (outcomes.section == s)
                    & (outcomes.version == "primary")
                ]
                assert len(cond) == 2 and np.allclose(cond.actual, m.mean())
                for r in choice[
                    (choice.reading == read) & (choice.section == s)
                ].itertuples(index=False):
                    assert r.shared == by[r.x, r.y]
            sheets = sorted({h[3] for hits in words.values() for h in hits})
            other = I.frames(src["S" if s == "B" else "B"]) if s != "H" else {}
            if s != "H":
                for k, v in chosen.items():
                    if len(v) > 1:
                        overlap.append(
                            {
                                "reading": read,
                                "section": s,
                                "mask": I.masked_key(k),
                                "other": " ".join(sorted(other.get(k, []))),
                            }
                        )
            for drop in ["none", *sheets]:
                test = I.selected(
                    I.frames(
                        [
                            w
                            for w, hits in words.items()
                            if any(h[3] != drop for h in hits)
                        ]
                    ),
                    exclude,
                    abc,
                )
                sim = I.similarities(I.counts(test), abc)
                matched = I.edges(I.groupings(sim, abc))
                for x, y in sorted(links):
                    keys = {k for k, v in test.items() if x in v and y in v}
                    sensitivity.append(
                        {
                            "reading": read,
                            "section": s,
                            "drop": drop,
                            "x": x,
                            "y": y,
                            "shared": len(keys),
                            "in_group": int((x, y) in matched),
                            "similarity": sim[x, y],
                            "exclusive": len(keys - set(other)),
                        }
                    )
    pd.DataFrame(overlap).to_csv(I.OUT / "overlap.csv", index=False)
    df = pd.DataFrame(sensitivity)
    df.to_csv(I.OUT / "omissions.csv", index=False)
    primary = df[
        (df.reading == "ZL") & ((df.x == "ch") | ((df.x == "k") & (df.y == "t")))
    ]
    print(primary[primary["drop"] == "none"].round(4).to_string(index=False))
    print(
        primary[primary["drop"] != "none"]
        .groupby(["section", "x", "y"])
        .agg(
            n=("drop", "size"),
            together=("in_group", "sum"),
            fewest=("shared", "min"),
            lowest=("similarity", "min"),
        )
        .to_string()
    )
    print(
        "Verified",
        len(detail),
        "pairs of words across",
        len(detail.drop_duplicates(["reading", "section", "mask"])),
        "masked forms.",
    )
    print("Test", len(detail[detail.section != "H"]), "pairs.")
    print("Word forms per section and masks reconciled with source pages.")


if __name__ == "__main__":
    run()

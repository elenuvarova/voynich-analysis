"""Audit contexts and manual examples; preserve the original pre-analysis definitions."""

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data_pairs as D


def run(name):
    pp = D.corpus.load(name)
    pages = {p["pid"]: p for p in pp}
    main = pd.read_csv(D.OUT / f"positions_{name}_main.csv.gz", keep_default_na=False)
    sample = []
    for a in main.itertuples():
        p = pages[a.pid]
        l, r = p["lines"][a.j1], p["lines"][a.j2]
        x, y = a.x, a.y
        assert p["fold"] == a.fold and p["sheet"] == a.sheet and p["lang"] == a.group
        assert l[a.t1] == x and r[a.t2] == y
        assert l[a.t1 - 1][-1] == a.left1 and r[a.t2 - 1][-1] == a.left2
        assert l[a.t1 + 1][0] == a.right1 and r[a.t2 + 1][0] == a.right2
        assert (a.rule, x, y) in D.variants(x) and (a.rule, x, y) in D.variants(y)
        assert not {x, y}.intersection(
            [l[a.t1 - 1], r[a.t2 - 1], l[a.t1 + 1], r[a.t2 + 1]]
        )
        assert a.same == (
            (x[0] == y[0] or a.left1 == a.left2)
            and (x[-1] == y[-1] or a.right1 == a.right2)
        )
        if (
            a.same
            and a.rule == "ch"
            and (a.right1, a.right2) in (("c", "q"), ("q", "c"))
        ):
            sample.append(
                {
                    "pid": a.pid,
                    "x": x,
                    "y": y,
                    "sides": [a.right1, a.right2],
                    "j": [a.j1 + 1, a.j2 + 1],
                    "text": [l[a.t1 - 1 : a.t1 + 2], r[a.t2 - 1 : a.t2 + 2]],
                    "correct": bool(a.logit2 > 0),
                }
            )
    for k in range(3):
        value = main[f"logit{k}"].values
        assert np.allclose(
            main[f"bits{k}"], np.log2(2 / (1 + np.exp(-value))), atol=1e-10
        )
    if name == "ZL":
        ex = [
            next(row for row in sample if row["sides"] == s)
            for s in (["c", "q"], ["q", "c"])
        ]
        assert ex[0]["correct"] and not ex[1]["correct"]
        (D.OUT / "examples.json").write_text(json.dumps(ex, indent=1) + "\n")
    return {
        "pages": len(pages),
        "comparisons": len(main),
        "sheets": main.sheet.nunique(),
    }


if __name__ == "__main__":
    d = {name: run(name) for name in D.NAMES}
    for path in D.OUT.glob("plan*.sha256"):
        for row in path.read_text().splitlines():
            sha, name = row.split("  ", 1)
            assert hashlib.sha256((D.ROOT / name).read_bytes()).hexdigest() == sha
    (D.OUT / "checks.json").write_text(json.dumps(d, indent=1) + "\n")
    print(d)

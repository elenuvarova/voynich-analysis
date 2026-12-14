"""Independent fourth-corner checks by binary matrix multiplication and structural variation."""

import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model as M
import summarize as S
from model import OUT, F


def audit(t):
    flags = []
    for name in F.READINGS:
        pages = F.split(name)
        for f, held in pages.items():
            ref = set(F.lexicon(F.training(pages, f)))
            ids = {p["pid"]: p for p in held}
            for task in M.TASKS:
                d = pd.read_csv(
                    OUT / f"choices_{name}_glyph_{task}.csv.gz", keep_default_na=False
                )
                for r in d[d.fold == f].itertuples():
                    assert ids[r.pid]["lines"][r.line - 1][r.position - 1] == r.word
                    assert r.source in ref and r.word not in ref
                    assert r.base_guess not in ref and r.analog_guess not in ref
                    assert (
                        M.parts(r.word, task, "glyph")[0]
                        == M.parts(r.source, task, "glyph")[0]
                    )
            for cut, q in t[(t.reading == name) & (t.fold == f)].groupby("cut"):
                left, right = map(int, cut.split("+"))
                graph = defaultdict(list)
                for w in ref:
                    v = F.gl(w)
                    if len(v) >= left + right + 2:
                        graph["".join(v[left:-right])].append(
                            ("".join(v[:left]), "".join(v[-right:]))
                        )
                for stem, z in q.groupby("stem"):
                    known = graph[stem]
                    start = sorted({a for a, _ in known})
                    end = sorted({b for _, b in known})
                    m = np.array(
                        [[(a, b) in known for b in end] for a in start], int
                    ).reshape(len(start), len(end))
                    links = m @ m.T @ m
                    possible = set()
                    for i, a in enumerate(start):
                        for j, b in enumerate(end):
                            if m[i, j]:
                                continue
                            g = F.gl(a + stem + b)
                            if (
                                "".join(g[:left]),
                                "".join(g[left:-right]),
                                "".join(g[-right:]),
                            ) == (a, stem, b):
                                possible.add(int(links[i, j] > 0))
                    for r in z.itertuples():
                        assert r.word not in ref and r.word == r.left + stem + r.right
                        assert r.seen == int(bool(known))
                        assert r.both == int(r.left in start and r.right in end)
                        if r.both:
                            assert r.full in possible and r.full == int(
                                links[start.index(r.left), end.index(r.right)] > 0
                            )
                        if r.full:
                            assert {r.aY, r.bY, r.bX} <= ref
                        flags.append((r.Index, len(possible)))
    assert len(flags) == len(t)
    t["possibilities"] = pd.Series(dict(flags))
    assert t.possibilities.notna().all()
    return t


def main():
    for key in ["plan", "controls", "rectangle", "followup", "inputs"]:
        for line in (OUT / (key + ".sha256")).read_text().splitlines():
            h, fn = line.split(maxsplit=1)
            assert hashlib.sha256((M.ROOT / fn).read_bytes()).hexdigest() == h
    t = audit(pd.read_csv(OUT / "corners.csv.gz", keep_default_na=False))
    t[t.both == 1].to_csv(OUT / "examples.csv.gz", index=False, compression=M.ZIP)
    rows = []
    for (name, cut), sub in t[t.both == 1].groupby(["reading", "cut"]):
        for n in (20, 5):
            matched = sub[sub.sim_both >= n]
            for mode in ("structural", "sample"):
                x = (
                    matched[matched.possibilities == 2].copy()
                    if mode == "structural"
                    else matched[
                        (matched.sim_full > 0) & (matched.sim_full < matched.sim_both)
                    ].copy()
                )
                if len(x) < 4:
                    continue
                x["expected"] = x.sim_full / x.sim_both
                x["gain"] = x.full - x.expected
                _, _, lo, hi = S.interval(x, 3000)
                rows.append(
                    {
                        "reading": name,
                        "cut": cut,
                        "threshold": n,
                        "mode": mode,
                        "matched": len(matched),
                        "n": len(x),
                        "stems": x.stem.nunique(),
                        "actual": x.full.mean(),
                        "generator": x.expected.mean(),
                        "gap": x.gain.mean(),
                        "lo": lo,
                        "hi": hi,
                    }
                )
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "restricted.csv", index=False)
    print(
        out[(out.cut == "1+1") & (out.threshold == 20)].round(5).to_string(index=False)
    )
    check = {
        "rectangle_rows": len(t),
        "checked_choice_positions": int(
            pd.read_csv(OUT / "scores.csv")
            .query('subset=="all" and unit=="glyph"')
            .n.sum()
        ),
        "verified": "matrix corners, alternatives, page alignment, input files",
    }
    (OUT / "checks.json").write_text(json.dumps(check, indent=2) + "\n")
    print(check)


if __name__ == "__main__":
    main()

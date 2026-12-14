"""Build the stand-alone report from the checked outputs. No third-party dependencies."""

import csv
import gzip
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "data/glyph-classes-2026-12-14"


def rows(name):
    path = OUT / name
    with gzip.open(path, "rt") if name.endswith(".gz") else path.open() as src:
        return list(csv.DictReader(src))


def make():
    other = {
        (r["reading"], r["section"], r["mask"]): r["other"] for r in rows("overlap.csv")
    }
    data = {}
    for r in rows("examples.csv.gz"):
        v, s, k = r["reading"], r["section"], r["mask"]
        t = [r["x"], r["y"], k]
        for side in ["x", "y"]:
            t.extend(r[a + "_" + side] for a in ("page", "line", "pos", "count"))
        t.append(other[v, s, k] if s != "H" else "")
        data.setdefault(v + s, []).append(t)
    pairs = []
    for r in rows("pairs.csv"):
        if int(r["same_class"]):
            x, y = r["x"], r["y"]
            sample = [t for t in data[r["reading"] + r["section"]] if t[:2] == [x, y]]
            assert int(r["shared"]) == len(sample)
            r["exclusive"] = len([t for t in sample if not t[-1]])
            pairs.append(r)
    for r in rows("omissions.csv"):
        if r["drop"] == "none":
            (z,) = [
                t
                for t in pairs
                if all(t[a] == r[a] for a in ["reading", "section", "x", "y"])
            ]
            assert z["exclusive"] == int(r["exclusive"])
    exact = [
        r
        for r in rows("exact.csv")
        if r["iteration"] == "0" and r["version"] == "original"
    ]
    content = json.dumps(
        {
            "examples": data,
            "pairs": pairs,
            "exact": exact,
            "context": rows("contrasts.csv"),
        },
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    ).replace("<", r"\u003c")
    template = (HERE / "template.html").read_text()
    assert template.count("%%DATA%%") == 1
    (OUT / "index.html").write_text(template.replace("%%DATA%%", content))
    print("Examples", sum(map(len, data.values())))


if __name__ == "__main__":
    make()

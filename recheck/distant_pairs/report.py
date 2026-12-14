"""Rebuild the offline Russian report with only Python's standard library."""

import csv
import gzip
import json
import re
from collections import defaultdict
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "data/distant-pairs-2026-12-14"


def rows(name):
    path = OUT / name
    with gzip.open(path, "rt") if name.endswith(".gz") else path.open() as src:
        return list(csv.DictReader(src))


def key(t):
    return tuple(t[k] for k in ("pid", "line", "position", "word", "index"))


def cases(name, d):
    bridge = (
        {key(t): float(t["other"]) for t in rows(f"bridge_{name}.csv.gz")}
        if d == 2
        else {}
    )
    examples = []
    for t in rows(f"test_{name}_2_{d}.csv.gz"):
        glyphs = re.findall(r"c[kptf]h|[cs]h|.", t["word"])
        j = int(t["index"]) - 1
        assert len(glyphs) == int(t["length"]) and glyphs[j] == t["glyph"]
        assert t["left"] == (glyphs[j - d] if j >= 2 + d else "")
        assert t["right"] == (glyphs[j + d] if j + d < len(glyphs) - 2 else "")
        arr = [
            " ".join(glyphs),
            j,
            t["pid"],
            int(t["line"]),
            int(t["position"]),
            t["group"],
            int(t["fold"]) + 1,
        ]
        for tag in ("base", "pair", "joint"):
            arr.extend([t[tag + "_guess"], round(float(t[tag]), 6)])
        if d == 2:
            arr.append(round(bridge[key(t)], 6))
        examples.append(arr)
    return examples


def build():
    profiles = {}
    for t in rows("comparison.csv"):
        profiles["-".join(t[k] for k in ("reading", "cut", "distance", "metric"))] = t
    for t in rows("bridges.csv"):
        profiles[t["reading"] + "-bridge-" + t["metric"]] = t
    effects = defaultdict(list)
    for t in rows("synthetic.csv"):
        if int(t["distance"]) == 2:
            effects[t["mode"] + "-joint"].append(float(t["joint_gain"]))
    for t in rows("transfer.csv"):
        effects[t["mode"] + "-other"].append(float(t["other_gain"]))
    assert all(len(v) == 12 for v in effects.values())
    data = {
        "stats": profiles,
        "samples": {
            f"{name}{d}": cases(name, d) for name in ("ZL", "RF", "IT") for d in (2, 3)
        },
        "controls": {k: mean(v) for k, v in effects.items()},
    }
    for k, v in data["samples"].items():
        assert len(v) == int(
            profiles[k[:2] + "-2-" + k[-1] + "-joint_gain"]["positions"]
        )
    payload = json.dumps(
        data, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    ).replace("<", r"\u003c")
    template = (HERE / "template.html").read_text()
    assert template.count("%%PAYLOAD%%") == 1
    (OUT / "index.html").write_text(template.replace("%%PAYLOAD%%", payload))
    print({k: len(v) for k, v in data["samples"].items()})


if __name__ == "__main__":
    build()

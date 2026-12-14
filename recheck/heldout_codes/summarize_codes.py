"""Summarise the paired held-out experiments. Each fold and each source has equal weight."""

import csv
import json
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "data/heldout-codes-2026-12-13"
GROUPS = ["AB", "A", "B"]
BASES = ["F229", "F120"]


def read():
    return [
        json.loads((OUT / f"{name}-{fold}.json").read_text())
        for name in BASES
        for fold in range(3)
    ]


def average(rows):
    # A missing share on any replicate stays missing in the main comparison.
    return {
        k: mean(r[k] for r in rows) if all(r.get(k) is not None for r in rows) else None
        for k in rows[0]
    }


def score(row, ref):
    def effect(name, shift):
        d = ref[name] - shift
        if row[name] is None:
            return False
        return (
            0.5 * d <= row[name] - shift <= 2 * d
            if d > 0
            else abs(row[name] - ref[name]) <= 0.10
        )

    tests = {
        k: abs(row[k] - ref[k]) <= 0.25 * ref[k]
        for k in ("same", "other", "copies_per_1000")
    }
    tests.update(
        difference=effect("difference", 0.0), line_ratio=effect("line_ratio", 1.0)
    )
    for k, tol in {
        "rare": 0.15,
        "FF20": 0.15,
        "obs_expected": 0.20,
        "h2": 0.15,
        "length": 0.30,
        "mi": 0.04,
    }.items():
        tests[k] = (
            row[k] is not None and ref[k] is not None and abs(row[k] - ref[k]) <= tol
        )
    return tests


def compare(runs, arms):
    cells = []
    for case in runs:
        group_rows = case["ms"]
        for group, ref in group_rows.items():
            for arm in arms:
                values = [s["groups"][group] for s in case["runs"][arm]]
                a = average(values)
                tests = score(a, ref)
                cells.append(
                    {
                        "source": case["source"],
                        "fold": case["fold"],
                        "group": group,
                        "arm": arm,
                        "seeds": len(values),
                        "measure": a,
                        "checks": tests,
                        "passed": all(tests.values()),
                    }
                )
    result = {}
    for group in GROUPS:
        result[group] = {}
        for source in ["both", *BASES]:
            subset = [
                case for case in runs if source == "both" or case["source"] == source
            ]
            # One MS reference per fold, irrespective of how many source texts there are.
            refs = {case["fold"]: case["ms"][group] for case in subset}
            rows = {"ms": average(list(refs.values()))}
            for arm in arms:
                sel = [
                    c
                    for c in cells
                    if c["group"] == group
                    and c["arm"] == arm
                    and (source == "both" or c["source"] == source)
                ]
                rows[arm] = average([c["measure"] for c in sel])
            result[group][source] = rows
    passed = {}
    for arm in arms:
        sel = [c for c in cells if c["group"] != "AB" and c["arm"] == arm]
        assert len(sel) == 12
        passed[arm] = {k: sum(c["checks"][k] for c in sel) for k in sel[0]["checks"]}
        passed[arm]["together"] = sum(c["passed"] for c in sel)
    return cells, result, passed


def export(name, rows):
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with (OUT / name).open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    runs = read()
    arms = list(runs[0]["runs"])
    for i in range(3):
        assert runs[i]["ms"] == runs[i + 3]["ms"]
    assert [r["fold"] for r in runs] == [0, 1, 2] * 2
    cells, result, passed = compare(runs, arms)
    summary = {"averages": result, "passed": passed, "cells": cells}
    (OUT / "summary.json").write_text(
        json.dumps(summary, indent=1, allow_nan=False) + "\n"
    )
    export(
        "summary.csv",
        [
            dict(group=g, source=s, arm=a, **vals)
            for g, by_source in result.items()
            for s, by_arm in by_source.items()
            for a, vals in by_arm.items()
        ],
    )
    out = []
    for case in runs[:3]:
        for g, ms in case["ms"].items():
            out.append(dict(source="ZL", fold=case["fold"], group=g, arm="ms", **ms))
    for c in cells:
        out.append(
            dict(
                source=c["source"],
                fold=c["fold"],
                group=c["group"],
                arm=c["arm"],
                seeds=c["seeds"],
                **c["measure"],
                **{"pass_" + k: v for k, v in c["checks"].items()},
                passed=c["passed"],
            )
        )
    export("by_fold.csv", out)
    keys = [
        "same",
        "other",
        "ratio",
        "difference",
        "line_ratio",
        "rare",
        "FF20",
        "copies_per_1000",
        "obs_expected",
        "mi",
        "h2",
        "length",
        "accuracy",
        "line_accuracy",
        "payload",
    ]
    print(" ".join(keys))
    for group in GROUPS:
        print(group)
        for arm, a in result[group]["both"].items():
            print(
                f"{arm:10}",
                *(f"{a[k]:.3f}" if a.get(k) is not None else " - " for k in keys),
            )
    print(*passed[arms[0]].keys())
    for arm, v in passed.items():
        print(f"{arm:10}", *v.values())


if __name__ == "__main__":
    main()

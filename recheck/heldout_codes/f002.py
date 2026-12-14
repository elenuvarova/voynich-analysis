"""Sensitivity of the descriptive F002 near miss in the §145 preregistration."""

import random
import sys
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parent))
import experiment as e
import homophone_scribe as h


def main():
    name = "ref-mlu/F002"
    s = {"h": 0.3, "b": 0.5, "D": 10, "m": 0.05}
    assert name in h.DESC_MS
    h.OH.setup()
    pages, keys = h.OH.load_base(name)
    words, c = h.OH.ranked(pages)
    book = h.build_book(words, c, s["h"])
    seed0 = h.SEED + 100 * h.BASES.index(name) + ([h.NONE] + h.GRID).index(s)
    base = h.SW.strx(pages)
    out = []
    for seed in [seed0, *range(711000, 711020)]:
        coded, looked, changed = h.write(pages, book, s, random.Random(seed))
        v = h.SW.row(coded, keys, base)
        judge = h.SW.judge(v)
        ws = e.flat(coded)
        g = e.met.graph(ws)
        forward = {x: [y for y in ns if y > x] for x, ns in g.items()}
        a = e.met.pairs(coded, ["F002"] * len(coded), forward, e.Counter(ws))
        ls = [line for p in coded for line in p]
        dec = h.decodes(pages, coded, book)
        j = e.met.naibbe.junction(ls)
        r = e.met.repeats(ls)
        ok = (
            all(judge[k] for k in ("comp", "line", "bud"))
            and min(v["po"], a["ratio"]) >= h.PAGE_MIN
        )
        row = {
            "seed": seed,
            "reported_measures": v,
            "judgement": judge,
            "meets_thresholds": ok,
            "looked": looked,
            "changed": changed,
            "accuracy": dec,
            "mi": j,
            **r,
            **a,
        }
        if seed == seed0:
            assert abs(a["ratio"] - h.exact(coded, keys)) < 1e-10
            assert tuple(
                round(x, 3) for x in (v["po"], a["ratio"], v["FF"], v["lp"], dec)
            ) == (1.223, 1.202, 0.666, 1.142, 0.954)
        out.append(row)
        print(
            seed,
            *(
                round(x, 4)
                for x in (
                    v["po"],
                    a["ratio"],
                    v["FF"],
                    v["rare"],
                    v["lp"],
                    dec,
                    a["same"],
                    a["other"],
                    r["copies_per_1000"],
                    j,
                )
            ),
            ok,
            flush=True,
        )
    rep = out[1:]
    print(
        "F002 passes on new seeds",
        sum(r["meets_thresholds"] for r in rep),
        "/",
        len(rep),
    )
    for k in ("same", "other", "ratio", "copies_per_1000", "mi", "accuracy"):
        print(k, mean(r[k] for r in rep))
    e.save(
        "F002.json",
        {
            "setting": s,
            "source": name,
            "n": sum(c.values()),
            "intervals": h.SW.G["ci"],
            "runs": out,
        },
    )


if __name__ == "__main__":
    main()

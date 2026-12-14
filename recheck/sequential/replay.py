"""Generate new pages with the out-of-fold discount on exact repetitions."""

import gzip
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine as E
import score as S
import summary as R


def run(job):
    name, f, quick = job
    gen, test = E.model(name, f)
    scorer = S.Scorer(gen, name, f)
    values = json.loads((E.OUT / f"familiar_{name}.json").read_text())
    gen.unrestricted = values["unrestricted"][str(f)]
    assert 0 < gen.unrestricted < 1
    layouts = [E.layout(p) for p in test]
    rows = []
    for rep in range(2 if quick else (40 if name == "ZL" else 20)):
        example = {}
        for p in layouts:
            words = gen.page(name, p, "selective", rep)
            stats = scorer.page(p, words)
            seen = set()
            repeats = 0
            for line in words:
                repeats += sum(
                    w in seen and w not in gen.book.index for w in line[1:-1]
                )
                seen.update(line)
            rows.append(
                {
                    "mode": "selective",
                    "rep": rep,
                    "pid": p["pid"],
                    "sheet": p["sheet"],
                    "group": p["lang"],
                    "fold": f,
                    "unknown_repeat": repeats,
                    **stats,
                }
            )
            if rep == 0:
                example[p["pid"]] = words
        if rep == 0 and not quick:
            with gzip.open(
                E.RAW / f"example-selective-{name}-{f}.json.gz", "wt"
            ) as dest:
                json.dump(example, dest, separators=(",", ":"))
    if not quick:
        pd.DataFrame(rows).to_csv(E.OUT / f"replay_{name}_{f}.csv.gz", index=False)
    print(name, f, len(rows), flush=True)


def combine():
    rows = []
    results = {}
    for name in E.READINGS:
        regular = R.load(name, check=False)
        real = regular[regular["mode"] == "real"]
        extra = pd.concat(
            [pd.read_csv(E.OUT / f"replay_{name}_{f}.csv.gz") for f in range(3)]
        )
        n = 40 if name == "ZL" else 20
        assert len(extra) == len(real) * n
        assert (
            not extra.duplicated(["pid", "rep"]).any() and not extra.isna().any().any()
        )
        hits = extra.groupby("rep").unknown_repeat.sum()
        results[name] = {
            "mean": hits.mean(),
            "low": hits.quantile(0.025),
            "high": hits.quantile(0.975),
        }
        d = R.summarize(
            name, pd.concat([real, extra], ignore_index=True), {"selective": n}
        )
        rows.extend(d)
    m = pd.DataFrame(rows)
    m.to_csv(E.OUT / "selective.csv", index=False)
    (E.OUT / "replay.json").write_text(json.dumps(results, indent=2) + "\n")
    print(results, flush=True)
    print(
        m[(m.group == "AB") & m.primary]
        .pivot(index="reading", columns="measure", values="model")
        .round(3)
        .to_string()
    )


if __name__ == "__main__":
    E.execute(run)
    if "--quick" not in sys.argv and "--readings" not in sys.argv:
        combine()

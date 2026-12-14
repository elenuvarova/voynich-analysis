"""Does this particular page help after one-edit coverage of the training vocabulary?"""

import math
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import forward
import frames as F
from edits import Editor, candidates

WORDS = ["types", "tokens", "section_types", "section_tokens"]
COLUMNS = ["one", *WORDS]
MODELS = {
    "reference": COLUMNS,
    "ref_page": COLUMNS + ["history"],
    "ref_page_recent": COLUMNS + ["history", "online"],
    "ref_far": COLUMNS + ["far"],
    "page_alone": ["one", "history"],
}
CONTRASTS = {
    "page_increment": ("ref_page", "reference"),
    "recent_increment": ("ref_page_recent", "ref_page"),
    "far_increment": ("ref_far", "reference"),
    "ref_increment": ("ref_page", "page_alone"),
}


def features(train, test):
    assert {p["sheet"] for p in train}.isdisjoint(p["sheet"] for p in test)
    ref = F.lexicon(train)
    rows = []
    for group in "AB":
        ed = Editor(train, group, ref)
        counts = Counter()
        sections = defaultdict(Counter)
        for p in train:
            if p["lang"] == group:
                words = [x for line in p["lines"] for x in line[1:-1] if len(x) >= 3]
                counts.update(words)
                sections[p["section"]].update(words)
        ed.check(counts)
        assert counts and counts.total() == sum(c.total() for c in sections.values())
        nt = counts.total()
        cache = {}
        for p in test:
            if p["lang"] != group:
                continue
            fr = F.Frame(p, ref)
            ws = fr.words
            section = sections.get(p["section"]) or counts
            ns = section.total()
            for i in fr.target:
                y = ws[i]
                if y not in cache:
                    py = ed.prob(y)
                    cache[y] = {
                        x: ed.ratio(x, y, py)
                        for x in sorted(candidates(y).intersection(ref.keys()))
                    }
                    assert all(v > 0 for v in cache[y].values())
                values = cache[y]
                local = [
                    (j, values.get(ws[j], 0.0)) for j in range(i) if j in fr.source
                ]
                recent = [v for j, v in local if j >= i - 8]
                older = [v for j, v in local if j < i - 8]
                assert len(local) == len(recent) + len(older)
                rows.append(
                    {
                        **F.meta(p),
                        "i": i,
                        "one": 1.0,
                        "types": math.fsum(v for x, v in values.items() if x in counts)
                        / len(counts),
                        "tokens": math.fsum(v * counts[x] for x, v in values.items())
                        / nt,
                        "section_types": math.fsum(
                            v for x, v in values.items() if x in section
                        )
                        / len(section),
                        "section_tokens": math.fsum(
                            v * section[x] for x, v in values.items()
                        )
                        / ns,
                        "history": math.fsum(v for j, v in local) / len(local)
                        if local
                        else 1.0,
                        "online": math.fsum(recent) / len(recent) if recent else 1.0,
                        "far": math.fsum(older) / len(older) if older else 1.0,
                        "n_prior": len(local),
                        "n_far": len(older),
                        "n_recent": len(recent),
                    }
                )
    return pd.DataFrame(rows)


def run(name):
    blocks = F.split(name)
    inside = {}
    for f, train in blocks.items():
        tab = features(train, F.training(blocks, f))
        for h in blocks:
            if h != f:
                inside[f, h] = tab.loc[tab.fold == h]
    results = []
    co = []
    for f, test in blocks.items():
        x, y = [k for k in blocks if k != f]
        inner = pd.concat([inside[x, y], inside[y, x]])
        assert not inner.fold.eq(f).any()
        tab = features(F.training(blocks, f), test)
        for key, cols in MODELS.items():
            w = forward.forecast.mixture(inner[cols].values)
            co.append(
                {
                    "reading": name,
                    "fold": f,
                    "model": key,
                    **dict(zip(cols, w, strict=True)),
                }
            )
            tab[key] = np.log2(tab[cols].values @ w)
        for k, (a, b) in CONTRASTS.items():
            tab[k] = tab[a] - tab[b]
        results.append(tab)
    df = pd.concat(results, ignore_index=True)
    full = pd.read_csv(F.OUT / f"forward_{name}.csv.gz")
    assert df.pid.equals(full.pid) and df.i.equals(full.i)
    assert np.allclose(df[["history", "online"]], full[["history", "online"]])
    assert np.allclose(df.page_alone, full.all_past, atol=2e-6)
    df.to_csv(
        F.OUT / f"vocabulary_{name}.csv.gz",
        index=False,
        compression={"method": "gzip", "mtime": 0},
    )
    rows = []
    for group in ("AB", "A", "B", "fold0", "fold1", "fold2"):
        sub = (
            df[df.group.isin(list(group))]
            if group in ("AB", "A", "B")
            else df[df.fold == int(group[-1])]
        )
        for k in [*MODELS, *CONTRASTS]:
            counts = sub.groupby(["group", "sheet"], as_index=False)[k].agg(
                ["sum", "count"]
            )
            samples = F.bootstrap(counts) @ counts[["sum", "count"]].values
            lo, hi = np.quantile(samples[:, 0] / samples[:, 1], [0.025, 0.975])
            rows.append(
                {
                    "reading": name,
                    "group": group,
                    "measure": k,
                    "n": len(sub),
                    "gain": sub[k].mean(),
                    "lo": lo,
                    "hi": hi,
                }
            )
    return rows, co


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=3) as pool:
        rows, weights = zip(*pool.map(run, F.READINGS))
    df = pd.DataFrame([x for r in rows for x in r])
    df.to_csv(F.OUT / "vocabulary.csv", index=False)
    pd.DataFrame([x for r in weights for x in r]).fillna(0).to_csv(
        F.OUT / "vocabulary_weights.csv", index=False
    )
    print(df[df.group == "AB"].round(5).to_string(index=False))

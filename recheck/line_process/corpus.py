"""Common ingestion, whole-bifolium split and shape checks. Paths relative to project root."""

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/line-process-2026-12-13"
OUT.mkdir(exist_ok=True, parents=True)
sys.path.insert(0, str(ROOT / "scripts"))
import voy

FILES = {"ZL": "pages", "RF": "pages_rf", "IT": "pages_it"}


def load_raw(name):
    raw = voy.load(str(ROOT / "data" / f"{FILES[name]}.json"))
    ids = {p["page"]: (p["meta"].get("Q"), p["meta"].get("B")) for p in raw}
    rows = []
    for i, line in enumerate(voy.lines(raw)):
        q, b = ids[line["page"]]
        rows.append(
            {
                "row": i,
                "page": line["page"],
                "lang": line["lang"],
                "section": line["section"],
                "hand": line["hand"],
                "quire": q,
                "bifolium": b,
                "words": line["words"],
                "seps": line["seps"],
                "start": line["par"],
                "length": len(line["words"]),
            }
        )
    return pd.DataFrame(rows)


def used(df):
    return df[df.lang.isin(["A", "B"]) & (df.length > 0)].copy()


def folds(df):
    # Same split as heldout_codes. No model can see the words of a held-out bifolium.
    groups = used(df).groupby(["quire", "bifolium", "lang"]).length.sum()
    result = {}
    for lang in "AB":
        snake = (0, 1, 2, 2, 1, 0) if lang == "A" else (2, 1, 0, 0, 1, 2)
        keys = sorted(
            [(q, b) for q, b, g in groups.index if g == lang],
            key=lambda k: (-groups[k[0], k[1], lang], k),
        )
        for i, k in enumerate(keys):
            assert k not in result
            result[k] = snake[i % 6]
    assert len(result) == 48
    return result


def pages(df, lookup):
    data = []
    for pid, g in used(df).groupby("page", sort=False):
        first = g.iloc[0]
        sheet = (first.quire, first.bifolium)
        assert all(
            g[c].nunique(dropna=False) == 1
            for c in ("lang", "section", "hand", "quire", "bifolium")
        )
        data.append(
            {
                "pid": pid,
                "sheet": "-".join(sheet),
                "fold": lookup[sheet],
                "lang": first.lang,
                "section": first.section,
                "hand": None if pd.isna(first.hand) else first.hand,
                "lines": g.words.tolist(),
                "seps": g.seps.tolist(),
                "starts": [True, *g.start.tolist()[1:]],
            }
        )
    return data


def load(name):
    zl = load_raw("ZL")
    return pages(zl if name == "ZL" else load_raw(name), folds(zl))


def audit():
    for name in FILES:
        df = load_raw(name)
        v = df.drop(columns=["words", "seps"])
        print(name, v.shape)
        print(v.head().to_string(index=False))
        v.info()
        print(v.describe(include="all").to_string())
        print(v.isna().sum().to_dict(), "duplicate row IDs", v.row.duplicated().sum())
        assert not v.row.duplicated().any()
        assert all(len(s) == len(w) for s, w in zip(df.seps, df.words, strict=True))
        before = len(df)
        u = used(df)
        print(
            "Rows",
            before,
            "->",
            len(u),
            "tokens",
            df.length.sum(),
            "->",
            u.length.sum(),
            "empty",
            sum(df.length == 0),
            "outside A/B",
            sum(~df.lang.isin(["A", "B"])),
        )
        print("Missing in retained lines", u.isna().sum().to_dict())
        print(
            "Repeated strings in retained lines, kept",
            u.words.map(tuple).duplicated().sum(),
        )
        print("Alphabet", sorted({x for line in u.words for w in line for x in w}))
        print(
            u.groupby(["lang", "section", "hand"], dropna=False).length.agg(
                ["count", "sum", "median", "max"]
            )
        )
        pp = load(name)
        print(
            "Pages",
            len(pp),
            "sheets",
            len({p["sheet"] for p in pp}),
            "eligible interiors",
            sum(max(0, len(l) - 2) for p in pp for l in p["lines"]),
        )
        assert all(all(w for w in line) for p in pp for line in p["lines"])
        if name == "ZL":
            assert len(pp) == 197 and sum(u.length) == 34309
            previous = ROOT / "data/heldout-codes-2026-12-13/split.json"
            if previous.exists():
                assert {
                    p["page"]: p["fold"] for p in json.loads(previous.read_text())
                } == {p["pid"]: p["fold"] for p in pp}
                print("Reproduces previous split")
        print()


if __name__ == "__main__":
    audit()

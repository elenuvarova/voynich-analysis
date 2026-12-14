"""Average masks within each word. Crossed bootstrap by spelling and bifolium."""

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import predict as P
from predict import OUT, F

KEYS = ["pid", "line", "position"]
FIELDS = list(P.MODELS) + [k + "_hit" for k in P.MODELS] + list(P.DIFF)


def intervals(t, reps):
    sheet = pd.factorize(t.group + "_" + t.sheet, sort=True)[0]
    form = pd.factorize(t.word, sort=True)[0]
    ns = t.sheet.nunique()
    na = t[t.group == "A"].sheet.nunique()
    nf = t.word.nunique()
    rng = np.random.default_rng(20261214)
    out = []
    values = t[list(P.DIFF)].values
    for start in range(0, reps, 250):
        size = min(250, reps - start)
        x = np.concatenate(
            [rng.multinomial(n, [1 / n] * n, size) for n in (na, ns - na) if n], axis=1
        )
        y = rng.multinomial(nf, [1 / nf] * nf, size)
        w = (x[:, sheet] * y[:, form]).astype(float)
        w = w[w.sum(axis=1) > 0]
        out.append((w @ values) / w.sum(axis=1)[:, None])
    return np.quantile(
        np.concatenate(out), [0.05 / 6, 1 - 0.05 / 6, 0.025, 0.975], axis=0
    )


def inspect(name):
    df = pd.read_csv(OUT / f"masks_{name}.csv.gz", keep_default_na=False)
    assert np.isfinite(df[FIELDS].values).all() and (df.options >= 2).all()
    assert not df.duplicated(KEYS + ["index"]).any()
    assert df.groupby(KEYS).size().eq(df.groupby(KEYS).length.first() - 2).all()
    blocks = F.split(name)
    for f, group in blocks.items():
        ref = F.lexicon(F.training(blocks, f))
        words = {p["pid"]: p["lines"] for p in group}
        for r in df[df.fold == f].itertuples(index=False):
            assert (
                words[r.pid][r.line - 1][r.position - 1] == r.word and r.word not in ref
            )
            w = F.gl(r.word)
            j = df.columns.get_loc("index")
            index = r[j] - 1
            assert w[index] == r.glyph and 0 < index < len(w) - 1
            for k in P.MODELS:
                guess = getattr(r, k + "_guess")
                candidate = w[:index] + (guess,) + w[index + 1 :]
                s = "".join(candidate)
                assert F.gl(s) == candidate and s not in ref
                assert (guess == r.glyph) == getattr(r, k + "_hit")
                assert getattr(r, k) <= 1.0e-10
    words = df.groupby(
        KEYS + ["word", "length", "covered", "group", "fold", "sheet"], as_index=False
    )[FIELDS].mean()
    assert (len(words), int(words.covered.sum())) == {
        "ZL": (2660, 888),
        "RF": (2450, 812),
        "IT": (2719, 904),
    }[name]
    words.to_csv(OUT / f"words_{name}.csv.gz", compression=P.ZIP, index=False)
    all_text = [
        x
        for pp in blocks.values()
        for p in pp
        for line in p["lines"]
        for x in line[1:-1]
        if 5 <= len(F.gl(x)) <= 10
    ]
    ct = []
    for key, texts in (("all", all_text), ("new", words.word.tolist())):
        for unit, items in (("tokens", texts), ("types", set(texts))):
            ct.append(
                {
                    "reading": name,
                    "scope": key,
                    "unit": unit,
                    "n": len(items),
                    "fits": sum(bool(P.slotgen.G.fullmatch(x)) for x in items),
                }
            )
    subsets = {
        "all": words,
        "types": words.drop_duplicates("word"),
        "matches": words[words.covered == 1],
        "outside": words[words.covered == 0],
        "short": words[words.length <= 6],
        "long": words[words.length > 6],
    }
    for g in "AB":
        subsets[g] = words[words.group == g]
    for f in range(3):
        subsets[str(f)] = words[words.fold == f]
    rows = []
    for tag, t in subsets.items():
        q = intervals(t, 20000 if tag == "all" else 2500)
        for i, (k, (a, b)) in enumerate(P.DIFF.items()):
            v = t[k].mean()
            assert np.isclose(v, t[a].mean() - t[b].mean())
            s = t.groupby("sheet")[k].agg(["sum", "count"])
            omit = (s["sum"].sum() - s["sum"]) / (len(t) - s["count"])
            rows.append(
                {
                    "reading": name,
                    "subset": tag,
                    "contrast": k,
                    "model": a,
                    "baseline": b,
                    "n": len(t),
                    "types": t.word.nunique(),
                    "sheets": t.sheet.nunique(),
                    "gain": v,
                    "lo": q[0, i],
                    "hi": q[1, i],
                    "lo95": q[2, i],
                    "hi95": q[3, i],
                    "loss": -t[a].mean(),
                    "base_loss": -t[b].mean(),
                    "accuracy": t[a + "_hit"].mean(),
                    "base_accuracy": t[b + "_hit"].mean(),
                    "omit_min": omit.min(),
                    "omit_max": omit.max(),
                }
            )
    return rows, ct


def main():
    for key in ("inputs", "plan"):
        for l in (OUT / (key + ".sha256")).read_text().splitlines():
            sha, path = l.split(maxsplit=1)
            assert hashlib.sha256((P.ROOT / path).read_bytes()).hexdigest() == sha
    profiles = []
    for name in F.READINGS:
        trace = json.loads((OUT / f"trace_{name}.json").read_text())
        assert len(trace) == 6 and all(
            np.diff(v).min() > -1.0e-6 for v in trace.values()
        )
        for f in range(3):
            values = pd.read_csv(OUT / f"profile_{name}_{f}.csv")
            assert np.allclose(values.sum(axis=1), 1)
            for i, r in values.iterrows():
                p = 1 - r["skip"]
                top = r.drop("skip").nlargest(3) / p
                profiles.append(
                    dict(
                        reading=name,
                        fold=f,
                        slot=i + 1,
                        fill=p,
                        **{"g" + str(k): top.index[k] for k in range(3)},
                        **{"p" + str(k): top.iloc[k] for k in range(3)},
                    )
                )
    pd.DataFrame(profiles).to_csv(OUT / "slots.csv", index=False)
    from concurrent.futures import ProcessPoolExecutor

    with ProcessPoolExecutor(max_workers=3) as pool:
        a, b = zip(*pool.map(inspect, F.READINGS))
    df = pd.DataFrame([r for part in a for r in part])
    df.to_csv(OUT / "scores.csv", index=False)
    pd.DataFrame([r for part in b for r in part]).to_csv(
        OUT / "coverage.csv", index=False
    )
    print(
        df[df.subset == "all"][
            [
                "reading",
                "contrast",
                "n",
                "gain",
                "lo",
                "hi",
                "accuracy",
                "base_accuracy",
                "omit_min",
                "omit_max",
            ]
        ]
        .round(5)
        .to_string(index=False)
    )


if __name__ == "__main__":
    main()

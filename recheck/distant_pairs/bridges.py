"""Exploratory transfer across the intervening glyph, plus exact matches."""

import functools
import operator
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pairs
from common import KEY, OUT, A, F, P, fit, save_weights, words
from effects import estimates

TAGS = ["all", "same", "other", "scaled"]
NAMES = P.SIMPLE + [side + "_" + t for side in ["L", "R"] for t in TAGS]
MODELS = {"base": P.SIMPLE, **{t: P.SIMPLE + ["L_" + t, "R_" + t] for t in TAGS}}
COMPARE = {t + "_gain": (t, "base") for t in TAGS}
COMPARE.update(
    {
        "other_all": ("other", "all"),
        "other_scaled": ("other", "scaled"),
        "other_same": ("other", "same"),
    }
)


class Bridge(pairs.Tables):
    def width(self, d):
        return len(NAMES)

    def lookup(self, w, j, g, d):
        counts, kept = super().lookup(w, j, g, d)
        v = list(counts[: len(P.SIMPLE)])
        for offset in [len(P.SIMPLE), len(P.SIMPLE) + 3]:
            all_, same = counts[offset : offset + 2]
            other = all_ - same
            assert np.all(other >= 0)
            scale = other.sum() / max(1, all_.sum())
            v.extend([all_, same, other, all_ * scale])
        return np.array(v), kept


def check_direct(tables, w, j, g):
    counts, _ = tables.lookup(w, j, g, 2)
    for sign, offset in [(-1, len(P.SIMPLE)), (1, len(P.SIMPLE) + 4)]:
        other = np.zeros(A.G)
        if 2 <= j + 2 * sign < len(w) - 2:
            for (v, _), num in tables.counts.items():
                if v[:2] == w[:2] or v[-2:] == w[-2:]:
                    continue
                for i in range(1, len(v) - 1):
                    if (
                        0 <= i + 2 * sign < len(v)
                        and v[i + 2 * sign] == w[j + 2 * sign]
                        and v[i + sign] != w[j + sign]
                    ):
                        other[A.INDEX[v[i]]] += num
        assert np.array_equal(other, counts[offset + 2])


def match(tables, info):
    idx = defaultdict(list)
    for w, g in tables.counts:
        if 7 <= len(w) <= 10:
            for j in range(2, len(w) - 2):
                idx[g, len(w), j, w[j - 1], w[j + 1]].append(w)
    rows = []
    for r in info.to_dict("records"):
        w = F.gl(r["word"])
        j = r["index"] - 1
        g = r["group"]
        pool = [
            v
            for v in idx[g, len(w), j, w[j - 1], w[j + 1]]
            if v[:2] != w[:2] and v[-2:] != w[-2:]
        ]
        for x in (j - 2, j + 2):
            if 2 <= x < len(w) - 2:
                same = [int(v[j] == w[j]) for v in pool if v[x] == w[x]]
                diff = [int(v[j] == w[j]) for v in pool if v[x] != w[x]]
                rows.append(
                    {
                        **{
                            k: r[k]
                            for k in KEY
                            + ["index", "word", "fold", "group", "sheet", "length"]
                        },
                        "side": "L" if x < j else "R",
                        "agree": len(same),
                        "differ": len(diff),
                        "ok_agree": sum(same),
                        "ok_differ": sum(diff),
                    }
                )
    return pd.DataFrame(rows)


def run(name):
    parts = F.split(name)
    inner = {}
    for i, group in parts.items():
        tables = Bridge(group, 2)
        for j in parts:
            if i != j:
                inner[i, j] = tables.samples(parts[j], 2)[0]
        del tables
    rows = []
    exact = []
    for f, test in parts.items():
        i, j = [q for q in parts if q != f]
        coef = fit(NAMES, MODELS, inner.pop((i, j)), inner.pop((j, i)))
        # Different matrix widths introduce tiny optimizer differences. Verify
        # the refit, then reuse the original common columns for exact pairing.
        old = pd.read_csv(OUT / f"weights_{name}_2_2_{f}.csv", index_col=0)
        ref = np.zeros_like(coef[:, :2])
        ref[: len(P.SIMPLE)] = old[["base", "pair"]].values[: len(P.SIMPLE)]
        for side in "LR":
            ref[NAMES.index(side + "_all"), 1] = old.loc[side + "2_skip", "pair"]
        delta = np.max(np.abs(coef[:, :2] - ref))
        print(name, f, "max coefficient deviation", delta, flush=True)
        assert delta < 2e-5
        coef[:, :2] = ref
        save_weights(f"bridge_{name}", f, coef, NAMES, MODELS)
        tables = Bridge(F.training(parts, f), 2)
        (x, ok, y, _), info = tables.samples(test, 2)
        exact.append(match(tables, info))
        for r in info.iloc[:6].to_dict("records"):
            check_direct(tables, F.gl(r["word"]), r["index"] - 1, r["group"])
        logits = x @ coef
        logits[~ok] = -np.inf
        logs = (logits - P.logsumexp(logits, axis=1, keepdims=True)) / np.log(2)
        assert np.allclose(np.exp2(logs).sum(1), 1)
        u = info.pop("u").values
        for c, model in enumerate(MODELS):
            info[model] = logs[u, y[u], c]
            info[model + "_hit"] = (logits[:, :, c].argmax(1)[u] == y[u]).astype(int)
        for tag, (a, b) in COMPARE.items():
            info[tag] = info[a] - info[b]
        info["support"] = [
            sum(
                tables.lookup(F.gl(w), j - 1, g, 2)[0][
                    [len(P.SIMPLE) + 2, len(P.SIMPLE) + 6]
                ].sum(axis=1)
            )
            for w, j, g in zip(info.word, info["index"], info.group, strict=True)
        ]
        rows.append(info)
        del tables
    df = pd.concat(rows, ignore_index=True)
    old = pd.read_csv(OUT / f"test_{name}_2_2.csv.gz", keep_default_na=False)
    assert df[KEY + ["index", "word"]].equals(old[KEY + ["index", "word"]])
    for a, b in [("base", "base"), ("all", "pair")]:
        assert np.allclose(df[a], old[b], atol=1e-10, rtol=0)
    df.to_csv(OUT / f"bridge_{name}.csv.gz", compression=P.ZIP, index=False)
    comp = estimates(
        df, COMPARE, {"reading": name, "with_other": int((df.support > 0).sum())}
    )
    pairs_df = pd.concat(exact, ignore_index=True)
    pairs_df.to_csv(OUT / f"matched_{name}.csv.gz", compression=P.ZIP, index=False)
    selected = pairs_df[(pairs_df.agree > 0) & (pairs_df.differ > 0)].copy()
    selected["hit_agree"] = selected.ok_agree / selected.agree
    selected["hit_differ"] = selected.ok_differ / selected.differ
    hits = ["hit_agree", "hit_differ"]
    masks = selected.groupby(
        KEY + ["index", "word", "length", "group", "sheet", "fold"], as_index=False
    )[hits].mean()
    agg = words(masks, hits)
    result = dict(
        reading=name,
        possible=len(pairs_df),
        sides=len(selected),
        positions=len(masks),
        n=len(agg),
        types=agg.word.nunique(),
        **agg[hits].mean().to_dict(),
    )
    return comp, result


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(run, F.READINGS))
    t = pd.DataFrame(functools.reduce(operator.iadd, [x[0] for x in results], []))
    t.to_csv(OUT / "bridges.csv", index=False)
    print(
        t[
            [
                "reading",
                "with_other",
                "metric",
                "gain",
                "lo95",
                "hi95",
                "before",
                "after",
            ]
        ]
        .round(5)
        .to_string(index=False)
    )
    m = pd.DataFrame([x[1] for x in results])
    m.to_csv(OUT / "matched.csv", index=False)
    print(m.to_string(index=False))

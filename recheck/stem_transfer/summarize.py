"""Resample sheets and recurring stems jointly; report cross-validated outcomes."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model as M
from model import OUT


def interval(df, reps):
    sheet = pd.factorize(df.group + "_" + df.sheet, sort=True)[0]
    stem = pd.factorize(df.stem, sort=True)[0]
    groups = df.groupby("sheet").group.nunique()
    assert groups.max() == 1
    n = df[df.group == "A"].sheet.nunique()
    m = len(groups) - n
    k = stem.max() + 1
    rng = np.random.default_rng(20261214)
    draws = []
    for r in range(0, reps, 250):
        size = min(250, reps - r)
        a = np.concatenate(
            [rng.multinomial(t, [1 / t] * t, size) for t in (n, m) if t], axis=1
        )
        b = rng.multinomial(k, [1 / k] * k, size)
        weights = (a[:, sheet] * b[:, stem]).astype(float)
        den = weights.sum(axis=1)
        draws.extend(((weights @ df.gain.values)[den > 0] / den[den > 0]).tolist())
    return np.quantile(draws, [0.00625, 0.99375, 0.025, 0.975])


def summarize():
    rows = []
    rules = []
    for path in sorted(OUT.glob("choices_*.csv.gz")):
        name, unit, task = path.name[8:-7].split("_")
        t = pd.read_csv(path, keep_default_na=False)
        assert np.allclose(t.analog - t.base, t.gain)
        assert t.base.max() <= 0 and t.analog.max() <= 0
        assert t.analog_guess.eq(t.word).eq(t.analog_hit).all()
        assert t.base_guess.eq(t.word).eq(t.base_hit).all()
        assert (t.exemplars >= 0).all()
        tags = {"reading": name, "unit": unit, "task": task}
        if name in M.F.READINGS and unit == "glyph":
            for (a, e), part in t.groupby(["from_edge", "edge"]):
                rules.append(
                    {
                        **tags,
                        "source": a,
                        "target": e,
                        "n": len(part),
                        "stems": part.stem.nunique(),
                        "sheets": part.sheet.nunique(),
                        "support5": (part.exemplars >= 5).sum(),
                        "mean_gain": part.gain.mean(),
                        "total": part.gain.sum(),
                    }
                )
        samples = {"all": t}
        if name in M.F.READINGS and unit == "glyph":
            samples.update(
                {
                    "types": t.drop_duplicates(["fold", "word"]),
                    "one": t[t.forms == 1],
                    "several": t[t.forms >= 2],
                    "frequent": t[t.frequency >= 10],
                    "support5": t[t.exemplars >= 5],
                    "A": t[t.group == "A"],
                    "B": t[t.group == "B"],
                }
            )
            for f in range(3):
                samples["fold" + str(f)] = t[t.fold == f]
        for sample, sub in samples.items():
            if len(sub) < 5:
                continue
            primary = sample == "all" and unit == "glyph"
            lo, hi, l95, h95 = interval(sub, 20000 if primary else 3000)
            rows.append(
                {
                    **tags,
                    "subset": sample,
                    "n": len(sub),
                    "stems": sub.stem.nunique(),
                    "words": sub.word.nunique(),
                    "sheets": sub.sheet.nunique(),
                    "support5": int((sub.exemplars >= 5).sum()),
                    "base_loss": -sub.base.mean(),
                    "analog_loss": -sub.analog.mean(),
                    "gain": sub.gain.mean(),
                    "lo": lo,
                    "hi": hi,
                    "lo95": l95,
                    "hi95": h95,
                    "base_accuracy": sub.base_hit.mean(),
                    "accuracy": sub.analog_hit.mean(),
                    "wins": int(((sub.base_hit == 0) & (sub.analog_hit == 1)).sum()),
                    "losses": int(((sub.base_hit == 1) & (sub.analog_hit == 0)).sum()),
                }
            )
    tab = pd.DataFrame(rows)
    tab.to_csv(OUT / "scores.csv", index=False)
    pd.DataFrame(rules).to_csv(OUT / "rules.csv", index=False)
    core = tab[(tab.subset == "all") & (tab.unit == "glyph")]
    controls = []
    for task in M.TASKS:
        t = core[core.task == task].set_index("reading")
        s = pd.read_csv(OUT / f"generator_{task}.csv")
        assert len(s) == 300 and s.groupby("rep").fold.nunique().eq(3).all()
        a = s.groupby("rep")[["n", "total"]].sum()
        v = a.total / a.n
        r = t.loc["ZL"]
        controls.append(
            {
                "task": task,
                "gain": r.gain,
                "lo": r.lo,
                "hi": r.hi,
                "passes": r.lo > 0 and (t.gain > 0).all(),
                "gen_n": a.n.mean(),
                "gen_gain": v.mean(),
                "gen_lo": v.quantile(0.025),
                "gen_hi": v.quantile(0.975),
                "ge_obs": (v >= r.gain).sum(),
                "random_in_range": v.quantile(0.025) <= r.gain <= v.quantile(0.975),
            }
        )
    cd = pd.DataFrame(controls)
    cd.to_csv(OUT / "comparison.csv", index=False)
    print(
        core[
            [
                "reading",
                "task",
                "n",
                "words",
                "stems",
                "support5",
                "gain",
                "lo",
                "hi",
                "base_accuracy",
                "accuracy",
                "wins",
                "losses",
            ]
        ]
        .round(5)
        .to_string(index=False)
    )
    print(cd.round(5).to_string(index=False))
    print(
        tab[(tab.unit == "char") & (tab.subset == "all")][
            ["reading", "task", "n", "gain", "lo95", "hi95"]
        ]
        .round(4)
        .to_string(index=False)
    )


if __name__ == "__main__":
    summarize()

"""Use the same segmentation, splits and inner-fold conditional logit as word_slots."""

import sys
from pathlib import Path
from unittest.mock import patch

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "data/distant-pairs-2026-12-14"
OUT.mkdir(exist_ok=True, parents=True)
sys.path.insert(0, str(ROOT / "recheck/word_slots"))
import predict as P

F, A = P.F, P.A
KEY = ["pid", "line", "position"]
ID = KEY + ["index"]
R2 = ["left2", "right2", "two_two", "one_two", "two_one"]
R3 = ["left3", "right3", "three_three"]
EDGE = [x for x in P.WIDE if x not in R2 + R3]


def fit(names, models, a, b):
    # This adapter only changes the feature lists during the call, never the source.
    with patch.multiple(P, NAMES=names, MODELS=models):
        return P.fit(a, b)


def save_weights(tag, f, coef, names, models):
    pd.DataFrame(coef, index=names, columns=list(models)).to_csv(
        OUT / f"weights_{tag}_{f}.csv"
    )


def words(df, fields):
    return df.groupby(
        KEY + ["word", "length", "group", "sheet", "fold"], as_index=False
    )[fields].mean()

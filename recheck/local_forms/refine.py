"""Descriptive calibration at an S-matched injection rate in a fresh run."""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calibration as C
import frames as F

if __name__ == "__main__":
    real = pd.read_csv(F.OUT / "direction.csv")
    primary = real[
        (real.reading == "ZL")
        & (real["mode"] == "main")
        & (real.band == "1-8")
        & (real.group == "AB")
    ].iloc[0]
    seed = "20261214-v2-"
    reps = 1000
    df = C.simulate((0, 0.01, 0.017, 0.025), reps, seed)
    table, checks = C.results(df, primary, reps, seed)
    null = df[(df.rate == 0) & (df.arm == "balanced")]
    checks["permutation_excess_upper"] = float(
        (1 + (null.excess >= primary.excess - 1e-10).sum()) / (1 + reps)
    )
    checks["permutation_direction_two_sided"] = float(
        (1 + (null.direction.abs() >= abs(primary.direction) - 1e-10).sum())
        / (1 + reps)
    )
    df.to_csv(
        F.OUT / "simulations_extra.csv.gz",
        index=False,
        compression={"method": "gzip", "mtime": 0},
    )
    table.to_csv(F.OUT / "calibration_extra.csv", index=False)
    F.save("refined_checks.json", checks)
    print(checks)
    print(table.round(4).to_string(index=False))

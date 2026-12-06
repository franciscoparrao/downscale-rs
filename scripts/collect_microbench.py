#!/usr/bin/env python3
"""Collect the criterion estimates of `cargo bench -p downscale-core` into
paper/results/microbench.csv (mean point estimate and its 95% interval, s).

Run after the benchmarks: `cargo bench -p downscale-core` then this script.
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
LABEL = {
    "eqm/fit": "EQM, calibrate",
    "eqm/apply": "EQM, apply",
    "qdm_apply": "QDM, apply",
    "parametric_gamma/fit": "Parametric QM (mixed gamma), calibrate",
    "parametric_gamma/apply": "Parametric QM (mixed gamma), apply",
    "analog_k10_predict": "Analogues, k = 10, predict (4 predictors)",
    "regression_fit": "Linear regression, calibrate",
}

rows = []
for key, label in LABEL.items():
    est = json.loads((ROOT / "target" / "criterion" / key / "new" / "estimates.json").read_text())
    m = est["mean"]
    rows.append((key, label, m["point_estimate"] * 1e-9, m["confidence_interval"]["lower_bound"] * 1e-9,
                 m["confidence_interval"]["upper_bound"] * 1e-9))
out = ROOT / "paper" / "results" / "microbench.csv"
pd.DataFrame(rows, columns=["bench", "operation", "mean_s", "ci_low_s", "ci_high_s"]).to_csv(
    out, index=False, float_format="%.6g")
print(pd.read_csv(out).to_string(index=False))

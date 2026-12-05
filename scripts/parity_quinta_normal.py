#!/usr/bin/env python3
"""Cross-check de paridad: downscale (Rust) vs xsdba vs cmethods.

EQM multiplicativo, 100 cuantiles, split temporal 70/30, sobre
Quinta Normal 330020 (CR2) vs ERA5 puntual (Open-Meteo).

Requisitos: .venv con xsdba, python-cmethods, pandas; datos según
data/README.md; binario `cargo build --release`.
Resultados de referencia: docs/parity.md.
"""

import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from era5_window import PERIOD_START

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
PARITY = DATA / "parity"
RESULTS = ROOT / "paper" / "results"
QUALITY, DIFFS, CMETHODS_BIN = [], [], []  # filas de paper/results/parity_quality.csv y parity_diffs.csv
N_QUANTILES = 100
CALIB_FRAC = 0.7


def build_split():
    PARITY.mkdir(parents=True, exist_ok=True)
    obs = pd.read_csv(DATA / "quinta_normal_330020_pr.csv", parse_dates=["date"])
    era = pd.read_csv(DATA / "stations" / "quinta_normal_era5.csv")
    era.columns = ["date", "pr_mm"]
    era["date"] = pd.to_datetime(era["date"])
    m = obs.merge(era, on="date", suffixes=("_obs", "_mod")).sort_values("date")
    m = m[m["date"] >= PERIOD_START]
    split = round(len(m) * CALIB_FRAC)  # mismo criterio que split_temporal (round)
    cal, val = m.iloc[:split], m.iloc[split:]
    for name, df, col in [
        ("obs_cal", cal, "pr_mm_obs"),
        ("model_cal", cal, "pr_mm_mod"),
        ("model_val", val, "pr_mm_mod"),
        ("obs_val", val, "pr_mm_obs"),
    ]:
        out = df[["date", col]].copy()
        out["date"] = out["date"].dt.strftime("%Y-%m-%d")
        out.columns = ["date", "value"]
        out.to_csv(PARITY / f"{name}.csv", index=False)
    print(f"split: {split} calibración / {len(val)} validación")


def run_rust():
    subprocess.run(
        [
            ROOT / "target/release/downscale", "correct",
            "--obs", PARITY / "obs_cal.csv",
            "--model", PARITY / "model_cal.csv",
            "--target", PARITY / "model_val.csv",
            "--kind", "mult",
            "--quantiles", str(N_QUANTILES),
            "-o", PARITY / "rust_corrected.csv",
        ],
        check=True,
    )


def load_da(name):
    df = pd.read_csv(PARITY / f"{name}.csv", parse_dates=["date"])
    da = xr.DataArray(
        df["value"].values, dims="time", coords={"time": df["date"].values}, name="pr"
    )
    da.attrs["units"] = "mm/d"
    return da


def run_references():
    import xsdba
    from cmethods import adjust

    ref, hist, sim = load_da("obs_cal"), load_da("model_cal"), load_da("model_val")

    eqm = xsdba.EmpiricalQuantileMapping.train(
        ref, hist, nquantiles=N_QUANTILES, kind="*", group="time"
    )
    out = eqm.adjust(sim, interp="linear", extrapolation="constant")
    save(sim, np.asarray(out), "xclim_corrected.csv")

    cm = adjust(
        method="quantile_mapping", obs=ref, simh=hist, simp=sim,
        n_quantiles=N_QUANTILES, kind="*",
    )
    vals = np.asarray(cm["pr"]) if hasattr(cm, "data_vars") else np.asarray(cm)
    save(sim, vals, "cmethods_corrected.csv")


def save(sim, values, name):
    pd.DataFrame({"date": sim.time.values, "value": values}).to_csv(
        PARITY / name, index=False
    )


def ks(a, b):
    av, bv = np.sort(a), np.sort(b)
    allv = np.concatenate([av, bv])
    fa = np.searchsorted(av, allv, side="right") / len(av)
    fb = np.searchsorted(bv, allv, side="right") / len(bv)
    return np.max(np.abs(fa - fb))


def compare():
    col = lambda n: pd.read_csv(PARITY / f"{n}.csv")["value"].values
    rust, xc, cm = col("rust_corrected"), col("xclim_corrected"), col("cmethods_corrected")
    obs, raw = col("obs_val"), col("model_val")

    print("\n== diferencias entre implementaciones ==")
    for name, a, b in [("rust-xsdba", rust, xc), ("rust-cmethods", rust, cm)]:
        record_diff(name, a, b)

    print("\n== calidad vs obs (holdout) ==")
    for name, a in [("raw", raw), ("rust", rust), ("xsdba", xc), ("cmethods", cm)]:
        print(f"{name:10s} KS={ks(a, obs):.4f} sesgo={np.mean(a) - np.mean(obs):+.4f}")
        QUALITY.append((name, ks(a, obs), np.mean(a) - np.mean(obs),
                        np.percentile(a, 95), a.sum(), np.mean(a >= 0.1) * 100))
    QUALITY.append(("obs", np.nan, np.nan, np.percentile(obs, 95), obs.sum(),
                    np.mean(obs >= 0.1) * 100))


def record_diff(name, a, b):
    d = np.abs(a - b)
    row = (name, np.median(d), np.percentile(d, 90), np.percentile(d, 99),
           np.sqrt(np.mean(d**2)), d.max())
    print(f"{name:22s} med={row[1]:.4f} P90={row[2]:.4f} P99={row[3]:.4f} "
          f"rmsd={row[4]:.4f} max={row[5]:.4f}")
    DIFFS.append(row)


def numpy_replica(obs_cal, mod_cal, x, n=N_QUANTILES):
    """Réplica NumPy del EQM multiplicativo del motor (nodos i/(n−1),
    cuantil tipo 7, composición de CDFs, extrapolación constante)."""
    probs = np.linspace(0.0, 1.0, n)
    oq, mq = np.quantile(obs_cal, probs), np.quantile(mod_cal, probs)
    y = np.interp(np.interp(x, mq, probs), probs, oq)
    top = x > mq[-1]
    y[top] = x[top] * (oq[-1] / mq[-1])
    return y


def extended():
    """Cifras adicionales de docs/parity.md: percentiles y totales, réplica
    NumPy, nodos midpoint y QDM contra xsdba."""
    import xsdba

    import downscale_rs as ds

    col = lambda n: pd.read_csv(PARITY / f"{n}.csv")["value"].values
    rust, xc, cm = col("rust_corrected"), col("xclim_corrected"), col("cmethods_corrected")
    obs, raw = col("obs_val"), col("model_val")
    obs_cal, mod_cal = col("obs_cal"), col("model_cal")

    diff = record_diff

    print("\n== P95 y total (holdout) ==")
    for name, a in [("raw", raw), ("rust", rust), ("xsdba", xc), ("cmethods", cm), ("obs", obs)]:
        print(f"{name:10s} P95={np.percentile(a, 95):.2f} total={a.sum():.0f}")

    print("\n== pares adicionales ==")
    diff("xsdba-cmethods", xc, cm)
    diff("rust-numpy", rust, numpy_replica(obs_cal, mod_cal, raw))
    # Lo mismo sin pasar por el CSV de 3 decimales: binding en memoria.
    mem = ds.QuantileMapping(obs_cal, mod_cal, n_quantiles=N_QUANTILES, kind="mult").apply(raw)
    diff("rust(memory)-numpy", mem, numpy_replica(obs_cal, mod_cal, raw))
    gmax = max(obs_cal.max(), mod_cal.max())
    print(f"\ncmethods: ancho de clase {gmax / N_QUANTILES:.3f} mm; días de calibración bajo "
          f"ese ancho: obs {np.mean(obs_cal < gmax / N_QUANTILES):.3f}, "
          f"modelo {np.mean(mod_cal < gmax / N_QUANTILES):.3f}")
    CMETHODS_BIN.extend([gmax / N_QUANTILES, np.mean(obs_cal < gmax / N_QUANTILES),
                         np.mean(mod_cal < gmax / N_QUANTILES)])

    mid = ds.QuantileMapping(obs_cal, mod_cal, n_quantiles=N_QUANTILES, kind="mult",
                             nodes="midpoint").apply(raw)
    diff("rust(midpoint)-xsdba", mid, xc)

    ref, hist, sim = load_da("obs_cal"), load_da("model_cal"), load_da("model_val")
    xq = np.asarray(
        xsdba.QuantileDeltaMapping.train(ref, hist, nquantiles=N_QUANTILES, kind="*",
                                         group="time")
        .adjust(sim, interp="linear", extrapolation="constant")
    )
    rq = ds.QuantileDeltaMapping(obs_cal, mod_cal, n_quantiles=N_QUANTILES, kind="mult",
                                 nodes="midpoint").apply(raw)
    print("\n== QDM multiplicativo, nodos midpoint ==")
    diff("rust QDM-xsdba QDM", rq, xq)
    print(f"KS vs obs: rust {ks(rq, obs):.4f}  xsdba {ks(xq, obs):.4f}")
    QUALITY.extend([("rust QDM", ks(rq, obs), np.mean(rq) - np.mean(obs),
                     np.percentile(rq, 95), rq.sum(), np.mean(rq >= 0.1) * 100),
                    ("xsdba QDM", ks(xq, obs), np.mean(xq) - np.mean(obs),
                     np.percentile(xq, 95), xq.sum(), np.mean(xq >= 0.1) * 100)])
    pd.DataFrame([CMETHODS_BIN], columns=["bin_width_mm", "obs_cal_frac_below",
                                          "model_cal_frac_below"]).to_csv(
        RESULTS / "parity_cmethods_bins.csv", index=False, float_format="%.5f")
    pd.DataFrame(QUALITY, columns=["series", "ks", "mean_bias", "p95", "total",
                                   "wet_pct"]).to_csv(
        RESULTS / "parity_quality.csv", index=False, float_format="%.5f")
    pd.DataFrame(DIFFS, columns=["pair", "median", "p90", "p99", "rmsd", "max"]).to_csv(
        RESULTS / "parity_diffs.csv", index=False, float_format="%.6g")


if __name__ == "__main__":
    build_split()
    run_rust()
    run_references()
    compare()
    extended()

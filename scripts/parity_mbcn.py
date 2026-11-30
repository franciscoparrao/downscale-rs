#!/usr/bin/env python3
"""Paridad estadística de MBCn: downscale-rs vs xsdba.MBCn.

MBCn usa rotaciones aleatorias, así que dos implementaciones no coinciden
valor a valor. Se comparan las propiedades que el método debe entregar,
sobre varias semillas: correlación entre variables, KS marginal y distancia
de energía respecto de la muestra objetivo.

Datos: precipitación + temperatura de Quinta Normal vs ERA5 (los de
`experiment_mbcn.py`), período de calibración del split 70/30. Las dos
implementaciones resuelven la misma tarea: corregir el modelo de ese
período hacia las observaciones del mismo período (en xsdba, `sim = hist`,
porque exige que `ref` y `hist` compartan el eje de tiempo).

Requiere `.venv` con xsdba y los bindings `downscale_rs`.
"""

import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

import downscale_rs as ds
from experiment_mbcn import CALIB_FRAC, load

warnings.filterwarnings("ignore")
N_ITER = 30
N_SEEDS = 10


def ks2(a, b):
    av, bv = np.sort(a), np.sort(b)
    allv = np.concatenate([av, bv])
    return np.max(np.abs(np.searchsorted(av, allv, "right") / len(av)
                         - np.searchsorted(bv, allv, "right") / len(bv)))


def spearman(m):
    r = np.argsort(np.argsort(m, axis=0), axis=0)
    return np.corrcoef(r[:, 0], r[:, 1])[0, 1]


def energy(x, y, rng, n=1500):
    """Distancia de energía entre dos muestras (submuestreo, estandarizada
    con la media y desviación de `y`)."""
    mu, sd = y.mean(0), y.std(0)
    x = (x[rng.choice(len(x), min(n, len(x)), replace=False)] - mu) / sd
    y = (y[rng.choice(len(y), min(n, len(y)), replace=False)] - mu) / sd
    d = lambda a, b: np.sqrt(((a[:, None, :] - b[None, :, :]) ** 2).sum(-1)).mean()
    return 2 * d(x, y) - d(x, x) - d(y, y)


def stacked(values, dates):
    import xsdba
    dsx = xr.Dataset({
        "pr": ("time", values[:, 0], {"units": "mm/d"}),
        "tas": ("time", values[:, 1], {"units": "degC"}),
    }, coords={"time": dates})
    return xsdba.stack_variables(dsx)


def xsdba_mbcn(obs_cal, mod_cal, d_cal):
    import xsdba
    ref, hist = stacked(obs_cal, d_cal), stacked(mod_cal, d_cal)
    base = {"nquantiles": 100, "group": "time"}
    adj = {"interp": "linear", "extrapolation": "constant"}
    m = xsdba.MBCn.train(ref, hist, base_kws=base, adj_kws=adj, n_iter=N_ITER)
    out = m.adjust(sim=hist, ref=ref, hist=hist, base=xsdba.QuantileDeltaMapping,
                   base_kws_vars={"pr": {**base, "kind": "*"}, "tas": {**base, "kind": "+"}},
                   adj_kws=adj)
    return out.transpose("time", "multivar").values


def main():
    df = load()
    split = round(len(df) * CALIB_FRAC)
    cal = df.iloc[:split]
    obs_cal = cal[["pr_obs", "t_obs"]].to_numpy()
    mod_cal = cal[["pr_mod", "t_mod"]].to_numpy()
    d_cal = cal["date"].to_numpy()
    rng = np.random.default_rng(0)

    def stats(m):
        return (np.corrcoef(m[:, 0], m[:, 1])[0, 1], spearman(m),
                ks2(m[:, 0], obs_cal[:, 0]), ks2(m[:, 1], obs_cal[:, 1]),
                energy(m, obs_cal, rng))

    runs = {"downscale-rs": [], "xsdba": []}
    for seed in range(N_SEEDS):
        runs["downscale-rs"].append(stats(ds.mbcn(obs_cal, mod_cal, n_iterations=N_ITER, seed=seed)))
        np.random.seed(seed)
        runs["xsdba"].append(stats(xsdba_mbcn(obs_cal, mod_cal, d_cal)))

    cols = ["pearson", "spearman", "ks_pr", "ks_temp", "energy"]
    print(f"Objetivo (obs. de calibración): pearson {np.corrcoef(obs_cal.T)[0, 1]:+.3f}  "
          f"spearman {spearman(obs_cal):+.3f}")
    raw = stats(mod_cal)
    print("modelo crudo:     " + "  ".join(f"{c} {v:+.3f}" for c, v in zip(cols, raw)))
    rows = [("raw", "-", *raw)]
    for name, r in runs.items():
        a = np.array(r)
        print(f"{name:<13} media: " + "  ".join(f"{c} {v:+.3f}" for c, v in zip(cols, a.mean(0))))
        print(f"{'':<13} rango: " + "  ".join(f"{c} [{lo:+.3f}, {hi:+.3f}]"
                                              for c, lo, hi in zip(cols, a.min(0), a.max(0))))
        rows += [(name, "mean", *a.mean(0)), (name, "min", *a.min(0)), (name, "max", *a.max(0))]
    out = Path(__file__).resolve().parent.parent / "paper" / "results" / "parity_mbcn.csv"
    pd.DataFrame(rows, columns=["implementation", "stat", *cols]).to_csv(
        out, index=False, float_format="%.4f")
    print(f"\nescrito {out}  ({N_SEEDS} semillas, {N_ITER} iteraciones)")


if __name__ == "__main__":
    main()

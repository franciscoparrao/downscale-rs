#!/usr/bin/env python3
"""Impacto de la corrección de sesgo en el modelado hidrológico aguas abajo
— la cadena downscale-rs → rainflow sobre cuencas CAMELS-CL reales.

Pregunta: si en vez de la precipitación de referencia CR2MET (grillada,
regional, costosa) se fuerza un modelo lluvia-escorrentía con ERA5 cruda
(global, gratis, sesgada), ¿cuánto se degrada? ¿Y cuánto recupera
downscale-rs corrigiendo ERA5 contra CR2MET?

Para cada cuenca pluvial se arman tres forzantes —CR2MET (referencia), ERA5
cruda, ERA5 corregida (QM multiplicativo)— y se calibra GR4J con el
split-sample de Klemeš (rainflow), comparando el KGE de validación.

Requiere: wheel downscale_rs, binario rainflow, CAMELS-CL en rainflow,
acceso a Open-Meteo. ERA5 horario se cachea en data/stations/hourly/.
RAINFLOW_HOME indica la raíz del proyecto rainflow.
"""

import os
import re
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

import downscale_rs as ds
from era5_window import daily_window, fetch_hourly

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "basins"
# Raíz del proyecto rainflow (binario + CAMELS-CL); configurable con
# la variable de entorno RAINFLOW_HOME.
RAINFLOW_HOME = Path(os.environ.get("RAINFLOW_HOME", Path.home() / "proyectos/rainflow"))
CAMELS = RAINFLOW_HOME / "data/camels-cl"
RAINFLOW = RAINFLOW_HOME / "target/release/rainflow"

# cuencas near-natural; pluviales (GR4J) y nivales del Norte Chico (HBV +
# temperatura). gauge lat/lon aproximado.
BASINS = [
    ("8123001", "Río Itata en Cholguán", -37.15, -71.93, "gr4j"),
    ("7330001", "Río Perquilauquén en San Manuel", -36.37, -71.65, "gr4j"),
    ("4511002", "Río Grande en Las Ramadas", -30.75, -70.58, "hbv"),
    ("4703002", "Río Choapa en Cuncumén", -31.97, -70.55, "hbv"),
]


def fetch_era5(gid, lat, lon, variable, tag):
    """ERA5 diario en la cuenca desde el horario (cacheado), agregado en la
    ventana 12–12 UTC que usan las estaciones y CR2MET (`era5_window.py`):
    suma para la precipitación, media para la temperatura."""
    h = fetch_hourly(f"basin_{gid}", lat, lon, ["precipitation", "temperature_2m"],
                     start="1979-01-01", end="2017-01-02", chunk_years=20)
    how = "sum" if variable == "precipitation" else "mean"
    d = daily_window(h[variable], how)
    return pd.DataFrame({"date": d.index, tag: d.to_numpy()})


def write_forcing(path, df, pcol, tcol=None):
    cols, names = ["date", pcol, "pet"], ["date", "p", "pet"]
    if tcol:
        cols.append(tcol); names.append("tmean")
    cols.append("qobs"); names.append("qobs")
    out = df[cols].copy()
    out.columns = names
    out["date"] = out["date"].dt.strftime("%Y-%m-%d")
    out.to_csv(path, index=False)


def split_sample_kge(forcing, model):
    r = subprocess.run([str(RAINFLOW), "split-sample", "--forcing", str(forcing),
                        "--model", model, "--objective", "kge"],
                       capture_output=True, text=True, check=True)
    vals = [float(m) for m in re.findall(r"val [AB] .*?:\s*([0-9.]+)", r.stdout)]
    return np.mean(vals) if vals else float("nan")


def main():
    OUT.mkdir(parents=True, exist_ok=True)

    def ks(a, b):
        av, bv = np.sort(a), np.sort(b)
        allv = np.concatenate([av, bv])
        return np.max(np.abs(np.searchsorted(av, allv, "right") / len(av)
                             - np.searchsorted(bv, allv, "right") / len(bv)))

    print("Cadena downscale-rs → rainflow · cuencas CAMELS-CL (pluvial GR4J, nival HBV)\n")
    print("(A) Sesgo de la precipitación de cuenca vs CR2MET (KS):")
    print(f"    {'cuenca':<32}{'modelo':>7}{'ERA5 cru':>10}{'ERA5 cor':>10}")
    rows, table, sweep = [], [], []
    for gid, name, lat, lon, model in BASINS:
        cam = pd.read_csv(CAMELS / f"{gid}.csv", parse_dates=["date"])
        era = fetch_era5(gid, lat, lon, "precipitation", "era5")
        df = cam.merge(era, on="date")
        snow = model == "hbv"
        if snow:
            et = fetch_era5(gid, lat, lon, "temperature_2m", "et5")
            df = df.merge(et, on="date")
        df = df.sort_values("date").reset_index(drop=True)

        ref, wet = df["p"].to_numpy(), df["era5"].to_numpy()
        qm = ds.QuantileMapping(ref, wet, n_quantiles=100, kind="mult", nodes="midpoint")
        df["era5_corr"] = qm.apply(wet)
        if snow:  # corrige temperatura (aditivo) — clave para la rutina de nieve
            qt = ds.QuantileMapping(df["tmean"].to_numpy(), df["et5"].to_numpy(),
                                    n_quantiles=100, kind="add", nodes="midpoint")
            df["et5_corr"] = qt.apply(df["et5"].to_numpy())
        ks_raw, ks_cor = ks(wet, ref), ks(df["era5_corr"].to_numpy(), ref)
        print(f"    {name:<32}{model:>7}{ks_raw:>10.3f}{ks_cor:>10.3f}")

        kge = {}
        scenarios = [("cr2met", "p", "tmean"), ("era5", "era5", "et5"),
                     ("era5_corr", "era5_corr", "et5_corr")]
        for tag, pcol, tcol in scenarios:
            f = OUT / f"{gid}_{tag}.csv"
            write_forcing(f, df, pcol, tcol if snow else None)
            kge[tag] = split_sample_kge(f, model)
        rows.append((name, model, kge))
        table.append((gid, name, model, ks_raw, ks_cor, kge["cr2met"], kge["era5"],
                      kge["era5_corr"]))
        # Ventana diaria: correlación CR2MET–ERA5 según la hora de inicio.
        h = fetch_hourly(f"basin_{gid}", lat, lon, ["precipitation", "temperature_2m"],
                         start="1979-01-01", end="2017-01-02", chunk_years=20)
        ref_s = cam.set_index("date")  # CAMELS-CL ya es 1979–2016
        for var, col, how in [("precipitation", "p", "sum")] + (
                [("temperature_2m", "tmean", "mean")] if snow else []):
            for s in range(0, 25):
                j = pd.concat([ref_s[col], daily_window(h[var], how, s)], axis=1,
                              sort=True).dropna()
                sweep.append((gid, name, col, s, np.corrcoef(j.iloc[:, 0], j.iloc[:, 1])[0, 1]))

    print("\n(B) Impacto en el modelo (KGE de validación, split-sample de Klemeš):")
    print(f"    {'cuenca':<32}{'modelo':>7}{'CR2MET':>9}{'ERA5 cru':>10}{'ERA5 cor':>10}")
    for name, model, kge in rows:
        print(f"    {name:<32}{model:>7}{kge['cr2met']:>9.3f}"
              f"{kge['era5']:>10.3f}{kge['era5_corr']:>10.3f}")
    res = ROOT / "paper" / "results"
    pd.DataFrame(table, columns=["gauge", "name", "model", "ks_raw", "ks_cor", "kge_cr2met",
                                 "kge_era5_raw", "kge_era5_cor"]).to_csv(
        res / "basins.csv", index=False, float_format="%.4f")
    pd.DataFrame(sweep, columns=["gauge", "name", "variable", "start_hour_utc", "corr"]).to_csv(
        res / "basins_window_sweep.csv", index=False, float_format="%.4f")


if __name__ == "__main__":
    main()

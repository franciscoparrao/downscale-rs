#!/usr/bin/env python3
"""Descarga predictores sinópticos de superficie (ERA5 vía Open-Meteo) para
Quinta Normal y los agrega a media diaria en la ventana 12–12 UTC (día pluviométrico de la
estación, ver `era5_window.py`), alineados con la observación.

Predictores de gran escala (perfect-prognosis) que modulan la precipitación
en Santiago: presión a nivel del mar (circulación sinóptica), humedad y
punto de rocío, déficit de presión de vapor, nubosidad, viento (u, v) y
temperatura. El viento se descompone a componentes u/v ANTES de promediar
(la dirección es circular y no se puede promediar directamente).

Salida: data/predictors_quinta_normal.csv con columnas
    date, pmsl, rh, dewpoint, cloud, vpd, u, v, t2m
agregadas a media diaria, y data/stations/quinta_normal_era5_tmean.csv
(`date,tmean`) con la temperatura media de la misma ventana. La precipitación corregida y la observada se
toman de los CSV existentes en el ejemplo Rust.

Requisitos: pandas, numpy. Periodo 1950-2018 (mismo que el caso de paridad).
"""

from pathlib import Path

import numpy as np
import pandas as pd

from era5_window import STA, daily_window, fetch_hourly

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
LAT, LON = -33.45, -70.68  # mismo punto que la serie de precipitación

HOURLY_VARS = [
    "pressure_msl",
    "relative_humidity_2m",
    "dew_point_2m",
    "cloud_cover",
    "vapour_pressure_deficit",
    "wind_speed_10m",
    "wind_direction_10m",
    "temperature_2m",
]


def main():
    df = fetch_hourly("quinta_normal_synoptic", LAT, LON, HOURLY_VARS, chunk_years=5)

    # Descomponer viento a u/v (convención meteorológica: dir = de donde
    # viene). u: oeste->este positivo; v: sur->norte positivo.
    spd = df["wind_speed_10m"].to_numpy()
    rad = np.deg2rad(df["wind_direction_10m"].to_numpy())
    df["u"] = -spd * np.sin(rad)
    df["v"] = -spd * np.cos(rad)

    # Media de cada predictor en la ventana 12–12 UTC.
    cols = {
        "pmsl": "pressure_msl", "rh": "relative_humidity_2m",
        "dewpoint": "dew_point_2m", "cloud": "cloud_cover",
        "vpd": "vapour_pressure_deficit", "u": "u", "v": "v",
        "t2m": "temperature_2m",
    }
    daily = pd.DataFrame({k: daily_window(df[v], "mean") for k, v in cols.items()}).dropna()
    out = daily.reset_index(names="date")
    out["date"] = out["date"].dt.strftime("%Y-%m-%d")
    dest = DATA / "predictors_quinta_normal.csv"
    out.to_csv(dest, index=False, float_format="%.4f")
    print(f"escrito {dest} ({len(out)} días, {out.shape[1] - 1} predictores)")

    tmean = out[["date", "t2m"]].rename(columns={"t2m": "tmean"})
    tmean.to_csv(STA / "quinta_normal_era5_tmean.csv", index=False, float_format="%.3f")
    print(f"escrito {STA / 'quinta_normal_era5_tmean.csv'}")


if __name__ == "__main__":
    main()

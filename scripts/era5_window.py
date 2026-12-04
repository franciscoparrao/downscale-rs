#!/usr/bin/env python3
"""ERA5 diario alineado con el día de observación de las estaciones chilenas.

Las estaciones de CR2 (DMC/DGA) reportan la precipitación del día
pluviométrico, de 12 UTC a 12 UTC (08:00 hora local). Los agregados diarios
de Open-Meteo cortan el día a las 00 UTC (o a medianoche local), lo que
desalinea el pareo día a día con la observación. Este módulo descarga ERA5
**horario** (cacheado) y lo agrega en ventanas de 24 h que empiezan a las
`START_HOUR` UTC, etiquetadas con la fecha de inicio.

La descarga fija `models=era5`: por defecto la API de archivo mezcla
modelos y desde 2017 entrega ECMWF IFS (total 2017 en Quinta Normal: 438 mm
con IFS contra 558 mm con ERA5).

Convención de la hora. La API etiqueta la precipitación horaria con el fin
de la hora acumulada ("preceding hour sum"): el valor de las 13:00 es la
lluvia de 12:00 a 13:00. Para sumas, la ventana que empieza a las 12:00 UTC
usa entonces las etiquetas 13:00 a 12:00 del día siguiente. Las variables
instantáneas (temperatura y predictores sinópticos) usan las etiquetas
12:00 a 11:00. (Hasta el 2026-12-04 las sumas usaban las etiquetas 12:00 a
11:00, es decir, acumulaban de 11:00 a 11:00 UTC; el efecto era menor:
correlación diaria en Quinta Normal 0.8445 contra 0.8454.)

Barrido de ventanas en Quinta Normal (correlación diaria obs–ERA5):
12–12 UTC 0.689 · día de Santiago 0.605 · día GMT 0.526.

Uso como script (regenera las series de `data/stations/`):

    python scripts/era5_window.py            # precipitación, 9 estaciones
    python scripts/era5_window.py --sweep    # barrido de ventanas por estación
"""

import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
STA = ROOT / "data" / "stations"
HOURLY = STA / "hourly"
START_HOUR = 12  # UTC; inicio del día pluviométrico (08:00 hora local)
# Inicio del período de análisis. ERA5 tiene un quiebre en 1979 (extensión
# 1950–1978 frente a la era satelital): la razón obs/ERA5 cambia de nivel en
# varias estaciones, y eso se confunde con sesgo no estacionario. Los
# experimentos pareados con estaciones usan solo 1979 en adelante.
PERIOD_START = "1979-01-01"
CHUNK_YEARS = 23
PAUSE_S = 20  # cortesía con la API entre descargas

# slug, nombre, régimen, latitud, longitud — ordenadas norte → sur.
STATIONS = [
    ("arica", "Arica", "desierto extremo", -18.35, -70.34),
    ("antofagasta", "Antofagasta", "desierto costero", -23.45, -70.44),
    ("la_serena", "La Serena", "semiárido", -29.92, -71.20),
    ("quinta_normal", "Santiago", "mediterráneo", -33.45, -70.68),
    ("concepcion", "Concepción", "medit. húmedo", -36.78, -73.06),
    ("valdivia", "Valdivia", "templado lluvioso", -39.65, -73.08),
    ("puerto_montt", "Puerto Montt", "oceánico lluvioso", -41.44, -73.10),
    ("coyhaique", "Coyhaique", "patagónico", -45.59, -72.11),
    ("punta_arenas", "Punta Arenas", "subpolar estepario", -53.00, -70.84),
]


def _get(url):
    for attempt in range(6):
        try:
            with urllib.request.urlopen(url, timeout=300) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 5:
                wait = 60 * (attempt + 1)
                print(f"    rate limit; espera {wait}s ...", flush=True)
                time.sleep(wait)
            else:
                raise
        except (urllib.error.URLError, TimeoutError) as e:
            if attempt == 5:
                raise
            print(f"    error de red ({e}); reintento en 30s ...", flush=True)
            time.sleep(30)
    raise RuntimeError("sin respuesta de la API")


def fetch_hourly(key, lat, lon, variables, start="1950-01-01", end="2018-03-10",
                 chunk_years=CHUNK_YEARS):
    """ERA5 horario (UTC) en un punto → DataFrame indexado por hora.

    `key` nombra el caché `data/stations/hourly/<key>.csv`.
    """
    dest = HOURLY / f"{key}.csv"
    if dest.exists():
        return pd.read_csv(dest, parse_dates=["time"], index_col="time")
    HOURLY.mkdir(parents=True, exist_ok=True)
    y0, y_end = int(start[:4]), int(end[:4])
    parts = []
    while y0 <= y_end:
        y1 = min(y0 + chunk_years - 1, y_end)
        s = start if y0 == int(start[:4]) else f"{y0}-01-01"
        e = end if y1 == y_end else f"{y1}-12-31"
        params = urllib.parse.urlencode({
            "latitude": lat, "longitude": lon, "start_date": s, "end_date": e,
            "hourly": ",".join(variables), "timezone": "GMT",
            # Sin `models`, la API entrega ECMWF IFS desde 2017 en vez de ERA5.
            "models": "era5",
        })
        part = HOURLY / f"{key}.{y0}-{y1}.part.csv"  # caché por tramo
        if not part.exists():
            print(f"  descargando {key} {s}..{e} ...", flush=True)
            d = _get(f"https://archive-api.open-meteo.com/v1/archive?{params}")
            if "hourly" not in d:
                raise RuntimeError(d.get("reason", "API error"))
            pd.DataFrame(d["hourly"]).to_csv(part, index=False)
            time.sleep(PAUSE_S)
        parts.append(pd.read_csv(part, parse_dates=["time"], index_col="time"))
        y0 = y1 + 1
    out = pd.concat(parts).sort_index()
    out.to_csv(dest)
    for f in HOURLY.glob(f"{key}.*.part.csv"):
        f.unlink()
    return out


def daily_window(hourly, how, start_hour=START_HOUR):
    """Agrega una serie horaria (UTC) en ventanas de 24 h que empiezan a
    `start_hour` UTC, etiquetadas con la fecha de inicio. Solo devuelve
    ventanas completas (24 valores).

    `how="sum"` trata los valores como acumulados de la hora anterior a su
    etiqueta (convención de la API para la precipitación) y usa las
    etiquetas `start_hour + 1` a `start_hour + 24`. `how="mean"` trata los
    valores como instantáneos y usa las etiquetas `start_hour` a
    `start_hour + 23`."""
    x = hourly.copy()
    shift = start_hour + (1 if how == "sum" else 0)
    x.index = x.index - pd.Timedelta(hours=shift)
    g = x.resample("1D")
    out = g.sum() if how == "sum" else g.mean()
    return out[g.count() == 24]


def station_pr(slug, lat, lon):
    """Precipitación diaria ERA5 (ventana 12–12 UTC) de una estación;
    escribe `data/stations/<slug>_era5.csv` (`date,pr`)."""
    h = fetch_hourly(f"{slug}_pr", lat, lon, ["precipitation"])
    d = daily_window(h["precipitation"], "sum")
    out = pd.DataFrame({"date": d.index.strftime("%Y-%m-%d"), "pr": d.round(3).to_numpy()})
    out.to_csv(STA / f"{slug}_era5.csv", index=False)
    return out


def sweep(slug, lat, lon, step=4):
    """Correlación diaria obs–ERA5 según la hora UTC de inicio de la ventana."""
    h = fetch_hourly(f"{slug}_pr", lat, lon, ["precipitation"])["precipitation"]
    obs = pd.read_csv(STA / f"{slug}_pr.csv", parse_dates=["date"]).set_index("date")["pr"]
    obs = obs[obs.index >= PERIOD_START]  # mismo período que los experimentos
    res = {}
    for s in range(0, 25, step):
        j = pd.concat([obs, daily_window(h, "sum", s)], axis=1, sort=True).dropna()
        res[s] = np.corrcoef(j.iloc[:, 0], j.iloc[:, 1])[0, 1]
    return res


def main():
    if "--sweep" in sys.argv:
        print(f"{'estación':<14}" + "".join(f"{s:>7}h" for s in range(0, 25, 4)))
        rows = []
        for slug, name, _, lat, lon in STATIONS:
            r = sweep(slug, lat, lon, step=1)
            print(f"{name:<14}" + "".join(f"{r[s]:>8.3f}" for s in range(0, 25, 4)))
            rows += [(name, lat, s, v) for s, v in r.items()]
        out = ROOT / "paper" / "results" / "window_sweep.csv"
        pd.DataFrame(rows, columns=["station", "lat", "start_hour_utc", "corr"]).to_csv(
            out, index=False, float_format="%.4f")
        return
    for slug, name, _, lat, lon in STATIONS:
        out = station_pr(slug, lat, lon)
        print(f"{name:<14} {len(out)} días → {slug}_era5.csv")


if __name__ == "__main__":
    main()

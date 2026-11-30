# Experimento: predictores sinópticos en downscaling por análogos/regresión

Fecha: 2026-06-13; cifras regeneradas el 2026-11-30 con ERA5 puro
(`models=era5`), agregado al día pluviométrico (12–12 UTC) tanto la
precipitación como los predictores, y período 1979–2018.
Reproducible con `scripts/fetch_synoptic_predictors.py`
(descarga) + `scripts/experiment_predictors.py` (vía bindings `downscale_rs`).

## Motivación

Con un solo predictor (la propia precipitación ERA5), los métodos de
downscaling por análogos y regresión no superan al quantile mapping
(ver `docs/parity.md` y el ejemplo `quinta_normal_downscaling`). La
pregunta del experimento: ¿el panorama cambia con predictores **sinópticos
de gran escala** (perfect-prognosis), que es el escenario para el que esos
métodos fueron diseñados?

## Diseño

- **Predictando**: precipitación diaria observada, estación DMC Quinta
  Normal 330020. **Modelo**: ERA5 puntual (Open-Meteo horario, sumado de
  12 a 12 UTC; ver `scripts/era5_window.py`). 14 313 días
  pareados 1979–2018, split temporal 70/30 (10 019 / 4 294).
- **Predictores sinópticos** (media de la misma ventana 12–12 UTC, ERA5): presión a nivel del mar,
  humedad relativa 2 m, punto de rocío, nubosidad, déficit de presión de
  vapor, viento (u, v) y temperatura 2 m, más armónicos del día del año.
  El viento se descompone a componentes u/v antes de promediar.
- **Conjuntos**: `pr` (solo precipitación), `pr+season`, `synoptic`
  (estado atmosférico SIN precipitación), `all` (synoptic + pr).

## Resultados (período de validación, vs observado)

| método | predictores | RMSE (mm) | KS | sesgo (mm) |
|---|---|---|---|---|
| raw ERA5 | — | 2.680 | 0.1472 | +0.592 |
| **EQM** | pr | 1.952 | 0.0091 | +0.042 |
| QDM | pr | 1.982 | 0.0233 | +0.092 |
| análogos k=10 | pr | 2.300 | 0.1248 | +0.022 |
| análogos k=10 | synoptic | 2.864 | 0.2236 | −0.069 |
| análogos k=10 | all | 1.944 | 0.1996 | −0.022 |
| análogos k=1 | pr | 3.378 | 0.0079 | +0.042 |
| análogos k=1 | synoptic | 3.672 | 0.0058 | −0.029 |
| **análogos k=1** | **all** | 2.570 | **0.0040** | +0.018 |
| regresión | pr | 1.967 | 0.1192 | +0.153 |
| regresión | synoptic | 3.180 | 0.4469 | +0.496 |
| regresión | all | **1.941** | 0.3512 | +0.171 |

(R² de calibración de la regresión: pr 0.71, synoptic 0.27, all 0.72.)

## Hallazgos

1. **Tres métodos empatan en error puntual.** El EQM (1.952), la regresión
   con todos los predictores (1.941) y los análogos k=10 con todos los
   predictores (1.944) quedan dentro de 0.011 mm de RMSE: diferencias
   menores que cualquier incertidumbre razonable. Los tres bajan el RMSE
   del reanálisis crudo en ~27 %.

2. **Solo el EQM logra a la vez error puntual bajo y buena distribución.**
   A igual RMSE, el KS es 0.009 para el EQM, 0.20 para los análogos k=10 y
   0.35 para la regresión, que promedian y por eso comprimen la varianza.

3. **Análogos k=1 da la mejor distribución** (KS 0.0040 con todos los
   predictores), porque remuestrea valores observados reales, a costa de
   mayor error día a día (RMSE 2.57).

4. **Los predictores sinópticos ayudan a los análogos.** Para k=10 el RMSE
   baja de 2.300 (`pr`) a 1.944 (`all`), −15 %; para k=1, de 3.378 a 2.570.
   El estado atmosférico solo (`synoptic`) no alcanza: la precipitación del
   reanálisis es el predictor más informativo.

5. **Los datos de entrada cambian la conclusión.** Con el agregado diario
   por defecto (corte a medianoche UTC) y el registro 1950–2018, este
   experimento daba a la regresión el mejor RMSE (3.03 contra 3.07 del EQM)
   y un R² de 0.30. Con el día alineado, ERA5 puro y 1979–2018, el R² sube
   a 0.71 y el RMSE del EQM baja a 1.95. Cuando el modelo y la observación
   no cubren las mismas 24 horas, o el reanálisis es peor, los métodos que
   suavizan hacia la media se ven favorecidos en RMSE.

## Lectura para el paper (EMS)

Con un reanálisis bien alineado, el mapeo de cuantiles es la opción que
equilibra error puntual y distribución con un solo predictor. La regresión
y los análogos promediados igualan su RMSE solo con predictores
adicionales y pierden la distribución; el remuestreo k=1 gana en
distribución y pierde en error puntual. Además deja una advertencia
metodológica general: antes de comparar métodos por error puntual hay que
verificar que el día del modelo y el de la observación coincidan.

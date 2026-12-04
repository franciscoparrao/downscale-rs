# Experimento: predictores sinópticos en downscaling por análogos/regresión

Fecha: 2026-06-13; cifras regeneradas el 2026-12-04 con ERA5 puro
(`models=era5`), agregado al día pluviométrico (12–12 UTC) tanto la
precipitación como los predictores, y período 1979–2018. La tabla se genera
desde `paper/results/predictors.csv` con `scripts/docs_tables.py`.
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

<!-- table:predictors -->
| método | predictores | RMSE (mm) | KS | sesgo (mm) |
|---|---|---|---|---|
| raw ERA5 | — | 2.694 | 0.1479 | +0.592 |
| EQM | pr | 1.957 | 0.0105 | +0.035 |
| QDM | pr | 1.987 | 0.0240 | +0.087 |
| análogos k=10 | pr | 2.180 | 0.0848 | +0.013 |
| análogos k=10 | pr+season | 2.009 | 0.2108 | +0.030 |
| análogos k=10 | synoptic | 2.864 | 0.2236 | −0.069 |
| análogos k=10 | all | 1.931 | 0.1993 | −0.016 |
| análogos k=1 | pr | 2.630 | 0.0242 | −0.057 |
| análogos k=1 | pr+season | 2.722 | 0.0095 | +0.029 |
| análogos k=1 | synoptic | 3.672 | 0.0058 | −0.029 |
| análogos k=1 | all | 2.744 | 0.0056 | +0.021 |
| regresión | pr | 1.965 | 0.1197 | +0.154 |
| regresión | pr+season | 1.958 | 0.3565 | +0.161 |
| regresión | synoptic | 3.180 | 0.4469 | +0.496 |
| regresión | all | 1.937 | 0.3484 | +0.180 |

(R² de calibración de la regresión: pr 0.71, pr+season 0.71, synoptic 0.27, all 0.72.)
<!-- /table -->

## Hallazgos

1. **Tres métodos empatan en error puntual.** Los análogos k=10 con todos
   los predictores (1.931), la regresión (1.937 a 1.965 según los
   predictores que incluyen la precipitación) y el EQM (1.957) quedan
   dentro de 0.035 mm de RMSE: diferencias menores que cualquier
   incertidumbre razonable. Todos bajan el RMSE del reanálisis crudo
   (2.694) en ~27 %.

2. **Solo el EQM logra a la vez error puntual bajo y buena distribución.**
   A igual RMSE, el KS es 0.011 para el EQM, 0.20 para los análogos k=10
   con todos los predictores y 0.12 a 0.36 para la regresión, que promedia
   y por eso comprime la varianza.

3. **Análogos k=1 da la mejor distribución** (KS 0.0056 con todos los
   predictores, 0.0058 con los sinópticos), porque remuestrea valores
   observados reales, a costa de mayor error día a día (RMSE 2.74 y 3.67).

4. **Los predictores sinópticos ayudan a los análogos promediados.** Para
   k=10 el RMSE baja de 2.180 (`pr`) a 1.931 (`all`), −11 %. Para k=1 no
   mejora (2.630 con `pr`, 2.744 con `all`): un solo análogo es ruidoso con
   cualquier conjunto de predictores. El estado atmosférico solo
   (`synoptic`) no alcanza: la precipitación del reanálisis es el predictor
   más informativo.

5. **Los datos de entrada cambian la conclusión.** Con el agregado diario
   por defecto (corte a medianoche UTC) y el registro 1950–2018, este
   experimento daba a la regresión el mejor RMSE (3.03 contra 3.07 del EQM)
   y un R² de 0.30. Con el día alineado, ERA5 puro y 1979–2018, el R² sube
   a 0.71 y el RMSE del EQM baja a 1.96. Cuando el modelo y la observación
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

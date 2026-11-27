# Experimento: predictores sinópticos en downscaling por análogos/regresión

Fecha: 2026-06-13; cifras regeneradas el 2026-11-27 con ERA5 agregado al
día pluviométrico (12–12 UTC), tanto la precipitación como los predictores.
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
  12 a 12 UTC; ver `scripts/era5_window.py`). 24 900 días
  pareados 1950–2018, split temporal 70/30 (17 430 / 7 470).
- **Predictores sinópticos** (media de la misma ventana 12–12 UTC, ERA5): presión a nivel del mar,
  humedad relativa 2 m, punto de rocío, nubosidad, déficit de presión de
  vapor, viento (u, v) y temperatura 2 m, más armónicos del día del año.
  El viento se descompone a componentes u/v antes de promediar.
- **Conjuntos**: `pr` (solo precipitación), `pr+season`, `synoptic`
  (estado atmosférico SIN precipitación), `all` (synoptic + pr).

## Resultados (período de validación, vs observado)

| método | predictores | RMSE (mm) | KS | sesgo (mm) |
|---|---|---|---|---|
| raw ERA5 | — | 2.698 | 0.1561 | +0.572 |
| **EQM** | pr | **2.096** | 0.0186 | +0.065 |
| QDM | pr | 2.096 | 0.0167 | +0.059 |
| análogos k=10 | pr | 3.174 | 0.0965 | −0.004 |
| análogos k=10 | synoptic | 3.506 | 0.2770 | −0.057 |
| análogos k=10 | all | 2.669 | 0.2632 | −0.009 |
| análogos k=1 | pr | 4.214 | 0.0256 | −0.049 |
| **análogos k=1** | **synoptic** | 4.307 | **0.0039** | −0.060 |
| análogos k=1 | all | 3.763 | 0.0063 | +0.037 |
| regresión | pr | 2.387 | 0.9083 | +0.094 |
| regresión | synoptic | 3.757 | 0.4941 | +0.240 |
| regresión | all | 2.444 | 0.5261 | +0.131 |

(R² de calibración de la regresión: pr 0.38, synoptic 0.19, all 0.39.)

## Hallazgos

1. **Los predictores sinópticos mejoran el RMSE de los análogos.** Para
   k=10, el RMSE baja de 3.174 (`pr`) a **2.669 (`all`)**, una reducción de
   ~16 %. El estado atmosférico solo (`synoptic`, 3.506) no alcanza: la
   precipitación del reanálisis sigue siendo el predictor más informativo.

2. **Análogos k=1 con predictores sinópticos da el mejor KS de toda la
   tabla** (0.0039), mejor que EQM/QDM (0.017–0.019). Al remuestrear
   valores observados reales seleccionados por análogos atmosféricos, la
   distribución corregida es casi indistinguible de la observada, a costa
   de mayor error día a día (RMSE 4.31, el ruido del remuestreo de un solo
   análogo).

3. **Con el día bien alineado, el EQM también gana en error puntual.** El
   EQM tiene el menor RMSE de la tabla (2.096), por debajo de la regresión
   (2.387–2.444) y de los análogos k=10 (2.669). La regresión colapsa la
   varianza (KS 0.53–0.91, regresión a la media) y los análogos k=1
   preservan la distribución sacrificando RMSE. El trade-off
   RMSE↔distribución existe entre análogos y regresión, pero ninguno de
   los dos supera al mapeo de cuantiles en error puntual.

4. **La alineación del día cambia la conclusión.** Con el agregado diario
   por defecto (corte a medianoche), la versión anterior de este
   experimento daba a la regresión el mejor RMSE (3.03 contra 3.07 del
   EQM). Era un efecto de la desalineación: cuando el modelo y la
   observación no cubren las mismas 24 horas, un método que suaviza hacia
   la media se ve favorecido en RMSE. Al sumar ERA5 de 12 a 12 UTC, el
   RMSE del EQM baja de 3.07 a 2.10 y la ventaja de la regresión
   desaparece.

## Lectura para el paper (EMS)

El experimento responde la objeción natural de un revisor a la tabla
univariada: con predictores apropiados, los análogos mejoran y el
remuestreo k=1 entrega la mejor fidelidad distribucional. El mapeo de
cuantiles sigue siendo la opción más robusta con un reanálisis, que ya
está sincronizado día a día con la observación. Además deja una
advertencia metodológica general: antes de comparar métodos por error
puntual hay que verificar que el día del modelo y el de la observación
coincidan.

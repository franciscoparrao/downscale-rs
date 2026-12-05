# Validación con GCMs reales (CMIP6)

Fecha: 2026-06-15; reescrito el 2026-12-05. Las tablas se generan desde
`paper/results/gcm_*.csv` con `scripts/docs_tables.py`. Período 1979–2018
(calibración 1979–1999, validación 2000–2018). Reproducible con
`scripts/fetch_gcm.py` y `scripts/fetch_gcm_raw.py` (descargas) y
`scripts/experiment_gcm.py` y `scripts/experiment_gcm_raw.py` (vía bindings
`downscale_rs`).

**Corrección del 2026-12-05.** La Climate API de Open-Meteo, por defecto,
reescala los modelos HighResMIP a 10 km y les aplica una corrección lineal
mensual hacia ERA5-Land ("statistical downscaling with ERA5-Land",
https://open-meteo.com/en/docs/climate-api). La descarga anterior no la
desactivaba, así que esos "modelos crudos" ya venían corregidos. Ahora
`fetch_gcm.py` pide `disable_bias_correction=true`; la descarga anterior quedó
en `data/gcm_quinta_normal_service_adjusted.csv`. El ajuste del servicio era
grande (MPI-ESM1-2-XR: 469 mm/año con ajuste, 1164 sin él, período
1979–2018) y escalaba los montos sin cambiar los días de lluvia cero, por lo
que el KS crudo no cambió. Se retira la afirmación de que el sesgo disminuye
con la resolución.

## Motivación

El propósito declarado del motor es corregir el sesgo de modelos climáticos
(GCM/RCM → escala local). Este experimento usa siete modelos CMIP6 sobre el
punto de Quinta Normal: cuatro de HighResMIP (MRI-AGCM3-2-S, EC-Earth3P-HR,
MPI-ESM1-2-XR, CMCC-CM2-VHR4; 20–51 km según el servicio) y tres de la
simulación histórica de CMIP6 (IPSL-CM6A-LR, MPI-ESM1-2-LR, CanESM5;
resolución nominal 250–500 km según los metadatos de cada archivo).

## Metodología distribucional (no día a día)

Un GCM **no asimila observaciones**: produce su propio clima, cuyas fechas no
corresponden a los días meteorológicos reales. Por eso las series **no se
parean en el tiempo** y el RMSE día a día no tiene sentido. La evaluación es
**distribucional**:

- Separación por **período** (calibración 1979–1999, validación 2000–2018;
  los modelos históricos de CMIP6 terminan en 2014).
- El quantile mapping se calibra comparando las *distribuciones* de cada
  período (no requiere pareo temporal).
- Métricas sobre la distribución corregida del período de validación: KS de
  dos muestras, sesgo medio, frecuencia de días húmedos (≥ 0.1 mm) y el
  cambio de la media entre calibración y validación.

Referencia observada (validación): 291 mm/año, días húmedos 10.1 %.

## Reanálisis y HighResMIP

<!-- table:gcm_highres -->
| Fuente | resolución | mm/año crudo | KS crudo | KS corr | sesgo crudo | sesgo corr | húmedos crudo | húmedos corr | cambio cal→val |
|---|---|---|---|---|---|---|---|---|---|
| ERA5 (reanálisis) | 0.25° | 508 | 0.147 | 0.020 | +0.594 | −0.022 | 24.8 % | 11.4 % | −10.4 % |
| MRI-AGCM3-2-S | 20 km | 921 | 0.126 | 0.016 | +1.726 | +0.122 | 22.7 % | 10.9 % | −1.2 % |
| EC-Earth3P-HR | 29 km | 481 | 0.121 | 0.011 | +0.521 | −0.016 | 22.2 % | 10.1 % | −13.0 % |
| MPI-ESM1-2-XR | 51 km | 1069 | 0.058 | 0.018 | +2.131 | −0.012 | 15.9 % | 11.3 % | −13.1 % |
| CMCC-CM2-VHR4 | 30 km | 491 | 0.098 | 0.009 | +0.548 | −0.007 | 19.9 % | 10.6 % | −13.2 % |
| observado | — | 291 | — | — | — | — | 10.1 % | — | −12.7 % |
<!-- /table -->

(QM multiplicativo, 100 cuantiles, nodos midpoint.)

## CMIP6 histórico (Pangeo)

Archivo público Pangeo CMIP6 (Google Cloud, zarr, sin autenticación),
precipitación diaria, experimento `historical`, miembro `r1i1p1f1`. La celda
que contiene Santiago promedia océano, valle central y cordillera.

<!-- table:gcm_raw -->
| Modelo | resolución nominal | mm/año | días húm. | KS crudo | KS corr | sesgo crudo | sesgo corr | cambio cal→val |
|---|---|---|---|---|---|---|---|---|
| IPSL-CM6A-LR | 250 km | 1055 | 68 % | 0.675 | 0.028 | +2.09 | +0.13 | −1.2 % |
| MPI-ESM1-2-LR | 250 km | 306 | 15 % | 0.146 | 0.017 | +0.04 | −0.05 | −15.4 % |
| CanESM5 | 500 km | 318 | 26 % | 0.595 | 0.018 | +0.07 | +0.02 | −8.5 % |
<!-- /table -->

## Hallazgos

1. **Los modelos crudos tienen sesgos grandes y de dos tipos.** En monto:
   MPI-ESM1-2-XR llueve 3.7 veces lo observado (1069 contra 291 mm/año),
   IPSL-CM6A-LR 3.6 veces y MRI-AGCM3-2-S 3.2 veces. En frecuencia: los ocho
   productos llueven más días que lo observado (15–68 % contra 10 %); IPSL
   llueve el 68 % de los días.

2. **El KS solo no mide el sesgo de monto.** En estas series de
   precipitación el KS lo domina la fracción de días secos. MPI-ESM1-2-XR
   tiene el KS crudo más bajo (0.058) y a la vez el mayor exceso de monto.
   Es la misma advertencia del caso hiperárido (`docs/multistation.md`):
   validar con el KS y además con el sesgo medio y la frecuencia de días
   húmedos.

3. **La corrección lleva a todos a la distribución observada.** KS de
   validación 0.009–0.028; días húmedos 10.1–11.8 %; sesgo medio dentro de
   ±0.05 mm/d salvo MRI-AGCM3-2-S (+0.122) e IPSL-CM6A-LR (+0.131).

4. **El signo del residuo sigue la diferencia entre el cambio del modelo y el
   observado.** La observación cae 12.7 % entre calibración y validación.
   MRI-AGCM3-2-S (−1.2 %) e IPSL-CM6A-LR (−1.2 %) casi no cambian y quedan
   con el mayor residuo positivo; EC-Earth3P-HR, MPI-ESM1-2-XR y
   CMCC-CM2-VHR4 (−13.0 a −13.2 %) cambian como la observación y quedan con
   residuo cercano a cero; MPI-ESM1-2-LR (−15.4 %) cae más y queda con
   residuo negativo (−0.050). El mapeo de cuantiles corrige la distribución
   del período de calibración y traslada al de validación el cambio propio
   del modelo.

5. **No hay un gradiente simple de resolución.** La versión anterior de este
   documento afirmaba que el sesgo disminuye con la resolución; se apoyaba en
   datos ya corregidos por el servicio y en el KS, que aquí no mide el monto.
   Con los datos crudos, el modelo de 250 km MPI-ESM1-2-LR acierta mejor el
   total (306 mm/año) que los de 20–51 km.

## Lectura para el paper (EMS)

(a) El motor se prueba con su caso de uso declarado, GCM y no solo
reanálisis; (b) la corrección de un GCM es distribucional, no día a día;
(c) el KS no basta para describir el sesgo de precipitación; y (d) quien use
un servicio de datos climáticos debe saber si este ya aplica su propia
corrección: aquí, la que se aplicaba por defecto ocultaba un sesgo de monto
de hasta 3.7 veces.

# Corrección multivariada: MBCn en datos reales

Fecha: 2026-06-16; cifras regeneradas el 2026-11-30 con ERA5 puro
(`models=era5`) agregado de 12 a 12 UTC (precipitación sumada y temperatura
promediada en la misma ventana) y período 1979–2018.
Reproducible con `scripts/experiment_mbcn.py` (vía
bindings `downscale_rs`). Datos: precipitación + temperatura media diaria de
la estación DMC Quinta Normal 330020 (CR2) vs ERA5 puntual, 14 281 días
pareados 1979–2018, split temporal 70/30.

## Qué demuestra

La corrección de sesgo univariada (quantile mapping por variable) corrige
las distribuciones marginales pero **no toca la estructura de dependencia
entre variables**. En clima mediterráneo la precipitación y la temperatura
correlacionan negativamente — los días lluviosos son más fríos — y un modelo
puede reproducir mal esa correlación. MBCn (Cannon 2018) corrige marginales
**y** dependencia.

ERA5 es reanálisis, sincronizado día a día con la realidad, así que la
correlación pr–temp día a día es significativa tanto en las observaciones
como en el modelo (a diferencia de un GCM, ver `docs/gcm-validation.md`).

## Resultados (período de validación)

Los métodos se calibran con observaciones y modelo del período de
calibración y corrigen el modelo del período de validación. "MBCn" es la
forma de tres muestras (`mbcn_projection`, precipitación multiplicativa y
temperatura aditiva); "MBCn de dos muestras" (`mbcn`) lleva el modelo de
validación directo a la distribución observada de calibración.

### Correlación pr–temp

| | corr(pr, temp) | dist. a obs |
|---|---|---|
| observado | −0.157 | — |
| ERA5 crudo | −0.236 | 0.079 |
| QM univariado | −0.185 | 0.028 |
| **MBCn** | **−0.175** | **0.018** |
| MBCn de dos muestras | −0.137 | 0.020 |

### KS marginal vs observado

| variable | crudo | QM univariado | MBCn | MBCn de dos muestras |
|---|---|---|---|---|
| pr | 0.147 | 0.009 | 0.024 | 0.024 |
| temp | 0.055 | 0.044 | 0.041 | 0.035 |

### Media en validación

| | pr (mm/d) | temp (°C) |
|---|---|---|
| observado | 0.655 | 14.93 |
| ERA5 crudo | 1.251 | 15.54 |
| QM univariado | 0.702 | 14.60 |
| **MBCn** | 0.755 | 14.59 |
| MBCn de dos muestras | 1.058 | 14.71 |

## Hallazgos

1. **MBCn acerca la correlación a la observada.** ERA5 sobreestima la
   anticorrelación pr–temp (−0.236 vs −0.157 observado). MBCn la lleva a
   −0.175 (a 0.018); el QM univariado queda en −0.185 (a 0.028). El QM por
   variable es una transformación monótona que altera algo la correlación
   de Pearson, pero no la dirige hacia las observaciones.

2. **Las marginales quedan bien en todos.** KS de precipitación 0.009 con
   QM univariado y 0.024 con MBCn; la precipitación es donde más mejora la
   corrección (KS crudo 0.147).

3. **La forma de tres muestras importa cuando el clima cambia.** En
   validación llueve menos que en calibración. MBCn de tres muestras
   conserva el cambio del modelo y deja la media de precipitación en
   0.755 mm/d (observado 0.655). La forma de dos muestras impone el clima
   de calibración y la deja en 1.058 mm/d, un 62 % sobre lo observado. Para
   corregir un período distinto del de calibración —una proyección— hay
   que usar la forma de tres muestras.

4. **La ventaja sobre el QM univariado es modesta en este caso.** La
   correlación mejora de 0.028 a 0.018 de distancia, a costa de un KS de
   precipitación algo mayor. El caso demuestra que el método funciona y
   cuándo usar cada forma, no que sea imprescindible para este par de
   variables en este sitio. La paridad contra `xsdba.MBCn` está en
   `docs/parity.md`.

## Lectura para el paper (EMS)

Cierra el conjunto de métodos con un caso multivariado real y honesto: el
motor entrega tanto la corrección univariada (rápida, marginales exactas)
como la multivariada (MBCn de tres muestras, dependencia corregida y señal
de cambio conservada), y la elección depende de
si la aplicación aguas abajo es sensible a la covariación. Es el tipo de
distinción metodológica accionable que un software de modelado debe ofrecer
y documentar.

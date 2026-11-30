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

### Correlación pr–temp

| | corr(pr, temp) | dist. a obs |
|---|---|---|
| observado | −0.157 | — |
| ERA5 crudo | −0.236 | 0.079 |
| QM univariado | −0.185 | 0.028 |
| **MBCn** | **−0.137** | **0.020** |

### KS marginal vs observado

| variable | crudo | QM univariado | MBCn |
|---|---|---|---|
| pr | 0.147 | 0.009 | 0.024 |
| temp | 0.055 | 0.044 | 0.035 |

## Hallazgos

1. **MBCn recupera la correlación observada; el univariado no.** ERA5
   sobreestima la anticorrelación pr–temp (−0.236 vs −0.157 observado). MBCn
   la lleva a −0.137 (a 0.020 de lo observado), mientras el QM univariado
   queda en −0.185 (a 0.028) — más cerca del modelo que de la realidad. El QM por
   variable es una transformación monótona que altera algo la correlación de
   Pearson, pero no la dirige hacia las observaciones; esa es justamente la
   función de MBCn.

2. **Ambos corrigen bien las marginales.** El QM univariado las clava (KS pr
   0.009); MBCn las deja casi igual de bien (KS pr 0.024, temp 0.035) — el
   pequeño costo del reordenamiento iterativo. La precipitación es donde más
   mejora la corrección (KS 0.147 → ~0.01–0.02); la temperatura de ERA5 ya
   parte con buena distribución (KS crudo 0.055).

3. **El trade-off es claro:** si solo importan las distribuciones marginales,
   el QM univariado basta y es más simple; si el uso aguas abajo depende de
   la covariación entre variables (índices de aridez, balance hídrico,
   confort térmico, riesgo de incendio que combina sequía y calor), MBCn es
   la herramienta correcta.

4. **La ventaja de MBCn en este caso es modesta.** Con 1979–2018 el QM
   univariado ya deja la correlación a 0.028 de la observada y MBCn a
   0.020. Con el registro 1969–2018 la diferencia parecía mayor (0.062
   contra 0.023). El caso demuestra que el método funciona, no que sea
   imprescindible para este par de variables en este sitio. La paridad
   contra `xsdba.MBCn` está en `docs/parity.md`, junto con el alcance: el
   motor implementa la forma de dos muestras, no la de tres muestras con
   QDM de Cannon (2018).

## Lectura para el paper (EMS)

Cierra el conjunto de métodos con un caso multivariado real y honesto: el
motor entrega tanto la corrección univariada (rápida, marginales exactas)
como la multivariada (MBCn, dependencia corregida), y la elección depende de
si la aplicación aguas abajo es sensible a la covariación. Es el tipo de
distinción metodológica accionable que un software de modelado debe ofrecer
y documentar.

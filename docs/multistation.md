# Generalización fuera de Santiago: gradiente climático de Chile

Fecha: 2026-06-19; reescrito el 2026-11-30 con tres cambios de datos
(ERA5 puro con `models=era5`, agregado al día de observación de 12 a 12
UTC, y período 1979–2018) y regenerado el 2026-12-04 con la hora de la
ventana corregida (ver la sección 1). Reproducible con
`scripts/experiment_multistation.py` (vía bindings `downscale_rs`),
`cargo run --release -p downscale-core --example paper_sensitivity`,
`scripts/era5_window.py --sweep` y `scripts/diagnose_era5_break.py`.
Las tablas se generan desde `paper/results/` con `scripts/docs_tables.py`.

Observaciones CR2 de 9 estaciones (`cr2_prDaily_2018`), ERA5 puntual por
estación, EQM multiplicativo con nodos midpoint, split temporal 70/30.

## Motivación

¿El motor —y la corrección de sesgo— generaliza a otros climas? Chile
ofrece un gradiente ideal: del desierto de Atacama (hiperárido) a
Magallanes (subpolar), latitud −18° a −53°, de 2 a 1675 mm de lluvia al año.

## Tres decisiones de datos que cambian los resultados

### 1. Ventana diaria: el día de observación va de 12 a 12 UTC

Correlación diaria observación–ERA5 según la hora UTC en que empieza la
ventana de 24 h (`python scripts/era5_window.py --sweep`, 1979–2018):

<!-- table:window_sweep -->
| Estación | 0 h | 4 h | 8 h | 12 h | 16 h | 20 h | 24 h | Máximo (h) |
|---|---|---|---|---|---|---|---|---|
| Arica | 0.066 | 0.073 | 0.084 | 0.087 | 0.094 | 0.090 | 0.087 | 14 |
| Antofagasta | 0.315 | 0.317 | 0.497 | 0.591 | 0.538 | 0.434 | 0.407 | 12 |
| La Serena | 0.555 | 0.651 | 0.747 | 0.790 | 0.751 | 0.682 | 0.579 | 12 |
| Santiago | 0.646 | 0.749 | 0.818 | 0.845 | 0.813 | 0.727 | 0.620 | 12 |
| Concepción | 0.599 | 0.715 | 0.808 | 0.859 | 0.829 | 0.750 | 0.650 | 13 |
| Valdivia | 0.666 | 0.769 | 0.852 | 0.891 | 0.862 | 0.782 | 0.678 | 12 |
| Puerto Montt | 0.621 | 0.728 | 0.811 | 0.851 | 0.812 | 0.724 | 0.614 | 12 |
| Coyhaique | 0.641 | 0.752 | 0.827 | 0.848 | 0.802 | 0.707 | 0.584 | 11 |
| Punta Arenas | 0.419 | 0.513 | 0.594 | 0.625 | 0.582 | 0.496 | 0.392 | 12 |
<!-- /table -->

El máximo cae a las 12 UTC en seis estaciones y a una hora de distancia en
otras dos (Concepción 13 h, Coyhaique 11 h); en Arica casi no llueve y la
correlación no informa. El agregado diario por defecto de la API sigue el
día UTC (por la convención de etiquetas acumula de 23:00 a 23:00 UTC), que
es de las peores ventanas: en Santiago la correlación diaria es 0.617 con
ese agregado y 0.845 con el día de observación
(`scripts/data_choices.py`). Las métricas distribucionales
cambian poco con la ventana; las que parean día a día (RMSE, y el KGE
aguas abajo) dependen de ella.

La API etiqueta la precipitación horaria con el fin de la hora acumulada
("preceding hour sum"), así que la ventana que empieza a las 12:00 UTC usa
las etiquetas 13:00 a 12:00 del día siguiente. Una versión anterior usaba
las etiquetas 12:00 a 11:00 (acumulaba de 11:00 a 11:00 UTC); con ella el
máximo aparecía en la "hora 13". El cambio mueve las cifras en el tercer
decimal (en Santiago, correlación diaria 0.8445 contra 0.8454 en
1979–2018).

### 2. Modelo: la API no entrega ERA5 puro si no se le pide

Sin el parámetro `models`, la API de archivo de Open-Meteo mezcla modelos:
desde 2017 entrega ECMWF IFS para la precipitación (total 2017 en Santiago:
438 mm con IFS contra 558 mm con ERA5), y para temperatura y variables
sinópticas difiere de ERA5 también antes de 2017. `era5_window.py` fija
`models=era5`.

### 3. Período: ERA5 tiene un quiebre en 1979

Razón de totales observación/ERA5 por período
(`scripts/diagnose_era5_break.py`):

<!-- table:ratio_by_period -->
| Estación | 1950–59 | 1960–69 | 1970–78 | 1979–89 | 1990–99 | 2000–09 | 2010–18 |
|---|---|---|---|---|---|---|---|
| La Serena | 0.80 | 1.23 | 1.07 | 0.82 | 0.73 | 0.91 | 0.79 |
| Santiago | 0.69 | 0.73 | 0.66 | 0.58 | 0.60 | 0.62 | 0.50 |
| Concepción | 1.53 | 1.47 | 1.50 | 1.19 | 1.28 | 1.27 | 1.05 |
| Valdivia | 1.20 | 1.26 | 1.21 | 0.97 | 1.05 | 1.02 | 1.01 |
| Puerto Montt | 0.81 | 0.89 | 0.77 | 0.68 | 0.73 | 0.68 | 0.65 |
| Coyhaique | 0.93 | 1.23 | 0.70 | 0.64 | 0.70 | 0.70 | 0.65 |
| Punta Arenas | 0.69 | 0.63 | 0.60 | 0.58 | 0.69 | 0.64 | 0.48 |
<!-- /table -->

En Santiago, Concepción, Valdivia y Puerto Montt la razón baja de nivel
entre 1970–78 y 1979–89 (Concepción 1.50 → 1.19; Valdivia 1.21 → 0.97).
Cuatro estaciones independientes cambian en la misma fecha, que coincide
con el inicio de la era satelital de ERA5: el cambio está en el
reanálisis, no en las estaciones. Por eso los experimentos usan solo 1979
en adelante.

Coyhaique es un caso distinto: su salto ocurre cerca de 1970 y es propio
de la estación. Su media anual pasa de 1616 mm (1952–69) a 1084 mm
(1970–78) y se mantiene cerca de 1000 mm después. La razón con Balmaceda
baja de 2.59 a 1.82, mientras la razón Balmaceda/ERA5 casi no cambia
(0.45 → 0.39). Es compatible con un cambio de emplazamiento o de
instrumento; el archivo CR2 no trae metadatos que lo confirmen. Con el
período 1979–2018 ese tramo queda fuera.

## Resultados (1979–2018, período de validación)

<!-- table:multistation_results -->
| Estación | Régimen | lat | mm/año | días húm. | KS crudo | KS corr | sesgo crudo | sesgo corr |
|---|---|---|---|---|---|---|---|---|
| Arica | desierto extremo | −18.4 | 2 | 0.3 % | 0.656 | 0.003 | +0.500 | −0.004 |
| Antofagasta | desierto costero | −23.4 | 7 | 0.6 % | 0.135 | 0.011 | +0.029 | −0.018 |
| La Serena | semiárido | −29.9 | 82 | 4.6 % | 0.042 | 0.011 | +0.059 | +0.010 |
| Santiago | mediterráneo | −33.5 | 245 | 9.5 % | 0.148 | 0.008 | +0.593 | +0.030 |
| Concepción | medit. húmedo | −36.8 | 843 | 26.6 % | 0.028 | 0.013 | −0.248 | +0.218 |
| Valdivia | templado lluvioso | −39.6 | 1675 | 47.1 % | 0.032 | 0.019 | −0.053 | −0.020 |
| Puerto Montt | oceánico lluvioso | −41.4 | 1491 | 56.3 % | 0.096 | 0.022 | +2.127 | +0.265 |
| Coyhaique | patagónico | −45.6 | 992 | 50.0 % | 0.170 | 0.021 | +1.404 | +0.095 |
| Punta Arenas | subpolar estepario | −53.0 | 346 | 42.0 % | 0.283 | 0.056 | +0.916 | +0.249 |
<!-- /table -->

(Sesgo medio en mm/d.)

## Hallazgos

1. **El motor generaliza operacionalmente.** El mismo código corre sin
   cambios sobre los 9 regímenes —de 2 a 1675 mm/año, de 0.3 % a 56 % de
   días húmedos— sin fallos numéricos. Hay un caso degenerado en los
   desiertos, que el KS no detecta (hallazgo 4).

2. **El sesgo de ERA5 tiene estructura geográfica.** Es extremo en el
   desierto (Arica, KS crudo 0.656: ERA5 pone llovizna donde casi nunca
   llueve), bajo en el centro-sur lluvioso (Concepción y Valdivia, ~0.03) y
   vuelve a crecer en los climas australes (Coyhaique 0.170, Punta Arenas
   0.283).

3. **La corrección mejora el KS en las nueve estaciones.** En las cinco
   con KS crudo > 0.1 baja en promedio **91 %**. Con el registro completo
   1950–2018 el EQM empeora el KS en Valdivia (0.023 → 0.059); es un
   efecto del quiebre de ERA5 en 1979, no del método.

4. **En climas hiperáridos, 100 cuantiles no bastan y el KS no lo
   muestra.** En Arica (0.30 % de días húmedos) el EQM con 100 cuantiles
   deja el total corregido en cero (−100 %) con KS 0.003. Hacen falta más
   cuantiles que 1 / (fracción de días húmedos), y aun así el registro
   debe tener suficientes días húmedos (tabla abajo).

5. **El residuo que queda sigue al cambio real del clima.** Tras la
   corrección quedan sesgos positivos donde la observación cae más que
   ERA5 entre calibración y validación (Concepción: observación −24 %,
   ERA5 −16 %; Punta Arenas: −16 % contra +7 %). Es la limitación de
   cualquier corrección calibrada en un solo período.

## El split inverso como diagnóstico

Se parte la serie en dos mitades y se calibra en una y valida en la otra,
en los dos sentidos. Un sesgo estructural del método no cambiaría de signo
al invertir el sentido; un cambio en la relación modelo–observación entre
períodos sí. Sesgo medio relativo a la media observada de validación; EQM y
QDM multiplicativos, 100 cuantiles, nodos midpoint.

### Con el registro completo 1950–2018

<!-- table:reverse_split_1950 -->
| Estación | Sentido | Δ obs | Δ ERA5 | KS EQM | Sesgo EQM | Sesgo QDM |
|---|---|---|---|---|---|---|
| La Serena | directo | −2.5 % | +18.2 % | 0.018 | +35.5 % | +30.2 % |
| La Serena | inverso | +2.5 % | −15.4 % | 0.018 | −27.3 % | −24.5 % |
| Santiago | directo | −1.1 % | +11.5 % | 0.019 | +12.7 % | +9.6 % |
| Santiago | inverso | +1.2 % | −10.3 % | 0.017 | −14.5 % | −11.0 % |
| Concepción | directo | −14.0 % | +1.4 % | 0.025 | +17.3 % | +17.9 % |
| Concepción | inverso | +16.3 % | −1.3 % | 0.026 | −16.4 % | −16.6 % |
| Valdivia | directo | −13.0 % | −1.4 % | 0.071 | +13.1 % | +13.5 % |
| Valdivia | inverso | +15.0 % | +1.4 % | 0.103 | −12.5 % | −12.8 % |
| Puerto Montt | directo | −16.9 % | −3.1 % | 0.072 | +18.1 % | +19.3 % |
| Puerto Montt | inverso | +20.3 % | +3.2 % | 0.102 | −15.6 % | −16.3 % |
| Coyhaique | directo | −23.4 % | +0.7 % | 0.111 | +36.4 % | +35.1 % |
| Coyhaique | inverso | +30.6 % | −0.7 % | 0.131 | −27.7 % | −27.4 % |
| Punta Arenas | directo | +1.2 % | +4.9 % | 0.061 | +11.2 % | +6.8 % |
| Punta Arenas | inverso | −1.2 % | −4.7 % | 0.084 | −12.0 % | −8.4 % |
<!-- /table -->

El residuo es antisimétrico en las siete estaciones, de ±11 % a ±36 %, y
QDM deja el mismo sesgo medio que EQM. La observación y ERA5 cambian de
forma muy distinta entre mitades.

### Solo con 1979–2018

<!-- table:reverse_split_1979 -->
| Estación | Sentido | Δ obs | Δ ERA5 | KS EQM | Sesgo EQM | Sesgo QDM |
|---|---|---|---|---|---|---|
| La Serena | directo | +5.5 % | −4.4 % | 0.015 | −5.7 % | −7.7 % |
| La Serena | inverso | −5.3 % | +4.6 % | 0.012 | −4.1 % | −3.0 % |
| Santiago | directo | −14.9 % | −13.9 % | 0.018 | −4.4 % | +0.2 % |
| Santiago | inverso | +17.5 % | +16.2 % | 0.014 | −0.4 % | −5.0 % |
| Concepción | directo | −10.7 % | −8.5 % | 0.017 | +1.9 % | +2.4 % |
| Concepción | inverso | +12.0 % | +9.3 % | 0.013 | −4.1 % | −4.7 % |
| Valdivia | directo | +0.7 % | −0.1 % | 0.013 | −1.2 % | −1.3 % |
| Valdivia | inverso | −0.7 % | +0.1 % | 0.026 | +0.4 % | +0.5 % |
| Puerto Montt | directo | −7.0 % | −2.6 % | 0.021 | +4.7 % | +5.2 % |
| Puerto Montt | inverso | +7.5 % | +2.7 % | 0.019 | −5.2 % | −5.7 % |
| Coyhaique | directo | +4.7 % | +3.0 % | 0.021 | −1.9 % | −2.2 % |
| Coyhaique | inverso | −4.5 % | −2.9 % | 0.026 | −0.6 % | +0.0 % |
| Punta Arenas | directo | −8.7 % | +4.9 % | 0.049 | +14.1 % | +11.4 % |
| Punta Arenas | inverso | +9.6 % | −4.6 % | 0.041 | −13.2 % | −11.4 % |
<!-- /table -->

El residuo cae a ±6 % o menos en seis de las siete estaciones, y ERA5
reproduce el cambio observado: en Santiago la observación cae 14.9 % y ERA5
13.9 % (la megasequía está en el reanálisis). Punta Arenas es la
excepción: ahí la observación y ERA5 cambian con signo contrario y el
residuo sigue en ±13–14 %. Arica y Antofagasta quedan fuera de las dos
tablas: con 100 cuantiles su total corregido colapsa en ambos sentidos.

**Lectura.** El residuo antisimétrico del registro completo no venía de un
cambio del clima que el método no pudiera seguir, sino de dos problemas de
datos: el quiebre de ERA5 en 1979 y, en Coyhaique, un salto de la propia
estación. El split inverso los detectó sin metadatos; por eso sirve como
control de calidad antes de calibrar.

## Clima árido: total corregido según el número de cuantiles

Split 70/30, 1979–2018, nodos midpoint.

<!-- table:arid -->
| Estación | Días húmedos obs | Cuantiles | KS | Sesgo del total | Días húmedos corr |
|---|---|---|---|---|---|
| Arica | 0.30 % | 100 | 0.0030 | −100.0 % | 0.00 % |
| Arica | 0.30 % | 1000 | 0.0033 | −1.6 % | 0.49 % |
| Arica | 0.30 % | 5000 | 0.0019 | +5.8 % | 0.49 % |
| Antofagasta | 0.58 % | 100 | 0.0114 | −89.8 % | 0.70 % |
| Antofagasta | 0.58 % | 1000 | 0.0037 | −50.1 % | 0.79 % |
| Antofagasta | 0.58 % | 5000 | 0.0021 | −56.0 % | 0.79 % |
| La Serena | 4.57 % | 100 | 0.0112 | +4.5 % | 4.62 % |
| La Serena | 4.57 % | 1000 | 0.0063 | +2.2 % | 5.20 % |
| La Serena | 4.57 % | 5000 | 0.0063 | +4.7 % | 5.20 % |
<!-- /table -->

En Antofagasta ni 5000 cuantiles recuperan el total: la calibración tiene
unas pocas decenas de días húmedos y un solo evento extremo domina el
total. Más cuantiles son necesarios pero no suficientes; con tan pocos
eventos ningún mapeo empírico es confiable.

## Sensibilidad e incertidumbre (Santiago, 1979–2018, split 70/30)

Número de cuantiles y colocación de nodos (EQM multiplicativo):

<!-- table:sensitivity_quantiles -->
| Cuantiles | KS, endpoints | KS, midpoint | Sesgo, endpoints (mm/d) | Sesgo, midpoint (mm/d) |
|---|---|---|---|---|
| 10 | 0.1008 | 0.0440 | +0.136 | −0.088 |
| 25 | 0.0177 | 0.0314 | +0.045 | +0.001 |
| 50 | 0.0137 | 0.0214 | +0.026 | +0.039 |
| 100 | 0.0105 | 0.0079 | +0.035 | +0.030 |
| 250 | 0.0054 | 0.0061 | +0.046 | +0.043 |
| 500 | 0.0054 | 0.0063 | +0.044 | +0.046 |
| 1000 | 0.0063 | 0.0063 | +0.046 | +0.050 |
<!-- /table -->

Fracción de calibración (100 cuantiles, nodos midpoint):

<!-- table:sensitivity_split -->
| Fracción de calibración | Días de validación | KS crudo | KS corregido | Sesgo crudo (mm/d) | Sesgo corregido (mm/d) |
|---|---|---|---|---|---|
| 0.4 | 8588 | 0.1507 | 0.0113 | +0.594 | −0.010 |
| 0.5 | 7156 | 0.1469 | 0.0182 | +0.577 | −0.034 |
| 0.6 | 5725 | 0.1439 | 0.0061 | +0.570 | −0.017 |
| 0.7 | 4294 | 0.1479 | 0.0079 | +0.592 | +0.030 |
| 0.8 | 2863 | 0.1464 | 0.0070 | +0.612 | +0.047 |
<!-- /table -->

Bootstrap de bloques móviles (B = 1000, bloque de 30 días, reajuste del
mapeo en cada réplica; 100 cuantiles, nodos midpoint):

<!-- table:bootstrap -->
| Estadístico | Valor | IC 95 % |
|---|---|---|
| KS crudo | 0.148 | [0.131, 0.166] |
| KS corregido | 0.008 | [0.006, 0.022] |
| Reducción del KS | 0.140 | [0.118, 0.155] |
| Sesgo crudo (mm/d) | +0.592 | [+0.480, +0.721] |
| Sesgo corregido (mm/d) | +0.030 | [−0.030, +0.123] |
<!-- /table -->

## Lectura para el paper (EMS)

El experimento aporta cuatro cosas. Primero, **generalización geográfica**:
un solo motor corrige el sesgo distribucional de ERA5 a lo largo de Chile.
Segundo, un **diagnóstico**: el split inverso separa el sesgo estacionario,
que el mapeo de cuantiles corrige, de los cambios en la relación
modelo–observación, y en este caso reveló un quiebre del reanálisis y una
inhomogeneidad de estación. Tercero, **higiene de datos** que cambia
conclusiones: la ventana diaria, el modelo que realmente entrega la API y
el período. Cuarto, una **advertencia práctica**: el KS solo no basta para
validar en climas áridos.

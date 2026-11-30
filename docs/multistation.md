# Generalización fuera de Santiago: gradiente climático de Chile

Fecha: 2026-06-19; reescrito el 2026-11-30 con tres cambios de datos:
ERA5 puro (`models=era5`), agregado al día de observación (12–12 UTC) y
período 1979–2018. Reproducible con `scripts/experiment_multistation.py`
(vía bindings `downscale_rs`),
`cargo run --release -p downscale-core --example paper_sensitivity`,
`scripts/era5_window.py --sweep` y `scripts/diagnose_era5_break.py`.
Tablas en `paper/results/`.

Observaciones CR2 de 9 estaciones (`cr2_prDaily_2018`), ERA5 puntual por
estación, EQM multiplicativo con nodos midpoint, split temporal 70/30.

## Motivación

¿El motor —y la corrección de sesgo— generaliza a otros climas? Chile
ofrece un gradiente ideal: del desierto de Atacama (hiperárido) a
Magallanes (subpolar), latitud −18° a −53°, de 2 a 1675 mm de lluvia al año.

## Tres decisiones de datos que cambian los resultados

### 1. Ventana diaria: el día de observación va de 12 a 12 UTC

Correlación diaria observación–ERA5 según la hora UTC en que empieza la
ventana de 24 h (`python scripts/era5_window.py --sweep`, registro completo):

| Estación | 0 h | 4 h | 8 h | 12 h | 16 h | 20 h | 24 h |
|---|---|---|---|---|---|---|---|
| Arica | 0.051 | 0.056 | 0.062 | 0.064 | 0.070 | 0.067 | 0.063 |
| Antofagasta | 0.246 | 0.246 | 0.350 | 0.458 | 0.435 | 0.353 | 0.316 |
| La Serena | 0.421 | 0.495 | 0.568 | 0.608 | 0.595 | 0.547 | 0.478 |
| Santiago | 0.526 | 0.605 | 0.658 | 0.689 | 0.679 | 0.626 | 0.545 |
| Concepción | 0.489 | 0.581 | 0.663 | 0.718 | 0.717 | 0.674 | 0.603 |
| Valdivia | 0.539 | 0.620 | 0.687 | 0.728 | 0.720 | 0.670 | 0.597 |
| Puerto Montt | 0.480 | 0.557 | 0.618 | 0.660 | 0.651 | 0.600 | 0.524 |
| Coyhaique | 0.442 | 0.513 | 0.563 | 0.587 | 0.571 | 0.517 | 0.442 |
| Punta Arenas | 0.288 | 0.356 | 0.413 | 0.444 | 0.428 | 0.374 | 0.304 |

El máximo está en 12 UTC en ocho de las nueve estaciones (en Arica casi
no llueve y la correlación no informa). El agregado diario por defecto de
la API corta a las 0 h UTC, que es de las peores ventanas. Las métricas
distribucionales cambian poco con la ventana; las que parean día a día
(RMSE, y el KGE aguas abajo) dependen de ella.

### 2. Modelo: la API no entrega ERA5 puro si no se le pide

Sin el parámetro `models`, la API de archivo de Open-Meteo mezcla modelos:
desde 2017 entrega ECMWF IFS para la precipitación (total 2017 en Santiago:
438 mm con IFS contra 558 mm con ERA5), y para temperatura y variables
sinópticas difiere de ERA5 también antes de 2017. `era5_window.py` fija
`models=era5`.

### 3. Período: ERA5 tiene un quiebre en 1979

Razón de totales observación/ERA5 por período
(`scripts/diagnose_era5_break.py`):

| Estación | 1950–59 | 1960–69 | 1970–78 | 1979–89 | 1990–99 | 2000–09 | 2010–18 |
|---|---|---|---|---|---|---|---|
| La Serena | 0.80 | 1.23 | 1.07 | 0.82 | 0.73 | 0.91 | 0.79 |
| Santiago | 0.69 | 0.73 | 0.66 | 0.58 | 0.60 | 0.62 | 0.50 |
| Concepción | 1.53 | 1.47 | 1.50 | 1.19 | 1.28 | 1.27 | 1.05 |
| Valdivia | 1.19 | 1.26 | 1.21 | 0.97 | 1.05 | 1.02 | 1.01 |
| Puerto Montt | 0.81 | 0.89 | 0.77 | 0.68 | 0.73 | 0.68 | 0.65 |
| Coyhaique | 0.93 | 1.23 | 0.70 | 0.64 | 0.70 | 0.70 | 0.65 |
| Punta Arenas | 0.69 | 0.63 | 0.60 | 0.58 | 0.70 | 0.64 | 0.48 |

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

| Estación | Régimen | lat | mm/año | días húm. | KS crudo | KS corr | sesgo crudo | sesgo corr |
|---|---|---|---|---|---|---|---|---|
| Arica | desierto extremo | −18.4 | 2 | 0.3 % | **0.659** | 0.003 | +0.501 | −0.004 |
| Antofagasta | desierto costero | −23.4 | 7 | 0.6 % | 0.138 | 0.011 | +0.030 | −0.018 |
| La Serena | semiárido | −29.9 | 82 | 4.6 % | 0.042 | 0.011 | +0.059 | +0.011 |
| Santiago | mediterráneo | −33.5 | 245 | 9.5 % | 0.147 | 0.006 | +0.592 | +0.032 |
| Concepción | medit. húmedo | −36.8 | 843 | 26.6 % | 0.026 | 0.016 | −0.248 | +0.219 |
| Valdivia | templado lluvioso | −39.6 | 1675 | 47.1 % | 0.029 | 0.017 | −0.053 | −0.004 |
| Puerto Montt | oceánico lluvioso | −41.4 | 1491 | 56.3 % | 0.096 | 0.020 | +2.127 | +0.271 |
| Coyhaique | patagónico | −45.6 | 992 | 50.0 % | 0.168 | 0.021 | +1.404 | +0.095 |
| Punta Arenas | subpolar estepario | −53.0 | 346 | 42.0 % | 0.285 | 0.068 | +0.916 | +0.256 |

(Sesgo medio en mm/d.)

## Hallazgos

1. **El motor generaliza operacionalmente.** El mismo código corre sin
   cambios sobre los 9 regímenes —de 2 a 1675 mm/año, de 0.3 % a 56 % de
   días húmedos— sin fallos numéricos. Hay un caso degenerado en los
   desiertos, que el KS no detecta (hallazgo 4).

2. **El sesgo de ERA5 tiene estructura geográfica.** Es extremo en el
   desierto (Arica, KS crudo 0.659: ERA5 pone llovizna donde casi nunca
   llueve), bajo en el centro-sur lluvioso (Concepción y Valdivia, ~0.03) y
   vuelve a crecer en los climas australes (Coyhaique 0.168, Punta Arenas
   0.285).

3. **La corrección mejora el KS en las nueve estaciones.** En las cinco
   con KS crudo > 0.1 baja en promedio **90 %**. Con el registro completo
   1950–2018 el EQM empeoraba el KS en Valdivia (0.023 → 0.072); eso era un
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

| Estación | Sentido | Δ obs | Δ ERA5 | KS EQM | Sesgo EQM | Sesgo QDM |
|---|---|---|---|---|---|---|
| La Serena | directo | −2.5 % | +18.2 % | 0.019 | +34.5 % | +30.4 % |
| La Serena | inverso | +2.5 % | −15.4 % | 0.026 | −22.9 % | −21.0 % |
| Santiago | directo | −1.1 % | +11.5 % | 0.021 | +13.3 % | +10.1 % |
| Santiago | inverso | +1.2 % | −10.3 % | 0.016 | −13.2 % | −9.7 % |
| Concepción | directo | −14.0 % | +1.4 % | 0.025 | +17.9 % | +18.5 % |
| Concepción | inverso | +16.3 % | −1.3 % | 0.026 | −16.3 % | −16.5 % |
| Valdivia | directo | −13.0 % | −1.4 % | 0.072 | +13.0 % | +13.4 % |
| Valdivia | inverso | +15.0 % | +1.4 % | 0.101 | −12.1 % | −12.5 % |
| Puerto Montt | directo | −16.9 % | −3.1 % | 0.073 | +18.0 % | +19.3 % |
| Puerto Montt | inverso | +20.3 % | +3.2 % | 0.101 | −15.4 % | −16.2 % |
| Coyhaique | directo | −23.4 % | +0.7 % | 0.109 | +36.3 % | +35.0 % |
| Coyhaique | inverso | +30.6 % | −0.7 % | 0.132 | −27.5 % | −27.2 % |
| Punta Arenas | directo | +1.2 % | +4.9 % | 0.063 | +10.8 % | +6.5 % |
| Punta Arenas | inverso | −1.2 % | −4.7 % | 0.082 | −12.1 % | −8.8 % |

El residuo es antisimétrico en las siete estaciones, de ±11 % a ±36 %, y
QDM deja el mismo sesgo medio que EQM. La observación y ERA5 cambian de
forma muy distinta entre mitades.

### Solo con 1979–2018

| Estación | Sentido | Δ obs | Δ ERA5 | KS EQM | Sesgo EQM | Sesgo QDM |
|---|---|---|---|---|---|---|
| La Serena | directo | +5.5 % | −4.4 % | 0.015 | −6.1 % | −7.6 % |
| La Serena | inverso | −5.3 % | +4.6 % | 0.011 | −3.5 % | −3.0 % |
| Santiago | directo | −14.9 % | −13.9 % | 0.018 | −4.4 % | −0.3 % |
| Santiago | inverso | +17.5 % | +16.2 % | 0.012 | −1.0 % | −5.3 % |
| Concepción | directo | −10.7 % | −8.5 % | 0.014 | +1.8 % | +2.2 % |
| Concepción | inverso | +12.0 % | +9.3 % | 0.012 | −3.9 % | −4.3 % |
| Valdivia | directo | +0.7 % | −0.1 % | 0.016 | −0.8 % | −1.0 % |
| Valdivia | inverso | −0.7 % | +0.1 % | 0.024 | +0.6 % | +0.8 % |
| Puerto Montt | directo | −7.0 % | −2.6 % | 0.019 | +4.8 % | +5.3 % |
| Puerto Montt | inverso | +7.5 % | +2.6 % | 0.019 | −5.1 % | −5.6 % |
| Coyhaique | directo | +4.7 % | +3.0 % | 0.024 | −1.6 % | −1.9 % |
| Coyhaique | inverso | −4.5 % | −2.9 % | 0.025 | −0.4 % | +0.3 % |
| Punta Arenas | directo | −8.7 % | +4.9 % | 0.049 | +14.4 % | +11.8 % |
| Punta Arenas | inverso | +9.6 % | −4.6 % | 0.043 | −13.3 % | −11.5 % |

El residuo cae a ±6 % o menos en seis de las siete estaciones, y ERA5
reproduce el cambio observado: en Santiago la observación cae 14.9 % y ERA5
13.9 % (la megasequía está en el reanálisis). Punta Arenas es la
excepción: ahí la observación y ERA5 cambian con signo contrario y el
residuo sigue en ±13 %. Arica y Antofagasta quedan fuera de las dos
tablas: con 100 cuantiles su total corregido colapsa en ambos sentidos.

**Lectura.** El residuo antisimétrico del registro completo no venía de un
cambio del clima que el método no pudiera seguir, sino de dos problemas de
datos: el quiebre de ERA5 en 1979 y, en Coyhaique, un salto de la propia
estación. El split inverso los detectó sin metadatos; por eso sirve como
control de calidad antes de calibrar.

## Clima árido: total corregido según el número de cuantiles

Split 70/30, 1979–2018, nodos midpoint.

| Estación | Días húmedos obs | Cuantiles | KS | Sesgo del total | Días húmedos corr |
|---|---|---|---|---|---|
| Arica | 0.30 % | 100 | 0.0030 | −100.0 % | 0.00 % |
| Arica | 0.30 % | 1000 | 0.0033 | +7.9 % | 0.56 % |
| Arica | 0.30 % | 5000 | 0.0026 | +15.4 % | 0.56 % |
| Antofagasta | 0.58 % | 100 | 0.0114 | −90.0 % | 0.65 % |
| Antofagasta | 0.58 % | 1000 | 0.0014 | −53.5 % | 0.72 % |
| Antofagasta | 0.58 % | 5000 | 0.0014 | −56.1 % | 0.72 % |
| La Serena | 4.57 % | 100 | 0.0115 | +5.0 % | 4.38 % |
| La Serena | 4.57 % | 1000 | 0.0068 | +1.8 % | 5.25 % |

En Antofagasta ni 5000 cuantiles recuperan el total: la calibración tiene
unas pocas decenas de días húmedos y un solo evento extremo domina el
total. Más cuantiles son necesarios pero no suficientes; con tan pocos
eventos ningún mapeo empírico es confiable.

## Sensibilidad e incertidumbre (Santiago, 1979–2018, split 70/30)

- Número de cuantiles: KS 0.044–0.101 con 10; 0.013–0.030 con 25;
  0.006–0.009 con 100; 0.005–0.007 desde 250. Con 50 o menos el resultado
  depende de la colocación de nodos.
- Fracción de calibración 0.4–0.8: KS corregido 0.006–0.018; sesgo
  corregido entre −0.035 y +0.050 mm/d.
- Bootstrap de bloques móviles (B = 1000, bloque de 30 días, reajuste por
  réplica), IC 95 %: KS crudo 0.147 [0.130, 0.165]; KS corregido
  0.006 [0.006, 0.020]; sesgo corregido +0.032 mm/d [−0.029, +0.122].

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

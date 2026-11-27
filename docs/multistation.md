# Generalización fuera de Santiago: gradiente climático de Chile

Fecha: 2026-06-19. Reproducible con `scripts/experiment_multistation.py`
(vía bindings `downscale_rs`). Observaciones CR2 de 9 estaciones extraídas
de `cr2_prDaily_2018`, ERA5 puntual por estación (Open-Meteo horario,
sumado en ventanas de 12 a 12 UTC para calzar con el día de observación;
`scripts/era5_window.py`), EQM multiplicativo con nodos midpoint, split
temporal 70/30. Cifras regeneradas el 2026-11-27 con esa ventana.

## Motivación

Todos los casos previos eran Quinta Normal (Santiago, mediterráneo). ¿El
motor —y la corrección de sesgo— generaliza a otros climas? Chile ofrece un
gradiente ideal: del desierto de Atacama (hiperárido) a Magallanes
(subpolar), latitud −18° a −53°, de 2 a 1743 mm de lluvia al año.

## Resultados (período de validación)

| Estación | Régimen | lat | mm/año | días húm. | KS crudo | KS corr | sesgo crudo | sesgo corr |
|---|---|---|---|---|---|---|---|---|
| Arica | desierto extremo | −18.4 | 2 | 0.3 % | **0.622** | 0.003 | +0.459 | −0.005 |
| Antofagasta | desierto costero | −23.4 | 5 | 0.5 % | 0.134 | 0.008 | +0.032 | −0.010 |
| La Serena | semiárido | −29.9 | 87 | 5.1 % | 0.035 | 0.016 | +0.043 | +0.050 |
| Santiago | mediterráneo | −33.5 | 284 | 10.0 % | 0.156 | 0.018 | +0.572 | +0.065 |
| Concepción | medit. húmedo | −36.8 | 966 | 27.1 % | 0.025 | 0.022 | −0.413 | +0.419 |
| Valdivia | templado lluvioso | −39.6 | 1743 | 48.4 % | 0.022 | 0.061 | −0.099 | +0.508 |
| Puerto Montt | oceánico lluvioso | −41.4 | 1526 | 57.2 % | 0.093 | 0.056 | +1.991 | +0.645 |
| Coyhaique | patagónico | −45.6 | 1019 | 49.7 % | 0.167 | 0.086 | +1.364 | +0.801 |
| Punta Arenas | subpolar estepario | −53.0 | 375 | 41.0 % | 0.276 | 0.047 | +0.786 | +0.185 |

## Hallazgos

1. **El motor generaliza operacionalmente.** El mismo código corre sin
   cambios sobre los 9 regímenes —de 2 a 1743 mm/año, de 0.3 % a 57 % de
   días húmedos— sin fallos numéricos. Hay un caso degenerado en los
   desiertos, que el KS no detecta (ver hallazgo 5).

2. **El sesgo de ERA5 tiene un gradiente latitudinal nítido.** En los
   desiertos del norte el sesgo es catastrófico: en Arica el KS crudo es
   **0.622** — ERA5 "moja" la hiperaridez de Atacama con llovizna espuria
   donde casi nunca llueve (2 mm/año observados). La corrección lleva el KS
   a 0.003, pero con 100 cuantiles lo hace anulando la lluvia (hallazgo 5).
   El sesgo se atenúa hacia el sur lluvioso: en Concepción y Valdivia
   ERA5 ya reproduce bien la distribución (KS crudo ~0.02).

3. **Donde hay sesgo real, la corrección es dramática.** En las 5 estaciones
   con KS crudo > 0.1 (del desierto al mediterráneo, más los climas
   australes), el KS de validación baja en promedio **83 %**.

4. **El residuo en el sur es un sesgo no estacionario del modelo.** En el
   sur lluvioso el EQM a veces *empeora* el KS (Valdivia 0.022 → 0.061) y
   deja un sesgo corregido positivo grande (Valdivia +0.51, Puerto Montt
   +0.65, Coyhaique +0.80). No es falla
   del motor. Entre calibración y validación la precipitación observada cae
   9–17 % de Santiago a Coyhaique, y ERA5 cambia menos de ±5 % (tabla de la
   revisión, abajo). La relación modelo–observación cambió entre períodos,
   y un mapeo calibrado en el primero sobre-corrige en el segundo. El split
   inverso lo confirma: el residuo cambia de signo al invertir el sentido.
   **QDM no lo corrige**, porque preserva la señal de cambio del modelo y
   esa señal es la que falla.

5. **En climas hiperáridos, 100 cuantiles no bastan y el KS no lo muestra.**
   En Arica (0.32 % de días húmedos) el EQM con 100 cuantiles deja el total
   corregido en cero (−100 %) con KS 0.003. Hacen falta más cuantiles que
   1 / (fracción de días húmedos).

## Revisión 2026-11-27: split inverso, cuantiles y sensibilidad

Reproducible con
`cargo run --release -p downscale-core --example paper_sensitivity`
(tablas en `paper/results/`). Esta revisión reemplaza la lectura original
del hallazgo 4, que atribuía el residuo a la megasequía y proponía QDM como
solución.

### Cambio de la media entre calibración y validación (split 70/30)

| Estación | Δ obs | Δ ERA5 |
|---|---|---|
| Arica | +10.1 % | −29.2 % |
| Antofagasta | +37.3 % | −14.1 % |
| La Serena | +5.0 % | +11.2 % |
| Santiago | −11.4 % | −0.8 % |
| Concepción | −16.4 % | −2.4 % |
| Valdivia | −8.9 % | +0.6 % |
| Puerto Montt | −16.5 % | −4.3 % |
| Coyhaique | −17.4 % | +2.8 % |
| Punta Arenas | −6.7 % | +5.4 % |

### Split inverso 50/50 (EQM y QDM multiplicativos, 100 cuantiles, midpoint)

Sesgo medio relativo a la media observada de validación. "Directo" calibra
en la primera mitad; "inverso", en la segunda.

| Estación | Sentido | KS crudo | KS EQM | KS QDM | Sesgo EQM | Sesgo QDM |
|---|---|---|---|---|---|---|
| La Serena | directo | 0.032 | 0.019 | 0.021 | +35.4 % | +30.6 % |
| La Serena | inverso | 0.084 | 0.026 | 0.019 | −24.6 % | −22.3 % |
| Santiago | directo | 0.154 | 0.021 | 0.012 | +12.2 % | +9.3 % |
| Santiago | inverso | 0.161 | 0.016 | 0.011 | −12.3 % | −9.1 % |
| Concepción | directo | 0.028 | 0.026 | 0.026 | +18.3 % | +19.0 % |
| Concepción | inverso | 0.048 | 0.027 | 0.027 | −16.7 % | −16.8 % |
| Valdivia | directo | 0.024 | 0.072 | 0.046 | +12.6 % | +13.1 % |
| Valdivia | inverso | 0.123 | 0.101 | 0.054 | −11.8 % | −12.2 % |
| Puerto Montt | directo | 0.089 | 0.073 | 0.052 | +17.2 % | +18.5 % |
| Puerto Montt | inverso | 0.170 | 0.101 | 0.051 | −14.8 % | −15.7 % |
| Coyhaique | directo | 0.166 | 0.107 | 0.094 | +37.5 % | +35.9 % |
| Coyhaique | inverso | 0.317 | 0.132 | 0.093 | −28.1 % | −27.7 % |
| Punta Arenas | directo | 0.269 | 0.063 | 0.070 | +10.3 % | +6.2 % |
| Punta Arenas | inverso | 0.404 | 0.082 | 0.065 | −11.8 % | −8.6 % |

Arica y Antofagasta quedan fuera de la tabla: con 100 cuantiles su total
corregido colapsa en los dos sentidos (−100 % y cerca de −75 %).

QDM mejora el KS en el sur (Valdivia 0.072 → 0.046) pero deja el mismo
sesgo medio que EQM.

Causa abierta: la caída observada es consistente con la megasequía, pero
estos datos no distinguen entre una sequía que ERA5 no reproduce y una
inhomogeneidad del registro de las estaciones. Coyhaique (−17 % observado,
+3 % ERA5) pide revisar el registro.

### Clima árido: total corregido según el número de cuantiles (split 70/30)

| Estación | Días húmedos obs | Cuantiles | KS | Sesgo del total | Días húmedos corr |
|---|---|---|---|---|---|
| Arica | 0.32 % | 100 | 0.0032 | −100.0 % | 0.00 % |
| Arica | 0.32 % | 1000 | 0.0016 | −28.3 % | 0.44 % |
| Arica | 0.32 % | 5000 | 0.0016 | −26.3 % | 0.47 % |
| Antofagasta | 0.47 % | 100 | 0.0075 | −75.4 % | 0.79 % |
| Antofagasta | 0.47 % | 1000 | 0.0028 | −7.4 % | 0.71 % |
| Antofagasta | 0.47 % | 5000 | 0.0028 | +12.5 % | 0.71 % |
| La Serena | 5.06 % | 100 | 0.0159 | +21.2 % | 3.87 % |
| La Serena | 5.06 % | 1000 | 0.0136 | +11.3 % | 4.06 % |

### Ventana diaria de ERA5 y día de observación

Correlación diaria observación–ERA5 según la hora UTC en que empieza la
ventana de 24 h (`python scripts/era5_window.py --sweep`):

| Estación | 0 h | 4 h | 8 h | 12 h | 16 h | 20 h | 24 h |
|---|---|---|---|---|---|---|---|
| Arica | 0.051 | 0.056 | 0.062 | 0.064 | 0.069 | 0.067 | 0.064 |
| Antofagasta | 0.243 | 0.243 | 0.369 | 0.479 | 0.469 | 0.388 | 0.351 |
| La Serena | 0.425 | 0.498 | 0.571 | 0.607 | 0.590 | 0.536 | 0.470 |
| Santiago | 0.526 | 0.605 | 0.658 | 0.689 | 0.679 | 0.627 | 0.546 |
| Concepción | 0.489 | 0.581 | 0.663 | 0.718 | 0.717 | 0.674 | 0.603 |
| Valdivia | 0.539 | 0.620 | 0.687 | 0.727 | 0.720 | 0.670 | 0.597 |
| Puerto Montt | 0.480 | 0.557 | 0.618 | 0.660 | 0.651 | 0.600 | 0.524 |
| Coyhaique | 0.442 | 0.513 | 0.563 | 0.587 | 0.569 | 0.515 | 0.439 |
| Punta Arenas | 0.289 | 0.357 | 0.414 | 0.446 | 0.429 | 0.375 | 0.305 |

El máximo está en 12 UTC en ocho de las nueve estaciones (en Arica casi
no llueve y la correlación no informa). El agregado diario por defecto de
la API corta a las 0 h UTC, que es de las peores ventanas. Las métricas
distribucionales cambian poco con la ventana; las que parean día a día
(RMSE, y el KGE aguas abajo) sí dependen de ella.

### Sensibilidad e incertidumbre (Santiago, split 70/30)

- Número de cuantiles: KS 0.027–0.056 con 10; 0.018–0.019 con 100;
  0.011–0.018 desde 250. La colocación de nodos solo importa con 50 o menos.
- Fracción de calibración 0.4–0.8: KS corregido 0.017–0.021.
- Bootstrap de bloques móviles (B = 1000, bloque de 30 días, reajuste por
  réplica), IC 95 %: KS crudo 0.156 [0.142, 0.170]; KS corregido
  0.018 [0.010, 0.030]; sesgo corregido +0.065 mm/d [−0.010, +0.166].

## Lectura para el paper (EMS)

El experimento aporta tres cosas. Primero, **generalización geográfica**:
un solo motor corrige el sesgo distribucional de ERA5 a lo largo de Chile,
y ese sesgo tiene una estructura latitudinal clara (peor en aridez).
Segundo, un **diagnóstico**: el split inverso separa el sesgo estacionario,
que el mapeo de cuantiles corrige, del cambio en la relación
modelo–observación entre períodos, que ni EQM ni QDM corrigen. Tercero, una
**advertencia práctica**: el KS solo no basta para validar en climas
áridos, y el número de cuantiles debe superar el inverso de la fracción de
días húmedos.

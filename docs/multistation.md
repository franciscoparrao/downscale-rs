# Generalización fuera de Santiago: gradiente climático de Chile

Fecha: 2026-06-19. Reproducible con `scripts/experiment_multistation.py`
(vía bindings `downscale_rs`). Observaciones CR2 de 9 estaciones extraídas
de `cr2_prDaily_2018`, ERA5 puntual por estación (Open-Meteo), EQM
multiplicativo con nodos midpoint, split temporal 70/30.

## Motivación

Todos los casos previos eran Quinta Normal (Santiago, mediterráneo). ¿El
motor —y la corrección de sesgo— generaliza a otros climas? Chile ofrece un
gradiente ideal: del desierto de Atacama (hiperárido) a Magallanes
(subpolar), latitud −18° a −53°, de 2 a 1743 mm de lluvia al año.

## Resultados (período de validación)

| Estación | Régimen | lat | mm/año | días húm. | KS crudo | KS corr | sesgo crudo | sesgo corr |
|---|---|---|---|---|---|---|---|---|
| Arica | desierto extremo | −18.4 | 2 | 0.3 % | **0.617** | 0.003 | +0.459 | −0.005 |
| Antofagasta | desierto costero | −23.4 | 5 | 0.5 % | 0.125 | 0.004 | +0.032 | −0.010 |
| La Serena | semiárido | −29.9 | 87 | 5.1 % | 0.031 | 0.016 | +0.043 | +0.036 |
| Santiago | mediterráneo | −33.5 | 284 | 10.0 % | 0.149 | 0.017 | +0.572 | +0.062 |
| Concepción | medit. húmedo | −36.8 | 966 | 27.1 % | 0.013 | 0.028 | −0.413 | +0.440 |
| Valdivia | templado lluvioso | −39.6 | 1743 | 48.4 % | 0.014 | 0.062 | −0.098 | +0.514 |
| Puerto Montt | oceánico lluvioso | −41.4 | 1526 | 57.2 % | 0.086 | 0.056 | +1.991 | +0.634 |
| Coyhaique | patagónico | −45.6 | 1019 | 49.7 % | 0.152 | 0.090 | +1.364 | +0.827 |
| Punta Arenas | subpolar estepario | −53.0 | 375 | 41.0 % | 0.261 | 0.046 | +0.786 | +0.189 |

## Hallazgos

1. **El motor generaliza operacionalmente.** El mismo código corre sin
   cambios sobre los 9 regímenes —de 2 a 1743 mm/año, de 0.3 % a 57 % de
   días húmedos— sin fallos numéricos. Hay un caso degenerado en los
   desiertos, que el KS no detecta (ver hallazgo 5).

2. **El sesgo de ERA5 tiene un gradiente latitudinal nítido.** En los
   desiertos del norte el sesgo es catastrófico: en Arica el KS crudo es
   **0.617** — ERA5 "moja" la hiperaridez de Atacama con llovizna espuria
   donde casi nunca llueve (2 mm/año observados). La corrección lleva el KS
   a 0.003, pero con 100 cuantiles lo hace anulando la lluvia (hallazgo 5).
   El sesgo se atenúa hacia el sur lluvioso: en Concepción y Valdivia
   ERA5 ya reproduce bien la distribución (KS crudo ~0.013).

3. **Donde hay sesgo real, la corrección es dramática.** En las 5 estaciones
   con KS crudo > 0.1 (del desierto al mediterráneo, más los climas
   australes), el KS de validación baja en promedio **81 %**.

4. **El residuo en el sur es un sesgo no estacionario del modelo.** En el
   sur lluvioso el EQM a veces *empeora* levemente el KS (Concepción
   0.013 → 0.028, Valdivia 0.014 → 0.062) y deja un sesgo corregido positivo
   grande (Valdivia +0.51, Puerto Montt +0.63, Coyhaique +0.83). No es falla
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
| Arica | +10.1 % | −29.1 % |
| Antofagasta | +37.3 % | −14.2 % |
| La Serena | +5.0 % | +11.0 % |
| Santiago | −11.4 % | −0.8 % |
| Concepción | −16.4 % | −2.4 % |
| Valdivia | −8.9 % | +0.7 % |
| Puerto Montt | −16.5 % | −4.3 % |
| Coyhaique | −17.4 % | +2.8 % |
| Punta Arenas | −6.7 % | +5.4 % |

### Split inverso 50/50 (EQM y QDM multiplicativos, 100 cuantiles, midpoint)

Sesgo medio relativo a la media observada de validación. "Directo" calibra
en la primera mitad; "inverso", en la segunda.

| Estación | Sentido | KS crudo | KS EQM | KS QDM | Sesgo EQM | Sesgo QDM |
|---|---|---|---|---|---|---|
| La Serena | directo | 0.028 | 0.019 | 0.021 | +26.3 % | +22.7 % |
| La Serena | inverso | 0.075 | 0.024 | 0.025 | −18.8 % | −16.5 % |
| Santiago | directo | 0.147 | 0.022 | 0.014 | +12.4 % | +8.8 % |
| Santiago | inverso | 0.154 | 0.019 | 0.012 | −11.7 % | −8.3 % |
| Concepción | directo | 0.014 | 0.030 | 0.030 | +17.5 % | +17.8 % |
| Concepción | inverso | 0.037 | 0.037 | 0.028 | −16.1 % | −16.3 % |
| Valdivia | directo | 0.012 | 0.075 | 0.048 | +13.5 % | +13.6 % |
| Valdivia | inverso | 0.095 | 0.106 | 0.062 | −12.2 % | −12.0 % |
| Puerto Montt | directo | 0.083 | 0.072 | 0.051 | +16.8 % | +18.2 % |
| Puerto Montt | inverso | 0.155 | 0.099 | 0.044 | −14.7 % | −15.7 % |
| Coyhaique | directo | 0.154 | 0.110 | 0.089 | +38.7 % | +36.7 % |
| Coyhaique | inverso | 0.296 | 0.133 | 0.099 | −28.5 % | −28.0 % |
| Punta Arenas | directo | 0.255 | 0.067 | 0.074 | +11.2 % | +6.8 % |
| Punta Arenas | inverso | 0.393 | 0.105 | 0.085 | −12.3 % | −9.0 % |

Arica y Antofagasta quedan fuera de la tabla: con 100 cuantiles su total
corregido colapsa en los dos sentidos (−100 % y −73 %).

QDM mejora el KS en el sur (Valdivia 0.075 → 0.048) pero deja el mismo
sesgo medio que EQM.

Causa abierta: la caída observada es consistente con la megasequía, pero
estos datos no distinguen entre una sequía que ERA5 no reproduce y una
inhomogeneidad del registro de las estaciones. Coyhaique (−17 % observado,
+3 % ERA5) pide revisar el registro.

### Clima árido: total corregido según el número de cuantiles (split 70/30)

| Estación | Días húmedos obs | Cuantiles | KS | Sesgo del total | Días húmedos corr |
|---|---|---|---|---|---|
| Arica | 0.32 % | 100 | 0.0032 | −100.0 % | 0.00 % |
| Arica | 0.32 % | 1000 | 0.0020 | −30.7 % | 0.42 % |
| Arica | 0.32 % | 5000 | 0.0020 | −25.9 % | 0.48 % |
| Antofagasta | 0.47 % | 100 | 0.0043 | −77.7 % | 0.70 % |
| Antofagasta | 0.47 % | 1000 | 0.0023 | +8.9 % | 0.70 % |
| Antofagasta | 0.47 % | 5000 | 0.0023 | +9.3 % | 0.70 % |
| La Serena | 5.06 % | 100 | 0.0155 | +15.0 % | 4.05 % |
| La Serena | 5.06 % | 1000 | 0.0111 | +8.8 % | 4.28 % |

### Sensibilidad e incertidumbre (Santiago, split 70/30)

- Número de cuantiles: KS 0.028–0.057 con 10; 0.017–0.018 con 100;
  0.012–0.014 desde 250. La colocación de nodos solo importa con 25 o menos.
- Fracción de calibración 0.4–0.8: KS corregido 0.017–0.022.
- Bootstrap de bloques móviles (B = 1000, bloque de 30 días, reajuste por
  réplica), IC 95 %: KS crudo 0.149 [0.137, 0.163]; KS corregido
  0.017 [0.010, 0.029]; sesgo corregido +0.062 mm/d [−0.018, +0.165].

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

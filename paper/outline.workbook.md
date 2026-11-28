# Workbook — outline completo · paper EMS de downscale-rs

> Este archivo NO es el manuscrito. Contiene andamiaje generado por IA (marcado).
> El manuscrito (prosa del autor) vivirá en: `paper/main.tex` (aún no existe).
> Fecha: 2026-11-26. Fuentes: `docs/*.md`, `CLAUDE.md` del proyecto,
> `~/vault/journals/ems/{outline,review-calibration,notes}.md` y el caso real
> `~/vault/journals/ems/rebuttals/2026-06-11_surtgis_R2_*`.
> Todas las cifras de abajo vienen de `docs/` y deben pasar por `/paper-numbers`
> antes de entrar al manuscrito.

## 0. Tesis y posicionamiento

**Riesgo número uno** (calibración EMS + reviewer hostil de SurtGIS: "incremental
engineering"): que el paper se lea como "quantile mapping reescrito en Rust".
Un paper cuyo aporte es solo velocidad recibe esa objeción.

**Tesis propuesta** (una oración, para que el autor la reescriba):
la corrección de sesgo se trata como un método cerrado, pero implementaciones
de "el mismo" método entregan resultados distintos, y un motor determinista,
sin dependencias y verificado contra referencias permite separar tres cosas que
hoy se confunden: error de implementación, sesgo del modelo y no-estacionariedad
del clima.

**Insights generalizables** (lo que EMS exige; cada uno ya tiene evidencia):

| # | Insight | Evidencia | Doc |
|---|---|---|---|
| I1 | La implementación importa: la CDF por histograma de cmethods no corrige la frecuencia de días húmedos (KS queda en 0.1561 = crudo); xsdba y downscale-rs coinciden (KS 0.018–0.019) y solo difieren por colocación de nodos | paridad Quinta Normal | parity.md |
| I2 | El sesgo del modelo no es estacionario: el residuo tras EQM cambia de signo al invertir el split, porque la observación cambia entre períodos y ERA5 no; ni EQM ni QDM lo corrigen, y el split inverso lo diagnostica (reformulado 2026-11-27, ver 3b) | 9 estaciones, split inverso | multistation.md §Revisión |
| I8 | La alineación del día de observación cambia las métricas puntuales y la conclusión de la comparación de métodos (corr diaria 0.526 con día GMT vs 0.689 con 12–12 UTC) | 9 estaciones, barrido de ventanas | multistation.md, predictors.md |
| I7 | En climas hiperáridos el KS no valida: con 100 cuantiles el EQM anula la lluvia en Arica con KS 0.003; n_quantiles > 1 / fracción de días húmedos | Arica, Antofagasta | multistation.md §Revisión |
| I3 | El sesgo crece al bajar la resolución y hacia climas áridos (KS crudo: ~10 km 0.059 < ERA5 < ~200 km 0.146; IPSL 0.675; Arica 0.617) y el mismo motor los corrige a KS < 0.03 | GCM crudos Pangeo | gcm-validation.md |
| I4 | Un modelo hidrológico calibrado absorbe el sesgo de la forzante (compensación de parámetros): la corrección importa donde no se calibra | 4 cuencas CAMELS-CL | basins.md |
| I5 | Con el día alineado el EQM gana también en RMSE (2.10 vs regresión 2.44 y análogos k=10 2.67); análogos k=1 sinópticos da el mejor KS (0.0039). Reformulado, ver 3b | predictores ERA5 | predictors.md |
| I6 | La corrección univariada no restaura la dependencia entre variables; MBCn sí (corr pr–temp: obs −0.158, MBCn −0.135, QM −0.220, crudo −0.277) | Quinta Normal | multivariate.md |

Recomendación: I1 e I2 son el eje; I3–I6 son evidencia de alcance. Seis insights
con el mismo peso diluyen el paper.

## 1. Scaffold de argumento (por sección)

Formato de cada párrafo: afirmación · evidencia · función · transición.
Longitud objetivo: 9.000–11.000 palabras; SurtGIS llegó a 77 pp y el largo fue
tema en la carta, conviene no repetirlo.

### 1. Introduction (5 párrafos)
- **P1** Afirmación: las salidas de GCM/reanálisis no sirven directo para impacto local; la corrección de sesgo es un paso estándar. Evidencia: citas clásicas (Maraun, Teutschbein & Seibert, Cannon). Función: problema. → P2.
- **P2** Afirmación: el ecosistema de software está concentrado en el stack xarray/dask (xclim/xsdba), más scripts y paquetes sueltos (cmethods, qmap, MBC en R). Evidencia: citas de software. Función: estado del arte en software, no en métodos. → P3.
- **P3** Afirmación: tres vacíos concretos: (a) nadie verifica que dos implementaciones del mismo método coincidan; (b) el costo y las dependencias limitan el uso por lotes, embebido o en navegador; (c) no hay contrato explícito con los modelos de impacto. Evidencia: I1 como gancho (una cifra). Función: gap. → P4.
- **P4** Afirmación: presentamos downscale-rs; núcleo Rust sin dependencias, cuatro superficies (biblioteca, CLI, Python, WASM), métodos de v0.1/v0.2. Función: contribución de software. → P5.
- **P5** Afirmación: contribuciones numeradas (3–4): motor + verificación de paridad; evaluación en gradiente climático y GCM; cadena hasta hidrología; hallazgos I1 e I2. Función: mapa del paper.
- Ojo: aquí NO va I4–I6 en detalle. Frontera background/aporte: QM, QDM, MBCn, Schaake, análogos son de otros; lo propio es la implementación, la verificación y los hallazgos.

### 2. Background and related software (3–4 párrafos + Tabla 1)
- **P1** Familias de métodos y qué preserva cada una (distribución, tendencia, dependencia). Evidencia: citas primarias — pasan por `/paper-fidelity` (Cannon 2015 QDM, Cannon 2018 MBCn, Clark 2004 Schaake, Themeßl 2012).
- **P2** Software existente y su decisión de diseño (xsdba: xarray/dask, grupos temporales; cmethods: NumPy, CDF binned; R: qmap, MBC). Función: justificar la comparación. Tabla 1.
- **P3** Por qué importa la reproducibilidad numérica entre herramientas (literatura de reproducibilidad de software científico). Función: preparar I1.
- **Tabla 1**: herramienta × métodos × lenguaje × dependencias × superficies × determinismo × licencia.

### 3. Design and implementation (6–7 párrafos + Fig. 1)
- **P1** Objetivos de diseño explícitos (EMS criterio 1): determinista, núcleo sin I/O, batch, multi-target.
- **P2** Arquitectura: core (solo `thiserror`) + CLI + PyO3 + WASM (~74 KB). Fig. 1.
- **P3** Métodos de sesgo: EQM (cuantil tipo 7, `NodePlacement`), paramétrico (gamma mixta con masa en cero, MLE Thom+Newton), delta, umbral húmedo, QDM y QDM por ventanas.
- **P4** Multivariado: Schaake shuffle, MBCn (PRNG PCG y álgebra propios, determinista por seed).
- **P5** Downscaling: análogos con k-d tree exacto, regresión OLS.
- **P6** Grillas (`correct_grid`, celda a celda, máscara) y contrato de forzantes hacia rainflow (`ForcingSet`, promedio areal).
- **P7** Ingeniería (EMS criterio 6): tests unitarios/integración/property, CI (fmt, clippy, test, Python, WASM), licencia MIT/Apache, funciones especiales verificadas contra SciPy.
- Decisiones a justificar una por una (EMS criterio 3): por qué sin dependencias, por qué nodos configurables, por qué k-d tree exacto y no aproximado.

### 4. Verification (3 párrafos + Tabla 2, Fig. 2)
- **P1** Paridad EQM: Rust ≡ réplica NumPy (Δmax 5e-4 = redondeo CSV); Rust ≈ xsdba (KS 0.0186 vs 0.0183, P99 |Δ| ≤ 0.31 mm, causa: nodos; con nodos midpoint, máx 0.085 mm).
- **P2** Paridad paramétrica vs SciPy (normal 1e-8, gamma 7e-11); QDM vs xsdba (coinciden dentro de 0.10 mm, mismo KS 0.0139).
- **P3** I1: cmethods diverge y por qué (mecanismo, no solo la cifra). Tono: limitación documentada y reproducible, no ataque.
- **Tabla 2**: método × referencia × diferencia máxima × causa de la diferencia.
- **Fig. 2**: CDF de la cola o Q–Q de las tres implementaciones contra obs.

### 5. Evaluation (subsecciones cortas; es el cuerpo del paper)
- **5.1 Caso base Quinta Normal**: KS 0.156 → 0.019, sesgo 0.572 → 0.065 mm/d, RMSE −22.3 %; residuo P95 +1.5 mm (primer indicio de I2). Aquí va el barrido de ventanas diarias (I8).
- **5.2 Gradiente climático, 9 estaciones**: generaliza sin cambios; reducción media de KS 83 % donde KS crudo > 0.1; split inverso (I2) y colapso en hiperáridos (I7). Fig. 3.
- **5.3 GCM CMIP6**: 4 HighResMIP + 3 crudos Pangeo; metodología distribucional (no se parea día a día); llovizna universal 14–25 % vs 10 %; todos a KS < 0.03 (I3). Fig. 4.
- **5.4 Familias de métodos y predictores**: tabla RMSE/KS (I5). Tabla 3.
- **5.5 Multivariado**: I6. Fig. 5 o tabla.
- **5.6 Grilla**: sesgo areal +115 → −2 mm/año, mapa de 3 paneles. Fig. 6.
- **5.7 Cadena a hidrología**: 4 cuencas, GR4J y HBV; KGE mejora en una, neutro en una, empeora en las dos nivales (I4). Tabla 4.
- Cada subsección: una pregunta, un resultado, una frase de qué enseña. Sin narrar el orden en que se hicieron los experimentos.

### 6. Performance (2–3 párrafos + Tabla 5 o Fig. 7)
- **P1** Setup: hardware, versiones, **configuración de hilos de cada herramienta** (lección directa de SurtGIS R1, comentario 1.2: fairness).
- **P2** EQM 1.5 ms vs cmethods 16.8 ms (11×, algoritmo a algoritmo) vs xsdba 233 ms (156×, incluye overhead xarray/dask); QDM 1.9 vs 240 ms; k-d tree ~4×.
- **P3** Lectura honesta: el 156× es overhead del stack en una serie puntual, no del algoritmo; qué pasa al escalar (ver vacío G2).

### 7. Discussion (4 párrafos)
- **P1** I1 generalizado: qué debería reportar cualquier herramienta de corrección de sesgo (nodos, estimador de CDF, tratamiento de ceros).
- **P2** I2 generalizado: cómo distinguir sesgo de no-estacionariedad en la práctica; implicancia para elegir EQM vs QDM.
- **P3** Cuándo importa la corrección para el modelador de impacto (I4).
- **P4** Limitaciones: solo Chile; precipitación domina; sin NetCDF nativo; un autor; adopción inicial; sin análisis de incertidumbre (según se cierre G1).

### 8. Conclusions · Software and data availability · Declaración de IA
- Disponibilidad: repo, versión, DOI Zenodo, licencia, cómo reproducir cada tabla (`scripts/`).
- Declaración de IA: con `/paper-prose disclose` al cierre. Filiación y funding: `/firma-postdoc` si el paper cuenta para el postdoc DICYT.

## 2. Plan de figuras y tablas

| Ítem | Contenido | Fuente | Estado |
|---|---|---|---|
| Fig. 1 | Arquitectura: core → 4 superficies → rainflow | diagrama nuevo | por hacer |
| Fig. 2 | Paridad: cola de la distribución, 3 implementaciones vs obs | `scripts/parity_quinta_normal.py` | datos listos |
| Fig. 3 | 9 estaciones: KS crudo vs corregido por latitud | `scripts/experiment_multistation.py` | datos listos |
| Fig. 4 | GCM: fracción de días húmedos y KS, crudo vs corregido, por resolución | `experiment_gcm.py`, `experiment_gcm_raw.py` | datos listos |
| Fig. 5 | Dependencia pr–temp: obs, crudo, QM, MBCn | `experiment_mbcn.py` | datos listos |
| Fig. 6 | Grilla, 3 paneles | `site/grid_correction.png` | rehacer con estilo de journal |
| Fig. 7 | Rendimiento (escala log) | `benchmark_vs_python.py`, criterion | datos listos |
| Tabla 1 | Comparación de software | nueva | por hacer |
| Tabla 2 | Paridad por método | parity.md | lista |
| Tabla 3 | Familias × predictores | predictors.md | lista |
| Tabla 4 | Cuencas: KS forzante y KGE | basins.md | lista |
| Tabla 5 | Tiempos | performance.md | lista |

La demo WASM va como una frase y un enlace, no como figura.

## 3. Vacíos que un reviewer de EMS va a marcar

Ordenados por riesgo. "Probable" = juicio a partir de la calibración y del caso SurtGIS.

- **G1 — Sin análisis de sensibilidad/incertidumbre** (crítica frecuente listada en la calibración; muy probable que la pidan). Falta: sensibilidad al número de cuantiles, a la colocación de nodos y al punto de corte del split; intervalos bootstrap para KS. Costo: un script, horas.
- **G2 — Benchmark solo en una serie puntual** (probable). El 156× no dice nada de grillas grandes, donde dask sí paraleliza. Falta: escalamiento por número de celdas, con hilos declarados, `correct_grid` vs xsdba.
- **G3 — Adopción y release** (casi seguro: EMS lo exige para software papers). Hoy no hay tag, DOI, PyPI ni crates.io. El release v0.1.0 + Zenodo es prerrequisito del envío, no una alternativa al paper.
- **G4 — Alternativas en R ausentes** (probable): `qmap` y `MBC` (el MBCn de referencia es de Cannon, en R). Una paridad MBCn vs `MBC` cerraría la única familia sin validación externa.
- **G5 — Todo es Chile** (probable). Mitigación barata: el gradiente de 9 climas ya cubre desierto a subpolar; decirlo así. Mitigación cara: 2–3 estaciones fuera de Chile (GHCN-D).
- **G6 — Solo precipitación en casi todo** (tan probable como no). Temperatura aparece en MBCn y cuencas nivales; quizá baste con hacerlo visible.
- **G7 — Validación split-sample única** frente a la no-estacionariedad que el propio paper destaca: un split inverso (calibrar en el período seco) reforzaría I2 con poco costo.

## 3b. Resultados de robustez (2026-11-27, ERA5 en ventana 12–12 UTC)

Las cifras vigentes están en `docs/` (regeneradas) y en `paper/results/*.csv`.
Reproducir: `cargo run --release -p downscale-core --example paper_sensitivity`
y los scripts de `scripts/`.

**Día de observación (nuevo, va a Methods y a Discussion)**
- Las estaciones reportan el día de 12 a 12 UTC. ERA5 se suma desde el horario en esa ventana (`scripts/era5_window.py`). Correlación diaria obs–ERA5 en Santiago: 0.689 (12–12 UTC), 0.605 (día local), 0.526 (día GMT). Máximo en 12 UTC en 8 de 9 estaciones.
- Efecto: KS casi igual; RMSE crudo 3.73 → 2.70 y RMSE del EQM 3.07 → 2.10 (−22.3 % sobre el crudo).

**G1 — sensibilidad e incertidumbre (Quinta Normal, EQM mult, split 70/30)**
- Cuantiles: KS 0.027–0.056 con 10; 0.018–0.019 con 100; 0.011–0.018 desde 250.
- Fracción de calibración 0.4–0.8: KS corregido 0.017–0.021.
- Bootstrap de bloques (B = 1000, 30 d): KS crudo 0.156 [0.142, 0.170]; KS corregido 0.018 [0.010, 0.030]; sesgo corregido +0.065 mm/d [−0.010, +0.166], no se distingue de cero.

**G7 — split inverso 50/50, 9 estaciones**
- El sesgo residual del EQM cambia de signo al invertir el sentido: Santiago +12.2 % / −12.3 %; Concepción +18.3 / −16.7; Valdivia +12.6 / −11.8; Puerto Montt +17.2 / −14.8; Coyhaique +37.5 / −28.1; Punta Arenas +10.3 / −11.8; La Serena +35.4 / −24.6.
- La observación cae 9–17 % entre períodos (split 70/30) y ERA5 menos de ±5 %: el sesgo del modelo no es estacionario. QDM deja el mismo sesgo medio; solo mejora el KS en el sur (Valdivia 0.072 → 0.046).
- Mismo mecanismo en los GCM: obs −7.9 %; MRI −2.3 % → residuo positivo; EC-Earth, MPI y CMCC −10 a −13 % → residuo negativo (`gcm-validation.md`).
- Causa abierta: megasequía que ERA5 no reproduce o inhomogeneidad de las estaciones (revisar Coyhaique).

**Climas hiperáridos**
- Arica (0.32 % de días húmedos): con 100 cuantiles el total corregido es −100 % y el KS 0.003; con 1000, −28 %. Antofagasta: −75 % con 100, −7 % con 1000.

**Cambios en afirmaciones previas (afectan el outline)**
- **I5 cambia.** Con el día alineado el EQM tiene el mejor RMSE de la tabla (2.10), bajo la regresión (2.39–2.44) y los análogos k=10 (2.67). "La regresión gana en RMSE" era un efecto de la desalineación. Sigue en pie que análogos k=1 con predictores sinópticos da el mejor KS (0.0039).
- **I6 se mantiene**: corr pr–temp obs −0.158, MBCn −0.135, QM −0.220, crudo −0.277.
- **Paridad QDM**: rust y xsdba coinciden dentro de 0.10 mm con el mismo KS (0.0139). La cifra antigua (xsdba 0.0301 vs rust 0.0147) no se reproduce y quedó retirada; en la sección 4 del outline no va "nuestro estimador reproduce mejor".
- **I8 (nuevo, candidato a eje)**: la alineación del día cambia la conclusión de una comparación de métodos. Es generalizable a cualquier evaluación día a día de reanálisis contra estaciones.

**Cadena a hidrología (regenerada 2026-11-28)**
- CR2MET también calza con la ventana 12–12 UTC (correlación con ERA5 0.92–0.93 contra 0.73 con corte a 0 h en las pluviales).
- KGE de validación (CR2MET / ERA5 cruda / ERA5 corregida): Itata 0.767 / 0.817 / 0.812; Perquilauquén 0.842 / 0.804 / 0.848; Las Ramadas 0.433 / 0.344 / 0.302; Choapa 0.553 / 0.758 / 0.645.
- **I4 se refuerza y pierde un matiz**: la corrección ayuda en una cuenca de cuatro, es neutra en una y empeora en las dos nivales. Ya no vale "mejora en dos".
- Las pluviales casi no cambian con la ventana (GR4J absorbe 12 h); las nivales cambian hasta 0.09 y también con la versión de rainflow. Presentar las nivales con esa cautela o dejarlas en material suplementario.

## 4. Bitácora de footprint

- spec: sí (este outline completo, 2026-11-26)
- reference: no
- diagnose: 0 iteraciones
- edición de lenguaje modelo: ninguna

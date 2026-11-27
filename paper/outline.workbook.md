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
| I1 | La implementación importa: la CDF por histograma de cmethods no corrige la frecuencia de días húmedos (KS queda en 0.1486 = crudo); xsdba y downscale-rs coinciden (KS 0.0179) y solo difieren por colocación de nodos | paridad Quinta Normal | parity.md |
| I2 | El sesgo del modelo no es estacionario: el residuo tras EQM cambia de signo al invertir el split, porque la observación cambia entre períodos y ERA5 no; ni EQM ni QDM lo corrigen, y el split inverso lo diagnostica (reformulado 2026-11-27, ver 3b) | 9 estaciones, split inverso | multistation.md §Revisión |
| I7 | En climas hiperáridos el KS no valida: con 100 cuantiles el EQM anula la lluvia en Arica con KS 0.003; n_quantiles > 1 / fracción de días húmedos | Arica, Antofagasta | multistation.md §Revisión |
| I3 | El sesgo crece al bajar la resolución y hacia climas áridos (KS crudo: ~10 km 0.059 < ERA5 < ~200 km 0.146; IPSL 0.675; Arica 0.617) y el mismo motor los corrige a KS < 0.03 | GCM crudos Pangeo | gcm-validation.md |
| I4 | Un modelo hidrológico calibrado absorbe el sesgo de la forzante (compensación de parámetros): la corrección importa donde no se calibra | 4 cuencas CAMELS-CL | basins.md |
| I5 | Trade-off RMSE ↔ distribución entre familias (regresión RMSE 3.03 con KS 0.54; análogos k=1 KS 0.0058) | predictores ERA5 | predictors.md |
| I6 | La corrección univariada no restaura la dependencia entre variables; MBCn sí (corr pr–temp: obs −0.158, MBCn −0.175, QM −0.214, crudo −0.269) | Quinta Normal | multivariate.md |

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
- **P1** Paridad EQM: Rust ≡ réplica NumPy (Δmax 5e-4 = redondeo CSV); Rust ≈ xsdba (KS idéntico 0.0179, P99 |Δ| ≤ 0.28 mm, causa: nodos).
- **P2** Paridad paramétrica vs SciPy (normal 1e-8, gamma 7e-11); QDM vs xsdba (difiere el estimador de p; KS 0.0147 vs 0.0301).
- **P3** I1: cmethods diverge y por qué (mecanismo, no solo la cifra). Tono: limitación documentada y reproducible, no ataque.
- **Tabla 2**: método × referencia × diferencia máxima × causa de la diferencia.
- **Fig. 2**: CDF de la cola o Q–Q de las tres implementaciones contra obs.

### 5. Evaluation (subsecciones cortas; es el cuerpo del paper)
- **5.1 Caso base Quinta Normal**: KS 0.149 → 0.018, sesgo 0.572 → 0.052 mm/d, RMSE −17.8 %; residuo P95 +2.0 mm no es llovizna sino no-estacionariedad (primer indicio de I2).
- **5.2 Gradiente climático, 9 estaciones**: generaliza sin cambios; reducción media de KS 81 % donde KS crudo > 0.1; empeora levemente en el sur lluvioso (I2). Fig. 3.
- **5.3 GCM CMIP6**: 4 HighResMIP + 3 crudos Pangeo; metodología distribucional (no se parea día a día); llovizna universal 14–25 % vs 10 %; todos a KS < 0.03 (I3). Fig. 4.
- **5.4 Familias de métodos y predictores**: tabla RMSE/KS (I5). Tabla 3.
- **5.5 Multivariado**: I6. Fig. 5 o tabla.
- **5.6 Grilla**: sesgo areal +115 → −2 mm/año, mapa de 3 paneles. Fig. 6.
- **5.7 Cadena a hidrología**: 4 cuencas, GR4J y HBV; KGE mejora en dos, neutro en dos (I4). Tabla 4.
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

## 3b. Resultados de G1 y G7 (2026-11-26)

Reproducir: `cargo run --release -p downscale-core --example paper_sensitivity`.
Salidas en `paper/results/*.csv`. Determinista (semilla fija).

**G1 — sensibilidad e incertidumbre (Quinta Normal, EQM mult, split 70/30)**
- Cuantiles: KS 0.028–0.057 con 10; 0.017–0.018 con 100; 0.012–0.014 desde 250. El resultado es estable desde 100 cuantiles. La colocación de nodos solo importa con pocos cuantiles (≤ 25).
- Fracción de calibración 0.4–0.8: KS corregido 0.017–0.022; KS crudo 0.147–0.151. La conclusión no depende del punto de corte.
- Bootstrap de bloques (B = 1000, bloque 30 d, reajuste por réplica): KS crudo 0.149 [0.137, 0.163]; KS corregido 0.017 [0.010, 0.029]; reducción 0.132 [0.118, 0.144]. Sesgo corregido +0.062 mm/d [−0.018, +0.165]: **no se distingue de cero**.

**G7 — split inverso 50/50, 9 estaciones**
- El sesgo residual del EQM cambia de signo al invertir el sentido, con magnitud similar: Santiago +12.4 % / −11.7 %; Concepción +17.5 / −16.1; Valdivia +13.5 / −12.2; Puerto Montt +16.8 / −14.7; Coyhaique +38.7 / −28.5; Punta Arenas +11.2 / −12.3; La Serena +26.3 / −18.8. Un sesgo estructural del método no sería antisimétrico: el residuo viene de un cambio entre períodos.
- **Corrige I2**: en el sur la observación cae 13–23 % entre mitades y ERA5 cambia menos de ±4 %. El residuo no es "el clima cambió y EQM no lo sigue", sino que **ERA5 no reproduce el cambio observado**: el sesgo del modelo no es estacionario. En el split 70/30 pasa lo mismo (Santiago: obs −11.4 %, ERA5 −0.8 %).
- **QDM no lo arregla**: su sesgo residual es casi igual al de EQM (Santiago +8.8 / −8.3; Coyhaique +36.7 / −28.0). QDM preserva la señal de cambio del modelo, y esa señal es justo lo que está mal. La frase "motiva QDM" de `docs/multistation.md` no se sostiene con estos datos. QDM sí baja el KS en el sur (Valdivia 0.075 → 0.048).
- Causa abierta: megasequía no capturada por ERA5 o inhomogeneidad de las estaciones (Coyhaique −23 % obs vs +1 % ERA5 pide revisar el registro).

**Hallazgo nuevo — climas hiperáridos y resolución de cuantiles**
- Arica (0.32 % de días húmedos): con 100 cuantiles el total corregido es −100 % (queda en cero) y el KS es 0.003. Con 1000 cuantiles, −31 %. Antofagasta: −78 % con 100, +9 % con 1000.
- El KS no detecta el colapso porque casi todo son ceros. `docs/multistation.md` reporta a Arica como éxito por KS; hay que corregirlo. Regla práctica para el paper: se necesitan más cuantiles que 1 / (fracción de días húmedos).

**Inconsistencia de datos**
- KS crudo 0.1494 aquí vs 0.1486 en `docs/parity.md`. Hay dos descargas de ERA5 para Quinta Normal: `data/era5_quinta_normal_pr.csv` (día en hora de Santiago) y `data/stations/quinta_normal_era5.csv` (día GMT). Verificado: difieren en 4.076 de 24.905 días, con el mismo total.
- **Decisión (2026-11-27): la oficial es la de día GMT.** Pendiente: migrar `parity_quinta_normal.py`, `experiment_predictors.py`, `experiment_gcm.py`, `experiment_gcm_raw.py` y `experiment_mbcn.py` (este también usa tmean en día local) y regenerar las cifras de `parity.md`, `predictors.md`, `gcm-validation.md` y `multivariate.md`. Bloqueado hasta tener un entorno Python con los bindings.
- `gcm-validation.md` también atribuye su residuo a la megasequía; no se volvió a probar con GCM.

## 4. Bitácora de footprint

- spec: sí (este outline completo, 2026-11-26)
- reference: no
- diagnose: 0 iteraciones
- edición de lenguaje modelo: ninguna

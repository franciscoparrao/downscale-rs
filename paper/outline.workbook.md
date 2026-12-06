# Workbook — outline completo · paper EMS de downscale-rs

> Este archivo NO es el manuscrito. Contiene andamiaje generado por IA (marcado).
> El manuscrito (prosa del autor) vivirá en: `paper/main.tex` (aún no existe).
> Versión del 2026-11-30 (reemplaza las del 26 y 27 de noviembre). Fuentes:
> `docs/*.md`, `paper/results/*.csv`, `CLAUDE.md` del proyecto,
> `~/vault/journals/ems/{outline,review-calibration,notes}.md` y el caso real
> `~/vault/journals/ems/rebuttals/2026-06-11_surtgis_R2_*`.
> Todas las cifras vienen de `docs/` y deben pasar por `/paper-numbers` antes
> de entrar al manuscrito.

## 0. Tesis y posicionamiento

**Riesgo número uno** (calibración EMS + reviewer hostil de SurtGIS: "incremental
engineering"): que el paper se lea como "quantile mapping reescrito en Rust".
El benchmark de grilla confirma que la velocidad sola no sostiene el paper:
la ventaja real a escala es ~3.5×, no 150×.

**Tesis propuesta** (una oración, para que el autor la reescriba):
buena parte de lo que se reporta como limitación de un método de corrección
de sesgo es en realidad un problema de implementación o de datos, y un motor
determinista y verificado, con un diagnóstico simple (el split inverso),
permite separarlos.

**Evidencia de la tesis: cuatro conclusiones que cambiaron al arreglar datos o
implementación** (todas ocurrieron en este proyecto y son reproducibles):

| Conclusión inicial | Causa real | Conclusión corregida |
|---|---|---|
| "cmethods y xsdba hacen lo mismo" | CDF por histograma en cmethods | cmethods no corrige días húmedos (KS 0.147 = crudo) |
| "La regresión gana en RMSE al EQM" | día de ERA5 cortado a 0 h UTC; el de la estación va de 12 a 12 UTC | análogos k=10, regresión y EQM empatan en RMSE (1.93–1.97); solo el EQM mantiene la distribución |
| "El EQM deja un sesgo no estacionario (megasequía), hace falta QDM" | quiebre de ERA5 en 1979 y salto de la estación Coyhaique ~1970 | con 1979–2018 el residuo cae de ±11–36 % a ±6 % en 6 de 7 estaciones; QDM no era la solución |
| "ERA5 vía API" | la API mezcla modelos si no se fija `models=era5` | IFS desde 2017 (438 vs 558 mm en 2017); temperatura de otro modelo |

**Insights generalizables** (estado al 2026-11-30):

| # | Insight | Evidencia | Doc |
|---|---|---|---|
| I1 | La implementación importa: cmethods no corrige la frecuencia de días húmedos; xsdba y downscale-rs coinciden (P99 0.073 mm con nodos midpoint) | paridad Quinta Normal | parity.md |
| I2 | El split inverso es un control de calidad: un residuo antisimétrico delata un cambio en la relación modelo–observación; aquí reveló un quiebre del reanálisis y una inhomogeneidad de estación, sin metadatos | 9 estaciones, 1950–2018 vs 1979–2018 | multistation.md |
| I3 | La alineación del día de observación cambia las métricas puntuales y la conclusión de una comparación de métodos (Santiago 1979–2018: corr. diaria 0.617 con el agregado de la API vs 0.845 con 12–12 UTC; la regresión le gana al EQM en RMSE con el primero, 3.07 vs 3.66, y empatan con el segundo) | 9 estaciones + 4 cuencas CR2MET | multistation.md, predictors.md, basins.md |
| I4 | En climas hiperáridos el KS no valida: con 100 cuantiles el EQM anula la lluvia de Arica con KS 0.003 | Arica, Antofagasta | multistation.md |
| I5 | Un modelo hidrológico calibrado absorbe el sesgo de la forzante: corregir no mejora el KGE de forma sistemática (ayuda en 2 de 4, neutra en 1, empeora en 1) | 4 cuencas CAMELS-CL | basins.md |
| I6 | Los GCM crudos tienen sesgos de monto de hasta 3.7× y exceso de días húmedos; el KS no ve el de monto; el motor los corrige a KS ≤ 0.028; un servicio de datos puede venir ya corregido (Open-Meteo lo hace por defecto). Retirado: "el sesgo baja con la resolución" | 4 + 3 GCM | gcm-validation.md |
| I7 | Entre familias, solo el EQM da a la vez error puntual bajo y buena distribución; análogos k=1 da la mejor distribución (KS 0.006) | predictores ERA5 | predictors.md |
| I8 | MBCn acerca la dependencia pr–temp a la observada (obs −0.157; MBCn −0.174; QM −0.181; crudo −0.231), con ventaja modesta; la forma de dos muestras impone el clima de calibración (pr 1.043 vs 0.655 observado) | Quinta Normal | multivariate.md |

Recomendación: I1, I2 e I3 son el eje (los tres son "la conclusión cambia si
no controlas X"). I4–I8 son evidencia de alcance. Ocho con el mismo peso
diluyen el paper.

## 1. Scaffold de argumento (por sección)

Formato de cada párrafo: afirmación · evidencia · función · transición.
Longitud objetivo: 9.000–11.000 palabras; SurtGIS llegó a 77 pp y el largo fue
tema en la carta.

### 1. Introduction (5 párrafos)
- **P1** Afirmación: las salidas de GCM/reanálisis no sirven directo para impacto local; la corrección de sesgo es un paso estándar. Evidencia: citas clásicas (Maraun, Teutschbein & Seibert, Cannon). Función: problema. → P2.
- **P2** Afirmación: el ecosistema de software está concentrado en el stack xarray/dask (xclim/xsdba), más paquetes sueltos (cmethods, qmap y MBC en R). Función: estado del arte en software. → P3.
- **P3** Afirmación: tres vacíos: (a) nadie verifica que dos implementaciones del mismo método coincidan; (b) las evaluaciones rara vez controlan la alineación del día ni la homogeneidad del modelo de referencia; (c) no hay contrato explícito con los modelos de impacto. Evidencia: un ejemplo de la tabla de la sección 0 como gancho. Función: gap. → P4.
- **P4** Afirmación: presentamos downscale-rs; núcleo Rust sin dependencias, cuatro superficies, métodos y diagnósticos. Función: contribución de software. → P5.
- **P5** Contribuciones numeradas (3–4): motor + verificación de paridad; diagnósticos (split inverso, barrido de ventana); evaluación en gradiente climático, GCM y cadena a hidrología.
- Frontera background/aporte: QM, QDM, MBCn, Schaake, análogos son de otros; lo propio es la implementación, la verificación, los diagnósticos y los hallazgos.

### 2. Background and related software (3–4 párrafos + Tabla 1)
- **P1** Familias de métodos y qué preserva cada una. Citas primarias por `/paper-fidelity` (Cannon 2015 QDM, Cannon 2018 MBCn, Clark 2004 Schaake, Themeßl 2012).
- **P2** Software existente y su decisión de diseño (xsdba: xarray/dask; cmethods: NumPy, CDF binned; R: qmap, MBC). Tabla 1.
- **P3** Reproducibilidad numérica entre herramientas y calidad de datos de referencia (homogeneidad de reanálisis, día de observación). Función: preparar I1–I3.
- **Tabla 1**: herramienta × métodos × lenguaje × dependencias × superficies × determinismo × licencia.

### 3. Design and implementation (6–7 párrafos + Fig. 1)
- **P1** Objetivos de diseño explícitos (EMS criterio 1): determinista, núcleo sin I/O, batch, multi-target.
- **P2** Arquitectura: core (solo `thiserror`) + CLI + PyO3 + WASM (~74 KB). Fig. 1.
- **P3** Métodos de sesgo: EQM (cuantil tipo 7, `NodePlacement`), paramétrico (gamma mixta con masa en cero), delta, umbral húmedo, QDM y QDM por ventanas.
- **P4** Multivariado: Schaake shuffle y MBCn en dos formas: `mbcn_projection` (tres muestras, QDM, conserva la señal de cambio; es la de Cannon 2018) y `mbcn` (dos muestras). Declarar las dos diferencias con la referencia: nodos de cuantiles y tratamiento de ceros.
- **P5** Downscaling: análogos con k-d tree exacto, regresión OLS.
- **P6** Grillas (`correct_grid`, celda a celda, un hilo) y contrato de forzantes hacia rainflow.
- **P7** Ingeniería (EMS criterio 6): tests unitarios/integración/property, CI, licencia MIT/Apache, release v0.1.0, funciones especiales verificadas contra SciPy.

### 4. Verification (3–4 párrafos + Tabla 2, Fig. 2)
- **P1** Paridad EQM: Rust ≡ réplica NumPy (Δmax 5e-4); Rust ≈ xsdba (endpoints P99 0.43 mm, máx 0.90; midpoint P99 0.073, máx 0.43; KS 0.011 vs 0.008).
- **P2** Paridad paramétrica vs SciPy (normal 1e-8, gamma 7e-11); QDM vs xsdba (máx 0.25 mm; KS 0.017 vs 0.021).
- **P3** MBCn de tres muestras vs xsdba.MBCn: medias de la proyección casi idénticas (pr 0.795 vs 0.791 mm/d; temp 14.53 vs 14.54 °C); Pearson a 0.006 y 0.032 del observado.
- **P4** I1: cmethods diverge y por qué (mecanismo). Tono: limitación documentada y reproducible, no ataque.
- **Tabla 2**: método × referencia × diferencia × causa.

### 5. Data and diagnostics (sección nueva; aquí vive el eje I2–I3)
- **5.1 Día de observación**: barrido de ventanas en 9 estaciones y 4 cuencas; máximo en 12 UTC. Fig. 3.
- **5.2 Modelo de la API**: `models=era5`; qué entrega el default.
- **5.3 Split inverso**: definición; tabla 1950–2018 vs 1979–2018; razón obs/ERA5 por período; Coyhaique. Fig. 4.
- Sin narrar el orden en que se descubrió: presentar el diagnóstico y lo que encuentra.

### 6. Evaluation (1979–2018)
- **6.1 Caso base Quinta Normal**: KS 0.148 → 0.008–0.011, sesgo +0.592 → +0.035 mm/d, RMSE −27 %; sensibilidad a cuantiles y a la fracción de calibración; bootstrap.
- **6.2 Gradiente climático, 9 estaciones**: mejora el KS en las 9; reducción media 91 % donde KS crudo > 0.1; hiperáridos (I4). Fig. 5.
- **6.3 GCM CMIP6**: 4 HighResMIP + 3 crudos; metodología distribucional; todos a KS < 0.03 (I6). Fig. 6.
- **6.4 Familias de métodos y predictores**: tabla RMSE/KS (I7). Tabla 3.
- **6.5 Multivariado**: I8, con su alcance.
- **6.6 Grilla**: sesgo areal +115 → −2 mm/año, mapa de 3 paneles. Fig. 7.
- **6.7 Cadena a hidrología**: I5; pluviales como resultado firme, nivales como exploratorio. Tabla 4.

### 7. Performance (2–3 párrafos + Tabla 5)
- **P1** Setup: hardware, versiones, hilos de cada herramienta (lección de SurtGIS R1).
- **P2** Una serie: 1.5 ms vs cmethods 16.8 ms (11×) vs xsdba 233 ms (156×); es costo fijo de xarray.
- **P3** Grilla: 3.3–3.6× desde cientos de celdas, un hilo contra cuatro; dask no acelera a xsdba en memoria. Límites: no se probó fuera de memoria; `correct_grid` no está paralelizado.
- Repetir en máquina dedicada antes del envío (se midió en un portátil con carga).

### 8. Discussion (4 párrafos)
- **P1** I1 generalizado: qué debería reportar cualquier herramienta (nodos, estimador de CDF, tratamiento de ceros).
- **P2** I2–I3 generalizados: lista corta de controles antes de evaluar una corrección (ventana diaria, modelo, homogeneidad, split inverso).
- **P3** Cuándo importa la corrección para el modelador de impacto (I5).
- **P4** Limitaciones: solo Chile; precipitación domina; sin NetCDF nativo; grillas en un hilo; un autor; adopción inicial.

### 9. Conclusions · Software and data availability · Declaración de IA
- Disponibilidad: repo, v0.1.0, DOI Zenodo (pendiente), licencia, cómo reproducir cada tabla (`scripts/`).
- Funding: FIU Frontera 137139 (string literal ANID). Declaración de IA con `/paper-prose disclose`.

## 2. Plan de figuras y tablas

Figuras en `paper/figures/` (matplotlib, estilo Elsevier); salidas en
`paper/figures/out/`. Ver `paper/figures/README.md`.

| Ítem | Contenido | Script | Estado |
|---|---|---|---|
| Fig. 1 | Arquitectura: entradas → core → 4 interfaces → rainflow; capa de verificación | `fig01_architecture.py` (SVG → PDF) | **hecha** |
| Fig. 2 | Paridad: CDF baja (días secos) y Q–Q de la cola, 3 implementaciones | `fig02_parity.py` | **hecha** |
| Fig. 3 | Correlación diaria según hora de inicio de la ventana, 8 estaciones | `fig03_window.py` | **hecha** |
| Fig. 4 | Split inverso: residuo por estación, 1950–2018 vs 1979–2018; razón obs/ERA5 por período | `fig04_reverse_split.py` | **hecha** |
| Fig. 5 | 9 estaciones: KS y días húmedos, crudo vs corregido | `fig05_stations.py` | **hecha** |
| Fig. 6 | Reanálisis y GCM por resolución: KS y días húmedos | `fig06_gcm.py` | **hecha** |
| Fig. 7 | Grilla: modelo crudo, ERA5 y corregido (14 celdas) | `fig07_grid.py` | **hecha** |
| Tabla 1 | Comparación de software (9 paquetes, con fuentes) | `paper/tables/table1_software.md` y `sections/02_background.tex` | **hecha** |
| Tabla 2 | Paridad por método | parity.md | lista |
| Tabla 3 | Familias × predictores | predictors.md | lista |
| Tabla 4 | Cuencas: KS forzante y KGE | basins.md | lista |
| Tabla 5 | Tiempos: una serie y grilla | performance.md, `benchmark_grid.csv` | lista (repetir en máquina dedicada) |

## 3. Vacíos: estado

| Vacío | Estado |
|---|---|
| G1 Sensibilidad e incertidumbre | **Cerrado**: `paper_sensitivity` (cuantiles, nodos, fracción, bootstrap) |
| G2 Benchmark en grilla | **Cerrado en lo esencial**: `benchmark_grid.py`. Falta repetir en máquina dedicada y, si se quiere mejorar la cifra, paralelizar `correct_grid` |
| G3 Release y adopción | **Parcial**: tag v0.1.0 en GitHub. Faltan crates.io (login), PyPI y DOI Zenodo |
| G4 Alternativas en R | **Parcial**: MBCn comparado con xsdba.MBCn. Falta `MBC` y `qmap` de R (R no instalado) |
| G5 Todo es Chile | Abierto. Argumento: 9 climas de desierto a subpolar. Opción cara: 2–3 estaciones GHCN-D |
| G6 Casi solo precipitación | Abierto. Temperatura aparece en MBCn y cuencas nivales |
| G7 Split único | **Cerrado**: split inverso, y terminó siendo un hallazgo central |
| G8 MBCn de dos muestras (nuevo) | **Cerrado** (2026-12-02): `mbcn_projection` implementa la forma de tres muestras; paridad con xsdba.MBCn |
| G9 Registro de Coyhaique (nuevo) | **Revisado**: salto ~1970 frente a vecinas; fuera del período 1979–2018. Sin metadatos que confirmen la causa |

## 4. Bitácora de footprint

- spec: sí (outline completo; versiones del 26, 27 y 30 de noviembre de 2026)
- prosa del manuscrito: secciones 1 a 9, el resumen y los highlights redactados por el modelo a pedido
  del autor (2026-12-05), en `paper/sections/`. Declaración: "borrador
  generado por IA, revisado por el autor".
- reference: no
- diagnose: 0 iteraciones
- edición de lenguaje modelo: ninguna

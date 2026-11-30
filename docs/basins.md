# Cadena multi-cuenca: downscale-rs → rainflow

Fecha: 2026-06-19; cifras regeneradas el 2026-11-30 con ERA5 puro
(`models=era5`) horario, agregado de 12 a 12 UTC, y rainflow en el commit
`0e6d775`.
Reproducible con `scripts/experiment_basins.py` (vía
bindings `downscale_rs` + binario `rainflow`; la variable `RAINFLOW_HOME`
indica la raíz de ese proyecto). Cuencas CAMELS-CL
near-natural (Alvarez-Garreton et al. 2018), forzante de precipitación de
referencia CR2MET, caudal observado, período 1979–2016.

## Pregunta

El modelado hidrológico operacional en Chile usa CR2MET (precipitación
grillada regional, ~5 km) como forzante. ¿Qué pasa si se fuerza el modelo
con ERA5 cruda (global, gratis, pero sesgada)? ¿Y cuánto recupera
downscale-rs corrigiendo ERA5 contra CR2MET? Es la cadena de la familia de
motores en acción: corrección de sesgo → modelo lluvia-escorrentía.

Cuatro cuencas near-natural: dos **pluviales** del centro-sur (GR4J puro,
Itata 8123001 y Perquilauquén 7330001) y dos **nivales** del Norte Chico
andino (HBV con rutina de nieve, Las Ramadas 4511002 y Choapa 4703002, elev.
~3100 m). Para cada una: ERA5 puntual en el aforo, corregida a CR2MET con
quantile mapping (precipitación multiplicativa; en las nivales también
temperatura, aditiva — clave para la nieve); tres forzantes (CR2MET / ERA5
cruda / ERA5 corregida) calibran el modelo con el split-sample de Klemeš.

## Ventana diaria: CR2MET también usa el día de 12 a 12 UTC

Correlación diaria entre CR2MET y ERA5 según la hora UTC en que empieza la
ventana de 24 h de ERA5:

| cuenca | variable | 0 h | 4 h | 8 h | 12 h | 16 h | 20 h |
|---|---|---|---|---|---|---|---|
| Itata | precipitación | 0.731 | 0.826 | 0.891 | **0.921** | 0.902 | 0.843 |
| Perquilauquén | precipitación | 0.732 | 0.827 | 0.894 | **0.931** | 0.920 | 0.859 |
| Las Ramadas | precipitación | 0.537 | 0.630 | 0.721 | 0.792 | **0.808** | 0.772 |
| Las Ramadas | temperatura | 0.893 | 0.901 | 0.910 | **0.916** | 0.911 | 0.902 |
| Choapa | precipitación | 0.692 | 0.781 | 0.855 | 0.907 | **0.911** | 0.869 |
| Choapa | temperatura | 0.929 | 0.938 | 0.944 | **0.948** | 0.945 | 0.938 |

El máximo está entre las 12 y las 16 UTC, igual que en las estaciones
(`docs/multistation.md`). Se usa 12 UTC para todo.

## Resultados

### (A) Sesgo de la precipitación de cuenca vs CR2MET (KS)

| cuenca | modelo | ERA5 cruda | ERA5 corregida |
|---|---|---|---|
| Itata | GR4J | 0.077 | **0.005** |
| Perquilauquén | GR4J | 0.060 | **0.010** |
| Las Ramadas | HBV | 0.142 | **0.008** |
| Choapa | HBV | 0.266 | **0.007** |

### (B) Impacto en el modelo (KGE de validación, split-sample)

| cuenca | modelo | CR2MET | ERA5 cruda | ERA5 corregida |
|---|---|---|---|---|
| Itata | GR4J | 0.767 | 0.817 | 0.812 |
| Perquilauquén | GR4J | 0.842 | 0.804 | 0.848 |
| Las Ramadas | HBV | 0.433 | 0.335 | 0.371 |
| Choapa | HBV | 0.553 | 0.687 | 0.621 |

La calibración es determinista: dos corridas seguidas dan cifras idénticas.

### Sensibilidad del KGE a los datos de entrada

Mismo rainflow, mismas cuencas; solo cambia cómo se construye ERA5.

KGE con ERA5 cruda:

| cuenca | día 0 h UTC | 12–12 UTC, API por defecto | 12–12 UTC, ERA5 puro |
|---|---|---|---|
| Itata | 0.827 | 0.817 | 0.817 |
| Perquilauquén | 0.813 | 0.804 | 0.804 |
| Las Ramadas | 0.341 | 0.344 | 0.335 |
| Choapa | 0.676 | 0.758 | 0.687 |

KGE con ERA5 corregida:

| cuenca | día 0 h UTC | 12–12 UTC, API por defecto | 12–12 UTC, ERA5 puro |
|---|---|---|---|
| Itata | 0.811 | 0.812 | 0.812 |
| Perquilauquén | 0.851 | 0.848 | 0.848 |
| Las Ramadas | 0.393 | 0.302 | 0.371 |
| Choapa | 0.586 | 0.645 | 0.621 |

"API por defecto" es la descarga sin `models=era5`: la precipitación era
ERA5 en este período, pero la temperatura provenía de otro modelo. En las
pluviales (sin temperatura) las dos últimas columnas coinciden.

## Hallazgos

1. **La cadena multi-cuenca funciona end-to-end, en dos modelos.**
   downscale-rs corrige la forzante de cada cuenca y rainflow calibra GR4J
   (pluvial) o HBV con nieve (nival, donde también se corrige la
   temperatura).

2. **La corrección mejora claramente la forzante, y el sesgo de partida
   sigue el gradiente climático.** El KS de precipitación cae a 0.005–0.010
   en las cuatro. El sesgo crudo es mayor en las nivales del Norte Chico
   semiárido (0.14 y 0.27) que en las pluviales del centro-sur (0.06–0.08).

3. **Corregir la forzante no mejora el caudal de forma sistemática.** La
   corrección ayuda en Perquilauquén (KGE 0.804 → 0.848) y en Las Ramadas
   (0.335 → 0.371), es neutra en Itata (0.817 → 0.812) y empeora en Choapa
   (0.687 → 0.621). En Itata y Choapa la ERA5 cruda supera a CR2MET. Un
   modelo conceptual calibrado contra el caudal **absorbe el sesgo de
   volumen de la forzante** con sus parámetros (x1 en GR4J; los 12 de HBV
   aún más): compensación de parámetros. Corregir hacia CR2MET solo puede
   ayudar si CR2MET es mejor forzante que ERA5 para esa cuenca.

4. **Las pluviales son robustas; las nivales no.** En GR4J el KGE cambia
   menos de 0.01 entre las tres formas de construir ERA5: el hidrograma
   unitario absorbe un desfase de 12 horas. En HBV con nieve cambia hasta
   0.09, y en Las Ramadas el signo del efecto de la corrección depende de
   la fuente de la temperatura (0.344 → 0.302 con la temperatura por
   defecto de la API; 0.335 → 0.371 con ERA5 puro). Los KGE de las nivales
   son bajos y sensibles a la ventana, a la temperatura y a la versión del
   modelo: no sostienen conclusiones finas.

## Lectura para el paper (EMS)

El experimento demuestra la integración y evita la conclusión simplista de
que "el bias correction siempre mejora el caudal". Con caudal para
calibrar, el modelo compensa el sesgo de la forzante, y corregir hacia un
producto de referencia puede incluso empeorar el ajuste. El bias correction
importa donde **no** se puede calibrar: escenarios climáticos futuros (GCM,
sin caudal futuro), cuencas sin aforo (transferencia de parámetros) o el
análisis de la propia precipitación. La conclusión firme es la de las
pluviales; las nivales van como caso exploratorio.

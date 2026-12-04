# Paridad numérica — EQM vs xclim/xsdba y cmethods

Fecha: 2026-06-10; cifras regeneradas el 2026-12-04 con ERA5 puro
(`models=era5`) agregado al día pluviométrico (12–12 UTC), período
1979–2018 y xsdba 0.8.0. Las tablas se generan desde `paper/results/` con
`scripts/docs_tables.py`. Reproducible con `scripts/parity_quinta_normal.py`,
que imprime todas las cifras de este documento, y `scripts/parity_mbcn.py`
(requieren `.venv` con `xsdba`, `python-cmethods`, `pandas`, los bindings
`downscale_rs` y los datos de `data/README.md`).

## Setup

- **Dataset**: precipitación diaria Quinta Normal 330020 (CR2 prDaily, obs)
  vs ERA5 puntual (Open-Meteo horario, sumado en ventanas de 12 a 12 UTC
  para calzar con el día de observación; ver `scripts/era5_window.py`).
  14.313 días pareados 1979–2018.
- **Split**: 70/30 cronológico → calibración 10.019 días, validación 4.294
  días.
- **Método**: EQM multiplicativo, 100 cuantiles, interpolación lineal,
  extrapolación constante en colas. Idéntica configuración en las tres
  implementaciones (`downscale` Rust, `xsdba.EmpiricalQuantileMapping`,
  `cmethods.adjust(method="quantile_mapping")`).

## Resultados

### Calidad de la corrección (validación holdout vs obs)

<!-- table:parity_quality -->
| Serie | KS | Sesgo medio (mm/d) | P95 (mm) | Total (mm) |
|---|---|---|---|---|
| raw ERA5 | 0.1479 | +0.592 | 7.40 | 5 422 |
| **rust** | 0.0105 | +0.035 | 2.77 | 3 028 |
| xclim/xsdba | 0.0079 | +0.025 | 2.94 | 2 986 |
| cmethods | 0.1479 | +0.166 | 2.91 | 3 592 |
| obs | — | — | 2.50 | 2 878 |
<!-- /table -->

### Diferencias entre implementaciones (serie corregida, 4.294 días)

<!-- table:parity_diffs -->
| Par | mediana \|Δ\| | P90 \|Δ\| | P99 \|Δ\| | RMSD | max \|Δ\| |
|---|---|---|---|---|---|
| rust vs xsdba | 0.000 | 0.012 | 0.426 | 0.085 | 0.90 |
| rust vs cmethods | 0.000 | 0.556 | 1.253 | 0.397 | 8.41 |
| xsdba vs cmethods | 0.000 | 0.556 | 1.256 | 0.400 | 8.12 |
<!-- /table -->

(mm; la mediana 0.000 refleja los días secos, idénticos y exactos en todas.)

## Hallazgos

1. **Rust ≡ réplica NumPy del algoritmo (paridad exacta).** Reimplementando
   el algoritmo en NumPy (nodos `i/(n-1)`, cuantil tipo 7, `np.interp`,
   extrapolación constante), la diferencia máxima con la salida Rust es
   5e-4 mm = el redondeo a 3 decimales del CSV. La aritmética es correcta.

2. **Rust ≈ xsdba; la diferencia residual viene de la colocación de nodos
   y de la formulación.** xsdba usa nodos en puntos medios `(i+0.5)/n`
   (sin 0 ni 1); el default del motor es `i/(n-1)` (con min y max). Eso
   desplaza dónde empieza la extrapolación de cola (máximo 0.90 mm, en los
   días más extremos). Ambas logran KS y sesgo medio equivalentes (0.0105 y
   0.0079; +0.035 y +0.025 mm/d).

3. **cmethods NO corrige la frecuencia de días húmedos.** Su EQM construye
   la CDF con histogramas binned sobre `[min, max]`; con precipitación
   inflada en cero los días de llovizna de ERA5 quedan en valores pequeños
   no nulos → el KS no mejora (0.1479, igual que raw) y retiene +0.17 mm/d
   de sesgo. Para precipitación, xsdba es la referencia válida de paridad;
   la divergencia de cmethods es una limitación documentada del incumbente,
   no un error nuestro.

## NodePlacement::Midpoint

Con `--nodes midpoint` (nodos `(i+0.5)/n`, la convención de xsdba) la
paridad se estrecha, confirmando el diagnóstico del hallazgo 2:

<!-- table:parity_midpoint -->
| rust vs xsdba | P90 \|Δ\| | P99 \|Δ\| | RMSD | max \|Δ\| |
|---|---|---|---|---|
| nodos endpoints | 0.012 | 0.426 | 0.085 | 0.90 |
| **nodos midpoint** | 0.000 | 0.073 | 0.031 | 0.43 |
<!-- /table -->

El residuo se debe a que xsdba interpola *factores de ajuste*
(af = obs_q/sim_q) mientras nosotros componemos las CDFs; ambas son
formulaciones válidas del mismo estimador. (Con el registro 1950–2018 el
máximo era 0.085 mm; con menos días de calibración la cola queda menos
determinada y el máximo sube a 0.43 mm.)

## QDM vs xsdba.QuantileDeltaMapping

Mismo dataset y split, QDM multiplicativo, 100 cuantiles, nodos midpoint,
aplicado al período de validación:

<!-- table:parity_qdm -->
| rust QDM vs xsdba QDM | mediana \|Δ\| | P90 \|Δ\| | P99 \|Δ\| | RMSD | max \|Δ\| |
|---|---|---|---|---|---|
|  | 0.000 | 0.002 | 0.077 | 0.014 | 0.17 |

KS contra las observaciones del holdout: **rust 0.0177, xsdba 0.0214**.
<!-- /table -->

La fórmula es la misma (Cannon 2015; `obs_q(p)·x/hist_q(p)` ≡
`x·[obs_q(p)/hist_q(p)]`) y las dos implementaciones coinciden dentro de
0.17 mm, con xsdba en `interp="linear"`, `extrapolation="constant"`.

**Corrección (2026-11-27).** Una versión anterior de esta sección
reportaba una diferencia mayor (P99 2.93 mm) y un KS mucho peor para xsdba
(0.0301 vs 0.0147). Esas cifras no se reproducen con xsdba 0.8.0 en
ninguna configuración probada. La afirmación de que la variante propia
reproducía claramente mejor la distribución queda retirada.

## MBCn vs xsdba.MBCn (2026-12-02)

MBCn usa rotaciones aleatorias, así que dos implementaciones no coinciden
valor a valor. Se comparan las propiedades que el método debe entregar
(`scripts/parity_mbcn.py`). Las dos usan la forma de tres muestras de
Cannon (2018): calibran con observaciones y modelo de la primera mitad del
registro (precipitación + temperatura, Quinta Normal, 1979–2018) y corrigen
el modelo de la segunda mitad, con precipitación multiplicativa y
temperatura aditiva. 30 iteraciones, 10 semillas. Estadísticas de la
proyección corregida contra las observaciones de la segunda mitad:

<!-- table:parity_mbcn -->
|  | Pearson pr–temp | Spearman | KS pr | KS temp | Dist. de energía | Media pr (mm/d) | Media temp (°C) |
|---|---|---|---|---|---|---|---|
| observado | −0.158 | −0.145 | — | — | — | 0.791 | 14.95 |
| modelo crudo | −0.232 | −0.267 | 0.147 | 0.053 | 0.015 | 1.369 | 15.59 |
| **downscale-rs** (media) | −0.163 | −0.118 | 0.018 | 0.057 | 0.009 | 0.795 | 14.53 |
| downscale-rs (rango) | −0.170 a −0.158 | −0.147 a −0.074 | 0.018 | 0.057 | 0.003–0.016 |  |  |
| xsdba (media) | −0.189 | −0.176 | 0.024 | 0.055 | 0.006 | 0.791 | 14.54 |
| xsdba (rango) | −0.189 | −0.176 | 0.024 | 0.055 | 0.003–0.010 |  |  |
<!-- /table -->

Las dos implementaciones entregan marginales casi idénticas (media de
precipitación 0.795 y 0.791 mm/d; temperatura 14.53 y 14.54 °C) y una
dependencia cercana a la observada. xsdba da el mismo resultado en las 10
corridas (sus rotaciones no dependen de la semilla de NumPy). La
temperatura corregida queda 0.4 °C bajo la observada en las dos: es el
cambio entre mitades que ERA5 no reproduce, y QDM lo conserva por diseño.

**Alcance.** `mbcn_projection` implementa la forma de tres muestras
(referencia, modelo histórico, modelo proyectado) con QDM como corrección
univariada. El algoritmo se contrastó paso a paso con la implementación de
referencia del autor (paquete `MBC` de R, función `MBCn`). Diferencias
declaradas: los cuantiles usan `n_quantiles` nodos (100 por defecto) en vez
de un nodo por dato, y para variables multiplicativas con ceros no se
aplica el tratamiento de trazas por censura de la referencia. `mbcn` es la
forma de dos muestras, que lleva una serie a la distribución observada sin
conservar la señal de cambio. No se corrió el paquete `MBC` (R no está
instalado en este equipo).

## QM paramétrico vs SciPy (2026-06-19)

El EQM y el QDM se validan contra xsdba; el QM paramétrico (normal y gamma
mixta con masa en cero) se valida contra SciPy, replicando su
`x_corr = F_obs⁻¹(F_mod(x))` con `scipy.stats` sobre datos sintéticos
(`scripts/parity_parametric.py`):

| familia | diferencia máxima |
|---|---|
| normal | 1.1e-08 |
| gamma mixta | 6.9e-11 |

Ambas coinciden a precisión de máquina. La gamma es la prueba más exigente:
confirma que el MLE propio (Thom + Newton) y las funciones especiales
in-crate (gamma incompleta y su inversa, `src/special.rs`) convergen al
mismo punto que SciPy. Cierra la validación externa de todos los métodos de
quantile mapping del motor.

## Tolerancias declaradas (vs xsdba EQM, este dataset)

- Días secos: exactos (Δ = 0).
- Nodos endpoints: P90 de |Δ| ≤ 0.03 mm; P99 ≤ 0.43 mm; RMSD ≤ 0.20 mm;
  cola extrema hasta ~1 mm por diseño de nodos.
- Nodos midpoint: P99 ≤ 0.08 mm; máximo ≤ 0.45 mm.
- KS y sesgo medio finales estadísticamente indistinguibles.

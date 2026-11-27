# Paridad numérica — EQM vs xclim/xsdba y cmethods

Fecha: 2026-06-10; cifras regeneradas el 2026-11-27 con ERA5 agregado al
día pluviométrico (12–12 UTC) y xsdba 0.8.0. Reproducible con
`scripts/parity_quinta_normal.py`, que imprime todas las cifras de este
documento (requiere `.venv` con `xsdba`, `python-cmethods`, `pandas`, los
bindings `downscale_rs` y los datos de `data/README.md`).

## Setup

- **Dataset**: precipitación diaria Quinta Normal 330020 (CR2 prDaily, obs)
  vs ERA5 puntual (Open-Meteo horario, sumado en ventanas de 12 a 12 UTC
  para calzar con el día de observación; ver `scripts/era5_window.py`).
  24.900 días pareados 1950–2018.
- **Split**: 70/30 cronológico → calibración 17.430 días, validación 7.470
  días (desde 1997-09-26).
- **Método**: EQM multiplicativo, 100 cuantiles, interpolación lineal,
  extrapolación constante en colas. Idéntica configuración en las tres
  implementaciones (`downscale` Rust, `xsdba.EmpiricalQuantileMapping`,
  `cmethods.adjust(method="quantile_mapping")`).

## Resultados

### Calidad de la corrección (validación holdout vs obs)

| Serie | KS | Sesgo medio (mm/d) | P95 (mm) | Total (mm) |
|---|---|---|---|---|
| raw ERA5 | 0.1561 | +0.572 | 7.90 | 10 074 |
| **rust** | **0.0186** | **+0.065** | 4.41 | 6 284 |
| xclim/xsdba | 0.0183 | +0.063 | 4.35 | 6 269 |
| cmethods | 0.1561 | +0.190 | 4.36 | 7 221 |
| obs | — | — | 2.90 | 5 802 |

### Diferencias entre implementaciones (serie corregida, 7.470 días)

| Par | mediana \|Δ\| | P90 \|Δ\| | P99 \|Δ\| | RMSD | max \|Δ\| |
|---|---|---|---|---|---|
| rust vs xsdba | 0.000 | 0.019 | 0.304 | 0.072 | 2.88 |
| rust vs cmethods | 0.000 | 0.529 | 1.150 | 0.549 | 29.97 |
| xsdba vs cmethods | 0.000 | 0.525 | 1.144 | 0.512 | 28.44 |

(mm; la mediana 0.000 refleja los días secos, idénticos y exactos en todas.)

## Hallazgos

1. **Rust ≡ réplica NumPy del algoritmo (paridad exacta).** Reimplementando
   el algoritmo en NumPy (nodos `i/(n-1)`, cuantil tipo 7, `np.interp`,
   extrapolación constante), la diferencia máxima con la salida Rust es
   5e-4 mm = el redondeo a 3 decimales del CSV. La aritmética es correcta.

2. **Rust ≈ xsdba; la diferencia residual es solo colocación de nodos.**
   xsdba usa nodos en puntos medios `(i+0.5)/n` (sin 0 ni 1); nosotros
   `i/(n-1)` (con min y max). Eso desplaza dónde empieza la extrapolación
   de cola y explica el max 2.88 mm (ocurre en <0.1% de los días, los más
   extremos). Ambas logran KS equivalente (0.0186 y 0.0183) y sesgo medio
   equivalente.
   Si se quisiera paridad bit-cercana con xsdba, bastaría ofrecer
   `NodePlacement::Midpoint` en `fit` (candidato v0.2).

3. **cmethods NO corrige la frecuencia de días húmedos.** Su EQM construye
   la CDF con histogramas binned sobre `[min, max]`; con precipitación
   inflada en cero los días de llovizna de ERA5 quedan en valores pequeños
   no nulos → el KS no mejora (0.1561, igual que raw) y retiene +0.19 mm/d
   de sesgo. Para precipitación, xsdba es la referencia válida de paridad;
   la divergencia de cmethods es una limitación documentada del incumbente,
   no un error nuestro (útil para el paper).

## Actualización: NodePlacement::Midpoint (2026-06-10, paso 4)

Con `--nodes midpoint` (nodos `(i+0.5)/n`, la convención de xsdba) la
paridad se estrecha (RMSD ~6×, máximo ~34×), confirmando el diagnóstico
del hallazgo 2:

| rust vs xsdba | P90 \|Δ\| | P99 \|Δ\| | RMSD | max \|Δ\| |
|---|---|---|---|---|
| nodos endpoints | 0.019 | 0.304 | 0.072 | 2.884 |
| **nodos midpoint** | **0.003** | **0.063** | **0.012** | **0.085** |

El residuo ≤0.09 mm se debe a que xsdba interpola *factores de ajuste*
(af = obs_q/sim_q) mientras nosotros componemos las CDFs; ambas son
formulaciones válidas del mismo estimador.

## QDM vs xsdba.QuantileDeltaMapping (2026-06-11, v0.2)

Mismo dataset y split, QDM multiplicativo, 100 cuantiles, nodos midpoint,
aplicado al período de validación:

| rust QDM vs xsdba QDM | mediana \|Δ\| | P90 \|Δ\| | P99 \|Δ\| | RMSD | max \|Δ\| |
|---|---|---|---|---|---|
| | 0.000 | 0.001 | 0.057 | 0.009 | 0.101 |

KS contra las observaciones del holdout: **rust 0.0139, xsdba 0.0139**.

La fórmula es la misma (Cannon 2015; `obs_q(p)·x/hist_q(p)` ≡
`x·[obs_q(p)/hist_q(p)]`) y las dos implementaciones coinciden dentro de
0.10 mm, con xsdba en `interp="linear"`, `extrapolation="constant"`.

**Corrección (2026-11-27).** La versión anterior de esta sección reportaba
una diferencia mayor (P99 2.93 mm) y un KS peor para xsdba (0.0301 vs
0.0147). Esas cifras no se reproducen con xsdba 0.8.0 en ninguna
configuración probada (interpolación lineal o nearest, nodos endpoints o
midpoint), tampoco sobre los datos originales, donde ambas dan KS 0.0147.
La afirmación de que la variante propia reproducía mejor la distribución
queda retirada.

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
- P90 de |Δ| ≤ 0.03 mm; P99 de |Δ| ≤ 0.31 mm; RMSD ≤ 0.20 mm.
- Cola extrema (>P99.9): hasta ~3–8 mm por diseño de nodos (documentado
  arriba); KS y sesgo medio finales estadísticamente indistinguibles.

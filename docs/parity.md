# Paridad numérica — EQM vs xclim/xsdba y cmethods

Fecha: 2026-06-10; cifras regeneradas el 2026-11-30 con ERA5 puro
(`models=era5`) agregado al día pluviométrico (12–12 UTC), período
1979–2018 y xsdba 0.8.0. Reproducible con `scripts/parity_quinta_normal.py`,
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

| Serie | KS | Sesgo medio (mm/d) | P95 (mm) | Total (mm) |
|---|---|---|---|---|
| raw ERA5 | 0.1472 | +0.593 | 7.70 | 5 422 |
| **rust** | **0.0091** | **+0.042** | 3.17 | 3 057 |
| xclim/xsdba | 0.0061 | +0.028 | 3.19 | 2 996 |
| cmethods | 0.1472 | +0.167 | 3.25 | 3 594 |
| obs | — | — | 2.50 | 2 878 |

### Diferencias entre implementaciones (serie corregida, 4.294 días)

| Par | mediana \|Δ\| | P90 \|Δ\| | P99 \|Δ\| | RMSD | max \|Δ\| |
|---|---|---|---|---|---|
| rust vs xsdba | 0.000 | 0.007 | 0.402 | 0.125 | 1.65 |
| rust vs cmethods | 0.000 | 0.557 | 1.256 | 0.366 | 5.38 |
| xsdba vs cmethods | 0.000 | 0.557 | 1.266 | 0.391 | 5.83 |

(mm; la mediana 0.000 refleja los días secos, idénticos y exactos en todas.)

## Hallazgos

1. **Rust ≡ réplica NumPy del algoritmo (paridad exacta).** Reimplementando
   el algoritmo en NumPy (nodos `i/(n-1)`, cuantil tipo 7, `np.interp`,
   extrapolación constante), la diferencia máxima con la salida Rust es
   5e-4 mm = el redondeo a 3 decimales del CSV. La aritmética es correcta.

2. **Rust ≈ xsdba; la diferencia residual viene de la colocación de nodos
   y de la formulación.** xsdba usa nodos en puntos medios `(i+0.5)/n`
   (sin 0 ni 1); el default del motor es `i/(n-1)` (con min y max). Eso
   desplaza dónde empieza la extrapolación de cola (máximo 1.65 mm, en los
   días más extremos). Ambas logran KS y sesgo medio equivalentes (0.0091 y
   0.0061; +0.042 y +0.028 mm/d).

3. **cmethods NO corrige la frecuencia de días húmedos.** Su EQM construye
   la CDF con histogramas binned sobre `[min, max]`; con precipitación
   inflada en cero los días de llovizna de ERA5 quedan en valores pequeños
   no nulos → el KS no mejora (0.1472, igual que raw) y retiene +0.17 mm/d
   de sesgo. Para precipitación, xsdba es la referencia válida de paridad;
   la divergencia de cmethods es una limitación documentada del incumbente,
   no un error nuestro.

## NodePlacement::Midpoint

Con `--nodes midpoint` (nodos `(i+0.5)/n`, la convención de xsdba) la
paridad se estrecha, confirmando el diagnóstico del hallazgo 2:

| rust vs xsdba | P90 \|Δ\| | P99 \|Δ\| | RMSD | max \|Δ\| |
|---|---|---|---|---|
| nodos endpoints | 0.007 | 0.402 | 0.125 | 1.655 |
| **nodos midpoint** | **0.000** | **0.075** | **0.031** | **0.434** |

El residuo se debe a que xsdba interpola *factores de ajuste*
(af = obs_q/sim_q) mientras nosotros componemos las CDFs; ambas son
formulaciones válidas del mismo estimador. (Con el registro 1950–2018 el
máximo era 0.085 mm; con menos días de calibración la cola queda menos
determinada y el máximo sube a 0.43 mm.)

## QDM vs xsdba.QuantileDeltaMapping

Mismo dataset y split, QDM multiplicativo, 100 cuantiles, nodos midpoint,
aplicado al período de validación:

| rust QDM vs xsdba QDM | mediana \|Δ\| | P90 \|Δ\| | P99 \|Δ\| | RMSD | max \|Δ\| |
|---|---|---|---|---|---|
| | 0.000 | 0.002 | 0.057 | 0.013 | 0.252 |

KS contra las observaciones del holdout: **rust 0.0170, xsdba 0.0205**.

La fórmula es la misma (Cannon 2015; `obs_q(p)·x/hist_q(p)` ≡
`x·[obs_q(p)/hist_q(p)]`) y las dos implementaciones coinciden dentro de
0.25 mm, con xsdba en `interp="linear"`, `extrapolation="constant"`.

**Corrección (2026-11-27).** Una versión anterior de esta sección
reportaba una diferencia mayor (P99 2.93 mm) y un KS mucho peor para xsdba
(0.0301 vs 0.0147). Esas cifras no se reproducen con xsdba 0.8.0 en
ninguna configuración probada. La afirmación de que la variante propia
reproducía claramente mejor la distribución queda retirada.

## MBCn vs xsdba.MBCn (2026-11-30)

MBCn usa rotaciones aleatorias, así que dos implementaciones no coinciden
valor a valor. Se comparan las propiedades que el método debe entregar
(`scripts/parity_mbcn.py`): precipitación + temperatura de Quinta Normal,
período de calibración, las dos implementaciones corrigen el modelo hacia
las observaciones del mismo período, 30 iteraciones, 10 semillas.

| | Pearson pr–temp | Spearman | KS pr | KS temp | Dist. de energía |
|---|---|---|---|---|---|
| objetivo (obs) | −0.167 | −0.189 | — | — | — |
| modelo crudo | −0.240 | −0.249 | 0.154 | 0.087 | 0.035 |
| **downscale-rs** (media) | −0.173 | −0.182 | 0.006 | 0.008 | 0.001 |
| downscale-rs (rango) | −0.176 a −0.169 | −0.204 a −0.140 | 0.006 | 0.008 | 0.001–0.003 |
| xsdba (media) | −0.196 | −0.216 | 0.010 | 0.008 | 0.001 |

Las dos llevan la distancia de energía de 0.035 a ~0.001 y las marginales
a KS ≤ 0.01. La correlación de Pearson queda a 0.006 del objetivo en
downscale-rs y a 0.029 en xsdba. xsdba entrega el mismo resultado en las
10 corridas (sus rotaciones no dependen de la semilla de NumPy).

**Alcance.** El `mbcn` del motor es la forma de dos muestras: corrige una
serie del modelo hacia las observaciones. No implementa la forma de tres
muestras de Cannon (2018) —referencia, modelo histórico, modelo
proyectado— con QDM como corrección univariada, que es la que preserva la
señal de cambio del modelo. xsdba sí la implementa. La comparación de
arriba usa la tarea común a ambas. No se comparó contra el paquete `MBC`
de R (R no está instalado en este equipo).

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
- Nodos endpoints: P90 de |Δ| ≤ 0.03 mm; P99 ≤ 0.41 mm; RMSD ≤ 0.20 mm;
  cola extrema hasta ~2 mm por diseño de nodos.
- Nodos midpoint: P99 ≤ 0.08 mm; máximo ≤ 0.45 mm.
- KS y sesgo medio finales estadísticamente indistinguibles.

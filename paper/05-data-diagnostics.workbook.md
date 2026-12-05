# Workbook — Sección 5 "Data and diagnostics" · paper EMS de downscale-rs

> Este archivo NO es el manuscrito. Contiene andamiaje generado por IA (marcado).
> El manuscrito (prosa del autor) vivirá en: `paper/main.tex` (aún no existe).
> Fecha: 2026-12-04. Tesis validada por el autor el mismo día: buena parte de lo
> que parece limitación del método es un problema de implementación o de datos,
> y el split inverso permite separarlos. Esta sección sostiene los insights I2 e
> I3 del outline (`paper/outline.workbook.md`).

## 0. Qué debe lograr la sección

**Función en el paper.** Es el puente entre la verificación del software
(sección 4) y la evaluación (sección 6). Justifica las tres decisiones de datos
que usa toda la evaluación y presenta el split inverso como diagnóstico. Si el
lector la salta, la sección 6 parece arbitraria (¿por qué 1979?, ¿por qué
12 UTC?).

**Afirmación central (una oración, para que la reescribas):** tres decisiones
al armar la serie de reanálisis —la ventana diaria, el producto que entrega el
servicio y el período— cambian los resultados de la evaluación más que las
diferencias entre implementaciones, y cada una se puede detectar con un
diagnóstico barato.

**Lector objetivo.** Modelador de impacto o hidroinformático (board de EMS):
conoce ERA5 y el mapeo de cuantiles, no conoce la convención del día
pluviométrico chileno ni la extensión 1950–1978 de ERA5. No necesita
explicación de qué es un reanálisis.

**Extensión.** 900–1.200 palabras; dos figuras (3 y 4) y, opcional, una tabla
pequeña con el efecto de la ventana (§1, P3).

**Frontera background / aporte.**
- Background (citar, no reclamar): el split-sample de Klemeš; la extensión de
  ERA5 a 1950; la convención de observación de las estaciones; la megasequía.
- Aporte (reclamar con hedge calibrado): (a) medir el efecto de la ventana y
  mostrar que invierte una comparación de métodos; (b) usar la antisimetría
  del split inverso como control de calidad de datos y mostrar que encuentra
  un quiebre del reanálisis y una inhomogeneidad de estación sin metadatos.

## 1. Scaffold de argumento

Formato de cada párrafo: **afirmación** · evidencia (con su archivo) ·
función · transición. Las cifras son las vigentes al 2026-12-04; antes de
escribir, confírmalas en el archivo indicado (`/paper-numbers` al final).

### 5 (párrafo de entrada)

- **P0** · Afirmación: las métricas de una corrección de sesgo dependen de cómo
  se arma la serie de referencia del modelo, no solo del método.
  · Evidencia: ninguna aún; anuncia las tres subsecciones.
  · Función: marco y mapa.
  · Transición: "The first choice is the daily accumulation window."

### 5.1 Daily accumulation window

- **P1** · Afirmación: las estaciones chilenas reportan la precipitación del
  día pluviométrico que termina a las 12 UTC (08:00 hora local), mientras los
  servicios de reanálisis agregan por día UTC por defecto.
  · Evidencia: convención de la estación **[⚠️ FUENTE PENDIENTE: no tenemos
  cita para el día de 08:00 local de DMC/DGA; hoy solo está inferido del
  barrido de la P2]**; documentación de Open-Meteo: la precipitación horaria es
  la suma de la hora anterior a su etiqueta **[⚠️ citar la documentación o
  Zippenfenig (2023) en Zenodo; verificar con `/verify-refs`]**.
  · Función: mecanismo del desajuste.
  · Transición: ¿cuánto pesa?

- **P2** · Afirmación: el desajuste baja la concordancia día a día, y el
  máximo cae donde predice la convención.
  · Evidencia (Fig. 3; `paper/results/window_sweep.csv`): con 1979–2018, el
  máximo de la correlación diaria está a las 12 UTC en 6 de 9 estaciones y a
  una hora en otras 2 (Concepción 13 h, Coyhaique 11 h); Arica no informa
  (casi no llueve). Santiago: 0.845 a las 12 h. Contra CR2MET en las cuatro
  cuencas, el máximo de la precipitación cae entre 11 y 14 UTC
  (`paper/results/basins_window_sweep.csv`): el producto grillado hereda la
  convención de sus estaciones **[inferido; decirlo como "consistent with"]**.
  · Función: evidencia empírica independiente de la convención (refuerza P1 y
  cubre la falta de cita).
  · Transición: ¿cambia alguna conclusión?

- **P3** · Afirmación: la ventana no solo baja la concordancia: invierte una
  comparación de métodos.
  · Evidencia (`paper/results/window_effect.csv`; mismo sitio, ERA5 puro,
  1979–2018, split 70/30; solo cambia la ventana):

  | Ventana | corr. diaria | RMSE EQM | RMSE regresión (pr) | KS EQM |
  |---|---|---|---|---|
  | agregado de la API | 0.617 | 3.660 | 3.074 | 0.011 |
  | día de observación | 0.845 | 1.957 | 1.965 | 0.011 |

  Con el agregado de la API la regresión gana por 0.59 mm (16 %); con el día
  de observación empatan. El KS del EQM no cambia: las métricas
  distribucionales son inmunes a la ventana, las puntuales no.
  · Función: el ejemplo más limpio de la tesis (I3). Es el párrafo que un
  revisor va a recordar.
  · Mecanismo posible **[⚠️ inferido, hedge]**: con días desalineados, el
  RMSE penaliza dos veces a un método que reproduce la intensidad (lluvia en
  el día equivocado y nada en el correcto) y premia al que suaviza hacia la
  media. Decirlo como explicación probable, no demostrada.
  · Transición: la segunda decisión no es de ventana sino de producto.

- **P3b (opcional, puede ir en 6.7)** · Las cuencas: en GR4J el KGE cambia
  < 0.01 con la ventana (el hidrograma unitario absorbe 12 h); en HBV con
  nieve, hasta 0.09 (`docs/basins.md`).

### 5.2 Which product the service returns

- **P4** · Afirmación: sin elegir el modelo de forma explícita, el servicio de
  archivo entrega una mezcla de productos, y la mezcla cambia en el tiempo.
  · Evidencia (`paper/results/api_model_check.csv` y
  `api_model_check_temperature.csv`):
  - precipitación: idéntica a ERA5 antes de 2017 (diferencia máxima 0.0 mm en
    las 9 estaciones); desde 2017 difiere en el 2 % al 38 % de las horas;
    totales de 2017 con y sin el parámetro: Santiago 438 vs 558 mm, Arica 28
    vs 222 mm, Coyhaique 2211 vs 1895 mm;
  - temperatura a 2 m en las cuatro cuencas: difiere de ERA5 en el ~97 % de
    las horas ya antes de 2017 (diferencia máxima 6.6–9.9 °C; media
    0.09–1.31 °C).
  · Qué no sabemos: qué producto entrega el servicio en cada caso. Para la
  precipitación desde 2017 lo identificamos como ECMWF IFS (coincidió valor a
  valor con `models=ecmwf_ifs` en Santiago 2017, en una consulta del
  2026-11-30 que no está en ningún script: si va al paper, agregarla a
  `scripts/data_choices.py`); para la temperatura **no lo
  identificamos** → escribir "a different product", no nombrarlo.
  · Función: riesgo de reproducibilidad que cualquier usuario del servicio
  hereda sin saberlo; justifica `models=era5`.
  · Transición: aun con el producto correcto, el registro mismo puede no ser
  homogéneo.

### 5.3 Record homogeneity and the reverse split

- **P5** · Afirmación (definición): el split inverso calibra en una mitad,
  valida en la otra y luego intercambia las mitades. Un sesgo estacionario del
  método deja residuos del mismo signo en ambos sentidos; un cambio en la
  relación modelo–observación entre mitades deja residuos de signo opuesto y
  tamaño parecido.
  · Evidencia: lógica; el procedimiento es el split-sample de Klemeš
  **[⚠️ citar Klemeš 1986, verificar]**; el aporte es leer la antisimetría
  como diagnóstico.
  · Función: introducir la herramienta antes de usarla.
  · Transición: qué encuentra con el registro completo.

- **P6** · Afirmación: con el registro completo 1950–2018 el residuo es
  antisimétrico en las siete estaciones con lluvia suficiente, y un método que
  preserva la tendencia no lo corrige.
  · Evidencia (Fig. 4a; `paper/results/reverse_split_1950.csv`): residuo del
  EQM de ±11 % a ±36 % (Coyhaique +36.4 / −27.7 %; Santiago +12.7 / −14.5 %);
  QDM deja el mismo residuo (Coyhaique +35.1 / −27.4 %).
  · Función: muestra que el "sesgo no estacionario" no es un problema del
  método.
  · Transición: ¿de dónde viene el cambio?

- **P7** · Afirmación: el cambio tiene dos orígenes distintos, uno en el
  reanálisis y otro en una estación.
  · Evidencia (Fig. 4b; `paper/results/obs_era5_ratio_by_period.csv`,
  `coyhaique_annual_neighbors.csv`):
  - la razón de totales obs/ERA5 baja de nivel entre 1970–78 y 1979–89 en
    cuatro estaciones independientes (Concepción 1.50 → 1.19; Valdivia
    1.21 → 0.97; Santiago 0.66 → 0.58; Puerto Montt 0.77 → 0.68), en la fecha
    en que empieza la era satelital de ERA5 **[⚠️ citar Bell et al. 2021 sobre
    la extensión 1950–1978 y Hersbach et al. 2020; verificar]**;
  - Coyhaique cae cerca de 1970: media anual 1616 mm (1952–69) → 1084 mm
    (1970–78); su razón con Balmaceda baja de 2.59 a 1.82, mientras
    Balmaceda/ERA5 casi no cambia (0.45 → 0.39). Sin metadatos de la
    estación.
  · Hedge: el quiebre de 1979 es **consistente con** la extensión de ERA5
  (coincidencia temporal en cuatro estaciones), no demostrado; Coyhaique es
  **compatible con** un cambio de emplazamiento o instrumento.
  · Función: atribución, el corazón de I2.
  · Transición: qué pasa al quitar el tramo afectado.

- **P8** · Afirmación: al restringir el período a 1979–2018, el residuo casi
  desaparece y ERA5 reproduce el cambio observado.
  · Evidencia (Fig. 4a; `paper/results/reverse_split.csv`): ≤ ±6 % en 6 de 7
  estaciones; Santiago: la observación cae 14.9 % entre mitades y ERA5 13.9 %
  (la megasequía está en el reanálisis **[⚠️ citar Garreaud et al. sobre la
  megasequía; verificar]**). Queda Punta Arenas (+14.1 / −13.2 %), donde
  observación y ERA5 cambian con signo contrario: no resuelto, decirlo.
  · Función: cierre; justifica el período de la sección 6 y propone el split
  inverso como control de rutina antes de calibrar.
  · Transición a la sección 6: "All results that follow use 1979–2018, pure
  ERA5 and the observation day."

## 2. Glosario (un nombre por concepto, en todo el paper)

| Concepto | Término en el manuscrito | Evitar |
|---|---|---|
| Día de 12 a 12 UTC de las estaciones | observation day | rain day, pluviometric day, station day (elegir uno; la Fig. 3 dice "Station day": unificar) |
| 24 h sobre las que se suma | accumulation window | daily window, aggregation period |
| Hora asignada a un valor horario | time stamp | label, timestamp |
| Calibrar en una mitad, validar en la otra, y viceversa | reverse split | swapped split, cross split |
| Cambio de nivel de la razón obs/ERA5 | level shift | break, jump, discontinuity (elegir uno) |
| Serie de una estación en el tiempo | record | series (para la estación) |

Decisión pendiente tuya: "observation day" o "station day". La Fig. 3 dice
"Station day"; si eliges el otro, cambio el rótulo.

## 3. Riesgos de redacción en esta sección

- **Leakage de sesión.** El orden en que encontramos los problemas (primero la
  ventana, luego el modelo, luego 1979, luego la hora de las etiquetas) NO va
  en el paper. Presentar los diagnósticos y lo que encuentran, en el orden
  lógico de arriba.
- **Hedge de atribución.** Dos afirmaciones son inferencias: el quiebre de
  1979 viene de ERA5 y el salto de Coyhaique viene de la estación. La
  evidencia es fuerte (coincidencia en cuatro estaciones; comparación con
  vecinas) pero no hay metadatos. Verbo recomendado: "is consistent with".
- **No vender el diagnóstico de más.** El split inverso detecta un cambio en
  la relación modelo–observación; no dice si el cambio está en el modelo o en
  la observación. Eso lo resolvió la razón por período (P7), no el split.
- **Tono con el servicio de datos.** La mezcla de productos es una
  característica documentada del servicio, no un error: escribirlo como riesgo
  para el usuario, no como crítica.

## 4. Lo que falta antes de redactar

1. **Cita para el día de observación de 08:00 local** (P1). Sin ella, P1 queda
   apoyado solo en el barrido empírico. Fuentes posibles: manual de la DMC,
   descripción del dataset CR2, artículo de CR2MET (Boisier et al.)
   **[⚠️ verificar]**. ¿Tienes alguna?
2. Citas marcadas ⚠️: Klemeš 1986; Bell et al. 2021; Hersbach et al. 2020;
   Garreaud et al. (megasequía); Open-Meteo. Pasarlas por `/verify-refs` y,
   donde se describa el método ajeno, por `/paper-fidelity`.
3. Elegir el término del glosario (observation day / station day).

## 5. Bitácora de footprint

- spec: sí (este scaffold, 2026-12-04)
- reference: no
- diagnose: 0 iteraciones
- edición de lenguaje modelo: ninguna
- **prosa del manuscrito: redactada por el modelo a pedido del autor
  (2026-12-05)**, en `paper/sections/05_data_diagnostics.tex`. Para la
  declaración de uso de IA (`/paper-prose disclose`) esta sección cuenta como
  "borrador generado por IA, revisado por el autor".

## 6. Estado de los pendientes de la sección 4 (2026-12-05)

1. Cita del día de observación: resuelta. CR2, página "Datos de
   precipitación": "Total Diario = (12:00 – 12:00] UTC" (`cr2precip` en
   `paper/refs.bib`).
2. Citas verificadas contra Crossref o Zenodo: Klemeš 1986, Hersbach et al.
   2020, Bell et al. 2021, Garreaud et al. 2020, Alvarez-Garreton et al. 2018,
   Zippenfenig (Open-Meteo, Zenodo 1.4.0, 2024). CR2MET no tiene DOI propio:
   se cita a través de CAMELS-CL.
3. Término: se usa "observation day" en el texto; la Fig. 3 dice "Station
   day" y conviene unificarla.

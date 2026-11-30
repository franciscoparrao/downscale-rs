//! Experimentos de robustez para el paper (EMS):
//!
//! 1. **Sensibilidad** del EQM multiplicativo en Quinta Normal al número de
//!    cuantiles, la colocación de nodos y la fracción de calibración.
//! 2. **Incertidumbre**: intervalos de confianza del KS de validación por
//!    bootstrap de bloques móviles (remuestrea calibración y validación,
//!    reajusta el mapeo en cada réplica).
//! 3. **Split inverso** (1979–2018) en las 9 estaciones del gradiente climático: se parte
//!    la serie en dos mitades y se calibra en una y valida en la otra, en los
//!    dos sentidos, con EQM y QDM. Separa sesgo del modelo de
//!    no-estacionariedad del clima.
//!
//! 4. El mismo split inverso con el registro completo 1950–2018, como
//!    diagnóstico: el residuo antisimétrico que aparece ahí proviene del
//!    quiebre de ERA5 en 1979, no del método.
//!
//! Los experimentos 1 a 3 usan solo 1979 en adelante.
//!
//! Requiere `data/stations/<slug>_{pr,era5}.csv` (ver
//! `scripts/experiment_multistation.py`). Desde la raíz del workspace:
//!
//! ```text
//! cargo run --release -p downscale-core --example paper_sensitivity
//! ```
//!
//! Determinista (semilla fija). Escribe CSV en `paper/results/`.

use std::collections::HashMap;
use std::fmt::Write as _;

use downscale_core::metrics::{ks_statistic, mean_bias};
use downscale_core::qdm::QuantileDeltaMapping;
use downscale_core::qm::{Kind, NodePlacement, QuantileMapping};

const STATIONS: [(&str, &str, f64); 9] = [
    ("arica", "Arica", -18.35),
    ("antofagasta", "Antofagasta", -23.45),
    ("la_serena", "La Serena", -29.92),
    ("quinta_normal", "Santiago", -33.45),
    ("concepcion", "Concepción", -36.78),
    ("valdivia", "Valdivia", -39.65),
    ("puerto_montt", "Puerto Montt", -41.44),
    ("coyhaique", "Coyhaique", -45.59),
    ("punta_arenas", "Punta Arenas", -53.00),
];

const N_BOOT: usize = 1000;
const BLOCK: usize = 30;
const SEED: u64 = 20_261_126;

/// Lee `date,value`; descarta filas sin valor, no numéricas o negativas
/// (centinela −9999).
fn read_csv(path: &str) -> Vec<(String, f64)> {
    let text =
        std::fs::read_to_string(path).unwrap_or_else(|e| panic!("no se pudo leer {path}: {e}"));
    text.lines()
        .skip(1)
        .filter_map(|line| {
            let (d, v) = line.split_once(',')?;
            let v: f64 = v.trim().parse().ok()?;
            (v.is_finite() && v >= 0.0).then(|| (d.to_string(), v))
        })
        .collect()
}

/// Parea obs y modelo por fecha, en orden cronológico → (obs, modelo).
/// Inicio del período de análisis: ERA5 tiene un quiebre en 1979 (extensión
/// 1950–1978 frente a la era satelital), ver la sección 4.
const PERIOD_START: &str = "1979";

fn paired(slug: &str) -> (Vec<f64>, Vec<f64>) {
    paired_from(slug, PERIOD_START)
}

/// Como [`paired`], pero solo con fechas desde `start` (ISO, p. ej. "1979").
fn paired_from(slug: &str, start: &str) -> (Vec<f64>, Vec<f64>) {
    let obs = read_csv(&format!("data/stations/{slug}_pr.csv"));
    let era: HashMap<String, f64> = read_csv(&format!("data/stations/{slug}_era5.csv"))
        .into_iter()
        .collect();
    let mut rows: Vec<(String, f64, f64)> = obs
        .into_iter()
        .filter(|(d, _)| d.as_str() >= start)
        .filter_map(|(d, o)| era.get(&d).map(|&m| (d, o, m)))
        .collect();
    rows.sort_by(|a, b| a.0.cmp(&b.0));
    (
        rows.iter().map(|r| r.1).collect(),
        rows.iter().map(|r| r.2).collect(),
    )
}

/// splitmix64: PRNG mínimo y determinista para el bootstrap.
struct Rng(u64);
impl Rng {
    fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }
    fn below(&mut self, n: usize) -> usize {
        (self.next() % n as u64) as usize
    }
}

/// Índices de un bootstrap de bloques móviles de largo `n`.
fn block_indices(rng: &mut Rng, n: usize) -> Vec<usize> {
    let mut idx = Vec::with_capacity(n + BLOCK);
    while idx.len() < n {
        let start = rng.below(n - BLOCK + 1);
        idx.extend(start..start + BLOCK);
    }
    idx.truncate(n);
    idx
}

fn take(v: &[f64], idx: &[usize]) -> Vec<f64> {
    idx.iter().map(|&i| v[i]).collect()
}

fn mean(v: &[f64]) -> f64 {
    v.iter().sum::<f64>() / v.len() as f64
}

fn percentile(sorted: &[f64], p: f64) -> f64 {
    let h = p * (sorted.len() - 1) as f64;
    let lo = h.floor() as usize;
    let hi = h.ceil() as usize;
    sorted[lo] + (h - lo as f64) * (sorted[hi] - sorted[lo])
}

fn ci95(mut v: Vec<f64>) -> (f64, f64) {
    v.sort_by(f64::total_cmp);
    (percentile(&v, 0.025), percentile(&v, 0.975))
}

fn eqm(
    obs_cal: &[f64],
    mod_cal: &[f64],
    target: &[f64],
    nq: usize,
    nodes: NodePlacement,
) -> Vec<f64> {
    QuantileMapping::fit_with_nodes(obs_cal, mod_cal, nq, Kind::Multiplicative, nodes)
        .expect("fit EQM")
        .apply(target)
        .expect("apply EQM")
}

fn qdm(obs_cal: &[f64], mod_cal: &[f64], target: &[f64]) -> Vec<f64> {
    QuantileDeltaMapping::fit_with_nodes(
        obs_cal,
        mod_cal,
        100,
        Kind::Multiplicative,
        NodePlacement::Midpoint,
    )
    .expect("fit QDM")
    .apply(target)
    .expect("apply QDM")
}

fn ks(a: &[f64], b: &[f64]) -> f64 {
    ks_statistic(a, b).expect("ks")
}

fn bias(a: &[f64], b: &[f64]) -> f64 {
    mean_bias(a, b).expect("bias")
}

fn save(name: &str, text: &str) {
    std::fs::create_dir_all("paper/results").expect("crear paper/results");
    std::fs::write(format!("paper/results/{name}"), text).expect("escribir CSV");
}

fn sensitivity(obs: &[f64], model: &[f64]) {
    let split = (obs.len() as f64 * 0.7).round() as usize;
    let (oc, ov) = obs.split_at(split);
    let (mc, mv) = model.split_at(split);

    println!("== 1a. Sensibilidad a cuantiles y nodos (Quinta Normal, split 70/30) ==");
    println!("KS crudo = {:.4}", ks(mv, ov));
    println!(
        "{:>9} {:>10} {:>8} {:>10}",
        "cuantiles", "nodos", "KS", "sesgo"
    );
    let mut csv = String::from("n_quantiles,nodes,ks,mean_bias\n");
    for nq in [10, 25, 50, 100, 250, 500, 1000] {
        for (label, nodes) in [
            ("endpoints", NodePlacement::Endpoints),
            ("midpoint", NodePlacement::Midpoint),
        ] {
            let c = eqm(oc, mc, mv, nq, nodes);
            let (k, b) = (ks(&c, ov), bias(&c, ov));
            println!("{nq:>9} {label:>10} {k:>8.4} {b:>+10.4}");
            writeln!(csv, "{nq},{label},{k:.6},{b:.6}").unwrap();
        }
    }
    save("sensitivity_quantiles.csv", &csv);

    println!("\n== 1b. Sensibilidad a la fracción de calibración (100 cuantiles, midpoint) ==");
    println!(
        "{:>6} {:>8} {:>8} {:>8} {:>10} {:>10}",
        "frac", "n_val", "KS cru", "KS cor", "sesgo cru", "sesgo cor"
    );
    let mut csv = String::from("calib_frac,n_val,ks_raw,ks_cor,bias_raw,bias_cor\n");
    for frac in [0.4, 0.5, 0.6, 0.7, 0.8] {
        let s = (obs.len() as f64 * frac).round() as usize;
        let (oc, ov) = obs.split_at(s);
        let (mc, mv) = model.split_at(s);
        let c = eqm(oc, mc, mv, 100, NodePlacement::Midpoint);
        let row = (ks(mv, ov), ks(&c, ov), bias(mv, ov), bias(&c, ov));
        println!(
            "{frac:>6.1} {:>8} {:>8.4} {:>8.4} {:>+10.4} {:>+10.4}",
            ov.len(),
            row.0,
            row.1,
            row.2,
            row.3
        );
        writeln!(
            csv,
            "{frac},{},{:.6},{:.6},{:.6},{:.6}",
            ov.len(),
            row.0,
            row.1,
            row.2,
            row.3
        )
        .unwrap();
    }
    save("sensitivity_split.csv", &csv);
}

fn bootstrap(obs: &[f64], model: &[f64]) {
    let split = (obs.len() as f64 * 0.7).round() as usize;
    let (oc, ov) = obs.split_at(split);
    let (mc, mv) = model.split_at(split);
    let mut rng = Rng(SEED);
    let (mut k_raw, mut k_cor, mut k_diff) = (Vec::new(), Vec::new(), Vec::new());
    let (mut b_raw, mut b_cor) = (Vec::new(), Vec::new());
    for _ in 0..N_BOOT {
        let ic = block_indices(&mut rng, oc.len());
        let iv = block_indices(&mut rng, ov.len());
        let (oc_b, mc_b) = (take(oc, &ic), take(mc, &ic));
        let (ov_b, mv_b) = (take(ov, &iv), take(mv, &iv));
        let c = eqm(&oc_b, &mc_b, &mv_b, 100, NodePlacement::Midpoint);
        let (kr, kc) = (ks(&mv_b, &ov_b), ks(&c, &ov_b));
        k_raw.push(kr);
        k_cor.push(kc);
        k_diff.push(kr - kc);
        b_raw.push(bias(&mv_b, &ov_b));
        b_cor.push(bias(&c, &ov_b));
    }
    let c = eqm(oc, mc, mv, 100, NodePlacement::Midpoint);
    println!(
        "\n== 2. Bootstrap de bloques móviles (Quinta Normal; B = {N_BOOT}, bloque = {BLOCK} días) =="
    );
    println!(
        "{:<22} {:>9} {:>9} {:>9}",
        "estadístico", "puntual", "IC 2.5%", "IC 97.5%"
    );
    let mut csv = String::from("statistic,point,ci_low,ci_high\n");
    for (name, point, sample) in [
        ("ks_raw", ks(mv, ov), k_raw),
        ("ks_corrected", ks(&c, ov), k_cor),
        ("ks_reduction", ks(mv, ov) - ks(&c, ov), k_diff),
        ("bias_raw", bias(mv, ov), b_raw),
        ("bias_corrected", bias(&c, ov), b_cor),
    ] {
        let (lo, hi) = ci95(sample);
        println!("{name:<22} {point:>+9.4} {lo:>+9.4} {hi:>+9.4}");
        writeln!(csv, "{name},{point:.6},{lo:.6},{hi:.6}").unwrap();
    }
    save("bootstrap_quinta_normal.csv", &csv);
}

fn reverse_split(start: &str, title: &str, file: &str) {
    println!("\n== {title} ==");
    println!("Δobs / Δmod: cambio relativo de la media entre calibración y validación.");
    println!(
        "{:<13} {:<8} {:>7} {:>7} {:>7} {:>7} {:>7} {:>9} {:>9} {:>9}",
        "estación",
        "sentido",
        "Δobs%",
        "Δmod%",
        "KS cru",
        "KS EQM",
        "KS QDM",
        "ses cru%",
        "ses EQM%",
        "ses QDM%"
    );
    let mut csv = String::from(
        "station,lat,direction,obs_change_pct,model_change_pct,ks_raw,ks_eqm,ks_qdm,\
         bias_raw_pct,bias_eqm_pct,bias_qdm_pct\n",
    );
    for (slug, name, lat) in STATIONS {
        let (obs, model) = paired_from(slug, start);
        let half = obs.len() / 2;
        let (o1, o2) = obs.split_at(half);
        let (m1, m2) = model.split_at(half);
        for (dir, oc, mc, ov, mv) in [("directo", o1, m1, o2, m2), ("inverso", o2, m2, o1, m1)] {
            let e = eqm(oc, mc, mv, 100, NodePlacement::Midpoint);
            let q = qdm(oc, mc, mv);
            let mo = mean(ov);
            let rel = |s: &[f64]| 100.0 * bias(s, ov) / mo;
            let row = [
                100.0 * (mean(ov) / mean(oc) - 1.0),
                100.0 * (mean(mv) / mean(mc) - 1.0),
                ks(mv, ov),
                ks(&e, ov),
                ks(&q, ov),
                rel(mv),
                rel(&e),
                rel(&q),
            ];
            println!(
                "{name:<13} {dir:<8} {:>+7.1} {:>+7.1} {:>7.4} {:>7.4} {:>7.4} {:>+9.1} {:>+9.1} {:>+9.1}",
                row[0], row[1], row[2], row[3], row[4], row[5], row[6], row[7]
            );
            write!(csv, "{name},{lat},{dir}").unwrap();
            for v in row {
                write!(csv, ",{v:.4}").unwrap();
            }
            csv.push('\n');
        }
    }
    save(file, &csv);
}

/// En climas hiperáridos la fracción de días húmedos es menor que la
/// resolución de 100 cuantiles: el KS queda bajo aunque el total corregido
/// colapse. Muestra el total corregido en función del número de cuantiles.
fn arid_resolution() {
    println!(
        "\n== 1c. Clima árido: total corregido vs número de cuantiles (split 70/30, midpoint) =="
    );
    println!(
        "{:<13} {:>7} {:>9} {:>8} {:>10} {:>10}",
        "estación", "húm% obs", "cuantiles", "KS", "ses cor%", "húm% cor"
    );
    let mut csv = String::from("station,wet_pct_obs,n_quantiles,ks,bias_pct,wet_pct_cor\n");
    let wet = |v: &[f64]| 100.0 * v.iter().filter(|&&x| x >= 0.1).count() as f64 / v.len() as f64;
    for (slug, name) in [
        ("arica", "Arica"),
        ("antofagasta", "Antofagasta"),
        ("la_serena", "La Serena"),
    ] {
        let (obs, model) = paired(slug);
        let s = (obs.len() as f64 * 0.7).round() as usize;
        let (oc, ov) = obs.split_at(s);
        let (mc, mv) = model.split_at(s);
        for nq in [100, 1000, 5000] {
            let c = eqm(oc, mc, mv, nq, NodePlacement::Midpoint);
            let row = (
                wet(ov),
                ks(&c, ov),
                100.0 * bias(&c, ov) / mean(ov),
                wet(&c),
            );
            println!(
                "{name:<13} {:>7.2} {nq:>9} {:>8.4} {:>+10.1} {:>10.2}",
                row.0, row.1, row.2, row.3
            );
            writeln!(
                csv,
                "{name},{:.4},{nq},{:.6},{:.4},{:.4}",
                row.0, row.1, row.2, row.3
            )
            .unwrap();
        }
    }
    save("arid_quantile_resolution.csv", &csv);
}

/// Cambio de la media entre calibración y validación en el split 70/30
/// (el del caso base), para obs y modelo.
fn period_shift() {
    println!("\n== 1d. Cambio de la media cal → val en el split 70/30 ==");
    println!("{:<13} {:>8} {:>8}", "estación", "Δobs%", "Δmod%");
    let mut csv = String::from("station,obs_change_pct,model_change_pct\n");
    for (slug, name, _) in STATIONS {
        let (obs, model) = paired(slug);
        let s = (obs.len() as f64 * 0.7).round() as usize;
        let d = |v: &[f64]| 100.0 * (mean(&v[s..]) / mean(&v[..s]) - 1.0);
        println!("{name:<13} {:>+8.1} {:>+8.1}", d(&obs), d(&model));
        writeln!(csv, "{name},{:.4},{:.4}", d(&obs), d(&model)).unwrap();
    }
    save("period_shift_70_30.csv", &csv);
}

fn main() {
    let (obs, model) = paired("quinta_normal");
    println!("Quinta Normal: {} días pareados\n", obs.len());
    sensitivity(&obs, &model);
    arid_resolution();
    period_shift();
    bootstrap(&obs, &model);
    reverse_split(
        PERIOD_START,
        "3. Split inverso 50/50, 1979–2018 (EQM y QDM mult, 100 cuantiles, midpoint)",
        "reverse_split.csv",
    );
    // Registro completo: muestra el quiebre de ERA5 en 1979.
    reverse_split(
        "0000",
        "4. Diagnóstico: split inverso 50/50 con el registro completo 1950–2018",
        "reverse_split_1950.csv",
    );
}

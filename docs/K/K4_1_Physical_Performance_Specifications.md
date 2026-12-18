# K4.1 — Physical Performance Specifications (replacing the f_n ≥ 15 Hz "performance class")

**Status: COMPLETED.** All numbers are NEWLY COMPUTED by `src/K4_1_specs.py` (results in `results/K/K4_1_linear_metrics.csv`, `K4_1_td_metrics.csv`, `K4_1_frf.npz`, `K4_1_td_timeseries.npz`; log `logs/K/K4_1_specs.log`). The Stage-3 review found that the Stage-3 "performance class" (f_n ≥ 15 Hz) is not a bandwidth requirement. This task measures what the PLL and current loops actually do, defines quantities that must not be confused, and derives two design classes whose requirements are identical for SSDC-free and SSDC-enabled architectures.

## 1. Design labels used from here on (exact meaning)

| Label | Meaning |
|---|---|
| B0–B5 | Stage-3 baselines: B0 original Phase-A gains; B1 K3 redesign with full feed-forward; B2/B3 reduced feed-forward g = 0.5 / 0.75; B4 = B3 + Stage-2 SSDC (K 2.7, φ −30°, 38 Hz); B5 K3 PLL-only redesign. |
| F5, S3 | Stage-3 relaxed-class winners (best training seed): SSDC-free "all measures" (g, PLL filter, R_v, predictor) and the same plus a saturation-aware SSDC. |
| F5P, S3P | The Stage-3 performance-class winners (f_cl ≥ 200 Hz, f_n ≥ 15 Hz). |
| F5z, S3z, F5Pz, S3Pz | The Stage-3 POST-HOC winners with ζ_PLL ≤ 2. |
| Predictor horizon of the comparators | In Stage 3 it equalled the true delay of each case. Here every comparator is evaluated with T_p = 300 µs fixed (the nominal delay), so a delay mismatch is present whenever the true delay differs. |
| A, B, C, D, ALL, E, F, G | Stage-4 architectures (K4.2). |
| Class R / Class P | Stage-4 design classes defined in §5. |

## 2. Five quantities that are not interchangeable

For the SRF-PLL with gains K_pp = 2ζω_n/ω_b and K_ip = ω_n²/ω_b (unit input voltage), the stand-alone open loop is L(s) = (2ζω_n s + ω_n²)/s²:

| Quantity | Definition used here | Formula / measurement |
|---|---|---|
| Undamped natural frequency f_n | design parameter of the PI gains | f_n |
| Closed-loop −3 dB bandwidth (stand-alone) | first frequency where \|T(jω)\| = 1/√2 for T = L/(1+L) | f_n·√(2ζ²+1+√((2ζ²+1)²+1)) |
| Open-loop gain-crossover (stand-alone) | \|L(jω_c)\| = 1 | f_n·√(2ζ²+√(4ζ⁴+1)); phase margin = 180° + ∠L(jω_c) |
| Dominant-mode frequency | in-band closed-loop eigenvalue of the full grid-connected model with the largest PLL-state participation | Padé-5 eigen-analysis; descriptive label only |
| Measured tracking bandwidth (in grid) | −3 dB point of H(θ_g → δ) in the full linearised grid-connected model (reference 1.0, the DC gain) | frequency response of `CutK4.cl_io` at a declared reference condition |

The last quantity depends on the grid (SCR, delay) and on every other loop, which is why it must be measured, not inferred from f_n.

## 3. Measured PLL and current-loop properties of the comparators (300 µs inner delay)

REF = SCR 3.0 (the strongest training grid, the converter-property reference); WEAK = SCR 1.25. "an." = stand-alone analytic; "meas." = measured in grid.

| Design | f_n | ζ_PLL | an. −3 dB | an. crossover | an. PM | meas. −3 dB REF / WEAK | tracking peak REF / WEAK | dominant PLL mode REF: f / ζ / part. | i_d −3 dB REF / WEAK | delay margin REF / WEAK (µs) | ζ_min REF / WEAK |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B0 | 35 | 0.50 | 63.6 | 44.5 | 52° | 93.0 / 75.3 | 2.09 / 5.83 | 37.2 / 0.38 / 0.80 | 276 / 37 | 930 / 89 | 0.379 / −0.131 |
| B1 | 8 | 0.50 | 14.5 | 10.2 | 52° | 15.0 / 13.4 | 1.56 / 1.98 | 7.1 / 0.47 / 0.96 | 142 / 116 | 2115 / 1842 | 0.469 / 0.352 |
| B3 | 8 | 0.71 | 16.5 | 12.4 | 66° | 18.4 / 17.3 | 1.34 / 1.89 | 6.0 / 0.69 / 0.94 | 155 / 101 | 1787 / 1837 | 0.693 / 0.509 |
| B4 | 8 | 0.71 | 16.5 | 12.4 | 66° | 15.0 / 11.3 | 1.23 / 1.26 | 5.1 / 0.71 / 0.92 | 157 / 109 | 1537 / 1449 | 0.712 / 0.641 |
| B5 | 20 | 0.50 | 36.3 | 25.4 | 52° | 42.1 / 47.8 | 1.69 / 3.07 | 18.9 / 0.45 / 0.90 | 276 / 207 | 916 / 861 | 0.384 / 0.236 |
| F5 | 8 | 0.91 | 18.8 | 15.2 | 74° | 25.8 / 22.5 | 1.31 / 1.61 | 12.1 / 0.91 / 0.37 | 196 / 133 | 1441 / 1761 | 0.907 / 0.811 |
| S3 | 8 | 0.91 | 18.8 | 15.2 | 74° | 20.3 / 15.0 | 1.18 / 1.27 | 3.2 / 0.91 / 0.88 | 157 / 97 | 1676 / 2285 | 0.905 / 0.811 |
| F5P | 15 | 0.78 | 32.3 | 25.1 | 69° | 44.6 / 40.8 | 1.35 / 2.04 | 10.4 / 0.79 / 0.89 | 245 / 176 | 1450 / 1502 | 0.788 / 0.634 |
| S3P | 15 | 1.00 | 37.2 | 30.9 | 76° | 51.7 / 34.1 | 1.18 / 1.35 | 2.1 / 0.98 / 0.62 | 151 / **24** | 1794 / 2445 | 0.954 / 0.815 |
| F5z | 8 | 2.00 | 34.0 | 32.1 | 86° | 49.6 / 28.4 | 1.07 / 1.31 | 19.5 / 0.95 / 0.49 | 117 / **27** | 1801 / 2426 | 0.948 / 0.824 |
| S3z | 8 | 2.00 | 34.0 | 32.1 | 86° | 49.3 / 25.1 | 1.06 / 1.22 | 25.1 / 0.91 / 0.46 | 113 / **25** | 1844 / 2546 | 0.912 / 0.867 |
| F5Pz | 15 | 1.23 | 42.9 | 37.4 | 81° | 65.2 / 43.8 | 1.19 / 1.67 | 29.2 / 0.88 / 0.52 | 151 / **30** | 1752 / 2274 | 0.885 / 0.751 |
| S3Pz | 15 | 1.15 | 40.8 | 35.0 | 79° | 60.1 / 40.6 | 1.17 / 1.45 | 1.1 / 0.99 / 0.67 | 157 / **27** | 1763 / 2360 | 0.927 / 0.823 |

(The full table with F1, F4, S1, S2, F1P, S2P and the noise, frequency-disturbance and voltage-support columns is in `K4_1_linear_metrics.csv`.)

**Findings:**
1. **f_n ≥ 15 Hz does not define a bandwidth class.** F5z (f_n 8 Hz, ζ 2) has a measured tracking bandwidth of 49.6 Hz at REF, more than F5P (44.6 Hz, f_n 15 Hz). The Stage-3 performance class separated designs by a parameter, not by a measured property.
2. **Measured bandwidth is grid-dependent.** It falls by 20–50 % from SCR 3.0 to SCR 1.25 for the high-ζ designs (F5z 49.6 → 28.4 Hz; S3P 51.7 → 34.1 Hz), while the slow designs are hardly affected (B3 18.4 → 17.3 Hz).
3. **The stand-alone analytic bandwidth under-predicts the in-grid bandwidth** by up to 50 % in the fast designs (grid coupling through the PCC voltage adds phase-tracking gain) and over-predicts it in B4/S1/S3, where the SSDC loop reduces the PLL response.
4. **High damping was bought with sluggish current tracking in the weak grid.** The widened-ζ designs and S3P have an active-current −3 dB bandwidth of only 24–30 Hz at SCR 1.25 (F5: 133 Hz; B3: 101 Hz). This is the property a damping-oriented objective trades away, and it is invisible in J_rob.
5. The dominant "PLL" mode label is unreliable for the fast designs: its PLL participation is 0.37–0.52 for F5, F5z, S3z, F5Pz, so the label is descriptive only.

## 4. Time-domain verification (nonlinear, exact delay, limits on, 1 s; `K4_1_td_metrics.csv`)

| Design | 10° jump REF: rise / settle(±1°) / overshoot / peak Δf_est | 10° jump WEAK: rise / settle / overshoot | 25° jump settle REF / WEAK (all survived) | +0.5 Hz step REF: rise / settle | i_q step −0.1 pu REF: rise / settle(±2 %) / overshoot | i_q step WEAK | i_d step +0.1 pu REF: rise / settle |
|---|---|---|---|---|---|---|---|
| B3 | 14.8 / 72.8 ms / 25 % / 1.9 Hz | 16.6 / 113 / 56 % | 73 / 122 ms | 14.8 / 72.6 ms | 2.0 / 21.6 ms / 17 % | 3.8 / 76.2 / 20 % | 1.8 / 28.2 ms |
| B4 | 18.4 / 79.2 / 18 % / 1.8 Hz | 24.8 / 105 / 21 % | 79 / 131 | 18.4 / 79.0 | 2.0 / 19.8 / 19 % | 3.6 / 46.6 / 23 % | 1.8 / 40.0 |
| F5 | 11.2 / 60.8 / 26 % / 2.2 Hz | 12.4 / 69.0 / 47 % | 61 / 104 | 11.2 / 60.6 | 1.8 / 13.8 / 4 % | 2.8 / 41.4 / 10 % | 1.6 / 16.6 |
| S3 | 13.8 / 65.6 / 15 % / 2.3 Hz | 18.6 / 86.0 / 22 % | 66 / 111 | 13.8 / 65.4 | 3.0 / 7.8 / 0 % | 5.2 / 32.4 / 6 % | 3.2 / 34.4 |
| F5P | 6.2 / 35.6 / 26 % / 4.2 Hz | 6.6 / 51.0 / 68 % | 36 / 51 | 6.2 / 35.4 | 1.4 / 11.2 / 15 % | 2.6 / 36.8 / 22 % | 1.2 / 13.6 |
| S3P | 5.8 / 28.0 / 16 % / 4.7 Hz | 8.0 / 41.6 / 26 % | 28 / 56 | 5.8 / 27.8 | 4.2 / 77.0 / 0 % | 7.0 / 84.2 / 0 % | 17.4 / 65.2 |
| F5z | 6.4 / 7.8 / 8 % / 4.7 Hz | 9.2 / 54.0 / 25 % | 8 / 75 | 6.4 / 7.8 | 5.6 / 85.6 / 0 % | 9.4 / 97.2 / 0 % | 11.0 / 70.4 |
| S3z | 6.6 / 8.0 / 6 % / 4.6 Hz | 10.8 / 55.2 / 18 % | 8 / 77 | 6.6 / 8.0 | 4.6 / 82.2 / 0 % | 9.0 / 97.6 / 0 % | 12.0 / 66.4 |
| F5Pz | 4.4 / 25.6 / 18 % / 5.7 Hz | 5.8 / 37.8 / 48 % | 26 / 53 | 4.6 / 25.6 | 4.6 / 85.4 / 0 % | 7.0 / 88.6 / 0 % | 11.2 / 76.2 |
| S3Pz | 4.8 / 25.8 / 16 % / 5.4 Hz | 6.6 / 39.4 / 34 % | 26 / 53 | 5.0 / 25.8 | 4.2 / 82.6 / 0 % | 6.6 / 87.0 / 0 % | 14.8 / 72.4 |

- The frequency-step and phase-jump responses are governed by the same PLL dynamics (rise times agree to 0.2 ms), as expected for a type-2 PLL; the final frequency error is ≤ 0.002 Hz in every case (integral action).
- All 20 designs ride through a 25° phase jump (NERC PRC-029-1 tolerance) at both SCRs; the settling time doubles at SCR 1.25.
- **The linear step-response proxies used in K4.2 were validated against these nonlinear runs**: for the i_q step, rise times agree within 0.2 ms and ±2 % settling times within 1.2 ms over all 14 checked design/condition pairs (`scratch` check, reproduced by `K4_1_specs.py` outputs vs `K4_model.lin_step`).

## 5. Design classes

### 5.1 Literature and grid-code basis (what can and cannot be justified)

| Requirement | Value | Source | Status |
|---|---|---|---|
| Dynamic reactive-current step response: rise time | < 30 ms | SDLWindV 2009 (German system-services ordinance) as cited by Feltes et al., 2010 (Univ. Duisburg-Essen paper) | published requirement |
| Dynamic reactive-current step response: settling time | < 60 ms | same | published requirement; the code's tolerance band (+20 %/−10 % of nominal current) is far wider than the ±5 % of the step used here, so the ±5 % band is an **engineering convention, stated as an assumption** |
| Same, other codes | VDE-AR-N 4120: 60 / 80 ms; Australian NER S5.2.5.5: 40 / 70 ms; IEEE 2800-2022: response ≤ 2.5 cycles, settling ≤ 4 cycles | Aurecon advice report to the AEMC (2022) | published; the strictest (30/60 ms) is adopted |
| Phase-angle jump ride-through | 25° | NERC PRC-029-1 (secondary source: Keentel Engineering summary) | used as a large-signal test, not as a design constraint |
| ROCOF ride-through | 5 Hz/s averaged over 0.1 s | NERC PRC-029-1 / IEEE 2800-2022 (secondary source) | used as a large-signal test |
| PLL bandwidth | "avoid PLL bandwidths between 5 and 30 Hz in very weak grids" | Morris, Ahmed, Egea-Alvarez, IEEE JESTPE 2020 (accepted manuscript, Strathprints 74211) | a design recommendation from one study with outer loops; **no grid code specifies a PLL bandwidth**, so a sensitivity study is used instead of a universal threshold |
| Closed-loop tracking peak | M_T ≤ 2 (6 dB) | classical loop-shaping bound (guarantees PM ≥ 29°, GM ≥ 1.5 for a SISO loop) | engineering convention, stated as an assumption |

### 5.2 Class R — reliability-oriented

Stability in every training case; limits inactive at every operating point; SSDC effort \|H(E→u)\| ≤ 0.5 at every training case; no performance floor. (Large-signal tests, including the 25° jump and ROCOF, are applied in K4.3 to the winners, not in the optimisation.)

### 5.3 Class P — performance-constrained (identical for every architecture)

| ID | Requirement | Where measured | Threshold | Source of threshold |
|---|---|---|---|---|
| P1 | reactive-current step (i_q* → i_q): rise 10–90 % ≤ 30 ms and settling to ±5 % of the step ≤ 60 ms | SCR 3.0 and SCR 1.25, 300 µs (linear Padé-5 proxy, validated §4) | 30 / 60 ms | SDLWindV (Feltes 2010); ±5 % band assumed |
| P2 | measured in-grid PLL tracking bandwidth (−3 dB of θ_g → δ) | SCR 3.0, 300 µs | ≥ B_min = **30 Hz** (main); **20 Hz and 45 Hz** as sensitivity | Morris et al. 2020 (upper edge of the avoided band); no code value exists → sensitivity |
| P3 | PLL tracking peak max\|H(θ_g → δ)\| | SCR 3.0, 300 µs | ≤ 2.0 | M_T ≤ 2 convention |
| P4 (added after the K4.1 audit, §3 finding 4; run as a sensitivity class in K4.2) | active-current tracking bandwidth (−3 dB of i_d* → i_d) | SCR 3.0 **and** SCR 1.25, 300 µs | ≥ 50 Hz | BESS damping application: the current loop is the actuator of any supplementary damping signal, and the 5–15 Hz modes of interest need an actuator bandwidth several times higher (rule of thumb, stated as an assumption) |

Penalty in the optimiser: 10 × the normalised violation, so an infeasible design can never beat a feasible one. P2 and P3 are enforced at the reference condition (SCR 3.0) only; the measured bandwidth of the P-class winners at SCR 1.25 is 20–50 % lower (K4.1 §3 finding 2), which is reported, not constrained. P4 was defined after the K4.1 audit and after the declared K4.2 configuration (see K4.2 §1).

**Which comparators meet Class P (P1–P3) as they stand?** (`K4_comparators.csv`, Stage-4 objective)

| Comparator | P1 rise / settle REF, WEAK (ms) | P2 (Hz) | P3 | violation at B_min 20 / 30 / 45 |
|---|---|---|---|---|
| B4 | 2.0 / 15.3, 3.8 / 24.8 | 15.0 | 1.23 | 0.25 / 0.50 / 0.67 |
| F5 | 1.8 / 2.8, 2.8 / 20.3 | 25.8 | 1.31 | 0 / 0.14 / 0.43 |
| S3 | 3.3 / 5.0, 5.3 / 24.0 | 20.3 | 1.18 | 0 / 0.32 / 0.55 |
| F5P | 1.5 / 9.5, 2.8 / 32.5 | 44.6 | 1.35 | 0 / 0 / 0.01 |
| S3P | 4.3 / 42.5, 7.3 / 49.8 | 51.7 | 1.18 | 0 / 0 / 0 |
| F5z, S3z, F5Pz, S3Pz | 4.5–5.5 / 46–50, 7–10 / 15–57 | 49–65 | 1.06–1.19 | 0 / 0 / 0 |

So the Stage-3 relaxed-class pair (F5, S3) fails P2 at 30 Hz, and the old performance class and the POST-HOC designs pass P1–P3 — but all of the latter would fail P4 at SCR 1.25 (24–30 Hz). The Stage-3 performance-class comparison therefore compared designs that satisfy the PLL requirements while quietly violating an actuator-bandwidth requirement; Class P with P4 is the first class in this project in which both PLL and current-loop performance are explicit.

## 6. Specification table (definitions, units, measurement, motivation, source)

| Quantity | Unit | Measured by | Motivation | Threshold / source |
|---|---|---|---|---|
| Measured PLL tracking bandwidth | Hz | −3 dB of H(θ_g → δ), full linear model, REF | synchronisation speed in the actual grid | P2: 30 Hz (sensitivity 20/45), Morris 2020 |
| PLL tracking peak | – | max\|H(θ_g → δ)\|, REF | estimation-error overshoot / robustness | P3: ≤ 2 (M_T convention) |
| PLL rise / settling to a phase jump | ms | nonlinear 10° jump, δ 10–90 % and ±1° | verification of P2 (same dynamics) | reported |
| Peak frequency-estimation error | Hz | nonlinear 10° jump, max\|Δf_est\| | frequency-measurement quality | reported |
| Frequency-disturbance rejection | pu/rad | peak\|H(θ_g → P)\| 0.3–50 Hz | power swing per grid-angle disturbance | reported |
| Active-current tracking bandwidth | Hz | −3 dB of H(i_d* → i_d), REF and WEAK | actuator bandwidth for damping | P4: ≥ 50 Hz (assumption) |
| Reactive-current step rise / settling | ms | linear proxy (validated), REF and WEAK | grid-code dynamic voltage support | P1: 30 / 60 ms, SDLWindV |
| PCC-voltage response | pu/pu | peak\|H(E → \|V_pcc\|)\| | voltage-support behaviour | reported |
| Noise sensitivity | – / rad s⁻¹ | peak\|H(n_vq → i_d)\|; H2 norm n_vq → Δω (where no feedthrough) | measurement-noise amplification | reported |
| Stability margin | – / µs | in-band ζ_min; exact-delay inner-delay margin with T_p fixed | robustness | ζ_min is the objective; margin reported |
| Current limitation | – | peak current, fraction of time at the limit (K4.3) | feasibility | reported |

## 7. Conclusion of K4.1

The previous f_n ≥ 15 Hz condition is replaced by measured, testable requirements. Because no grid code prescribes a PLL bandwidth, the PLL requirement is treated as a sensitivity parameter (20 / 30 / 45 Hz). The reactive-current requirement comes from a published grid code. The audit also exposed a previously unmeasured trade-off: the designs with the highest robust damping (S3P and all POST-HOC widened designs) have an active-current bandwidth of only 24–30 Hz at SCR 1.25, which is why an actuator-bandwidth requirement (P4) is added as a sensitivity class.

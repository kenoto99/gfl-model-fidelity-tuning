# HIL test protocol (pre-registered) — Access-2026-53483 revision, Reviewer 1 Concern 1

**Status:** declared 2026-12-19 (UTC) before any HIL run; **WITHDRAWN the same day by the PI's decision, no laboratory run was made** (change log entry 2026-12-19). Kept in the repository as the protocol that a future HIL validation would follow. Hypotheses, test matrix, acceptance criteria and analysis script are fixed here; anything changed afterwards is recorded in the change log with the reason, as for every other arm of the project.

**Purpose.** Controller-hardware-in-the-loop (CHIL) validation of the two reference designs of architecture A on a Typhoon HIL real-time plant with the controller executing on the laboratory's DSP. The test asks three questions the simulations cannot: (1) does the real digital controller, with its own ADC, PWM and computation delay, reproduce the step responses of the averaged twin at the two corner conditions; (2) does it lose stability at the delay the sampled-data map predicts, in the mode the map predicts; (3) is it stable at the hold-out conditions that bound each design's minimum damping. What the test cannot show is stated now: the damping ratio of the near-Nyquist branch itself is not identifiable from controller-rate records (it decays within 1–4 samples); the HIL evidence for that branch is, as in the switching EMT, the location and frequency of the stability boundary.

## 1. Plant to build in Typhoon HIL (SI values in `HIL_parameters.json`)

| item | value |
|---|---|
| Rating, voltage, frequency | 1 MVA, 690 V line-line rms, 50 Hz (any other base is acceptable if every pu value below is preserved; report the base used) |
| Converter | two-level VSC, ideal switches, symmetric (triangular-carrier) SPWM at 5 kHz, dc link C_dc = 10.08 mF (H_dc = 10 ms) at V_dc = 1 408 V fed by a regulated dc source |
| Filter | L filter: L_f = 0.2273 mH (X_f = 0.15 pu), R_f = 2.38 mΩ (0.005 pu) |
| Grid | Thevenin source 1.0 pu behind R_g + jX_g with Z_g = 1/SCR pu and X/R = 10 (table in the JSON for SCR 1.1, 1.25, 2, 3, 5) |
| Measurements to the DSP | three-phase converter current (instantaneous sample at the carrier valley) and three-phase PCC voltage. The design assumes the PCC voltage is the **average over the preceding sampling period** (anti-alias); implement as a 200 µs moving average (or oversample and average) and apply the +ω_b T_s/2 rotation in dq as in the reference code. If only instantaneous sampling is possible, say so; the map can be re-evaluated with `meas="inst"`. |
| Operating point | i_d* = I_op cos, i_q* chosen so that |V_PCC| = 1.0 pu with I_op = 1.0 pu (values per SCR in the JSON). Ramp the current reference over 0.2 s after PLL lock, then wait 0.5 s before any event. |
| Simulation step | ≤ 1 µs (Typhoon standard) |

## 2. Controller to run on the DSP (reference: `src/O_emt.py` lines 141–180, reproduced as pseudo-code in `HIL_controller_reference.md`)

Sampling at the carrier valley, T_s = 200 µs. One-sample computation delay (command computed at t_k applied from t_{k+1}): this is the design condition T_di = 300 µs = T_s + T_s/2. Larger delays are produced by holding the command in a FIFO of N extra samples (T_di = 300 + 200 N µs) and, if the PWM unit allows updating at the carrier peak as well, by a half-sample shift (100 µs resolution). **Report the delays actually realisable; the test matrix below assumes 100 µs resolution and lists the 200 µs fallback.**

Blocks, all in pu, in the order executed each sample: Clarke and Park with the PLL angle; v_q first-order low-pass (cut-off `pf` Hz, Tustin) → SRF-PLL PI (gains in the JSON, trapezoidal integrator, trapezoidal angle update θ_{k+1} = θ_k + T_s ω_b (1 + (Δω_k + Δω_{k-1})/2)); current reference with the 1.1 pu circular limit; predictor i_fb = i_dq + T_p (ω_b/X_f)(v_cmd,prev − v_dq − R_f i_dq − jX_f i_dq) using the command actually applied during the previous period; current PI (trapezoidal, conditional integration); v_cmd = PI + g·v_dq + jX_f i_fb − R_v i_fb; circular limit 1.25 pu; rotation by θ + ω_b T_di; normalisation by the measured V_dc; SPWM. No SSDC (K = 0), no notch, no lead for architecture A.

Two parameter sets (JSON): **O-A** (sampled-data objective: f_c 428 Hz, f_z 60 Hz, PLL 10.6 Hz / ζ 0.71, pf 93.7 Hz, g 0.120, R_v 0, T_p 50.3 µs) and **N-A** (continuous exact-delay objective: f_c 500 Hz, f_z 60 Hz, PLL 10.5 Hz / ζ 0.80, pf 126.3 Hz, g 0.189, R_v 0.490 pu, T_p 217.2 µs).

Before any test, fill the **implementation sheet** (section 6): ADC timing, averaging method, PWM update instant, measured loop latency (time from valley to PWM register update), and whether the fractional delay step is available. The response letter will quote these numbers.

## 3. Test matrix (28 runs, record 2.5 s each at ≥ 20 kHz: i_abc, v_pcc,abc, θ_PLL, i_d, i_q, v_cmd,d, v_cmd,q, V_dc, and the DSP's own Δω)

| set | design | SCR | T_di (µs) | event at t = 1.0 s | runs |
|---|---|---|---|---|---|
| H1 step response | O-A, N-A | 1.1 and 5 | 600 | +10° phase step of the grid source | 4 |
| H2 stability boundary | N-A | 5 | 700, 800, 900 (100 µs resolution) — fallback 700, 900 | +10° step, 1.5 s record | 3 |
| | O-A | 5 | 900, 1000, 1100 — fallback 900, 1100 | | 3 |
| | N-A | 3 | 900, 1000, 1100 — fallback 900, 1100 | | 3 |
| | O-A | 3 | 1100, 1200, 1300 — fallback 1100, 1300 | | 3 |
| H3 hold-out corners | O-A, N-A | 1.1/600, 5/500, 2/450, 1.25/300 (training corner) | as listed | +10° step | 8 |
| H0 repeatability | O-A | 5 | 600 | +10° step, repeated 4 times | 4 |

Map predictions (sampled-data map, `RC_delay_margin.csv`): smallest unstable delay N-A 810 µs (SCR 5), 1 020 µs (SCR 3); O-A 1 000 µs (SCR 5), 1 200 µs (SCR 3); first unstable mode 360 / 269 Hz (N-A) and 235 / 182 Hz (O-A). Map predictions at the H3 conditions (sampled map, minimum damping ratio over all modes; `map_predictions_H.json`): O-A 0.301 (1.1/600), 0.306 (5/500), 0.452 (2/450), 0.409 (1.25/300); N-A 0.369, 0.089, 0.264, 0.530. All limiting modes at these conditions are near-Nyquist (1.8–2.5 kHz) and are expected to be stable but not identifiable; the resolvable low-frequency modes at the H1 conditions are O-A 0.347 at 291 Hz and N-A 0.168 at 479 Hz (SCR 5, 600 µs) and the 10–11 Hz PLL mode (ζ 0.37 / 0.51) at SCR 1.1.

## 4. Pre-registered hypotheses and acceptance criteria

* **P1 (H1, primary).** Both designs are stable at both H1 conditions; the HIL q-axis current response matches the averaged twin with NRMSE ≤ 0.15 over 0–100 ms after the step (twin references shipped in `twin_reference/`), after aligning the event instant and the PLL angle convention. The dominant resolvable mode (matrix pencil on i_q over 0–30 ms after the step, 20–600 Hz, largest fitted amplitude) is reported with the map's low-frequency mode beside it (map at SCR 5 / 600 µs: O-A ζ 0.35 at 291 Hz, N-A ζ 0.17 at 479 Hz); frequency agreement within 10 % is part of P1, the damping ratio is reported but is not a pass/fail quantity, because on the averaged twin itself the same estimator returns ζ 0.53 for the 291 Hz mode (decay time 1.6 ms, too short for the window) — this limit is stated now so that it is not read as a disagreement later. At SCR 1.1 the resolvable mode is the 10–11 Hz PLL mode, estimated on the 0–300 ms window and compared within 20 % in ζ and 10 % in frequency.
* **P2 (H2, primary).** For each (design, SCR) pair the HIL converter is bounded at the lowest delay and in a sustained oscillation at the highest; the transition lies within one delay step (±100 µs, or ±200 µs with the fallback resolution) of the map prediction, and the sustained-oscillation frequency is within 10 % of the map's first unstable mode. Classification rule as in RD2: oscillation if the band RMS (100–400 Hz) of the q-axis command over the last 100 ms exceeds 0.10 pu and three times the mean band RMS of the H1/H3/H0 runs (the HIL ripple-and-noise floor); the voltage-limiter duty, if the DSP logs it, is reported alongside. The ordering O-A boundary > N-A boundary must hold at both SCR.
* **P3 (H3).** All 8 runs stable (no limiter-bounded oscillation, equilibrium current within 0.03 pu of the dispatch after 0.5 s).
* **P0 (H0).** Repeatability: NRMSE between repeated O-A runs ≤ 0.05.

Interpretation fixed now: P1 and P2 both met → the manuscript may state that the sampled-data map's predictions of stability, step response and stability boundary are confirmed on hardware-in-the-loop with a real digital controller, and Table 9 gains an HIL row. P2 met with P1 failing on NRMSE only → report the mismatch and its probable source from the implementation sheet; no stronger claim. P2 failing (boundary off by more than the criterion or wrong ordering) → reported as a disagreement with the map, with the measured latency; the engineering interpretation (Section VI-E) is then rewritten around the HIL boundary. Any outcome is reported.

## 5. Data return

One folder per run named `H{set}_{design}_SCR{scr}_Tdi{us}_r{rep}` with the capture as CSV (first column time in s, header row with the signal names above), plus the implementation sheet and a photo of the bench. `HIL_analyze.py` ingests the folder tree, resamples to 20 kHz, computes P0–P3 and writes `HIL_results.csv` and the comparison figures. Raw captures go into the repository under `results/HIL/` with their SHA-256.

## 6. Implementation sheet (to be filled by the lab)

| item | value |
|---|---|
| Typhoon HIL model, firmware, simulation step | |
| DSP / controller board, clock, compiler | |
| ADC sampling instant relative to carrier valley; PCC voltage averaging method | |
| PWM register update instant (valley only / valley and peak) | |
| Measured latency valley → PWM update (oscilloscope), µs | |
| Realisable T_di values used (µs) | |
| Any deviation from the reference controller (e.g. integer arithmetic, anti-windup variant) | |
| Operator, date | |

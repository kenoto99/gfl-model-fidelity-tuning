# J4 — Physical Model and Dynamic SCR Validation

**Gate status: COMPLETED (all requested checks were executed). The outcome is negative for the proposed controllers.**

Once the physically necessary features are added (inner-loop delay, voltage-support operating point, limits):
- No J2 design meets the damping specification in any case.
- The scheduled and "adaptive" controllers perform worse than the pre-declared robust fixed design A.
- No proposed controller shows a reproducible benefit beyond the best fixed design.

Evidence labels:
- **NEWLY COMPUTED**: every number in this report.
- **ASSUMED**: limits, delay value, noise, rate limits and SCR-estimator properties (stated where used).
- **POST-HOC**: labelled where it applies.

An independent reviewer agent spot-checked this report (`docs/J/J_Independent_Review_J3_J4.md`). Its corrections are incorporated: the dt-check count, the limit-cycle range, the no-harm disclosure, the A-vs-none wording, current overshoot, operating-point dependence, the delay sweep, feed-forward removal and provenance.

Every run is preserved. This includes all diverged, limit-cycling, saturated and limit-hitting runs.

## 1. Extended physical model (`src/J4_model.py`, new; `vsc_model.py` unchanged)

| Feature | Implementation | Status |
|---|---|---|
| Voltage-support operating point | \|i*\| = 1.0 pu; i_q* chosen so that \|V_pcc\| = 1; P curtailed (e.g. SCR 1.25: i_d* = 0.952, i_q* = −0.307) | implemented |
| Inner current-loop computation/PWM delay | 1.5·Ts, Ts = 200 µs → **300 µs** (ASSUMED). Applied to the converter voltage in the grid dq frame, i.e. ideal angle compensation at nominal frequency. Linear model: Padé-n per component, well-conditioned (time-scaled) realisation. Time domain: **exact delay buffer**. | implemented |
| Current limit with anti-windup | \|i*\| ≤ 1.1 pu, reactive priority (ASSUMED). Clamping anti-windup on the AC-voltage integrator. | implemented |
| Converter-voltage limit with anti-windup | \|v_cmd\| ≤ 1.25 pu (ASSUMED). Back-calculation on the current-PI integrators (Tt = Kpi/Kii). | implemented |
| AC-voltage loop (M4 only) | Integral control on i_q*, ≈1 Hz crossover at SCR 1.25 (ASSUMED) | implemented |
| SSDC delay | Padé-5 in the linear model; **exact buffer** in the time domain | implemented |
| Dynamic SCR | Time-varying Thevenin Rg(t), Xg(t) with fixed X/R. Filter/grid current is continuous across an impedance step (ASSUMED). | implemented |
| SCR estimation | Pure delay 0.1 s with bias −10 / 0 / +10 % (ASSUMED) | implemented |
| Parameter transfer | Rate limits K ≤ 2 pu/s, φ ≤ 50 °/s (ASSUMED). Un-rate-limited variants are run as an ablation. | implemented |
| Measurement noise | White, σ = 1e-3 pu (50 mHz) on δω at the SSDC input, held for one step. The same seeded sequence is used for every controller in a scenario, so conditions are matched. | implemented |

**Model variants:**

| Variant | Operating point | Inner delay | AC-voltage loop |
|---|---|---|---|
| M0 | unity pf (Phase A–J2 model) | none | no |
| M1 | voltage support | none | no |
| M2 | unity pf | 300 µs | no |
| M3 | voltage support | 300 µs | no |
| M4 | voltage support | 300 µs | yes; limits active in the time domain |

**Consistency check.** M0 rebuilt with the new code reproduces the J2 out-of-sample counts **exactly**, for every controller (`J4_modal_summary.json → M0_vs_J2_consistency`). Examples:
- A: 187 spec / 4857 stable.
- A2: 3826 / 4811.
- B: 6571 / 14562.
- Classical: 418 / 4746.

M0 eigenvalues match `vsc_model` to 1.7e-6 (finite-difference Jacobian). At every operating point used in the linear analysis, the limits are inactive.

**A conditioning defect was found and fixed during development.** A direct `tf2ss` of the Padé polynomial at Td = 300 µs gives matrix entries of order Td⁻⁵. This produced a wrong finite-difference Jacobian: the DC gain of M3 differed from M1. The fix is a time-scaled realisation (Padé for Td = 1, then A/Td, B/Td). After the fix the DC gains agree to 1e-6. The SSDC's own Padé block (`J_common.controller`) was checked separately: its poles equal the polynomial roots to all printed digits.

## 2. Delay representation (`src/J4_delay_validation.py`)

**V1 — Padé-order convergence.** 140 cases: M2/M3 × 5 SCR × 7 controllers × SSDC delay {1, 2.5} ms. Orders n = 1–7 are compared with n = 9:

| n | max \|Δ max Re\| (1/s) | stability flips vs n = 9 |
|---|---|---|
| 1 | 16.3 | **3** |
| 2 | 1.28 | 0 |
| 3 | 0.036 | 0 |
| 5 | 5.2e-6 | 0 |
| 7 | 2.0e-6 | 0 |

First-order Padé (as used in Phases B–F) is inadequate. Padé-5 is converged.

**V2 — direct time-delay simulation vs Padé.** 60 runs on M3: 5 SCR × 6 controllers × SSDC delay {1, 2.5} ms. Exact delay buffers, RK4 at 25 µs, limits off, 0.5 % sag.
- **Stability classification agrees in 60/60 runs**, for both Padé-5 and Padé-9.
- In the 23 runs stable in both models, peak |ΔP| differs by ≤ 0.41 % and IAE by ≤ 2.5 %.

**V3 — SSDC delay margin.** Exact-delay sweep on a 0.25 ms grid vs Padé bisection, M3:

| SCR | controller | Padé-5 margin (ms) | Padé-9 margin (ms) | exact-delay bracket (ms) |
|---|---|---|---|---|
| 1.6 | original fixed (Phase B) | 0.23 | 0.23 | unstable at the first grid point (0.25) |
| 1.6 | A2 | 0.62 | 0.62 | (0.50, 0.75] |
| 1.6 | classical table | 0 (unstable at any delay) | 0 | unstable at 0.25 |
| 2.0 | original fixed (Phase B) | 1.62 | 1.62 | (1.50, 1.75] |
| 2.0 | A2 | 3.56 | 3.56 | (3.50, 3.75] |
| 2.0 | classical table | 0 | 0 | unstable at 0.25 |

Padé-5 brackets agree with the exact-delay simulation in all six cases.

With the 300 µs inner delay included, the SSDC delay margins of the J2-era designs fall **below the 1 ms design delay** at SCR 1.6. The classical equality-target table is unstable at every SSDC delay.

**Time-step check.** The S1 nominal batch was re-run at dt = 12.5 µs (`J4_dynamic_runs_dtcheck.csv`):
- All **23** outcome classifications are identical.
- For runs other than the classical table, differences are ≤ 0.84 % in peak ΔP and ≤ 0.16 % in IAE (sag and post-event windows).
- The classical table's saturated limit cycles differ by ≤ 4.4 % in peak ΔP and ≤ 9.9 % in peak δω.
- The near-noise-floor quantity "peak-to-peak P over the last 0.3 s" of settled runs differs by up to 25 %. The noise sequence differs with dt, and this quantity is used only against a 0.01 pu threshold.

## 3. Modal evaluation on M0–M4 (no re-tuning; J2 out-of-sample set, `J4_modal_summary.json`)

The three success notions are reported separately (mandatory check 2):
- **Nominal success:** spec met at the nominal plant.
- **Robust success:** spec met for all uncertainty cases at that SCR.
- **Stability:** closed-loop max Re < 0.

The "Nominal stable" and "Robust success" columns count SCR values out of 36.

| Variant | Controller | Stable cases | Spec met | Nominal success | Nominal stable | Robust success |
|---|---|---|---|---|---|---|
| M0 | none | 4560/4860 | 0 | 0 | 34 | 0 |
| M0 | A | 4857/4860 | 187 | 0 | 36 | 0 |
| M0 | A2* | 4811/4860 | 3826 | 36 | 36 | 0 |
| M0 | B (×3 errors) | 14562/14580 | 6571 | 18 | 36 | 0 |
| M0 | B2* | 14374/14580 | 8533 | 35 | 36 | 0 |
| M0 | classical table | 14186/14580 | 1246 | 0 | 36 | 0 |
| M1 | A2* | 4843/4860 | 4009 | 36 | 36 | 0 |
| **M3** | none | 4190/4860 | **0** | 0 | 32 | 0 |
| M3 | original fixed | 3050/4860 | 0 | 0 | 23 | 0 |
| M3 | A | **4074/4860** | 0 | 0 | **36** | 0 |
| M3 | A2* | 3384/4860 | 0 | 0 | 26 | 0 |
| M3 | B | 10797/14580 | 0 | 0 | 32 | 0 |
| M3 | B2* | 5158/14580 | 0 | 0 | 10 | 0 |
| M3 | classical table | **614/14580** | 0 | 0 | **0** | 0 |
| **M4** | none | 4175/4860 | 0 | 0 | 32 | 0 |
| M4 | A | 3977/4860 | 0 | 0 | 33 | 0 |
| M4 | A2* | 3276/4860 | 0 | 0 | 25 | 0 |
| M4 | B | 10418/14580 | 0 | 0 | 30 | 0 |
| M4 | B2* | 4794/14580 | 0 | 0 | 9 | 0 |
| M4 | classical table | 526/14580 | 0 | 0 | 0 | 0 |

(* = POST-HOC J2 design.)

**Findings:**
1. **The voltage-support operating point alone (M1) is benign.** It slightly improves every controller.
2. **The 300 µs inner delay changes the problem.**
   - The open-loop converter becomes unstable at SCR ≤ 1.4 on the nominal M3/M4 plant. For example, M3 at SCR 1.25 has max Re +32.6 1/s, compared with −10.0 without the delay.
   - New oscillatory modes appear at ~95–130 Hz and ~160–220 Hz. These have ζ < 0.40 *without any SSDC*: only 50 of 4175 stable M4 cases without SSDC satisfy ζ_all ≥ 0.40.
   - The ζ_all ≥ 0.40 part of the specification is therefore unattainable by any SSDC tuning. This is a property of the plant, not of the controller.
3. **The higher-gain J2 designs destabilise the delay-induced ~100 Hz mode.**
   - Examples: A2 at SCR 1.6 on M4 gives ζ = −0.034 at 93 Hz; the classical table at SCR 2.0 gives ζ = −0.137 at 117 Hz.
   - On M3/M4, every J2-era SSDC design is *less* stable out of sample than no SSDC. This includes A, which loses the fewest cases: 4074 vs 4190 stable cases on M3, and 3977 vs 4175 on M4 (−4.7 %). A's advantage appears only on the nominal plant at SCR 1.25–1.4: no SSDC is nominally unstable there, and A is not.
4. **The classical equality-target "adaptive" table is the worst controller on the physical model.** It is nominally unstable at all 36 SCRs on M3/M4.

**POST-HOC diagnostic re-design on M4** (`src/J4_redesign_M4.py`). Settings:
- Same SSDC structure.
- Same J2 design set (486 cases).
- 750-point grid: K 0.1–3.0, φ ±60°.

Results:
- **0/750 grid points are robustly stable over the design set.** The best worst-case max Re is +22.5 1/s, at K = 0.2, φ = +30°. This coarse grid does **not** prove global infeasibility.
- 95 points satisfy a "no-harm" condition (no design-set case that is stable without SSDC becomes unstable).
- R_stab* itself **fails** this no-harm condition. It newly stabilises 108 design-set cases but destabilises some cases that are stable without SSDC.

Out-of-sample on M4 (4,860 cases):

| Design | Stable cases | Spec met | Stable with ζ_low ≥ 0.55 |
|---|---|---|---|
| none | 4175 | 0 | — |
| R_stab* (0.2, +30°) | **4596** | 0 | 0 |
| R_A2* (0.4, −5°) | 4575 | 0 | 0 |
| A | 3977 | 0 | 155 |
| A2* | 3276 | 0 | 2909 |

The only (post-hoc) improvement available on M4 is a low-gain SSDC that adds stability margin without delivering the PLL-band damping target.

**Diagnostic of the instability mechanism** (`src/J4_ff_filter_diag.py`). A low-pass filter on the PCC-voltage feed-forward does **not** remove the low-SCR instability; it makes it worse:
- No SSDC, SCR 1.25: max Re rises from +32.6 to +53.6 / +85.8 / +101.5 for 1000 / 300 / 100 Hz filters.

Removing the feed-forward entirely (`J_provenance_checks.json → P5`, open loop, nominal M3) is also worse:
- max Re is +59.3 / +53.2 / +45.1 / +30.0 1/s at SCR 1.25 / 1.4 / 1.6 / 2.0 with the 300 µs delay.
- It is already unstable without the delay at SCR ≤ 2.0.

The instability is therefore not an artefact of the feed-forward. It comes from the weak grid combined with the delayed current loop, under *this* current-loop tuning (200 Hz bandwidth, PI zero at 20 Hz, 35 Hz PLL).

Not tested:
- re-tuning the inner loop or the PLL for the delay;
- active damping;
- a control-frame delay model.

Inner-loop redesign is outside the SSDC scope; it is listed as required future work.

**Sensitivity to the assumed inner delay** (`J_provenance_checks.json → P4`; nominal M3, Padé-5; requested by the independent review):

| Inner delay | No SSDC | Design A |
|---|---|---|
| 0 µs | stable down to SCR 1.25 | stable; ζ_all 0.395–0.467 |
| 100 µs | unstable at SCR 1.25 (+1.4 1/s) | stable; ζ_all 0.21–0.39 at SCR 1.25–2.0 |
| 300 µs (assumed) | unstable at SCR 1.25 and 1.4 | stable; ζ_all 0.004–0.09 |
| 400 µs | | unstable at SCR 1.25–1.6 |
| 500 µs | | unstable at SCR 1.25–2.0 |

The qualitative conclusions hold for any inner delay ≥ about 100 µs:
- the ζ_all ≥ 0.40 specification becomes unattainable;
- the open-loop converter becomes unstable at SCR 1.25.

The quantitative boundaries depend on the assumed delay. Least-damped mode frequencies quoted above are saved in `J_provenance_checks.json → P2`.

## 4. Dynamic SCR transitions (`src/J4_dynamic.py`; 230 runs on M4 with all physical features, matched noise)

**Scenarios:**

| ID | Event | Notes |
|---|---|---|
| S1 | step 3.0 → 1.4 | |
| S2 | ramp 3.0 → 1.25 over 1 s | |
| S3 | step 1.4 → 2.5 | grid strengthening |
| S4 | step 2.0 → 1.25 | |
| S5 | step 2.5 → 1.1 | below the design range; labelled OUT_OF_RANGE |

- A 3 % grid-voltage sag follows each SCR event.
- Two plants are used: P0 nominal; P1 adverse corner within the design set (PLL ωn ×1.15, X/R 20, current-loop bandwidth ×0.75, SSDC delay 2 ms).

**Outcome definitions:**
- **Diverged:** any of the following.
  - A non-finite state.
  - |i| > 5 pu.
  - A PLL pole slip, |δ − δ0| > 2π.
  - |δω| > 0.2 pu for more than 20 ms. The persistence window is used because an impedance step causes a brief algebraic δω spike.
- **Limit cycle:** bounded, but peak-to-peak P over the last 0.3 s ≥ 0.01 pu.
- **Settled:** otherwise.

Outcomes (rate-limited schedules, all estimation errors pooled; figure `figJ4_03_dynamic_outcomes.png`):

| Controller | Settled | Limit cycle | Diverged | Runs |
|---|---|---|---|---|
| none | 2 | 0 | 8 | 10 |
| original fixed (Phase B) | 2 | 3 | 5 | 10 |
| Phase F robust fixed | 2 | 2 | 6 | 10 |
| Phase F reviewer fixed | 2 | 2 | 6 | 10 |
| **Robust Fixed A** (pre-declared) | **5** | 0 | 5 | 10 |
| Robust Fixed A2* | 2 | 2 | 6 | 10 |
| R_stab* (M4 post-hoc) | 4 | 0 | 6 | 10 |
| R_A2* (M4 post-hoc) | 4 | 0 | 6 | 10 |
| Robust Schedule B | 6 | 8 | 16 | 30 |
| Schedule B2* | 1 | 13 | 16 | 30 |
| Classical "adaptive" (offline table) | **0** | 15 | 15 | 30 |

Per matched condition:

- **P0 nominal, drops to 1.4 / 1.25 (S1, S2, S4):**
  - A settles in all three.
  - No SSDC diverges in all three.
  - The post-hoc M4 designs settle in S1 and S2 but diverge in S4.
  - Every schedule (B, B2*, classical) ends in a saturated limit cycle (peak-to-peak P 0.27–0.58 pu) or diverges, for all estimation errors.
- **Mechanism for the schedules:**
  - Before the drop they hold the high-SCR, higher-gain parameters.
  - The 0.1 s estimation delay plus the rate limit keep those parameters active at low SCR, where they destabilise the delay-induced mode.
  - The resulting large-amplitude saturated oscillation persists after the parameters reach the low-SCR table values.
- **Classical table before any event:** it enters a saturated ~40 Hz oscillation already at the initial SCR 3.0, before the event (`figJ4_04_timeseries_S1.png`). This is consistent with its nominal instability at every SCR on M4 (§3).
- **P1 adverse corner, drops to ≤ 1.4:** every controller diverges, including no SSDC.
- **S5 (out of range, to SCR 1.1):** every controller diverges.
- **S3 (grid strengthening):** all fixed designs settle.
  - Every SSDC *increases* the post-sag peak |ΔP|: 0.042–0.064 pu vs 0.036 pu without SSDC (nominal plant), with near-equal IAE.
  - B2* (errors 0 / +10 %) and the classical table end in limit cycles even though the grid became stronger.
- **Saturation:**
  - 227 of 230 runs touch at least one limit: SSDC clip 214, converter-voltage limit 215, current limit 87.
  - Most of these are brief contacts at the SCR step; limit cycles saturate continuously.
  - The current limit acts on the **references**. The actual current transiently reaches 1.27 pu (1.16 pu in settled runs). No over-current protection or trip is modelled, so diverging runs would in practice trip earlier.
- **Bumpless transfer:**
  - With rate limits, the parameter-induced jump in u is ≤ 1.8e-5 pu.
  - Without rate limits it reaches 0.034 pu.
  - Rate limiting did not change any outcome class (B2*, classical table: identical classes with and without it). Bumpless transfer is achieved but is not the binding problem.
- **Frozen-parameter linear check vs time-domain outcome:** they agree in 217 of 230 runs. All 13 disagreements are frozen-*stable* runs that nevertheless diverged:
  - ten runs in S5 (A, B ×3, B2* ×6), where the final current is 1.088 pu, close to the 1.1 pu limit;
  - two post-hoc M4-design runs in S4 (R_stab*, R_A2*);
  - one R_stab* run in S1 on the P1 plant.

  These are large-signal (region-of-attraction or limit) failures that a linear study cannot see.
- **Operating-point dependence.** The modal set (§3) linearises at the voltage-support point of each SCR (|i*| = 1). The dynamic runs end at the point the AC-voltage loop reaches with i_d* held at its pre-event value. This is why A is nominally unstable at SCR 1.25–1.35 in §3 (M4) yet frozen-stable and settled in S2/S4. Conclusions about A at SCR ≤ 1.35 are therefore operating-point dependent.
- **Timing of divergence flags.** 90 of 126 divergences are flagged 19–23.5 ms after the SCR step, i.e. when the 20 ms persistence window expires: δω never returns below 0.2 pu after the step. The independent reviewer re-ran five key runs without the persistence rule, and all five kept their classification.
- **Limited coverage.** There is one noise seed per scenario, two plants, and a 0.6 s post-sag window.

## 5. Mandatory methodological checks

1. **Global infeasibility not claimed.** J2's coarse grid and the J4 M4 grid show no robustly feasible point *on those grids* only.
2. **Nominal success, robust success and stability are reported separately** (§3 table, `J4_modal_summary.json`).
3. **Post-hoc items are labelled** (R_stab*'s failure of its own no-harm test is disclosed in §3):
   - A2* and B2* (from J2);
   - R_stab* and R_A2* (J4 M4 re-design, chosen after J2 designs failed);
   - the persistence window in the divergence criterion (added after a smoke test flagged algebraic spikes at the SCR step as divergence);
   - the frozen-check operating-point correction. A first version linearised at the wrong i_d*. The divergence criterion was also revised twice (see CHANGELOG_J). The superseded dynamic runs were overwritten, not archived; their outcome classes were identical to the reported run, as checked in the session.
4. **Every failed, unstable and saturated run is preserved** (`J4_dynamic_runs.csv`, `J4_modal_eval.csv.gz`).
5. **No online-adaptation claim.**
   - All scheduled controllers are offline tables indexed by a delayed, biased SCR estimate.
   - The "classical adaptive" controller is the Phase C equality solution tabulated offline at 36 SCR values (J2 evaluation), interpolated.
6. **No benefit beyond the best fixed design.**
   - The best fixed design on the physical model is A (pre-declared max-min).
   - No schedule improves on A in any matched dynamic condition.
   - On the modal set, B has more stable cases than A in absolute count, but it is evaluated with three estimation-error variants. Per variant it averages 3473 of 4860 vs A's 3977 (M4).
   - The post-hoc low-gain M4 designs increase modal stability counts but did not beat A in the dynamic tests.
7. **VQLS stays a secondary diagnostic.** No J4 result uses or supports VQLS.

## 6. Verdict for J4

The J2-era controller designs **do not survive** a physically realistic model:
- A 300 µs converter delay creates modes that the SSDC cannot damp to the specification. Higher SSDC gain destabilises them.
- The low-SCR converter (SCR ≤ 1.4) is unstable without SSDC on M3/M4. Only the low-gain, pre-declared robust fixed design A restores stability in the nominal dynamic tests.
- Scheduling and the classical "adaptive" table are harmful under realistic estimation delay.

The defensible statement supported by J4 is narrow: a low-gain fixed PLL-frequency SSDC, tuned by max-min over an uncertainty set, can extend the nominal stable region of a delayed GFL converter at SCR 1.25–1.4, but it does not achieve the damping targets and fails at an adverse corner of the design set.

## Files

| Kind | Files |
|---|---|
| Code | `src/J4_model.py`, `src/J4_controllers.py`, `src/J4_modal.py`, `src/J4_delay_validation.py`, `src/J4_dynamic.py`, `src/J4_redesign_M4.py`, `src/J4_ff_filter_diag.py`, `src/make_J4_report.py` |
| Data | `results/J/J4_modal_eval.csv.gz` (364,500 rows), `J4_modal_summary.json`, `J4_pade_convergence.csv`, `J4_exact_vs_pade.csv`, `J4_delay_validation.json`, `J4_dynamic_runs.csv` (230 runs), `J4_dynamic_runs_dtcheck.csv`, `J4_dynamic_timeseries.npz`, `J4_dynamic_meta.json`, `J4_redesign_M4.json`, `J4_redesign_M4_grid.csv`, `J4_ff_filter_diag.json`, `J4_summary.json` |
| Figures | `figures/J/figJ4_01_modal_by_variant.png`, `figJ4_02_delay_validation.png`, `figJ4_03_dynamic_outcomes.png`, `figJ4_04_timeseries_S1.png`, `figJ4_04_timeseries_S3.png`, `figJ4_05_M4_redesign_grid.png` |

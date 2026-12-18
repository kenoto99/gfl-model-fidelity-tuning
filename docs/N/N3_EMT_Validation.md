# N3.1–N3.2 — Independent switching EMT validation

Code: `src/N3_emt.py` (EMT model), `src/N3_run.py` (declared cases, tolerances, comparison), `src/N3_dq_largesignal.py` (dq nonlinear counterpart of the large-signal cases). Declaration: `results/N/N3_declaration.json` (written by the run, after the pilot on Phase-M reference designs and before any N1-winner EMT run; change log 23:45). Results: `results/N/N3_EMT_cases.csv`, `N3_EMT_sensitivity.csv`, `N3_EMT_timeseries.npz`, `N3_dq_largesignal.csv`, `N3ssdc_EMT_cases.csv` (supplementary SSDC-effect check), `N3pilot_*` (pilot, kept, not evidence).

## 1. Independence of the model

The N3 EMT was written for Phase N and imports nothing from the dq models (`K_cutmodel`, `K_sim*`, `M_model`, `N2_model`) or from the Phase-L/M EMT (`M_emt.py`); it shares only the *design* formulas (`design_gains`, `lead_lag_vec`) that define what controller is being tested.

| aspect | linear / dq models (Phases K–N) | Phase-L/M EMT (`M_emt.py`) | **N3 EMT** |
|---|---|---|---|
| frame | rotating dq, complex phasors | abc network, dq control | abc network (per-phase state space), αβ → dq control |
| network | algebraic L divider (N2: C/LCL states) | exact exponential RL update, algebraic PCC divider | general linear state space (L / C / LCL), **trapezoidal** integration with the EMF at both step ends; PCC = state-derived node voltage |
| DC link | none (ideal) | stiff source | **capacitor C_dc (H = 10 ms) + voltage-regulating source (20 Hz)**; modulator normalised by the measured V_dc |
| PWM | none | 2-level SPWM 5 kHz | 2-level SPWM 5 kHz (same carrier timing) |
| delays | exact continuous T_di, T_d | sampled: 1 T_s computation + PWM | sampled: 1 T_s computation + PWM (≈ 1.5 T_s = 300 µs) |
| PLL | continuous | forward-Euler | **trapezoidal** integrator and angle |
| current PI anti-windup | back-calculation | back-calculation | **conditional integration** |
| PCC-voltage measurement | ideal | period average + group-delay rotation | period average + group-delay rotation (default) or **instantaneous** (sensitivity) |
| filters | L, C, LCL (N2) | L | L, C, LCL |
| limits | 1.1 pu reactive priority, 1.25 pu voltage, SSDC ±0.10 | same specification | same specification |

## 2. Pre-declared cases and tolerances

Designs: the training-selected DE winners of architectures A (SF_ALL, seed 3005) and B (SSDC_F, seed 3007; its optimiser set K = 0.000). Cases: L1/L2 (L filter, SCR 1.25 / 3.0, +2° grid phase jump), L3 (SCR step 3 → 1.25), L4 (0.3 pu sag, 150 ms, SCR 1.25), C1 (L + 5 % PCC capacitor, SCR 3, phase jump), X1 (LCL with passive damping, SCR 3, phase jump). Tolerances: equilibrium P, Q 0.02 pu, |V| 0.02 pu, |I| 0.03 pu; dominant mode 15 % / 0.10 in damping (only when the linear response has a resolvable oscillatory component, ≥ 5 % of its peak); transient peak |ΔP| 0.10 pu; waveform NRMSE of Δω_PLL ≤ 0.25 and its peak within 10 %; stability classification identical. Modes and waveforms are compared on a ripple-free twin (period-averaged converter voltage, everything else identical); equilibrium, limits and classification on the switching run.

## 3. Results — all cases

| design | case | EMT class (switching) | linear prediction | equilibrium |ΔP|,|ΔQ|,|ΔV|,|ΔI| (pu) | dominant Δω_PLL mode EMT vs linear (f Hz, ζ) | waveform NRMSE | verdict |
|---|---|---|---|---|---|---|---|
| A | L1 SCR 1.25 | stable | stable | 0.0015, 0.0026, 0.0016, 0.0006 | 9.60/0.624 vs 9.31/0.633 | 0.062 | **pass** |
| A | L2 SCR 3 | stable | stable | 0.0006, 0.0014, 0.0003, 0.0004 | 7.23/0.806 vs 7.14/0.803 | 0.070 | **pass** |
| A | L3 SCR 3 → 1.25 | stable (P_end 0.746) | dq nonlinear: survives, P_end 0.746; peak ΔP EMT 0.514 vs dq 0.554 | — | — | — | **pass** |
| A | L4 sag 0.3 pu | lost (P_end −0.37, V-limit 39 %) | dq nonlinear: diverges at 1.057 s | — | — | — | models agree (both lose); envelope outside tolerance; **design fails the sag** |
| A | C1 C_PCC 5 % | unstable (1.65 kHz, |v_cmd| at limit) | unstable (1.50 kHz, ζ −0.10; 174/192 hold-out cases unstable) | no common equilibrium | — | — | **pass** (classification) |
| A | X1 LCL | unstable | unstable (ill-posed on 162/192, unstable 192/192) | — | — | — | **pass** (classification) |
| B | L1 | stable | stable | 0.0008, 0.0013, 0.0005, 0.0006 | 9.70/0.618 vs 9.42/0.627 | 0.063 | **pass** |
| B | L2 | stable | stable | 0.0005, 0.0015, 0.0004, 0.0002 | 7.40/0.797 vs 7.30/0.794 | 0.073 | **pass** |
| B | L3 | stable (P_end 0.745) | dq: survives, P_end 0.746; peak ΔP 0.521 vs 0.555 | — | — | — | **pass** |
| B | L4 | lost | dq: diverges at 1.056 s | — | — | — | models agree; envelope outside tolerance; **design fails the sag** |
| B | C1 | unstable (1.65 kHz) | unstable (1.50 kHz) | — | — | — | **pass** (classification) |
| B | X1 | unstable | unstable | — | — | — | **pass** (classification) |

12/12 cases agree in classification with the appropriate reference (caveat below) (linear model for L1/L2/C1/X1, the dq nonlinear model for L3/L4 — *review N4-7:* the dq comparator script was written after the EMT batch had run, and the coded linear-classification flag of L4 is False because a small-signal model cannot classify a 0.3 pu sag; the L4 transient peaks differ by more than the 0.10 pu tolerance — EMT one-cycle peak 1.52 pu vs dq 1.67 pu, instantaneous-power peaks differ more — so L4 passes only on survival, not on the envelope); 4/4 small-signal cases pass equilibrium (worst 0.0026 pu), dominant-mode (worst 3.1 % / 0.009) and waveform criteria; large-signal peaks agree within 0.04 pu for L3 only. The near-Nyquist least-damped linear mode (≈ 1.69 kHz, ζ 0.69 at SCR 3) was not resolvable in the 40 ms dq-command record of the twin (no component within 15 %), so its damping is verified only by the sampled-data model (N1_verify) — stated, not counted as a pass.

**Why the Phase-M dominant-mode gate (1/9) failed and this one passes.** The pilot on the Phase-M reference designs (`N3pilot_EMT_cases.csv`) reproduced the Phase-M situation: the linear 2° responses of those designs are over-damped (dominant oscillatory amplitudes 10⁻⁵–10⁻¹⁰ of the response), so the matrix pencil fitted switching ripple and noise (spurious 50–500 Hz components with ζ ≈ 0) — the mode criterion was ill-posed, not the models in disagreement. The N1 winners have a genuine 7–10 Hz PLL/grid mode with ζ 0.6–0.8 that both models resolve, and they agree within 3 %.

## 4. Sensitivity (declared): time step and sampling, case L2

| design | EMT step | PCC measurement | class | P_pre | |V| | |I| | equilibrium vs linear |
|---|---|---|---|---|---|---|---|
| A | T_s/50 | period average | stable | 0.995 | 1.000 | 0.997 | pass |
| A | T_s/100 | period average | stable | 0.997 | 1.000 | 1.000 | pass |
| A | T_s/200 | period average | stable | 0.997 | 1.000 | 1.000 | pass |
| A | T_s/100 | **instantaneous** | **unstable** | 0.658 | 1.059 | 0.646 | **fail** (V-limit 44 %) |
| B | T_s/50 | period average | stable | 0.995 | 1.000 | 0.997 | pass |
| B | T_s/100 | period average | stable | 0.997 | 1.000 | 1.000 | pass |
| B | T_s/200 | period average | stable | 0.997 | 1.000 | 1.000 | pass |
| B | T_s/100 | **instantaneous** | **unstable** | 0.662 | 1.059 | 0.649 | **fail** |

Time-step convergence is satisfactory. The sampling result is a physical finding, not a numerical one: with an L filter the PCC voltage is an algebraic divider of the *switched* converter voltage, so an instantaneous sample at the carrier valley contains PWM ripple; with the high feed-forward gains of these designs (g ≈ 0.7–0.8) the ripple is fed back into the command and the converter loses its operating point. The designs therefore require an anti-aliased (period-averaged) PCC-voltage measurement — an implementation requirement that the averaged linear model cannot reveal. (The "dominant mode" column of the switching sensitivity runs is switching ripple and is not used.)

## 5. Supplementary: is the SSDC effect reproduced? (`N3ssdc_EMT_cases.csv`)

The training-selected B design has K = 0, so §3 cannot test an SSDC effect. Supplementary check (labelled, not pre-declared in §2): the two B runs with the largest gains (seed 3003, K = 1.07; seed 3006, K = 0.74), each simulated with its K and with K = 0 (same inner loop), cases L1–L3.

| design | case | ζ of the dominant mode, K on → K = 0, EMT | same, linear | SSDC effect EMT / linear |
|---|---|---|---|---|
| s3003 | L1 SCR 1.25 | 0.618 → 0.587 | 0.625 → 0.597 | +0.031 / +0.028 |
| s3003 | L2 SCR 3 | 0.773 → 0.767 | 0.771 → 0.766 | +0.006 / +0.005 |
| s3006 | L1 SCR 1.25 | 0.534 → 0.371 | 0.564 → 0.393 | **+0.163 / +0.171** |
| s3006 | L2 SCR 3 | over-damped (N/A) | over-damped | — |

The EMT reproduces the sign and size of the SSDC effect on the 10–15 Hz PLL/grid mode within 0.01 in damping. So the SSDC does what it is designed to do on the mode it targets; the reason it brings no improvement in N1 is that this mode is not the limiting one once the full admissible spectrum is counted (N1_Fair_Optimization.md), and that an SSDC-free design reaches the same low-frequency damping by other means.

## 5a. Design adequacy (review N4-8)

"Pass" in §3 means *model agreement*, not *design adequacy*. Both N1 winners (and, by the same mechanism, both architectures) lose their operating point on a 0.3 pu, 150 ms sag at SCR 1.25 and when the PCC voltage is sampled instantaneously; the hold-out set also contains steady-state PCC voltages down to 0.72 pu (V_ref / X/R variations). These are deficiencies of the optimised designs (no fault-ride-through logic, no anti-aliasing requirement in the design problem), common to A and B.

## 5b. Near-Nyquist modes and longer delays (post hoc, review N4-2/N4-7; `N3_delay_check.csv`)

With an extra whole-sample controller delay (T_di = 500 / 700 µs) the EMT shows a lightly damped mode at the Nyquist frequency (500 µs: 2500 Hz, ζ 0.071–0.087) or near it (700 µs: 1838 Hz, ζ 0.092–0.094) at SCR 5 for the A/B DE winners and the A CMA winner — less damped than both linear models (0.14–0.15) at SCR 5 (at SCR 1.25 more damped), identical for A and B within 0.002. *After S2-1:* restricting the fit to components above 1 kHz missed the least-damped EMT modes at 700 µs (≈ 428 Hz, ζ 0.055–0.059 for the A/B DE and A CMA winners) and the CMA B design's behaviour; the full-spectrum EMT ablation (`N3_basin_ablation.csv`) gives at SCR 5: A DE / A CMA min ζ 0.073–0.074 (500 µs) and 0.055–0.058 (700 µs); B CMA (K 0.59) 0.476 / 0.160; same design with K = 0: 0.454 / 0.164; SF_ALL / SF_PLEAD NM designs from the same basin 0.18 (a 2.5 kHz component; median over fits 0.43–0.44) / 0.151–0.163. The low-feed-forward basin is more robust at long delays in the EMT, and that robustness does not depend on the SSDC. The 600 µs hold-out delay cannot be produced by the EMT's delay structure (1 computation sample + ½ PWM sample + whole extra samples gives 300/500/700 µs) — *corrected after S2-2: 600 µs is 3 samples at 5 kHz, but not a delay this EMT structure can realise.* Details and consequences: N1_Corrected_Objective §6.

## 6. Gate N3.2

| item | status |
|---|---|
| independently formulated EMT with DC link, PWM, discrete control, PLL, L/C/LCL, delay, grid impedance, limits, anti-windup, sampling | done |
| cases and tolerances declared before the N1-winner EMT runs | done (after a labelled pilot) |
| equilibrium, dominant mode, damping, transient envelope, classification, boundary | pass for the small-signal L cases; classification agreement for all 12; large-signal envelope within tolerance for L3 only (L4 outside) |
| Phase-M 1/9 dominant-mode result investigated | explained (over-damped reference responses; criterion N/A) |
| time-step and sampling sensitivity | done; time-step robust; instantaneous sampling destabilises (implementation requirement) |
| stability boundary in EMT | not run as a sweep; the boundary statements rest on the linear model and the C/LCL classification agreement |

Gate N3.2: **MET for the L-filter small-signal cases (300 µs) and for the stability classification under C/LCL; NOT MET for the L4 envelope; at long delays (500/700 µs) both linear models deviate from the EMT** (§5b), which therefore invalidates the frozen objective's mode-set rule (N1_Corrected_Objective §6).

# L2B — Independent EMT (Switching) Model Validation of the Averaged dq Model

**Formal gate status (under the pre-declared tolerances, switching model): NOT COMPLETED.**
**Post-hoc attribution (labelled, not part of the gate): the failures are produced by the switching-sideband noise floor of the instantaneous-power measurement, not by a dynamic difference; with the PWM replaced by its period average (every other element of the independent abc discrete-time model unchanged) all 28 Ts = 200 µs cases pass every declared tolerance.** Both statements are reported, in that order, as the Phase-L brief requires.

Code: `src/L2_emt.py` (model), `src/L2_emt_compare.py` (declared comparison), `src/L2_emt_posthoc.py` (post-hoc diagnostic), `src/make_L2_figs.py`. Data: `results/L/L2_tolerances.json` (declared before any comparison result was computed), `L2_emt_compare.csv` (44 cases), `L2_emt_rules.csv` (delay-sensitivity and SSDC-effect rules), `L2_emt_failed_runs.csv`, `L2_emt_timeseries.npz`, `L2_emt_posthoc.csv`, `L2_emt_posthoc_timeseries.npz`, `L2_emt_compare_meta.json`, `run1_before_vcomp/` (first comparison run, superseded, kept), logs in `results/L/logs/`. Figures: `figures/L/figL2_01_traces.png`, `figL2_02_peakdP.png`, `figL2_03_delay.png` (manifest `figL2_manifest.json`).

## 1. The independent model

`L2_emt.py` is a three-phase abc switching model written from scratch; it imports from the project only the two *design* formulas (`design_gains`, `lead_lag_vec`) that define the controller gains, never the dq model's right-hand sides.

| Element | Implementation | Assumption (documented) |
|---|---|---|
| Base | S_B = 1 MVA, V_LL = 690 V, 50 Hz; amplitude-invariant pu | — |
| Converter | 2-level VSC, ideal switches, constant DC link V_dc = 2·1.25·V_pk | stiff DC source; the controller's 1.25 pu magnitude limit coincides with the linear SPWM limit m = 1 |
| PWM | SPWM, symmetric triangular carrier, f_sw = 1/T_s, compared every EMT step dt = T_s/100 (2 µs at 200 µs) | — |
| Network | L filter (X_f 0.15, R_f 0.005 pu) → PCC → Thevenin grid (SCR, X/R = 10) → stiff EMF; per-phase L di/dt = v_x − e_x − R i with the exact exponential update; PCC voltage = algebraic divider | no filter capacitor (same topology as the dq model); no neutral path |
| Events | EMF amplitude sag, EMF phase jump, grid-impedance step | applied to the EMF at t_e = 1.2 s |
| Sampling | regular sampling at the carrier valley (synchronous, ripple-free current sample); PCC voltage = average over the previous period; one-sample computation delay; command held one period | the period average is rotated by +ω_b T_s/2 (its known group delay) — see §3 "run 1". This imposes the dq model's frame convention (instantaneous PCC voltage) on the EMT; a converter that averages without compensating would operate at run 1's point (ΔQ ≈ 0.03 pu at SCR 1.25), with the same dynamics. |
| Controller | discrete SRF-PLL (Euler), optional PLL input filter (Tustin), discrete PI current control with decoupling, PCC feed-forward g, virtual resistance R_v, first-order predictor (residual formed with the voltage applied during the period that produced the measured current), back-calculation anti-windup at 1.25 pu, reactive-priority current limit 1.1 pu, SSDC chain (washout → LPF → N_d-sample delay → lead-lag, Tustin) with ±0.10 clip, angle compensation of 1.5 T_s | the same structure as the dq model, discretised independently |
| Start-up | zero states; PLL synchronises with zero current for 0.2 s; references ramped over 0.4 s; the model reaches its own equilibrium (no initial-condition injection) | — |
| Outputs | 1 ms moving averages of instantaneous p = v_pcc·i, q, current amplitude; PLL frequency; SSDC output; sampled current peak; one-cycle fundamental phasors (P₁, Q₁, V₁, I₁) | — |

Cost: ≈ 30 s of wall time per simulated second for up to ~30 runs vectorised (2 CPUs); the declared comparison (44 cases) took 608 s, the post-hoc run 285 s.

## 2. Declared protocol (before any result)

`results/L/L2_tolerances.json`, written before the first event comparison was run. Reference: `K_sim4` (continuous dq, RK4 25 µs, exact delays) with inner delay T_di = 1.5 T_s. Cases: the two **Stage-4** P30A winners (ALL_SSDCfree|P30A and F_ALL+SSDC|P30A with K = 0.68 — the Phase-K designs, since L2 preceded L3), the two Stage-4 class-R winners, and the Stage-2/3 comparators F5 and S3; the L3 winners are covered by the addendum in §6 × SCR {1.25, 3.0} × {10 % sag 100 ms, 10° phase jump}; T_s ∈ {100, 200, 400} µs for the P30A designs; F_ALL+SSDC|P30A also with K = 0. Metrics and tolerances: equilibrium P ±0.02 / Q ±0.03 pu; identical stability class; peak ΔP within 15 % (sag) / 20 % (jump) or 0.02 pu; IAE within 25 % or 0.005 pu·s; dominant mode (matrix pencil on [t_e+0.12, t_e+1.1]) f within 15 % or 1 Hz, ζ within 0.10; peak current within 5 %; delay-sensitivity ordering; SSDC-effect sign and ±0.02 pu. Gate rule: every case must pass equilibrium, stability, peak ΔP and peak current, and ≥ 80 % of the comparable cases must pass mode and IAE.

## 3. Runs, in order

**Run 1 (`run1_before_vcomp/`, superseded).** Equilibrium failed in 44/44 cases: EMT P 0.973/Q 0.346 vs dq 0.952/0.307 at SCR 1.25 (1.006/0.099 vs 0.998/0.068 at SCR 3). Diagnosis (`e6` scratch test, reproduced in `L2_emt.py` docstring): the PLL locks to the *period-averaged* PCC voltage, which lags the voltage at the sampling instant by ω_b T_s/2 = 1.8°; the current reference is therefore rotated by −1.8° relative to the true PCC voltage, which at SCR 1.25 raises the reactive injection by 0.03 pu and the PCC voltage to 1.033 pu (predicted ΔV ≈ X_g·ΔI_q = 0.8·0.03 = 0.024; observed 0.033). The dq model has no measurement average, so its frame is the instantaneous voltage. The measurement was therefore referred to the sampling instant by the known group delay (`v_comp=True`), a standard delay compensation. This is a correction of a definitional inconsistency with a first-principles prediction that was confirmed (P 0.9517/Q 0.3059 after the change), **not** a tuning to the results; it was made after the declaration and is recorded as such. The switching-harmonic contribution was excluded as the cause by an averaged-PWM run (same offset without switching).

**Run 2 (declared comparison, `L2_emt_compare.csv`).** Results against the declared tolerances:

| Metric | Pass | Comment |
|---|---|---|
| Equilibrium (P, Q) | **44/44** | max |ΔP| 0.004, |ΔQ| 0.005 pu; fundamental-component P₁/Q₁/V₁ agree with the dq equilibrium to ≤ 0.004 pu |
| Stability class | **44/44** | no divergence in either model (`L2_emt_failed_runs.csv`: none) |
| Peak current | **44/44** | EMT 0.3–3.1 % above dq |
| Peak ΔP | **22/44** | EMT above dq in every case by 0.01–0.04 pu (sag at SCR 1.25: 0.21–0.23 vs 0.17–0.19; phase jump at SCR 3: 0.04–0.05 vs 0.02–0.03) |
| IAE of P | **0/44** | EMT exceeds dq by 0.006–0.02 pu·s in every case |
| Dominant mode (declared window) | **0/25** comparable | the EMT fit returns 100–400 Hz with ζ ≈ 0, the dq fit 3–11 Hz with ζ 0.7–0.9 |
| Delay-sensitivity ordering | 2/8 | the dq peaks differ by < 0.005 pu across T_s (below the EMT noise floor), so the ordering is not resolvable |
| SSDC effect (F|P30A, K vs K = 0) | 3/4 | effects of −0.001 … −0.017 pu in the EMT vs 0 … −0.011 in dq; the sign disagrees in the one case where the dq effect is exactly 0 |

**Gate rule applied: NOT COMPLETED** (peak ΔP fails in 22 cases; IAE and mode below 80 %).

**Post-hoc diagnostic (`L2_emt_posthoc.py`, designed after run 2 was examined; labelled POST-HOC).** The pre-event standard deviation of the 1 ms-averaged instantaneous power in the switching model is 0.008–0.016 pu (zero in the dq model). Its origin (clarified by the reviewer, L6-10): with an L filter and no capacitor, the PCC voltage is the algebraic divider, i.e. L_g/L = 84 % of the *switched* converter voltage at SCR 1.25, so the instantaneous product v_pcc·i carries intermodulation products of the PWM sidebands that a 1 ms average only partly removes (they appear at 100–400 Hz in the 1 kHz output). This is a property of the L-filter topology of the whole study, not of the output rate; a real plant with an LCL filter or a capacitive PCC would show a much smaller floor. The averaged-PWM diagnostic below removes it. This floor adds ≈ 2–3σ to any peak, ≈ σ·1.2 s to the IAE, and dominates the matrix-pencil fit once the physical mode has decayed (the declared window starts 0.12 s after the event, by which time a ζ ≈ 0.8 mode at 5 Hz has decayed to < 2 %; the window was declared for lightly damped modes and was a poor choice for these designs). Re-running the 28 T_s = 200 µs cases with the PWM replaced by its period average — everything else (abc network, sampling, averaging, delays, discrete controller, limits) unchanged — gives:

| Metric (averaged-PWM EMT vs dq, declared tolerances) | Pass |
|---|---|
| Peak ΔP | **28/28** (max difference 0.002 pu, sag; 0.007 pu, jump) |
| IAE | **28/28** (max difference 0.0002 pu·s) |
| Max |ΔP(t)| over [t_e−0.2, t_e+1.2] | 0.009–0.030 pu (the sag-step instant dominates: the EMT applies the sag at the EMF point-on-wave, the dq model as an envelope step) |
| Dominant mode, one-cycle-averaged P, window [t_e+0.03, t_e+0.8] (post-hoc fit) | sag cases: f within 0.1–1.8 % and ζ within 0.005 of the dq fit in all 14 sag cases (e.g. ALL|P30A SCR 1.25: 4.64 Hz / ζ 0.746 vs 4.68 / 0.745; F5: 5.52 / 0.703 vs 5.58 / 0.698; S3: 5.45 / 0.672 vs 5.50 / 0.673); phase-jump cases: within the declared f/ζ tolerances in 10 of 14, the other 4 have peak ΔP ≤ 0.03 pu where neither fit is reliable |
| SSDC effect, F|P30A (K vs K = 0), cases SCR 1.25 sag / 1.25 jump / 3.0 sag / 3.0 jump | averaged EMT −0.0110 / −0.0024 / −0.0000 / −0.0008 pu vs dq −0.0110 / −0.0018 / −0.0002 / 0.0000 — ≤ 0.001 pu apart (sign agrees where the effect is resolvable) |

The switching-model excess is therefore attributable to the measurement floor. The *physically* correct comparison quantity for an averaged model is the fundamental-frequency (or period-averaged) power, which the declared protocol did not specify; a re-declared protocol would have to state it. Rather than re-declare after seeing the data, the formal gate is left NOT COMPLETED and the evidence above is offered for the reviewer's judgement.

## 4. What the comparison does and does not establish

Established (independently of the gate wording):
- the equilibrium / power flow of the dq model is reproduced by a from-scratch abc switching model to ≤ 0.005 pu at both SCRs, for all six designs;
- all 44 switching cases and all 28 averaged-PWM cases are stable where the dq model is stable (no disagreement in the stability class);
- the current peaks agree within 3 %; the transient shape agrees to ≤ 0.03 pu in every averaged-PWM case and the dominant mode of the sag response (frequency within 2 %, damping within 0.005) agrees in all 14 sag cases;
- the effect of the SSDC on the sag/jump excursion is the same (≤ 0.001 pu apart) in the EMT and the dq model — i.e. the Stage-4 null result on the SSDC is not an artefact of the averaged model;
- the delay sensitivity over T_s = 100–400 µs is small in both models (< 0.01 pu in dq, within the noise floor in the EMT): the EMT does not reveal a delay effect that the exact-delay dq model misses at these delays.

Not established:
- the dominant-mode comparison under the declared window (fails as declared);
- any statement about a *damping/stability boundary* — the brief asks for it, but none of the compared designs is close to instability in these cases, so the boundary itself was not located in the EMT (it would require a sweep to the stability limit — an open item, O-L2-1 below);
- behaviour with a DC-link dynamic, a filter capacitor (LCL), dead time or measurement noise: not modelled (assumptions table).

## 6. Addendum — the L3 class-P30A winners (added after the L6 review, issue L6-4)

`src/L2_emt_L3winners.py` → `results/L/L2_emt_L3winners.csv`: ALL_SSDCfree|P30A (L3), F_ALL+SSDC|P30A (L3, K = 1.584) and F with K = 0, at SCR {1.25, 3.0} × {10 % sag, 10° jump}, T_s = 200 µs, switching and averaged PWM, against K_sim4. Results are summarised in `L6_Issue_Response_Matrix.md` (L6-4) and in L_FINAL_REVIEW Q1.

## 5. Open items carried to L_Unresolved_Issues

- O-L2-1: stability-boundary sweep in the EMT (increase delay or decrease SCR until instability in both models and compare the boundary) — not done; the Phase-L priority rule placed L3/L4 ahead once L2 had reached the state above.
- O-L2-2: re-declaration of the comparison quantity (fundamental or period-averaged power) for the switching model, with the mode window tied to the expected damping; until done, the formal L2B gate stays NOT COMPLETED.
- O-L2-3: LCL filter / DC-link / dead-time variants of the EMT.

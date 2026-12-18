# M4B — Independent Switching-EMT Validation

Protocol: `M0_Preregistered_Protocol.json` blocks M4B_EMT and M4B_tolerances_redeclared (declared before any Phase-M EMT run; two pre-run amendments in `M0_Change_Log.md` 11:32 and 12:10: replicated switching runs, and the sag mode window after the sag clears). Code: `src/M_emt.py` (= Phase-L `L2_emt.py` + the optional PLL notch/lead discretised with Tustin; independent abc implementation, inspected in M0: it imports no dq right-hand side), `src/M4_emt.py`. Results: `M4_EMT_Comparison.csv` (25 cases), `M4_EMT_ensemble_raw.csv` (100 switching runs), `M4_EMT_boundary.csv`, `M4_EMT_boundary_cases.csv`, `M4_EMT_ssdc_effect.csv`, `M4_EMT_sensitivity.csv`, `M4_EMT_summary.json`, `M4_emt_timeseries.npz`. Wall: 190 s (main, vectorised 25 cases × 4 replicas) + 512 s (sensitivity).

## 1. Model specification (as run)

| Item | Setting |
|---|---|
| Converter | 2-level VSC, ideal switches, stiff DC link V_dc = 2 × 1.25 × V_pk (1 MVA / 690 V base) |
| PWM | SPWM, symmetric triangular carrier, **f_sw = 1/T_s = 5 kHz** (T_s 200 µs); sensitivity at 10 kHz (T_s 100 µs) |
| Integration | exact exponential RL update, **dt = T_s/100 = 2 µs**; sensitivity dt = T_s/200 = 1 µs |
| Filter / network | L filter (X_f 0.15, R_f 0.005 pu), algebraic PCC, Thevenin grid (SCR, X/R 10), stiff EMF; **no filter capacitor** |
| Sampling / delay | regular sampling at the carrier valley; PCC voltage = previous-period average with group-delay compensation (+ω_b T_s/2); one-sample computation delay; command held one period; 1.5 T_s angle compensation |
| Controller | discrete SRF-PLL (Euler), Tustin PLL filter / notch / lead, PI current control with decoupling, feed-forward g, R_v, predictor (residual with the voltage applied in the previous period), back-calculation anti-windup at 1.25 pu, reactive-priority current limit 1.1 pu, SSDC chain (washout → LPF → N_d-sample delay → lead-lag) with ±0.10 clip |
| Initialisation | zero states; PLL pre-synchronisation 0.2 s; reference ramp 0.4 s; event at 1.2 s; horizon 2.4 s |
| Reference model | `K_simM` averaged dq with T_di = 1.5 T_s, same limits |
| Replication | each switching case = 4 replicas with g × (1 + k·10⁻¹⁵), k = 0..3, exposing the switching-pattern realisation spread (M0 finding: rms 0.012 pu in cycle-averaged P); metrics on the replica mean, SD reported |
| Comparison quantity | cycle-averaged (20 ms) active power in both models (EMT: one-cycle DFT fundamental P₁; dq: 20 ms block mean) |

Designs: the training-selected winners SSDC_F|EXP (K = 0.05, seed 1003), SF_ALL|EXP (seed 1005), SF_ALL|BASE, SSDC_F|BASE (K = 2.09), and SSDC_F|EXP with K = 0. Scenarios: 10 % sag, 20 % sag, 10° jump, SCR 3→1.25, SCR 3→1.1, and the stability-boundary sweep SCR 3 → {1.3, 1.2, 1.1, 1.05, 1.0}.

## 2. Results against the pre-declared tolerances (`M4_EMT_summary.json`)

| Criterion (declared) | Result | Pass |
|---|---|---|
| Equilibrium P within 0.02, Q within 0.03 pu | max |ΔP| 0.0014, |ΔQ| 0.0016 pu | **25/25** |
| Stability / synchronism class identical | identical in 25/25 cases (all 4 replicas agree in every case; diverged dq cases appear as `wrong_equilibrium` in the EMT, which is the same loss-of-synchronism outcome under the EMT's classification) | **25/25** |
| Peak ΔP within max(20 %, 0.02 pu) | EMT mean minus dq: −0.003 … +0.040 pu (−0.5 … +27 %; the three cases above 15 % are the small 10° jump peaks, 0.03–0.04 pu, where the 0.02 pu floor applies; the 0.040 pu / 6 % case is the SSDC_F\|BASE SCR 3→1.1 step); 24/24 comparable cases (the 25th is a diverged pair) | **24/24** |
| Dominant mode f within max(15 %, 1 Hz), ζ within 0.10, when dq peak ≥ 0.02 | **1/9** comparable cases pass under the 12:10 pre-run amendment (< 20 Hz rule); 1/14 under the frozen protocol text (gate 66 % instead of 76 %, review M6-12); in 16 cases the dq fit returns no oscillatory mode (the response is non-oscillatory, ζ > 0.87 in the linearisation) and in the 9 fitted cases the EMT matrix-pencil "dominant mode" is a 5–25 Hz residual of the cycle-averaged ripple with ζ 0.04–0.72 — the declared mode criterion is not informative for critically damped responses (the Phase-L finding, repeated with the re-declared window) | 1/9 |
| SSDC effect (K vs K = 0, peak ΔP) same sign when |dq effect| ≥ 0.005, within 0.01 pu | dq effect −0.0001…−0.0043 pu (below the sign threshold in all 5 scenarios), EMT mean −0.0008…−0.0028, pooled replica SD 0.005–0.016 | **5/5** (the SSDC effect of the EXP winner is zero in both models within the realisation spread) |
| Stability boundary (lowest final SCR that settles) identical on the grid | SSDC_F\|EXP 1.1 = 1.1; SF_ALL\|EXP 1.1 = 1.1; SF_ALL\|BASE **1.2 = 1.2**; SSDC_F\|BASE 1.1 = 1.1; SSDC_F\|EXP K = 0 1.1 = 1.1 | **5/5** |
| **Gate** (equilibrium, class and boundary all agree AND ≥ 80 % of peak + mode comparisons pass) | 25/33 = 76 % of peak + mode comparisons | **NOT MET** (by the mode criterion) |

Sensitivity (`M4_EMT_sensitivity.csv`): with dt = T_s/200 and with T_s = 100 µs (f_sw 10 kHz) the equilibrium, class and peak criteria pass in 8/8 cases; peak ΔP changes by ≤ 0.02 pu between settings; the mode fits remain non-comparable. Replica SD of the peak ΔP: 0.000–0.017 pu (largest for the SCR 3→1.1 step).

## 3. Reading

- The averaged dq model and the switching EMT agree on every quantity that is defined for these responses: operating point, synchronism/stability class, excursion envelope (within 6 %), the SCR stability boundary — including the one design-discriminating boundary result, that the BASE-bound SSDC-free design loses synchronism at SCR 1.1 while the BASE-bound SSDC design and both EXP designs do not — and the (null) SSDC effect at EXP.
- The declared gate fails only through the "dominant oscillatory mode" criterion, which presupposes an oscillatory response; the P30A designs are critically damped (ζ_min 0.87–0.99 in the linearisation) and the fit extracts ripple. This is the second time (Phase L U-L2-2) that a mode criterion has been declared for responses that have no mode; it is reported as declared and not re-declared post hoc. A future protocol should condition the mode test on the linearised damping (e.g. ζ < 0.7) or replace it with an envelope-decay metric.
- **Independence caveat (brief, M4B):** this is model-internal cross-validation of the project's own plant by an independent implementation; it is not independent physical validation (M5A). The switching EMT also inherits the L-filter / no-capacitor assumption, which M5A §3 shows to be optimistic for PLL-driven weak-grid limits.

## 4. Effect of converter delay and of the SSDC in the EMT

- Delay: at T_s 100 µs (f_sw 10 kHz, T_di 150 µs) vs 200 µs (300 µs) the peak ΔP of the EXP winners changes by ≤ 0.008 pu (20 % sag) and ≤ 0.02 pu (SCR step) in both models; both EXP designs remain settled.
- SSDC: removing the SSDC from the SSDC_F|EXP winner (K 0.05 → 0) changes no outcome and no peak by more than 0.003 pu in either model; the SSDC_F|BASE winner (K 2.09) vs SF_ALL|BASE: EMT peaks 0.176/0.458/0.016/0.319/0.691 vs 0.182/0.577/0.041/0.388/(lost) — the Phase-L BASE-bound SSDC large-signal benefit is reproduced in the switching model, and so is its disappearance at EXP (SF_ALL|EXP 0.169/0.450/0.033/0.331/0.723).

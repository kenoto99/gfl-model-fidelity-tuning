# J2 — Robust Inequality-Constrained SSDC Design: Methodology and Results

**Evidence label:** NEWLY COMPUTED (`src/J2_robust_opt.py`, `src/J_common.py`; settings fixed in `results/J/J2_config.json` before the runs). Model: Phase A plant (unchanged) with the Padé-5 controller delay adopted in J1. All damping thresholds are illustrative research thresholds, not standards. Terminology per J1-15: the target mode is a PLL–weak-grid (slow-interaction converter-driven) oscillation.

## 1. Summary

1. **No constant or scheduled (K, φ) SSDC of the Phase B–F structure satisfies the illustrative specification robustly.** The specification is ζ ≥ 0.55 for every oscillatory mode below 80 Hz (dq) and ζ ≥ 0.40 for every mode below 400 Hz. The design set is SCR 1.25–3.0 × PLL ω_n ±15 % × X/R 5–20 × current-loop gain ±25 % × delay 0.5–2 ms. None of the 2035 coarse-grid designs reaches robust margin m_U ≥ 0; the best is m_U = -0.287. 100 designs meet the specification on the nominal plants (T_d = 1 ms). The binding uncertainty is the controller delay combined with a faster PLL at the weakest grid (§4).
2. **Two defensible design philosophies give different answers.**
   - **Max-min robust design** (rule A, pre-declared): θ_A = (0.59, +0.5°), a low-gain design. It is stable in 4857/4860 out-of-sample cases but meets the specification in only 187.
   - **Nominal performance subject to robust stability** (rule A2, post-hoc): θ_A2 = (1.22, -18.5°). It meets the specification in 3826/4860 cases, with 49 unstable cases, all outside the design ranges.
   - θ_A2 lies close to the reviewer's (1.30, −15°) found in Phase F.
3. **Scheduling helps only within the max-min philosophy.**
   - Max-min: the robust schedule B raises the out-of-sample specification count from 187 (fixed A) to 2217 (exact SCR) or 1776–2578 (±10 % SCR error). Stability stays about the same (4854 stable). The gain is at stronger grids.
   - Nominal performance: the schedule B2 (2851 cases) does **not** beat the fixed A2 (3826).
   - Supervisory max-min retuning with exact SCR knowledge reaches 2589.
4. **The Phase C equality-target adaptive controller is the weakest damping design** once the delay is modelled adequately: 418/4860 cases. Its controller-mode damping sits at ≈ 0.36–0.38, below the 0.40 threshold (J1-01).
5. **Time-domain differences between the damping designs are small.**
   - On the 3 % sag the integrated |ΔP| differs by a few percent between designs at each SCR.
   - Peak |ΔP| at SCR 1.25 ranges from 0.0665 to 0.0759 pu.
   - Higher damping mainly shortens settling.
   - The linearised predictions agree with the nonlinear simulations to within 5.7 % (peak ΔP), 3.2 % (IAE) and 0.40 ms (settling).

## 2. Formulation (replaces the equality targets of Phase C)

- **Decision variables:** θ = (K, φ), with K ∈ [0.1, 3.0] and φ ∈ [-45.0°, 45.0°]. The controller structure is unchanged: washout 0.5 s, LPF 200 Hz, delay T_d (Padé-5), lead-lag giving φ at 38 Hz. Input δω_PLL, output Δi_d*.
- **Per-closed-loop margin:** m = min(ζ_low − 0.55, ζ_all − 0.4).
  - ζ_low is the smallest damping of oscillatory modes with f_dq < 80 Hz.
  - ζ_all is the smallest over all oscillatory modes with \|λ\| < 2π·400 (the poles of the Padé approximant lie above 460 Hz, J1-C5).
  - Unstable loops are assigned m ≤ −0.40 − 10⁻³·max Re λ, and guard violations (max Re > −1 s⁻¹) m ≤ −10⁻³.
  - These are **inequalities**. No mode tracking is needed, and the controller-mode damping is no longer driven down to a setpoint.
- **Robust objective:** maximise m_U(θ) = min over the uncertainty set U.
- **Uncertainty set U (design):** SCR [1.25, 1.4, 1.6, 2.0, 2.5, 3.0]; PLL ω_n × [0.85, 1.0, 1.15]; X/R [5.0, 10.0, 20.0]; current-loop gain × [0.75, 1.0, 1.25]; T_d [0.5, 1.0, 2.0] ms. Full factorial: 162 plants × 3 delays = 486 closed loops per design.
- **Control-effort constraint:** peak \|Δi_d*\| ≤ 0.05 pu for the 3 % sag on the linearised nominal plants at SCR [1.25, 1.4, 1.6, 2.0, 3.0].
- **Delay robustness:** enforced through T_d ∈ U (up to 2 ms). The delay margin (largest stable T_d, Padé-5, bisection) is reported as an objective.
- **Search:** exhaustive coarse grid K [0.3, 3.0, 0.05], φ [-45.0, 45.0, 2.5] (2035 designs), then local refinement ±0.1 in K (step 0.01) and ±5.0° in φ (step 0.5°). Every optimised controller received the same grid, refinement budget, model information and uncertainty set.
- **Multi-objective metrics** (coarse grid, linear model, nominal plants, T_d = 1 ms, exact modal-decomposition simulation, horizon 1.2 s): worst peak \|ΔP\|, mean IAE, worst settling to \|ΔP\| < 0.002 pu, peak and RMS Δi_d*, minimum delay margin.

**Design rules.**
- **A (pre-declared):** theta_A = argmax m_U subject to peak effort <= 0.05 pu (coarse grid, then local refinement around the best coarse point).
- **A2 (post-hoc, added after the grid showed rule A infeasible):** theta_A2 = argmax m_nom (nominal plants, Td = 1 ms) subject to robust STABILITY over the full design set (all closed loops max Re <= -1) and peak effort <= 0.05 pu.  Same coarse grid and the same local refinement budget as rule A.
- **B (pre-declared):** SCR in {0.9, 1.0, 1.1} x node (scheduling-variable error +-10 %), other uncertainties as the design set; nodes [1.25, 1.5, 2.0, 3.0]; linear in SCR for K and phi, clamped; rule A at each node.
- **B2 (post-hoc, symmetric to A2):** rule A2 at each node with the node's local set.
- **Supervisory max-min retune (B, offline):** robust retuning at each frozen evaluation SCR with SCR known exactly (local set {SCR} x other uncertainties); offline/supervisory, not continuous.
- None of these is a continuous real-time adaptive controller; all are offline or supervisory parameter selections at frozen operating points (time-domain parameter updating is J4).

## 3. Designs

| design | θ = (K, φ) | m_U (design set) | ζ_low / ζ_all worst over U | m_nom (nominal) | worst peak \|ΔP\| (pu) | worst settling (s) | peak effort (pu) | min delay margin (ms) |
|---|---|---|---|---|---|---|---|---|
| A max-min fixed | (0.59, +0.5°) | -0.278 | 0.272 / 0.156 | -0.205 (grid) | 0.0667 | 0.0320 | 0.0183 | 4.30 |
| A2 fixed* (nominal perf. + robust stability) | (1.22, -18.5°) | -0.536 | 0.014 / 0.003 | 0.020 | 0.0713 | 0.0150 | 0.0243 | 3.09 |

Robust schedule B (max-min per node) and B2* (nominal performance + robust stability per node):

| node SCR | B: θ | B: local m | B: worst case (SCR, ω_n×, X/R, α×; T_d) | B2*: θ | B2*: nominal margin at node | B2*: max Re over local set |
|---|---|---|---|---|---|---|
| 1.25 | (0.62, +1.5°) | -0.363 | ((1.125, 1.15, 20.0, 0.75), 0.0005) | (0.79, -8.5°) | -0.100 | -1.79 |
| 1.5 | (0.59, +3.0°) | -0.223 | ((1.35, 1.15, 20.0, 1.25), 0.002) | (1.76, -26.0°) | 0.174 | -1.01 |
| 2.0 | (0.82, -6.0°) | -0.068 | ((1.8, 1.15, 20.0, 1.25), 0.002) | (2.95, -33.5°) | 0.223 | -2.02 |
| 3.0 | (1.54, -15.5°) | 0.029 | ((3.3000000000000003, 0.85, 5.0, 1.25), 0.0005) | (3.00, -23.0°) | 0.214 | -2.01 |

Supervisory max-min retune at each frozen SCR (exact SCR): the local margin reaches ≥ 0 only for SCR ≥ 2.25 (`results/J/J2_supervisory.json`). At weaker grids, no (K, φ) satisfies the specification over the remaining uncertainty, even with exact SCR knowledge.

**Pareto set.** Among the 195 coarse-grid designs that are robustly stable over U and respect the effort limit, 158 are non-dominated in the 7 objectives (m_U, m_nom, worst peak ΔP, mean IAE, worst settling, peak effort, delay margin; `results/J/J2_pareto.csv`). The set spans low-gain/high-delay-margin designs (K ≈ 0.6, delay margin ≈ 4 ms, m_nom < 0) to designs that meet the nominal specification (K ≈ 1.1–1.25, φ ≈ −10…−20°, delay margin ≈ 3.1 ms, worst-case ζ ≈ 0). With seven objectives most robustly stable designs are non-dominated, so the Pareto set itself discriminates weakly; the informative projection is nominal versus robust margin (figJ2_02). No design dominates; choosing one is a value judgement between nominal damping and robustness, which this report does not make for the reader.

## 4. Why the robust specification is infeasible (decomposition)

Margin of candidate designs when only one uncertainty dimension is spread over its design range (SCR always over 1.25–3.0; others nominal):

| design | nominal (Td 1 ms) | Td only | PLL wn only | X/R only | current-loop bw only | all but Td (Td 1 ms) | full design set |
|---|---|---|---|---|---|---|---|
| PhaseB_fixed | -0.100 | -0.208 | -0.128 | -0.101 | -0.101 | -0.139 | -0.388 |
| F_robust_fixed | +0.048 | -0.290 | -0.133 | +0.039 | -0.072 | -0.168 | -0.617 |
| F_reviewer_fixed | +0.033 | -0.242 | -0.089 | +0.028 | -0.021 | -0.147 | -0.439 |
| J2A_robust_fixed | -0.211 | -0.241 | -0.213 | -0.214 | -0.224 | -0.233 | -0.278 |
| J2A2_nominal_perf_robust_stab | +0.020 | -0.172 | +0.011 | +0.019 | +0.019 | -0.169 | -0.536 |
| nominal_best_coarse | +0.059 | -0.292 | -0.137 | +0.050 | -0.089 | -0.232 | -0.623 |

The delay spread (0.5–2 ms) alone makes every design infeasible: designs that meet the nominal specification have a delay margin of only 2.2–3.3 ms (nominal plant, worst SCR), and their damping degrades steeply as the delay approaches it. The PLL-bandwidth spread is the second binding dimension. X/R matters little. With an adequate delay model, the illustrative 0.55/0.40 thresholds are therefore not achievable robustly with this two-parameter SSDC on this plant. A richer controller structure, a lower delay, or relaxed thresholds would be needed, and that conclusion is itself a result.

## 5. Out-of-sample evaluation (wider than the design set)

Evaluation set: SCR 1.25–3.0 (step 0.05) × PLL ω_n × [0.8, 1.0, 1.2] × X/R [5.0, 10.0, 20.0] × current-loop gain × [0.7, 1.0, 1.3] × T_d [0.5, 1.0, 1.5, 2.0, 2.5] ms = 4,860 closed loops per controller. Every dimension extends beyond the design ranges. The schedules are also evaluated with ±10 % SCR-estimate error.

| controller | stable | spec met | spec met within design ranges¹ | unstable within design ranges¹ | 5th pct of ζ_low | 5th pct of ζ_all | median ζ_all | where instabilities occur (T_d, ω_n, SCR band: count) |
|---|---|---|---|---|---|---|---|---|
| No SSDC | 4560/4860 | 0 | 0/2592 | 64 | -0.021 | -0.021 | 0.293 | Td 0.5 ms, wn x1.2, SCR<1.5: 42; Td 1.0 ms, wn x1.2, SCR<1.5: 42; Td 1.5 ms, wn x1.2, SCR<1.5: 42 |
| Phase B fixed (0.825, 0°) | 4826/4860 | 884 | 215/2592 | 0 | 0.463 | 0.194 | 0.492 | Td 2.5 ms, wn x1.2, SCR<1.5: 28; Td 2.0 ms, wn x1.2, SCR<1.5: 6 |
| Phase F robust fixed (1.80, −26°) | 4763/4860 | 3508 | 2361/2592 | 0 | 0.319 | 0.110 | 0.603 | Td 2.5 ms, wn x1.2, SCR<1.5: 45; Td 2.0 ms, wn x1.2, SCR<1.5: 31; Td 2.5 ms, wn x1.2, SCR>=1.5: 15 |
| Reviewer fixed (1.30, −15°) | 4797/4860 | 3678 | 2363/2592 | 0 | 0.456 | 0.156 | 0.575 | Td 2.5 ms, wn x1.2, SCR<1.5: 43; Td 2.0 ms, wn x1.2, SCR<1.5: 17; Td 2.5 ms, wn x1.2, SCR>=1.5: 3 |
| J2-A max-min fixed | 4857/4860 | 187 | 0/2592 | 0 | 0.373 | 0.318 | 0.470 | Td 2.5 ms, wn x1.2, SCR<1.5: 3 |
| J2-A2 fixed (nominal perf. + robust stability)* | 4811/4860 | 3826 | 2482/2592 | 0 | 0.379 | 0.203 | 0.573 | Td 2.5 ms, wn x1.2, SCR<1.5: 37; Td 2.0 ms, wn x1.2, SCR<1.5: 12 |
| Classical adaptive (equality, Phase C) | 4746/4860 | 418 | 108/2592 | 0 | 0.506 | 0.040 | 0.287 | Td 2.5 ms, wn x1.2, SCR<1.5: 44; Td 2.5 ms, wn x1.2, SCR>=1.5: 44; Td 2.0 ms, wn x1.2, SCR<1.5: 24 |
| J2-B max-min schedule | 4854/4860 | 2217 | 1220/2592 | 0 | 0.368 | 0.285 | 0.505 | Td 2.5 ms, wn x1.2, SCR<1.5: 6 |
| J2-B schedule, SCR est. −10 % | 4854/4860 | 1776 | 836/2592 | 0 | 0.378 | 0.294 | 0.496 | Td 2.5 ms, wn x1.2, SCR<1.5: 6 |
| J2-B schedule, SCR est. +10 % | 4854/4860 | 2578 | 1496/2592 | 0 | 0.359 | 0.265 | 0.514 | Td 2.5 ms, wn x1.2, SCR<1.5: 6 |
| J2-B2 schedule (nominal perf. + robust stab.)* | 4794/4860 | 2851 | 2155/2592 | 0 | 0.357 | 0.106 | 0.499 | Td 2.5 ms, wn x1.2, SCR<1.5: 44; Td 2.5 ms, wn x1.2, SCR>=1.5: 22 |
| J2-B2 schedule, SCR est. −10 %* | 4847/4860 | 2913 | 2079/2592 | 0 | 0.334 | 0.147 | 0.529 | Td 2.5 ms, wn x1.2, SCR<1.5: 13 |
| J2-B2 schedule, SCR est. +10 %* | 4733/4860 | 2769 | 2119/2592 | 0 | 0.353 | 0.073 | 0.470 | Td 2.5 ms, wn x1.2, SCR>=1.5: 49; Td 2.5 ms, wn x1.2, SCR<1.5: 45; Td 2.0 ms, wn x1.2, SCR<1.5: 33 |
| J2-B supervisory max-min retune (SCR exact) | 4857/4860 | 2589 | 1516/2592 | 0 | 0.356 | 0.283 | 0.519 | Td 2.5 ms, wn x1.2, SCR<1.5: 3 |

¹ PLL ω_n ≤ nominal ×1.0 and T_d ≤ 2 ms (the subset of the evaluation set inside the design ranges of those two binding dimensions). * = post-hoc design rule.

**Reading.**
- All 587 unstable closed loops of the damping designs have PLL ω_n × 1.2 or T_d = 2.5 ms (count satisfying this: 587), i.e. each lies outside the design ranges in at least one binding dimension; 452 of them are at SCR < 1.5.
- Max-min designs (A, B, supervisory) are almost always stable but rarely meet the 0.55/0.40 thresholds.
- Nominal-performance designs (A2, B2, the Phase F constants) meet the thresholds in most cases, at the price of instability in the most extreme corner.
- The equality-target adaptive controller of Phase C is dominated by every robustly designed fixed controller.

## 6. Nonlinear validation of the designs (3 % sag, nominal plant, T_d = 1 ms)

| controller | SCR | θ | peak \|ΔP\| nonlinear (linear) | IAE 10⁻³ pu·s nonlinear (linear) | settling 0.002 pu (s) nonlinear (linear) | peak Δi_d* (pu) | RMS Δi_d* (10⁻³ pu) | peak \|i\| (pu) | clip active |
|---|---|---|---|---|---|---|---|---|---|
| PhaseB_fixed | 1.25 | (0.82, +0.0°) | 0.0683 (0.0692) | 5.466 (5.302) | 0.0312 (0.0308) | 0.0250 | 2.09 | 1.025 | no |
| PhaseB_fixed | 2.0 | (0.82, +0.0°) | 0.0441 (0.0443) | 3.610 (3.588) | 0.0124 (0.0122) | 0.0109 | 0.89 | 1.011 | no |
| PhaseB_fixed | 3.0 | (0.82, +0.0°) | 0.0374 (0.0375) | 3.267 (3.259) | 0.0102 (0.0100) | 0.0064 | 0.54 | 1.006 | no |
| F_robust_fixed | 1.25 | (1.80, -26.0°) | 0.0759 (0.0771) | 5.337 (5.195) | 0.0078 (0.0076) | 0.0308 | 2.62 | 1.031 | no |
| F_robust_fixed | 2.0 | (1.80, -26.0°) | 0.0472 (0.0474) | 3.665 (3.643) | 0.0132 (0.0132) | 0.0131 | 1.21 | 1.013 | no |
| F_robust_fixed | 3.0 | (1.80, -26.0°) | 0.0394 (0.0395) | 3.316 (3.308) | 0.0128 (0.0128) | 0.0077 | 0.76 | 1.008 | no |
| F_reviewer_fixed | 1.25 | (1.30, -15.0°) | 0.0725 (0.0736) | 5.378 (5.226) | 0.0162 (0.0160) | 0.0282 | 2.35 | 1.028 | no |
| F_reviewer_fixed | 2.0 | (1.30, -15.0°) | 0.0458 (0.0460) | 3.638 (3.616) | 0.0128 (0.0126) | 0.0121 | 1.06 | 1.012 | no |
| F_reviewer_fixed | 3.0 | (1.30, -15.0°) | 0.0384 (0.0385) | 3.293 (3.284) | 0.0116 (0.0116) | 0.0071 | 0.65 | 1.007 | no |
| J2A_robust_fixed | 1.25 | (0.59, +0.5°) | 0.0705 (0.0667) | 5.565 (5.392) | 0.0322 (0.0320) | 0.0192 | 1.82 | 1.020 | no |
| J2A_robust_fixed | 2.0 | (0.59, +0.5°) | 0.0412 (0.0413) | 3.596 (3.574) | 0.0126 (0.0126) | 0.0081 | 0.69 | 1.008 | no |
| J2A_robust_fixed | 3.0 | (0.59, +0.5°) | 0.0358 (0.0358) | 3.251 (3.243) | 0.0098 (0.0098) | 0.0047 | 0.40 | 1.005 | no |
| J2A2_nominal_perf_robust_stab | 1.25 | (1.22, -18.5°) | 0.0704 (0.0713) | 5.393 (5.239) | 0.0150 (0.0150) | 0.0257 | 2.24 | 1.026 | no |
| J2A2_nominal_perf_robust_stab | 2.0 | (1.22, -18.5°) | 0.0446 (0.0448) | 3.633 (3.612) | 0.0128 (0.0128) | 0.0107 | 0.98 | 1.011 | no |
| J2A2_nominal_perf_robust_stab | 3.0 | (1.22, -18.5°) | 0.0378 (0.0379) | 3.287 (3.279) | 0.0118 (0.0118) | 0.0063 | 0.60 | 1.006 | no |
| J2B_robust_schedule | 1.25 | (0.62, +1.5°) | 0.0693 (0.0656) | 5.546 (5.374) | 0.0326 (0.0324) | 0.0203 | 1.86 | 1.021 | no |
| J2B_robust_schedule | 2.0 | (0.82, -6.0°) | 0.0429 (0.0431) | 3.610 (3.588) | 0.0126 (0.0124) | 0.0096 | 0.82 | 1.010 | no |
| J2B_robust_schedule | 3.0 | (1.54, -15.5°) | 0.0395 (0.0396) | 3.306 (3.297) | 0.0120 (0.0118) | 0.0082 | 0.75 | 1.008 | no |
| J2B2_schedule_nomperf | 1.25 | (0.79, -8.5°) | 0.0665 (0.0665) | 5.485 (5.319) | 0.0286 (0.0282) | 0.0212 | 1.94 | 1.022 | no |
| J2B2_schedule_nomperf | 2.0 | (2.95, -33.5°) | 0.0517 (0.0521) | 3.749 (3.727) | 0.0158 (0.0156) | 0.0174 | 1.63 | 1.018 | no |
| J2B2_schedule_nomperf | 3.0 | (3.00, -23.0°) | 0.0443 (0.0445) | 3.383 (3.374) | 0.0142 (0.0142) | 0.0129 | 1.18 | 1.013 | no |
| J2B_supervisory_robust_retune | 1.25 | (0.59, +0.5°) | 0.0705 (0.0667) | 5.565 (5.392) | 0.0322 (0.0320) | 0.0192 | 1.82 | 1.020 | no |
| J2B_supervisory_robust_retune | 2.0 | (0.97, -9.5°) | 0.0439 (0.0440) | 3.619 (3.597) | 0.0126 (0.0126) | 0.0104 | 0.90 | 1.010 | no |
| J2B_supervisory_robust_retune | 3.0 | (1.77, -18.0°) | 0.0402 (0.0404) | 3.318 (3.309) | 0.0122 (0.0122) | 0.0089 | 0.82 | 1.009 | no |
| classical_adaptive_equality | 1.25 | (1.03, -4.1°) | 0.0722 (0.0732) | 5.418 (5.260) | 0.0194 (0.0194) | 0.0280 | 2.25 | 1.028 | no |
| classical_adaptive_equality | 2.0 | (1.26, +8.0°) | 0.0546 (0.0550) | 3.642 (3.620) | 0.0116 (0.0114) | 0.0192 | 1.34 | 1.018 | no |
| classical_adaptive_equality | 3.0 | (1.69, +13.9°) | 0.0494 (0.0498) | 3.333 (3.324) | 0.0104 (0.0102) | 0.0176 | 1.16 | 1.016 | no |

All 45 runs settled with no saturation (`results/J/J2_nonlinear_validation.csv`, all five SCRs). The maximum linear-versus-nonlinear deviation is 5.7 % in peak ΔP, 3.2 % in IAE and 0.40 ms in settling. The current limit (J1-04) is not modelled; the peak \|i\| is reported.

## 7. Limitations of J2

- The plant is the illustrative Phase A model with no independent benchmark (J3 pending). The operating point is unity power factor, with no inner-loop delay and no current limit (J1-02/03/04). J4 must test whether the ranking survives those variants.
- Only the two-parameter SSDC of Phases B–F is optimised. A richer structure (for example a second lead-lag stage, or optimising the washout and filter) might make the robust specification feasible. Not explored.
- Exhaustive grid search with local refinement. The coarse grid (ΔK = 0.05, Δφ = 2.5°) could miss narrow optima. The refinement only searches near the coarse best.
- Rules A2 and B2 were added after seeing that rule A is infeasible, and are labelled post-hoc throughout. The evaluation set was fixed in the configuration before any design was computed.
- The thresholds 0.55 and 0.40 are illustrative. A different choice moves the feasibility boundary.

## 8. Gate J2 (self-assessed)

| criterion | status |
|---|---|
| inequality-constrained robust formulation implemented (stability, damping, bounds, effort, delay) | DONE |
| at least two approaches: A robust constant, B robust schedule / supervisory | DONE (A, A2*, B, B2*, supervisory) |
| best existing constants included as baselines | DONE (Phase B, Phase F robust fixed, reviewer fixed) |
| multi-objective trade-off (damping, peak ΔP, IAE, settling, effort, delay margin) | DONE (Pareto set, figJ2_02) |
| comparable information, uncertainty sets and tuning budgets | DONE for all J2 designs; the Phase C adaptive and the Phase F constants are included as published, not re-tuned |
| robust specification achievable | **NO**: infeasible for this controller structure and uncertainty set (§4) |
| nonlinear validation of designs | DONE (45 runs, nominal plant) |

**Gate J2: PASSED as a methodology gate.** The result is negative for the specification: it cannot be met robustly. It is neutral to negative for scheduling: scheduling helps only under the max-min philosophy, and a well-chosen fixed controller (A2) gives the highest out-of-sample specification count.

## 9. Reproduction
```
python3 -I src/J1_audit_checks.py
for s in grid metrics select decompose supervisory selectA2 scheduleA2 decompose evaluate nonlinear; do python3 -I src/J2_robust_opt.py $s; done
python3 -I src/make_J2_report.py
```
Figures: `figures/J/figJ2_0*.png|pdf` (manifest `figures/J/FIGURE_MANIFEST_J2.md`).

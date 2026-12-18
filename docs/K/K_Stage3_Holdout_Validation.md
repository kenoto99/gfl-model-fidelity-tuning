# K Stage 3 — Task 3: True Hold-Out Validation, and Task 4: Independent Numerical Verification

**Status: COMPLETED.**

All numbers in this report are NEWLY COMPUTED. They come from these files in `results/K/`:
- `S3_holdout_linear.csv`, `S3_holdout_exactcheck.csv`, `S3_holdout_summary.json`
- `S3_seed_holdout.csv`, `S3_ssdc_ablation.csv`
- `S3_td_holdout_runs.csv`, `S3_td_holdout_fair_runs.csv`
- `S3_HT9_diag.csv`, `S3_verify_*`, `S3_continuation.json`

## 1. Hold-out definition and its independence

The linear hold-out set was declared in `S3_config.json["holdout"]` **before any Task-1 result existed**. The file was written at the start of the optimisation script: 06:25:36, against 06:58:48 for the first optimisation result. The time-domain conditions HT1–HT12 were also fixed before any result (`K_s3_validate.py`, last modified 06:32). Neither set was used in optimisation or design selection. *(Timing statement corrected after the independent reviewer checked the file timestamps.)*

**Caveat on the POST-HOC fairness runs (ζ_PLL ≤ 2).** These were launched after the first hold-out results had been seen, so for them the hold-out is **not blind**. Their selection rule was still the training objective, best seed per architecture.

**Linear hold-out: 192 conditions per design.** All are outside the 30 training nodes.

| Group | Conditions | Count |
|---|---|---|
| H1, SCR and delay | SCR {1.1, 1.15, 1.2, 1.3, 1.5, 1.8, 2.5, 4.0, 5.0} × inner delay {50, 250, 350, 400, 500, 600} µs. All are off-grid; 500 and 600 µs lie outside the training range of ≤ 450 µs. | 54 |
| H2, parameter uncertainty (implementation ≠ design) | Current-PI gains ×{0.8, 1.2}; PLL gains ×{0.8, 1.2}; plant filter reactance ×{0.85, 1.15}, while the controller keeps the nominal value for decoupling, feed-forward and predictor. Applied at SCR {1.3, 1.8, 2.5} × delay {250, 400} µs. | 48 |
| H3, X/R | X/R {3, 5, 7, 15, 20, 30}; training used 10 | 36 |
| H4, operating point | I_op {0.3, 0.6}; V_ref {0.95, 1.05}; unity power factor (upf) | 30 |
| H5a, SSDC delay | 0.5 ms and 2 ms (training used 1 ms) | 12 |
| H5b, estimation error | Predictor horizon error ±30 % | 12 |

**Measurement noise** (σ_vq 0.005, σ_dw 1e-3) can only be tested in the time domain (§4).

**Not included:** SCR-estimation error. No design uses an SCR estimate: g is fixed and the gains are not scheduled.

## 2. Linear hold-out results (Padé-5; `S3_holdout_summary.json`)

**Stability:**
- Every design except B0 is stable in **192/192** conditions.
- No design has an active limit at equilibrium in any condition.

**Exact cross-check** *(corrected after independent review)*: the 8 worst plus 12 sampled conditions per design (20 cases, 380 in total) were checked with exact-delay Newton roots.
- **Argument-principle count:** made on 12–14 of the 20 cases per design (**239/380**), and **all consistent**. The 8 worst cases per design were checked by exact Newton roots only.
  - *Code defect:* the `consistent` flag in `K_s3_validate.holdout_task` defaults to True when no AP count is made, which produced the earlier "20/20" claim. It is recorded in `UNRESOLVED_ISSUES.md`.
- **Padé-5 vs exact:**
  - |ζ_Padé5 − ζ_exact| ≤ **5.7e-8**;
  - |Re λ_Padé5 − Re λ_exact| ≤ 3.3e-11 s⁻¹. The JSON field `max_pade5_exact_diff` holds this Re λ difference, not a ζ difference.

**Minimum ζ by group** (p10 is the 10th-percentile ζ over all 192 conditions):

| Design | Stable | Min ζ (all) | p10 | H1 SCR × delay | H2 uncertainty | H3 X/R | H4 operating point | H5 SSDC delay | H5 predictor error |
|---|---|---|---|---|---|---|---|---|---|
| B0 ORIG | **124/192** | −0.411 | −0.203 | −0.411 | −0.295 | −0.161 | −0.250 | −0.160 | −0.160 |
| B1 R, full feed-forward | 192 | 0.236 | 0.312 | 0.254 | 0.236 | 0.342 | 0.334 | 0.362 | 0.362 |
| B2 R_ff, g = 0.5 | 192 | 0.295 | 0.454 | 0.295 | 0.343 | 0.519 | 0.519 | 0.542 | 0.542 |
| B3 R_ff, g = 0.75 | 192 | 0.257 | 0.434 | 0.338 | 0.257 | 0.484 | 0.489 | 0.536 | 0.536 |
| **B4 B3 + SSDC** | 192 | **0.455** | 0.572 | 0.455 | 0.482 | 0.647 | 0.626 | 0.613 | 0.649 |
| B5 K3, PLL-only | 192 | 0.093 | 0.152 | 0.093 | 0.111 | 0.164 | 0.111 | 0.182 | 0.182 |
| W_F1, g | 192 | 0.258 | 0.515 | 0.357 | 0.258 | 0.574 | 0.584 | 0.622 | 0.622 |
| W_F2, g + PLL filter | 192 | 0.241 | 0.501 | 0.352 | 0.241 | 0.620 | 0.481 | 0.651 | 0.651 |
| W_F3, g + R_v | 192 | 0.304 | 0.530 | 0.321 | 0.304 | 0.597 | 0.595 | 0.636 | 0.636 |
| W_F4, g + predictor | 192 | 0.463 | 0.657 | 0.600 | 0.463 | 0.746 | 0.726 | 0.773 | 0.717 |
| **W_F5, strongest SSDC-free** (best training seed = **worst** hold-out seed; see §3) | 192 | **0.424** | 0.647 | 0.637 | 0.424 | 0.757 | 0.684 | 0.829 | 0.746 |
| W_S1, g + SSDC | 192 | 0.410 | 0.590 | 0.471 | 0.410 | 0.702 | 0.705 | 0.649 | 0.705 |
| W_S2, g + SSDC (saturation-aware) | 192 | 0.378 | 0.562 | 0.378 | 0.407 | 0.634 | 0.615 | 0.613 | 0.654 |
| **W_S3, F5 + SSDC (saturation-aware)** | 192 | **0.653** | 0.747 | 0.747 | 0.653 | 0.819 | 0.790 | 0.728 | 0.726 |
| W_F1P, performance class | 192 | 0.091 | 0.324 | 0.230 | 0.091 | 0.454 | 0.454 | 0.477 | 0.477 |
| W_S2P, performance class | 192 | 0.201 | 0.459 | 0.293 | 0.201 | 0.529 | 0.548 | 0.483 | 0.581 |
| **W_F5P, performance class** | 192 | **0.226** | 0.453 | 0.351 | 0.226 | 0.595 | 0.578 | 0.613 | 0.574 |
| **W_S3P, performance class** | 192 | **0.519** | 0.636 | 0.519 | 0.538 | 0.811 | 0.781 | 0.738 | 0.729 |

**Observations:**
- **Parameter uncertainty (H2) is the binding group** for most SSDC-free designs.
- **SCR × delay (H1) binds** for the performance class and for the widened-ζ_PLL designs.
- **The SSDC's own delay is a sensitivity of its own (H5a).** For designs without a predictor, H5b equals the nominal value of the same 6 operating points, so comparing H5a with H5b isolates the SSDC-delay effect:
  - B4: 0.649 → 0.613.
  - S1: 0.705 → 0.649.
  - S2: 0.654 → 0.613.
  - S2P: 0.581 → 0.483.
  - For S3 and S3P (which have a predictor), H5a and H5b are almost equal (0.728 vs 0.726; 0.738 vs 0.729), and neither group is binding.

## 3. Seed-robust paired comparison (`S3_seed_holdout.csv`)

To avoid comparing one lucky seed with an unlucky one, every seed winner of each paired architecture was evaluated on the full hold-out set. Values are hold-out min ζ for each seed (11 / 22 / 33, then 44 at 2× budget where it exists).

| Pair (same bounds and budget) | SSDC-free seeds | SSDC seeds | Best − best | Worst − worst | Worst SSDC − best SSDC-free |
|---|---|---|---|---|---|
| Relaxed, F5 vs S3 | 0.462 / 0.526 / 0.424 / 0.527 | 0.653 / 0.585 / 0.611 / 0.587 | +0.126 | +0.161 | **+0.058** |
| Relaxed, ζ_PLL ≤ 2 (POST-HOC), F5z vs S3z | 0.483 / 0.426 / 0.470 | 0.493 / 0.462 / 0.558 | +0.076 | +0.036 | **−0.021 (the seed ranges overlap)** |
| Performance, F5P vs S3P | 0.371 / 0.226 / 0.364 | 0.519 / 0.482 / 0.524 | +0.153 | +0.256 | **+0.111** |
| Performance, ζ_PLL ≤ 2 (POST-HOC), F5Pz vs S3Pz | 0.383 / 0.380 / 0.379 | 0.429 / 0.502 / 0.519 | +0.136 | +0.049 | **+0.046** |
| g only, performance, F1P vs S2P | 0.135 / 0.091 / 0.135 | 0.179 / 0.201 / 0.254 | +0.119 | +0.088 | +0.044 |
| g only, performance, ζ_PLL ≤ 2 (POST-HOC), F1Pz vs S2Pz | 0.061 / 0.062 / 0.062 | 0.163 / 0.114 / 0.198 | +0.136 | +0.053 | +0.052 |

**What the pairs show:**
- In every pair, the SSDC architecture has the better hold-out min ζ in best-vs-best and in worst-vs-worst comparisons.
- Under the strictest comparison (the worst SSDC seed against the best SSDC-free seed), the advantage holds in 5 of 6 pairs. It fails in the relaxed widened-ζ_PLL pair, where the seed ranges overlap.
- **Relaxed class: the hold-out gap is not shown to come from the SSDC** *(corrected after independent review)*.
  - Training: +0.002 to +0.013. Hold-out: +0.04 to +0.16.
  - But three of the four S3 seeds **with the SSDC switched off** (K = 0, §3.1) keep hold-out min ζ of 0.549–0.584. That is above every F5 seed (≤ 0.527).
  - These K = 0 designs lie inside the F5 search space. F5's optimiser does not select them because their training J is lower (e.g. 0.687 for S3 s22 with K = 0).
  - So in the relaxed class the hold-out gap is **mostly a consequence of the training objective** (min ζ on 30 nodes), not evidence of the SSDC's value.
- **Performance class: the hold-out gap depends on the SSDC.** Ablated S3P designs fall to ζ ≈ 0.19, below every F5P seed (0.226–0.371). Here the SSDC's benefit appears as robustness off the design nodes, mainly against parameter uncertainty (H2) and SCR/delay extrapolation (H1).

**Effect of widening ζ_PLL (POST-HOC):**
- **Relaxed class.** Widening raised training J (F5 0.79 → 0.82) but **lowered** hold-out min ζ:
  - F5 best: 0.527 → 0.483;
  - S3 best: 0.653 → 0.558.
  This is training-set over-fitting of the PLL damping, mostly visible in H1.
- **Performance class.** Widening **raised** the hold-out of the SSDC-free design: F5P worst/best went from 0.226/0.371 to 0.379/0.383.
- **Implication.** The fairness correction helps the SSDC-free side where the SSDC advantage was largest, so it must not be discounted. It also explains why the one pair where the strict SSDC advantage fails (relaxed F5z vs S3z, −0.021) cannot be dismissed as an artefact.

### 3.1 Same-design ablation: setting K = 0 in each SSDC winner (`S3_ssdc_ablation.csv`)

| Design (seed) | K | Hold-out min ζ with SSDC → without | Δ |
|---|---|---|---|
| B4 | 2.7 | 0.455 → 0.257 | +0.198 |
| S3 seed 11 | 1.53 | 0.653 → 0.328 | +0.325 |
| S3 seed 22 | 1.39 | 0.585 → 0.584 | +0.000 |
| S3 seed 33 | 1.71 | 0.611 → 0.561 | +0.050 |
| S3 seed 44 (2× budget) | 0.136 | 0.587 → 0.549 | +0.038 |
| S3P seeds 11 / 22 / 33 | 0.95–1.28 | 0.519 / 0.482 / 0.524 → 0.187 / 0.192 / 0.190 | +0.29 to +0.33 |
| S3z seed 22 | 0.006 | 0.462 → 0.460 | ≈ 0 (the SSDC is effectively off) |
| S1 seed 33 | 2.66 | 0.478 → **−0.049**; **188/192 stable without** (unstable 68–70 rad/s mode at SCR 1.1 and delay ≥ 350 µs) | +0.526 |

**What the ablation shows:**
- In the performance class, the co-designed inner loop **relies** on the SSDC. Removing it leaves ζ ≈ 0.19, which is worse than an independently optimised SSDC-free design (F5P, 0.23–0.37).
- In the relaxed class, the dependence varies by seed, from 0 to 0.33.
- **This ablation does not measure the SSDC's incremental value.** The inner loop was optimised assuming the SSDC is present. §3 is the fair comparison; the ablation only shows which parts of each design carry the margin.

## 4. Time-domain hold-out (`S3_td_holdout_runs.csv`, `S3_td_holdout_fair_runs.csv`)

**Set-up:**
- 12 independently chosen conditions, HT1–HT12.
- Two tests per condition: a 10 % grid sag and a 10° phase jump.
- Stronger noise (σ_vq 0.005, seed 11), all limits active, 3 s horizon, strict classification.
- 17 designs, 408 runs in total.

**The 12 conditions:**
- HT1: SCR 1.15, 500 µs.
- HT2: SCR 1.5, 400 µs, current-loop gains ×0.8, PLL gains ×1.2.
- HT3: SCR 1.8, 250 µs, plant filter reactance ×1.15.
- HT4: SCR 4.0, 400 µs, X/R 3.
- HT5: SCR 1.3, 350 µs, X/R 30.
- HT6: SCR 1.3, 400 µs, I_op 0.6.
- HT7: SCR 1.5, 250 µs, V_ref 1.05.
- HT8: SCR 2.5, 500 µs, mixed uncertainty.
- HT9: SCR 1.2, 250 µs, **upf**.
- HT10: SSDC delay 2 ms.
- HT11: predictor horizon error +30 %.
- HT12: SCR 1.15, 400 µs, PLL gains ×0.8.

**Failures (all retained):**

| Design | Settled / 24 | Diverged runs |
|---|---|---|
| B1, B2, B3, B4, F1, F5, S1, S2, S3, F5P, S2P | 24 / 24 | — |
| **W_S3P** (SSDC, performance class) | 23 / 24 | HT9, 10 % sag |
| W_F1P | 23 / 24 | HT9, 10 % sag |
| W_F5z (POST-HOC) | 23 / 24 | HT9, 10 % sag |
| **W_S3z** (POST-HOC, SSDC) | 23 / 24 | HT9, 10 % sag |
| W_F5Pz (POST-HOC) | 21 / 24 | HT1, HT9 and HT12, 10 % sag |
| **W_S3Pz** (POST-HOC, SSDC) | 23 / 24 | HT9, 10 % sag |

**Peak ΔP over the settled runs** (median / max):

| Pair | 10 % sag | 10° phase jump |
|---|---|---|
| B3 vs B4 | 0.160 / 0.442 vs 0.148 / **0.264** | 0.068 / 0.123 vs **0.037 / 0.089** |
| F5 vs S3 | 0.150 / 0.340 vs 0.147 / **0.296** | 0.064 / 0.139 vs **0.035 / 0.101** |
| F5P vs S3P | 0.163 / 0.545 vs 0.156 / 0.376 (+1 DIV) | 0.066 / 0.160 vs **0.037 / 0.101** |
| F5z vs S3z | 0.143 / 1.372 vs 0.143 / 0.469 (both have 1 DIV) | 0.034 / 0.098 vs 0.026 / 0.090 |
| F5Pz vs S3Pz | 0.142 / 0.226 (3 DIV) vs 0.154 / 0.496 (1 DIV) | 0.043 / 0.116 vs 0.040 / 0.105 |

### 4.1 POST-HOC diagnosis of HT9 (`src/K_s3_HT9_diag.py`, `S3_HT9_diag.csv`)

**The operating point.** At SCR 1.2 and upf, the pre-event PCC voltage is only 0.64 pu. A 10 % sag is approximately equivalent, in per unit, to |i| = 1.11 at E = 1, and moves |V_pcc| to 0.48 pu. That point is close to the loadability limit.

**The equivalence is approximate** *(caveat added after independent review)*:
- the PLL loop gain scales with voltage;
- the SSDC output is not rescaled;
- I = 1.11 exceeds I_MAX.

The 0.114 / 0.133 ranking threshold below is post hoc.

**Linear damping at the sag-equivalent point:**
- The six designs that diverged all have a low or negative ζ there: F1P 0.032, F5z 0.082, S3z 0.106, S3P 0.114, S3Pz 0.065, F5Pz −0.066 (linearly unstable).
- The designs that survived have ζ ≥ 0.13 (F5P 0.133, S2P 0.152, B3 0.168, …).
- **Linear ζ at this deep-sag point ranks the survivors correctly.**

**What this means for the SSDC:**
- The SSDC did **not** protect the performance-class or widened-ζ_PLL designs: S3P 0.114 < F5P 0.133.
- The designs with the highest margins at this point are relaxed-class designs and B4 (S3 0.52, B4 0.49, S1 0.48, F5 0.40).

**Interpretation.** The optimised designs were tuned only at the voltage-support operating point. Operating points near the loadability limit (low PCC voltage at upf) are a **design-basis gap common to both SSDC and SSDC-free designs**.

## 5. Task 4 — Independent numerical verification

### 5.1 Exact delay, Padé convergence and argument principle (`S3_verify_exact.csv`, `S3_verify_summary.json`)

**Training cases:** 17 designs × 30 training cases = 510 cases.
- Exact-delay Newton roots and argument-principle RHP counts are consistent in **510/510** cases. All are stable.
- Maximum |ζ_Padé-n − ζ_exact|:

  | n | Max error |
  |---|---|
  | 3 | 1.4e-4 |
  | 5 | 2.8e-8 |
  | 7 | 4.0e-12 |
  | 9 | 2.0e-11 |

- The ζ error decreases monotonically up to n = 7, then reaches round-off.

**Hold-out cases:** 20 per design. Exact Newton roots were computed for all of them; the argument-principle count was made for 239/380, all consistent (§2).

### 5.2 Root continuation (`S3_continuation.json`, `figS3_03`)

**Method:**
- Tracking with Padé-9 eigenvalues and Hungarian matching between steps.
- Three or more exact-delay Newton spot checks per path. **All converged** to the Padé-9 root, with a difference ≤ 1.0e-10 rad/s.

**g path (B3 inner design, g from 1.0 down to 0.3, step 0.005):**

At SCR 1.25 / 300 µs, the least-damped root **changes family twice**. These are changes in which family is critical, not motion of a single mode:

| g | Least-damped family changes from → to |
|---|---|
| 0.985 | 72.7 Hz family → 132 Hz current/delay family |
| 0.86 | 112 Hz (the 132 Hz family after it has moved) → 6.7 Hz slow PLL-synchronisation family |

- Below g ≈ 0.86 the slow PLL family is critical, and its ζ decreases as g falls further.
- At SCR 2.0, the switches occur at g = 0.825 (121 Hz → 6.2 Hz) and g = 0.645 (6.4 Hz → 13.7 Hz).
- At a single operating point, the max–min optimum of ζ over g lies at a family switch: g = 0.86 at SCR 1.25 and g = 0.65 at SCR 2.0.
  - This is the generic property of a max–min optimum, not a physical finding.
  - The Stage-2 robust value g = 0.75 lies at neither switch.
  - *(Reworded after independent review.)*

**K paths (SSDC gain from 0 to the design value):**
- **B4** (SCR 1.25 and 2.0, 300 µs only): a single family is least damped along the whole path. It is the slow PLL-synchronisation family: 7.7 → 4.7 Hz with ζ 0.509 → 0.641 at SCR 1.25, and 6.3 → 5.0 Hz with ζ 0.665 → 0.698 at SCR 2.0. **For B4 at these two cases, the SSDC damps the slow PLL-synchronisation family.**
- **W_S3** — the SSDC trades damping between families:
  - It raises a 9.7 Hz family (ζ 0.466 → 0.834).
  - The new critical 2.5–4 Hz family **loses** damping (0.954 → 0.811).
  - The least-damped family switches at K = 1.41 (SCR 1.25) and K = 0.94 (SCR 2.0).
- **W_S2:** at SCR 1.25 it switches at K = 0.57 from 13–15 Hz to 6–7 Hz. At SCR 2.0 there is a single 5.6 Hz family.

**Reliability caveat.**
- The maximum matched-root jump per step is 20–118 rad/s.
  - The largest jumps occur on the g path, near crossings where two roots come close.
  - A 100 rad/s jump also occurs on a K path (W_S2, SCR 2.0).
- Some families pass through the real axis, where identity cannot be established by eigenvalue distance:
  - family 29 at SCR 1.25 goes from 75 Hz to a real root;
  - family 31 at SCR 2.0 starts as a 1.03 Hz, ζ ≈ 1 root and becomes the "13.7 Hz" critical family.
- Exact spot checks: 5 per path, maximum deviation 1.04e-10.
- The argument principle counts only right-half-plane roots, so a poorly damped stable exact root missed by the Padé seeds would go undetected. None was found; a shifted-contour count (σ < 0) is listed as further work.
- So the **family labels just at a crossing may be ambiguous**. The switch locations are reliable to within one step, but identity across a near-collision is not proven.
- Participation labels ("PLL", "current/delay") are descriptive only. They are **not** proof of distinct physical mode families.

## 6. Task 3/4 conclusion

1. **Linear hold-out.** Every jointly optimised design is stable in 192/192 off-design conditions.
   - In every matched pair, the SSDC version has a higher worst-case damping.
   - The margin is +0.04 to +0.26 worst-vs-worst. In 5 of 6 pairs the worst SSDC seed beats the best SSDC-free seed.
   - The exception is the relaxed pair with ζ_PLL ≤ 2 (POST-HOC), where the seed ranges overlap.
2. **Robustness benefit — performance class only.** In the performance class the SSDC's benefit is a robustness benefit, mainly against parameter uncertainty and against SCR/delay extrapolation, and it depends on the SSDC (ablation).
   - **Relaxed class:** the hold-out gap is reproduced by SSDC-free designs from the same search space (S3 with K = 0), so it is mostly an effect of the training objective.
   - The SSDC's own delay is a sensitivity: a 2 ms delay costs up to 0.10 in ζ in the g-only designs.
3. **Time-domain hold-out.**
   - All baselines and all non-POST-HOC relaxed-class designs settle in 24/24. The POST-HOC relaxed designs F5z and S3z each fail HT9.
   - The only failures are in the 10 % sag at HT9 (SCR 1.2, upf), plus F5Pz at HT1 and HT12. They hit SSDC and SSDC-free designs alike, and linear damping at the deep-sag point explains them.
   - The SSDC lowers peak ΔP clearly for phase jumps. For sags it mainly lowers the worst case.
4. **Numerical evidence.**
   - Padé-5 and exact-delay roots agree in ζ to ≤ 2.8e-8 on training and ≤ 5.7e-8 on hold-out.
   - Argument-principle counts agree in all 510 training cases and in all 239 hold-out cases where they were made.
   - For B4, the SSDC acts on the slow PLL-synchronisation family. For W_S3 it trades damping between families.
   - The per-point optimal g lies at a family switch, as expected for a max–min. Continuation labels near crossings and real-axis passages are caveated.

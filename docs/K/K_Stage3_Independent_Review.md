# K Stage 3: Independent Technical Review

*Reviewer: independent agent. I did not produce the Stage 3 work. Date: 2026-10-09.*

**Scope.** This review covers three reports:
- `K_Stage3_Joint_Optimization.md` (called "JO" below);
- `K_Stage3_Saturation_Robustness.md` ("SR");
- `K_Stage3_Holdout_Validation.md` ("HV").

It also covers the code and results behind them: `src/K_s3_*.py`, `src/K_sim3.py`, and `results/K/S3_*`.

**Sources for numbers.** Each number below comes from one of two places:
- **[file]** — read from the named results file;
- **[own]** — computed by me with the package's own model code.

My scratch scripts are in the session scratchpad. They are not part of the package. I did not rerun any optimisation or full validation. No file other than this review was modified.

## 1. Spot-checks of reported numbers against result files

| # | Claim (report §) | Source | Result |
|---|---|---|---|
| 1 | F5 J per seed 0.786/0.792/0.809 (JO §2) | `S3_opt_best.csv` 0.7859/0.7921/0.8085 | PASS |
| 2 | S3 J per seed 0.811/0.808/0.798; F5P 0.601/0.605/0.592; S3P 0.797/0.770/0.766 (JO §2) | `S3_opt_best.csv` | PASS |
| 3 | 2× budget: F5 0.796; S3 0.813 with K = 0.14 (JO §2) | 0.7958; 0.8134, K = 0.1358 | PASS |
| 4 | "S3 − F5 = +0.005 (best vs best)" (JO §2) | 0.8106 − 0.8085 = **+0.0021** | **FAIL** |
| 5 | S3P − F5P = +0.19; S2P − F1P = +0.07 (JO §2) | +0.1916; +0.0675 | PASS |
| 6 | ζ_PLL ≤ 2 table, three pairs, differences +0.013/+0.046/+0.068 (JO §3) | `S3_fairness_best.csv` +0.0128/+0.0458/+0.0683 | PASS |
| 7 | Baselines B1–B5, B0; B4 effort 0.571 (JO §2) | `S3_baselines.csv`; B4 objective −0.071 (penalty 0.708) | PASS |
| 8 | "SSDC-free architectures reach their plateau within about 600 evaluations" (JO §2) | `S3_opt_trace.csv`: within 0.005 of final only at 649–1033 evaluations (F1–F5, F5P); SSDC runs at 769–1200; the S3 2× run was still improving at evaluation 2149 of 2400 | **FAIL** |
| 9 | "Most optima sit on bounds: … ζ_PLL → 0.9–1.0, R_v → 0.2, f_pf → 300 Hz" (JO §2) | f_cl and f_n are on bounds in every winner. But R_v = 0.038 (F5 s11) and 0.031 (F5P s22); f_pf = 51–57 Hz (F2, F5 s11/s33); ζ_PLL = 0.81–0.93 (relaxed class) | **FAIL** (overgeneralised) |
| 10 | Effort table: 0.571/0.596/0.263/0.420/0.478/0.184/0.244 (SR §2) | Six values from `S3_opt_best.csv` and `S3_fairness_best.csv`. S1's 0.596 exists only in `S3_ssdc_ablation.csv`: S1 was never effort-evaluated, and its other seeds give 0.787 and 0.871 | PASS (provenance note) |
| 11 | Lower-gain table: J, effort, 26/26, clip fractions, peak \|u\| (SR §3) | `S3_lowgain_linear.csv`, `S3_lowgain_td_runs.csv` | PASS |
| 12 | Time-domain outcomes, 17 designs, all divergences listed (SR §4.1) | `S3_td_runs.csv` + `S3_td_fair_runs.csv` (442 rows) | PASS |
| 13 | "Converter-voltage limit: at most 0.35 % across all 442 runs" (SR §4.1) | 0.347 % over the **settled** runs; 0.70 % over all runs (W_F1P, L5, diverged) | **FAIL** |
| 14 | SSDC clip ≤ 1.01 % (B4); current limit 0 samples (SR §4.1) | 0.01009; 0.0 | PASS |
| 15 | Peak ΔP table at 300 µs and the % reductions (SR §4.3) | Pivot of the run files; e.g. 0.072→0.025, 0.077→0.039, 0.538→0.403 | PASS |
| 16 | Hold-out min ζ/p10/group table (HV §2), e.g. F5 0.424, S3 0.653, F5P 0.226, S3P 0.519, B0 124/192 | `S3_holdout_summary.json` | PASS |
| 17 | H5a vs H5b comparisons (HV §2) | by_group values | PASS |
| 18 | Seed-pair table, all 6 rows and 3 difference columns (HV §3) | `S3_seed_holdout.csv` (my differences: +0.126/+0.161/+0.058; +0.076/+0.036/−0.021; +0.153/+0.256/+0.111; +0.136/+0.049/+0.045; +0.119/+0.089/+0.044; +0.136/+0.053/+0.052) | PASS |
| 19 | Ablation table, including S1 s33 at 188/192 (HV §3.1) | `S3_ssdc_ablation.csv` | PASS |
| 20 | Time-domain hold-out failures and median/max ΔP (HV §4) | `S3_td_holdout_*runs.csv` (408 rows, 8 diverged) | PASS |
| 21 | HT9: V_pcc 0.64/0.48; ζ values for the failed designs (0.032 … −0.066) and survivors (≥ 0.133) (HV §4.1) | `S3_HT9_diag.csv` | PASS |
| 22 | Training Padé errors in ζ: 1.4e-4, 2.8e-8, 4.0e-12, 2.0e-11; 510/510 consistent and stable (JO §4, HV §5.1) | `S3_verify_exact.csv` (ζ columns): 1.36e-4, 2.78e-8, 4.05e-12, 2.03e-11 | PASS |
| 23 | Hold-out "AP-consistent in 20/20 cases for every design" (HV §2) | `S3_holdout_exactcheck.csv`: AP count exists for only 12–14 of the 20 cases per design (239/380 in total). The `consistent` flag is set True when no AP count was made (`K_s3_validate.holdout_task`) | **FAIL** |
| 24 | Hold-out "max \|ζ_Padé5 − ζ_exact\| ≤ 3.3e-11" (HV §2, §6) | 3.26e-11 is the max **Re λ** difference (1/s). The ζ difference is **5.7e-8** | **FAIL** |
| 25 | Continuation switches: g = 0.985/0.86 at SCR 1.25 and 0.825/0.645 at SCR 2.0; K-path frequencies and ζ (HV §5.2) | `S3_continuation.json` | PASS |
| 26 | Max matched-root jump per step 20–118 rad/s; exact spots ≤ 1.0e-10 (HV §5.2) | 20.4–118.4 rad/s. A 100.3 rad/s jump also occurs on a K path (S2, SCR 2.0), not only on the g path. Spot max is 1.04e-10 (5 per path) | PASS (minor wording) |

**Count:** 26 checks, **20 PASS, 6 FAIL**. No failure changes a headline comparison. Two failures (#23, #24) overstate the verification evidence. One (#8) overstates convergence.

## 2. Independent recomputations [own]

| Quantity | Report/file value | My value |
|---|---|---|
| Hold-out worst-case ζ with `V.mk` + `screen`: W_S3 (H2, SCR 1.3/400 µs), W_F5 (H2, SCR 1.3/250), W_S3P (H1, SCR 1.1/600), W_F5P (H2, SCR 1.3/400) | 0.652808 / 0.424049 / 0.519121 / 0.225637 | identical to 6 decimals |
| Training J with `O.evaluate`: W_F5, W_S3, W_S3P, W_F5P | 0.8085 / 0.8106 / 0.7968 / 0.6052 | 0.808506 / 0.810644 / 0.796838 / 0.605160 |
| Effort u_gain: W_S3, W_S3P, B4 (B4 objective) | 0.420 / 0.478 / 0.571 (−0.071) | 0.41979 / 0.47790 / 0.57083 (−0.07132) |
| Exact-delay Newton root vs Padé-5 critical root: W_S3 at SCR 1.25/450 µs, W_F5P at 1.25/450, B4 at 1.25/300 | — | \|Δζ\| ≤ 5e-14. The exact-root set gives the same ζ_min. AP RHP count = 0 in all three |
| Effort frequency grid: 3000 points vs the 120-point grid in the code | — | identical to ≤ 1e-4 |
| S1 s33 with K = 0: unstable hold-out cases | 4 cases, 68–70 rad/s, SCR 1.1, delay ≥ 350 µs | reproduced (0.7–3.4 + j68.4–70.3) |
| S3 s22 with K = 0: hold-out min ζ / training J | 0.5844 / — | 0.5844 (192 valid, 0 exceptions) / 0.6873 |

**Additional probes [own].** None of these changes a design that is reported.

- **Effort off the 4 check points.** Effort is checked only at SCR {1.25, 2.0} × {300, 450} µs. Elsewhere it exceeds 0.5:

  | Design | Condition | Effort |
  |---|---|---|
  | W_S3P | SCR 1.1/600 µs | 0.736 |
  | W_S3P | SCR 1.15/500 µs | 0.616 |
  | W_S3P | upf, SCR 1.3/400 µs | 0.573 |
  | W_S3 | SCR 1.1/600 µs | 0.514 |
  | W_S3 | H2 worst case | 0.509 |
  | B4 | H2 worst case | 0.773 |
  | W_S2 | every condition I tried | ≤ 0.41 |

- **One-at-a-time bound extensions all lower J.** So the bound-active R_v, ζ_PLL and f_cl are not evidently handicapping the SSDC-free winners:
  - F5P s33: R_v 0.2 → 0.6 moves J 0.592 → 0.560.
  - F5Pz s22: R_v 0.2 → 0.6 moves J 0.717 → 0.665; f_cl 293 → 400 Hz moves J 0.717 → 0.671.
  - F5z s33: ζ_PLL 2.0 → 3.0 moves J 0.816 → 0.536.

  These probes are coarse and are not a joint re-optimisation.
- **PLL −3 dB bandwidth.** I used the standard type-2 formula, f_n·√(2ζ²+1+√((2ζ²+1)²+1)):

  | PLL setting | Example | −3 dB bandwidth |
  |---|---|---|
  | f_n = 8 Hz, ζ = 0.9 | relaxed F5 | 18.6 Hz |
  | f_n = 8 Hz, ζ = 2.0 | relaxed F5z | 34.0 Hz |
  | f_n = 15 Hz, ζ = 1.0 | performance F5P | 37.2 Hz |
  | f_n = 20 Hz, ζ = 0.5 | B5 | 36.3 Hz |

- **Per-SCR optimum of the least ζ along the g path.** The optimum is at g = 0.86 (SCR 1.25) and g = 0.65 (SCR 2.0). These are exactly the family-switch points. The Stage-2 robust value g = 0.75 is at neither.

## 3. Fairness audit

**Budgets.** Every architecture gets 1200 evaluations × 3 seeds; I checked this in the code. Equal budgets with higher dimension favour the SSDC-free side, as the authors state. However, no run is converged (check #8). Comparisons are therefore between budget-limited optima, and the SSDC architectures are the more budget-limited ones.

**Bounds.** f_cl → 300 Hz and f_n → 8 or 15 Hz in essentially every winner, so J is bound-limited. The extra bound-activity claims (R_v, f_pf, ζ_PLL) hold only for some seeds (check #9). My coarse probes did not show that the SSDC-free side is starved by the R_v, ζ_PLL or f_cl bounds.

**SSDC-free candidate set.** The set (continuous g, first-order PLL prefilter, R_v, first-order predictor) is reasonable but not "strongest". It is missing:
- higher-order or notch PLL prefilters;
- PLL frequency-feedback damping inside the PLL. This is close to what the SSDC is: washout → LPF → lead-lag on PLL Δω, injected on i_d*;
- impedance-reshaping or q-axis voltage feedback;
- SCR-scheduled gains with estimation error;
- a model-based Smith predictor with mismatch.

The predictor horizon equals the true delay in every training case and in all of H1, including 500–600 µs. That is perfect delay knowledge, tested only at ±30 % (H5b, HT11). This affects F5 and S3 equally, so it does not bias the pair. It does flatter both against reality.

**Objective mismatch (important).** The relaxed-class hold-out gap (F5 vs S3, best-best +0.126) is not shown to come from the SSDC. Three of the four S3 seeds with K = 0, which are designs inside the F5 search space, keep hold-out min ζ 0.549–0.584 [file, own]. That is above every F5 seed (≤ 0.527). The F5 optimiser does not select such designs because their training J is lower (0.687 for S3 s22 with K = 0). The relaxed-class "robustness benefit" is therefore mostly a consequence of the training objective, not evidence of SSDC value.

The HV §3.1 caveat ("ablation does not measure incremental value") is correct. But the authors do not draw this converse conclusion, and it undercuts HV §6.2 for the relaxed class. In the performance class the ablated designs fall to ζ ≈ 0.19, below F5P (0.226–0.371). There the gap is SSDC-dependent.

**POST-HOC ζ_PLL widening.** This is a legitimate correction: it removes a bound handicap of the SSDC-free performance designs, it is symmetric, and it is selected by the training objective. It narrowed the performance-class SSDC advantage (+0.19 → +0.046), so it was not chosen to favour the SSDC. Two issues remain:
1. In the relaxed class ζ_PLL is again bound-active at 2.0, in F5z s33 and S3z s11/s22.
2. HV §3 generalises "widening lowered hold-out min ζ" from the relaxed class only. In the performance class it **raised** F5P from 0.226/0.371 (worst/best) to 0.379/0.383. Using the relaxed-class result to discount the one pair where the SSDC advantage fails (F5z vs S3z, −0.021) is mildly one-sided.

**Hold-out independence.** File timestamps show:
- the linear hold-out (`S3_config.json`, 06:25:36) was written before any optimisation result existed (06:58:48);
- the time-domain conditions HT1–HT12 (`K_s3_validate.py`, last modified 06:32) were also fixed before any result.

This is stronger than HV §1 states. The zwide runs (07:27 onward) postdate the hold-out results (07:16), as disclosed. The HT9 diagnostic is post hoc. The hold-out remains inside the same averaged model: it varies conditions, not model form. There is no EMT, discrete-time control, PWM or frequency offset, which Stage 2 listed as required.

**Performance class.** In practice the "performance class" (f_cl ≥ 200 Hz, f_n ≥ 15 Hz) is only the f_n floor, because relaxed winners already sit at f_cl ≈ 300 Hz. The reports give no physical justification for it.

f_n is not a bandwidth measure when ζ_PLL is free. F5z (f_n 8 Hz, ζ 2) has a −3 dB bandwidth of 34 Hz, about the same as F5P's 37 Hz [own]. The only regime where the SSDC adds a consistent training margin is therefore defined by a parametrisation-dependent constraint. It should be restated as a physical specification (PLL bandwidth or response time, current-loop rise time, grid-code response time) and the comparison redone. Until then it may be an artificial handicap for the SSDC-free designs.

## 4. Saturation audit

- **Metric.** max over 1–1000 Hz of |H_{E→u}|, a peak gain for grid-voltage *magnitude* disturbances. It is computed by finite differences; my 3000-point grid check agrees.
  - The rationale "a 10 % step uses ≤ half the authority" is not guaranteed: an H∞ bound limits the sinusoidal steady-state response, while a step peak is bounded by the L1 norm of the impulse response.
  - Empirically the 10 % sag peak |u| is ≤ 0.034 for the saturation-aware designs [file].
  - The metric excludes phase jumps and SCR changes. The SCR steps drove W_S3 to the clip (0.100 pu) [file].
- **Coverage.** The constraint is enforced at 4 points only. It is violated off-design by up to 47 % (W_S3P, 0.736) [own]. "Saturation-aware" therefore holds only at those 4 points.
- **Clip in the decisive test.** In the 20 % sag at SCR 1.25, all four saturation-aware SSDC designs that diverged (S3P, S2P, S3z, S3Pz) reached the clip, for 0.38–0.82 % of the horizon, before diverging [file].
  - Neither SR §4.1 nor SR §5.2 says this. "Never at the end" is vacuous for diverged runs.
  - Whether clipping contributed is untested.
- **Classification rules.** These are sound: divergence (including non-finite states) comes first, clip-at-end is a separate class, then the sustained and growing tests. Finite-window settling under clipping is not counted as stable. The 3 s horizon is about 6 washout time constants. One noise seed and short sags (0.10–0.15 s) cannot show region of attraction, sustained-fault behaviour or rare noise events.
- **Anti-windup.** Back-calculation exists only on the converter-voltage limit. The current-reference limit can **never** bind by construction: |i₀| = 1 and |u| ≤ 0.1 give |i*| ≤ 1.1 = I_MAX, except in the L8 step. "Current limit active in 0 samples" is therefore not evidence of margin, and there is no LVRT current logic.

## 5. Task 4 audit (numerics and labels)

- **Padé convergence and training exact/AP checks.** These are verified (checks #22 and §2). The hold-out exact checks are overstated (checks #23 and #24).
- **Exact roots are seeded from Padé-7/9 roots.** The argument principle counts only RHP roots (σ = 0). A badly damped but stable exact root that was missed by the seeds would go undetected. A shifted contour (σ < 0) would close this gap. I found no discrepancy in the cases I checked.
- **Continuation.** It uses Hungarian matching on raw eigenvalues.
  - Families pass through the real axis: family 29 at SCR 1.25 goes 75 Hz → real; family 31 at SCR 2.0 starts as a 1.03 Hz, ζ ≈ 1 root and becomes the "13.7 Hz" critical family. Identity through such collisions cannot be established by eigenvalue distance.
  - The authors' caveat is appropriate but should name these cases.
- **"Optimal g is a crossing between families."** At a single operating point the max–min of ζ over g sits at the switch (0.86 and 0.65) [own]. That is the generic property of a max–min optimum, not a physical finding. The Stage-2 robust g = 0.75 coincides with neither switch.
- **"The SSDC damps the slow PLL-synchronisation family."** This is shown only for B4 at 2 SCRs × 300 µs, where ζ rises 0.509 → 0.641. For W_S3 the SSDC raises a 9.7 Hz family (0.466 → 0.834) while the new critical 2.5–4 Hz family *loses* damping (0.954 → 0.811). Participation labels are descriptive only. The general statement in HV §6.4 is over-interpreted.

## 6. Code issues that could bias the comparison

1. `holdout_task`: the `consistent` flag defaults to True when no AP count was made, which inflates "20/20". The summary field `max_pade5_exact_diff` is a Re λ difference but is reported as a ζ difference.
2. Effort is constrained at 4 cases only (`EFFORT_CASES`); see §4.
3. The predictor horizon is the true delay; see §3.
4. Exception handling.
   - `evaluate` returns −5 on failure, which is conservative.
   - The hold-out records valid counts (all 192).
   - `K_s3_seed_holdout` and `K_s3_ablation` use `nanmin`, which silently drops exceptions. Seed hold-out reports valid = 192 for every design. The ablation counts NaN as not stable, so a dropped case would show as < 192. Only S1 s33 shows 188, and I verified those as genuine instabilities.
   - Net: no silent pass found.
5. Designs are selected by best training seed. For F5 that is s33, which has the **worst** hold-out (0.424), so the bold W_F5 vs W_S3 gap in HV §2 (0.424 vs 0.653) is inflated by seed selection. HV §3 corrects this. §2 should point to it.
6. The penalty scaling (10 × excess) is strong enough to make B4 infeasible (objective −0.071). That is consistent and unbiased.

## 7. Survival verdicts

| Test | Verdict | Evidence |
|---|---|---|
| (1) Joint optimisation | **PARTIALLY** | The sequential B4 result is surpassed by SSDC-free joint designs (F4 0.762, F5 0.809). In the relaxed class the joint SSDC gain is +0.002 (1×) and +0.018 (2×), within seed spread. A consistent training gain exists only in the performance class (+0.19 with ζ_PLL ≤ 1, +0.046 with ζ_PLL ≤ 2). |
| (2) Improved SSDC-free competitors | **PARTIALLY** | The performance-class gain shrinks fourfold against the strongest tested competitor but stays positive in every seed. The relaxed-class gain disappears on training, and its hold-out gap is shown by ablation to be largely not SSDC-attributable. The competitor set is incomplete (§3). |
| (3) Saturation constraints | **PARTIALLY** | The effort ≤ 0.5 limit is met at the 4 design points only, and exceeded off-design (up to 0.736). The clip is reached in every diverging saturation-aware SSDC run of the 20 % sag. The current limit cannot bind by construction. Clip ≤ 1 % and nothing at end in the settled runs. Clear phase-jump benefit, but the strong-going SCR step is worse by 31–68 %. |
| (4) Genuine hold-out | **PARTIALLY** | The linear hold-out was pre-declared (timestamps) and seed-robust: worst SSDC beats best SSDC-free in 5/6 pairs. The time-domain hold-out shows no survival advantage: S3P fails HT9 where F5P survives. It is an operating-condition hold-out within one averaged model; model-form hold-out (EMT, discrete-time, PWM, frequency offset) is absent. |

## 8. Required corrections

1. **JO §2:** change "S3 − F5 = +0.005" to **+0.002** (0.8106 vs 0.8085). The 2× difference is +0.018.
2. **JO §2:** delete "plateau within about 600 evaluations". Report the evaluations needed to come within 0.005 of the final value (649–1033 SSDC-free; 769–1200 SSDC; S3 2× still improving at 2149/2400), and state that the runs are budget-limited, not converged.
3. **JO §2:** make the bound-activity statement per variable. f_cl and f_n are on bounds everywhere. R_v, f_pf and ζ_PLL are interior in several winners. ζ_PLL returns to the 2.0 bound in the relaxed zwide runs.
4. **HV §2, §5.1, §6:** change "AP-consistent in 20/20" to: "AP counts on 12–14 of 20 cases per design (239/380), all consistent; the 8 worst cases per design were checked by exact Newton roots only."
5. **HV §2, §6.4:** "max |ζ_Padé5 − ζ_exact| ≤ 3.3e-11" is a Re λ difference in 1/s. The hold-out ζ difference is ≤ 5.7e-8.
6. **SR §4.1:** limit "voltage limit ≤ 0.35 %" to settled runs. Over all runs it reaches 0.70 %.
7. **SR §1.1, §2, §5.1:** state that the effort limit is enforced and verified only at 4 points, and report the off-design exceedances. Qualify "saturation-aware" accordingly. Note that the 0.5 rationale is an H∞ (sinusoidal) bound and excludes phase and SCR disturbances.
8. **SR §4.1, §4.2, §5.2:** disclose that S3P, S2P, S3z and S3Pz reached the clip in the 20 % sag before diverging. Disclose that the current-reference limit cannot bind by construction, so "never reached" is not evidence.
9. **HV §3:** limit "widening ζ_PLL lowered hold-out min ζ" to the relaxed class. In the performance class it raised F5P (0.226/0.371 → 0.379/0.383).
10. **HV §3, §6.2:** limit "the SSDC's benefit appears mainly as robustness off the design nodes" to the performance class. Add that ablated relaxed S3 seeds (K = 0) keep hold-out 0.549–0.584, above every F5 seed.
11. **HV §5.2, §6.4:** state that the per-operating-point optimal g lies at a family switch, as expected for a max–min, and that the Stage-2 robust g = 0.75 does not. Limit "the SSDC damps the slow PLL-synchronisation family" to B4 at the two cases computed, and mention the W_S3 trade-off.
12. **HV §5.2:** note the 100 rad/s jump on a K path, the 1.04e-10 spot maximum (5 spots per path), and the real-axis passages of families 29 and 31.
13. **HV §1:** say "declared before any Task-1 result (written at the start of the optimisation)" rather than "after the runs were fixed".
14. **HV §4.1:** state that the HT9 sag-equivalent point is approximate. PLL loop gain scales with voltage, the SSDC output is not rescaled, and I = 1.11 exceeds I_MAX. The 0.114/0.133 ranking threshold is post hoc.
15. **JO §1, §5:** give a physical justification for the performance class, or label it a design assumption. State that f_n is not a bandwidth measure when ζ_PLL is free.
16. **SR §2:** say where the S1 effort comes from (the ablation CSV) and give the other S1 seeds (0.787, 0.871).
17. **HV §2:** note that W_F5 (best training seed) is the worst F5 hold-out seed, and point to §3.

## 9. Recommended further work (ranked)

1. **Robust training objective for both sides.** Include parameter uncertainty and SCR ≤ 1.15 / long delay in training, then re-compare F5 vs S3 and F5P vs S3P. The ablation shows SSDC-free designs with hold-out ≥ 0.58 exist.
2. **Replace the f_n floor with physical performance specifications** (PLL −3 dB bandwidth or response time, current-loop rise time, grid-code reactive-current response) and redo the decisive pair.
3. **Stronger SSDC-free competitors:** a PLL-internal frequency-damping filter, higher-order or notch prefilters, SCR-scheduled gains with estimation error, impedance-reshaping feedback, and a predictor with model and delay mismatch in training.
4. **Saturation:**
   - enforce effort over the full operating envelope and over phase and SCR disturbance channels;
   - test whether the clip causes the L3 divergences (larger clip, or K → 0 during the sag);
   - add LVRT current logic so that the current limit can bind.
5. **Time domain:** multiple noise seeds, longer and sustained sags, frequency offset, discrete-time control with PWM/EMT, and region-of-attraction style sweeps.
6. **More seeds or budget** until the traces plateau, with convergence reported per architecture.
7. **Continuation:** eigenvector- or participation-based matching, finer steps near collisions, and a shifted-contour AP (σ < 0) to confirm ζ_min completeness.
8. **Complete K5** (independent benchmark agreement) before any external claim.

## 10. Recommended final classification

**B. SSDC incremental benefit CONDITIONAL and needs further validation.**

**Why not A.**
- Relaxed class: no training benefit, and the hold-out gap is largely explained by the training objective rather than the SSDC.
- Performance class: the only consistent benefit occurs there, and the class rests on an unjustified, parametrisation-dependent PLL-frequency floor.
- Saturation-awareness holds only at 4 design points.
- In the time domain the SSDC does not decide survival: S3P fails HT9 where F5P survives.
- The hold-out does not vary model form.

**Why not C.** Within the stated model and the performance class, the SSDC advantage is consistent:
- on training, across seeds;
- after the POST-HOC fairness widening (+0.046 training; worst SSDC seed beats best SSDC-free seed on hold-out by +0.045);
- in ablation, where it is SSDC-dependent;
- in phase-jump and weak-going SCR-step transients (−19 % to −65 % peak ΔP).

I disagree with the reports' wording that the SSDC's benefit is "mainly robustness off the design nodes" in general. That holds only in the performance class. No claim of global optimality, quantum advantage, or readiness for submission is supported or made here.

---

## Author response (added by the authors after the review; the reviewer's text above is unchanged)

**All 17 required corrections (§8) were applied** to `K_Stage3_Joint_Optimization.md`, `K_Stage3_Saturation_Robustness.md` and `K_Stage3_Holdout_Validation.md`. Each corrected passage is marked *"(corrected / added after independent review)"*.

The authors re-verified two of the findings themselves:
- **#23** — the AP count was made on 239/380 cases, all consistent.
- **#24** — the maximum hold-out ζ difference is 5.74e-8.

**Not changed:**
- **Code defect in §6.1.** The `consistent` default in `K_s3_validate.holdout_task` was not changed, so the archived results stay reproducible. It is recorded in `UNRESOLVED_ISSUES.md`, and the reports now cite the true counts.
- **Recommended further work (§9).** None of it was carried out in Stage 3. It is carried into `K_Stage3_Final_Decision.md`.

**Classification.** The authors accept the reviewer's classification **B** and the restriction of the robustness claim to the performance class.

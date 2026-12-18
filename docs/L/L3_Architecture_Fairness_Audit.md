# L3 — Architecture Fairness Audit

Question: were the architectures A–G compared on equal terms, and where does the comparison still favour one side? Data: `results/L/L3_fairness.csv`, `L3_convergence.csv`, `L3_ablation.csv`, `L3_protocol.json`, `results/K/K4_config.json`.

## 1. What is identical for every architecture

| Item | Same for all | Evidence |
|---|---|---|
| Plant, delays, training set (25 cases), hold-out set (192) | yes | K4_config.json; L1 check C1 |
| Objective (min in-band damping, Padé-5; exact-delay verified) | yes | L3_winner_checks: J identical for Padé 3–9 and exact |
| Constraints: limits inactive, Class-P30A requirements (same B_min, rise/settle, M_T, actuator bandwidth) | yes | L3_winner_checks re-verification |
| Effort constraint |H(E→u)| ≤ 0.5 | applies only where an SSDC exists (E, F, G) — it is a constraint *on* the SSDC, not a handicap for the SSDC-free side | K4_config |
| PLL ranges (ζ 0.5–2, f_n 4–35 Hz), inner-loop ranges, g, R_v, T_p | yes | BOUNDS |
| Optimiser, population, F/CR, budget per run (2000 evals), seeds (5), second optimiser (NM, 250 × 8 starts) | yes | L3_protocol |
| Evaluation code path | yes (one `evaluate`) | K4_2_optimize |

## 2. Where the architectures differ (and whether it is fair)

| Item | A | B | C | D | ALL | E | F | G | Comment |
|---|---|---|---|---|---|---|---|---|---|
| Decision variables | 5 | 6 | 6 | 6 | 8 | 8 | 11 | 12 | Equal *evaluations* per run, so the higher-dimensional architectures receive fewer evaluations per dimension (F: 182/dim, A: 400/dim). |
| Fixed (non-optimised) parameters | 0 | 0 | 0 | 1 (pred on) | 1 | 4 (K 2.7, φ −30°, f_ll 38 Hz, pred) | 1 | 2 (pred, sched) | E's fixed Stage-2 SSDC is a *handicap for E* (infeasible in P30A); it is kept as the "unchanged SSDC on a re-tuned inner loop" comparator, not as a fair SSDC optimum. |
| Mean wall time per run (R / P30A), s | 76 / 257 | 72 / 265 | 69 / 245 | 74 / 252 | 78 / 241 | 203 / 399 | 175 / 413 | 211 / 408 | SSDC runs cost 2–3× per evaluation (effort frequency response at 25 cases). Budget was equal in evaluations, so the SSDC side received 2–3× the CPU time. Stated as a limitation of the equal-evaluation choice; the alternative (equal wall-clock) would halve the SSDC budget and worsen its non-convergence. |
| Infeasible fraction of evaluations (R / P30A) | 0 / 0.47 | 0 / 0.39 | 0 / 0.44 | 0 / 0.28 | 0 / 0.35 | 0.28 / 1.00 | 0.12 / 0.42 | 0.09 / 0.48 | Comparable in P30A; in R the SSDC runs waste 9–28 % of evaluations on effort violations. |
| Failed evaluations (exceptions) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | — |
| Plateaued runs (of 5), R / P30A | 5/5 | 5/5, 4/5 | 5/5 | 4/5, 4/5 | 5/5, **3/5** | 4/5, 0/5 | 2/5, 2/5 | 2/5, 1/5 | **Main fairness limitation:** the SSDC architectures are under-converged relative to the SSDC-free ones, and in class P30A the SSDC-free side (ALL) is under-converged too (two seeds still rising, one trapped). The direction of the residual bias in P30A is undetermined (review L6-2). |
| Random NM starts (3) reaching within 0.05 of the DE optimum | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | Landscape multimodal for every architecture; a local optimiser is not a fair comparison tool here. |

## 3. Basin-finding asymmetry (the ablation finding)

The K = 0 ablation (`L3_ablation.csv`, L3_Optimization_Convergence §5) found that in class R the SSDC runs, by exploring with K ≈ 0, located an SSDC-free basin (J = 0.865–0.867) that the five dedicated SSDC-free runs did not (0.825–0.828). The *reported* SSDC-free optimum was therefore not the best SSDC-free design available within the declared bounds, and any SSDC increment computed against it was over-stated by ≈ 0.04 in class R. Phase L corrects this by reporting the SSDC increment against the best SSDC-free design *found by any run* (labelled "found via F/G with K ≈ 0"); the dedicated SSDC-free runs' failure to find it is recorded as an optimiser-coverage limitation, and the corrected class-R SSDC-free optimum (0.867) should be used in any further comparison. In class P30A no such basin was found by either route (G s22 K = 0 re-polished: 0.740 < 0.746).

## 4. Baseline selection

- The SSDC-free side includes every supplementary lever available in the model (feed-forward gain, PLL input filter, virtual resistance, delay predictor with a free horizon) and the Stage-2/3 comparators; it does **not** include PLL-internal damping, notch/higher-order prefilters, a Smith predictor with mismatch, or power-synchronisation (GFM-type) control. The competitor set is therefore incomplete in the direction that could *reduce* the SSDC's measured increment. Unchanged from Stage 4; listed in L_Unresolved_Issues.
- The SSDC side includes a fixed SSDC (E), a co-optimised SSDC (F) and a scheduled SSDC (G); the scheduled one uses the true SCR in training and an SCR-estimate error only in the hold-out/nonlinear tests (an advantage for G in training).
- No architecture was given information the others lacked, except G (SCR knowledge) as stated.

## 5. Verdict

The comparison is fair in requirements, uncertainty set, bounds, objective, constraints, evaluation budget and seeds, and its remaining asymmetries are documented: (i) under-convergence of the 11–12-variable SSDC architectures and, in class P30A, of the SSDC-free ALL as well (residual bias of undetermined sign); (i-b) the SSDC-free P30A optimum is a box-bound-active point (ζ_PLL, T_p, f_c,cl, f_z,cl at their bounds) while the SSDC optimum is interior — the SSDC supplies phase lead that the SSDC-free side can only obtain through clamped variables, so the increment is conditional on the declared bounds until a bound-sensitivity run is made (review L6-3, not done); (i-c) the seed pairing used in the paired statistics is arbitrary because the DE population draw depends on the dimension (review L6-1) — pairing-free statistics are reported in L3 §4; (ii) 2–3× more CPU per evaluation for the SSDC side (bias for the SSDC if budgets were counted in time), (iii) the dedicated SSDC-free runs missed the best SSDC-free basin in class R (bias for the SSDC, corrected post hoc), (iv) an incomplete SSDC-free competitor set (bias for the SSDC, not corrected), (v) G's exact SCR knowledge in training (bias for G). Items (i), (i-b) and (iv) are the ones that still need work before an SSDC increment is claimed.

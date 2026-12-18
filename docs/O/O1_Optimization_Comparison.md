# O1.4 / O1.5 — Matched optimisation on the sampled-data objective and the ranking comparison

- Runner: `src/O1_run.py` (optimisers `M_opt.de_run`, unchanged since Phase M; objective `O_objective.obj`).
- Analysis: `src/O1_analyze.py`.
- Records: `results/O/runs/O1_*.json` (40 DE runs + 2 labelled smoke runs), per-case hold-out in `results/O/holdout/`, checkpoints in `results/O/ckpt/`.
- Tables: `O1_All_Runs.csv`, `O1_primary_endpoint.json`, `O1_rescore_N.csv`, `O1_rescore_O.csv`, `O1_Controller_Ranking.csv` and `O1_ranking_summary.json`.

## 1. What was run

| arm | architecture | runs | evaluations | feasible winners | plateaued (gain in the last 25 % < 0.01) |
|---|---|---|---|---|---|
| A | SF_ALL (8 vars) | 10 seeds (6001–6010) | 4 000 each | 10/10 | 5/10 |
| B | SSDC_F (11 vars) | 10 | 4 000 | 10/10 | 8/10 |
| C | SF_PLEAD (10 vars) | 10 | 4 000 | 10/10 | 3/10 |
| D | SF_DFF (10 vars; NEW: feed-forward low-pass f_ff + angle trim k_th) | 10 | 4 000 | 10/10 | 8/10 |

All 40 runs completed. No evaluation failed (`n_failed` = 0 everywhere); 870–2758 evaluations per run were infeasible (penalised, kept in the traces). Wall time 10–33 min per run on one core.

**Not run.** The secondary CMA-ES arm (pre-declared "if time allows") was not run; nothing is inferred about it. The convergence gate is **not met** for A and C (5/10 and 3/10 plateaued); the comparison below is therefore a comparison at equal budget, not of converged optima.

## 2. Primary endpoint (pre-registered)

Hold-out min ζ (sampled metric, 192 cases), B vs the strongest SSDC-free architecture, which is A by training median (0.387 vs C 0.362 vs D 0.297).

| quantity | value |
|---|---|
| HL shift B − A, 10 vs 10 | **−0.0022**, bootstrap 95 % CI [−0.131, +0.0016] |
| P1 (training-selected B − training-selected A) | −0.0017 |
| Mann–Whitney p | 0.38 |
| hold-out medians A / B / C / D | 0.298 / 0.270 / 0.222 / 0.236 |
| hold-out stable cases | 192/192 for every one of the 40 winners |
| S1 (low-frequency band < 100 Hz) HL B − A | −0.0044, CI [−0.013, +0.005]; P1 +0.019 |
| S3 (validation set) HL B − A | −0.0011 |
| K of the B winners | 0.018, 0.032, 0.000, 0.006, 0.064, 0.000, 0.008, 0.085, 0.214, 0.030 → **7/10 below 0.06** |

**Verdict rule → C.** Neither the primary nor the SSDC-sensitive low-frequency endpoint has a positive CI lower bound.

Two qualifications added after the independent review (O4, issues 4 and 5). (i) The training envelope (T_di 100–450 µs, kept identical to Phase N for comparability) does not cover the hold-out delays that set the endpoint: in 39/40 winners the hold-out minimum is a 500 or 600 µs case. The endpoint therefore measures delay-extrapolation robustness, and the wide negative CI bound (−0.131) reflects two optimiser basins (B landed in the lower basin in 5/10 seeds, A in 3/10), not an SSDC effect. On the **within-envelope hold-out subset** (T_di ≤ 450 µs, 174 cases; `O4_within_envelope_endpoint.json`) the medians are A 0.363, B 0.354, C 0.350, D 0.254 and HL(B − A) = −0.0088, CI [−0.021, +0.002]: the same verdict with a narrow interval. (ii) The training objective is the *global* minimum damping, which for every A/B winner is set by the ≈ 2 476 Hz near-Nyquist mode of the (SCR 1.25, 300 µs, m_cl = m_pll = 0.8) case — a mode that K, φ and f_ll cannot touch. The optimiser therefore had no incentive to use the SSDC, and S1_lf is a *reported*, not an *optimised*, endpoint: verdict C is evidence about the global worst-case damping, **not** about what a band-targeted SSDC optimisation (U-N-8) would give. That test remains unexecuted. The SSDC gain collapses again. Stop rule 2 therefore applied: no further SSDC variants were run in O2 (C_LCL and D_LCL remain conditional and unexecuted).

Pairwise (secondary, Holm-corrected): C − A HL −0.054 (p_Holm 0.055), D − A −0.041 (p_Holm 0.23); B − A, C − D and B − D not distinguishable. Under the sampled objective the plain A architecture is the best of the four, and the "enhanced" architectures C and D do not improve the hold-out minimum. Their hold-out minimum is set by a different mode (C: 316–385 Hz at SCR 5 / 600 µs; D: 14–88 Hz at SCR 1.1–1.3 — the feed-forward low-pass moves the worst case into the PLL band).

## 3. What the sampled objective changed in the designs

Under the Phase-N (continuous exact-delay) objective the A winners had T_p ≈ 217 µs, R_v ≈ 0.49 and f_c = 500 Hz; under the sampled objective **T_p sits at its lower bound (50 µs) in 10/10 A runs** and in 10/10 B runs, f_c 390–500 Hz. Two basins exist: basin 1 (7 A and 5 B seeds; R_v ≈ 0, g 0.12–0.13, hold-out ≈ 0.30, worst case SCR 1.1 / 600 µs near-Nyquist) and basin 2 (A s6005/s6007, B s6002/6004/6006/6007/6009; R_v 0.25–0.50, g up to 0.19, hold-out 0.13–0.26, worst case SCR 5 / 600 µs at 320–390 Hz). (Wording corrected after review issue 8.) The predictor, which the continuous model rewards, is driven out by the sampled model: its one-sample-delayed feed-through is what creates the near-Nyquist mode (O1.3). The sampled winners keep the near-Nyquist mode at ζ ≈ 0.30 on the whole hold-out (worst case SCR 1.1 / 600 µs, 2 476 Hz), versus ζ 0.065–0.19 for every Phase-N design.

## 4. Ranking comparison (O1.5)

All 94 designs (58 feasible Phase-N winners + 6 infeasible/NM, 30 O1 winners with a continuous-model counterpart; the 10 D designs have no continuous counterpart) were scored on the same 192 hold-out cases under three objectives: *orig* (Phase M, Padé(5,5) in-band ζ), *corr* (Phase N exact-delay ≤ 2.5 kHz) and *samp* (Phase O). Kendall τ between the hold-out scores and the number of pairwise reversals:

| set | orig vs samp | corr vs samp | orig vs corr |
|---|---|---|---|
| all 94 | τ = **−0.20** (p 0.004); 2 626/4 371 reversals, 2 069 meaningful (both differences ≥ 0.025) | τ = 0.91; 190 reversals, 11 meaningful | τ = −0.16 |
| Phase-N designs only (64) | τ = 0.03; 982 reversals, 501 meaningful | τ = 0.94; 64 reversals, 0 meaningful | τ = 0.00 |
| Phase-O designs only (30) | τ = 0.94; 13 reversals, 0 meaningful | τ = 0.97; 7 reversals, 0 meaningful | τ = 0.97 |
| stability classification differs | 0 cases | 0 cases | 0 cases |

Design-set level (feasible winners, medians): under *orig* the Phase-N designs score 0.44 and the Phase-O designs 0.27 (N ≫ O); under *samp* they score 0.088 and 0.25 (O ≫ N); under *corr* 0.13 and 0.27 (O ≫ N). The top-5 designs by the original objective (N-A s3005 etc., 0.51–0.52) rank in the bottom half by the sampled objective (0.087–0.088); the top-5 by the sampled objective (O1 A/B, 0.30) score 0.33–0.35 under the original one.

Architecture-level medians (`O1_Controller_Ranking.csv`): Phase-N DE arms — *orig* ranks A > B > C > D_N, *corr* and *samp* rank D_N > C > A > B; but the spread under *corr*/*samp* is 0.131–0.134 / 0.088–0.090, i.e. the architectures are indistinguishable there and the "reversal" is below the 0.025 significance line. Phase-O arms — A > B > D > C under all three objectives.

**Reading.** (i) The *corrected continuous* and the *sampled* objective agree on the ranking (τ ≥ 0.91, no meaningful reversal among Phase-N designs), while the *original* objective disagrees with both (τ ≈ 0) — the Phase-N correction, not the sampling per se, is what changed the ranking; the sampled model changes the *values* (0.13 → 0.09) and the *optimum* (T_p), not the order of existing designs. (ii) The practically meaningful reversal is between design *sets*: the designs the original objective prefers are the ones the sampled model (and the EMT, O3) rate worst, by 0.2–0.4 in ζ. **The independent review (O4, issue 1) showed that this between-set reversal is confounded with the Phase-N ≤ 2.5 kHz mode-set cut**: the continuous exact-delay objective *without* the cut already ranks O1-A above N-A on the training set (0.193 vs 0.146; `review_scratch/r7_output.txt`) because it then sees the predictor feed-through chain roots at 3–5 kHz. The defensible statement is: the continuous objectives get the near-Nyquist chain wrong in one direction (with the cut: over-optimistic, 0.52 for N-A whose EMT-validated damping is 0.09) or the other (without the cut: over-pessimistic, 0.19 for O1-A whose validated damping is 0.39), and only the sampled map is right in both directions. A post-hoc arm (A on the no-cut continuous objective, 5 seeds; `O4_nocut_run.py`) tests whether that objective also removes the predictor; its result is in `O_FINAL_SCIENTIFIC_REVIEW.md`. (iii) Stability classification never differs on the L plant.

## 5. EMT-based ranking (O3; summary)

For the training-selected winners (N-A s3005, N-B s4009, O1-A s6003, O1-B s6003, O1-C s6004, O1-D s6005) the switching EMT (10° phase step, SCR 5) agrees with the sampled model's responses to NRMSE ≤ 0.08 (i_q) and reproduces the sampled model's ordering at 500–700 µs (O1 designs: ζ ≥ 0.21 in the twin; N designs: 0.06–0.23). Details and limits in `O3_EMT_Validation.md`.

## Gate O1

**PASS with qualifications**: the model and criterion are validated for the averaged converter (O1.2), the ranking conclusions above are hold-out based and the training set was never touched by the hold-out. Qualifications: convergence gate not met for A and C; CMA arm not run; the EMT validation of damping values is limited to the averaged model (O3).

# N1.3–N1.4 — Matched optimisation and falsification test

Code: `src/N1_run.py` (Phase-M optimisers `M_opt.de_run` / `cma_run` / `nm_cross` unchanged, objective re-pointed to `N1_objective`), `src/N1_analyze.py` (pre-registered statistics), `src/N1_nm.py`, `src/N1_posthoc_band.py`. Raw records: `results/N/runs/N1_*.json` (trace, best design, full metrics, hold-out and validation summaries), `results/N/holdout/*_holdout.csv` (every hold-out and validation case of every run), checkpoints `results/N/ckpt/*.pkl`. Tables: `N1_All_Runs.csv`, `N1_Convergence.csv`, `N1_Holdout_Statistics.csv`, `N1_primary_endpoint.json`, `N1_secondary_tests.csv`, `N1_posthoc_band.csv`, `N1_posthoc_band_tests.json`; figures `figures/N/figN1_seeds.png`, `figN1_convergence.png`.

## 1. What was run (all as pre-registered unless labelled)

| set | architectures | optimiser | seeds × evaluations | status |
|---|---|---|---|---|
| primary | A SF_ALL, B SSDC_F, C SF_PLEAD, D SF_PLUS | DE rand/1/bin (F 0.7, CR 0.9, pop 24, LHS) | 10 × 4000 each (3001–3010) | complete (160 000 evaluations) |
| second optimiser | A, B | CMA-ES (σ₀ 0.25, IPOP restart) | 10 × 4000 each (4001–4010) | complete (80 000) |
| second optimiser | C, D | CMA-ES | — | **not run** (lowest priority in the frozen order; not needed once A/B CMA were complete — stated as an incompleteness) |
| NM cross-starts | A ← B_DE (K removed); B ← A_DE + SSDC | Nelder–Mead ≤ 1000 | 1 each | complete |
| POST HOC | A and C ← best CMA B design with K removed | Nelder–Mead ≤ 1000 | 1 each | complete (declared 01:30, 10-13) |

Identical for every architecture: plant (L filter, CutM), class P30A requirements, the 28-case training set, the 192-case hold-out, the 24-case validation set, the EXP bounds, the corrected objective and well-posedness constraint, numerical tolerances, current/voltage limits, budget. Every evaluation is counted; there were 0 failed evaluations and 30–55 % infeasible evaluations per architecture and optimiser (constraint violations: limits, effort, class P30A, well-posedness).

## 2. Results

| arch | opt | training best / median / worst | feasible winners | plateaued (gain < 0.01 in last 25 %) | top-3 spread | mean best at 1k/2k/3k/4k | hold-out min ζ_Ω: training-selected / median / range | validation (selected) | K: median, # K ≈ 0 | parameters |
|---|---|---|---|---|---|---|---|---|---|---|
| A SF_ALL | DE | 0.519 / 0.507 / 0.395 | 10/10 | 2/10 | 0.004 | 0.33/0.43/0.49/0.50 | 0.133 / 0.131 / 0.103–0.138 | 0.265 | — | 8 |
| A SF_ALL | CMA | 0.521 / 0.491 / infeasible | 8/10 | 10/10 | 0.000 | (2 infeasible runs) | 0.132 / 0.132 / −1–0.136 | 0.265 | — | 8 |
| B SSDC_F | DE | 0.515 / 0.484 / 0.385 | 10/10 | 2/10 | 0.009 | 0.29/0.39/0.44/0.48 | 0.132 / 0.131 / 0.104–0.193 | 0.262 | 0.05, 5/10 | 11 |
| B SSDC_F | CMA | 0.552 / 0.458 / infeasible | 7/10 | 8/10 | 0.005 | (3 infeasible runs) | **0.261** / 0.121 / −1–0.261 | 0.289 | 0.27, 2/10 | 11 |
| C SF_PLEAD | DE | 0.512 / 0.470 / 0.366 | 10/10 | 0/10 | 0.010 | 0.29/0.36/0.42/0.47 | 0.131 / 0.133 / 0.110–0.143 | 0.262 | — | 10 |
| D SF_PLUS | DE | 0.560 / 0.429 / 0.360 | 9/10 | 0/10 | 0.054 | 0.27/0.34/0.39/0.43 | 0.157 / 0.134 / 0.106–0.175 | 0.283 | — | 12 |

(Infeasible = the run ended without any feasible design; kept and counted. "K ≈ 0" = K < 1 % of the bound 6.)

**Convergence.** The pre-registered gate (≥ 8/10 plateaued and top-3 spread < 0.01) is **not met** for any DE arm: the corrected objective is much harder than the Phase-M one (training objective still rising 0.01–0.06 in the last 1000 evaluations). It is met for both CMA arms, but CMA lost 2–3 of 10 runs to infeasibility. The comparison is therefore reported as **not fully converged** for DE.

**Which mode limits.** Training: the worst case is the 10–28 Hz PLL/grid mode in most winners (column `train_f_worst_Hz`). Hold-out: the worst case of every DE winner is the neutral chain at 2.2–2.6 kHz in the T_di = 600 µs conditions (outside the training delays), ζ 0.10–0.19 — a mode no SSDC can reach.

### Primary endpoint (DE, pre-registered)

Strongest SSDC-free architecture by median training objective: **A SF_ALL** (0.507; C 0.470, D 0.429).

| quantity | value |
|---|---|
| P1: hold-out min ζ_Ω, training-selected B − A | **−0.0008** (0.1319 − 0.1327) |
| P2: Hodges–Lehmann shift, 10 × 10 seeds, 95 % bootstrap CI | **+0.0003 [−0.006, +0.029]** |
| convergence gate both sides | not met |
| verdict rule (N1 part) | **C** (CI includes 0; HL < 0.025) |

Secondary (DE, Holm family on hold-out min ζ): B vs A p = 0.91, vs C p = 1.0, vs D p = 0.97 — none significant, none practically relevant. Training objective B vs A: HL −0.021 [−0.044, −0.001] (B slightly *worse*, the larger search space converging more slowly).

### Second optimiser (CMA-ES, A and B)

HL shift of hold-out min ζ_Ω +0.001 [−0.067, +0.116]; but the **training-selected** B design has hold-out 0.261 vs 0.132 for A (+0.129). This is the only place in Phase N where B beats A on the primary metric, so it was examined (post hoc, labelled):

* The CMA B winners with high hold-out (seeds 4001, 4002, 4006, 4009) all lie in one basin: almost no PCC feed-forward (g ≈ 0.001), minimal predictor horizon (T_p ≈ 50 µs), ρ(D11) ≈ 0.07–0.08. With so little feed-through the neutral chain is strongly damped and stops being the worst hold-out mode.
* Ablation of the best one (s4001): K → 0 leaves the hold-out min ζ_Ω unchanged (0.2481 → 0.2480) while the training J falls 0.547 → 0.238 (its 20 Hz PLL/grid mode).
* Nelder–Mead started from that design without SSDC (post hoc): **SF_ALL reaches hold-out 0.254 and SF_PLEAD 0.257** (vs 0.261 for the B design), with training J 0.407 / 0.405 (vs 0.552).
* Band-limited (post hoc): in that basin the hold-out minimum is below 400 Hz for both: B 0.221–0.288, the SF NM designs 0.278 / 0.292.

So the +0.13 of the CMA comparison is a **basin** difference that CMA found for B and not for A, not an SSDC effect: an SSDC-free controller started in the same basin matches the B design's hold-out damping within 0.004–0.007. Inside the training envelope the SSDC does raise the worst-case damping of that basin (0.41 → 0.55, the 20 Hz mode), but that gain does not appear on the hold-out set and is smaller than what SF architectures reach in other basins (D best 0.560).

### NM cross-starts (pre-registered)

A ← B_DE with K removed: 0.519 training / 0.133 hold-out (B_DE had K = 0 already); B ← A_DE + SSDC (K = 3): 0.428 / 0.112 — adding an SSDC to the best SSDC-free design and re-optimising locally makes it worse.

### Post-hoc band-limited hold-out damping (`N1_posthoc_band_tests.json`; exploratory)

| comparison (B vs …) | below 400 Hz: HL [CI] | below 1 kHz | below 2.5 kHz |
|---|---|---|---|
| A, DE | −0.030 [−0.075, +0.036] | −0.000 [−0.013, +0.034] | +0.000 [−0.006, +0.029] |
| C, DE | −0.028 [−0.087, +0.022] | −0.024 [−0.061, +0.007] | +0.000 [−0.010, +0.029] |
| D, DE | +0.028 [−0.043, +0.079] | −0.020 [−0.071, +0.019] | −0.001 [−0.025, +0.021] |
| A, CMA | **−0.190 [−0.297, −0.019]**, p 0.011 | −0.026 [−0.228, +0.008] | +0.001 [−0.067, +0.116] |

Even in the band the SSDC is designed for (PLL/grid modes below 400 Hz) the B winners are not better; with CMA they are worse, because the low-feed-forward basin trades low-frequency damping for delay robustness.

## 3. Falsification test (N1.4)

H0: *after corrected modelling and fair optimisation, adding SSDC does not produce a robust, practically meaningful improvement over the strongest feasible SSDC-free architecture.*

* Primary (DE): HL +0.0003 with CI [−0.006, +0.029] — H0 **not rejected**. The upper CI bound (+0.029) is below the +0.050 threshold, so an improvement of practical size is also unlikely at this sample size, but failure to reject is **not** proof of equivalence: the DE arms are unconverged, and the CI is a seed-resampling interval, not a bound over all designs.
* Second optimiser (CMA): HL +0.001, CI [−0.067, +0.116] — H0 not rejected; the training-selected difference (+0.129) is explained by a basin that SSDC-free designs also reach (post-hoc NM).
* **SSDC gain collapse:** K < 0.06 in 5/10 DE winners (median K 0.05) and 2/10 CMA winners; the DE training-selected B winner has K = 0.000; the post-hoc ablation shows that where K > 0 the hold-out damping does not depend on it. The collapse is stable across DE seeds but **not** across optimisers (CMA keeps K 0.2–0.6 in its best basin, where K improves only the training-envelope 20 Hz mode).

About the threshold: +0.050 in minimum damping ratio was declared in Phase K Stage 3 as the optimiser resolution and practical-relevance level and has been kept unchanged for continuity. It is not derived from a grid code; a difference of 0.05 means more near ζ ≈ 0.1 (the hold-out worst cases here) than near ζ ≈ 0.5, so it is used only as a comparison threshold between designs.

## 4. Controller complexity

A: 8 tuned parameters (11 states); B: 11 parameters (+ washout, LPF, lead-lag states, 1 ms delay, effort constraint, PLL-frequency signal path); C: 10 (+1 state); D: 12 (+3 states). For no improvement in robust damping, B adds three parameters and a delayed supplementary signal path.

## 5. Gate N1

| item | status |
|---|---|
| corrected objective with all physically admissible modes, spectral abscissa separate, exact-delay verified | done |
| well-posedness via return difference / strong stability, no scalar threshold | done |
| ≥ 10 seeds × 4000 evaluations per architecture, two optimisers | DE: all four; CMA: A and B only |
| failed/infeasible evaluations counted | done |
| convergence | **not met** for DE; for CMA met by A, not by B once infeasible runs are excluded (review N4-4) |
| primary endpoint | computed: verdict rule C |

## 6. Addendum after the independent review (N4-1, N4-3, N4-4)

* **N4-1 — the primary endpoint cannot see an SSDC effect.** Accepted. In 57/57 feasible runs the hold-out minimum comes from the single condition SCR 5 / T_di 600 µs, and in 53/57 it is the near-Nyquist root whose damping is fixed by ρ(D11) (no SSDC parameter). The pre-registered endpoint therefore tests the feed-through, not the SSDC. The sentence in §3 "an improvement of practical size is also unlikely" is withdrawn as an inference from the primary endpoint; the evidence about the SSDC comes from the ablation (K → 0 leaves the hold-out unchanged), the post-hoc band-limited analysis (no benefit below 400 Hz or 1 kHz), the NM cross-starts and the training objective — all secondary or post hoc. The verdict is accordingly worded as "benefit not supported", not "benefit absent".
* **N4-3 — CMA statistic with infeasible runs.** Feasible runs only (A 8, B 7): HL of hold-out min ζ_Ω +0.089 [−0.009, +0.129] with the frozen continuous metric (reviewer's computation); with the sampled-data scoring −0.009 [−0.030, +0.014]. The post-hoc SF designs started in the B basin (§2) would not have been selected by training-only selection (training J 0.41 vs 0.52 for the usual SF winners), so the statement "an SSDC-free controller reaches the same hold-out" holds as an existence statement, not as an outcome of the pre-registered selection rule. Under the frozen continuous metric the CMA B arm therefore shows a non-significant hold-out advantage (+0.089, CI touching 0) produced by a low-feed-forward basin; under the sampled scoring — the better model near Nyquist (N1_Corrected_Objective §6) — the advantage disappears.
* **N4-4 — convergence.** Accepted: the DE gate is not met, and B (11 parameters) is less converged than A (mean gain in the last 25 %: 0.033 vs 0.013). For CMA, runs that ended infeasible count as "plateaued"; counting only runs that ended with a feasible design (A 8, B 7), 8/8 (A) and 5/7 (B) plateaued — the B CMA arm does not meet the ≥ 80 % rule either. The comparison is reported as not fully converged.

## 7. Second-pass addendum (S2-1): the CMA basin in the EMT and the SSDC's role in it

* EMT, all components 150 Hz–2.5 kHz, SCR 5 (`N3_basin_ablation.csv`, declared ≈ 05:45): B CMA s4009 min ζ 0.476 (500 µs) / 0.160 (700 µs); A DE and A CMA winners 0.073–0.074 / 0.055–0.058. The low-feed-forward basin is **genuinely more robust at long delays** — in the EMT, not only in the continuous model; the sampled-data re-scoring (§6) understated it.
* The robustness is **SSDC-independent**: the same design with K = 0 gives 0.454 / 0.164 in the EMT; in the linear hold-out K → 0 changes min ζ by 0.000–0.028 (s4009: 0.261 → 0.233; s4001, s4002, s4006: ≤ 0.001).
* The SSDC's role is in the **training envelope**: K → 0 lowers the training J of the four basin designs from 0.544–0.552 to 0.216–0.310 (the 10–20 Hz PLL/grid mode at the weak-grid training cases). An SSDC-free optimiser started in the basin (post-hoc NM, 1000 evaluations) reached only 0.405–0.407 there. Under training-only selection this is why B's CMA selection lands in the delay-robust basin and A's does not.
* Interpretation: in the low-feed-forward region the SSDC substitutes for the low-frequency damping that the PCC feed-forward otherwise provides; the resulting design is selected for its training score and happens to be more delay-robust for SSDC-independent reasons. This is a *mechanism hypothesis* — post hoc, one optimiser, 4 basin designs, SF counterpart searched only locally — not a demonstrated benefit. It would support verdict B only if a pre-registered test showed that, with the training envelope covering the hold-out delays and equal search effort in the low-feed-forward region, SSDC-free architectures cannot match the SSDC's low-frequency damping there (U-N-8).

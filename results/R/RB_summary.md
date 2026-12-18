# RB — no-cut continuous arm extended to B and C (declared 2026-12-18 14:17 UTC; run 15:00–16:09 UTC)

Continuous exact-delay objective without the Nyquist cut (N1_objective with W_NYQ = ∞, as O4_nocut_run.py), DE unchanged, seeds 6101–6105, 4000 evaluations, architectures B (SSDC_F) and C (SF_PLEAD). Files: results/R/runs/O4nocut_{SSDC_F,SF_PLEAD}_P30A_DE_s610{1..5}.json, hold-out CSVs, checkpoints. Table: tex/tab_revision.tex; Fig. 5 regenerated (make_ms_figs3.py, RF5_holdout_summary.json).

| arch | seed | T_p (µs) | R_v | g | f_c (Hz) | K (SSDC) | hold-out min ζ (sampled metric) | (N1 metric) | worst case | plateau |
|---|---|---|---|---|---|---|---|---|---|---|
| B | 6101 | 50.0 | 0.00 | 0.029 | 495 | 0.067 | 0.206 | 0.181 | SCR 5 / 500 µs, 2463 Hz | yes |
| B | 6102 | 50.0 | 0.00 | 0.030 | 500 | 0.104 | 0.205 | 0.085 | 5 / 500, 2464 | yes |
| B | 6103 | 50.0 | 0.06 | 0.027 | 452 | 0.025 | 0.211 | 0.183 | 5 / 500, 2462 | yes |
| B | 6104 | 57.7 | 0.00 | 0.026 | 485 | 0.000 | 0.199 | 0.173 | 5 / 500, 2463 | no |
| B | 6105 | 50.9 | 0.49 | 0.031 | 477 | 0.009 | 0.162 | 0.161 | 5 / 600, 388 | yes |
| C | 6101 | 50.0 | 0.00 | 0.024 | 467 | – | 0.212 | 0.183 | 5 / 500, 2462 | yes |
| C | 6102 | 50.0 | 0.24 | 0.026 | 500 | – | 0.184 | 0.167 | 5 / 500, 2470 | no |
| C | 6103 | 50.0 | 0.50 | 0.023 | 469 | – | 0.165 | 0.159 | 5 / 600, 389 | yes |
| C | 6104 | 51.7 | 0.00 | 0.024 | 500 | – | 0.201 | 0.177 | 5 / 500, 2465 | no |
| C | 6105 | 50.7 | 0.32 | 0.024 | 500 | – | 0.176 | 0.162 | 5 / 500, 2472 | yes |

Against the ten sampled-arm seeds of the same architecture (sampled metric): B median 0.205 [0.162, 0.211] vs 0.270 [0.135, 0.300], HL +0.083 [−0.045, +0.094]; C 0.184 [0.165, 0.212] vs 0.222 [0.126, 0.284], HL +0.034 [−0.008, +0.076]; A (earlier arm) 0.212 [0.142, 0.217] vs 0.298, HL +0.084 [+0.056, +0.116].

Hypothesis (fixed 14:17 UTC): (a) winners within 10 µs of the T_p bound → **met**, 15 of 15 no-cut winners of A, B and C have T_p 50.0–57.7 µs (and g 0.015–0.031, i.e. the feed-forward gain reduced four to eight times); (b) hold-out within 0.05 of the sampled-objective winners → met for C (median difference 0.038), not for A and B (0.086 and 0.065 in the medians; the intervals of the shift include zero for B and C because the sampled-arm seeds split between two basins).

Reading: removing the Nyquist cut from the continuous objective is enough to move the optimum to the same region as the sampled objective (predictor at its bound, small feed-forward gain, R_v 0–0.5 across seeds) and to recover most of the hold-out gain (0.09 → 0.16–0.22 for all three architectures); the remaining 0.03–0.09 to the sampled-objective winners is the part attributable to the sampled map placing the chain root at the right frequency rather than merely seeing it, consistent with the continuation of Section V-E. The no-cut winners' worst case is the near-Nyquist branch at SCR 5 / 500 µs (2 462–2 472 Hz) in 8 of 10 cases, i.e. they are limited by the same branch that the sampled objective damps to 0.27–0.30. The SSDC gain K collapses to 0–0.10 in the no-cut B arm, as in every other arm. Result reported in full although hypothesis (b) is only partly met.

# RA — seed-matched continuous arm (declared 2026-12-18 14:17 UTC; run 14:20–14:58 UTC, 2 workers)

Continuous exact-delay objective with the Nyquist cut (N1_objective unchanged), architecture A, DE unchanged, seeds 6001–6005 (= the first five seeds of the sampled arm), 4000 evaluations. Files: results/R/runs/RAseed_SF_ALL_P30A_DE_s600{1..5}.json, results/R/holdout/*.csv, checkpoints results/R/ckpt/. Summary: RA_summary.json; table: tex/tab_revision.tex (make_ms_tables4.py).

| seed | continuous arm: hold-out min ζ (sampled metric) | (continuous-cut metric) | T_p (µs) | R_v | g | sampled arm (same seed): hold-out min ζ | T_p | R_v | paired difference |
|---|---|---|---|---|---|---|---|---|---|
| 6001 | 0.0884 | 0.1321 | 217 | 0.50 | 0.190 | 0.2978 | 50.0 | 0.00 | +0.209 |
| 6002 | 0.0883 | 0.1318 | 218 | 0.49 | 0.189 | 0.3006 | 50.1 | 0.00 | +0.212 |
| 6003 | 0.0830 | 0.1201 | 259 | 0.36 | 0.194 | 0.3014 | 50.3 | 0.00 | +0.218 |
| 6004 | 0.0723 | 0.1085 | 275 | 0.49 | 0.252 | 0.2616 | 50.0 | 0.00 | +0.189 |
| 6005 | 0.0880 | 0.1315 | 217 | 0.50 | 0.185 | 0.1793 | 50.4 | 0.25 | +0.091 |

HL shift (sampled − continuous, 5 × 5): **+0.210 [+0.107, +0.218]** under the sampled metric; **+0.160 [+0.073, +0.176]** under the continuous-cut metric. Paired differences all positive, +0.091 to +0.218 (the smallest is seed 6005, whose sampled-arm run is in the second basin). Plateau criterion met by 3 of 5 continuous-arm seeds.

Hypothesis (fixed 14:17 UTC): HL > 0.025 with CI excluding zero, and continuous-arm winners not at T_p ≤ 55 µs → **met** (T_p 217–275 µs, R_v 0.36–0.50, f_c 490–500 Hz, i.e. the same region as the 3001–3010 seeds of the earlier campaign, whose own-metric hold-out minima were 0.103–0.138 against 0.108–0.132 here).

Reading: with seeds, architecture, bounds, training set, constraints, optimiser and budget all identical, the two arms differ in the objective only, and the difference in design region and in hold-out damping is unchanged from the unmatched-seed comparison (+0.209 in Table 5). The seed difference between the campaigns was not a factor.

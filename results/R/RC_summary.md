# RC — delay-to-instability and drift sensitivity (declared 2026-12-18 14:17 UTC; run 14:19–14:25 UTC)

Script `resub/scripts/RC_delay_margin.py`; data `RC_delay_margin.csv` (480 rows = 80 designs × 6 SCR), `RC_drift.csv` (1 680 rows), `RC_drift_summary.txt`. Sampled map and `O_objective` unchanged. Designs: the 40 O1 DE winners (sampled objective, seeds 6001–6010) and the 40 N1 DE winners (continuous exact-delay objective with cut, seeds 3001–3010). HL shift = sampled arm minus continuous arm over the 10 × 10 pairs; bootstrap 95 % CI, 10 000 resamples, seed 0; delays stable up to 1 500 µs entered as 1 500 (lower bound), so the shifts for SCR ≤ 1.6 are censored.

## 1. Smallest computation delay at which the sampled map becomes unstable (ρ ≥ 1), 10 µs grid, median [range] over ten seeds

| arch | arm | SCR 1.1 | 1.3 | 1.6 | 2 | 3 | 5 |
|---|---|---|---|---|---|---|---|
| A | sampled | >1500 (10/10) | >1500 (10/10) | 1470 [1400, >1500] (4 censored) | 1355 [1250, 1400] | 1155 [1030, 1200] | 955 [830, 1000] |
| A | continuous | >1500 (10/10) | 1495 [1490, >1500] (8) | 1385 [1360, 1480] | 1240 [1220, 1320] | 1020 [1020, 1070] | 810 [800, 820] |
| B | sampled | >1500 (10/10) | 1430 [1420, >1500] (8) | 1385 [1280, >1500] (4) | 1365 [1150, 1390] | 1150 [950, 1180] | 935 [770, 980] |
| B | continuous | >1500 (10/10) | 1480 [1480, >1500] (7) | 1400 [1340, >1500] (1) | 1250 [1200, >1500] (1) | 1040 [1000, 1400] | 820 [800, 1080] |
| C | sampled | 1490 (9 censored) | 1465 [1370, >1500] (6) | 1410 [1240, >1500] | 1285 [1110, 1360] | 1070 [930, 1150] | 870 [750, 940] |
| C | continuous | >1500 (10/10) | 1500 (9 censored) | 1420 [1360, >1500] (3) | 1290 [1230, 1450] | 1065 [1020, 1180] | 825 [800, 860] |
| D | sampled | >1500 (10/10) | >1500 (10/10) | 1470 (9 censored) | 1455 (8 censored) | 1400 (8 censored) | 1415 [1290, >1500] (6) |
| D_N | continuous | >1500 (10/10) | >1500 (10/10) | 1415 [1390, >1500] (4) | 1320 [1240, >1500] | 1055 [1020, 1290] | 825 [780, 1070] |

HL shift of the instability delay (sampled − continuous), µs:

| arch | SCR 1.6 | 2 | 3 | 5 |
|---|---|---|---|---|
| A | +100 [+45, +120] | +110 [+70, +140] | +125 [+80, +160] | +150 [+90, +170] |
| B | +30 [−40, +100] | +55 [−55, +130] | +90 [−50, +140] | +80 [−30, +160] |
| C | −45 [−100, 0] | −40 [−150, +20] | −20 [−85, +40] | +40 [−10, +80] |
| D vs D_N | +5 [0, +90] | +150 [+65, +220] | +390 [+270, +455] | +635 [+500, +680] |

**Mode at the instability.** In every one of the 80 designs the first unstable mode is a low-frequency mode, not the near-Nyquist branch: 144–281 Hz for the sampled-arm A/B/C designs, 173–371 Hz for the continuous-arm designs, 49–94 Hz (PLL band) for D. The near-Nyquist branch, which sets the hold-out minimum damping of the sampled-arm designs at SCR 1.1 / 600 µs, is never the mode that crosses the unit circle first.

**Reading.** (i) The delay-to-instability of the two design sets is the same to within one or two hundred microseconds for A, B and C; the sampled-objective designs of A tolerate 100–150 µs more delay at SCR 2–5 (interval excluding zero), B and C show no resolvable difference. (ii) The large difference for D is an architectural effect of the feed-forward filter (D) against the lead-plus-notch (D_N), not an objective-model effect, and belongs to the "not strictly matched" row. (iii) The damping-ratio gain on the near-Nyquist branch reported in Table 5 therefore does not translate into a proportionate gain in ultimate delay tolerance; it is a gain in the modal margin of the branch that is least damped inside the operating range, and the ultimate limit is set by a 150–370 Hz mode whose delay sensitivity differs little between the two sets. This is the engineering interpretation Reviewer 1 asked for, and it is stated as such in the revised Section VI.

## 2. Drift sensitivity (median ζ of the case over ten seeds; sampled arm | continuous arm)

Training-envelope corner SCR 1.25 / 450 µs: nominal A 0.418 | 0.389; +20 % grid inductance (SCR 1.04) 0.304 | 0.410; −20 % 0.430 | 0.323; current-loop gain +20 % 0.427 | 0.349, −20 % 0.408 | 0.415; filter inductance +20 % 0.427 | 0.345, −20 % 0.408 | 0.410. Same pattern for B and C. The sampled-arm designs lose more damping when the grid becomes weaker than SCR 1.1 (their limiting mode is the PLL-band mode on the weakest grid); the continuous-arm designs lose more when the loop gain or the grid strength rises (their limiting mode is the near-Nyquist chain on the strongest grid).

Each arm's own worst hold-out case: at SCR 1.1 / 600 µs (sampled-arm limit) A 0.298 | 0.364, drift range 0.290–0.310 | 0.337–0.379; the +20 % grid-inductance case (SCR 0.92) has no equilibrium at 1 pu current for any design. At SCR 5 / 600 µs (continuous-arm limit) A 0.307 | 0.163; +20 % loop gain 0.205 | 0.078 (min 0.102 | 0.062); −20 % grid inductance 0.250 | 0.091. No drift case takes any of the 80 designs to instability at either corner.

## 3. Status
Analysis complete; results reported whatever their sign (C shows no gain, D's gain is architectural). Feeds: Section VI engineering interpretation (R1-4), the matched-comparison split (R1-2/R2-2), the response letter.

# K4.3 — Robustness and Large-Signal Validation

**Status: COMPLETED.** Code `src/K4_3_validate.py` (parts holdout / td / conv), `src/K4_3_rerunV10.py`, `src/K4_3_relabel.py`. Results `results/K/K4_holdout_linear.csv`, `K4_holdout_summary.json`, `K4_Statistical_Comparison.csv`, `S4_td_runs.csv`, `S4_td_timeseries.npz` (Stage-4 DATA zip), `S4_td_convergence.csv`. Logs `logs/K/K4_3_*.log`. (Stage-4 time-domain files carry the prefix `S4_` because the Stage-2 feed-forward ablation already owns `K4_td_*`.)

**Three corrections made during this task, all recorded in the code and logs:**
1. The loss-of-synchronism detector of the simulator compared the PLL angle with its initial value; a sustained grid-frequency offset (scenario V10) therefore counted as "diverged" after exactly 2π/(2π·0.5 Hz) = 2 s for every design. The detector now uses the angle relative to the moving grid phase (`K_sim4.py`, also `K_sim4d.py`). V10 was re-run for every design and seed (`K4_3_rerunV10.py`); no other scenario is affected (the earlier V10 rows are quoted in the log).
3. The architecture label `C_g+Rv` collided with the comparator prefix `C_` in the design-selection helper, so all six C_g+Rv seeds (instead of the best per class) entered the battery; benign (extra runs only), fixed in the code, and the rows are kept and labelled by seed.
2. A run that settles at a **different operating point** (|P_final − P_eq| > 0.05 pu, P_eq from the post-event network with the converter's actual current references) is now classified `wrong_equilibrium`, not `settled` (`K4_3_relabel.py`; the rule is part of `_td_chunk` for regeneration). It changed 30 rows, all of them 25° phase jumps of class-R designs (§3.2), which the first battery had labelled 'settled'.

## 1. Training / validation split

- **Training:** the 25 linear cases of `K4_config.json` (K4.2 §1).
- **Validation, linear:** the Stage-3 hold-out set, 192 conditions (SCR 1.1–5.0, delays 50–600 µs, gain multipliers 0.8/1.2, filter reactance ±15 %, X/R 3–30, I_op 0.3/0.6, V_ref 0.95/1.05, upf, SSDC delay 0.5/2 ms, predictor-horizon error ±30 %), declared on 2026-10-09 06:25 before any Stage-3 or Stage-4 result; plus, for the scheduled designs, H6 = the 54 H1 conditions with an SCR-estimate error of ±20 % (108 cases).
- **Validation, nonlinear:** 25 scenarios × 3 noise seeds (§3).
- **Labelled overlap:** the nodes (SCR 1.25, 300 µs) and (SCR 2.0, 300 µs) are training nodes and the location of several nonlinear scenarios (different test type: linear vs nonlinear); the multipliers 0.8/1.2 and the upf point appear in training and in H2/H4 at different SCR/delay nodes; nothing else overlaps.

## 2. Linear hold-out (every seed winner: 66 designs + 5 comparators)

All 71 designs are stable in 192/192 conditions (300/300 for G), and no limit is active at any equilibrium. Min ζ per class and architecture (best / median / worst over the 3 seeds; `K4_Statistical_Comparison.csv`):

| Class | Architecture | hold-out min ζ best / median / worst | worst H1 (SCR × delay) | worst H2 (uncertainty) |
|---|---|---|---|---|
| R | A_g | 0.356 / 0.355 / 0.354 | 0.354 | 0.569 |
| R | B_g+PLLfilter | 0.379 / 0.377 / 0.353 | 0.353 | 0.597 |
| R | C_g+Rv | 0.411 / 0.315 / 0.315 | 0.315 | 0.572 |
| R | D_g+pred | 0.576 / 0.567 / 0.562 | 0.562 | 0.736 |
| R | **ALL_SSDCfree** | **0.614 / 0.601 / 0.587** | 0.587 | 0.747 |
| R | E_ALL+fixedSSDC | **0.689 / 0.662 / 0.651** | 0.651 | 0.730 |
| R | F_ALL+SSDC | 0.612 / 0.601 / 0.587 | 0.587 | 0.701 |
| R | G_ALL+schedSSDC | 0.623 / 0.595 / 0.568 | 0.577 | 0.724 |
| P30 | A_g | 0.320 / 0.315 / 0.302 | 0.302 | 0.412 |
| P30 | B_g+PLLfilter | 0.344 / 0.340 / 0.323 | 0.323 | 0.440 |
| P30 | C_g+Rv | 0.296 / 0.269 / 0.265 | 0.265 | 0.451 |
| P30 | D_g+pred | 0.528 / 0.525 / 0.521 | 0.521 | 0.574 |
| P30 | **ALL_SSDCfree** | **0.596 / 0.590 / 0.523** | 0.523 | 0.648 |
| P30 | E_ALL+fixedSSDC (all infeasible) | 0.184 / 0.029 / 0.006 | 0.006 | 0.095 |
| P30 | F_ALL+SSDC (1 infeasible seed) | 0.625 / 0.583 / 0.088 | 0.186 | 0.088 |
| P30 | G_ALL+schedSSDC | 0.691 / 0.601 / 0.417 | 0.417 | 0.489 |
| P20 | ALL / F | 0.578 / 0.577 / 0.531 ; 0.631 / 0.567 / 0.562 | | |
| P45 | ALL / F (1 infeasible) | 0.594 / 0.571 / 0.559 ; 0.647 / 0.540 / 0.134 | | |
| P30A | ALL / F | 0.558 / 0.548 / 0.498 ; 0.583 / 0.562 / 0.494 | 0.498 / 0.494 | 0.622 / 0.601 |

Comparators (T_p 300 µs fixed): B4 0.455; F5 0.422; S3 0.510; F5P 0.215; S3P 0.523 (their Stage-3 values with the true-delay predictor were 0.455 / 0.424 / 0.653 / 0.226 / 0.519: S3 loses 0.14 when the predictor no longer knows the delay).

**Reading (see K4.2 §4 for the paired differences):** the co-optimised and scheduled SSDC designs do not beat the strongest SSDC-free design on hold-out in a seed-robust way; the fixed-gain SSDC (E, class R) does (+0.036 worst-SSDC vs best-free), and it is infeasible in class P. H1 (weak-grid / long-delay extrapolation) is the binding group for every Stage-4 design; H2 (uncertainty) no longer binds because it is in the training set.

## 3. Nonlinear scenario battery (`S4_td_runs.csv`)

**Set-up:** `K_sim4` (exact delays, limits ON, back-calculation anti-windup, SSDC clip ±0.10), 3 s horizon, measurement noise σ_vq 0.002 / σ_dw 1e-3 with **3 independent seeds (7, 11, 23)**, strict classification (diverged / clipped_at_end / sustained_oscillation / growing / settled) plus the new `wrong_equilibrium` class. 27 designs × 25 scenarios × 3 seeds = **2025 runs**, all kept.

**Scenarios (V1–V21):** 3 / 10 / 20 % sags at SCR 1.25 and 10 / 20 % at SCR 2.0; 10° and 25° phase jumps at SCR 1.25, 25° at SCR 2.0; SCR steps 3 → 1.25 and 1.25 → 3; SCR ramps (0.5 s) both ways; ROCOF 5 Hz/s for 0.1 s (+0.5 Hz permanent offset) at SCR 1.25; X/R 3 (SCR 1.5) and 30 (SCR 1.3) with a 10 % sag; current-loop/PLL gain mismatch (×0.8/×1.2 and ×1.2/×0.8) at SCR 1.5/400 µs and 2.5/500 µs; inner delay 500 µs at SCR 1.15 and 100 µs at SCR 1.25 (predictor mismatch); PCC-voltage measurement-gain step +5 %; SCR step with a −20 % SCR estimate reported 100 ms late (affects only the scheduled designs); i_d* and i_q* steps; upf at SCR 1.2/250 µs with a 10 % sag; filter-reactance +15 % at SCR 1.8.

### 3.1 Outcomes (settled / 75; failures are identical across the 3 noise seeds unless stated)

| Design | settled | failures (scenario: class) |
|---|---|---|
| **Class R, all ten designs** (A, B, C×3, D, ALL, E, F, G) | 72 / 75 | V5 25° jump at SCR 1.25: **wrong_equilibrium** (P settles at −0.17 pu instead of 0.95 pu; voltage limit active 93 % of the time) |
| ALL_SSDCfree, class P30 | 72 / 75 | V3 20 % sag at SCR 1.25: diverged |
| F_ALL+SSDC, class P30 | 72 / 75 | V3: diverged |
| G_ALL+schedSSDC, class P30 | **75 / 75** | — |
| E_ALL+fixedSSDC, class P30 (infeasible design) | 75 / 75 | — |
| A_g / D_g+pred, class P30 | 69 / 75 | V3 and V20 (upf, SCR 1.2, 10 % sag): diverged |
| B_g+PLLfilter, class P30 | 72 / 75 | V3: diverged |
| C_g+Rv, class P30 (3 seeds) | 60–66 / 75 | V3, V15 (500 µs delay), V20, and for two seeds also V6/V17 (SCR step): diverged |
| **ALL_SSDCfree, class P30A** | **75 / 75** | — |
| **F_ALL+SSDC, class P30A** | **75 / 75** | — |
| B4, F5, S3 (comparators) | 75 / 75 | — |
| F5P | 72 / 75 | V3: diverged |
| S3P | 69 / 75 | V3, V20: diverged |

- **No clipped_at_end, sustained or growing outcome occurred.** The current-reference limiter was active in ≤ 1.7 % of the samples (B4, S3, S3P, E|P30 only); the SSDC clip in ≤ 1.0 % (B4 1.01 %, E|P30 0.85 %, S3P 0.82 %, E|R 0.76 %, S3 0.43 %; all co-optimised F/G designs 0 %).
- **The ROCOF scenario (V10) is survived by every design** after the detector correction (peak ΔP 0.004–0.026 pu; final frequency error ≤ 0.002 Hz).
- **Where both architectures fail (20 % sag at SCR 1.25 for the P30 pair, 25° jump for every class-R design) no winner is assigned.**

### 3.2 The 25° phase jump: a saturation-induced loss of synchronism of every slow-PLL design

All ten class-R designs (f_n 4–4.6 Hz, measured tracking bandwidth 9–14 Hz) end the 25° jump at SCR 1.25 at P = −0.17 pu with the converter-voltage limit active for 93 % of the horizon, i.e. the PLL locks onto a spurious equilibrium of the saturated system. The K4.4 ablation shows that **with the voltage limit removed the same designs ride through with a peak ΔP of 0.12–0.13 pu**: the failure is caused by the interaction of the slow PLL with voltage saturation, not by the linear dynamics (hold-out ζ ≥ 0.56 for all of them). Every class-P design and every comparator (f_n ≥ 8 Hz, tracking bandwidth ≥ 15 Hz) rides through (peak ΔP 0.20–0.28 pu, settling 0.06–0.13 s). The time-step convergence test (§4) confirms the outcome at dt = 12.5 and 6.25 µs. **This is the first test in this project that separates the classes physically: a PLL requirement is not an artificial handicap, it is what prevents the damping-optimal slow PLL from losing synchronism under a grid-code phase jump.** The SSDC does not change this: E, F and G in class R fail exactly like ALL.

### 3.3 Performance metrics (max over the 3 seeds, settled runs; peak |ΔP| in pu / settling to ±0.01 pu in s)

| Design | 10 % sag SCR 1.25 | 20 % sag SCR 1.25 | 25° jump SCR 1.25 | SCR step 3 → 1.25 | upf, SCR 1.2, 10 % sag | 500 µs delay, SCR 1.15 | meas. error +5 % | IAE 10 % sag | peak current | clip |
|---|---|---|---|---|---|---|---|---|---|---|
| ALL_SSDCfree, R | 0.167 | 0.408 | wrong eq. | 0.351 / 0.23 | 0.260 | 0.193 | 0.167 | 0.0174 | 1.103 | 0 |
| E_ALL+fixedSSDC, R | 0.164 | 0.381 | wrong eq. | 0.330 / 0.26 | 0.241 | 0.186 | 0.117 | 0.0172 | 1.098 | 0.0076 |
| F_ALL+SSDC, R (K 0.06) | 0.169 | 0.410 | wrong eq. | 0.364 / 0.22 | 0.262 | 0.194 | 0.159 | 0.0175 | 1.102 | 0 |
| G_ALL+schedSSDC, R | 0.171 | 0.416 | wrong eq. | 0.379 / 0.21 | 0.267 | 0.197 | 0.152 | 0.0178 | 1.103 | 0 |
| ALL_SSDCfree, P30 | 0.192 | diverged | 0.228 / 0.11 | 0.431 / 0.10 | 0.576 | 0.263 | 0.169 | 0.0175 | 1.241 | 0 |
| F_ALL+SSDC, P30 (K 0.00) | 0.190 | diverged | 0.228 / 0.12 | 0.419 / 0.11 | 0.489 | 0.256 | 0.167 | 0.0176 | 1.233 | 0 |
| G_ALL+schedSSDC, P30 | 0.169 | 0.417 | 0.241 / 0.12 | **0.356 / 0.17** | **0.264** | **0.196** | 0.181 | 0.0169 | 1.113 | 0 |
| ALL_SSDCfree, P30A | 0.186 | 0.966 | 0.233 / 0.12 | 0.404 / 0.13 | 0.405 | 0.243 | 0.173 | 0.0175 | 1.115 | 0 |
| F_ALL+SSDC, P30A (K 0.68) | 0.176 | **0.527** | 0.226 / 0.12 | **0.341 / 0.15** | **0.332** | 0.218 | 0.172 | 0.0171 | 1.105 | 0 |
| B4 | 0.170 | 0.418 | 0.281 / 0.13 | 0.450 / 0.17 | 0.265 | 0.195 | 0.101 | 0.0181 | 1.107 | 0.0101 |
| F5 | 0.192 | 0.536 | 0.262 / 0.11 | 0.538 / 0.13 | 0.340 | 0.231 | 0.103 | 0.0179 | 1.109 | 0 |
| S3 | 0.182 | 0.460 | 0.259 / 0.12 | 0.404 / 0.10 | 0.296 | 0.212 | 0.096 | 0.0179 | 1.098 | 0.0043 |
| F5P | 0.226 | diverged | 0.232 / 0.07 | 0.818 / 0.09 | 0.543 | 0.300 | 0.126 | 0.0175 | 1.119 | 0 |
| S3P | 0.236 | diverged | 0.240 / 0.06 | 0.649 / 0.09 | diverged | 0.398 | 0.108 | 0.0179 | 1.247 | 0.0082 |

(Final operating-point error ≤ 0.001 pu in every settled run; RMS control effort of the SSDC ≤ 0.02 pu; the full 10-metric set per run is in the CSV.)

**Where the SSDC helps in the large-signal tests:**
- **Class P30A (the only class in which the optimiser kept the SSDC on in every seed):** F vs ALL — 20 % sag 0.527 vs 0.966, SCR step 0.341 vs 0.404, upf sag 0.332 vs 0.405, 500 µs delay 0.218 vs 0.243 (−10 to −45 %). Both survive everything.
- **Class P30:** G (scheduled, K(1.25) = 2.1) survives the 20 % sag and the upf sag where ALL and F (K = 0) diverge, with a lower SCR-step peak (0.356 vs 0.431); G is the only P30 design with 75/75.
- **Class R:** E (fixed SSDC) reduces the peaks by 3–7 % and the measurement-error response by 30 %; F and G (K ≈ 0) are indistinguishable from ALL.
- **Where the SSDC does not help:** the 25° jump (class R fails with or without it), the 10 % sags and the small-signal steps (differences ≤ 5 %).


### 3.4 All P30A seeds (added after the independent review, `K4_3_td_P30A_allseeds.py`)

The §3.3 comparison in class P30A used the best seed of each architecture. The battery was therefore repeated for the other seeds (peak |ΔP| in pu, max over 3 noise seeds, settled runs):

| Design (training J) | settled | 10 % sag | 20 % sag | 25° jump | SCR step 3 → 1.25 | upf sag | 500 µs delay sag |
|---|---|---|---|---|---|---|---|
| ALL s11 (0.716) | 72 / 75 | 0.191 | diverged | 0.231 | 0.433 | 0.479 | 0.258 |
| ALL s22 (0.724, best) | 75 / 75 | 0.186 | 0.966 | 0.233 | 0.404 | 0.405 | 0.243 |
| ALL s33 (0.657) | 75 / 75 | 0.179 | **0.470** | 0.223 | 0.389 | **0.308** | **0.217** |
| F s11 (0.673, K 0.16) | 75 / 75 | 0.184 | 0.548 | 0.207 | 0.431 | 0.355 | 0.232 |
| F s22 (0.723, K 0.77) | 75 / 75 | 0.186 | 0.602 | 0.239 | 0.390 | 0.368 | 0.235 |
| F s33 (0.764, best, K 0.68) | 75 / 75 | 0.176 | 0.527 | 0.226 | **0.341** | 0.332 | 0.218 |

The SSDC-free seed s33 has the smallest excursions of all six designs in three of the four decisive scenarios, while the SSDC-free seed s11 diverges on the 20 % sag; the three SSDC seeds all survive (225/225) with excursions between the two SSDC-free extremes. **The "10–45 % smaller excursions" of §3.3 is therefore a best-seed-pair result, not a seed-robust SSDC property; what is seed-robust in P30A is only that all three SSDC seeds survive every scenario while one of three SSDC-free seeds does not.**

## 4. Time-step convergence (`S4_td_convergence.csv`)

20 % sag at SCR 1.25, SCR step 3 → 1.25 and 25° jump, six designs, dt = 25 / 12.5 / 6.25 µs: peak ΔP identical to four decimals; final P identical to four decimals; maximum pointwise difference of P(t) relative to dt = 25 µs ≤ 1.8e-4 pu (sags), ≤ 1.3e-5 (SCR step), ≤ 8.6e-3 (phase jump, at the discontinuity itself); every outcome (settled / diverged / wrong equilibrium) is the same at all three steps.

## 5. Conclusion of K4.3

1. Every Stage-4 design is linearly stable in all 192 (300) hold-out conditions; the co-optimised SSDC does not raise the worst-case damping in a seed-robust way over the strongest SSDC-free design; the fixed-gain SSDC does so only in the reliability class, where both are then defeated by the 25° phase jump.
2. The reliability class (slow PLL) is not a usable class: all of its designs, with or without SSDC, lose synchronism to a spurious saturated equilibrium under the grid-code 25° phase jump at SCR 1.25.
3. In the performance classes, the designs that pass all 75 nonlinear runs are G (P30), all three P30A SSDC seeds and two of three P30A SSDC-free seeds; the excursion advantage of the best P30A SSDC design (10–45 %) is not reproduced across seeds (§3.4), so no seed-robust large-signal SSDC benefit is established.
4. Where both architectures fail (20 % sag at SCR 1.25 in P30; 25° jump in R) no winner is assigned.

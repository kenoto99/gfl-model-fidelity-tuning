# K4.2 — Fair Joint Co-Optimisation under Physical Design Classes

**Status: COMPLETED (budget-limited; no run is converged).** All numbers are NEWLY COMPUTED by `src/K4_2_optimize.py`, `src/K4_2_sensP4.py` and `src/K4_2_ablation.py` (results `results/K/K4_config.json`, `K4_opt_runs.json`, `K4_opt_runs_P4.json`, `K4_opt_trace.csv`, `K4_opt_best.csv`, `K4_opt_best_P4.csv`, `K4_comparators.csv`, `K4_ssdc_ablation.csv`; logs `logs/K/K4_2_*.log`). Hold-out numbers quoted here come from `K4_Statistical_Comparison.csv` (K4.3).

## 1. Declared set-up (`K4_config.json`, written before any run)

**Common plant, operating-point and stability definitions:** the Stage-3 plant (L filter, Thevenin grid, X/R 10 nominal), voltage-support operating point \|i*\| = 1, \|V_pcc\| = 1 (plus one upf case), SSDC delay 1 ms, Padé-5 delay model (exactness verified in K4.6), in-band ζ_min over oscillatory roots below 400 Hz.

**Robust training set (25 linear cases, identical for every architecture):**

| Group | Cases | Count |
|---|---|---|
| nominal | SCR {1.25, 1.6, 2.0, 3.0} × inner delay {100, 200, 300, 450} µs | 16 |
| implementation uncertainty | current-PI gains ×{0.8, 1.2} × PLL gains ×{0.8, 1.2} at (SCR 1.25, 300 µs) and (SCR 2.0, 450 µs) | 8 |
| operating point | unity power factor at (SCR 1.6, 300 µs) | 1 |

Objective J_rob = min in-band ζ over the 25 cases. Stage 3 trained on 30 nominal cases only; the Stage-3 review showed that its hold-out gap was largely an artefact of that objective, so uncertainty is now inside the training set.

**Constraints (all architectures):** limits inactive at every operating point (penalty 1 per case); for SSDC architectures \|H(E→u)\| ≤ 0.5 at **all 25** training cases (Stage 3: 4 cases; penalty 10 × excess). **Class P** adds P1–P3 of K4.1 (penalty 10 × normalised violation); sensitivity classes P20 / P45 change B_min; class **P30A** adds P4.

**Variables and bounds** (identical for every architecture that has them):

| Variable | Range | Note |
|---|---|---|
| f_cl | 100–300 Hz | |
| f_z | 5–40 Hz | |
| f_n (PLL) | **4–35 Hz** | Stage 3: 8–35 |
| ζ_PLL | **0.5–2.0** | Stage 3 main run: 0.5–1.0 |
| g | 0.3–1.0 | |
| f_pf (PLL input filter) | 10–300 Hz, log | |
| R_v | 0–0.2 pu | |
| **T_p (predictor horizon)** | **50–600 µs, a design variable, fixed across the delay cases** | Stage 3 used the true delay of each case (perfect delay knowledge); removed |
| K, φ, f_ll (SSDC) | 0–3, ±60°, 15–45 Hz | |
| K0, K1 (scheduled SSDC, K = clip(K0 + K1(1/SCR − ½), 0, 3)) | 0–3, −3–3 | true SCR in training; estimate error in validation |

**Architectures:**

| Label | Content | Dim. |
|---|---|---|
| A_g | inner loop (f_cl, f_z, f_n, ζ) + feed-forward gain g | 5 |
| B_g+PLLfilter | A + PLL input filter | 6 |
| C_g+Rv | A + virtual-resistance active damping | 6 |
| D_g+pred | A + delay predictor (T_p) | 6 |
| **ALL_SSDCfree** | A + filter + R_v + predictor (strongest SSDC-free) | 8 |
| E_ALL+fixedSSDC | ALL + the Stage-2 SSDC fixed (K 2.7, φ −30°, 38 Hz) | 8 |
| **F_ALL+SSDC** | ALL + co-optimised SSDC (K, φ, f_ll) | 11 |
| **G_ALL+schedSSDC** | ALL + SCR-scheduled SSDC (K0, K1, φ, f_ll) | 12 |

**Optimiser and budget:** differential evolution rand/1/bin (F 0.7, CR 0.9, population 24, Latin-hypercube start), **1000 evaluations × 3 seeds (11, 22, 33) per architecture and class, regardless of dimension**. Classes R and P30 for all 8 architectures; P20, P45 and P30A for ALL and F only. **P30A (requirement P4) was added after the declared configuration was written** (`K4_config.json` 09:46, `K4_2_sensP4.py` 09:55 UTC; it is recorded in `CLASSES` of the code and run by a separate script) and is therefore labelled an exploratory fifth class. Total: 66 runs, **66 000 evaluations, 22 876 of them infeasible (penalised), 0 numerical failures, 10 485 CPU-s** (2.9 h on 2 cores). The winner of each run is re-evaluated with the full metric set.

**Convergence and resolution** *(wording after the independent review)*: the number of evaluations at which the best-so-far value first comes within 0.005 of its final value is 291–1000 (median ≈ 890) across the 60 runs of `K4_opt_trace.csv` plus the 6 P30A runs of `K4_opt_runs_P4.json`; in 2 runs it is the last evaluation. The best-so-far value still rises in the last 200 evaluations by up to 0.076 (median 0.011) and in the last 500 by up to 0.54 (median 0.056). **No run is converged, and no difference between architectures smaller than about 0.05 is resolvable with this budget**; every comparison below is between budget-limited optima, and the 11–12-dimensional SSDC architectures are the more budget-limited ones (equal budget, more dimensions).

## 2. Results — training objective per seed

| Architecture | Class R: J per seed (11 / 22 / 33) | Class P30: J per seed | Feasible seeds (R / P30) |
|---|---|---|---|
| A_g | 0.582 / 0.580 / 0.583 | 0.446 / 0.456 / 0.455 | 3 / 3 |
| B_g+PLLfilter | 0.610 / 0.644 / 0.608 | 0.485 / 0.480 / 0.496 | 3 / 3 |
| C_g+Rv | 0.611 / 0.608 / 0.585 | 0.460 / 0.470 / 0.468 | 3 / 3 |
| D_g+pred | 0.776 / 0.765 / 0.778 | 0.704 / 0.711 / 0.710 | 3 / 3 |
| **ALL_SSDCfree** | **0.785 / 0.799 / 0.807** | **0.747 / 0.688 / 0.768** | 3 / 3 |
| E_ALL+fixedSSDC | 0.774 / 0.826 / 0.811 (effort 0.48–0.50) | infeasible ×3 (0.165 / 0.336 / 0.221, violation 1.5–2.9) | 3 / **0** |
| **F_ALL+SSDC** | **0.862 (K = 0.06) / 0.765 (K = 0.00) / 0.754 (K = 0.28)** | **0.763 (K = 0.00) / 0.726 (K = 3.0) / infeasible (0.099)** | 3 / 2 |
| **G_ALL+schedSSDC** | **0.823 / 0.819 / 0.815** (K(1.25) = 0 / 0.5 / 0.9) | **0.788 / 0.525 / 0.765** (K(1.25) = 2.1 / 0 / 1.7) | 3 / 3 |

Sensitivity classes (ALL vs F):

| Class | ALL per seed | F per seed (K of the winner) | best − best | median − median | worst − worst |
|---|---|---|---|---|---|
| P20 (B_min 20 Hz) | 0.709 / 0.760 / 0.710 | 0.764 (1.57) / 0.730 (0.15) / 0.704 (0.81) | +0.004 | +0.020 | −0.005 |
| P30 | 0.747 / 0.688 / 0.768 | 0.763 (0.00) / 0.726 (3.0) / infeasible | −0.005 | −0.022 | — |
| P45 (B_min 45 Hz) | 0.737 / 0.716 / 0.641 | 0.743 (0.02) / 0.683 (0.13) / infeasible | +0.006 | −0.033 | — |
| **P30A (P30 + actuator bandwidth ≥ 50 Hz)** | 0.716 / 0.724 / 0.657 | 0.673 (0.16) / 0.723 (0.77) / 0.764 (0.68) | **+0.040** | +0.007 | +0.016 |
| R | 0.785 / 0.799 / 0.807 | 0.862 (0.06) / 0.765 (0.00) / 0.754 (0.28) | +0.055 (but K ≈ 0) | −0.034 | −0.031 |

**Mandatory comparators under the Stage-4 objective (`K4_comparators.csv`; T_p = 300 µs fixed, which handicaps them relative to the Stage-4 designs that chose T_p ≈ 600 µs — their Stage-3 values used the true delay of each case):** F5 0.419, S3 0.640 (effort 0.557 > 0.5 → infeasible), F5P 0.209, S3P 0.487 (effort 0.562 → infeasible), B4 0.531 (effort 0.752 → infeasible); F5z 0.585, S3z 0.573. Every Stage-4 ALL design beats every Stage-3 comparator on the robust objective, and the Stage-3 SSDC comparators violate the effort limit once it is enforced on all training cases.

## 3. What the optimiser did with the SSDC

1. **In class R the co-optimised SSDC ends at K ≈ 0 in the best seeds.** The best F seed (J 0.862) has K = 0.06 (effort 0.01); the second has K = 0.00; the third K = 0.28. Its +0.055 over ALL is therefore an **inner-loop/feed-forward solution found in a larger search space** (f_z 40 Hz, f_pf 41 Hz, R_v 0.2), not an SSDC effect: switching the SSDC off in that design changes J from 0.862 to 0.863 (`K4_ssdc_ablation.csv`). The same holds for G in class R (K0 = 0, K1 = −3: no SSDC at SCR ≤ 2, J unchanged when it is removed). *(Review correction 2.)* This is **not evidence that an SSDC cannot help**: the same F design with K ≈ 0 beating every ALL seed shows that the ALL search itself is at least 0.055 short of its optimum, i.e. the comparison resolution is of the order of the reported differences; what the K → 0 outcome shows is that within this budget the optimiser found no SSDC setting worth more than that resolution.
2. **The fixed Stage-2 SSDC (E) is kept alive only because it cannot be switched off.** With K = 2.7 fixed, the optimiser re-tunes the inner loop (g 0.54–0.65, f_cl 214–300 Hz, R_v 0.16–0.18) and reaches J 0.826, +0.019 over ALL (seed spread of ALL 0.022). Removing the SSDC from E's winners drops J to 0.52–0.57, i.e. **E's inner loop depends on the SSDC** — but that dependence was created by the optimiser, and F, whose search space contains E, chose K → 0.
3. **In class P30 the SSDC is either off (F s11, K = 0.00, J 0.763) or at the gain bound (F s22, K = 3.0, J 0.726 < ALL's 0.768), and one F seed and all three E seeds are infeasible** (the fixed SSDC cannot meet the 0.5 effort limit together with a 30 Hz PLL). G reaches 0.788 (+0.020 over ALL, inside ALL's own seed spread 0.688–0.768) in one seed and 0.525 in another.
4. **Only when the actuator-bandwidth requirement P4 is added (class P30A) does the optimiser keep a moderate SSDC in every seed (K 0.16–0.77, effort 0.18–0.20),** with a best-seed gain of +0.040 and a worst-seed gain of +0.016 over ALL. That is the one regime in which a small, consistent training benefit attributable to the SSDC appears in Stage 4; it is of the order of the seed spread (ALL: 0.657–0.724).

## 4. Benefit attributable to the SSDC after inner-loop, PLL and feed-forward optimisation

Paired comparison SSDC vs strongest SSDC-free (ALL), same class, same budget (training J; hold-out min ζ from K4.3):

| Class | Pair | ΔJ best / median / worst | Δhold-out best / median / worst | worst SSDC − best free (hold-out) | feasible seeds SSDC / free |
|---|---|---|---|---|---|
| R | F vs ALL | +0.055 / −0.034 / −0.031 | −0.002 / 0.000 / 0.000 | −0.027 | 3 / 3 |
| R | G vs ALL | +0.016 / +0.020 / +0.030 | +0.009 / −0.006 / −0.018 | −0.046 | 3 / 3 |
| R | E (fixed) vs ALL | +0.019 / +0.011 / −0.011 | **+0.075 / +0.060 / +0.064** | **+0.036** | 3 / 3 |
| P30 | F vs ALL | −0.005 / −0.022 / (−0.589) | +0.029 / −0.008 / (−0.434) | (−0.508) | 2 / 3 |
| P30 | G vs ALL | +0.020 / +0.017 / −0.163 | +0.095 / +0.011 / −0.106 | −0.179 | 3 / 3 |
| P30 | E vs ALL | infeasible | | | 0 / 3 |
| P20 | F vs ALL | +0.004 / +0.020 / −0.005 | +0.053 / −0.010 / +0.031 | −0.016 | 3 / 3 |
| P45 | F vs ALL | +0.006 / −0.033 / (−0.503) | +0.053 / −0.032 / (−0.426) | (−0.460) | 2 / 3 |
| P30A | F vs ALL | +0.040 / +0.007 / +0.016 | +0.025 / +0.014 / −0.003 | −0.064 | 3 / 3 |

(Values in parentheses include an infeasible seed.)

**Reading:**
- **Training:** in no class does the co-optimised SSDC (F) give a median gain above the seed spread; the only consistently positive row is P30A (+0.04 / +0.007 / +0.016).
- **Hold-out:** the co-optimised SSDC gives +0.03 to +0.05 in the best seed in the P classes and ≈ 0 in class R; the "worst SSDC seed vs best SSDC-free seed" test is negative in every pair except E in class R. **The fixed-gain SSDC (E, class R) is the only architecture with a seed-robust hold-out advantage (+0.036 under the strictest test, +0.06 median)**, and it is infeasible in class P.
- **The Stage-3 performance-class advantage (+0.19 → +0.05 after widening) does not reappear once the PLL floor is replaced by measured requirements and the training objective includes uncertainty**; the comparable Stage-4 number is −0.005 (P30) to +0.040 (P30A) best-vs-best.

## 5. Same-design ablation (SSDC switched off, `K4_ssdc_ablation.csv`)

| Design | K (or K(1.25)) | J with → without | hold-out min ζ with → without |
|---|---|---|---|
| E, class R (3 seeds) | 2.7 | 0.774–0.826 → 0.52–0.57 | 0.651–0.689 → 0.536–0.579 |
| F, class R s11 / s33 | 0.06 / 0.28 | 0.862 → 0.863 / 0.754 → 0.737 | 0.612 → 0.612 / 0.601 → 0.611 |
| F, class P30 s22 | 3.0 | 0.726 → 0.500 | 0.625 → 0.447 |
| F, class P30A (3 seeds) | 0.16 / 0.77 / 0.68 | 0.673 → 0.566; 0.723 → 0.602; 0.764 → 0.718 | 0.494 → 0.419; 0.562 → 0.542; 0.583 → 0.567 |
| G, class P30 s11 / s33 | 2.1 / 1.7 | 0.788 → 0.566; 0.765 → 0.596 | 0.601 → 0.514; 0.691 → 0.521 |
| G, class R s11 | 0 (SSDC active only for SCR > 2) | 0.823 → 0.823 | 0.623 → 0.623 |

As in Stage 3, the ablation shows which part of a co-designed controller carries the margin (where K is large the inner loop was tuned to rely on it); it does not measure the incremental value over an independently optimised SSDC-free design — §4 does.

## 6. Conclusion of K4.2

1. Under a robust training objective, equal budgets, equal physical requirements and an effort limit enforced on all training cases, **the co-optimised SSDC ends at K ≈ 0 in the reliability class and in two of the three P-class seeds**; where it stays on, its training gain is within the seed spread and within the optimiser's resolution (≈ 0.05) except marginally in the exploratory class P30A (+0.04 best, +0.016 worst).
2. **The fixed Stage-2 SSDC on a re-optimised inner loop (E) is feasible only in class R**, where it gives a small training gain (+0.019) and a seed-robust hold-out gain (+0.04 to +0.07); it cannot meet the performance class.
3. **The SCR-scheduled SSDC (G) gives no consistent advantage** (+0.02 median in training, ≈ 0 on hold-out) and adds an SCR estimate.
4. All results are budget-limited (no run converged) and bound-limited (f_cl → 300 Hz, T_p → 600 µs in most winners, ζ_PLL → 2.0 in the P classes).

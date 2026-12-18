# L3 — Optimisation Convergence and Statistical Comparison

**Headline (revised after the independent review, L6-1/L6-2/L6-5; the original wording is kept in `L6_Issue_Response_Matrix.md`):** at twice the Stage-4 budget and five seeds, the lower-dimensional SSDC-free architectures (A–D, ALL|R) have plateaued (seed spread ≤ 0.004), while **both** sides of the decisive class-P30A pair are unconverged (ALL|P30A: 3/5 plateaued, one seed trapped at 0.707; F|P30A: 2/5) and the SSDC architectures (F, G) have **not** plateaued in either class. In class P30A the co-optimised SSDC (F) is above the SSDC-free optimum (ALL) in every seed-to-seed comparison: best-vs-best +0.052, **median-vs-median +0.031, mean +0.041**; the seed-paired median, +0.054 as stored, ranges 0.028–0.054 over the 120 equivalent pairings (the seeds of 8- and 11-variable problems are independent draws, so the stored pairing is arbitrary) and only 20 % of pairings reach the pre-declared 0.05 threshold. **The pre-declared engineering-relevance criterion is therefore NOT robustly met; the P30A increment is "reproducible, 0.03–0.05, at or below the practical threshold, with neither side converged and the SSDC-free optimum sitting on four box bounds and the PLL-bandwidth constraint (bound sensitivity not run)."** The K = 0 ablation (§5) shows that in class R the entire apparent difference is an inner-loop basin that the SSDC-free optimiser did not find (an SSDC-free design with J = 0.867 exists; the like-for-like class-R SSDC increment is +0.013, NM vs NM), whereas in class P30A +0.005 to +0.05 remains attributable to the SSDC. The Stage-4 statement "null result at resolution 0.05" is **superseded** in both directions: the class-R SSDC-free optimum was under-estimated by 0.04, and the class-P30A SSDC increment is at the resolution threshold rather than below it. The linear hold-out (§6) and the L4 nonlinear battery add evidence in the same direction, at the same magnitude, for one design pair.

Protocol: `results/L/L3_protocol.json` (declared before any run; problem definition identical to Stage 4). Code: `src/L3_optimize.py` (de / nm / check), `L3_analyze.py`, `L3_ablation.py` (post-hoc, labelled), `L3_holdout.py`. Results: `L3_de_runs.json` (80 runs, full traces), `L3_de_trace.csv`, `L3_nm_runs.json` (128 starts), `L3_winner_checks.csv`, `L3_convergence.csv`, `L3_fairness.csv`, `L3_Statistical_Comparison.csv`, `L3_de_vs_nm.csv`, `L3_ablation.csv`, `L3_holdout_linear.csv`, `L3_holdout_summary.json`, `L3_holdout_pairs.csv`. Logs: `logs/L/L3_*.log`. Figures: `figL3_01_convergence.png`, `figL3_02_seed_spread.png`.

## 1. What was run

| Item | Setting |
|---|---|
| Problem | Stage-4 objective J = min in-band damping over the 25-case robust training set; constraints (limits, effort ≤ 0.5, Class-P30A requirements) unchanged |
| Optimiser 1 | DE rand/1/bin, population 24 (Stage-4 code), **2000 evaluations × 5 seeds** (11, 22, 33 as in Stage 4; 44, 55 new) for all 8 architectures in classes R and P30A (80 runs, 160 000 evaluations, 2.4 h on 2 CPUs) |
| Optimiser 2 | Nelder–Mead (adaptive) on the unit cube, 250 evaluations per start: 5 DE winners (polish) + 3 random starts per architecture/class (128 starts) |
| Winner checks | Padé order 3/5/7/9 and exact-delay J; objective noise at ±1 %; independent re-verification of every constraint incl. nonlinear time-domain i_q* steps |
| Post-hoc additions (labelled) | K = 0 ablation of the SSDC winners with NM re-polish inside the SSDC-free variable set; 192-condition linear hold-out of every seed winner |

Class P30 was not re-optimised (compute budget; P30A = P30 + actuator-bandwidth requirement supersedes it).

## 2. Convergence

| Arch | Class | best / median / worst (5 seeds) | spread | plateaued (gain < 0.01 in last 25 %) | mean gain 1000→2000 evals | gain vs Stage-4 same seed |
|---|---|---|---|---|---|---|
| A_g | R | 0.585 / 0.585 / 0.584 | 0.000 | 5/5 | 0.004 | 0.003 |
| B_g+PLLfilter | R | 0.651 / 0.647 / 0.645 | 0.006 | 5/5 | 0.019 | 0.027 |
| C_g+Rv | R | 0.613 / 0.613 / 0.613 | 0.000 | 5/5 | 0.009 | 0.011 |
| D_g+pred | R | 0.782 / 0.782 / 0.782 | 0.000 | 4/5 | 0.022 | 0.009 |
| ALL_SSDCfree | R | 0.828 / 0.827 / 0.825 | 0.003 | 5/5 | 0.023 | 0.029 |
| E_ALL+fixedSSDC | R | 0.854 / 0.853 / 0.825 | 0.030 | 4/5 | 0.029 | 0.038 |
| F_ALL+SSDC | R | 0.872 / 0.863 / 0.818 | 0.054 | **2/5** | 0.040 | 0.042 |
| G_ALL+schedSSDC | R | 0.868 / 0.862 / 0.835 | 0.034 | **2/5** | 0.053 | 0.035 |
| A_g | P30A | 0.436 / 0.435 / 0.432 | 0.004 | 5/5 | 0.009 | — |
| B_g+PLLfilter | P30A | 0.496 / 0.493 / 0.485 | 0.012 | 4/5 | 0.030 | — |
| C_g+Rv | P30A | 0.436 / 0.432 / 0.407 | 0.030 | 5/5 | 0.017 | — |
| D_g+pred | P30A | 0.709 / 0.708 / 0.707 | 0.002 | 4/5 | 0.014 | — |
| ALL_SSDCfree | P30A | 0.746 / 0.743 / 0.707 | 0.039 | 3/5 | 0.043 | 0.045 |
| E_ALL+fixedSSDC | P30A | infeasible ×5 (J 0.60–0.64 with Class-P violation ≈ 5) | — | 0/5 | — | — |
| F_ALL+SSDC | P30A | 0.797 / 0.774 / 0.751 | 0.046 | **2/5** | 0.044 | 0.053 |
| G_ALL+schedSSDC | P30A | 0.806 / 0.789 / 0.717 | 0.089 | **1/5** | 0.090 | — |

Findings:
- The Stage-4 budget (1000 evaluations) was insufficient for every architecture with ≥ 8 variables: the same seeds gained 0.03–0.08 between 1000 and 2000 evaluations. The Stage-4 "resolution ≈ 0.05" was correct as a description of its own runs.
- At 2000 evaluations the 5–8-variable SSDC-free architectures are converged by the plateau criterion and by the seed spread (≤ 0.004) **except ALL|P30A**: 3/5 plateaued, seeds 33 and 44 still gaining 0.013–0.016 in the last 25 % (0.08 between evaluations 1000 and 2000), and seed 55 trapped in a worse basin (0.707, the D-basin with R_v = 0). The SSDC-free side of the decisive pair is therefore not converged either (review L6-2).
- The 11–12-variable SSDC architectures are **not converged**: best-so-far was still rising at 2000 evaluations in 3/5 (F) and 3–4/5 (G) runs, and the seed spread is 0.03–0.09; the worst F|P30A seed (s11), which supplies the "worst-F > best-ALL" margin of 0.005, rose 0.043 in its last 25 %. Since both sides can still rise, the sign of the remaining optimisation error for the P30A increment is **undetermined** (the earlier statement that it "can only favour the SSDC" was wrong, review L6-2).
- Nelder–Mead polish of the DE winners gains ≤ 0.009 (`L3_de_vs_nm.csv`), i.e. the DE winners are local optima to within the objective's roughness; the NM winner is in the same basin as the DE winner in 14/16 cases. Random NM starts never reach the DE optimum (best 0.58 vs 0.83 for ALL|R; most P30A random starts end infeasible): the landscape is multimodal and constrained, so the local optimiser alone would have been misleading.
- Solver-tolerance sensitivity (`L3_winner_checks.csv`): for every winner the objective is identical for Padé orders 3, 5, 7, 9 and equals the exact-delay minimum damping (max |ΔJ| = 1.3e-9). This is because the objective-defining mode of every winner is a 3–12 Hz mode (ω·T_d ≤ 0.03), for which any Padé order is exact; the check says that the *objective* is insensitive to the delay approximation, not that Padé-5 is adequate for the 100–400 Hz modes (that was established separately in K4.6: error ≤ 5e-8 over the full spectrum).
- Objective noise at ±1 % joint parameter perturbation: std 0.001–0.005 for class-R winners (numerical roughness ≈ 0.01 range); for the Class-P30A SSDC-free winners the range is 0.8–3.3 because the winners sit *on* the PLL-bandwidth constraint (30.0–30.1 Hz vs the 30 Hz minimum) and a 1 % perturbation crosses it. The SSDC winners sit 0.1–1 Hz inside the constraint. This is constraint activity, not numerical noise, but it means the SSDC-free P30A optimum is a boundary optimum whose value depends on B_min at first order (the K4.2 B_min sensitivity, 20/45 Hz, is the relevant check and was done in Stage 4).

## 3. Independent re-verification of the winners (`L3_winner_checks.csv`)

All 30 feasible winners (DE and NM, R and P30A): limits inactive at all 25 training points (re-linearised), 25/25 cases stable, effort ≤ 0.5 where applicable (E|R 0.490, F|R 0.11–0.12, G|R 0.45–0.46, F|P30A 0.34–0.35, G|P30A 0.26), Class-P30A requirements re-measured with the nonlinear time-domain model: i_q* 10–90 % rise 4.2–8.8 ms and 5 % settling 14.8–46 ms at the weak condition (limits 30/60 ms), measured PLL bandwidth 30.0–44.5 Hz (≥ 30), actuator bandwidth 50–137 Hz (≥ 50). E|P30A: infeasible (PLL bandwidth 14.6 Hz with the fixed Stage-2 SSDC) — excluded, as in Stage 4.

## 4. Paired statistics (`L3_Statistical_Comparison.csv`; thresholds from the protocol: engineering-relevant = median paired Δ ≥ 0.05 AND worst-of-better > best-of-other; with n = 5 the smallest attainable two-sided p is 0.0625, so every test is UNDERPOWERED by design and p-values are descriptive)

| Class | Pair | mean Δ | median Δ | min … max | best−best | worst(1)−best(2) | sign test (positive/5) | Wilcoxon p | within resolution (|median| < 0.05) | engineering-relevant |
|---|---|---|---|---|---|---|---|---|---|---|
| R | F − ALL | +0.022 | +0.035 | −0.008 … +0.045 | +0.044 | −0.010 | 3/5 (p 1.0) | 0.31 | yes | no |
| R | E − ALL | +0.020 | +0.025 | −0.003 … +0.027 | +0.026 | −0.003 | 4/5 (0.375) | 0.125 | yes | no |
| R | G − ALL | +0.030 | +0.035 | +0.010 … +0.041 | +0.040 | +0.007 | 5/5 (0.0625) | 0.0625 | yes | no (median < 0.05) |
| R | ALL − D | +0.044 | +0.045 | +0.043 … +0.046 | +0.046 | +0.043 | 5/5 (0.0625) | 0.0625 | yes | no (median < 0.05; seed-robust) |
| P30A | F − ALL | +0.041 | **+0.054** | +0.005 … +0.064 | +0.052 | **+0.005** | 5/5 (0.0625) | 0.0625 | no | **yes (by 0.004)** |
| P30A | G − ALL | +0.039 | +0.057 | −0.028 … +0.060 | +0.060 | −0.029 | 4/5 (0.375) | 0.125 | no | no (not seed-robust) |
| P30A | ALL − D | +0.028 | +0.034 | −0.001 … +0.038 | +0.037 | −0.002 | 4/5 (0.375) | 0.125 | yes | no |
| P30A | E − ALL | E infeasible in all seeds | | | | | | | | no |

Statistically detectable vs practically meaningful (revised after review L6-1/L6-5): the seed pairing is arbitrary because the DE population draw depends on the problem dimension (the protocol's "same initial population structure" justification was wrong), so the paired statistics above are one of 120 equivalent pairings. For F − ALL in class P30A the paired median over all pairings ranges 0.028–0.054 (24/120 ≥ 0.05); the pairing-free statistics are median-vs-median +0.031, mean +0.041, best-vs-best +0.052, and every F seed exceeds every ALL seed (worst F 0.751 > best ALL 0.746 by 0.005, which is below F's own objective roughness at ±1 %, std 0.052). Eight pre-declared pairwise tests were run and one crossed the line by 0.004, uncorrected for multiplicity, at the p floor of 0.0625. **Conclusion: a consistent positive increment of 0.03–0.05 that does not robustly meet the practical threshold.** G − ALL in P30A has a similar magnitude with one failed seed. In class R the SSDC pairs are consistently positive but below the threshold and not seed-robust.

## 5. Attribution ablation (POST-HOC; `L3_ablation.csv`)

For each SSDC seed winner the SSDC was removed (K = 0) with the inner loop unchanged, then the K = 0 design was re-polished (NM, 250 evals) inside the SSDC-free variable set.

| Class | SSDC winner (seed, K) | J with SSDC | J at K = 0, same inner loop | J at K = 0, re-polished | SSDC increment vs re-polished K = 0 | best SSDC-free DE (ALL) |
|---|---|---|---|---|---|---|
| R | F s11 (K 0.011) | 0.864 | 0.865 | **0.865** | −0.001 | 0.828 |
| R | F s44 (K 0.48) | 0.872 | 0.766 | 0.861 | +0.011 | 0.828 |
| R | F s55 (K 3.0) | 0.863 | 0.545 | 0.751 | +0.112 (different basin) | 0.828 |
| R | G s11 / s33 (K ≈ 0) | 0.863 / 0.863 | same | **0.866 / 0.867** | −0.003 | 0.828 |
| R | G s44 (K 2.5) | 0.868 | 0.517 | 0.741 | +0.127 (different basin) | 0.828 |
| P30A | F s11 / s22 / s33 / s44 / s55 (K 0.38–1.58) | 0.751 / 0.774 / 0.795 / 0.797 / 0.771 | 0.709 / infeas. / 0.591 / 0.569 / 0.667 | 0.721 / 0.705 / 0.682 / 0.709 / 0.705 | +0.030 / +0.069 / +0.113 / +0.088 / +0.066 | 0.746 |
| P30A | G s11 / s33 / s44 / s55 (K 0.23–3) | 0.806 / 0.789 / 0.802 / 0.764 | 0.621 / infeas. / 0.697 / infeas. | 0.705 / 0.640 / 0.724 / 0.689 | +0.100 / +0.149 / +0.079 / +0.074 | 0.746 |
| P30A | G s22 (K = 0) | 0.717 | 0.717 | 0.740 | −0.023 | 0.746 |

Reading:
- **Class R:** three of the ten SSDC runs converged to K ≈ 0 and found an SSDC-free design with J = 0.865–0.867 (f_z,cl ≈ 40 Hz, PLL filter ≈ 40 Hz, g ≈ 0.63) that none of the five ALL_SSDCfree runs found (all five sit in the 0.825–0.828 basin: f_z,cl ≈ 25 Hz, filter ≈ 155 Hz). The class-R SSDC "advantage" (+0.035 median) is therefore an **optimiser artefact**: the SSDC architectures explored a region the lower-dimensional search did not. Like for like (NM-polished optima on both sides), the class-R SSDC increment is +0.013 (F|R NM 0.880, K = 0.50, vs SSDC-free 0.867; review L6-6) — below the threshold. The class-R null result stands, and the class-R SSDC-free optimum is corrected upward to 0.867 (labelled as found via the F/G runs).
- **Class P30A:** no SSDC run went to K ≈ 0 except G s22 (whose K = 0 re-polish, 0.740, is below ALL's 0.746). Removing the SSDC from the five F winners and re-polishing gives 0.68–0.72, below ALL's 0.746 — so the SSDC winners' inner loops are *worse* SSDC-free designs; their advantage comes from the SSDC itself: **+0.03 to +0.11 relative to their own inner loop, +0.005 to +0.051 relative to the best SSDC-free design.** This is the first result in the project in which an SSDC increment survives the fair-attribution test in the training objective.

## 6. Linear hold-out (192 conditions declared before Stage 3; `L3_holdout_pairs.csv`)

All 35 seed winners are stable in 192/192 (G: 300/300 incl. SCR-estimate errors). Minimum hold-out damping, paired by seed, SSDC architecture minus ALL:

| Class | F − ALL | G − ALL | E − ALL | ALL − D |
|---|---|---|---|---|
| R | −0.011, +0.006, +0.022, +0.019, **+0.137** (median +0.019) | −0.012, −0.037, −0.012, +0.035, +0.006 (median −0.012) | −0.015, +0.066, +0.063, +0.058, +0.058 (median +0.058) | +0.039 … +0.051 (all 5) |
| P30A | −0.028, +0.039, +0.021, +0.025, +0.053 (median +0.025; 4/5 positive) | +0.025, +0.007, +0.051, +0.038, +0.061 (median +0.038; 5/5 positive) | infeasible | +0.007 … +0.068 |

vs the K = 0 re-polished variants of the same SSDC winners (P30A): F +0.014 … +0.092, G +0.012 … +0.157 — all positive.

The hold-out confirms the direction found on the training set in class P30A (+0.02 to +0.06, 9/10 pairs positive) at a magnitude at or below the practical threshold, and shows two class-R SSDC designs (E, 4/5 seeds, +0.06; F s55 with K = 3, +0.137) whose hold-out margin exceeds anything the training objective distinguishes — the training set (min over 25 cases) saturates the SSDC's benefit at the worst training case, while the hold-out, with its wider conditions, does not. This was already visible in Stage 4 for E (+0.06) and was then attributed to seed variation; with five seeds it is reproducible for E in class R (4/5). Whether these high-gain designs survive the nonlinear battery is the L4 question (Stage-4 class-R designs all lost synchronism on the 25° jump).

## 7. Convergence verdict

- SSDC-free architectures: converged at the declared criteria in class R and for A–D in P30A; **ALL|P30A not converged** (3/5 plateaued, one seed trapped).
- SSDC architectures: **not converged** — plateau criterion failed in 11 of 15 feasible runs; a further doubling of the budget is required before their optimum is known. Because both sides of the P30A pair can still rise, the sign of the residual error is undetermined.
- The ALL|P30A winners sit on four box bounds (ζ_PLL = 2.0, T_p = 600 µs, f_c,cl = 300 Hz, f_z,cl = 5 Hz) and on the 30 Hz PLL-bandwidth constraint, while the F|P30A winners are interior in ζ_PLL, f_z,cl and bandwidth; the bound-sensitivity run planned as O6 was not executed (review L6-3). The P30A increment is **conditional on the declared bounds**.
- The SSDC-free class-R optimum found by the dedicated runs was itself not the global one (corrected via the K ≈ 0 SSDC runs, +0.04). The budget/dimension handicap therefore cut both ways and the fairness audit (`L3_Architecture_Fairness_Audit.md`) records it as the main fairness limitation.
- Consequence for the Stage-4 verdict: "SSDC incremental benefit not supported" must be replaced by "SSDC incremental benefit in class P30A: +0.03 to +0.05 in the training objective (every F seed above every ALL seed; below or at the practical threshold; neither side converged; bound-conditional) and +0.02 to +0.05 in the linear hold-out (4/5 pairs); in class R: +0.013 like-for-like in the training objective (null at the threshold), +0.06 (E, 4/5 seeds) to +0.14 (one F seed) in the hold-out for high-gain SSDCs". Nonlinear evidence: L4 (one design pair).

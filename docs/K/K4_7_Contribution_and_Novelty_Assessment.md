# K4.7 — Scientific Attribution and Novelty Assessment

**Status: COMPLETED.** This document answers the seven attribution questions from the Stage-4 evidence (K4.1–K4.6) and places the findings against the literature that could be verified in this environment (accepted manuscripts and open sources only; where a source could not be read, it is marked). VQLS is not part of this assessment: it remains a secondary numerical-method diagnostic (Phases C–D) and no quantum-advantage claim is made.

## 1. The seven questions

**Q1. Does the SSDC improve robust damping when both architectures meet identical physical tracking requirements?**
Marginally and not reliably. With identical requirements (classes P30, P20, P45 — PLL bandwidth, tracking peak, grid-code reactive-current response), equal budgets and a robust training objective, the co-optimised SSDC (F) changes the training J_rob by −0.005 to +0.006 best-vs-best and −0.03 to +0.02 at the median; the hold-out min ζ by +0.03 to +0.05 best-vs-best and ≈ 0 at the median; under the strict "worst SSDC seed vs best SSDC-free seed" test every pair is negative (K4.2 §4, K4.3 §2). In two of the three P30 seeds the optimiser set K = 0. Only when an actuator-bandwidth requirement is added (P30A) does a consistent but small gain appear (+0.04 / +0.007 / +0.016 best / median / worst on training; +0.025 / +0.014 / −0.003 on hold-out), with K ≈ 0.2–0.8. **Answer: no robust improvement; a small conditional one in class P30A.**

**Q2. Does the SSDC improve large-signal performance under current and voltage limits?**
In class P30A the best-seed pair shows 10–45 % smaller power excursions for the SSDC design at equal survival (75/75), without reaching its clip (K4.3 §3.3) — but this is a **single best-seed pair**: over all P30A seeds (K4.3 §3.4, added after the review) the SSDC-free seed s33 has the smallest excursions of the six designs and the SSDC-free seed s11 diverges on the 20 % sag, so the excursion reduction is not a seed-robust SSDC property. In class P30 the scheduled SSDC (G) survives two scenarios (20 % sag, upf sag) in which both ALL and the co-optimised F (K = 0) diverge. In class R the SSDC changes nothing that matters: every class-R design, with or without SSDC, loses synchronism under the 25° jump through voltage saturation. The Stage-2/3 high-gain SSDCs (B4, S3) reach their clip and the clip costs them up to 20 % in the SCR-step peak (K4.4). **Answer: not established as an SSDC property; a best-seed-pair advantage in P30A and a survival advantage of G in P30 that are within the seed-to-seed variation of the SSDC-free designs.**

**Q3. Does the SSDC improve the minimum stable SCR compared with optimised SSDC-free controls?**
Not shown. Every Stage-4 design is stable down to SCR 1.1 in the linear hold-out (192/192) and no design of either kind is stable at the 20 % sag / SCR 1.25 limit in class P30, so the minimum stable SCR is not resolved by the test set; in class R it is below 1.1 for both. The scheduled SSDC in P30 extends the large-signal envelope (survives the 20 % sag and the upf sag at SCR 1.2–1.25) where the SSDC-free P30 design does not. **Answer: not for the linear minimum SCR; a large-signal envelope extension for G in P30 only.**

**Q4. Is any improvement robust to PLL damping freedom, controller delay, and feed-forward choices?**
No. The Stage-3 performance-class gain (+0.19) disappeared when ζ_PLL was widened (+0.05) and vanished when the f_n floor was replaced by measured requirements and the training objective included uncertainty (−0.005 to +0.04). The predictor horizon, now a design variable, and the delay mismatch in training and hold-out, affect SSDC and SSDC-free designs alike (both chose T_p ≈ 600 µs). The feed-forward gain settles at g ≈ 0.6–0.8 in every class for both kinds. **Answer: the improvement is not robust to these choices; what survives is bounded by the seed spread.**

**Q5. Can a simpler SSDC-free architecture achieve the same benefit with lower implementation complexity?**
Yes for the linear robustness metric: ALL_SSDCfree (PLL filter + R_v + predictor) reaches J 0.81 / hold-out 0.61 in class R and 0.77 / 0.60 in class P30 with no extra sensing or estimation, and the optimiser itself converts F into ALL by setting K → 0. The predictor alone (D) provides most of the gain (J 0.78 / hold-out 0.58 in R). The large-signal advantages (best P30A pair; G in P30) are within the seed-to-seed variation of the SSDC-free designs (K4.3 §3.4). **Answer: yes for damping; the large-signal exception is not established.**

**Q6. Does joint co-design reveal a reproducible trade-off or method not already established in the literature?**
Two reproducible findings are documented, neither of which is an SSDC contribution:
(a) a damping-only objective drives the PLL to its slowest allowed setting and the current response to its slowest allowed setting (K4.1 finding 4: 24–30 Hz actuator bandwidth at SCR 1.25 for every high-damping design), and the resulting slow-PLL designs lose synchronism to a spurious saturated equilibrium under a grid-code 25° phase jump (K4.3 §3.2) although their small-signal damping is the highest in the study;
(b) f_n is not a bandwidth measure once ζ_PLL is free, and in-grid tracking bandwidth differs from the stand-alone analytic value by −30 % to +50 % (K4.1 §3).
Both are consistent with the published qualitative knowledge (Morris et al. 2020 on bandwidth interactions; the well-known PLL-synchronisation loss under saturation) and are quantified here on one model; whether they are novel in the literature could not be established, because the relevant literature could only be sampled (§2). **Answer: a reproducible trade-off, yes; a method or finding shown to be absent from the literature, no.**

**Q7. Is any result still valid on an independently verified benchmark?**
No. K5 BENCHMARK GATE: NOT COMPLETED (K4.5). The discrete-time cross-validation (K4.6 §5) shows that the model's conclusions do not depend on the continuous-controller idealisation, but that is model-form cross-validation, not independent verification.

## 2. Literature verification (sources read in this session; others not accessible)

| Topic | Source (status) | What it establishes | Relation to this project |
|---|---|---|---|
| Low-frequency converter-driven oscillation in weak grids; PLL phase lag reduces the damping of the outer-loop mode; compensator in the power loop | Wu et al., IEEE TPWRS 36(6) 2021, accepted manuscript read | mechanism and a PI+CI compensator; no numeric results | the benchmark of K4.5; the paper's "PLL bandwidth" is a natural frequency (K4.1 §2 and K4.5 §3) |
| Controller-bandwidth interactions for VSCs in very weak grids; avoid PLL bandwidths 5–30 Hz | Morris, Ahmed, Egea-Alvarez, IEEE JESTPE 2020, accepted manuscript abstract read | design region ("stability bubble") with outer loops | source of the 30 Hz level of class P2; our result that the damping optimum sits at the slow edge of the PLL range is consistent with their avoidance band |
| Coordinated q-axis and PCC-voltage feed-forward with a 200 Hz feed-forward filter | Yu, Zheng, Li, Guerrero, Akhavan, IET RPG 16(2) 2022, accepted manuscript read | feed-forward shaping removes the PLL-bandwidth stability limit; no optimisation | our reduced-gain feed-forward g ≈ 0.6–0.8 and the PLL input filter are the same design lever; not new |
| Robust adaptive supplementary control for weak-grid SSOs with grid-following converters | Ameli, Karunaratne, Ray Chaudhuri, Lagoa, arXiv 2501.05693 (2025), abstract read | a supplementary controller added to unchanged standard controls, with a dissipativity certificate; baseline: state feedback | supplementary damping on GFL converters is an active topic; its baselines are not jointly re-tuned inner loops, which is the comparison this project makes |
| Online grid-impedance estimation for adaptive gain scheduling | Monash 2022 (VSG), arXiv 2506.23304 (ANN-based, VSG); abstracts only | SCR-scheduled control needs an estimator with latency and error | architecture G; the estimator is the added complexity (K4.4 §2) |
| Grid-code reactive-current response | SDLWindV 2009 as cited by Feltes et al. 2010; Aurecon/AEMC 2022 summary of NER, VDE-AR-N 4120, IEEE 2800-2022 | 30/60 ms (SDLWindV), 40/70 ms (NER), 60/80 ms (VDE 4120), 2.5/4 cycles (IEEE 2800) | class P1 |
| Phase-jump and ROCOF ride-through | NERC PRC-029-1 (secondary summary) | 25°; 5 Hz/s | scenarios V5 and V10 |
| Not accessible | version of record of Wu et al.; Wu et al. TSTE 2021 (SISO derivation); Azimi & Lotfifard (supplementary controller for IBRs in weak grids, 2022); Zhou et al. TPWRD 2014 (SCR and PLL parameters) and the impedance-based literature (Wang, Harnefors, Blaabjerg et al.) | — | cited from memory only where named; no claim depends on them |

## 3. Contribution matrix

| Claimed or possible contribution | Evidence in this project | Status |
|---|---|---|
| SSDC gives a robust damping increment over re-tuned inner controls | K4.2 §4: ≈ 0 at the median in every class; +0.04 best-case in P30A | **not supported as a general claim; conditional in P30A** |
| SSDC gives a large-signal margin under limits | K4.3 §3.3–3.4: 10–45 % smaller excursions for the best P30A pair, not reproduced across seeds; G survives two scenarios in P30 | **not established (single-seed-pair evidence)** |
| SSDC extends the minimum stable SCR | K4.3 §2: not resolved (all stable to SCR 1.1) | not supported |
| Fixed Stage-2 SSDC + re-tuned inner loop | K4.2 §3: J +0.019, hold-out +0.06 in class R; infeasible in class P; fails the 25° jump like every class-R design | not usable |
| Gain-scheduled SSDC | K4.2/K4.3: ≈ ALL on training and hold-out; best large-signal survival in P30; needs an SCR estimator | conditional, with added complexity |
| Physically measured PLL/current-loop specification replacing a parameter floor | K4.1 | method contribution within the project; novelty vs literature not established |
| Saturation-induced loss of synchronism of damping-optimal slow-PLL designs under a 25° jump | K4.3 §3.2, K4.4 §3 | reproducible finding within the model; consistent with known mechanisms |
| Delay-aware co-design framework (exact-delay verification, robust training, equal budgets) | K1–K4.6 | method; comparable frameworks exist (Morris 2020, Yu 2022 without optimisation) |
| Independent benchmark agreement | K4.5 | **not achieved** |
| Quantum (VQLS) advantage | none new | not claimed |

## 4. What this means for the research direction "Delay-Aware Robust Co-Design of Grid-Following Converters for Weak-Grid Stability"

The defensible content is the co-design method and the two trade-off findings (Q6), with the SSDC as one of several supplementary measures whose value is conditional and small. A manuscript built around an SSDC advantage would not be supported by this evidence; a manuscript built around the co-design/specification method would need (i) an independent benchmark, (ii) a literature survey beyond what could be read here, and (iii) EMT/discrete-time validation beyond the cross-validation of K4.6.

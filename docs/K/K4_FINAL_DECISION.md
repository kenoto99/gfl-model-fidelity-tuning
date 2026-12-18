# K4 — FINAL DECISION (Phase K Stage 4)

**Decision date:** 2026-10-09. Issued after the independent review (`K4_Independent_Reviewer_Report.md`, 34 spot-checks, 30 PASS / 4 FAIL, all failures corrected; 12 required corrections applied, including the all-seed extension of the P30A nonlinear battery). The reviewer's recommendation (C / REFRAME) is adopted.

**Question.** Does the SSDC offer an independently verifiable engineering advantage beyond physically constrained, fully optimised SSDC-free controllers?

## 1. Evidence by test (all within the project's averaged dq model with exact delays)

| Test | Result | Source |
|---|---|---|
| Physical specification instead of the f_n floor | f_n ≥ 15 Hz did not define a bandwidth class (F5z: f_n 8 Hz, measured 49.6 Hz > F5P's 44.6 Hz). Classes redefined from grid-code reactive-current response (SDLWindV 30/60 ms), measured PLL tracking bandwidth (30 Hz, sensitivity 20/45) and M_T ≤ 2; an actuator-bandwidth requirement (P4) was added after the audit showed that every high-damping design had a 24–30 Hz active-current bandwidth at SCR 1.25. | K4.1 |
| Joint co-optimisation, equal budget, robust training set, effort limit on all cases | Training J_rob: co-optimised SSDC (F) vs strongest SSDC-free (ALL): −0.005 … +0.006 best-vs-best, −0.03 … +0.02 median; in class R and in two P30 seeds the optimiser ended at K ≈ 0. Fixed Stage-2 SSDC (E): +0.019 in R, infeasible in P. Scheduled SSDC (G): +0.016 … +0.020. Exploratory P30A: +0.040 best, +0.016 worst. **Optimiser resolution ≈ 0.05 (no run converged)**, i.e. every difference is within resolution. | K4.2 |
| Linear hold-out (192 conditions, every seed) | All 71 designs 192/192 stable. F vs ALL: ≈ 0 at the median; worst-SSDC-seed vs best-free-seed negative in every pair except E in class R (+0.036). | K4.3 §2 |
| Nonlinear battery (25 scenarios × 3 noise seeds, limits, noise) | Class R (slow PLL): every design, with or without SSDC, loses synchronism to a spurious saturated equilibrium under the 25° phase jump. Class P30: ALL and F (K = 0) diverge on the 20 % sag; G survives all. P30A: all three SSDC seeds survive all 75 runs, two of three SSDC-free seeds do; the excursion advantage of the best SSDC seed (10–45 %) is not reproduced across seeds (the SSDC-free seed s33 has the smallest excursions of the six). | K4.3 §3 |
| Saturation / implementation | Limiter, anti-windup, initialisation and power calculation consistent; the SSDC clip matters only for the Stage-2/3 high-gain designs (−20 % peak when removed for B4); the converter-voltage limit, not the SSDC, separates the classes. No extra sensing for the SSDC; an SCR estimator for G. | K4.4 |
| Independent benchmark | **K5 BENCHMARK GATE: NOT COMPLETED.** Crossover location and margin trend of Wu et al. reproduced; the decisive 11 vs 14 Hz contrast is not, and depends on an unpublished grid voltage. | K4.5 |
| Numerical QA | Padé-5 exact to 5e-8; root set complete for Re s > −100 by the argument principle (qualified for long delays); Jacobian converged; linear–nonlinear agreement 1 % at 0.002 pu; sampled-data model confirms the continuous one at 300 µs (≤ 6.6 % peak difference). | K4.6 |
| Attribution | Q1 no robust improvement; Q2 not established; Q3 not shown; Q4 not robust; Q5 yes for damping; Q6 a reproducible trade-off, novelty not established; Q7 no independent benchmark. | K4.7 |

## 2. Verdict

**C — SSDC INCREMENTAL BENEFIT NOT SUPPORTED.**

Within the validated model, equivalent robust damping is achievable without the SSDC by a jointly tuned inner loop, feed-forward gain, PLL filter, virtual resistance and delay predictor; the differences that remain in favour of an SSDC (≤ 0.05 in damping, best-seed-pair large-signal excursions, survival of the scheduled SSDC in two scenarios) are within the optimiser's resolution and the seed-to-seed variation of the SSDC-free designs, so they cannot be attributed to the SSDC. This is a null result at the resolution of the study, **not a proof of absence**: the competitor set is incomplete, the optimisation is budget-limited, and the model form is a single averaged model.

**Readiness: REFRAME RESEARCH CONTRIBUTION.**

The defensible content is the delay-aware co-design and specification method (measured PLL/current-loop requirements instead of parameter floors; robust training set; exact-delay verification; equal-budget attribution), the two reproducible trade-offs (damping-optimal designs trade away actuator bandwidth; slow-PLL designs lose synchronism under a grid-code phase jump through voltage saturation), and the controlled null result on the SSDC. A manuscript built on an SSDC advantage is not supported. Before any manuscript: plateaued optimisation with ≥ 5 seeds, stronger SSDC-free competitors (PLL-internal damping, notch/higher-order prefilters, Smith predictor with mismatch, LVRT/PLL-freeze logic), an all-seed nonlinear battery for every class, an EMT or switching model, and a benchmark with published eigenvalues.

**Not claimed:** global optimality, quantum advantage (VQLS remains a secondary numerical diagnostic), or readiness for IEEE Access submission. No manuscript was drafted.

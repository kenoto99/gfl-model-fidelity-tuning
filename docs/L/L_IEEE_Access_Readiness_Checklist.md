# L — IEEE Access Readiness Checklist (state at the end of Phase L)

Status vocabulary: MET / PARTIALLY MET / NOT MET / NOT ASSESSED. Decision in `L_FINAL_REVIEW.md`: **B — REVISE AND VALIDATE FURTHER**.

| # | Gate | Status | Evidence | What closes it |
|---|---|---|---|---|
| 1 | Baseline integrity: all prior-phase results regenerate from code and data | **MET** | L1: 19/19 checks (bit-for-bit DE seed, statistics, labels, simulator consistency); environment recorded | — |
| 2 | Independent benchmark reproduced | **NOT MET** | L2A: decisive contrast depends on an unpublished parameter; no alternative benchmark with eigenvalues found | authors' data or a benchmark with published eigenvalues |
| 3 | EMT / switching validation of the design model | **PARTIALLY MET** | L2B: independent abc switching model; equilibrium/stability/current pass 44/44; dynamics pass under averaged PWM 28/28 (+12/12 L3 winners); formal gate NOT COMPLETED under the declared switching metric; stability boundary not compared; discriminating L4 scenarios not run in the EMT | re-declared comparison quantity; boundary sweep; 20 % sag and SCR 3→1.1 in the EMT; LCL variant |
| 4 | Optimisation converged on both sides of every reported comparison | **NOT MET** | L3: SSDC-free converged (except ALL\|P30A 3/5); SSDC 11/15 runs not plateaued; worst-seed margin 0.005 below objective roughness | ≥ 4000 evals, ≥ 10 seeds, unpaired statistics |
| 5 | Comparison fairness documented and residual asymmetries bounded | **PARTIALLY MET** | L3 Fairness Audit; K = 0 ablation; class-R artefact corrected; bound-activity of the SSDC-free P30A optimum identified | bound-sensitivity run; competitor set completed |
| 6 | Statistical vs practical significance separated with pre-declared thresholds | **MET (method) / NOT MET (power)** | protocol thresholds declared; n = 5 underpowered; one of eight tests crosses 0.05 by 0.004 and not robustly | ≥ 10 seeds |
| 7 | Hold-out validation of every compared design | **MET** | L3: 192 conditions, all 35 seed winners stable, paired differences reported | — |
| 8 | Nonlinear / large-signal validation with limits, noise, multiple seeds and amplitudes | **PARTIALLY MET** | L4: 38 scenarios × 3 noise seeds × 11 designs, all runs kept; one design pair per architecture only; FRT regime does not discriminate | all L3 seeds through the battery; amplitude sweep finer around the survival limits |
| 9 | Grid-code relevance stated without invented compliance | **MET** | L4 matrix: NOT ASSESSED everywhere (no FRT logic); sources and their verification status listed | FRT logic if compliance statements are ever wanted |
| 10 | Verified literature with DOIs; gap analysis; claim audit | **PARTIALLY MET** | 30 rows (23 DOI-verified); sampled, not systematic; 3 rows unverified/partial | systematic IEEE Xplore/Scopus search; verify L13/L24/L25 |
| 11 | Novelty established relative to the literature | **NOT MET** | G1/G2/G4 "not found in the sample" only | systematic search |
| 12 | Independent adversarial review with author responses | **MET** | L6: 13 issues (1 critical, 4 major, 8 minor), all answered; 1 critical and 3 major accepted with document corrections; 1 major (bound sensitivity) left open | — |
| 13 | Figure-to-data traceability | **MET** | figL2/L3/L4 manifests; figures from saved data only | — |
| 14 | Reproduction instructions and one-command run | **MET** | `run_phaseL.sh`; protocols/tolerances as inputs; logs incl. failed runs | — |
| 15 | No fabricated results, references, agreement or hardware | **MET** | nothing claimed beyond the files; benchmark failure and gate failures stated | — |
| 16 | Manuscript drafted | **NOT STARTED (by rule)** | gates 2, 4, 11 unmet | — |

Readiness summary: 8 MET, 4 PARTIALLY MET, 4 NOT MET (one NOT STARTED by rule). The unmet gates are those that decide whether the main quantitative claim (a small SSDC increment in class P30A) and the novelty statement can be made; the methodological content (gates 1, 5–7, 9, 12–15) is ready.

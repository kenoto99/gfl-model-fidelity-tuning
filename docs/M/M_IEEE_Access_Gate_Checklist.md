# M — IEEE Access Gate Checklist (state at Phase-M closure)

Decision: **2 — REFRAME AS A METHODOLOGICAL / NEGATIVE-RESULT STUDY** (precondition U-M-1/U-M-2 before manuscript development). SSDC attribution: **C**.

| # | Gate | Status | Evidence | What closes it |
|---|---|---|---|---|
| 1 | Baseline reproduced (Phase L numbers from raw data; code paths verified) | **MET** | M0: 15/15; `M0_reproduced_numbers.json` | — |
| 2 | Pre-registration frozen before runs; no selection on hold-out | **MET** (procedure) / **DEFECTIVE** (content) | SHA-256, file times; reviewer check (i) PASS; but the pre-registered objective window and bounds were inconsistent (M6-1/M6-2) | new pre-registration (U-M-2) |
| 3 | Optimisation converged on both sides of every reported comparison | **MET** for BASE and M2c; **N/A** for the pre-registered EXP arm (objective blind) | `M1_convergence_summary.csv`, `M2c_summary.csv` | full corrected EXP re-run (U-M-1) |
| 4 | Parameter bounds physically justified and non-binding for the SSDC-free optimum | **PARTIALLY MET** | BASE: four non-physical active bounds; EXP (corrected): f_c,cl and K interior, T_p at ceiling in 2/10, R_v at 0 | re-run with the corrected objective at 10 seeds |
| 5 | Strongest SSDC-free baselines fairly optimised | **MET** (budget/constraints) / **PARTIAL** (competitor set; 5-seed post-hoc M3b) | `M1_Architecture_Fairness.md`, `M3b_summary.csv` | 10-seed SF_PLEAD (U-M-8); extra competitors optional (can only strengthen C) |
| 6 | SSDC ≥ +0.050 on independent hold-out | **NOT MET** (verdict C) | +0.010…+0.016 (BASE), 0 (M2c), class R +0.107 conditional | — |
| 7 | Robustness across seeds / operating conditions reported with all runs | **MET** | 10-seed statistics; 902 + 528 + 82 nonlinear runs, all kept | — |
| 8 | Nonlinear validation consistent with small-signal conclusion | **MET** | M4A, M4R | EXP designs re-run after U-M-1 |
| 9 | Switching-EMT validation under pre-declared tolerances | **PARTIALLY MET** (gate NOT MET by the mode criterion; all other criteria pass; realisation spread quantified) | `M4_EMT_summary.json` | re-declared envelope metric (U-M-5) |
| 10 | Independent published benchmark reproduced | **NOT MET** for the plant; **PARTIAL** for the method (Burgos-Mellado) | `M5_Independent_Benchmark.md` | external data / hardware (U-M-7) |
| 11 | Verified literature with DOIs; novelty established | **PARTIALLY MET** (48 rows, 45 DOI; novelty "not found in sample") | `M5_Verified_Literature_Matrix.csv` | systematic search (U-M-9) |
| 12 | Independent adversarial review with falsification tests; all issues answered; no unresolved critical reported as resolved | **MET** | M6: 12 issues, 2 critical accepted and answered with M2c; open items carried to U-M-1 | — |
| 13 | Figure-to-data traceability; checksums; environment | **MET** | manifests, `M_SHA256_MANIFEST.txt`, `M_environment.json` | — |
| 14 | One-command reproduction with resource estimate | **MET** | `run_phaseM.sh`, `README_M.md` | — |
| 15 | No fabricated results, references, agreement or hardware | **MET** | discarded attempt kept and labelled; benchmark failures stated | — |
| 16 | Manuscript | **NOT STARTED (by rule)** | gates 2 (content), 6, 10, 11 | U-M-1/U-M-2 first |

Summary: 9 MET, 4 PARTIALLY MET, 2 NOT MET, 1 NOT STARTED. The unmet gates are those that would be needed for a controller claim (6, 10); the methodological contribution is supported on the BASE arm and on the corrected 5-seed EXP arm, and needs the full corrected re-run before it is written up.

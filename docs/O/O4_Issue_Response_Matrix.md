# O4 — Response to the independent review

Reviewer report: `results/O/review_scratch/O4_Independent_Review.md` (with scripts r1–r7 and outputs; unchanged). The reviewer had no part in producing Phase O, read the protocol, change log, docs, code and data, and ran its own checks (about 40 recomputed quantities, 12 falsification attempts).

| # | severity | issue (reviewer) | response | status |
|---|---|---|---|---|
| 1 | Major | Between-set ranking reversal confounded with the Phase-N ≤ 2.5 kHz cut (continuous objective without the cut already ranks O1-A above N-A: 0.193 vs 0.146). | Accepted. Post-hoc arm declared and run (`O4_nocut_run.py`, 5 seeds): the no-cut continuous objective also drives T_p to its bound (5/5), is over-pessimistic (training 0.27–0.32 vs 0.39 sampled) and gives hold-out 0.14–0.22 (between 0.09 and 0.30). Finding restated in `O1_Optimization_Comparison` §4, novelty row 10, `O_FINAL_SCIENTIFIC_REVIEW` §1.5, claim C7. | resolved by restatement + new evidence |
| 2 | Major | Wang benchmark mapping kept the dq decoupling term; "not reproduced" explanation wrong; with the paper's loop the boundary converges to ω_s/6. | Accepted. `O3_benchmark_wang_v2.py` run: 0.1665 vs 0.1667 (P-only, X_c = 0); targets 4/4 unchanged; first explanation withdrawn in `O3_External_Benchmark.md`. | resolved |
| 3 | Major | LCL EMT section misreported 500 µs results; B2 at SCR 1.25 / 500 µs never reaches the model equilibrium; A_LCLp 500 µs predicted unstable. | Accepted. Section rewritten from the CSV with an explicit "equilibrium reached" criterion; O2 delay-margin claim narrowed; new unresolved item U-O-2. | resolved (disagreement preserved) |
| 4 | Major | "No SSDC benefit in its own band" overclaims: K never selected for that band. | Accepted. Reworded (novelty row 12, O1 §2, claim C8, verdict text); U-N-8 listed as unexecuted (U-O-3). | resolved by rewording; test not run |
| 5 | Major | Training envelope does not cover the deciding hold-out delays; −0.131 CI bound is a basin artefact. | Accepted. Within-envelope endpoint computed (HL −0.0088 [−0.021, +0.002], `O4_within_envelope_endpoint.json`) and reported next to the pre-registered one; U-O-4. | resolved by additional reporting; envelope not extended |
| 6 | Minor | "current limit active" unsupported (`sw_frac_ilim` = 0). | Accepted; wording corrected in `O3_EMT_Validation.md`. | resolved |
| 7 | Minor | T_s → 0 convergence holds per mode; global ζ_min does not converge. | Accepted; stated in `O1_Aliasing_Investigation.md` §3 and U-O-11. | resolved |
| 8 | Minor | Design summary described one basin only. | Accepted; both basins described in O1 §3. | resolved |
| 9 | Minor | O2 winners' binding PLL bounds undisclosed. | Accepted; disclosed in `O2_Active_Damping_Design.md`; U-O-8. | resolved (audit not repeated) |
| 10 | Minor | f_s/6 quoted for grid-current control while A_LCL uses converter-current control. | Accepted; corrected with the f_crit = 1/(4T_d) statement. | resolved |
| 11 | Minor | Pre-scan scripts outside the package. | Copied to `src/prescan/`. | resolved |
| 12 | Minor | CMA arm not run; "plateaued" ≠ converged (B basins). | Acknowledged; stated (U-O-6). | open |
| 13 | Minor | Literature verification partly by repository records. | Acknowledged; stated in the matrix and U-O-7. | open |
| 14 | Minor | Shipped vs frozen code differ. | Declared before the review; frozen copies shipped; reviewer verified bit-identical regression; `O_tests.py` checks the hashes. | resolved |

Verdicts: the reviewer recommends C / 2 / CONDITIONAL GO (candidate A, narrow form). The authors' final verdicts are the same.

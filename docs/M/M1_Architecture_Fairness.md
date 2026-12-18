# M1 — Architecture Fairness

| Item | SF_ALL | SSDC_F | SF_PLEAD | SF_PLUS | Fair? |
|---|---|---|---|---|---|
| Plant, delays, training set (25), validation (24), hold-out (192) | identical | identical | identical | identical | yes |
| Objective, penalties, Class-P30A requirements, limits | identical (Stage-4 `evaluate`, M0 B2/B3) | + effort constraint on the SSDC only | identical | identical | yes (the effort limit constrains the SSDC, it does not handicap the SSDC-free side) |
| Decision variables (BASE / EXP) | 8 | 11 | 10 | 12 | equal evaluations per run regardless of dimension (pre-registered); per-dimension evaluations 500 / 364 / 400 / 333 |
| Bounds | BASE = Phase L; EXP = per-variable justified expansion (M2_Physical_Feasibility) | same shared variables; SSDC variables expanded in proportion | same | same | symmetric by construction |
| Budget | 10 DE × 4000 (+ 5 CMA × 4000 at BASE) | same | 10 DE × 4000 (EXP) | same | equal evaluations |
| CPU per evaluation (s) | 0.136 | 0.165 | 0.133 | 0.141 | SSDC side received 22 % more CPU at equal evaluations (reported, not corrected) |
| Feasible fraction of evaluations (P30A) | 0.68 (BASE) / 0.63 (EXP) | 0.63 / 0.59 | 0.58 | 0.58 | comparable |
| Failed evaluations (exceptions) | 0 | 0 | 0 | 0 | — |
| Plateaued runs | 10/10, 9/10 | 8/10, 9/10 | 7/10 | 7/10 | all meet the ≥ 7/10 gate |
| Second optimiser | CMA 5 seeds (BASE) | CMA 5 seeds (BASE) | — | — | run only for the primary pair (compute); pre-registered |
| Cross-starts | from SSDC best (K = 0) | from SF best (+ small SSDC) | — | — | both directions |
| Selection | training objective only (`M_primary_endpoint.json` records the selection medians) | same | same | same | Gate M0 respected: no hold-out/validation value used to select |
| Information available in training | true SCR and delay through the 25 cases | same | same | same | equal; G (scheduled SSDC, which used the true SCR) was not re-run |

Residual asymmetries, with their direction:
1. **Basin coverage.** The SSDC_F landscape at BASE is bimodal (0.746 SSDC-free basin vs 0.80 SSDC basin); 5/10 DE seeds fail to leave the SSDC-free basin. The reported SSDC_F statistics (median 0.78) therefore under-state the SSDC optimum (0.80–0.81); best-vs-best and the CMA runs are unaffected. Direction: against the SSDC in medians, neutral in best-vs-best.
2. **Training envelope.** The EXP bounds let every architecture saturate the objective (J = 1) and extrapolate badly to SCR 4–5 — this hits all families equally and is a limitation of the pre-registered training set (M1 §2), not an asymmetry.
3. **Competitor set.** Two established SSDC-free remedies were added (PLL lead = PLL-internal damping; PLL notch) and optimised with the same budget. Not included: PLL-based impedance reshaping with a second PLL (M03), q-axis active damping (M12), MIMO state feedback into the current reference (M13), capacitor-voltage-based structures (the plant has no filter capacitor), and GFM-type synchronisation. Direction: for the SSDC. Since the SSDC does not beat the included baselines on the pre-registered hold-out metric, a stronger competitor set could only strengthen the negative conclusion.
4. **Bound activity.** At BASE the SF_ALL optimum sits on four bounds; at EXP it sits on f_c,cl (9/10) and T_p (6/10) only, and so does SSDC_F (5/10, 6/10). The EXP upper limits (500 Hz, 1 ms) are the declared physical ceilings (M2); the optimum touching them means the ceiling, not the box, is binding — for both families equally.
5. **Operating point.** All training cases use the voltage-support dispatch of Stage 4 (one upf case); the hold-out and the M4A battery add other dispatches. Equal for all families.

Conclusion: the comparison meets the fairness requirements of the brief (identical constraints, uncertainty set, budget, seeds counted in full, two optimisers, cross-starts, training-only selection); the residual asymmetries are documented and none of them favours the SSDC-free side.

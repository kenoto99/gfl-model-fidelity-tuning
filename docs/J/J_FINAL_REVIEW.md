# Phase J — Final Review and IEEE Access Readiness Verdict

Date: 2026-10-09. This review is written by the author agent. An independent reviewer agent, which did not author the work, wrote `docs/J/J_Independent_Review_J3_J4.md` and reached the same verdict. Its corrections are incorporated in the J3 and J4 reports. Neither document self-certifies publication readiness.

## 1. Gate status

| Gate | Status | Basis |
|---|---|---|
| J1 Model/physics audit | COMPLETED (interim package) | `J1_Model_Physics_Audit.md` |
| J2 Robust optimisation | COMPLETED (interim package) | `J2_Robust_Optimization_Methodology.md` |
| **J3 Independent benchmark** | **NOT COMPLETED** | See below. |
| **J4 Physical model and dynamic SCR** | **COMPLETED** (all requested checks run); outcome negative for the proposed controllers | `J4_Dynamic_SCR_Robustness_Report.md` |
| J5 Novelty assessment, research-gap matrix | NOT STARTED (not requested in this continuation) | §4 below gives an evidence-based contribution table instead. |

**J3 detail:**
- Benchmark: Wu et al., IEEE TPWRS 2021.
- Partially reproduced: the operating point; R1, R3 and R4 (qualitative).
- Not reproduced: the decisive claim that a 14 Hz PLL is stable, and the published transients.
- Agreement appears only for an unpublished grid voltage E in [1.022, 1.041] pu, which is not adopted.
- No SSDC benefit was found within the explored grids.

## 2. What the evidence now supports

1. **The delay-free model overstated what the SSDC can do.**
   - With a 300 µs inner converter delay (assumed), the open-loop converter is unstable at SCR ≤ 1.4.
   - Modes at ~100 Hz and ~160–220 Hz appear with ζ < 0.40 even without SSDC.
   - Any inner delay ≥ about 100 µs makes the J2 specification (ζ_all ≥ 0.40) unattainable.
2. **Higher-gain SSDC designs destabilise the delay-induced mode.** Out of sample, every J2-era design is less stable than no SSDC on M3/M4.
   - The low-gain, pre-declared max-min design A loses the fewest cases (3977 vs 4175 on M4).
   - A is the only design that settles all nominal SCR-drop scenarios (S1, S2, S4).
3. **Scheduling and the classical "adaptive" (offline equality table) controller give no benefit beyond the best fixed design.**
   - With a delayed (0.1 s), biased (±10 %) SCR estimate, every schedule ends in a saturated limit cycle or diverges in the nominal SCR-drop scenarios, where A settles.
   - The classical table is unstable at every SCR on M3/M4.
   - Rate-limited bumpless transfer works (parameter-induced jump ≤ 1.8e-5 pu), but it does not change any outcome.
4. **At the adverse corner of the design set (P1), and below the design range (SCR 1.1), every controller diverges, including no SSDC.**
5. **The numerical method is validated.**
   - Padé-5 is converged (|Δλ| ≤ 5e-6 vs order 9).
   - Exact-delay simulation agrees with Padé-5 on stability in 60/60 runs; delay-margin brackets agree in 6/6 cases.
   - M0 reproduces the J2 counts exactly.
   - The dt-halving check leaves all 23 outcome classes unchanged.
6. **VQLS remains irrelevant to every result.** Phase J gives no evidence that VQLS contributes beyond being a linear-solver diagnostic.

## 3. Mandatory-check compliance (summary)

- **Global infeasibility:** not claimed (J2, J4 grids).
- **Three success notions:** nominal, robust and stability are separated (J4 §3).
- **Post-hoc labels:** A2*, B2*, R_stab*, R_A2*, the J3 re-centring and diagnostic, the divergence-criterion changes, and the E band.
- **All runs preserved:** 230 dynamic, 364,500 modal rows. One superseded dynamic run set was overwritten; the J4 report gives the details.
- **No online-adaptation claim:** all schedules are offline tables.
- **Benefit beyond the best fixed design:** none found.
- **VQLS:** kept secondary.

## 4. Evidence-based contribution table

| Candidate contribution | Supported? | Evidence |
|---|---|---|
| Adaptive / VQLS-based SSDC improves damping in weak grids | **No** | J2, J4: schedules and the classical table are worse than fixed A; VQLS plays no role. |
| A robust fixed SSDC meets ζ targets over an SCR/uncertainty set | **No** | J2: 0 robustly feasible grid points (delay-free). J4: 0 spec-met cases with an inner delay. |
| Independent benchmark validation | **No** (NOT COMPLETED) | J3 |
| A low-gain max-min SSDC extends the nominal stable SCR range of a delayed GFL converter | **Weak / narrow** | J4: nominal plant only; out-of-sample stability below no SSDC; operating-point dependent; one noise seed. |
| Methodological finding: SSDC/schedule designs tuned on delay-free models lose stability once converter delay, voltage-support operating point and SCR-estimation delay are included; first-order Padé misclassifies stability | **Yes, within this model** | J1 C5; J4 §2–§4; reproducible code |

## 5. IEEE Access publication-readiness verdict

**REFRAME THE RESEARCH CONTRIBUTION**

The independent-benchmark gate is not met, and the physical-model validation contradicts the controller-centred contribution. Per the instruction "do not draft the full paper unless the independent benchmark and physical-model validation justify doing so", **no manuscript has been drafted.**

The only contribution the evidence supports is a cautionary or methodological one: design-model fidelity (converter delay, operating point, delay representation, estimator dynamics) decides whether PLL-frequency SSDC designs help or harm.

That reframed paper would still need, at minimum:
1. A properly designed baseline inner current loop and PLL for the delayed converter, compared with standard remedies such as reduced PLL bandwidth, active damping and delay compensation.
2. A sweep of the inner delay and its frame or angle compensation. Linear sweep done; a time-domain sweep is not.
3. A feasible, justified damping specification.
4. A reproduced independent benchmark that publishes numeric eigenvalues, or an EMT/HIL cross-check.
5. More noise seeds, operating points and longer horizons.
6. Over-current protection.

## 6. Sources

- G. Wu et al., "Low-frequency converter-driven oscillations in weak grids: explanation and damping improvement," IEEE Trans. Power Systems, 36(6), 5944–5947, 2021, doi:10.1109/TPWRS.2021.3099341. Accepted manuscript: https://strathprints.strath.ac.uk/77059/
- N. Hatziargyriou et al., "Definition and classification of power system stability — revisited & extended," IEEE Trans. Power Systems, 36(4), 3271–3281, 2021, doi:10.1109/TPWRS.2020.3041774 (terminology, J1).

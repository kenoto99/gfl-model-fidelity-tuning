# L5 — IEEE Access Fit Assessment (three framings)

IEEE Access criteria as generally understood (multidisciplinary, open access; the review asks for technical soundness, reproducibility, a clear statement of what is new, and comparisons with existing approaches; novelty may be incremental if the evidence is sound). The journal's current author guidelines were not re-read in this environment and may have changed; this assessment rests on the evidence in Phases A–L, not on the guidelines' wording.

## Framing A — Robust Control Method ("a reproducible, demonstrably improved controller-design methodology")

| Requirement | Evidence | Verdict |
|---|---|---|
| Demonstrated improvement over existing methods | The co-designed controllers improve on the project's *own* earlier designs (Stage 2/3 comparators F5, S3, B4) but no comparison with an externally published design method exists; the benchmark gate is NOT COMPLETED (L2A) | not met |
| The improvement is attributable to the proposed element (SSDC) | C1–C3 NOT SUPPORTED / NOT ESTABLISHED; the optimiser removes the SSDC when free to | not met |
| Novelty of the method | C8 NOT ESTABLISHED (L21, L29, L30 are optimisation-based weak-grid designs; L08 co-design regions) | not established |
| Validation | internal (dq exact-delay, sampled-data, switching EMT for sag/jump); no external benchmark; no hardware | partial |

**Fit: NOT SUPPORTED.** A Framing-A manuscript would claim an improvement that the project's own fair comparison does not show.

## Framing B — Stability and Design-Model Fidelity ("how delay, PLL and feed-forward modelling alter stability boundaries and controller rankings")

| Requirement | Evidence | Verdict |
|---|---|---|
| Quantified effect of delay modelling on stability | Padé-5 vs exact delay ≤ 5e-8 error; sampled-data vs continuous ≤ 6.6 % peak at 300 µs; EMT equilibrium ≤ 0.005 pu, sag mode f within 2 %/ζ within 0.005 (averaged PWM); switching noise floor quantified (0.008–0.016 pu) | strong for the cases run |
| Effect on *stability boundaries* | **not located**: no design was driven to instability in the EMT; the dq/sampled-data comparison was at fixed operating points; the SCR/delay boundary comparison across model forms is missing (O-L2-1) | not met |
| Effect on *controller rankings* | rankings unchanged across the three model forms for the compared designs; the null result survives the EMT (SSDC effect ≤ 0.001 pu apart) | met for the designs compared |
| Effect of PLL/feed-forward *modelling choices* on rankings | PLL input filter, feed-forward gain and predictor are design variables, not modelling choices; the ranking sensitivity to the measurement-averaging assumption was found and corrected (L2B run 1: a 1.8° frame lag changed the operating point by 0.03 pu) — a fidelity finding | partial |
| Novelty | G4 (ranking stability across model forms) not found in the 30-paper sample; mechanism findings (C6) consistent with L08/L09/L28 | plausible but not established |

**Fit: CONDITIONAL.** Framing B has sound, reproducible content, but the central deliverable the framing promises — stability *boundaries* across model forms — has not been produced. With the boundary sweep (O-L2-1, in dq, sampled-data and EMT) and a systematic literature search, Framing B could become a credible IEEE Access paper; without them it is incomplete.

## Framing C — Negative/Methodological Result ("a fair, reproducible analysis identifying when SSDC adds little or no benefit over properly optimised conventional control")

| Requirement | Evidence | Verdict |
|---|---|---|
| Fairness of the comparison | identical requirements, uncertainty set, budget per run, hold-out; effort constraint on the SSDC; seeds paired; dimension handicap reported (L3 fairness audit) | met, with the limitations listed in L3 |
| Reproducibility | L1 19/19 bit-for-bit regeneration; full package; one-command reproduction | met |
| Convergence of the optimisation (a null result is only as good as the optimiser) | L3: SSDC-free side converged; SSDC side not; and at 2× budget the SSDC shows a +0.05 increment in class P30A (L3 §4–6) — **the null result does not hold in class P30A** | not met for Framing C as stated |
| Completeness of the SSDC-free competitor set | PLL filter, R_v, predictor, feed-forward gain; missing: PLL-internal damping, notch/higher-order prefilters, Smith predictor with mismatch | partial — stated as a limitation |
| Robustness of the null result to model form | holds in dq exact-delay, sampled-data and EMT (sag/jump) | met for the cases run |
| Large-signal part of the null result | L4: F\|P30A reduces deep-sag/SCR-decrease excursions by 10–20 % and survives the SCR 3→1.1 step where ALL\|P30A diverges — a benefit, not a null, for the one design pair run | not met as a null; the benefit itself is not yet seed-robust |
| Novelty of the negative result | G1 not found in the sample: supplementary-damping papers (L01, L16–L18) do not re-optimise the baseline | plausible; requires a systematic search to assert |
| Reader value | a method for fair attribution (equal-budget co-optimisation with measured requirement classes) and a quantified "when it does not help" result; negative results are publishable in IEEE Access if the method is rigorous | met |

**Fit after L3/L4: WEAKENED.** The condition stated before L3 ran has occurred: at 2× budget the SSDC architectures show a seed-consistent +0.05 increment in class P30A (training), +0.02…+0.06 (hold-out) and a large-signal benefit for the winning pair (L4). Framing C survives only for class R ("when the SSDC adds nothing": slow-PLL, damping-only designs — and there the optimiser artefact, not the SSDC, explained the apparent gain) and as the *method* for fair attribution. As a stand-alone negative result it is no longer supported.

## Re-assessment of Framing A in the light of L3/L4

The evidence now points towards a conditional positive: a co-optimised SSDC on top of a fully co-optimised inner loop gives a small damping increment (at the 0.05 resolution threshold) and a measurable large-signal benefit in the performance-constrained class. For Framing A this is still short of "demonstrably improved": the increment is at the threshold, the SSDC optimisation is unconverged (so the increment is a lower bound, but its magnitude is unknown), the large-signal evidence is one design pair, the competitor set is incomplete, and there is no external benchmark. Framing A is therefore **CONDITIONAL**, not NOT SUPPORTED as written above (the table above records the pre-L3 state and is left for traceability).

## Summary

| Framing | Fit | Blocking items |
|---|---|---|
| A — Robust control method | CONDITIONAL (after L3/L4) | converge the SSDC optimisation (≥ 4000 evals); seed-robust large-signal battery for all L3 seeds; complete the competitor set; external benchmark; EMT at the discriminating scenarios |
| B — Model fidelity | CONDITIONAL | stability-boundary sweep across model forms missing; systematic literature search |
| C — Negative/methodological | WEAKENED (class R only) | the class-P30A null result did not survive L3; the fair-attribution *method* remains publishable as part of A or B |

The strongest honest framing combines the fair-attribution method with a **conditional, quantified SSDC increment** (A with the magnitude and its caveats stated) and the model-fidelity evidence (B) — but that combination needs the items in the first row before it is a manuscript.

Nothing in this assessment constitutes a manuscript draft or a submission-readiness statement; those are decided in L7.

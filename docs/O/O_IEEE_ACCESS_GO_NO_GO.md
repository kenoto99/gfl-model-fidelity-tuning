# O — IEEE Access decision

## Decision: **CONDITIONAL GO — limited manuscript development**

Scope of the GO: **candidate A, in its narrow, restated form** —

> *Objective-model dependence of robust controller optimisation for digitally controlled grid-following converters: a verified linearised sampled-data map as the optimisation objective, with pre-registered verification against an independent averaged EMT, T_s continuation and an external LCL benchmark; evidence that continuous exact-delay objectives mis-estimate the near-Nyquist chain (over-optimistic with a Nyquist cut, over-pessimistic without), that the sampled objective changes the optimum (predictor removed) and the designs' unseen-delay robustness (0.09 → 0.30), with model-fidelity attribution (filter, delay, feed-forward, averaging) as supporting evidence and the SSDC null result as a secondary observation.*

**NO-GO** for: a paper centred on the SSDC (verdict C, three times); a paper centred on LCL active damping (established theory, envelope-limited reproduction); any claim of switching-level or hardware validation of damping values; any title or abstract that presents the discovery of the project's own earlier objective errors as a contribution.

## Why not GO

Two gates are INCOMPLETE: independent validation (damping validated at the averaged level only; no benchmark for the claimed mechanism; no hardware) and novelty (focused, not systematic, search). The brief forbids GO while a validation or novelty gate is unresolved.

## Why not NO-GO

- No Critical issue in the independent review; all five Major issues were either resolved by computation (benchmark boundary reproduced; no-cut arm run) or by honest restatement, and the reviewer's own recomputations (~40 quantities) match the records.
- The restated central result is supported by three independent lines (sampled map ↔ averaged EMT ↔ external benchmark) and by a post-hoc falsification test that passed (the no-cut continuous objective removes the predictor as the sampled one does and yields intermediate designs).
- Verified literature does not show the restated contribution to be established (stop rule 5 not triggered).

## Conditions before drafting within the validated boundaries (noncritical, clearly identified)

1. Present finding 5 only in the restated form (`O_FINAL_SCIENTIFIC_REVIEW.md` §1.5); cite the ≤ 2.5 kHz cut as an own-model correction.
2. State damping validation as averaged-EMT-level; present the switching EMT for stability, equilibria, transients and time-step convergence only.
3. State the training-envelope limitation and report the within-envelope endpoint alongside the pre-registered one.
4. Report the LCL/AD results with the delay envelope and the SCR 1.25 / 500 µs reachability disagreement.
5. Report the SSDC null result as "global worst-case metric only".

## Conditions before any **submission-readiness** claim (not permitted now)

- A systematic literature search on "discrete-time / sampled-data model as the objective of controller optimisation for grid-connected converters" and the full reading of O05 and O06.
- Convergence of the A and C arms (or the CMA arm), or an explicit equal-budget framing.
- Preferably one of: a training set covering 600 µs; a sideband-aware or HIL check of one near-Nyquist damping value.

No further phase is proposed. The decision is made on the evidence in this package and can be revisited only if the conditions above are met by work outside this project plan.

## Verdict summary

| item | verdict |
|---|---|
| SSDC attribution | **C** — not supported (global metric; band-targeted design untested) |
| scientific contribution | **2** — conditional methodological contribution |
| IEEE Access | **CONDITIONAL GO** (candidate A, restated); reviewer concurs |
| gates | O0 PASS · O1 PASS · O2 PASS (envelope-limited) · O3 validation INCOMPLETE · O3 novelty INCOMPLETE · O4 done (0 Critical, 5 Major, 9 Minor; all answered) |

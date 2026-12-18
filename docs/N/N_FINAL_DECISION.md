# Phase N — Final decision

## SSDC verdict: **C — SSDC BENEFIT NOT SUPPORTED**

## Publication decision: **2 — REFRAME AS A VALIDATED METHODOLOGICAL STUDY — conditional; the gates for drafting are NOT yet passed**

The manuscript is **not** to be drafted now. Decision 2 is chosen over 3 because a defensible methodological contribution exists and a concrete, feasible path to validating it is identified (U-N-1, U-N-5); it is chosen over 1 because the corrected objective itself failed one of its own checks (near-Nyquist mode set) and the novelty is not established. The independent reviewer concurs with C and with 2-conditional, adding that the re-run objective must be validated against the EMT over the full spectrum at 500–700 µs and SCR 1.25–5, that the training envelope must cover the hold-out delays, and that N2b must be re-posed with non-binding f_c bounds and active damping; if the first cannot be met, the recommendation becomes 3.

## 1. Answer to the central question

*Can the stability and controller-ranking conclusions be reproduced when (a) all physically relevant modes are counted, (b) the interconnection is well-posed, (c) SSDC and SSDC-free architectures are optimised equally, (d) PCC capacitance / LCL dynamics are modelled, (e) key results survive independent EMT and benchmark verification?*

| condition | finding | evidence |
|---|---|---|
| (a) all modes | The Phase-M ranking numbers do **not** reproduce: scored on the complete exact-delay spectrum the Phase-M winners have J 0.10–0.15 (not 0.75–1.0); the pre-registered EXP winners are ill-posed. The *qualitative* Phase-M conclusion (no SSDC benefit) **does** reproduce. The corrected objective's 2.5 kHz exclusion rule was itself found wrong for T_di ≥ 500 µs by the EMT (modes fold, not vanish); re-scoring with a sampled-data model leaves the DE verdict unchanged; for the CMA arm the EMT (not the sampled model) shows a real long-delay robustness advantage of the B design that is SSDC-independent (S2-1). | N0 audit; N1_Corrected_Objective §§1, 6; `N3_delay_check.csv`; `N1_sampled_rescore` |
| (b) well-posedness | The predictor + PCC-feed-forward loop has closed-form feed-through D11; ρ(D11) < 1 is a necessary stability condition in the continuous model, the sampled model and the EMT. Imposed as a hard constraint, it never binds at an N1 optimum (ρ 0.07–0.39), but 15/62 N1 designs are ill-posed on a stiff grid (SCR ≥ 10.9). | N1_Well_Posedness_Audit |
| (c) fair optimisation | 4 architectures × 10 DE seeds × 4000 evaluations; A/B also × 10 CMA seeds; NM cross-starts. Primary (DE): HL +0.0003 [−0.006, +0.029]; sampled re-scoring −0.006 [−0.031, +0.005]; CMA feasible-only +0.089 [−0.009, +0.129] (frozen metric) / −0.009 [−0.030, +0.014] (sampled). DE unconverged; B CMA unconverged when infeasible runs are excluded. | N1_Fair_Optimization |
| (d) filter fidelity | Every L-optimised design (Phase M and N, with or without SSDC) is unstable on plants with 1–5 % PCC capacitance or an LCL filter (≤ 72/192 hold-out cases stable; ≤ 18 for A/B/C). Re-optimising A and B on the C05 plant (N2b, post hoc, 5 seeds each) reaches only ζ ≈ 0.03 on training with f_c on its 100 Hz lower bound; the designs are stable in 180–181/192 hold-out conditions (ζ_min < 0.007) and unstable in 12/24 validation conditions and at T_di ≥ 500 µs, identically for A and B — a statement about the bounded design space, not about the SSDC (limiting mode ≈ 1 kHz). | N2_Controller_Ranking_Analysis |
| (e) independent verification | Independent switching EMT (new code, DC link, trapezoidal network, discrete control): equilibrium ≤ 0.003 pu, dominant 7–10 Hz modes within 3 % / 0.01, classification agreement 12/12 (with the dq model as reference for the large-signal cases; L4 envelope outside tolerance), SSDC effect on the 10–15 Hz mode reproduced (+0.03…+0.17 in ζ); the near-Nyquist mode exists and is less damped than both linear models. Published benchmark: Wu et al. not completed (unpublished grid voltage); Burgos-Mellado partially reproduced (table 15/15, crossing statements 0/2, unexplained). | N3_EMT_Validation; N3_External_Benchmark_Recovery |

## 2. Why verdict C

The verdict rule of the frozen protocol gives C (CI includes 0, HL < 0.025). The independent review showed that the pre-registered endpoint cannot detect an SSDC effect (the hold-out minimum is a feed-through mode), and its second pass showed that neither the N2b experiment nor the sampled-data re-scoring is evidence about the SSDC. The verdict therefore rests on the comparisons in which the SSDC can act (all secondary or post hoc):

1. Ablation: K → 0 changes the hold-out min ζ of every B winner by ≤ 0.028 (DE winner K = 0 already; CMA basin designs 0.000–0.028), and changes the EMT damping of the best CMA design by ≤ 0.02 at SCR 5 / 500–700 µs.
2. Gain collapse: K < 0.06 in 5/10 DE winners; the training-selected DE winner has K = 0.000.
3. Target band: no improvement of the hold-out damping below 400 Hz or 1 kHz (DE HL −0.030 / −0.000; CMA −0.190).
4. The CMA arm's better long-delay robustness (confirmed by the EMT, S2-1) comes from a low-feed-forward basin that is SSDC-independent (K = 0 version equally robust). The SSDC raises that basin's *training* score (0.22–0.31 → 0.54–0.55) — a mechanism hypothesis for a conditional benefit that is post hoc and untested (U-N-8), not established.
5. Where the SSDC acts it works as designed (EMT-confirmed improvement of the 10–15 Hz PLL/grid mode, +0.03…+0.17 in ζ), so C means "no robust, practically meaningful incremental benefit over strong SSDC-free tuning was established", not "the SSDC does nothing".

Verdict B would require a positive CI lower bound with HL ≥ 0.025 or a benefit confined to an explicit sub-envelope; none of the comparisons provides either.

## 3. Gate status

| gate | status |
|---|---|
| N0 reproducibility audit and frozen protocol | **PASSED** (with discrepancies D1–D7 and the timestamp correction N4-13) |
| N1 corrected objective | **PARTIAL**: complete and correctly classifying (0/1152 inconsistent), but the near-Nyquist mode-set rule fails the EMT check for T_di ≥ 500 µs |
| N1 well-posedness | **PASSED** |
| N1 matched optimisation | **PARTIAL**: budgets and seeds complete for DE (4 archs) and CMA (A, B); CMA for C/D not run; convergence gate not met |
| N1 falsification test | done: H0 not rejected (pre-registered endpoint insensitive to SSDC — disclosed) |
| N2 model fidelity | **DONE** (negative: no L-optimised design survives a capacitor; ranking degenerate) |
| N3 EMT | **PASSED** for L-filter small-signal cases at 300 µs and for classification; L4 envelope outside tolerance; at 500/700 µs both linear models deviate from the EMT (objective rule invalidated); 600 µs not realisable with this EMT delay structure |
| N3 benchmark | **NOT PASSED** (Wu: not completed; Burgos: partial, T2 unexplained) |
| N3 novelty | **NOT PASSED** (no systematic search; candidate contribution narrowed) |
| N4 independent review | done; 2 critical, 8 major, 4 minor — all answered; 5 carried forward |

## 4. Open items (preconditions for any manuscript)

| id | item | why it blocks |
|---|---|---|
| U-N-1 | Rebuild the objective on the sampled-data spectrum (incl. the PCC-measurement averaging lag) and re-run the A/B/C/D comparison | the frozen mode-set rule is invalid for T_di ≥ 500 µs (N4-2) |
| U-N-2 | Define an endpoint that is sensitive to the SSDC's target band (e.g. per-band or per-condition damping, pre-registered) | N4-1 |
| U-N-3 | Convergence: larger budgets or restarts until the gate is met on both sides | N4-4 |
| U-N-4 | Designs that survive the capacitor/LCL plants require active damping of the filter resonance (not in any architecture); fault-ride-through and anti-aliasing requirements must enter the design problem | N2, N3 §5a |
| U-N-5 | Systematic literature search on predictor + feed-forward feed-through / neutral-type stability in converters; external (hardware or published) validation of the feed-through and capacitor mechanisms | N4-10 |
| U-N-6 | CMA-ES for C and D (second optimiser for all four architectures) | brief N1.3 |
| U-N-7 | Burgos-Mellado T2 mismatch unexplained; Wu et al. not reproducible without the authors' data | N3.3 |
| U-N-8 | Pre-registered test of the conditional-benefit hypothesis (SSDC restores low-frequency damping in the low-feed-forward, delay-robust design region), with a training envelope covering the hold-out delays and equal SF search effort in that region; verified in the EMT | the only route by which verdict B could be reached |

## 5. What a reframed study could claim (only after U-N-1 and U-N-5)

"For delay-compensated grid-following converters, the first-order predictor and the PCC-voltage feed-forward form an algebraic loop through the converter delay whose spectral radius must stay below one; the condition depends on grid strength, becomes grid-independent with any PCC capacitance, is invisible to Padé-based screening, and its violation is confirmed in continuous, sampled-data and switching models. Designs optimised on an L-filter model without it are fragile to small PCC capacitance; under corrected analysis an i_d-modulating SSDC gives no robust damping benefit over strong SSDC-free tuning." — Not to be written as a finding before the open items are closed.

# M3 — Strong SSDC-Free Baseline Challenge

Purpose: actively falsify the need for an SSDC with established SSDC-free remedies, under the same plant, uncertainty set, Class-P30A specifications, limits and budget. Data: `results/M/M3_Control_Architecture_Comparison.csv` (pre-registered, EXP bounds), `M3b_summary.csv` (post hoc, BASE bounds, declared 18:50 before running), `M3_Complexity_Costs.csv`, `M1_All_Runs.csv`. Figure: `figures/M/figM3_holdout_by_architecture.png`.

## 1. Candidates and their justification

| Candidate | Mechanism | Implementability / sensing | Status in Phase M |
|---|---|---|---|
| (1) PLL-internal damping — lead compensator in the PLL loop filter (`SF_PLEAD`: φ_P at f_P) | phase lead in the synchronisation loop raises the damping of the PLL–grid mode without current-reference modulation; established as "PLL loop shaping / enhanced PLL" (M02, M04, M05) | software only; one extra state | optimised (M3 at EXP, 10 seeds; M3b at BASE, 5 seeds) |
| (2) PLL input filtering (first-order f_pf) | already in SF_ALL (Stage 4) | — | included in every architecture |
| (3) PCC-voltage feed-forward reduction / filtering (gain g; the PLL filter acts on the same measurement) | already in SF_ALL | — | included |
| (4) Delay-aware current-loop compensation (predictor horizon T_p as a design variable, f_c,cl, f_z,cl) | already in SF_ALL | — | included |
| (5) Active damping / impedance shaping — virtual resistance R_v | already in SF_ALL; q-axis active damping (M12) and MIMO state feedback (M13) **not** implemented | — | partly included |
| (6) PLL notch (`SF_PLUS`: f_N, ζ_z on v_q, with a critically damped denominator) | attenuates the weak-grid mode component in the PLL input; established for harmonic rejection (M07), questionable for low-frequency modes (adds lag) | software only; two extra states | optimised (EXP 10 seeds; BASE 5 seeds) |
| not added | Smith predictor with mismatch, double-PLL reshaping (M03), GFM synchronisation | would need a different synchronisation structure | listed as a limitation |

## 2. Results at the expanded bounds (pre-registered M3)

Every architecture saturates the training objective (J = 1.000 best; medians 1.000 / 0.996 / 0.994 / 0.998 for SF_ALL / SF_PLEAD / SF_PLUS / SSDC_F), is unstable on the SCR 4–5 hold-out conditions (min ζ −1, all seeds, all architectures) and reaches validation min ζ 0.87 (medians 0.872 / 0.872 / 0.868 / 0.869). The optimiser neutralises the new elements: φ_P ≤ 4.1° in 6/10 SF_PLEAD seeds (f_P 1–14 Hz), ζ_z ≥ 0.98 (no notch) in 10/10 SF_PLUS seeds. At EXP the plain SF_ALL already attains everything the objective can measure; neither the PLL lead, the notch nor the SSDC adds anything, and the SSDC optimiser sets K = 0 in 5/10 seeds. Strongest SSDC-free architecture by the pre-registered rule (highest median training objective): SF_ALL.

## 3. Results at the Phase-L bounds (post hoc M3b — the only bound set where SSDC_F holds an advantage)

| Architecture (BASE, P30A) | seeds | training best / median | hold-out min ζ of the training-selected winner | validation | measured PLL bandwidth |
|---|---|---|---|---|---|
| SF_ALL | 10 DE + 5 CMA | 0.747 / 0.747 | 0.595 | 0.664 | 30.0 Hz (on the constraint) |
| SSDC_F | 10 DE + 5 CMA | 0.809 / 0.781 | 0.605–0.611 | 0.677–0.692 | 30.1–30.5 Hz |
| **SF_PLEAD** (PLL lead) | 5 DE | **0.823 / 0.777** | **0.616** (training-selected s1003; s1001 0.617) | 0.700 | 30.1 Hz |
| SF_PLUS (lead + notch) | 5 DE | 0.810 / 0.769 | 0.605 | 0.689 | 30.8 Hz |

The SF_PLEAD winners (seeds 1001, 1003: φ_P 17–27° at f_P 4.7–5.9 Hz, R_v = 0, g 0.69, f_pf 300 Hz, PLL 4.7–5.6 Hz with ζ 0.84–1.5) match or exceed the SSDC_F optimum in the training objective (+0.014 best-vs-best), in the hold-out minimum damping (+0.006 vs the CMA winner, +0.012 vs the DE winner — the same order as the SSDC's own margin over SF_ALL, which M1 calls not practically relevant) and in validation (+0.008), with **no current-reference modulation, no clip, one extra state and no extra sensing**. SF_PLUS reaches the SSDC level (0.810 / 0.605) with the notch almost neutral (ζ_z 0.84–0.98, f_N ≈ 2 Hz); 3 of the 5 SF_PLUS runs are not plateaued (gain 0.025–0.052 in the last 25 %), so the statement that the notch adds nothing beyond the lead is from unconverged runs (review M6-11). The landscape is multimodal (3/5 SF_PLEAD seeds and 2/5 SF_PLUS seeds end in the SF_ALL basin or worse), as it is for SSDC_F (5/10 seeds at K ≈ 0); with 5 seeds the M3b medians are not comparable to the 10-seed medians, and the comparison is made best-vs-best and on the training-selected winners, as pre-registered for P1.

## 4. Complexity accounting (`M3_Complexity_Costs.csv`)

| | SF_ALL | SF_PLEAD | SF_PLUS | SSDC_F | G (scheduled SSDC, Phase L) |
|---|---|---|---|---|---|
| Control states | 5 | 6 | 8 | 8 (+ 5-sample delay buffer) | 8 + SCR estimator |
| Tunable / fixed parameters | 8 / 1 | 10 / 1 | 12 / 2 | 11 / 5 | 12 / 5 |
| Measurements | PCC voltage, converter current | same | same | same (SSDC input = PLL frequency, internal) | + online SCR estimate |
| Operations per sample (approx.) | 40 | 44 | 52 | 55 | — |
| CPU per objective evaluation (s) | 0.136 | 0.133 | 0.141 | 0.165 | — |
| Hold-out min ζ by uncertainty group, EXP winners (H1 SCR/delay; H2 parameter; H3 X/R; H4 operating point; H5 SSDC delay; H5 predictor error) | −1; 0.843; 1.0; 0.999; 1.0; 0.747 | −1; 0.839; 1.0; 0.999; 1.0; 0.744 | −1; 0.847; 1.0; 1.0; 1.0; 0.756 | −1; 0.861; 1.0; 0.999; 1.0; 0.767 | — |
| Sensitivity to SSDC-path delay error (H5) | n/a | n/a | n/a | 1.0 (insensitive: K ≈ 0 at EXP) | — |

The SSDC is the most complex of the fixed-structure options (3 extra states plus a delay buffer, 5 fixed structural parameters, the highest per-sample cost, an output clip whose activity has to be monitored) and, at the Phase-L bounds, is matched or beaten by the cheapest addition (one lead state in the PLL). At the expanded bounds none of the additions is needed.

## 5. Gate M3 verdict

**SSDC is not necessary under the tested conditions (BASE arm).** At the Phase-L bounds a feasible SSDC-free controller, SF_PLEAD (PLL-internal lead), achieves **comparable** performance to the best SSDC design (+0.014 training, +0.006…+0.012 hold-out, 5 seeds, post hoc) at lower complexity; "superior" is not claimed (review M6-7). The EXP-arm statement ("the plain SF_ALL attains everything at EXP") is withdrawn pending M2c, because at EXP the objective cannot see the designs' dominant modes (review M6-1). The stop rule of the brief applies: no further SSDC variants were optimised.

Limitations: M3b is post hoc and uses 5 seeds (labelled); q-axis active damping, MIMO state feedback and double-PLL reshaping were not implemented, which can only strengthen the negative conclusion; all designs at EXP (including SF_PLEAD and SF_PLUS) extrapolate badly to SCR ≥ 4 (M2 §3).

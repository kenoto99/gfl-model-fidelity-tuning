# M4A — Nonlinear Averaged-Model Validation

Protocol block M4 of `M0_Preregistered_Protocol.json`. Simulator `K_simM` (= `K_sim4` + the optional PLL notch/lead; the Phase-K nonlinear model with exact delays, current limit 1.1 pu with reactive priority, voltage limit 1.25 pu with back-calculation, SSDC clip ±0.10, PLL-input noise σ_vq 0.002, 3 s horizon, event at 0.2 s). Designs selected with training data only (`M4_designs.json`): **all 10 seed winners** of SSDC_F|EXP and of the strongest SSDC-free architecture at EXP (SF_ALL), plus the BASE training-selected winners of SF_ALL and SSDC_F — 22 designs × 41 scenarios (the 38 Phase-L scenarios + 3 new operating-point scenarios F11) = 902 runs, all kept (`M4_All_Scenarios.csv`, time series `M4_timeseries_ds10.npz`). Outcome classes as pre-registered; "settled" is a finite-window (3 s) observation reported together with the post-event linearised damping (`stable_linearised_and_settled`). Compliance with any grid code is **NOT ASSESSED** (no FRT functionality; see Phase-L `L4_Grid_Code_Relevance_Matrix.md`, unchanged).

## 1. Outcomes

| Family (designs) | settled | diverged | wrong_equilibrium (loss of synchronism) | scenarios lost by every design |
|---|---|---|---|---|
| SSDC_F\|EXP (10) | 349 / 410 | 51 | 10 | 30 % and 50 % sags, both voltage-recovery cases, 40° jump, upf 30 % sag — the FRT regime (6 scenarios × 10) |
| SF_ALL\|EXP (10) | 346 / 410 | 54 | 10 | same 6 scenarios |
| SSDC_F\|BASE (1) | 35 / 41 | 5 | 1 | same 6 |
| SF_ALL\|BASE (1) | 34 / 41 | 6 | 1 | same 6 + SCR step 3→1.1 |

The only design-discriminating scenario is the SCR step 3 → 1.1 (`M4_arch_comparison.csv`): SSDC_F|EXP survives in 9/10 seeds, SF_ALL|EXP in 6/10, SSDC_F|BASE survives, SF_ALL|BASE diverges (the Phase-L result). The EXP optimum has two sub-basins (`M1_All_Runs.csv` params): (i) f_z,cl ≈ 4.3–5.7 Hz with R_v ≈ 0.30–0.34 pu, (ii) f_z,cl ≈ 1–1.7 Hz with R_v ≈ 0–0.14 pu. Every design in sub-basin (i) survives the 3→1.1 step with or without SSDC (SF_ALL seeds 1005–1010; SSDC_F seeds 1003–1007, 1010 with K ≤ 0.1). In sub-basin (ii) the SSDC-free designs diverge (SF_ALL seeds 1001–1004; SSDC_F seed 1008 with K = 0) while the SSDC designs with K ≥ 1 survive (SSDC_F seeds 1002, K 1.05; 1009, K 1.66) without reaching the clip. The independent reviewer's ablation (M6-3, `scratchpad/reviewM/subbasin.py`) shows that the SSDC is **causally necessary** for the survival of those two designs (with K = 0 both diverge at 0.27 s) and that raising R_v alone (0.11 → 0.30) does not rescue the SSDC-free design of that sub-basin: the SSDC is sufficient but not necessary for survival (sub-basin (i) survives without it). The earlier wording "the SSDC compensating for a low virtual resistance" was wrong and is withdrawn. **Caveat from review M6-1:** every EXP design carries poorly damped 0.5–1.1 kHz delay-chain modes that the 400 Hz objective window does not see and that the 1 kHz-sampled, cycle-averaged battery metrics do not resolve; the EXP comparisons in this section are therefore comparisons between designs of unverified high-frequency quality (M2c re-run in progress at the time of writing; see M_FINAL_REVIEW).

The 25° phase jump at SCR 1.25, which every Phase-L class-R design failed, is survived by all 22 P30A designs (wrong_equilibrium occurs only at 40°).

## 2. Excursions over all seed designs (not winners only)

Hodges–Lehmann shift of the peak |ΔP| of SSDC_F|EXP minus SF_ALL|EXP over the 10 × 10 seed designs, per scenario (`M4_arch_comparison.csv`): between −0.025 (20 % sag) and +0.0005; 28 of the 35 scenarios in which designs survive are within ±0.005 pu (6 scenarios are undefined because every design is lost), the other 7 are in the SSDC's favour by 0.0065–0.025; largest reductions 20 % sag −0.025, SCR steps −0.019, upf 10 % sag −0.018 — all below the Phase-L practical threshold of 0.02 except the 20 % sag (−0.025, i.e. 5 %). The SSDC_F|EXP designs have K = 0 in 5 of 10 seeds; the excursion statistics of the two EXP families are therefore nearly those of the same controller.

For the BASE pair the Phase-L picture is reproduced: SSDC_F|BASE vs SF_ALL|BASE: 20 % sag 0.465 vs 0.591 pu, SCR step 3→1.25 0.322 vs 0.389, upf sag 0.302 vs 0.364, SCR step 1.25→3 0.141 vs 0.084 (SSDC worse), survival of the 3→1.1 step. **The EXP SSDC-free designs achieve the same reductions without an SSDC** (20 % sag 0.453, SCR step 0.347, upf sag 0.289) — the large-signal benefit that Phase L attributed to the SSDC at the Phase-L bounds is obtained by the inner-loop/PLL design freedom that those bounds withheld.

## 3. Limits, saturation and effort (surviving runs)

Peak current ≤ 1.13 pu (limit 1.1; the 1–3 % overshoot is the predictor/feed-forward path); current-limit duration 0 in every surviving run (the reactive-priority limiter never engaged); voltage-command saturation ≤ 47 ms (SCR step 3→1.1, 25° jump, 20 % sag); SSDC clip ≤ 24 ms (SSDC_F|BASE, SCR step) and 0 for every EXP design; rms SSDC output ≤ 0.013 pu; final equilibrium error ≤ 0.009 pu; PLL-frequency excursions ≤ 13 Hz (SCR step 3→1.1). Operating-point scenarios (F11: I_op 0.5 with 20 % sag; V_ref 1.05 with 10 % sag; upf with 25° jump at SCR 1.5): all 22 designs settle with no family difference (peak ΔP within 0.004 pu).

## 4. What M4A establishes

1. The Phase-M EXP designs (both families) are stable and settle in every non-FRT scenario of the battery within the training envelope (SCR ≤ 3) — their hold-out instability (M1 §2) is at SCR 4–5, which no battery scenario reaches except through the 1.25 → 3 step/ramp (survived).
2. In class P30A at the EXP bounds the SSDC gives no large-signal benefit beyond the one scenario where it is causally necessary for 2 of 10 SSDC designs (SCR 3→1.1: 9/10 vs 6/10 survival; the surviving SSDC-free sub-basin needs no SSDC); excursion differences ≤ 0.025 pu. This statement is conditional on the EXP designs being sound, which review M6-1 disputes (out-of-window modes); it is re-examined in M2c.
3. The Phase-L large-signal SSDC advantage at the Phase-L bounds is reproduced; whether it is a bound effect is re-examined in M2c (the original EXP evidence is withdrawn, M6-1/M6-2).
4. Gate M4 for a *claimed* SSDC benefit: there is no claimed benefit left to test in P30A; the nonlinear results are consistent with the small-signal conclusion (C).

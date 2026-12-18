# N2.3–N2.4 — Stability and controller ranking under filter dynamics

Code: `src/N2_model.py`, `src/N2_evaluate.py`, `src/N2b_run.py` (separate post-hoc experiment). Results: `results/N/N2_Model_Fidelity_Results.csv` (one row per design × model), `N2_holdout_rows.csv` (every hold-out case), `N2_summary.json`; N2b runs in `results/N/runs/N2b_*.json`.

Rule followed: the N1 designs are evaluated **without retuning** under every model; the only plant-dependent quantity in the controller is the inductance parameter of the gains (commissioning rule, `N2_Filter_Model_Derivation.md` §2). Re-optimisation on a different plant is a separate, labelled experiment (N2b, §4).

## 1. Hold-out results (192 conditions; corrected metric; min ζ_Ω / number of stable cases)

| design (training-selected) | L (reference) | C01 | C02 | C05 | LCL R_d 0 | LCL R_d 0.3 | LCL B_c −30 % | LCL B_c +30 % | LCL X_2 −30 % | LCL X_2 +30 % |
|---|---|---|---|---|---|---|---|---|---|---|
| Phase-M BASE SF_ALL | 0.118 / 192 | −1 / 0 | −1 / 0 | −1 / 0 | −1 / 0 | −1 / 0 | −1 / 0 | −1 / 0 | −1 / 0 | −1 / 0 |
| Phase-M BASE SSDC_F | 0.096 / 192 | −1 / 9 | −1 / 9 | −1 / 24 | −1 / 18 | −1 / 24 | −1 / 18 | −1 / 24 | −1 / 24 | −1 / 24 |
| Phase-M M2c SF_ALL | 0.120 / 192 | −1 / 0 | −1 / 0 | −1 / 0 | −1 / 0 | −1 / 0 | −1 / 0 | −1 / 0 | −1 / 0 | −1 / 0 |
| Phase-M M2c SSDC_F | 0.126 / 192 | −1 / 0 | −1 / 0 | −1 / 0 | −1 / 0 | −1 / 0 | −1 / 0 | −1 / 0 | −1 / 0 | −1 / 0 |
| N1 A SF_ALL (DE s3005) | 0.133 / 192 | −1 / 9 | −1 / 9 | −1 / 18 | −1 / 0 | −1 / 0 | −1 / 0 | −1 / 3 | −1 / 0 | −1 / 0 |
| N1 B SSDC_F (DE s3007, K = 0) | 0.132 / 192 | −1 / 9 | −1 / 9 | −1 / 18 | −1 / 0 | −1 / 0 | −1 / 0 | −1 / 3 | −1 / 0 | −1 / 0 |
| N1 C SF_PLEAD (DE s3005) | 0.131 / 192 | −1 / 9 | −1 / 9 | −1 / 18 | −1 / 0 | −1 / 0 | −1 / 0 | −1 / 3 | −1 / 0 | −1 / 0 |
| N1 D SF_PLUS (DE s3008) | 0.157 / 192 | −1 / 9 | −1 / 15 | −1 / 72 | −1 / 18 | −1 / 18 | −1 / 15 | −1 / 18 | −1 / 18 | −1 / 18 |

Further quantities per design and model (CSV): stability boundary (lowest stable SCR at 300 and 450 µs; L model: every design stable down to SCR 1.0, every C/LCL model: no stable SCR on the 1.0–5.0 grid at those delays), spectral abscissa, worst-mode frequency, i_q step (L: rise 1.75–2.0 ms, 5 % settling 2.75–3.25 ms for the N1 designs vs 3–5.75 / 4.5–31.5 ms for Phase-M), command margins (max |v_cmd| 1.114–1.121 pu < 1.25; |i_1| = 1.000 pu), feed-through ρ(D11) at nominal gains (N1 A/B/C: 0.908 on the C plants, 1.02 on the LCL plants; D: 0.72 / 0.81; Phase-M 0.87–1.80) — *corrected after review N4-5*, filter resonance (LCL: 1225 Hz textbook, 794 Hz with the grid at SCR 3).

## 2. Findings

1. **No design survives a PCC capacitor or an LCL filter.** Every controller optimised on the L plant — the four Phase-M references and the four N1 winners, with or without SSDC — is unstable in at least 120 of the 192 hold-out conditions with as little as 1 % PCC capacitance, and in at least 174 with an LCL filter, for the nominal and the ±30 % filter parameters, with and without passive damping. The ranking question of N2.3 therefore has a degenerate answer: it cannot reverse because every architecture fails; SSDC neither helps nor hurts.
2. **Mechanism (two parts).** (a) Ill-posedness: with a capacitor at the measurement node the predictor/feed-forward feed-through becomes grid-independent and equals its stiff-grid value; the N1 A/B/C designs have ρ = 0.908 on the C plants (well-posed, but with little margin) and ρ ≈ 1.02 on the LCL plants. *Review N4-5:* the LCL value exceeds 1 only because the commissioning rule rescales K_pi and K_ii by X_1/X_f but leaves R_v unchanged; rescaling R_v as well gives ρ = 0.908 and 162/192 well-posed / 18/192 stable LCL hold-out cases instead of 30 / 0 — the LCL ill-posedness is a consequence of that interface choice, while the instability is not; across the hold-out (where T_p errors of −30 % and gain multipliers of 0.8 reduce ρ) the N1 A/B/C winners are well-posed in 162/192 cases on the C plants and in only 30/192 on the LCL plants (CSV column `hold_n_wellposed`) — so on the C plants most of the instability is mechanism (b), on the LCL plants mechanism (a). (b) Even where well-posed (D, Phase-M BASE SSDC_F, ρ 0.81–0.87), the closed loop has an unstable mode at 1.5–2.2 kHz (e.g. BASE SSDC_F with C05: 1.18–1.71 kHz, Re s +450…+970 s⁻¹): the fast current loop (f_c 300–500 Hz) with a 300–600 µs delay and a high-gain PCC feed-forward destabilises the filter/grid resonance (C05: 629–765 Hz in the grid; the closed-loop mode moves up to 1.2–2.2 kHz). The independent EMT confirms both classifications (N3, cases C1/X1: unstable at 1.65 kHz).
3. **Passive damping (R_d = 0.3 pu, Liserre rule) is not sufficient**, and B_c / X_2 ±30 % do not change the classification.
4. **The L-model conclusions are conditional on the absence of any shunt capacitance at the measurement node.** This includes the conclusion "SSDC brings no benefit": it is established for the L plant only; on C/LCL plants the comparison is undefined until designs exist that are stable there (N2b, §4).

## 3. Practical feasibility (N2.4)

| item | requirement implied by the N1 designs | assessment |
|---|---|---|
| component values | L filter 0.15 pu; no capacitance | an L-only converter with no filter/cable capacitance at the measurement point is an idealisation; real PCCs have at least cable charging and EMI capacitors |
| switching / sampling frequency | 5 kHz single-update | realistic for MW-class converters |
| current-loop bandwidth | f_c up to 500 Hz with T_di up to 600 µs | aggressive: f_c·T_di up to 0.3; it is this aggressiveness (plus the predictor) that makes the designs fragile to any capacitor |
| voltage headroom | |v_cmd| ≤ 1.12 pu in the hold-out | adequate (limit 1.25) |
| current headroom | |i| = 1.0 pu, limit 1.1 | adequate |
| active damping bandwidth | none (R_v ≤ 0.5 is virtual resistance on the converter current) | no active damping of a filter resonance is present — required for C/LCL plants |
| measurement bandwidth | period-averaged PCC voltage (N3: instantaneous sampling destabilises) | anti-aliasing filter mandatory |
| well-posedness margin | ρ(D11) 0.1–0.37 on SCR 1.1–5; ill-posed for SCR > 40 in 7/39 winners and with any capacitor in most | not robust to plant structure |

## 3a. Unlogged probe disclosed after review N4-6 (`N2probe_*`, post hoc)

The low-feed-forward designs (B CMA s4001 with K = 0.32 and with K = 0; D DE s3004) are well-posed on every C/LCL plant (ρ ≤ 0.08–0.2) but still unstable in most hold-out conditions: stable 11/192 (C01), 81/192 (C05), 74–93/192 (LCL variants), identical within 2 cases with and without the SSDC. Reducing the feed-through removes mechanism (a) but not (b).

## 4. Separate post-hoc experiment N2b — re-optimisation on the C05 plant

Declared at 00:55 (10-12) before running (change log). Plant C05 (L + 5 % PCC capacitor) for objective, class-P proxies, validation and hold-out; well-posedness on this plant = the grid-independent predictor feed-through. A (SF_ALL) and B (SSDC_F), DE seeds 5001–5005 × 4000 evaluations (40 000 evaluations, 0 failed, 59–80 % infeasible). Records `results/N/runs/N2b_*.json`, per-case `results/N/holdout/N2b_*`.

| arch | training objective per seed | hold-out stable (of 192) | validation stable (of 24) | K | f_c of the winner |
|---|---|---|---|---|---|
| A SF_ALL | 0.030, 0.033, 0.027, −1 (unstable best, violation 0), 0.028 | 181, 181, 181, 102, 180 | 12 in every run | — | 100 Hz (lower bound) in 4/4 runs with J > 0 |
| B SSDC_F | 0.031, 0.002, 0.021, −1 (unstable best, violation 0), 0.027 | 181, 172, 180, 87, 181 | 12 in every run | 0.00, 0.01, 0.00, 6.00, 0.04 | 100 Hz in 3/4, 108 Hz in 1/4 |

*Revised after the second-pass review (S2-3):*
* The declared statistic (HL shift of hold-out min ζ) is degenerate — every run has hold-out min ζ = −1 — so it was replaced in reporting by the number of stable hold-out conditions; this substitution is post hoc. Training B − A: HL −0.006 [−0.031, +0.003]; stable hold-out conditions: HL 0 [−15, +1]. Two B runs had not plateaued.
* The runs labelled "−1" did not end infeasible: their best design satisfies every constraint (violation 0) but is unstable in some training case.
* The current-loop bandwidth sits on its 100 Hz **lower bound** in 7 of the 8 runs with J > 0, so "ζ ≈ 0.03" is the best value **inside the EXP bounds**, not a property of the plant; lower bandwidths (or active damping) were not searched.
* Every design is unstable in 12 of the 24 validation conditions and in the 11–12 hold-out conditions with T_di = 500–600 µs (outside the training delays); among stable hold-out conditions ζ_min is 0.0008–0.0068 (J > 0 runs), the limiting mode at ≈ 0.93–0.97 kHz — outside the SSDC's band.
* Consequently N2b says nothing about the SSDC (its target band is not the limiting one, K → 0 in every run with J > 0); it shows only that within the EXP bounds the common controller structure cannot be robustly damped on the C05 plant. A meaningful re-posing needs f_c bounds that do not bind and an active-damping element (U-N-4).
* Exploratory (5 seeds, post hoc); it does not alter the pre-registered N1 endpoint.

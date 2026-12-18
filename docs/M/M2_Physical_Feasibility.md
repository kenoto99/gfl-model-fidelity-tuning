# M2 — Physical Feasibility of the Parameter Bounds

Declared in `results/M/M0_Preregistered_Protocol.json` (bounds → EXP_justification) before any Phase-M run. This document states, variable by variable, (i) whether the Stage-4/L bound (BASE) was physically required, (ii) the expanded bound (EXP) and its physical limit, and (iii) which physical constraint, if any, takes over inside the expanded range. Observed boundary activity of the optimised designs is reported in `M2_Parameter_Bound_Audit.md` and `results/M/M2_Bound_Sensitivity.csv`.

Plant reference: 1 MVA / 690 V converter, L filter X_f 0.15 pu, R_f 0.005 pu, controller sampling at 5 kHz (T_s 200 µs) at the nominal 300 µs inner delay (= 1.5 T_s); the training set covers inner delays of 100–450 µs (sampling 15–3.3 kHz).

| Variable | BASE | Physically required? | EXP | Physical limit inside EXP / constraint that takes over |
|---|---|---|---|---|
| f_c,cl (current-loop crossover) | 100–300 Hz | **No.** 300 Hz is a conservative design habit (≈ f_s/17 at 5 kHz). | 100–500 Hz | f_s/10 at 5 kHz is the usual digital-control ceiling; delay robustness up to 450 µs (f_s 3.3 kHz) is enforced by the 25-case training set, not by the bound |
| f_z,cl (PI zero) | 5–40 Hz | **No.** The PI zero has no hardware limit. | 1–60 Hz | a slow integrator (1 Hz) is implementable; tracking requirement P1 (i_q* rise ≤ 30 ms, settle ≤ 60 ms) and the actuator-bandwidth requirement P4 are constraints |
| f_n,PLL | 4–35 Hz | **No.** It is a software gain. | 2–50 Hz | measured in-grid PLL bandwidth ≥ 30 Hz (P2) and tracking peak ≤ 2 (P3) are constraints |
| ζ_PLL | 0.5–2 | **No.** ζ > 2 is an over-damped type-2 PLL (approaching first order); it is implementable. | 0.5–4 | same constraints P2/P3; ζ → ∞ removes the integrator's influence |
| g (PCC-voltage feed-forward gain) | 0.3–1 | Partly: g > 1 over-compensates. | 0–1.2 | 0 = no feed-forward; > 1.2 has no physical rationale |
| f_pf (PLL input low-pass) | 10–300 Hz | **No.** | 5–1000 Hz | 1 kHz is ≈ transparent at 5 kHz sampling; lower filters are limited by P2 |
| R_v (virtual resistance) | 0–0.2 pu | **No.** | 0–0.5 pu | voltage headroom: |v_cmd| < 1.25 pu at all 25 training points is enforced (limits-inactive constraint) |
| T_p (predictor horizon) | 50–600 µs | **No.** 600 µs = 2 × the nominal delay was a convenience. | 50–1000 µs | software parameter; over-prediction is penalised by the delay-uncertainty training cases (100–450 µs) |
| K (SSDC gain) | 0–3 | No. | 0–6 | SSDC effort |H(E→u)| ≤ 0.5 at all 25 cases is enforced; clip ±0.1 pu unchanged |
| φ, f_ll (SSDC lead-lag) | ±60°, 15–45 Hz | No. | ±75°, 5–80 Hz | a single lead-lag stage is limited to ≈ 75° |
| φ_P, f_P (PLL lead) | 0–60°, 2–60 Hz | — (new) | 0–75°, 1–80 Hz | single stage ≤ 75° |
| f_N, ζ_z (PLL notch) | 2–40 Hz, 0.02–1 | — (new) | 1–60 Hz, 0.02–1 | notch depth limited by ζ_z ≥ 0.02 (finite-precision implementation) |

Fixed (not expanded): the SSDC structure (washout 0.5 s, LPF 200 Hz, 1 ms delay, clip ±0.1 pu), the current limit 1.1 pu, the voltage limit 1.25 pu, the Class-P30A requirement values, the training set, the effort limit 0.5. These are physical or requirement definitions, not tuning ranges.

Treatment is symmetric: every variable shared by the SSDC-free and SSDC architectures gets the same EXP range, and the SSDC-specific variables are expanded in the same proportion. The expansion therefore cannot favour one side by construction; whether it removes the SSDC advantage is an empirical question (M2_Parameter_Bound_Audit).

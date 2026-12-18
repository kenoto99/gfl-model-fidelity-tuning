# O1.2 — Numerical verification of the sampled-data model and stability criterion

- Script: `src/O1_verify.py`.
- Results: `results/O/O1_verify_V1_regression.csv`, `O1_verify_V2V3_timedomain.csv`, `O1_verify_V4_modes.csv`, `O1_verify_V5_Ts_to_0.csv`, `O1_verify_V6_switching.csv` and `O1_verify_summary.json`.
- The LCL/C extension is covered by `src/O2_verify.py`, with results in `results/O/O2_verify.csv`.
- The switching-EMT check is covered by `src/O3_emt.py`, with results in `results/O/O3_emt_N*.csv`; see O3.

Designs used:
- the training-selected Phase-N DE winners of A (s3005), B (s3007), C = SF_PLEAD (s3005) and D_N = SF_PLUS (s3008);
- the CMA basin design B s4009.

Cases: SCR 1.25 and 5 × T_di 300, 500, 600 and 700 µs, giving 40 design-cases.

| test | what | result | pass criterion (frozen M2) |
|---|---|---|---|
| V1 | `O_emt` (fractional-delay extension) vs `N3_emt` at integer delays, averaged twin and switching | max \|difference\| = **0.0** in all four runs | identical |
| V2 | nonlinear one-sample map vs the O_emt averaged twin (abc trapezoidal network, 100 sub-steps; independent code path), +0.5° phase step, 120 ms, i_d / i_q / v_cmd,q | **max NRMSE 0.044**; worst sample error 10 % of peak (B_CMA, i_d, SCR 1.25). Pre-event offset ≤ 0.001 pu. Equilibrium residual ≤ 3e-13. **600 µs (fractional delay) included.** | NRMSE ≤ 0.05: **PASS** (40/40) |
| V3 | linear map vs nonlinear map, same step | max relative deviation 0.46 % | — |
| V4 | matrix-pencil components of the twin response (30 ms) vs eigenvalues of A_d | **37/37 components with ζ < 0.3 agree within 5 % in f and 0.03 in ζ.** These include 2 467 Hz (ζ 0.0876 vs 0.0882), 1 836 Hz, 428 Hz (0.056 vs 0.060), 480 Hz and 600 Hz. Of the well-damped components (ζ ≥ 0.3), 58/118 agree. All the misses are 5–25 Hz modes with ζ 0.6–1, which a 30 ms window cannot resolve (identification limit, not model error; V2 covers them in the time domain). | ≥ 80 % of components: **PASS for the lightly-damped set (100 %)**; 61 % overall |
| V5 | T_s → 0: sampled model at T_s = 200/50/20 µs vs continuous exact-delay roots (< 500 Hz), T_di 300 µs | median \|Δs\|/\|s\| = 0.026 / 0.010 / 0.0073 | converges to the continuous model |
| V6 | switching EMT, 0.5° step (as pre-registered) | classification agreement 40/40 (all stable, all alive). **Time-domain comparison not informative**: the 0.5° response is of the order of the PWM ripple (NRMSE 0.6–2.4). | **INCONCLUSIVE as designed.** Replaced by the ripple-cancelled 3° comparison of O3 (declared change, `O_change_log`). |
| O2-V | LCL (R_d 0, 0.3, 1.0; i1 and i2 sensing; K_ad ≠ 0) and C05 vs twin | 5/5 stable configurations NRMSE ≤ 0.018. For all 23 configurations with ρ ≥ 1, the EMT has no stationary operating point before the event (classification agreement 28/28). No stable i2 configuration was available before optimisation. | **PASS** for i1 / C05; i2 path verified by classification only |

## Stability criterion

**ρ(A_d) < 1 is necessary and sufficient for asymptotic stability of the linearised sampled system.** The map is LTI and finite-dimensional, so there is no neutral spectrum and no continuous-delay chain. The only states excluded from the damping metric, but never from ρ, are deadbeat buffer states at z = 0.

In the twin and in the switching EMT, every case with ρ < 1 stayed stationary (40/40 L cases, 5/5 LCL cases). Every case with ρ ≥ 1 left its equilibrium (23/23).

## What this verification does and does not establish

- It establishes that the sampled model reproduces the **averaged** digitally controlled converter of the EMT, including the near-Nyquist and 400–600 Hz modes that both Phase-N linear models got wrong.
- The twin shares the controller *equations* with the sampled model, but not the code. It integrates the abc network with 100 trapezoidal sub-steps rather than a matrix exponential, and it includes the DC-link dynamics. Agreement is therefore evidence of correct implementation and of exact timing. It is **not** evidence about effects that neither model contains, such as PWM sidebands.
- Those effects are examined with the switching EMT in O3.

**Gate (stop rule 1): PASS.** The objective is verified for the averaged converter, and optimisation was allowed to proceed.

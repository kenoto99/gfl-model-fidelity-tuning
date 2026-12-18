# O1.1 — Sampled-data model of the digital grid-following converter

Code: `src/O_sampled.py`, class `Sampled`. The copy frozen with the protocol is `results/O/O_sampled_frozen_copy.py`, sha-verified. The post-freeze additions (`meas='inst'` and `isens='i2'`) are analysis and O2 options; their defaults leave every O1 value bit-identical (regression in `O_change_log.txt`).

## Classification (as the brief requires)

This is a **linearised discrete-time model**: the Jacobian of an exact one-sample map, x[k+1] = F(x[k], w[k]), of the **switching-cycle-averaged** digitally controlled converter.

- Within the averaged system, F is exact to the precision of the matrix exponential. The plant is integrated in closed form over each sampling period, including the fractional computation delay, and the controller is the N3/O EMT controller line by line.
- It is **not** a switching or PWM-ripple model.
- It is **not** a lifted periodic (multirate) model. The averaged converter with single-update PWM is LTI in the rotated frame, so lifting is unnecessary for the averaged system. Switching effects are assessed separately in the switching EMT (O1/O3).
- It is **not** an approximate discretisation such as Tustin or Padé of a continuous model. The discrete controller equations are the implemented ones, and the plant ZOH integration is exact.

## Timing

Controller samples are taken at t_k = k·T_s at the carrier valley, with T_s = 200 µs (f_s = 5 kHz = switching frequency).

| element | representation |
|---|---|
| converter current | instantaneous sample at t_k |
| PCC voltage (capacitor node for C/LCL) | **average over [t_{k−1}, t_k]**, rotated by +ω_b T_s/2 (group-delay compensation). It is obtained exactly from an augmented integrator state of the plant exponential. The ablation option `meas='inst'` gives an instantaneous sample. |
| computation and PWM delay | the command computed at t_k is applied as a held, period-averaged voltage from t_k + τ to t_{k+1} + τ, with τ = T_di − T_s/2 = (m + f)·T_s, m an integer and 0 ≤ f < 1. **Fractional f is exact**: two sub-intervals, each with its own matrix exponential. T_di = 300/500/600/700 µs gives (m, f) = (1, 0)/(2, 0)/(2, 0.5)/(3, 0). T_di < T_s/2 cannot be realised; it is evaluated at 100 µs and flagged. |
| delay compensation | output angle θ + ω_b·T_di (+ k_th·T_s for architecture D) |
| predictor | i_fb = i + T_p (ω_b/X_c)(v_prev − v − R i − jX_c i), where v_prev is the command applied during the previous period, time-weighted if f > 0. **There is no algebraic loop**: feed-forward and predictor act through a one-sample delay, so an ill-posed interconnection appears as ρ(A_d) ≥ 1. |
| PLL | Tustin prefilter, notch and lead (when present); trapezoidal PI integrator; trapezoidal angle update |
| current PI | trapezoidal integrator. Conditional anti-windup is inactive at the equilibrium (checked). |
| SSDC | Tustin washout and LPF → N_d-sample buffer → Tustin lead-lag → −K·y on i_d* (clip ±0.1, inactive in the linearisation) |
| D architecture | Tustin first-order low-pass f_ff on the PCC feed-forward term only; angle trim k_th |
| active damping (O2) | v_cmd −= K_ad·i_c, with i_c = i_1 − i_2 sampled at t_k: the same sampling, the same computation delay and no ideal measurement |
| current sensor (O2) | `i1` (converter side, controller inductance X_1) or `i2` (grid side, X_1 + X_2) |
| DC link | the modulator normalises by the measured V_dc, so the averaged converter voltage is independent of V_dc and the DC link is omitted (this cancellation is exact in the averaged model) |

## State and map

The state is [x (plant, complex), v̄ (averaged PCC voltage), δ, PLL states, filter states, SSDC (6 states plus an N_d buffer), γ (PI integral), e_prev, history of commands h_v and angles h_δ (m + 2)]. The plant is written in the αβ frame, rotated by −ω_b·t_k, which makes F time-invariant: the grid EMF is constant, E·e^{jφ}.

The augmented matrix exp([[A, B_e, 0, B_v], [0, jω_b, 0, 0], [C_v, D_e, 0, D_v], [0, 0, 0, 0]]·t) delivers in one step:
- the plant state;
- the integral of the measured voltage;
- the effect of the rotating EMF and of the held command.

## Equilibrium, linearisation, modes

- **Equilibrium**: Newton on F(z) − z, started from the continuous N2 equilibrium; tolerance 1e-9 relative. The residual is ≤ 3e-13 in every verification case.
- **A_d**: central differences on F, step 1e-7 scaled. Linear-map responses agree with the nonlinear map to 0.4–0.5 % for a 0.5° phase step (V3).
- **Modes**: eigenvalues z_i of A_d.
  - **ρ(A_d) = max|z_i| < 1 is the stability criterion.** No eigenvalue is excluded from ρ.
  - For damping, the deadbeat buffer states (|z| < 1e-8) are excluded.
  - s_i = log(z_i)/T_s on the **principal branch** |Im s| ≤ π/T_s.
  - Oscillatory modes are those with Im z > 0, plus negative real z (a Nyquist mode with ζ = −ln|z| / sqrt(ln²|z| + π²)).
  - f = |Im s|/2π is alias-ambiguous: f and k·f_s ± f give the same z. The branch is fixed by modal continuation (O1.3).
- **The SSDC washout pole** (TW = 0.5 s, z = 0.99960) is present in every architecture, as in the EMT. It is stable and real; it sets ρ ≈ 0.9996 whenever nothing is less stable. For that reason ρ itself is **not** used as a margin. Stability is ρ < 1; margins are expressed by damping and real-pole decay.

## Reported separately (brief O1.2)

The model reports separately:
1. ρ (stability);
2. min ζ over oscillatory modes and its principal-branch frequency;
3. real-pole decay −max Re s;
4. the low-frequency (< 100 Hz) damping ζ_lf, the band in which the SSDC acts;
5. physical tracking: PLL −3 dB bandwidth and peak (φ → δ), i_q step rise and settle, i_d −3 dB bandwidth (dref → i_d), and SSDC effort max|H(dE → u)|. All are computed from the discrete (A_d, B, C, D) at z = e^{jωT_s}, or by a discrete step simulation.

## Objective (O1.4; frozen)

`O_objective.evaluate`:
- J = min over the 28 Phase-N training cases of ζ_case, where ζ_case = min ζ if ρ < 1, else −min(ρ, 2);
- a failed equilibrium scores −2;
- penalties: +1 for each case with an active limit, Class-P30A ×10, SSDC effort ×10;
- objective = J − violation.

Cost is 0.15–0.2 s per evaluation (28 cases plus the Class-P checks), so 4 000 evaluations take about 10 minutes per run on one core.

# O2.1 / O2.2 — LCL and PCC-capacitance plant models

Code: `N3_emt.network` (shared by the EMT and the sampled model; unchanged from Phase N), `O_sampled.Sampled` (filt, isens, K_ad), `O_emt.simulate` (isens, K_ad). Provenance of every value: `results/O/O2_Parameter_Provenance.csv` (Phase-N table + 6 Phase-O rows).

## Topologies (fixed before any value was chosen; inherited from N2)

| id | topology | states (per phase) | measured voltage | measured current |
|---|---|---|---|---|
| L | converter — L_f, R_f — PCC — Z_g — E | i | PCC (divider) | i |
| C05 | converter — L_f, R_f — node with shunt C — Z_g — E | i_1, v_c, i_2 | capacitor node | i_1 |
| LCL_p0 | converter — L_1, R_1 — C — L_2, R_2 — PCC — Z_g — E | i_1, v_c, i_2 | capacitor node v_c | i_1 (`i1`) or i_2 (`i2`) |
| LCL_p | as LCL_p0 with R_d in series with C | same | v_n = v_c + R_d(i_1 − i_2) | same |
| LCL_AD | LCL_p0 + capacitor-current feedback | same | v_c | same + i_c = i_1 − i_2 |

Values (pu on 1 MVA / 690 V): X_f = 0.15, R_f = 0.005; X_1 = 0.10, X_2 = 0.05, B_c = 0.05 (Liserre 5 % rule), R_1,2 = R_f X_1,2/X_f, R_d = 0.3 (Liserre one-third rule), grid Z_g = 1/SCR with X/R 10. ESR of the capacitor: not modelled (stated; its damping effect at 1 kHz is below R_d/10 for film capacitors and is omitted conservatively).

## Equations (per phase, SI, as implemented)

```
L1 di1/dt = v_x − v_n − R1 i1          v_n = v_c + R_d (i1 − i2)
C  dvc/dt = i1 − i2
L2' di2/dt = v_n − e − R2' i2           L2' = L2 + Lg,  R2' = R2 + Rg
```
with the converter voltage v_x held per sampling period (averaged) or switched (SPWM). Kirchhoff checks: the current law at the capacitor node and the voltage law around both meshes are the three equations; the power balance was checked numerically in Phase N (`N2_model` loss identity) and the EMT's DC-link energy balance closes (O3, V_dc steady within 1e-3).

Resonances (`O2_Parameter_Provenance.csv`): textbook (stiff grid) 1 225 Hz; with the grid inductance 748 / 794 / 837 Hz at SCR 1.25 / 3 / 5; C05: 629 / 696 / 765 Hz. The sampling and switching frequency is 5 kHz, so f_res/f_s = 0.15–0.17. For single-loop **grid-current** control (B2) this is at or below the f_s/6 = 833 Hz critical frequency (Wang et al. 2014/2016: unstable without damping). For **converter-current** control (A_LCL, A_LCLp, B1) the undamped-stable region is the opposite side, f_res < f_crit = 1/(4 T_d): with T_d = 450 µs (the largest training delay) f_crit = 555 Hz < f_res, which is why the undamped converter-current designs fail inside the training envelope at the long-delay cases and recover when the delay is halved (`O2_attribution.csv`). (Wording corrected after review issue 10.) The current-loop bandwidth bound in O2 was widened to 20–500 Hz; the winners sit at 23–157 Hz, below the resonance.

## Controller interface

- The dq current controller acts on the measured current (i_1 or i_2) with the inductance parameter X_c = X_1 (`i1`) or X_1 + X_2 (`i2`); K_pi and K_ii scale with X_c.
- The PLL and the feed-forward use the capacitor-node voltage, period-averaged (as in the EMT).
- The predictor residual uses the same X_c.
- The computation delay, the PWM and the limits are those of the L model.
- Active damping: v_cmd −= K_ad · i_c, with i_c = i_1 − i_2 sampled at the carrier valley (`O_sampled.step`, `O_emt`); it goes through the same one-sample computation delay and PWM as the PI output. No ideal measurement is assumed for any architecture.

## Equilibrium and limits

Equilibrium from the Newton fixed point of the map (residual ≤ 1e-13), started from the continuous N2 equilibrium. The current and voltage limits are checked at the equilibrium. The O2 verification against the averaged EMT twin (`O2_verify.csv`, 28 configurations): 5/5 stable configurations with NRMSE ≤ 0.018, and classification agreement 28/28.

## Stability of the Phase-N and Phase-O L-designs on these plants (reproduction of finding #5 with the sampled model)

`O2_attribution.csv`: the Phase-N A winner is stable in 4/28 (C05), 0/28 (LCL_p0) and 0/28 (LCL_p) training cases; the Phase-O A winner in 12/28, 9/28 and 16/28. The unstable mode is the filter resonance (ρ up to 1.7 for N-A, 1.2 for O-A).

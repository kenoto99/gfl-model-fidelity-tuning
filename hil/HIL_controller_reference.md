# Reference controller for the DSP (architecture A), per sample k at the carrier valley, T_s = 200 µs

Transcribed from `src/O_emt.py` (lines 141–180), which is the controller the sampled-data map linearises and the switching EMT runs. All quantities in pu (bases: V_PK = 563.4 V phase peak, I_PK = 1 183 A phase peak, ω_b = 2π·50 rad/s). Complex notation x = x_d + j x_q. Constants: X_f = 0.15, R_f = 0.005, I_MAX = 1.1, V_MAX = 1.25.

```
// ---- inputs at t_k ----
i_abc   : converter current, instantaneous sample at the valley
v_abc   : PCC voltage, AVERAGE over [t_{k-1}, t_k]           (200 us moving average; see note A)
Vdc     : measured dc-link voltage

// ---- Clarke (power-invariant 2/3 form) and Park ----
i_ab = (2/3) * [1 -1/2 -1/2; 0 sqrt3/2 -sqrt3/2] * i_abc / I_PK
v_ab = (2/3) * [1 -1/2 -1/2; 0 sqrt3/2 -sqrt3/2] * v_abc / V_PK
i_dq = i_ab * exp(-j*theta)
v_dq = v_ab * exp(-j*theta) * exp(+j*w_b*Ts/2)              // group-delay compensation of the averaging (note A)

// ---- PLL: v_q pre-filter (first-order LPF, cut-off pf Hz, Tustin) ----
wpf = 2*pi*pf;  a_pf = (2/Ts - wpf)/(2/Ts + wpf);  b_pf = wpf/(2/Ts + wpf)
vqf = a_pf*vqf + b_pf*(v_q + v_q_prev);  v_q_prev = v_q
// ---- PLL PI (trapezoidal integrator); dw in pu of w_b ----
xp  = xp + 0.5*Ts*Kip*(vqf + vqf_prev);  vqf_prev = vqf
dw  = Kpp*vqf + xp
// ---- current reference (ramped at start-up), circular limit ----
i_q_ref = clip(iq0*ramp, -I_MAX, I_MAX)
i_d_ref = clip(id0*ramp, -sqrt(I_MAX^2 - i_q_ref^2), +sqrt(I_MAX^2 - i_q_ref^2))
i_ref   = i_d_ref + j*i_q_ref
// ---- predictor (uses the command applied during the previous period, v_cmd_prev) ----
resid = v_cmd_prev - v_dq - R_f*i_dq - j*X_f*i_dq
i_fb  = i_dq + T_p*(w_b/X_f)*resid                         // T_p in seconds
// ---- current PI (trapezoidal, conditional integration) ----
err       = i_ref - i_fb
gam_trial = gam + 0.5*Ts*(err + err_prev)
v_pi      = Kpi*err + Kii*gam_trial
v_cmd     = v_pi + g*v_dq + j*X_f*i_fb - Rv*i_fb
if |v_cmd| > V_MAX: { keep gam; err_prev = 0 } else { gam = gam_trial; err_prev = err }
v_pi      = Kpi*err + Kii*gam
v_cmd     = v_pi + g*v_dq + j*X_f*i_fb - Rv*i_fb
v_cmd     = v_cmd * min(1, V_MAX/|v_cmd|)                     // circular limit
// ---- rotation with delay compensation, inverse Clarke, dc normalisation ----
v_ab_cmd  = v_cmd * exp(+j*(theta + w_b*T_di))                // T_di = total delay actually realised (300 us baseline)
v_abc_ref = [va; -va/2 + sqrt3/2*vb; -va/2 - sqrt3/2*vb] * V_PK * (Vdc0/Vdc)
=> written to the PWM compare registers; takes effect at the NEXT valley (one-sample delay) or after the FIFO of N extra samples
// ---- PLL angle update (trapezoidal) ----
theta   = theta + Ts*w_b*(1 + 0.5*(dw + dw_prev));  dw_prev = dw
v_cmd_prev = command that was applied during [t_k, t_{k+1}] (with a FIFO: the entry leaving the FIFO)
```

Gains (`HIL_parameters.json`): Kpi = 2π f_c L_f,pu (L_f,pu = X_f), Kii = Kpi·2π f_z, Kpp = 2 ζ_PLL ω_n/ω_b, Kip = ω_n²/ω_b (O-A: Kpi 1.285, Kii 484.5 s⁻¹, Kpp 0.3015, Kip 14.15 s⁻¹; N-A: Kpi 1.500, Kii 565.5 s⁻¹, Kpp 0.3348, Kip 13.82 s⁻¹; Kpp and Kip act on v_q in pu and give Δω in pu of ω_b).

Note A (PCC voltage averaging). The design and both simulations use the period average of the PCC voltage as the controller's voltage measurement, compensated by the half-sample rotation. On the DSP: either oversample the voltage (e.g. 20 samples per period) and average, or use the ADC's hardware averaging; the +ω_b T_s/2 rotation is then applied in dq as above. If the lab can only sample instantaneously at the valley, remove the rotation and report it; the map will be re-evaluated for that variant.

Note B (delay realisation). Baseline T_di = 300 µs = one computation period plus the half-period PWM latency. T_di = 300 + 200 N µs by holding the dq command in a FIFO of N samples (apply the FIFO to v_cmd before the rotation, and feed v_cmd_prev from the FIFO output). T_di = 400, 600, ... µs (half-sample shift) is possible only if the PWM compare registers can be updated at the carrier peak; otherwise use the 200 µs fallback grid in the protocol. Keep the rotation angle ω_b T_di equal to the delay actually realised.

Note C (start-up). Enable PLL on the grid voltage with the converter blocked for 0.3 s, then release the converter with zero current reference, ramp the reference to the operating point over 0.2 s, wait 0.5 s, then trigger the event (grid-source phase step +10° at t = 1.0 s of the record).

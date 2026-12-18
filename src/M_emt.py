"""
Phase M copy (M_emt.py): L2_emt.py unchanged except for the optional SSDC-free PLL elements of M_model.CutM, discretised with the
bilinear (Tustin) transform at the controller rate: notch=(f_N, zeta_z) with (s+w)^2 denominator and plead=(phi_P, f_P) lead-lag,
applied in the order v_q -> pf -> notch -> lead -> PLL PI (as in CutM).  Without these options the code path is that of L2_emt.

Phase L — L2B: INDEPENDENT three-phase switching EMT model of the grid-following converter (written from scratch in the abc frame; it does
not import or wrap the dq average-model right-hand sides of K_sim*/K_cutmodel).  Purpose: validate the Phase-K averaged dq model.

Electrical model (SI, per phase, balanced, no neutral path):
  * 2-level VSC, ideal switches, constant DC link V_dc (ASSUMPTION: stiff DC source; V_dc = 2 x 1.25 x V_pk so that the 1.25 pu
    command limit of the controller is the linear SPWM limit m = 1); phase-to-neutral voltage v_x = V_dc (S_x - mean(S)).
  * sinusoidal PWM, symmetric triangular carrier f_sw = 1/T_s, compared every EMT step dt (dt = T_s/100).
  * series L filter (L_f, R_f) -> PCC -> grid Thevenin (L_g, R_g from SCR and X/R) -> stiff EMF e_abc = E(t) V_pk cos(w t + phi(t) - 2 pi k/3).
    Each phase current obeys L di/dt = v_x - e_x - R i (L = L_f + L_g, R = R_f + R_g), integrated with the EXACT exponential update for a
    voltage held over the step.  The PCC voltage is the algebraic divider v_pcc = (L_g v_x + L_f e_x)/L + (R_g L_f - R_f L_g)/L i.
  * network events: grid-voltage sag (E), phase jump, SCR step (L_g, R_g switched, current continuity).
Control (SI measurements -> pu, regular sampling at the carrier peak, T_s; one-sample computation delay; command held for T_s):
  * PCC-voltage measurement = average over the previous sampling period (ASSUMPTION: anti-alias/ZOH averaging; currents are sampled at
    the carrier peak, i.e. ripple-free synchronous sampling); abc -> dq with the PLL angle.
  * discrete SRF-PLL (forward Euler), optional first-order PLL input filter (Tustin), discrete PI current control with decoupling,
    PCC-voltage feed-forward gain g, virtual resistance R_v, first-order predictor, back-calculation anti-windup on the 1.25 pu magnitude
    limit, reactive-priority current limit (1.1 pu), SSDC chain (washout -> LPF -> delay N_d samples -> lead-lag, Tustin) with +-0.10 clip,
    angle compensation of the 1.5 T_s delay at nominal frequency, dq -> abc -> SPWM references.
  * controller gains from the design dictionary with the same formulas as the project (design_gains), which define the DESIGN, not the model.
Outputs: instantaneous p, q (v_pcc . i), their 1 ms moving averages, |i| envelope, PLL frequency, SSDC output; peaks and the dominant
post-event mode (matrix pencil) are compared with the dq model in L2_emt_compare.py.  No initial-condition injection: the model starts
from zero states, synchronises the PLL with zero current for t_sync = 0.2 s, ramps the current references over t_ramp = 0.4 s (soft start, as a
real converter) and runs to its own steady state before the event at 1.0 s (equilibrium = first comparison quantity).
"""
import os, sys
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from K3_model import design_gains, ORIG                 # design definition only (gain formulas)
from J4_model import lead_lag_vec                        # lead-lag design formula only

DEBUG = False
S_B, V_LL, F0 = 1e6, 690.0, 50.0
W_B = 2 * np.pi * F0; V_PK = V_LL * np.sqrt(2 / 3); I_PK = (2 / 3) * S_B / V_PK; Z_B = V_LL ** 2 / S_B; L_B = Z_B / W_B
XF, RF = 0.15, 0.005; I_MAX, V_MAX, LIM, TW, FC_LP = 1.1, 1.25, 0.10, 0.5, 200.0


def grid_si(scr, xr):
    Zg = 1.0 / scr; s = np.sqrt(1 + xr ** 2); Rg, Xg = Zg / s * Z_B, Zg * xr / s * Z_B; return Rg, Xg / W_B


def op_point(scr, xr, I_op=1.0, V_ref=1.0):
    """voltage-support dispatch: |i| = I_op, |V_pcc| = V_ref with E = 1 (pu phasors); own implementation (brentq on i_q)."""
    from scipy.optimize import brentq
    Zg = (1.0 / scr) * (1 + 1j * xr) / np.sqrt(1 + xr ** 2)
    f = lambda iq: abs(V_ref - Zg * (np.sqrt(I_op ** 2 - iq ** 2) + 1j * iq)) - 1.0
    iq = brentq(f, -0.999 * I_op, 0.999 * I_op, xtol=1e-13); return float(np.sqrt(I_op ** 2 - iq ** 2)), float(iq)


def simulate(runs, T=2.0, Ts=200e-6, nsub=100, t_event=1.0, xr=10.0, t_sync=0.2, t_ramp=0.4, switching=True, v_comp=True):
    """runs: list of dict(design, g, pf, Rv, pred, Tp, K, phi, fll, Td, scr, event=('sag', depth, dur)|('phase', deg)|('scr', new_scr)|None).
    All runs share Ts, dt, event time.  Returns dict of arrays (time axes at the 1 kHz output rate).
    switching=False replaces the PWM by its period average (v_x = held reference), keeping everything else (sampling, delays,
    discrete controller, abc network) identical: used only as a diagnostic of the switching-harmonic contribution (POST-HOC in L2).
    v_comp=True rotates the period-averaged PCC voltage measurement by +w_b*Ts/2 (the known group delay of the one-period average), so
    that the PLL frame is referred to the voltage at the sampling instant, as in the averaged dq model which has no measurement average.
    Added after comparison run 1 (see L2_EMT_or_Discrete_Time_Validation.md, 'run 1'): without it the PLL frame lags the PCC voltage by
    w_b*Ts/2 = 1.8 deg at Ts = 200 us and the steady-state operating point differs from the dq model's by design, not by dynamics."""
    N = len(runs); dt = Ts / nsub; nsamp = int(round(T / Ts)); nstep = nsamp * nsub
    G = [design_gains(r.get("design", ORIG)) for r in runs]
    Kpi, Kii, Kpp, Kip = (np.array([g[k] for g in G]) for k in ("Kpi", "Kii", "Kpp", "Kip"))
    g_ff = np.array([r.get("g", 1.0) for r in runs]); Rv = np.array([r.get("Rv", 0.0) for r in runs]); pred = np.array([bool(r.get("pred", False)) for r in runs])
    Tp = np.array([r.get("Tp", 300e-6) or 0.0 for r in runs]); K = np.array([r.get("K", 0.0) for r in runs])
    pfw = np.array([2 * np.pi * r["pf"] if r.get("pf") else 0.0 for r in runs]); haspf = pfw > 0
    # ---- Phase-M PLL options (Tustin): notch N(s) = (s^2 + 2 zz w s + w^2)/(s + w)^2 ; lead C(s) = (1 + s T1)/(1 + s T2)
    cT_ = 2 / Ts; hasN = np.array([bool(r.get("notch")) for r in runs]); wN = np.array([2 * np.pi * r["notch"][0] if r.get("notch") else 1.0 for r in runs])
    zzN = np.array([r["notch"][1] if r.get("notch") else 1.0 for r in runs])
    nB0 = cT_ ** 2 + 2 * zzN * wN * cT_ + wN ** 2; nB1 = 2 * wN ** 2 - 2 * cT_ ** 2; nB2 = cT_ ** 2 - 2 * zzN * wN * cT_ + wN ** 2
    nA0 = cT_ ** 2 + 2 * wN * cT_ + wN ** 2; nA1 = 2 * wN ** 2 - 2 * cT_ ** 2; nA2 = cT_ ** 2 - 2 * wN * cT_ + wN ** 2
    nB0, nB1, nB2, nA1, nA2 = nB0 / nA0, nB1 / nA0, nB2 / nA0, nA1 / nA0, nA2 / nA0
    hasL = np.array([bool(r.get("plead")) for r in runs])
    LT1, LT2 = lead_lag_vec(np.array([r["plead"][0] if r.get("plead") else 0.0 for r in runs]), wc=2 * np.pi * np.array([r["plead"][1] if r.get("plead") else 10.0 for r in runs]))
    lB0 = (LT1 * cT_ + 1) / (LT2 * cT_ + 1); lB1 = (1 - LT1 * cT_) / (LT2 * cT_ + 1); lA1 = (1 - LT2 * cT_) / (LT2 * cT_ + 1)
    nz1 = np.zeros(N); nz2 = np.zeros(N); l_xp = np.zeros(N); l_yp = np.zeros(N)
    T1, T2 = lead_lag_vec(np.array([r.get("phi", 0.0) for r in runs]), wc=2 * np.pi * np.array([r.get("fll", 38.0) for r in runs]))
    Nd = np.array([max(1, int(round(r.get("Td", 1e-3) / Ts))) for r in runs]); Lbuf = int(Nd.max() + 2)
    scr0 = np.array([r["scr"] for r in runs]); Rg = np.zeros(N); Lg = np.zeros(N); id0 = np.zeros(N); iq0 = np.zeros(N)
    for i, r in enumerate(runs):
        Rg[i], Lg[i] = grid_si(r["scr"], xr); id0[i], iq0[i] = op_point(r["scr"], xr)
    Lf, Rf = XF * L_B, RF * Z_B; Vdc = 2 * V_MAX * V_PK
    # ---- EMF schedule (amplitude, phase, grid impedance) per EMT step
    Eamp = np.ones((N,)); phg = np.zeros(N); ev = [r.get("event") for r in runs]
    # ---- states
    i_abc = np.zeros((N, 3)); S = np.zeros((N, 3)); vref_abc = np.zeros((N, 3)); vref_next = np.zeros((N, 3))
    theta = np.zeros(N); xp = np.zeros(N); gam = np.zeros(N, complex); XQ = np.zeros(N); vq_prev = np.zeros(N)
    yw = np.zeros(N); yw_in_prev = np.zeros(N); yl = np.zeros(N); yl_in_prev = np.zeros(N); yll = np.zeros(N); yll_in_prev = np.zeros(N); buf = np.zeros((N, Lbuf))
    vcmd_dq_applied = np.zeros(N, complex); vcmd_dq_next = np.zeros(N, complex); u = np.zeros(N); dw = np.zeros(N)
    cT = 2 / Ts; a_w = (2 * TW / Ts - 1) / (2 * TW / Ts + 1); b_w = (2 * TW / Ts) / (2 * TW / Ts + 1)
    wl = 2 * np.pi * FC_LP; a_l = (cT - wl) / (cT + wl); b_l = wl / (cT + wl)
    a_ll = (cT * T2 - 1) / (cT * T2 + 1); b0 = (cT * T1 + 1) / (cT * T2 + 1); b1 = (1 - cT * T1) / (cT * T2 + 1)
    a_pf = np.where(haspf, (cT - pfw) / (cT + pfw), 0.0); b_pf = np.where(haspf, pfw / (cT + pfw), 0.0)
    vpcc_sum = np.zeros((N, 3)); vpcc_abc = np.zeros((N, 3)); p_inst = np.zeros(N); q_inst = np.zeros(N)
    nrec = int(round(1e-3 / dt)); nrec_out = nrec          # 1 kHz output of 1 ms moving averages
    acc_p = np.zeros(N); acc_q = np.zeros(N); acc_i2 = np.zeros(N); REC = {k: [] for k in ("t", "P", "Q", "Irms", "dw", "u", "theta_rel", "t50", "P1", "Q1", "V1", "I1")}
    ncyc = int(round(0.02 / dt)); acc_v1 = np.zeros(N, complex); acc_i1 = np.zeros(N, complex)                 # one-cycle DFT accumulators (fundamental phasors)
    cnt_vlim = np.zeros(N); cnt_ilim = np.zeros(N); cnt_clip = np.zeros(N); ipeak = np.zeros(N); alive = np.ones(N, bool)
    K2 = np.array([[1, -0.5, -0.5], [0, np.sqrt(3) / 2, -np.sqrt(3) / 2]]) * (2 / 3)    # abc -> alpha beta (amplitude invariant)
    th_comp = W_B * 1.5 * Ts; n_event = int(round(t_event / dt)); ab_i = np.zeros((N, 2))
    for n in range(nstep):
        t = n * dt
        # ---- events (on the EMF / grid): applied at t_event; a sag ends at t_event + duration
        if n == n_event:
            for i, e in enumerate(ev):
                if not e: continue
                if e[0] == "sag": Eamp[i] = 1 - e[1]
                elif e[0] == "phase": phg[i] = np.radians(e[1])
                elif e[0] == "scr": Rg[i], Lg[i] = grid_si(e[1], xr)
        for i, e in enumerate(ev):
            if e and e[0] == "sag" and n == n_event + int(round(e[2] / dt)): Eamp[i] = 1.0
        # ---- controller at the carrier peak (start of each sampling period)
        if n % nsub == 0:
            k = n // nsub
            vcmd_dq_prev = vcmd_dq_applied.copy()                                           # voltage that produced the measured current (applied during the previous period)
            vref_abc = vref_next.copy(); vcmd_dq_applied = vcmd_dq_next.copy()        # command computed last period is applied now (1 Ts computation delay)
            v_meas = vpcc_sum / nsub if n > 0 else vpcc_abc; vpcc_sum[:] = 0.0            # averaged PCC voltage over the previous period
            i_meas = i_abc
            ab_v = v_meas @ K2.T / V_PK; ab_i = i_meas @ K2.T / I_PK                     # pu alpha-beta
            e_jth = np.exp(-1j * theta); v_dq = (ab_v[:, 0] + 1j * ab_v[:, 1]) * e_jth * (np.exp(1j * W_B * Ts / 2) if v_comp else 1.0); i_dq = (ab_i[:, 0] + 1j * ab_i[:, 1]) * e_jth
            vq = v_dq.imag; vqf = np.where(haspf, a_pf * XQ + b_pf * (vq + vq_prev), vq); XQ = vqf; vq_prev = vq
            yN = nB0 * vqf + nz1; nz1 = nB1 * vqf - nA1 * yN + nz2; nz2 = nB2 * vqf - nA2 * yN; vqf = np.where(hasN, yN, vqf)   # transposed DF-II notch
            yL = lB0 * vqf + lB1 * l_xp - lA1 * l_yp; l_xp = vqf.copy(); l_yp = yL; vqf = np.where(hasL, yL, vqf)
            dw = Kpp * vqf + xp
            # SSDC chain on the PLL frequency
            yw = a_w * yw + b_w * (dw - yw_in_prev); yw_in_prev = dw
            yl = a_l * yl + b_l * (yw + yl_in_prev); yl_in_prev = yw
            yd = buf[np.arange(N), (k - Nd) % Lbuf]; buf[:, k % Lbuf] = yl
            yll = a_ll * yll + b0 * yd + b1 * yll_in_prev; yll_in_prev = yd
            uu = -K * yll; u = np.clip(uu, -LIM, LIM); cnt_clip += (np.abs(uu) >= LIM) & (K > 0)
            ramp = float(np.clip((t - t_sync) / t_ramp, 0.0, 1.0)); idr = id0 * ramp + u; iqs = iq0 * ramp; iql = np.clip(iqs, -I_MAX, I_MAX); idm = np.sqrt(I_MAX ** 2 - iql ** 2); idl = np.clip(idr, -idm, idm); cnt_ilim += np.abs(idr + 1j * iqs) > I_MAX + 1e-12
            iref = idl + 1j * iql
            resid = vcmd_dq_prev - v_dq - RF * i_dq - 1j * XF * i_dq; ifb = np.where(pred, i_dq + Tp * (W_B / XF) * resid, i_dq)
            upi = Kpi * (iref - ifb) + Kii * gam; vcmd = upi + g_ff * v_dq + 1j * XF * ifb - Rv * ifb; mag = np.abs(vcmd)
            vsat = vcmd * np.minimum(1.0, V_MAX / np.maximum(mag, 1e-12)); cnt_vlim += mag > V_MAX
            gam = gam + Ts * (iref - ifb + (vsat - vcmd) / Kpi)
            vcmd_dq_next = vsat
            # dq -> abc with delay compensation (applied angle advanced by 1.5 Ts at nominal frequency)
            vab = vsat * np.exp(1j * (theta + th_comp)); va, vb = vab.real, vab.imag
            vref_next = np.stack([va, -0.5 * va + np.sqrt(3) / 2 * vb, -0.5 * va - np.sqrt(3) / 2 * vb], 1) * V_PK
            # PLL update
            xp = xp + Ts * Kip * vqf; theta = theta + Ts * W_B * (1 + dw)
        # ---- PWM: symmetric triangular carrier, -1 at the sampling instant (valley), +1 at mid-period; held reference
        ph = (n % nsub) / nsub; car = 1 - 4 * abs(ph - 0.5)
        if switching:
            S = (vref_abc / (Vdc / 2) > car).astype(float)
            v_x = Vdc * (S - S.mean(1, keepdims=True))
        else:
            v_x = np.clip(vref_abc, -Vdc / 2, Vdc / 2); v_x = v_x - v_x.mean(1, keepdims=True)
        # ---- EMF at the step midpoint
        tm = t + 0.5 * dt; e_x = Eamp[:, None] * V_PK * np.cos(W_B * tm + phg[:, None] - 2 * np.pi * np.arange(3) / 3)
        L = Lf + Lg; R = Rf + Rg; a_ = np.exp(-(R / L) * dt)[:, None]
        i_new = i_abc * a_ + ((v_x - e_x - 0.0) / R[:, None]) * (1 - a_)
        # PCC voltage (algebraic divider) at the end of the step, using the current at the end
        vpcc_abc = (Lg[:, None] * v_x + Lf * e_x) / L[:, None] + ((Rg * Lf - Rf * Lg) / L)[:, None] * i_new
        i_abc = i_new; vpcc_sum += vpcc_abc
        p = (vpcc_abc * i_abc).sum(1) / S_B; q = ((vpcc_abc[:, [1, 2, 0]] - vpcc_abc[:, [2, 0, 1]]) * i_abc).sum(1) / np.sqrt(3) / S_B
        acc_p += p; acc_q += q; acc_i2 += (i_abc ** 2).sum(1) / I_PK ** 2 * (2 / 3)
        ejw = np.exp(-1j * W_B * (t + dt)); av = vpcc_abc @ K2.T; ai = i_abc @ K2.T
        acc_v1 += (av[:, 0] + 1j * av[:, 1]) * ejw; acc_i1 += (ai[:, 0] + 1j * ai[:, 1]) * ejw
        if (n + 1) % ncyc == 0:
            V1 = acc_v1 / ncyc / V_PK; I1 = acc_i1 / ncyc / I_PK; S1 = 1.5 * V1 * np.conj(I1) * (V_PK * I_PK) / S_B
            REC["t50"].append((n + 1) * dt); REC["P1"].append(S1.real); REC["Q1"].append(S1.imag); REC["V1"].append(np.abs(V1)); REC["I1"].append(np.abs(I1)); acc_v1[:] = 0; acc_i1[:] = 0
        if n % nsub == 0: ipeak = np.maximum(ipeak, np.hypot(ab_i[:, 0], ab_i[:, 1]))
        if (n + 1) % nrec == 0:
            REC["t"].append((n + 1) * dt); REC["P"].append(acc_p / nrec); REC["Q"].append(acc_q / nrec); REC["Irms"].append(np.sqrt(acc_i2 / nrec)); acc_p[:] = 0; acc_q[:] = 0; acc_i2[:] = 0
            REC["dw"].append(dw.copy()); REC["u"].append(u.copy()); REC["theta_rel"].append(np.angle(np.exp(1j * (theta - (W_B * (n + 1) * dt + phg)))))
        if not np.all(np.isfinite(i_abc)): alive &= np.isfinite(i_abc).all(1); i_abc = np.nan_to_num(i_abc)
    out = {k: np.array(v) for k, v in REC.items() if v}
    out.update(alive=alive, frac_vlim=cnt_vlim / nsamp, frac_ilim=cnt_ilim / nsamp, frac_clip=cnt_clip / nsamp, peak_current=ipeak, Ts=Ts, dt=dt, id0=id0, iq0=iq0)
    return out

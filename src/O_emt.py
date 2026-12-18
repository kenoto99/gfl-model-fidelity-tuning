"""Phase O - O_emt: the Phase-N independent EMT (N3_emt.py) with four ADDITIONS, all off by default (regression: identical to N3_emt for
integer extra_delay and no new options - checked in O1_emt_regression):
  (1) fractional extra_delay (T_di = (1.5 + extra_delay) T_s, extra_delay >= 0 real): integer part via the command queue, fractional part fr by
      switching the held PWM reference fr*nsub sub-steps after the carrier valley; predictor uses the time-weighted previous applied command;
  (2) per-run 'kth' (delay-compensation angle trim, samples) and 'f_ff' (first-order Tustin low-pass on the PCC feed-forward path) - architecture D;
  (3) per-run 'K_ad' capacitor-current active damping (LCL/C plants): v_cmd -= K_ad * i_c, i_c = i_1 - i_2 sampled at the carrier valley (O2);
  (4) per-run 'isens' = 'i2': grid-side current measured and controlled (LCL only; controller inductance X1 + X2) (O2);
  (5) nothing else changed.  Original N3 docstring follows.
Phase N - N3.1: INDEPENDENT three-phase switching EMT model (written anew for Phase N; it does not import or reuse the right-hand sides of
M_emt.py / L2_emt.py / K_sim*.py / K_cutmodel.py).  Differences from the Phase-L/M EMT (M_emt.py), on purpose, so that agreement is evidence:
  equations     : the network is a per-phase linear state-space system (L: i; C and LCL: i1, v_c, i2) integrated with the TRAPEZOIDAL rule
                  (held converter voltage over the step, EMF at both step ends); M_emt uses the exact exponential update of a single RL branch
                  and an algebraic PCC divider.  Here the PCC voltage is computed from the states (L: divider; C/LCL: capacitor node).
  dc link       : explicit DC-link capacitor C_dc (inertia constant H_dc = 10 ms) fed by a voltage-regulating dc source (the upstream BESS /
                  PV dc-dc stage): I_dc = <i_dc,conv>_LP20Hz + G_v (V_dc0 - V_dc), G_v = 2 pi 20 Hz C_dc (first-order 20 Hz dc-voltage
                  recovery); the converter dc current is sum_x S_x i_x; the modulator normalises the reference with the MEASURED V_dc.
                  M_emt assumes a stiff DC source.
  frames        : controller works in the alpha-beta frame for the transformation and in a complex dq frame for the control law (same
                  control LAW as the design, which is the object under test); PLL integrator and current-PI integrator discretised with the
                  TRAPEZOIDAL (Tustin) rule and the PLL angle integrated with the trapezoidal frequency; M_emt uses forward Euler for the PLL.
  anti-windup   : conditional integration (integrator frozen while the magnitude limit is active) instead of back-calculation.
  sampling      : regular sampling at the carrier valley, one-sample computation delay, symmetric SPWM (same timing as the design assumption
                  T_di = 1.5 T_s); PCC-voltage measurement = average of the previous period (anti-alias), as in Phase L, with the known
                  group-delay rotation; optional instantaneous sampling (meas="inst") for the sampling-sensitivity study.
  filters       : L (reference), C (shunt capacitor at the PCC) and LCL (X1, X2, Bc, Rd) with the same per-unit definitions as N2_model.
  limits        : 1.1 pu reactive-priority current limit, 1.25 pu voltage-magnitude limit, SSDC +-0.10 pu clip (design specification).
  outputs       : 1 kHz records (P, Q, |I|, dw, u, theta error, V_dc), one-cycle DFT fundamental phasors (P1, Q1, V1, I1) and the controller
                  sample-rate record of the dq command (for modes up to the Nyquist frequency).
Usage: simulate(runs, ...) with runs = list of dicts (design, g, pf, Rv, pred, Tp, K, phi, fll, Td, notch, plead, scr, filt, event).
"""
import os, sys
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from K3_model import design_gains, ORIG                 # design definition only (gain formulas)
from J4_model import lead_lag_vec                        # lead-lag design formula only

S_B, V_LL, F0 = 1e6, 690.0, 50.0
W_B = 2 * np.pi * F0; V_PK = V_LL * np.sqrt(2 / 3); I_PK = (2 / 3) * S_B / V_PK; Z_B = V_LL ** 2 / S_B; L_B = Z_B / W_B; C_B = 1 / (W_B * Z_B)
XF, RF = 0.15, 0.005; I_MAX, V_MAX, LIM, TW, FC_LP = 1.1, 1.25, 0.10, 0.5, 200.0
H_DC = 0.010
K_AB = np.array([[1, -0.5, -0.5], [0, np.sqrt(3) / 2, -np.sqrt(3) / 2]]) * (2 / 3)


def grid_si(scr, xr):
    Zg = 1.0 / scr; s = np.sqrt(1 + xr ** 2); return Zg / s * Z_B, Zg * xr / s * L_B


def op_point(scr, xr, I_op=1.0, V_ref=1.0):
    from scipy.optimize import brentq
    Zg = (1.0 / scr) * (1 + 1j * xr) / np.sqrt(1 + xr ** 2)
    f = lambda iq: abs(V_ref - Zg * (np.sqrt(I_op ** 2 - iq ** 2) + 1j * iq)) - 1.0
    iq = brentq(f, -0.999 * I_op, 0.999 * I_op, xtol=1e-13); return float(np.sqrt(I_op ** 2 - iq ** 2)), float(iq)


def network(filt, Rg, Lg):
    """Per-phase continuous state space  x' = A x + Bv v_x + Be e_x;  outputs: i_conv = Ci x, v_pcc = Cv x + Dv v_x + De e_x (SI)."""
    kind = filt[0]
    if kind == "L":
        Lf, Rf = XF * L_B, RF * Z_B; L, R = Lf + Lg, Rf + Rg
        A = np.array([[-R / L]]); Bv = np.array([1 / L]); Be = np.array([-1 / L]); Ci = np.array([1.0])
        Cv = np.array([(Rg * Lf - Rf * Lg) / L]); Dv, De = Lg / L, Lf / L
        return A, Bv, Be, Ci, Cv, Dv, De
    if kind == "C": X1, X2, Bc, Rd = XF, 0.0, filt[1], 0.0
    else: _, X1, X2, Bc, Rd = filt
    L1, R1 = X1 * L_B, RF * X1 / XF * Z_B; L2, R2 = X2 * L_B + Lg, RF * X2 / XF * Z_B + Rg; C = Bc * C_B; Rd = Rd * Z_B
    # states i1, vc, i2 ; v_n = vc + Rd (i1 - i2)
    A = np.array([[-(R1 + Rd) / L1, -1 / L1, Rd / L1], [1 / C, 0.0, -1 / C], [Rd / L2, 1 / L2, -(R2 + Rd) / L2]])
    Bv = np.array([1 / L1, 0.0, 0.0]); Be = np.array([0.0, 0.0, -1 / L2]); Ci = np.array([1.0, 0.0, 0.0])
    Cv = np.array([Rd, 1.0, -Rd]); Dv, De = 0.0, 0.0          # measured voltage = capacitor node
    return A, Bv, Be, Ci, Cv, Dv, De


def simulate(runs, T=2.0, Ts=200e-6, nsub=100, t_event=1.0, xr=10.0, t_sync=0.2, t_ramp=0.4, switching=True, meas="avg", rec_cmd=True, extra_delay=0):
    """extra_delay = additional whole controller samples between computation and application (T_di = (1.5 + extra_delay) T_s); the
    predictor uses the voltage actually applied during the previous period, the delay compensation angle is advanced accordingly."""
    N = len(runs); dt = Ts / nsub; nsamp = int(round(T / Ts)); nstep = nsamp * nsub
    G = [design_gains(r.get("design", ORIG)) for r in runs]
    Kpi, Kii, Kpp, Kip = (np.array([g[k] for g in G]) for k in ("Kpi", "Kii", "Kpp", "Kip"))
    filts = [tuple(r.get("filt", ("L",))) for r in runs]
    # controller inductance parameter = converter-side inductance (N2 convention): X1 for LCL, XF otherwise
    isens = [r.get("isens", "i1") if f[0] == "LCL" else "i1" for r, f in zip(runs, filts)]                 # O2: current-sensor location
    Xc = np.array([(f[1] + f[2] if s_ == "i2" else f[1]) if f[0] == "LCL" else XF for f, s_ in zip(filts, isens)]); Kpi = Kpi * Xc / XF; Kii = Kii * Xc / XF
    g_ff = np.array([r.get("g", 1.0) for r in runs]); Rv = np.array([r.get("Rv", 0.0) for r in runs]); pred = np.array([bool(r.get("pred", False)) for r in runs])
    Tp = np.array([r.get("Tp", 300e-6) or 0.0 for r in runs]); K = np.array([r.get("K", 0.0) for r in runs])
    pfw = np.array([2 * np.pi * r["pf"] if r.get("pf") else 0.0 for r in runs]); haspf = pfw > 0
    cT = 2 / Ts
    hasN = np.array([bool(r.get("notch")) for r in runs]); wN = np.array([2 * np.pi * r["notch"][0] if r.get("notch") else 1.0 for r in runs]); zzN = np.array([r["notch"][1] if r.get("notch") else 1.0 for r in runs])
    nA0 = cT ** 2 + 2 * wN * cT + wN ** 2
    nB = [(cT ** 2 + 2 * zzN * wN * cT + wN ** 2) / nA0, (2 * wN ** 2 - 2 * cT ** 2) / nA0, (cT ** 2 - 2 * zzN * wN * cT + wN ** 2) / nA0]; nA = [(2 * wN ** 2 - 2 * cT ** 2) / nA0, (cT ** 2 - 2 * wN * cT + wN ** 2) / nA0]
    hasL = np.array([bool(r.get("plead")) for r in runs])
    LT1, LT2 = lead_lag_vec(np.array([r["plead"][0] if r.get("plead") else 0.0 for r in runs]), wc=2 * np.pi * np.array([r["plead"][1] if r.get("plead") else 10.0 for r in runs]))
    lB0 = (LT1 * cT + 1) / (LT2 * cT + 1); lB1 = (1 - LT1 * cT) / (LT2 * cT + 1); lA1 = (1 - LT2 * cT) / (LT2 * cT + 1)
    T1, T2 = lead_lag_vec(np.array([r.get("phi", 0.0) for r in runs]), wc=2 * np.pi * np.array([r.get("fll", 38.0) for r in runs]))
    Nd = np.array([max(1, int(round(r.get("Td", 1e-3) / Ts))) for r in runs]); Lbuf = int(Nd.max() + 2)
    a_w = (2 * TW / Ts - 1) / (2 * TW / Ts + 1); b_w = (2 * TW / Ts) / (2 * TW / Ts + 1)
    wl = 2 * np.pi * FC_LP; a_l = (cT - wl) / (cT + wl); b_l = wl / (cT + wl)
    a_ll = (cT * T2 - 1) / (cT * T2 + 1); b0 = (cT * T1 + 1) / (cT * T2 + 1); b1 = (1 - cT * T1) / (cT * T2 + 1)
    a_pf = np.where(haspf, (cT - pfw) / (cT + pfw), 0.0); b_pf = np.where(haspf, pfw / (cT + pfw), 0.0)
    # ---- network matrices per run (trapezoidal companion), state dimension nxs = 1 or 3 (per phase), 3 phases
    nxs = max(1 if f[0] == "L" else 3 for f in filts)
    def mats(i, scr):
        Rg, Lg = grid_si(scr, xr); A, Bv, Be, Ci, Cv, Dv, De = network(filts[i], Rg, Lg); n = A.shape[0]
        Ap = np.zeros((nxs, nxs)); Ap[:n, :n] = A; I = np.eye(nxs); Minv = np.linalg.inv(I - 0.5 * dt * Ap); Mp = Minv @ (I + 0.5 * dt * Ap)
        bv = np.zeros(nxs); bv[:n] = Bv; be = np.zeros(nxs); be[:n] = Be; ci = np.zeros(nxs); ci[:n] = Ci; cv = np.zeros(nxs); cv[:n] = Cv
        if isens[i] == "i2": ci = np.zeros(nxs); ci[2] = 1.0                    # grid-side current measured (O2)
        return Mp, Minv @ bv * dt, Minv @ be * 0.5 * dt, ci, cv, Dv, De
    MP = np.zeros((N, nxs, nxs)); BV = np.zeros((N, nxs)); BE = np.zeros((N, nxs)); CI = np.zeros((N, nxs)); CV = np.zeros((N, nxs)); DV = np.zeros(N); DE = np.zeros(N)
    id0 = np.zeros(N); iq0 = np.zeros(N)
    for i, r in enumerate(runs):
        MP[i], BV[i], BE[i], CI[i], CV[i], DV[i], DE[i] = mats(i, r["scr"]); id0[i], iq0[i] = op_point(r["scr"], xr)
    Vdc0 = 2 * V_MAX * V_PK; Cdc = 2 * H_DC * S_B / Vdc0 ** 2
    # DC side: a voltage-regulating source (the upstream BESS/PV dc-dc stage): I_dc = <i_dc,conv>_LP + G_v (V_dc0 - V_dc), LP 20 Hz, G_v = 2 pi 20 C_dc
    F_DC = 20.0; Gv = 2 * np.pi * F_DC * Cdc; a_dc = np.exp(-2 * np.pi * F_DC * dt); idc_lp = np.zeros(N)
    # ---- states
    X = np.zeros((N, 3, nxs)); S = np.zeros((N, 3)); vref_abc = np.zeros((N, 3)); vref_next = np.zeros((N, 3)); Vdc = np.full(N, Vdc0)
    theta = np.zeros(N); xp = np.zeros(N); gam = np.zeros(N, complex); XQ = np.zeros(N); vq_prev = np.zeros(N); ve_prev = np.zeros(N); dw_prev = np.zeros(N)
    yw = np.zeros(N); yw_in = np.zeros(N); yl = np.zeros(N); yl_in = np.zeros(N); yll = np.zeros(N); yll_in = np.zeros(N); buf = np.zeros((N, Lbuf))
    nz1 = np.zeros(N); nz2 = np.zeros(N); l_xp = np.zeros(N); l_yp = np.zeros(N)
    vcmd_applied = np.zeros(N, complex); vcmd_next = np.zeros(N, complex); u = np.zeros(N); dw = np.zeros(N); err_prev = np.zeros(N, complex)
    vpcc_sum = np.zeros((N, 3)); vpcc_abc = np.zeros((N, 3)); i_abc = np.zeros((N, 3))
    nrec = int(round(1e-3 / dt)); ncyc = int(round(0.02 / dt))
    REC = {k: [] for k in ("t", "P", "Q", "Irms", "dw", "u", "theta_rel", "Vdc", "t50", "P1", "Q1", "V1", "I1", "tc", "vcmd_d", "vcmd_q", "id", "iq")}
    acc_p = np.zeros(N); acc_q = np.zeros(N); acc_i2 = np.zeros(N); acc_v1 = np.zeros(N, complex); acc_i1 = np.zeros(N, complex)
    cnt_vlim = np.zeros(N); cnt_ilim = np.zeros(N); cnt_clip = np.zeros(N); ipeak = np.zeros(N); alive = np.ones(N, bool)
    q_int = int(np.floor(extra_delay + 1e-9)); fr = float(extra_delay - q_int); fr = 0.0 if fr < 1e-9 else fr; n_fr = int(round(fr * nsub))
    kth = np.array([r.get("kth", 0.0) for r in runs]); f_ff = np.array([r.get("f_ff") or 0.0 for r in runs]); hasff = f_ff > 0
    a_ff = np.where(hasff, (cT - 2 * np.pi * f_ff) / (cT + 2 * np.pi * f_ff), 0.0); b_ff = np.where(hasff, 2 * np.pi * f_ff / (cT + 2 * np.pi * f_ff), 0.0)
    vff = np.zeros(N, complex); vff_in = np.zeros(N, complex); K_ad = np.array([r.get("K_ad", 0.0) for r in runs]); vcmd_older = np.zeros(N, complex); vref_old = np.zeros((N, 3))
    Eamp = np.ones(N); phg = np.zeros(N); ev = [r.get("event") for r in runs]; th_comp = W_B * ((1.5 + extra_delay) + kth) * Ts; qv = [np.zeros(N, complex) for _ in range(q_int)]; qr = [np.zeros((N, 3)) for _ in range(q_int)]; n_event = int(round(t_event / dt))
    e_prev = Eamp[:, None] * V_PK * np.cos(0.0 + phg[:, None] - 2 * np.pi * np.arange(3) / 3)
    for n in range(nstep):
        t = n * dt
        if n == n_event:
            for i, e in enumerate(ev):
                if not e: continue
                if e[0] == "sag": Eamp[i] = 1 - e[1]
                elif e[0] == "phase": phg[i] = np.radians(e[1])
                elif e[0] == "scr": MP[i], BV[i], BE[i], CI[i], CV[i], DV[i], DE[i] = mats(i, e[1])
        for i, e in enumerate(ev):
            if e and e[0] == "sag" and n == n_event + int(round(e[2] / dt)): Eamp[i] = 1.0
        if n % nsub == 0:                                                        # ---- controller (carrier valley)
            k = n // nsub
            if q_int:
                qv.append(vcmd_next.copy()); qr.append(vref_next.copy()); vnext_eff = qv.pop(0); rnext_eff = qr.pop(0)
            else: vnext_eff, rnext_eff = vcmd_next, vref_next
            vcmd_prev = fr * vcmd_older + (1 - fr) * vcmd_applied if fr > 0 else vcmd_applied.copy()
            vcmd_older = vcmd_applied.copy(); vref_old = vref_abc.copy(); vref_abc = rnext_eff.copy(); vcmd_applied = vnext_eff.copy()
            v_meas = vpcc_sum / nsub if (n > 0 and meas == "avg") else vpcc_abc; vpcc_sum[:] = 0.0
            ab_v = v_meas @ K_AB.T / V_PK; ab_i = i_abc @ K_AB.T / I_PK
            e_jth = np.exp(-1j * theta); rot = np.exp(1j * W_B * Ts / 2) if meas == "avg" else 1.0
            v_dq = (ab_v[:, 0] + 1j * ab_v[:, 1]) * e_jth * rot; i_dq = (ab_i[:, 0] + 1j * ab_i[:, 1]) * e_jth
            vff = np.where(hasff, a_ff * vff + b_ff * (v_dq + vff_in), v_dq); vff_in = v_dq
            if nxs == 3 and np.any(K_ad):
                ab_c = (X[:, :, 0] - X[:, :, 2]) @ K_AB.T / I_PK; ic_dq = (ab_c[:, 0] + 1j * ab_c[:, 1]) * e_jth
            else: ic_dq = np.zeros(N, complex)
            vq = v_dq.imag; vqf = np.where(haspf, a_pf * XQ + b_pf * (vq + vq_prev), vq); XQ = vqf; vq_prev = vq
            yN = nB[0] * vqf + nz1; nz1 = nB[1] * vqf - nA[0] * yN + nz2; nz2 = nB[2] * vqf - nA[1] * yN; vqf = np.where(hasN, yN, vqf)
            yL = lB0 * vqf + lB1 * l_xp - lA1 * l_yp; l_xp = vqf.copy(); l_yp = yL; ve = np.where(hasL, yL, vqf)
            xp = xp + 0.5 * Ts * Kip * (ve + ve_prev); ve_prev = ve                  # trapezoidal PLL integrator
            dw = Kpp * ve + xp
            yw = a_w * yw + b_w * (dw - yw_in); yw_in = dw
            yl = a_l * yl + b_l * (yw + yl_in); yl_in = yw
            yd = buf[np.arange(N), (k - Nd) % Lbuf]; buf[:, k % Lbuf] = yl
            yll = a_ll * yll + b0 * yd + b1 * yll_in; yll_in = yd
            uu = -K * yll; u = np.clip(uu, -LIM, LIM); cnt_clip += (np.abs(uu) >= LIM) & (K > 0)
            ramp = float(np.clip((t - t_sync) / t_ramp, 0.0, 1.0)); idr = id0 * ramp + u; iqs = iq0 * ramp
            iql = np.clip(iqs, -I_MAX, I_MAX); idm = np.sqrt(I_MAX ** 2 - iql ** 2); idl = np.clip(idr, -idm, idm); cnt_ilim += np.abs(idr + 1j * iqs) > I_MAX + 1e-12
            iref = idl + 1j * iql
            resid = vcmd_prev - v_dq - RF * i_dq - 1j * Xc * i_dq; ifb = np.where(pred, i_dq + Tp * (W_B / Xc) * resid, i_dq)
            err = iref - ifb
            gam_trial = gam + 0.5 * Ts * (err + err_prev)
            upi = Kpi * err + Kii * gam_trial; vcmd = upi + g_ff * vff + 1j * Xc * ifb - Rv * ifb - K_ad * ic_dq; mag = np.abs(vcmd)
            sat = mag > V_MAX; cnt_vlim += sat
            gam = np.where(sat, gam, gam_trial); err_prev = np.where(sat, 0.0, err)        # conditional integration
            upi = Kpi * err + Kii * gam; vcmd = upi + g_ff * vff + 1j * Xc * ifb - Rv * ifb - K_ad * ic_dq; mag = np.abs(vcmd)
            vsat = vcmd * np.minimum(1.0, V_MAX / np.maximum(mag, 1e-12)); vcmd_next = vsat
            vab = vsat * np.exp(1j * (theta + th_comp)); va, vb = vab.real, vab.imag
            vref_next = np.stack([va, -0.5 * va + np.sqrt(3) / 2 * vb, -0.5 * va - np.sqrt(3) / 2 * vb], 1) * V_PK * (Vdc0 / Vdc)[:, None]   # normalised with measured V_dc
            theta = theta + Ts * W_B * (1 + 0.5 * (dw + dw_prev)); dw_prev = dw
            ipeak = np.maximum(ipeak, np.hypot(ab_i[:, 0], ab_i[:, 1]))
            if rec_cmd: REC["tc"].append(t); REC["vcmd_d"].append(vsat.real.copy()); REC["vcmd_q"].append(vsat.imag.copy()); REC["id"].append(i_dq.real.copy()); REC["iq"].append(i_dq.imag.copy())
        ph = (n % nsub) / nsub; car = 1 - 4 * abs(ph - 0.5)
        vref_use = vref_old if (n % nsub) < n_fr else vref_abc
        if switching: S = (vref_use / (Vdc0 / 2) > car).astype(float); v_x = Vdc[:, None] * (S - S.mean(1, keepdims=True))
        else: v_x = np.clip(vref_use * (Vdc / Vdc0)[:, None], -Vdc[:, None] / 2, Vdc[:, None] / 2); v_x = v_x - v_x.mean(1, keepdims=True)
        e_now = Eamp[:, None] * V_PK * np.cos(W_B * (t + dt) + phg[:, None] - 2 * np.pi * np.arange(3) / 3)
        X = np.einsum("nij,npj->npi", MP, X) + BV[:, None, :] * v_x[:, :, None] + BE[:, None, :] * (e_prev + e_now)[:, :, None]   # trapezoidal step
        e_prev = e_now
        i_abc = np.einsum("ni,npi->np", CI, X); vpcc_abc = np.einsum("ni,npi->np", CV, X) + DV[:, None] * v_x + DE[:, None] * e_now
        if switching: idc_conv = (S * i_abc).sum(1)
        else: idc_conv = (v_x * i_abc).sum(1) / np.maximum(Vdc, 1.0)
        idc_lp = a_dc * idc_lp + (1 - a_dc) * idc_conv; Idc = idc_lp + Gv * (Vdc0 - Vdc)
        Vdc = Vdc + dt * (Idc - idc_conv) / Cdc
        vpcc_sum += vpcc_abc
        p = (vpcc_abc * i_abc).sum(1) / S_B; q = ((vpcc_abc[:, [1, 2, 0]] - vpcc_abc[:, [2, 0, 1]]) * i_abc).sum(1) / np.sqrt(3) / S_B
        acc_p += p; acc_q += q; acc_i2 += (i_abc ** 2).sum(1) / I_PK ** 2 * (2 / 3)
        ejw = np.exp(-1j * W_B * (t + dt)); av = vpcc_abc @ K_AB.T; ai = i_abc @ K_AB.T
        acc_v1 += (av[:, 0] + 1j * av[:, 1]) * ejw; acc_i1 += (ai[:, 0] + 1j * ai[:, 1]) * ejw
        if (n + 1) % ncyc == 0:
            V1 = acc_v1 / ncyc / V_PK; I1 = acc_i1 / ncyc / I_PK; S1 = 1.5 * V1 * np.conj(I1) * (V_PK * I_PK) / S_B
            REC["t50"].append((n + 1) * dt); REC["P1"].append(S1.real); REC["Q1"].append(S1.imag); REC["V1"].append(np.abs(V1)); REC["I1"].append(np.abs(I1)); acc_v1[:] = 0; acc_i1[:] = 0
        if (n + 1) % nrec == 0:
            REC["t"].append((n + 1) * dt); REC["P"].append(acc_p / nrec); REC["Q"].append(acc_q / nrec); REC["Irms"].append(np.sqrt(acc_i2 / nrec)); acc_p[:] = 0; acc_q[:] = 0; acc_i2[:] = 0
            REC["dw"].append(dw.copy()); REC["u"].append(u.copy()); REC["Vdc"].append(Vdc / Vdc0); REC["theta_rel"].append(np.angle(np.exp(1j * (theta - (W_B * (n + 1) * dt + phg)))))
        if not np.all(np.isfinite(i_abc)):
            alive &= np.isfinite(i_abc).all(1); X = np.nan_to_num(X); i_abc = np.nan_to_num(i_abc); Vdc = np.nan_to_num(Vdc, nan=Vdc0)
    out = {k: np.array(v) for k, v in REC.items() if v}
    out.update(alive=alive, frac_vlim=cnt_vlim / nsamp, frac_ilim=cnt_ilim / nsamp, frac_clip=cnt_clip / nsamp, peak_current=ipeak, Ts=Ts, dt=dt, id0=id0, iq0=iq0)
    return out

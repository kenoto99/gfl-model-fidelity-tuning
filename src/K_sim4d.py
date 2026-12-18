"""
Stage 4 — DISCRETE-TIME cross-validation simulator (K_sim4d).  Model-form variant of K_sim4 (continuous controller + exact transport delay):
  * the network (grid-frame current, 2 states) is integrated with RK4 at dt (default 10 us) with the converter voltage HELD (zero-order hold)
    over each sampling period Ts (PWM/modulator average model: no switching);
  * the controller is a SAMPLED-DATA controller: regular sampling at k Ts of i_g and v_pcc; the command computed at k Ts is applied at
    (k + 1) Ts (one-sample computation delay) and held for Ts  ->  total average delay 1.5 Ts (Ts = 200 us <-> the 300 us of the main model);
  * controller states advance once per sample: PLL (forward Euler), current-PI integrator with back-calculation anti-windup, SSDC
    washout / LPF / lead-lag (bilinear, Tustin), SSDC delay = round(Td / Ts) samples, PLL input filter (bilinear), predictor as K_sim4;
  * limits, clip, events (sag, phase jump, frequency step, i_d*/i_q* steps, SCR steps/ramps) as in K_sim4; same noise option (per sample).
This is a cross-validation of model form (sampled-data + ZOH vs continuous + pure delay).  It is NOT an EMT model (no switching, no
LC filter resonance) and NOT an independent published benchmark.
"""
import os, sys
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from J4_model import grid, lead_lag_vec, XF, RF, WB, TW, FC_LP, I_MAX, V_MAX
from J_common import LIM
from K3_model import design_gains, ORIG
from K_s3_model import CutS3


def simulate(runs, T, Ts=200e-6, dt=10e-6, rec_dt=2e-4, limits=True, stop_dw=0.2, persist=0.0, sigma_vq=0.0, sigma_dw=0.0, seed=0):
    N = len(runs); nsub = int(round(Ts / dt)); assert abs(nsub * dt - Ts) < 1e-12, "Ts must be a multiple of dt"
    nsamp = int(round(T / Ts)); ts = np.arange(nsamp) * Ts
    G = [design_gains(r.get("design", ORIG)) for r in runs]
    Kpi, Kii, Kpp, Kip = (np.array([g[k] for g in G]) for k in ("Kpi", "Kii", "Kpp", "Kip"))
    mcl = np.array([r.get("m_cl", 1.0) for r in runs]); mpl = np.array([r.get("m_pll", 1.0) for r in runs]); Kpi, Kii, Kpp, Kip = Kpi * mcl, Kii * mcl, Kpp * mpl, Kip * mpl
    XFP = XF * np.array([r.get("xf_plant", 1.0) for r in runs]); Rv = np.array([r.get("Rv", 0.0) for r in runs])
    pfw = np.array([2 * np.pi * r["pf"] if r.get("pf") else 0.0 for r in runs]); haspf = pfw > 0
    xr = np.array([r.get("xr", 10.0) for r in runs]); g_ff = np.array([r.get("g", r.get("ff", ("full", 1.0))[1]) for r in runs])
    pred = np.array([bool(r.get("pred", False)) for r in runs]); Tp = np.array([r.get("Tp", 300e-6) if r.get("pred", False) else 0.0 for r in runs])
    K = np.array([r.get("K", 0.0) for r in runs]); T1, T2 = lead_lag_vec(np.array([r.get("phi", 0.0) for r in runs]), wc=2 * np.pi * np.array([r.get("fll", 38.0) for r in runs]))
    Nd = np.array([max(1, int(round(r.get("Td", 1e-3) / Ts))) for r in runs])
    # time axes: a fine grid for the network (and events) and the sample grid
    tf = np.arange(nsamp * nsub + 1) * dt
    SCRf = np.array([np.interp(tf, r["scr_t"], r["scr_v"]) if "scr_v" in r else np.full(len(tf), float(r["scr"])) for r in runs]); Rgf, Xgf = grid(SCRf, xr[:, None])
    Ef = np.ones((N, len(tf)), complex); Dref = np.zeros((N, nsamp)); Qref = np.zeros((N, nsamp))
    for i, r in enumerate(runs):
        if r.get("sag"): t1, t2, dep = r["sag"]; Ef[i, (tf >= t1) & (tf < t2)] = 1 - dep
        if r.get("phase_jump"): t1, deg = r["phase_jump"]; Ef[i, tf >= t1] *= np.exp(1j * np.radians(deg))
        if r.get("freq_step"): t1, df = r["freq_step"]; Ef[i] *= np.exp(1j * 2 * np.pi * df * np.clip(tf - t1, 0, None))
        if r.get("dref"): t1, amp = r["dref"]; Dref[i, ts >= t1] = amp
        if r.get("qref"): t1, amp = r["qref"]; Qref[i, ts >= t1] = amp
    # initial state from the continuous-model equilibrium (same operating point)
    ig = np.zeros(N, complex); dl = np.zeros(N); xp = np.zeros(N); gam = np.zeros(N, complex); id0 = np.zeros(N); iq0 = np.zeros(N); vapp = np.zeros(N, complex)
    for i, r in enumerate(runs):
        c = CutS3(SCRf[i, 0], design=r.get("design", ORIG), K=0.0, Tdi=Ts, g=g_ff[i], pred=r.get("pred", False), Tp=r.get("Tp"), xr=xr[i], pf=r.get("pf"), Rv=r.get("Rv", 0.0),
                  m_cl=r.get("m_cl", 1.0), m_pll=r.get("m_pll", 1.0), xf_plant=r.get("xf_plant", 1.0), I_op=r.get("I_op", 1.0), V_ref=r.get("V_ref", 1.0), op=r.get("op", "vs"))
        x0, u0 = c.equilibrium(); ig[i] = x0[0] + 1j * x0[1]; dl[i] = x0[2]; xp[i] = x0[3]; gam[i] = x0[4] + 1j * x0[5]; id0[i], iq0[i] = c.id0, c.iq0; vapp[i] = u0[0] + 1j * u0[1]
    vnext = vapp.copy()                                   # command computed at the previous sample, applied at this sample
    # SSDC filter states (Tustin): washout y = s Tw/(1 + s Tw) x ; LPF ; lead-lag ; delay buffer
    xw = np.zeros(N); yw_prev = np.zeros(N); xlp = np.zeros(N); xll = np.zeros(N); u_in_prev = np.zeros(N); L = int(Nd.max() + 2); buf = np.zeros((N, L)); XQ = np.zeros(N); vq_prev = np.zeros(N)
    aw = (2 * TW / Ts); a_w = (aw - 1) / (aw + 1); b_w = aw / (aw + 1)                                   # washout: y[k] = a_w y[k-1] + b_w (x[k] - x[k-1])
    wl = 2 * np.pi * FC_LP; cl = (2 / Ts); a_l = (cl - wl) / (cl + wl); b_l = wl / (cl + wl)             # LPF: y[k] = a_l y[k-1] + b_l (x[k] + x[k-1])
    cT = 2 / Ts; a_ll = (cT * T2 - 1) / (cT * T2 + 1); b0 = (cT * T1 + 1) / (cT * T2 + 1); b1 = (1 - cT * T1) / (cT * T2 + 1)   # lead-lag (1+sT1)/(1+sT2)
    a_pf = (cT - pfw) / (cT + pfw); b_pf = pfw / (cT + pfw)
    rng = np.random.default_rng(seed); nvq = rng.normal(0, 1, (nsamp, N)) * sigma_vq; ndw = rng.normal(0, 1, (nsamp, N)) * sigma_dw
    alive = np.ones(N, bool); t_div = np.full(N, np.nan); over = np.zeros(N); d0 = dl.copy(); phg = np.zeros(N)
    cnt = dict(uclip=np.zeros(N), ilim=np.zeros(N), vlim=np.zeros(N)); imax = np.zeros(N); vmax = np.zeros(N)
    nrec = max(1, int(round(rec_dt / Ts))); REC = {k: [] for k in ("t", "P", "Q", "V", "dw", "u", "i", "idc", "iqc", "vc", "delta")}
    ya_prev = np.zeros(N); yl_prev = np.zeros(N); yw = np.zeros(N); yll = np.zeros(N)
    for k in range(nsamp):
        kf = k * nsub; xg, rg, E = Xgf[:, kf], Rgf[:, kf], Ef[:, kf]; Xt = XFP + xg; Rt = RF + rg; a = xg / Xt; rc = rg - a * Rt
        vapp = np.where(alive, vnext, vapp)                                   # the command computed at k-1 becomes the applied voltage at k
        # ---- sampled measurements at k Ts (the applied voltage over [k, k+1) is vapp)
        vp = a * vapp + (1 - a) * E + rc * ig; emj = np.exp(-1j * dl); vpc = vp * emj; vq = vpc.imag + nvq[k]
        vqf = np.where(haspf, a_pf * XQ + b_pf * (vq + vq_prev), vq); XQ = np.where(haspf, vqf, 0.0); vq_prev = vq
        dw = Kpp * vqf + xp; dwm = dw + ndw[k]
        yw = a_w * yw + b_w * (dwm - yw_prev); yw_prev = dwm                                       # washout
        yl = a_l * yl_prev + b_l * (yw + ya_prev); ya_prev = yw; yl_prev = yl                      # LPF
        yd = buf[np.arange(N), (k - Nd) % L]; buf[:, k % L] = yl                                   # SSDC delay (Nd samples)
        yll = a_ll * yll + b0 * yd + b1 * u_in_prev; u_in_prev = yd                                # lead-lag
        uu = -K * yll; u = np.clip(uu, -LIM, LIM)
        idr = id0 + u + Dref[:, k]; iqs = iq0 + Qref[:, k]
        if limits: iql = np.clip(iqs, -I_MAX, I_MAX); idm = np.sqrt(I_MAX ** 2 - iql ** 2); idl = np.clip(idr, -idm, idm)
        else: iql, idl = iqs, idr
        iref = idl + 1j * iql; ic = ig * emj
        ifb = np.where(pred, ic + Tp * (WB / XF) * (vapp * emj - vpc - RF * ic - 1j * XF * ic), ic)
        upi = Kpi * (iref - ifb) + Kii * gam; vcmd = upi + g_ff * vpc + 1j * XF * ifb - Rv * ifb; mag = np.abs(vcmd)
        vsat = vcmd * np.minimum(1.0, V_MAX / mag) if limits else vcmd
        gam = gam + Ts * (iref - ifb + (vsat - vcmd) / Kpi)                                          # PI integrator (forward Euler) + back-calculation
        vnext = np.where(alive, vsat / emj, vnext)                                                   # applied at the NEXT sample (computation delay)
        dl = dl + Ts * WB * dw; xp = xp + Ts * Kip * vqf                                              # PLL (forward Euler)
        cnt["uclip"] += alive & (np.abs(uu) >= LIM) & (K > 0); cnt["ilim"] += alive & (np.abs(idr + 1j * iqs) > I_MAX + 1e-12); cnt["vlim"] += alive & (mag > V_MAX)
        imax = np.maximum(imax, np.where(alive, np.abs(ig), 0)); vmax = np.maximum(vmax, np.where(alive, np.abs(vsat), 0))
        if k % nrec == 0:
            REC["t"].append(ts[k]); S = vp * np.conj(ig)
            for key, val in (("P", S.real), ("Q", S.imag), ("V", np.abs(vp)), ("dw", dw), ("u", u), ("i", np.abs(ig)), ("idc", ic.real), ("iqc", ic.imag), ("vc", np.abs(vsat)), ("delta", dl)):
                REC[key].append(np.where(alive, val, np.nan))
        # ---- network RK4 over the sampling period with vapp held
        for s in range(nsub):
            j = kf + s
            def dig(igx, jj): Xt_, Rt_ = XFP + Xgf[:, jj], RF + Rgf[:, jj]; return (WB / Xt_) * (vapp - Ef[:, jj] - Rt_ * igx - 1j * Xt_ * igx)
            k1 = dig(ig, j); k2 = dig(ig + 0.5 * dt * k1, j); k3 = dig(ig + 0.5 * dt * k2, j); k4 = dig(ig + dt * k3, j + 1)     # (j+1 within the held period: E/SCR interpolated on the fine grid)
            ig = np.where(alive, ig + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4), ig)
        over = np.where(np.abs(dw) > stop_dw, over + 1, 0)
        if k > 0: phg = phg + np.angle(Ef[:, kf] * np.conj(Ef[:, kf - nsub]))
        bad = alive & (~np.isfinite(ig) | (over * Ts > persist) | (np.abs(ig) > 5) | (np.abs(dl - d0 - phg) > 2 * np.pi))
        if bad.any(): t_div[bad] = ts[k]; alive &= ~bad; ig[bad] = 0; gam[bad] = 0
    out = {k: np.array(v) for k, v in REC.items()}
    out.update(alive=alive, t_div=t_div, frac_uclip=cnt["uclip"] / nsamp, frac_ilim=cnt["ilim"] / nsamp, frac_vlim=cnt["vlim"] / nsamp, peak_current=imax, peak_vconv=vmax, id0=id0, iq0=iq0, Ts=Ts, dt=dt)
    return out

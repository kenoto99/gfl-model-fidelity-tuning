"""
Phase M nonlinear simulator K_simM = K_sim4 (unchanged file) with the PLL-path state generalised to XQ[:, 0:4] =
[first-order v_q filter (pf), notch n1, notch n2, PLL-lead state], so that the Phase-M SSDC-free options of M_model.CutM
(notch=(f_N, zeta_z), plead=(phi_P, f_P)) can be simulated.  Initial state = exact equilibrium of the same CutM configuration.
With no notch/plead the update equations are those of K_sim4 (checked in M4_validate.py: identical P(t) to 1e-12).
Original K_sim4 docstring follows.
Phase K STAGE 4 time-domain simulator (K_sim4): K_sim3 (unchanged file) extended with
  * grid-frequency step / ramp events  freq_step=(t1, df_Hz) [E phase ramps at 2*pi*df from t1], freq_ramp=(t1, t2, df_Hz) [linear ROCOF]
  * i_q* reference step  qref=(t1, amp)
  * PCC-voltage measurement gain error step  vmeas=(t1, err): from t1 the controller sees (1+err) v_pcc in the PLL, feed-forward and predictor
    (applied as an event so that the run still starts from the exact equilibrium)
  * SCR-scheduled SSDC gain (architecture G): K(t) = clip(K0 + K1 (1/SCR_est - 1/2), 0, K_MAX) with SCR_est(t) = SCR(t - T_rep) (1 + scr_err),
    optional rate limit dK/dt <= K_rate (1/s); K0/K1 given as sched=(K0, K1), T_rep, scr_err, K_rate
  * the PLL angle delta is recorded; the SSDC output clip flag and the per-step K are recorded
  * loss-of-synchronism test: |delta - delta0 - theta_g(t)| > 2 pi with theta_g the unwrapped grid-voltage phase (K_sim3 used |delta - delta0|,
    which misclassifies a sustained grid-frequency offset as divergence; corrected 2026-10-09 after the first K4.3 battery, see K4_3 report)
With none of the new options the results are bit-identical to K_sim3 (checked in K4_1_specs.py).
--- K_sim3 description ---
Phase K STAGE 3 time-domain simulator (K_sim3): K_sim (unchanged file) extended with the Stage-3 options of K_s3_model.CutS3:
continuous FF gain g, PLL input filter pf, virtual-resistance active damping Rv, predictor, implementation-vs-design uncertainty
(m_cl, m_pll, xf_plant), operating-point override (I_op, V_ref, 'upf'), grid-voltage phase jumps, and seeded measurement noise
(sigma_vq on the PLL input v_q, sigma_dw on the SSDC input).  Initial state = exact equilibrium of the same CutS3 configuration.
--- original K_sim description ---
Phase K time-domain simulator: J4 vectorised fixed-step RK4 with EXACT delay buffers (J4_model.simulate), generalised to the K3/K4 options:
per-run inner-control design (current PI, PLL), PCC-voltage feed-forward architecture (full with gain g / first-order filtered / off),
residual angle rotation of the delayed voltage, first-order current predictor, SSDC lead-lag centre, and an i_d* reference step.
Plant, limits (|i*| <= 1.1 pu reactive priority; |v_cmd| <= 1.25 pu with back-calculation anti-windup), delay buffers, divergence rules and
SSDC structure are those of J4 (voltage-support operating point, no AC-voltage loop = variant M3).
Predictor: first-order derivative extrapolation in the control frame (frame-rotation term over the horizon omitted, ideal filter model).
Initial state: the exact steady state of the same configuration (K3_model.CutK.equilibrium), so every run starts in equilibrium.
"""
import os, sys
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from J4_model import grid, lead_lag_vec, XF, RF, WB, TW, FC_LP, I_MAX, V_MAX
from J_common import LIM
from K3_model import design_gains, ORIG
from K_s3_model import CutS3
from M_model import CutM, ZETA_P


def simulate(runs, T, dt=25e-6, rec_dt=2e-4, limits=True, stop_dw=0.2, persist=0.0, sigma_vq=0.0, sigma_dw=0.0, seed=0):
    """runs: dict(scr or scr_t/scr_v, design, ff, rot, pred, Tp, Tdi, Td, K, phi, fll, sag=(t1,t2,depth)|None, dref=(t, amp)|None, xr)."""
    N = len(runs); ns = int(round(T / dt)); th = np.arange(2 * ns + 1) * dt / 2; tk = np.arange(ns) * dt
    G = [design_gains(r.get("design", ORIG)) for r in runs]
    Kpi, Kii, Kpp, Kip = (np.array([g[k] for g in G]) for k in ("Kpi", "Kii", "Kpp", "Kip"))
    mcl = np.array([r.get("m_cl", 1.0) for r in runs]); mpl = np.array([r.get("m_pll", 1.0) for r in runs])
    Kpi, Kii, Kpp, Kip = Kpi * mcl, Kii * mcl, Kpp * mpl, Kip * mpl
    XFP = XF * np.array([r.get("xf_plant", 1.0) for r in runs]); Rv = np.array([r.get("Rv", 0.0) for r in runs])
    pfw = np.array([2 * np.pi * r["pf"] if r.get("pf") else 0.0 for r in runs]); haspf = pfw > 0
    hasN = np.array([bool(r.get("notch")) for r in runs]); wN = np.array([2 * np.pi * r["notch"][0] if r.get("notch") else 1.0 for r in runs])
    zN = np.array([r["notch"][1] if r.get("notch") else ZETA_P for r in runs]); hasL = np.array([bool(r.get("plead")) for r in runs])
    TP1, TP2 = lead_lag_vec(np.array([r["plead"][0] if r.get("plead") else 0.0 for r in runs]), wc=2 * np.pi * np.array([r["plead"][1] if r.get("plead") else 10.0 for r in runs]))
    RP = TP1 / TP2
    xr = np.array([r.get("xr", 10.0) for r in runs])
    SCR = np.array([np.interp(th, r["scr_t"], r["scr_v"]) if "scr_v" in r else np.full(len(th), float(r["scr"])) for r in runs])
    Rg, Xg = grid(SCR, xr[:, None])
    Eh = np.ones((N, 2 * ns + 1), complex); Dref = np.zeros((N, 2 * ns + 1)); Qref = np.zeros((N, 2 * ns + 1)); Vme = np.ones((N, 2 * ns + 1))
    for i, r in enumerate(runs):
        if r.get("sag"): t1, t2, dep = r["sag"]; Eh[i, (th >= t1) & (th < t2)] = 1 - dep
        if r.get("vrec"):   # Phase-L addition (L4): sag to 1-dep on [t1,t2), then LINEAR voltage recovery to 1.0 reached at t3 (existing keys unaffected)
            t1, t2, dep, t3 = r["vrec"]; Eh[i, (th >= t1) & (th < t2)] = 1 - dep; m = (th >= t2) & (th < t3); Eh[i, m] = 1 - dep + dep * (th[m] - t2) / (t3 - t2)
        if r.get("phase_jump"): t1, deg = r["phase_jump"]; Eh[i, th >= t1] *= np.exp(1j * np.radians(deg))
        if r.get("dref"): t1, amp = r["dref"]; Dref[i, th >= t1] = amp
        if r.get("qref"): t1, amp = r["qref"]; Qref[i, th >= t1] = amp
        if r.get("vmeas"): t1, err = r["vmeas"]; Vme[i, th >= t1] = 1 + err
        if r.get("freq_step"): t1, df = r["freq_step"]; Eh[i] *= np.exp(1j * 2 * np.pi * df * np.clip(th - t1, 0, None))
        if r.get("freq_ramp"): t1, t2, df = r["freq_ramp"]; tt = np.clip(th - t1, 0, t2 - t1); Eh[i] *= np.exp(1j * 2 * np.pi * df * (tt ** 2 / (2 * (t2 - t1)) + np.clip(th - t2, 0, None)))
    K = np.array([r.get("K", 0.0) for r in runs])
    sched = np.array([bool(r.get("sched")) for r in runs]); K0s = np.array([r["sched"][0] if r.get("sched") else 0.0 for r in runs])
    K1s = np.array([r["sched"][1] if r.get("sched") else 0.0 for r in runs]); Trep = np.array([r.get("T_rep", 0.0) for r in runs])
    serr = 1.0 + np.array([r.get("scr_err", 0.0) for r in runs]); Krate = np.array([r.get("K_rate", np.inf) for r in runs])
    def Ksched(k_half):
        """scheduled gain at half-step index k_half from the (reported, delayed, erroneous) SCR estimate"""
        ih = np.clip(k_half - np.round(2 * Trep / dt).astype(int), 0, None); se = SCR[np.arange(N), ih] * serr
        return np.where(sched, np.clip(K0s + K1s * (1.0 / se - 0.5), 0.0, 3.0), K)
    Kcur = Ksched(0).copy()
    T1, T2 = lead_lag_vec(np.array([r.get("phi", 0.0) for r in runs]), wc=2 * np.pi * np.array([r.get("fll", 38.0) for r in runs]))
    R12 = T1 / T2
    for r in runs: r.setdefault("ff", ("full", r.get("g", 1.0)))
    ffm = np.array([{"full": 0, "filtered": 1, "off": 2}[r.get("ff", ("full", 1.0))[0]] for r in runs])
    ffg = np.array([r.get("ff", ("full", 1.0))[1] if r.get("ff", ("full", 1.0))[0] == "full" else 0.0 for r in runs])
    wf = np.array([2 * np.pi * r["ff"][1] if r.get("ff", ("full",))[0] == "filtered" else 1.0 for r in runs])
    rot = np.exp(1j * np.array([r.get("rot", 0.0) for r in runs])); pred = np.array([bool(r.get("pred", False)) for r in runs])
    Tp = np.array([r.get("Tp", r["Tdi"]) if r.get("pred", False) else 0.0 for r in runs])
    for r in runs:
        if r["Tdi"] < dt or r["Td"] < dt: raise ValueError("K_sim needs delays >= dt (a zero delay would silently become one step); use the linear model for zero delay")
    Ni = np.array([max(1, int(round(r["Tdi"] / dt))) for r in runs]); Ns = np.array([max(1, int(round(r["Td"] / dt))) for r in runs])
    for r, a, b in zip(runs, Ni, Ns):
        assert abs(a * dt - max(r["Tdi"], dt)) < 1e-12 and abs(b * dt - max(r["Td"], dt)) < 1e-12, "delays must be multiples of dt"
    L = int(max(Ni.max(), Ns.max()) + 2); rows = np.arange(N)
    X = np.zeros((N, 6)); Cs = np.zeros((N, 3)); VF = np.zeros(N, complex); id0 = np.zeros(N); iq0 = np.zeros(N); v0 = np.zeros(N, complex)
    XQ = np.zeros((N, 4))
    assert all(r["ff"][0] == "full" for r in runs), "K_sim3 supports full FF with gain g (filtered FF: use K_sim)"
    for i, r in enumerate(runs):
        c = CutM(SCR[i, 0], notch=r.get("notch"), plead=r.get("plead"), design=r.get("design", ORIG), K=0.0, Tdi=r["Tdi"], g=r["ff"][1], rot=r.get("rot", 0.0), pred=r.get("pred", False),
                  Tp=r.get("Tp"), xr=xr[i], pf=r.get("pf"), Rv=r.get("Rv", 0.0), m_cl=r.get("m_cl", 1.0), m_pll=r.get("m_pll", 1.0),
                  xf_plant=r.get("xf_plant", 1.0), I_op=r.get("I_op", 1.0), V_ref=r.get("V_ref", 1.0), op=r.get("op", "vs")); x0, u0 = c.equilibrium()
        X[i] = x0[:6]; id0[i], iq0[i] = c.id0, c.iq0; v0[i] = u0[0] + 1j * u0[1]
        if r.get("pf"): XQ[i, 0] = x0[9]
        if r.get("notch"): XQ[i, 1:3] = x0[c.i_n:c.i_n + 2]
        if r.get("plead"): XQ[i, 3] = x0[c.i_l]
    rng = np.random.default_rng(seed); nvq = rng.normal(0, 1, (ns, N)) * sigma_vq; ndw = rng.normal(0, 1, (ns, N)) * sigma_dw
    d0 = X[:, 2].copy(); Hv = np.repeat(v0[:, None], L, axis=1); Hf = np.zeros((N, L)); phg = np.zeros(N)     # phg: unwrapped grid-voltage phase (loss-of-synchronism test is relative to it)
    alive = np.ones(N, bool); t_div = np.full(N, np.nan); over = np.zeros(N)
    nrec = int(round(rec_dt / dt)); REC = {k: [] for k in ("t", "P", "Q", "V", "dw", "u", "i", "idc", "iqc", "vc", "delta", "Kt")}
    cnt = dict(uclip=np.zeros(N), ilim=np.zeros(N), vlim=np.zeros(N)); imax = np.zeros(N); vmax = np.zeros(N)

    def stage(X, Cs, VF, vact, yd, ih, k, first=False, XQ=None, Kc=None):
        ig = X[:, 0] + 1j * X[:, 1]; dl = X[:, 2]; xp = X[:, 3]; gam = X[:, 4] + 1j * X[:, 5]
        xg, rg, E = Xg[:, ih], Rg[:, ih], Eh[:, ih]; Xt = XFP + xg; Rt = RF + rg; a = xg / Xt; rc = rg - a * Rt
        vp = a * vact + (1 - a) * E + rc * ig; emj = np.exp(-1j * dl); vpc = Vme[:, ih] * vp * emj; vq = vpc.imag + nvq[k]
        e1 = np.where(haspf, XQ[:, 0], vq); d0 = np.where(haspf, pfw * (vq - XQ[:, 0]), 0.0)
        n1, n2 = XQ[:, 1], XQ[:, 2]; d1 = np.where(hasN, n2, 0.0); d2 = np.where(hasN, -wN * wN * n1 - 2 * ZETA_P * wN * n2 + e1, 0.0)
        e2 = np.where(hasN, e1 + 2 * (zN - ZETA_P) * wN * n2, e1)
        d3 = np.where(hasL, (e2 - XQ[:, 3]) / TP2, 0.0); vqf = np.where(hasL, RP * e2 + (1 - RP) * XQ[:, 3], e2)
        dw = Kpp * vqf + xp; dXQ = np.stack([d0, d1, d2, d3], 1)
        xw, xf, xl = Cs[:, 0], Cs[:, 1], Cs[:, 2]; dwm = dw + ndw[k]; yw = dwm - xw
        yl = R12 * yd + (1 - R12) * xl; uu = -Kc * yl; u = np.clip(uu, -LIM, LIM)
        idr = id0 + u + Dref[:, ih]; iqs = iq0 + Qref[:, ih]
        if limits:
            iql = np.clip(iqs, -I_MAX, I_MAX); idm = np.sqrt(I_MAX ** 2 - iql ** 2); idl = np.clip(idr, -idm, idm)
        else: iql, idl = iqs, idr
        iref = idl + 1j * iql; ic = ig * emj
        ifb = np.where(pred, ic + Tp * (WB / XF) * (vact * emj - vpc - RF * ic - 1j * XF * ic), ic)
        vff = np.where(ffm == 0, ffg * vpc, np.where(ffm == 1, VF, 0.0))
        upi = Kpi * (iref - ifb) + Kii * gam; vcmd = upi + vff + 1j * XF * ifb - Rv * ifb; mag = np.abs(vcmd)
        vsat = vcmd * np.minimum(1.0, V_MAX / mag) if limits else vcmd
        dgam = iref - ifb + (vsat - vcmd) / Kpi
        dig = (WB / Xt) * (vact - E - Rt * ig - 1j * Xt * ig)
        dVF = np.where(ffm == 1, wf * (vpc - VF), 0.0)
        dX = np.stack([dig.real, dig.imag, WB * dw, Kip * vqf, dgam.real, dgam.imag], 1)
        dC = np.stack([(dwm - xw) / TW, (yw - xf) * (2 * np.pi * FC_LP), (yd - xl) / T2], 1)
        m = alive[:, None]; dX = dX * m; dC = dC * m; dVF = dVF * alive; dXQ = dXQ * alive[:, None]
        if not first: return dX, dC, dVF, dXQ
        info = dict(vsat_g=vsat / emj * rot, u=u, uu=uu, dw=dw, P=(vp * np.conj(ig)).real, Q=(vp * np.conj(ig)).imag, V=np.abs(vp), i=np.abs(ig),
                    idc=ic.real, iqc=ic.imag, vc=np.abs(vsat), ilim=np.abs(idr + 1j * iqs) > I_MAX + 1e-12, vlim=mag > V_MAX)
        return dX, dC, dVF, dXQ, info

    for k in range(ns):
        Hf[:, k % L] = Cs[:, 1]
        vA = Hv[rows, (k - Ni) % L]; fA = Hf[rows, (k - Ns) % L]
        Kt = Ksched(2 * k); Kcur = np.where(sched, Kcur + np.clip(Kt - Kcur, -Krate * dt, Krate * dt), K)
        d1X, d1C, d1V, d1Q, inf = stage(X, Cs, VF, vA, fA, 2 * k, k, first=True, XQ=XQ, Kc=Kcur)
        Hv[:, k % L] = np.where(alive, inf["vsat_g"], Hv[:, (k - 1) % L])
        vB = Hv[rows, (k - Ni + 1) % L]; fB = Hf[rows, (k - Ns + 1) % L]; vM, fM = 0.5 * (vA + vB), 0.5 * (fA + fB)
        cnt["uclip"] += alive & (np.abs(inf["uu"]) >= LIM) & (Kcur > 0); cnt["ilim"] += alive & inf["ilim"]; cnt["vlim"] += alive & inf["vlim"]
        imax = np.maximum(imax, np.where(alive, inf["i"], 0)); vmax = np.maximum(vmax, np.where(alive, inf["vc"], 0))
        if k % nrec == 0:
            REC["t"].append(tk[k]); REC.setdefault("uclip_flag", []).append(alive & (np.abs(inf["uu"]) >= LIM) & (Kcur > 0))
            for key in ("P", "Q", "V", "dw", "u", "i", "idc", "iqc", "vc"): REC[key].append(np.where(alive, inf[key], np.nan))
            REC["delta"].append(np.where(alive, X[:, 2], np.nan)); REC["Kt"].append(Kcur.copy())
        h = dt
        d2X, d2C, d2V, d2Q = stage(X + 0.5 * h * d1X, Cs + 0.5 * h * d1C, VF + 0.5 * h * d1V, vM, fM, 2 * k + 1, k, XQ=XQ + 0.5 * h * d1Q, Kc=Kcur)
        d3X, d3C, d3V, d3Q = stage(X + 0.5 * h * d2X, Cs + 0.5 * h * d2C, VF + 0.5 * h * d2V, vM, fM, 2 * k + 1, k, XQ=XQ + 0.5 * h * d2Q, Kc=Kcur)
        d4X, d4C, d4V, d4Q = stage(X + h * d3X, Cs + h * d3C, VF + h * d3V, vB, fB, 2 * k + 2, k, XQ=XQ + h * d3Q, Kc=Kcur)
        X = X + h / 6 * (d1X + 2 * d2X + 2 * d3X + d4X); Cs = Cs + h / 6 * (d1C + 2 * d2C + 2 * d3C + d4C); VF = VF + h / 6 * (d1V + 2 * d2V + 2 * d3V + d4V)
        XQ = XQ + h / 6 * (d1Q + 2 * d2Q + 2 * d3Q + d4Q)
        over = np.where(np.abs(inf["dw"]) > stop_dw, over + 1, 0)
        if k > 0: phg = phg + np.angle(Eh[:, 2 * k] * np.conj(Eh[:, 2 * k - 2]))
        bad = alive & (~np.isfinite(X).all(1) | (over * dt > persist) | (np.hypot(X[:, 0], X[:, 1]) > 5) | (np.abs(X[:, 2] - d0 - phg) > 2 * np.pi))
        if bad.any():
            t_div[bad] = tk[k]; alive &= ~bad; X[bad] = np.nan_to_num(X[bad]); Cs[bad] = np.nan_to_num(Cs[bad]); VF[bad] = 0; XQ[bad] = 0
    out = {k: np.array(v) for k, v in REC.items()}
    out.update(alive=alive, t_div=t_div, frac_uclip=cnt["uclip"] / ns, frac_ilim=cnt["ilim"] / ns, frac_vlim=cnt["vlim"] / ns,
               peak_current=imax, peak_vconv=vmax, id0=id0, iq0=iq0, dt=dt)
    return out

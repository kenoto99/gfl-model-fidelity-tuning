"""
Phase J4 — extended physical model of the grid-following BESS converter (builds on, does not modify, vsc_model.py).

Additions relative to the Phase A model (J1 issues addressed: operating point, inner delay, limits):
  op = 'upf'  : Phase A operating point (i_d* = 1, i_q* = 0)                                     [as Phases A-J2]
  op = 'vs'   : voltage-support operating point: |i*| = I_OP = 1.0 pu and i_q* chosen so |V_pcc| = 1 (P curtailed)   [J4]
  Tdi         : inner current-loop computation + PWM delay (1.5 Ts, Ts = 200 us -> 300 us) on the converter voltage,
                applied in the grid dq frame, i.e. v_act^g(t) = v_cmd^g(t - Tdi): ideal angle compensation at NOMINAL frequency.
                Linear model: Pade order ni per dq component.  Time domain: exact delay buffer.
  vloop       : slow AC-voltage integral loop on i_q* (crossover ~1 Hz at SCR 1.25), with clamping anti-windup
  limits      : current-reference magnitude limit I_MAX = 1.1 pu with reactive priority; converter-voltage magnitude limit V_MAX = 1.25 pu
                with back-calculation anti-windup on the current-PI integrators (Tt = Kpi/Kii).  (Values ASSUMED, typical.)
  SCR(t)      : time-varying Thevenin impedance (X/R fixed); the filter+grid current is the continuous state (ASSUMED: a change of
                grid impedance does not cause a current jump).
SSDC: washout(0.5 s) -> LPF(200 Hz) -> delay Td -> lead-lag(phi at 38 Hz) -> gain K -> clip +/-0.10 pu -> added to i_d*.
Measurement noise (ASSUMED white, sigma pu, zero-order held at the integration step) is added to dw_PLL at the SSDC input only.

Model variants used in J4:  M0 = ('upf', Tdi=0)   M1 = ('vs', 0)   M2 = ('upf', 300 us)   M3 = ('vs', 300 us)   M4 = M3 + vloop
"""
import os, sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
import numpy as np
from scipy.optimize import fsolve, brentq
from scipy.signal import tf2ss
from vsc_model import DEFAULTS
from J_common import pade_coeffs, LIM

F0 = 50.0; WB = 2 * np.pi * F0
XF, RF = DEFAULTS["Xf"], DEFAULTS["Rf"]
I_OP, I_MAX, V_MAX, V_REF = 1.0, 1.1, 1.25, 1.0
TDI_NOM = 300e-6
KV = 2 * np.pi * 1.0 / (0.8 * 10 / np.sqrt(101))          # integral gain of the AC-voltage loop: crossover 1 Hz at SCR 1.25 (Xg ~ 0.796)
TW, FC_LP = 0.5, 200.0
WC_LL = 2 * np.pi * 38.0
VARIANTS = {"M0": dict(op="upf", Tdi=0.0, vloop=False), "M1": dict(op="vs", Tdi=0.0, vloop=False),
            "M2": dict(op="upf", Tdi=TDI_NOM, vloop=False), "M3": dict(op="vs", Tdi=TDI_NOM, vloop=False),
            "M4": dict(op="vs", Tdi=TDI_NOM, vloop=True)}


def gains(wn=1.0, ac=1.0):
    Lf = XF / WB; alpha = DEFAULTS["alpha_c"] * ac; Kpi = alpha * Lf; Kii = Kpi * DEFAULTS["wz_c"]
    wpll = DEFAULTS["wn_pll"] * wn; z = DEFAULTS["zeta_pll"]
    return dict(Kpi=Kpi, Kii=Kii, Kpp=2 * z * wpll / WB, Kip=wpll ** 2 / WB)


def grid(scr, xr):
    Zg = 1.0 / np.asarray(scr, dtype=float); s = np.sqrt(1 + xr ** 2)
    return Zg / s, Zg * xr / s           # Rg, Xg


def lead_lag_vec(phi_deg, wc=WC_LL):
    """Vectorised tracking.lead_lag: returns (T1, T2)."""
    phi = np.radians(np.asarray(phi_deg, dtype=float)); sa = np.sin(np.abs(phi))
    a = (1 + sa) / (1 - sa); T = 1 / (wc * np.sqrt(a))
    T1 = np.where(phi > 0, a * T, T); T2 = np.where(phi > 0, T, a * T)
    return T1, T2


def pade_ss(n, Td):
    """Well-conditioned realisation: realise the Pade approximant for Td = 1 and time-scale (A/Td, B/Td, C, D).
    (A direct tf2ss at Td ~ 1e-4 s gives entries ~Td^-n and a useless finite-difference Jacobian.)"""
    nu, de = pade_coeffs(n, 1.0); A, B, C, D = tf2ss(nu, de)
    return A / Td, B[:, 0] / Td, C[0], float(D[0, 0])


# ================================================================================================ linear (Pade) model
class Ext:
    """Extended plant for modal analysis.  States: [igd, igq, delta, x_pll, gam_d, gam_q, (x_v), (pade_re[ni]), (pade_im[ni])].
    Inputs w = [delta_id_ref, delta_iq_ref, E].  Outputs y = [dw, |V|, P, Q].  Limits are NOT in the linear model (checked inactive)."""
    def __init__(self, scr, wn=1.0, xr=10.0, ac=1.0, op="vs", Tdi=TDI_NOM, ni=5, vloop=False, id0=None, iq0=None):
        self.scr, self.xr, self.op, self.Tdi, self.ni, self.vloop = scr, xr, op, Tdi, (ni if Tdi > 0 else 0), vloop
        self.g = gains(wn, ac); self.Rg, self.Xg = grid(scr, xr)
        if self.ni: self.Ad, self.bd, self.cd, self.dd = pade_ss(ni, Tdi)
        if id0 is None:
            if op == "upf": id0, iq0 = 1.0, 0.0
            else: id0, iq0 = vs_point(scr, xr, wn, ac)
        self.id0, self.iq0 = id0, iq0
        self.nx = 6 + int(vloop) + 2 * self.ni

    def core(self, x, w):
        g = self.g; ig = x[0] + 1j * x[1]; dl = x[2]; xp = x[3]; gam = x[4] + 1j * x[5]; k = 6
        if self.vloop: iqs = x[6] + w[1]; k = 7
        else: iqs = self.iq0 + w[1]
        E = w[2]; iref = (self.id0 + w[0]) + 1j * iqs
        Xt, Rt = XF + self.Xg, RF + self.Rg; a = self.Xg / Xt; rc = self.Rg - a * Rt
        ejd = np.exp(1j * dl); ic = ig / ejd
        upi = g["Kpi"] * (iref - ic) + g["Kii"] * gam
        if self.ni:
            xd = x[k:k + self.ni] + 1j * x[k + self.ni:k + 2 * self.ni]
            kk = ejd * (upi + 1j * XF * ic) + (1 - a) * E + rc * ig
            vact = (self.cd @ xd + self.dd * kk) / (1 - self.dd * a)
            vp = a * vact + (1 - a) * E + rc * ig
            vcmd = kk + a * vact
            dxd = self.Ad @ xd + self.bd * vcmd
        else:
            vact_c = (upi + (1 - a) * E / ejd + (rc + 1j * XF) * ic) / (1 - a); vact = ejd * vact_c
            vp = a * vact + (1 - a) * E + rc * ig; vcmd = vact; dxd = None
        vq = (vp / ejd).imag; dw = g["Kpp"] * vq + xp
        dig = (WB / Xt) * (vact - E - Rt * ig - 1j * Xt * ig); dgam = iref - ic
        f = [dig.real, dig.imag, WB * dw, g["Kip"] * vq, dgam.real, dgam.imag]
        if self.vloop: f.append(-KV * (V_REF - abs(vp)))
        if self.ni: f += list(dxd.real) + list(dxd.imag)
        S = vp * np.conj(ig)
        return np.array(f, dtype=float), np.array([dw, abs(vp), S.real, S.imag]), dict(vcmd=vcmd, vact=vact, vp=vp, iref=iref)

    def equilibrium(self):
        """No-delay closed form first, then delay states from the steady-state of the Pade filter; polished by fsolve."""
        base = Ext(self.scr, 1.0, self.xr, 1.0, self.op, 0.0, 0, False, self.id0, self.iq0); base.g = self.g
        w0 = np.array([0.0, 0.0, 1.0])
        best = None
        for d0 in (0.3, 0.6, 1.0, 0.1, 1.3):
            s, info, ier, msg = fsolve(lambda x: base.core(x, w0)[0], np.array([self.id0, self.iq0, d0, 0, 0, 0]), xtol=1e-14, full_output=True)
            r = np.linalg.norm(base.core(s, w0)[0])
            if r < 1e-10: best = s; break
        if best is None: raise RuntimeError("J4 equilibrium failed")
        x = list(best)
        if self.vloop: x.append(self.iq0)
        if self.ni:
            v = base.core(best, w0)[2]["vact"]; xs = -np.linalg.solve(self.Ad, self.bd) * v
            x += list(xs.real) + list(xs.imag)
        x = np.array(x)
        s = fsolve(lambda z: self.core(z, w0)[0], x, xtol=1e-14)
        if np.linalg.norm(self.core(s, w0)[0]) > 1e-9: raise RuntimeError("J4 equilibrium (delay) failed")
        return s, w0

    def linearise(self, rel=1e-7):
        x0, w0 = self.equilibrium(); n = len(x0)
        def J(fun, z0):
            f0 = fun(z0); M = np.zeros((len(f0), len(z0)))
            for k in range(len(z0)):
                h = rel * max(1.0, abs(z0[k])); zp, zm = z0.copy(), z0.copy(); zp[k] += h; zm[k] -= h
                M[:, k] = (fun(zp) - fun(zm)) / (2 * h)
            return M
        A = J(lambda x: self.core(x, w0)[0], x0); B = J(lambda w: self.core(x0, w)[0], w0)
        C = J(lambda x: self.core(x, w0)[1], x0); D = J(lambda w: self.core(x0, w)[1], w0)
        aux = self.core(x0, w0)[2]
        self.limits_inactive = dict(iref=abs(aux["iref"]), vcmd=abs(aux["vcmd"]), ok=bool(abs(aux["iref"]) < I_MAX and abs(aux["vcmd"]) < V_MAX))
        return (A, B, C, D), x0


_VS = {}
def vs_point(scr, xr=10.0, wn=1.0, ac=1.0):
    """i_q* such that |V_pcc| = 1 with |i*| = I_OP (i_d* = sqrt(I_OP^2 - i_q*^2)); independent of controller gains at steady state."""
    key = (round(float(scr), 6), round(xr, 6))
    if key in _VS: return _VS[key]
    def f(iq):
        e = Ext(scr, 1.0, xr, 1.0, "upf", 0.0, 0, False, np.sqrt(I_OP ** 2 - iq ** 2), iq)
        x0, w0 = e.equilibrium(); return e.core(x0, w0)[1][1] - V_REF
    iq = brentq(f, -0.95, 0.95, xtol=1e-12)
    _VS[key] = (float(np.sqrt(I_OP ** 2 - iq ** 2)), float(iq)); return _VS[key]


def vs_iq_given_id(scr, xr, id0):
    """Steady state reached by the AC-voltage loop (M4) after an SCR change with i_d* fixed at id0: i_q* such that |V_pcc| = 1."""
    def f(iq):
        e = Ext(scr, 1.0, xr, 1.0, "upf", 0.0, 0, False, id0, iq); x0, w0 = e.equilibrium(); return e.core(x0, w0)[1][1] - V_REF
    return float(brentq(f, -1.5, 0.95, xtol=1e-12))


_PLX = {}
def ext_plant(scr, wn=1.0, xr=10.0, ac=1.0, variant="M3", ni=5):
    key = (round(scr, 6), wn, xr, ac, variant, ni)
    if key not in _PLX:
        v = VARIANTS[variant]; e = Ext(scr, wn, xr, ac, v["op"], v["Tdi"], ni, v["vloop"])
        pl, x0 = e.linearise(); _PLX[key] = (pl, dict(id0=e.id0, iq0=e.iq0, limits=e.limits_inactive))
    return _PLX[key]


# ================================================================================================ time domain, exact delays
def simulate(runs, T, dt=25e-6, rec_dt=5e-4, noise=None, stop_dw=0.2, limits=True, persist=0.0):
    """Vectorised fixed-step RK4 over a batch of runs with EXACT delay buffers (inner converter delay and SSDC delay).
    Each run: dict(wn, xr, ac, Tdi, Td, op_scr (SCR used for the initial operating point), op, vloop, scr_t, scr_v (piecewise-linear SCR(t)),
                   sag=(t1, t2, depth) or None, K (array per step or scalar), phi (array per step or scalar), ssdc (bool))
    Delayed signals are linearly interpolated between stored step-boundary samples (2nd order); delays must be >= dt.
    noise: array (nsteps,) added to dw at the SSDC input (same sequence for all runs: matched conditions) or None.
    Returns dict of recorded arrays and per-run summary counters."""
    N = len(runs); ns = int(round(T / dt)); th = np.arange(2 * ns + 1) * dt / 2; tk = np.arange(ns) * dt
    G = [gains(r["wn"], r["ac"]) for r in runs]
    Kpi = np.array([g["Kpi"] for g in G]); Kii = np.array([g["Kii"] for g in G]); Kpp = np.array([g["Kpp"] for g in G]); Kip = np.array([g["Kip"] for g in G])
    xr = np.array([r["xr"] for r in runs])
    SCR = np.array([np.interp(th, r["scr_t"], r["scr_v"]) for r in runs])
    Rg, Xg = grid(SCR, xr[:, None])
    Eh = np.ones((N, 2 * ns + 1))
    for i, r in enumerate(runs):
        if r.get("sag"): t1, t2, dep = r["sag"]; Eh[i, (th >= t1) & (th < t2)] = 1 - dep
    def per_step(v): v = np.asarray(v, dtype=float); return np.broadcast_to(v, (ns,)) if v.ndim == 0 else v[:ns]
    Karr = np.array([per_step(r["K"]) * (1.0 if r.get("ssdc", True) else 0.0) for r in runs])
    PHI = np.array([per_step(r["phi"]) for r in runs]); T1, T2 = lead_lag_vec(PHI); R12 = T1 / T2
    Ni = np.array([max(1, int(round(r["Tdi"] / dt))) for r in runs]); Ns = np.array([max(1, int(round(r["Td"] / dt))) for r in runs])
    for r, a, b in zip(runs, Ni, Ns):
        assert abs(a * dt - max(r["Tdi"], dt)) < 1e-12 and abs(b * dt - max(r["Td"], dt)) < 1e-12, "delays must be multiples of dt"
    L = int(max(Ni.max(), Ns.max()) + 2); rows = np.arange(N)
    vloop = np.array([bool(r["vloop"]) for r in runs])
    # initial operating point (no-delay equilibrium at the initial SCR; identical steady state with delay)
    X = np.zeros((N, 7)); id0 = np.zeros(N); iq0 = np.zeros(N); v0 = np.zeros(N, complex)
    for i, r in enumerate(runs):
        e = Ext(r["scr_v"][0], r["wn"], r["xr"], r["ac"], r["op"], 0.0, 0, False); x0, w0 = e.equilibrium()
        X[i, :6] = x0; X[i, 6] = e.iq0; id0[i], iq0[i] = e.id0, e.iq0; v0[i] = e.core(x0, w0)[2]["vact"]
    d0 = X[:, 2].copy()
    Cs = np.zeros((N, 3)); Hv = np.repeat(v0[:, None], L, axis=1); Hf = np.zeros((N, L))
    nz = np.zeros(ns) if noise is None else np.asarray(noise)[:ns]
    alive = np.ones(N, bool); t_div = np.full(N, np.nan); over = np.zeros(N)
    nrec = int(round(rec_dt / dt)); REC = {k: [] for k in ("t", "P", "Q", "V", "dw", "u", "i", "id", "iq", "scr", "K", "phi")}
    cnt = dict(uclip=np.zeros(N), ilim=np.zeros(N), vlim=np.zeros(N)); jump = np.zeros(N)
    imax_seen = np.zeros(N)

    def stage(X, Cs, vact, yd, ih, k, first=False):
        ig = X[:, 0] + 1j * X[:, 1]; dl = X[:, 2]; xp = X[:, 3]; gam = X[:, 4] + 1j * X[:, 5]; xv = X[:, 6]
        xg, rg, E = Xg[:, ih], Rg[:, ih], Eh[:, ih]; Xt = XF + xg; Rt = RF + rg; a = xg / Xt; rc = rg - a * Rt
        vp = a * vact + (1 - a) * E + rc * ig; emj = np.exp(-1j * dl); vpc = vp * emj; vq = vpc.imag
        dw = Kpp * vq + xp; dwm = dw + nz[k]
        xw, xf, xl = Cs[:, 0], Cs[:, 1], Cs[:, 2]; yw = dwm - xw
        yl = R12[:, k] * yd + (1 - R12[:, k]) * xl; uu = -Karr[:, k] * yl; u = np.clip(uu, -LIM, LIM)
        iqs = np.where(vloop, xv, iq0); idr = id0 + u
        if limits:
            iql = np.clip(iqs, -I_MAX, I_MAX); idm = np.sqrt(I_MAX ** 2 - iql ** 2); idl = np.clip(idr, -idm, idm)
        else: iql, idl = iqs, idr
        iref = idl + 1j * iql; ic = ig * emj
        upi = Kpi * (iref - ic) + Kii * gam; vcmd = upi + vpc + 1j * XF * ic; mag = np.abs(vcmd)
        vsat = vcmd * np.minimum(1.0, V_MAX / mag) if limits else vcmd
        dgam = iref - ic + (vsat - vcmd) / Kpi
        dig = (WB / Xt) * (vact - E - Rt * ig - 1j * Xt * ig)
        Vm = np.abs(vp); dxv = -KV * (V_REF - Vm)
        if limits: dxv = np.where(((xv <= -I_MAX) & (dxv < 0)) | ((xv >= I_MAX) & (dxv > 0)), 0.0, dxv)
        dxv = np.where(vloop, dxv, 0.0)
        dX = np.stack([dig.real, dig.imag, WB * dw, Kip * vq, dgam.real, dgam.imag, dxv], 1)
        dC = np.stack([(dwm - xw) / TW, (yw - xf) * (2 * np.pi * FC_LP), (yd - xl) / T2[:, k]], 1)
        m = alive[:, None]; dX = dX * m; dC = dC * m
        if not first: return dX, dC
        info = dict(vsat_g=vsat / emj, u=u, uu=uu, dw=dw, P=(vp * np.conj(ig)).real, Q=(vp * np.conj(ig)).imag, V=Vm, i=np.abs(ig),
                    id=idl, iq=iql, ilim=np.abs(idr + 1j * iqs) > I_MAX + 1e-12, vlim=mag > V_MAX, yd=yd, xl=xl)
        return dX, dC, info

    for k in range(ns):
        Hf[:, k % L] = Cs[:, 1]
        vA = Hv[rows, (k - Ni) % L]; fA = Hf[rows, (k - Ns) % L]
        d1X, d1C, inf = stage(X, Cs, vA, fA, 2 * k, k, first=True)
        Hv[:, k % L] = np.where(alive, inf["vsat_g"], Hv[:, (k - 1) % L])
        vB = Hv[rows, (k - Ni + 1) % L]; fB = Hf[rows, (k - Ns + 1) % L]
        vM, fM = 0.5 * (vA + vB), 0.5 * (fA + fB)
        if k > 0:
            up = np.clip(-Karr[:, k - 1] * (R12[:, k - 1] * inf["yd"] + (1 - R12[:, k - 1]) * inf["xl"]), -LIM, LIM)
            jump = np.maximum(jump, np.where(alive, np.abs(inf["u"] - up), 0))
        cnt["uclip"] += alive & (np.abs(inf["uu"]) >= LIM) & (Karr[:, k] > 0)
        cnt["ilim"] += alive & inf["ilim"]; cnt["vlim"] += alive & inf["vlim"]
        imax_seen = np.maximum(imax_seen, np.where(alive, inf["i"], 0))
        if k % nrec == 0:
            REC["t"].append(tk[k])
            for key in ("P", "Q", "V", "dw", "u", "i", "id", "iq"): REC[key].append(np.where(alive, inf[key], np.nan))
            REC["scr"].append(SCR[:, 2 * k]); REC["K"].append(Karr[:, k]); REC["phi"].append(PHI[:, k])
        h = dt
        d2X, d2C = stage(X + 0.5 * h * d1X, Cs + 0.5 * h * d1C, vM, fM, 2 * k + 1, k)
        d3X, d3C = stage(X + 0.5 * h * d2X, Cs + 0.5 * h * d2C, vM, fM, 2 * k + 1, k)
        d4X, d4C = stage(X + h * d3X, Cs + h * d3C, vB, fB, 2 * k + 2, k)
        X = X + h / 6 * (d1X + 2 * d2X + 2 * d3X + d4X); Cs = Cs + h / 6 * (d1C + 2 * d2C + 2 * d3C + d4C)
        # divergence: non-finite state, |i| > 5 pu, PLL pole slip (|delta - delta_0| > 2 pi), or |dw| > stop_dw for longer than `persist` s
        # (persist > 0 only for runs with SCR steps, which cause a brief algebraic dw spike; an oscillatory divergence is caught by the slip test)
        over = np.where(np.abs(inf["dw"]) > stop_dw, over + 1, 0)
        bad = alive & (~np.isfinite(X).all(1) | (over * dt > persist) | (np.hypot(X[:, 0], X[:, 1]) > 5) | (np.abs(X[:, 2] - d0) > 2 * np.pi))
        if bad.any():
            t_div[bad] = tk[k]; alive &= ~bad
            X[bad] = np.nan_to_num(X[bad]); Cs[bad] = np.nan_to_num(Cs[bad])
    out = {k: np.array(v) for k, v in REC.items()}
    out.update(alive=alive, t_div=t_div, frac_uclip=cnt["uclip"] / ns, frac_ilim=cnt["ilim"] / ns, frac_vlim=cnt["vlim"] / ns,
               max_param_jump_u=jump, peak_current=imax_seen, id0=id0, iq0=iq0, dt=dt)
    return out

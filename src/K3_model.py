"""
Phase K3/K4 model: extends the K2 delay-channel formulation (K_cutmodel.Cut, unchanged) with
  * explicit inner-control design parameters   design = dict(fc_cl [Hz], fz_cl [Hz], fn_pll [Hz], z_pll)
        Kpi = 2*pi*fc_cl * Lf,  Kii = Kpi * 2*pi*fz_cl     (Lf = Xf/wb; same structure as Phase A, alpha_c = 2*pi*fc_cl)
        Kpp = 2*z_pll*wn/wb,    Kip = wn^2/wb            (wn = 2*pi*fn_pll; Phase A normalisation, E = 1)
    Phase A original: fc_cl = 200, fz_cl = 20, fn_pll = 35, z_pll = 0.5.
  * angle compensation of the converter delay:  rot = residual rotation (rad) of the applied voltage after the delay.
        The K2/J4 baseline assumes ideal compensation at nominal frequency (rot = 0).  An UNCOMPENSATED delay gives rot = -w0*Tdi.
        Because the delay acts identically on both dq components, a rotation commutes with it and is applied on the command side.
  * first-order model-based current prediction (delay compensation, 'pred'): the PI and decoupling use
        i_pred = i + Tp * (wb/Xf) * (v_act - v_pcc - Rf i - j Xf i)      (control frame; v_act = the controller's own delayed command,
        known to the controller; Tp = Tdi).  This is a first-order Smith-type predictor.
  * feed-forward architectures (K4): ('full', g) with gain g, ('filtered', f_ff Hz), ('off', 0)   [inherited from Cut]
Equations and Jacobians are re-derived consistently for every option: the steady state is re-solved and the Jacobian is recomputed by
central differences of the full nonlinear equations (no algebraic correction of a previous Jacobian).
"""
import os, sys
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from K_cutmodel import Cut, participation, classify
from J4_model import XF, RF, WB, TW, FC_LP, lead_lag_vec

ORIG = dict(fc_cl=200.0, fz_cl=20.0, fn_pll=35.0, z_pll=0.5)
LF = XF / WB


def design_gains(d):
    Kpi = 2 * np.pi * d["fc_cl"] * LF; wn = 2 * np.pi * d["fn_pll"]
    return dict(Kpi=Kpi, Kii=Kpi * 2 * np.pi * d["fz_cl"], Kpp=2 * d["z_pll"] * wn / WB, Kip=wn ** 2 / WB)


class CutK(Cut):
    def __init__(self, scr, design=ORIG, K=0.0, phi=0.0, Td=1e-3, Tdi=300e-6, ff=("full", 1.0), rot=0.0, pred=False, xr=10.0, op="vs",
                 fll=38.0, Tp=None):
        super().__init__(scr, xr=xr, op=op, K=K, phi=phi, Td=Td, Tdi=Tdi, ctrl=design_gains(design), ff=ff)
        self.design, self.rot, self.pred = dict(design), rot, pred
        self.Tp = Tdi if Tp is None else Tp                      # predictor horizon (= design delay); kept fixed when Tdi is swept
        self.fll = fll                                           # lead-lag centre frequency of the SSDC (Hz); 38 Hz as Phases B-K2
        T1, T2 = lead_lag_vec(phi, wc=2 * np.pi * fll); self.T1, self.T2 = float(T1), float(T2)

    def f(self, x, u, E=1.0, dref=0.0):
        g = self.g; ig = x[0] + 1j * x[1]; dl = x[2]; xp = x[3]; gam = x[4] + 1j * x[5]; xw, xf, xl = x[6], x[7], x[8]
        vact = u[0] + 1j * u[1]; yd = u[2]
        Xt, Rt = XF + self.Xg, RF + self.Rg; a = self.Xg / Xt; rc = self.Rg - a * Rt
        vp = a * vact + (1 - a) * E + rc * ig; emj = np.exp(-1j * dl); vpc = vp * emj; vq = vpc.imag; dw = g["Kpp"] * vq + xp
        R = self.T1 / self.T2; yl = R * yd + (1 - R) * xl; usd = -self.K * yl
        iref = (self.id0 + usd + dref) + 1j * self.iq0; ic = ig * emj
        if self.pred:
            vac = vact * emj; ifb = ic + self.Tp * (WB / XF) * (vac - vpc - RF * ic - 1j * XF * ic)
        else: ifb = ic
        upi = g["Kpi"] * (iref - ifb) + g["Kii"] * gam
        if self.ff[0] == "full": vff = self.ff[1] * vpc
        elif self.ff[0] == "off": vff = 0.0
        else: vff = x[9] + 1j * x[10]
        vcmd_c = upi + vff + 1j * XF * ifb; vcmd = vcmd_c / emj * np.exp(1j * self.rot)
        dig = (WB / Xt) * (vact - E - Rt * ig - 1j * Xt * ig); dgam = iref - ifb
        dx = [dig.real, dig.imag, WB * dw, g["Kip"] * vq, dgam.real, dgam.imag, (dw - xw) / TW, (dw - xw - xf) * 2 * np.pi * FC_LP, (yd - xl) / self.T2]
        if self.ff[0] == "filtered":
            wf = 2 * np.pi * self.ff[1]; dv = wf * (vpc - vff); dx += [dv.real, dv.imag]
        y = np.array([vcmd.real, vcmd.imag, xf])
        S = vp * np.conj(ig)
        return np.array(dx), y, dict(dw=dw, V=abs(vp), P=S.real, Q=S.imag, iref=iref, vcmd_c=vcmd_c, vp=vp, ic=ic)


BAND = 2 * np.pi * 400.0


def metrics(lam):
    """min damping over oscillatory modes in band (<400 Hz), max Re; an unstable real root gives zeta_min = -1."""
    mre = float(lam.real.max())
    osc = lam[(lam.imag > 1e-6) & (np.abs(lam) < BAND)]
    z = float(np.min(-osc.real / np.abs(osc))) if len(osc) else 1.0
    if mre >= 0 and (len(osc) == 0 or np.max(osc.real) < mre - 1e-9): z = min(z, -1.0)
    return mre, z


def pade_eval(c, n=5):
    if not hasattr(c, "G"): c.linearise()
    return metrics(np.linalg.eigvals(c.pade_cl(n, n)[0]))


def exact_eval(c, n_seed=7):
    """Exact-delay rightmost metrics: Newton from Pade-n seeds; returns (max_re, zeta_min, n_rhp_found)."""
    if not hasattr(c, "G"): c.linearise()
    lam = np.linalg.eigvals(c.pade_cl(n_seed, n_seed)[0]); seeds = [l for l in lam if abs(l) < 2 * np.pi * 1500 and l.imag >= -1e-9]
    ex = c.exact_roots(seeds); r = np.array([s for s, _ in ex])
    r = np.concatenate([r, np.conj(r[np.abs(r.imag) > 1e-6])]) if len(r) else r
    mre, z = metrics(r) if len(r) else (float("nan"), float("nan"))
    return mre, z, int(np.sum(r.real > 0)) if len(r) else -1, r

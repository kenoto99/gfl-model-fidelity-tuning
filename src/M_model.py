"""
Phase M model layer.  CutM = CutK4 (unchanged) plus two OPTIONAL SSDC-free PLL-path elements for the strong-baseline challenge (M3):
  * notch = (f_N Hz, zeta_z): second-order notch on the PLL input v_q (after the optional first-order filter pf),
        N(s) = (s^2 + 2 zeta_z w s + w^2) / (s + w)^2  (zeta_p = 1: critically damped, REAL poles), zeta_z in [0.02, 1] (zeta_z = 1 -> no notch).
        zeta_p = 1 is used because complex notch poles (e.g. zeta_p = 0.7) would themselves count as an in-band oscillatory mode in the
        damping metric and cap the objective at zeta_p - an artefact found while building M3 (M0_Change_Log).
        Mechanism: attenuate the weak-grid PLL/outer-mode component of v_q seen by the PLL (a measurement-side filter, no extra sensing).
  * plead = (phi_P deg, f_P Hz): first-order lead(-lag) compensator in the PLL loop filter, applied to the (filtered) PLL error before
        the PI:  C(s) = (1 + s T1)/(1 + s T2) with maximum phase phi_P at f_P (same design formula as the SSDC lead-lag, lead_lag_vec).
        Mechanism: "PLL-internal damping" - phase lead in the synchronisation loop raises the damping of the PLL-grid mode without any
        current-reference modulation (no SSDC, no extra sensing).
Signal order: v_q -> [pf] -> [notch] -> [plead] -> PLL PI.  The PLL frequency dw (input of the SSDC, if any) is the PI output.
State vector: CutS3 states [.., (x_pf)] + (n1, n2 if notch) + (x_lead if plead).
With notch=None and plead=None CutM is identical to CutK4 (checked in M0_baseline.py).
"""
import os, sys
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from scipy.optimize import fsolve
from K4_model import CutK4
from J4_model import Ext, XF, RF, WB, TW, FC_LP, I_MAX, V_MAX, lead_lag_vec

ZETA_P = 1.0


class CutM(CutK4):
    def __init__(self, scr, notch=None, plead=None, **kw):
        super().__init__(scr, **kw)
        self.notch, self.plead = notch, plead
        self.nn = 2 if notch else 0; self.nl = 1 if plead else 0
        self.i_n = 9 + self.npf; self.i_l = self.i_n + self.nn
        self.nx = 9 + self.npf + self.nn + self.nl
        if plead:
            T1, T2 = lead_lag_vec(np.array([plead[0]]), wc=2 * np.pi * np.array([plead[1]])); self.TP1, self.TP2 = float(T1[0]), float(T2[0])
        if notch: self.wN = 2 * np.pi * notch[0]; self.zz = float(notch[1])

    def pll_err(self, x, vq):
        """v_q -> pf -> notch -> lead; returns (e, list of state derivatives for pf/notch/lead)"""
        d = []
        e = x[9] if self.pf else vq
        if self.pf: d.append(2 * np.pi * self.pf * (vq - x[9]))
        if self.notch:
            n1, n2 = x[self.i_n], x[self.i_n + 1]; w = self.wN
            d += [n2, -w * w * n1 - 2 * ZETA_P * w * n2 + e]
            e = e + 2 * (self.zz - ZETA_P) * w * n2
        if self.plead:
            xl = x[self.i_l]; R = self.TP1 / self.TP2
            d.append((e - xl) / self.TP2); e = R * e + (1 - R) * xl
        return e, d

    def f(self, x, u, E=1.0, dref=0.0, qref=0.0, nvq=0.0, ndw=0.0):
        g = self.g; ig = x[0] + 1j * x[1]; dl = x[2]; xp = x[3]; gam = x[4] + 1j * x[5]; xw, xf, xl = x[6], x[7], x[8]
        vact = u[0] + 1j * u[1]; yd = u[2]
        Xt, Rt = self.xfp + self.Xg, RF + self.Rg; a = self.Xg / Xt; rc = self.Rg - a * Rt
        vp = a * vact + (1 - a) * E + rc * ig; emj = np.exp(-1j * dl); vpc = vp * emj; vq = vpc.imag + nvq
        ve, dfilt = self.pll_err(x, vq)
        dw = g["Kpp"] * ve + xp; dwm = dw + ndw
        R = self.T1 / self.T2; yl = R * yd + (1 - R) * xl; usd = -self.K * yl
        iref = (self.id0 + usd + dref) + 1j * (self.iq0 + qref); ic = ig * emj
        if self.pred:
            ifb = ic + self.Tp * (WB / XF) * (vact * emj - vpc - RF * ic - 1j * XF * ic)
        else: ifb = ic
        upi = g["Kpi"] * (iref - ifb) + g["Kii"] * gam
        vcmd_c = upi + self.ff[1] * vpc + 1j * XF * ifb - self.Rv * ifb
        vcmd = vcmd_c / emj * np.exp(1j * self.rot)
        dig = (WB / Xt) * (vact - E - Rt * ig - 1j * Xt * ig); dgam = iref - ifb
        dx = [dig.real, dig.imag, WB * dw, g["Kip"] * ve, dgam.real, dgam.imag, (dwm - xw) / TW, (dwm - xw - xf) * 2 * np.pi * FC_LP, (yd - xl) / self.T2] + dfilt
        y = np.array([vcmd.real, vcmd.imag, xf])
        S = vp * np.conj(ig)
        aux = dict(dw=dw, V=abs(vp), P=S.real, Q=S.imag, iref=iref, vcmd_c=vcmd_c, vp=vp, ic=ic, u=usd, i=abs(ig),
                   delta=dl, id_c=ic.real, iq_c=ic.imag, err=-dl)
        return np.array(dx), y, aux

    def equilibrium(self):
        e = Ext(self.scr, 1.0, self.xr, 1.0, "vs", 0.0, 0, False, self.id0, self.iq0); x6, w0 = e.equilibrium()
        vact = e.core(x6, w0)[2]["vact"]
        x = np.concatenate([x6, [0.0, 0.0, 0.0], [0.0] * (self.npf + self.nn + self.nl)])
        def res(z):
            xx, uu = z[:self.nx], z[self.nx:]; dx, y, _ = self.f(xx, uu); return np.concatenate([dx, y - uu])
        z = fsolve(res, np.concatenate([x, [vact.real, vact.imag, 0.0]]), xtol=1e-14, maxfev=8000); r = np.linalg.norm(res(z))
        if r > 1e-8: raise RuntimeError(f"M equilibrium failed, residual {r:.2e}")
        self.x0, self.u0 = z[:self.nx], z[self.nx:]; self.eq_residual = float(r)
        aux = self.f(self.x0, self.u0)[2]
        self.limits = dict(iref=float(abs(aux["iref"])), vcmd=float(abs(aux["vcmd_c"])), inactive=bool(abs(aux["iref"]) < I_MAX and abs(aux["vcmd_c"]) < V_MAX))
        return self.x0, self.u0

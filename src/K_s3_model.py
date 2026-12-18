"""
Phase K Stage 3 model.  Extends K3_model.CutK (unchanged; K2 formulation preserved) with:
  * pf      : first-order low-pass PLL input filter on v_q (corner f_pf Hz; None = no filter)                    [SSDC-free candidate]
  * Rv      : virtual-resistance active damping, v_cmd -= Rv * i_fb (pu)                                          [SSDC-free candidate]
  * pred    : first-order derivative current predictor (from K3), horizon Tp                                      [SSDC-free candidate]
  * g       : continuous PCC-voltage feed-forward gain (ff = ('full', g))
  * uncertainty (implementation vs design): m_cl multiplies Kpi, Kii; m_pll multiplies Kpp, Kip; xf_plant multiplies the PLANT filter
    reactance only (the controller keeps the nominal Xf in its gains, decoupling and predictor)
  * operating point override: |i*| = I_op and |V_pcc| = V_ref (voltage support) solved from the network alone, or 'upf'
  * linear effort output: frequency-response peak of the supplementary current u (and of the converter current) per unit grid-voltage
    disturbance, used as a saturation-aware design constraint
State vector: [ig(2), delta, x_pll, gamma(2), x_w, x_f, x_l, (v_ff filt 2), (x_pf)].  Delay channels as K2 (exact characteristic matrix).
"""
import os, sys
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from scipy.optimize import fsolve, brentq
from K3_model import CutK, ORIG, design_gains, metrics
from J4_model import Ext, XF, RF, WB, TW, FC_LP, grid, I_MAX, V_MAX


def op_point(scr, xr=10.0, I_op=1.0, V_ref=1.0):
    """(i_d*, i_q*) with |i| = I_op and |V_pcc| = V_ref (grid source 1 pu): |V_ref - Zg (id + j iq)| = 1 in the PCC-aligned frame."""
    Rg, Xg = grid(scr, xr); Zg = Rg + 1j * Xg
    f = lambda iq: abs(V_ref - Zg * (np.sqrt(I_op ** 2 - iq ** 2) + 1j * iq)) - 1.0
    iq = brentq(f, -0.999 * I_op, 0.999 * I_op, xtol=1e-13)
    return float(np.sqrt(I_op ** 2 - iq ** 2)), float(iq)


class CutS3(CutK):
    def __init__(self, scr, design=ORIG, K=0.0, phi=0.0, fll=38.0, Td=1e-3, Tdi=300e-6, g=1.0, pf=None, Rv=0.0, pred=False, Tp=None,
                 m_cl=1.0, m_pll=1.0, xf_plant=1.0, xr=10.0, I_op=1.0, V_ref=1.0, op="vs", rot=0.0):
        super().__init__(scr, design=design, K=K, phi=phi, Td=Td, Tdi=Tdi, ff=("full", g), rot=rot, pred=pred, xr=xr, op="vs", fll=fll, Tp=Tp)
        self.g["Kpi"] *= m_cl; self.g["Kii"] *= m_cl; self.g["Kpp"] *= m_pll; self.g["Kip"] *= m_pll
        self.pf, self.Rv, self.xfp = pf, Rv, XF * xf_plant
        if op == "upf": self.id0, self.iq0 = I_op, 0.0
        elif (I_op, V_ref) != (1.0, 1.0): self.id0, self.iq0 = op_point(scr, xr, I_op, V_ref)
        self.npf = 1 if pf else 0
        self.nx = 9 + self.npf

    def f(self, x, u, E=1.0, dref=0.0):
        g = self.g; ig = x[0] + 1j * x[1]; dl = x[2]; xp = x[3]; gam = x[4] + 1j * x[5]; xw, xf, xl = x[6], x[7], x[8]
        vact = u[0] + 1j * u[1]; yd = u[2]
        Xt, Rt = self.xfp + self.Xg, RF + self.Rg; a = self.Xg / Xt; rc = self.Rg - a * Rt
        vp = a * vact + (1 - a) * E + rc * ig; emj = np.exp(-1j * dl); vpc = vp * emj; vq = vpc.imag
        vqf = x[9] if self.pf else vq
        dw = g["Kpp"] * vqf + xp
        R = self.T1 / self.T2; yl = R * yd + (1 - R) * xl; usd = -self.K * yl
        iref = (self.id0 + usd + dref) + 1j * self.iq0; ic = ig * emj
        if self.pred:
            ifb = ic + self.Tp * (WB / XF) * (vact * emj - vpc - RF * ic - 1j * XF * ic)
        else: ifb = ic
        upi = g["Kpi"] * (iref - ifb) + g["Kii"] * gam
        vcmd_c = upi + self.ff[1] * vpc + 1j * XF * ifb - self.Rv * ifb
        vcmd = vcmd_c / emj * np.exp(1j * self.rot)
        dig = (WB / Xt) * (vact - E - Rt * ig - 1j * Xt * ig); dgam = iref - ifb
        dx = [dig.real, dig.imag, WB * dw, g["Kip"] * vqf, dgam.real, dgam.imag, (dw - xw) / TW, (dw - xw - xf) * 2 * np.pi * FC_LP, (yd - xl) / self.T2]
        if self.pf: dx.append(2 * np.pi * self.pf * (vq - x[9]))
        y = np.array([vcmd.real, vcmd.imag, xf])
        S = vp * np.conj(ig)
        return np.array(dx), y, dict(dw=dw, V=abs(vp), P=S.real, Q=S.imag, iref=iref, vcmd_c=vcmd_c, vp=vp, ic=ic, u=usd, i=abs(ig))

    def equilibrium(self):
        e = Ext(self.scr, 1.0, self.xr, 1.0, "vs", 0.0, 0, False, self.id0, self.iq0); x6, w0 = e.equilibrium()
        vact = e.core(x6, w0)[2]["vact"]
        x = np.concatenate([x6, [0.0, 0.0, 0.0], [0.0] * self.npf])
        def res(z):
            xx, uu = z[:self.nx], z[self.nx:]; dx, y, _ = self.f(xx, uu); return np.concatenate([dx, y - uu])
        z = fsolve(res, np.concatenate([x, [vact.real, vact.imag, 0.0]]), xtol=1e-14, maxfev=6000); r = np.linalg.norm(res(z))
        if r > 1e-8: raise RuntimeError(f"S3 equilibrium failed, residual {r:.2e}")
        self.x0, self.u0 = z[:self.nx], z[self.nx:]; self.eq_residual = float(r)
        aux = self.f(self.x0, self.u0)[2]
        self.limits = dict(iref=float(abs(aux["iref"])), vcmd=float(abs(aux["vcmd_c"])), inactive=bool(abs(aux["iref"]) < I_MAX and abs(aux["vcmd_c"]) < V_MAX))
        return self.x0, self.u0

    def effort(self, n=5, freqs=None):
        """Peak |H_{E->u}(j w)| and |H_{E->|i|}(j w)| (pu per pu grid-voltage change) over 1..1000 Hz, Pade-n closed loop."""
        if not hasattr(self, "G"): self.linearise()
        x0, u0 = self.x0, self.u0; h = 1e-7
        fp, yp, ap = self.f(x0, u0, E=1 + h); fm, ym, am = self.f(x0, u0, E=1 - h)
        bE = (fp - fm) / (2 * h); dE = (yp - ym) / (2 * h)
        nx = len(x0); Cu = np.zeros(nx); Du = np.zeros(3); Ci = np.zeros(nx); Di = np.zeros(3)
        for k in range(nx):
            e = np.zeros(nx); e[k] = h * max(1, abs(x0[k])); a1 = self.f(x0 + e, u0)[2]; a2 = self.f(x0 - e, u0)[2]
            Cu[k] = (a1["u"] - a2["u"]) / (2 * e[k]); Ci[k] = (a1["i"] - a2["i"]) / (2 * e[k])
        for k in range(3):
            e = np.zeros(3); e[k] = h * max(1, abs(u0[k])); a1 = self.f(x0, u0 + e)[2]; a2 = self.f(x0, u0 - e)[2]
            Du[k] = (a1["u"] - a2["u"]) / (2 * e[k]); Di[k] = (a1["i"] - a2["i"]) / (2 * e[k])
        Acl, _ = self.pade_cl(n, n)
        # rebuild the closed-loop input/output maps consistent with pade_cl (same block structure)
        A, B, C, D = self.G; from K_cutmodel import pade_ss
        blocks = []
        for ch, (nn, T) in enumerate([(n, self.Tdi), (n, self.Tdi), (n, self.Td)]):
            blocks.append(pade_ss(nn, T) if T > 0 else (np.zeros((0, 0)), np.zeros(0), np.zeros(0), 1.0))
        nz = sum(b[0].shape[0] for b in blocks); Cd = np.zeros((3, nz)); Dd = np.zeros((3, 3)); Bd = np.zeros((nz, 3)); i = 0
        for ch, b in enumerate(blocks):
            k = b[0].shape[0]
            if k: Bd[i:i + k, ch] = b[1]; Cd[ch, i:i + k] = b[2]
            Dd[ch, ch] = b[3]; i += k
        W = np.linalg.inv(np.eye(3) - Dd @ D)
        # u_d = W (Cd z + Dd (C x + dE E)); x' = A x + B u_d + bE E; z' = Ad z + Bd (C x + D u_d + dE E)
        Bx = bE + B @ W @ Dd @ dE; Bz = Bd @ (dE + D @ W @ Dd @ dE); Bcl = np.concatenate([Bx, Bz])
        def outrow(Cy, Dy):
            r = np.concatenate([Cy + Dy @ W @ Dd @ C, Dy @ W @ Cd]); d = Dy @ W @ Dd @ dE; return r, d
        ru, du = outrow(Cu, Du); ri, di = outrow(Ci, Di)
        freqs = np.logspace(0, 3, 120) if freqs is None else freqs; N = Acl.shape[0]
        Hu, Hi = [], []
        for fq in freqs:
            xs = np.linalg.solve(2j * np.pi * fq * np.eye(N) - Acl, Bcl); Hu.append(abs(ru @ xs + du)); Hi.append(abs(ri @ xs + di))
        return float(max(Hu)), float(max(Hi))


def screen(c, n=5):
    if not hasattr(c, "G"): c.linearise()
    return metrics(np.linalg.eigvals(c.pade_cl(n, n)[0]))

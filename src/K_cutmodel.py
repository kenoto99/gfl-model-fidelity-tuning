"""
Phase K — delay-channel ("cut") formulation of the grid-following converter + SSDC, for exact-delay and Pade analyses.

The delay-free part G (plant, current PI, PLL, SSDC filters) is linearised with its delay channels CUT OPEN:
    inputs  u_d = [Re v_act^g, Im v_act^g, y_dly]      (outputs of the delays)
    outputs y_d = [Re v_cmd^g, Im v_cmd^g, y_lpf]      (inputs of the delays)
with v_act^g(t) = v_cmd^g(t - Tdi)  (converter computation/PWM delay, grid dq frame = ideal angle compensation at nominal frequency, as J4)
and  y_dly(t)   = y_lpf(t - Td)     (SSDC controller delay).
Then
    Pade-n closed loop : delays replaced by order-n Pade blocks (well-conditioned time-scaled realisation)
    exact delays       : characteristic matrix  M(s) = [[sI - Ag, -Bg], [-E(s) Cg, I - E(s) Dg]],  E(s) = diag(e^{-s Tdi}, e^{-s Tdi}, e^{-s Td})
                         (entire in s; det M(s) = 0  <=>  closed-loop characteristic root).  Roots by Newton (log-derivative) and
                         RHP-root count by the argument principle.
The PCC-voltage feed-forward of the current controller is configurable (for K4): 'full' (gain g), 'filtered' (first-order LPF, corner f_ff,
2 extra states), 'off'.  Current-PI and PLL gains are configurable (for K3).  Limits are not part of the linear analysis (checked inactive).
Plant/operating point identical to J4 (Phase A parameters; voltage-support point |i*| = 1, |V_pcc| = 1, or unity pf).
"""
import os, sys
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from scipy.optimize import fsolve
from scipy.signal import tf2ss
from J_common import pade_coeffs
from J4_model import Ext, vs_point, gains, grid, lead_lag_vec, XF, RF, WB, TW, FC_LP, I_MAX, V_MAX

GROUPS_X = ["network current", "network current", "PLL", "PLL", "current-PI integrator", "current-PI integrator", "SSDC filters", "SSDC filters", "SSDC filters"]


def pade_ss(n, Td):
    nu, de = pade_coeffs(n, 1.0); A, B, C, D = tf2ss(nu, de)
    return A / Td, B[:, 0] / Td, C[0], float(D[0, 0])


class Cut:
    def __init__(self, scr, xr=10.0, op="vs", K=0.0, phi=0.0, Td=1e-3, Tdi=300e-6, ctrl=None, ff=("full", 1.0), wn=1.0, ac=1.0):
        self.scr, self.xr, self.op, self.K, self.phi, self.Td, self.Tdi, self.ff = scr, xr, op, K, phi, Td, Tdi, ff
        g = gains(wn, ac)
        if ctrl: g.update(ctrl)                       # K3: Kpi, Kii, Kpp, Kip overrides
        self.g = g
        self.Rg, self.Xg = grid(scr, xr)
        if op == "upf": self.id0, self.iq0 = 1.0, 0.0
        else: self.id0, self.iq0 = vs_point(scr, xr)
        T1, T2 = lead_lag_vec(phi); self.T1, self.T2 = float(T1), float(T2)
        self.nff = 2 if ff[0] == "filtered" else 0
        self.nx = 9 + self.nff

    def f(self, x, u, E=1.0):
        g = self.g; ig = x[0] + 1j * x[1]; dl = x[2]; xp = x[3]; gam = x[4] + 1j * x[5]; xw, xf, xl = x[6], x[7], x[8]
        vact = u[0] + 1j * u[1]; yd = u[2]
        Xt, Rt = XF + self.Xg, RF + self.Rg; a = self.Xg / Xt; rc = self.Rg - a * Rt
        vp = a * vact + (1 - a) * E + rc * ig; emj = np.exp(-1j * dl); vpc = vp * emj; vq = vpc.imag; dw = g["Kpp"] * vq + xp
        R = self.T1 / self.T2; yl = R * yd + (1 - R) * xl; usd = -self.K * yl
        iref = (self.id0 + usd) + 1j * self.iq0; ic = ig * emj
        upi = g["Kpi"] * (iref - ic) + g["Kii"] * gam
        if self.ff[0] == "full": vff = self.ff[1] * vpc
        elif self.ff[0] == "off": vff = 0.0
        else: vff = x[9] + 1j * x[10]
        vcmd_c = upi + vff + 1j * XF * ic; vcmd = vcmd_c / emj
        dig = (WB / Xt) * (vact - E - Rt * ig - 1j * Xt * ig); dgam = iref - ic
        dx = [dig.real, dig.imag, WB * dw, g["Kip"] * vq, dgam.real, dgam.imag, (dw - xw) / TW, (dw - xw - xf) * 2 * np.pi * FC_LP, (yd - xl) / self.T2]
        if self.ff[0] == "filtered":
            wf = 2 * np.pi * self.ff[1]; dv = wf * (vpc - vff); dx += [dv.real, dv.imag]
        y = np.array([vcmd.real, vcmd.imag, xf])
        S = vp * np.conj(ig)
        return np.array(dx), y, dict(dw=dw, V=abs(vp), P=S.real, Q=S.imag, iref=iref, vcmd_c=vcmd_c, vp=vp)

    def equilibrium(self):
        """Steady state with u_d = y_d (delays are identity at DC).  Start from the J4 no-delay equilibrium (full feed-forward)."""
        e = Ext(self.scr, 1.0, self.xr, 1.0, self.op, 0.0, 0, False, self.id0, self.iq0); x6, w0 = e.equilibrium()
        aux = e.core(x6, w0)[2]; vact = aux["vact"]
        x = np.concatenate([x6, [0.0, 0.0, 0.0]])
        if self.nff: vpc = aux["vp"] * np.exp(-1j * x6[2]); x = np.concatenate([x, [vpc.real, vpc.imag]])
        def res(z):
            xx, uu = z[:self.nx], z[self.nx:]; dx, y, _ = self.f(xx, uu); return np.concatenate([dx, y - uu])
        z0 = np.concatenate([x, [vact.real, vact.imag, 0.0]])
        z = fsolve(res, z0, xtol=1e-14, maxfev=4000); r = np.linalg.norm(res(z))
        if r > 1e-9: raise RuntimeError(f"Cut equilibrium failed, residual {r:.2e}")
        self.x0, self.u0 = z[:self.nx], z[self.nx:]; self.eq_residual = float(r)
        aux = self.f(self.x0, self.u0)[2]
        self.limits = dict(iref=float(abs(aux["iref"])), vcmd=float(abs(aux["vcmd_c"])), inactive=bool(abs(aux["iref"]) < I_MAX and abs(aux["vcmd_c"]) < V_MAX))
        return self.x0, self.u0

    def linearise(self, h=1e-7):
        if not hasattr(self, "x0"): self.equilibrium()
        x0, u0 = self.x0, self.u0; n, m = len(x0), len(u0)
        A = np.zeros((n, n)); B = np.zeros((n, m)); C = np.zeros((3, n)); D = np.zeros((3, m))
        for k in range(n):
            e = np.zeros(n); e[k] = h * max(1.0, abs(x0[k]))
            fp, yp, _ = self.f(x0 + e, u0); fm, ym, _ = self.f(x0 - e, u0); A[:, k] = (fp - fm) / (2 * e[k]); C[:, k] = (yp - ym) / (2 * e[k])
        for k in range(m):
            e = np.zeros(m); e[k] = h * max(1.0, abs(u0[k]))
            fp, yp, _ = self.f(x0, u0 + e); fm, ym, _ = self.f(x0, u0 - e); B[:, k] = (fp - fm) / (2 * e[k]); D[:, k] = (yp - ym) / (2 * e[k])
        self.G = (A, B, C, D); return self.G

    # ------------------------------------------------------------------ Pade closed loop
    def pade_cl(self, ni=9, ns=9):
        A, B, C, D = self.G if hasattr(self, "G") else self.linearise()
        blocks = []
        for ch, (n, T) in enumerate([(ni, self.Tdi), (ni, self.Tdi), (ns, self.Td)]):
            if T > 0 and n > 0: blocks.append(pade_ss(n, T))
            else: blocks.append((np.zeros((0, 0)), np.zeros(0), np.zeros(0), 1.0))
        nz = sum(b[0].shape[0] for b in blocks); Ad = np.zeros((nz, nz)); Bd = np.zeros((nz, 3)); Cd = np.zeros((3, nz)); Dd = np.zeros((3, 3))
        groups_z = []; i = 0
        for ch, b in enumerate(blocks):
            k = b[0].shape[0]
            if k:
                Ad[i:i + k, i:i + k] = b[0]; Bd[i:i + k, ch] = b[1]; Cd[ch, i:i + k] = b[2]
            Dd[ch, ch] = b[3]; groups_z += ["inner-delay Pade" if ch < 2 else "SSDC-delay Pade"] * k; i += k
        W = np.linalg.inv(np.eye(3) - Dd @ D)
        Acl = np.block([[A + B @ W @ Dd @ C, B @ W @ Cd], [Bd @ C + Bd @ D @ W @ Dd @ C, Ad + Bd @ D @ W @ Cd]])
        groups = (GROUPS_X + ["feed-forward filter"] * self.nff) + groups_z
        return Acl, groups

    # ------------------------------------------------------------------ exact delays
    def _Ms(self, s):
        """Batched characteristic matrices M(s) for an array s (shape (N,)): returns (N, n+3, n+3) complex."""
        A, B, C, D = self.G; n = A.shape[0]; s = np.atleast_1d(s).astype(complex)
        Ev = np.stack([np.exp(-s * self.Tdi), np.exp(-s * self.Tdi), np.exp(-s * self.Td)], 1)       # (N, 3)
        M = np.zeros((len(s), n + 3, n + 3), complex)
        M[:, :n, :n] = s[:, None, None] * np.eye(n) - A; M[:, :n, n:] = -B
        M[:, n:, :n] = -Ev[:, :, None] * C[None]; M[:, n:, n:] = np.eye(3) - Ev[:, :, None] * D[None]
        return M

    def newton(self, s0, tol=1e-10, maxit=60):
        A, B, C, D = self.G; n = A.shape[0]; s = complex(s0); T = np.array([self.Tdi, self.Tdi, self.Td])
        for it in range(maxit):
            M = self._Ms(s)[0]; E = np.exp(-s * T)
            Mp = np.zeros_like(M); Mp[:n, :n] = np.eye(n); Mp[n:, :n] = (T * E)[:, None] * C; Mp[n:, n:] = (T * E)[:, None] * D
            try: step = 1.0 / np.trace(np.linalg.solve(M, Mp))
            except np.linalg.LinAlgError: return s, True
            s -= step
            if abs(step) < tol * max(1.0, abs(s)): return s, True
        return s, False

    def rhp_count(self, R=2 * np.pi * 20e3, sigma=0.0, n0=40000):
        """Argument principle: number of characteristic roots with Re s > sigma and |s - sigma| < R.  Contour: arc (counter-clockwise)
        from sigma - jR to sigma + jR through sigma + R, then down the line Re s = sigma.  Adaptive refinement keeps |d arg| < 0.4 rad."""
        def logdet(s):
            sgn, ld = np.linalg.slogdet(self._Ms(s)); return np.angle(sgn)
        th = np.linspace(-np.pi / 2, np.pi / 2, n0 // 4); arc = sigma + R * np.exp(1j * th)
        w = np.concatenate([np.linspace(R, 2 * np.pi * 2e3, n0 // 2, endpoint=False), np.linspace(2 * np.pi * 2e3, -2 * np.pi * 2e3, n0), np.linspace(-2 * np.pi * 2e3, -R, n0 // 2)])
        path = np.concatenate([arc, sigma + 1j * w, arc[:1]])
        for _ in range(12):
            ph = logdet(path); d = np.angle(np.exp(1j * np.diff(ph)))
            bad = np.where(np.abs(d) > 0.4)[0]
            if len(bad) == 0: break
            mids = 0.5 * (path[bad] + path[bad + 1]); path = np.insert(path, bad + 1, mids)
        ph = logdet(path); tot = np.sum(np.angle(np.exp(1j * np.diff(ph))))
        return int(round(tot / (2 * np.pi))), float(abs(tot / (2 * np.pi) - round(tot / (2 * np.pi)))), len(path)

    def exact_roots(self, seeds):
        out = []
        for s0 in seeds:
            s, ok = self.newton(s0)
            if ok and not any(abs(s - r) < 1e-6 * max(1, abs(s)) for r, _ in out): out.append((s, s0))
        return out


def participation(Acl):
    lam, V = np.linalg.eig(Acl); W = np.linalg.inv(V); P = np.abs(W.T * V); P = P / P.sum(axis=0, keepdims=True)
    return lam, P


def classify(lam, P, groups):
    gs = sorted(set(groups)); out = []
    for i in range(len(lam)):
        tot = {g: float(sum(P[k, i] for k in range(len(groups)) if groups[k] == g)) for g in gs}
        dom = max(tot, key=tot.get); out.append((dom, tot))
    return out

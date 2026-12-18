"""Phase N - N2 filter-fidelity models.  CutN2 = CutM (controller, PLL, SSDC, predictor, feed-forward unchanged) with a selectable plant:
  filt = ("L",)                      reference: series X_f + grid (X_g, R_g); converter current = grid current (identical to CutM; checked)
  filt = ("C", Bc)                   L + shunt capacitor at the PCC: converter-side X_f, capacitor B_c (pu susceptance) at the PCC node,
                                     grid (X_g, R_g) beyond.  PLL and feed-forward measure the PCC (= capacitor) voltage; the controlled /
                                     limited current is the converter current i1; P, Q are the grid-side (i2) power at the PCC.
  filt = ("LCL", X1, X2, Bc, Rd)     converter-side X1 (R1 = R_f X1/X_f), capacitor B_c with series damping resistor R_d, grid-side filter X2
                                     (R2 = R_f X2/X_f), then the grid (X_g, R_g).  Measurement node for PLL / feed-forward = capacitor node
                                     v_n = v_c + R_d (i1 - i2) (the usual LCL capacitor-voltage measurement); the PCC proper is after X2.
Controller-to-plant interface: the controller's inductance parameter (PI gains K_pi = 2 pi f_c L_ctrl, decoupling, predictor) is the
converter-side inductance of the plant it is connected to (X_f for L and C, X1 for LCL): the designs are specified by bandwidths, and a
commissioning engineer sets the gains from the actual converter-side inductance.  This is the ONLY place the plant enters the controller.
Per-unit: S_b, V_b, omega_b = 2 pi 50 as Phases A-M; B_c = omega_0 C Z_b.  dq frame rotating at the nominal frequency, grid voltage E
on the d axis; all three-phase quantities as complex d + jq.
Plant equations (pu, omega_b scaling):
   L  : X_t di_g/dt = omega_b (v_act - E - R_t i_g - j X_t i_g)
   C  : X_f di_1/dt = omega_b (v_act - v_c - R_f i_1 - j X_f i_1);  B_c dv_c/dt ... written as  dv_c/dt = (omega_b/B_c)(i_1 - i_2) - j omega_b v_c;
        X_g di_2/dt = omega_b (v_c - E - R_g i_2 - j X_g i_2)
   LCL: as C with X_f -> X1, R_f -> R1, v_c -> v_n = v_c + R_d (i_1 - i_2) in both inductor equations, X_g -> X2 + X_g, R_g -> R2 + R_g
State vector: CutM states (i_1 replaces i_g in slots 0-1) + [v_c (2), i_2 (2)] appended for C / LCL.
"""
import os, sys
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from scipy.optimize import fsolve
from M_model import CutM
from J4_model import Ext, XF, RF, WB, TW, FC_LP, I_MAX, V_MAX


class CutN2(CutM):
    def __init__(self, scr, filt=("L",), **kw):
        super().__init__(scr, **kw)
        self.filt = tuple(filt); kind = self.filt[0]
        if kind == "L": self.nfilt = 0; self.X1, self.R1 = self.xfp, RF
        elif kind == "C": self.nfilt = 4; self.Bc = float(self.filt[1]); self.X1, self.R1, self.X2, self.R2, self.Rd = self.xfp, RF, 0.0, 0.0, 0.0
        elif kind == "LCL":
            self.nfilt = 4; _, X1, X2, Bc, Rd = self.filt; self.X1, self.X2, self.Bc, self.Rd = float(X1) * self.xfp / XF, float(X2) * self.xfp / XF, float(Bc), float(Rd)
            self.R1, self.R2 = RF * self.X1 / XF, RF * self.X2 / XF
        else: raise ValueError(kind)
        self.i_f = self.nx; self.nx = self.nx + self.nfilt
        # controller inductance parameter = converter-side inductance (design value XF for L and C; X1 for LCL)
        self.Xc_ctrl = XF if kind in ("L", "C") else self.X1 * XF / self.xfp
        if kind == "LCL":
            k = self.Xc_ctrl / XF; self.g["Kpi"] *= k; self.g["Kii"] *= k          # K_pi = 2 pi f_c L_ctrl (same f_c, f_z)

    def plant(self, x, vact, E):
        """returns (i_meas (controller current), v_meas (PLL / feed-forward voltage), i_grid, v_pcc, list of plant state derivatives)"""
        kind = self.filt[0]; i1 = x[0] + 1j * x[1]
        if kind == "L":
            Xt, Rt = self.xfp + self.Xg, RF + self.Rg; a = self.Xg / Xt; rc = self.Rg - a * Rt
            vp = a * vact + (1 - a) * E + rc * i1
            di1 = (WB / Xt) * (vact - E - Rt * i1 - 1j * Xt * i1)
            return i1, vp, i1, vp, [di1.real, di1.imag], []
        vc = x[self.i_f] + 1j * x[self.i_f + 1]; i2 = x[self.i_f + 2] + 1j * x[self.i_f + 3]
        vn = vc + self.Rd * (i1 - i2)
        di1 = (WB / self.X1) * (vact - vn - self.R1 * i1 - 1j * self.X1 * i1)
        dvc = (WB / self.Bc) * (i1 - i2) - 1j * WB * vc
        Xg2, Rg2 = self.X2 + self.Xg, self.R2 + self.Rg
        di2 = (WB / Xg2) * (vn - E - Rg2 * i2 - 1j * Xg2 * i2)
        vpcc = vn - (self.R2 + 1j * self.X2) * i2 - (self.X2 / WB) * di2          # voltage after the grid-side filter inductance
        return i1, vn, i2, vpcc, [di1.real, di1.imag], [dvc.real, dvc.imag, di2.real, di2.imag]

    def f(self, x, u, E=1.0, dref=0.0, qref=0.0, nvq=0.0, ndw=0.0):
        g = self.g; dl = x[2]; xp = x[3]; gam = x[4] + 1j * x[5]; xw, xf, xl = x[6], x[7], x[8]
        vact = u[0] + 1j * u[1]; yd = u[2]
        i1, vm, i2, vpcc, dpl1, dpl2 = self.plant(x, vact, E)
        emj = np.exp(-1j * dl); vpc = vm * emj; vq = vpc.imag + nvq
        ve, dfilt = self.pll_err(x, vq)
        dw = g["Kpp"] * ve + xp; dwm = dw + ndw
        R = self.T1 / self.T2; yl = R * yd + (1 - R) * xl; usd = -self.K * yl
        iref = (self.id0 + usd + dref) + 1j * (self.iq0 + qref); ic = i1 * emj
        Xc = self.Xc_ctrl
        if self.pred: ifb = ic + self.Tp * (WB / Xc) * (vact * emj - vpc - RF * ic - 1j * Xc * ic)
        else: ifb = ic
        upi = g["Kpi"] * (iref - ifb) + g["Kii"] * gam
        vcmd_c = upi + self.ff[1] * vpc + 1j * Xc * ifb - self.Rv * ifb
        vcmd = vcmd_c / emj * np.exp(1j * self.rot)
        dgam = iref - ifb
        dx = dpl1 + [WB * dw, g["Kip"] * ve, dgam.real, dgam.imag, (dwm - xw) / TW, (dwm - xw - xf) * 2 * np.pi * FC_LP, (yd - xl) / self.T2] + dfilt + dpl2
        y = np.array([vcmd.real, vcmd.imag, xf])
        S = vm * np.conj(i2)
        aux = dict(dw=dw, V=abs(vm), Vpcc=abs(vpcc), P=S.real, Q=S.imag, iref=iref, vcmd_c=vcmd_c, vp=vm, ic=ic, u=usd, i=abs(i1), i2=abs(i2),
                   delta=dl, id_c=ic.real, iq_c=ic.imag, err=-dl)
        return np.array(dx), y, aux

    def equilibrium(self):
        e = Ext(self.scr, 1.0, self.xr, 1.0, "vs", 0.0, 0, False, self.id0, self.iq0); x6, w0 = e.equilibrium()
        aux = e.core(x6, w0)[2]; vact = aux["vact"]
        x = np.concatenate([x6, [0.0, 0.0, 0.0], [0.0] * (self.npf + self.nn + self.nl)])
        if self.nfilt:
            ig = x6[0] + 1j * x6[1]; vp = aux["vp"]; i1 = ig + 1j * self.Bc * vp          # capacitor draws j B_c v_c at steady state
            x[0], x[1] = i1.real, i1.imag; x = np.concatenate([x, [vp.real, vp.imag, ig.real, ig.imag]])
        def res(z):
            xx, uu = z[:self.nx], z[self.nx:]; dx, y, _ = self.f(xx, uu); return np.concatenate([dx, y - uu])
        z = fsolve(res, np.concatenate([x, [vact.real, vact.imag, 0.0]]), xtol=1e-14, maxfev=20000); r = np.linalg.norm(res(z))
        if r > 1e-8: raise RuntimeError(f"N2 equilibrium failed, residual {r:.2e}")
        self.x0, self.u0 = z[:self.nx], z[self.nx:]; self.eq_residual = float(r)
        aux = self.f(self.x0, self.u0)[2]
        self.limits = dict(iref=float(abs(aux["iref"])), vcmd=float(abs(aux["vcmd_c"])), inactive=bool(abs(aux["iref"]) < I_MAX and abs(aux["vcmd_c"]) < V_MAX))
        return self.x0, self.u0

    # ------------------------------------------------------------------ physics checks (N2.1)
    def check_laws(self, x=None, u=None, E=1.0):
        """KCL at the capacitor node, KVL of both loops and the power balance, evaluated at (x, u) from the state derivatives returned by f."""
        if x is None: x, u = self.x0, self.u0
        dx, y, aux = self.f(x, u, E); vact = u[0] + 1j * u[1]; out = {}
        if self.filt[0] == "L":
            i1 = x[0] + 1j * x[1]; di1 = dx[0] + 1j * dx[1]; Xt, Rt = self.xfp + self.Xg, RF + self.Rg
            out["KVL_series_loop"] = abs(vact - E - Rt * i1 - 1j * Xt * i1 - (Xt / WB) * di1)
            out["P_balance"] = abs((vact * np.conj(i1)).real - (E * np.conj(i1)).real - Rt * abs(i1) ** 2 - (Xt / WB) * (di1 * np.conj(i1)).real)
            return out
        i1 = x[0] + 1j * x[1]; di1 = dx[0] + 1j * dx[1]; k = self.i_f; vc = x[k] + 1j * x[k + 1]; dvc = dx[k] + 1j * dx[k + 1]; i2 = x[k + 2] + 1j * x[k + 3]; di2 = dx[k + 2] + 1j * dx[k + 3]
        vn = vc + self.Rd * (i1 - i2); Xg2, Rg2 = self.X2 + self.Xg, self.R2 + self.Rg
        out["KCL_capacitor_node"] = abs(i1 - i2 - (self.Bc / WB) * dvc - 1j * self.Bc * vc)
        out["KVL_converter_loop"] = abs(vact - vn - self.R1 * i1 - 1j * self.X1 * i1 - (self.X1 / WB) * di1)
        out["KVL_grid_loop"] = abs(vn - E - Rg2 * i2 - 1j * Xg2 * i2 - (Xg2 / WB) * di2)
        # power balance: P_conv = P_grid_source + losses + d/dt (stored energy);  W = (X1 |i1|^2 + Xg2 |i2|^2 + Bc |vc|^2) / (2 omega_b)
        dW = ((self.X1 * (di1 * np.conj(i1)).real) + Xg2 * (di2 * np.conj(i2)).real + self.Bc * (dvc * np.conj(vc)).real) / WB
        loss = self.R1 * abs(i1) ** 2 + Rg2 * abs(i2) ** 2 + self.Rd * abs(i1 - i2) ** 2
        out["P_balance"] = abs((vact * np.conj(i1)).real - (E * np.conj(i2)).real - loss - dW)
        return out

    def f_res_Hz(self):
        """Undamped resonance of the passive filter: textbook (stiff grid) and with the grid inductance; and the eigen-frequency of the
        open-loop passive network (R = 0) for comparison."""
        if self.filt[0] == "L": return dict(textbook=None, with_grid=None, eigen=None)
        f0 = WB / (2 * np.pi); L1, L2, Lg, C = self.X1, self.X2, self.Xg, self.Bc           # in pu (omega_0 = 1): omega_res/omega_0 = sqrt((L1+L2)/(L1 L2 C))
        tb = f0 * np.sqrt((L1 + L2) / (L1 * L2 * C)) if L2 > 0 else None
        wg = f0 * np.sqrt((L1 + L2 + Lg) / (L1 * (L2 + Lg) * C))
        # eigenvalues of the lossless passive network in the stationary (non-rotating) frame: A = [[0, -1/L1, 0], [1/C, 0, -1/C], [0, 1/(L2+Lg), 0]] * omega_b
        A = WB * np.array([[0, -1 / L1, 0], [1 / C, 0, -1 / C], [0, 1 / (L2 + Lg), 0]]); lam = np.linalg.eigvals(A)
        return dict(textbook=tb, with_grid=float(wg), eigen=float(np.abs(lam.imag).max() / 2 / np.pi))


def build_n2(p, scr, d_us, filt=("L",), over=None):
    import M_opt as M
    kw = M.params_to_kw(p, scr); kw.update(over or {})
    if "Tp_err" in kw: e = kw.pop("Tp_err"); kw["Tp"] = kw["Tp"] * (1 + e) if kw["pred"] else None
    return CutN2(scr, filt=filt, Tdi=d_us * 1e-6, **kw)

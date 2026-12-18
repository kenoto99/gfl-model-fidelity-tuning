"""
J4e — DIAGNOSTIC (not a proposed controller): is the low-SCR instability of M3 (inner delay 300 us) caused by the unfiltered PCC-voltage
feed-forward of the current controller?  Adds a first-order low-pass filter (corner f_ff) on the feed-forward in the control frame and
reports the open-loop (no SSDC) and SSDC closed-loop stability over the nominal plant at SCR 1.25..3.0.  Converter-control change, outside
the SSDC; reported only to locate the mechanism.     python3 -I src/J4_ff_filter_diag.py -> results/J/J4_ff_filter_diag.json
"""
import os, sys, json
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from scipy.optimize import fsolve
from J4_model import Ext, XF, WB, VARIANTS
from J_common import controller, cl_parts, damping_metrics
import J4_controllers as JC


class ExtFF(Ext):
    def __init__(self, *a, f_ff=100.0, **k):
        super().__init__(*a, **k); self.wf = 2 * np.pi * f_ff; self.nx += 2

    def core(self, x, w):
        g = self.g; ig = x[0] + 1j * x[1]; dl = x[2]; xp = x[3]; gam = x[4] + 1j * x[5]; k = 6
        iqs = self.iq0 + w[1]; E = w[2]; iref = (self.id0 + w[0]) + 1j * iqs
        Xt, Rt = XF + self.Xg, 0.005 + self.Rg; a = self.Xg / Xt; rc = self.Rg - a * Rt
        ejd = np.exp(1j * dl); ic = ig / ejd; upi = g["Kpi"] * (iref - ic) + g["Kii"] * gam
        xd = x[k:k + self.ni] + 1j * x[k + self.ni:k + 2 * self.ni]; vpf = x[-2] + 1j * x[-1]
        vcmd = ejd * (upi + 1j * XF * ic + vpf); vact = self.cd @ xd + self.dd * vcmd
        vp = a * vact + (1 - a) * E + rc * ig; vpc = vp / ejd; vq = vpc.imag; dw = g["Kpp"] * vq + xp
        dig = (WB / Xt) * (vact - E - Rt * ig - 1j * Xt * ig); dgam = iref - ic; dxd = self.Ad @ xd + self.bd * vcmd; dvpf = self.wf * (vpc - vpf)
        f = [dig.real, dig.imag, WB * dw, g["Kip"] * vq, dgam.real, dgam.imag] + list(dxd.real) + list(dxd.imag) + [dvpf.real, dvpf.imag]
        S = vp * np.conj(ig)
        return np.array(f), np.array([dw, abs(vp), S.real, S.imag]), dict(vcmd=vcmd, vact=vact, vp=vp, iref=iref)

    def equilibrium(self):
        e = Ext(self.scr, 1.0, self.xr, 1.0, self.op, self.Tdi, self.ni, False, self.id0, self.iq0); e.g = self.g
        x0, w0 = e.equilibrium(); vp = e.core(x0, w0)[2]["vp"]; vpc = vp / np.exp(1j * x0[2])
        x = np.concatenate([x0, [vpc.real, vpc.imag]]); s = fsolve(lambda z: self.core(z, w0)[0], x, xtol=1e-13)
        assert np.linalg.norm(self.core(s, w0)[0]) < 1e-8; return s, w0


def main():
    out = {}
    for f_ff in (None, 1000.0, 300.0, 100.0):
        row = {}
        for scr in (1.25, 1.4, 1.6, 2.0, 3.0):
            e = Ext(scr, op="vs", Tdi=300e-6, ni=5) if f_ff is None else ExtFF(scr, op="vs", Tdi=300e-6, ni=5, f_ff=f_ff)
            pl, _ = e.linearise(); r = {"none": float(np.linalg.eigvals(pl[0]).real.max())}
            for c in ("J2A_robust_fixed", "J2A2_fixed_POSTHOC", "Classical_adaptive_offline_table"):
                K, phi = JC.theta_of(c, scr); A0, E, _ = cl_parts(pl, controller(phi, Td=1e-3)); d = damping_metrics(np.linalg.eigvals(A0 + K * E))
                r[c] = dict(max_re=d["max_re"], zeta_low=d["zeta_low_min"], zeta_all=d["zeta_all_min"])
            row[str(scr)] = r
        out["no_filter" if f_ff is None else f"f_ff={f_ff:.0f}Hz"] = row
    json.dump(dict(results=out, note=__doc__), open(JC.RESJ + "J4_ff_filter_diag.json", "w"), indent=1)
    for k, v in out.items(): print(k, {s: (round(r["none"], 1), round(r["J2A_robust_fixed"]["max_re"], 1), round(r["J2A2_fixed_POSTHOC"]["max_re"], 1)) for s, r in v.items()})


if __name__ == "__main__":
    main()

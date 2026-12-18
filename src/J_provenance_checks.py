"""
Saves numbers quoted in the J3/J4 reports that were computed interactively, plus two extra diagnostics requested by the independent review.
  P1  M0 (J4 code) vs Phase A eigenvalues; M1 vs M3 DC gains (Pade realisation check)
  P2  least-damped modes (frequency, zeta) for M0 and M4, SCR 1.6/2.0/3.0, selected controllers (nominal plant, SSDC delay 1 ms)
  P3  J3 benchmark: eigenvalues at P = 0.9 (PLL 11/14 Hz) and PLL 20 Hz at P = 1
  P4  (review request) inner-delay sweep 0-500 us on M3 nominal: open loop and design A, SCR 1.25/1.4/1.6/2.0
  P5  (review request) PCC-voltage feed-forward REMOVED (not only filtered) on M3 nominal
    python3 -I src/J_provenance_checks.py -> results/J/J_provenance_checks.json
"""
import os, sys, json
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from J4_model import ext_plant, Ext
from J_common import plant, controller, cl_parts, damping_metrics
import J4_controllers as JC
import J3_benchmark as B
from J4_ff_filter_diag import ExtFF

OUT = {}
def modes(lam, n=3):
    osc = lam[(lam.imag > 1e-6) & (np.abs(lam) < 2 * np.pi * 400)]; z = -osc.real / np.abs(osc); o = np.argsort(z)[:n]
    return [dict(zeta=float(z[i]), f_Hz=float(osc[i].imag / 2 / np.pi), re=float(osc[i].real)) for i in o]
def cl(pl, c, scr, Td=1e-3):
    K, phi = JC.theta_of(c, scr)
    if K == 0: return np.linalg.eigvals(pl[0])
    A0, E, _ = cl_parts(pl, controller(phi, Td=Td)); return np.linalg.eigvals(A0 + K * E)

# P1
p1 = {}
for scr in (1.25, 1.6, 2.0, 3.0):
    l1 = np.sort_complex(np.linalg.eigvals(plant(scr)[0])); l2 = np.sort_complex(np.linalg.eigvals(ext_plant(scr, variant="M0")[0][0]))
    G = {}
    for v in ("M1", "M3"):
        (A, Bm, C, D), _ = ext_plant(scr, variant=v); G[v] = (D - C @ np.linalg.solve(A, Bm))[1, 1]
    p1[str(scr)] = dict(max_abs_eig_diff_M0_vs_phaseA=float(np.max(np.abs(l1 - l2))), dV_diq_DC_M1=float(G["M1"]), dV_diq_DC_M3=float(G["M3"]))
OUT["P1_consistency"] = p1
# P2
OUT["P2_least_damped_modes"] = {f"{v}|{scr}|{c}": modes(cl(ext_plant(scr, variant=v)[0], c, scr))
                                for v in ("M0", "M4") for scr in (1.6, 2.0, 3.0) for c in ("none", "J2A_robust_fixed", "J2A2_fixed_POSTHOC", "Classical_adaptive_offline_table")}
# P3
p3 = {}
for f, P in ((11.0, 0.9), (14.0, 0.9), (20.0, 1.0), (11.0, 1.0), (14.0, 1.0)):
    p = B.pu_params(f); x0 = B.equilibrium(p, P_ref=P); lam = np.linalg.eigvals(B.jacobian(p, x0, P_ref=P)); lam = lam[np.abs(lam) > 1e-9]
    p3[f"PLL{f:.0f}Hz_P{P}"] = float(lam.real.max())
OUT["P3_J3_benchmark_extra"] = p3
# P4
p4 = {}
for Tdi in (0.0, 50e-6, 100e-6, 150e-6, 200e-6, 250e-6, 300e-6, 400e-6, 500e-6):
    for scr in (1.25, 1.4, 1.6, 2.0):
        e = Ext(scr, op="vs", Tdi=Tdi, ni=5); pl, _ = e.linearise()
        p4[f"Tdi={Tdi*1e6:.0f}us|SCR={scr}"] = dict(none=float(np.linalg.eigvals(pl[0]).real.max()), A=damping_metrics(cl(pl, "J2A_robust_fixed", scr))["max_re"],
                                                    A_zeta_all=damping_metrics(cl(pl, "J2A_robust_fixed", scr))["zeta_all_min"],
                                                    none_zeta_all=damping_metrics(np.linalg.eigvals(pl[0]))["zeta_all_min"])
OUT["P4_inner_delay_sweep_M3_nominal"] = p4
# P5
class ExtNoFF(ExtFF):
    def core(self, x, w):
        f, y, aux = super().core(x, w); return f, y, aux
p5 = {}
for scr in (1.25, 1.4, 1.6, 2.0, 3.0):
    row = {}
    for Tdi in (0.0, 300e-6):
        try:
            e = ExtFF(scr, op="vs", Tdi=max(Tdi, 1e-6), ni=5, f_ff=100.0); e.ff_gain = 0.0
            # remove feed-forward: patch the voltage command (vpf no longer enters); vpf states remain as decoupled stable filters
            core0 = e.core
            def core_noff(x, w, e=e):
                g = e.g; ig = x[0] + 1j * x[1]; dl = x[2]; xp = x[3]; gam = x[4] + 1j * x[5]; k = 6
                iref = (e.id0 + w[0]) + 1j * (e.iq0 + w[1]); E = w[2]
                Xt, Rt = 0.15 + e.Xg, 0.005 + e.Rg; a = e.Xg / Xt; rc = e.Rg - a * Rt
                ejd = np.exp(1j * dl); ic = ig / ejd; upi = g["Kpi"] * (iref - ic) + g["Kii"] * gam
                xd = x[k:k + e.ni] + 1j * x[k + e.ni:k + 2 * e.ni]; vpf = x[-2] + 1j * x[-1]
                vcmd = ejd * (upi + 1j * 0.15 * ic); vact = e.cd @ xd + e.dd * vcmd
                vp = a * vact + (1 - a) * E + rc * ig; vpc = vp / ejd; vq = vpc.imag; dw = g["Kpp"] * vq + xp
                dig = (2 * np.pi * 50 / Xt) * (vact - E - Rt * ig - 1j * Xt * ig); dgam = iref - ic; dxd = e.Ad @ xd + e.bd * vcmd; dvpf = e.wf * (vpc - vpf)
                f = [dig.real, dig.imag, 2 * np.pi * 50 * dw, g["Kip"] * vq, dgam.real, dgam.imag] + list(dxd.real) + list(dxd.imag) + [dvpf.real, dvpf.imag]
                S = vp * np.conj(ig); return np.array(f), np.array([dw, abs(vp), S.real, S.imag]), dict(vcmd=vcmd, vact=vact, vp=vp, iref=iref)
            e.core = core_noff
            from scipy.optimize import fsolve
            base = Ext(scr, op="vs", Tdi=0.0, ni=0); xb, w0 = base.equilibrium()
            xs = -np.linalg.solve(e.Ad, e.bd) * base.core(xb, w0)[2]["vact"]; vpc = base.core(xb, w0)[2]["vp"] / np.exp(1j * xb[2])
            x = np.concatenate([xb, xs.real, xs.imag, [vpc.real, vpc.imag]])
            x[4:6] += 0.0
            s = fsolve(lambda z: e.core(z, w0)[0], x, xtol=1e-13, maxfev=20000); res = float(np.linalg.norm(e.core(s, w0)[0]))
            n = len(s); J = np.zeros((n, n))
            for i in range(n):
                h = 1e-7 * max(1, abs(s[i])); zp, zm = s.copy(), s.copy(); zp[i] += h; zm[i] -= h; J[:, i] = (e.core(zp, w0)[0] - e.core(zm, w0)[0]) / (2 * h)
            row[f"Tdi={Tdi*1e6:.0f}us"] = dict(no_ff_open_loop_max_re=float(np.linalg.eigvals(J).real.max()), residual=res)
        except Exception as ex:
            row[f"Tdi={Tdi*1e6:.0f}us"] = dict(error=str(ex)[:80])
    p5[str(scr)] = row
OUT["P5_feedforward_removed_M3_nominal_open_loop"] = p5
OUT["note"] = __doc__
json.dump(OUT, open(JC.RESJ + "J_provenance_checks.json", "w"), indent=1)
print(json.dumps(OUT["P1_consistency"])); print(json.dumps(OUT["P3_J3_benchmark_extra"]))
for k, v in OUT["P4_inner_delay_sweep_M3_nominal"].items(): print(k, {a: round(b, 3) for a, b in v.items()})
print(json.dumps(p5))

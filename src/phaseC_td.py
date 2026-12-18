"""Nonlinear time-domain check of adapted (K,phi) vs fixed baseline vs open loop. Writes results/phaseC_td.json"""
import sys, json
import os
_HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(_HERE, "..", "results") + os.sep
sys.path.insert(0, _HERE)
import numpy as np
from scipy.integrate import solve_ivp
from bridge import *
LIM = 0.10
def sim(scr, K, phi, T=1.2, sag=0.03, t1=0.1, t2=0.2, fs=5000.0, stop=0.2):
    p = make_params(scr); x0, w0, _ = equilibrium(p); a, b, c, d = comp(phi); nc = a.shape[0]
    def f(t, z, E):
        x, xc = z[:6], z[6:]; ud = float(np.clip(-K * (c @ xc)[0], -LIM, LIM))
        w = np.array([p.id0 + ud, p.iq0, E]); return np.concatenate([rhs(x, w, p), a @ xc + b[:, 0] * outputs(x, w, p)[0]])
    def ev(t, z, E): return abs(outputs(z[:6], np.array([p.id0, p.iq0, E]), p)[0]) - stop
    ev.terminal = True
    z = np.concatenate([x0, np.zeros(nc)]); ts, ys, stopped = [], [], None
    for (ta, tb, E) in [(0, t1, 1.0), (t1, t2, 1 - sag), (t2, T, 1.0)]:
        tt = np.arange(ta, tb, 1 / fs); sol = solve_ivp(f, [ta, tb], z, t_eval=tt, args=(E,), method="Radau", rtol=1e-9, atol=1e-12, events=ev)
        ts.append(sol.t); ys.append(sol.y.T)
        if sol.status == 1: stopped = float(sol.t[-1]); break
        z = sol.y[:, -1]
    t = np.concatenate(ts); Y = np.vstack(ys); y0 = outputs(x0, w0, p)
    Es = np.where((t >= t1) & (t < t2), 1 - sag, 1.0)
    ud = np.array([float(np.clip(-K * (c @ Y[k, 6:])[0], -LIM, LIM)) for k in range(len(t))])
    O = np.array([outputs(Y[k, :6], np.array([p.id0 + ud[k], p.iq0, Es[k]]), p) for k in range(len(t))])
    dP = np.abs(O[:, 2] - y0[2]); idx = np.where(dP > 0.02 * dP.max())[0]
    return dict(stopped_at_s=stopped, peak_dP=float(dP.max()), peak_dw_Hz=float(np.abs(O[:, 0]).max() * p.f0), peak_ud=float(np.abs(ud).max()),
                rms_ud=float(np.sqrt(np.mean(ud ** 2))), settle_after_clearing_s=(None if stopped else float(t[idx[-1]] - t2)),
                saturated=bool(np.abs(ud).max() >= LIM - 1e-9), peak_current_pu=float(np.max(np.abs(Y[:, 0] + 1j * Y[:, 1]))))
R = json.load(open(RES + "phaseC.json"))["adaptation_sequence"]["runs"]
adapted = {r["SCR"]: r["theta_after"] for r in R[:7]}   # first (descending) pass
out = {}
for scr in [3.0, 1.6, 1.25]:
    th = adapted[scr]
    out[str(scr)] = dict(theta_adapted=th, OL=sim(scr, 0.0, 0.0), fixed_baseline=sim(scr, 0.825, 0.0), adapted=sim(scr, th[0], th[1]))
json.dump(out, open(RES + "phaseC_td.json", "w"), indent=1)
for scr, v in out.items():
    print("SCR", scr, "theta", [round(x, 3) for x in v["theta_adapted"]])
    for m in ["OL", "fixed_baseline", "adapted"]:
        d = v[m]; print("   ", m, {k: (round(x, 4) if isinstance(x, float) else x) for k, x in d.items()})

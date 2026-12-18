"""Phase B: classical BESS-SSDC baseline. Writes results/phaseB.json"""
import sys, json
import os
_HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(_HERE, "..", "results") + os.sep
sys.path.insert(0, _HERE)
import numpy as np
from scipy.integrate import solve_ivp
from scipy.signal import find_peaks
from scipy.optimize import brentq
from vsc_model import *
from ssdc import *

OUT = RES
R = {}
CH = [(0, 0)]                     # u = i_d_ref, y = dw_PLL
G = gfix(Tw=0.5, fc_hz=200.0, Td=1e-3)
SCR_SET = [1.2, 1.3, 1.4, 1.5, 1.6, 2.0, 2.5, 3.0]
R["compensator"] = dict(Tw_s=0.5, LP_fc_Hz=200.0, delay_s=1e-3, lead_lag="none (phase error below 45 deg)", channel="dw_PLL -> i_d_ref",
                        convention="u = -K * Gfix(s) * y", n_states_controller=int(G[0].shape[0]))

def plant(scr):
    p = make_params(scr); x0, w0, _ = equilibrium(p); return p, x0, w0, linearise(p, x0, w0)

def crit_cl(Acl, wmin=150.0):
    lam = np.linalg.eigvals(Acl)
    cx = [l for l in lam if l.imag > 1e-6 and l.imag > wmin]
    l = min(cx, key=lambda l: -l.real / abs(l)); return l, lam

# ---- 1. residue phase vs SCR and compensator phase check ----------------------
res = {}
for scr in SCR_SET:
    p, x0, w0, pl = plant(scr); A, B, C, D = pl
    lam, V, W, Pm = participation(A)
    i = min([k for k in range(6) if lam[k].imag > 1e-6], key=lambda k: -lam[k].real / abs(lam[k]))
    Rr = (C[0] @ V[:, i]) * (W[i, :] @ B[:, 0])
    g = tf_eval(G, lam[i])
    res[str(scr)] = dict(lam=[lam[i].real, lam[i].imag], absR=float(abs(Rr)), argR_deg=float(np.degrees(np.angle(Rr))),
                         argGfix_deg=float(np.degrees(np.angle(g))), absGfix=float(abs(g)),
                         phase_error_deg=float(np.degrees(np.angle(Rr * g))),
                         eff_cos=float(np.cos(np.angle(Rr * g))))
R["residue_and_phase_check"] = res

# ---- 2. first-order prediction vs exact closed-loop eigenvalue (small K) -----
pred = {}
for scr in [1.4, 2.0]:
    p, x0, w0, pl = plant(scr); A = pl[0]
    l0, _ = crit_cl(closed_loop(pl, CH, [G], [0.0])[0])
    for K in [0.02, 0.05, 0.2]:
        l1, _ = crit_cl(closed_loop(pl, CH, [G], [K])[0])
        lam, V, W, Pm = participation(A)
        i = int(np.argmin([abs(l - l0) for l in lam]))
        Rr = (pl[2][0] @ V[:, i]) * (W[i, :] @ pl[1][:, 0])
        dl_pred = -K * Rr * tf_eval(G, lam[i])
        pred[f"SCR{scr}_K{K}"] = dict(exact_dlam=[float((l1 - l0).real), float((l1 - l0).imag)],
                                      pred_dlam=[float(dl_pred.real), float(dl_pred.imag)],
                                      rel_err=float(abs((l1 - l0) - dl_pred) / abs(l1 - l0)))
R["first_order_prediction_check"] = pred

# ---- 3. choose fixed gain: maximise worst-case damping over SCR_SET -----------
Ks = np.round(np.arange(0.05, 3.0001, 0.025), 4)
tab = []
plants = {scr: plant(scr)[3] for scr in SCR_SET}
for K in Ks:
    z = []
    for scr in SCR_SET:
        l, lam = crit_cl(closed_loop(plants[scr], CH, [G], [K])[0])
        z.append(-l.real / abs(l) if lam.real.max() < 0 else -1.0)
    tab.append(min(z))
kstar = float(Ks[int(np.argmax(tab))])
R["fixed_gain"] = dict(K_star=kstar, worst_case_zeta=float(max(tab)), SCR_set=SCR_SET,
                       zeta_vs_K=dict(zip([str(k) for k in Ks[::8]], [float(t) for t in tab[::8]])))
# damping table at K*, open loop for comparison; gain margin
def classify(Acl, n_plant=6):
    """PLL-originating mode = lowest-frequency oscillatory mode above 150 rad/s... tracked by frequency band; controller mode = >80 Hz."""
    lam = np.linalg.eigvals(Acl)
    cx = sorted([l for l in lam if l.imag > 150.0], key=lambda l: l.imag)
    pll = [l for l in cx if l.imag / 2 / np.pi < 80.0]
    ctl = [l for l in cx if l.imag / 2 / np.pi >= 80.0]
    f = lambda l: None if l is None else dict(sigma=float(l.real), f_dq_Hz=float(l.imag / 2 / np.pi), zeta=float(-l.real / abs(l)))
    return f(min(pll, key=lambda l: -l.real / abs(l)) if pll else None), f(min(ctl, key=lambda l: -l.real / abs(l)) if ctl else None), lam
tbl = {}
for scr in SCR_SET:
    pl0, ct0, lam0 = classify(closed_loop(plants[scr], CH, [G], [0.0])[0])
    pl1, ct1, lam1 = classify(closed_loop(plants[scr], CH, [G], [kstar])[0])
    Kg = np.arange(kstar, 40, 0.05); gm = None
    for K in Kg:
        if np.linalg.eigvals(closed_loop(plants[scr], CH, [G], [K])[0]).real.max() >= 0: gm = float(K); break
    tbl[str(scr)] = dict(OL_PLL_mode=pl0, OL_stable=bool(lam0.real.max() < 0),
                         CL_PLL_mode=pl1, CL_controller_mode=ct1, CL_stable=bool(lam1.real.max() < 0),
                         CL_slowest_real_pole=float(lam1.real.max()),
                         min_zeta_all_oscillatory=float(min(pl1["zeta"], ct1["zeta"] if ct1 else 9)),
                         gain_margin_K=gm, gain_margin_ratio=(gm / kstar if gm else None))
R["damping_table_fixed_K"] = tbl

# NOTE: the earlier 'scheduling potential' table used a band-based mode picker that can lock onto the wrong mode; it was removed.
# See results/phaseC_konly.json for the tracked-mode version.

# ---- 4. nonlinear time-domain test, identical disturbance --------------------
LIM_D = 0.10
def simulate(scr, K, T=1.2, sag=0.03, t1=0.1, t2=0.2, fs=5000.0, stop_dw=0.2):
    p = make_params(scr); x0, w0, _ = equilibrium(p)
    a, b, c, d = G; nc = a.shape[0]
    def f(t, z, E):
        x, xc = z[:6], z[6:]
        ud = -K * (c @ xc)[0]; ud = float(np.clip(ud, -LIM_D, LIM_D))
        w = np.array([p.id0 + ud, p.iq0, E])
        dx = rhs(x, w, p)
        dw = outputs(x, w, p)[0]
        dxc = a @ xc + b[:, 0] * dw
        return np.concatenate([dx, dxc])
    def ev(t, z, E):
        x = z[:6]; return abs(outputs(x, np.array([p.id0, p.iq0, E]), p)[0]) - stop_dw
    ev.terminal = True
    segs = [(0, t1, 1.0), (t1, t2, 1.0 - sag), (t2, T, 1.0)]
    z = np.concatenate([x0, np.zeros(nc)]); ts, ys = [], []; stopped = None
    for (ta, tb, E) in segs:
        tt = np.arange(ta, tb, 1 / fs)
        sol = solve_ivp(f, [ta, tb], z, t_eval=tt, args=(E,), method="Radau", rtol=1e-9, atol=1e-12, events=ev)
        ts.append(sol.t); ys.append(sol.y.T)
        if sol.status == 1:
            stopped = float(sol.t[-1]); break
        z = sol.y[:, -1]
    t = np.concatenate(ts); Y = np.vstack(ys)
    outs = np.array([outputs(Y[k, :6], np.array([p.id0, p.iq0, 1.0 - sag if t1 <= t[k] < t2 else 1.0]), p) for k in range(len(t))])
    ud = np.array([float(np.clip(-K * (c @ Y[k, 6:])[0], -LIM_D, LIM_D)) for k in range(len(t))])
    y0 = outputs(x0, w0, p)
    post = t >= t2
    res = dict(stopped_at_s=stopped, peak_dP=float(np.abs(outs[:, 2] - y0[2]).max()),
               peak_dw_Hz=float(np.abs(outs[:, 0]).max() * p.f0), peak_ud=float(np.abs(ud).max()),
               rms_ud=float(np.sqrt(np.mean(ud ** 2))), saturated=bool(np.abs(ud).max() >= LIM_D - 1e-9),
               peak_Imag=float(np.max(np.abs((Y[:, 0] + 1j * Y[:, 1])))), t_end=float(t[-1]))
    # envelope-based decay rate from peaks of |dw| after the disturbance
    sig = None
    if stopped is None and K == 0.0:
        dwp = np.abs(outs[post, 0]); tp = t[post]
        pk, _ = find_peaks(dwp)
        pk = pk[(tp[pk] - t2) > 0.01]
        if len(pk) >= 6:
            use = pk[: min(len(pk), 40)]
            amp = dwp[use]; tt = tp[use]
            keep = amp > 1e-6 * amp.max()
            sig = float(np.polyfit(tt[keep][: 25], np.log(amp[keep][: 25]), 1)[0])
    res["sigma_envelope_est"] = sig
    # time to settle: last time |dP| deviation exceeds 2% of its peak
    dP = np.abs(outs[:, 2] - y0[2]); thr = 0.02 * dP.max(); idx = np.where(dP > thr)[0]
    res["settling_time_after_clearing_s"] = float(t[idx[-1]] - t2) if stopped is None and len(idx) else None
    return res

TD = {}
for scr in [1.25, 1.4, 2.0]:
    pl = plant(scr)[3]
    l0, _ = crit_cl(closed_loop(pl, CH, [G], [0.0])[0]); l1, _ = crit_cl(closed_loop(pl, CH, [G], [kstar])[0])
    TD[str(scr)] = dict(linear_sigma_OL=float(l0.real), linear_sigma_CL=float(l1.real),
                        OL=simulate(scr, 0.0), CL=simulate(scr, kstar))
R["time_domain_E_sag_3pct_100ms"] = TD
R["limits"] = dict(delta_id_ref_limit_pu=LIM_D, note="SSDC output clipped to +/-0.10 pu; no windup state since controller has no integrator (washout is high-pass)")

# ---- 5. linear closed-loop vs nonlinear closed-loop, small sag (consistency of the linear modal picture) ----
def lin_cl_vs_nonlin(scr, K, sag=0.005, T=0.6, fs=5000.0, t1=0.1, t2=0.2):
    from scipy.linalg import expm
    p, x0, w0, (A, B, C, D) = plant(scr)
    Acl, parts = closed_loop((A, B, C, D), CH, [G], [K])
    n, N = parts["n"], parts["N"]
    # disturbance enters the plant states (B[:,2]) AND the controller input directly through D[dw,E]
    BE = np.concatenate([B[:, 2], parts["Bc"][:, 0] * D[0, 2]])
    dt = 1 / fs; Ad = expm(Acl * dt); Bd = np.linalg.solve(Acl, (Ad - np.eye(n + N))) @ BE
    t = np.arange(0, T, dt); z = np.zeros(n + N); yl = []
    for tk in t:
        dE = -sag if t1 <= tk < t2 else 0.0
        ud = (parts["Cc"] @ z[n:])[0]
        yl.append([C[0] @ z[:n] + D[0, 0] * ud + D[0, 2] * dE, C[2] @ z[:n] + D[2, 0] * ud + D[2, 2] * dE])
        z = Ad @ z + Bd * dE
    yl = np.array(yl)
    # nonlinear
    a, b, c, d = G; nc = a.shape[0]
    def f(tt, zz, E):
        x, xc = zz[:6], zz[6:]; ud_ = float(np.clip(-K * (c @ xc)[0], -LIM_D, LIM_D))
        w = np.array([p.id0 + ud_, p.iq0, E]); return np.concatenate([rhs(x, w, p), a @ xc + b[:, 0] * outputs(x, w, p)[0]])
    zz = np.concatenate([x0, np.zeros(nc)]); ys = []
    for (ta, tb, E) in [(0, t1, 1.0), (t1, t2, 1.0 - sag), (t2, T, 1.0)]:
        tt = np.arange(ta, tb, dt); sol = solve_ivp(f, [ta, tb], zz, t_eval=tt, args=(E,), method="Radau", rtol=1e-10, atol=1e-13)
        ys.append(sol.y.T); zz = sol.y[:, -1]
    Y = np.vstack(ys); y0 = outputs(x0, w0, p); Es = np.where((t >= t1) & (t < t2), 1 - sag, 1.0)
    # note: nonlinear outputs evaluated with the actual ud
    ynl = np.array([[outputs(Y[k, :6], np.array([p.id0 + float(np.clip(-K * (c @ Y[k, 6:])[0], -LIM_D, LIM_D)), p.iq0, Es[k]]), p)[i] - y0[i] for i in (0, 2)] for k in range(len(t))])
    out = {}
    for j, nm in enumerate(["dw_PLL", "P_pcc"]):
        pk = np.abs(ynl[:, j]).max(); out[nm] = dict(peak=float(pk), max_err=float(np.abs(ynl[:, j] - yl[:, j]).max()), rel_err=float(np.abs(ynl[:, j] - yl[:, j]).max() / pk))
    return out
R["linear_vs_nonlinear_closed_loop_sag0.5pct"] = {f"SCR{scr}": lin_cl_vs_nonlin(scr, kstar) for scr in [1.25, 1.4, 2.0]}
json.dump(R, open(OUT + "phaseB.json", "w"), indent=1)
print("done")

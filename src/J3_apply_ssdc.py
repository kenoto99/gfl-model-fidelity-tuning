"""
Phase J3b — apply the SSDC concept (dw_PLL -> delta i_d*, washout + LPF + Pade-5 delay + lead-lag) to the independent benchmark
(J3_benchmark.py, Wu et al. 2021).  The benchmark's critical mode is a ~5 Hz outer-loop/PLL mode, so the lead-lag centre frequency
is moved from 38 Hz (Phases B-J2) to the benchmark's open-loop critical-mode frequency (a necessary, documented re-design, not a tuning
to results).  Gain and phase are chosen by the J2 max-min rule over a benchmark uncertainty set.
    python3 -I src/J3_apply_ssdc.py   -> results/J/J3_ssdc_on_benchmark.json, results/J/J3_ssdc_grid.csv
Evidence label: NEWLY COMPUTED.  The benchmark itself is only PARTIALLY reproduced (J3 report), so these results characterise the
SSDC on an independently PARAMETERISED model, not on an independently VALIDATED one.
"""
import os, sys, json, csv
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
import J3_benchmark as B
from J_common import pade_coeffs, LIM
from ssdc import _ss, series
from tracking import lead_lag

RESJ = B.RESJ
CENTRE_HZ = None          # set from the open-loop critical mode at the nominal benchmark point


def ctl_ss(phi, fc_centre, Td=1e-3, Tw=0.5, fc_lp=200.0):
    T1, T2 = lead_lag(phi, wc=2 * np.pi * fc_centre); Tf = 1 / (2 * np.pi * fc_lp)
    nu, de = pade_coeffs(5, Td)
    out = _ss([Tw, 0], [Tw, 1])
    for b_ in [_ss([1], [Tf, 1]), _ss(nu, de), _ss([T1, 1], [T2, 1])]: out = series(out, b_)
    return out


def rhs_cl(z, p, ctl, K, P_ref, U_ref, E):
    a, b, c, d = ctl; x, xc = z[:8], z[8:]
    u = -K * float(c[0] @ xc)
    f = B.rhs(x, p, P_ref, U_ref, E, ssdc_u=u)
    dw = (p["kp_pll"] * B.algebra(x, p, P_ref, U_ref, E, ssdc_u=u)["vq"] + x[3]) / B.W0          # PLL frequency deviation, pu
    return np.concatenate([f, a @ xc + b[:, 0] * dw])


_EQ = {}
def closed_loop_eigs(p, ctl, K, P_ref=1.0, U_ref=1.0):
    E = p["E"]; key = (round(p["Xg"], 9), round(p["kp_pll"], 6), E, P_ref, U_ref)
    if key not in _EQ: _EQ[key] = B.equilibrium(p, P_ref=P_ref, U_ref=U_ref)       # equilibrium independent of the SSDC (washout)
    x0 = _EQ[key]
    z0 = np.concatenate([x0, np.zeros(ctl[0].shape[0])]); n = len(z0); J = np.zeros((n, n))
    for k in range(n):
        e = np.zeros(n); e[k] = 1e-7 * max(1.0, abs(z0[k]))
        J[:, k] = (rhs_cl(z0 + e, p, ctl, K, P_ref, U_ref, E) - rhs_cl(z0 - e, p, ctl, K, P_ref, U_ref, E)) / (2 * e[k])
    lam = np.linalg.eigvals(J)
    return lam[np.abs(lam) > 1e-9]


def metric(lam):
    osc = lam[(lam.imag > 1e-6) & (np.abs(lam) < 2 * np.pi * 400)]
    return float(lam.real.max()), float(min(-osc.real / np.abs(osc))) if len(osc) else 1.0


UNC = dict(pll_Hz=[10.0, 11.0, 12.0, 14.0, 16.0], E=[1.0, 1.02, 1.05], SCR=[1.1, 1.25, 1.5])


def plants():
    out = []
    for f in UNC["pll_Hz"]:
        for E in UNC["E"]:
            for scr in UNC["SCR"]:
                p = B.pu_params(f, scr=scr); p["E"] = E; out.append(((f, E, scr), p))
    return out


def task(args):
    K, phi, fc = args
    ctl = ctl_ss(phi, fc); worst = (np.inf, None); stab = True
    for key, p in plants():
        try:
            mre, zmin = metric(closed_loop_eigs(p, ctl, K))
        except Exception:
            return dict(K=K, phi=phi, zmin=-9.0, all_stable=False, worst="equilibrium failure")
        if mre >= 0: stab = False
        z = zmin if mre < 0 else min(zmin, -0.01)
        if z < worst[0]: worst = (z, key)
    return dict(K=K, phi=phi, zmin=worst[0], all_stable=stab, worst=str(worst[1]))


def main():
    p0 = B.pu_params(11.0); lam0 = np.linalg.eigvals(B.jacobian(p0, B.equilibrium(p0)))
    crit = B.crit(lam0); fc = float(abs(crit.imag) / 2 / np.pi)
    # open loop over the uncertainty set
    ol = []
    for key, p in plants():
        lam = np.linalg.eigvals(B.jacobian(p, B.equilibrium(p))); lam = lam[np.abs(lam) > 1e-9]
        ol.append(dict(case=str(key), max_re=float(lam.real.max())))
    grid = [(round(K, 3), float(ph), fc) for K in np.arange(0.0, 6.01, 0.25) for ph in np.arange(-60.0, 60.01, 10.0)]
    with Pool(2) as pool: res = pool.map(task, grid, chunksize=4)
    with open(RESJ + "J3_ssdc_grid.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(res[0].keys())); w.writeheader(); w.writerows(res)
    best = max(res, key=lambda r: r["zmin"])
    # refinement
    fine = [(round(K, 3), float(ph), fc) for K in np.arange(max(0, best["K"] - 0.25), best["K"] + 0.2501, 0.05) for ph in np.arange(best["phi"] - 10, best["phi"] + 10.01, 2.0)]
    with Pool(2) as pool: res2 = pool.map(task, fine, chunksize=4)
    best2 = max(res2, key=lambda r: r["zmin"])
    # nonlinear check of the paper's step test with and without the SSDC (nominal benchmark, E = 1.0, PLL 11 Hz)
    from scipy.integrate import solve_ivp
    def step_sim(K, phi, P0, P1=1.0, T=5.0, t_step=2.5):
        p = B.pu_params(11.0); ctl = ctl_ss(phi, fc)
        x0 = B.equilibrium(p, P_ref=P0); z0 = np.concatenate([x0, np.zeros(ctl[0].shape[0])])
        def f(t, z):
            zz = z.copy(); a, b, c, d = ctl
            u = float(np.clip(-K * float(c[0] @ z[8:]), -LIM, LIM))
            x = z[:8]; Pr = P0 if t < t_step else P1
            fx = B.rhs(x, p, Pr, 1.0, p["E"], ssdc_u=u)
            dw = (p["kp_pll"] * B.algebra(x, p, Pr, 1.0, p["E"], ssdc_u=u)["vq"] + x[3]) / B.W0
            return np.concatenate([fx, a @ z[8:] + b[:, 0] * dw])
        def big(t, z): return np.pi - abs(z[2] - x0[2])
        big.terminal = True
        try:
            sol = solve_ivp(f, [0, T], z0, method="RK45", max_step=5e-4, rtol=1e-8, atol=1e-10, events=big, t_eval=np.arange(0, T, 1e-3))
            return dict(status=int(sol.status), end_s=float(sol.t[-1]), lost_sync=bool(sol.status == 1))
        except Exception as e:
            return dict(status=-1, error=str(e)[:80])
    nl = {f"P0={P0}": dict(no_ssdc=step_sim(0.0, 0.0, P0), ssdc=step_sim(best2["K"], best2["phi"], P0)) for P0 in (0.99, 0.97, 0.9)}
    out = dict(lead_lag_centre_Hz=fc, open_loop_critical=[float(crit.real), float(crit.imag)], uncertainty_set=UNC,
               open_loop_unstable_cases=sum(r["max_re"] >= 0 for r in ol), open_loop_cases=len(ol), open_loop=ol,
               coarse_best=best, refined_best=best2, n_coarse=len(grid), n_coarse_all_stable=sum(r["all_stable"] for r in res),
               nonlinear_step_tests=nl)
    json.dump(out, open(RESJ + "J3_ssdc_on_benchmark.json", "w"), indent=1, default=str)
    print(json.dumps({k: v for k, v in out.items() if k != "open_loop"}, indent=1, default=str))


if __name__ == "__main__":
    main()

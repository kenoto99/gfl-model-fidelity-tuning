"""
Phase F supplement (added after the independent review, see CHANGELOG): a ROBUST FIXED SSDC baseline.
The fixed baseline of Phases B-F (K = 0.825, phi = 0) was tuned in Phase B for worst-case damping of ALL modes, not for the Phase C targets.
A fair non-adaptive competitor uses the same model information and the same targets, posed as INEQUALITIES over the whole SCR range:
    maximise  m(theta) = min over SCR in S of  min( zeta_P(theta, SCR) - 0.55 ,  zeta_min_all(theta, SCR) - 0.40 )
    subject to all closed-loop poles Re <= -1 at every SCR in S,      S = {1.25, 1.3, 1.4, 1.5, 1.6, 1.8, 2.0, 2.5, 3.0}
(zeta_P = tracked PLL-originating mode, zeta_min_all = smallest damping over all oscillatory modes).  Coarse grid then local refinement.
The resulting theta_rf is then evaluated with exactly the same modal, time-domain and robustness code as the other cases.
    python3 -I src/phaseF_robust_fixed.py    -> results/phaseF_robust_fixed.json, results/phaseF_robust_fixed_eval.csv
Evidence label: NEWLY COMPUTED (post-hoc baseline, prompted by the review).
"""
import os, sys, json, csv, time
_HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(_HERE, "..", "results") + os.sep
sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
import phaseF as F
from metrics import *

S_DESIGN = [1.25, 1.3, 1.4, 1.5, 1.6, 1.8, 2.0, 2.5, 3.0]
# Additional constant designs evaluated with the same code (not optimised here): the point found by the independent reviewer's coarse
# search, and the 4-node schedule's SCR-1.25 node used as a constant controller.
EXTRA = {"reviewer_fixed_(1.30,-15deg)": (1.30, -15.0), "schedule_node_1.25_as_constant": (1.0336587483819402, -4.0963977827137565)}
_PL = {}


def pl_of(scr):
    if scr not in _PL: _PL[scr] = plant(scr)
    return _PL[scr]


def margin(theta):
    th = np.asarray(theta, float); worst = np.inf; detail = []
    for scr in S_DESIGN:
        pl = pl_of(scr)
        lam = np.linalg.eigvals(Acl(pl, th))
        if lam.real.max() > SIG_GUARD: return -1.0, None
        lP, lC = tracked_modes(pl, th, n=20)
        cx = lam[lam.imag > 1e-6]; zmin = min(zt(l) for l in cx)
        m = min(zt(lP) - ZP_T, zmin - ZC_T); worst = min(worst, m)
        detail.append((scr, float(zt(lP)), float(zmin)))
    return float(worst), detail


def _task(th): return (th, margin(th)[0])


def main():
    t0 = time.perf_counter()
    coarse = [(K, p) for K in np.round(np.arange(0.6, 2.01, 0.05), 3) for p in np.arange(-30.0, 30.01, 2.5)]
    with Pool(2) as pool: res = pool.map(_task, coarse, chunksize=8)
    best = max(res, key=lambda r: r[1])
    fine = [(K, p) for K in np.round(np.arange(best[0][0] - 0.06, best[0][0] + 0.0601, 0.01), 3) for p in np.arange(best[0][1] - 3.0, best[0][1] + 3.01, 0.5)]
    with Pool(2) as pool: res2 = pool.map(_task, fine, chunksize=8)
    best2 = max(res2, key=lambda r: r[1])
    th_rf = np.array(best2[0], float); m_rf, det = margin(th_rf); TH_RF = th_rf.copy()
    t_design = time.perf_counter() - t0
    n_feasible = sum(r[1] >= 0 for r in res)
    # ---- evaluation with the standard code paths
    rows = []
    D = F.designs()
    for scr in F.SCR_GRID:
        pl = plant(scr)
        for name, th in [("robust_fixed", th_rf)] + [(n_, np.array(t_)) for n_, t_ in EXTRA.items()] + [("fixed_SSDC", THETA0), ("classical_adaptive", np.array(D[scr][2]))]:
            lP, lC = tracked_modes(pl, th); m = modal_summary(pl, th, lP, lC); gl, gu = F.gain_margins(pl, th)
            rows.append(dict(kind="modal", SCR=scr, controller=name, K=float(th[0]), phi_deg=float(th[1]), zeta_P=m["zeta_P"], zeta_C=m["zeta_C"],
                             min_zeta_all=m["min_zeta_all"], max_re=m["max_re"], gain_margin_lower=gl, gain_margin_upper=gu,
                             spec_met=bool(m["zeta_P"] >= ZP_T - F.TOL and m["min_zeta_all"] >= ZC_T - F.TOL and m["max_re"] <= SIG_GUARD)))
    cands = [("robust_fixed", th_rf)] + [(n_, np.array(t_)) for n_, t_ in EXTRA.items()]
    for cname, thc in cands:
      for scr in F.SCR_TD:
        r = F.sim_td(scr, thc[0], thc[1])
        rows.append(dict(kind="time_domain", SCR=scr, controller=cname, K=float(thc[0]), phi_deg=float(thc[1]),
                         **{k: v for k, v in r.items() if not k.startswith("_")}))
    # robustness: identical perturbation grid as phaseF.robustness (plant + controller realisation)
    for (cname, th_rf), scr in [(c, x) for c in cands for x in F.ROB_SCR]:
        for (group, kind, key, vals, why) in F.ROB_GRID:
            for v in vals:
                over = {key: v} if kind == "plant" else {}; ctl = {key: v} if kind == "ctl" else {}
                r = F.eval_modes(scr, th_rf, over, ctl)
                d = dict(kind="robustness", SCR=scr, group=group, value=v, controller=cname, K=float(th_rf[0]), phi_deg=float(th_rf[1]))
                if r.get("failed"): d.update(failed=True, fail_reason=r["fail_reason"])
                else:
                    d.update(failed=False, zeta_P=r["zeta_P"], zeta_C=r["zeta_C"], min_zeta_all=r["min_zeta_all"], max_re=r["max_re"], stable=r["stable"],
                             tracking_ok=r["tracking_ok"], spec_met=bool(r["stable"] and r["zeta_P"] >= ZP_T - F.TOL and r["zeta_C"] >= ZC_T - F.TOL and r["max_re"] <= SIG_GUARD),
                             spec_met_inequality_all_modes=bool(r["stable"] and r["zeta_P"] >= ZP_T - F.TOL and r["min_zeta_all"] >= ZC_T - F.TOL and r["max_re"] <= SIG_GUARD))
                rows.append(d)
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(RES + "phaseF_robust_fixed_eval.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    json.dump(dict(design_set_SCR=S_DESIGN, objective="max_theta min_SCR min(zeta_P-0.55, zeta_min_all-0.40), s.t. all Re(lambda) <= -1",
                   coarse_grid="K 0.60:0.05:2.00, phi -30:2.5:30 deg", n_coarse=len(coarse), n_coarse_feasible_margin_ge_0=int(n_feasible),
                   coarse_best=dict(theta=list(map(float, best[0])), margin=best[1]), fine_grid="+-0.06 in K (0.01), +-3 deg in phi (0.5)",
                   theta_robust_fixed=TH_RF.tolist(), margin=m_rf, extra_constant_designs_evaluated=EXTRA, margin_of_extra={k: margin(v)[0] for k, v in EXTRA.items()}, per_SCR=[dict(SCR=a, zeta_P=b_, zeta_min_all=c) for a, b_, c in det],
                   design_wall_time_s=t_design, coarse_landscape=[dict(K=float(t[0]), phi_deg=float(t[1]), margin=m) for t, m in res]),
              open(RES + "phaseF_robust_fixed.json", "w"), indent=1)
    print("robust fixed", TH_RF, "margin", m_rf, "feasible coarse", n_feasible, "/", len(coarse), "design time", t_design)


if __name__ == "__main__":
    main()

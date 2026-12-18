"""
J4a — modal evaluation of the J2 designs (no re-tuning) on the extended model variants M0..M4 over the J2 out-of-sample set
(36 SCR x wn {0.8,1,1.2} x X/R {5,10,20} x alpha_c {0.7,1,1.3} x SSDC delay {0.5,1,1.5,2,2.5} ms; scheduling error {-10,0,+10} %).
Three SEPARATE success notions are reported (mandatory check 2):
  nominal damping success : spec (margin >= 0 and max Re <= -1) at the nominal plant (wn=1, X/R=10, alpha_c=1, Td=1 ms, error 0) for each SCR
  robust damping success  : spec met for ALL uncertainty cases at that SCR (and all scheduling errors for scheduled controllers)
  closed-loop stability   : fraction of cases with max Re < 0
M0 must reproduce the J2 evaluation counts (consistency check of the new code).
    python3 -I src/J4_modal.py -> results/J/J4_modal_eval.csv(.gz), results/J/J4_modal_summary.json
"""
import os, sys, json, csv, gzip, time
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
from J4_model import ext_plant, VARIANTS
from J_common import controller, cl_parts, damping_metrics
import J4_controllers as JC

RESJ = JC.RESJ
EV = json.load(open(RESJ + "J2_config.json"))["evaluation_set"]
CTRL = list(JC.FIXED) + list(JC.SCHED)
ERRS = [-0.1, 0.0, 0.1]
_CTL = {}
def ctl(phi, Td):
    k = (round(phi, 9), Td)
    if k not in _CTL: _CTL[k] = controller(phi, Td=Td)
    return _CTL[k]


def task(args):
    variant, scr = args; rows = []
    for wn in EV["wn_mult"]:
        for xr in EV["XR"]:
            for ac in EV["alpha_c_mult"]:
                pl, info = ext_plant(scr, wn, xr, ac, variant)
                for Tdm in EV["Td_ms"]:
                    for name in CTRL:
                        for err in (ERRS if name in JC.SCHED else [0.0]):
                            K, phi = JC.theta_of(name, scr * (1 + err))
                            if K == 0: lam = np.linalg.eigvals(pl[0])
                            else:
                                A0, E, _ = cl_parts(pl, ctl(phi, Tdm * 1e-3)); lam = np.linalg.eigvals(A0 + K * E)
                            d = damping_metrics(lam)
                            rows.append(dict(variant=variant, controller=name, SCR=scr, sched_error=err, wn_mult=wn, XR=xr, alpha_c_mult=ac, Td_ms=Tdm,
                                             K=K, phi_deg=phi, stable=bool(d["max_re"] < 0), max_re=d["max_re"], zeta_all_min=d["zeta_all_min"],
                                             zeta_low_min=d["zeta_low_min"], margin=d["margin"], meets_spec=bool(d["margin"] >= 0 and d["max_re"] <= -1.0),
                                             limits_inactive_at_op=info["limits"]["ok"], iq0=info["iq0"]))
    return rows


def summarise(rows):
    S = {}
    for v in VARIANTS:
        S[v] = {}
        for c in CTRL:
            rr = [r for r in rows if r["variant"] == v and r["controller"] == c]
            per_scr = {}
            for scr in EV["SCR"]:
                rs = [r for r in rr if r["SCR"] == scr]
                nom = [r for r in rs if r["wn_mult"] == 1.0 and r["XR"] == 10.0 and r["alpha_c_mult"] == 1.0 and r["Td_ms"] == 1.0 and r["sched_error"] == 0.0][0]
                per_scr[scr] = dict(nominal=nom["meets_spec"], robust=all(r["meets_spec"] for r in rs), stable_frac=np.mean([r["stable"] for r in rs]),
                                    nominal_stable=nom["stable"])
            S[v][c] = dict(n_cases=len(rr), n_spec=sum(r["meets_spec"] for r in rr), n_stable=sum(r["stable"] for r in rr),
                           n_unstable=sum(not r["stable"] for r in rr),
                           nominal_success_SCR=sum(p["nominal"] for p in per_scr.values()), nominal_stable_SCR=sum(p["nominal_stable"] for p in per_scr.values()),
                           robust_success_SCR=sum(p["robust"] for p in per_scr.values()), n_SCR=len(per_scr),
                           all_stable_SCR=sum(p["stable_frac"] == 1.0 for p in per_scr.values()),
                           robust_success_SCR_list=[s for s, p in per_scr.items() if p["robust"]],
                           nominal_unstable_SCR_list=[s for s, p in per_scr.items() if not p["nominal_stable"]])
    return S


def main():
    t0 = time.time(); jobs = [(v, s) for v in VARIANTS for s in EV["SCR"]]
    with Pool(2) as pool: res = pool.map(task, jobs, chunksize=2)
    rows = [r for rr in res for r in rr]
    with gzip.open(RESJ + "J4_modal_eval.csv.gz", "wt", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    S = summarise(rows)
    # consistency: M0 vs J2 evaluation (same controllers / same cases)
    j2 = {}
    for r in csv.DictReader(open(RESJ + "J2_evaluation.csv")):
        j2.setdefault(r["controller"], [0, 0]); j2[r["controller"]][0] += r["meets_spec"] == "True"; j2[r["controller"]][1] += r["stable"] == "True"
    mapj2 = {"none": "open_loop", "PhaseB_fixed_original": "PhaseB_fixed", "F_robust_fixed": "F_robust_fixed", "F_reviewer_fixed": "F_reviewer_fixed",
             "J2A_robust_fixed": "J2A_robust_fixed", "J2A2_fixed_POSTHOC": "J2A2_nominal_perf_robust_stab"}
    m0 = {c: dict(J4_M0=[S["M0"][c]["n_spec"], S["M0"][c]["n_stable"]], J2=j2.get(mapj2[c])) for c in mapj2}
    for nm, j2n in (("J2B_schedule", "J2B_robust_schedule_err"), ("J2B2_schedule_POSTHOC", "J2B2_schedule_nomperf_err")):
        tot = [sum(j2[j2n + e][i] for e in ("-0.1", "+0.0", "+0.1")) for i in (0, 1)]
        m0[nm] = dict(J4_M0=[S["M0"][nm]["n_spec"], S["M0"][nm]["n_stable"]], J2=tot)
    m0["Classical_adaptive_offline_table"] = dict(J4_M0_err0=[sum(r["meets_spec"] for r in rows if r["variant"] == "M0" and r["controller"] == "Classical_adaptive_offline_table" and r["sched_error"] == 0),
                                                              sum(r["stable"] for r in rows if r["variant"] == "M0" and r["controller"] == "Classical_adaptive_offline_table" and r["sched_error"] == 0)],
                                                  J2=j2["classical_adaptive_equality"])
    lim = dict(all_operating_points_within_limits=bool(all(r["limits_inactive_at_op"] for r in rows)))
    out = dict(summary=S, M0_vs_J2_consistency=m0, limits=lim, n_rows=len(rows), wall_s=time.time() - t0,
               definitions=__doc__)
    json.dump(out, open(RESJ + "J4_modal_summary.json", "w"), indent=1, default=float)
    for v in VARIANTS:
        print(v, {c: (S[v][c]["n_spec"], S[v][c]["n_stable"], S[v][c]["nominal_success_SCR"], S[v][c]["robust_success_SCR"]) for c in CTRL})
    print(json.dumps(m0)); print("wall", time.time() - t0)


if __name__ == "__main__":
    main()

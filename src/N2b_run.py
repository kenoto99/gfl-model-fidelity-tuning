"""N2b - SEPARATE POST-HOC experiment (declared in docs/N/N0_Change_Log.md, 2026-10-12 00:55, before running): re-optimisation of A (SF_ALL)
and B (SSDC_F) on the C05 plant (L + 5 % PCC capacitor, N2_model.CutN2 filt=("C", 0.05)) with the frozen corrected objective, training set,
class P30A, EXP bounds; DE seeds 5001-5005, 4000 evaluations; hold-out and validation on the same C05 plant.
    python3 -I src/N2b_run.py          -> results/N/runs/N2b_*.json, results/N/holdout/N2b_*_holdout.csv
"""
import os, sys, json, csv, time
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
import M_opt as M, K4_2_optimize as O4, N1_objective as N
import K_s3_validate as V3
from N2_model import CutN2
import N1_run as R1

FILT = ("C", 0.05)


def build_c(p, scr, d_us, over=None):
    kw = M.params_to_kw(p, scr); kw.update(over or {}); return CutN2(scr, filt=FILT, Tdi=d_us * 1e-6, **kw)


M.build = build_c; O4.build = build_c            # objective (N1_objective uses M.build), class-P proxies (K4_2_optimize uses O4.build)


def lin_eval_c(p, cases):
    rows = []
    for g, s, d, over in cases:
        over = dict(over)
        try:
            kw = M.params_to_kw(p, s)
            if "Tp_err" in over: e = over.pop("Tp_err"); kw["Tp"] = kw["Tp"] * (1 + e) if kw["pred"] else None
            kw.update(over); c = CutN2(s, filt=FILT, Tdi=d * 1e-6, **kw); c.linearise()
            rho = float(np.abs(np.linalg.eigvals(c.G[3][:2, :2])).max())
            m = dict(zeta=-1.0, alpha=float("inf"), alpha_all=float("inf"), alpha_omega=float("inf"), n_roots=0, f_worst=float("nan")) if rho >= 1.0 else N.case_metrics(c)
            rows.append(dict(group=g, SCR=s, delay_us=d, over=json.dumps(over), valid=True, zeta=m["zeta"], alpha=m["alpha"], alpha_all=m["alpha_all"], alpha_omega=m["alpha_omega"], f_worst_Hz=m["f_worst"], rho=rho, n_roots=m["n_roots"], limits_inactive=c.limits["inactive"]))
        except Exception as e:
            rows.append(dict(group=g, SCR=s, delay_us=d, over=json.dumps(over), valid=False, error=str(e)[:60]))
    ok = [r for r in rows if r["valid"]]; zs = [r["zeta"] for r in ok]; al = [r["alpha_all"] for r in ok]; ao = [r["alpha_omega"] for r in ok if np.isfinite(r["alpha_omega"])]
    summ = dict(min_zeta=float(min(zs)) if zs else np.nan, p10_zeta=float(np.percentile(zs, 10)) if zs else np.nan, max_alpha_all=float(max(al)) if al else np.nan, max_alpha_omega=float(max(ao)) if ao else np.nan,
                n_stable=int(sum(z > 0 for z in zs)), n_wellposed=int(sum(r["rho"] < 1 for r in ok)), n_valid=len(ok), n_cases=len(cases), n_limits_active=int(sum(not r["limits_inactive"] for r in ok)))
    return summ, rows


def wellposed_c(p, xr=10.0):
    """C plant: the PCC voltage is a state, the feed-through is the predictor path alone = the stiff-grid limit of the L-model D11 (grid independent)."""
    r = abs(N.D11(p, 1e12, xr)); return dict(rho_sup=float(r), rho_at_scr_min=float(r), rho_at_scr_max=float(r), rho_stiff=float(r), sigma_min_return_diff=float(1 - r), wellposed=bool(r < 1.0))


N.lin_eval = lin_eval_c; N.wellposed = wellposed_c
R1.N = N; R1.M = M


def job(args):
    kind, arch, seed, tag = args; np.seterr(all="ignore")
    fn = R1.fname(tag, arch, kind, seed)
    if os.path.exists(R1.RESN + "runs/" + fn): return fn
    r = M.de_run(arch, "P30A", seed, 4000, "EXP", tag); return R1.post(r, tag)


if __name__ == "__main__":
    jobs = [("DE", a, s, "N2b") for s in range(5001, 5006) for a in ("SF_ALL", "SSDC_F")]
    with Pool(2) as pool:
        for fn in pool.imap_unordered(job, jobs, chunksize=1): pass
    print("N2b done")

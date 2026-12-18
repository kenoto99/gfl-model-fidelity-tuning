"""O4 response to review issue 1 (POST HOC, declared in O_change_log before running): architecture A optimised on the Phase-N continuous
exact-delay objective WITHOUT the <= 2.5 kHz mode-set cut (all converged roots count), 5 seeds (6101-6105) x 4000 evaluations, same optimiser,
bounds, training set and constraints as N1.  Question: does the no-cut continuous objective also drive T_p to its bound (as the sampled one does)?
Hold-out / validation scored with the sampled metric (O_objective.lin_eval) AND the N1 metric.   -> results/O/runs/O4nocut_*.json
"""
import os, sys, json, csv, time
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np, warnings
from multiprocessing import Pool
import M_opt as M, K4_2_optimize as O4, N1_objective as N, O_objective as OO, K_s3_validate as V3
N.W_NYQ = np.inf                                   # the only change: no Nyquist exclusion in case_metrics
RESO = os.path.join(_HERE, "..", "results", "O") + os.sep
M.RESM = RESO; M.obj = N.obj; O4.evaluate = N.evaluate


def job(seed):
    fn = f"O4nocut_SF_ALL_P30A_DE_s{seed}.json"
    if os.path.exists(RESO + "runs/" + fn): return fn
    np.seterr(all="ignore"); warnings.filterwarnings("ignore")
    r = M.de_run("SF_ALL", "P30A", seed, 4000, "EXP", "O4nocut"); p = r["best"]
    hs, _ = OO.lin_eval(p, V3.holdout_cases()); vs, _ = OO.lin_eval(p, M.validation_cases()); hn, _ = N.lin_eval(p, V3.holdout_cases())
    r.update(holdout=hs, validation=vs, holdout_N1metric=hn, tag="O4nocut"); json.dump(r, open(RESO + "runs/" + fn, "w"), indent=1, default=float)
    print(f"[{time.strftime('%H:%M:%S')}] {fn} train {r['best_obj']:.4f} Tp {p['Tp_us']:.0f} Rv {p['Rv']:.2f} g {p['g']:.2f} hold_samp {hs['min_zeta']:.4f} hold_N1 {hn['min_zeta']:.4f}", flush=True)
    return fn


if __name__ == "__main__":
    with Pool(2) as pool:
        for fn in pool.imap_unordered(job, [6101, 6102, 6103, 6104, 6105]): pass

"""RA / RB resubmission arms (declared 2026-12-18 14:17 UTC in results/R/R_change_log.txt before execution).
  RA: continuous exact-delay objective WITH the Nyquist cut (N1_objective unchanged), architecture A, DE unchanged, seeds 6001-6005 (the
      first five sampled-arm seeds), 4000 evaluations -> results/R/runs/RAseed_SF_ALL_P30A_DE_s600x.json
  RB: O4 no-cut protocol (N.W_NYQ = inf) for B (SSDC_F) and C (SF_PLEAD), seeds 6101-6105, 4000 evaluations -> results/R/runs/O4nocut_<arch>_...
Hold-out / validation scored with the sampled metric (O_objective.lin_eval) and the N1 metric.  Checkpoints every 500 evaluations in
results/R/ckpt (M_opt.de_run, resumable).            python3 -I R_run.py RA|RB
"""
import os, sys, json, time
sys.path.insert(0, "/home/claude/pkgO/src")
import numpy as np, warnings
from multiprocessing import Pool
import M_opt as M, K4_2_optimize as O4, N1_objective as N, O_objective as OO, K_s3_validate as V3

MODE = sys.argv[1]
RESR = "/home/claude/pkgO/results/R/"
for d in ("runs", "ckpt", "holdout"): os.makedirs(RESR + d, exist_ok=True)
M.RESM = RESR; M.obj = N.obj; O4.evaluate = N.evaluate
if MODE == "RB": N.W_NYQ = np.inf
TAG = {"RA": "RAseed", "RB": "O4nocut"}[MODE]
JOBS = {"RA": [("SF_ALL", s) for s in (6001, 6002, 6003, 6004, 6005)],
        "RB": [(a, s) for s in (6101, 6102, 6103, 6104, 6105) for a in ("SSDC_F", "SF_PLEAD")]}[MODE]


def job(args):
    arch, seed = args
    fn = f"{TAG}_{arch}_P30A_DE_s{seed}.json"
    if os.path.exists(RESR + "runs/" + fn): return fn
    np.seterr(all="ignore"); warnings.filterwarnings("ignore")
    r = M.de_run(arch, "P30A", seed, 4000, "EXP", TAG); p = r["best"]
    hs, rows = OO.lin_eval(p, V3.holdout_cases()); vs, _ = OO.lin_eval(p, M.validation_cases()); hn, _ = N.lin_eval(p, V3.holdout_cases())
    r.update(holdout=hs, validation=vs, holdout_N1metric=hn, tag=TAG, mode=MODE, W_NYQ=float(N.W_NYQ))
    json.dump(r, open(RESR + "runs/" + fn, "w"), indent=1, default=float)
    import csv
    with open(RESR + "holdout/" + fn.replace(".json", "_holdout.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=sorted({k for x in rows for k in x})); w.writeheader(); w.writerows(rows)
    print(f"[{time.strftime('%H:%M:%S')}] {fn} train {r['best_obj']:.4f} Tp {p['Tp_us']:.0f} Rv {p['Rv']:.2f} g {p['g']:.2f} hold_samp {hs['min_zeta']:.4f} hold_N1 {hn['min_zeta']:.4f}", flush=True)
    return fn


if __name__ == "__main__":
    with Pool(2) as pool:
        for fn in pool.imap_unordered(job, JOBS): pass
    print("DONE", MODE, flush=True)

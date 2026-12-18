"""Phase O - O1.4 matched optimisation on the SAMPLED-DATA objective (pre-registered: results/O/O0_Frozen_Validation_Protocol.json).
Optimisers unchanged from Phases M/N (M_opt.de_run: rand/1/bin F 0.7 CR 0.9 pop 24, LHS start; M_opt.cma_run), objective re-pointed to O_objective.
Architectures: A SF_ALL, B SSDC_F, C SF_PLEAD (PLL-internal lead damping), D SF_DFF (NEW: delay/feed-forward compensated = SF_ALL + PCC
feed-forward low-pass f_ff + delay-compensation angle trim kth).  Records: results/O/runs/*.json, per-case hold-out/validation results/O/holdout/,
checkpoints results/O/ckpt/.
    python3 -I src/O1_run.py de          # 4 archs x 10 seeds x 4000 (primary)
    python3 -I src/O1_run.py cma         # A, B x 10 seeds x 4000 (secondary, if time allows)
"""
import os, sys, json, csv, time
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np, warnings
from multiprocessing import Pool
import M_opt as M, K4_2_optimize as O4, O_objective as OO, K_s3_validate as V3

RESO = os.path.join(_HERE, "..", "results", "O") + os.sep
for d in ("runs", "holdout", "ckpt"): os.makedirs(RESO + d, exist_ok=True)
M.ARCH["SF_DFF"] = dict(vars=M.INNER + ["pf", "Rv", "Tp_us", "f_ff", "kth"], fixed=dict(pred=True))
M.BOUNDSETS["EXP"].update(f_ff=(50.0, 2500.0), kth=(-0.5, 0.5)); M.LOGV.add("f_ff")
M.RESM = RESO; M.obj = OO.obj
O4.evaluate = lambda p, effort=False, bmin=None, n=5, full=False, idbw=None: OO.evaluate(p, effort, bmin or 30.0, idbw or 50.0)
CLS, BSET, BUDGET = "P30A", "EXP", 4000
SEEDS_DE = list(range(6001, 6011)); SEEDS_CMA = list(range(7001, 7011))
ARCHS = ["SF_ALL", "SSDC_F", "SF_PLEAD", "SF_DFF"]


def fname(tag, arch, opt, seed): return f"{tag}_{arch}_{CLS}_{opt}_s{seed}.json"


def post(r, tag):
    p = r["best"]; t0 = time.time()
    hs, hr = OO.lin_eval(p, V3.holdout_cases()); vs, vr = OO.lin_eval(p, M.validation_cases())
    r["holdout"] = hs; r["validation"] = vs; r["post_wall_s"] = time.time() - t0; r["tag"] = tag
    fn = fname(tag, r["arch"], r["opt"], r["seed"])
    with open(RESO + "holdout/" + fn.replace(".json", "_holdout.csv"), "w", newline="") as fh:
        keys = []; [keys.append(k) for row in hr + vr for k in row if k not in keys]
        w = csv.DictWriter(fh, fieldnames=["set"] + keys); w.writeheader()
        for row in hr: w.writerow(dict(set="holdout", **row))
        for row in vr: w.writerow(dict(set="validation", **row))
    json.dump(r, open(RESO + "runs/" + fn, "w"), indent=1, default=float)
    print(f"[{time.strftime('%H:%M:%S')}] {fn} train {r['best_obj']:.4f} J {r['info'].get('J', float('nan')):.4f} viol {r['info'].get('violation', float('nan')):.3f} "
          f"hold {hs['min_zeta']:.4f} lf {hs['min_zeta_lf']:.4f} stable {hs['n_stable']}/192 K {p.get('K', 0):.3f} wall {r['wall_s']:.0f}s", flush=True)
    return fn


def job(args):
    kind, arch, seed, tag = args
    fn = fname(tag, arch, kind, seed)
    if os.path.exists(RESO + "runs/" + fn): return fn
    np.seterr(all="ignore"); warnings.filterwarnings("ignore")
    r = M.de_run(arch, CLS, seed, BUDGET, BSET, tag) if kind == "DE" else M.cma_run(arch, CLS, seed, BUDGET, BSET, tag)
    return post(r, tag)


def run(jobs):
    t0 = time.time()
    with Pool(2) as pool:
        for fn in pool.imap_unordered(job, jobs, chunksize=1): pass
    print("done", round(time.time() - t0), "s", flush=True)


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "de": run([("DE", a, s, "O1") for s in SEEDS_DE for a in ARCHS])
    elif what == "cma": run([("CMA", a, s, "O1") for s in SEEDS_CMA for a in ("SF_ALL", "SSDC_F")])
    elif what == "smoke": BUDGET = 60; print(job(("DE", sys.argv[2], 9999, "O1smoke")))

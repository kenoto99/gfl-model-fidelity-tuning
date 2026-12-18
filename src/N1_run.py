"""Phase N - N1 matched optimisation runner (pre-registered plan: results/N/N0_Frozen_Protocol.json).
Uses the Phase-M optimisers UNCHANGED (M_opt.de_run / cma_run / nm_cross) with the objective re-pointed to N1_objective (corrected metric +
well-posedness constraint) and the training set CASES extended to 28.  Every run: checkpointed in results/N/ckpt, record in results/N/runs/*.json
(trace, best, info, counts, wall), hold-out (192) and validation (24) evaluated with the corrected metric (per-case rows in results/N/holdout/).
    python3 -I src/N1_run.py plan            # the 60 primary runs (DE 4 archs x 10 seeds, CMA A/B x 10 seeds), 2 workers
    python3 -I src/N1_run.py nm              # NM cross-starts (after the plan)
    python3 -I src/N1_run.py cma_cd          # CMA for C and D (if time allows)
"""
import os, sys, json, csv, time, types
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
import M_opt as M, K4_2_optimize as O4, N1_objective as N
import K_s3_validate as V3

RESN = os.path.join(_HERE, "..", "results", "N") + os.sep
os.makedirs(RESN + "runs", exist_ok=True); os.makedirs(RESN + "holdout", exist_ok=True); os.makedirs(RESN + "ckpt", exist_ok=True)
M.RESM = RESN                                   # checkpoints go to results/N/ckpt
M.obj = N.obj                                   # corrected objective for de_run / cma_run / nm_cross
O4.evaluate = N.evaluate                        # finish() re-evaluates the winner through O4.evaluate: same corrected objective (full metrics)
CLS, BSET, BUDGET = "P30A", "EXP", 4000
SEEDS_DE = list(range(3001, 3011)); SEEDS_CMA = list(range(4001, 4011))
ARCHS = ["SF_ALL", "SSDC_F", "SF_PLEAD", "SF_PLUS"]


def fname(tag, arch, opt, seed): return f"{tag}_{arch}_{CLS}_{opt}_s{seed}.json"


def post(r, tag):
    p = r["best"]; t0 = time.time()
    hs, hr = N.lin_eval(p, V3.holdout_cases()); vs, vr = N.lin_eval(p, M.validation_cases())
    r["holdout"] = hs; r["validation"] = vs; r["post_wall_s"] = time.time() - t0; r["tag"] = tag
    fn = fname(tag, r["arch"], r["opt"].replace(":", "-"), r["seed"])
    with open(RESN + "holdout/" + fn.replace(".json", "_holdout.csv"), "w", newline="") as fh:
        keys = []; [keys.append(k) for row in hr + vr for k in row if k not in keys]
        w = csv.DictWriter(fh, fieldnames=["set"] + keys); w.writeheader()
        for row in hr: w.writerow(dict(set="holdout", **row))
        for row in vr: w.writerow(dict(set="validation", **row))
    json.dump(r, open(RESN + "runs/" + fn, "w"), indent=1, default=float)
    print(f"[{time.strftime('%H:%M:%S')}] {fn} train {r['best_obj']:.4f} J {r['info'].get('J', float('nan')):.4f} hold {hs['min_zeta']:.4f} K {p.get('K', 0):.3f} rho {r['info'].get('rho_sup', float('nan')):.3f} wall {r['wall_s']:.0f}s", flush=True)
    return fn


def job(args):
    kind, arch, seed, tag = args
    fn = fname(tag, arch, kind, seed)
    if os.path.exists(RESN + "runs/" + fn): return fn
    np.seterr(all="ignore")
    if kind == "DE": r = M.de_run(arch, CLS, seed, BUDGET, BSET, tag)
    else: r = M.cma_run(arch, CLS, seed, BUDGET, BSET, tag)
    return post(r, tag)


def plan(archs_de=ARCHS, archs_cma=("SF_ALL", "SSDC_F"), tag="N1"):
    jobs = [("DE", a, s, tag) for s in SEEDS_DE for a in archs_de[:2]] + [("DE", a, s, tag) for s in SEEDS_DE for a in archs_de[2:]] + [("CMA", a, s, tag) for s in SEEDS_CMA for a in archs_cma]
    t0 = time.time()
    with Pool(2) as pool:
        for fn in pool.imap_unordered(job, jobs, chunksize=1): pass
    print("plan done", time.time() - t0)


def nm(tag="N1"):
    R = [json.load(open(RESN + "runs/" + f)) for f in os.listdir(RESN + "runs") if f.startswith(tag + "_") and "_DE_" in f]
    def winner(arch): return max([r for r in R if r["arch"] == arch], key=lambda r: r["best_obj"])["best"]
    wA, wB = winner("SF_ALL"), winner("SSDC_F")
    start_B = dict(wA, K=0.5 * (M.EXP["K"][0] + M.EXP["K"][1]), phi=0.0, fll=38.0)
    rA = M.nm_cross("SF_ALL", CLS, {k: v for k, v in wB.items() if k not in ("K", "phi", "fll")}, 1000, BSET, tag, "fromSSDCbest_K0"); post(rA, tag)
    rB = M.nm_cross("SSDC_F", CLS, start_B, 1000, BSET, tag, "fromSFbest_addSSDC"); post(rB, tag)


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "plan"
    if what == "plan": plan()
    elif what == "nm": nm()
    elif what == "cma_cd":
        with Pool(2) as pool: list(pool.imap_unordered(job, [("CMA", a, s, "N1") for s in SEEDS_CMA for a in ("SF_PLEAD", "SF_PLUS")], chunksize=1))
    elif what == "smoke":
        BUDGET = 60; SEEDS_DE = [9]; print(job(("DE", "SSDC_F", 9, "SMOKE")))

"""Phase M optimisation job runner (M1-M3 per results/M/M0_Preregistered_Protocol.json).
  python3 -I src/M_run.py main     -> DE/CMA queue (resumable; finished runs are skipped)
  python3 -I src/M_run.py cross    -> Nelder-Mead cross-starts (after 'main')
  python3 -I src/M_run.py post     -> hold-out, validation and exact-delay checks for every run winner -> results/M/M1_All_Runs.csv etc.
Each run is written to results/M/runs/<tag>_<arch>_<cls>_<opt>_s<seed>.json."""
import os, sys, json, time, glob, csv
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
import M_opt as M

RUNS = M.RESM + "runs" + os.sep; os.makedirs(RUNS, exist_ok=True)
DE_SEEDS = list(range(1001, 1011)); CMA_SEEDS = list(range(2001, 2006)); BUDGET = 4000
COST = {"SSDC_F": 1.7, "SF_ALL": 1.0, "SF_PLEAD": 1.1, "SF_PLUS": 1.2}


def jobs_main():
    J = []
    J += [("M1", a, "P30A", "DE", s, "BASE") for a in ("SF_ALL", "SSDC_F") for s in DE_SEEDS]
    J += [("M2", a, "P30A", "DE", s, "EXP") for a in ("SF_ALL", "SSDC_F") for s in DE_SEEDS]
    J += [("M3", a, "P30A", "DE", s, "EXP") for a in ("SF_PLEAD", "SF_PLUS") for s in DE_SEEDS]
    J += [("M1", a, "P30A", "CMA", s, "BASE") for a in ("SF_ALL", "SSDC_F") for s in CMA_SEEDS]
    J += [("M1", a, "R", "DE", s, "BASE") for a in ("SF_ALL", "SSDC_F") for s in DE_SEEDS]
    return J


def fname(tag, arch, cls, opt, seed): return RUNS + f"{tag}_{arch}_{cls}_{opt.replace(':', '-')}_s{seed}.json"


def run_job(j):
    tag, arch, cls, opt, seed, bset = j; fn = fname(tag, arch, cls, opt, seed)
    if os.path.exists(fn): return fn
    t0 = time.time()
    try:
        r = (M.de_run if opt == "DE" else M.cma_run)(arch, cls, seed, BUDGET, bset, tag)
    except Exception as e:
        r = dict(tag=tag, arch=arch, cls=cls, seed=seed, opt=opt, bset=bset, failed=True, error=repr(e)[:300])
    json.dump(r, open(fn, "w"), default=float)
    print(f"{tag} {arch:9s} {cls:4s} {opt:3s} s{seed} {bset} best {r.get('best_obj', float('nan')):.4f} plateau {r.get('plateaued')} at_bound {r.get('at_bound')} {time.time() - t0:.0f}s", flush=True)
    return fn


def main():
    J = jobs_main()
    with Pool(2) as pool:
        for _ in pool.imap(run_job, J, chunksize=1): pass


def load(tag=None, arch=None, cls=None, opt=None, bset=None):
    out = []
    for fn in sorted(glob.glob(RUNS + "*.json")):
        r = json.load(open(fn))
        if r.get("failed"): continue
        if all(v is None or r.get(k) == v for k, v in dict(tag=tag, arch=arch, cls=cls, opt=opt, bset=bset).items()): out.append(r)
    return out


def cross_job(j):
    tag, arch, cls, bset, start, label = j; fn = fname(tag, arch, cls, "NM:" + label, 0)
    if os.path.exists(fn): return fn
    r = M.nm_cross(arch, cls, start, 500, bset, tag, label); json.dump(r, open(fn, "w"), default=float)
    print(f"NM {tag} {arch} {cls} {label}: start {r['start_obj']:.4f} -> {r['best_obj']:.4f}", flush=True); return fn


def cross():
    J = []
    for tag, bset in (("M1", "BASE"), ("M2", "EXP")):
        F = max(load(tag, "SSDC_F", "P30A", "DE", bset), key=lambda r: r["best_obj"]); S = max(load(tag, "SF_ALL", "P30A", "DE", bset), key=lambda r: r["best_obj"])
        J.append((tag, "SF_ALL", "P30A", bset, dict(F["best"], K=0.0), "fromSSDCbest_K0"))
        J.append((tag, "SSDC_F", "P30A", bset, dict(S["best"], K=0.1, phi=-30.0, fll=20.0), "fromSFbest_addSSDC"))
    with Pool(2) as pool: list(pool.imap(cross_job, J, chunksize=1))


def post_task(fn):
    r = json.load(open(fn))
    if r.get("failed"): return None
    p = r["best"]; t0 = time.time(); h = M.holdout(p); v = M.validation(p)
    rec = dict(file=os.path.basename(fn), tag=r["tag"], arch=r["arch"], cls=r["cls"], opt=r["opt"], bset=r["bset"], seed=r["seed"], n_eval=r["n_eval"], wall_s=r["wall_s"],
               train_obj=r["best_obj"], train_J=r["info"].get("J"), violation=r["info"].get("violation"), plateaued=r.get("plateaued"), gain_last_25pct=r.get("gain_last_25pct"),
               best_at_1000=r.get("best_at_1000"), best_at_2000=r.get("best_at_2000"), n_infeasible=r["n_infeasible"], n_failed=r["n_failed"], feasible_frac=r["feasible_frac"],
               at_bound=";".join(r.get("at_bound", [])), K=p.get("K", 0.0),
               hold_min_zeta=h["min_zeta"], hold_p10_zeta=h["p10_zeta"], hold_stable=h["n_stable"], hold_valid=h["n_valid"], hold_limits_active=h["n_limits_active"],
               val_min_zeta=v["min_zeta"], val_stable=v["n_stable"], u_gain=r["info"].get("u_gain"), pll_bw=r["info"].get("pll_bw_meas_Hz"), id_bw_weak=r["info"].get("id_bw_WEAK_Hz"),
               params=json.dumps({k: (round(x, 5) if isinstance(x, float) else x) for k, x in p.items()}))
    return rec


def post():
    fns = sorted(glob.glob(RUNS + "*.json"))
    with Pool(2) as pool: rows = [r for r in pool.map(post_task, fns, chunksize=4) if r]
    keys = list(rows[0].keys())
    with open(M.RESM + "M1_All_Runs.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    with open(M.RESM + "M1_Convergence_Traces.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["tag", "arch", "cls", "opt", "bset", "seed", "n_eval", "best_so_far", "candidate_obj", "candidate_violation"])
        for fn in fns:
            r = json.load(open(fn))
            if r.get("failed"): continue
            for t in r["trace"]: w.writerow([r["tag"], r["arch"], r["cls"], r["opt"], r["bset"], r["seed"]] + t)
    print("post rows", len(rows))


if __name__ == "__main__":
    t0 = time.time(); {"main": main, "cross": cross, "post": post}[sys.argv[1]](); print("wall", time.time() - t0)

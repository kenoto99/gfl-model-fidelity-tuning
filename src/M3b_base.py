"""M3b POST-HOC experiment (declared in docs/M/M0_Change_Log.md at 18:50 on 2026-10-10, before running): the M3 strong SSDC-free baselines
SF_PLEAD and SF_PLUS at the BASE bounds (where SSDC_F holds its +0.056 training / +0.010 hold-out advantage over SF_ALL), DE seeds 1001-1005,
4000 evaluations, class P30A.  Question: does PLL-internal damping (lead) or a PLL notch close the BASE-bound gap without an SSDC?
Exploratory (5 seeds); evaluated on hold-out and validation exactly as the M1 runs.  Output: results/M/runs/M3b_*.json, results/M/M3b_summary.csv"""
import os, sys, json, csv, time
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
from multiprocessing import Pool
import M_opt as M, M_run as R


def job(j):
    arch, seed = j; fn = R.fname("M3b", arch, "P30A", "DE", seed)
    if os.path.exists(fn): return fn
    t0 = time.time(); r = M.de_run(arch, "P30A", seed, 4000, "BASE", "M3b"); json.dump(r, open(fn, "w"), default=float)
    print(f"M3b {arch} s{seed} best {r['best_obj']:.4f} plateau {r['plateaued']} at_bound {r['at_bound']} {time.time()-t0:.0f}s", flush=True); return fn


def main():
    J = [(a, s) for a in ("SF_PLEAD", "SF_PLUS") for s in range(1001, 1006)]
    with Pool(2) as pool: fns = list(pool.imap(job, J, chunksize=1))
    with Pool(2) as pool: rows = [r for r in pool.map(R.post_task, fns, chunksize=1) if r]
    with open(M.RESM + "M3b_summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    for r in rows: print(r["arch"], r["seed"], "train %.4f hold %.4f val %.4f" % (r["train_obj"], r["hold_min_zeta"], r["val_min_zeta"]), r["at_bound"], flush=True)


if __name__ == "__main__":
    main()

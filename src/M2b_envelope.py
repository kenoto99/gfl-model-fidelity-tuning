"""M2b POST-HOC experiment (declared in docs/M/M0_Change_Log.md at 15:02 before running): EXP bounds with the training set extended by
4 strong-grid cases (SCR 4.5 x inner delay {100, 200, 300, 450} us).  SF_ALL and SSDC_F, DE seeds 3001-3005, 4000 evaluations.
Exploratory: cannot by itself produce verdict A.  Outputs results/M/runs/M2b_*.json (same format as M_run) and results/M/M2b_summary.csv."""
import os, sys, json, glob, csv, time
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
import K4_2_optimize as O4
EXTRA = [(4.5, d, {}) for d in (100, 200, 300, 450)]
O4.CASES = list(O4.CASES) + EXTRA                       # 29 training cases for this experiment only
import M_opt as M, M_run as R


def job(j):
    arch, seed = j; fn = R.fname("M2b", arch, "P30A", "DE", seed)
    if os.path.exists(fn): return fn
    t0 = time.time(); r = M.de_run(arch, "P30A", seed, 4000, "EXP", "M2b"); r["training_cases"] = len(O4.CASES); json.dump(r, open(fn, "w"), default=float)
    print(f"M2b {arch} s{seed} best {r['best_obj']:.4f} at_bound {r['at_bound']} K {r['best'].get('K', 0):.3f} {time.time()-t0:.0f}s", flush=True); return fn


def main():
    assert len(O4.CASES) == 29
    J = [(a, s) for a in ("SSDC_F", "SF_ALL") for s in range(3001, 3006)]
    with Pool(2) as pool: fns = list(pool.imap(job, J, chunksize=1))
    import K_s3_validate as V3
    rows = []
    for fn in fns:
        r = json.load(open(fn)); p = r["best"]; h = M.holdout(p); v = M.validation(p)
        hc = [c for c in V3.holdout_cases() if c[1] < 4.0]; h3 = M.lin_eval(p, hc)
        rows.append(dict(arch=r["arch"], seed=r["seed"], train_obj_29=r["best_obj"], K=p.get("K", 0.0), hold_min_zeta=h["min_zeta"], hold_unstable=h["n_cases"] - h["n_stable"],
                         hold_min_zeta_SCR_lt4=h3["min_zeta"], hold_unstable_SCR_lt4=h3["n_cases"] - h3["n_stable"], val_min_zeta=v["min_zeta"], at_bound=";".join(r["at_bound"]),
                         plateaued=r["plateaued"], params=json.dumps({k: (round(x, 4) if isinstance(x, float) else x) for k, x in p.items()})))
    with open(M.RESM + "M2b_summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    for r in rows: print({k: v for k, v in r.items() if k != "params"})


if __name__ == "__main__":
    main()

"""Stage 4 — K4.2 sensitivity class P30A (= P30 + P4: active-current -3 dB bandwidth >= 50 Hz at SCR 3.0 and 1.25) for the decisive pair
ALL_SSDCfree vs F_ALL+SSDC, 3 seeds, same budget.  P4 was added after the K4.1 audit (K4_1 Sec. 3 finding 4) and before any K4.2 result was
examined; the comparators table is also recomputed with the P30A violation column.
    python3 -I src/K4_2_sensP4.py -> results/K/K4_opt_runs_P4.json, K4_opt_best_P4.csv, K4_comparators.csv (rewritten with the P30A column)"""
import os, sys, json
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
from multiprocessing import Pool
import K4_2_optimize as O4
if __name__ == "__main__":
    comp = O4.comparators(); O4.wcsv("K4_comparators.csv", comp)
    jobs = [(a, "P30A", s, O4.BUDGET) for a in O4.SENS_ARCHS for s in O4.SEEDS]
    with Pool(2) as pool: res = pool.map(O4.de_run, jobs, chunksize=1)
    json.dump(res, open(O4.RESK + "K4_opt_runs_P4.json", "w"), indent=1, default=float)
    keys = ["arch", "cls", "seed", "budget", "best_obj", "n_failed", "n_infeasible", "wall_s"]
    rows = [dict({k: r[k] for k in keys}, **{k: r["info"].get(k) for k in r["info"] if k != "failed"}, **{"p_" + k: v for k, v in r["best"].items()}) for r in res]
    O4.wcsv("K4_opt_best_P4.csv", rows)

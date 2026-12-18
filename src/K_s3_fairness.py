"""
Stage 3 — POST-HOC fairness extension (declared after Task 1 showed that the SSDC-free performance-class winners sit on the PLL-damping
upper bound z_pll = 1.0 and that, by continuation, the SSDC acts on the slow PLL-synchronisation root family).  Re-runs the decisive
SSDC-free and SSDC architectures with the PLL damping bound widened to [0.5, 2.0] (same budget, same seeds, same objective), so that the
SSDC is not credited with damping the SSDC-free designs could have obtained from the PLL itself.
    python3 -I src/K_s3_fairness.py -> results/K/S3_fairness_runs.json, S3_fairness_best.csv
"""
import os, sys, json, csv
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
from multiprocessing import Pool
import K_s3_optimize as O

O.BOUNDS["z_pll"] = (0.5, 2.0)
NEW = {"F5_g+all_zwide": "F5_g+all", "S3_all+SSDC_sat_zwide": "S3_all+SSDC_sat", "F5P_g+all_perf_zwide": "F5P_g+all_perf",
       "S3P_all+SSDC_sat_perf_zwide": "S3P_all+SSDC_sat_perf", "F1P_g_perf_zwide": "F1P_g_perf", "S2P_g+SSDC_sat_perf_zwide": "S2P_g+SSDC_sat_perf"}
for n, base in NEW.items(): O.ARCH[n] = dict(O.ARCH[base])

if __name__ == "__main__":
    jobs = [(n, s, O.BUDGET) for n in NEW for s in O.SEEDS]
    with Pool(2) as pool: res = pool.map(O.de_run, jobs, chunksize=1)
    json.dump(dict(note=__doc__, z_pll_bounds=O.BOUNDS["z_pll"], runs=res), open(O.RESK + "S3_fairness_runs.json", "w"), indent=1, default=float)
    with open(O.RESK + "S3_fairness_best.csv", "w", newline="") as f:
        keys = ["arch", "seed", "best_obj", "J", "u_gain"] + list(O.BOUNDS) + ["pred"]
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader()
        for r in res: w.writerow({"arch": r["arch"], "seed": r["seed"], "best_obj": r["best_obj"], "J": r["info"].get("J"), "u_gain": r["info"].get("u_gain"),
                                  **{k: r["best"].get(k) for k in list(O.BOUNDS) + ["pred"]}})
    for r in res: print(r["arch"], r["seed"], round(r["best_obj"], 4), {k: round(v, 3) for k, v in r["best"].items() if not isinstance(v, bool)})

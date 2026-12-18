"""Stage 3 — seed robustness of the hold-out comparison: linear hold-out (same 192 conditions) for EVERY seed's winner (and the 2x-budget
runs) of the decisive architectures, so that the SSDC-vs-SSDC-free comparison does not rest on one optimiser seed.
    python3 -I src/K_s3_seed_holdout.py -> results/K/S3_seed_holdout.csv"""
import os, sys, json, csv
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
import K_s3_validate as V
RESK = V.RESK
runs = json.load(open(RESK + "S3_opt_runs.json"))
ARCHS = ["F1_g", "F4_g+pred", "F5_g+all", "S1_g+SSDC", "S2_g+SSDC_sat", "S3_all+SSDC_sat", "F1P_g_perf", "F5P_g+all_perf", "S2P_g+SSDC_sat_perf", "S3P_all+SSDC_sat_perf"]
D = {f"{r['arch']}|s{r['seed']}|B{r['budget']}": r["best"] for r in runs if r["arch"] in ARCHS}
if os.path.exists(RESK + "S3_fairness_runs.json"):                      # POST-HOC widened-PLL-damping runs (K_s3_fairness.py)
    fr = json.load(open(RESK + "S3_fairness_runs.json"))["runs"]; runs = runs + fr
    D.update({f"{r['arch']}|s{r['seed']}|B{r['budget']}": r["best"] for r in fr})
V.designs = lambda: D


def task(n):
    rows = []
    for g, s, d, over in V.holdout_cases():
        try:
            c = V.mk(D[n], s, d, **over); c.linearise(); m, z = V.screen(c); rows.append(dict(z=z, m=m, group=g))
        except Exception:
            rows.append(dict(z=np.nan, m=np.nan, group=g))
    z = np.array([r["z"] for r in rows]); ok = np.isfinite(z)
    return dict(design=n, arch=n.split("|")[0], seed=n.split("|")[1], budget=n.split("|")[2], train_J=None, valid=int(ok.sum()), stable=int(np.sum(np.array([r["m"] for r in rows])[ok] < 0)),
                min_zeta=float(np.nanmin(z)), p10_zeta=float(np.nanpercentile(z, 10)), min_zeta_H2=float(np.nanmin([r["z"] for r in rows if r["group"] == "H2_param_uncert"])),
                min_zeta_H1=float(np.nanmin([r["z"] for r in rows if r["group"] == "H1_scr_delay"])), K=D[n].get("K"))


if __name__ == "__main__":
    with Pool(2) as pool: res = pool.map(task, sorted(D), chunksize=1)
    tj = {f"{r['arch']}|s{r['seed']}|B{r['budget']}": r["info"]["J"] for r in runs}
    for r in res: r["train_J"] = tj[r["design"]]
    with open(RESK + "S3_seed_holdout.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(res[0])); w.writeheader(); w.writerows(res)
    for r in res: print(r)

"""Stage 3 — SSDC ablation at fixed inner design: for every SSDC-enabled winner (all seeds, incl. 2x budget) and for B4, evaluate the SAME
design with the SSDC removed (K = 0): training J (30 cases) and the 192-condition hold-out.  Isolates the SSDC's own contribution from
the different inner/FF parameters the joint optimiser found.
    python3 -I src/K_s3_ablation.py -> results/K/S3_ssdc_ablation.csv"""
import os, sys, json, csv
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
import K_s3_optimize as O
import K_s3_validate as V
RESK = O.RESK
runs = json.load(open(RESK + "S3_opt_runs.json"))
D = {f"{r['arch']}|s{r['seed']}|B{r['budget']}": r["best"] for r in runs if r["arch"].startswith("S")}
D["B4_Rff_g0.75+SSDC"] = O.BASELINES["B4_Rff_g0.75+SSDC"]
if os.path.exists(RESK + "S3_fairness_runs.json"):
    for r in json.load(open(RESK + "S3_fairness_runs.json"))["runs"]:
        if r["arch"].startswith("S"): D[f"{r['arch']}|s{r['seed']}|B{r['budget']}"] = r["best"]


def hold(p):
    z = []; m = []
    for g, s, d, over in V.holdout_cases():
        try:
            c = V.mk(p, s, d, **over); c.linearise(); a, b = V.screen(c); z.append(b); m.append(a)
        except Exception:
            z.append(np.nan); m.append(np.nan)
    z = np.array(z); return float(np.nanmin(z)), float(np.nanpercentile(z, 10)), int(np.nansum(np.array(m) < 0))


def task(n):
    p = D[n]; p0 = dict(p, K=0.0)
    J1 = O.evaluate(p, effort=True)[1]; J0 = O.evaluate(p0)[1]
    h1 = hold(p); h0 = hold(p0)
    return dict(design=n, K=p.get("K"), phi=p.get("phi"), fll=p.get("fll"), g=p.get("g"), u_gain=J1.get("u_gain"), J_train_with=J1["J"], J_train_without=J0["J"],
                dJ_train=J1["J"] - J0["J"], hold_min_with=h1[0], hold_min_without=h0[0], d_hold_min=h1[0] - h0[0], hold_p10_with=h1[1], hold_p10_without=h0[1],
                hold_stable_with=h1[2], hold_stable_without=h0[2])


if __name__ == "__main__":
    with Pool(2) as pool: res = pool.map(task, sorted(D), chunksize=1)
    with open(RESK + "S3_ssdc_ablation.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(res[0])); w.writeheader(); w.writerows(res)
    for r in res: print(f"{r['design']:40s} K={r['K']:.3f} trainJ {r['J_train_without']:.3f}->{r['J_train_with']:.3f} hold {r['hold_min_without']:.3f}->{r['hold_min_with']:.3f}  stable {r['hold_stable_without']}->{r['hold_stable_with']}")

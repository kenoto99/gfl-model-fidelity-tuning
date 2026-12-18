"""L3 linear hold-out (the Stage-3 hold-out set, 192 conditions, declared before any Stage-3/4/L result) for every L3 DE seed winner of
ALL / D / E / F / G in classes R and P30A, plus the K=0-polished variants of the SSDC winners (L3_ablation).  Same code as K4_3 (holdout_task).
Output: results/L/L3_holdout_linear.csv, L3_holdout_summary.json, L3_holdout_pairs.csv"""
import os, sys, json, csv
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
from K4_3_validate import holdout_task
from L3_optimize import RESL, wcsv


def main():
    de = json.load(open(RESL + "L3_de_runs.json")); D = {}
    for r in de:
        if r["arch"] in ("ALL_SSDCfree", "D_g+pred", "E_ALL+fixedSSDC", "F_ALL+SSDC", "G_ALL+schedSSDC") and r["best_obj"] > -0.5: D[f"{r['arch']}|{r['cls']}|s{r['seed']}"] = r["best"]
    for r in csv.DictReader(open(RESL + "L3_ablation.csv")):
        p = json.loads(r["K0_polished_params"]); p["pred"] = True; D[f"{r['arch']}|{r['cls']}|s{r['seed']}|K0pol"] = p
    with Pool(2) as pool: res = pool.map(holdout_task, [(n, D[n]) for n in sorted(D)], chunksize=1)
    rows = [x for _, rr, _ in res for x in rr]; wcsv("L3_holdout_linear.csv", rows)
    S = {n: s for n, _, s in res}; json.dump(S, open(RESL + "L3_holdout_summary.json", "w"), indent=1)
    # paired by seed: SSDC arch minus ALL, min zeta over the 192 common conditions (group H6 excluded for G)
    out = []
    for c in ("R", "P30A"):
        for a in ("F_ALL+SSDC", "G_ALL+schedSSDC", "E_ALL+fixedSSDC", "D_g+pred"):
            for s in (11, 22, 33, 44, 55):
                k1, k2 = f"{a}|{c}|s{s}", f"ALL_SSDCfree|{c}|s{s}"
                if k1 in S and k2 in S:
                    z1 = min(v["min_zeta"] for g, v in S[k1]["by_group"].items() if g != "H6_scr_est_err"); z2 = S[k2]["min_zeta"]
                    rec = dict(cls=c, arch=a, seed=s, hold_min_zeta=z1, ALL_hold_min_zeta=z2, diff=z1 - z2, stable=S[k1]["stable"], n=S[k1]["n"])
                    kk = f"{a}|{c}|s{s}|K0pol"
                    if kk in S: rec["K0pol_hold_min_zeta"] = S[kk]["min_zeta"]; rec["diff_vs_K0pol"] = z1 - S[kk]["min_zeta"]
                    out.append(rec)
    wcsv("L3_holdout_pairs.csv", out)
    for o in out: print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in o.items()})


if __name__ == "__main__":
    main()

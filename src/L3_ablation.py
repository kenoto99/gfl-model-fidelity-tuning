"""L3 attribution ablation (added after the L3 DE results were examined — POST-HOC, labelled): for every F_ALL+SSDC and G_ALL+schedSSDC
seed winner, (a) evaluate the SAME inner-loop/PLL/feed-forward/Rv/predictor parameters with the SSDC removed (K = 0; K0 = K1 = 0),
(b) Nelder-Mead-polish that K = 0 design inside the ALL_SSDCfree variable set (250 evals), and (c) compare with the SSDC winner and
with the ALL_SSDCfree DE winners.  Question: how much of the SSDC architecture's objective is attributable to the SSDC itself, and how much
to an inner-loop design that the SSDC-free optimiser did not find?  Output: results/L/L3_ablation.csv"""
import os, sys, json, csv
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
from K4_2_optimize import evaluate, ARCH, CLASSES
from L3_optimize import codec, nm_task, RESL, wcsv


def task(args):
    r = args; a, c = r["arch"], r["cls"]; bmin = CLASSES[c].get("bmin"); idbw = CLASSES[c].get("idbw"); p = dict(r["best"])
    p0 = {k: v for k, v in p.items() if k not in ("K", "K0", "K1", "phi", "fll", "sched")}; p0["pred"] = True
    f_ssdc, i_ssdc = evaluate(p, True, bmin, idbw=idbw); f_k0, i_k0 = evaluate(p0, False, bmin, idbw=idbw)
    V, decode, encode = codec("ALL_SSDCfree"); z0 = encode(p0)
    nm = nm_task(("ALL_SSDCfree", c, f"from_{a}_s{r['seed']}", z0.tolist(), 250))
    return dict(arch=a, cls=c, seed=r["seed"], obj_ssdc=float(f_ssdc), J_ssdc=i_ssdc.get("J"), K=p.get("K", p.get("K0")), obj_K0_same_inner=float(f_k0), J_K0_same_inner=i_k0.get("J"), viol_K0=i_k0.get("violation"),
                obj_K0_polished=nm.get("best_obj"), J_K0_polished=nm.get("info", {}).get("J"), ssdc_minus_K0=float(f_ssdc - f_k0), ssdc_minus_K0_polished=float(f_ssdc - nm.get("best_obj", np.nan)),
                K0_polished_params=json.dumps({k: round(v, 4) for k, v in nm.get("best", {}).items() if not isinstance(v, bool)}))


def main():
    de = json.load(open(RESL + "L3_de_runs.json")); jobs = [r for r in de if r["arch"] in ("F_ALL+SSDC", "G_ALL+schedSSDC") and r["best_obj"] > -0.5]
    with Pool(2) as pool: rows = pool.map(task, jobs, chunksize=1)
    de_all = {(r["cls"]): max(x["best_obj"] for x in de if x["arch"] == "ALL_SSDCfree" and x["cls"] == r["cls"]) for r in rows}
    for r in rows: r["ALL_DE_best"] = de_all[r["cls"]]; r["K0_polished_minus_ALL_DE_best"] = r["obj_K0_polished"] - de_all[r["cls"]]
    wcsv("L3_ablation.csv", rows)
    for r in rows: print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items() if k != "K0_polished_params"})


if __name__ == "__main__":
    main()

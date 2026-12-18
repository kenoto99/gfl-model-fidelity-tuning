"""POST HOC (N0_Change_Log ~05:45 10-13): EMT ablation of the low-feed-forward basin (review S2-1).  -> results/N/N3_basin_ablation.csv"""
import os, sys, json, csv, time
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
import N3_emt as E
from N3_run import run_of, mp_modes
RESN = os.path.join(_HERE, "..", "results", "N") + os.sep; TS = 200e-6; TE = 1.0


def main():
    D = {}
    b = json.load(open(RESN + "runs/N1_SSDC_F_P30A_CMA_s4009.json"))["best"]; D["B_CMA_s4009_K0.59"] = b; D["B_CMA_s4009_K0"] = dict(b, K=0.0)
    for lab, f in (("SF_ALL_NM_from_Bbasin", "N1PH_SF_ALL_P30A_NM-fromCMA_SSDCbest_K0_s0"), ("SF_PLEAD_NM_from_Bbasin", "N1PH_SF_PLEAD_P30A_NM-fromCMA_SSDCbest_K0_leadoff_s0"),
                   ("A_DE_s3005", "N1_SF_ALL_P30A_DE_s3005"), ("A_CMA_s4006", "N1_SF_ALL_P30A_CMA_s4006")):
        D[lab] = json.load(open(RESN + f"runs/{f}.json"))["best"]
    rows = []
    for nx in (1, 2):
        runs, meta = [], []
        for lab, p in D.items():
            for scr in (5.0, 1.25): runs.append(run_of(p, scr, ("L",), ("phase", 2.0))); meta.append((lab, scr))
        t0 = time.time(); tw = E.simulate(runs, T=1.15, Ts=TS, nsub=100, t_event=TE, switching=False, extra_delay=nx); print("EMT", nx, round(time.time() - t0), "s", flush=True)
        tc = tw["tc"]; seg = (tc >= TE) & (tc <= TE + 0.03)
        for i, (lab, scr) in enumerate(meta):
            zs, fs = [], []
            for M in (8, 12, 16):
                comps = [c for c in mp_modes(tw["vcmd_q"][seg, i], TS, M=M) if 150 <= c["f_Hz"] <= 2500]
                if comps: c = min(comps, key=lambda c: c["zeta"]); zs.append(c["zeta"]); fs.append(c["f_Hz"])
            rows.append(dict(design=lab, SCR=scr, T_di_us=(1.5 + nx) * TS * 1e6, min_zeta_min=float(min(zs)) if zs else np.nan, min_zeta_median=float(np.median(zs)) if zs else np.nan,
                             f_of_min_Hz=float(fs[int(np.argmin(zs))]) if zs else np.nan, alive=bool(tw["alive"][i])))
            print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in rows[-1].items()}, flush=True)
    with open(RESN + "N3_basin_ablation.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    np.seterr(all="ignore"); main()

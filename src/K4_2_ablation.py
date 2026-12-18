"""Stage 4 — SSDC switched off (K = 0, or K0 = K1 = 0) in every SSDC-enabled K4.2 winner (all seeds, all classes): training J and the
192-condition hold-out with and without the SSDC, at the SAME inner-loop/feed-forward/PLL parameters.  This isolates the SSDC's own
contribution inside each co-designed controller (it does not measure the incremental value over an independently optimised SSDC-free design).
    python3 -I src/K4_2_ablation.py -> results/K/K4_ssdc_ablation.csv"""
import os, sys, json
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
import K4_2_optimize as O4, K4_3_validate as K3v, K_s3_validate as V3


def task(args):
    name, p = args; p0 = dict(p, K=0.0, K0=0.0, K1=0.0, sched=False)
    J1 = O4.evaluate(p, effort=True, full=True)[1]; J0 = O4.evaluate(p0, effort=False, full=True)[1]
    h1 = K3v.holdout_task((name, p))[2]; h0 = K3v.holdout_task((name + "|K0", p0))[2]
    return dict(design=name, K=p.get("K"), K0=p.get("K0"), K1=p.get("K1"), effort=J1.get("u_gain"), J_with=J1["J"], J_without=J0["J"], dJ=J1["J"] - J0["J"],
                hold_min_with=h1["min_zeta"], hold_min_without=h0["min_zeta"], dhold_min=h1["min_zeta"] - h0["min_zeta"], hold_p10_with=h1["p10_zeta"], hold_p10_without=h0["p10_zeta"],
                hold_stable_with=h1["stable"], hold_stable_without=h0["stable"], pll_bw_with=J1.get("pll_bw_meas_Hz"), pll_bw_without=J0.get("pll_bw_meas_Hz"))


if __name__ == "__main__":
    D = {k: v for k, v in K3v.all_designs().items() if (v.get("K", 0) > 0 or v.get("sched")) and "|" in k}
    with Pool(2) as pool: res = pool.map(task, sorted(D.items()), chunksize=1)
    V3.wcsv("K4_ssdc_ablation.csv", res)
    for r in res: print(f"{r['design']:28s} K={r['K']} K0={r['K0']} K1={r['K1']} J {r['J_without']:.3f}->{r['J_with']:.3f} hold {r['hold_min_without']:.3f}->{r['hold_min_with']:.3f} stable {r['hold_stable_without']}->{r['hold_stable_with']}")

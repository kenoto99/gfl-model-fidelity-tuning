"""N1 Nelder-Mead cross-starts.
  pre-registered (N0_Frozen_Protocol: optimisers_and_budget.NM_cross_starts): A <- training-selected DE winner of B with K removed; B <- DE winner of A
  with SSDC added at the K-bound midpoint (phi 0, f_ll 38 Hz); 1000 evaluations each (N1_run.nm).
  POST HOC (declared in N0_Change_Log 10-12 ~01:30 after the CMA results were seen): A <- best CMA winner of B with K removed, and
  C (SF_PLEAD) <- the same start (phiP at the lower bound 0, fP 10 Hz = lead inactive); 1000 evaluations each.  Question: can an SSDC-free
  architecture reach the low-feed-forward basin (g ~ 0, T_p ~ 50 us) that CMA found for B when started there?
    python3 -I src/N1_nm.py prereg | posthoc"""
import os, sys, json, glob
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
import N1_run as R1
import M_opt as M


def best(arch, opt):
    Rr = [json.load(open(f)) for f in glob.glob(R1.RESN + f"runs/N1_{arch}_P30A_{opt}_s*.json")]; return max(Rr, key=lambda r: r["best_obj"])["best"]


if __name__ == "__main__":
    np.seterr(all="ignore")
    if sys.argv[1] == "prereg": R1.nm("N1")
    else:
        wB = best("SSDC_F", "CMA"); start = {k: v for k, v in wB.items() if k not in ("K", "phi", "fll")}
        r = M.nm_cross("SF_ALL", "P30A", start, 1000, "EXP", "N1PH", "fromCMA_SSDCbest_K0"); R1.post(r, "N1PH")
        s2 = dict(start, phiP=0.0, fP=10.0); r = M.nm_cross("SF_PLEAD", "P30A", s2, 1000, "EXP", "N1PH", "fromCMA_SSDCbest_K0_leadoff"); R1.post(r, "N1PH")

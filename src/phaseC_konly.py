"""Is the 2-parameter (matrix) update needed? K-only (phi=0) adaptation with tracked modes. Writes results/phaseC_konly.json"""
import sys, json
import os
_HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(_HERE, "..", "results") + os.sep
sys.path.insert(0, _HERE)
import numpy as np
from scipy.optimize import brentq
from bridge import *
out = {}
Kgrid = np.round(np.arange(0.3, 3.0001, 0.05), 3)
for scr in [3.0, 2.5, 2.0, 1.6, 1.4, 1.3, 1.25]:
    pl = plant(scr); lP0, lC0 = baseline_modes(pl, THETA0[0], THETA0[1])
    # walk K upward from baseline and downward, tracking both modes
    rows = []
    for direction in (+1, -1):
        lP, lC = lP0, lC0; K = THETA0[0]
        while KB[0] <= K <= KB[1]:
            rows.append((K, zt(lP), zt(lC), np.linalg.eigvals(Acl(pl, [K, 0.0])).real.max()))
            Kn = K + direction * 0.02
            if not (KB[0] <= Kn <= KB[1]): break
            lP = track_to(pl, np.array([K, 0.0]), np.array([Kn, 0.0]), lP, 4); lC = track_to(pl, np.array([K, 0.0]), np.array([Kn, 0.0]), lC, 4); K = Kn
    rows = sorted(set((round(a, 3), b, c, d) for a, b, c, d in rows))
    K_, zP_, zC_, mr_ = map(np.array, zip(*rows))
    ok = (zC_ >= ZC_T - 1e-9) & (mr_ <= SIG_GUARD)
    # smallest K reaching zP >= target while zC >= its setpoint
    feas = [(k, zp, zc) for k, zp, zc, o in zip(K_, zP_, zC_, ok) if o and zp >= ZP_T]
    best = max(((zp, k, zc) for k, zp, zc, o in zip(K_, zP_, zC_, ok) if o), default=None)
    # K that gives zP = target ignoring the guard (first crossing)
    idx = np.where(zP_ >= ZP_T)[0]
    out[str(scr)] = dict(
        zP_at_baseline=float(zt(lP0)), zC_at_baseline=float(zt(lC0)),
        K_for_zP_target_ignoring_guard=(float(K_[idx[0]]) if len(idx) else None),
        zC_there=(float(zC_[idx[0]]) if len(idx) else None),
        K_only_meets_spec_with_guard=bool(len(feas) > 0),
        best_zP_with_guard=(None if best is None else dict(zP=float(best[0]), K=float(best[1]), zC=float(best[2]))))
json.dump(dict(targets=dict(zeta_P=ZP_T, zeta_C=ZC_T), by_SCR=out), open(RES + "phaseC_konly.json", "w"), indent=1)
for k, v in out.items(): print(k, v)

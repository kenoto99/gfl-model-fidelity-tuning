"""
K2b — direct exact-delay TIME-DOMAIN checks of the K2 exact SCR boundaries (independent of the frequency-domain method):
J4 vectorised RK4 simulator (exact delay buffers for the inner and SSDC delays, dt = 25 us, limits OFF, 0.5 % grid-voltage sag at 0.1-0.2 s),
same plant/operating point (M3).  For each (controller, delay) the run is placed 0.05 below and 0.05 above the refined exact boundary.
Classification: diverged, or log-envelope slope of dP over 0.45-1.5 s > 0  -> unstable.
    python3 -I src/K2_timedomain.py -> results/K/K2_timedomain.csv
"""
import os, sys, json, csv
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from J4_model import simulate
from J4_delay_validation import env_slope
import J4_controllers as JC

RESK = os.path.join(_HERE, "..", "results", "K") + os.sep
JC.FIXED["J4_Rstab_M4_POSTHOC"] = (0.2, 30.0)
B = json.load(open(RESK + "K2_boundaries.json"))
runs, meta = [], []
for c in ("none", "J2A2_fixed_POSTHOC", "PhaseB_fixed_original"):
    for d in (150, 300, 450):
        b = [x for x in B if x["controller"] == c and x["delay_us"] == d and x["model"] == "exact"][0]
        sc = b.get("scr_boundary_exact_refined")
        if sc is None: continue
        for side, s in (("below", sc - 0.05), ("above", sc + 0.05)):
            K, phi = JC.theta_of(c, s)
            runs.append(dict(wn=1, xr=10, ac=1, Tdi=d * 1e-6, Td=1e-3, op="vs", vloop=False, scr_t=[0, 10], scr_v=[s, s], sag=(0.1, 0.2, 0.005), K=K, phi=phi))
            meta.append(dict(controller=c, delay_us=d, scr=round(s, 4), side=side, exact_boundary=sc, expected="unstable" if side == "below" else "stable"))
out = simulate(runs, 1.5, dt=25e-6, rec_dt=2e-4, limits=False, stop_dw=0.05)
rows = []
for j, m in enumerate(meta):
    P = out["P"][:, j]; dP = P - P[0]; div = bool(np.isfinite(out["t_div"][j]))
    sl = float("inf") if div else env_slope(out["t"], dP)
    res = "unstable" if (div or sl > 0) else "stable"
    rows.append(dict(**m, sim_diverged=div, sim_env_slope=sl, sim_class=res, agree=(res == m["expected"])))
w = csv.DictWriter(open(RESK + "K2_timedomain.csv", "w", newline=""), fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(sum(r["agree"] for r in rows), "of", len(rows), "agree"); [print(r) for r in rows if not r["agree"]]

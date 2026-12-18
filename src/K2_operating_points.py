"""K2c — voltage-support operating points used in K2 (independent of the delay values; delays are identity at steady state).
    python3 -I src/K2_operating_points.py -> results/K/K2_operating_points.csv"""
import os, sys, csv
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from K_cutmodel import Cut
rows = []
for scr in [1.05, 1.1, 1.2, 1.25, 1.4, 1.5, 1.6, 2.0, 2.5, 3.0]:
    c = Cut(scr, Tdi=300e-6); c.equilibrium(); aux = c.f(c.x0, c.u0)[2]
    rows.append(dict(SCR=scr, id_ref=c.id0, iq_ref=c.iq0, current_mag=float(np.hypot(c.id0, c.iq0)), V_pcc=aux["V"], P=aux["P"], Q=aux["Q"],
                     vconv_mag=c.limits["vcmd"], limits_inactive=c.limits["inactive"], pll_angle_rad=float(c.x0[2]), eq_residual=c.eq_residual))
w = csv.DictWriter(open(os.path.join(_HERE, "..", "results", "K", "K2_operating_points.csv"), "w", newline=""), fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for r in rows: print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})

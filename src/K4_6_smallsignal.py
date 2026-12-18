"""K4.6 — linear (Pade-5) vs nonlinear small-signal consistency, i_d* steps of 0.002 / 0.02 / 0.1 pu at (SCR 1.25, 300 us) and (SCR 3.0, 300 us)
for the QA design set.  Reports the max |P_nl - P_lin| per unit step over the whole response AND after the first 5 ms: the Pade approximant has a
direct feedthrough (D = +-1 for each delay block), so the linear step response starts with a spurious instantaneous jump (here -0.53 per unit
step) that the true delay system does not have; it decays within ~ 2 inner delays and is a Pade artefact, not a model property.
    python3 -I src/K4_6_smallsignal.py -> results/K/K4_6_smallsignal.csv (replaces the column set written by K4_6_numerics.py jac)"""
import os, sys
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
import K4_6_numerics as Q, K4_3_validate as K3v, K4_2_optimize as O4, K_s3_validate as V3, K_sim4
from K4_model import lin_step
rows = []
for name, p in Q.qa_designs().items():
    for s, d in ((1.25, 300), (3.0, 300)):
        kw = O4.params_to_kw(p, s); base = dict(design=kw["design"], g=kw["g"], pf=kw["pf"], Rv=kw["Rv"], pred=kw["pred"], Tp=kw["Tp"], K=kw["K"], phi=kw["phi"], fll=kw["fll"], Tdi=d * 1e-6, Td=1e-3, scr=s)
        c = K3v.mk(p, s, d); c.linearise(); tl, yl = lin_step(c, "dref", "P", T=0.5)
        o = K_sim4.simulate([dict(base, dref=(0.1, a)) for a in (0.002, 0.02, 0.1)], 0.6, limits=True); t = o["t"]
        for j, a in enumerate((0.002, 0.02, 0.1)):
            P = o["P"][:, j]; P0 = np.nanmean(P[(t > 0.05) & (t < 0.1)]); tt = t[t >= 0.1] - 0.1; dP = (P[t >= 0.1] - P0) / a; yi = np.interp(tt, tl, yl); e = np.abs(dP - yi)
            rows.append(dict(design=name, SCR=s, delay_us=d, step_pu=a, max_abs_err_per_unit_step=float(e.max()), err_after_5ms=float(e[tt > 0.005].max()), err_after_20ms=float(e[tt > 0.02].max()),
                             pade_feedthrough_jump=float(yl[0]), final_lin=float(yl[-1]), final_nl=float(dP[-1])))
            print(rows[-1], flush=True)
V3.wcsv("K4_6_smallsignal.csv", rows)

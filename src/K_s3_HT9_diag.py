"""Stage 3 — POST-HOC diagnostic of the HT9 hold-out failure (SCR 1.2, inner delay 250 us, unity-power-factor operation, 10 % grid sag).
Question: is the divergence a dynamic (damping) failure of particular designs, or a static/near-loadability-limit effect of the operating point?
A grid sag of 10 % with |i| = 1 at upf is, in per unit, equivalent to E = 1 with |i| = 1/0.9 = 1.111 (impedances unchanged, voltages scaled by 0.9).
For every Task-2/3 time-domain design we report:
  * |V_pcc| at upf pre-event (E=1, I=1) and during the sag (equivalent I = 1.111), from the network alone;
  * the Pade-5 least damping ratio at the pre-event point and at the sag-equivalent point (linear, voltage-support controller unchanged).
This is a diagnostic only; it was defined after the HT9 failures were observed and is labelled POST-HOC.  -> results/K/S3_HT9_diag.csv"""
import os, sys, json, csv
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
import K_s3_validate as V
from K_s3_model import screen
from J4_model import grid

D = V.designs()
fr = json.load(open(V.RESK + "S3_fairness_runs.json"))["runs"]
for a in ("F5_g+all_zwide", "S3_all+SSDC_sat_zwide", "F5P_g+all_perf_zwide", "S3P_all+SSDC_sat_perf_zwide"):
    D["W_" + a] = max([r for r in fr if r["arch"] == a], key=lambda r: r["best_obj"])["best"]
names = V.TD_SET + ["W_F5_g+all_zwide", "W_S3_all+SSDC_sat_zwide", "W_F5P_g+all_perf_zwide", "W_S3P_all+SSDC_sat_perf_zwide"]

scr, d = 1.2, 250
Rg, Xg = grid(scr, 10.0)
def vpcc_upf(I):
    # current aligned with V_pcc (real): |V - Zg I| = 1  ->  (V - Rg I)^2 + (Xg I)^2 = 1
    disc = 1 - (Xg * I) ** 2
    return float(Rg * I + np.sqrt(disc)) if disc >= 0 else float("nan")

rows = []
for n in names:
    rec = dict(design=n, V_pcc_pre=vpcc_upf(1.0), V_pcc_sag_equiv=vpcc_upf(1 / 0.9))
    for tag, I in (("pre", 1.0), ("sag_equiv", 1 / 0.9)):
        try:
            c = V.mk(D[n], scr, d, op="upf", I_op=I); mre, z = screen(c); rec["zeta_" + tag] = z; rec["maxre_" + tag] = mre
        except Exception as e:
            rec["zeta_" + tag] = float("nan"); rec["err_" + tag] = str(e)[:80]
    rows.append(rec); print(rec, flush=True)
V.wcsv("S3_HT9_diag.csv", rows)

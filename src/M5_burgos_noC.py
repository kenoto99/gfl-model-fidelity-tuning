"""POST-HOC sensitivity (labelled; not part of the declared benchmark gate): Burgos-Mellado benchmark with the shunt capacitor C1 reduced
to 10 nF (1/1000 of the published 10 uF), i.e. the L-filter + Thevenin-grid model CLASS used by the project (no PCC capacitor).
Question: would the project's model class reproduce the published maximum-stable-current table?  Output: results/M/M5B_burgos_noC.csv"""
import os, sys, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, M5_burgos as B
B.C1 = 10e-9
T1 = {(1.8577, 51.514): 15.7, (1.6265, 40.723): 17.5, (1.6265, 51.514): 11.8, (1.4463, 40.723): 13.2, (1.4463, 51.514): 8.7, (1.4463, 30.898): 18, (1.8577, 40.723): 18}
rows = []
for (scr, bw), pub in T1.items():
    kp, ki, _ = next(r for r in B.PLL if abs(r[2] - bw) < 1e-6); m, _ = B.max_stable_id(B.LG[scr], kp, ki, 230 * np.sqrt(2))
    rows.append(dict(SCR=scr, PLL_BW_Hz=bw, published_model_A=pub, ours_noC_A=round(m, 3), diff_A=round(m - min(pub, 18), 3))); print(rows[-1], flush=True)
with open(B.RESM + "M5B_burgos_noC.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

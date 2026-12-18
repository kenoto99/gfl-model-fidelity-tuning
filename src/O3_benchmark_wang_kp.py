"""O3.2 supplement: stability boundary w_res/w_s vs proportional gain k_p (no damping, grid-current feedback) -> tends to the analytical w_s/6
as k_p -> 0?  Same mapping as O3_benchmark_wang.py.  -> results/O/O3_benchmark_wang_kp.csv"""
import os, sys, csv
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from O3_benchmark_wang import model, RO
rows = []
for kp in (16, 12, 9, 6, 4, 2, 1, 0.5):
    Cs = np.linspace(4e-6, 20e-6, 321); S = [model(C, kp, 600) for C in Cs]
    tr = [(S[i]["wres_over_ws"], S[i + 1]["wres_over_ws"]) for i in range(len(S) - 1) if S[i]["stable"] != S[i + 1]["stable"]]
    rows.append(dict(kp=kp, n_transitions=len(tr), boundary_wres_over_ws=float(np.mean(tr[0])) if tr else float("nan"), all_transitions=str([(round(a, 4), round(b, 4)) for a, b in tr])))
    print(rows[-1], flush=True)
with open(RO + "O3_benchmark_wang_kp.csv", "w", newline="") as f: w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

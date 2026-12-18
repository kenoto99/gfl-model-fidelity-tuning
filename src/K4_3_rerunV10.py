"""Re-run of scenario V10 (ROCOF 5 Hz/s, +0.5 Hz permanent frequency offset) for every design of the K4.3 battery after the loss-of-
synchronism detector of K_sim4 was corrected (it compared the PLL angle with its initial value instead of with the moving grid phase, so a
sustained frequency offset was misclassified as divergence in the first battery; all 81 V10 runs were 'diverged' at t ~ 2.2 s, which is
exactly when |delta - delta0| reaches 2 pi at +0.5 Hz).  The V10 rows of S4_td_runs.csv and the V10 time series are replaced; nothing else
is touched.  python3 -I src/K4_3_rerunV10.py"""
import os, sys, csv
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
import K4_3_validate as K3v, K_s3_validate as V3
rows = list(csv.DictReader(open(K3v.RESK + "S4_td_runs.csv"))); names = list(dict.fromkeys(r["design"] for r in rows))
old = [r for r in rows if r["scenario"] == "V10_rocof5_scr1.25"]; keep = [r for r in rows if r["scenario"] != "V10_rocof5_scr1.25"]
print("replacing", len(old), "V10 rows; previously", sum(r["outcome"] == "diverged" for r in old), "diverged at t =", sorted(set(round(float(r["t_div"]), 2) for r in old))[:3], "...")
D = K3v.all_designs(); B, _ = K3v.best_designs(); DD = {}
for n in names: DD[n] = B[n] if n in B else D[n]
K3v.SCEN = [s for s in K3v.SCEN if s[0] == "V10_rocof5_scr1.25"]
new = []; Z = {}
for seed in K3v.NOISE_SEEDS:
    for i in range(0, len(names), 6):
        r_, z_ = K3v._td_chunk(names[i:i + 6], DD, seed); new += r_; Z.update(z_)
with np.load(K3v.RESK + "S4_td_timeseries.npz") as zf: allZ = {k: zf[k] for k in zf.files}
allZ.update(Z); np.savez_compressed(K3v.RESK + "S4_td_timeseries.npz", **allZ)
V3.wcsv("S4_td_runs.csv", keep + new)
print("V10 after correction:", {n: [r["outcome"] for r in new if r["design"] == n] for n in names})

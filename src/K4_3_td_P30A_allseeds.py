"""K4.3 addendum (after the independent review, correction 1): the nonlinear battery for the OTHER P30A optimiser seeds (ALL s11/s33, F s11/s22;
the best seeds s22 / s33 were already in the main battery), so that the P30A large-signal comparison is made over all seeds.  Rows are appended to
S4_td_runs.csv with the seed key as design label; the 'wrong_equilibrium' rule and the corrected detector apply.  python3 -I src/K4_3_td_P30A_allseeds.py"""
import os, sys, csv
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np, K4_3_validate as K3v, K_s3_validate as V3
D = K3v.all_designs(); _, keys = K3v.best_designs()
names = [k for k in D if k.startswith(("ALL_SSDCfree|P30A|", "F_ALL+SSDC|P30A|")) and k not in keys.values()]
print("extra P30A seeds:", names, flush=True)
rows = list(csv.DictReader(open(K3v.RESK + "S4_td_runs.csv"))); rows = [r for r in rows if r["design"] not in names]
new = []
for seed in K3v.NOISE_SEEDS:
    for i in range(0, len(names), 2):
        r_, _ = K3v._td_chunk(names[i:i + 2], D, seed); new += r_
V3.wcsv("S4_td_runs.csv", rows + new)
for n in names:
    rr = [r for r in new if r["design"] == n]; print(n, "settled", sum(r["outcome"] == "settled" for r in rr), "/", len(rr), sorted(set((r["scenario"][:14], r["outcome"][:6]) for r in rr if r["outcome"] != "settled")), flush=True)

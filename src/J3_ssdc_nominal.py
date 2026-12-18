"""J3c: SSDC on the NOMINAL benchmark case only (PLL 11 Hz, E=1, SCR 1.1): can any (K, phi, centre) in a wide grid move the critical
mode into the LHP?  Diagnostic for J3b (robust design found no all-stable point).  Output: results/J/J3_ssdc_nominal.csv/json"""
import os, sys, json, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import J3_benchmark as B
import J3_apply_ssdc as S
p = B.pu_params(11.0); rows = []
for fc in (3.0, 5.0, 8.0):
    for K in (0.0, 0.25, 0.5, 1, 2, 4, 8, 16):
        for phi in np.arange(-80, 81, 20.0):
            try:
                lam = S.closed_loop_eigs(p, S.ctl_ss(phi, fc), K); mre, z = S.metric(lam)
            except Exception as e:
                mre, z = np.nan, np.nan
            rows.append(dict(centre_Hz=fc, K=K, phi=phi, max_re=mre, zeta_min=z))
w = csv.DictWriter(open(B.RESJ + "J3_ssdc_nominal.csv", "w", newline=""), fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
ok = [r for r in rows if r["max_re"] < 0]; best = min(rows, key=lambda r: r["max_re"] if r["max_re"] == r["max_re"] else 1e9)
out = dict(n=len(rows), n_stable=len(ok), best=best, open_loop=[r for r in rows if r["K"] == 0][0])
json.dump(out, open(B.RESJ + "J3_ssdc_nominal.json", "w"), indent=1); print(json.dumps(out, indent=1))

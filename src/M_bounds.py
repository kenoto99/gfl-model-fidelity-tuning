"""M2 bound audit: for every DE seed winner (P30A), the normalised position of each decision variable in its bound set (0 = lower, 1 = upper,
log scale for pf, f_P, f_N) and whether it lies within 0.1 % of a bound.  Output: results/M/M2_bound_audit_detail.csv (per variable x arch x bset)."""
import os, sys, json, glob, csv
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
import M_opt as M

rows = []
for tag, arch, bset in (("M1", "SF_ALL", "BASE"), ("M1", "SSDC_F", "BASE"), ("M2", "SF_ALL", "EXP"), ("M2", "SSDC_F", "EXP"), ("M3", "SF_PLEAD", "EXP"), ("M3", "SF_PLUS", "EXP")):
    rr = [json.load(open(fn)) for fn in sorted(glob.glob(M.RESM + f"runs/{tag}_{arch}_P30A_DE_s*.json"))]
    if not rr: continue
    V, dec, enc = M.codec(arch, bset); Z = np.array([enc(r["best"]) for r in rr])
    for j, v in enumerate(V):
        z = Z[:, j]
        rows.append(dict(arch=arch, bset=bset, variable=v, lower=M.BOUNDSETS[bset][v][0], upper=M.BOUNDSETS[bset][v][1], n_seeds=len(rr),
                         n_at_lower=int(np.sum(z <= 1e-3)), n_at_upper=int(np.sum(z >= 1 - 1e-3)), median_norm_pos=float(np.median(z)),
                         median_value=float(np.median([r["best"][v] for r in rr])), min_value=float(np.min([r["best"][v] for r in rr])), max_value=float(np.max([r["best"][v] for r in rr]))))
with open(M.RESM + "M2_bound_audit_detail.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for r in rows:
    if r["n_at_lower"] + r["n_at_upper"] > 0: print(r["arch"], r["bset"], r["variable"], "lower", r["n_at_lower"], "upper", r["n_at_upper"], "of", r["n_seeds"])

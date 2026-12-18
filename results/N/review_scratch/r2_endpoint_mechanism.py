# N4 review: which hold-out case sets the primary endpoint, and is it the closed-form neutral-chain value?
import csv, glob, json, os, sys, numpy as np, collections
RN = sys.argv[1]
rows = []
for f in sorted(glob.glob(f"{RN}/holdout/N1_*_DE_*_holdout.csv")) + sorted(glob.glob(f"{RN}/holdout/N1_*_CMA_*_holdout.csv")):
    R = [r for r in csv.DictReader(open(f)) if r["set"] == "holdout" and r["valid"] == "True"]
    z = np.array([float(r["zeta"]) for r in R]); i = int(np.argmin(z)); w = R[i]
    if z[i] < 0: continue
    T = float(w["delay_us"]) * 1e-6; fw = float(w["f_worst_Hz"]); rho = float(w["rho"])
    pred = -np.log(rho) / (2 * np.pi * fw * T)          # neutral-chain asymptote zeta ~ -ln(rho)/(2 pi f T)
    zs = np.sort(z); rows.append((os.path.basename(f)[3:-12], w["group"], w["SCR"], w["delay_us"], w["over"], round(z[i], 4), round(fw), round(rho, 3), round(pred, 4), round(zs[1], 4)))
cnt = collections.Counter((r[1], r[2], r[3], r[4]) for r in rows)
print("case that sets the hold-out min (count over feasible A/B/C/D DE + A/B CMA runs):"); [print("  ", k, v) for k, v in cnt.most_common()]
print("run | min zeta | f_worst | rho(D11) | chain asymptote -ln(rho)/(2 pi f T) | 2nd-lowest case")
for r in rows: print("  ", r)
d = [r for r in rows if r[1] == "H1_scr_delay" and r[3] == "600"]
err = np.array([r[5] - r[8] for r in d]); print(f"chain-asymptote error over {len(d)} runs whose min is at 600us: mean {err.mean():+.4f}, max |err| {np.abs(err).max():.4f}")
print("fraction of min-setting modes with f_worst >= 2.0 kHz:", np.mean([r[6] >= 2000 for r in rows]).round(3), " >2.5 kHz (|s|):", sum(r[6] > 2500 for r in rows))

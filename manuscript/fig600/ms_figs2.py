"""Manuscript figures F11 and F12 (added for the expanded draft).  Re-scoring of FROZEN designs on the FROZEN hold-out set only;
no optimisation, no new designs.  Sources: results/O/runs/O1_*.json (Phase-O winners), results/N/runs/N1_*.json (Phase-N designs),
results/O/O1_rescore_N.csv / O1_rescore_O.csv, src/O_objective.py (sampled map), src/K_s3_validate.py (hold-out set).
Run from anywhere:  python3 make_ms_figs2.py        (needs /home/claude/pkgO)
"""
import sys; sys.path.insert(0, "/home/claude/resub/tex/fig600"); import panelfix
import os, sys, json, glob, csv
import numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib; import matplotlib.pyplot as plt
PK = "/home/claude/pkgO"; sys.path.insert(0, PK + "/src")
import warnings; warnings.filterwarnings("ignore"); np.seterr(all="ignore")
import O_objective as OO, K_s3_validate as V3
FO = "/home/claude/resub/tex/figures/"
plt.rcParams.update({"font.size": 8, "axes.titlesize": 8, "legend.fontsize": 7, "figure.dpi": 220, "savefig.dpi": 600})
man = json.load(open("/home/claude/resub/tex/figures/manifest.json"))

# ---------------- F11: per-condition hold-out damping on the SCR x delay grid (H1) for two frozen A designs ----------------
pO = json.load(open(PK + "/results/O/runs/O1_SF_ALL_P30A_DE_s6002.json"))["best"]          # Phase-O A winner (seed 6002)
pN = json.load(open(PK + "/results/N/runs/N1_SF_ALL_P30A_DE_s3009.json"))["best"]          # Phase-N A DE design with the best corrected hold-out
H = [c for c in V3.holdout_cases() if c[0] == "H1_scr_delay"]
rows = {}
for name, p in (("O", pO), ("N", pN)):
    _, rr = OO.lin_eval(p, H); rows[name] = rr
scrs = sorted(set(r["SCR"] for r in rows["O"])); dels = sorted(set(r["delay_us"] for r in rows["O"]))
fig, ax = plt.subplots(2, 1, figsize=(3.5, 4.8), sharey=True)
for k, (name, title) in enumerate((("N", "(a) continuous-objective design (N, seed 3009)"), ("O", "(b) sampled-objective design (O, seed 6002)"))):
    for s in scrs:
        z = [next(r["zeta"] for r in rows[name] if r["SCR"] == s and r["delay_us"] == d) for d in dels]
        ax[k].plot(dels, z, "-o", ms=3, lw=1, label=f"SCR {s:g}")
    ax[k].set_title(title); ax[k].set_xlabel(r"$T_{di}$ (µs)"); ax[k].grid(alpha=0.3)
ax[0].set_ylabel(r"minimum $\zeta$ in the condition (sampled map)"); h, l = ax[0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=5, frameon=False, columnspacing=0.9, handlelength=1.2)
plt.tight_layout(rect=(0, 0.09, 1, 1)); plt.savefig(FO + "F11_holdout_grid.png", bbox_inches="tight"); plt.close()
with open(FO + "F11_holdout_grid.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["design", "SCR", "delay_us", "zeta", "f_worst_Hz", "stable"])
    for name in ("N", "O"):
        for r in rows[name]: w.writerow([name, r["SCR"], r["delay_us"], r["zeta"], r.get("f_worst_Hz"), r["stable"]])
print("F11 grid: delays", dels, "SCRs", scrs)
for name in ("N", "O"):
    worst = min(rows[name], key=lambda r: r["zeta"]); print(name, "worst", worst["SCR"], worst["delay_us"], round(worst["zeta"], 4), round(worst["f_worst_Hz"]))
    for d in dels: print(" ", name, d, [round(next(r["zeta"] for r in rows[name] if r["SCR"] == s and r["delay_us"] == d), 3) for s in scrs])

# ---------------- F12: where the two objectives put the designs (T_p, R_v, f_c, g) ----------------
def load(pattern):
    out = []
    for f in sorted(glob.glob(pattern)):
        r = json.load(open(f)); out.append((os.path.basename(f), r["arch"], r.get("opt"), r["best"]))
    return out
O = [x for x in load(PK + "/results/O/runs/O1_*.json") if x[1] in ("SF_ALL", "SSDC_F")]
N = [x for x in load(PK + "/results/N/runs/N1_*.json") if x[1] in ("SF_ALL", "SSDC_F")]
fig, ax = plt.subplots(2, 1, figsize=(3.5, 4.6))
for lab, D, mk, col in (("sampled objective (O), A and B", O, "o", "C0"), ("continuous objective (N), A and B", N, "x", "C3")):
    ax[0].scatter([d["Tp_us"] for *_, d in D], [d["Rv"] for *_, d in D], marker=mk, s=18, c=col, label=lab)
    ax[1].scatter([d["fc_cl"] for *_, d in D], [d["g"] for *_, d in D], marker=mk, s=18, c=col, label=lab)
ax[0].set_xscale("log"); ax[0].set_xticks([50,100,200,300,500]); ax[0].set_xticklabels(["50","100","200","300","500"]); ax[0].xaxis.set_minor_locator(matplotlib.ticker.NullLocator()); ax[0].set_xlabel(r"predictor time constant $T_p$ (µs)"); ax[0].set_ylabel(r"virtual resistance $R_v$ (pu)"); ax[0].set_title("(a) predictor and virtual resistance")
ax[1].set_xlabel(r"current-loop bandwidth $f_c$ (Hz)"); ax[1].set_ylabel(r"feed-forward gain $g$"); ax[1].set_title("(b) bandwidth and feed-forward")
ax[0].legend(); ax[0].grid(alpha=0.3); ax[1].grid(alpha=0.3)
plt.tight_layout(); plt.savefig(FO + "F12_design_space.png", bbox_inches="tight"); plt.close()
with open(FO + "F12_design_space.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["set", "file", "arch", "opt", "Tp_us", "Rv", "fc_cl", "g", "fz_cl", "fn_pll", "z_pll", "pf"])
    for s, D in (("O", O), ("N", N)):
        for fn, a, o, d in D: w.writerow([s, fn, a, o] + [d.get(k) for k in ("Tp_us", "Rv", "fc_cl", "g", "fz_cl", "fn_pll", "z_pll", "pf")])
for s, D in (("O", O), ("N", N)):
    for k in ("Tp_us", "Rv", "fc_cl", "g", "fz_cl", "fn_pll", "z_pll", "pf"):
        v = np.array([d.get(k, np.nan) for *_, d in D], float); print(s, k, "n", len(v), "median", np.nanmedian(v).round(4), "range", np.nanmin(v).round(4), np.nanmax(v).round(4))
man["F11_holdout_grid.png"] = ["O_objective.lin_eval on K_s3_validate.holdout_cases() H1 subset", "runs/O1_SF_ALL_P30A_DE_s6002.json", "results/N/runs/N1_SF_ALL_P30A_DE_s3009.json", "F11_holdout_grid.csv"]
man["F12_design_space.png"] = ["runs/O1_*.json (A, B)", "results/N/runs/N1_*.json (A, B)", "F12_design_space.csv"]
json.dump(man, open("/home/claude/resub/tex/figures/manifest.json", "w"), indent=1)
print("done")

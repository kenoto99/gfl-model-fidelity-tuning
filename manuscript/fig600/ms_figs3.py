"""Fig. 5 (F5_holdout.png) regenerated for the revision from results/R/RF5_holdout_summary.json (per-design hold-out minima over all
modes and over modes below 2 kHz; sampled-arm DE winners, continuous-arm DE winners, no-cut winners of A, B and C). Run: python3 make_ms_figs3.py
"""
import sys; sys.path.insert(0, "/home/claude/resub/tex/fig600"); import panelfix
import os, json, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams.update({"font.size": 8, "figure.dpi": 200, "axes.grid": True, "grid.alpha": 0.3})
FO = "/home/claude/resub/tex/figures/"
rv = json.load(open("/home/claude/pkgO/results/R/RF5_holdout_summary.json")); labs = {"SF_ALL": "A", "SSDC_F": "B", "SF_PLEAD": "C", "SF_DFF": "D"}
fig, ax = plt.subplots(1, 2, figsize=(7.2, 3.1), sharey=True); rng = np.random.default_rng(0)
for j, (key, ttl) in enumerate((("min_zeta", "(a) all modes (principal branch)"), ("min_zeta_below2k", "(b) modes below 2 kHz"))):
    for i, a in enumerate(labs):
        yo = [v[key] for v in rv if v["src"] == "O" and v["arch"] == a]; ax[j].plot(i + rng.uniform(-0.12, 0.12, len(yo)), yo, "o", c="C0", ms=4, label="sampled objective (this work)" if i == 0 else None)
        an = a if a != "SF_DFF" else "SF_PLUS"
        yn = [v[key] for v in rv if v["src"] == "N" and v["arch"] == an and v["n_stable"] == 192]
        ax[j].plot(i + 0.3 + rng.uniform(-0.06, 0.06, len(yn)), yn, "x", c="C3", ms=5, label="continuous exact-delay objective (cut)" if i == 0 else None)
        ync = [v[key] for v in rv if v["src"] == "nocut" and v["arch"] == a]
        if ync: ax[j].plot(i - 0.3 + rng.uniform(-0.05, 0.05, len(ync)), ync, "s", c="C2", ms=4, label="continuous exact-delay objective (no cut)" if i == 0 else None)
    ax[j].set_xticks(range(4)); ax[j].set_xticklabels(["A", "B", "C", "D / D$_N$"]); ax[j].set_title(ttl, fontsize=8); ax[j].set_xlim(-0.6, 3.6)
ax[0].set_ylabel(r"hold-out minimum $\zeta$ (192 evaluations)"); h, l = ax[0].get_legend_handles_labels(); fig.legend(h, l, fontsize=7, loc="upper center", ncol=3, frameon=False)
plt.tight_layout(rect=(0, 0, 1, 0.93)); plt.savefig(FO + "F5_holdout.png", bbox_inches="tight"); plt.close()
m = json.load(open(FO + "manifest.json")); m["F5_holdout.png"] = ["results/R/RF5_holdout_summary.json (RF5_below2k.py: O1 DE, N1 DE, O4nocut A/B/C winners on the 192 hold-out evaluations)"]; json.dump(m, open(FO + "manifest.json", "w"), indent=1)
print("F5 written")

"""Phase N figures, generated only from saved results; writes figures/N/*.png and figures/N/figN_manifest.json.  python3 -I src/make_N_figs.py"""
import os, sys, json, csv
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
RN = os.path.join(_HERE, "..", "results", "N") + os.sep; FIG = os.path.join(_HERE, "..", "figures", "N") + os.sep; os.makedirs(FIG, exist_ok=True)
C = {"A": "#2a78d6", "B": "#eb6834", "C": "#1baf7a", "D": "#eda100"}; INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({"axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
                     "axes.spines.top": False, "axes.spines.right": False, "font.size": 9, "lines.linewidth": 2})
man = json.load(open(FIG + "figN1_manifest.json")) if os.path.exists(FIG + "figN1_manifest.json") else []

# 1. EMT twin vs linear response (case L1, designs A and B)
ts = np.load(RN + "N3_EMT_timeseries.npz"); t = ts["t"]; tl = ts["t_lin"]
fig, ax = plt.subplots(1, 2, figsize=(9, 3.2), sharey=True)
for k, (lab, key) in enumerate((("A SF_ALL (DE s3005)", "N1_A_SF_ALL_DE"), ("B SSDC_F (DE s3007)", "N1_B_SSDC_F_DE"))):
    dw = ts[f"{key}|L1|twin_dw"]; pre = (t > 0.8) & (t <= 1.0); m = (t > 1.0) & (t <= 1.5)
    ax[k].plot((t[m] - 1.0) * 1e3, (dw[m] - dw[pre].mean()) * 1e3, color=C["A" if k == 0 else "B"], label="independent EMT (ripple-free twin)")
    ax[k].plot(tl[tl <= 0.5] * 1e3, ts[f"{key}|L1|lin_dw"][tl <= 0.5] * 1e3, color=INK2, lw=1.2, ls="--", label="linear model (exact linearisation, Padé-9)")
    ax[k].set_title(lab, fontsize=9, color=INK); ax[k].set_xlabel("time after +2° grid phase jump (ms)")
ax[0].set_ylabel("Δω_PLL (10⁻³ pu)"); ax[0].legend(fontsize=7, frameon=False)
fig.tight_layout(); fig.savefig(FIG + "figN3_emt_vs_linear.png", dpi=160); plt.close(fig)
man.append(dict(figure="figN3_emt_vs_linear.png", data="results/N/N3_EMT_timeseries.npz (keys *|L1|twin_dw, *|L1|lin_dw, t, t_lin)", description="case L1 (SCR 1.25, 300 us): PLL frequency deviation, EMT vs linear, N1 DE winners A and B"))

# 2. N2 fidelity: stable hold-out conditions per model
R = list(csv.DictReader(open(RN + "N2_Model_Fidelity_Results.csv")))
models = ["L", "C01", "C02", "C05", "LCL_p0", "LCL_p", "LCL_p_Bc-30", "LCL_p_Bc+30", "LCL_p_X2-30", "LCL_p_X2+30"]
des = [("A", "N1_A_SF_ALL_DE_s3005"), ("B", "N1_B_SSDC_F_DE_s3007"), ("C", "N1_C_SF_PLEAD_DE_s3005"), ("D", "N1_D_SF_PLUS_DE_s3008")]
fig, ax = plt.subplots(figsize=(9, 3.4)); w = 0.2
for j, (l, d) in enumerate(des):
    v = [int(next(r for r in R if r["design"] == d and r["model"] == m)["hold_n_stable"]) for m in models]
    ax.bar(np.arange(len(models)) + (j - 1.5) * w, v, w * 0.9, color=C[l], label={"A": "A SF_ALL", "B": "B SSDC_F", "C": "C SF_PLEAD", "D": "D SF_PLUS"}[l])
ax.set_xticks(range(len(models))); ax.set_xticklabels(models, fontsize=7); ax.set_ylabel("stable hold-out conditions (of 192)"); ax.set_ylim(0, 200)
ax.legend(fontsize=7, frameon=False, ncol=4, loc="upper right"); fig.tight_layout(); fig.savefig(FIG + "figN2_fidelity.png", dpi=160); plt.close(fig)
man.append(dict(figure="figN2_fidelity.png", data="results/N/N2_Model_Fidelity_Results.csv (hold_n_stable)", description="stable hold-out conditions of the N1 DE winners under the L, L+C and LCL plant models (no retuning)"))

# 3. near-Nyquist mode: EMT vs the two linear models (SCR 5)
D = [r for r in csv.DictReader(open(RN + "N3_delay_check.csv")) if r.get("emt_f") not in ("", "nan") and float(r["SCR"]) == 5.0]
seen = set(); rows = []
for r in D:
    key = (r["design"], r["T_di_us"])
    if key in seen: continue
    seen.add(key); rows.append(r)
fig, ax = plt.subplots(figsize=(6.5, 3.2)); y = np.arange(len(rows))
for i, r in enumerate(rows):
    ax.plot([float(r["emt_zeta"]), float(r["disc_zeta"]), float(r["cont_zeta"])], [i] * 3, color=GRID, lw=1, zorder=1)
ax.scatter([float(r["emt_zeta"]) for r in rows], y, s=40, color=C["B"], zorder=3, label="independent EMT")
ax.scatter([float(r["disc_zeta"]) for r in rows], y, s=40, color=C["A"], marker="s", zorder=3, label="sampled-data model")
ax.scatter([float(r["cont_zeta"]) for r in rows], y, s=40, color=INK2, marker="^", zorder=3, label="continuous exact-delay model")
ax.set_yticks(y); ax.set_yticklabels([f"{r['design']}, T_di {float(r['T_di_us']):.0f} µs" for r in rows], fontsize=7); ax.set_xlabel("damping ratio of the near-Nyquist mode (SCR 5)")
ax.legend(fontsize=7, frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3); fig.tight_layout(); fig.savefig(FIG + "figN3_near_nyquist.png", dpi=160); plt.close(fig)
man.append(dict(figure="figN3_near_nyquist.png", data="results/N/N3_delay_check.csv (SCR 5, first component per design/delay)", description="damping of the near-Nyquist mode: EMT vs sampled-data vs continuous model; continuous value at 500 us is the root above 2.5 kHz excluded by the frozen rule"))
json.dump(man, open(FIG + "figN_manifest.json", "w"), indent=1); print("figures:", [m["figure"] for m in man])

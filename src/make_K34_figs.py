"""K3/K4 figures and summary from saved results only -> figures/K/figK3_*.png, figK4_*.png, results/K/K34_summary.json"""
import os, sys, json, csv, collections
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = os.path.join(_HERE, "..", "results", "K") + os.sep; F = os.path.join(_HERE, "..", "figures", "K") + os.sep; os.makedirs(F, exist_ok=True)
S = {}
# ---------------- K3 inner grid landscape (post-hoc VIEW of the pre-declared grid; not a selection)
g = list(csv.DictReader(open(R + "K3_inner_grid.csv")))
fc = sorted({float(r["fc_cl"]) for r in g}); fn = sorted({float(r["fn_pll"]) for r in g})
M = np.full((len(fn), len(fc)), np.nan)
for r in g:
    i, j = fn.index(float(r["fn_pll"])), fc.index(float(r["fc_cl"])); M[i, j] = np.nanmax([M[i, j], float(r["J_rob"])])
fig, ax = plt.subplots(1, 2, figsize=(10.5, 3.9))
im = ax[0].pcolormesh(range(len(fc)), range(len(fn)), M, cmap="RdYlGn", vmin=-0.4, vmax=0.4, shading="nearest"); fig.colorbar(im, ax=ax[0], label="best J_rob over PI zero and PLL damping")
ax[0].set_xticks(range(len(fc))); ax[0].set_xticklabels([f"{x:g}" for x in fc]); ax[0].set_yticks(range(len(fn))); ax[0].set_yticklabels([f"{x:g}" for x in fn])
ax[0].set_xlabel("current-loop bandwidth (Hz)"); ax[0].set_ylabel("PLL natural frequency (Hz)"); ax[0].set_title("K3 inner grid: robust min damping (30 cases)", fontsize=8)
o = [r for r in g if r["fc_cl"] in ("200.0", "200") and r["fz_cl"] in ("20.0", "20") and r["fn_pll"] in ("35.0", "35") and r["z_pll"] == "0.5"]
for f_ in fc:
    ys = [max(float(r["J_rob"]) for r in g if float(r["fc_cl"]) == f_ and float(r["fn_pll"]) == n) for n in fn]; ax[1].plot(fn, ys, "o-", ms=3, label=f"{f_:g} Hz CL")
ax[1].axhline(0, c="k", lw=.7); ax[1].set_xlabel("PLL natural frequency (Hz)"); ax[1].set_ylabel("best J_rob"); ax[1].legend(fontsize=7, ncol=2)
ax[1].set_title("Trade-off: robust damping rises as PLL / current-loop bandwidth falls (grid bounds 8 Hz / 100 Hz)", fontsize=7)
fig.tight_layout(); fig.savefig(F + "figK3_01_inner_grid_landscape.png", dpi=170); plt.close(fig)
S["K3_grid"] = dict(n=len(g), n_J_rob_positive=sum(float(r["J_rob"]) > 0 for r in g), best_J_rob_by_fn={str(n): max(float(r["J_rob"]) for r in g if float(r["fn_pll"]) == n) for n in fn},
                    best_J_rob_by_fc={str(f_): max(float(r["J_rob"]) for r in g if float(r["fc_cl"]) == f_) for f_ in fc})
# ---------------- K3 validation: delay margins and OOS damping
V = json.load(open(R + "K3_validation.json"))["summary"]; dm = list(csv.DictReader(open(R + "K3_delay_margins.csv")))
names = list(V)
fig, ax = plt.subplots(1, 2, figsize=(11, 3.9))
for n in names:
    xs = [float(r["SCR"]) for r in dm if r["config"] == n]; ys = [float(r["delay_margin_us"]) if r["delay_margin_us"] else np.nan for r in dm if r["config"] == n]
    ax[0].plot(xs, ys, "o-", ms=3, label=n)
ax[0].axhline(300, c="gray", ls=":", lw=.8); ax[0].text(1.27, 320, "assumed 300 us", fontsize=7, color="gray")
ax[0].set_xlabel("SCR"); ax[0].set_ylabel("inner-delay margin (us, exact)"); ax[0].legend(fontsize=6, ncol=2); ax[0].set_title("Delay margin (nominal plant)", fontsize=8)
oos = list(csv.DictReader(open(R + "K3_oos.csv")))
data = [[float(r["zeta"]) for r in oos if r["config"] == n] for n in names]
ax[1].boxplot(data, whis=(0, 100)); ax[1].set_xticks(range(1, len(names) + 1)); ax[1].set_xticklabels([n.split("_", 1)[0] for n in names], fontsize=7)
ax[1].axhline(0, c="k", lw=.7); ax[1].set_ylabel("min damping (out-of-sample cases)"); ax[1].set_title("OOS: SCR 1.25-3.0 x X/R 5/10/20 x delay 0-450 us (x SSDC delay 0.5/1/2 ms)", fontsize=7)
fig.tight_layout(); fig.savefig(F + "figK3_02_delay_margin_oos.png", dpi=170); plt.close(fig)
S["K3_validation"] = V
S["K3_delay_margins"] = {f"{r['config']}|{r['SCR']}": (float(r["delay_margin_us"]) if r["delay_margin_us"] else None) for r in dm}
S["K3_boundaries"] = {f"{r['config']}|{r['delay_us']}": (float(r["boundary"]) if r["boundary"] else r["note"]) for r in csv.DictReader(open(R + "K3_boundaries.csv"))}
# ---------------- K3 time domain
if os.path.exists(R + "K3_td_runs.csv"):
    td = list(csv.DictReader(open(R + "K3_td_runs.csv")))
    ta = [r for r in td if r["test"] == "TA_smallsignal"]; S["K3_TA"] = dict(n=len(ta), agree=sum(r["agree"] == "True" for r in ta))
    out = collections.defaultdict(collections.Counter)
    for r in td:
        if r["test"] != "TA_smallsignal": out[f"{r['config']}|{r['test']}"][r["outcome"]] += 1
    S["K3_td_outcomes"] = {k: dict(v) for k, v in out.items()}
    Z = np.load(R + "K3_td_timeseries.npz")
    fig, ax = plt.subplots(2, 2, figsize=(11, 6.5))
    for n in ("C0_ORIG", "C1_ORIG+SSDC*", "C2_PLLonly", "C4_R", "C5_R+SSDC*"):
        for col, scr in enumerate((1.25, 2.0)):
            k = f"TB2_sag|{n}|{scr}|300"
            if k in Z: a = Z[k]; ax[0, col].plot(a[0], a[1] - a[1][0], lw=.8, label=n)
            k = f"TB1_id_step|{n}|{scr}|300"
            if k in Z: a = Z[k]; ax[1, col].plot(a[0], a[3] - np.nanmean(a[3][(a[0] > 0.05) & (a[0] < 0.1)]), lw=.8, label=n)
    for col, scr in enumerate((1.25, 2.0)):
        ax[0, col].set_title(f"3 % sag, SCR {scr}, 300 us, limits on", fontsize=8); ax[0, col].set_ylabel("dP (pu)"); ax[0, col].set_xlim(0.05, 0.8); ax[0, col].set_ylim(-0.3, 0.3)
        ax[1, col].set_title(f"i_d* step +0.05 pu, SCR {scr}, 300 us", fontsize=8); ax[1, col].set_ylabel("d i_d (pu, control frame)"); ax[1, col].set_xlim(0.08, 0.3); ax[1, col].set_xlabel("t (s)")
    ax[0, 0].legend(fontsize=7); fig.tight_layout(); fig.savefig(F + "figK3_03_time_domain.png", dpi=170); plt.close(fig)
# ---------------- K4
if os.path.exists(R + "K4_summary.json"):
    K4 = json.load(open(R + "K4_summary.json")); ffs = list(K4["per_ff"])
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.9)); x = np.arange(len(ffs)); w = 0.27
    for i, (k, lab) in enumerate((("ORIG", "original inner"), ("R", "K3 design R (tuned under full FF)"), ("R_ff", "re-tuned for this FF (same grid)"))):
        ax[0].bar(x + (i - 1) * w, [K4["per_ff"][f][k]["J_rob"] for f in ffs], w, label=lab)
    ax[0].axhline(0, c="k", lw=.7); ax[0].set_xticks(x); ax[0].set_xticklabels(ffs, rotation=40, fontsize=7); ax[0].set_ylabel("J_rob (min damping, 30 cases)"); ax[0].legend(fontsize=7)
    ax[0].set_title("Feed-forward architecture vs robust damping", fontsize=8)
    ss = list(csv.DictReader(open(R + "K4_ssdc_by_ff.csv")))
    for i, inn in enumerate(("ORIG", "R_ff")):
        ax[1].bar(x + (i - 0.5) * 0.4, [float([r for r in ss if r["ff"] == f and r["inner"] == inn][0]["delta_J_rob"]) for f in ffs], 0.4, label=f"SSDC on {inn}")
    ax[1].set_xticks(x); ax[1].set_xticklabels(ffs, rotation=40, fontsize=7); ax[1].set_ylabel("best-SSDC gain in J_rob"); ax[1].legend(fontsize=7)
    ax[1].set_title("Incremental value of the best SSDC (1500-point grid)", fontsize=8)
    fig.tight_layout(); fig.savefig(F + "figK4_01_ff_ablation.png", dpi=170); plt.close(fig)
    pm = K4["pll_mode"]; fig, ax = plt.subplots(1, 2, figsize=(11, 3.6))
    for col, inn in enumerate(("ORIG", "R_ff")):
        for scr, d, mk in ((1.25, 0, "o"), (1.25, 300, "s"), (2.0, 300, "^")):
            ys = [(pm.get(f"{f}|{inn}|{scr}|{d}") or {}).get("zeta", np.nan) for f in ffs]; ax[col].plot(x, ys, mk + "-", ms=4, label=f"SCR {scr}, {d} us")
        ax[col].axhline(0, c="k", lw=.7); ax[col].set_xticks(x); ax[col].set_xticklabels(ffs, rotation=40, fontsize=7); ax[col].set_ylabel("zeta of most PLL-participating mode (3-80 Hz)")
        ax[col].set_title(f"PLL-grid mode vs FF architecture ({inn})", fontsize=8); ax[col].legend(fontsize=7)
    fig.tight_layout(); fig.savefig(F + "figK4_02_pll_mode_vs_ff.png", dpi=170); plt.close(fig)
    dm4 = list(csv.DictReader(open(R + "K4_delay_margins.csv"))); fig, ax = plt.subplots(figsize=(7, 3.6))
    for inn, ls in (("ORIG", "--"), ("R_ff", "-")):
        for scr in ("1.25", "2.0"):
            ys = []
            for f in ffs:
                r = [r for r in dm4 if r["config"] == f"{f}|{inn}" and r["SCR"] == scr]; ys.append(float(r[0]["delay_margin_us"]) if r and r[0]["delay_margin_us"] else np.nan)
            ax.plot(x, ys, "o" + ls, ms=3, label=f"{inn}, SCR {scr}")
    ax.axhline(300, c="gray", ls=":", lw=.8); ax.set_xticks(x); ax.set_xticklabels(ffs, rotation=40, fontsize=7); ax.set_ylabel("inner-delay margin (us, exact; 0 = unstable at 0 us)")
    ax.legend(fontsize=7); ax.set_title("Delay sensitivity vs FF architecture (scan limit 3000 us)", fontsize=8); fig.tight_layout(); fig.savefig(F + "figK4_03_delay_margin_vs_ff.png", dpi=170); plt.close(fig)
    S["K4"] = dict(per_ff=K4["per_ff"], consistency=K4["consistency"], exact_Rff=K4["exact_Rff_consistent"],
                   ssdc=[{k: r[k] for k in ("ff", "inner", "J_rob_no_ssdc", "J_rob_best_ssdc", "delta_J_rob", "best_K", "best_phi", "best_fll", "best_on_grid_edge")} for r in ss],
                   delay_margins={f"{r['config']}|{r['SCR']}": r["delay_margin_us"] for r in dm4},
                   boundaries={f"{r['config']}|{r['delay_us']}": (r["boundary"] or r["note"]) for r in csv.DictReader(open(R + "K4_boundaries.csv"))},
                   pll_mode={k: (None if v is None else {kk: v.get(kk) for kk in ("f_Hz", "zeta", "pll_share", "dominant")}) for k, v in pm.items()})
if os.path.exists(R + "K4_td_runs.csv"):
    td = list(csv.DictReader(open(R + "K4_td_runs.csv"))); out = collections.defaultdict(collections.Counter)
    for r in td: out[f"{r['config']}|{r['test']}"][r["outcome"]] += 1
    S["K4_td_outcomes"] = {k: dict(v) for k, v in out.items()}
json.dump(S, open(R + "K34_summary.json", "w"), indent=1, default=float)
print("ok")

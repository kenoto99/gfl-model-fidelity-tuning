"""Stage 3 figures + summary from saved results only -> figures/K/figS3_*.png, results/K/S3_summary.json"""
import os, sys, json, csv, collections
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = os.path.join(_HERE, "..", "results", "K") + os.sep; F = os.path.join(_HERE, "..", "figures", "K") + os.sep
S = {}
best = list(csv.DictReader(open(R + "S3_opt_best.csv"))); tr = list(csv.DictReader(open(R + "S3_opt_trace.csv")))
archs = list(dict.fromkeys(r["arch"] for r in best if r["budget"] == "1200"))
order = ["F0_fullFF", "F1_g", "F2_g+PLLfilter", "F3_g+Rv", "F4_g+pred", "F5_g+all", "S1_g+SSDC", "S2_g+SSDC_sat", "S3_all+SSDC_sat",
         "F1P_g_perf", "S2P_g+SSDC_sat_perf", "F5P_g+all_perf", "S3P_all+SSDC_sat_perf"]
archs = [a for a in order if a in archs]
fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
for a in archs:
    for s in ("11", "22", "33"):
        pts = [(int(r["n_eval"]), float(r["best_obj"])) for r in tr if r["arch"] == a and r["seed"] == s and r["budget"] == "1200"]
        if pts: x, y = zip(*pts); ax[0].plot(x, y, lw=.8, color=("C3" if a.startswith("S") else "C0"), alpha=.7)
for a, c in (("F5_g+all", "k"), ("S3_all+SSDC_sat", "m")):
    pts = [(int(r["n_eval"]), float(r["best_obj"])) for r in tr if r["arch"] == a and r["budget"] == "2400"]
    if pts: x, y = zip(*pts); ax[0].plot(x, y, lw=1.5, color=c, ls="--", label=f"{a} (2x budget)")
ax[0].set_ylim(0, 0.85); ax[0].set_xlabel("objective evaluations"); ax[0].set_ylabel("best objective (J_rob)"); ax[0].legend(fontsize=7)
ax[0].set_title("DE convergence, 3 seeds each (blue SSDC-free, red SSDC)", fontsize=8)
bl = list(csv.DictReader(open(R + "S3_baselines.csv")))
vals = {a: [float(r["J"]) for r in best if r["arch"] == a and r["budget"] == "1200"] for a in archs}
x = np.arange(len(archs)); ax[1].bar(x, [max(v) for v in vals.values()], color=["C3" if a.startswith("S") else "C0" for a in archs], alpha=.8)
for i, a in enumerate(archs): ax[1].plot([i] * len(vals[a]), vals[a], "k.", ms=4)
for b in bl:
    if b["baseline"] in ("B1_R_fullFF", "B2_Rff_g0.50", "B3_Rff_g0.75", "B4_Rff_g0.75+SSDC"):
        ax[1].axhline(float(b["J"]), lw=.7, ls=":", color="gray"); ax[1].text(len(archs) - 0.4, float(b["J"]), b["baseline"], fontsize=6, va="center")
ax[1].set_xticks(x); ax[1].set_xticklabels(archs, rotation=55, fontsize=6.5, ha="right"); ax[1].set_ylabel("J_rob (exact = Pade-5 within 3e-8)")
ax[1].set_title("Best of 3 seeds (dots: each seed); dotted: mandatory baselines", fontsize=8)
fig.tight_layout(); fig.savefig(F + "figS3_01_joint_optimisation.png", dpi=170); plt.close(fig)
S["opt"] = {a: dict(seeds=vals[a], best=max(vals[a]), spread=max(vals[a]) - min(vals[a])) for a in archs}
S["opt_2x"] = {r["arch"]: float(r["J"]) for r in best if r["budget"] == "2400"}
S["baselines"] = {b["baseline"]: dict(J=float(b["J"]), u_gain=(float(b["u_gain"]) if b["u_gain"] not in ("", "None") else None), violation=float(b["violation"])) for b in bl}
V = json.load(open(R + "S3_verify_summary.json")); vr = list(csv.DictReader(open(R + "S3_verify_exact.csv")))
S["verify"] = {n: dict(AP=f"{v['ap_consistent']}/{v['cases']}", stable=v["stable_exact"], J_exact=v["J_exact"]) for n, v in V.items()}
S["pade_zeta_error_vs_exact"] = {k: max(abs(float(r[f"pade{k}_zeta"]) - float(r["exact_zeta"])) for r in vr) for k in (3, 5, 7, 9)}
if os.path.exists(R + "S3_holdout_summary.json"):
    Hs = json.load(open(R + "S3_holdout_summary.json")); S["holdout_linear"] = Hs
    names = list(Hs); fig, ax = plt.subplots(figsize=(11, 4))
    ax.bar(np.arange(len(names)), [Hs[n]["min_zeta"] for n in names], color=["C3" if ("SSDC" in n) else "C0" for n in names], alpha=.8, label="min zeta")
    ax.plot(np.arange(len(names)), [Hs[n]["p10_zeta"] for n in names], "k^", label="10th percentile zeta")
    for i, n in enumerate(names): ax.text(i, 0.02, f"{Hs[n]['stable']}/{Hs[n]['valid']}", rotation=90, fontsize=6, ha="center", color="w")
    ax.axhline(0, c="k", lw=.7); ax.set_xticks(np.arange(len(names))); ax.set_xticklabels(names, rotation=55, ha="right", fontsize=6.5); ax.legend(fontsize=7)
    ax.set_title("Hold-out (192 conditions not used in optimisation): min / p10 damping; labels = stable / valid", fontsize=8)
    fig.tight_layout(); fig.savefig(F + "figS3_02_holdout_linear.png", dpi=170); plt.close(fig)
for fn, key in (("S3_td_runs.csv", "td"), ("S3_td_holdout_runs.csv", "tdh"), ("S3_lowgain_td_runs.csv", "lowgain_td")):
    if os.path.exists(R + fn):
        rows = list(csv.DictReader(open(R + fn))); out = collections.defaultdict(collections.Counter)
        for r in rows: out[r["design"]][r["outcome"]] += 1
        S[key] = {k: dict(v) for k, v in out.items()}
        met = collections.defaultdict(dict)
        for d in out:
            rr = [r for r in rows if r["design"] == d and r.get("peak_dP") not in (None, "", "None")]
            if rr: met[d] = dict(median_peak_dP=float(np.median([float(r["peak_dP"]) for r in rr])), max_peak_dP=float(max(float(r["peak_dP"]) for r in rr)),
                                 median_IAE=float(np.median([float(r["IAE"]) for r in rr])), max_peak_current=float(max(float(r["peak_current"]) for r in rows if r["design"] == d)),
                                 max_frac_u_clipped=float(max(float(r["frac_u_clipped"]) for r in rows if r["design"] == d)), max_peak_u=float(max(float(r["peak_u"]) for r in rows if r["design"] == d)))
        S[key + "_metrics"] = met
if os.path.exists(R + "S3_continuation.json"):
    C = json.load(open(R + "S3_continuation.json")); fig, ax = plt.subplots(1, 2, figsize=(11, 4)); S["continuation"] = {}
    for k, v in C.items():
        a = ax[0] if k.startswith("g_path") else ax[1]
        a.plot(v["values"], v["zeta_least"], lw=1, label=k.replace("|300", ""))
        for sw in v["least_damped_family_switches"]: a.plot(sw["value"], v["zeta_least"][sw["step"]], "kx", ms=5)
        S["continuation"][k] = dict(switches=v["least_damped_family_switches"], families=v["families"], max_step_jump=v["max_step_jump"], exact_spots=v["exact_spots"])
    ax[0].set_xlabel("feed-forward gain g (B3 settings)"); ax[1].set_xlabel("SSDC gain K"); ax[0].invert_xaxis()
    for a in ax: a.set_ylabel("least damping ratio (in band)"); a.legend(fontsize=6); a.axhline(0, c="k", lw=.6)
    ax[0].set_title("Continuation in g: x = least-damped root changes family", fontsize=8); ax[1].set_title("Continuation in K", fontsize=8)
    fig.tight_layout(); fig.savefig(F + "figS3_03_continuation.png", dpi=170); plt.close(fig)
if os.path.exists(R + "S3_lowgain_linear.csv"):
    lg = list(csv.DictReader(open(R + "S3_lowgain_linear.csv"))); S["lowgain_linear"] = lg
    fig, ax = plt.subplots(figsize=(5.5, 3.6)); Ks = [float(r["K"]) for r in lg]
    ax.plot(Ks, [float(r["J"]) for r in lg], "o-", label="J_rob"); ax2 = ax.twinx(); ax2.plot(Ks, [float(r["u_gain"]) if r["u_gain"] not in ("", "None") else 0 for r in lg], "s--", color="C3", label="peak |H(E->u)|")
    ax2.axhline(0.5, color="C3", lw=.7, ls=":"); ax.set_xlabel("SSDC gain K (B4: g = 0.75, phi = -30 deg)"); ax.set_ylabel("J_rob"); ax2.set_ylabel("effort gain (pu/pu)", color="C3")
    ax.set_title("Lower-gain SSDC: damping vs effort", fontsize=8); fig.tight_layout(); fig.savefig(F + "figS3_04_lowgain.png", dpi=170); plt.close(fig)
if os.path.exists(R + "S3_td_timeseries.npz"):
    Z = np.load(R + "S3_td_timeseries.npz"); fig, ax = plt.subplots(2, 1, figsize=(9, 6), sharex=True)
    for n in ("B3_Rff_g0.75", "B4_Rff_g0.75+SSDC", "W_F5_g+all", "W_S3_all+SSDC_sat", "W_F5P_g+all_perf", "W_S3P_all+SSDC_sat_perf"):
        k = f"{n}|300|None|L5_scr_3.0_to_1.25"
        if k in Z: a = Z[k]; ax[0].plot(a[0], a[1], lw=.8, label=n); ax[1].plot(a[0], a[2], lw=.8)
    ax[0].set_ylabel("P (pu)"); ax[1].set_ylabel("SSDC u (pu)"); ax[1].set_xlabel("t (s)"); ax[0].legend(fontsize=7, ncol=2)
    ax[0].set_title("SCR step 3.0 -> 1.25 at 0.2 s, 300 us, limits on, noise", fontsize=8); fig.tight_layout(); fig.savefig(F + "figS3_05_timeseries.png", dpi=170); plt.close(fig)
json.dump(S, open(R + "S3_summary.json", "w"), indent=1, default=float); print("ok")
# ---------------- seed-robust fair comparison (hold-out) + ablation + fairness extension
if os.path.exists(R + "S3_seed_holdout.csv"):
    sh = list(csv.DictReader(open(R + "S3_seed_holdout.csv")))
    pairs = [("relaxed bounds", "F5_g+all", "S3_all+SSDC_sat"), ("relaxed, PLL damping <= 2 (post-hoc)", "F5_g+all_zwide", "S3_all+SSDC_sat_zwide"),
             ("performance class", "F5P_g+all_perf", "S3P_all+SSDC_sat_perf"), ("performance, PLL damping <= 2 (post-hoc)", "F5P_g+all_perf_zwide", "S3P_all+SSDC_sat_perf_zwide"),
             ("g only (performance)", "F1P_g_perf", "S2P_g+SSDC_sat_perf"), ("g only (perf., zwide)", "F1P_g_perf_zwide", "S2P_g+SSDC_sat_perf_zwide")]
    fig, ax = plt.subplots(1, 2, figsize=(11, 4)); S["fair_pairs"] = {}
    for i, (lab, a, b) in enumerate(pairs):
        for j, (arch, col, key) in enumerate(((a, "C0", "train_J"), (b, "C3", "train_J"))):
            rr = [r for r in sh if r["arch"] == arch]
            ax[0].plot([i + (j - 0.5) * 0.25] * len(rr), [float(r["train_J"]) for r in rr], "o", color=col, ms=4)
            ax[1].plot([i + (j - 0.5) * 0.25] * len(rr), [float(r["min_zeta"]) for r in rr], "o", color=col, ms=4)
        fa = [float(r["min_zeta"]) for r in sh if r["arch"] == a]; fb = [float(r["min_zeta"]) for r in sh if r["arch"] == b]
        ta = [float(r["train_J"]) for r in sh if r["arch"] == a]; tb = [float(r["train_J"]) for r in sh if r["arch"] == b]
        S["fair_pairs"][lab] = dict(ssdc_free=a, ssdc=b, train_free=ta, train_ssdc=tb, hold_free=fa, hold_ssdc=fb,
                                     hold_best_diff=max(fb) - max(fa), hold_worst_diff=min(fb) - min(fa), train_best_diff=max(tb) - max(ta))
    for a in ax: a.set_xticks(range(len(pairs))); a.set_xticklabels([p[0] for p in pairs], rotation=30, ha="right", fontsize=7)
    ax[0].set_ylabel("training J_rob (each seed)"); ax[1].set_ylabel("hold-out min zeta (192 conditions, each seed)")
    ax[0].set_title("Blue: best SSDC-free; red: with SSDC (saturation-aware)", fontsize=8); ax[1].set_title("Same designs on the hold-out set", fontsize=8)
    fig.tight_layout(); fig.savefig(F + "figS3_06_fair_comparison.png", dpi=170); plt.close(fig)
if os.path.exists(R + "S3_ssdc_ablation.csv"): S["ablation"] = list(csv.DictReader(open(R + "S3_ssdc_ablation.csv")))
for fn, key in (("S3_td_fair_runs.csv", "td_fair"), ("S3_td_holdout_fair_runs.csv", "tdh_fair")):
    if os.path.exists(R + fn):
        rows = list(csv.DictReader(open(R + fn))); out = collections.defaultdict(collections.Counter)
        for r in rows: out[r["design"]][r["outcome"]] += 1
        S[key] = {k: dict(v) for k, v in out.items()}
json.dump(S, open(R + "S3_summary.json", "w"), indent=1, default=float); print("ok2")

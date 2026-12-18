"""Stage 4 figures, all drawn from saved numerical outputs in results/K (see figures/K/FIGURE_MANIFEST_K.md).  python3 -I src/make_K4_figs.py"""
import os, sys, json, csv
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = os.path.join(_HERE, "..", "results", "K") + os.sep; F = os.path.join(_HERE, "..", "figures", "K") + os.sep; os.makedirs(F, exist_ok=True)
plt.rcParams.update({"font.size": 8, "axes.titlesize": 8, "legend.fontsize": 6.5})
fl = lambda x: float(x) if x not in ("", "None", None) else np.nan
rd = lambda fn: list(csv.DictReader(open(R + fn)))
SHORT = {"B0_ORIG": "B0", "B1_R_fullFF": "B1", "B2_Rff_g0.50": "B2", "B3_Rff_g0.75": "B3", "B4_Rff_g0.75+SSDC": "B4", "B5_PLLonly_K3": "B5", "W_F1_g": "F1", "W_F4_g+pred": "F4",
         "W_F5_g+all": "F5", "W_S1_g+SSDC": "S1", "W_S2_g+SSDC_sat": "S2", "W_S3_all+SSDC_sat": "S3", "W_F1P_g_perf": "F1P", "W_F5P_g+all_perf": "F5P", "W_S2P_g+SSDC_sat_perf": "S2P",
         "W_S3P_all+SSDC_sat_perf": "S3P", "W_F5_g+all_zwide": "F5z", "W_S3_all+SSDC_sat_zwide": "S3z", "W_F5P_g+all_perf_zwide": "F5Pz", "W_S3P_all+SSDC_sat_perf_zwide": "S3Pz"}
sh = lambda n: SHORT.get(n, SHORT.get(n[2:], n) if n.startswith("C_") else n)

# ---- fig 1: PLL bandwidth definitions
L = rd("K4_1_linear_metrics.csv"); names = [r["design"] for r in L if r["cond"] == "REF"]
fig, ax = plt.subplots(figsize=(11, 3.6)); x = np.arange(len(names)); w = 0.2
get = lambda n, c, k: fl([r for r in L if r["design"] == n and r["cond"] == c][0][k])
ax.bar(x - 1.5 * w, [get(n, "REF", "fn_pll") for n in names], w, label="f_n (design)"); ax.bar(x - 0.5 * w, [get(n, "REF", "pll_bw3dB_analytic_Hz") for n in names], w, label="-3 dB, stand-alone analytic")
ax.bar(x + 0.5 * w, [get(n, "REF", "pll_bw3dB_measured_Hz") for n in names], w, label="-3 dB measured in grid, SCR 3.0"); ax.bar(x + 1.5 * w, [get(n, "WEAK", "pll_bw3dB_measured_Hz") for n in names], w, label="-3 dB measured in grid, SCR 1.25")
ax.axhline(15, c="k", ls=":", lw=.7); ax.text(len(names) - 0.5, 15.5, "old f_n >= 15 Hz floor", ha="right", fontsize=6.5)
ax.set_xticks(x); ax.set_xticklabels([sh(n) for n in names], rotation=45, ha="right"); ax.set_ylabel("Hz"); ax.set_ylim(0, 100); ax.legend(ncol=4); ax.set_title("K4.1: PLL natural frequency vs analytic vs measured tracking bandwidth (300 us delay)")
fig.tight_layout(); fig.savefig(F + "figS4_01_pll_bandwidth_definitions.png", dpi=170); plt.close(fig)

# ---- fig 2: tracking frequency responses
Z = np.load(R + "K4_1_frf.npz"); fr = Z["freqs"]; fig, ax = plt.subplots(1, 2, figsize=(10, 3.4))
for n in ("B4_Rff_g0.75+SSDC", "W_F5_g+all", "W_S3_all+SSDC_sat", "W_F5P_g+all_perf", "W_S3P_all+SSDC_sat_perf", "W_F5_g+all_zwide"):
    H = Z[n]; ax[0].semilogx(fr, 20 * np.log10(np.abs(H[:, 0, 1])), lw=1, label=sh(n)); ax[1].semilogx(fr, 20 * np.log10(np.abs(H[:, 7, 2])), lw=1, label=sh(n))
ax[0].axhline(-3, c="k", ls=":", lw=.7); ax[1].axhline(-3, c="k", ls=":", lw=.7)
ax[0].set_title("PLL tracking |H(theta_g -> delta)|, SCR 1.25, 300 us"); ax[1].set_title("active-current tracking |H(i_d* -> i_d)|, SCR 1.25, 300 us")
for a in ax: a.set_xlabel("Hz"); a.set_ylabel("dB"); a.set_ylim(-30, 10); a.legend(ncol=2)
fig.tight_layout(); fig.savefig(F + "figS4_02_tracking_frf.png", dpi=170); plt.close(fig)

# ---- fig 3: joint optimisation per seed
if os.path.exists(R + "K4_opt_best.csv"):
    B = rd("K4_opt_best.csv") + (rd("K4_opt_best_P4.csv") if os.path.exists(R + "K4_opt_best_P4.csv") else [])
    archs = ["A_g", "B_g+PLLfilter", "C_g+Rv", "D_g+pred", "ALL_SSDCfree", "E_ALL+fixedSSDC", "F_ALL+SSDC", "G_ALL+schedSSDC"]
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.8), sharey=True)
    for k, cls in enumerate(("R", "P30")):
        for i, a in enumerate(archs):
            rr = [r for r in B if r["arch"] == a and r["cls"] == cls]
            for r in rr:
                feas = fl(r["violation"]) == 0; ax[k].plot(i, fl(r["J"]), "o" if feas else "x", color="C3" if a[0] in "EFG" else "C0", ms=5, alpha=.85)
        ax[k].set_xticks(range(len(archs))); ax[k].set_xticklabels(archs, rotation=40, ha="right"); ax[k].set_title(f"class {cls}: training J_rob per seed (o feasible, x infeasible)"); ax[k].grid(alpha=.3)
    ax[0].set_ylabel("J_rob (25 robust training cases)"); fig.tight_layout(); fig.savefig(F + "figS4_03_joint_optimisation.png", dpi=170); plt.close(fig)

# ---- fig 4: hold-out per seed
if os.path.exists(R + "K4_holdout_summary.json"):
    S = json.load(open(R + "K4_holdout_summary.json")); fig, ax = plt.subplots(1, 2, figsize=(11, 3.8), sharey=True)
    for k, cls in enumerate(("R", "P30")):
        for i, a in enumerate(archs):
            for key, s in S.items():
                if key.startswith(a + "|" + cls + "|"): ax[k].plot(i, s["min_zeta"], "o", color="C3" if a[0] in "EFG" else "C0", ms=5, alpha=.85)
        ax[k].set_xticks(range(len(archs))); ax[k].set_xticklabels(archs, rotation=40, ha="right"); ax[k].set_title(f"class {cls}: hold-out min zeta (192 conditions) per seed"); ax[k].grid(alpha=.3)
    for key, s in S.items():
        if "|" not in key: ax[0].axhline(s["min_zeta"], c="gray", lw=.6, ls="--"); ax[0].text(7.6, s["min_zeta"], sh(key), fontsize=6, va="center")
    ax[0].set_ylabel("hold-out min zeta"); fig.tight_layout(); fig.savefig(F + "figS4_04_holdout.png", dpi=170); plt.close(fig)

# ---- fig 5: time-domain outcomes
if os.path.exists(R + "S4_td_runs.csv"):
    T = rd("S4_td_runs.csv"); des = list(dict.fromkeys(r["design"] for r in T)); scen = list(dict.fromkeys(r["scenario"] for r in T))
    M = np.full((len(des), len(scen)), np.nan); C = np.zeros((len(des), len(scen)))
    for i, d in enumerate(des):
        for j, s in enumerate(scen):
            rr = [r for r in T if r["design"] == d and r["scenario"] == s]; C[i, j] = sum(r["outcome"] != "settled" for r in rr)
            v = [fl(r.get("peak_dP", "")) for r in rr if r["outcome"] != "diverged"]; M[i, j] = max(v) if v else np.nan
    fig, ax = plt.subplots(figsize=(13, 5)); im = ax.imshow(M, aspect="auto", cmap="viridis", vmin=0, vmax=0.6)
    for i in range(len(des)):
        for j in range(len(scen)):
            if C[i, j] > 0: ax.text(j, i, f"x{int(C[i, j])}", ha="center", va="center", color="red", fontsize=7, fontweight="bold")
    ax.set_xticks(range(len(scen))); ax.set_xticklabels(scen, rotation=70, ha="right", fontsize=6); ax.set_yticks(range(len(des))); ax.set_yticklabels([d.replace("C_", "") for d in des], fontsize=6.5)
    plt.colorbar(im, ax=ax, label="max peak |dP| over 3 noise seeds (pu)"); ax.set_title("K4.3: nonlinear scenarios; 'xN' = number of noise seeds (of 3) not settled")
    fig.tight_layout(); fig.savefig(F + "figS4_05_td_outcomes.png", dpi=170); plt.close(fig)

# ---- fig 6: benchmark margins
if os.path.exists(R + "K4_5_loop_margins.csv"):
    Mg = rd("K4_5_loop_margins.csv"); fig, ax = plt.subplots(figsize=(6, 3.6))
    for E in ("1.0", "1.02", "1.05"):
        for z, ls in (("0.707", "-"), ("1.0", "--")):
            rr = [r for r in Mg if r["E"] == E and r["zeta"] == z]; ax.plot([fl(r["pll_Hz"]) for r in rr], [fl(r["pm_deg"]) for r in rr], ls, marker="o", ms=3, label=f"E {E}, zeta {z}")
    ax.axhline(0, c="k", lw=.7); ax.set_xlabel("PLL 'bandwidth' (natural frequency, Hz)"); ax.set_ylabel("phase margin of the P-loop (deg)"); ax.legend(ncol=2); ax.set_title("K4.5: Wu et al. 2021 benchmark, own full model")
    fig.tight_layout(); fig.savefig(F + "figS4_06_benchmark_margins.png", dpi=170); plt.close(fig)

# ---- fig 7: discrete cross-validation
if os.path.exists(R + "K4_6_discrete_xval.csv"):
    X = rd("K4_6_discrete_xval.csv"); fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
    for r in X:
        if r["alive_cont"] == "True" and r["alive_disc"] == "True":
            ax[0].plot(fl(r["mode_zeta_cont"]), fl(r["mode_zeta_disc"]), "o", ms=3, color="C0" if r["test"] == "sag10" else "C3"); ax[1].plot(fl(r["peak_dP_cont"]), fl(r["peak_dP_disc"]), "o", ms=3, color="C0" if r["test"] == "sag10" else "C3")
    for a, lab in zip(ax, ("dominant post-event mode damping", "peak |dP| (pu)")):
        lim = a.get_xlim(); a.plot(lim, lim, "k:", lw=.7); a.set_xlabel(lab + ", continuous + pure delay"); a.set_ylabel(lab + ", sampled + ZOH")
    ax[0].set_title("blue: 10 % sag, red: 10 deg jump; Ts 100/200/400 us"); fig.tight_layout(); fig.savefig(F + "figS4_07_discrete_xval.png", dpi=170); plt.close(fig)

# ---- fig 8: Pade convergence and branches
if os.path.exists(R + "K4_6_pade_exact.csv"):
    P = rd("K4_6_pade_exact.csv"); fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
    for n in (3, 5, 7, 9): ax[0].semilogy(n, max(fl(r[f"err_zeta_pade{n}"]) for r in P), "ks"); ax[0].semilogy([n] * len(P), [fl(r[f"err_zeta_pade{n}"]) + 1e-17 for r in P], ".", color="C0", alpha=.4)
    ax[0].set_xlabel("Pade order"); ax[0].set_ylabel("|zeta_Pade - zeta_exact|"); ax[0].set_title("K4.6: Pade convergence, 11 designs x 12 cases (squares = max)")
    if os.path.exists(R + "K4_6_branches.json"):
        Bj = json.load(open(R + "K4_6_branches.json"))
        for key in ("ALL_SSDCfree|R|1.25", "F_ALL+SSDC|R|1.25", "ALL_SSDCfree|P30|1.25", "F_ALL+SSDC|P30|1.25", "C_W_F5_g+all|1.25", "C_W_S3_all+SSDC_sat|1.25"):
            if key in Bj:
                ld = Bj[key]["least_damped"]; ax[1].plot([d["T_us"] for d in ld], [d["zeta"] for d in ld], lw=1, label=key.replace("C_", "").replace("|1.25", ""))
                for sw in Bj[key]["switches"]: ax[1].plot(sw["T_us"], [d["zeta"] for d in ld if d["T_us"] == sw["T_us"]][0], "kx", ms=5)
        ax[1].set_xlabel("inner delay (us), predictor horizon fixed"); ax[1].set_ylabel("least in-band damping"); ax[1].set_title("branch tracking at SCR 1.25 (x = least-damped family changes)"); ax[1].legend()
    fig.tight_layout(); fig.savefig(F + "figS4_08_pade_branches.png", dpi=170); plt.close(fig)

# ---- fig 9: B_min sensitivity
if os.path.exists(R + "K4_Statistical_Comparison.csv"):
    St = rd("K4_Statistical_Comparison.csv"); fig, ax = plt.subplots(1, 2, figsize=(9, 3.4))
    for a, col in (("ALL_SSDCfree", "C0"), ("F_ALL+SSDC", "C3")):
        xs, jb, jw, hb, hw = [], [], [], [], []
        for cls, xv in (("R", 0), ("P20", 20), ("P30", 30), ("P45", 45), ("P30A", 32)):
            rr = [r for r in St if r["cls"] == cls and r["arch"] == a]
            if rr: xs.append(xv); jb.append(fl(rr[0]["J_best"])); jw.append(fl(rr[0]["J_worst"])); hb.append(fl(rr[0]["hold_best"])); hw.append(fl(rr[0]["hold_worst"]))
        ax[0].errorbar(xs, jb, yerr=[np.array(jb) - np.array(jw), np.zeros(len(jb))], fmt="o-", color=col, label=a, capsize=3); ax[1].errorbar(xs, hb, yerr=[np.array(hb) - np.array(hw), np.zeros(len(hb))], fmt="o-", color=col, label=a, capsize=3)
    for a, lab in zip(ax, ("training J_rob (best, bar down to worst seed)", "hold-out min zeta (best, bar to worst seed)")): a.set_xlabel("B_min (Hz); 0 = class R; 32 = P30 + actuator bandwidth"); a.set_ylabel(lab); a.legend(); a.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(F + "figS4_09_Bmin_sensitivity.png", dpi=170); plt.close(fig)
print("figures done")

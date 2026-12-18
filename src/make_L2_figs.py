"""Figures for L2B, drawn only from saved data (results/L/*.npz, *.csv)."""
import os, sys, csv, json
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "L") + os.sep; F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "figures", "L") + os.sep
Z = np.load(R + "L2_emt_timeseries.npz"); ZA = np.load(R + "L2_emt_posthoc_timeseries.npz"); man = []
# fig L2_01: traces
fig, ax = plt.subplots(2, 2, figsize=(11, 6.5), sharex=True)
for col, (d, s) in enumerate([("ALL_SSDCfree|P30A", 1.25), ("F_ALL+SSDC|P30A", 3.0)]):
    for row, ev in enumerate(["sag10", "phase10"]):
        k = f"{d}|{s}|{ev}|200|K"; a = ax[row, col]
        a.plot(Z[k + "|emt|t"] - 1.2, Z[k + "|emt|P"], lw=0.6, color="0.6", label="EMT, switched (1 ms avg.)")
        a.plot(ZA[k + "|avg|t"] - 1.2, ZA[k + "|avg|P"], lw=1.2, color="C0", label="EMT, averaged PWM")
        a.plot(Z[k + "|dq|t"] - 0.2, Z[k + "|dq|P"], "--", lw=1.2, color="C3", label="dq model (K_sim4, Tdi = 1.5 Ts)")
        a.set_xlim(-0.05, 0.6); pd_ = Z[k + "|dq|P"]; a.set_ylim(np.nanmin(pd_) - 0.06, np.nanmax(pd_) + 0.06); a.grid(alpha=0.3); a.set_title(f"{d}, SCR {s}, {ev}", fontsize=9)
        if row == 1: a.set_xlabel("t − t_event (s)")
        if col == 0: a.set_ylabel("P (pu)")
ax[0, 0].legend(fontsize=7); fig.suptitle("L2B: active power after a 10 % sag / 10° phase jump — switching EMT vs averaged-PWM EMT vs dq model (Ts = 200 µs)", fontsize=9); fig.tight_layout()
fig.savefig(F + "figL2_01_traces.png", dpi=150); man.append(dict(figure="figL2_01_traces.png", data="results/L/L2_emt_timeseries.npz, L2_emt_posthoc_timeseries.npz", script="src/make_L2_figs.py"))
# fig L2_02: peak dP scatter (declared) and post-hoc averaged
rows = list(csv.DictReader(open(R + "L2_emt_compare.csv"))); ph = list(csv.DictReader(open(R + "L2_emt_posthoc.csv")))
fig, ax = plt.subplots(1, 3, figsize=(12, 4))
x = [float(r["peak_dP_dq"]) for r in rows]; y = [float(r["peak_dP_emt"]) for r in rows]; c = ["C3" if r["event"] == "sag10" else "C0" for r in rows]
ax[0].scatter(x, y, c=c, s=18); ax[0].plot([0, 0.25], [0, 0.25], "k--", lw=0.8); ax[0].fill_between([0, 0.25], [0, 0.25 * 0.85], [0.02, 0.25 * 1.15], color="0.9"); ax[0].set_title("switched EMT vs dq (declared metric, 44 cases)", fontsize=8)
x2 = [float(r["peak_dP_dq"]) for r in ph]; y2 = [float(r["peak_dP_averaged"]) for r in ph]; c2 = ["C3" if r["event"] == "sag10" else "C0" for r in ph]
ax[1].scatter(x2, y2, c=c2, s=18); ax[1].plot([0, 0.25], [0, 0.25], "k--", lw=0.8); ax[1].fill_between([0, 0.25], [0, 0.25 * 0.85], [0.02, 0.25 * 1.15], color="0.9"); ax[1].set_title("averaged-PWM EMT vs dq (POST-HOC, 28 cases)", fontsize=8)
for a in ax[:2]: a.set_xlabel("peak ΔP, dq model (pu)"); a.set_ylabel("peak ΔP, EMT (pu)"); a.grid(alpha=0.3)
ax[2].bar(range(len(ph)), [float(r["noise_std_P_switched"]) for r in ph], color="0.5"); ax[2].set_title("pre-event std of 1 ms P, switched EMT (noise floor)", fontsize=8); ax[2].set_ylabel("pu"); ax[2].set_xlabel("case index (L2_emt_posthoc.csv)")
fig.tight_layout(); fig.savefig(F + "figL2_02_peakdP.png", dpi=150); man.append(dict(figure="figL2_02_peakdP.png", data="results/L/L2_emt_compare.csv, L2_emt_posthoc.csv", script="src/make_L2_figs.py"))
# fig L2_03: delay sensitivity
fig, ax = plt.subplots(1, 2, figsize=(9, 3.6))
for i, ev in enumerate(["sag10", "phase10"]):
    for d, mk in (("ALL_SSDCfree|P30A", "o"), ("F_ALL+SSDC|P30A", "s")):
        for s, col in ((1.25, "C3"), (3.0, "C0")):
            rr = sorted([r for r in rows if r["design"] == d and float(r["SCR"]) == s and r["event"] == ev and r["Kmode"] == "K"], key=lambda r: float(r["Ts_us"]))
            ax[i].plot([float(r["Ts_us"]) for r in rr], [float(r["peak_dP_emt"]) for r in rr], mk + "-", color=col, label=f"{d.split('|')[0]} SCR {s} EMT")
            ax[i].plot([float(r["Ts_us"]) for r in rr], [float(r["peak_dP_dq"]) for r in rr], mk + "--", color=col, mfc="none", label=f"{d.split('|')[0]} SCR {s} dq")
    ax[i].set_xlabel("Ts (µs)  [dq: Tdi = 1.5 Ts]"); ax[i].set_ylabel("peak ΔP (pu)"); ax[i].set_title(ev); ax[i].grid(alpha=0.3)
ax[0].legend(fontsize=6); fig.tight_layout(); fig.savefig(F + "figL2_03_delay.png", dpi=150); man.append(dict(figure="figL2_03_delay.png", data="results/L/L2_emt_compare.csv", script="src/make_L2_figs.py"))
json.dump(man, open(F + "figL2_manifest.json", "w"), indent=1); print("ok")

"""Phase O figures (every panel from a results/O file; manifest figures/O/figO_manifest.json)."""
import sys; sys.path.insert(0, "/home/claude/resub/tex/fig600"); import panelfix
import os, json, csv, glob
import numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
_HERE = "/home/claude/pkgO/src"; RO = os.path.join(_HERE, "..", "results", "O") + os.sep; FO = "/home/claude/resub/tex/figures/"
os.makedirs(FO, exist_ok=True); MAN = {}
plt.rcParams.update({"font.size": 8, "figure.dpi": 150})


def rd(f): return list(csv.DictReader(open(RO + f)))


# Fig 1: delay continuation of the sampled-model modes (A s3005, SCR 5) vs continuous roots
r = [x for x in rd("O1_Sampled_Data_Roots.csv") if x["design"] == "A_DE_s3005" and x["SCR"] == "5.0"]
fig, ax = plt.subplots(1, 2, figsize=(7.2, 3.0))
s = [x for x in r if x["source"] == "sampled" and x["oscillatory"] == "True"]; c = [x for x in r if x["source"] == "continuous_exact"]
sc = ax[0].scatter([float(x["T_di_us"]) for x in s], [float(x["f_Hz"]) for x in s], c=[float(x["zeta"]) for x in s], s=6, cmap="viridis", vmin=0, vmax=0.5)
ax[0].scatter([float(x["T_di_us"]) for x in c], [float(x["f_Hz"]) for x in c], marker="x", c="r", s=14, label="continuous exact-delay roots")
ax[0].axhline(2500, ls="--", c="k", lw=0.7); ax[0].set_ylim(0, 3200); ax[0].set_xlabel(r"$T_{di}$ (µs)"); ax[0].set_ylabel("frequency (Hz, principal branch)"); ax[0].legend(fontsize=7, loc="center right"); plt.colorbar(sc, ax=ax[0], label=r"damping ratio $\zeta$ (sampled map)")
ax[0].set_title("(a) modes against delay, design A (seed 3005), SCR 5", fontsize=8)
cont = [x for x in rd("O1_alias_continuation.csv") if x["design"] == "A_DE_s3005" and x["SCR"] == "5.0"]
ax[1].plot([float(x["T_di_us"]) for x in cont], [float(x["zeta_min"]) for x in cont], "-o", ms=3, label=r"sampled map, $\zeta_{\min}$")
em = [x for x in rd("O1_alias_emt.csv") if x["design"] == "A_DE_s3005" and x["SCR"] == "5.0" and x["record"] == "twin_avg" and float(x["zeta"]) < 0.3]
ax[1].plot([float(x["T_di_us"]) for x in em], [float(x["zeta"]) for x in em], "s", c="C3", ms=5, label="averaged EMT twin (identified)")
ax[1].set_xlabel(r"$T_{di}$ (µs)"); ax[1].set_ylabel(r"minimum damping ratio $\zeta_{\min}$"); ax[1].legend(fontsize=7); ax[1].set_title("(b) minimum damping ratio against delay", fontsize=8); ax[1].grid(alpha=0.3)
plt.tight_layout(); plt.savefig(FO + "figO1_delay_continuation.png"); plt.close()
MAN["figO1_delay_continuation.png"] = ["O1_Sampled_Data_Roots.csv", "O1_alias_continuation.csv", "O1_alias_emt.csv"]

# Fig 2: hold-out min zeta per architecture, O1 (sampled objective) vs Phase-N designs re-scored
A = rd("O1_All_Runs.csv"); N = rd("O1_rescore_N.csv")
fig, ax = plt.subplots(figsize=(7, 3.6)); labs = ["A", "B", "C", "D"]; archs = ["SF_ALL", "SSDC_F", "SF_PLEAD", "SF_DFF"]
for i, (l, a) in enumerate(zip(labs, archs)):
    y = [float(x["hold_min"]) for x in A if x["arch"] == a]; ax.plot(np.full(len(y), i) + np.random.default_rng(0).uniform(-0.12, 0.12, len(y)), y, "o", c="C0", ms=4, label="Phase O (sampled objective)" if i == 0 else None)
    yn = [float(x["samp_hold_min"]) for x in N if x["arch"] == (a if a != "SF_DFF" else "SF_PLUS") and x["opt"] == "DE"]
    ax.plot(np.full(len(yn), i + 0.3), yn, "x", c="C3", ms=5, label="Phase N designs (same sampled metric)" if i == 0 else None)
ax.set_xticks(range(4)); ax.set_xticklabels(["A SF_ALL", "B SSDC_F", "C SF_PLEAD", "D SF_DFF / (N: SF_PLUS)"]); ax.set_ylabel("hold-out min zeta (sampled, 192 cases)"); ax.legend(fontsize=7); ax.grid(alpha=0.3)
plt.tight_layout(); plt.savefig("/tmp/figO2_holdout_by_arch.png"); plt.close(); MAN["figO2_holdout_by_arch.png"] = ["O1_All_Runs.csv", "O1_rescore_N.csv"]

# Fig 3: cross-model ranking scatter
R = N + rd("O1_rescore_O.csv")
fig, ax = plt.subplots(1, 2, figsize=(7.2, 3.0))
for src, c in (("N", "C3"), ("O", "C0")):
    S = [x for x in R if x["source"] == src and x["feasible_native"] == "True" and x["orig_hold_min"] not in ("", "nan")]
    ax[0].plot([float(x["orig_hold_min"]) for x in S], [float(x["samp_hold_min"]) for x in S], "o" if src == "O" else "x", c=c, ms=4, label=("continuous-objective designs" if src == "N" else "sampled-objective designs"))
    ax[1].plot([float(x["corr_hold_min"]) for x in S], [float(x["samp_hold_min"]) for x in S], "o" if src == "O" else "x", c=c, ms=4, label=("continuous-objective designs" if src == "N" else "sampled-objective designs"))
ax[0].set_xlabel(r"hold-out $\zeta_{\min}$, original Padé in-band objective"); ax[1].set_xlabel(r"hold-out $\zeta_{\min}$, continuous exact-delay objective (cut)"); ax[0].set_title("(a) original objective", fontsize=8); ax[1].set_title("(b) continuous exact-delay objective with Nyquist cut", fontsize=8)
for a in ax: a.set_ylabel(r"hold-out $\zeta_{\min}$, sampled-data map"); a.legend(fontsize=7); a.grid(alpha=0.3)
plt.tight_layout(); plt.savefig(FO + "figO3_cross_model.png"); plt.close(); MAN["figO3_cross_model.png"] = ["O1_rescore_N.csv", "O1_rescore_O.csv"]

# Fig 4: EMT switching vs twin vs map (O1-A, SCR 5, 500 us, 10 deg) - from O3 npz? use band decay npz records (vcmd_q)
z = np.load(RO + "O3_band_decay.npz"); t = np.arange(1200) * 0.2
fig, ax = plt.subplots(1, 2, figsize=(9, 3.2))
ax[0].plot(t, z["N_A_DE_s3005_600_sw"], lw=0.6, label="switching EMT (ripple-cancelled)"); ax[0].plot(t, z["N_A_DE_s3005_600_tw"], lw=0.9, label="averaged twin"); ax[0].set_xlim(0, 60); ax[0].set_xlabel("ms after 10 deg phase step"); ax[0].set_ylabel("delta v_cmd,q (pu)"); ax[0].legend(fontsize=7); ax[0].set_title("N-A s3005, SCR 5, T_di 600 us")
bd = [x for x in rd("O3_band_decay.csv") if x["design"] == "N_A_DE_s3005" and x["T_di_us"] == "600.0" and x["band"] == "300-600"]
ax[1].semilogy([float(x["t_ms"]) for x in bd], [float(x["rms_switching"]) for x in bd], "-o", ms=3, label="switching, 300-600 Hz band RMS"); ax[1].semilogy([float(x["t_ms"]) for x in bd], [max(float(x["rms_twin"]), 1e-6) for x in bd], "-s", ms=3, label="twin"); ax[1].axhline(float(bd[0]["rms_noise_floor"]), ls="--", c="k", lw=0.7, label="no-event ripple floor")
ax[1].set_xlabel("window start (ms)"); ax[1].set_ylabel("band RMS (pu)"); ax[1].legend(fontsize=7); ax[1].set_title("band-limited decay")
plt.tight_layout(); plt.savefig("/tmp/figO4_switching_vs_twin.png"); plt.close(); MAN["figO4_switching_vs_twin.png"] = ["O3_band_decay.npz", "O3_band_decay.csv"]

# Fig 5: O2 architecture comparison (training J and largest stable delay)
C = rd("O2_Architecture_Comparison.csv"); fig, ax = plt.subplots(1, 2, figsize=(8, 3.4)); des = ["A_LCL", "A_LCLp", "A_C05", "B1_LCL", "B2_LCL"]
for i, d in enumerate(des):
    S = [x for x in C if x["design"] == d]; ax[0].plot(np.full(len(S), i), [float(x["train_obj"]) for x in S], "o", ms=4, c="C0")
    ax[1].plot(np.full(len(S), i), [json.loads(x["max_stable_Tdi_us"])["SCR5.0"] or 0 for x in S], "o", ms=4, c="C1")
for a in ax: a.set_xticks(range(5)); a.set_xticklabels(des, rotation=20); a.grid(alpha=0.3)
ax[0].set_ylabel("training objective (sampled)"); ax[0].axhline(0, c="k", lw=0.6); ax[1].set_ylabel("largest stable T_di at SCR 5 (us)"); ax[1].axhline(450, ls="--", c="k", lw=0.7)
plt.tight_layout(); plt.savefig("/tmp/figO5_O2_architectures.png"); plt.close(); MAN["figO5_O2_architectures.png"] = ["O2_Architecture_Comparison.csv"]

# Fig 6: Wang benchmark boundary vs kp
W = json.load(open(RO + "O3_benchmark_wang_v2.json")); fig, ax = plt.subplots(figsize=(3.5, 3.2))
for var, lab in (("a_authors", "first mapping (decoupling kept)"), ("b_Xc0", "decoupling removed"), ("c_Xc0_Ponly", "decoupling removed, P-only")):
    kp = sorted(float(k) for k in W["boundary"][var]); y = [W["boundary"][var][str(int(k)) if k >= 1 else str(k)][0] if W["boundary"][var][str(int(k)) if k >= 1 else str(k)] else np.nan for k in kp]
    ax.plot(kp, y, "-o", ms=3, label=lab)
ax.axhline(1 / 6, ls="--", c="k", lw=0.8, label=r"analytical $\omega_s/6$"); ax.set_xscale("log"); ax.set_xlabel(r"$k_p$"); ax.set_ylabel(r"stability boundary $\omega_{res}/\omega_s$"); ax.legend(fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=2, frameon=False); ax.set_xticks([0.5,1,2,5,10,20]); ax.set_xticklabels(["0.5","1","2","5","10","20"]); ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator()); ax.grid(alpha=0.3)
plt.tight_layout(); plt.savefig(FO + "figO6_wang_benchmark.png", bbox_inches="tight"); plt.close(); MAN["figO6_wang_benchmark.png"] = ["O3_benchmark_wang_v2.json"]
json.dump({k: ["results/O/" + v for v in vs] for k, vs in MAN.items()}, open("/tmp/figO_manifest.json", "w"), indent=1); print(list(MAN))

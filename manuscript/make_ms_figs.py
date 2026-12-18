"""Manuscript figures F3, F5, F7, F8, F10 from Phase-O data (plus the review's rv3_output.json). Run: python3 -I make_ms_figs.py"""
import os, sys, json, csv, glob
import numpy as np, matplotlib, warnings
warnings.filterwarnings("ignore"); np.seterr(all="ignore")
matplotlib.use("Agg"); import matplotlib.pyplot as plt
P = "/home/claude/pkgO/"; RO = P + "results/O/"; FO = os.path.dirname(os.path.abspath(__file__)) + "/figures/"
sys.path.insert(0, P + "src")
plt.rcParams.update({"font.size": 8, "figure.dpi": 200, "axes.grid": True, "grid.alpha": 0.3})
rd = lambda f: list(csv.DictReader(open(RO + f)))

# ---------------- F3: map vs twin (A s3005, SCR 5 / 600 us, 0.5 deg) + identified modes vs eigenvalues
import O_sampled as OS, O_emt as OE
from N3_run import run_of, mp_modes
p = json.load(open(P + "results/N/runs/N1_SF_ALL_P30A_DE_s3005.json"))["best"]; TS = 200e-6; TE = 1.0; NK = 300; PH = 0.5
S = OS.Sampled(p, 5.0, 600); S.equilibrium(); S.linearise(); md = OS.modes(S.Ad, TS)
tw = OE.simulate([run_of(p, 5.0, ("L",), ("phase", PH))], T=TE + NK * TS + 0.002, t_event=TE, switching=False, extra_delay=1.5)
k0 = int(np.argmin(np.abs(tw["tc"] - TE))); z = S.z0[None].copy(); rec = []
for k in range(NK): z, o = S.step(z, {"phi": np.radians(PH)}, out=True); rec.append(o["iq"][0])
_, o0 = S.step(S.z0[None], out=True); ym = np.array(rec) - o0["iq"][0]; yt = tw["iq"][k0:k0 + NK, 0] - tw["iq"][k0 - 50:k0, 0].mean(); t = np.arange(NK) * TS * 1e3
fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.3))
ax[0].plot(t, yt * 1e3, lw=1.2, label="averaged EMT twin"); ax[0].plot(t, ym * 1e3, "--", lw=1.0, label="sampled-data map"); ax[0].set_xlim(0, 40); ax[0].set_xlabel("time after step (ms)"); ax[0].set_ylabel(r"$\Delta i_q$ (10$^{-3}$ pu)"); ax[0].legend(fontsize=7); ax[0].set_title("(a) SCR 5, $T_{di}$ 600 µs, 0.5° phase step", fontsize=8)
v4 = [x for x in rd("O1_verify_V4_modes.csv") if float(x["emt_zeta"]) < 0.3]
ax[1].scatter([float(x["map_f"]) for x in v4], [float(x["map_zeta"]) for x in v4], s=16, marker="o", facecolors="none", edgecolors="C0", label=r"$A_d$ eigenvalues")
ax[1].scatter([float(x["emt_f"]) for x in v4], [float(x["emt_zeta"]) for x in v4], s=9, marker="x", c="C3", label="identified from twin")
ax[1].set_xscale("log"); ax[1].set_xlabel("frequency (Hz, principal branch)"); ax[1].set_ylabel(r"damping ratio $\zeta$"); ax[1].legend(fontsize=7); ax[1].set_title("(b) lightly damped modes, 40 cases (37/37 within tolerance)", fontsize=8)
plt.tight_layout(); plt.savefig(FO + "F3_verification.png"); plt.close()
print("F3 nrmse", np.sqrt(np.mean((yt - ym) ** 2)) / np.abs(yt).max())

# ---------------- F10: convergence traces
fig, ax = plt.subplots(1, 4, figsize=(7.2, 2.1), sharey=True); labs = {"SF_ALL": "A", "SSDC_F": "B", "SF_PLEAD": "C", "SF_DFF": "D"}
for i, a in enumerate(labs):
    for f in sorted(glob.glob(RO + f"runs/O1_{a}_P30A_DE_s60*.json")):
        tr = np.array(json.load(open(f))["trace"]); ax[i].plot(tr[:, 0], np.maximum(tr[:, 1], -0.1), lw=0.7)
    ax[i].set_title(f"({'abcd'[i]}) architecture {labs[a]}", fontsize=8); ax[i].set_xlabel("evaluations"); ax[i].set_ylim(-0.1, 0.42)
ax[0].set_ylabel("best objective so far")
plt.tight_layout(); plt.savefig(FO + "F10_convergence.png"); plt.close()

# ---------------- F5: hold-out by architecture (global and <2 kHz), with Phase-N and no-cut
A = rd("O1_All_Runs.csv"); rv = json.load(open("/home/claude/prewrite/scratch/review/rv3_output.json"))
rvd = {v["file"]: v for v in rv}
fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.4), sharey=True); rng = np.random.default_rng(0)
for j, (key, ttl) in enumerate((("min_zeta", "(a) all modes (principal branch)"), ("min_zeta_below2k", "(b) modes below 2 kHz"))):
    for i, a in enumerate(labs):
        yo = [rvd[x["file"]][key] for x in A if x["arch"] == a]; ax[j].plot(i + rng.uniform(-0.12, 0.12, len(yo)), yo, "o", c="C0", ms=4, label="sampled objective (this work)" if i == 0 else None)
        an = a if a != "SF_DFF" else "SF_PLUS"
        yn = [v[key] for v in rv if v["src"] == "N" and f"_{an}_" in v["file"] and "_DE_" in v["file"] and v["n_stable"] == 192]
        ax[j].plot(i + 0.3 + rng.uniform(-0.06, 0.06, len(yn)), yn, "x", c="C3", ms=5, label="continuous exact-delay objective (cut)" if i == 0 else None)
    ync = [v[key] for v in rv if v["src"] == "nocut"]; ax[j].plot(np.full(len(ync), -0.3) + rng.uniform(-0.05, 0.05, len(ync)), ync, "s", c="C2", ms=4, label="continuous exact-delay objective (no cut)")
    ax[j].set_xticks(range(4)); ax[j].set_xticklabels(["A", "B", "C", "D / D$_N$"]); ax[j].set_title(ttl, fontsize=8); ax[j].set_xlim(-0.6, 3.6)
ax[0].set_ylabel(r"hold-out minimum $\zeta$ (192 cases)"); h, l = ax[0].get_legend_handles_labels(); fig.legend(h, l, fontsize=7, loc="upper center", ncol=3, frameon=False)
plt.tight_layout(rect=(0, 0, 1, 0.9)); plt.savefig(FO + "F5_holdout.png"); plt.close()

# ---------------- F7: switching vs twin + band decay + time-step convergence
z = np.load(RO + "O3_band_decay.npz"); tt = np.arange(1200) * 0.2
fig, ax = plt.subplots(1, 3, figsize=(7.2, 2.4))
ax[0].plot(tt, z["N_A_DE_s3005_600_sw"], lw=0.6, label="switching EMT, ripple-cancelled"); ax[0].plot(tt, z["N_A_DE_s3005_600_tw"], lw=1.0, label="averaged twin"); ax[0].set_xlim(0, 60); ax[0].set_xlabel("time after 10° step (ms)"); ax[0].set_ylabel(r"$\Delta v_{cmd,q}$ (pu)"); ax[0].legend(fontsize=6.5); ax[0].set_title("(a) SCR 5, $T_{di}$ 600 µs", fontsize=8)
bd = [x for x in rd("O3_band_decay.csv") if x["design"] == "N_A_DE_s3005" and x["T_di_us"] == "600.0" and x["band"] == "300-600"]
ax[1].semilogy([float(x["t_ms"]) for x in bd], [float(x["rms_switching"]) for x in bd], "-o", ms=3, label="switching"); ax[1].semilogy([float(x["t_ms"]) for x in bd], [max(float(x["rms_twin"]), 1e-6) for x in bd], "-s", ms=3, label="twin"); ax[1].axhline(float(bd[0]["rms_noise_floor"]), ls="--", c="k", lw=0.7, label="no-event ripple floor")
ax[1].set_xlabel("window start (ms)"); ax[1].set_ylabel("300–600 Hz band RMS (pu)"); ax[1].legend(fontsize=6.5); ax[1].set_title("(b) band-limited decay", fontsize=8)
ns = {}
for k, f in (("50", "O3_emt_O1nsub50.csv"), ("100", "O3_emt_O1.csv"), ("200", "O3_emt_O1nsub200.csv")):
    ns[k] = [float(x["nrmse_sw_vs_twin_iq"]) for x in rd(f) if x["SCR"] == "5.0" and x["T_di_us"] == "500.0"]
for i, d in enumerate(["A", "B", "C", "D"]): ax[2].plot([50, 100, 200], [ns[k][i] for k in ("50", "100", "200")], "-o", ms=3, label=f"design {d}")
ax[2].set_xscale("log"); ax[2].set_xticks([50, 100, 200]); ax[2].set_xticklabels(["50", "100", "200"]); ax[2].set_xlabel("sub-steps per $T_s$"); ax[2].set_ylabel("NRMSE $i_q$, switching vs twin"); ax[2].legend(fontsize=6.5); ax[2].set_title("(c) time-step convergence", fontsize=8)
plt.tight_layout(); plt.savefig(FO + "F7_emt.png"); plt.close()

# ---------------- F8: O2 architectures + attribution heat map
C = rd("O2_Architecture_Comparison.csv"); at = rd("O2_attribution.csv")
fig = plt.figure(figsize=(7.2, 3.3)); gs = fig.add_gridspec(1, 3, width_ratios=[1, 1, 1.6], wspace=0.5)
ax0 = fig.add_subplot(gs[0]); ax1 = fig.add_subplot(gs[1]); ax2 = fig.add_subplot(gs[2]); des = ["A_LCL", "A_LCLp", "A_C05", "B1_LCL", "B2_LCL"]
for i, d in enumerate(des):
    Sx = [x for x in C if x["design"] == d]; ax0.plot(np.full(len(Sx), i), [float(x["train_obj"]) for x in Sx], "o", ms=4, c="C0"); ax1.plot(np.full(len(Sx), i), [json.loads(x["max_stable_Tdi_us"])["SCR5.0"] or 0 for x in Sx], "o", ms=4, c="C1")
for a in (ax0, ax1): a.set_xticks(range(5)); a.set_xticklabels(["A LCL", "A LCL+R$_d$", "A C05", "B1 AD $i_1$", "B2 AD $i_2$"], fontsize=6, rotation=45, ha="right")
ax0.set_ylabel("training objective"); ax0.axhline(0, c="k", lw=0.6); ax0.set_title("(a) co-design outcome", fontsize=8); ax1.set_ylabel("largest stable $T_{di}$, SCR 5 (µs)"); ax1.axhline(450, ls="--", c="k", lw=0.7); ax1.set_title("(b) delay margin", fontsize=8)
dn = ["O1_A_L_s6003", "O2_A_LCL_s8002", "O2_A_LCLp_s8004", "O2_B1_LCL_s8001", "O2_B2_LCL_s8002"]; abl = []
[abl.append(x["ablation"]) for x in at if x["ablation"] not in abl]
M = np.full((len(abl), len(dn)), np.nan)
for x in at:
    if x["design"] in dn: M[abl.index(x["ablation"]), dn.index(x["design"])] = int(x["n_stable"])
im = ax2.imshow(M, cmap="viridis", vmin=0, vmax=28, aspect="auto"); ax2.set_yticks(range(len(abl))); ax2.set_yticklabels([a[:26] for a in abl], fontsize=6); ax2.yaxis.tick_right(); ax2.set_xticks(range(len(dn))); ax2.set_xticklabels(["O1-A (L)", "A_LCL", "A_LCL+R$_d$", "B1 AD", "B2 AD"], fontsize=6.5, rotation=20)
for i in range(M.shape[0]):
    for j in range(M.shape[1]): ax2.text(j, i, f"{int(M[i, j])}", ha="center", va="center", fontsize=5.5, color="w" if M[i, j] < 14 else "k")
ax2.grid(False); ax2.set_title("(c) stable training cases (of 28), one-at-a-time", fontsize=8)
plt.tight_layout(); plt.savefig(FO + "F8_fidelity.png", bbox_inches="tight"); plt.close()
json.dump({"F3_verification.png": ["O1_verify.py re-run (A s3005, SCR 5, 600 us, 0.5 deg)", "O1_verify_V4_modes.csv"], "F10_convergence.png": ["runs/O1_*.json trace"], "F5_holdout.png": ["O1_All_Runs.csv", "O1_rescore_N.csv", "runs/O4nocut_*.json", "rv3_output.json"], "F7_emt.png": ["O3_band_decay.npz", "O3_band_decay.csv", "O3_emt_O1.csv", "O3_emt_O1nsub50.csv", "O3_emt_O1nsub200.csv"], "F8_fidelity.png": ["O2_Architecture_Comparison.csv", "O2_attribution.csv"], "figO1_delay_continuation.png": ["O1_Sampled_Data_Roots.csv", "O1_alias_continuation.csv", "O1_alias_emt.csv"], "figO3_cross_model.png": ["O1_rescore_N.csv", "O1_rescore_O.csv"], "figO6_wang_benchmark.png": ["O3_benchmark_wang_v2.json"]}, open(FO + "manifest.json", "w"), indent=1)
print("done")

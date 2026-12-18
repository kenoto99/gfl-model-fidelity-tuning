"""Figures for J3 from saved results only (no recomputation)."""
import os, sys, json, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = "results/J/"; F = "figures/J/"; os.makedirs(F, exist_ok=True)
d = json.load(open(R + "J3_benchmark.json"))
sw = d["pll_sweep"]; f = [r["pll_Hz"] for r in sw]
fig, ax = plt.subplots(1, 2, figsize=(9, 3.4))
ax[0].plot(f, [r["crit_re"] for r in sw], "o-"); ax[0].axhline(0, c="k", lw=.8)
for x, lab in ((11, "paper: unstable"), (14, "paper: stable")): ax[0].axvline(x, ls="--", c="gray"); ax[0].text(x + .1, ax[0].get_ylim()[1] * .9, lab, fontsize=7)
ax[0].set_xlabel("PLL bandwidth (Hz)"); ax[0].set_ylabel("Re(critical mode) (1/s)"); ax[0].set_title("Benchmark, E = 1.0 pu (ASSUMED)", fontsize=9)
ax[1].plot(f, [r["crit_f_Hz"] for r in sw], "s-"); ax[1].axhline(6, ls=":", c="r"); ax[1].set_xlabel("PLL bandwidth (Hz)"); ax[1].set_ylabel("critical-mode frequency (Hz)")
ax[1].set_title("outer-loop bandwidth 6 Hz (dotted)", fontsize=9)
fig.tight_layout(); fig.savefig(F + "figJ3_01_pll_sweep.png", dpi=160); plt.close(fig)
ec = d["E_at_stability_crossing"]; fig, ax = plt.subplots(figsize=(4.8, 3.4))
ax.plot([float(k) for k in ec], list(ec.values()), "o-", label="E at Re(crit)=0"); ax.axhline(1.0, c="k", ls="--", label="E = 1.0 (assumed baseline)")
lo, hi = d["E_band_reproducing_R1_and_R2"]; ax.axhspan(lo, hi, color="orange", alpha=.25, label="E band giving R1 & R2 (POST-HOC)")
ax.set_xlabel("PLL bandwidth (Hz)"); ax.set_ylabel("grid source voltage E (pu)"); ax.legend(fontsize=7); ax.set_title("Stable above the curve", fontsize=9)
fig.tight_layout(); fig.savefig(F + "figJ3_02_E_sensitivity.png", dpi=160); plt.close(fig)
z = np.load(R + "J3_timeseries.npz"); fig, ax = plt.subplots(1, 3, figsize=(11, 3.2), sharey=True)
for i, pll in enumerate((11, 14, 20)):
    for P0 in (0.9, 0.97, 0.99):
        t, P = z[f"t_{pll}_{P0}"], z[f"P_{pll}_{P0}"]; ax[i].plot(t, P, lw=.8, label=f"P* {P0}->1.0")
    ax[i].set_title(f"PLL {pll} Hz (trace ending early = loss of sync)", fontsize=8); ax[i].set_xlim(2.3, 5); ax[i].set_xlabel("t (s)"); ax[i].set_ylim(-0.5, 2)
ax[0].set_ylabel("P (pu)"); ax[0].legend(fontsize=7); fig.tight_layout(); fig.savefig(F + "figJ3_03_time_domain.png", dpi=160); plt.close(fig)
g = list(csv.DictReader(open(R + "J3_ssdc_grid.csv"))); K = sorted({float(r["K"]) for r in g}); ph = sorted({float(r["phi"]) for r in g})
M = np.full((len(ph), len(K)), np.nan)
for r in g: M[ph.index(float(r["phi"])), K.index(float(r["K"]))] = float(r["zmin"])
fig, ax = plt.subplots(figsize=(5.2, 3.6)); im = ax.pcolormesh(K, ph, M, shading="nearest", cmap="viridis"); fig.colorbar(im, label="worst-case zeta_min over 45 cases")
ax.set_xlabel("SSDC gain K"); ax.set_ylabel("lead-lag phase (deg)"); ax.set_title("SSDC on benchmark: no point stabilises all 45 cases", fontsize=8)
fig.tight_layout(); fig.savefig(F + "figJ3_04_ssdc_grid.png", dpi=160); plt.close(fig)
print("ok")

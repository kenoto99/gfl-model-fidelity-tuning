"""K2 figures from saved results only -> figures/K/figK2_*.png, results/K/K2_summary.json"""
import os, sys, json, csv, collections
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = os.path.join(_HERE, "..", "results", "K") + os.sep; F = os.path.join(_HERE, "..", "figures", "K") + os.sep; os.makedirs(F, exist_ok=True)
cfg = json.load(open(R + "K2_config.json")); B = json.load(open(R + "K2_boundaries.json")); rows = list(csv.DictReader(open(R + "K2_sweep.csv")))
SH = {"none": "no SSDC", "PhaseB_fixed_original": "original fixed (Phase B)", "F_robust_fixed": "Phase F robust fixed", "J2A_robust_fixed": "A (max-min)",
      "J2A2_fixed_POSTHOC": "A2*", "J2B_schedule": "B schedule", "Classical_adaptive_offline_table": "classical table", "J4_Rstab_M4_POSTHOC": "R_stab*"}
D = cfg["delays_us"]; S = {}
# boundary vs delay
fig, ax = plt.subplots(figsize=(7, 4.2)); bt = {}
for c in cfg["controllers"]:
    ys = []
    for d in D:
        b = [x for x in B if x["controller"] == c and x["delay_us"] == d and x["model"] == "exact"][0]
        y = b.get("scr_boundary_exact_refined") or b["scr_boundary_grid"]
        if b["scr_boundary_grid"] is None: y = np.nan
        elif "whole grid" in b["note"]: y = 1.05
        ys.append(y)
    bt[c] = ys; ax.plot(D, ys, "o-", ms=3, label=SH[c])
ax.axhline(1.05, c="gray", ls=":", lw=.8); ax.text(5, 1.07, "grid floor (stable down to 1.05)", fontsize=7, color="gray")
ax.set_xlabel("inner converter delay (us)"); ax.set_ylabel("SCR stability boundary (exact delays)"); ax.set_ylim(1.0, 3.05)
ax.set_title("Lowest SCR above which the loop is stable (missing = unstable at SCR 3.0)", fontsize=8); ax.legend(fontsize=7, ncol=2)
fig.tight_layout(); fig.savefig(F + "figK2_01_scr_boundary_vs_delay.png", dpi=170); plt.close(fig)
S["exact_boundary_table"] = {c: dict(zip([str(d) for d in D], [None if (isinstance(v, float) and np.isnan(v)) else v for v in bt[c]])) for c in bt}
S["boundary_notes"] = {f"{x['controller']}|{x['delay_us']}": x["note"] for x in B if x["model"] == "exact" and x["note"]}
# mode loci from mode tables (no SSDC and A), SCR 1.25 and 2.0
M = json.load(open(R + "K2_mode_tables.json"))
fig, ax = plt.subplots(1, 2, figsize=(10, 4)); cols = {"PLL": "C0", "network current": "C3", "current-PI integrator": "C2", "inner-delay Pade": "C4", "SSDC filters": "C1"}
for a, c in zip(ax, ("none", "J2A_robust_fixed")):
    for scr, mk in (("1.25", "o"), ("2.0", "s")):
        for d in cfg["required_us"]:
            for m in M.get(f"{c}|{scr}|{d}", []):
                if m["f_Hz"] < 0.5: continue
                a.scatter(m["re"], m["f_Hz"], s=8 + d / 15, marker=mk, color=cols.get(m["dominant"], "k"), alpha=.75)
    a.axvline(0, c="k", lw=.7); a.set_xlabel("Re (1/s)"); a.set_ylabel("f (Hz)"); a.set_xlim(-700, 80); a.set_title(f"{SH[c]}: exact roots, SCR 1.25 (o) / 2.0 (s); size ~ delay 0-450 us", fontsize=8)
for k, v in cols.items(): ax[1].scatter([], [], color=v, label=k)
ax[1].legend(fontsize=7, title="dominant participation", title_fontsize=7); fig.tight_layout(); fig.savefig(F + "figK2_02_exact_mode_map.png", dpi=170); plt.close(fig)
# Pade convergence
ex = {(r["controller"], r["SCR"], r["delay_us"]): r for r in rows if r["model"] == "exact"}
conv = {}
for n in (3, 5, 7, 9):
    P = [r for r in rows if r["model"] == f"pade{n}"]
    d = [abs(float(r["max_re"]) - float(ex[(r["controller"], r["SCR"], r["delay_us"])]["max_re"])) for r in P]
    conv[n] = dict(max_abs_dmaxre=max(d), flips=sum((float(r["max_re"]) < 0) != (float(ex[(r["controller"], r["SCR"], r["delay_us"])]["max_re"]) < 0) for r in P),
                   inband_unmatched=sum(int(r["n_inband_unmatched"]) for r in P), n=len(P))
fig, ax = plt.subplots(figsize=(4.6, 3.4)); ax.semilogy(list(conv), [max(v["max_abs_dmaxre"], 1e-14) for v in conv.values()], "o-")
ax.set_xlabel("Pade order (inner and SSDC delay)"); ax.set_ylabel("max |max Re(Pade) - max Re(exact)| (1/s)"); ax.set_title(f"{conv[3]['n']} cases; 0 stability flips for n >= 3", fontsize=8)
fig.tight_layout(); fig.savefig(F + "figK2_03_pade_convergence.png", dpi=170); plt.close(fig)
S["pade_convergence_vs_exact"] = conv
ap = [r for r in rows if r["model"] == "argument_principle"]
S["argument_principle"] = dict(n=len(ap), max_residual=max(float(r["ap_residual"]) for r in ap),
                               mismatch_vs_exact_found=sum(int(ex[(r["controller"], r["SCR"], r["delay_us"])]["n_rhp_found"]) != int(r["n_rhp"]) for r in ap))
S["boundary_ap_checks"] = dict(n=sum("ap_rhp_at_boundary_plus_0.01" in b for b in B),
                               consistent=sum(b.get("ap_rhp_at_boundary_plus_0.01") == 0 and b.get("ap_rhp_at_boundary_minus_0.01", 0) > 0 for b in B if "ap_rhp_at_boundary_plus_0.01" in b))
td = list(csv.DictReader(open(R + "K2_timedomain.csv"))); S["timedomain_boundary_checks"] = dict(n=len(td), agree=sum(r["agree"] == "True" for r in td))
# PLL-mode damping vs delay (no SSDC)
fig, ax = plt.subplots(figsize=(5.6, 3.6)); pll = {}
for scr in ("1.25", "1.6", "2.0", "3.0"):
    zs = []
    for d in cfg["required_us"]:
        ms = [m for m in M.get(f"none|{scr}|{d}", []) if m["dominant"] == "PLL" and m["f_Hz"] > 20]
        m = min(ms, key=lambda m: m["zeta"]) if ms else None; zs.append(m["zeta"] if m else np.nan)
        pll[f"{scr}|{d}"] = (m["f_Hz"], m["zeta"], m["shares"]) if m else None
    ax.plot(cfg["required_us"], zs, "o-", label=f"SCR {scr}")
ax.axhline(0, c="k", lw=.7); ax.set_xlabel("inner converter delay (us)"); ax.set_ylabel("damping ratio of PLL-grid mode"); ax.legend(fontsize=7)
ax.set_title("No SSDC: PLL-dominated 35-45 Hz mode (exact)", fontsize=8); fig.tight_layout(); fig.savefig(F + "figK2_04_pll_mode_vs_delay.png", dpi=170); plt.close(fig)
S["pll_mode_no_ssdc"] = pll
cl = collections.Counter((r["controller"], r["least_class"]) for r in ex.values() if float(r["max_re"]) > 0); S["unstable_case_dominant_class"] = {f"{a}|{b}": v for (a, b), v in cl.items()}
json.dump(S, open(R + "K2_summary.json", "w"), indent=1, default=float)
print(json.dumps({k: S[k] for k in ("pade_convergence_vs_exact", "argument_principle", "boundary_ap_checks", "timedomain_boundary_checks", "unstable_case_dominant_class")}, indent=1, default=float))
print(json.dumps(S["pll_mode_no_ssdc"], default=float)[:1500])

"""J4 figures and summary tables from saved results only (no recomputation).  -> figures/J/figJ4_*.png, results/J/J4_summary.json"""
import os, sys, json, csv, gzip, collections
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = os.path.join(_HERE, "..", "results", "J") + os.sep; F = os.path.join(_HERE, "..", "figures", "J") + os.sep
SHORT = {"none": "none", "PhaseB_fixed_original": "PhB orig", "F_robust_fixed": "F rob", "F_reviewer_fixed": "F rev", "J2A_robust_fixed": "A",
         "J2A2_fixed_POSTHOC": "A2*", "J2B_schedule": "B", "J2B2_schedule_POSTHOC": "B2*", "Classical_adaptive_offline_table": "CA",
         "J4_Rstab_M4_POSTHOC": "Rstab*", "J4_RA2_M4_POSTHOC": "RA2*"}
S = {}

# ---------------- modal
M = json.load(open(R + "J4_modal_summary.json")); V = list(M["summary"]); C = list(M["summary"]["M0"])
fig, ax = plt.subplots(1, 2, figsize=(11, 3.8)); w = 0.16
for i, v in enumerate(V):
    st = [M["summary"][v][c]["n_stable"] / M["summary"][v][c]["n_cases"] for c in C]
    sp = [M["summary"][v][c]["n_spec"] / M["summary"][v][c]["n_cases"] for c in C]
    x = np.arange(len(C)) + (i - 2) * w
    ax[0].bar(x, st, w, label=v); ax[1].bar(x, sp, w, label=v)
for a, t in zip(ax, ("closed-loop stable fraction", "spec-met fraction (zeta_low>=0.55, zeta_all>=0.40, maxRe<=-1)")):
    a.set_xticks(range(len(C))); a.set_xticklabels([SHORT[c] for c in C], rotation=45, fontsize=7); a.set_title(t, fontsize=8); a.set_ylim(0, 1)
ax[0].legend(fontsize=7, ncol=5); fig.tight_layout(); fig.savefig(F + "figJ4_01_modal_by_variant.png", dpi=160); plt.close(fig)
S["modal"] = {v: {c: dict(stable=M["summary"][v][c]["n_stable"], spec=M["summary"][v][c]["n_spec"], n=M["summary"][v][c]["n_cases"],
                          nominal_success_SCR=M["summary"][v][c]["nominal_success_SCR"], nominal_stable_SCR=M["summary"][v][c]["nominal_stable_SCR"],
                          robust_success_SCR=M["summary"][v][c]["robust_success_SCR"], all_stable_SCR=M["summary"][v][c]["all_stable_SCR"]) for c in C} for v in V}

# ---------------- delay validation
D = json.load(open(R + "J4_delay_validation.json"))
pc = list(csv.DictReader(open(R + "J4_pade_convergence.csv")))
fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
ns = [1, 2, 3, 5, 7]; ax[0].semilogy(ns, [max(abs(float(r["d_max_re_vs_n9"])) for r in pc if int(r["pade_n"]) == n) for n in ns], "o-")
ax[0].set_xlabel("Pade order n (inner and SSDC delay)"); ax[0].set_ylabel("max |max Re(n) - max Re(9)| (1/s)"); ax[0].set_title("V1: 140 cases, M2/M3", fontsize=8)
cs = D["V3_delay_margin"]["cases"]
for k, c in enumerate(cs):
    ax[1].plot([k, k], [c["sim_last_stable_ms"] or 0, c["sim_first_unstable_ms"] or 6], "k-", lw=4, alpha=.35)
    ax[1].plot(k, c["pade5_margin_ms"], "rx"); ax[1].plot(k, c["pade9_margin_ms"], "b+")
ax[1].set_xticks(range(len(cs))); ax[1].set_xticklabels([f"{c['SCR']}\n{SHORT[c['controller']]}" for c in cs], fontsize=7)
ax[1].set_ylabel("SSDC delay margin (ms)"); ax[1].set_title("V3: exact-delay bracket (grey) vs Pade-5 (x), Pade-9 (+), M3", fontsize=8)
fig.tight_layout(); fig.savefig(F + "figJ4_02_delay_validation.png", dpi=160); plt.close(fig)
S["delay_validation"] = dict(V1={k: v for k, v in D["V1_pade_convergence"].items()}, V2={k: v for k, v in D["V2_exact_vs_pade"].items() if k != "disagreements"},
                             V3=[{k: v for k, v in c.items() if k != "sim_sweep"} for c in cs])

# ---------------- dynamic
rows = list(csv.DictReader(open(R + "J4_dynamic_runs.csv")))
def outcome(r):
    if r["diverged"] == "True": return "diverged"
    return "settled" if r["settled_final"] == "True" else "limit cycle / not settled"
sc = list(dict.fromkeys(r["scenario"] for r in rows)); pls = list(dict.fromkeys(r["plant"] for r in rows))
ctr = list(dict.fromkeys((r["controller"], r["est_error"], r["rate_limited"]) for r in rows))
G = np.zeros((len(ctr), len(sc) * len(pls))); cmap = {"settled": 2, "limit cycle / not settled": 1, "diverged": 0}
for r in rows:
    i = ctr.index((r["controller"], r["est_error"], r["rate_limited"])); j = sc.index(r["scenario"]) * len(pls) + pls.index(r["plant"]); G[i, j] = cmap[outcome(r)]
fig, ax = plt.subplots(figsize=(8, 0.28 * len(ctr) + 1.6))
ax.imshow(G, cmap=matplotlib.colors.ListedColormap(["#d62728", "#ffbf00", "#2ca02c"]), vmin=0, vmax=2, aspect="auto")
ax.set_yticks(range(len(ctr))); ax.set_yticklabels([f"{SHORT.get(c, c)} {('e=' + e) if e else ''} {('RL' if rl == 'True' else 'noRL') if e else ''}" for c, e, rl in ctr], fontsize=7)
ax.set_xticks(range(len(sc) * len(pls))); ax.set_xticklabels([f"{s.split('_')[0]}\n{p.split('_')[0]}" for s in sc for p in pls], fontsize=7)
ax.set_title("J4 dynamic SCR on M4 (green settled, amber limit cycle, red diverged)", fontsize=8); fig.tight_layout(); fig.savefig(F + "figJ4_03_dynamic_outcomes.png", dpi=160); plt.close(fig)
cnt = collections.OrderedDict()
for r in rows:
    k = f"{r['controller']}|err={r['est_error'] or 'n/a'}|RL={r['rate_limited'] or 'n/a'}"; cnt.setdefault(k, collections.Counter())[outcome(r)] += 1
S["dynamic_outcomes"] = {k: dict(v) for k, v in cnt.items()}
agg = collections.OrderedDict()
for r in rows:
    if r["rate_limited"] == "False": continue
    agg.setdefault(r["controller"], collections.Counter())[outcome(r)] += 1
S["dynamic_outcomes_by_controller_RL"] = {k: dict(v) for k, v in agg.items()}
S["dynamic_saturation"] = {"runs_with_any_saturation": sum(r["saturated"] == "True" for r in rows), "n_runs": len(rows)}
S["dynamic_frozen_agreement"] = dict(agree=sum((outcome(r) == "settled") == (r["frozen_final_max_re"] not in ("", "None") and float(r["frozen_final_max_re"]) < 0) for r in rows), n=len(rows))
# settled-run performance by controller (S3 only has many settled runs; report all settled)
perf = collections.defaultdict(list)
for r in rows:
    if outcome(r) == "settled": perf[r["controller"]].append((r["scenario"], r["plant"], r["est_error"], float(r["peak_dP_sag"]), float(r["IAE_P_sag"])))
S["settled_performance"] = perf
# time series example
Z = np.load(R + "J4_dynamic_timeseries.npz"); labels = list(Z["labels"])
for s in ("S1_step_3.0_to_1.4", "S3_step_1.4_to_2.5"):
    key = f"{s}|P0_nominal"; t = Z[key + "|t"]
    fig, ax = plt.subplots(3, 1, figsize=(8, 6.5), sharex=True)
    for name in ("none|None|True", "J2A_robust_fixed|None|True", "J2A2_fixed_POSTHOC|None|True", "J2B_schedule|0.0|True", "Classical_adaptive_offline_table|0.0|True",
                 "J4_Rstab_M4_POSTHOC|None|True"):
        if name not in labels: continue
        j = labels.index(name); lab = SHORT.get(name.split("|")[0], name)
        ax[0].plot(t, Z[key + "|P"][:, j], lw=.7, label=lab); ax[1].plot(t, Z[key + "|dw"][:, j] * 50, lw=.7); ax[2].plot(t, Z[key + "|u"][:, j], lw=.7)
    ax[0].set_ylabel("P (pu)"); ax[1].set_ylabel("dw_PLL (Hz)"); ax[2].set_ylabel("SSDC u (pu)"); ax[2].set_xlabel("t (s)"); ax[0].legend(fontsize=7, ncol=3)
    ax[0].set_title(f"{s}, nominal plant, M4 (traces end at divergence)", fontsize=8); ax[1].set_ylim(-12, 12)
    fig.tight_layout(); fig.savefig(F + f"figJ4_04_timeseries_{s.split('_')[0]}.png", dpi=160); plt.close(fig)

# ---------------- redesign
if os.path.exists(R + "J4_redesign_M4.json"):
    RD = json.load(open(R + "J4_redesign_M4.json")); g = list(csv.DictReader(open(R + "J4_redesign_M4_grid.csv")))
    K = sorted({float(r["K"]) for r in g}); P = sorted({float(r["phi"]) for r in g}); Mx = np.full((len(P), len(K)), np.nan)
    for r in g: Mx[P.index(float(r["phi"])), K.index(float(r["K"]))] = min(float(r["worst_max_re"]), 100)
    fig, ax = plt.subplots(figsize=(5.6, 3.8)); im = ax.pcolormesh(K, P, Mx, shading="nearest", cmap="RdYlGn_r"); fig.colorbar(im, label="worst-case max Re over design set (clipped 100)")
    ax.plot(RD["R_stab"]["K"], RD["R_stab"]["phi"], "k*", ms=10)
    ax.set_xlabel("K"); ax.set_ylabel("phi (deg)"); ax.set_title("POST-HOC M4 grid: no point is robustly stable", fontsize=8)
    fig.tight_layout(); fig.savefig(F + "figJ4_05_M4_redesign_grid.png", dpi=160); plt.close(fig)
    S["redesign"] = {k: v for k, v in RD.items()}
json.dump(S, open(R + "J4_summary.json", "w"), indent=1, default=str)
print(json.dumps(S["dynamic_outcomes_by_controller_RL"], indent=0)); print(S["dynamic_frozen_agreement"], S["dynamic_saturation"])

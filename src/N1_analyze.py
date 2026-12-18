"""N1 analysis exactly as pre-registered (results/N/N0_Frozen_Protocol.json: endpoints, verdict rules, convergence gate).
Inputs: results/N/runs/N1_*.json.  Outputs: N1_All_Runs.csv, N1_Convergence.csv, N1_Holdout_Statistics.csv, N1_primary_endpoint.json,
N1_secondary_tests.csv, figures/N/figN1_*.png + figures/N/figN1_manifest.json.      python3 -I src/N1_analyze.py
"""
import os, sys, json, csv, glob
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from scipy import stats
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

RN = os.path.join(_HERE, "..", "results", "N") + os.sep; FIG = os.path.join(_HERE, "..", "figures", "N") + os.sep; os.makedirs(FIG, exist_ok=True)
COL = {"SF_ALL": "#2a78d6", "SSDC_F": "#eb6834", "SF_PLEAD": "#1baf7a", "SF_PLUS": "#eda100"}
LABEL = {"SF_ALL": "A SF_ALL", "SSDC_F": "B SSDC_F", "SF_PLEAD": "C SF_PLEAD", "SF_PLUS": "D SF_PLUS"}
plt.rcParams.update({"axes.grid": True, "grid.color": "#e4e3df", "grid.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False, "font.size": 9})
THR = 0.05


def wcsv(fn, rows):
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(RN + fn, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(rows)


def hl(x, y): return float(np.median(np.subtract.outer(np.asarray(x, float), np.asarray(y, float))))


def boot_hl(x, y, n=10000, seed=0):
    rng = np.random.default_rng(seed); x = np.asarray(x, float); y = np.asarray(y, float); out = np.empty(n)
    for i in range(n): out[i] = hl(rng.choice(x, len(x)), rng.choice(y, len(y)))
    return float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))


def load():
    R = []
    for fn in sorted(glob.glob(RN + "runs/N1_*.json")):
        r = json.load(open(fn)); p = r["best"]; i = r["info"]; h = r.get("holdout", {}); v = r.get("validation", {})
        R.append(dict(file=os.path.basename(fn), arch=r["arch"], cls=r["cls"], opt=r["opt"].split(":")[0], opt_full=r["opt"], bset=r["bset"], seed=r["seed"], n_eval=r["n_eval"], wall_s=r["wall_s"],
                      train_obj=r["best_obj"], train_J=i.get("J", np.nan), violation=i.get("violation", np.nan), plateaued=r["plateaued"], gain_last_25pct=r["gain_last_25pct"],
                      best_at_1000=r["best_at_1000"], best_at_2000=r["best_at_2000"], best_at_3000=float(np.interp(3000, [t[0] for t in r["trace"]], [t[1] for t in r["trace"]])),
                      n_infeasible=r["n_infeasible"], n_failed=r["n_failed"], feasible_frac=r["feasible_frac"], at_bound=";".join(r["at_bound"]),
                      K=p.get("K", 0.0), fc_Tp=p["fc_cl"] * p["Tp_us"] * 1e-6, rho_sup=i.get("rho_sup", np.nan), rho_stiff=i.get("rho_stiff", np.nan), sigma_min_rd=i.get("sigma_min_rd", np.nan),
                      train_alpha_all=i.get("alpha_all_max", np.nan), train_alpha_omega=i.get("alpha_omega_max", np.nan), train_f_worst_Hz=i.get("f_worst_Hz", np.nan),
                      hold_min_zeta=h.get("min_zeta", np.nan), hold_p10_zeta=h.get("p10_zeta", np.nan), hold_max_alpha_all=h.get("max_alpha_all", np.nan), hold_max_alpha_omega=h.get("max_alpha_omega", np.nan),
                      hold_stable=h.get("n_stable", np.nan), hold_wellposed=h.get("n_wellposed", np.nan), hold_valid=h.get("n_valid", np.nan), hold_limits_active=h.get("n_limits_active", np.nan),
                      val_min_zeta=v.get("min_zeta", np.nan), val_stable=v.get("n_stable", np.nan), u_gain=i.get("u_gain"), pll_bw=i.get("pll_bw_meas_Hz", np.nan), id_bw_weak=i.get("id_bw_WEAK_Hz", np.nan),
                      n_params=len([k for k in p if k not in ("pred",)]), params=json.dumps(p), trace=r["trace"]))
    return R


def main():
    R = load(); wcsv("N1_All_Runs.csv", [{k: v for k, v in r.items() if k != "trace"} for r in R])
    def sel(arch=None, opt=None): return [r for r in R if (arch is None or r["arch"] == arch) and (opt is None or r["opt"] == opt)]
    man = []
    # ---------------- convergence per (arch, optimiser)
    conv = []
    for arch in ("SF_ALL", "SSDC_F", "SF_PLEAD", "SF_PLUS"):
        for opt in ("DE", "CMA"):
            rr = sel(arch, opt)
            if not rr: continue
            o = np.array([r["train_obj"] for r in rr]); top3 = np.sort(o)[-3:]; nplat = int(sum(r["plateaued"] for r in rr))
            conv.append(dict(arch=arch, opt=opt, n_runs=len(rr), n_feasible_winner=int(np.sum(np.array([r["violation"] for r in rr]) == 0)), train_best=float(o.max()), train_median=float(np.median(o)), train_worst=float(o.min()),
                             n_plateaued=nplat, top3_spread=float(top3.max() - top3.min()), gate_met=bool(nplat >= 0.8 * len(rr) and top3.max() - top3.min() < 0.01),
                             mean_best_at_1000=float(np.mean([r["best_at_1000"] for r in rr])), mean_best_at_2000=float(np.mean([r["best_at_2000"] for r in rr])), mean_best_at_3000=float(np.mean([r["best_at_3000"] for r in rr])),
                             mean_gain_last_25pct=float(np.mean([r["gain_last_25pct"] for r in rr])), hold_train_selected=float(max(rr, key=lambda r: r["train_obj"])["hold_min_zeta"]),
                             hold_median=float(np.median([r["hold_min_zeta"] for r in rr])), hold_min=float(np.min([r["hold_min_zeta"] for r in rr])), hold_max=float(np.max([r["hold_min_zeta"] for r in rr])),
                             hold_alpha_omega_median=float(np.median([r["hold_max_alpha_omega"] for r in rr])), val_median=float(np.median([r["val_min_zeta"] for r in rr])),
                             sum_evals=int(sum(r["n_eval"] for r in rr)), sum_infeasible=int(sum(r["n_infeasible"] for r in rr)), sum_failed=int(sum(r["n_failed"] for r in rr)), mean_wall_s=float(np.mean([r["wall_s"] for r in rr])),
                             K_median=float(np.median([r["K"] for r in rr])), n_K_zero=int(sum(r["K"] < 0.01 * 6.0 for r in rr)), fcTp_median=float(np.median([r["fc_Tp"] for r in rr])), rho_sup_median=float(np.median([r["rho_sup"] for r in rr])), rho_stiff_median=float(np.median([r["rho_stiff"] for r in rr])),
                             bound_hits=";".join(f"{v}:{sum(v in r['at_bound'].split(';') for r in rr)}" for v in sorted({v for r in rr for v in r["at_bound"].split(";") if v}))))
    wcsv("N1_Convergence.csv", conv)
    C = {(c["arch"], c["opt"]): c for c in conv}
    # ---------------- primary endpoint (DE): strongest SSDC-free by median training objective
    sf = [a for a in ("SF_ALL", "SF_PLEAD", "SF_PLUS") if (a, "DE") in C]
    out = {}
    if sf and ("SSDC_F", "DE") in C:
        strongest = max(sf, key=lambda a: C[(a, "DE")]["train_median"])
        x = [r["hold_min_zeta"] for r in sel("SSDC_F", "DE")]; y = [r["hold_min_zeta"] for r in sel(strongest, "DE")]
        wB = max(sel("SSDC_F", "DE"), key=lambda r: r["train_obj"]); wS = max(sel(strongest, "DE"), key=lambda r: r["train_obj"])
        P1 = wB["hold_min_zeta"] - wS["hold_min_zeta"]; HL = hl(x, y); ci = boot_hl(x, y)
        gate = C[("SSDC_F", "DE")]["gate_met"] and C[(strongest, "DE")]["gate_met"]
        out = dict(strongest_SF=strongest, selection_train_medians={a: C[(a, "DE")]["train_median"] for a in sf}, P1_training_selected_diff=P1, P2_HL_shift=HL, P2_CI95=ci,
                   hold_SSDC_F=x, hold_strongest_SF=y, train_SSDC_F=[r["train_obj"] for r in sel("SSDC_F", "DE")], train_strongest_SF=[r["train_obj"] for r in sel(strongest, "DE")],
                   convergence_gate_both=bool(gate), winner_B=wB["params"], winner_SF=wS["params"], K_winner_B=wB["K"], n_B_K_zero=C[("SSDC_F", "DE")]["n_K_zero"],
                   alpha_omega_hold_B=wB["hold_max_alpha_omega"], alpha_omega_hold_SF=wS["hold_max_alpha_omega"])
        if ("SSDC_F", "CMA") in C and (strongest, "CMA") in C:
            xc = [r["hold_min_zeta"] for r in sel("SSDC_F", "CMA")]; yc = [r["hold_min_zeta"] for r in sel(strongest, "CMA")]
            out["CMA"] = dict(HL=hl(xc, yc), CI95=boot_hl(xc, yc), train_selected_diff=max(sel("SSDC_F", "CMA"), key=lambda r: r["train_obj"])["hold_min_zeta"] - max(sel(strongest, "CMA"), key=lambda r: r["train_obj"])["hold_min_zeta"], n_B_K_zero=C[("SSDC_F", "CMA")]["n_K_zero"])
        # verdict rule (N1 part; N2/N3 gates applied in N_FINAL_DECISION)
        if P1 >= THR and HL >= THR and ci[0] > 0 and gate: out["N1_verdict_candidate"] = "A (subject to N2 ranking and N3 EMT gates)"
        elif ci[0] > 0 and HL >= THR / 2: out["N1_verdict_candidate"] = "B"
        else: out["N1_verdict_candidate"] = "C"
        json.dump(out, open(RN + "N1_primary_endpoint.json", "w"), indent=1, default=float)
    # ---------------- secondary tests (Holm family), DE
    tests = []
    if ("SSDC_F", "DE") in C:
        for a in sf:
            for q in ("hold_min_zeta", "train_obj", "hold_max_alpha_omega"):
                x = [r[q] for r in sel("SSDC_F", "DE")]; y = [r[q] for r in sel(a, "DE")]
                try: p = float(stats.mannwhitneyu(x, y, alternative="two-sided").pvalue)
                except Exception: p = np.nan
                tests.append(dict(test=f"SSDC_F vs {a} (DE): {q}", n_x=len(x), n_y=len(y), median_x=float(np.median(x)), median_y=float(np.median(y)), HL_shift=hl(x, y), CI95=boot_hl(x, y), p_raw=p))
        fam = [t for t in tests if t["test"].endswith("hold_min_zeta")]; ps = np.array([t["p_raw"] for t in fam]); order = np.argsort(ps); m = len(ps); adj = np.empty(m)
        for rank, idx in enumerate(order): adj[idx] = min(1.0, ps[idx] * (m - rank))
        for t, a_ in zip(fam, adj): t["p_holm"] = float(a_); t["significant_holm_0.05"] = bool(a_ < 0.05); t["practically_relevant_HL_ge_0.05"] = bool(t["HL_shift"] >= THR)
    wcsv("N1_secondary_tests.csv", tests)
    # ---------------- hold-out statistics table
    hs = []
    for arch in ("SF_ALL", "SSDC_F", "SF_PLEAD", "SF_PLUS"):
        for opt in ("DE", "CMA"):
            rr = sel(arch, opt)
            if not rr: continue
            z = np.array([r["hold_min_zeta"] for r in rr]); w = max(rr, key=lambda r: r["train_obj"])
            hs.append(dict(arch=arch, opt=opt, n=len(rr), hold_min_zeta_train_selected=w["hold_min_zeta"], hold_min_zeta_median=float(np.median(z)), hold_min_zeta_best=float(z.max()), hold_min_zeta_worst=float(z.min()),
                           hold_p10_median=float(np.median([r["hold_p10_zeta"] for r in rr])), hold_stable_min=int(np.min([r["hold_stable"] for r in rr])), hold_wellposed_min=int(np.min([r["hold_wellposed"] for r in rr])),
                           hold_alpha_omega_train_selected=w["hold_max_alpha_omega"], hold_alpha_all_train_selected=w["hold_max_alpha_all"], val_min_zeta_train_selected=w["val_min_zeta"],
                           train_obj_train_selected=w["train_obj"], train_f_worst_Hz=w["train_f_worst_Hz"], K_train_selected=w["K"], fcTp_train_selected=w["fc_Tp"], rho_sup_train_selected=w["rho_sup"], rho_stiff_train_selected=w["rho_stiff"],
                           n_params=w["n_params"]))
    wcsv("N1_Holdout_Statistics.csv", hs)
    # ---------------- figures
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.4))
    for k, q in enumerate(("train_obj", "hold_min_zeta")):
        pos = 0; ticks = []
        for arch in ("SF_ALL", "SSDC_F", "SF_PLEAD", "SF_PLUS"):
            for opt in ("DE", "CMA"):
                rr = sel(arch, opt)
                if not rr: continue
                v = [r[q] for r in rr]; ax[k].scatter(np.full(len(v), pos) + np.linspace(-0.15, 0.15, len(v)), v, s=14, color=COL[arch], alpha=0.8); ax[k].plot([pos - 0.25, pos + 0.25], [np.median(v)] * 2, color="k", lw=1.2)
                ticks.append((pos, f"{LABEL[arch]}\n{opt}")); pos += 1
        ax[k].set_xticks([t[0] for t in ticks]); ax[k].set_xticklabels([t[1] for t in ticks], fontsize=7); ax[k].set_ylabel("training objective" if k == 0 else "hold-out min zeta (192 cases)")
    fig.tight_layout(); fig.savefig(FIG + "figN1_seeds.png", dpi=160); plt.close(fig)
    man.append(dict(figure="figN1_seeds.png", data="results/N/N1_All_Runs.csv", description="per-seed training objective and hold-out min zeta (corrected metric), medians as bars"))
    fig, ax = plt.subplots(figsize=(6, 3.4))
    for arch in ("SF_ALL", "SSDC_F", "SF_PLEAD", "SF_PLUS"):
        for r in sel(arch, "DE"):
            tr = np.array(r["trace"]); ax.plot(tr[:, 0], tr[:, 1], color=COL[arch], lw=0.7, alpha=0.6)
        ax.plot([], [], color=COL[arch], label=LABEL[arch])
    ax.set_ylim(-0.1, 1.0); ax.set_xlabel("objective evaluations"); ax.set_ylabel("best objective so far"); ax.legend(fontsize=7); fig.tight_layout(); fig.savefig(FIG + "figN1_convergence.png", dpi=160); plt.close(fig)
    man.append(dict(figure="figN1_convergence.png", data="results/N/runs/N1_*.json (trace)", description="DE convergence traces, 10 seeds per architecture"))
    json.dump(man, open(FIG + "figN1_manifest.json", "w"), indent=1)
    for c in conv: print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in c.items() if k in ("arch", "opt", "n_runs", "train_median", "train_best", "hold_median", "hold_train_selected", "gate_met", "n_K_zero", "fcTp_median", "rho_stiff_median")})
    if out: print("PRIMARY:", {k: out[k] for k in ("strongest_SF", "P1_training_selected_diff", "P2_HL_shift", "P2_CI95", "convergence_gate_both", "n_B_K_zero", "N1_verdict_candidate")})


if __name__ == "__main__":
    main()

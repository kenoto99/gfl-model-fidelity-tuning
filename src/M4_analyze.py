"""M4 analysis: per design x family survival; SSDC_F vs strongest-SF comparison over ALL seed designs (not winners only); noise distributions
with paired (same noise seed) bootstrap CIs; EMT summary.  Outputs: results/M/M4_family_summary.csv, M4_arch_comparison.csv, M4_noise_summary.csv,
M4_EMT_summary.json, figures/M/figM4_*.png, figures/M/figM_manifest_M4.json"""
import os, sys, json, csv
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from M_analyze import COL, INK, INK2, wcsv, f, RM, FIG

def load(fn): return list(csv.DictReader(open(RM + fn)))


def main():
    R = load("M4_All_Scenarios.csv"); P = json.load(open(RM + "M_primary_endpoint.json")); S = P["strongest_SF"]
    for r in R:
        for k in ("peak_dP", "IAE", "peak_current", "zeta_min_post", "settle1pct_s"): r[k] = f(r.get(k))
    designs = sorted({r["design"] for r in R}); fams = sorted({r["family"] for r in R}, key=lambda x: int(x[1:]))
    fam = []
    for d in designs:
        for fa in fams:
            rr = [r for r in R if r["design"] == d and r["family"] == fa]
            fam.append(dict(design=d, family=fa, n=len(rr), survived=sum(r["sync_status"] != "lost" for r in rr), settled=sum(r["outcome"] == "settled" for r in rr),
                            outcomes=";".join(sorted({r["outcome"] for r in rr}))))
    wcsv("M4_family_summary.csv", fam)
    # architecture-level comparison over all 10 EXP seed designs each
    scen = sorted({r["scenario"] for r in R}); comp = []
    for sc in scen:
        A = [r for r in R if r["scenario"] == sc and r["design"].startswith("SSDC_F|EXP")]; B = [r for r in R if r["scenario"] == sc and r["design"].startswith(f"{S}|EXP")]
        sa = [r["sync_status"] != "lost" for r in A]; sb = [r["sync_status"] != "lost" for r in B]
        pa = [r["peak_dP"] for r in A if r["sync_status"] != "lost"]; pb = [r["peak_dP"] for r in B if r["sync_status"] != "lost"]
        comp.append(dict(scenario=sc, family=sc.split("_")[0], SSDC_F_survive=f"{sum(sa)}/{len(sa)}", SF_survive=f"{sum(sb)}/{len(sb)}", survive_diff=sum(sa) - sum(sb),
                         SSDC_F_median_peak_dP=float(np.median(pa)) if pa else np.nan, SF_median_peak_dP=float(np.median(pb)) if pb else np.nan,
                         HL_peak_dP=float(np.median(np.subtract.outer(pa, pb))) if pa and pb else np.nan))
    wcsv("M4_arch_comparison.csv", comp)
    # noise
    N = load("M4_noise_runs.csv"); ns = []
    for r in N: r["peak_dP"] = f(r.get("peak_dP"))
    for sig in sorted({r["sigma_vq"] for r in N}, key=float):
        rr = [r for r in N if r["sigma_vq"] == sig]
        lost = {d: sum(r["sync_status"] == "lost" for r in rr if r["design"] == d) for d in {r["design"] for r in rr}}
        a = next(d for d in lost if d.startswith("SSDC_F|EXP|rank1|")); b = next(d for d in lost if d.startswith(f"{S}|EXP|rank1|"))   # fixed after review M6-4 (rank1 vs rank10)
        pa = {r["noise_seed"]: r["peak_dP"] for r in rr if r["design"] == a}; pb = {r["noise_seed"]: r["peak_dP"] for r in rr if r["design"] == b}
        dd = np.array([pa[k] - pb[k] for k in pa if k in pb and np.isfinite(pa[k]) and np.isfinite(pb[k])])
        rng = np.random.default_rng(0); bs = [np.mean(rng.choice(dd, len(dd))) for _ in range(5000)] if len(dd) else [np.nan]
        allA = [r["peak_dP"] for r in rr if r["design"].startswith("SSDC_F|EXP") and np.isfinite(r["peak_dP"])]; allB = [r["peak_dP"] for r in rr if r["design"].startswith(f"{S}|EXP") and np.isfinite(r["peak_dP"])]
        ns.append(dict(sigma_vq=float(sig), n_runs=len(rr), runs_lost=sum(lost.values()), lost_by_design=json.dumps({k: v for k, v in lost.items() if v}),
                       winners_paired_mean_diff_peak_dP=float(np.mean(dd)) if len(dd) else np.nan, CI95=[float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
                       SSDC_F_all_seeds_median_peak=float(np.median(allA)) if allA else np.nan, SF_all_seeds_median_peak=float(np.median(allB)) if allB else np.nan,
                       noise_sd_within_design=float(np.nanmean([np.nanstd([r["peak_dP"] for r in rr if r["design"] == d]) for d in lost]))))
    wcsv("M4_noise_summary.csv", ns)
    # EMT
    E = load("M4_EMT_Comparison.csv"); Bd = load("M4_EMT_boundary.csv"); Ef = load("M4_EMT_ssdc_effect.csv")
    summ = dict(n_cases=len(E), class_agree=sum(r["class_agree"] == "True" for r in E), eq_pass=sum(r["pass_eq"] == "True" for r in E),
                peak_pass=sum(r.get("pass_peak") == "True" for r in E), peak_compared=sum(r.get("pass_peak") in ("True", "False") for r in E),
                mode_pass=sum(r.get("pass_mode") == "True" for r in E), mode_compared=sum(r.get("pass_mode") in ("True", "False") for r in E),
                boundary_agree=sum(r["boundary_agree"] == "True" for r in Bd), n_boundary=len(Bd), ssdc_effect_pass=sum(r["pass_effect"] == "True" for r in Ef),
                ssdc_effect_n=sum(r["pass_effect"] in ("True", "False") for r in Ef))
    cmp_ = summ["peak_compared"] + summ["mode_compared"]
    summ["gate_EMT"] = bool(summ["class_agree"] == summ["n_cases"] and summ["eq_pass"] == summ["n_cases"] and summ["boundary_agree"] == summ["n_boundary"] and (summ["peak_pass"] + summ["mode_pass"]) >= 0.8 * max(cmp_, 1))
    json.dump(summ, open(RM + "M4_EMT_summary.json", "w"), indent=1); print(summ)
    # figures
    man = []
    fig, ax = plt.subplots(figsize=(11, 3.6)); x = np.arange(len(comp)); w = 0.38
    ax.bar(x - w / 2, [int(c["SSDC_F_survive"].split("/")[0]) for c in comp], w, color=COL["SSDC_F"], label="SSDC_F (10 seed designs)")
    ax.bar(x + w / 2, [int(c["SF_survive"].split("/")[0]) for c in comp], w, color=COL.get(S, "#2a78d6"), label=f"{S} (10 seed designs)")
    ax.set_xticks(x); ax.set_xticklabels([c["scenario"] for c in comp], rotation=70, ha="right", fontsize=6.5); ax.set_ylabel("designs keeping synchronism (of 10)")
    ax.set_title("M4A: survival per scenario, all ten EXP seed designs per architecture (3 s window; finite-horizon observation)", fontsize=9, color=INK); ax.legend(frameon=False, fontsize=8)
    fig.tight_layout(); fig.savefig(FIG + "figM4_survival.png", dpi=150); plt.close(fig); man.append(dict(figure="figM4_survival.png", data="results/M/M4_All_Scenarios.csv", script="src/M4_analyze.py"))
    Z = np.load(RM + "M4_emt_timeseries.npz"); keys = sorted({k.rsplit("|", 1)[0] for k in Z.files if k.endswith("|dq")})
    sel = [k for k in keys if k.split("|")[-1] in ("sag20", "scr3to1.1") and (k.startswith("SSDC_F|EXP|") and "K0" not in k or k.startswith(f"{S}|EXP|"))]
    fig, ax = plt.subplots(1, max(1, len(sel)), figsize=(3.6 * max(1, len(sel)), 3.2), sharey=False)
    ax = np.atleast_1d(ax)
    for a, k in zip(ax, sel):
        e = Z[k + "|emt"]; d = Z[k + "|dq"]
        for j in range(1, e.shape[0]): a.plot(e[0], e[j], color=INK2, lw=0.6, alpha=0.6, label="EMT replicas (cycle-avg.)" if j == 1 else None)
        a.plot(d[0], d[1], color=COL["SSDC_F"] if k.startswith("SSDC") else COL.get(S, "#2a78d6"), lw=1.6, label="dq model (cycle-avg.)")
        a.set_xlim(-0.1, 1.0); a.set_title(k, fontsize=8, color=INK); a.set_xlabel("t − t_event (s)"); a.legend(frameon=False, fontsize=7)
    ax[0].set_ylabel("P (pu)"); fig.tight_layout(); fig.savefig(FIG + "figM4_emt_vs_dq.png", dpi=150); plt.close(fig)
    man.append(dict(figure="figM4_emt_vs_dq.png", data="results/M/M4_emt_timeseries.npz", script="src/M4_analyze.py"))
    json.dump(man, open(FIG + "figM_manifest_M4.json", "w"), indent=1)


if __name__ == "__main__":
    main()

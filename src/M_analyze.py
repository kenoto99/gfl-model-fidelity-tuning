"""M1-M3 analysis exactly as pre-registered (results/M/M0_Preregistered_Protocol.json).
Inputs: results/M/M1_All_Runs.csv (from M_run.py post), results/M/runs/*.json.  Outputs:
  M1_Optimizer_Comparison.csv, M1_convergence_summary.csv, M2_Bound_Sensitivity.csv, M3_Control_Architecture_Comparison.csv,
  M_primary_endpoint.json, M_secondary_tests.csv, figures/M/figM1_*.png, figM2_*.png, figM3_*.png, figures/M/figM_manifest_M1M3.json"""
import os, sys, json, csv, glob
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from scipy import stats
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

RM = os.path.join(_HERE, "..", "results", "M") + os.sep; FIG = os.path.join(_HERE, "..", "figures", "M") + os.sep; os.makedirs(FIG, exist_ok=True)
COL = {"SF_ALL": "#2a78d6", "SSDC_F": "#eb6834", "SF_PLEAD": "#1baf7a", "SF_PLUS": "#eda100"}
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({"axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2, "axes.grid": True, "grid.color": GRID,
                     "grid.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False, "font.size": 9})


def f(x):
    try: return float(x)
    except Exception: return np.nan


def wcsv(fn, rows):
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(RM + fn, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(rows)


def hl_shift(x, y):
    d = np.subtract.outer(np.asarray(x), np.asarray(y)).ravel(); return float(np.median(d))


def boot_hl(x, y, n=10000, seed=0):
    rng = np.random.default_rng(seed); x = np.asarray(x); y = np.asarray(y); out = np.empty(n)
    for i in range(n): out[i] = hl_shift(rng.choice(x, len(x)), rng.choice(y, len(y)))
    return float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))


def main():
    R = list(csv.DictReader(open(RM + "M1_All_Runs.csv")))
    for r in R:
        for k in ("train_obj", "hold_min_zeta", "val_min_zeta", "gain_last_25pct", "best_at_1000", "best_at_2000", "wall_s", "feasible_frac", "K", "seed"): r[k] = f(r[k])
        r["plateaued"] = r["plateaued"] == "True"
    def sel(tag=None, arch=None, cls=None, opt=None, bset=None):
        return [r for r in R if all(v is None or r[k] == v for k, v in dict(tag=tag, arch=arch, cls=cls, opt=opt, bset=bset).items())]
    man = []
    # ---------------- convergence summary per group
    groups = sorted({(r["tag"], r["arch"], r["cls"], r["opt"], r["bset"]) for r in R if not r["opt"].startswith("NM")})
    conv = []
    for g in groups:
        rr = sel(*g); o = np.array([r["train_obj"] for r in rr]); top3 = np.sort(o)[-3:]
        rec = dict(tag=g[0], arch=g[1], cls=g[2], opt=g[3], bset=g[4], n_runs=len(rr), n_feasible=int(np.sum(o > -0.5)), train_best=float(o.max()), train_median=float(np.median(o)), train_worst=float(o.min()),
                   n_plateaued=int(sum(r["plateaued"] for r in rr)), top3_spread=float(top3.max() - top3.min()),
                   converged=bool(sum(r["plateaued"] for r in rr) >= 0.7 * len(rr) and top3.max() - top3.min() <= 0.02),
                   mean_gain_1000_to_end=float(np.nanmean([r["train_obj"] - r["best_at_1000"] for r in rr])), mean_gain_2000_to_end=float(np.nanmean([r["train_obj"] - r["best_at_2000"] for r in rr])),
                   hold_best_train_selected=float(max(rr, key=lambda r: r["train_obj"])["hold_min_zeta"]), hold_median=float(np.median([r["hold_min_zeta"] for r in rr])),
                   hold_min=float(np.min([r["hold_min_zeta"] for r in rr])), hold_max=float(np.max([r["hold_min_zeta"] for r in rr])),
                   val_median=float(np.median([r["val_min_zeta"] for r in rr])), mean_wall_s=float(np.mean([r["wall_s"] for r in rr])), mean_feasible_frac=float(np.mean([r["feasible_frac"] for r in rr])),
                   K_median=float(np.median([r["K"] for r in rr])),
                   bound_hits=";".join(f"{v}:{sum(v in r['at_bound'].split(';') for r in rr)}" for v in sorted({v for r in rr for v in r["at_bound"].split(";") if v})))
        conv.append(rec)
    wcsv("M1_convergence_summary.csv", conv)
    C = {(c["tag"], c["arch"], c["cls"], c["opt"], c["bset"]): c for c in conv}
    # ---------------- optimiser comparison (P30A / BASE): DE vs CMA vs NM cross-starts
    oc = []
    for a in ("SF_ALL", "SSDC_F"):
        for opt in ("DE", "CMA"):
            c = C.get(("M1", a, "P30A", opt, "BASE"))
            if c: oc.append(dict(arch=a, cls="P30A", bset="BASE", optimiser=opt, n_runs=c["n_runs"], evals_per_run=4000, train_best=c["train_best"], train_median=c["train_median"], train_worst=c["train_worst"],
                                 n_plateaued=c["n_plateaued"], hold_train_selected=c["hold_best_train_selected"], mean_wall_s=c["mean_wall_s"]))
    for r in R:
        if r["opt"].startswith("NM"):
            oc.append(dict(arch=r["arch"], cls=r["cls"], bset=r["bset"], optimiser=r["opt"], n_runs=1, evals_per_run=int(f(r["n_eval"])), train_best=r["train_obj"], hold_train_selected=r["hold_min_zeta"], K=r["K"], mean_wall_s=r["wall_s"]))
    wcsv("M1_Optimizer_Comparison.csv", oc)
    # ---------------- primary endpoint (EXP)
    sf_candidates = [a for a in ("SF_ALL", "SF_PLEAD", "SF_PLUS") if C.get(("M2" if a == "SF_ALL" else "M3", a, "P30A", "DE", "EXP"))]
    med = {a: C[("M2" if a == "SF_ALL" else "M3", a, "P30A", "DE", "EXP")]["train_median"] for a in sf_candidates}
    strongest = max(med, key=med.get); tag_s = "M2" if strongest == "SF_ALL" else "M3"
    SS = sel(tag_s, strongest, "P30A", "DE", "EXP"); FF = sel("M2", "SSDC_F", "P30A", "DE", "EXP")
    hs = [r["hold_min_zeta"] for r in SS]; hf = [r["hold_min_zeta"] for r in FF]
    P1 = max(FF, key=lambda r: r["train_obj"])["hold_min_zeta"] - max(SS, key=lambda r: r["train_obj"])["hold_min_zeta"]
    P2 = hl_shift(hf, hs); ci = boot_hl(hf, hs)
    thr = 0.05
    prim = dict(strongest_SF=strongest, strongest_SF_selection_train_medians=med, P1_training_selected_diff=P1, P2_HL_shift=P2, P2_CI95=ci,
                hold_SSDC_F=hf, hold_strongest_SF=hs, train_SSDC_F=[r["train_obj"] for r in FF], train_strongest_SF=[r["train_obj"] for r in SS],
                P1_ge_thr=bool(P1 >= thr), P2_ge_thr=bool(P2 >= thr), CI_lower_gt_0=bool(ci[0] > 0), P2_ge_half_thr=bool(P2 >= thr / 2),
                training_HL=hl_shift([r["train_obj"] for r in FF], [r["train_obj"] for r in SS]),
                validation_HL=hl_shift([r["val_min_zeta"] for r in FF], [r["val_min_zeta"] for r in SS]))
    # BASE and R (secondary)
    for tag, cls, bset in (("M1", "P30A", "BASE"), ("M1", "R", "BASE")):
        a = sel(tag, "SF_ALL", cls, "DE", bset); b = sel(tag, "SSDC_F", cls, "DE", bset)
        if a and b:
            prim[f"secondary_{cls}_{bset}"] = dict(P1=max(b, key=lambda r: r["train_obj"])["hold_min_zeta"] - max(a, key=lambda r: r["train_obj"])["hold_min_zeta"],
                                                  HL_hold=hl_shift([r["hold_min_zeta"] for r in b], [r["hold_min_zeta"] for r in a]), CI_hold=boot_hl([r["hold_min_zeta"] for r in b], [r["hold_min_zeta"] for r in a]),
                                                  HL_train=hl_shift([r["train_obj"] for r in b], [r["train_obj"] for r in a]))
    json.dump(prim, open(RM + "M_primary_endpoint.json", "w"), indent=1, default=float)
    # ---------------- secondary family: Mann-Whitney on hold-out min zeta, Holm
    fam = []
    for a in ("SF_ALL", "SF_PLEAD", "SF_PLUS"):
        t = "M2" if a == "SF_ALL" else "M3"; x = sel(t, a, "P30A", "DE", "EXP")
        if x: fam.append((f"SSDC_F vs {a} (P30A, EXP)", hf, [r["hold_min_zeta"] for r in x]))
    for tag, cls in (("M1", "P30A"), ("M1", "R")):
        a = sel(tag, "SF_ALL", cls, "DE", "BASE"); b = sel(tag, "SSDC_F", cls, "DE", "BASE")
        if a and b: fam.append((f"SSDC_F vs SF_ALL ({cls}, BASE)", [r["hold_min_zeta"] for r in b], [r["hold_min_zeta"] for r in a]))
    rows = []
    for name, x, y in fam:
        u = stats.mannwhitneyu(x, y, alternative="two-sided"); rows.append(dict(test=name, n_x=len(x), n_y=len(y), median_x=float(np.median(x)), median_y=float(np.median(y)), HL_shift=hl_shift(x, y), p_raw=float(u.pvalue)))
    order = np.argsort([r["p_raw"] for r in rows]); m = len(rows); prev = 0
    for rank, i in enumerate(order):
        adj = min(1.0, max(prev, (m - rank) * rows[i]["p_raw"])); rows[i]["p_holm"] = adj; prev = adj; rows[i]["significant_holm_0.05"] = bool(adj < 0.05)
        rows[i]["practically_relevant_HL_ge_0.05"] = bool(abs(rows[i]["HL_shift"]) >= 0.05)
    wcsv("M_secondary_tests.csv", rows)
    # ---------------- M2 bound sensitivity table
    b2 = []
    for a in ("SF_ALL", "SSDC_F"):
        for tag, bset in (("M1", "BASE"), ("M2", "EXP")):
            c = C.get((tag, a, "P30A", "DE", bset))
            if c: b2.append(dict(arch=a, bset=bset, train_best=c["train_best"], train_median=c["train_median"], train_worst=c["train_worst"], n_plateaued=c["n_plateaued"], converged=c["converged"],
                                 hold_train_selected=c["hold_best_train_selected"], hold_median=c["hold_median"], val_median=c["val_median"], bound_hits=c["bound_hits"]))
    for a in ("SF_ALL", "SSDC_F"):
        x = [r for r in b2 if r["arch"] == a]
        if len(x) == 2: b2.append(dict(arch=a, bset="EXP-BASE", train_best=x[1]["train_best"] - x[0]["train_best"], train_median=x[1]["train_median"] - x[0]["train_median"], hold_train_selected=x[1]["hold_train_selected"] - x[0]["hold_train_selected"], hold_median=x[1]["hold_median"] - x[0]["hold_median"]))
    wcsv("M2_Bound_Sensitivity.csv", b2)
    # ---------------- M3 architecture comparison (EXP)
    a3 = []
    for a in ("SF_ALL", "SF_PLEAD", "SF_PLUS", "SSDC_F"):
        t = "M3" if a in ("SF_PLEAD", "SF_PLUS") else "M2"; c = C.get((t, a, "P30A", "DE", "EXP"))
        if c: a3.append(dict(arch=a, **{k: c[k] for k in ("n_runs", "n_feasible", "train_best", "train_median", "train_worst", "n_plateaued", "converged", "hold_best_train_selected", "hold_median", "hold_min", "hold_max", "val_median", "mean_wall_s", "bound_hits")},
                             HL_hold_vs_SSDC_F=hl_shift([r["hold_min_zeta"] for r in sel(t, a, "P30A", "DE", "EXP")], hf)))
    wcsv("M3_Control_Architecture_Comparison.csv", a3)
    # ---------------- figures
    fig, ax = plt.subplots(1, 3, figsize=(13, 3.8), sharey=True)
    for k, (tag, bset, archs) in enumerate((("M1", "BASE", ("SF_ALL", "SSDC_F")), ("M2", "EXP", ("SF_ALL", "SSDC_F")), ("M3", "EXP", ("SF_PLEAD", "SF_PLUS")))):
        for a in archs:
            for i, fn in enumerate(sorted(glob.glob(RM + f"runs/{tag}_{a}_P30A_DE_s*.json"))):
                tr = np.array(json.load(open(fn))["trace"]); ax[k].plot(tr[:, 0], np.clip(tr[:, 1], 0.3, None), color=COL[a], lw=0.8, alpha=0.75, label=a if i == 0 else None)
        ax[k].set_title(f"P30A, {bset} bounds ({tag})", fontsize=9, color=INK); ax[k].set_xlabel("objective evaluations"); ax[k].set_ylim(0.3, 0.9); ax[k].legend(frameon=False, fontsize=8)
    ax[0].set_ylabel("best-so-far training objective"); fig.tight_layout(); fig.savefig(FIG + "figM1_convergence_P30A.png", dpi=150); plt.close(fig)
    man.append(dict(figure="figM1_convergence_P30A.png", data="results/M/runs/M1|M2|M3_*_P30A_DE_*.json (trace)", script="src/M_analyze.py"))
    fig, ax = plt.subplots(figsize=(8.5, 3.8)); labels = []; pos = 0
    for tag, a, bset in (("M1", "SF_ALL", "BASE"), ("M1", "SSDC_F", "BASE"), ("M2", "SF_ALL", "EXP"), ("M3", "SF_PLEAD", "EXP"), ("M3", "SF_PLUS", "EXP"), ("M2", "SSDC_F", "EXP")):
        rr = sel(tag, a, "P30A", "DE", bset)
        if not rr: continue
        y = [r["hold_min_zeta"] for r in rr]; x = pos + np.random.default_rng(1).uniform(-0.12, 0.12, len(y))
        ax.scatter(x, y, s=22, color=COL[a], edgecolor="white", linewidth=0.8, zorder=3); ax.plot([pos - 0.25, pos + 0.25], [np.median(y)] * 2, color=INK, lw=1.5)
        best = max(rr, key=lambda r: r["train_obj"]); ax.scatter([pos + 0.3], [best["hold_min_zeta"]], marker=">", s=36, color=COL[a], edgecolor=INK, linewidth=0.6, zorder=4)
        labels.append(f"{a}\n{bset}"); pos += 1
    ax.set_xticks(range(len(labels))); ax.set_xticklabels(labels, fontsize=8); ax.set_ylabel("hold-out min ζ (192 conditions)")
    ax.set_title("Primary-endpoint metric per seed winner (dots), median (bar), training-selected winner (▶)", fontsize=9, color=INK)
    fig.tight_layout(); fig.savefig(FIG + "figM3_holdout_by_architecture.png", dpi=150); plt.close(fig)
    man.append(dict(figure="figM3_holdout_by_architecture.png", data="results/M/M1_All_Runs.csv (hold_min_zeta, train_obj)", script="src/M_analyze.py"))
    json.dump(man, open(FIG + "figM_manifest_M1M3.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in prim.items() if not isinstance(v, list)}, indent=1, default=float))
    for r in rows: print(r)


if __name__ == "__main__":
    main()

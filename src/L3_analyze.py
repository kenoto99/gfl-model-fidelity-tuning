"""L3 analysis: convergence (plateau test, objective-vs-budget, 1000 vs 2000 evals), fairness audit table, DE vs NM, paired statistics
with the pre-declared thresholds (results/L/L3_protocol.json).  Reads L3_de_runs.json, L3_nm_runs.json, L3_winner_checks.csv and the
Stage-4 K4_opt_runs.json.  Writes L3_Statistical_Comparison.csv, L3_convergence.csv, L3_fairness.csv, L3_de_vs_nm.csv and figures figL3_*."""
import os, sys, json, csv
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from scipy import stats
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from K4_2_optimize import ARCH, RESK

RESL = os.path.join(_HERE, "..", "results", "L") + os.sep; FIG = os.path.join(_HERE, "..", "figures", "L") + os.sep
PROT = json.load(open(RESL + "L3_protocol.json")); THR = 0.05


def wcsv(fn, rows):
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(RESL + fn, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)


def main():
    de = json.load(open(RESL + "L3_de_runs.json")); nm = json.load(open(RESL + "L3_nm_runs.json"))
    k4 = json.load(open(RESK + "K4_opt_runs.json")) + json.load(open(RESK + "K4_opt_runs_P4.json"))
    chk = {r["key"]: r for r in csv.DictReader(open(RESL + "L3_winner_checks.csv"))}
    man = []
    # ---------------- convergence per run
    conv = []
    for r in de:
        tr = np.array(r["trace"]); n, b = tr[:, 0], tr[:, 1]; B = r["budget"]
        b75 = b[np.searchsorted(n, 0.75 * B)]; plateau = (b[-1] - b75) < 0.01
        b1000 = b[np.searchsorted(n, 1000) - 1] if n[-1] >= 1000 else np.nan
        k = [x for x in k4 if x["arch"] == r["arch"] and x["cls"] == r["cls"] and x["seed"] == r["seed"]]
        conv.append(dict(arch=r["arch"], cls=r["cls"], seed=r["seed"], budget=B, best_obj=r["best_obj"], best_at_75pct=float(b75), gain_last_25pct=float(b[-1] - b75), plateaued=bool(plateau),
                         best_at_1000=float(b1000), gain_1000_to_2000=float(b[-1] - b1000), stage4_best_same_seed_1000=(k[0]["best_obj"] if k else np.nan),
                         gain_vs_stage4=(r["best_obj"] - k[0]["best_obj"]) if k else np.nan, n_infeasible=r["n_infeasible"], n_failed=r["n_failed"], wall_s=r["wall_s"]))
    wcsv("L3_convergence.csv", conv)
    # ---------------- per (arch, cls) statistics incl. NM and re-verification
    stat = []
    for a in PROT["architectures"]:
        for c in ("R", "P30A"):
            rr = [r for r in de if r["arch"] == a and r["cls"] == c]
            if not rr: continue
            objs = np.array([r["best_obj"] for r in rr]); feas = objs > -0.5
            nm_pol = [r for r in nm if r["arch"] == a and r["cls"] == c and r["start"].startswith("de_") and not r.get("failed")]
            nm_rnd = [r for r in nm if r["arch"] == a and r["cls"] == c and r["start"].startswith("rand") and not r.get("failed")]
            pol_gain = [r["best_obj"] - r["start_obj"] for r in nm_pol]
            kk = f"{a}|{c}|DE"
            stat.append(dict(arch=a, cls=c, ssdc=("SSDC" if a[0] in "EFG" else "free"), dim=len(ARCH[a]["vars"]), n_fixed=len(ARCH[a].get("fixed", {})), n_seeds=len(rr), n_feasible=int(feas.sum()),
                             best=float(objs.max()), median=float(np.median(objs)), worst=float(objs.min()), spread=float(objs.max() - objs.min()), std=float(objs.std()),
                             n_plateaued=int(sum(x["plateaued"] for x in conv if x["arch"] == a and x["cls"] == c)), mean_gain_1000_to_2000=float(np.mean([x["gain_1000_to_2000"] for x in conv if x["arch"] == a and x["cls"] == c])),
                             mean_gain_vs_stage4=float(np.nanmean([x["gain_vs_stage4"] for x in conv if x["arch"] == a and x["cls"] == c])),
                             nm_polish_gain_mean=float(np.mean(pol_gain)) if pol_gain else np.nan, nm_polish_gain_max=float(np.max(pol_gain)) if pol_gain else np.nan,
                             nm_random_best=float(max(r["best_obj"] for r in nm_rnd)) if nm_rnd else np.nan, nm_random_median=float(np.median([r["best_obj"] for r in nm_rnd])) if nm_rnd else np.nan,
                             best_overall=float(max([objs.max()] + [r["best_obj"] for r in nm_pol + nm_rnd])),
                             mean_wall_s=float(np.mean([r["wall_s"] for r in rr])), mean_infeasible_frac=float(np.mean([r["n_infeasible"] / r["budget"] for r in rr])),
                             winner_reverified_feasible=chk.get(kk, {}).get("reverified_feasible"), winner_J_exact=chk.get(kk, {}).get("J_exact"), winner_J_n5=chk.get(kk, {}).get("J_n5"),
                             winner_J_n9=chk.get(kk, {}).get("J_n9"), winner_noise_std=chk.get(kk, {}).get("noise_std"), winner_noise_range=chk.get(kk, {}).get("noise_range")))
    wcsv("L3_fairness.csv", stat)
    # ---------------- paired comparison
    pairs = []
    for c in ("R", "P30A"):
        for a1, a2 in PROT["comparison"]["primary_pairs"]:
            r1 = {r["seed"]: r["best_obj"] for r in de if r["arch"] == a1 and r["cls"] == c}; r2 = {r["seed"]: r["best_obj"] for r in de if r["arch"] == a2 and r["cls"] == c}
            seeds = sorted(set(r1) & set(r2))
            if not seeds: continue
            x = np.array([r1[s] for s in seeds]); y = np.array([r2[s] for s in seeds]); d = x - y
            feas1 = x > -0.5; feas2 = y > -0.5; both = feas1 & feas2
            rec = dict(cls=c, pair=f"{a1} minus {a2}", n_pairs=len(seeds), n_both_feasible=int(both.sum()), mean_diff=float(d.mean()), median_diff=float(np.median(d)), min_diff=float(d.min()), max_diff=float(d.max()),
                       best_vs_best=float(x.max() - y.max()), median_vs_median=float(np.median(x) - np.median(y)), worst1_minus_best2=float(x.min() - y.max()))
            if both.sum() >= 2:
                dd = d[both]
                try: rec["wilcoxon_p"] = float(stats.wilcoxon(dd, zero_method="wilcox").pvalue) if np.any(dd != 0) else 1.0
                except Exception as e: rec["wilcoxon_p"] = np.nan
                k = int((dd > 0).sum()); rec["sign_test_p"] = float(stats.binomtest(k, len(dd), 0.5).pvalue); rec["n_positive"] = k
                rec["mean_diff_feasible"] = float(dd.mean()); rec["median_diff_feasible"] = float(np.median(dd))
            rec["underpowered_n5"] = len(seeds) <= 5
            rec["engineering_relevant"] = bool(rec.get("median_diff_feasible", rec["median_diff"]) >= THR and rec["worst1_minus_best2"] > 0)
            rec["engineering_relevant_reverse"] = bool(-rec.get("median_diff_feasible", rec["median_diff"]) >= THR and (y.min() - x.max()) > 0)
            rec["within_resolution"] = bool(abs(rec.get("median_diff_feasible", rec["median_diff"])) < THR)
            pairs.append(rec)
    wcsv("L3_Statistical_Comparison.csv", stat + pairs)
    # ---------------- DE vs NM per arch/class (winner agreement)
    dvn = []
    for a in PROT["architectures"]:
        for c in ("R", "P30A"):
            rd = [r for r in de if r["arch"] == a and r["cls"] == c]; rn = [r for r in nm if r["arch"] == a and r["cls"] == c and not r.get("failed")]
            if not rd or not rn: continue
            bd = max(rd, key=lambda r: r["best_obj"]); bn = max(rn, key=lambda r: r["best_obj"])
            V = ARCH[a]["vars"]; rel = {v: (bn["best"][v] - bd["best"][v]) / max(abs(bd["best"][v]), 1e-9) for v in V}
            dvn.append(dict(arch=a, cls=c, de_best=bd["best_obj"], nm_best=bn["best_obj"], nm_best_start=bn["start"], diff=bn["best_obj"] - bd["best_obj"], max_rel_param_change=float(max(abs(v) for v in rel.values())),
                            same_basin=bool(max(abs(v) for v in rel.values()) < 0.2)))
    wcsv("L3_de_vs_nm.csv", dvn)
    # ---------------- figures: objective vs budget
    fig, ax = plt.subplots(2, 8, figsize=(22, 6.5), sharex=True)
    for j, a in enumerate(PROT["architectures"]):
        for i, c in enumerate(("R", "P30A")):
            A = ax[i, j]
            for r in [r for r in de if r["arch"] == a and r["cls"] == c]:
                tr = np.array(r["trace"]); A.plot(tr[:, 0], tr[:, 1], lw=0.9, label=f"s{r['seed']}")
            for r in [r for r in k4 if r["arch"] == a and r["cls"] == c]:
                tr = np.array(r["trace"]); A.plot(tr[:, 0], tr[:, 1], lw=0.6, ls=":", color="0.4")
            A.set_ylim(0.3, 0.9); A.grid(alpha=0.3); A.set_title(f"{a} | {c}", fontsize=8)
            if i == 1: A.set_xlabel("evaluations")
            if j == 0: A.set_ylabel("best-so-far objective")
    ax[0, 0].legend(fontsize=6); fig.suptitle("L3: DE best-so-far vs budget, 5 seeds x 2000 evals (solid) and the Stage-4 runs, 3 seeds x 1000 (dotted grey); infeasible runs lie below the axis", fontsize=9)
    fig.tight_layout(); fig.savefig(FIG + "figL3_01_convergence.png", dpi=140); man.append(dict(figure="figL3_01_convergence.png", data="results/L/L3_de_runs.json, results/K/K4_opt_runs*.json", script="src/L3_analyze.py"))
    # seed spread plot
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    for i, c in enumerate(("R", "P30A")):
        S = [s for s in stat if s["cls"] == c]; xs = np.arange(len(S))
        for k, s in enumerate(S):
            objs = [r["best_obj"] for r in de if r["arch"] == s["arch"] and r["cls"] == c]; ax[i].scatter([k] * len(objs), np.clip(objs, 0.0, None), s=18, color="C0")
            nmo = [r["best_obj"] for r in nm if r["arch"] == s["arch"] and r["cls"] == c and not r.get("failed")]; ax[i].scatter([k + 0.25] * len(nmo), np.clip(nmo, 0.0, None), s=12, color="C3", marker="x")
        ax[i].set_xticks(xs); ax[i].set_xticklabels([s["arch"] for s in S], rotation=35, ha="right", fontsize=7); ax[i].set_title(f"class {c}: DE seeds (o) and NM starts (x); infeasible clipped to 0", fontsize=8); ax[i].grid(alpha=0.3); ax[i].set_ylabel("objective")
    fig.tight_layout(); fig.savefig(FIG + "figL3_02_seed_spread.png", dpi=140); man.append(dict(figure="figL3_02_seed_spread.png", data="results/L/L3_de_runs.json, L3_nm_runs.json", script="src/L3_analyze.py"))
    json.dump(man, open(FIG + "figL3_manifest.json", "w"), indent=1)
    for p in pairs: print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in p.items()})
    for s in stat: print(s["arch"], s["cls"], "best %.3f med %.3f worst %.3f spread %.3f plateau %d/%d gain1000-2000 %.3f nm_polish %.3f nm_rand_best %.3f" % (s["best"], s["median"], s["worst"], s["spread"], s["n_plateaued"], s["n_seeds"], s["mean_gain_1000_to_2000"], s["nm_polish_gain_mean"] if s["nm_polish_gain_mean"] == s["nm_polish_gain_mean"] else -9, s["nm_random_best"] if s["nm_random_best"] == s["nm_random_best"] else -9))


if __name__ == "__main__":
    main()

"""Phase O - O1.4 / O1.5 analysis (pre-registered endpoints, protocol 'primary_endpoint_O1', 'secondary_endpoints_O1', 'ranking_comparison_O1.5').
-> results/O/O1_All_Runs.csv, O1_primary_endpoint.json, O1_Controller_Ranking.csv, O1_ranking_summary.json
"""
import os, sys, json, csv, glob
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from scipy.stats import kendalltau, mannwhitneyu

RO = os.path.join(_HERE, "..", "results", "O") + os.sep
LAB = {"SF_ALL": "A", "SSDC_F": "B", "SF_PLEAD": "C", "SF_DFF": "D", "SF_PLUS": "D_N"}


def hl(x, y): return float(np.median(np.subtract.outer(np.asarray(x), np.asarray(y))))


def boot(x, y, n=10000, seed=0):
    rng = np.random.default_rng(seed); x, y = np.asarray(x), np.asarray(y)
    o = np.array([hl(rng.choice(x, len(x)), rng.choice(y, len(y))) for _ in range(n)]); return np.percentile(o, [2.5, 97.5]).tolist()


def main():
    runs = [json.load(open(f)) for f in sorted(glob.glob(RO + "runs/O1_*_DE_s60*.json"))] + [json.load(open(f)) for f in sorted(glob.glob(RO + "runs/O1_*_CMA_s70*.json"))]
    rows = []
    for r in runs:
        p = r["best"]; i = r["info"]; h = r["holdout"]; v = r["validation"]
        rows.append(dict(file=f"O1_{r['arch']}_P30A_{r['opt']}_s{r['seed']}.json", arch=r["arch"], label=LAB[r["arch"]], opt=r["opt"], seed=r["seed"], n_eval=r["n_eval"], wall_s=r["wall_s"],
                         train_obj=r["best_obj"], train_J=i.get("J"), violation=i.get("violation"), feasible=bool(i.get("violation", 1) == 0), n_infeasible=r["n_infeasible"], n_failed=r["n_failed"],
                         feasible_frac=r["feasible_frac"], best_at_1000=r["best_at_1000"], best_at_2000=r["best_at_2000"], gain_last_25pct=r["gain_last_25pct"], plateaued=r["plateaued"],
                         at_bound=";".join(r["at_bound"]), K=p.get("K", 0.0), f_ff=p.get("f_ff"), kth=p.get("kth"), train_rho_max=i.get("rho_max"), train_decay_min=i.get("decay_min"),
                         train_f_worst=i.get("f_worst_Hz"), train_worst_case=i.get("worst_case"), pll_bw=i.get("pll_bw_meas_Hz"), pll_peak=i.get("pll_peak"), id_bw_weak=i.get("id_bw_WEAK_Hz"),
                         iq_settle_weak=i.get("iq_settle5_WEAK_ms"), u_gain=i.get("u_gain"),
                         hold_min=h["min_zeta"], hold_lf=h["min_zeta_lf"], hold_p10=h["p10_zeta"], hold_stable=h["n_stable"], hold_max_rho=h["max_rho"], hold_worst=f"{h['worst']}/{h['worst_delay']}/{h['worst_f']}",
                         val_min=v["min_zeta"], val_lf=v["min_zeta_lf"], val_stable=v["n_stable"], params=json.dumps(p)))
    keys = list(rows[0]);
    with open(RO + "O1_All_Runs.csv", "w", newline="") as f: w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    out = {}
    for opt in sorted(set(r["opt"] for r in rows)):
        R = [r for r in rows if r["opt"] == opt]; by = {a: [r for r in R if r["arch"] == a] for a in sorted(set(r["arch"] for r in R))}
        if "SSDC_F" not in by: continue
        sf = [a for a in by if a != "SSDC_F"]
        med = {a: float(np.median([r["train_obj"] for r in by[a]])) for a in by}
        strongest = max(sf, key=lambda a: med[a])
        B, S = by["SSDC_F"], by[strongest]
        e = dict(n_B=len(B), n_SF=len(S), strongest_SF=strongest, train_medians=med,
                 primary_HL=hl([r["hold_min"] for r in B], [r["hold_min"] for r in S]), primary_CI=boot([r["hold_min"] for r in B], [r["hold_min"] for r in S]),
                 P1_training_selected=max(B, key=lambda r: r["train_obj"])["hold_min"] - max(S, key=lambda r: r["train_obj"])["hold_min"],
                 S1_lf_HL=hl([r["hold_lf"] for r in B], [r["hold_lf"] for r in S]), S1_lf_CI=boot([r["hold_lf"] for r in B], [r["hold_lf"] for r in S]),
                 S1_lf_P1=max(B, key=lambda r: r["train_obj"])["hold_lf"] - max(S, key=lambda r: r["train_obj"])["hold_lf"],
                 S2_stable_B=[r["hold_stable"] for r in B], S2_stable_SF=[r["hold_stable"] for r in S],
                 S3_val_HL=hl([r["val_min"] for r in B], [r["val_min"] for r in S]),
                 hold_median={a: float(np.median([r["hold_min"] for r in by[a]])) for a in by}, hold_lf_median={a: float(np.median([r["hold_lf"] for r in by[a]])) for a in by},
                 K_B=[round(r["K"], 4) for r in B], n_K_lt_006=int(sum(r["K"] < 0.06 for r in B)),
                 feasible={a: int(sum(r["feasible"] for r in by[a])) for a in by}, plateaued={a: int(sum(r["plateaued"] for r in by[a])) for a in by})
        e["MW_p_B_vs_SF"] = float(mannwhitneyu([r["hold_min"] for r in B], [r["hold_min"] for r in S]).pvalue)
        lo = e["primary_CI"][0]; e["verdict_rule"] = ("A" if (lo > 0 and e["primary_HL"] >= 0.025) else ("B" if (e["S1_lf_CI"][0] > 0 and e["S1_lf_HL"] >= 0.025) else "C"))
        # all pairwise architecture comparisons (secondary, Holm)
        pw = []
        archs = list(by)
        for i_ in range(len(archs)):
            for j_ in range(i_ + 1, len(archs)):
                a, b = archs[i_], archs[j_]; x = [r["hold_min"] for r in by[b]]; y = [r["hold_min"] for r in by[a]]
                pw.append(dict(pair=f"{LAB[b]}-{LAB[a]}", HL=hl(x, y), p=float(mannwhitneyu(x, y).pvalue)))
        ps = sorted(range(len(pw)), key=lambda k: pw[k]["p"]); m = len(pw)
        for rank, k in enumerate(ps): pw[k]["p_holm"] = min(1.0, max(pw[kk]["p"] * (m - rr) for rr, kk in enumerate(ps[:rank + 1])))
        e["pairwise"] = pw
        out[opt] = e
    json.dump(out, open(RO + "O1_primary_endpoint.json", "w"), indent=1, default=float)
    print(json.dumps(out, indent=1, default=float)[:3000])
    # ---------------- ranking comparison
    rs = []
    for f in ("O1_rescore_N.csv", "O1_rescore_O.csv"):
        if os.path.exists(RO + f): rs += list(csv.DictReader(open(RO + f)))
    def fl(x):
        try: return float(x)
        except Exception: return np.nan
    for r in rs:
        for k in ("orig_hold_min", "corr_hold_min", "samp_hold_min", "samp_hold_lf", "orig_val_min", "corr_val_min", "samp_val_min", "samp_train_obj", "corr_train_obj", "train_obj_native"): r[k] = fl(r.get(k))
    M = [("orig", "orig_hold_min"), ("corr", "corr_hold_min"), ("samp", "samp_hold_min")]
    summ = {}
    for subset, pred in (("all", lambda r: True), ("N_only", lambda r: r["source"] == "N"), ("O_only", lambda r: r["source"] == "O"), ("feasible_native", lambda r: r["feasible_native"] == "True")):
        S = [r for r in rs if pred(r)]
        for (a, ka) in M:
            for (b, kb) in M:
                if a >= b: continue
                x = np.array([r[ka] for r in S]); y = np.array([r[kb] for r in S]); ok = np.isfinite(x) & np.isfinite(y)
                if ok.sum() < 3: continue
                tau = kendalltau(x[ok], y[ok]); xs, ys = x[ok], y[ok]; nrev = nmeaning = npair = 0
                for i_ in range(len(xs)):
                    for j_ in range(i_ + 1, len(xs)):
                        npair += 1; dx, dy = xs[i_] - xs[j_], ys[i_] - ys[j_]
                        if dx * dy < 0:
                            nrev += 1
                            if abs(dx) >= 0.025 and abs(dy) >= 0.025: nmeaning += 1
                cls = int(sum((r_[ka] > 0) != (r_[kb] > 0) for r_, o in zip(S, ok) if o))
                summ[f"{subset}:{a}-vs-{b}"] = dict(n=int(ok.sum()), kendall_tau=float(tau.statistic), p=float(tau.pvalue), pairs=npair, reversals=nrev, meaningful_reversals=nmeaning,
                                                    stability_class_differs=cls, median_abs_diff=float(np.median(np.abs(xs - ys))), n_absdiff_ge_0025=int(np.sum(np.abs(xs - ys) >= 0.025)))
    # architecture-level ranking (median hold-out per architecture and source/optimiser) under each model
    groups = {}
    for r in rs: groups.setdefault((r["source"], r["opt"], r["arch"]), []).append(r)
    arank = []
    for (src, opt, arch), L in sorted(groups.items()):
        arank.append(dict(source=src, opt=opt, arch=arch, label=LAB.get(arch, arch), n=len(L), **{f"median_{a}": float(np.nanmedian([r[k] for r in L])) for a, k in M},
                          median_samp_lf=float(np.nanmedian([r["samp_hold_lf"] for r in L]))))
    for src_opt in set((x["source"], x["opt"]) for x in arank):
        L = [x for x in arank if (x["source"], x["opt"]) == src_opt]
        for a, _ in M:
            vals = sorted([x for x in L if np.isfinite(x[f"median_{a}"])], key=lambda x: -x[f"median_{a}"])
            for k, x in enumerate(vals): x[f"rank_{a}"] = k + 1
    keys = []; [keys.append(k) for r in arank for k in r if k not in keys]
    with open(RO + "O1_Controller_Ranking.csv", "w", newline="") as f: w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(arank)
    json.dump(summ, open(RO + "O1_ranking_summary.json", "w"), indent=1)
    for k, v in summ.items(): print(k, v)
    for x in arank: print(x)


if __name__ == "__main__":
    main()

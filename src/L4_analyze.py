"""L4 analysis: per design x scenario outcome table, per family survival, paired excursion comparison (ALL vs F/E/G per class) with the
pre-declared practical thresholds (results/L/L4_protocol.json); figures figL4_* from L4_runs.csv / L4_timeseries_ds10.npz."""
import os, sys, json, csv
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

RESL = os.path.join(_HERE, "..", "results", "L") + os.sep; FIG = os.path.join(_HERE, "..", "figures", "L") + os.sep
PROT = json.load(open(RESL + "L4_protocol.json")); THR = PROT["engineering_thresholds"]


def wcsv(fn, rows):
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(RESL + fn, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)


def fl(x):
    try: return float(x)
    except Exception: return np.nan


def main():
    R = list(csv.DictReader(open(RESL + "L4_runs.csv"))); designs = sorted({r["design"] for r in R}); scen = []
    for r in R:
        if r["scenario"] not in scen: scen.append(r["scenario"])
    # ---- per design x scenario
    tab = []
    for d in designs:
        for s in scen:
            rr = [r for r in R if r["design"] == d and r["scenario"] == s]
            if not rr: continue
            oc = [r["outcome"] for r in rr]; lost = sum(r["sync_status"] == "lost" for r in rr)
            rec = dict(design=d, scenario=s, family=rr[0]["family"], n_seeds=len(rr), n_settled=oc.count("settled"), n_lost=lost, outcomes=";".join(sorted(set(oc))),
                       zeta_min_post=fl(rr[0]["zeta_min_post"]), stable_linearised=bool(oc.count("settled") == len(rr) and fl(rr[0]["zeta_min_post"]) > 0),
                       peak_current_max=max(fl(r["peak_current"]) for r in rr), current_limit_duration_max_s=max(fl(r["current_limit_duration_s"]) for r in rr),
                       voltage_sat_duration_max_s=max(fl(r["voltage_sat_duration_s"]) for r in rr), ssdc_clip_duration_max_s=max(fl(r["ssdc_clip_duration_s"]) for r in rr),
                       peak_dP_median=float(np.nanmedian([fl(r.get("peak_dP")) for r in rr])), peak_dQ_median=float(np.nanmedian([fl(r.get("peak_dQ")) for r in rr])),
                       settle1pct_median_s=float(np.nanmedian([fl(r.get("settle1pct_s")) for r in rr])), IAE_median=float(np.nanmedian([fl(r.get("IAE")) for r in rr])),
                       rms_u_max=max(fl(r["rms_u"]) for r in rr), peak_u_max=max(fl(r["peak_u"]) for r in rr), rms_vcmd_dev_median=float(np.nanmedian([fl(r["rms_vcmd_dev"]) for r in rr])),
                       final_op_error_max=float(np.nanmax([abs(fl(r.get("final_op_error"))) for r in rr])) if any(r.get("final_op_error") not in (None, "", "nan") for r in rr) else np.nan,
                       peak_dw_Hz_max=max(fl(r["peak_dw_Hz"]) for r in rr), compliance="NOT ASSESSED")
            tab.append(rec)
    wcsv("L4_summary.csv", tab)
    # ---- per design x family survival
    fam = []
    for d in designs:
        for f in sorted({r["family"] for r in R}, key=lambda x: int(x[1:])):
            rr = [r for r in R if r["design"] == d and r["family"] == f]
            fam.append(dict(design=d, family=f, n_runs=len(rr), survival_frac=float(np.mean([r["sync_status"] != "lost" for r in rr])), settled_frac=float(np.mean([r["outcome"] == "settled" for r in rr])),
                            peak_dP_median=float(np.nanmedian([fl(r.get("peak_dP")) for r in rr])), IAE_median=float(np.nanmedian([fl(r.get("IAE")) for r in rr])), peak_current_max=max(fl(r["peak_current"]) for r in rr)))
    wcsv("L4_family_summary.csv", fam)
    # ---- paired comparison vs ALL per class on scenarios where both survive in all seeds
    pairs = []
    for c in ("R", "P30A"):
        base = f"ALL_SSDCfree|{c}"
        if base not in designs: continue
        for a in ("F_ALL+SSDC", "E_ALL+fixedSSDC", "G_ALL+schedSSDC", "D_g+pred"):
            d = f"{a}|{c}"
            if d not in designs: continue
            dP, IAE, both, only_b, only_d = [], [], 0, 0, 0
            for s in scen:
                tb = [t for t in tab if t["design"] == base and t["scenario"] == s]; td = [t for t in tab if t["design"] == d and t["scenario"] == s]
                if not tb or not td: continue
                sb, sd = tb[0]["n_lost"] == 0, td[0]["n_lost"] == 0; lb, ld = tb[0]["n_lost"] == tb[0]["n_seeds"], td[0]["n_lost"] == td[0]["n_seeds"]
                if sb and sd: both += 1; dP.append(td[0]["peak_dP_median"] - tb[0]["peak_dP_median"]); IAE.append(td[0]["IAE_median"] - tb[0]["IAE_median"])
                elif sb and ld: only_b += 1          # declared rule (L4_protocol): comparator loses in EVERY seed (review L6-12)
                elif sd and lb: only_d += 1
            dP = np.array(dP); IAE = np.array(IAE)
            pairs.append(dict(cls=c, pair=f"{a} minus ALL_SSDCfree", n_both_survive=both, n_only_ALL_survives=only_b, n_only_other_survives=only_d,
                              median_dpeak_dP=float(np.nanmedian(dP)) if len(dP) else np.nan, min_dpeak_dP=float(np.nanmin(dP)) if len(dP) else np.nan, max_dpeak_dP=float(np.nanmax(dP)) if len(dP) else np.nan,
                              n_dP_better_than_thr=int(np.sum(dP < -THR["peak_dP_practical_difference_pu"])), n_dP_worse_than_thr=int(np.sum(dP > THR["peak_dP_practical_difference_pu"])),
                              median_dIAE=float(np.nanmedian(IAE)) if len(IAE) else np.nan, n_IAE_better_than_thr=int(np.sum(IAE < -THR["IAE_practical_difference_pu_s"])), n_IAE_worse_than_thr=int(np.sum(IAE > THR["IAE_practical_difference_pu_s"])),
                              more_robust_than_ALL=bool(only_d > 0 and only_b == 0), less_robust_than_ALL=bool(only_b > 0 and only_d == 0)))
    wcsv("L4_paired.csv", pairs)
    # ---- figures
    man = []
    fams = sorted({r["family"] for r in R}, key=lambda x: int(x[1:])); M = np.array([[next(f_["survival_frac"] for f_ in fam if f_["design"] == d and f_["family"] == f) for f in fams] for d in designs])
    fig, ax = plt.subplots(figsize=(9, 0.45 * len(designs) + 1.5)); im = ax.imshow(M, cmap="RdYlGn", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(len(fams))); ax.set_xticklabels(fams); ax.set_yticks(range(len(designs))); ax.set_yticklabels(designs, fontsize=7)
    for i in range(len(designs)):
        for j in range(len(fams)): ax.text(j, i, f"{M[i, j]:.2f}", ha="center", va="center", fontsize=6)
    ax.set_title("L4: fraction of runs that keep synchronism (not diverged / not wrong equilibrium), per family (3 noise seeds); finite-window observation", fontsize=8)
    fig.colorbar(im, ax=ax, shrink=0.8); fig.tight_layout(); fig.savefig(FIG + "figL4_01_survival.png", dpi=140); man.append(dict(figure="figL4_01_survival.png", data="results/L/L4_runs.csv", script="src/L4_analyze.py"))
    # amplitude sweep (sags) and phase jumps: peak dP vs amplitude per design
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    for d in designs:
        xs, ys = [], []
        for s, amp in (("F1_sag3", 3), ("F1_sag5", 5), ("F1_sag10", 10), ("F1_sag15", 15), ("F2_sag20", 20), ("F2_sag30", 30), ("F2_sag50", 50)):
            t = [t_ for t_ in tab if t_["design"] == d and t_["scenario"] == s]
            if t and t[0]["n_lost"] == 0: xs.append(amp); ys.append(t[0]["peak_dP_median"])
        ax[0].plot(xs, ys, "o-", ms=3, lw=0.9, label=d)
        xs, ys = [], []
        for s, amp in (("F4_phase10", 10), ("F4_phase25", 25), ("F4_phase40", 40)):
            t = [t_ for t_ in tab if t_["design"] == d and t_["scenario"] == s]
            if t and t[0]["n_lost"] == 0: xs.append(amp); ys.append(t[0]["peak_dP_median"])
        ax[1].plot(xs, ys, "s-", ms=3, lw=0.9, label=d)
    ax[0].set_xlabel("sag depth (%) at SCR 1.25"); ax[1].set_xlabel("phase jump (deg) at SCR 1.25")
    for a in ax: a.set_ylabel("median peak |dP| (pu), surviving cases only"); a.grid(alpha=0.3)
    ax[0].legend(fontsize=5); fig.tight_layout(); fig.savefig(FIG + "figL4_02_amplitude.png", dpi=140); man.append(dict(figure="figL4_02_amplitude.png", data="results/L/L4_runs.csv", script="src/L4_analyze.py"))
    # traces: voltage recovery and 25 deg jump for class P30A designs
    Z = np.load(RESL + "L4_timeseries_ds10.npz"); fig, ax = plt.subplots(1, 3, figsize=(14, 3.8))
    for i, s in enumerate(("F3_vrec30_200ms", "F4_phase25", "F2_sag20")):
        for d in designs:
            k = f"{d}|{s}"
            if k in Z.files: t, P = Z[k][0], Z[k][1]; ax[i].plot(t, P, lw=0.8, label=d)
        ax[i].set_title(s, fontsize=9); ax[i].set_xlabel("t (s)"); ax[i].set_ylabel("P (pu)"); ax[i].grid(alpha=0.3); ax[i].set_xlim(0.1, 1.5)
    ax[0].legend(fontsize=5); fig.tight_layout(); fig.savefig(FIG + "figL4_03_traces.png", dpi=140); man.append(dict(figure="figL4_03_traces.png", data="results/L/L4_timeseries_ds10.npz (seed 7)", script="src/L4_analyze.py"))
    json.dump(man, open(FIG + "figL4_manifest.json", "w"), indent=1)
    for p in pairs: print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in p.items()})
    for f in fam: print(f["design"], f["family"], "surv %.2f settled %.2f" % (f["survival_frac"], f["settled_frac"]))


if __name__ == "__main__":
    main()

"""Phase O - O2 analysis: architecture comparison table, filter-parameter sensitivity, and the one-at-a-time model-fidelity attribution (O2.5).
-> results/O/O2_Architecture_Comparison.csv, O2_Filter_Sensitivity.csv, O2_attribution.csv, O2_summary.json
"""
import os, sys, json, csv, glob, itertools
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np, warnings
warnings.filterwarnings("ignore"); np.seterr(all="ignore")
import O_sampled as OS, O_objective as OO, K_s3_validate as V3, M_opt as M

RO = os.path.join(_HERE, "..", "results", "O") + os.sep; RN = os.path.join(_HERE, "..", "results", "N") + os.sep
LCL_p0 = ("LCL", 0.10, 0.05, 0.05, 0.0); LCL_p = ("LCL", 0.10, 0.05, 0.05, 0.3); C05 = ("C", 0.05); L = ("L",)
PLANT = {"A_LCL": (LCL_p0, "i1"), "A_LCLp": (LCL_p, "i1"), "B1_LCL": (LCL_p0, "i1"), "B2_LCL": (LCL_p0, "i2"), "A_C05": (C05, "i1")}


def wcsv(fn, rows):
    keys = []; [keys.append(k) for r in rows for k in r if k not in keys]
    with open(RO + fn, "w", newline="") as f: w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)


def summ_cases(p, cases, filt, isens, K_ad):
    s, rows = OO.lin_eval(p, cases, filt=filt, K_ad=K_ad, isens=isens); return s, rows


def main():
    runs = [json.load(open(f)) for f in sorted(glob.glob(RO + "runs/O2_*_s800*.json"))]
    comp, sens = [], []
    for r in runs:
        p = r["best"]; i = r["info"]; h = r["holdout"]; v = r["validation"]
        comp.append(dict(design=r["design"], plant=r["plant"], isens=r["isens"], arch=r["arch"], seed=r["seed"], n_eval=r["n_eval"], wall_s=r["wall_s"], train_obj=r["best_obj"], train_J=i.get("J"),
                         violation=i.get("violation"), feasible=bool(i.get("violation", 1) == 0), train_n_stable=i.get("n_stable"), train_f_worst=i.get("f_worst_Hz"), train_worst_case=i.get("worst_case"),
                         n_infeasible=r["n_infeasible"], n_failed=r["n_failed"], at_bound=";".join(r["at_bound"]), K_ad=p.get("K_ad", 0.0), fc_cl=p["fc_cl"], g=p["g"], Rv=p["Rv"], Tp_us=p["Tp_us"], pf=p["pf"],
                         fn_pll=p["fn_pll"], z_pll=p["z_pll"], pll_bw=i.get("pll_bw_meas_Hz"), id_bw_weak=i.get("id_bw_WEAK_Hz"), iq_settle_weak=i.get("iq_settle5_WEAK_ms"),
                         hold_min=h["min_zeta"], hold_stable=h["n_stable"], hold_p10=h["p10_zeta"], hold_lf=h["min_zeta_lf"], val_min=v["min_zeta"], val_stable=v["n_stable"], params=json.dumps(p)))
        for lab, s in r.get("filter_sensitivity", {}).items():
            sens.append(dict(design=r["design"], seed=r["seed"], variation=lab, H1_cases=s["n_cases"], H1_n_stable=s["n_stable"], H1_min_zeta=s["min_zeta"], H1_worst=f"{s['worst']}/{s['worst_delay']}"))
        # nominal H1 (54 cases) for the same table
        H1 = [c for c in V3.holdout_cases() if c[0] == "H1_scr_delay"]
        filt, isens = PLANT[r["design"]]; s, rows = summ_cases(p, H1, filt, isens, p.get("K_ad", 0.0))
        sens.append(dict(design=r["design"], seed=r["seed"], variation="nominal", H1_cases=s["n_cases"], H1_n_stable=s["n_stable"], H1_min_zeta=s["min_zeta"], H1_worst=f"{s['worst']}/{s['worst_delay']}"))
        # delay envelope of stability on the nominal plant: largest T_di (SCR 1.25, 3, 5) with rho < 1, 50 us grid
        env = {}
        for scr in (1.25, 3.0, 5.0):
            ok = []
            for d in range(100, 701, 50):
                S = OS.Sampled(p, scr, d, filt=filt, K_ad=p.get("K_ad", 0.0), isens=isens); S.equilibrium(); ok.append((d, OS.modes(S.linearise())["rho"] < 1))
            st = [d for d, o in ok if o]; env[f"SCR{scr}"] = (max(st) if st else None, [d for d, o in ok if not o])
        comp[-1]["max_stable_Tdi_us"] = json.dumps({k: v[0] for k, v in env.items()}); comp[-1]["unstable_Tdi_us"] = json.dumps({k: v[1] for k, v in env.items()})
        print(r["design"], r["seed"], comp[-1]["max_stable_Tdi_us"], flush=True)
    wcsv("O2_Architecture_Comparison.csv", comp); wcsv("O2_Filter_Sensitivity.csv", sens)
    # ---------------- O2.5 attribution: one-at-a-time ablation on the training set (28 cases) for selected designs
    # designs: O1 L-winner (A s6003, training-selected A), O2 winners (training-selected per design)
    best = {}
    for r in runs:
        if r["design"] not in best or r["best_obj"] > best[r["design"]]["best_obj"]: best[r["design"]] = r
    o1 = [json.load(open(f)) for f in sorted(glob.glob(RO + "runs/O1_SF_ALL_P30A_DE_s60*.json"))]; o1A = max(o1, key=lambda r: r["best_obj"])
    nA = json.load(open(RN + "runs/N1_SF_ALL_P30A_DE_s3005.json"))
    DES = {"O1_A_L_s%d" % o1A["seed"]: (o1A["best"], L, "i1"), "N1_A_L_s3005": (nA["best"], L, "i1")}
    for k, r in best.items(): DES[f"O2_{k}_s{r['seed']}"] = (r["best"], PLANT[k][0], PLANT[k][1])
    T = OO.CASES; rows = []
    def ev(p, filt, isens, K_ad, over_extra=None, cases=T):
        zs, st = [], 0
        for s_, d_, over in cases:
            ov = dict(over); ov.update(over_extra or {})
            try:
                S = OS.Sampled(p, s_, d_, filt=filt, over=ov, K_ad=K_ad, isens=isens); S.equilibrium(); md = OS.modes(S.linearise())
                z = md["zeta_min"] if md["rho"] < 1 else -min(md["rho"], 2); st += md["rho"] < 1
            except Exception: z = -2.0
            zs.append(z)
        return float(min(zs)), int(st), len(cases)
    for name, (p, filt, isens) in DES.items():
        K_ad = p.get("K_ad", 0.0)
        abl = [("nominal", dict()), ("plant L", dict(filt=L)), ("plant C05", dict(filt=C05)), ("plant LCL_p0", dict(filt=LCL_p0)), ("plant LCL_p (R_d 0.3)", dict(filt=LCL_p)),
               ("no feed-forward (g 0)", dict(p=dict(p, g=0.0))), ("no predictor", dict(p=dict(p, pred=False))), ("no virtual resistance", dict(p=dict(p, Rv=0.0))),
               ("no active damping (K_ad 0)", dict(K_ad=0.0)), ("sensor i2", dict(isens="i2")), ("sensor i1", dict(isens="i1")),
               ("delay x0.5 (T_di/2, >=100 us)", dict(cases=[(s_, max(100, d_ // 2), o) for s_, d_, o in T])), ("delay 300 us all", dict(cases=[(s_, 300, o) for s_, d_, o in T])),
               ("stiff grid SCR 10", dict(cases=[(10.0, d_, o) for s_, d_, o in T])), ("PLL gains x0.5", dict(over_extra=dict(m_pll=0.5))), ("PCC meas. instantaneous", dict(meas="inst"))]
        for lab, kw in abl:
            pp = kw.get("p", p); f_ = kw.get("filt", filt); is_ = kw.get("isens", isens); ka = kw.get("K_ad", K_ad); cs = kw.get("cases", T); oe = kw.get("over_extra")
            if "meas" in kw:
                zs, st = [], 0
                for s_, d_, over in cs:
                    S = OS.Sampled(pp, s_, d_, filt=f_, over=dict(over), K_ad=ka, isens=is_, meas="inst"); S.equilibrium(); md = OS.modes(S.linearise()); zs.append(md["zeta_min"] if md["rho"] < 1 else -min(md["rho"], 2)); st += md["rho"] < 1
                J, n, N = float(min(zs)), st, len(cs)
            else: J, n, N = ev(pp, f_, is_, ka, oe, cs)
            rows.append(dict(design=name, plant=str(filt), isens=isens, ablation=lab, J_train=J, n_stable=n, n_cases=N)); print(rows[-1], flush=True)
    wcsv("O2_attribution.csv", rows)


if __name__ == "__main__":
    main()

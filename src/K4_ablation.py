"""
K4 — PCC-voltage feed-forward (FF) ablation.  Architectures (each re-derived from the full nonlinear equations in K3_model.CutK: new steady
state, new central-difference Jacobian, the filter adds 2 states to G; nothing is corrected algebraically):
   full g = 1 (baseline), full g = 0.75 / 0.5 / 0.25 (reduced gain), first-order filtered f_ff = 50/100/200/400/800 Hz
   (0.25x .. 4x the original 200 Hz current-loop bandwidth), off.
For each architecture:
   * ORIG inner controls, K3 robust design R, and a FAIR re-tune R_ff (same 504-point grid and objective as K3) under that FF
   * J_rob / per-delay J over the K3 design set (Pade-5), exact checks of the selected designs
   * PLL-grid mode (exact root, damping, participation) at SCR 1.25 / 2.0, delay 0 / 300 us
   * delay sensitivity: exact SCR boundary vs delay, exact inner-delay margin per SCR
   * SSDC effectiveness: best SSDC on the K3 1500-point grid on top of ORIG and of R_ff; delta J_rob
Consistency checks: filtered with f_ff = 1e5 Hz -> full; full with g = 0 -> off.
    python3 -I src/K4_ablation.py -> results/K/K4_*.csv / .json
"""
import os, sys, json, csv, time, itertools
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
from K3_model import CutK, ORIG, pade_eval, exact_eval
import K3_design as D3
import K3_validate as V
import K2_delay_sweep as K2

RESK = D3.RESK
FFS = {"full_g1.0": ("full", 1.0), "full_g0.75": ("full", 0.75), "full_g0.5": ("full", 0.5), "full_g0.25": ("full", 0.25),
       "filt_50Hz": ("filtered", 50.0), "filt_100Hz": ("filtered", 100.0), "filt_200Hz": ("filtered", 200.0), "filt_400Hz": ("filtered", 400.0),
       "filt_800Hz": ("filtered", 800.0), "off": ("off", 0.0)}
SEL = json.load(open(RESK + "K3_selection.json")); R_DES = SEL["R"]["design"]
DEL = D3.CONFIG["design_set"]["delay_us"]


def ev(args):
    design, ff, K, phi, fll = args; out = {}
    for scr in D3.CONFIG["design_set"]["SCR"]:
        c = CutK(scr, design=design, K=K, phi=phi, fll=fll, Td=1e-3, Tdi=0.0, ff=ff); c.linearise()
        for d in DEL:
            c.Tdi = d * 1e-6
            try: out[(scr, d)] = pade_eval(c)
            except Exception: out[(scr, d)] = (float("nan"), -9.0)
    return out


def consistency():
    out = []
    for scr in (1.25, 2.0):
        for d in (0, 300):
            a = CutK(scr, Tdi=d * 1e-6, ff=("full", 1.0)); b = CutK(scr, Tdi=d * 1e-6, ff=("filtered", 1e5))
            c0 = CutK(scr, Tdi=d * 1e-6, ff=("full", 0.0)); c1 = CutK(scr, Tdi=d * 1e-6, ff=("off", 0.0))
            ma, mb, mc0, mc1 = (pade_eval(x)[0] for x in (a, b, c0, c1))
            out.append(dict(SCR=scr, delay_us=d, full_maxre=ma, filtered_1e5Hz_maxre=mb, full_g0_maxre=mc0, off_maxre=mc1))
    return out


def pll_mode(cfg, scr, d):
    c = CutK(scr, Tdi=d * 1e-6, **cfg); c.linearise(); modes = K2.analyse(c, want_modes=True)["modes"]
    cand = [m for m in modes if 3 < m["f_Hz"] < 80]
    if not cand: return None
    m = max(cand, key=lambda m: m["shares"].get("PLL", 0.0))
    return dict(f_Hz=m["f_Hz"], zeta=m["zeta"], re=m["re"], pll_share=m["shares"].get("PLL", 0.0), dominant=m["dominant"], shares=m["shares"])


def main():
    t0 = time.time(); OUT = dict(consistency=consistency())
    G = D3.CONFIG["inner_grid"]; designs = [dict(fc_cl=a, fz_cl=b, fn_pll=c, z_pll=d) for a, b, c, d in itertools.product(G["fc_cl"], G["fz_cl"], G["fn_pll"], G["z_pll"])]
    rows = []; best = {}
    for fname, ff in FFS.items():
        with Pool(2) as pool: res = pool.map(ev, [(d, ff, 0.0, 0.0, 38.0) for d in designs], chunksize=6)
        rr = [dict(ff=fname, **d, **D3.summarise(r, DEL)) for d, r in zip(designs, res)]; rows += rr
        b = max(rr, key=lambda r: (round(r["J_rob"], 9), r["J_mean"])); best[fname] = D3.dsg(b)
        o = [r for r in rr if D3.dsg(r) == ORIG][0]; rR = [r for r in rr if D3.dsg(r) == R_DES][0]
        OUT.setdefault("per_ff", {})[fname] = dict(ORIG=dict(J_rob=o["J_rob"], n_stable=o["n_stable"], **{k: o[k] for k in o if k.startswith("J_") and k.endswith("us")}),
                                                   R=dict(J_rob=rR["J_rob"], n_stable=rR["n_stable"], **{k: rR[k] for k in rR if k.startswith("J_") and k.endswith("us")}),
                                                   R_ff=dict(design=best[fname], J_rob=b["J_rob"], n_stable=b["n_stable"], **{k: b[k] for k in b if k.startswith("J_") and k.endswith("us")}),
                                                   n_designs_J_rob_positive=sum(r["J_rob"] > 0 for r in rr))
        print(fname, OUT["per_ff"][fname]["ORIG"]["J_rob"], OUT["per_ff"][fname]["R"]["J_rob"], OUT["per_ff"][fname]["R_ff"], flush=True)
    with open(RESK + "K4_inner_grid_by_ff.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    # SSDC effectiveness per FF architecture (ORIG inner and the re-tuned R_ff inner)
    S = D3.CONFIG["ssdc"]["grid"]; pts = [(K, phi, fll) for fll in S["lead_lag_centre_Hz"] for K in S["K"] for phi in S["phi_deg"]]
    ss = []
    for fname, ff in FFS.items():
        for iname, des in (("ORIG", ORIG), ("R_ff", best[fname])):
            base = D3.summarise(ev((des, ff, 0.0, 0.0, 38.0)), DEL)
            with Pool(2) as pool: res = pool.map(ev, [(des, ff, K, phi, fll) for K, phi, fll in pts], chunksize=10)
            sm = [dict(K=K, phi=phi, fll=fll, **D3.summarise(r, DEL)) for (K, phi, fll), r in zip(pts, res)]
            bs = max(sm, key=lambda r: (round(r["J_rob"], 9), r["J_mean"]))
            ss.append(dict(ff=fname, inner=iname, design=json.dumps(des), J_rob_no_ssdc=base["J_rob"], n_stable_no_ssdc=base["n_stable"], best_K=bs["K"], best_phi=bs["phi"],
                           best_fll=bs["fll"], J_rob_best_ssdc=bs["J_rob"], n_stable_best_ssdc=bs["n_stable"], delta_J_rob=bs["J_rob"] - base["J_rob"],
                           n_points_improving=sum(r["J_rob"] > base["J_rob"] + 1e-6 for r in sm), best_on_grid_edge=bool(bs["K"] in (S["K"][0], S["K"][-1]) or bs["phi"] in (S["phi_deg"][0], S["phi_deg"][-1]))))
            print("SSDC", ss[-1], flush=True)
    with open(RESK + "K4_ssdc_by_ff.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(ss[0])); w.writeheader(); w.writerows(ss)
    # PLL-grid mode, exact boundaries and delay margins (ORIG and R_ff) per architecture
    cfgs = {}
    for fname, ff in FFS.items():
        cfgs[f"{fname}|ORIG"] = dict(design=ORIG, ff=ff); cfgs[f"{fname}|R_ff"] = dict(design=best[fname], ff=ff)
    pm = {}
    for k, c in cfgs.items():
        for scr in (1.25, 2.0):
            for d in (0, 300):
                try: pm[f"{k}|{scr}|{d}"] = pll_mode(c, scr, d)
                except Exception as e: pm[f"{k}|{scr}|{d}"] = dict(error=str(e)[:80])
    OUT["pll_mode"] = pm
    V.configs = lambda: cfgs
    with Pool(2) as pool:
        rb = pool.map(V.part_b, list(cfgs), chunksize=1); rc = pool.map(V.part_c, list(cfgs), chunksize=1)
    for fn, rr in (("K4_boundaries.csv", [r for x in rb for r in x]), ("K4_delay_margins.csv", [r for x in rc for r in x])):
        keys = []
        for r in rr:
            for kk in r:
                if kk not in keys: keys.append(kk)
        with open(RESK + fn, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rr)
    # exact check of the R_ff designs at the 30 design cases
    with Pool(2) as pool: ra = pool.map(V.part_a, [k for k in cfgs if k.endswith("R_ff")], chunksize=1)
    ra = [r for x in ra for r in x]
    with open(RESK + "K4_exact_Rff.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(ra[0])); w.writeheader(); w.writerows(ra)
    OUT["R_ff_designs"] = best; OUT["exact_Rff_consistent"] = dict(n=len(ra), consistent=sum(r["consistent"] for r in ra))
    OUT["wall_s"] = time.time() - t0
    json.dump(OUT, open(RESK + "K4_summary.json", "w"), indent=1, default=float)
    print(json.dumps({k: v for k, v in OUT.items() if k not in ("pll_mode",)}, indent=1, default=float)[:6000])


if __name__ == "__main__":
    main()

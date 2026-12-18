"""
Stage 4 — K4.3: robustness (linear hold-out) and large-signal (nonlinear) validation of the K4.2 designs and the mandatory comparators.
Parts (python3 -I src/K4_3_validate.py <part>):
  holdout : the Stage-3 hold-out set (192 linear conditions, S3_config.json['holdout'], declared before any Stage-3/4 result) for EVERY seed
            winner of every architecture/class and for the comparators; plus, for the SCR-scheduled designs, the H1 conditions with an
            SCR-estimate error of -20 % / +20 % (H6).  -> K4_holdout_linear.csv, K4_holdout_summary.json, K4_Statistical_Comparison.csv
            (paired best / median / worst over seeds, SSDC-free vs SSDC, per class, on training J and on hold-out min zeta)
  td      : nonlinear scenario battery (K_sim4, exact delays, limits ON, measurement noise, 3 independent noise seeds, 3 s) for the best-seed
            winners and comparators; 10 metrics per run; strict classification (Stage-3 rules).  -> S4_td_runs.csv, S4_td_timeseries.npz (S4_ prefix: the Stage-2 feed-forward ablation already owns K4_td_*)
  conv    : time-step convergence (dt 25 / 12.5 / 6.25 us) for representative difficult cases.  -> S4_td_convergence.csv
Training/validation split: TRAINING = the 25 linear cases of K4_config.json.  VALIDATION = the 192 hold-out conditions + the scenarios
below.  Overlap (labelled): the operating nodes (SCR 1.25, 300 us) and (SCR 2.0, 300 us) are training nodes AND the location of several
nonlinear scenarios (different test type); the multipliers 0.8/1.2 and the upf point appear in both at different SCR/delay nodes.
"""
import os, sys, json, csv, time
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
import K4_2_optimize as O4
from K4_model import CutK4
from K3_model import metrics
import K_s3_validate as V3
import K_sim4

RESK = O4.RESK
COMPARATORS = ["B4_Rff_g0.75+SSDC", "W_F5_g+all", "W_S3_all+SSDC_sat", "W_F5P_g+all_perf", "W_S3P_all+SSDC_sat_perf"]


def all_designs():
    """{label: params} for every seed winner (label 'arch|cls|s<seed>') + comparators ('C_<name>', Tp 300 us fixed)."""
    D = {}
    runs = json.load(open(RESK + "K4_opt_runs.json"))
    if os.path.exists(RESK + "K4_opt_runs_P4.json"): runs += json.load(open(RESK + "K4_opt_runs_P4.json"))
    for r in runs: D[f"{r['arch']}|{r['cls']}|s{r['seed']}"] = dict(r["best"], _J=r["info"]["J"], _obj=r["best_obj"], _viol=r["info"].get("violation", 0.0))
    S3 = V3.designs()
    for n in COMPARATORS:
        p = dict(S3[n]); p["Tp_us"] = 300.0 if p.get("pred") else None; D["C_" + n] = p
    return D


def best_designs():
    """best feasible seed (highest objective) per arch|cls + comparators."""
    D = all_designs(); best = {}
    for k, p in D.items():
        if "|" not in k: best[k] = p; continue          # comparators ('C_<Stage-3 name>') carry no '|'; architecture C_g+Rv does
        a, c, _ = k.split("|"); key = f"{a}|{c}"
        if key not in best or p["_obj"] > D[best[key]]["_obj"]: best[key] = k
    return {k: (D[v] if isinstance(v, str) else v) for k, v in best.items()}, {k: v for k, v in best.items() if isinstance(v, str)}


def mk(p, scr, d_us, **over):
    scr_err = over.pop("scr_err", 0.0); pp = dict(p, scr_err=scr_err) if scr_err else p
    kw = O4.params_to_kw(pp, scr); kw.update(over)
    if "Tp_err" in kw: e = kw.pop("Tp_err"); kw["Tp"] = kw["Tp"] * (1 + e) if kw["pred"] else None
    return CutK4(scr, Tdi=d_us * 1e-6, **kw)


# ---------------------------------------------------------------------- hold-out
def holdout_task(args):
    name, p = args; rows = []
    cases = list(V3.holdout_cases())
    if p.get("sched"): cases += [("H6_scr_est_err", s, d, dict(over, scr_err=e)) for (g, s, d, over) in V3.holdout_cases() if g == "H1_scr_delay" for e in (-0.2, 0.2)]
    for g, s, d, over in cases:
        try:
            c = mk(p, s, d, **dict(over)); c.linearise(); m, z = metrics(np.linalg.eigvals(c.pade_cl(5, 5)[0]))
            rows.append(dict(design=name, group=g, SCR=s, delay_us=d, over=json.dumps(over), valid=True, max_re=m, zeta=z, limits_inactive=c.limits["inactive"]))
        except Exception as e:
            rows.append(dict(design=name, group=g, SCR=s, delay_us=d, over=json.dumps(over), valid=False, max_re=np.nan, zeta=np.nan, limits_inactive=None, err=str(e)[:60]))
    ok = [r for r in rows if r["valid"]]; z = np.array([r["zeta"] for r in ok])
    summ = dict(n=len(rows), valid=len(ok), stable=int(np.sum(np.array([r["max_re"] for r in ok]) < 0)), min_zeta=float(z.min()), p10_zeta=float(np.percentile(z, 10)),
                limits_violated=int(sum(not r["limits_inactive"] for r in ok)),
                by_group={g: dict(n=sum(r["group"] == g for r in rows), stable=int(sum((r["group"] == g) and r["valid"] and r["max_re"] < 0 for r in rows)),
                                  min_zeta=float(min(r["zeta"] for r in ok if r["group"] == g))) for g in dict.fromkeys(r["group"] for r in rows)})
    print(name, summ["stable"], "/", summ["n"], "min %.3f" % summ["min_zeta"], flush=True)
    return name, rows, summ


def part_holdout():
    D = all_designs(); names = sorted(D)
    with Pool(2) as pool: res = pool.map(holdout_task, [(n, D[n]) for n in names], chunksize=1)
    rows = [r for _, rr, _ in res for r in rr]; V3.wcsv("K4_holdout_linear.csv", rows)
    S = {n: s for n, _, s in res}; json.dump(S, open(RESK + "K4_holdout_summary.json", "w"), indent=1)
    # ---- statistical / paired comparison
    stat = []
    archs = list(O4.ARCH); classes = ["R", "P30", "P20", "P45", "P30A"]
    for cls in classes:
        for a in archs:
            ks = [k for k in D if k.startswith(a + "|" + cls + "|")]
            if not ks: continue
            J = np.array([D[k]["_J"] for k in ks]); obj = np.array([D[k]["_obj"] for k in ks]); hz = np.array([S[k]["min_zeta"] for k in ks]); feas = np.array([D[k]["_viol"] == 0 for k in ks])
            stat.append(dict(cls=cls, arch=a, ssdc=("SSDC" if a.startswith(("E_", "F_", "G_")) else "free"), n_seeds=len(ks), n_feasible=int(feas.sum()),
                             J_best=J.max(), J_median=float(np.median(J)), J_worst=J.min(), obj_best=obj.max(), obj_median=float(np.median(obj)), obj_worst=obj.min(),
                             hold_best=hz.max(), hold_median=float(np.median(hz)), hold_worst=hz.min(), hold_stable_min=min(S[k]["stable"] for k in ks),
                             hold_H2_worst=min(S[k]["by_group"]["H2_param_uncert"]["min_zeta"] for k in ks), hold_H1_worst=min(S[k]["by_group"]["H1_scr_delay"]["min_zeta"] for k in ks)))
    # paired rows: each SSDC arch vs the strongest SSDC-free arch (ALL) within the class
    pairs = []
    for cls in classes:
        free = [s for s in stat if s["cls"] == cls and s["arch"] == "ALL_SSDCfree"]
        if not free: continue
        f = free[0]
        for s in stat:
            if s["cls"] == cls and s["ssdc"] == "SSDC":
                pairs.append(dict(cls=cls, pair=f"{s['arch']} vs ALL_SSDCfree", dJ_best=s["J_best"] - f["J_best"], dJ_median=s["J_median"] - f["J_median"], dJ_worst=s["J_worst"] - f["J_worst"],
                                  dhold_best=s["hold_best"] - f["hold_best"], dhold_median=s["hold_median"] - f["hold_median"], dhold_worst=s["hold_worst"] - f["hold_worst"],
                                  dhold_worstSSDC_minus_bestfree=s["hold_worst"] - f["hold_best"], n_feasible_SSDC=s["n_feasible"], n_feasible_free=f["n_feasible"]))
    V3.wcsv("K4_Statistical_Comparison.csv", stat + [dict(cls=p["cls"], arch=p["pair"], **{k: v for k, v in p.items() if k not in ("cls", "pair")}) for p in pairs])
    for p in pairs: print(p, flush=True)


# ---------------------------------------------------------------------- nonlinear scenarios
SCEN = [("V1_sag3_scr1.25", dict(scr=1.25, d=300, sag=(0.2, 0.3, 0.03))), ("V2_sag10_scr1.25", dict(scr=1.25, d=300, sag=(0.2, 0.3, 0.10))),
        ("V3_sag20_scr1.25", dict(scr=1.25, d=300, sag=(0.2, 0.3, 0.20))), ("V2b_sag10_scr2.0", dict(scr=2.0, d=300, sag=(0.2, 0.3, 0.10))),
        ("V3b_sag20_scr2.0", dict(scr=2.0, d=300, sag=(0.2, 0.3, 0.20))),
        ("V4_phase10_scr1.25", dict(scr=1.25, d=300, phase_jump=(0.2, 10.0))), ("V5_phase25_scr1.25", dict(scr=1.25, d=300, phase_jump=(0.2, 25.0))),
        ("V5b_phase25_scr2.0", dict(scr=2.0, d=300, phase_jump=(0.2, 25.0))),
        ("V6_scrstep_3to1.25", dict(scr_t=[0, 0.2, 0.2001, 3], scr_v=[3.0, 3.0, 1.25, 1.25], d=300)), ("V7_scrstep_1.25to3", dict(scr_t=[0, 0.2, 0.2001, 3], scr_v=[1.25, 1.25, 3.0, 3.0], d=300)),
        ("V8_scrramp_3to1.25", dict(scr_t=[0, 0.2, 0.7, 3], scr_v=[3.0, 3.0, 1.25, 1.25], d=300)), ("V9_scrramp_1.25to3", dict(scr_t=[0, 0.2, 0.7, 3], scr_v=[1.25, 1.25, 3.0, 3.0], d=300)),
        ("V10_rocof5_scr1.25", dict(scr=1.25, d=300, freq_ramp=(0.2, 0.3, 0.5))), ("V11_XR3_scr1.5_sag10", dict(scr=1.5, d=300, xr=3.0, sag=(0.2, 0.3, 0.10))),
        ("V12_XR30_scr1.3_sag10", dict(scr=1.3, d=350, xr=30.0, sag=(0.2, 0.3, 0.10))), ("V13_mcl0.8_mpll1.2_scr1.5_d400_sag10", dict(scr=1.5, d=400, m_cl=0.8, m_pll=1.2, sag=(0.2, 0.3, 0.10))),
        ("V14_mcl1.2_mpll0.8_scr2.5_d500_sag10", dict(scr=2.5, d=500, m_cl=1.2, m_pll=0.8, sag=(0.2, 0.3, 0.10))), ("V15_delay500_scr1.15_sag10", dict(scr=1.15, d=500, sag=(0.2, 0.3, 0.10))),
        ("V15b_delay100_scr1.25_sag10", dict(scr=1.25, d=100, sag=(0.2, 0.3, 0.10))), ("V16_vmeas+5pct_scr1.25", dict(scr=1.25, d=300, vmeas=(0.2, 0.05))),
        ("V17_scrstep_3to1.25_scrEst-20pct_Trep100ms", dict(scr_t=[0, 0.2, 0.2001, 3], scr_v=[3.0, 3.0, 1.25, 1.25], d=300, scr_err=-0.2, T_rep=0.1)),
        ("V18_idstep_scr1.25", dict(scr=1.25, d=300, dref=(0.2, 0.1))), ("V19_iqstep_scr1.25", dict(scr=1.25, d=300, qref=(0.2, -0.1))),
        ("V20_upf_scr1.2_d250_sag10", dict(scr=1.2, d=250, op="upf", sag=(0.2, 0.3, 0.10))), ("V21_xf1.15_scr1.8_sag10", dict(scr=1.8, d=250, xf_plant=1.15, sag=(0.2, 0.3, 0.10)))]
NOISE_SEEDS = [7, 11, 23]
T_SIM = 3.0


def run_spec(p, sc):
    sc = dict(sc); d = sc.pop("d"); kw = O4.params_to_kw(p)
    r = dict(design=kw["design"], g=kw["g"], pf=kw["pf"], Rv=kw["Rv"], pred=kw["pred"], Tp=kw["Tp"], K=kw["K"], phi=kw["phi"], fll=kw["fll"], Tdi=d * 1e-6, Td=1e-3)
    if p.get("sched"): r.update(sched=(p["K0"], p["K1"]), K=0.0, K_rate=20.0)
    r.update(sc); return r


def post_condition(sc):
    """(scr, delay, over) of the post-event operating condition for the linear check and the final-equilibrium reference"""
    sc = dict(sc); d = sc.pop("d"); scr = sc.pop("scr", None); scr = sc["scr_v"][-1] if "scr_v" in sc else scr
    over = {k: v for k, v in sc.items() if k in ("xr", "m_cl", "m_pll", "xf_plant", "op", "I_op", "V_ref", "scr_err")}
    return scr, d, over


def classify(t, P, uclip, tdiv, T):
    return V3.classify(t, P, uclip, tdiv, T)


def td_task(args):
    """one noise seed, a list of designs; simulated in chunks of 2 designs (50 runs) to bound memory (K_sim4 stores per-run event arrays)"""
    names, D, seed = args; rows = []; Z = {}
    for c0 in range(0, len(names), 2):
        rows_c, Z_c = _td_chunk(names[c0:c0 + 2], D, seed); rows += rows_c; Z.update(Z_c)
    if Z: np.savez_compressed(RESK + f"S4_td_timeseries_part{abs(hash(tuple(names))) % 1000}_{seed}.npz", **Z)     # written by the worker (large arrays are not returned through the pool)
    return rows, sorted(Z)


def _td_chunk(names, D, seed):
    runs, meta = [], []
    for n in names:
        for sn, sc in SCEN: runs.append(run_spec(D[n], sc)); meta.append((n, sn))
    o = K_sim4.simulate(runs, T_SIM, limits=True, stop_dw=0.2, persist=0.02, sigma_vq=0.002, sigma_dw=1e-3, seed=seed)
    t = o["t"]; UC = np.array(o["uclip_flag"]); rows = []; Z = {}
    for j, (n, sn) in enumerate(meta):
        P, u, I, Kt = o["P"][:, j], o["u"][:, j], o["i"][:, j], o["Kt"][:, j]
        cls = classify(t, P, UC[:, j], o["t_div"][j], T_SIM)
        sc = dict(SCEN)[sn]; scr, d, over = post_condition(sc)
        try:
            # physically consistent post-event operating point: the post-event network with the converter's ACTUAL current references
            # (pre-event dispatch, plus any reference step), not a re-dispatched voltage-support point
            c = mk(D[n], scr, d, **over); c.id0, c.iq0 = float(o["id0"][j]) + (sc.get("dref", (0, 0.0))[1]), float(o["iq0"][j]) + (sc.get("qref", (0, 0.0))[1])
            c.equilibrium(); c.linearise(); zmin = metrics(np.linalg.eigvals(c.pade_cl(5, 5)[0]))[1]; Peq = c.f(c.x0, c.u0)[2]["P"]
        except Exception: zmin, Peq = np.nan, np.nan
        rec = dict(design=n, scenario=sn, noise_seed=seed, outcome=cls, t_div=float(o["t_div"][j]), zeta_min_post=float(zmin),
                   peak_current=float(o["peak_current"][j]), frac_current_limit=float(o["frac_ilim"][j]), frac_u_clipped=float(o["frac_uclip"][j]), frac_voltage_limit=float(o["frac_vlim"][j]),
                   peak_u=float(np.nanmax(np.abs(u))), rms_u=float(np.sqrt(np.nanmean(u ** 2))), K_final=float(Kt[-1]))
        pre = (t > 0.1) & (t < 0.2); P0 = np.nanmean(P[pre]); after = t >= 0.2
        if cls != "diverged":
            Pf = np.nanmean(P[t >= T_SIM - 0.5]); dev = np.abs(P[after] - Pf); out = np.where(dev > 0.01)[0]
            rec.update(peak_dP=float(np.nanmax(np.abs(P[after] - P0))), settle_s=float(t[after][out[-1] + 1] - 0.2) if len(out) and out[-1] + 1 < after.sum() else (0.0 if not len(out) else np.nan),
                       IAE=float(np.nansum(dev) * (t[1] - t[0])), final_op_error=float(Pf - Peq) if np.isfinite(Peq) else np.nan,
                       current_limit_severity=float(np.nanmax(I) - 1.1) if o["frac_ilim"][j] > 0 else 0.0)
            # a run that settles at a DIFFERENT operating point (|P_final - P_eq| > 0.05 pu) has lost synchronism to a spurious equilibrium:
            # it is NOT counted as settled (rule added after the first K4.3 battery, where every slow-PLL class-R design did this on the 25 deg jump)
            if np.isfinite(Peq) and abs(Pf - Peq) > 0.05: rec["outcome"] = "wrong_equilibrium"
        rows.append(rec)
        if seed == NOISE_SEEDS[0]: Z[f"{n}|{sn}"] = np.vstack([t, P, u, I, Kt]).astype(np.float32)
    print(f"  chunk {names} seed {seed}: {sum(r['outcome'] != 'settled' for r in rows)} not settled of {len(rows)}", flush=True)
    return rows, Z


def part_td():
    B, _ = best_designs(); names = [k for k in B if not k.split("|")[-1].startswith(("P20", "P45"))]
    jobs = [(names[i::2], B, s) for s in NOISE_SEEDS for i in range(2)]
    import glob
    for f in glob.glob(RESK + "S4_td_timeseries_part*.npz"): os.remove(f)
    with Pool(2) as pool: res = pool.map(td_task, jobs, chunksize=1)
    rows = [r for rr, _ in res for r in rr]; Z = {}
    for f in sorted(glob.glob(RESK + "S4_td_timeseries_part*.npz")):
        with np.load(f) as z: Z.update({k: z[k] for k in z.files})
        os.remove(f)
    V3.wcsv("S4_td_runs.csv", rows); np.savez_compressed(RESK + "S4_td_timeseries.npz", **Z)
    for n in names:
        rr = [r for r in rows if r["design"] == n]; nd = sum(r["outcome"] != "settled" for r in rr)
        print(f"{n:30s} settled {len(rr) - nd}/{len(rr)}  fails: {[(r['scenario'], r['noise_seed'], r['outcome']) for r in rr if r['outcome'] != 'settled'][:6]}", flush=True)


def part_conv():
    B, _ = best_designs(); names = ["ALL_SSDCfree|R", "F_ALL+SSDC|R", "ALL_SSDCfree|P30", "F_ALL+SSDC|P30", "C_W_F5_g+all", "C_W_S3_all+SSDC_sat"]
    names = [n for n in names if n in B]; rows = []
    for sn in ("V3_sag20_scr1.25", "V6_scrstep_3to1.25", "V5_phase25_scr1.25"):
        sc = dict(SCEN)[sn]; runs = [run_spec(B[n], sc) for n in names]; ref = None
        for dt in (25e-6, 12.5e-6, 6.25e-6):
            o = K_sim4.simulate(runs, 1.5, dt=dt, limits=True, stop_dw=0.2, persist=0.02); t = o["t"]
            for j, n in enumerate(names):
                P = o["P"][:, j]; P0 = np.nanmean(P[(t > 0.1) & (t < 0.2)])
                rec = dict(design=n, scenario=sn, dt_us=dt * 1e6, alive=bool(o["alive"][j]), t_div=float(o["t_div"][j]), peak_dP=float(np.nanmax(np.abs(P[t >= 0.2] - P0))) if o["alive"][j] else np.nan,
                           P_end=float(P[-1]), max_abs_diff_vs_25us=(float(np.nanmax(np.abs(P - ref[j]))) if ref is not None else 0.0))
                rows.append(rec); print(rec, flush=True)
            if ref is None: ref = [o["P"][:, j].copy() for j in range(len(names))]
    V3.wcsv("S4_td_convergence.csv", rows)


if __name__ == "__main__":
    t0 = time.time(); part = sys.argv[1]
    {"holdout": part_holdout, "td": part_td, "conv": part_conv}[part](); print("wall", time.time() - t0)

"""
Stage 3 Tasks 2-4 on the Task-1 winners and the mandatory baselines (designs fixed by results/K/S3_opt_runs.json + S3_config.json).
  part 'holdout'   Task 3 linear hold-out (Pade-5, exact Newton re-check of each design's 8 worst cases, AP counts on 12 sampled cases)
  part 'td'        Tasks 2+3 time domain (K_sim3, exact delays, limits + anti-windup, noise), strict classification, 3 s horizon
  part 'lowgain'   Task 2 lower-gain / effort study around B4 (K scaling) and the saturation-aware winners
  part 'verify'    Task 4 exact roots + AP at all 30 training cases, Pade 3/5/7/9 convergence
  part 'cont'      Task 4 root continuation in g and in K (Pade-9, Hungarian matching on eigenvalues), exact spot checks
    python3 -I src/K_s3_validate.py <part> -> results/K/S3_<part>*.csv/json
"""
import os, sys, json, csv, time, itertools
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
from scipy.optimize import linear_sum_assignment
from K_s3_model import CutS3, screen
from K3_model import metrics
import K_s3_optimize as O

RESK = O.RESK
CFG = json.load(open(RESK + "S3_config.json")); H = CFG["holdout"]


def designs():
    D = {k: dict(v) for k, v in O.BASELINES.items()}
    runs = json.load(open(RESK + "S3_opt_runs.json"))
    for a in O.ARCH:
        rr = [r for r in runs if r["arch"] == a and r["budget"] == O.BUDGET]
        best = max(rr, key=lambda r: r["best_obj"]); D["W_" + a] = dict(best["best"])
    return D


TD_SET = ["B1_R_fullFF", "B2_Rff_g0.50", "B3_Rff_g0.75", "B4_Rff_g0.75+SSDC", "W_F1_g", "W_F5_g+all", "W_S1_g+SSDC", "W_S2_g+SSDC_sat",
          "W_S3_all+SSDC_sat", "W_F5P_g+all_perf", "W_S3P_all+SSDC_sat_perf", "W_S2P_g+SSDC_sat_perf", "W_F1P_g_perf"]


def mk(p, scr, d_us, **over):
    kw = O.params_to_kw(p); kw.update(over); Tdi = d_us * 1e-6
    Tp = Tdi if kw["pred"] else None
    if "Tp_err" in kw: e = kw.pop("Tp_err"); Tp = Tdi * (1 + e) if kw["pred"] else None
    return CutS3(scr, Tdi=Tdi, Tp=Tp, **kw)


def holdout_cases():
    C = []
    for s in H["SCR"]:
        for d in H["delay_us"]: C.append(("H1_scr_delay", s, d, {}))
    for s, d in itertools.product([1.3, 1.8, 2.5], [250, 400]):
        for mc, mp, xp in itertools.product(H["m_cl"], H["m_pll"], H["xf_plant"]): C.append(("H2_param_uncert", s, d, dict(m_cl=mc, m_pll=mp, xf_plant=xp)))
        for xr in H["XR"]: C.append(("H3_XR", s, d, dict(xr=float(xr))))
        for io in (0.3, 0.6): C.append(("H4_op", s, d, dict(I_op=io)))
        for vr in H["V_ref"]: C.append(("H4_op", s, d, dict(V_ref=vr)))
        C.append(("H4_op", s, d, dict(op="upf")))
        for td in H["ssdc_delay_ms"]: C.append(("H5_ssdc_delay", s, d, dict(Td=td * 1e-3)))
        for e in H["predictor_delay_error"]: C.append(("H5_pred_err", s, d, dict(Tp_err=e)))
    return C


def holdout_task(name):
    p = designs()[name]; rows = []
    for g, s, d, over in holdout_cases():
        try:
            c = mk(p, s, d, **over); c.linearise(); m, z = screen(c)
            rows.append(dict(design=name, group=g, SCR=s, delay_us=d, over=json.dumps(over), valid=True, max_re=m, zeta=z, limits_inactive=c.limits["inactive"]))
        except Exception as e:
            rows.append(dict(design=name, group=g, SCR=s, delay_us=d, over=json.dumps(over), valid=False, error=str(e)[:60]))
    ok = [r for r in rows if r["valid"]]; worst = sorted(ok, key=lambda r: r["zeta"])[:8]
    rng = np.random.default_rng(5); samp = [ok[i] for i in rng.choice(len(ok), min(12, len(ok)), replace=False)]
    ex = []
    for r in worst + samp:
        c = mk(p, r["SCR"], r["delay_us"], **json.loads(r["over"])); c.linearise()
        lam = np.linalg.eigvals(c.pade_cl(7, 7)[0]); roots = c.exact_roots([l for l in lam if abs(l) < 2 * np.pi * 1500 and l.imag >= -1e-9])
        rr = np.array([s for s, _ in roots]); rr = np.concatenate([rr, np.conj(rr[np.abs(rr.imag) > 1e-6])])
        me, ze = metrics(rr); nap = c.rhp_count()[0] if r in samp else None
        ex.append(dict(design=name, group=r["group"], SCR=r["SCR"], delay_us=r["delay_us"], over=r["over"], pade5_max_re=r["max_re"], pade5_zeta=r["zeta"],
                       exact_max_re=me, exact_zeta=ze, exact_rhp=int(np.sum(rr.real > 0)), ap_rhp=nap,
                       consistent=(nap is None or (nap == int(np.sum(rr.real > 0)) and (nap == 0) == (me < 0)))))
    return rows, ex


def part_holdout():
    names = list(designs())
    with Pool(2) as pool: res = pool.map(holdout_task, names, chunksize=1)
    rows = [r for x, _ in res for r in x]; ex = [r for _, x in res for r in x]
    wcsv("S3_holdout_linear.csv", rows); wcsv("S3_holdout_exactcheck.csv", ex)
    S = {}
    for n in names:
        rr = [r for r in rows if r["design"] == n]; ok = [r for r in rr if r["valid"]]
        S[n] = dict(n=len(rr), valid=len(ok), stable=sum(r["max_re"] < 0 for r in ok), min_zeta=min(r["zeta"] for r in ok),
                    p10_zeta=float(np.percentile([r["zeta"] for r in ok], 10)), limits_violated=sum(not r["limits_inactive"] for r in ok),
                    by_group={g: dict(n=sum(r["group"] == g for r in ok), stable=sum(r["max_re"] < 0 for r in ok if r["group"] == g),
                                      min_zeta=min([r["zeta"] for r in ok if r["group"] == g] or [np.nan])) for g in sorted({r["group"] for r in rr})},
                    exact_consistent=sum(r["consistent"] for r in ex if r["design"] == n), exact_checked=sum(r["design"] == n for r in ex),
                    max_pade5_exact_diff=max(abs(r["pade5_max_re"] - r["exact_max_re"]) for r in ex if r["design"] == n))
    json.dump(S, open(RESK + "S3_holdout_summary.json", "w"), indent=1, default=float); print(json.dumps({k: {kk: v[kk] for kk in ("valid", "stable", "min_zeta")} for k, v in S.items()}, indent=1))


# ---------------------------------------------------------------------------------------------- time domain
def classify(t, P, u_clip, tdiv, T):
    if np.isfinite(tdiv): return "diverged"
    m1 = (t >= T - 1.5) & (t < T - 0.75); m2 = t >= T - 0.75; Pf = np.nanmean(P[m2])
    A1 = np.nanmax(np.abs(P[m1] - Pf)); A2 = np.nanmax(np.abs(P[m2] - Pf)); ptp = np.nanmax(P[t >= T - 0.5]) - np.nanmin(P[t >= T - 0.5])
    if np.any(u_clip[t >= T - 1.0]): return "clipped_at_end"
    if ptp > 0.01: return "sustained_oscillation"
    if A2 > 1.05 * A1 and A2 > 0.003: return "growing"
    return "settled"


TESTS = [("L1_sag3", dict(sag=(0.2, 0.3, 0.03))), ("L2_sag10", dict(sag=(0.2, 0.3, 0.10))), ("L3_sag20", dict(sag=(0.2, 0.35, 0.20))),
         ("L4_phase10", dict(phase_jump=(0.2, 10.0))), ("L8_idstep", dict(dref=(0.2, 0.05)))]


def part_td(names=None, tag="S3_td", T=3.0, sigma_vq=0.002, sigma_dw=1e-3, extra=None):
    D = designs(); names = names or TD_SET; runs, meta = [], []
    for n in names:
        p = D[n]; kw = O.params_to_kw(p)
        for d in (300, 400):
            base = dict(design=kw["design"], g=kw["g"], pf=kw["pf"], Rv=kw["Rv"], pred=kw["pred"], Tp=(d * 1e-6 if kw["pred"] else None),
                        K=kw["K"], phi=kw["phi"], fll=kw["fll"], Tdi=d * 1e-6, Td=1e-3)
            for scr in (1.25, 2.0):
                for tn, ev in TESTS:
                    r = dict(base, scr=scr, **ev); runs.append(r); meta.append((n, d, scr, tn))
            for tn, tr in (("L5_scr_3.0_to_1.25", ([0, 0.2, 0.2 + 1e-6, 99], [3.0, 3.0, 1.25, 1.25])), ("L6_scr_1.25_to_3.0", ([0, 0.2, 0.2 + 1e-6, 99], [1.25, 1.25, 3.0, 3.0])),
                           ("L7_ramp_3.0_to_1.25", ([0, 0.2, 0.7, 99], [3.0, 3.0, 1.25, 1.25]))):
                r = dict(base, scr_t=tr[0], scr_v=tr[1]); runs.append(r); meta.append((n, d, None, tn))
            for (tn, ov) in (extra or []):
                r = dict(base, scr=1.6, sag=(0.2, 0.3, 0.10), **ov); runs.append(r); meta.append((n, d, 1.6, tn))
    from K_sim3 import simulate
    o = simulate(runs, T, limits=True, stop_dw=0.2, persist=0.02, sigma_vq=sigma_vq, sigma_dw=sigma_dw, seed=7)
    t = o["t"]; UC = np.array(o["uclip_flag"]); rows = []
    for j, (n, d, scr, tn) in enumerate(meta):
        P = o["P"][:, j]; cls = classify(t, P, UC[:, j], o["t_div"][j], T)
        rec = dict(design=n, delay_us=d, SCR=scr, test=tn, outcome=cls, t_div=(float(o["t_div"][j]) if cls == "diverged" else None),
                   peak_current=float(o["peak_current"][j]), frac_current_limit=float(o["frac_ilim"][j]), frac_voltage_limit=float(o["frac_vlim"][j]),
                   frac_u_clipped=float(o["frac_uclip"][j]), peak_u=float(np.nanmax(np.abs(o["u"][:, j]))), rms_u=float(np.sqrt(np.nanmean(o["u"][:, j] ** 2))))
        if cls != "diverged":
            Pf = np.nanmean(P[t >= T - 0.5]); P0 = np.nanmean(P[(t > 0.1) & (t < 0.2)]); dP = np.abs(P - P0); after = t >= 0.2
            rec.update(peak_dP=float(np.nanmax(dP[after])), IAE=float(np.nansum(np.abs(P[after] - Pf)) * (t[1] - t[0])))
            idx = np.where((np.abs(P - Pf) > 0.01) & after)[0]; rec["recovery_s"] = float(t[idx[-1]] - 0.2) if len(idx) else 0.0
        rows.append(rec)
    wcsv(tag + "_runs.csv", rows)
    keep = {f"{n}|{d}|{scr}|{tn}": np.stack([t, o["P"][:, j], o["u"][:, j], o["i"][:, j]]) for j, (n, d, scr, tn) in enumerate(meta)
            if tn in ("L5_scr_3.0_to_1.25", "L2_sag10") and d == 300}
    np.savez_compressed(RESK + tag + "_timeseries.npz", **keep)
    print(tag, len(rows), "runs")


HOLD_TD = [("HT1_scr1.15_d500", dict(scr=1.15, d=500)), ("HT2_scr1.5_d400_mcl0.8_mpll1.2", dict(scr=1.5, d=400, m_cl=0.8, m_pll=1.2)),
           ("HT3_scr1.8_d250_xf1.15", dict(scr=1.8, d=250, xf_plant=1.15)), ("HT4_scr4.0_d400_XR3", dict(scr=4.0, d=400, xr=3.0)),
           ("HT5_scr1.3_d350_XR30", dict(scr=1.3, d=350, xr=30.0)), ("HT6_scr1.3_d400_Iop0.6", dict(scr=1.3, d=400, I_op=0.6)),
           ("HT7_scr1.5_d250_Vref1.05", dict(scr=1.5, d=250, V_ref=1.05)), ("HT8_scr2.5_d500_mcl1.2_mpll0.8_xf0.85", dict(scr=2.5, d=500, m_cl=1.2, m_pll=0.8, xf_plant=0.85)),
           ("HT9_scr1.2_d250_upf", dict(scr=1.2, d=250, op="upf")), ("HT10_scr1.5_d400_Td2ms", dict(scr=1.5, d=400, Td=2e-3)),
           ("HT11_scr1.5_d400_Tperr+30", dict(scr=1.5, d=400, Tp_err=0.3)), ("HT12_scr1.15_d400_mpll0.8", dict(scr=1.15, d=400, m_pll=0.8))]


def part_tdh(names=None):
    """Task 3 time-domain hold-out: 12 independently chosen conditions x {10 % sag, 10 deg phase jump} with stronger noise (sigma_vq 0.005)."""
    D = designs(); names = names or TD_SET; runs, meta = [], []
    for n in names:
        kw = O.params_to_kw(D[n])
        for hn, h in HOLD_TD:
            h = dict(h); d = h.pop("d"); scr = h.pop("scr"); Tp = d * 1e-6 * (1 + h.pop("Tp_err", 0.0)) if kw["pred"] else None
            base = dict(design=kw["design"], g=kw["g"], pf=kw["pf"], Rv=kw["Rv"], pred=kw["pred"], Tp=Tp, K=kw["K"], phi=kw["phi"], fll=kw["fll"],
                        Tdi=d * 1e-6, Td=h.pop("Td", 1e-3), scr=scr, **h)
            for tn, ev in (("sag10", dict(sag=(0.2, 0.3, 0.10))), ("phase10", dict(phase_jump=(0.2, 10.0)))):
                runs.append(dict(base, **ev)); meta.append((n, hn, tn))
    from K_sim3 import simulate
    T = 3.0; o = simulate(runs, T, limits=True, stop_dw=0.2, persist=0.02, sigma_vq=0.005, sigma_dw=1e-3, seed=11)
    t = o["t"]; UC = np.array(o["uclip_flag"]); rows = []
    for j, (n, hn, tn) in enumerate(meta):
        P = o["P"][:, j]; cls = classify(t, P, UC[:, j], o["t_div"][j], T)
        rec = dict(design=n, holdout=hn, test=tn, outcome=cls, peak_current=float(o["peak_current"][j]), frac_u_clipped=float(o["frac_uclip"][j]),
                   frac_current_limit=float(o["frac_ilim"][j]), peak_u=float(np.nanmax(np.abs(o["u"][:, j]))))
        if cls != "diverged":
            Pf = np.nanmean(P[t >= T - 0.5]); P0 = np.nanmean(P[(t > 0.1) & (t < 0.2)]); after = t >= 0.2
            rec.update(peak_dP=float(np.nanmax(np.abs(P[after] - P0))), IAE=float(np.nansum(np.abs(P[after] - Pf)) * (t[1] - t[0])))
        rows.append(rec)
    wcsv("S3_td_holdout_runs.csv", rows); print("tdh", len(rows))


def part_lowgain():
    p0 = O.BASELINES["B4_Rff_g0.75+SSDC"]; rows = []
    for K in (0.0, 0.5, 1.0, 1.5, 2.0, 2.7):
        p = dict(p0, K=K); obj, info = O.evaluate(p, effort=True); rows.append(dict(design="B4_Kscaled", K=K, phi=p["phi"], **info))
    wcsv("S3_lowgain_linear.csv", rows)
    D = designs(); names = []
    for K in (1.0, 2.0, 2.7):
        D[f"B4_K{K}"] = dict(p0, K=K); names.append(f"B4_K{K}")
    global designs_cache
    _d = designs
    def designs_patched(): return D
    globals()["designs"] = designs_patched
    part_td(names=names + ["B3_Rff_g0.75"], tag="S3_lowgain_td")
    globals()["designs"] = _d
    print(json.dumps(rows, indent=1, default=float))


def part_verify():
    D = designs(); names = ["B1_R_fullFF", "B2_Rff_g0.50", "B3_Rff_g0.75", "B4_Rff_g0.75+SSDC"] + [n for n in D if n.startswith("W_")]
    with Pool(2) as pool: res = pool.map(verify_task, names, chunksize=1)
    rows = [r for x in res for r in x]; wcsv("S3_verify_exact.csv", rows)
    S = {n: dict(cases=sum(r["design"] == n for r in rows), ap_consistent=sum(r["consistent"] for r in rows if r["design"] == n),
                 max_dmaxre={k: max(abs(r[f"pade{k}_max_re"] - r["exact_max_re"]) for r in rows if r["design"] == n) for k in (3, 5, 7, 9)},
                 stable_exact=sum(r["exact_max_re"] < 0 for r in rows if r["design"] == n), J_exact=min(r["exact_zeta"] for r in rows if r["design"] == n)) for n in names}
    json.dump(S, open(RESK + "S3_verify_summary.json", "w"), indent=1, default=float); print(json.dumps(S, indent=1, default=float)[:3000])


def verify_task(n):
    p = designs()[n]; rows = []
    for scr in O.SCRS:
        for d in O.DELAYS:
            c = mk(p, scr, d); c.linearise(); rec = dict(design=n, SCR=scr, delay_us=d)
            seeds = []
            for k in (3, 5, 7, 9):
                lam = np.linalg.eigvals(c.pade_cl(k, k)[0]); rec[f"pade{k}_max_re"], rec[f"pade{k}_zeta"] = metrics(lam)
                seeds += [l for l in lam if abs(l) < 2 * np.pi * 1500 and l.imag >= -1e-9]
            rr = np.array([s for s, _ in c.exact_roots(seeds)]); rr = np.concatenate([rr, np.conj(rr[np.abs(rr.imag) > 1e-6])])
            rec["exact_max_re"], rec["exact_zeta"] = metrics(rr); rec["exact_rhp"] = int(np.sum(rr.real > 0)); rec["ap_rhp"] = c.rhp_count()[0]
            rec["consistent"] = rec["ap_rhp"] == rec["exact_rhp"] and (rec["ap_rhp"] == 0) == (rec["exact_max_re"] < 0)
            rows.append(rec)
    return rows


# ---------------------------------------------------------------------------------------------- continuation
def track(param_list, build, n=9):
    """Continuation of all in-band roots along a parameter path (Pade-n), Hungarian matching on |d lambda|; returns roots[step, family]."""
    seq = []
    for v in param_list:
        c = build(v); c.linearise(); lam = np.linalg.eigvals(c.pade_cl(n, n)[0]); seq.append(lam)
    m = len(seq[0]); fam = np.full((len(seq), m), np.nan + 0j); fam[0] = seq[0]; maxjump = np.zeros(len(seq))
    for k in range(1, len(seq)):
        cost = np.abs(fam[k - 1][:, None] - seq[k][None, :]); r, cidx = linear_sum_assignment(cost); fam[k, r] = seq[k][cidx]
        maxjump[k] = float(np.max(cost[r, cidx][np.abs(fam[k - 1][r]) < 2 * np.pi * 400]))
    return fam, maxjump


def part_cont():
    D = designs(); out = {}
    paths = []
    for scr in (1.25, 2.0):
        paths.append((f"g_path|B3|{scr}|300", np.linspace(1.0, 0.3, 141), lambda v, scr=scr: mk(dict(D["B3_Rff_g0.75"], g=v), scr, 300)))
        paths.append((f"K_path|B4|{scr}|300", np.linspace(0.0, 2.7, 109), lambda v, scr=scr: mk(dict(D["B4_Rff_g0.75+SSDC"], K=v), scr, 300)))
        for w in ("W_S2_g+SSDC_sat", "W_S3_all+SSDC_sat"):
            Kw = D[w]["K"]; paths.append((f"K_path|{w}|{scr}|300", np.linspace(0.0, Kw, 81), lambda v, scr=scr, w=w: mk(dict(D[w], K=v), scr, 300)))
    for name, vals, build in paths:
        fam, jumps = track(vals, build)
        inb = [j for j in range(fam.shape[1]) if np.nanmax(np.abs(fam[:, j])) < 2 * np.pi * 400 and np.nanmax(fam[:, j].imag) > 1e-6]
        z = np.full((len(vals), fam.shape[1]), np.nan)
        for j in inb: z[:, j] = -fam[:, j].real / np.abs(fam[:, j])
        least = [int(inb[np.nanargmin(z[k, inb])]) for k in range(len(vals))]
        switches = [dict(step=k, value=float(vals[k]), from_family=least[k - 1], to_family=least[k],
                         f_from=float(abs(fam[k, least[k - 1]].imag) / 2 / np.pi), f_to=float(abs(fam[k, least[k]].imag) / 2 / np.pi))
                    for k in range(1, len(vals)) if least[k] != least[k - 1]]
        fams = {}
        for j in sorted(set(least)):
            fams[str(j)] = dict(start_f_Hz=float(abs(fam[0, j].imag) / 2 / np.pi), start_zeta=float(z[0, j]), end_f_Hz=float(abs(fam[-1, j].imag) / 2 / np.pi),
                                end_zeta=float(z[-1, j]), min_zeta=float(np.nanmin(z[:, j])))
        # exact spot checks of the least-damped root at 5 points along the path
        spots = []
        for k in np.linspace(0, len(vals) - 1, 5).astype(int):
            c = build(vals[k]); c.linearise(); s, ok = c.newton(fam[k, least[k]])
            spots.append(dict(value=float(vals[k]), pade9=[float(fam[k, least[k]].real), float(fam[k, least[k]].imag)], exact=[float(s.real), float(s.imag)], converged=bool(ok)))
        out[name] = dict(values=[float(v) for v in vals], max_step_jump=float(np.max(jumps)), least_damped_family_switches=switches, families=fams, exact_spots=spots,
                         zeta_least=[float(np.nanmin(z[k, inb])) for k in range(len(vals))], f_least=[float(abs(fam[k, least[k]].imag) / 2 / np.pi) for k in range(len(vals))],
                         family_traces={str(j): dict(f=[float(abs(x.imag) / 2 / np.pi) for x in fam[:, j]], zeta=[float(v) for v in z[:, j]]) for j in sorted(set(least))})
        print(name, "switches", len(switches), "families", fams)
    json.dump(out, open(RESK + "S3_continuation.json", "w"), indent=1)


def wcsv(fn, rows):
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(RESK + fn, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    t0 = time.time(); part = sys.argv[1]
    dict(holdout=part_holdout, td=part_td, tdh=part_tdh, lowgain=part_lowgain, verify=part_verify, cont=part_cont)[part]()
    print(part, "wall", round(time.time() - t0, 1))

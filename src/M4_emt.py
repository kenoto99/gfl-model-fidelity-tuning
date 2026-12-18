"""M4B switching-EMT validation (protocol block M4B_EMT and M4B_tolerances_redeclared; amendment M0_Change_Log 'replicated switching runs').
Models: switching EMT M_emt (= L2_emt + PLL notch/lead options; independent abc implementation) vs averaged dq K_simM with T_di = 1.5 Ts.
Comparison quantity: cycle-averaged (20 ms) active power in both models (EMT: one-cycle DFT fundamental P1; dq: 20 ms block mean of P).
Every switching case is run as an ensemble of 4 replicas that differ only by a rounding-level perturbation of the feed-forward gain
(g x (1 + k 1e-15), k = 0..3) - this exposes the switching-pattern realisation spread found in M0 (rms 0.012 pu in cycle-averaged P);
metrics are compared on the ensemble mean, and the replica spread is reported.
  python3 -I src/M4_emt.py main   -> results/M/M4_EMT_Comparison.csv, M4_EMT_boundary.csv, M4_EMT_ensemble_raw.csv, M4_emt_timeseries.npz
  python3 -I src/M4_emt.py sens   -> results/M/M4_EMT_sensitivity.csv (dt = Ts/200; Ts = 100 us)"""
import os, sys, json, csv, time
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
import M_emt, K_simM, M_opt as M
from K4_6_numerics import matrix_pencil
from K_s3_validate import classify

RM = M.RESM; TE, T = 1.2, 2.4; TE_DQ, T_DQ = 0.2, 1.4; NREP = 4
SCEN = {"sag10": (1.25, ("sag", 0.10, 0.10), dict(scr=1.25, sag=(0.2, 0.3, 0.10))), "sag20": (1.25, ("sag", 0.20, 0.10), dict(scr=1.25, sag=(0.2, 0.3, 0.20))),
        "phase10": (1.25, ("phase", 10.0), dict(scr=1.25, phase_jump=(0.2, 10.0))),
        "scr3to1.25": (3.0, ("scr", 1.25), dict(scr_t=[0, 0.2, 0.2001, 3], scr_v=[3.0, 3.0, 1.25, 1.25])), "scr3to1.1": (3.0, ("scr", 1.1), dict(scr_t=[0, 0.2, 0.2001, 3], scr_v=[3.0, 3.0, 1.1, 1.1]))}
BOUND = [1.3, 1.2, 1.1, 1.05, 1.0]


def designs():
    D = json.load(open(RM + "M4_designs.json")); P = json.load(open(RM + "M_primary_endpoint.json")); s = P["strongest_SF"]
    pick = {"SSDC_F|EXP": next(k for k in D if k.startswith("SSDC_F|EXP|rank1|")), f"{s}|EXP": next(k for k in D if k.startswith(f"{s}|EXP|rank1|")),
            "SF_ALL|BASE": next(k for k in D if k.startswith("SF_ALL|BASE|rank1|")), "SSDC_F|BASE": next(k for k in D if k.startswith("SSDC_F|BASE|rank1|"))}
    out = {lab: D[k] for lab, k in pick.items()}; out["SSDC_F|EXP|K0"] = dict(D[pick["SSDC_F|EXP"]], K=0.0); return out


def kw_of(p, scr):
    kw = M.params_to_kw(p, scr); r = dict(design=kw["design"], g=kw["g"], pf=kw["pf"], Rv=kw["Rv"], pred=kw["pred"], Tp=kw["Tp"], K=kw["K"], phi=kw["phi"], fll=kw["fll"], Td=1e-3)
    for k in ("plead", "notch"):
        if kw.get(k): r[k] = kw[k]
    return r


def cases(D):
    C = []
    for lab, p in D.items():
        for sn, (s0, ev, dq) in SCEN.items(): C.append((lab, sn, s0, ev, dq))
        for sf in BOUND: C.append((lab, f"bnd{sf}", 3.0, ("scr", sf), dict(scr_t=[0, 0.2, 0.2001, 3], scr_v=[3.0, 3.0, sf, sf])))
    return C


def cyc_dq(t, P):
    nb = int(round(0.02 / (t[1] - t[0]))); n = len(P) // nb; Pb = np.nanmean(P[:n * nb].reshape(n, nb), 1); tb = (np.arange(n) + 1) * 0.02 + t[0]; return tb, Pb


def lost_dq(t, P, uc, tdiv, Peq):
    c = classify(t, P, uc, tdiv, T_DQ)
    if c != "diverged" and np.isfinite(Peq) and abs(np.nanmean(P[t >= T_DQ - 0.3]) - Peq) > 0.05: c = "wrong_equilibrium"
    return c


def lost_emt(t50, P1, alive, Pref):
    if not alive: return "diverged"
    fin = P1[t50 >= T - 0.3]
    if not np.all(np.isfinite(fin)): return "diverged"
    if abs(np.mean(fin) - Pref) > 0.05: return "wrong_equilibrium"
    if np.ptp(P1[t50 >= T - 0.4]) > 0.05: return "sustained_oscillation"
    return "settled"


def metrics_cyc(tt, Pc, te, mode=True, t_clear=0.0):
    pre = (tt > te - 0.2) & (tt <= te); aft = (tt > te) & (tt <= te + 1.2); P0 = float(np.mean(Pc[pre]))
    r = dict(P_pre=P0, peak_dP=float(np.max(np.abs(Pc[aft] - P0))) if aft.any() else np.nan)
    if mode:
        seg = (tt > te + t_clear + 0.04) & (tt <= te + 0.8)
        try: mp = matrix_pencil(Pc[seg], 0.02); r.update(mode_f=mp["f_Hz"], mode_zeta=mp["zeta"])
        except Exception: r.update(mode_f=np.nan, mode_zeta=np.nan)
    return r


def run_emt(C, D, Ts=200e-6, nsub=100):
    runs, meta = [], []
    for ci, (lab, sn, s0, ev, dq) in enumerate(C):
        for k in range(NREP):
            r = dict(kw_of(D[lab], s0), scr=s0, event=ev); r["g"] = r["g"] * (1 + k * 1e-15); runs.append(r); meta.append((ci, k))
    o = M_emt.simulate(runs, T=T, Ts=Ts, nsub=nsub, t_event=TE, switching=True); return o, meta


def run_dq(C, D, Ts=200e-6):
    runs = []
    for lab, sn, s0, ev, dq in C:
        r = dict(kw_of(D[lab], s0), Tdi=1.5 * Ts); r.update(dq); runs.append(r)
    return K_simM.simulate(runs, T_DQ, limits=True, stop_dw=0.2, persist=0.02)


def emt_chunk(args):
    C, D, Ts, nsub = args; t0 = time.time(); o, meta = run_emt(C, D, Ts, nsub); print(f"  EMT chunk {len(C)} cases x {NREP} replicas, Ts {Ts*1e6:.0f} us, nsub {nsub}: {time.time()-t0:.0f}s", flush=True)
    return dict(t50=o["t50"], P1=o["P1"], Q1=o["Q1"], alive=o["alive"], frac_vlim=o["frac_vlim"], frac_ilim=o["frac_ilim"], frac_clip=o["frac_clip"], peak_current=o["peak_current"]), meta


def compare(C, D, Ts=200e-6, nsub=100, label="main"):
    half = len(C) // 2; chunks = [C[:half], C[half:]]
    with Pool(2) as pool: res = pool.map(emt_chunk, [(ch, D, Ts, nsub) for ch in chunks])
    od = run_dq(C, D, Ts); tq = od["t"]; UC = np.array(od["uclip_flag"])
    rows, raw, TS = [], [], {}
    for ci, (lab, sn, s0, ev, dq) in enumerate(C):
        h = 0 if ci < half else 1; o, meta = res[h]; cj = ci if h == 0 else ci - half
        cols = [m for m, (c_, k) in enumerate(meta) if c_ == cj]
        # dq
        P = od["P"][:, ci]; tb, Pb = cyc_dq(tq, P); Peq_pre = float(np.nanmean(P[(tq > 0.1) & (tq < 0.2)]))
        sf = (dq.get("scr_v") or [dq.get("scr")])[-1]
        try:
            c = M.CutM(sf, Tdi=1.5 * Ts, **M.params_to_kw(D[lab], sf)); c.id0, c.iq0 = float(od["id0"][ci]), float(od["iq0"][ci]); c.equilibrium(); Peq = c.f(c.x0, c.u0)[2]["P"]
        except Exception: Peq = np.nan
        cls_dq = lost_dq(tq, P, UC[:, ci], od["t_div"][ci], Peq if "sag" not in sn and "phase" not in sn else Peq_pre)
        tcl = ev[2] if ev[0] == "sag" else 0.0
        mdq = metrics_cyc(tb, Pb, TE_DQ, t_clear=tcl) if cls_dq not in ("diverged",) else dict(P_pre=Peq_pre, peak_dP=np.nan, mode_f=np.nan, mode_zeta=np.nan)
        # EMT replicas
        reps = []
        for m in cols:
            t50 = o["t50"]; P1 = o["P1"][:, m]; Pref = Peq if np.isfinite(Peq) and ("scr" in sn or "bnd" in sn) else float(np.mean(P1[(t50 > TE - 0.2) & (t50 <= TE)]))
            ce = lost_emt(t50, P1, bool(o["alive"][m]), Pref); me = metrics_cyc(t50, P1, TE, t_clear=tcl) if ce != "diverged" else dict(P_pre=np.nan, peak_dP=np.nan, mode_f=np.nan, mode_zeta=np.nan)
            Q1pre = float(np.mean(o["Q1"][(t50 > TE - 0.2) & (t50 <= TE), m]))
            reps.append(dict(cls=ce, Q_pre=Q1pre, ipk=float(o["peak_current"][m]), clip=float(o["frac_clip"][m]), **me))
            raw.append(dict(case=f"{lab}|{sn}", replica=len(reps) - 1, cls=ce, **{k: v for k, v in me.items()}, Q_pre=Q1pre))
        cls_e = [r["cls"] for r in reps]; ok_e = [c_ == "settled" for c_ in cls_e]
        def em(k): v = [r[k] for r in reps if np.isfinite(r.get(k, np.nan))]; return (float(np.mean(v)), float(np.std(v))) if v else (np.nan, np.nan)
        Qdq = float(np.nanmean(od["Q"][(tq > 0.1) & (tq < 0.2), ci]))
        rec = dict(set=label, design=lab, scenario=sn, Ts_us=Ts * 1e6, nsub=nsub, dq_class=cls_dq, emt_classes=";".join(cls_e), emt_settled_replicas=int(sum(ok_e)),
                   class_agree=bool((cls_dq == "settled") == all(ok_e) and (all(ok_e) or not any(ok_e))),
                   P_pre_dq=mdq["P_pre"], P_pre_emt=em("P_pre")[0], Q_pre_dq=Qdq, Q_pre_emt=em("Q_pre")[0],
                   peak_dP_dq=mdq["peak_dP"], peak_dP_emt_mean=em("peak_dP")[0], peak_dP_emt_sd=em("peak_dP")[1],
                   mode_f_dq=mdq.get("mode_f", np.nan), mode_f_emt=em("mode_f")[0], mode_zeta_dq=mdq.get("mode_zeta", np.nan), mode_zeta_emt=em("mode_zeta")[0],
                   emt_clip_frac=em("clip")[0], emt_peak_current=em("ipk")[0])
        rec["pass_eq"] = bool(abs(rec["P_pre_dq"] - rec["P_pre_emt"]) <= 0.02 and abs(rec["Q_pre_dq"] - rec["Q_pre_emt"]) <= 0.03) if np.isfinite(rec["P_pre_emt"]) else False
        if cls_dq == "settled" and all(ok_e):
            rec["pass_peak"] = bool(abs(rec["peak_dP_dq"] - rec["peak_dP_emt_mean"]) <= max(0.2 * rec["peak_dP_dq"], 0.02))
            if rec["peak_dP_dq"] >= 0.02 and np.isfinite(rec["mode_f_dq"]) and np.isfinite(rec["mode_f_emt"]) and rec["mode_f_dq"] < 20 and rec["mode_f_emt"] < 20:
                rec["pass_mode"] = bool(abs(rec["mode_f_dq"] - rec["mode_f_emt"]) <= max(0.15 * rec["mode_f_dq"], 1.0) and abs(rec["mode_zeta_dq"] - rec["mode_zeta_emt"]) <= 0.10)
        rows.append(rec); print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in rec.items() if k not in ("set",)}, flush=True)
        TS[f"{lab}|{sn}|dq"] = np.vstack([tb - TE_DQ, Pb]).astype(np.float32)
        TS[f"{lab}|{sn}|emt"] = np.vstack([o["t50"] - TE] + [o["P1"][:, m] for m in cols]).astype(np.float32)
    return rows, raw, TS


def wcsv(fn, rows):
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(RM + fn, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(rows)


def main():
    D = designs(); json.dump(D, open(RM + "M4_emt_designs.json", "w"), indent=1, default=float)
    rows, raw, TS = compare(cases(D), D)
    wcsv("M4_EMT_Comparison.csv", [r for r in rows if not r["scenario"].startswith("bnd")]); wcsv("M4_EMT_boundary_cases.csv", [r for r in rows if r["scenario"].startswith("bnd")])
    wcsv("M4_EMT_ensemble_raw.csv", raw); np.savez_compressed(RM + "M4_emt_timeseries.npz", **TS)
    # boundary: lowest final SCR that settles (SCR grid incl. the scr3to1.25 / scr3to1.1 scenarios)
    b = []
    for lab in D:
        rr = {float(r["scenario"][3:]): r for r in rows if r["design"] == lab and r["scenario"].startswith("bnd")}
        ok_dq = [s for s, r in rr.items() if r["dq_class"] == "settled"]; ok_e = [s for s, r in rr.items() if r["emt_settled_replicas"] == NREP]
        b.append(dict(design=lab, lowest_settled_SCR_dq=min(ok_dq) if ok_dq else None, lowest_settled_SCR_emt_all_replicas=min(ok_e) if ok_e else None,
                      boundary_agree=(min(ok_dq) if ok_dq else None) == (min(ok_e) if ok_e else None),
                      detail=";".join(f"{s}:{rr[s]['dq_class']}/{rr[s]['emt_settled_replicas']}of{NREP}" for s in sorted(rr))))
    wcsv("M4_EMT_boundary.csv", b)
    # SSDC effect
    eff = []
    for sn in SCEN:
        a = next(r for r in rows if r["design"] == "SSDC_F|EXP" and r["scenario"] == sn); z = next(r for r in rows if r["design"] == "SSDC_F|EXP|K0" and r["scenario"] == sn)
        ed = a["peak_dP_dq"] - z["peak_dP_dq"]; ee = a["peak_dP_emt_mean"] - z["peak_dP_emt_mean"]
        eff.append(dict(scenario=sn, effect_dq=ed, effect_emt_mean=ee, emt_sd_pooled=float(np.hypot(a["peak_dP_emt_sd"], z["peak_dP_emt_sd"])),
                        pass_effect=bool((abs(ed) < 0.005 or np.sign(ed) == np.sign(ee)) and abs(ed - ee) <= 0.01) if np.isfinite(ed) and np.isfinite(ee) else None,
                        classes_K=f"{a['dq_class']}/{a['emt_settled_replicas']}", classes_K0=f"{z['dq_class']}/{z['emt_settled_replicas']}"))
    wcsv("M4_EMT_ssdc_effect.csv", eff)
    for e in eff: print(e)
    for x in b: print(x)


def sens():
    D = designs(); P = json.load(open(RM + "M_primary_endpoint.json")); s = P["strongest_SF"]
    D2 = {k: D[k] for k in ("SSDC_F|EXP", f"{s}|EXP")}
    C = [(lab, sn, *SCEN[sn]) for lab in D2 for sn in ("sag20", "scr3to1.1")]
    out = []
    for Ts, nsub, tag in ((200e-6, 200, "dt=Ts/200"), (100e-6, 100, "Ts=100us")):
        rows, raw, _ = compare(C, D2, Ts, nsub, tag); out += rows
    wcsv("M4_EMT_sensitivity.csv", out)


if __name__ == "__main__":
    t0 = time.time(); {"main": main, "sens": sens}[sys.argv[1]](); print("wall", time.time() - t0)

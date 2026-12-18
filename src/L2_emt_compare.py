"""L2B — EMT switching model (L2_emt.py) vs the project's averaged dq model (K_sim4, exact delays, Tdi = 1.5 Ts).

Tolerances were declared in results/L/L2_tolerances.json BEFORE this script was first run on an event case.
Cases: designs DESIGNS x SCR {1.25, 3.0} x events {10 % sag 100 ms, 10 deg phase jump} at Ts = 200 us,
plus Ts in {100, 400} us for the two P30A designs (delay sensitivity), plus F_ALL+SSDC|P30A with K = 0 (SSDC effect).
Outputs: results/L/L2_emt_compare.csv (one row per case, all metrics and pass flags), L2_emt_timeseries.npz (1 kHz EMT and
dq P/Q/dw traces for the figures), L2_emt_failed_runs.csv (cases where either model diverged or a fit failed).
"""
import os, sys, json, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import K_sim4, L2_emt, K4_3_validate as K3v, K4_2_optimize as O4
from K4_6_numerics import matrix_pencil

RESL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "L") + os.sep
TOL = json.load(open(RESL + "L2_tolerances.json"))
DESIGNS = ["ALL_SSDCfree|P30A", "F_ALL+SSDC|P30A", "ALL_SSDCfree|R", "F_ALL+SSDC|R", "C_W_F5_g+all", "C_W_S3_all+SSDC_sat"]
EVENTS = [("sag10", ("sag", 0.10, 0.10), dict(sag=(0.2, 0.3, 0.10))), ("phase10", ("phase", 10.0), dict(phase_jump=(0.2, 10.0)))]
TE_EMT, T_EMT, TE_DQ, T_DQ = 1.2, 2.4, 0.2, 1.4


def cases():
    B, _ = K3v.best_designs(); out = []
    for name in DESIGNS:
        p = B[name]
        for s in (1.25, 3.0):
            kw = O4.params_to_kw(p, s)
            for en, ev_emt, ev_dq in EVENTS:
                TSS = (100e-6, 200e-6, 400e-6) if name.endswith("|P30A") else (200e-6,)
                for Ts in TSS:
                    out.append(dict(design=name, SCR=s, event=en, Ts=Ts, Kmode="K", kw=kw, ev_emt=ev_emt, ev_dq=ev_dq))
                if name == "F_ALL+SSDC|P30A":
                    out.append(dict(design=name, SCR=s, event=en, Ts=200e-6, Kmode="K0", kw=dict(kw, K=0.0), ev_emt=ev_emt, ev_dq=ev_dq))
    return out


def metrics(t, P, I, te, alive, label):
    rec = {}; pre = (t >= te - 0.2) & (t < te); aft = t >= te
    rec["P_pre"] = float(np.nanmean(P[pre])); rec["alive"] = bool(alive)
    if not alive: return rec
    Pf = float(np.nanmean(P[t >= te + 1.1])); dtt = t[1] - t[0]
    rec["peak_dP"] = float(np.nanmax(np.abs(P[aft] - rec["P_pre"]))); rec["IAE"] = float(np.nansum(np.abs(P[aft] - Pf)) * dtt)
    seg = (t >= te + 0.12) & (t <= te + 1.1)
    try:
        mp = matrix_pencil(P[seg], dtt); rec["mode_f"] = mp["f_Hz"]; rec["mode_zeta"] = mp["zeta"]
    except Exception as e:
        rec["mode_f"] = np.nan; rec["mode_zeta"] = np.nan; rec["fit_error"] = f"{label}: {e}"
    rec["peak_I"] = float(np.nanmax(I[aft])); rec["P_final"] = Pf
    # POST-HOC (added after run 1, not part of the declared gate): one-cycle (20 ms) moving average to remove aliased PWM sidebands,
    # then a matrix-pencil fit from t_e + 0.03 s, where the well-damped dominant modes of these designs are still resolvable.
    try:
        n20 = int(round(0.02 / dtt)); Pm = np.convolve(P, np.ones(n20) / n20, mode="same"); seg2 = (t >= te + 0.03) & (t <= te + 0.8)
        mp2 = matrix_pencil(Pm[seg2], dtt); rec["ph_mode_f"] = mp2["f_Hz"]; rec["ph_mode_zeta"] = mp2["zeta"]
    except Exception:
        rec["ph_mode_f"] = np.nan; rec["ph_mode_zeta"] = np.nan
    return rec


def main():
    C = cases(); rows = []; failed = []; TS = {}
    t0 = time.time()
    # ---- EMT: one vectorised call per Ts (all designs/events together)
    for Ts in sorted({c["Ts"] for c in C}):
        idx = [i for i, c in enumerate(C) if c["Ts"] == Ts]
        runs = [dict(C[i]["kw"], Td=1e-3, scr=C[i]["SCR"], event=C[i]["ev_emt"]) for i in idx]
        o = L2_emt.simulate(runs, T=T_EMT, Ts=Ts, nsub=int(round(Ts / 2e-6)), t_event=TE_EMT)
        for j, i in enumerate(idx):
            C[i]["emt"] = dict(t=o["t"], P=o["P"][:, j], Q=o["Q"][:, j], I=o["Irms"][:, j], dw=o["dw"][:, j], alive=bool(o["alive"][j]), ipk=float(o["peak_current"][j]),
                               frac_vlim=float(o["frac_vlim"][j]), frac_ilim=float(o["frac_ilim"][j]), Q_pre=float(np.nanmean(o["Q"][(o["t"] >= 1.0) & (o["t"] < 1.2), j])),
                               P1_pre=float(np.nanmean(o["P1"][(o["t50"] >= 1.0) & (o["t50"] < 1.2), j])), Q1_pre=float(np.nanmean(o["Q1"][(o["t50"] >= 1.0) & (o["t50"] < 1.2), j])), V1_pre=float(np.nanmean(o["V1"][(o["t50"] >= 1.0) & (o["t50"] < 1.2), j])))
        print(f"EMT Ts={Ts*1e6:.0f} us: {len(idx)} runs, {time.time()-t0:.0f} s", flush=True)
    # ---- dq reference: all cases in one call (Tdi = 1.5 Ts per run)
    runs = [dict(c["kw"], Td=1e-3, scr=c["SCR"], Tdi=1.5 * c["Ts"], **c["ev_dq"]) for c in C]
    o = K_sim4.simulate(runs, T_DQ, limits=True)
    for j, c in enumerate(C):
        c["dq"] = dict(t=o["t"], P=o["P"][:, j], Q=o["Q"][:, j], I=o["i"][:, j], dw=o["dw"][:, j], alive=bool(o["alive"][j]), ipk=float(o["peak_current"][j]),
                       Q_pre=float(np.nanmean(o["Q"][(o["t"] >= 0.1) & (o["t"] < 0.2), j])))
    print(f"dq: {len(C)} runs, {time.time()-t0:.0f} s", flush=True)
    # ---- metrics and pass flags
    for c in C:
        me = metrics(c["emt"]["t"], c["emt"]["P"], c["emt"]["I"], TE_EMT, c["emt"]["alive"], "EMT"); md = metrics(c["dq"]["t"], c["dq"]["P"], c["dq"]["I"], TE_DQ, c["dq"]["alive"], "dq")
        rec = dict(design=c["design"], SCR=c["SCR"], event=c["event"], Ts_us=c["Ts"] * 1e6, Kmode=c["Kmode"], K=c["kw"]["K"], alive_emt=me["alive"], alive_dq=md["alive"],
                   P_pre_emt=me["P_pre"], P_pre_dq=md["P_pre"], Q_pre_emt=c["emt"]["Q_pre"], Q_pre_dq=c["dq"]["Q_pre"], P1_pre_emt=c["emt"]["P1_pre"], Q1_pre_emt=c["emt"]["Q1_pre"], V1_pre_emt=c["emt"]["V1_pre"], frac_vlim_emt=c["emt"]["frac_vlim"], frac_ilim_emt=c["emt"]["frac_ilim"])
        rec["pass_equilibrium"] = abs(me["P_pre"] - md["P_pre"]) <= TOL["equilibrium"]["P_abs_pu"] and abs(c["emt"]["Q_pre"] - c["dq"]["Q_pre"]) <= TOL["equilibrium"]["Q_abs_pu"]
        rec["pass_stability"] = me["alive"] == md["alive"]
        if me["alive"] and md["alive"]:
            for k in ("peak_dP", "IAE", "mode_f", "mode_zeta", "peak_I", "P_final", "ph_mode_f", "ph_mode_zeta"): rec[k + "_emt"] = me[k]; rec[k + "_dq"] = md[k]
            rec["ipk_emt"] = c["emt"]["ipk"]; rec["ipk_dq"] = c["dq"]["ipk"]
            rel = TOL["peak_dP"]["rel_sag"] if c["event"] == "sag10" else TOL["peak_dP"]["rel_phase"]
            rec["pass_peak_dP"] = abs(me["peak_dP"] - md["peak_dP"]) <= max(rel * md["peak_dP"], TOL["peak_dP"]["abs_floor_pu"])
            rec["pass_IAE"] = abs(me["IAE"] - md["IAE"]) <= max(TOL["IAE_P"]["rel"] * md["IAE"], TOL["IAE_P"]["abs_floor_pu_s"])
            comparable = np.isfinite(me["mode_f"]) and np.isfinite(md["mode_f"]) and md["peak_dP"] >= 0.01
            rec["mode_comparable"] = bool(comparable)
            if comparable:
                rec["pass_mode_f"] = abs(me["mode_f"] - md["mode_f"]) <= max(TOL["dominant_mode"]["f_rel"] * md["mode_f"], TOL["dominant_mode"]["f_abs_floor_Hz"])
                rec["pass_mode_zeta"] = abs(me["mode_zeta"] - md["mode_zeta"]) <= TOL["dominant_mode"]["zeta_abs"]
            rec["pass_peak_I"] = abs(c["emt"]["ipk"] - c["dq"]["ipk"]) <= TOL["peak_current"]["rel"] * c["dq"]["ipk"]
            # trace difference after alignment of the event instants (1 kHz grid)
            te = c["emt"]["t"] - TE_EMT; td = c["dq"]["t"] - TE_DQ; m = (te >= -0.2) & (te <= 1.2)
            rec["max_abs_diff_P"] = float(np.nanmax(np.abs(c["emt"]["P"][m] - np.interp(te[m], td, c["dq"]["P"]))))
        else:
            failed.append(dict(rec, reason="divergence in " + ("both" if not me["alive"] and not md["alive"] else "EMT only" if not me["alive"] else "dq only")))
        for k in ("fit_error",):
            if k in me or k in md: failed.append(dict(rec, reason=me.get(k, "") + " " + md.get(k, "")))
        rows.append(rec); print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in rec.items()}, flush=True)
        key = f"{c['design']}|{c['SCR']}|{c['event']}|{c['Ts']*1e6:.0f}|{c['Kmode']}"
        for mdl in ("emt", "dq"):
            for q in ("t", "P", "Q", "dw", "I"): TS[f"{key}|{mdl}|{q}"] = c[mdl][q].astype(np.float32)
    # ---- delay sensitivity and SSDC-effect rules
    def find(d, s, e, Ts, km): return next((r for r in rows if r["design"] == d and r["SCR"] == s and r["event"] == e and abs(r["Ts_us"] - Ts) < 1 and r["Kmode"] == km), None)
    extra = []
    for d in ("ALL_SSDCfree|P30A", "F_ALL+SSDC|P30A"):
        for s in (1.25, 3.0):
            for e, _, _ in EVENTS:
                rr = [find(d, s, e, Ts, "K") for Ts in (100, 200, 400)]
                if all(r and r.get("peak_dP_emt") is not None for r in rr):
                    oe = np.argsort([r["peak_dP_emt"] for r in rr]); od = np.argsort([r["peak_dP_dq"] for r in rr])
                    extra.append(dict(rule="delay_sensitivity", design=d, SCR=s, event=e, order_emt=str(list(oe)), order_dq=str(list(od)), peaks_emt=str([round(r["peak_dP_emt"], 4) for r in rr]),
                                      peaks_dq=str([round(r["peak_dP_dq"], 4) for r in rr]), passed=bool((oe == od).all() and all(r["pass_peak_dP"] for r in rr))))
    for s in (1.25, 3.0):
        for e, _, _ in EVENTS:
            a, b = find("F_ALL+SSDC|P30A", s, e, 200, "K"), find("F_ALL+SSDC|P30A", s, e, 200, "K0")
            if a and b and a.get("peak_dP_emt") is not None and b.get("peak_dP_emt") is not None:
                fe, fd = a["peak_dP_emt"] - b["peak_dP_emt"], a["peak_dP_dq"] - b["peak_dP_dq"]
                extra.append(dict(rule="ssdc_effect", design="F_ALL+SSDC|P30A", SCR=s, event=e, effect_emt=fe, effect_dq=fd, passed=bool(np.sign(fe) == np.sign(fd) and abs(fe - fd) <= 0.02)))
    import csv
    def wcsv(fn, rr):
        keys = []
        for r in rr:
            for k in r:
                if k not in keys: keys.append(k)
        with open(RESL + fn, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); [w.writerow(r) for r in rr]
    wcsv("L2_emt_compare.csv", rows); wcsv("L2_emt_rules.csv", extra); wcsv("L2_emt_failed_runs.csv", failed if failed else [dict(note="no diverged or unfitted case")])
    np.savez_compressed(RESL + "L2_emt_timeseries.npz", **TS)
    json.dump(dict(wall_s=time.time() - t0, n_cases=len(rows), python=sys.version, numpy=np.__version__), open(RESL + "L2_emt_compare_meta.json", "w"), indent=1)
    print("done", time.time() - t0)


if __name__ == "__main__":
    main()

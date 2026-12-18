"""
K3c — independent time-domain checks of the K3 configurations (K_sim: exact delay buffers, RK4 25 us).
  TA  small-signal classification vs exact-delay roots: 0.5 % sag, limits OFF, 1.5 s, SCR {1.25,1.6,2.0} x delay {150,300,450} us
  TB1 current tracking: i_d* step +0.05 pu at 0.1 s, limits ON, SCR {1.25, 2.0} x delay {300, 450} us
  TB2 disturbance: 3 % grid-voltage sag 0.1-0.2 s, limits ON, SCR {1.25,1.4,1.6,2.0,3.0} x delay {300, 450} us
  TB3 SCR step 2.0 -> 1.25 at 0.1 s, limits ON, delay {300, 450} us (persistence 20 ms for the algebraic dw spike, as J4)
Outcome classes: diverged / limit cycle (peak-to-peak P over the last 0.3 s >= 0.01 pu) / settled.  Every run is saved.
    python3 -I src/K3_timedomain.py [K4] -> results/K/K3_td_runs.csv, K3_td_timeseries.npz
"""
import os, sys, json, csv, time
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from K_sim import simulate
from J4_delay_validation import env_slope
import K3_validate as V

RESK = os.path.join(_HERE, "..", "results", "K") + os.sep


def run_cfg(cfg):
    r = dict(cfg); r.setdefault("K", 0.0); r.setdefault("phi", 0.0); r.setdefault("fll", 38.0); return r


def classify(t, P, tdiv, last=0.3):
    if np.isfinite(tdiv): return "diverged", None
    m = t >= t[-1] - last; ptp = float(np.nanmax(P[m]) - np.nanmin(P[m]))
    return ("settled" if ptp < 0.01 else "limit_cycle"), ptp


def main(configs=None, tag="K3"):
    configs = configs or V.configs(); t0 = time.time(); rows = []; TS = {}
    exact = {(r["config"], float(r["SCR"]), int(r["delay_us"])): r for r in csv.DictReader(open(RESK + "K3_exact_designset.csv"))} if tag == "K3" else {}
    # TA
    if tag == "K3":
        runs, meta = [], []
        for n, c in configs.items():
            for scr in (1.25, 1.6, 2.0):
                for d in (150, 300, 450):
                    r = run_cfg(c); r.update(scr=scr, Tdi=d * 1e-6, Td=1e-3, sag=(0.1, 0.2, 0.005)); runs.append(r); meta.append((n, scr, d))
        o = simulate(runs, 1.5, limits=False, stop_dw=0.05)
        for j, (n, scr, d) in enumerate(meta):
            P = o["P"][:, j]; dP = P - P[0]; div = bool(np.isfinite(o["t_div"][j])); sl = float("inf") if div else env_slope(o["t"], dP)
            ex = exact[(n, scr, d)]; exu = float(ex["exact_max_re"]) >= 0
            rows.append(dict(test="TA_smallsignal", config=n, SCR=scr, delay_us=d, sim_unstable=bool(div or sl > 0), sim_env_slope=sl,
                             exact_max_re=float(ex["exact_max_re"]), agree=bool((div or sl > 0) == exu)))
    # TB1, TB2, TB3
    runs, meta = [], []
    for n, c in configs.items():
        for d in (300, 450):
            for scr in (1.25, 2.0):
                r = run_cfg(c); r.update(scr=scr, Tdi=d * 1e-6, Td=1e-3, dref=(0.1, 0.05)); runs.append(r); meta.append(("TB1_id_step", n, scr, d))
            for scr in (1.25, 1.4, 1.6, 2.0, 3.0):
                r = run_cfg(c); r.update(scr=scr, Tdi=d * 1e-6, Td=1e-3, sag=(0.1, 0.2, 0.03)); runs.append(r); meta.append(("TB2_sag", n, scr, d))
    o = simulate(runs, 1.0, limits=True, stop_dw=0.2)
    runs3, meta3 = [], []
    for n, c in configs.items():
        for d in (300, 450):
            r = run_cfg(c); r.update(scr_t=[0, 0.1, 0.1 + 1e-6, 99], scr_v=[2.0, 2.0, 1.25, 1.25], Tdi=d * 1e-6, Td=1e-3); runs3.append(r); meta3.append(("TB3_scr_step", n, 2.0, d))
    o3 = simulate(runs3, 1.0, limits=True, stop_dw=0.2, persist=0.02)
    for oo, mm in ((o, meta), (o3, meta3)):
        t = oo["t"]
        for j, (test, n, scr, d) in enumerate(mm):
            P = oo["P"][:, j]; cls, ptp = classify(t, P, oo["t_div"][j])
            rec = dict(test=test, config=n, SCR=scr, delay_us=d, outcome=cls, ptp_P_last300ms=ptp, t_div=(float(oo["t_div"][j]) if cls == "diverged" else None),
                       peak_current=float(oo["peak_current"][j]), peak_vconv=float(oo["peak_vconv"][j]), frac_u_clipped=float(oo["frac_uclip"][j]),
                       frac_current_limit=float(oo["frac_ilim"][j]), frac_voltage_limit=float(oo["frac_vlim"][j]),
                       peak_u=float(np.nanmax(np.abs(oo["u"][:, j]))), rms_u=float(np.sqrt(np.nanmean(oo["u"][:, j] ** 2))))
            if test == "TB1_id_step" and cls != "diverged":
                idc = oo["idc"][:, j]; base = np.nanmean(idc[(t > 0.05) & (t < 0.1)]); y = (idc - base) / 0.05; m = t >= 0.1
                tt, yy = t[m] - 0.1, y[m]
                try:
                    t10 = tt[np.argmax(yy >= 0.1)]; t90 = tt[np.argmax(yy >= 0.9)]; rise = float(t90 - t10) if (yy >= 0.9).any() else None
                except Exception: rise = None
                bad = np.where(np.abs(yy - 1) > 0.05)[0]
                rec.update(rise_10_90_ms=(rise * 1e3 if rise is not None else None), overshoot_pct=float((np.nanmax(yy) - 1) * 100),
                           settle_5pct_ms=(float(tt[bad[-1]] * 1e3) if len(bad) and bad[-1] < len(tt) - 1 else (0.0 if not len(bad) else None)))
            if test == "TB2_sag" and cls != "diverged":
                P0 = np.nanmean(P[(t > 0.05) & (t < 0.1)]); dP = np.abs(P - P0); after = t >= 0.2; idx = np.where((dP > 0.002) & after)[0]
                rec.update(peak_dP=float(np.nanmax(dP[t >= 0.1])), IAE_P=float(np.nansum(dP[t >= 0.1]) * (t[1] - t[0])),
                           settle_abs_ms=(float((t[idx[-1]] - 0.2) * 1e3) if len(idx) and idx[-1] < len(t) - 1 else (0.0 if not len(idx) else None)))
            rows.append(rec)
        for j, (test, n, scr, d) in enumerate(mm):
            if (scr in (1.25, 2.0) and d == 300) or test == "TB3_scr_step":
                TS[f"{test}|{n}|{scr}|{d}"] = np.stack([t, oo["P"][:, j], oo["dw"][:, j], oo["idc"][:, j], oo["u"][:, j], oo["i"][:, j]])
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(RESK + f"{tag}_td_runs.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    np.savez_compressed(RESK + f"{tag}_td_timeseries.npz", **TS)
    print(tag, "runs", len(rows), "wall", round(time.time() - t0, 1))
    if tag == "K3": print("TA agree", sum(r["agree"] for r in rows if r["test"] == "TA_smallsignal"), "of", sum(r["test"] == "TA_smallsignal" for r in rows))


if __name__ == "__main__":
    main()

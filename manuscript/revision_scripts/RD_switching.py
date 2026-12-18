"""RD1 / RD2 (declared 2026-12-18 14:17 and refined 14:33 UTC in results/R/R_change_log.txt before execution).
RD1: grid-phase ensemble of switching EMT runs (K event times, 2 ms apart) for the A winners of both arms at SCR 1.1 and 5, T_di 600 us;
     ensemble-mean ripple-cancelled response vs single run vs twin; band RMS floors (300-600 Hz, 1500-2450 Hz).
RD2: switching-level stability boundary: EMT runs at the RC-predicted instability delay -60/-20/+20/+60 us, SCR 5 and 3, both designs.
Uses O_emt.simulate unchanged.    python3 -I RD_switching.py RD1|RD2
"""
import os, sys, json, time, csv
sys.path.insert(0, "/home/claude/pkgO/src")
import numpy as np, warnings
warnings.filterwarnings("ignore"); np.seterr(all="ignore")
from scipy.signal import butter, filtfilt
import O_emt as OE, O_sampled as OS
from N3_run import run_of

RESR = "/home/claude/pkgO/results/R/"; TS = 200e-6; TE = 1.0
DES = {"O_A_s6003": json.load(open("/home/claude/pkgO/results/O/runs/O1_SF_ALL_P30A_DE_s6003.json"))["best"],
       "N_A_s3005": json.load(open("/home/claude/pkgO/results/N/runs/N1_SF_ALL_P30A_DE_s3005.json"))["best"]}
MODE = sys.argv[1]

def band_rms(y, lo, hi, ts=TS):
    b, a = butter(4, [lo / 2500, hi / 2500], btype="band"); f = filtfilt(b, a, y)
    return f, [float(np.sqrt(np.mean(f[int(round(w0 * 1e-3 / ts)):int(round((w0 + 10) * 1e-3 / ts))] ** 2))) for w0 in range(0, 200, 10)]

if MODE == "RD1":
    K = 10; d_us = 600.0; xd = d_us * 1e-6 / TS - 1.5; NK = 1200
    meta = [(l, s) for l in DES for s in (1.1, 5.0)]
    store = {}; rows = []
    ne = [run_of(DES[l], s, ("L",), None) for l, s in meta]
    acc = {m: [] for m in meta}; single = {}
    for k in range(K):
        te = TE + k * 2e-3; t0 = time.time()
        ev = [run_of(DES[l], s, ("L",), ("phase", 10.0)) for l, s in meta]
        sw = OE.simulate(ev + ne, T=te + 0.25, t_event=te, switching=True, extra_delay=xd)
        k0 = int(np.argmin(np.abs(sw["tc"] - te))); n = len(meta)
        for i, m in enumerate(meta):
            ysw = sw["vcmd_q"][k0:k0 + NK, i] - sw["vcmd_q"][k0:k0 + NK, n + i]; acc[m].append(ysw)
            if k == 0: single[m] = ysw; store[f"{m[0]}_{m[1]}_noise"] = np.diff(sw["vcmd_q"][k0 - 2000:k0, n + i])
        print(f"RD1 k={k} te={te:.3f} {time.time()-t0:.0f} s", flush=True)
    tw = OE.simulate([run_of(DES[l], s, ("L",), ("phase", 10.0)) for l, s in meta], T=TE + 0.25, t_event=TE, switching=False, extra_delay=xd)
    k0 = int(np.argmin(np.abs(tw["tc"] - TE)))
    for i, m in enumerate(meta):
        ytw = tw["vcmd_q"][k0:k0 + NK, i] - tw["vcmd_q"][k0 - 5:k0, i].mean(); yens = np.mean(acc[m], axis=0); ysg = single[m]
        store[f"{m[0]}_{m[1]}_tw"] = ytw; store[f"{m[0]}_{m[1]}_ens"] = yens; store[f"{m[0]}_{m[1]}_single"] = ysg
        S = OS.Sampled(DES[m[0]], m[1], d_us); S.equilibrium(); md = OS.modes(S.linearise(), TS)
        for lo, hi in ((300.0, 600.0), (1500.0, 2450.0)):
            _, r_tw = band_rms(ytw, lo, hi); _, r_sg = band_rms(ysg, lo, hi); _, r_en = band_rms(yens, lo, hi)
            fn_, _ = band_rms(store[f"{m[0]}_{m[1]}_noise"] / np.sqrt(2), lo, hi); floor_sg = float(np.sqrt(np.mean(fn_ ** 2)))
            for j, w0 in enumerate(range(0, 200, 10)):
                rows.append(dict(design=m[0], SCR=m[1], T_di_us=d_us, band=f"{int(lo)}-{int(hi)}", t_ms=w0, rms_twin=r_tw[j], rms_single=r_sg[j], rms_ensemble=r_en[j],
                                 floor_single=floor_sg, K=K, samp_zeta_min=md["zeta_min"], samp_f_worst=md["f_worst"]))
    with open(RESR + "RD1_ensemble.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    np.savez_compressed(RESR + "RD1_ensemble.npz", **store); print("RD1 done")

elif MODE == "RD2":
    PRED = {("O_A_s6003", 5.0): None, ("N_A_s3005", 5.0): None, ("O_A_s6003", 3.0): None, ("N_A_s3005", 3.0): None}
    for r in csv.DictReader(open(RESR + "RC_delay_margin.csv")):
        key = ("O_A_s6003" if r["file"].startswith("O1_SF_ALL_P30A_DE_s6003") else "N_A_s3005" if r["file"].startswith("N1_SF_ALL_P30A_DE_s3005") else None, float(r["SCR"]))
        if key in PRED: PRED[key] = float(r["T_di_unstable_us"])
    print("predicted boundaries", PRED, flush=True)
    rows = []; store = {}
    offsets = (-60.0, -20.0, 20.0, 60.0)
    jobs = sorted({round(PRED[k] + o, 1) for k in PRED for o in offsets})
    for d_us in jobs:
        xd = d_us * 1e-6 / TS - 1.5; meta = [k for k in PRED if abs(d_us - PRED[k]) <= 60.5]
        ev = [run_of(DES[l], s, ("L",), ("phase", 10.0)) for l, s in meta]; t0 = time.time()
        sw = OE.simulate(ev, T=TE + 1.5, t_event=TE, switching=True, extra_delay=xd)
        print(f"RD2 d={d_us} runs={meta} {time.time()-t0:.0f} s", flush=True)
        k0 = int(np.argmin(np.abs(sw["tc"] - TE)))
        for i, (l, s) in enumerate(meta):
            y = sw["vcmd_q"][k0:, i]; y = y - np.mean(y[: int(0.05 / TS)]) if len(y) else y
            b, a = butter(4, [100 / 2500, 400 / 2500], btype="band"); fy = filtfilt(b, a, y)
            n = len(fy); w = int(0.1 / TS)
            e_mid = float(np.sqrt(np.mean(fy[n // 2:n // 2 + w] ** 2))); e_end = float(np.sqrt(np.mean(fy[-w:] ** 2))); e_first = float(np.sqrt(np.mean(fy[:w] ** 2)))
            S = OS.Sampled(DES[l], s, d_us); S.equilibrium(); md = OS.modes(S.linearise(), TS)
            rows.append(dict(design=l, SCR=s, T_di_us=d_us, predicted_us=PRED[(l, s)], offset_us=round(d_us - PRED[(l, s)], 1), samp_rho=md["rho"], samp_f_worst=md["f_worst"],
                             sw_alive=bool(sw["alive"][i]), peak_current=float(sw["peak_current"][i]), frac_vlim=float(sw["frac_vlim"][i]), frac_ilim=float(sw["frac_ilim"][i]),
                             band_rms_first100ms=e_first, band_rms_mid100ms=e_mid, band_rms_last100ms=e_end, growth_ratio_end_over_mid=e_end / max(e_mid, 1e-12),
                             verdict=("unstable" if (not sw["alive"][i]) or e_end > 2 * e_mid and e_end > 1e-3 else "bounded")))
            store[f"{l}_{s}_{int(d_us)}"] = y[::5].astype(np.float32)
    with open(RESR + "RD2_boundary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    np.savez_compressed(RESR + "RD2_boundary.npz", **store)
    for r in rows: print(r["design"], r["SCR"], r["T_di_us"], r["offset_us"], f"rho {r['samp_rho']:.4f}", r["verdict"], f"end/mid {r['growth_ratio_end_over_mid']:.2f}", "alive", r["sw_alive"])
    print("RD2 done")

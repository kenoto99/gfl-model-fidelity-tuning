"""L2B POST-HOC diagnostic (designed AFTER the declared comparison, run 2, was examined; NOT part of the gate):
the same cases as L2_emt_compare.py at Ts = 200 us, but with the PWM replaced by its period average (switching=False) so that the
discrete controller, sampling, computation delay, measurement averaging and the abc network are unchanged while the switching
sidebands (which leak into the 1 ms instantaneous-power computation as a ~0.01 pu noise floor) are removed.  Purpose: to attribute
the peak-dP / IAE discrepancies of run 2 either to the switching ripple (measurement floor) or to a dynamic difference.
Also recorded: the noise floor itself (std of P over the pre-event window) for the switched and the averaged model.
Output: results/L/L2_emt_posthoc.csv"""
import os, sys, csv, json, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import L2_emt, K_sim4
from L2_emt_compare import cases, metrics, TOL, TE_EMT, T_EMT, TE_DQ, T_DQ, RESL


def main():
    C = [c for c in cases() if abs(c["Ts"] - 200e-6) < 1e-9]; t0 = time.time()
    Zs = np.load(RESL + "L2_emt_timeseries.npz")
    runs = [dict(c["kw"], Td=1e-3, scr=c["SCR"], event=c["ev_emt"]) for c in C]
    o = L2_emt.simulate(runs, T=T_EMT, Ts=200e-6, nsub=100, t_event=TE_EMT, switching=False)
    print("averaged-PWM EMT done", time.time() - t0, flush=True)
    rows = []
    for j, c in enumerate(C):
        key = f"{c['design']}|{c['SCR']}|{c['event']}|200|{c['Kmode']}"
        ma = metrics(o["t"], o["P"][:, j], o["Irms"][:, j], TE_EMT, bool(o["alive"][j]), "avg")
        ts, Ps = Zs[key + "|emt|t"], Zs[key + "|emt|P"]; ms = metrics(ts, Ps, Zs[key + "|emt|I"], TE_EMT, True, "sw")
        td, Pd = Zs[key + "|dq|t"], Zs[key + "|dq|P"]; md = metrics(td, Pd, Zs[key + "|dq|I"], TE_DQ, True, "dq")
        pre_s = (ts >= TE_EMT - 0.2) & (ts < TE_EMT); pre_a = (o["t"] >= TE_EMT - 0.2) & (o["t"] < TE_EMT); pre_d = (td >= 0.0) & (td < TE_DQ)
        rel = TOL["peak_dP"]["rel_sag"] if c["event"] == "sag10" else TOL["peak_dP"]["rel_phase"]
        rec = dict(design=c["design"], SCR=c["SCR"], event=c["event"], Kmode=c["Kmode"], alive_avg=bool(o["alive"][j]),
                   noise_std_P_switched=float(np.std(Ps[pre_s])), noise_std_P_averaged=float(np.std(o["P"][pre_a, j])), noise_std_P_dq=float(np.nanstd(Pd[pre_d])),
                   peak_dP_switched=ms["peak_dP"], peak_dP_averaged=ma["peak_dP"], peak_dP_dq=md["peak_dP"],
                   IAE_switched=ms["IAE"], IAE_averaged=ma["IAE"], IAE_dq=md["IAE"], ipk_averaged=float(o["peak_current"][j]),
                   ph_mode_f_averaged=ma["ph_mode_f"], ph_mode_zeta_averaged=ma["ph_mode_zeta"], ph_mode_f_dq=md["ph_mode_f"], ph_mode_zeta_dq=md["ph_mode_zeta"])
        rec["peak_dP_averaged_within_declared_tol"] = abs(ma["peak_dP"] - md["peak_dP"]) <= max(rel * md["peak_dP"], TOL["peak_dP"]["abs_floor_pu"])
        rec["IAE_averaged_within_declared_tol"] = abs(ma["IAE"] - md["IAE"]) <= max(TOL["IAE_P"]["rel"] * md["IAE"], TOL["IAE_P"]["abs_floor_pu_s"])
        te = o["t"] - TE_EMT; m = (te >= -0.2) & (te <= 1.2); rec["max_abs_diff_P_averaged"] = float(np.nanmax(np.abs(o["P"][m, j] - np.interp(te[m], td - TE_DQ, Pd))))
        rows.append(rec); print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in rec.items()}, flush=True)
    with open(RESL + "L2_emt_posthoc.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); [w.writerow(r) for r in rows]
    TS = {}
    for j, c in enumerate(C):
        key = f"{c['design']}|{c['SCR']}|{c['event']}|200|{c['Kmode']}|avg"
        for q in ("t", "P", "Q", "dw"): TS[key + "|" + q] = o[q][:, j].astype(np.float32) if q != "t" else o["t"].astype(np.float32)
    np.savez_compressed(RESL + "L2_emt_posthoc_timeseries.npz", **TS)
    print("done", time.time() - t0)


if __name__ == "__main__":
    main()

"""
J4c — dynamic-SCR time-domain comparison under MATCHED conditions on the physical model M4
(voltage-support operating point, 300 us inner delay simulated EXACTLY, AC-voltage loop, current limit 1.1 pu with reactive priority,
converter-voltage limit 1.25 pu with back-calculation anti-windup, SSDC delay simulated EXACTLY, measurement noise on dw_PLL).
Every run is preserved (diverged, saturated and limit-hitting runs included).
Scheduled controllers use an OFFLINE table with a delayed (0.1 s) and biased (-10/0/+10 %) SCR estimate; rate limits are applied
(K: 2 pu/s, phi: 50 deg/s) and the un-rate-limited variants are run as an ablation.  Nothing is identified or optimised online.
    python3 -I src/J4_dynamic.py [dtcheck] -> results/J/J4_dynamic_runs.csv, J4_dynamic_timeseries.npz, J4_dynamic_meta.json
"""
import os, sys, json, csv, time
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
from J4_model import simulate, ext_plant, VARIANTS, Ext, vs_iq_given_id, I_MAX
from J_common import controller, cl_parts, damping_metrics
import J4_controllers as JC

RESJ = JC.RESJ
EPS = 1e-6
SCEN = {
    "S1_step_3.0_to_1.4": dict(t=[0, 0.3, 0.3 + EPS, 99], v=[3.0, 3.0, 1.4, 1.4], ev=0.3, sag=(1.3, 1.4, 0.03), T=2.3),
    "S2_ramp_3.0_to_1.25_1s": dict(t=[0, 0.3, 1.3, 99], v=[3.0, 3.0, 1.25, 1.25], ev=0.3, sag=(1.6, 1.7, 0.03), T=2.6),
    "S3_step_1.4_to_2.5": dict(t=[0, 0.3, 0.3 + EPS, 99], v=[1.4, 1.4, 2.5, 2.5], ev=0.3, sag=(1.3, 1.4, 0.03), T=2.3),
    "S4_step_2.0_to_1.25": dict(t=[0, 0.3, 0.3 + EPS, 99], v=[2.0, 2.0, 1.25, 1.25], ev=0.3, sag=(1.3, 1.4, 0.03), T=2.3),
    "S5_step_2.5_to_1.1_OUT_OF_RANGE": dict(t=[0, 0.3, 0.3 + EPS, 99], v=[2.5, 2.5, 1.1, 1.1], ev=0.3, sag=(1.3, 1.4, 0.03), T=2.3),
}
PLANTS = {"P0_nominal": dict(wn=1.0, xr=10.0, ac=1.0, Td=1e-3), "P1_adverse_corner": dict(wn=1.15, xr=20.0, ac=0.75, Td=2e-3)}
RATE = dict(rate_K=2.0, rate_phi=50.0)
EST_DELAY = 0.1
NOISE_SIGMA = 1e-3          # pu, white, zero-order held at dt (ASSUMED)
JC.add_m4_redesign()
CTRL_RUNS = [(c, None, True) for c in JC.FIXED] + [(c, e, rl) for c in JC.SCHED for e in (-0.1, 0.0, 0.1)
                                                   for rl in ((True, False) if c != "J2B_schedule" else (True,))]


def batch(args):
    sname, pname, dt = args; S = SCEN[sname]; Pp = PLANTS[pname]; V = VARIANTS["M4"]
    ns = int(round(S["T"] / dt)); t = np.arange(ns) * dt
    scr_true = np.interp(t, S["t"], S["v"])
    runs, meta = [], []
    for c, e, rl in CTRL_RUNS:
        K, phi, est = JC.theta_trajectory(c, t, scr_true, EST_DELAY, e or 0.0, **(RATE if rl else {}))
        runs.append(dict(wn=Pp["wn"], xr=Pp["xr"], ac=Pp["ac"], Tdi=V["Tdi"], Td=Pp["Td"], op="vs", vloop=True, scr_t=S["t"], scr_v=S["v"],
                         sag=S["sag"], K=K, phi=phi, ssdc=(c != "none")))
        meta.append(dict(controller=c, est_error=e, rate_limited=(rl if c in JC.SCHED else None)))
    rng = np.random.default_rng(1000 + list(SCEN).index(sname)); noise = rng.normal(0, NOISE_SIGMA, ns)
    t0 = time.time(); out = simulate(runs, S["T"], dt=dt, rec_dt=5e-4, noise=noise, stop_dw=0.2, persist=0.02); wall = time.time() - t0
    rows = []; tr = out["t"]
    for j, m in enumerate(meta):
        P = out["P"][:, j]; dw = out["dw"][:, j]; u = out["u"][:, j]; div = bool(np.isfinite(out["t_div"][j]))
        ev = S["ev"]; t1, t2, _ = S["sag"]
        pre = (tr > t1 - 0.1) & (tr < t1); P_pre = np.nanmean(P[pre]) if pre.any() else np.nan
        w_ev = (tr >= ev) & (tr < t1); w_sag = (tr >= t1) & (tr < t1 + 0.6); last = tr >= tr[-1] - 0.3
        r = dict(scenario=sname, plant=pname, **m, diverged=div, t_div=(float(out["t_div"][j]) if div else None),
                 settled_final=bool((not div) and np.nanmax(P[last]) - np.nanmin(P[last]) < 0.01),
                 ptp_P_last300ms=float(np.nanmax(P[last]) - np.nanmin(P[last])) if not div else None,
                 peak_dw_Hz_after_event=float(np.nanmax(np.abs(dw[w_ev])) * 50) if not div else None,
                 IAE_P_after_event=float(np.nansum(np.abs(P[w_ev] - P_pre)) * 5e-4) if not div else None,
                 peak_dP_sag=float(np.nanmax(np.abs(P[w_sag] - P_pre))) if not div else None,
                 IAE_P_sag=float(np.nansum(np.abs(P[w_sag] - P_pre)) * 5e-4) if not div else None,
                 peak_u=float(np.nanmax(np.abs(u))), rms_u=float(np.sqrt(np.nanmean(u ** 2))), frac_u_clipped=float(out["frac_uclip"][j]),
                 frac_current_limit=float(out["frac_ilim"][j]), frac_voltage_limit=float(out["frac_vlim"][j]), peak_current=float(out["peak_current"][j]),
                 max_param_jump_u=float(out["max_param_jump_u"][j]), K_end=float(runs[j]["K"][-1]), phi_end=float(runs[j]["phi"][-1]),
                 saturated=bool(out["frac_uclip"][j] > 0 or out["frac_ilim"][j] > 0 or out["frac_vlim"][j] > 0))
        # frozen-parameter linear prediction at the final SCR and at the steady state the AC-voltage loop reaches with i_d* = id0 (quasi-static check)
        try:
            id0 = float(out["id0"][j]); iqf = vs_iq_given_id(S["v"][-1], Pp["xr"], id0)
            e = Ext(S["v"][-1], Pp["wn"], Pp["xr"], Pp["ac"], "vs", V["Tdi"], 5, True, id0, iqf); pl, _ = e.linearise()
            if r["K_end"] == 0: lam = np.linalg.eigvals(pl[0])
            else:
                A0, E, _ = cl_parts(pl, controller(r["phi_end"], Td=Pp["Td"])); lam = np.linalg.eigvals(A0 + r["K_end"] * E)
            d = damping_metrics(lam)
            r.update(frozen_final_max_re=d["max_re"], frozen_final_margin=d["margin"], final_iq_ss=iqf, final_current_ss=float(np.hypot(id0, iqf)),
                     final_ss_within_current_limit=bool(np.hypot(id0, iqf) < I_MAX))
        except Exception as ex:
            r.update(frozen_final_max_re=None, frozen_final_margin=None, frozen_error=str(ex)[:60])
        rows.append(r)
    ts = dict(t=tr[::2], P=out["P"][::2], dw=out["dw"][::2], u=out["u"][::2], i=out["i"][::2], V=out["V"][::2], K=out["K"][::2], phi=out["phi"][::2], scr=out["scr"][::2])
    return sname, pname, rows, ts, wall


def main(dtcheck=False):
    t0 = time.time()
    jobs = [(s, p, 25e-6) for s in SCEN for p in PLANTS] if not dtcheck else [("S1_step_3.0_to_1.4", "P0_nominal", 12.5e-6), ("S1_step_3.0_to_1.4", "P0_nominal", 25e-6)]
    with Pool(2) as pool: res = pool.map(batch, jobs, chunksize=1)
    rows = [r for _, _, rr, _, _ in res for r in rr]
    tag = "_dtcheck" if dtcheck else ""
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(RESJ + f"J4_dynamic_runs{tag}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    if not dtcheck:
        np.savez_compressed(RESJ + "J4_dynamic_timeseries.npz", **{f"{s}|{p}|{k}": v for s, p, _, ts, _ in res for k, v in ts.items()},
                            labels=np.array([f"{c}|{e}|{rl}" for c, e, rl in CTRL_RUNS]))
        json.dump(dict(scenarios=SCEN, plants=PLANTS, rate_limits=RATE, est_delay_s=EST_DELAY, noise_sigma_pu=NOISE_SIGMA, dt=25e-6, model="M4",
                       controllers=[dict(controller=c, est_error=e, rate_limited=rl) for c, e, rl in CTRL_RUNS], batch_wall_s={f"{s}|{p}": w for s, p, _, _, w in res},
                       total_wall_s=time.time() - t0, n_runs=len(rows)), open(RESJ + "J4_dynamic_meta.json", "w"), indent=1, default=str)
    print("runs", len(rows), "wall", time.time() - t0)


if __name__ == "__main__":
    main(dtcheck=(len(sys.argv) > 1 and sys.argv[1] == "dtcheck"))

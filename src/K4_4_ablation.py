"""
Stage 4 — K4.4: implementation-feature ablation (nonlinear K_sim4) for the saturation / anti-windup / scheduling logic.
Variants (each is the base implementation with ONE feature changed):
  base          all limits ON (|i*| <= 1.1 reactive priority; |v| <= 1.25 with back-calculation anti-windup; SSDC clip +-0.10), noise ON
  no_clip       SSDC output clip removed (LIM -> 1e9)
  clip_0.05     SSDC output clip halved (+-0.05)
  no_limits     current AND voltage limits removed (and hence no anti-windup)
  no_noise      measurement noise off
  no_Krate      (scheduled SSDC only) gain rate limit removed
  Trep_0        (scheduled SSDC only) SCR-estimate reporting delay 0 (vs 100 ms) with -20 % estimate error
Scenarios: 20 % sag at SCR 1.25, SCR step 3 -> 1.25, 25 deg phase jump at SCR 1.25, SCR step with estimate error (sched).
    python3 -I src/K4_4_ablation.py -> results/K/K4_4_ablation.csv
"""
import os, sys, json, time
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
import K4_2_optimize as O4, K4_3_validate as K3v, K_s3_validate as V3, K_sim4

SET = ["ALL_SSDCfree|R", "F_ALL+SSDC|R", "G_ALL+schedSSDC|R", "ALL_SSDCfree|P30", "F_ALL+SSDC|P30", "G_ALL+schedSSDC|P30", "C_W_F5_g+all", "C_W_S3_all+SSDC_sat", "C_B4_Rff_g0.75+SSDC"]
SC = {k: v for k, v in K3v.SCEN if k in ("V3_sag20_scr1.25", "V6_scrstep_3to1.25", "V5_phase25_scr1.25", "V17_scrstep_3to1.25_scrEst-20pct_Trep100ms")}
VARIANTS = ["base", "no_clip", "clip_0.05", "no_limits", "no_noise", "no_Krate", "Trep_0"]


def main():
    B, _ = K3v.best_designs(); D = {k: B[k] for k in SET if k in B}; rows = []; LIM0 = K_sim4.LIM
    for var in VARIANTS:
        runs, meta = [], []
        for n, p in D.items():
            if var in ("no_Krate", "Trep_0") and not p.get("sched"): continue
            for sn, sc in SC.items():
                r = K3v.run_spec(p, sc)
                if var == "no_Krate": r["K_rate"] = np.inf
                if var == "Trep_0": r["T_rep"] = 0.0
                runs.append(r); meta.append((n, sn))
        if not runs: continue
        K_sim4.LIM = {"no_clip": 1e9, "clip_0.05": 0.05}.get(var, LIM0)
        o = K_sim4.simulate(runs, 3.0, limits=(var != "no_limits"), stop_dw=0.2, persist=0.02, sigma_vq=0.0 if var == "no_noise" else 0.002, sigma_dw=0.0 if var == "no_noise" else 1e-3, seed=7)
        K_sim4.LIM = LIM0; t = o["t"]; UC = np.array(o["uclip_flag"])
        for j, (n, sn) in enumerate(meta):
            P = o["P"][:, j]; cls = K3v.classify(t, P, UC[:, j], o["t_div"][j], 3.0); P0 = np.nanmean(P[(t > 0.1) & (t < 0.2)]); aft = t >= 0.2
            rec = dict(variant=var, design=n, scenario=sn, outcome=cls, t_div=float(o["t_div"][j]), peak_current=float(o["peak_current"][j]), frac_current_limit=float(o["frac_ilim"][j]),
                       frac_voltage_limit=float(o["frac_vlim"][j]), frac_u_clipped=float(o["frac_uclip"][j]), peak_u=float(np.nanmax(np.abs(o["u"][:, j]))))
            if cls != "diverged":
                Pf = np.nanmean(P[t >= 2.5]); rec.update(peak_dP=float(np.nanmax(np.abs(P[aft] - P0))), IAE=float(np.nansum(np.abs(P[aft] - Pf)) * (t[1] - t[0])))
                try:                                   # wrong-equilibrium rule (as K4_3_validate): post-event network with the actual current references
                    scr, d, over = K3v.post_condition(SC[sn]); c = K3v.mk(D[n], scr, d, **over); c.id0, c.iq0 = float(o["id0"][j]), float(o["iq0"][j]); c.equilibrium()
                    Peq = c.f(c.x0, c.u0)[2]["P"]; rec["final_op_error"] = float(Pf - Peq)
                    if abs(Pf - Peq) > 0.05: rec["outcome"] = "wrong_equilibrium"
                except Exception: rec["final_op_error"] = np.nan
            rows.append(rec); print(rec, flush=True)
    V3.wcsv("K4_4_ablation.csv", rows)


if __name__ == "__main__":
    t0 = time.time(); main(); print("wall", time.time() - t0)

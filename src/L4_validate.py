"""Phase L — L4: grid-code-relevant large-signal validation of the L3 designs (nonlinear dq model K_sim4 with limits, noise, exact delays).
Scenario families (declared in L4_SCEN before running; thresholds in results/L/L4_protocol.json):
  F1 small/moderate sags (3, 5, 10, 15 %) ; F2 severe sags (20, 30, 50 %) ; F3 voltage recovery (30 % sag 150 ms then linear recovery over 200 ms;
  50 % sag 150 ms then recovery over 500 ms) ; F4 phase jumps (10, 25, 40 deg; 25 deg at SCR 2) ; F5 SCR steps (3->1.25, 1.25->3, 3->1.1) ;
  F6 SCR ramps (3->1.25, 1.25->3 over 0.5 s) ; F7 PLL frequency disturbances (ROCOF +5 Hz/s for 0.1 s; frequency step +1 Hz; -1 Hz) ;
  F8 measurement noise (sag 10 % with sigma_vq 0.002 / 0.01 / 0.02, 3 seeds each) ; F9 controller/grid mismatch (V11-V17, V21 of Stage 4) ;
  F10 limits (i_d*/i_q* steps, upf dispatch sag, 50 % sag).
Metrics per run: outcome, peak converter current, current-limit duration, voltage-command saturation duration, P and Q excursions, synchronisation
status, 1 % common-band settling time, IAE(P), control effort (rms and peak SSDC output; rms of the voltage command deviation), final equilibrium error.
Outputs: results/L/L4_runs.csv, L4_timeseries_ds10.npz (seed 7, down-sampled), L4_summary.csv.
"""
import os, sys, json, csv, time, glob
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
import K_sim4, K4_2_optimize as O4, K4_3_validate as K3v
from K4_3_validate import run_spec, post_condition, classify, mk
from K3_model import metrics

RESL = os.path.join(_HERE, "..", "results", "L") + os.sep
T_SIM = 3.0; NOISE_SEEDS = [7, 11, 23]
S = 1.25
L4_SCEN = [
    ("F1_sag3", dict(scr=S, d=300, sag=(0.2, 0.3, 0.03))), ("F1_sag5", dict(scr=S, d=300, sag=(0.2, 0.3, 0.05))), ("F1_sag10", dict(scr=S, d=300, sag=(0.2, 0.3, 0.10))), ("F1_sag15", dict(scr=S, d=300, sag=(0.2, 0.3, 0.15))),
    ("F2_sag20", dict(scr=S, d=300, sag=(0.2, 0.3, 0.20))), ("F2_sag30", dict(scr=S, d=300, sag=(0.2, 0.35, 0.30))), ("F2_sag50", dict(scr=S, d=300, sag=(0.2, 0.35, 0.50))), ("F2_sag20_scr2", dict(scr=2.0, d=300, sag=(0.2, 0.3, 0.20))),
    ("F3_vrec30_200ms", dict(scr=S, d=300, vrec=(0.2, 0.35, 0.30, 0.55))), ("F3_vrec50_500ms", dict(scr=S, d=300, vrec=(0.2, 0.35, 0.50, 0.85))), ("F3_vrec20_scr2", dict(scr=2.0, d=300, vrec=(0.2, 0.3, 0.20, 0.5))),
    ("F4_phase10", dict(scr=S, d=300, phase_jump=(0.2, 10.0))), ("F4_phase25", dict(scr=S, d=300, phase_jump=(0.2, 25.0))), ("F4_phase40", dict(scr=S, d=300, phase_jump=(0.2, 40.0))), ("F4_phase25_scr2", dict(scr=2.0, d=300, phase_jump=(0.2, 25.0))),
    ("F5_scrstep_3to1.25", dict(scr_t=[0, 0.2, 0.2001, 3], scr_v=[3.0, 3.0, 1.25, 1.25], d=300)), ("F5_scrstep_1.25to3", dict(scr_t=[0, 0.2, 0.2001, 3], scr_v=[1.25, 1.25, 3.0, 3.0], d=300)), ("F5_scrstep_3to1.1", dict(scr_t=[0, 0.2, 0.2001, 3], scr_v=[3.0, 3.0, 1.1, 1.1], d=300)),
    ("F6_scrramp_3to1.25", dict(scr_t=[0, 0.2, 0.7, 3], scr_v=[3.0, 3.0, 1.25, 1.25], d=300)), ("F6_scrramp_1.25to3", dict(scr_t=[0, 0.2, 0.7, 3], scr_v=[1.25, 1.25, 3.0, 3.0], d=300)),
    ("F7_rocof5", dict(scr=S, d=300, freq_ramp=(0.2, 0.3, 0.5))), ("F7_fstep+1Hz", dict(scr=S, d=300, freq_step=(0.2, 1.0))), ("F7_fstep-1Hz", dict(scr=S, d=300, freq_step=(0.2, -1.0))),
    ("F8_sag10_noise0.002", dict(scr=S, d=300, sag=(0.2, 0.3, 0.10), sigma_vq=0.002)), ("F8_sag10_noise0.01", dict(scr=S, d=300, sag=(0.2, 0.3, 0.10), sigma_vq=0.01)), ("F8_sag10_noise0.02", dict(scr=S, d=300, sag=(0.2, 0.3, 0.10), sigma_vq=0.02)),
    ("F9_XR3_scr1.5_sag10", dict(scr=1.5, d=300, xr=3.0, sag=(0.2, 0.3, 0.10))), ("F9_XR30_scr1.3_sag10", dict(scr=1.3, d=350, xr=30.0, sag=(0.2, 0.3, 0.10))),
    ("F9_mcl0.8_mpll1.2_scr1.5_d400_sag10", dict(scr=1.5, d=400, m_cl=0.8, m_pll=1.2, sag=(0.2, 0.3, 0.10))), ("F9_mcl1.2_mpll0.8_scr2.5_d500_sag10", dict(scr=2.5, d=500, m_cl=1.2, m_pll=0.8, sag=(0.2, 0.3, 0.10))),
    ("F9_delay500_scr1.15_sag10", dict(scr=1.15, d=500, sag=(0.2, 0.3, 0.10))), ("F9_vmeas+5pct", dict(scr=S, d=300, vmeas=(0.2, 0.05))), ("F9_xf1.15_scr1.8_sag10", dict(scr=1.8, d=250, xf_plant=1.15, sag=(0.2, 0.3, 0.10))),
    ("F9_scrstep_scrEst-20pct", dict(scr_t=[0, 0.2, 0.2001, 3], scr_v=[3.0, 3.0, 1.25, 1.25], d=300, scr_err=-0.2, T_rep=0.1)),
    ("F10_idstep+0.1", dict(scr=S, d=300, dref=(0.2, 0.1))), ("F10_iqstep-0.1", dict(scr=S, d=300, qref=(0.2, -0.1))), ("F10_upf_scr1.2_sag10", dict(scr=1.2, d=250, op="upf", sag=(0.2, 0.3, 0.10))),
    ("F10_upf_scr1.2_sag30", dict(scr=1.2, d=250, op="upf", sag=(0.2, 0.35, 0.30))),
]
FAMILY = {n: n.split("_")[0] for n, _ in L4_SCEN}


def designs():
    """L3 winners (best feasible DE run per architecture and class, re-verified in L3_winner_checks) + the Stage-4 comparators F5 and S3."""
    de = json.load(open(RESL + "L3_de_runs.json")); chk = {r["key"]: r for r in csv.DictReader(open(RESL + "L3_winner_checks.csv"))}
    D = {}
    for a in ("ALL_SSDCfree", "D_g+pred", "E_ALL+fixedSSDC", "F_ALL+SSDC", "G_ALL+schedSSDC"):
        for c in ("R", "P30A"):
            rr = [r for r in de if r["arch"] == a and r["cls"] == c]
            if not rr: continue
            rb = max(rr, key=lambda r: r["best_obj"]); k = f"{a}|{c}|DE"
            if chk.get(k, {}).get("reverified_feasible", "False") != "True": print("skip (not re-verified feasible):", k); continue
            D[f"{a}|{c}"] = rb["best"]
    B, _ = K3v.best_designs()
    for k in ("C_W_F5_g+all", "C_W_S3_all+SSDC_sat"):
        if k in B: D[k] = B[k]
    return D


def chunk(names, D, seed):
    runs, meta = [], []
    for n in names:
        for sn, sc in L4_SCEN:
            sc2 = {k: v for k, v in sc.items() if k != "sigma_vq"}; runs.append(run_spec(D[n], sc2)); meta.append((n, sn, sc.get("sigma_vq", 0.002)))
    # K_sim4 takes one sigma per call: group by sigma
    rows = []; Z = {}
    for sig in sorted({m[2] for m in meta}):
        idx = [i for i, m in enumerate(meta) if m[2] == sig]
        o = K_sim4.simulate([runs[i] for i in idx], T_SIM, limits=True, stop_dw=0.2, persist=0.02, sigma_vq=sig, sigma_dw=1e-3, seed=seed)
        t = o["t"]; UC = np.array(o["uclip_flag"]); dt = t[1] - t[0]
        for jj, i in enumerate(idx):
            n, sn, _ = meta[i]; P, Q, u, I, Kt, dw, vc = (o[k][:, jj] for k in ("P", "Q", "u", "i", "Kt", "dw", "vc"))
            cls = classify(t, P, UC[:, jj], o["t_div"][jj], T_SIM); sc = dict(L4_SCEN)[sn]; scr, d, over = post_condition({k: v for k, v in sc.items() if k != "sigma_vq"})
            try:
                c = mk(D[n], scr, d, **over); c.id0, c.iq0 = float(o["id0"][jj]) + sc.get("dref", (0, 0.0))[1], float(o["iq0"][jj]) + sc.get("qref", (0, 0.0))[1]
                c.equilibrium(); c.linearise(); zmin = metrics(np.linalg.eigvals(c.pade_cl(5, 5)[0]))[1]; Peq = c.f(c.x0, c.u0)[2]["P"]
            except Exception: zmin, Peq = np.nan, np.nan
            rec = dict(design=n, scenario=sn, family=FAMILY[sn], noise_seed=seed, sigma_vq=sig, outcome=cls, t_div=float(o["t_div"][jj]), zeta_min_post=float(zmin),
                       peak_current=float(o["peak_current"][jj]), current_limit_duration_s=float(o["frac_ilim"][jj] * T_SIM), voltage_sat_duration_s=float(o["frac_vlim"][jj] * T_SIM),
                       ssdc_clip_duration_s=float(o["frac_uclip"][jj] * T_SIM), peak_u=float(np.nanmax(np.abs(u))), rms_u=float(np.sqrt(np.nanmean(u ** 2))), K_final=float(Kt[-1]),
                       peak_dw_Hz=float(np.nanmax(np.abs(dw)) * 50.0))
            pre = (t > 0.1) & (t < 0.2); P0 = np.nanmean(P[pre]); Q0 = np.nanmean(Q[pre]); after = t >= 0.2
            vc0 = np.nanmean(np.abs(vc[pre])); rec["rms_vcmd_dev"] = float(np.sqrt(np.nanmean((np.abs(vc[after]) - vc0) ** 2)))
            if cls != "diverged":
                Pf = np.nanmean(P[t >= T_SIM - 0.5]); dev = np.abs(P[after] - Pf); out = np.where(dev > 0.01)[0]
                rec.update(peak_dP=float(np.nanmax(np.abs(P[after] - P0))), peak_dQ=float(np.nanmax(np.abs(Q[after] - Q0))),
                           settle1pct_s=float(t[after][out[-1] + 1] - 0.2) if len(out) and out[-1] + 1 < after.sum() else (0.0 if not len(out) else np.nan),
                           IAE=float(np.nansum(dev) * dt), final_op_error=float(Pf - Peq) if np.isfinite(Peq) else np.nan, P_final=float(Pf), P_eq=float(Peq) if np.isfinite(Peq) else np.nan)
                if np.isfinite(Peq) and abs(Pf - Peq) > 0.05: rec["outcome"] = "wrong_equilibrium"
            rec["sync_status"] = "lost" if rec["outcome"] in ("diverged", "wrong_equilibrium") else ("not_settled" if rec["outcome"] != "settled" else "synchronised")
            rows.append(rec)
            if seed == NOISE_SEEDS[0]: Z[f"{n}|{sn}"] = np.vstack([t, P, Q, u, I, dw])[:, ::10].astype(np.float32)
    print(f"  chunk {names} seed {seed}: {sum(r['outcome'] != 'settled' for r in rows)} not settled of {len(rows)}", flush=True)
    return rows, Z


def task(args):
    names, D, seed = args; rows = []; Z = {}
    for c0 in range(0, len(names), 1):
        r_, z_ = chunk(names[c0:c0 + 1], D, seed); rows += r_; Z.update(z_)
    if Z: np.savez_compressed(RESL + f"L4_ts_part{abs(hash(tuple(names))) % 1000}_{seed}.npz", **Z)
    return rows


def main():
    D = designs(); names = list(D); json.dump(D, open(RESL + "L4_designs.json", "w"), indent=1, default=float); print("designs:", names, flush=True)
    jobs = [(names[i::2], D, s) for s in NOISE_SEEDS for i in range(2)]
    for f in glob.glob(RESL + "L4_ts_part*.npz"): os.remove(f)
    t0 = time.time()
    with Pool(2) as pool: res = pool.map(task, jobs, chunksize=1)
    rows = [r for rr in res for r in rr]; Z = {}
    for f in sorted(glob.glob(RESL + "L4_ts_part*.npz")):
        with np.load(f) as z: Z.update({k: z[k] for k in z.files})
        os.remove(f)
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(RESL + "L4_runs.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    np.savez_compressed(RESL + "L4_timeseries_ds10.npz", **Z); print("wall", time.time() - t0, "rows", len(rows))


if __name__ == "__main__":
    main()

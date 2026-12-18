"""M4A nonlinear averaged-model battery and M4C stochastic robustness (protocol: results/M/M0_Preregistered_Protocol.json, block M4).
Designs (training-only selection): all 10 seed winners of SSDC_F|P30A|EXP and of the strongest SSDC-free architecture|P30A|EXP (from
M_primary_endpoint.json), plus the BASE training-selected winners of SF_ALL and SSDC_F.  Simulator: K_simM (= K_sim4 + PLL notch/lead).
  python3 -I src/M4_validate.py battery     -> results/M/M4_All_Scenarios.csv, M4_timeseries_ds10.npz
  python3 -I src/M4_validate.py noise       -> results/M/M4_noise_runs.csv"""
import os, sys, json, csv, time, glob
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
import K_simM, M_opt as M
from L4_validate import L4_SCEN
from K4_3_validate import post_condition
from K_s3_validate import classify
from K3_model import metrics

RM = M.RESM; T_SIM = 3.0
SCEN = list(L4_SCEN) + [("F11_Iop0.5_sag20", dict(scr=1.25, d=300, I_op=0.5, sag=(0.2, 0.3, 0.20))), ("F11_Vref1.05_sag10", dict(scr=1.25, d=300, V_ref=1.05, sag=(0.2, 0.3, 0.10))),
                        ("F11_upf_scr1.5_phase25", dict(scr=1.5, d=300, op="upf", phase_jump=(0.2, 25.0)))]


def designs():
    P = json.load(open(RM + "M_primary_endpoint.json")); s = P["strongest_SF"]; ts = "M2" if s == "SF_ALL" else "M3"
    D = {}
    for tag, arch, bset, allseeds in (("M2", "SSDC_F", "EXP", True), (ts, s, "EXP", True), ("M1", "SF_ALL", "BASE", False), ("M1", "SSDC_F", "BASE", False)):
        rr = [json.load(open(fn)) for fn in sorted(glob.glob(RM + f"runs/{tag}_{arch}_P30A_DE_s*.json"))]
        rr = sorted(rr, key=lambda r: -r["best_obj"])
        for k, r in enumerate(rr if allseeds else rr[:1]): D[f"{arch}|{bset}|rank{k + 1}|s{r['seed']}"] = r["best"]
    return D


def run_spec(p, sc):
    sc = dict(sc); d = sc.pop("d"); kw = M.params_to_kw(p)
    r = dict(design=kw["design"], g=kw["g"], pf=kw["pf"], Rv=kw["Rv"], pred=kw["pred"], Tp=kw["Tp"], K=kw["K"], phi=kw["phi"], fll=kw["fll"], Tdi=d * 1e-6, Td=1e-3)
    if kw.get("plead"): r["plead"] = kw["plead"]
    if kw.get("notch"): r["notch"] = kw["notch"]
    r.update(sc); return r


def evaluate_runs(names, D, scen, sigma, seed, keep_ts=False):
    runs, meta = [], []
    for n in names:
        for sn, sc in scen: runs.append(run_spec(D[n], sc)); meta.append((n, sn))
    rows = []; Z = {}
    try:
        o = K_simM.simulate(runs, T_SIM, limits=True, stop_dw=0.2, persist=0.02, sigma_vq=sigma, sigma_dw=1e-3, seed=seed)
    except Exception as e:
        return [dict(design=n, scenario=sn, noise_seed=seed, sigma_vq=sigma, outcome="numerical_failure", error=repr(e)[:200]) for n, sn in meta], {}
    t = o["t"]; UC = np.array(o["uclip_flag"]); dt = t[1] - t[0]
    for j, (n, sn) in enumerate(meta):
        P, Q, u, I, dw = (o[k][:, j] for k in ("P", "Q", "u", "i", "dw"))
        cls = classify(t, P, UC[:, j], o["t_div"][j], T_SIM); sc = dict(scen)[sn]; scr, d, over = post_condition(sc)
        try:
            kw = M.params_to_kw(D[n], scr); kw.update({k: v for k, v in over.items()})
            c = M.CutM(scr, Tdi=d * 1e-6, **kw); c.id0, c.iq0 = float(o["id0"][j]) + sc.get("dref", (0, 0.0))[1], float(o["iq0"][j]) + sc.get("qref", (0, 0.0))[1]
            c.equilibrium(); c.linearise(); zmin = metrics(np.linalg.eigvals(c.pade_cl(5, 5)[0]))[1]; Peq = c.f(c.x0, c.u0)[2]["P"]
        except Exception: zmin, Peq = np.nan, np.nan
        rec = dict(design=n, arch=n.split("|")[0], bset=n.split("|")[1], scenario=sn, family=sn.split("_")[0], noise_seed=seed, sigma_vq=sigma, outcome=cls, t_div=float(o["t_div"][j]),
                   zeta_min_post=float(zmin), peak_current=float(o["peak_current"][j]), current_limit_duration_s=float(o["frac_ilim"][j] * T_SIM),
                   voltage_sat_duration_s=float(o["frac_vlim"][j] * T_SIM), ssdc_clip_duration_s=float(o["frac_uclip"][j] * T_SIM), peak_u=float(np.nanmax(np.abs(u))),
                   rms_u=float(np.sqrt(np.nanmean(u ** 2))), peak_dw_Hz=float(np.nanmax(np.abs(dw)) * 50.0))
        pre = (t > 0.1) & (t < 0.2); P0 = np.nanmean(P[pre]); Q0 = np.nanmean(Q[pre]); aft = t >= 0.2
        if cls != "diverged":
            Pf = np.nanmean(P[t >= T_SIM - 0.5]); dev = np.abs(P[aft] - Pf); out = np.where(dev > 0.01)[0]
            st = float(t[aft][out[-1] + 1] - 0.2) if len(out) and out[-1] + 1 < aft.sum() else (0.0 if not len(out) else np.nan)
            rec.update(peak_dP=float(np.nanmax(np.abs(P[aft] - P0))), peak_dQ=float(np.nanmax(np.abs(Q[aft] - Q0))), settle1pct_s=st, IAE=float(np.nansum(dev) * dt),
                       final_op_error=float(Pf - Peq) if np.isfinite(Peq) else np.nan)
            if np.isfinite(Peq) and abs(Pf - Peq) > 0.05: rec["outcome"] = "wrong_equilibrium"
            elif rec["outcome"] == "settled" and (not np.isfinite(st) or st > T_SIM - 0.2 - 0.75): rec["outcome"] = "not_settled"
            if rec["outcome"] in ("settled", "not_settled") and rec["voltage_sat_duration_s"] + rec["current_limit_duration_s"] > 0.5: rec["outcome"] = "limited_operation"
        rec["sync_status"] = "lost" if rec["outcome"] in ("diverged", "wrong_equilibrium", "numerical_failure") else ("synchronised" if rec["outcome"] == "settled" else "not_settled")
        rec["stable_linearised_and_settled"] = bool(rec["outcome"] == "settled" and np.isfinite(zmin) and zmin > 0)
        rows.append(rec)
        if keep_ts: Z[f"{n}|{sn}"] = np.vstack([t, P, Q, u, I, dw])[:, ::10].astype(np.float32)
    return rows, Z


def battery_task(args):
    names, D = args; rows = []; Z = {}
    for n in names:
        r, z = evaluate_runs([n], D, SCEN, 0.002, 7, keep_ts=True); rows += r; Z.update(z)
        print(f"  {n}: {sum(x['sync_status'] == 'lost' for x in r)} lost of {len(r)}", flush=True)
    np.savez_compressed(RM + f"M4_ts_part{abs(hash(tuple(names))) % 1000}.npz", **Z); return rows


def wcsv(fn, rows):
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(RM + fn, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(rows)


def battery():
    D = designs(); json.dump(D, open(RM + "M4_designs.json", "w"), indent=1, default=float); names = list(D)
    for fn in glob.glob(RM + "M4_ts_part*.npz"): os.remove(fn)
    with Pool(2) as pool: res = pool.map(battery_task, [(names[i::2], D) for i in range(2)])
    rows = [r for rr in res for r in rr]; wcsv("M4_All_Scenarios.csv", rows); Z = {}
    for fn in sorted(glob.glob(RM + "M4_ts_part*.npz")):
        with np.load(fn) as z: Z.update({k: z[k] for k in z.files})
        os.remove(fn)
    np.savez_compressed(RM + "M4_timeseries_ds10.npz", **Z); print("rows", len(rows))


NOISE = [("N_sag10_scr1.25", dict(scr=1.25, d=300, sag=(0.2, 0.3, 0.10)))]


def noise_task(args):
    sigma, seed, D = args; r, _ = evaluate_runs(list(D), D, NOISE, sigma, seed); print(f"  noise {sigma} seed {seed}: {sum(x['sync_status'] == 'lost' for x in r)} lost", flush=True); return r


def noise():
    D = json.load(open(RM + "M4_designs.json"))
    jobs = [(s, sd, D) for s in (0.01, 0.02, 0.05) for sd in range(301, 309)]
    with Pool(2) as pool: res = pool.map(noise_task, jobs, chunksize=1)
    wcsv("M4_noise_runs.csv", [r for rr in res for r in rr])


if __name__ == "__main__":
    t0 = time.time(); {"battery": battery, "noise": noise}[sys.argv[1]](); print("wall", time.time() - t0)

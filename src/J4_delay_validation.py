"""
J4b — controller- and converter-delay representation: Pade-order convergence and DIRECT time-delay simulation.
  V1  Pade order n in {1,2,3,5,7,9} (same n for the inner converter delay and the SSDC delay): critical-mode metrics vs n = 9.
  V2  Exact-delay RK4 simulation (J4_model.simulate, delay buffers, limits OFF, 0.5 % sag) vs the linear Pade-5 / Pade-9 model:
      peak |dP|, IAE and the envelope growth rate estimated identically from both responses; stability classification agreement.
  V3  Delay margin of the SSDC delay: Pade-5 and Pade-9 bisection vs a bracketing sweep of exact-delay simulations (0.25 ms grid).
    python3 -I src/J4_delay_validation.py -> results/J/J4_delay_validation.json, J4_pade_convergence.csv, J4_exact_vs_pade.csv
"""
import os, sys, json, csv, time
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
import numpy as np
from J4_model import ext_plant, simulate, VARIANTS
from J_common import controller, cl_parts, damping_metrics, linear_sag
import J4_controllers as JC

RESJ = JC.RESJ
SCRS = [1.25, 1.4, 1.6, 2.0, 3.0]
CTRL = ["none", "PhaseB_fixed_original", "J2A_robust_fixed", "J2A2_fixed_POSTHOC", "F_robust_fixed", "Classical_adaptive_offline_table", "J2B2_schedule_POSTHOC"]


def eig_metrics(variant, scr, K, phi, Td, n):
    pl, _ = ext_plant(scr, variant=variant, ni=n)
    if K == 0: lam = np.linalg.eigvals(pl[0])
    else:
        A0, E, _ = cl_parts(pl, controller(phi, Td=Td, npade=n)); lam = np.linalg.eigvals(A0 + K * E)
    return damping_metrics(lam)


def env_slope(t, y, t0=0.45, w=0.05):
    """log-envelope slope (1/s) of y over [t0, end] from window maxima; identical estimator for simulated and linear responses."""
    ed = np.arange(t0, t[-1] - w + 1e-9, w); env = []
    for a in ed:
        m = (t >= a) & (t < a + w); env.append(np.max(np.abs(y[m])) if m.any() else np.nan)
    env = np.array(env); ok = np.isfinite(env) & (env > 1e-11)
    if ok.sum() < 3: return float("nan")
    return float(np.polyfit(ed[ok] + w / 2, np.log(env[ok]), 1)[0])


def V1():
    rows = []
    for v in ("M2", "M3"):
        for scr in SCRS:
            for c in CTRL:
                K, phi = JC.theta_of(c, scr)
                for Tdm in (1.0, 2.5):
                    ref = eig_metrics(v, scr, K, phi, Tdm * 1e-3, 9)
                    for n in (1, 2, 3, 5, 7, 9):
                        d = eig_metrics(v, scr, K, phi, Tdm * 1e-3, n)
                        rows.append(dict(variant=v, SCR=scr, controller=c, Td_ms=Tdm, pade_n=n, max_re=d["max_re"], zeta_all_min=d["zeta_all_min"],
                                         zeta_low_min=d["zeta_low_min"], d_max_re_vs_n9=d["max_re"] - ref["max_re"],
                                         stability_flip_vs_n9=bool((d["max_re"] < 0) != (ref["max_re"] < 0))))
    with open(RESJ + "J4_pade_convergence.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    summ = {}
    for n in (1, 2, 3, 5, 7):
        rr = [r for r in rows if r["pade_n"] == n]
        summ[n] = dict(max_abs_d_max_re=float(max(abs(r["d_max_re_vs_n9"]) for r in rr)), stability_flips=int(sum(r["stability_flip_vs_n9"] for r in rr)), n=len(rr))
    return summ


def V2():
    runs, cases = [], []
    for scr in SCRS:
        for c in CTRL[:-1]:
            K, phi = JC.theta_of(c, scr)
            for Tdm in (1.0, 2.5):
                V = VARIANTS["M3"]
                runs.append(dict(wn=1, xr=10, ac=1, Tdi=V["Tdi"], Td=Tdm * 1e-3, op=V["op"], vloop=False, scr_t=[0, 10], scr_v=[scr, scr],
                                 sag=(0.1, 0.2, 0.005), K=K, phi=phi)); cases.append((scr, c, K, phi, Tdm))
    t0 = time.time(); out = simulate(runs, 1.5, dt=25e-6, rec_dt=2e-4, limits=False, stop_dw=0.05); wall = time.time() - t0
    rows = []
    for j, (scr, c, K, phi, Tdm) in enumerate(cases):
        ts = out["t"]; P = out["P"][:, j]; dPs = P - P[0]
        div = bool(np.isfinite(out["t_div"][j]))
        rec = dict(SCR=scr, controller=c, K=K, phi_deg=phi, Td_ms=Tdm, sim_diverged=div, sim_t_div=out["t_div"][j],
                   sim_slope=env_slope(ts[np.isfinite(dPs)], dPs[np.isfinite(dPs)]) if not div else float("inf"),
                   sim_peak=float(np.nanmax(np.abs(dPs[ts < 0.6]))), sim_IAE=float(np.nansum(np.abs(dPs)) * 2e-4) if not div else float("nan"))
        for n in (5, 9):
            pl, _ = ext_plant(scr, variant="M3", ni=n); r = linear_sag(pl, controller(phi, Td=Tdm * 1e-3, npade=n), K, dt=2e-4, T=1.5, sag=0.005)
            d = eig_metrics("M3", scr, K, phi, Tdm * 1e-3, n)
            rec.update({f"pade{n}_max_re": d["max_re"], f"pade{n}_slope": env_slope(r["t"], r["dP"]), f"pade{n}_peak": float(np.max(np.abs(r["dP"][r["t"] < 0.6]))),
                        f"pade{n}_IAE": float(np.sum(np.abs(r["dP"])) * 2e-4)})
        rec["sim_unstable"] = bool(div or rec["sim_slope"] > 0)
        rec["agree_pade5"] = rec["sim_unstable"] == (rec["pade5_max_re"] >= 0); rec["agree_pade9"] = rec["sim_unstable"] == (rec["pade9_max_re"] >= 0)
        if not rec["sim_unstable"] and rec["pade5_max_re"] < 0:
            rec["peak_rel_diff_pade5"] = abs(rec["sim_peak"] - rec["pade5_peak"]) / rec["pade5_peak"]
            rec["IAE_rel_diff_pade5"] = abs(rec["sim_IAE"] - rec["pade5_IAE"]) / rec["pade5_IAE"]
        rows.append(rec)
    keys = sorted({k for r in rows for k in r}, key=lambda k: list(rows[0]).index(k) if k in rows[0] else 99)
    with open(RESJ + "J4_exact_vs_pade.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    st = [r for r in rows if "peak_rel_diff_pade5" in r]
    return dict(n_runs=len(rows), wall_s=wall, agree_pade5=int(sum(r["agree_pade5"] for r in rows)), agree_pade9=int(sum(r["agree_pade9"] for r in rows)),
                disagreements=[{k: r[k] for k in ("SCR", "controller", "Td_ms", "sim_slope", "pade5_max_re", "pade9_max_re", "sim_diverged")} for r in rows if not r["agree_pade5"]],
                n_both_stable=len(st), max_peak_rel_diff=float(max(r["peak_rel_diff_pade5"] for r in st)) if st else None,
                max_IAE_rel_diff=float(max(r["IAE_rel_diff_pade5"] for r in st)) if st else None,
                note="limits OFF and 0.5 % sag so that the comparison isolates the delay representation; sim stability: diverged or envelope slope > 0 over 0.45-1.5 s")


def pade_margin(scr, K, phi, n, Tmax=8e-3):
    def stable(Td): return eig_metrics("M3", scr, K, phi, Td, n)["max_re"] < 0
    if not stable(1e-4): return 0.0
    if stable(Tmax): return Tmax
    lo, hi = 1e-4, Tmax
    while hi - lo > 1e-5:
        m = 0.5 * (lo + hi); lo, hi = (m, hi) if stable(m) else (lo, m)
    return lo


def V3():
    grid = np.round(np.arange(0.25, 6.01, 0.25), 3); res = []
    cases = [(scr, c) for scr in (1.6, 2.0) for c in ("PhaseB_fixed_original", "J2A2_fixed_POSTHOC", "Classical_adaptive_offline_table")]
    runs, idx = [], []
    for scr, c in cases:
        K, phi = JC.theta_of(c, scr)
        for Tdm in grid:
            runs.append(dict(wn=1, xr=10, ac=1, Tdi=VARIANTS["M3"]["Tdi"], Td=Tdm * 1e-3, op="vs", vloop=False, scr_t=[0, 10], scr_v=[scr, scr],
                             sag=(0.1, 0.2, 0.005), K=K, phi=phi)); idx.append((scr, c, Tdm))
    t0 = time.time(); out = simulate(runs, 1.5, dt=25e-6, rec_dt=2e-4, limits=False, stop_dw=0.05); wall = time.time() - t0
    for scr, c in cases:
        K, phi = JC.theta_of(c, scr); uns = []
        for j, (s2, c2, Tdm) in enumerate(idx):
            if (s2, c2) != (scr, c): continue
            dP = out["P"][:, j] - out["P"][0, j]; div = np.isfinite(out["t_div"][j])
            sl = float("inf") if div else env_slope(out["t"], dP)
            uns.append((Tdm, bool(div or sl > 0), sl))
        first_unstable = next((T for T, u, _ in uns if u), None)
        last_stable = max((T for T, u, _ in uns if not u and (first_unstable is None or T < first_unstable)), default=None)
        res.append(dict(SCR=scr, controller=c, K=K, phi_deg=phi, pade5_margin_ms=pade_margin(scr, K, phi, 5) * 1e3, pade9_margin_ms=pade_margin(scr, K, phi, 9) * 1e3,
                        sim_last_stable_ms=last_stable, sim_first_unstable_ms=first_unstable, sim_sweep=[(T, u, s) for T, u, s in uns],
                        non_monotone=bool(any(u for T, u, _ in uns if first_unstable and T < first_unstable) or any(not u for T, u, _ in uns if first_unstable and T > first_unstable))))
    return dict(cases=res, wall_s=wall, grid_ms=list(grid))


if __name__ == "__main__":
    t0 = time.time(); out = dict(V1_pade_convergence=V1()); print(json.dumps(out["V1_pade_convergence"]), flush=True)
    out["V2_exact_vs_pade"] = V2(); print(json.dumps(out["V2_exact_vs_pade"], default=str), flush=True)
    out["V3_delay_margin"] = V3(); print(json.dumps([{k: v for k, v in r.items() if k != "sim_sweep"} for r in out["V3_delay_margin"]["cases"]], default=str))
    out["wall_s"] = time.time() - t0
    json.dump(out, open(RESJ + "J4_delay_validation.json", "w"), indent=1, default=str)

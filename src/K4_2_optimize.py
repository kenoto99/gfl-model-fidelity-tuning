"""
Stage 4 — K4.2: fair joint co-optimisation under physically defined design classes.
Everything below (training set, bounds, architectures, classes, budget, seeds) is written to results/K/K4_config.json BEFORE any run.
Differences from Stage 3 (K_s3_optimize):
  * ROBUST training set (25 linear cases): nominal SCR {1.25,1.6,2.0,3.0} x inner delay {100,200,300,450} us (16), implementation
    uncertainty (current-PI gains x{0.8,1.2}) x (PLL gains x{0.8,1.2}) at (SCR 1.25, 300 us) and (SCR 2.0, 450 us) (8), and the
    unity-power-factor operating point at (SCR 1.6, 300 us) (1).  Objective J = min in-band damping ratio over the 25 cases (Pade-5).
  * the predictor horizon Tp is a DESIGN VARIABLE (50-600 us) held fixed across the delay cases (no perfect delay knowledge).
  * PLL damping ratio range 0.5-2.0 and natural frequency 4-35 Hz for every architecture (the Stage-3 fairness finding).
  * SSDC effort |H(E->u)| <= 0.5 is enforced at ALL 25 training cases (Stage 3: 4 cases).
  * Class P (performance-constrained; identical for every architecture) = physically defined requirements from K4.1:
        P1  reactive-current step response (i_q* -> i_q, linear Pade-5 proxy validated against the nonlinear model in K4.1):
            rise time 10-90 % <= 30 ms and settling to +-5 % of the step <= 60 ms, at (SCR 3.0, 300 us) and (SCR 1.25, 300 us)
            [SDLWindV 2009 as cited by Feltes et al. 2010: rise < 30 ms, settling < 60 ms]
        P2  measured in-grid PLL tracking bandwidth (-3 dB of theta_g -> delta) at the reference condition (SCR 3.0, 300 us) >= B_min,
            B_min = 30 Hz for the main Class P [Morris, Ahmed, Egea-Alvarez 2020 recommend avoiding 5-30 Hz PLL bandwidths in very weak
            grids]; sensitivity B_min = 20 and 45 Hz for the decisive pair (ALL vs F)
        P3  PLL tracking peak max|H(theta_g -> delta)| <= 2.0 (6 dB) at the reference condition (classical M_T <= 2 robustness bound)
    Class R (reliability-oriented) = no performance floor (stability, limits, effort only).
  * architectures (A-G of the Stage-4 brief); E = Stage-2 fixed SSDC (K 2.7, phi -30 deg, 38 Hz) on an optimised inner loop;
    G = SCR-scheduled SSDC gain K(SCR) = clip(K0 + K1 (1/SCR - 1/2), 0, 3) (true SCR in training; estimate error in validation).
  * equal budget 1000 evaluations x 3 seeds for every architecture and class, irrespective of dimension (5-11).
    python3 -I src/K4_2_optimize.py -> results/K/K4_config.json, K4_opt_runs.json, K4_opt_trace.csv, K4_opt_best.csv, K4_comparators.csv
"""
import os, sys, json, csv, time
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
from K4_model import CutK4, measured_pll, lin_step, step_metrics_lin, sched_K, bandwidth_3dB, INPUTS, OUTPUTS
from K3_model import metrics

RESK = os.path.join(_HERE, "..", "results", "K") + os.sep
NOM = [(s, d, {}) for s in (1.25, 1.6, 2.0, 3.0) for d in (100, 200, 300, 450)]
UNC = [(s, d, dict(m_cl=a, m_pll=b)) for s, d in ((1.25, 300), (2.0, 450)) for a in (0.8, 1.2) for b in (0.8, 1.2)]
OPP = [(1.6, 300, dict(op="upf"))]
CASES = NOM + UNC + OPP
U_MAX = 0.5; EFFORT_FREQS = np.logspace(0, 3, 40)
BOUNDS = dict(fc_cl=(100, 300), fz_cl=(5, 40), fn_pll=(4, 35), z_pll=(0.5, 2.0), g=(0.3, 1.0), pf=(10, 300), Rv=(0.0, 0.2), Tp_us=(50, 600),
              K=(0.0, 3.0), phi=(-60, 60), fll=(15, 45), K0=(0.0, 3.0), K1=(-3.0, 3.0))
LOGV = {"pf"}
INNER = ["fc_cl", "fz_cl", "fn_pll", "z_pll", "g"]
ARCH = {
    "A_g": dict(vars=INNER),
    "B_g+PLLfilter": dict(vars=INNER + ["pf"]),
    "C_g+Rv": dict(vars=INNER + ["Rv"]),
    "D_g+pred": dict(vars=INNER + ["Tp_us"], fixed=dict(pred=True)),
    "ALL_SSDCfree": dict(vars=INNER + ["pf", "Rv", "Tp_us"], fixed=dict(pred=True)),
    "E_ALL+fixedSSDC": dict(vars=INNER + ["pf", "Rv", "Tp_us"], fixed=dict(pred=True, K=2.7, phi=-30.0, fll=38.0), effort=True),
    "F_ALL+SSDC": dict(vars=INNER + ["pf", "Rv", "Tp_us", "K", "phi", "fll"], fixed=dict(pred=True), effort=True),
    "G_ALL+schedSSDC": dict(vars=INNER + ["pf", "Rv", "Tp_us", "K0", "K1", "phi", "fll"], fixed=dict(pred=True, sched=True), effort=True),
}
CLASSES = {"R": dict(), "P30": dict(bmin=30.0), "P20": dict(bmin=20.0), "P45": dict(bmin=45.0),
           "P30A": dict(bmin=30.0, idbw=50.0)}     # P30A = P30 + P4 (active-current -3 dB bandwidth >= 50 Hz at REF and WEAK); added after the K4.1 audit, run by K4_2_sensP4.py
SENS_ARCHS = ["ALL_SSDCfree", "F_ALL+SSDC"]          # sensitivity classes P20 / P45 run for these only
P_RISE_MS, P_SETTLE_MS, P_PEAK = 30.0, 60.0, 2.0
REF = (3.0, 300); WEAK = (1.25, 300)
BUDGET, POP, SEEDS = 1000, 24, [11, 22, 33]


def params_to_kw(p, scr=None):
    d = dict(fc_cl=p["fc_cl"], fz_cl=p["fz_cl"], fn_pll=p["fn_pll"], z_pll=p["z_pll"])
    K = p.get("K", 0.0)
    if p.get("sched") and scr is not None: K = sched_K(p["K0"], p["K1"], scr * (1 + p.get("scr_err", 0.0)))
    return dict(design=d, g=p.get("g", 1.0), pf=p.get("pf"), Rv=p.get("Rv", 0.0), pred=bool(p.get("pred", False)),
                Tp=(p["Tp_us"] * 1e-6 if p.get("pred") else None), K=K, phi=p.get("phi", 0.0), fll=p.get("fll", 38.0))


def build(p, scr, d_us, over=None):
    kw = params_to_kw(p, scr); kw.update(over or {}); return CutK4(scr, Tdi=d_us * 1e-6, **kw)


def effort_of(c, n=5):
    H = c.freq_response(EFFORT_FREQS, n); return float(np.abs(H[:, OUTPUTS.index("u"), INPUTS.index("E")]).max())


def classP_metrics(p, n=5):
    """Measured PLL bandwidth and tracking peak at REF; i_q step rise/settle at REF and WEAK (linear proxies)."""
    out = {}
    c = build(p, *REF); c.linearise(); m = measured_pll(c, n=n); out.update(pll_bw_meas_Hz=m["bw3dB_meas_Hz"], pll_peak=m["peak_H"])
    for tag, (s, d) in (("REF", REF), ("WEAK", WEAK)):
        cc = c if tag == "REF" else build(p, s, d); cc.linearise()
        t, y = lin_step(cc, "qref", "iq_c", T=0.3, n=n); sm = step_metrics_lin(t, y, bands=(0.02, 0.05))
        out[f"iq_rise_{tag}_ms"] = sm["rise_ms"]; out[f"iq_settle5_{tag}_ms"] = sm["settle5_ms"]; out[f"iq_settle2_{tag}_ms"] = sm["settle2_ms"]
        fr = np.logspace(0, 3, 100); H = cc.freq_response(fr, n); out[f"id_bw_{tag}_Hz"] = bandwidth_3dB(fr, np.abs(H[:, OUTPUTS.index("id_c"), INPUTS.index("dref")]), ref=1.0)
    return out


def classP_violation(m, bmin, idbw=None):
    v = 0.0
    if idbw:
        for tag in ("REF", "WEAK"):
            b = m.get(f"id_bw_{tag}_Hz", np.nan); v += (idbw - (b if np.isfinite(b) else 0.0)) / idbw if not (np.isfinite(b) and b >= idbw) else 0.0
    if not np.isfinite(m["pll_bw_meas_Hz"]) or m["pll_bw_meas_Hz"] < bmin: v += (bmin - (m["pll_bw_meas_Hz"] if np.isfinite(m["pll_bw_meas_Hz"]) else 0.0)) / bmin
    v += max(0.0, m["pll_peak"] - P_PEAK)
    for tag in ("REF", "WEAK"):
        r, s = m[f"iq_rise_{tag}_ms"], m[f"iq_settle5_{tag}_ms"]
        v += max(0.0, (r - P_RISE_MS) / P_RISE_MS) if np.isfinite(r) else 1.0
        v += max(0.0, (s - P_SETTLE_MS) / P_SETTLE_MS) if np.isfinite(s) else 1.0
    return v


def evaluate(p, effort=False, bmin=None, n=5, full=False, idbw=None):
    """J = min over the 25 training cases of the in-band damping ratio; penalties: limits active (1 each), effort excess x10, Class-P x10."""
    zs = []; viol = 0.0; ue = 0.0 if (effort and (p.get("K", 0) > 0 or p.get("sched"))) else None
    try:
        groups = {}
        for s, d, over in CASES: groups.setdefault((s, json.dumps(over, sort_keys=True)), []).append((d, over))
        for (s, _), lst in groups.items():
            over = lst[0][1]; c = build(p, s, lst[0][0], over); c.linearise()
            if not c.limits["inactive"]: viol += 1.0
            for d, _ in lst:
                c.Tdi = d * 1e-6; zs.append(metrics(np.linalg.eigvals(c.pade_cl(n, n)[0]))[1])
                if ue is not None: ue = max(ue, effort_of(c, n))
        if ue is not None: viol += max(0.0, ue - U_MAX) * 10
        pm = None
        if bmin is not None or full:
            pm = classP_metrics(p, n)
            if bmin is not None: viol += classP_violation(pm, bmin, idbw) * 10
    except Exception as e:
        return -5.0, dict(J=-5.0, failed=True, err=str(e)[:60])
    J = float(min(zs)); info = dict(J=J, J_mean=float(np.mean(zs)), n_stable=int(sum(z > 0 for z in zs)), u_gain=ue, violation=viol)
    if pm: info.update(pm)
    return J - viol, info


def de_run(args):
    name, cls, seed, budget = args; A = ARCH[name]; rng = np.random.default_rng(seed); V = A["vars"]; bmin = CLASSES[cls].get("bmin"); idbw = CLASSES[cls].get("idbw")
    lo = np.array([BOUNDS[v][0] for v in V], float); hi = np.array([BOUNDS[v][1] for v in V], float); logv = np.array([v in LOGV for v in V])
    def decode(z):
        x = lo + z * (hi - lo)
        if logv.any(): x = np.where(logv, np.exp(np.log(np.where(logv, lo, 1.0)) + z * (np.log(np.where(logv, hi, 1.0)) - np.log(np.where(logv, lo, 1.0)))), x)
        p = dict(zip(V, x)); p.update(A.get("fixed", {})); return p
    n = len(V); P = (rng.permuted(np.tile(np.arange(POP), (n, 1)), axis=1).T + rng.random((POP, n))) / POP
    trace, nev, best, nfail, ninf = [], 0, (-np.inf, None, None), 0, 0
    fit = np.empty(POP); t0 = time.time()
    for i in range(POP):
        f, info = evaluate(decode(P[i]), A.get("effort", False), bmin, idbw=idbw); fit[i] = f; nev += 1; nfail += info.get("failed", False); ninf += info.get("violation", 0) > 0
        if f > best[0]: best = (f, decode(P[i]), info)
        trace.append((nev, best[0]))
    while nev < budget:
        for i in range(POP):
            if nev >= budget: break
            a, b, c = rng.choice([j for j in range(POP) if j != i], 3, replace=False)
            mut = np.clip(P[a] + 0.7 * (P[b] - P[c]), 0, 1); cross = rng.random(n) < 0.9; cross[rng.integers(n)] = True
            trial = np.where(cross, mut, P[i]); f, info = evaluate(decode(trial), A.get("effort", False), bmin, idbw=idbw); nev += 1
            nfail += info.get("failed", False); ninf += info.get("violation", 0) > 0
            if f >= fit[i]: P[i], fit[i] = trial, f
            if f > best[0]: best = (f, decode(trial), info)
            trace.append((nev, best[0]))
    bp = {k: (float(v) if not isinstance(v, bool) else v) for k, v in best[1].items()}
    fb, ib = evaluate(bp, A.get("effort", False), bmin, full=True, idbw=idbw)         # full metrics of the winner
    print(f"{name:18s} {cls:4s} s{seed} best {best[0]:.4f} J {ib['J']:.4f} viol {ib['violation']:.3f} fail {nfail} infeas {ninf} {time.time() - t0:.0f}s", flush=True)
    return dict(arch=name, cls=cls, seed=seed, budget=budget, best_obj=float(best[0]), best=bp, info=ib, n_failed=int(nfail), n_infeasible=int(ninf),
                wall_s=time.time() - t0, trace=trace[::10] + [trace[-1]])


def comparators():
    """Stage-3 mandatory comparators (and B4) evaluated under the Stage-4 objective; their predictor horizon is set to 300 us (fixed)."""
    import K_s3_validate as V3
    D = V3.designs(); fr = json.load(open(RESK + "S3_fairness_runs.json"))["runs"]
    for a in ("F5_g+all_zwide", "S3_all+SSDC_sat_zwide", "F5P_g+all_perf_zwide", "S3P_all+SSDC_sat_perf_zwide"):
        D["W_" + a] = max([r for r in fr if r["arch"] == a], key=lambda r: r["best_obj"])["best"]
    rows = []
    for nme in ("B4_Rff_g0.75+SSDC", "W_F5_g+all", "W_S3_all+SSDC_sat", "W_F5P_g+all_perf", "W_S3P_all+SSDC_sat_perf", "W_F5_g+all_zwide", "W_S3_all+SSDC_sat_zwide",
                "W_F5P_g+all_perf_zwide", "W_S3P_all+SSDC_sat_perf_zwide"):
        p = dict(D[nme]); p["Tp_us"] = 300.0 if p.get("pred") else None
        f, info = evaluate(p, effort=True, full=True)
        row = dict(design=nme, objective_R=f, **{k: v for k, v in info.items()})
        for cls in ("P20", "P30", "P45", "P30A"): row["classP_violation_" + cls] = classP_violation(info, CLASSES[cls]["bmin"], CLASSES[cls].get("idbw")) if "pll_bw_meas_Hz" in info else None
        rows.append(row); print(nme, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in row.items() if k != "design"}, flush=True)
    return rows


def wcsv(fn, rows):
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(RESK + fn, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)


def main():
    t0 = time.time()
    json.dump(dict(training_cases=[dict(SCR=s, delay_us=d, over=o) for s, d, o in CASES],
                   objective="J = min over the 25 training cases of the minimum in-band (<400 Hz) damping ratio (Pade-5); unstable real root = -1",
                   constraints=dict(limits_inactive_at_all_training_points="penalty 1 per case", effort=f"max |H(E->u)| over 1-1000 Hz <= {U_MAX} at ALL 25 training cases, penalty 10 x excess",
                                    classP=dict(P1=f"i_q* step: rise 10-90 % <= {P_RISE_MS} ms and settling to +-5 % <= {P_SETTLE_MS} ms at {REF} and {WEAK} (linear Pade-5 proxy)",
                                                P2="measured in-grid PLL tracking bandwidth (-3 dB of theta_g -> delta) at (SCR 3.0, 300 us) >= B_min", P3=f"PLL tracking peak <= {P_PEAK} at (SCR 3.0, 300 us)",
                                                penalty="10 x sum of normalised violations")),
                   bounds=BOUNDS, log_scale=sorted(LOGV), architectures=ARCH, classes=CLASSES, sensitivity_archs=SENS_ARCHS,
                   optimiser=dict(method="differential evolution rand/1/bin", F=0.7, CR=0.9, population=POP, budget_per_run=BUDGET, seeds=SEEDS),
                   predictor="horizon Tp is a design variable (50-600 us), fixed across the delay cases",
                   holdout="the Stage-3 hold-out set (results/K/S3_config.json['holdout'], 192 linear conditions, declared 2026-10-09 06:25 before any Stage-3 or Stage-4 result); "
                           "overlap with the Stage-4 training set: the gain multipliers 0.8/1.2 and the upf operating point also appear in training, at different SCR/delay nodes (labelled in K4_3)"),
              open(RESK + "K4_config.json", "w"), indent=1)
    comp = comparators(); wcsv("K4_comparators.csv", comp)
    jobs = [(a, c, s, BUDGET) for a in ARCH for c in ("R", "P30") for s in SEEDS] + [(a, c, s, BUDGET) for a in SENS_ARCHS for c in ("P20", "P45") for s in SEEDS]
    jobs.sort(key=lambda j: -(3 if ARCH[j[0]].get("effort") else 1))
    with Pool(2) as pool: res = pool.map(de_run, jobs, chunksize=1)
    json.dump(res, open(RESK + "K4_opt_runs.json", "w"), indent=1, default=float)
    with open(RESK + "K4_opt_trace.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["arch", "cls", "seed", "budget", "n_eval", "best_obj"])
        for r in res:
            for n_, b_ in r["trace"]: w.writerow([r["arch"], r["cls"], r["seed"], r["budget"], n_, b_])
    keys = ["arch", "cls", "seed", "budget", "best_obj", "n_failed", "n_infeasible", "wall_s"]
    rows = [dict({k: r[k] for k in keys}, **{k: r["info"].get(k) for k in r["info"] if k not in ("failed",)}, **{"p_" + k: v for k, v in r["best"].items()}) for r in res]
    wcsv("K4_opt_best.csv", rows); print("wall", time.time() - t0)


if __name__ == "__main__":
    main()

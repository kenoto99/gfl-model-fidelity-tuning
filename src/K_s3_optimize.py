"""
Stage 3 Task 1 — joint optimisation with a declared, equal budget for SSDC-free and SSDC-enabled architectures.
Everything below (objective, cases, bounds, budgets, architectures, hold-out set) is written to results/K/S3_config.json BEFORE any run.
Optimiser: differential evolution (rand/1/bin, F = 0.7, CR = 0.9, population 24, Latin-hypercube start) with a hard budget of
B = 1200 objective evaluations per run, 3 independent seeds per architecture (equal budget irrespective of dimension, which if anything
favours the lower-dimensional SSDC-free architectures).  Convergence: best-so-far traces, seed spread, and a 2x-budget rerun of the two
decisive architectures.  Pade-5 screening (K2: <= 4.5e-9 1/s from exact in band); winners re-validated with exact delays (Task 4).
    python3 -I src/K_s3_optimize.py -> results/K/S3_opt_runs.json, S3_opt_trace.csv, S3_opt_best.csv, S3_baselines.csv
"""
import os, sys, json, csv, time
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
from K_s3_model import CutS3, screen

RESK = os.path.join(_HERE, "..", "results", "K") + os.sep
SCRS = [1.25, 1.4, 1.6, 2.0, 3.0]; DELAYS = [0, 100, 150, 200, 300, 450]
EFFORT_CASES = [(1.25, 300), (1.25, 450), (2.0, 300), (2.0, 450)]
U_MAX = 0.5
BOUNDS = dict(fc_cl=(100, 300), fz_cl=(5, 40), fn_pll=(8, 35), z_pll=(0.5, 1.0), g=(0.3, 1.0), pf=(10, 300), Rv=(0.0, 0.2),
              K=(0.0, 3.0), phi=(-60, 60), fll=(15, 45))
PERF = dict(fc_cl=(200, 300), fn_pll=(15, 35))
ARCH = {
    "F0_fullFF": dict(vars=["fc_cl", "fz_cl", "fn_pll", "z_pll"], fixed=dict(g=1.0)),
    "F1_g": dict(vars=["fc_cl", "fz_cl", "fn_pll", "z_pll", "g"]),
    "F2_g+PLLfilter": dict(vars=["fc_cl", "fz_cl", "fn_pll", "z_pll", "g", "pf"]),
    "F3_g+Rv": dict(vars=["fc_cl", "fz_cl", "fn_pll", "z_pll", "g", "Rv"]),
    "F4_g+pred": dict(vars=["fc_cl", "fz_cl", "fn_pll", "z_pll", "g"], fixed=dict(pred=True)),
    "F5_g+all": dict(vars=["fc_cl", "fz_cl", "fn_pll", "z_pll", "g", "pf", "Rv"], fixed=dict(pred=True)),
    "S1_g+SSDC": dict(vars=["fc_cl", "fz_cl", "fn_pll", "z_pll", "g", "K", "phi", "fll"]),
    "S2_g+SSDC_sat": dict(vars=["fc_cl", "fz_cl", "fn_pll", "z_pll", "g", "K", "phi", "fll"], effort=True),
    "S3_all+SSDC_sat": dict(vars=["fc_cl", "fz_cl", "fn_pll", "z_pll", "g", "pf", "Rv", "K", "phi", "fll"], fixed=dict(pred=True), effort=True),
    "F1P_g_perf": dict(vars=["fc_cl", "fz_cl", "fn_pll", "z_pll", "g"], perf=True),
    "F5P_g+all_perf": dict(vars=["fc_cl", "fz_cl", "fn_pll", "z_pll", "g", "pf", "Rv"], fixed=dict(pred=True), perf=True),
    "S2P_g+SSDC_sat_perf": dict(vars=["fc_cl", "fz_cl", "fn_pll", "z_pll", "g", "K", "phi", "fll"], effort=True, perf=True),
    "S3P_all+SSDC_sat_perf": dict(vars=["fc_cl", "fz_cl", "fn_pll", "z_pll", "g", "pf", "Rv", "K", "phi", "fll"], fixed=dict(pred=True), effort=True, perf=True),
}
BUDGET, POP, SEEDS = 1200, 24, [11, 22, 33]
BASELINES = {
    "B1_R_fullFF": dict(fc_cl=100, fz_cl=5, fn_pll=8, z_pll=0.5, g=1.0),
    "B2_Rff_g0.50": dict(fc_cl=300, fz_cl=40, fn_pll=10, z_pll=0.707, g=0.5),
    "B3_Rff_g0.75": dict(fc_cl=150, fz_cl=20, fn_pll=8, z_pll=0.707, g=0.75),
    "B4_Rff_g0.75+SSDC": dict(fc_cl=150, fz_cl=20, fn_pll=8, z_pll=0.707, g=0.75, K=2.7, phi=-30, fll=38.0),
    "B5_PLLonly_K3": dict(fc_cl=200, fz_cl=20, fn_pll=20, z_pll=0.5, g=1.0),
    "B0_ORIG": dict(fc_cl=200, fz_cl=20, fn_pll=35, z_pll=0.5, g=1.0),
}
HOLDOUT = dict(SCR=[1.1, 1.15, 1.2, 1.3, 1.5, 1.8, 2.5, 4.0, 5.0], delay_us=[50, 250, 350, 400, 500, 600], XR=[3, 5, 7, 15, 20, 30],
               m_cl=[0.8, 1.2], m_pll=[0.8, 1.2], xf_plant=[0.85, 1.15], I_op=[0.3, 0.6, 1.0], V_ref=[0.95, 1.05], op=["vs", "upf"],
               ssdc_delay_ms=[0.5, 2.0], noise=dict(sigma_vq=[0.002, 0.005], sigma_dw=[1e-3]), predictor_delay_error=[-0.3, 0.3],
               note="never used in optimisation or selection; drawn after the optimisation runs were fixed in this file")


def params_to_kw(p):
    d = dict(fc_cl=p["fc_cl"], fz_cl=p["fz_cl"], fn_pll=p["fn_pll"], z_pll=p["z_pll"])
    kw = dict(design=d, g=p.get("g", 1.0), pf=p.get("pf"), Rv=p.get("Rv", 0.0), pred=p.get("pred", False), K=p.get("K", 0.0),
              phi=p.get("phi", 0.0), fll=p.get("fll", 38.0))
    return kw


def evaluate(p, effort=False, cases=None):
    """Common objective: J = min over the 30 training cases of the in-band minimum damping ratio (Pade-5); infeasible -> penalties."""
    kw = params_to_kw(p); zs = []; viol = 0.0
    try:
        for scr in SCRS:
            c = None
            for d in DELAYS:
                if c is None or kw["pred"]:
                    c = CutS3(scr, Tdi=d * 1e-6, Tp=(d * 1e-6 if kw["pred"] else None), **kw); c.linearise()
                    if not c.limits["inactive"]: viol += 1.0
                c.Tdi = d * 1e-6; zs.append(screen(c)[1])
        ue = None
        if effort and kw["K"] > 0:
            ue = 0.0
            for scr, d in EFFORT_CASES:
                c = CutS3(scr, Tdi=d * 1e-6, Tp=(d * 1e-6 if kw["pred"] else None), **kw); ue = max(ue, c.effort()[0])
            viol += max(0.0, ue - U_MAX) * 10
    except Exception:
        return -5.0, dict(J=-5.0, failed=True)
    J = float(min(zs))
    return J - viol, dict(J=J, J_mean=float(np.mean(zs)), n_stable=int(sum(z > 0 for z in zs)), u_gain=ue, violation=viol)


def de_run(args):
    name, seed, budget = args; A = ARCH[name]; rng = np.random.default_rng(seed); V = A["vars"]
    lo = np.array([(PERF if A.get("perf") and v in PERF else BOUNDS)[v][0] for v in V], float)
    hi = np.array([(PERF if A.get("perf") and v in PERF else BOUNDS)[v][1] for v in V], float)
    logv = np.array([v == "pf" for v in V])
    def decode(z):
        x = lo + z * (hi - lo); x = np.where(logv, np.exp(np.log(lo) + z * (np.log(hi) - np.log(lo))), x)
        p = dict(zip(V, x)); p.update(A.get("fixed", {})); return p
    n = len(V); P = (rng.permuted(np.tile(np.arange(POP), (n, 1)), axis=1).T + rng.random((POP, n))) / POP
    trace, nev, best = [], 0, (-np.inf, None, None)
    fit = np.empty(POP)
    for i in range(POP):
        f, info = evaluate(decode(P[i]), A.get("effort", False)); fit[i] = f; nev += 1
        if f > best[0]: best = (f, decode(P[i]), info)
        trace.append((nev, best[0]))
    while nev < budget:
        for i in range(POP):
            if nev >= budget: break
            a, b, c = rng.choice([j for j in range(POP) if j != i], 3, replace=False)
            mut = np.clip(P[a] + 0.7 * (P[b] - P[c]), 0, 1); cross = rng.random(n) < 0.9; cross[rng.integers(n)] = True
            trial = np.where(cross, mut, P[i]); f, info = evaluate(decode(trial), A.get("effort", False)); nev += 1
            if f >= fit[i]: P[i], fit[i] = trial, f
            if f > best[0]: best = (f, decode(trial), info)
            trace.append((nev, best[0]))
    bp = {k: (float(v) if not isinstance(v, bool) else v) for k, v in best[1].items()}
    return dict(arch=name, seed=seed, budget=budget, best_obj=float(best[0]), best=bp, info=best[2], trace=trace[::12] + [trace[-1]])


def main():
    t0 = time.time()
    json.dump(dict(objective="J = min over 30 training cases (SCR {1.25,1.4,1.6,2.0,3.0} x inner delay {0,100,150,200,300,450} us, nominal plant, "
                             "X/R 10, voltage support, SSDC delay 1 ms) of the minimum damping ratio of oscillatory roots below 400 Hz (Pade-5); "
                             "an unstable real root counts -1",
                   constraints=dict(limits_inactive_at_all_operating_points=True, effort=f"peak |H(E->u)| <= {U_MAX} pu/pu over 1-1000 Hz at {EFFORT_CASES} "
                                    "(a 10 % grid-voltage step must not drive the supplementary reference beyond 50 % of its +-0.10 pu authority); "
                                    "penalty 10 x excess; applied to the *_sat architectures"),
                   bounds=BOUNDS, performance_class_bounds=PERF, architectures=ARCH, optimiser=dict(method="differential evolution rand/1/bin", F=0.7, CR=0.9,
                   population=POP, budget_per_run=BUDGET, seeds=SEEDS, convergence_check="2 x budget rerun of F5_g+all and S3_all+SSDC_sat (seed 44)"),
                   baselines=BASELINES, holdout=HOLDOUT, predictor="horizon = actual (known) inner delay of each training case"),
              open(RESK + "S3_config.json", "w"), indent=1)
    # baselines with the common objective
    rows = []
    for b, p in BASELINES.items():
        obj, info = evaluate(p, effort=True)
        rows.append(dict(baseline=b, **p, objective=obj, **{k: v for k, v in info.items()}))
        print(b, info, flush=True)
    with open(RESK + "S3_baselines.csv", "w", newline="") as f:
        keys = []
        for r in rows:
            for k in r:
                if k not in keys: keys.append(k)
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    jobs = [(a, s, BUDGET) for a in ARCH for s in SEEDS] + [("F5_g+all", 44, 2 * BUDGET), ("S3_all+SSDC_sat", 44, 2 * BUDGET)]
    jobs.sort(key=lambda j: -(j[2] * (3 if ARCH[j[0]].get("fixed", {}).get("pred") else 1)))     # longest first
    with Pool(2) as pool: res = pool.map(de_run, jobs, chunksize=1)
    json.dump(res, open(RESK + "S3_opt_runs.json", "w"), indent=1, default=float)
    with open(RESK + "S3_opt_trace.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["arch", "seed", "budget", "n_eval", "best_obj"])
        for r in res:
            for n_, b_ in r["trace"]: w.writerow([r["arch"], r["seed"], r["budget"], n_, b_])
    with open(RESK + "S3_opt_best.csv", "w", newline="") as f:
        keys = ["arch", "seed", "budget", "best_obj", "J", "J_mean", "n_stable", "u_gain", "violation"] + list(BOUNDS) + ["pred"]
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader()
        for r in res: w.writerow({**{k: r[k] for k in ("arch", "seed", "budget", "best_obj")}, **{k: r["info"].get(k) for k in ("J", "J_mean", "n_stable", "u_gain", "violation")},
                                  **{k: r["best"].get(k) for k in list(BOUNDS) + ["pred"]}})
    print("wall", time.time() - t0)


if __name__ == "__main__":
    main()

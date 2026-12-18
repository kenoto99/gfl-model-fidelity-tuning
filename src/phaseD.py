"""
Phase D driver.  Usage (from the package root):
    python3 -I src/phaseD.py setup      # D1/D2/D3 : systems, conditioning, landscape, circuit resources, sampler checks  (~2 min)
    python3 -I src/phaseD.py study      # D4/D5    : multi-seed VQLS study (30 seeds/config), raw rows -> results/phaseD_seed_runs.csv  (~40 min, 2 procs)
    python3 -I src/phaseD.py summarise  # statistics tables -> phaseD_seed_statistics.csv, phaseD_solver_accuracy.csv
Evidence labels: all numbers produced here are NEWLY COMPUTED (systems are REPRODUCED FROM PHASE A-C: see `setup`).
"""
import sys, os, json, csv, time, platform
_HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(_HERE, "..", "results") + os.sep
sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
from adaptive import *
from vqls_solver import *

N_SEEDS = 30
EXACT_TOL = 1e-4          # pre-registered success criterion: relative solution error, exact-mode runs
SAMPLED_TOL = 5e-2        # pre-registered success criterion: relative solution error, sampled runs (arbitrary; E5 judges adequacy)
SHOT_LEVELS_SAMPLER = {1024: ["COBYLA"], 4096: ["COBYLA"], 16384: ["COBYLA"]}   # Nelder-Mead on the true sampler dropped: ~300 cost evaluations/run at 0.1 s each (see report)
SHOT_LEVELS_BINOM = [1024, 4096, 16384, 65536, 262144, 1048576, 4194304, 16777216, 67108864]
BINOM_OPTS = ["COBYLA", "Nelder-Mead"]
EXACT_OPTS = ["COBYLA", "Nelder-Mead", "Powell"]
REP_SCR = [1.25, 1.5, 2.0, 3.0]


# --------------------------------------------------------------------------------------------------------------- systems
def zeta_pair(pl, th, lP, lC):
    lam = np.linalg.eigvals(Acl(pl, th)); a, b = nearest(lam, lP), nearest(lam, lC)
    return np.array([zt(a), zt(b)])


def build_systems():
    """Return list of dicts: id, group, SCR, theta, M (per deg), Ms (scaled), r.   Matrices come from the Phase C code (bridge.py)."""
    systems = []
    saved = json.load(open(os.path.join(_HERE, "..", "original_ABC", "ssi_project", "results", "phaseC.json")))["conditioning"]
    checks = []
    for scr in REP_SCR:
        pl = plant(scr)
        lP0, lC0 = baseline_modes(pl, THETA0[0], THETA0[1])
        for grp, thc in [("base", THETA0), ("off", np.array([1.2, -12.0]))]:
            lP_, lC_ = modes_at(pl, thc, lP0, lC0, n=60)
            M, r, info = build_system(pl, thc, lP_, lC_)
            Ms = M * SCALE[None, :]
            systems.append(dict(id=f"{grp}_SCR{scr}", group=grp, SCR=scr, theta=thc.tolist(), M=M, Ms=Ms, r=r))
            # reproduce the saved Phase C conditioning entry
            ref = [c for c in saved if abs(c["SCR"] - scr) < 1e-9 and np.allclose(c["theta"], thc)][0]
            checks.append(dict(id=f"{grp}_SCR{scr}", max_abs_diff_Ms=float(np.abs(np.array(ref["M_scaled"]) - Ms).max()),
                               max_abs_diff_r=float(np.abs(np.array(ref["r"]) - r).max())))
    col = []
    seq = run_sequence(classical_solver, collect=col)
    k = 0
    for i, rec in enumerate(seq):
        for j in range(rec["n_solves"]):
            c = col[k]; k += 1
            systems.append(dict(id=f"path{i:02d}_SCR{rec['SCR']}_it{j}", group="path", SCR=rec["SCR"], theta=c["theta"].tolist(), M=c["M"], Ms=c["Ms"], r=c["r"]))
    assert k == len(col)
    return systems, checks, seq


# --------------------------------------------------------------------------------------------------------------- setup stage
def setup():
    t_all = time.perf_counter()
    systems, repro_checks, seq = build_systems()
    out = dict(reproduction_of_PhaseC_matrices=repro_checks, n_systems=len(systems))
    # ---------------- D1: record systems + classical reference + unit-consistency (finite-difference check of M) ---------------
    rows = []; fd_checks = []
    for sy in systems:
        p = VQLSProblem(sy["Ms"], sy["r"])
        s = p.s_classical
        rows.append(dict(id=sy["id"], group=sy["group"], SCR=sy["SCR"], theta_K=sy["theta"][0], theta_phi_deg=sy["theta"][1],
                         M11=sy["Ms"][0, 0], M12=sy["Ms"][0, 1], M21=sy["Ms"][1, 0], M22=sy["Ms"][1, 1], r1=sy["r"][0], r2=sy["r"][1],
                         sv1=p.sv[0], sv2=p.sv[1], cond=p.cond, cond_normal=p.cond ** 2,
                         s_K=s[0], s_phi10=s[1], dK=s[0], dphi_deg=10 * s[1],
                         classical_rel_residual=float(np.linalg.norm(p.A @ s - p.r) / p.rnorm), rnorm=p.rnorm,
                         sign_pattern=("+" if s[0] >= 0 else "-") + ("+" if s[1] >= 0 else "-")))
    out["systems"] = rows
    with open(RES + "phaseD_systems.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    for sy in systems:
        if sy["group"] == "path": continue
        scr = sy["SCR"]; pl = plant(scr); th = np.array(sy["theta"])
        lP0, lC0 = baseline_modes(pl, THETA0[0], THETA0[1]); lP_, lC_ = modes_at(pl, th, lP0, lC0, n=60)
        hK, hP = 1e-4, 1e-2
        zKp = zeta_pair(pl, th + [hK, 0], lP_, lC_); zKm = zeta_pair(pl, th - [hK, 0], lP_, lC_)
        zPp = zeta_pair(pl, th + [0, hP], lP_, lC_); zPm = zeta_pair(pl, th - [0, hP], lP_, lC_)
        Mfd = np.column_stack([(zKp - zKm) / (2 * hK), (zPp - zPm) / (2 * hP)])
        fd_checks.append(dict(id=sy["id"], max_rel_diff_M_vs_FD=float(np.abs(Mfd - sy["M"]).max() / np.abs(sy["M"]).max()),
                              scaled_columns_consistent=bool(np.allclose(sy["Ms"], sy["M"] * np.array([1, 10])[None, :]))))
    out["unit_consistency_FD_check_of_M"] = fd_checks
    # ---------------- D2: formulation: direct vs normal equations vs regularised ------------------------------------------------
    form = []
    for sy in systems:
        if sy["group"] == "path": continue
        Ms, r = sy["Ms"], sy["r"]; s0 = np.linalg.solve(Ms, r); sv = np.linalg.svd(Ms, compute_uv=False)
        for mu in [0.0, 1e-6, 1e-4, 1e-3, 1e-2, 1e-1]:
            N = Ms.T @ Ms + mu * np.eye(2); s = np.linalg.solve(N, Ms.T @ r)
            form.append(dict(id=sy["id"], mu=mu, cond_Ms=float(sv[0] / sv[1]), cond_normal=float(np.linalg.cond(N)),
                             rel_dev_from_direct=float(np.linalg.norm(s - s0) / np.linalg.norm(s0)),
                             dK=float(s[0]), dphi_deg=float(10 * s[1]),
                             rel_residual_original_system=float(np.linalg.norm(Ms @ s - r) / np.linalg.norm(r))))
    out["formulation_normal_equations_vs_direct"] = form
    # ---------------- D3: cost-function properties --------------------------------------------------------------------------------
    land = []; grid = np.linspace(-np.pi, np.pi, 4000, endpoint=False)   # endpoint excluded: -pi and +pi are the same state
    for sy in systems:
        if sy["group"] == "path": continue
        p = VQLSProblem(sy["Ms"], sy["r"]); ev = CostEvaluator(p, "exact")
        cn = np.array([p.cost_numpy(a) for a in grid])
        n_loc = int(sum(1 for i in range(len(grid)) if cn[i] < cn[i - 1] and cn[i] <= cn[(i + 1) % len(grid)]))
        test_alphas = np.linspace(-np.pi, np.pi, 41)
        dmax = max(abs(ev.cost(a) - p.cost_numpy(a)) for a in test_alphas)
        land.append(dict(id=sy["id"], alpha_star=p.alpha_star(), cost_at_alpha_star=p.cost_numpy(p.alpha_star()), cost_min_grid=float(cn.min()),
                         cost_max_grid=float(cn.max()), n_local_minima_on_period=n_loc, max_abs_diff_circuit_vs_closed_form=float(dmax)))
    out["cost_landscape_and_circuit_vs_numpy"] = land
    p0 = VQLSProblem(systems[0]["Ms"], systems[0]["r"])
    t0 = time.perf_counter(); circ = Circuits(p0.beta); t_build = time.perf_counter() - t0
    t0 = time.perf_counter(); res_ = circ.resources(); t_trans = time.perf_counter() - t0
    out["circuit_resources"] = res_
    out["circuit_build_time_s"] = t_build; out["circuit_transpile_time_s"] = t_trans
    # ---------------- sampler vs binomial emulation equivalence ---------------------------------------------------------------------
    S = 4096; nrep = 200; alpha = p0.alpha_star() + 0.3
    A_ev = CostEvaluator(p0, "shots", shots=S, seed=123); B_ev = CostEvaluator(p0, "binom", shots=S, seed=456)
    ex = CostEvaluator(p0, "exact"); Te = ex.terms(alpha); Ne, De = ex.combine(Te)
    NA, DA, NB, DB = [], [], [], []
    for _ in range(nrep):
        n_, d_ = A_ev.combine(A_ev.terms(alpha)); NA.append(n_); DA.append(d_)
        n_, d_ = B_ev.combine(B_ev.terms(alpha)); NB.append(n_); DB.append(d_)
    from scipy.stats import ks_2samp
    se_pred = lambda se_list, coef: float(np.sqrt(sum((c * s) ** 2 for c, s in zip(coef, se_list))))
    coefN = [p0.c[k] for k in TERMS] + [0, 0]; coefD = [0] * 4 + [p0.g2, p0.g1]   # order of 'se': 4 overlaps, Z, X
    pe = np.array(Te["h"] + [Te["Z"], Te["X"]]); se_exact = [np.sqrt(max(1 - v * v, 0) / S) for v in pe]
    out["sampler_vs_binomial"] = dict(shots=S, repeats=nrep, alpha=alpha,
        exact_N=Ne, exact_D=De,
        sampler=dict(mean_N=float(np.mean(NA)), std_N=float(np.std(NA, ddof=1)), mean_D=float(np.mean(DA)), std_D=float(np.std(DA, ddof=1))),
        binomial=dict(mean_N=float(np.mean(NB)), std_N=float(np.std(NB, ddof=1)), mean_D=float(np.mean(DB)), std_D=float(np.std(DB, ddof=1))),
        predicted_std_N=se_pred(se_exact, coefN), predicted_std_D=se_pred(se_exact, coefD),
        KS_pvalue_N=float(ks_2samp(NA, NB).pvalue), KS_pvalue_D=float(ks_2samp(DA, DB).pvalue))
    # ---------------- complex ansatz check ----------------------------------------------------------------------------------------
    out["complex_ansatz_check"] = {sy["id"]: complex_ansatz_check(VQLSProblem(sy["Ms"], sy["r"]), n_starts=20)
                                   for sy in systems if sy["group"] == "base"}
    out["setup_wall_time_s"] = time.perf_counter() - t_all
    json.dump(out, open(RES + "phaseD_setup.json", "w"), indent=1, default=float)
    # system arrays for the study stage (npz, exact floating point)
    np.savez(RES + "phaseD_systems.npz", ids=np.array([s["id"] for s in systems]), Ms=np.array([s["Ms"] for s in systems]),
             r=np.array([s["r"] for s in systems]), SCR=np.array([s["SCR"] for s in systems]),
             group=np.array([s["group"] for s in systems]), theta=np.array([s["theta"] for s in systems]))
    print("setup done", out["setup_wall_time_s"])


# --------------------------------------------------------------------------------------------------------------- study stage
def run_one(task, trace=False):
    sid, Ms, r, scr, group, mode, shots, opt, i = task
    ss = np.random.SeedSequence([sum(ord(c) * (k + 1) for k, c in enumerate(sid)), {"exact": 0, "shots": 1, "binom": 2}[mode],
                                 shots or 0, {"COBYLA": 0, "Nelder-Mead": 1, "Powell": 2}[opt], i])
    rng = np.random.default_rng(ss)
    alpha0 = float(rng.uniform(-np.pi, np.pi)); ev_seed = int(rng.integers(0, 2 ** 31 - 1))
    p = VQLSProblem(Ms, r)
    ev = CostEvaluator(p, mode, shots=shots, seed=ev_seed)
    hist = []
    if trace:
        orig = ev.cost
        def logged(a):
            c = orig(a); hist.append((float(a), float(c), float(p.cost_numpy(a)))); return c
        ev.cost = logged
    o = run_optimizer(ev, opt, alpha0)
    t_circ_opt, t_post_opt, ncirc_opt = ev.t_circuit, ev.t_post, ev.n_circuits
    s_meas, rinfo = reconstruct(p, o["alpha"], ev)
    s_par = reconstruct_param_readout(p, o["alpha"])
    am, ap = accuracy(p, s_meas), accuracy(p, s_par)
    d_alpha = abs(((o["alpha"] - p.alpha_star() + np.pi) % (2 * np.pi)) - np.pi)
    tol = EXACT_TOL if mode == "exact" else SAMPLED_TOL
    row = dict(system=sid, group=group, SCR=scr, mode=mode, shots=shots or 0, optimizer=opt, seed=i, alpha0=alpha0, alpha_final=o["alpha"],
               alpha_err_rad=float(d_alpha), cost_reported=o["cost_reported"], cost_exact_final=p.cost_numpy(o["alpha"]),
               nfev=o["nfev"], nit=o["nit"], optimizer_success=o["success"], message=o["message"],
               ok=bool(am["rel_solution_error"] < tol), sign_ok=bool(np.sign(s_meas[0]) == np.sign(p.s_classical[0]) and np.sign(s_meas[1]) == np.sign(p.s_classical[1])),
               t_opt_s=o["t_opt"], t_circuit_s=t_circ_opt, t_postproc_s=t_post_opt, n_circuits=ncirc_opt, t_recon_s=rinfo["t_recon"], t_build_s=ev.t_build)
    for k, v in am.items(): row["meas_" + k] = v
    for k, v in ap.items(): row["param_" + k] = v
    if trace: return row, hist
    return row


def make_tasks():
    z = np.load(RES + "phaseD_systems.npz", allow_pickle=False)
    ids, Ms, r, SCR, grp = z["ids"], z["Ms"], z["r"], z["SCR"], z["group"]
    tasks = []
    for k in range(len(ids)):
        for opt in EXACT_OPTS:
            for i in range(N_SEEDS):
                tasks.append((str(ids[k]), Ms[k], r[k], float(SCR[k]), str(grp[k]), "exact", None, opt, i))
    for k in range(len(ids)):
        if str(grp[k]) != "base": continue
        for S, opts in SHOT_LEVELS_SAMPLER.items():
            for opt in opts:
                for i in range(N_SEEDS):
                    tasks.append((str(ids[k]), Ms[k], r[k], float(SCR[k]), str(grp[k]), "shots", S, opt, i))
        for S in SHOT_LEVELS_BINOM:
            for opt in BINOM_OPTS:
                for i in range(N_SEEDS):
                    tasks.append((str(ids[k]), Ms[k], r[k], float(SCR[k]), str(grp[k]), "binom", S, opt, i))
    return tasks


def study():
    tasks = make_tasks()
    # heaviest first for load balance
    tasks.sort(key=lambda t: -(t[6] if t[5] == "shots" else 0))
    out_path = RES + "phaseD_seed_runs.jsonl"
    # resume: keep already computed rows of the planned configurations (identical seeds => identical results)
    keep = []          # clean run: no rows are reused from earlier (interrupted) launches
    have = {(d["system"], d["mode"], d["shots"], d["optimizer"], d["seed"]) for d in keep}
    tasks = [t for t in tasks if (t[0], t[5], t[6] or 0, t[7], t[8]) not in have]
    print("tasks", len(tasks), "kept from earlier partial run:", len(keep), flush=True)
    done = 0; t0 = time.perf_counter()
    with open(out_path, "w") as f, Pool(2) as pool:
        for d in keep: f.write(json.dumps(d, default=float) + "\n")
        for row in pool.imap_unordered(run_one, tasks, chunksize=4):
            f.write(json.dumps(row, default=float) + "\n"); done += 1
            if done % 100 == 0:
                f.flush(); print(f"{done}/{len(tasks)}  {time.perf_counter() - t0:.0f}s", flush=True)
    print("study done", time.perf_counter() - t0)


def traces():
    """Re-run the baseline-system seeds of the study with per-evaluation logging (same seeds => same trajectories; verified against the study rows)."""
    z = np.load(RES + "phaseD_systems.npz", allow_pickle=False)
    ids, Ms, r, SCR, grp = z["ids"], z["Ms"], z["r"], z["SCR"], z["group"]
    study = {}
    for l in open(RES + "phaseD_seed_runs.jsonl"):
        d = json.loads(l); study[(d["system"], d["mode"], d["shots"], d["optimizer"], d["seed"])] = d
    out = []; mism = 0; n = 0
    for k in range(len(ids)):
        if str(grp[k]) != "base": continue
        for (mode, S) in [("exact", None), ("binom", 16384)]:
            for i in range(N_SEEDS):
                row, hist = run_one((str(ids[k]), Ms[k], r[k], float(SCR[k]), "base", mode, S, "COBYLA", i), trace=True)
                ref = study[(str(ids[k]), mode, S or 0, "COBYLA", i)]
                n += 1; mism += int(abs(ref["alpha_final"] - row["alpha_final"]) > 1e-12)
                out.append(dict(system=str(ids[k]), SCR=float(SCR[k]), mode=mode, shots=S or 0, seed=i, alpha0=row["alpha0"], alpha_final=row["alpha_final"], history=hist))
    json.dump(dict(runs=out, n_checked_against_study=n, n_mismatching_final_alpha=mism), open(RES + "phaseD_convergence_traces.json", "w"))
    print("traces written", n, "mismatches vs study:", mism)


TUNING = {   # optimiser-hyper-parameter sensitivity for the sampled cost (documented a-posteriori sensitivity analysis, not used for the main tables)
    "COBYLA_default(rhobeg0.5,rhoend2e-3)": ("COBYLA", dict(tol=2e-3, options=dict(maxiter=120, rhobeg=0.5))),
    "COBYLA(rhobeg1.0,rhoend2e-3)": ("COBYLA", dict(tol=2e-3, options=dict(maxiter=120, rhobeg=1.0))),
    "COBYLA(rhobeg0.5,rhoend3e-2)": ("COBYLA", dict(tol=3e-2, options=dict(maxiter=120, rhobeg=0.5))),
    "COBYLA(rhobeg0.5,rhoend2e-4)": ("COBYLA", dict(tol=2e-4, options=dict(maxiter=120, rhobeg=0.5))),
    "NelderMead(default)": ("Nelder-Mead", dict(tol=None, options=dict(maxiter=120, maxfev=120, xatol=2e-3, fatol=1e-4))),
    "NelderMead(maxfev400)": ("Nelder-Mead", dict(tol=None, options=dict(maxiter=400, maxfev=400, xatol=2e-3, fatol=1e-4))),
}


def tuning():
    z = np.load(RES + "phaseD_systems.npz", allow_pickle=False)
    ids, Ms, r, SCR, grp = z["ids"], z["Ms"], z["r"], z["SCR"], z["group"]
    rows = []
    for k in range(len(ids)):
        if str(grp[k]) != "base": continue
        p = VQLSProblem(Ms[k], r[k])
        for S in [16384, 262144, 4194304]:
            for name, (meth, cfg) in TUNING.items():
                for i in range(N_SEEDS):
                    ss = np.random.SeedSequence([sum(ord(c) for c in str(ids[k])), S, sum(ord(c) for c in name), i, 5])
                    rng = np.random.default_rng(ss)
                    ev = CostEvaluator(p, "binom", shots=S, seed=int(rng.integers(0, 2 ** 31 - 1)))
                    o = run_optimizer(ev, meth, float(rng.uniform(-np.pi, np.pi)), cfg=cfg)
                    s, _ = reconstruct(p, o["alpha"], ev); a = accuracy(p, s)
                    rows.append(dict(system=str(ids[k]), SCR=float(SCR[k]), shots=S, setting=name, seed=i, nfev=o["nfev"], **a))
    with open(RES + "phaseD_optimizer_sensitivity.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print("tuning rows", len(rows))


def config():
    import numpy, scipy, qiskit
    z = np.load(RES + "phaseD_systems.npz", allow_pickle=False)
    cfg = dict(
        n_seeds=N_SEEDS, success_tolerance=dict(exact=EXACT_TOL, sampled=SAMPLED_TOL), representative_SCR=REP_SCR,
        systems=[str(i) for i in z["ids"]], systems_with_shot_runs="base_SCR1.25, base_SCR1.5, base_SCR2.0, base_SCR3.0 (theta0 = (0.825, 0))",
        exact_optimizers=EXACT_OPTS, sampler_levels={str(k): v for k, v in SHOT_LEVELS_SAMPLER.items()}, binom_levels=SHOT_LEVELS_BINOM, binom_optimizers=BINOM_OPTS,
        optimizer_settings={m: {k: {kk: (vv if not isinstance(vv, np.floating) else float(vv)) for kk, vv in v.items()} for k, v in d.items()} for m, d in OPT_DEFAULTS.items()},
        alpha0_distribution="uniform(-pi, pi)", seeds_rule="np.random.SeedSequence([sum(ord(c)*(k+1) for k,c in enumerate(system_id)), mode_code, shots, optimizer_code, seed_index])",
        cost="C = 1 - <b|A|x>^2 / <x|A^T A|x>, one-qubit Ry ansatz, 6 circuits per evaluation (4 overlap, 2 single-qubit)",
        reconstruction="s = sigma_b * sign(<b|A|x>) * ||r|| / sqrt(<x|A^T A|x>) * x(alpha), measured with the same evaluator and shot count as the optimisation",
        versions=dict(python=platform.python_version(), numpy=numpy.__version__, scipy=scipy.__version__, qiskit=qiskit.__version__),
        deviations_and_post_hoc_changes=[
            "Integer seed passed to qiskit StatevectorSampler gave identical counts on every call (frozen noise); fixed by passing a numpy Generator BEFORE any reported run.",
            "First study launch ran Nelder-Mead on the true Qiskit sampler: ~300 cost evaluations (~26 s) per run, so it was dropped for that back-end after 81 runs; those NM-sampler rows were discarded. NM is reported on the statistically equivalent binomial back-end with maxfev=120.",
            "An earlier development launch was interrupted and resumed with reused rows; the packaged results come instead from ONE clean end-to-end run (run_all.sh) with no reused rows. Same seeds and code, so the earlier rows are reproduced exactly (compared in results/reproducibility_check.json).",
            "Local-minimum counter of the cost landscape double-counted the periodic end point (alpha = -pi and +pi are the same state); grid changed to endpoint=False. The cost has exactly one minimum per period analytically (rank-one generalised Rayleigh quotient).",
            "The binomial shot ladder was extended from 4.2e6 to 6.7e7 after seeing that the error decreased slowly (post-hoc extension, same protocol).",
            "The direct-estimator diagnostic and the optimiser-hyper-parameter sensitivity were added after seeing the sampled-mode results (post-hoc analyses; labelled as such in the report and not used in the main tables)."])
    json.dump(cfg, open(RES + "phaseD_config.json", "w"), indent=1, default=str)
    print("config written")


def diagnostic():
    """Noise floor of the measurements themselves: non-variational direct estimator (see vqls_solver.direct_estimator_solve)."""
    z = np.load(RES + "phaseD_systems.npz", allow_pickle=False)
    ids, Ms, r, SCR, grp = z["ids"], z["Ms"], z["r"], z["SCR"], z["group"]
    rows = []
    for k in range(len(ids)):
        if str(grp[k]) != "base": continue
        p = VQLSProblem(Ms[k], r[k])
        for S in SHOT_LEVELS_BINOM:
            for i in range(N_SEEDS):
                ev = CostEvaluator(p, "binom", shots=S, seed=int(np.random.SeedSequence([sum(ord(c) for c in str(ids[k])), S, i, 99]).generate_state(1)[0] % (2 ** 31 - 1)))
                s = direct_estimator_solve(p, ev); a = accuracy(p, s)
                rows.append(dict(system=str(ids[k]), SCR=float(SCR[k]), shots=S, seed=i, circuits_per_estimate=ev.n_circuits // 1, **a))
    with open(RES + "phaseD_diagnostic_direct_estimator.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print("diagnostic rows", len(rows))


# --------------------------------------------------------------------------------------------------------------- summaries
def q(a, p): return float(np.percentile(a, p))


def summarise():
    rows = [json.loads(l) for l in open(RES + "phaseD_seed_runs.jsonl")]
    rows.sort(key=lambda r: (r["system"], r["mode"], r["shots"], r["optimizer"], r["seed"]))
    keys = list(rows[0].keys())
    with open(RES + "phaseD_seed_runs.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    from collections import Counter, defaultdict
    def stats(group_rows):
        g = group_rows; d = {}
        d["n_runs"] = len(g); d["n_ok"] = sum(r["ok"] for r in g); d["n_failed"] = len(g) - d["n_ok"]
        d["n_optimizer_reported_failure"] = sum(not r["optimizer_success"] for r in g)
        d["n_sign_wrong"] = sum(not r["sign_ok"] for r in g)
        for name, key in [("cost_exact_final", "cost_exact_final"), ("rel_sol_err_meas", "meas_rel_solution_error"), ("rel_sol_err_param", "param_rel_solution_error"),
                          ("rel_resid_meas", "meas_rel_residual"), ("dK_err_meas", "meas_dK_error"), ("dphi_err_deg_meas", "meas_dphi_error_deg"),
                          ("nfev", "nfev"), ("alpha_err_rad", "alpha_err_rad")]:
            a = np.array([r[key] for r in g], dtype=float)
            d.update({f"{name}_min": float(a.min()), f"{name}_p05": q(a, 5), f"{name}_p25": q(a, 25), f"{name}_median": q(a, 50),
                      f"{name}_p75": q(a, 75), f"{name}_p95": q(a, 95), f"{name}_max": float(a.max())})
        d["total_nfev"] = int(sum(r["nfev"] for r in g))
        d["total_circuits_opt"] = int(sum(r["n_circuits"] for r in g))
        d["median_t_opt_s"] = q([r["t_opt_s"] for r in g], 50)
        msgs = Counter(r["message"] for r in g)
        d["termination_messages"] = " | ".join(f"{m} [x{c}]" for m, c in msgs.most_common())
        return d
    # per-system accuracy table (all systems)
    grp = defaultdict(list)
    for r in rows: grp[(r["system"], r["mode"], r["shots"], r["optimizer"])].append(r)
    sysinfo = {r["id"]: r for r in json.load(open(RES + "phaseD_setup.json"))["systems"]}
    acc = []
    for (sid, mode, shots, opt), g in sorted(grp.items()):
        si = sysinfo[sid]
        d = dict(system=sid, group=g[0]["group"], SCR=g[0]["SCR"], cond=si["cond"], classical_dK=si["dK"], classical_dphi_deg=si["dphi_deg"], mode=mode, shots=shots, optimizer=opt)
        d.update(stats(g)); acc.append(d)
    with open(RES + "phaseD_solver_accuracy.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(acc[0].keys())); w.writeheader(); w.writerows(acc)
    # seed statistics for the 4 representative SCR, baseline system, pooled over seeds only (never best seed)
    st = [d for d in acc if d["group"] == "base"]
    with open(RES + "phaseD_seed_statistics.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(st[0].keys())); w.writeheader(); w.writerows(st)
    print("summaries written:", len(rows), "runs;", len(acc), "configs")


if __name__ == "__main__":
    {"setup": setup, "study": study, "summarise": summarise, "traces": traces, "diagnostic": diagnostic, "tuning": tuning, "config": config}[sys.argv[1]]()

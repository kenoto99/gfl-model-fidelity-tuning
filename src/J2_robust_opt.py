"""
Phase J2 — inequality-constrained robust SSDC design.   Usage (package root):
    python3 -I src/J2_robust_opt.py grid       # robust margin over the design uncertainty set on the coarse (K, phi) grid + local refinement
    python3 -I src/J2_robust_opt.py metrics    # multi-objective metrics on the coarse grid (linear sag response, effort, delay margin)
    python3 -I src/J2_robust_opt.py schedule   # robust gain schedule (approach B) and supervisory robust retuning
    python3 -I src/J2_robust_opt.py evaluate   # out-of-sample evaluation of all controllers on a wider uncertainty set
    python3 -I src/J2_robust_opt.py nonlinear  # nonlinear sag validation of the selected designs vs linear predictions
All settings are fixed in CONFIG below (written to results/J/J2_config.json before any computation) — they were chosen before the runs.
Evidence label of every output: NEWLY COMPUTED.
"""
import os, sys, json, csv, time, itertools
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
from J_common import *

CONFIG = dict(
    decision_variables="theta = (K, phi): SSDC gain and lead-lag phase at 38 Hz; structure washout(0.5 s) * LPF(200 Hz) * Pade5(Td) * lead-lag, input dw_PLL, output delta i_d*",
    constraints=dict(zeta_low_min=ZP_MIN, zeta_all_min=ZALL_MIN, low_band_Hz=F_PLL_BAND, physical_band_Hz=BAND_HZ, max_re_guard=-1.0,
                     K_bounds=list(KB), phi_bounds_deg=list(PB), peak_effort_max_pu=0.05),
    margin_definition="m(closed loop) = min(zeta_low_min - 0.55, zeta_all_min - 0.40) over oscillatory modes |lambda| < 2*pi*400; robust margin m_U = min over the uncertainty set; a design is robustly feasible if m_U >= 0 and every closed loop has max Re <= -1; unstable closed loops are assigned m <= -0.40 - 1e-3*max Re (graded), guard violations m <= -1e-3",
    design_set=dict(SCR=[1.25, 1.4, 1.6, 2.0, 2.5, 3.0], wn_mult=[0.85, 1.0, 1.15], XR=[5.0, 10.0, 20.0], alpha_c_mult=[0.75, 1.0, 1.25], Td_ms=[0.5, 1.0, 2.0]),
    coarse_grid=dict(K=[0.30, 3.00, 0.05], phi_deg=[-45.0, 45.0, 2.5]),
    refine=dict(K_halfwidth=0.10, K_step=0.01, phi_halfwidth=5.0, phi_step=0.5),
    time_domain_metrics=dict(disturbance="E: 1.0 -> 0.97 pu for 100 ms (0.1-0.2 s)", SCR=[1.25, 1.4, 1.6, 2.0, 3.0], model="linearised, nominal plant, Td = 1 ms (Pade5)",
                             settling="last time |dP| > 0.002 pu after t = 0.2 s", horizon_s=1.2),
    delay_margin=dict(definition="largest Td (Pade5) with all closed-loop poles in the open LHP, nominal plant", SCR=[1.25, 1.4, 1.6, 2.0, 3.0], Td_max_ms=10.0),
    selection_rule_A="theta_A = argmax m_U subject to peak effort <= 0.05 pu (coarse grid, then local refinement around the best coarse point)",
    schedule_B=dict(nodes=[1.25, 1.5, 2.0, 3.0], local_set="SCR in {0.9, 1.0, 1.1} x node (scheduling-variable error +-10 %), other uncertainties as the design set",
                    interpolation="linear in SCR for K and phi, clamped", same_grid_and_refinement_as_A=True),
    supervisory_B2="robust retuning at each frozen evaluation SCR with SCR known exactly (local set {SCR} x other uncertainties); offline/supervisory, not continuous",
    evaluation_set=dict(SCR=[round(x, 2) for x in np.arange(1.25, 3.0001, 0.05)], wn_mult=[0.8, 1.0, 1.2], XR=[5.0, 10.0, 20.0], alpha_c_mult=[0.7, 1.0, 1.3], Td_ms=[0.5, 1.0, 1.5, 2.0, 2.5],
                        scheduling_error=[-0.1, 0.0, 0.1], note="wider than the design set in every uncertain parameter (out-of-sample)"),
    baselines={"PhaseB_fixed": [0.825, 0.0], "F_robust_fixed": [1.80, -26.0], "F_reviewer_fixed": [1.30, -15.0]},
    pade_order=NPADE, seeds="deterministic (no random numbers used)")


def grid_axes():
    k0, k1, dk = CONFIG["coarse_grid"]["K"]; p0, p1, dp = CONFIG["coarse_grid"]["phi_deg"]
    return np.round(np.arange(k0, k1 + 1e-9, dk), 4), np.round(np.arange(p0, p1 + 1e-9, dp), 4)


def plant_set(scrs, ds=CONFIG["design_set"]):
    return [(s, wn, xr, ac) for s in scrs for wn in ds["wn_mult"] for xr in ds["XR"] for ac in ds["alpha_c_mult"]]


# ------------------------------------------------------------------------------------------------ robust margin over a set
def robust_eval_phi(args):
    """For one phi and a list of K values: worst-case margin over (plants x delays).  Returns arrays over K."""
    phi, Ks, plants, Tds = args
    m = np.full(len(Ks), np.inf); zlow = np.full(len(Ks), np.inf); zall = np.full(len(Ks), np.inf); mre = np.full(len(Ks), -np.inf)
    worst_where = [None] * len(Ks)
    for Td in Tds:
        ctl = controller(phi, Td=Td)
        for pk in plants:
            A0, E, _ = cl_parts(plant(*pk), ctl)
            for i, K in enumerate(Ks):
                lam = np.linalg.eigvals(A0 + K * E); d = damping_metrics(lam)
                mm = d["margin"]
                if d["max_re"] >= 0: mm = min(mm, -0.40 - 1e-3 * d["max_re"])   # unstable (incl. real poles): infeasible, graded by growth rate
                elif d["max_re"] > -1.0: mm = min(mm, -1e-3)                     # stability guard violated: infeasible
                if mm < m[i]: m[i] = mm; worst_where[i] = (pk, Td)
                zlow[i] = min(zlow[i], d["zeta_low_min"]); zall[i] = min(zall[i], d["zeta_all_min"]); mre[i] = max(mre[i], d["max_re"])
    return phi, m, zlow, zall, mre, worst_where


def robust_grid(Ks, phis, plants, Tds, procs=2):
    tasks = [(phi, Ks, plants, Tds) for phi in phis]
    with Pool(procs) as pool: out = pool.map(robust_eval_phi, tasks, chunksize=1)
    out.sort(key=lambda o: list(phis).index(o[0]))
    M = np.array([o[1] for o in out]).T; ZL = np.array([o[2] for o in out]).T; ZA = np.array([o[3] for o in out]).T; MR = np.array([o[4] for o in out]).T
    W = [[o[5][i] for o in out] for i in range(len(Ks))]
    return M, ZL, ZA, MR, W            # arrays indexed [K, phi]


def _prewarm(plants):
    for pk in plants: plant(*pk)


def stage_grid():
    json.dump(CONFIG, open(RESJ + "J2_config.json", "w"), indent=1)
    t0 = time.perf_counter()
    Ks, phis = grid_axes(); ds = CONFIG["design_set"]
    plants = plant_set(ds["SCR"]); Tds = [x * 1e-3 for x in ds["Td_ms"]]
    _prewarm(plants)
    M, ZL, ZA, MR, W = robust_grid(Ks, phis, plants, Tds)
    t_coarse = time.perf_counter() - t0
    # nominal-only margin (nominal plants, Td = 1 ms) for reference
    Mn, ZLn, ZAn, MRn, _ = robust_grid(Ks, phis, [(s, 1.0, 10.0, 1.0) for s in ds["SCR"]], [1e-3])
    np.savez(RESJ + "J2_grid.npz", K=Ks, phi=phis, m_U=M, zlow_U=ZL, zall_U=ZA, maxre_U=MR, m_nom=Mn, zlow_nom=ZLn, zall_nom=ZAn, maxre_nom=MRn)
    i, j = np.unravel_index(np.argmax(M), M.shape)
    info = dict(coarse_best=dict(K=float(Ks[i]), phi=float(phis[j]), m_U=float(M[i, j]), worst_case=str(W[i][j])), n_coarse=int(M.size),
                n_robust_feasible=int((M >= 0).sum()), n_nominal_feasible=int((Mn >= 0).sum()), t_coarse_s=t_coarse)
    json.dump(info, open(RESJ + "J2_grid_summary.json", "w"), indent=1)
    print(info, flush=True)


def refine_around(Kc, pc, plants, Tds):
    r = CONFIG["refine"]
    Ks = np.round(np.arange(max(KB[0], Kc - r["K_halfwidth"]), min(KB[1], Kc + r["K_halfwidth"]) + 1e-9, r["K_step"]), 4)
    phis = np.round(np.arange(max(PB[0], pc - r["phi_halfwidth"]), min(PB[1], pc + r["phi_halfwidth"]) + 1e-9, r["phi_step"]), 4)
    M, ZL, ZA, MR, W = robust_grid(Ks, phis, plants, Tds)
    return Ks, phis, M, ZL, ZA, MR, W


# ------------------------------------------------------------------------------------------------ multi-objective metrics
def metrics_task(args):
    K, phi = args
    tdm = CONFIG["time_domain_metrics"]; out = dict(K=K, phi_deg=phi)
    pk, iae, st, pu, ru, dm = [], [], [], [], [], []
    for s in tdm["SCR"]:
        pl = plant(s); r = linear_sag(pl, controller(phi, Td=1e-3), K)
        pk.append(r["peak_dP"]); iae.append(r["IAE"]); st.append(r["settle_abs"] if r["stable"] else np.inf); pu.append(r["peak_u"]); ru.append(r["rms_u"])
        dm.append(delay_margin(pl, K, phi))
    out.update(worst_peak_dP=max(pk), mean_IAE=float(np.mean(iae)), worst_settle_abs=max(st), peak_effort=max(pu), worst_rms_effort=max(ru), min_delay_margin_ms=1e3 * min(dm),
               **{f"peak_dP_SCR{s}": v for s, v in zip(tdm["SCR"], pk)}, **{f"settle_SCR{s}": v for s, v in zip(tdm["SCR"], st)},
               **{f"delay_margin_ms_SCR{s}": 1e3 * v for s, v in zip(tdm["SCR"], dm)})
    return out


def stage_metrics():
    G = np.load(RESJ + "J2_grid.npz")
    Ks, phis = G["K"], G["phi"]
    tasks = [(float(K), float(p)) for K in Ks for p in phis]
    t0 = time.perf_counter()
    with Pool(2) as pool: rows = pool.map(metrics_task, tasks, chunksize=16)
    for r in rows:
        i = int(np.argmin(np.abs(Ks - r["K"]))); j = int(np.argmin(np.abs(phis - r["phi_deg"])))
        r.update(m_U=float(G["m_U"][i, j]), m_nom=float(G["m_nom"][i, j]), zlow_U=float(G["zlow_U"][i, j]), zall_U=float(G["zall_U"][i, j]), maxre_U=float(G["maxre_U"][i, j]))
    with open(RESJ + "J2_grid_metrics.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print("metrics", len(rows), time.perf_counter() - t0, flush=True)


def pareto_mask(F):
    """F: n x k objectives to MINIMISE.  Returns boolean mask of non-dominated rows."""
    n = len(F); nd = np.ones(n, bool)
    for i in range(n):
        if not nd[i]: continue
        dom = np.all(F <= F[i], axis=1) & np.any(F < F[i], axis=1)
        if dom.any(): nd[i] = False
    return nd


# ------------------------------------------------------------------------------------------------ design selection A, schedule B
def stage_select_and_schedule():
    G = np.load(RESJ + "J2_grid.npz"); Ks, phis = G["K"], G["phi"]
    R = list(csv.DictReader(open(RESJ + "J2_grid_metrics.csv")))
    eff_ok = np.zeros(G["m_U"].shape, bool)
    for r in R:
        i = int(np.argmin(np.abs(Ks - float(r["K"])))); j = int(np.argmin(np.abs(phis - float(r["phi_deg"]))))
        eff_ok[i, j] = float(r["peak_effort"]) <= CONFIG["constraints"]["peak_effort_max_pu"]
    Mc = np.where(eff_ok, G["m_U"], -np.inf)
    i, j = np.unravel_index(np.argmax(Mc), Mc.shape)
    ds = CONFIG["design_set"]; plants = plant_set(ds["SCR"]); Tds = [x * 1e-3 for x in ds["Td_ms"]]
    t0 = time.perf_counter()
    Kr, pr, M, ZL, ZA, MR, W = refine_around(float(Ks[i]), float(phis[j]), plants, Tds)
    # effort check on refined candidates (linear, nominal): keep best feasible
    order = np.dstack(np.unravel_index(np.argsort(-M, axis=None), M.shape))[0]
    chosen = None
    for (a, b_) in order[:50]:
        mt = metrics_task((float(Kr[a]), float(pr[b_])))
        if mt["peak_effort"] <= CONFIG["constraints"]["peak_effort_max_pu"]:
            chosen = dict(K=float(Kr[a]), phi_deg=float(pr[b_]), m_U=float(M[a, b_]), zlow_U=float(ZL[a, b_]), zall_U=float(ZA[a, b_]), maxre_U=float(MR[a, b_]),
                          worst_case=str(W[a][b_]), metrics=mt); break
    t_A = time.perf_counter() - t0
    out = dict(A_robust_fixed=dict(coarse=dict(K=float(Ks[i]), phi_deg=float(phis[j]), m_U=float(G["m_U"][i, j])), refined=chosen, wall_s_refine=t_A))
    # ---------------- B: robust schedule
    sched = []
    for node in CONFIG["schedule_B"]["nodes"]:
        t1 = time.perf_counter()
        pls = plant_set([node * f for f in (0.9, 1.0, 1.1)]); _prewarm(pls)
        Mn, ZLn, ZAn, MRn, Wn = robust_grid(Ks, phis, pls, Tds)
        a0, b0 = np.unravel_index(np.argmax(Mn), Mn.shape)
        Kr2, pr2, M2, ZL2, ZA2, MR2, W2 = refine_around(float(Ks[a0]), float(phis[b0]), pls, Tds)
        a, b_ = np.unravel_index(np.argmax(M2), M2.shape)
        sched.append(dict(SCR=node, K=float(Kr2[a]), phi_deg=float(pr2[b_]), m_local=float(M2[a, b_]), zlow=float(ZL2[a, b_]), zall=float(ZA2[a, b_]),
                          worst_case=str(W2[a][b_]), coarse=dict(K=float(Ks[a0]), phi_deg=float(phis[b0]), m=float(Mn[a0, b0])), wall_s=time.perf_counter() - t1))
        print("node", sched[-1], flush=True)
    out["B_robust_schedule"] = sched
    json.dump(out, open(RESJ + "J2_designs.json", "w"), indent=1, default=str)
    print(json.dumps(out, indent=1, default=str)[:2500], flush=True)


def supervisory_task(scr):
    """Robust retuning at a frozen SCR (known exactly): same grid + refinement, local set {SCR} x other uncertainties."""
    ds = CONFIG["design_set"]; Tds = [x * 1e-3 for x in ds["Td_ms"]]
    Ks, phis = grid_axes(); pls = plant_set([scr])
    t0 = time.perf_counter()
    best = (-np.inf, None, None)
    res = [robust_eval_phi((phi, Ks, pls, Tds)) for phi in phis]
    M = np.array([r_[1] for r_ in res]).T
    a0, b0 = np.unravel_index(np.argmax(M), M.shape)
    r = CONFIG["refine"]
    Kr = np.round(np.arange(max(KB[0], Ks[a0] - r["K_halfwidth"]), min(KB[1], Ks[a0] + r["K_halfwidth"]) + 1e-9, r["K_step"]), 4)
    pr = np.round(np.arange(max(PB[0], phis[b0] - r["phi_halfwidth"]), min(PB[1], phis[b0] + r["phi_halfwidth"]) + 1e-9, r["phi_step"]), 4)
    res = [robust_eval_phi((phi, Kr, pls, Tds)) for phi in pr]
    M2 = np.array([r_[1] for r_ in res]).T
    a, b_ = np.unravel_index(np.argmax(M2), M2.shape)
    return dict(SCR=scr, K=float(Kr[a]), phi_deg=float(pr[b_]), m_local=float(M2[a, b_]), wall_s=time.perf_counter() - t0)


def stage_supervisory():
    scrs = CONFIG["evaluation_set"]["SCR"]
    with Pool(2) as pool: rows = pool.map(supervisory_task, scrs, chunksize=1)
    json.dump(rows, open(RESJ + "J2_supervisory.json", "w"), indent=1)
    print("supervisory done", len(rows), flush=True)


# ------------------------------------------------------------------------------------------------ evaluation
def classical_adaptive_theta(scr):
    """Phase C equality-target adaptation (Pade1 model, as designed in Phases C-E), cold start at this SCR."""
    from metrics import plant as plantC, baseline_modes, THETA0
    from adaptive import adapt_solver, classical_solver
    pl = plantC(scr); lP0, lC0 = baseline_modes(pl, THETA0[0], THETA0[1])
    th, _, _, log = adapt_solver(pl, THETA0.copy(), lP0, lC0, classical_solver)
    return [float(th[0]), float(th[1])]


def design_table():
    D = json.load(open(RESJ + "J2_designs.json")); S = json.load(open(RESJ + "J2_supervisory.json"))
    nodes = D["B_robust_schedule"]
    def sched(scr_est):
        xs = [n["SCR"] for n in nodes]
        return [float(np.interp(scr_est, xs, [n["K"] for n in nodes])), float(np.interp(scr_est, xs, [n["phi_deg"] for n in nodes]))]
    sup = {round(r["SCR"], 2): [r["K"], r["phi_deg"]] for r in S}
    A = D["A_robust_fixed"]["refined"]; A2 = D["A2_nominal_perf_robust_stability_POSTHOC"]["refined"]
    n2 = D.get("B2_schedule_nominal_perf_robust_stability_POSTHOC", {}).get("nodes")
    def sched2(scr_est):
        xs = [n["SCR"] for n in n2]
        return [float(np.interp(scr_est, xs, [n["K"] for n in n2])), float(np.interp(scr_est, xs, [n["phi_deg"] for n in n2]))]
    return dict(sched=sched, sup=sup, A=[A["K"], A["phi_deg"]], A2=[A2["K"], A2["phi_deg"]], sched2=(sched2 if n2 else None))


def eval_task(args):
    name, scr, err, theta_of_scr = args
    ev = CONFIG["evaluation_set"]; rows = []
    th = theta_of_scr
    for wn in ev["wn_mult"]:
        for xr in ev["XR"]:
            for ac in ev["alpha_c_mult"]:
                pl = plant(scr, wn, xr, ac)
                for Tdm in ev["Td_ms"]:
                    if th is None:
                        lam = np.linalg.eigvals(pl[0])
                    else:
                        A0, E, _ = cl_parts(pl, controller(th[1], Td=Tdm * 1e-3)); lam = np.linalg.eigvals(A0 + th[0] * E)
                    d = damping_metrics(lam)
                    rows.append(dict(controller=name, SCR=scr, sched_error=err, wn_mult=wn, XR=xr, alpha_c_mult=ac, Td_ms=Tdm,
                                     K=(th[0] if th else np.nan), phi_deg=(th[1] if th else np.nan), stable=bool(d["max_re"] < 0), **d,
                                     meets_spec=bool(d["margin"] >= 0 and d["max_re"] <= -1.0)))
    return rows


def stage_evaluate():
    T = design_table(); ev = CONFIG["evaluation_set"]
    tasks = []
    for scr in ev["SCR"]:
        tasks.append(("open_loop", scr, 0.0, None))
        for nm, th in CONFIG["baselines"].items(): tasks.append((nm, scr, 0.0, th))
        tasks.append(("J2A_robust_fixed", scr, 0.0, T["A"]))
        tasks.append(("J2A2_nominal_perf_robust_stab", scr, 0.0, T["A2"]))
        tasks.append(("classical_adaptive_equality", scr, 0.0, classical_adaptive_theta(scr)))
        tasks.append(("J2B_supervisory_robust_retune", scr, 0.0, T["sup"][round(scr, 2)]))
        for e in ev["scheduling_error"]:
            tasks.append((f"J2B_robust_schedule_err{e:+.1f}", scr, e, T["sched"](scr * (1 + e))))
            if T["sched2"]: tasks.append((f"J2B2_schedule_nomperf_err{e:+.1f}", scr, e, T["sched2"](scr * (1 + e))))
    t0 = time.perf_counter()
    with Pool(2) as pool: res = pool.map(eval_task, tasks, chunksize=2)
    rows = [r for rr in res for r in rr]
    with open(RESJ + "J2_evaluation.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print("evaluation rows", len(rows), time.perf_counter() - t0, flush=True)


# ------------------------------------------------------------------------------------------------ nonlinear validation
def nl_task(args):
    name, scr, K, phi = args
    nl = nonlinear_sag(scr, K, phi, Td=1e-3); li = linear_sag(plant(scr), controller(phi, Td=1e-3), K)
    return dict(controller=name, SCR=scr, K=K, phi_deg=phi,
                **{f"nl_{k}": v for k, v in nl.items() if not isinstance(v, np.ndarray)}, **{f"lin_{k}": v for k, v in li.items() if not isinstance(v, np.ndarray)})


def stage_nonlinear():
    T = design_table(); tasks = []
    for scr in CONFIG["time_domain_metrics"]["SCR"]:
        for nm, th in list(CONFIG["baselines"].items()) + [("J2A_robust_fixed", T["A"]), ("J2A2_nominal_perf_robust_stab", T["A2"]), ("J2B_robust_schedule", T["sched"](scr)),
                                                          ("J2B2_schedule_nomperf", T["sched2"](scr)),
                                                          ("J2B_supervisory_robust_retune", T["sup"].get(round(scr, 2), T["sched"](scr))),
                                                          ("classical_adaptive_equality", classical_adaptive_theta(scr))]:
            tasks.append((nm, scr, float(th[0]), float(th[1])))
    with Pool(2) as pool: rows = pool.map(nl_task, tasks, chunksize=1)
    with open(RESJ + "J2_nonlinear_validation.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print("nonlinear rows", len(rows), flush=True)


# ------------------------------------------------------------------------------------------------ decomposition of infeasibility
def stage_decompose():
    """Which uncertainty dimension makes the specification infeasible?  Margin of candidate designs on sub-sets of the design set
    (one dimension at its full design range, the others nominal), with SCR always over the full design range."""
    ds = CONFIG["design_set"]; D = json.load(open(RESJ + "J2_designs.json")) if os.path.exists(RESJ + "J2_designs.json") else None
    cands = dict(CONFIG["baselines"])
    if D: cands["J2A_robust_fixed"] = [D["A_robust_fixed"]["refined"]["K"], D["A_robust_fixed"]["refined"]["phi_deg"]]
    if D and "A2_nominal_perf_robust_stability_POSTHOC" in D:
        cands["J2A2_nominal_perf_robust_stab"] = [D["A2_nominal_perf_robust_stability_POSTHOC"]["refined"]["K"], D["A2_nominal_perf_robust_stability_POSTHOC"]["refined"]["phi_deg"]]
    G = np.load(RESJ + "J2_grid.npz"); i, j = np.unravel_index(np.argmax(G["m_nom"]), G["m_nom"].shape)
    cands["nominal_best_coarse"] = [float(G["K"][i]), float(G["phi"][j])]
    subsets = {"nominal (Td 1 ms)": dict(wn=[1.0], xr=[10.0], ac=[1.0], Td=[1.0]),
               "Td only": dict(wn=[1.0], xr=[10.0], ac=[1.0], Td=ds["Td_ms"]),
               "PLL wn only": dict(wn=ds["wn_mult"], xr=[10.0], ac=[1.0], Td=[1.0]),
               "X/R only": dict(wn=[1.0], xr=ds["XR"], ac=[1.0], Td=[1.0]),
               "current-loop bw only": dict(wn=[1.0], xr=[10.0], ac=ds["alpha_c_mult"], Td=[1.0]),
               "all but Td (Td 1 ms)": dict(wn=ds["wn_mult"], xr=ds["XR"], ac=ds["alpha_c_mult"], Td=[1.0]),
               "full design set": dict(wn=ds["wn_mult"], xr=ds["XR"], ac=ds["alpha_c_mult"], Td=ds["Td_ms"])}
    rows = []
    for cn, th in cands.items():
        for sn, sub in subsets.items():
            pls = [(s, wn, xr, ac) for s in ds["SCR"] for wn in sub["wn"] for xr in sub["xr"] for ac in sub["ac"]]
            r = robust_eval_phi((float(th[1]), np.array([float(th[0])]), pls, [x * 1e-3 for x in sub["Td"]]))
            rows.append(dict(design=cn, K=th[0], phi_deg=th[1], subset=sn, n_closed_loops=len(pls) * len(sub["Td"]), m=float(r[1][0]), zeta_low_min=float(r[2][0]),
                             zeta_all_min=float(r[3][0]), max_re=float(r[4][0]), worst_case=str(r[5][0])))
    with open(RESJ + "J2_infeasibility_decomposition.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    for r in rows: print(r["design"], r["subset"], round(r["m"], 3), round(r["zeta_low_min"], 3), round(r["zeta_all_min"], 3), round(r["max_re"], 1))


# ------------------------------------------------------------------------------------------------ A2 (post-hoc, labelled): nominal performance subject to robust stability
def stage_select_A2():
    """POST-HOC design rule added after the coarse grid showed that no constant (K, phi) is robustly feasible:
    theta_A2 = argmax m_nom (nominal plants, Td = 1 ms) subject to robust STABILITY over the full design set (all closed loops max Re <= -1)
    and peak effort <= 0.05 pu.  Same coarse grid and the same local refinement budget as rule A."""
    R = list(csv.DictReader(open(RESJ + "J2_grid_metrics.csv")))
    ok = [r for r in R if float(r["maxre_U"]) <= -1.0 and float(r["peak_effort"]) <= CONFIG["constraints"]["peak_effort_max_pu"]]
    c = max(ok, key=lambda r: float(r["m_nom"]))
    ds = CONFIG["design_set"]; plants = plant_set(ds["SCR"]); Tds = [x * 1e-3 for x in ds["Td_ms"]]
    nomp = [(s_, 1.0, 10.0, 1.0) for s_ in ds["SCR"]]
    Kr, pr, MU, ZLU, ZAU, MRU, WU = refine_around(float(c["K"]), float(c["phi_deg"]), plants, Tds)
    _, _, MN, ZLN, ZAN, MRN, _ = refine_around(float(c["K"]), float(c["phi_deg"]), nomp, [1e-3])
    cand = np.where(MRU <= -1.0, MN, -np.inf)
    order = np.dstack(np.unravel_index(np.argsort(-cand, axis=None), cand.shape))[0]
    chosen = None
    for (a, b_) in order[:50]:
        if not np.isfinite(cand[a, b_]): break
        mt = metrics_task((float(Kr[a]), float(pr[b_])))
        if mt["peak_effort"] <= CONFIG["constraints"]["peak_effort_max_pu"]:
            chosen = dict(K=float(Kr[a]), phi_deg=float(pr[b_]), m_nom=float(MN[a, b_]), m_U=float(MU[a, b_]), zlow_U=float(ZLU[a, b_]), zall_U=float(ZAU[a, b_]),
                          maxre_U=float(MRU[a, b_]), worst_case_U=str(WU[a][b_]), metrics=mt); break
    D = json.load(open(RESJ + "J2_designs.json"))
    D["A2_nominal_perf_robust_stability_POSTHOC"] = dict(rule=stage_select_A2.__doc__.strip(), coarse=dict(K=float(c["K"]), phi_deg=float(c["phi_deg"]), m_nom=float(c["m_nom"])), refined=chosen)
    json.dump(D, open(RESJ + "J2_designs.json", "w"), indent=1, default=str)
    print(json.dumps(D["A2_nominal_perf_robust_stability_POSTHOC"], indent=1, default=str)[:1500])


def stage_schedule_A2():
    """POST-HOC, symmetric to rule A2: robust schedule B2.  At each node: theta = argmax nominal margin at the node (nominal plant, Td = 1 ms)
    subject to robust stability (max Re <= -1) over the node's local set (SCR x{0.9,1,1.1}, other uncertainties as the design set) and
    peak effort <= 0.05 pu at the node.  Same coarse grid + refinement budget as B."""
    ds = CONFIG["design_set"]; Tds = [x * 1e-3 for x in ds["Td_ms"]]; Ks, phis = grid_axes(); out = []
    for node in CONFIG["schedule_B"]["nodes"]:
        t1 = time.perf_counter()
        pls = plant_set([node * f for f in (0.9, 1.0, 1.1)]); _prewarm(pls)
        _, _, _, MRU, _ = robust_grid(Ks, phis, pls, Tds)
        MN, _, _, _, _ = robust_grid(Ks, phis, [(node, 1.0, 10.0, 1.0)], [1e-3])
        cand = np.where(MRU <= -1.0, MN, -np.inf); a0, b0 = np.unravel_index(np.argmax(cand), cand.shape)
        Kr, pr, _, _, _, MRU2, _ = refine_around(float(Ks[a0]), float(phis[b0]), pls, Tds)
        _, _, MN2, ZL2, ZA2, _, _ = refine_around(float(Ks[a0]), float(phis[b0]), [(node, 1.0, 10.0, 1.0)], [1e-3])
        cand2 = np.where(MRU2 <= -1.0, MN2, -np.inf)
        order = np.dstack(np.unravel_index(np.argsort(-cand2, axis=None), cand2.shape))[0]
        chosen = None
        for (a, b_) in order[:50]:
            if not np.isfinite(cand2[a, b_]): break
            r = linear_sag(plant(node), controller(float(pr[b_]), Td=1e-3), float(Kr[a]))
            if r["peak_u"] <= CONFIG["constraints"]["peak_effort_max_pu"]:
                chosen = dict(SCR=node, K=float(Kr[a]), phi_deg=float(pr[b_]), m_nom_node=float(MN2[a, b_]), zlow_nom=float(ZL2[a, b_]), zall_nom=float(ZA2[a, b_]),
                              maxre_local=float(MRU2[a, b_]), wall_s=time.perf_counter() - t1); break
        out.append(chosen); print("B2 node", chosen, flush=True)
    D = json.load(open(RESJ + "J2_designs.json")); D["B2_schedule_nominal_perf_robust_stability_POSTHOC"] = dict(rule=stage_schedule_A2.__doc__.strip(), nodes=out)
    json.dump(D, open(RESJ + "J2_designs.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    {"grid": stage_grid, "metrics": stage_metrics, "select": stage_select_and_schedule, "supervisory": stage_supervisory,
     "evaluate": stage_evaluate, "nonlinear": stage_nonlinear, "decompose": stage_decompose, "selectA2": stage_select_A2, "scheduleA2": stage_schedule_A2}[sys.argv[1]]()

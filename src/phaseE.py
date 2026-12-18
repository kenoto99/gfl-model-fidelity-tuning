"""
Phase E driver: closed-loop integration of the solvers, fair comparison with a gain schedule, solver-error propagation.
    python3 -I src/phaseE.py main          # cases 0-4 on the Phase C SCR sequence, schedule design      (~1 min)
    python3 -I src/phaseE.py propagation   # E5a: one-step error propagation, 8 systems x 7 solvers x 30 seeds (~20 min, 2 procs)
    python3 -I src/phaseE.py sequences     # E5b: full SCR sequence in the loop, 7 solvers x 30 seeds         (~25 min, 2 procs)
    python3 -I src/phaseE.py uncertainty   # E5c: reference scale of plant-model uncertainty at fixed theta     (~1 min)
    python3 -I src/phaseE.py summarise     # aggregate tables -> results/phaseE_summary.json
Update class: every "update" is an OFFLINE / SUPERVISORY parameter update computed at an independently solved operating point,
warm-started from the previous parameters.  Nothing here is a continuous real-time adaptive simulation and no embedded timing is claimed.
"""
import sys, os, json, csv, time
_HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(_HERE, "..", "results") + os.sep
sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
from metrics import *
from solvers import *

UPDATE_CLASS = "offline/supervisory parameter update at independently solved operating point (not continuous real-time)"
SCHED_NODES = [1.25, 1.5, 2.0, 3.0]
SCHED_NODES_DENSE = [1.25, 1.3, 1.4, 1.5, 1.6, 2.0, 2.5, 3.0]
VARIANTS = [("exact", None)] + [("binom", S) for S in [1024, 4096, 16384, 65536, 262144, 1048576]]
N_SEEDS = 30
TOL_SPEC = 2e-3
CASE_NAMES = {0: "open_loop", 1: "fixed_SSDC_K0.825", 2: "classical_adaptive", 3: "VQLS_adaptive_statevector", 4: "gain_scheduled_4node", 5: "gain_scheduled_8node"}


def spec_met(m):
    return bool(m["zeta_P"] >= ZP_T - TOL_SPEC and m["zeta_C"] >= ZC_T - TOL_SPEC and m["max_re"] <= SIG_GUARD)


def seed_of(*parts):
    return int(np.random.SeedSequence([int(x) for x in parts]).generate_state(1)[0] % (2 ** 31 - 1))


def sid_num(sid): return sum(ord(c) * (k + 1) for k, c in enumerate(sid))


def metrics_row(case, scr, theta, path_index, extra=None):
    pl = plant(scr)
    if case == 0:
        m = open_loop_summary(pl)
    else:
        lP, lC = tracked_modes(pl, theta)
        m = modal_summary(pl, theta, lP, lC)
    row = dict(case=case, case_name=CASE_NAMES[case], path_index=path_index, SCR=scr,
               K=(float(theta[0]) if case else np.nan), phi_deg=(float(theta[1]) if case else np.nan),
               sigma_P=m["sigma_P"], f_P_Hz=m["f_P_Hz"], zeta_P=m["zeta_P"], sigma_C=m["sigma_C"], f_C_Hz=m["f_C_Hz"], zeta_C=m["zeta_C"],
               max_re=m["max_re"], n_unstable=m["n_unstable"], min_zeta_all=m["min_zeta_all"], stability_margin=-m["max_re"],
               spec_met=(spec_met(m) if case else False))
    if extra: row.update(extra)
    return row, m


def seq_rows(case, seq):
    rows = []
    for i, rec in enumerate(seq):
        log = rec["log"]
        extra = dict(update_class=UPDATE_CLASS, theta_before_K=rec["theta_before"][0], theta_before_phi=rec["theta_before"][1],
                     n_solves=rec["n_solves"], iterations=rec["iterations"], converged=rec["converged"], stalled=rec["stalled"],
                     n_rejected_candidates=int(sum(l.get("rejected_candidates", 0) for l in log)),
                     max_solver_rel_residual=float(max([l.get("solver_rel_residual", 0.0) for l in log] or [0.0])),
                     nfev_total=int(sum(l.get("solver_info", {}).get("nfev", 0) for l in log)),
                     t_solver_s=float(sum(l.get("t_solver_wall", 0.0) for l in log)),
                     t_update_total_s=float(sum(l.get("t_assembly", 0.0) + l.get("t_solver_wall", 0.0) + l.get("t_accept", 0.0) for l in log)))
        row, _ = metrics_row(case, rec["SCR"], rec["theta_after"], i, extra)
        rows.append(row)
    return rows


# ------------------------------------------------------------------------------------------------------------ main stage
def main():
    out = {}
    sched4, t4 = design_schedule(SCHED_NODES); sched8, t8 = design_schedule(SCHED_NODES_DENSE)
    out["schedule_4node"] = dict(nodes=sched4, offline_wall_time_s=t4, interpolation="linear in SCR for K and phi (clamped)")
    out["schedule_8node"] = dict(nodes=sched8, offline_wall_time_s=t8, interpolation="linear in SCR for K and phi (clamped)")
    rows = []
    # case 0 / 1 / 4 / 5 at each path SCR
    for i, scr in enumerate(PATH):
        rows.append(metrics_row(0, scr, None, i)[0])
        rows.append(metrics_row(1, scr, THETA0, i)[0])
        th4 = schedule_theta([n["SCR"] for n in sched4], [[n["K"], n["phi_deg"]] for n in sched4], scr)
        th8 = schedule_theta([n["SCR"] for n in sched8], [[n["K"], n["phi_deg"]] for n in sched8], scr)
        rows.append(metrics_row(4, scr, th4, i, dict(update_class="precomputed schedule lookup; no online solve", n_solves=0))[0])
        rows.append(metrics_row(5, scr, th8, i, dict(update_class="precomputed schedule lookup; no online solve", n_solves=0))[0])
    # case 2 classical adaptive, case 3 VQLS (statevector, COBYLA, seed 0)
    seq2 = run_sequence(classical_solver)
    seq3 = run_sequence(make_vqls_solver("exact", None, "COBYLA", seed=0))
    rows += seq_rows(2, seq2) + seq_rows(3, seq3)
    rows.sort(key=lambda r: (r["path_index"], r["case"]))
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(RES + "phaseE_controller_comparison.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    # equivalence of cases 2 and 3 (same acceptance rules, solver differs)
    out["case2_vs_case3"] = dict(
        max_abs_theta_diff=float(max(np.abs(np.array(a["theta_after"]) - np.array(b["theta_after"])).max() for a, b in zip(seq2, seq3))),
        iterations_equal=[a["iterations"] == b["iterations"] for a, b in zip(seq2, seq3)],
        max_abs_zeta_diff=float(max(max(abs(a["zP_after"] - b["zP_after"]), abs(a["zC_after"] - b["zC_after"])) for a, b in zip(seq2, seq3))))
    # hysteresis between first and second visit of the same SCR
    hyst = {}
    for scr in [3.0, 2.0, 1.4]:
        idx = [i for i, s in enumerate(seq2) if s["SCR"] == scr]
        hyst[str(scr)] = dict(theta_visit1=seq2[idx[0]]["theta_after"], theta_visit2=seq2[idx[1]]["theta_after"],
                              max_abs_diff=float(np.abs(np.array(seq2[idx[0]]["theta_after"]) - np.array(seq2[idx[1]]["theta_after"])).max()))
    out["hysteresis_classical_adaptive"] = hyst
    out["spec"] = dict(zeta_P_target=ZP_T, zeta_C_target=ZC_T, tol=TOL_SPEC, sigma_guard=SIG_GUARD)
    # schedule interpolation quality = how far the interpolated theta is from the adaptive theta at the SCR
    jb = []
    for scr in [1.3, 1.4, 1.6, 2.5]:
        pl = plant(scr); lP0, lC0 = baseline_modes(pl, THETA0[0], THETA0[1])
        th_ad, lP, lC, log = adapt_solver(pl, THETA0.copy(), lP0, lC0, classical_solver)
        th4 = schedule_theta([n["SCR"] for n in sched4], [[n["K"], n["phi_deg"]] for n in sched4], scr)
        jb.append(dict(SCR=scr, theta_adaptive=th_ad.tolist(), theta_sched4=th4.tolist(), dK=float(th4[0] - th_ad[0]), dphi_deg=float(th4[1] - th_ad[1])))
    out["schedule4_interpolation_vs_adaptive_cold_start"] = jb
    json.dump(out, open(RES + "phaseE_main.json", "w"), indent=1, default=float)
    json.dump(dict(classical=seq2, vqls_exact=seq3), open(RES + "phaseE_sequences_case2_case3.json", "w"), default=float)
    print("main done")


# ------------------------------------------------------------------------------------------------------------ E5a one-step propagation
_CACHE = {}


def _sys_ctx(sid, scr, theta):
    if sid not in _CACHE:
        pl = plant(scr); lP0, lC0 = baseline_modes(pl, THETA0[0], THETA0[1])
        lP, lC = modes_at(pl, np.array(theta), lP0, lC0, n=60)
        _CACHE[sid] = (pl, lP, lC)
    return _CACHE[sid]


def _apply(pl, th, lP, lC, s):
    dth = np.asarray(s) * np.array([1.0, 10.0])
    f = min(1.0, 0.4 / max(abs(dth[0]), 1e-12), 10.0 / max(abs(dth[1]), 1e-12)); dth = dth * f
    cand = th + dth
    nlP = track_to(pl, th, cand, lP, n=20); nlC = track_to(pl, th, cand, lC, n=20)
    lam = np.linalg.eigvals(Acl(pl, cand))
    return dict(theta=cand, zP=float(zt(nlP)), zC=float(zt(nlC)), max_re=float(lam.real.max()), admissible=bool(admissible(pl, cand)), f=float(f))


def run_onestep(task):
    sid, Ms, r, scr, theta, mode, shots, seed = task
    pl, lP, lC = _sys_ctx(sid, scr, theta); th = np.array(theta)
    s_ref = np.linalg.solve(Ms, r)
    if mode == "classical":
        s_v, info = s_ref.copy(), dict(nfev=0)
    else:
        s_v, info = make_vqls_solver(mode, shots, "COBYLA", seed=seed_of(sid_num(sid), 7, shots or 0, seed))(Ms, r)
    ref = _apply(pl, th, lP, lC, s_ref); v = _apply(pl, th, lP, lC, s_v)
    return dict(system=sid, SCR=scr, solver=("exact" if mode == "exact" else f"sampled_{shots}"), mode=mode, shots=shots or 0, seed=seed,
                dK_ref=float(s_ref[0]), dphi_deg_ref=float(10 * s_ref[1]), dK=float(s_v[0]), dphi_deg=float(10 * s_v[1]),
                rel_solution_error=float(np.linalg.norm(s_v - s_ref) / np.linalg.norm(s_ref)),
                dK_error=float(abs(s_v[0] - s_ref[0])), dphi_error_deg=float(10 * abs(s_v[1] - s_ref[1])),
                zP_ref=ref["zP"], zC_ref=ref["zC"], zP_v=v["zP"], zC_v=v["zC"],
                dzP=v["zP"] - ref["zP"], dzC=v["zC"] - ref["zC"], dmax_re=v["max_re"] - ref["max_re"],
                max_re_ref=ref["max_re"], max_re_v=v["max_re"], admissible_ref=ref["admissible"], admissible_v=v["admissible"],
                trust_scale_ref=ref["f"], trust_scale_v=v["f"], nfev=info.get("nfev", 0))


def propagation():
    z = np.load(RES + "phaseD_systems.npz")
    ids, Ms, r, SCR, grp, theta = z["ids"], z["Ms"], z["r"], z["SCR"], z["group"], z["theta"]
    tasks = []
    for k in range(len(ids)):
        if str(grp[k]) == "path": continue
        for (mode, S) in VARIANTS:
            for i in range(N_SEEDS):
                tasks.append((str(ids[k]), Ms[k], r[k], float(SCR[k]), theta[k].tolist(), mode, S, i))
    print("tasks", len(tasks), flush=True)
    t0 = time.perf_counter(); rows = []
    with Pool(2) as pool:
        for n, row in enumerate(pool.imap_unordered(run_onestep, tasks, chunksize=6)):
            rows.append(row)
            if (n + 1) % 200 == 0: print(n + 1, time.perf_counter() - t0, flush=True)
    rows.sort(key=lambda r_: (r_["system"], r_["mode"], r_["shots"], r_["seed"]))
    with open(RES + "phaseE_solver_error_propagation.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print("propagation done", time.perf_counter() - t0)


# ------------------------------------------------------------------------------------------------------------ E5b sequences in the loop
_REF = {}


def run_seq(task):
    mode, shots, seed = task
    if "cl" not in _REF: _REF["cl"] = run_sequence(classical_solver)
    ref = _REF["cl"]
    t0 = time.perf_counter()
    seq = run_sequence(make_vqls_solver(mode, shots, "COBYLA", seed=seed_of(11, shots or 0, seed)))
    wall = time.perf_counter() - t0
    dth = np.array([np.abs(np.array(a["theta_after"]) - np.array(b["theta_after"])) for a, b in zip(seq, ref)])
    logs = [l for s in seq for l in s["log"]]
    return dict(solver=("exact" if mode == "exact" else f"sampled_{shots}"), mode=mode, shots=shots or 0, seed=seed,
                n_steps_stalled=int(sum(s["stalled"] for s in seq)), n_steps_not_converged=int(sum(not s["converged"] for s in seq)),
                total_solves=int(sum(s["n_solves"] for s in seq)), total_iterations=int(sum(s["iterations"] for s in seq)),
                ref_total_iterations=int(sum(s["iterations"] for s in ref)),
                total_rejected_candidates=int(sum(l.get("rejected_candidates", 0) for l in logs)),
                total_nfev=int(sum(l.get("solver_info", {}).get("nfev", 0) for l in logs)),
                max_dK_vs_classical=float(dth[:, 0].max()), max_dphi_deg_vs_classical=float(dth[:, 1].max()),
                max_zP_err_final=float(max(abs(s["zP_after"] - ZP_T) for s in seq)), max_zC_err_final=float(max(abs(s["zC_after"] - ZC_T) for s in seq)),
                worst_max_re_final=float(max(s["max_real_pole_after"] for s in seq)),
                any_final_state_violates_guard=bool(any(s["max_real_pole_after"] > SIG_GUARD for s in seq)),
                max_solver_rel_residual=float(max([l.get("solver_rel_residual", 0.0) for l in logs] or [0.0])),
                median_t_solver_s=float(np.median([l["t_solver_wall"] for l in logs if "t_solver_wall" in l] or [np.nan])), wall_s=wall)


def sequences():
    tasks = [(m, S, i) for (m, S) in VARIANTS for i in range(N_SEEDS)]
    tasks.sort(key=lambda t: -(t[1] or 0))
    print("tasks", len(tasks), flush=True)
    t0 = time.perf_counter(); rows = []
    with Pool(2) as pool:
        for n, row in enumerate(pool.imap_unordered(run_seq, tasks, chunksize=1)):
            rows.append(row)
            if (n + 1) % 10 == 0: print(n + 1, time.perf_counter() - t0, flush=True)
    rows.sort(key=lambda r_: (r_["mode"], r_["shots"], r_["seed"]))
    with open(RES + "phaseE_sequence_robustness.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print("sequences done", time.perf_counter() - t0)


# ------------------------------------------------------------------------------------------------------------ E5c plant-model uncertainty reference
PERTS = [("SCR x0.90", dict(scr=0.90)), ("SCR x1.10", dict(scr=1.10)), ("SCR x0.95", dict(scr=0.95)), ("SCR x1.05", dict(scr=1.05)),
         ("PLL wn x0.90", dict(wn_pll=0.9)), ("PLL wn x1.10", dict(wn_pll=1.1)),
         ("current-loop bw x0.90", dict(alpha_c=0.9)), ("current-loop bw x1.10", dict(alpha_c=1.1))]


def perturbed_modes(scr, theta, pert, n=12):
    pl0 = plant(scr); lP, lC = tracked_modes(pl0, theta)
    th = np.asarray(theta, float)
    for t in np.linspace(0, 1, n + 1)[1:]:
        over = {}; scr_t = scr
        for k, f in pert.items():
            fac = 1 + t * (f - 1)
            if k == "scr": scr_t = scr * fac
            else: over[k] = DEFAULTS[k] * fac
        pl = plant_over(scr_t, **over)
        lam = np.linalg.eigvals(Acl(pl, th)); lP, lC = nearest(lam, lP), nearest(lam, lC)
    return lP, lC, float(np.linalg.eigvals(Acl(pl, th)).real.max())


def uncertainty():
    seq = run_sequence(classical_solver); rows = []
    for rec in seq[:7]:       # descending pass: 3.0 ... 1.25
        scr, th = rec["SCR"], np.array(rec["theta_after"]); pl0 = plant(scr)
        lP0, lC0 = tracked_modes(pl0, th); z0 = np.array([zt(lP0), zt(lC0)])
        for name, pert in PERTS:
            lP, lC, mre = perturbed_modes(scr, th, pert)
            rows.append(dict(SCR=scr, K=th[0], phi_deg=th[1], perturbation=name, zeta_P=float(zt(lP)), zeta_C=float(zt(lC)),
                             dzeta_P=float(zt(lP) - z0[0]), dzeta_C=float(zt(lC) - z0[1]), max_re=mre))
    json.dump(rows, open(RES + "phaseE_model_uncertainty_reference.json", "w"), indent=1, default=float)
    print("uncertainty done")


# ------------------------------------------------------------------------------------------------------------ summarise
def summarise():
    from collections import defaultdict
    S = {}
    prop = list(csv.DictReader(open(RES + "phaseE_solver_error_propagation.csv")))
    g = defaultdict(list)
    for r in prop: g[r["solver"]].append(r)
    def pc(a, p): return float(np.percentile(a, p))
    S["one_step"] = {}
    for sv, rr in g.items():
        f = lambda k: np.array([float(x[k]) for x in rr])
        S["one_step"][sv] = dict(n=len(rr), rel_sol_err_median=pc(f("rel_solution_error"), 50), rel_sol_err_p95=pc(f("rel_solution_error"), 95), rel_sol_err_max=float(f("rel_solution_error").max()),
                                 dK_err_median=pc(f("dK_error"), 50), dK_err_max=float(f("dK_error").max()),
                                 dphi_err_deg_median=pc(f("dphi_error_deg"), 50), dphi_err_deg_max=float(f("dphi_error_deg").max()),
                                 abs_dzP_median=pc(np.abs(f("dzP")), 50), abs_dzP_p95=pc(np.abs(f("dzP")), 95), abs_dzP_max=float(np.abs(f("dzP")).max()),
                                 abs_dzC_median=pc(np.abs(f("dzC")), 50), abs_dzC_p95=pc(np.abs(f("dzC")), 95), abs_dzC_max=float(np.abs(f("dzC")).max()),
                                 abs_dmax_re_max=float(np.abs(f("dmax_re")).max()),
                                 n_inadmissible_v=int(sum(x["admissible_v"] == "False" for x in rr)), n_inadmissible_ref=int(sum(x["admissible_ref"] == "False" for x in rr)),
                                 n_sign_flips=int(sum((float(x["dK"]) * float(x["dK_ref"]) < 0) or (float(x["dphi_deg"]) * float(x["dphi_deg_ref"]) < 0) for x in rr)))
    sq = list(csv.DictReader(open(RES + "phaseE_sequence_robustness.csv")))
    g = defaultdict(list)
    for r in sq: g[r["solver"]].append(r)
    S["sequences"] = {}
    for sv, rr in g.items():
        f = lambda k: np.array([float(x[k]) for x in rr])
        S["sequences"][sv] = dict(n=len(rr), n_sequences_with_any_stall=int(sum(float(x["n_steps_stalled"]) > 0 for x in rr)),
                                  n_sequences_with_nonconverged_step=int(sum(float(x["n_steps_not_converged"]) > 0 for x in rr)),
                                  total_iterations_median=pc(f("total_iterations"), 50), total_iterations_max=float(f("total_iterations").max()), ref_total_iterations=float(f("ref_total_iterations")[0]),
                                  rejected_median=pc(f("total_rejected_candidates"), 50), rejected_max=float(f("total_rejected_candidates").max()),
                                  max_dK_vs_classical_median=pc(f("max_dK_vs_classical"), 50), max_dK_vs_classical_max=float(f("max_dK_vs_classical").max()),
                                  max_dphi_deg_vs_classical_median=pc(f("max_dphi_deg_vs_classical"), 50), max_dphi_deg_vs_classical_max=float(f("max_dphi_deg_vs_classical").max()),
                                  max_zP_err_final_max=float(f("max_zP_err_final").max()), max_zC_err_final_max=float(f("max_zC_err_final").max()),
                                  worst_max_re_final=float(f("worst_max_re_final").max()),
                                  n_sequences_final_state_violates_guard=int(sum(x["any_final_state_violates_guard"] == "True" for x in rr)),
                                  median_t_solver_s=pc(f("median_t_solver_s"), 50), total_nfev_median=pc(f("total_nfev"), 50))
    json.dump(S, open(RES + "phaseE_summary.json", "w"), indent=1)
    print("summary done")


if __name__ == "__main__":
    {"main": main, "propagation": propagation, "sequences": sequences, "uncertainty": uncertainty, "summarise": summarise}[sys.argv[1]]()

"""
Phase F driver: reproducible numerical validation of the five controller cases (+ gain-only ablation).
    python3 -I src/phaseF.py modal        # F2  full spectra, tracked modes                      (~1 min)
    python3 -I src/phaseF.py timedomain   # F3  nonlinear sag test, 5 SCR x 7 controllers         (~2 min, 2 procs)
    python3 -I src/phaseF.py robustness   # F4  parameter-variation study (modal + nonlinear corners)  (~10 min, 2 procs)
    python3 -I src/phaseF.py timing       # F5  computational benchmarking (run on an otherwise idle machine)
    python3 -I src/phaseF.py ablation     # F6  ablation table from the above
Plant equations (vsc_model.py) and the sag disturbance (E: 1.0 -> 0.97 pu for 100 ms) are those of Phases A-C.  Controller designs
(theta) come from results/phaseE_*.json (computed on the NOMINAL model); robustness runs evaluate them on perturbed 'true' plants.
"""
import sys, os, json, csv, time, platform
_HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(_HERE, "..", "results") + os.sep
sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
from metrics import *

LIM = 0.10                 # actuation limit on delta i_d* (pu)  [Phase B]
I_LIMIT = 1.10             # ILLUSTRATIVE converter current limit used only to flag violations (assumption, not a rating)
SCR_GRID = [1.25, 1.3, 1.4, 1.6, 2.0, 2.5, 3.0]
SCR_TD = [1.25, 1.4, 1.6, 2.0, 3.0]
SAMPLED_VARIANT = ("binom", 16384)


# ---------------------------------------------------------------------------------------------------------- controller designs
def designs():
    """theta per case and SCR (first, descending visit of the Phase E sequence for adaptive cases)."""
    J = json.load(open(RES + "phaseE_sequences_case2_case3.json"))
    M = json.load(open(RES + "phaseE_main.json"))
    first2, first3 = {}, {}
    for rec in J["classical"]: first2.setdefault(rec["SCR"], rec["theta_after"])
    for rec in J["vqls_exact"]: first3.setdefault(rec["SCR"], rec["theta_after"])
    n4 = M["schedule_4node"]["nodes"]; n8 = M["schedule_8node"]["nodes"]
    d = {}
    for scr in SCR_GRID:
        d[scr] = {1: THETA0.tolist(), 2: first2[scr], 3: first3[scr],
                  4: schedule_theta([n["SCR"] for n in n4], [[n["K"], n["phi_deg"]] for n in n4], scr).tolist(),
                  5: schedule_theta([n["SCR"] for n in n8], [[n["K"], n["phi_deg"]] for n in n8], scr).tolist()}
    return d


def gain_only_K(scr):
    """Ablation B: converged 1-D gain adaptation (phi = 0): K such that tracked zeta_P = target, bracketed in [KB]. Returns (K, found)."""
    pl = plant(scr); lP0, lC0 = baseline_modes(pl, THETA0[0], THETA0[1])
    f = lambda K: zt(track_to(pl, THETA0, np.array([K, 0.0]), lP0, n=60)) - ZP_T
    try:
        K = brentq(f, 0.30, 3.0, xtol=1e-10)
        return float(K), True
    except ValueError:
        return float(np.nan), False


CASES_F = {0: "open_loop", 1: "fixed_SSDC", 2: "classical_adaptive", 3: "VQLS_adaptive_statevector", 4: "gain_scheduled_4node",
           5: "gain_scheduled_8node", 6: "gain_only_adaptive"}


def theta_for(case, scr, D):
    if case == 6:
        K, ok = gain_only_K(scr); return np.array([K, 0.0])
    return np.array(D[scr][case], float)


# ---------------------------------------------------------------------------------------------------------- F2 modal
def gain_margins(pl, th, ms=np.geomspace(0.05, 20.0, 400)):
    """Multiplicative gain margins: the contiguous interval of m containing m = 1 for which A_cl(m*K, phi) has all Re(lambda) < 0.
    Returns (lower, upper); lower = 0.05 and upper = 20 mean 'not reached within the scanned range'."""
    stable = np.array([np.linalg.eigvals(Acl(pl, [m * th[0], th[1]])).real.max() < 0 for m in ms])
    i0 = int(np.argmin(np.abs(ms - 1.0)))
    if not stable[i0]: return float("nan"), float("nan")
    lo = i0
    while lo > 0 and stable[lo - 1]: lo -= 1
    hi = i0
    while hi < len(ms) - 1 and stable[hi + 1]: hi += 1
    return float(ms[lo]), float(ms[hi])


def modal():
    D = designs(); rows = []; summ = []
    for scr in SCR_GRID:
        pl = plant(scr)
        for case in CASES_F:
            if case == 0:
                lam = np.linalg.eigvals(pl[0]); lP = lC = None; K = phi = np.nan
                cx = lam[lam.imag > 1e-6]; crit = min(cx, key=lambda l: -l.real / abs(l))
            else:
                th = theta_for(case, scr, D); K, phi = th
                lP, lC = tracked_modes(pl, th); lam = np.linalg.eigvals(Acl(pl, th)); crit = None
            gml, gmu = (float("nan"), float("nan")) if case == 0 else gain_margins(pl, th)
            for j, l in enumerate(sorted(lam, key=lambda z: (-z.real, z.imag))):
                lab = "other"
                if lP is not None and abs(l - lP) < 1e-6 * max(1, abs(lP)): lab = "tracked_PLL_mode"
                if lC is not None and abs(l - lC) < 1e-6 * max(1, abs(lC)): lab = "tracked_controller_mode"
                if crit is not None and abs(l - crit) < 1e-9 * max(1, abs(crit)): lab = "critical_open_loop_mode"
                rows.append(dict(SCR=scr, case=case, case_name=CASES_F[case], K=K, phi_deg=phi, eig_index=j, re=l.real, im=l.imag,
                                 f_dq_Hz=abs(l.imag) / 2 / np.pi, zeta=(zt(l) if abs(l) > 0 else np.nan), label=lab,
                                 stability_margin=-float(lam.real.max()), gain_margin_lower=gml, gain_margin_upper=gmu, n_unstable=int((lam.real >= 0).sum()),
                                 n_poles_above_guard=int((lam.real > SIG_GUARD).sum())))
            summ.append(dict(SCR=scr, case=case, case_name=CASES_F[case], max_re=float(lam.real.max()),
                             tracked_labels=sorted(set(r["label"] for r in rows if r["SCR"] == scr and r["case"] == case)),
                             tracked_mode_identity_ok=(True if case == 0 else bool(lP.imag / 2 / np.pi < 80 < lC.imag / 2 / np.pi and abs(lP - lC) > 1))))
    with open(RES + "phaseF_modal_analysis.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    json.dump(summ, open(RES + "phaseF_modal_summary.json", "w"), indent=1)
    # untracked-mode check: any non-tracked eigenvalue with Re >= 0 in a closed-loop case?
    bad = [(r["SCR"], r["case_name"], r["re"]) for r in rows if r["case"] > 0 and r["label"] == "other" and r["re"] >= 0]
    print("modal done; unstable untracked closed-loop modes:", bad)


# ---------------------------------------------------------------------------------------------------------- F3 time domain
def sim_td(scr, K, phi, over=None, ctl=None, T=1.2, sag=0.03, t1=0.1, t2=0.2, fs=5000.0, stop=0.2, keep=False):
    """Nonlinear closed-loop simulation; equations identical to phaseC_td.sim (rhs/outputs of vsc_model.py, comp(phi) controller,
    +/-LIM clip on delta i_d*).  `over` overrides plant parameters, `ctl` the controller filter/delay."""
    p = make_params(scr, **(over or {})); x0, w0, _ = equilibrium(p)
    a, b, c, d = comp_over(phi, **(ctl or {})); nc = a.shape[0]
    def f(t, z, E):
        x, xc = z[:6], z[6:]; ud = float(np.clip(-K * (c @ xc)[0], -LIM, LIM))
        w = np.array([p.id0 + ud, p.iq0, E]); return np.concatenate([rhs(x, w, p), a @ xc + b[:, 0] * outputs(x, w, p)[0]])
    def ev(t, z, E): return abs(outputs(z[:6], np.array([p.id0, p.iq0, E]), p)[0]) - stop
    ev.terminal = True
    z = np.concatenate([x0, np.zeros(nc)]); ts, ys, stopped = [], [], None
    for (ta, tb, E) in [(0, t1, 1.0), (t1, t2, 1 - sag), (t2, T, 1.0)]:
        tt = np.arange(ta, tb, 1 / fs); sol = solve_ivp(f, [ta, tb], z, t_eval=tt, args=(E,), method="Radau", rtol=1e-9, atol=1e-12, events=ev)
        ts.append(sol.t); ys.append(sol.y.T)
        if sol.status == 1: stopped = float(sol.t[-1]); break
        z = sol.y[:, -1]
    t = np.concatenate(ts); Y = np.vstack(ys); y0 = outputs(x0, w0, p)
    Es = np.where((t >= t1) & (t < t2), 1 - sag, 1.0)
    ud = np.array([float(np.clip(-K * (c @ Y[k, 6:])[0], -LIM, LIM)) for k in range(len(t))])
    O = np.array([outputs(Y[k, :6], np.array([p.id0 + ud[k], p.iq0, Es[k]]), p) for k in range(len(t))])
    dP = np.abs(O[:, 2] - y0[2]); idx = np.where(dP > 0.02 * dP.max())[0]
    iabs = np.abs(Y[:, 0] + 1j * Y[:, 1])
    after = t >= t2
    idx_abs = np.where((dP > 0.002) & after)[0]
    res = dict(stopped_at_s=stopped, unstable_or_diverged=stopped is not None, peak_dP_pu=float(dP.max()), peak_dw_Hz=float(np.abs(O[:, 0]).max() * p.f0),
               peak_ud_pu=float(np.abs(ud).max()), rms_ud_pu=float(np.sqrt(np.mean(ud ** 2))),
               settle_rel2pct_after_clearing_s=(np.nan if stopped else float(t[idx[-1]] - t2)),
               settle_abs_0p002pu_after_clearing_s=(np.nan if stopped else (0.0 if len(idx_abs) == 0 else float(t[idx_abs[-1]] - t2))),
               IAE_dP_pu_s=float(np.trapezoid(dP, t)), saturated=bool(np.abs(ud).max() >= LIM - 1e-9), peak_current_pu=float(iabs.max()),
               current_over_limit=bool(iabs.max() > I_LIMIT), end_time_s=float(t[-1]))
    if keep:
        k = 10
        res["_series"] = dict(t=t[::k], dP=(O[:, 2] - y0[2])[::k], dw_Hz=(O[:, 0] * p.f0)[::k], ud=ud[::k], i=iabs[::k])
    return res


def _td_task(task):
    scr, case, K, phi = task
    r = sim_td(scr, K, phi, keep=True); r["SCR"] = scr; r["case"] = case; r["case_name"] = CASES_F[case]; r["K"] = K; r["phi_deg"] = phi
    return r


def timedomain():
    D = designs(); tasks = []
    for scr in SCR_TD:
        for case in CASES_F:
            th = np.array([0.0, 0.0]) if case == 0 else theta_for(case, scr, D)
            tasks.append((scr, case, float(th[0]), float(th[1])))
    t0 = time.perf_counter()
    with Pool(2) as pool: res = pool.map(_td_task, tasks, chunksize=1)
    series = {}; rows = []
    for r in res:
        s = r.pop("_series"); key = f"scr{r['SCR']}_case{r['case']}"
        for k, v in s.items(): series[f"{key}_{k}"] = v
        rows.append(r)
    np.savez(RES + "phaseF_timeseries.npz", **series)
    rows.sort(key=lambda r: (r["SCR"], r["case"]))
    with open(RES + "phaseF_time_domain_metrics.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    # consistency with the Phase C time-domain results (same simulation, same settings)
    ref = json.load(open(os.path.join(_HERE, "..", "original_ABC", "ssi_project", "results", "phaseC_td.json")))
    chk = []
    for scr in ["3.0", "1.6", "1.25"]:
        for case, key in [(0, "OL"), (1, "fixed_baseline"), (2, "adapted")]:
            new = [r for r in rows if r["SCR"] == float(scr) and r["case"] == case][0]
            chk.append(dict(SCR=scr, case=case, peak_dP_new=new["peak_dP_pu"], peak_dP_phaseC=ref[scr][key]["peak_dP"],
                            settle_new=new["settle_rel2pct_after_clearing_s"], settle_phaseC=ref[scr][key]["settle_after_clearing_s"]))
    json.dump(chk, open(RES + "phaseF_timedomain_reproduction_check.json", "w"), indent=1, default=float)
    print("timedomain done", time.perf_counter() - t0)



# ---------------------------------------------------------------------------------------------------------- F4 robustness
ROB_SCR = [1.25, 1.4, 1.6, 2.0, 3.0]
# (group, kind, key, absolute values, rationale)
ROB_GRID = [
    ("PLL natural frequency [rad/s]", "plant", "wn_pll", [f * DEFAULTS["wn_pll"] for f in (0.7, 0.85, 1.15, 1.3)],
     "+-30 % tuning/measurement-bandwidth spread around 35 Hz; PLL bandwidth is the principal driver of the weak-grid mode (Phase A)"),
    ("Grid X/R", "plant", "XR", [5.0, 7.5, 15.0, 20.0], "5-20 spans distribution to transmission-level weak-grid equivalents"),
    ("Current-loop bandwidth [rad/s]", "plant", "alpha_c", [f * DEFAULTS["alpha_c"] for f in (0.5, 0.75, 1.25, 1.5)],
     "+-50 % around 2*pi*200 rad/s: slower loops (limited sampling) to faster loops"),
    ("Measurement filter cut-off [Hz]", "ctl", "fc_hz", [100.0, 150.0, 300.0, 500.0], "controller-side; nominal 200 Hz"),
    ("Controller delay [s]", "ctl", "Td", [0.5e-3, 2e-3, 3e-3, 5e-3], "0.5-5 ms execution/measurement delay; nominal 1 ms"),
]
SCR_EST_ERR = [-0.2, -0.1, 0.1, 0.2]


def eval_modes(scr, th, over=None, ctl=None, n=12):
    """Tracked-mode metrics of the closed loop on a perturbed 'true' system.  Modes are followed by continuity from the nominal
    system (same theta) to the perturbed one in n morphing steps (linear in the perturbed quantity)."""
    over = over or {}; ctl = ctl or {}; th = np.asarray(th, float)
    try:
        pl0 = plant(scr); lP, lC = tracked_modes(pl0, th)
        A = None
        for t in np.linspace(0, 1, n + 1)[1:]:
            o = {k: DEFAULTS[k] + t * (v - DEFAULTS[k]) for k, v in over.items()}
            cfg = {k: NOMINAL[k] + t * (ctl.get(k, NOMINAL[k]) - NOMINAL[k]) for k in NOMINAL}
            pl = plant_over(scr, **o); A = acl_over(pl, th[0], th[1], **cfg)
            lam = np.linalg.eigvals(A); lP, lC = nearest(lam, lP), nearest(lam, lC)
        lam = np.linalg.eigvals(A)
    except Exception as e:
        return dict(failed=True, fail_reason=str(e)[:80])
    cx = lam[lam.imag > 1e-6]
    return dict(failed=False, zeta_P=float(zt(lP)), zeta_C=float(zt(lC)), f_P_Hz=float(abs(lP.imag) / 2 / np.pi), f_C_Hz=float(abs(lC.imag) / 2 / np.pi),
                max_re=float(lam.real.max()), stable=bool(lam.real.max() < 0), min_zeta_all=float(min(zt(l) for l in cx)),
                tracking_ok=bool(abs(lP.imag) / 2 / np.pi < 80 <= abs(lC.imag) / 2 / np.pi and abs(lP - lC) > 1))


def oracle_readapt(scr, th0, over):
    """Upper bound on what an online adaptive scheme could add: classical Phase C adaptation run on the exactly known perturbed plant
    (plant-parameter perturbations only; controller realisation nominal).  Returns (theta, converged)."""
    # Modes of the perturbed plant at th0 are followed by continuity from the NOMINAL plant (same morphing as eval_modes).
    # (The first version classified them with tracking.baseline_modes on the perturbed plant; that classifier requires Im > 150 rad/s
    #  and failed for slow PLL / slow current loops, where the PLL mode falls below 24 Hz -- see CHANGELOG.)
    th0 = np.asarray(th0, float)
    lP, lC = tracked_modes(plant(scr), th0)
    for t in np.linspace(0, 1, 13)[1:]:
        o = {k: DEFAULTS[k] + t * (v - DEFAULTS[k]) for k, v in over.items()}
        pl = plant_over(scr, **o); lam = np.linalg.eigvals(Acl(pl, th0)); lP, lC = nearest(lam, lP), nearest(lam, lC)
    th, lP, lC, log = adapt_solver(pl, th0, lP, lC, classical_solver)
    return th, bool(log[-1].get("converged", False))


def robustness():
    D = designs(); M = json.load(open(RES + "phaseE_main.json")); n4 = M["schedule_4node"]["nodes"]
    rows = []
    def add(kind, scr, group, value, ctrl, th, r, extra=None):
        d = dict(kind=kind, SCR=scr, group=group, value=value, controller=ctrl, K=float(th[0]), phi_deg=float(th[1]))
        if r.get("failed"): d.update(failed=True, fail_reason=r["fail_reason"])
        else:
            d.update(failed=False, zeta_P=r["zeta_P"], zeta_C=r["zeta_C"], max_re=r["max_re"], stable=r["stable"], min_zeta_all=r["min_zeta_all"],
                     tracking_ok=r["tracking_ok"], spec_met=bool(r["stable"] and r["zeta_P"] >= ZP_T - TOL and r["zeta_C"] >= ZC_T - TOL and r["max_re"] <= SIG_GUARD))
        if extra: d.update(extra)
        rows.append(d)
    t0 = time.perf_counter()
    for scr in ROB_SCR:
        ctrls = {"fixed_SSDC": THETA0, "adaptive_or_scheduled_nominal": np.array(D[scr][2] if scr in D else theta_cold(scr)), "gain_only": np.array([gain_only_K(scr)[0], 0.0])}
        # nominal reference rows
        for cn, th in ctrls.items(): add("modal", scr, "nominal", 0, cn, th, eval_modes(scr, th))
        for (group, kind, key, vals, why) in ROB_GRID:
            for v in vals:
                over = {key: v} if kind == "plant" else {}; ctl = {key: v} if kind == "ctl" else {}
                for cn, th in ctrls.items():
                    add("modal", scr, group, v, cn, th, eval_modes(scr, th, over, ctl))
                if kind == "plant":                       # oracle re-adaptation on the exactly known perturbed plant
                    try:
                        tho, conv = oracle_readapt(scr, ctrls["adaptive_or_scheduled_nominal"], over)
                        add("modal", scr, group, v, "oracle_readapted", tho, eval_modes(scr, tho, over, ctl), dict(oracle_converged=conv))
                    except Exception as e:
                        add("modal", scr, group, v, "oracle_readapted", ctrls["adaptive_or_scheduled_nominal"], dict(failed=True, fail_reason=str(e)[:80]))
        for e in SCR_EST_ERR:                              # scheduling-variable error: controller designed for SCR_est, true plant at SCR
            scr_est = scr * (1 + e)
            th_sc = schedule_theta([n["SCR"] for n in n4], [[n["K"], n["phi_deg"]] for n in n4], scr_est)
            try:
                th_ad = theta_cold(scr_est)
                add("modal", scr, "SCR estimate error (relative)", e, "adaptive_designed_for_SCR_est", th_ad, eval_modes(scr, th_ad))
            except Exception as ex:   # design model has no valid operating point / mode structure at SCR_est (recorded, not hidden)
                add("modal", scr, "SCR estimate error (relative)", e, "adaptive_designed_for_SCR_est", np.array([np.nan, np.nan]),
                    dict(failed=True, fail_reason=f"no adaptive design at SCR_est={scr_est:.3f}: {type(ex).__name__}: {str(ex)[:60]}"))
            add("modal", scr, "SCR estimate error (relative)", e, "scheduled_4node_at_SCR_est", th_sc, eval_modes(scr, th_sc))
            add("modal", scr, "SCR estimate error (relative)", e, "fixed_SSDC", THETA0, eval_modes(scr, THETA0))
    print("modal robustness rows", len(rows), time.perf_counter() - t0, flush=True)
    # nonlinear corner checks
    tasks = []
    corners = [("PLL natural frequency [rad/s]", {"wn_pll": 1.3 * DEFAULTS["wn_pll"]}, {}), ("Controller delay [s]", {}, {"Td": 5e-3}), ("Grid X/R", {"XR": 5.0}, {})]
    for scr in [1.25, 1.6, 3.0]:
        thn = np.array(D[scr][2])
        for (group, over, ctl) in corners:
            tasks.append((scr, group, "fixed_SSDC", THETA0.tolist(), over, ctl))
            tasks.append((scr, group, "adaptive_or_scheduled_nominal", thn.tolist(), over, ctl))
            if over:
                tho, _ = oracle_readapt(scr, thn, over)
                tasks.append((scr, group, "oracle_readapted", tho.tolist(), over, ctl))
        for e in (-0.2,):
            try:
                thw = theta_cold(scr * (1 + e))
            except Exception:
                continue                       # no design exists at SCR_est (already recorded as a failed modal row)
            tasks.append((scr, "SCR estimate error (relative)", "adaptive_designed_for_SCR_est", thw.tolist(), {}, {}))
    with Pool(2) as pool: res = pool.map(_rob_td_task, tasks, chunksize=1)
    for (scr, group, cn, th, over, ctl), r in zip(tasks, res):
        d = dict(kind="time_domain", SCR=scr, group=group, value=(list(over.values()) + list(ctl.values()) + [-0.2])[0] if (over or ctl or "SCR" in group) else 0, controller=cn, K=th[0], phi_deg=th[1], failed=False)
        d.update({k: v for k, v in r.items() if not k.startswith("_")}); rows.append(d)
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(RES + "phaseF_robustness.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    json.dump(dict(grid=[dict(group=g, kind=k, key=key, values=v, rationale=why) for (g, k, key, v, why) in ROB_GRID], scr_est_err=SCR_EST_ERR,
                   scr_set=ROB_SCR, spec=dict(zeta_P=ZP_T, zeta_C=ZC_T, tol=TOL, guard=SIG_GUARD)), open(RES + "phaseF_robustness_config.json", "w"), indent=1)
    print("robustness done", time.perf_counter() - t0)


TOL = 2e-3
_THETA_COLD = {}


def theta_cold(scr):
    """Cold-start classical Phase C adaptation at SCR (the 'adaptive' design for that grid strength)."""
    key = round(float(scr), 9)
    if key not in _THETA_COLD:
        pl = plant(scr); lP0, lC0 = baseline_modes(pl, THETA0[0], THETA0[1])
        th, lP, lC, log = adapt_solver(pl, THETA0.copy(), lP0, lC0, classical_solver)
        _THETA_COLD[key] = th
    return _THETA_COLD[key]


def _rob_td_task(task):
    scr, group, cn, th, over, ctl = task
    r = sim_td(scr, th[0], th[1], over=over, ctl=ctl)
    return r


# ---------------------------------------------------------------------------------------------------------- F5 timing
def env_info():
    import numpy, scipy, qiskit
    cpu = [l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name")][:1]
    mem = [l for l in open("/proc/meminfo") if l.startswith("MemTotal")][0].split()[1]
    return dict(cpu=cpu[0] if cpu else platform.processor(), logical_cores=os.cpu_count(), ram_GB=round(int(mem) / 1048576, 2),
                python=platform.python_version(), numpy=numpy.__version__, scipy=scipy.__version__, qiskit=qiskit.__version__,
                os=platform.platform(), simulator_backends="qiskit.quantum_info.Statevector (exact), qiskit.primitives.StatevectorSampler (shots), numpy binomial emulation (>=65536 shots)",
                note="cloud container shared with no other jobs during the timing stage; single process")


def _stat(x):
    x = np.asarray(x, float)
    return dict(n_repeats=len(x), median_s=float(np.median(x)), p25_s=float(np.percentile(x, 25)), p75_s=float(np.percentile(x, 75)), min_s=float(x.min()), max_s=float(x.max()))


def timing():
    from vqls_solver import VQLSProblem, CostEvaluator, Circuits, run_optimizer, reconstruct
    from solvers import make_vqls_solver
    rows = []; env = env_info()
    def add(component, config, st, note=""):
        d = dict(component=component, config=config, note=note); d.update(st); rows.append(d)
    z = np.load(RES + "phaseD_systems.npz")
    ids = [str(i) for i in z["ids"]]
    for scr in [1.25, 1.5, 2.0, 3.0]:
        k = ids.index(f"base_SCR{scr}"); Ms, r = z["Ms"][k], z["r"][k]
        # matrix assembly (modes tracked once; assembly = sensitivities + damping derivatives + system build)
        pl = plant(scr); lP0, lC0 = baseline_modes(pl, THETA0[0], THETA0[1]); lP, lC = modes_at(pl, THETA0, lP0, lC0, n=60)
        ts = []
        for _ in range(30):
            t = time.perf_counter(); build_system(pl, THETA0, lP, lC); ts.append(time.perf_counter() - t)
        add("matrix_assembly(build_system)", f"SCR={scr}", _stat(ts), "eigen-decomposition of the 12x12 closed loop + 2 sensitivities")
        ts = []
        for _ in range(20000):
            t = time.perf_counter(); np.linalg.solve(Ms, r); ts.append(time.perf_counter() - t)
        add("classical_linear_solve(np.linalg.solve 2x2)", f"SCR={scr}", _stat(ts), "numpy/LAPACK, includes Python call overhead")
        p = VQLSProblem(Ms, r)
        ts = []
        for _ in range(50):
            t = time.perf_counter(); Circuits(p.beta); ts.append(time.perf_counter() - t)
        add("quantum_circuit_preparation(build 6 parametric circuits)", f"SCR={scr}", _stat(ts), "Qiskit QuantumCircuit construction, no transpilation")
        ts = []
        for _ in range(10):
            c = Circuits(p.beta); t = time.perf_counter(); c.resources(); ts.append(time.perf_counter() - t)
        add("circuit_transpilation(6 circuits, basis ry,rz,sx,x,cx,h)", f"SCR={scr}", _stat(ts), "only needed to report depth; the simulators run the logical circuits")
        for mode, S, nrep in [("exact", None, 200), ("shots", 1024, 30), ("shots", 4096, 30), ("shots", 16384, 15), ("binom", 65536, 100), ("binom", 1048576, 100)]:
            ev = CostEvaluator(p, mode, shots=S, seed=1); ts = []
            for _ in range(nrep):
                t = time.perf_counter(); ev.cost(0.3); ts.append(time.perf_counter() - t)
            add("objective_evaluation(1 VQLS cost = 6 circuits)", f"SCR={scr}, {mode}" + (f", {S} shots/circuit" if S else ""), _stat(ts))
        for mode, S, opt, nrep in [("exact", None, "COBYLA", 30), ("shots", 4096, "COBYLA", 10), ("binom", 65536, "COBYLA", 30)]:
            to, trec, ttot, nf = [], [], [], []
            for i in range(nrep):
                rng = np.random.default_rng(1000 + i)
                ev = CostEvaluator(p, mode, shots=S, seed=int(rng.integers(0, 2 ** 31 - 1)))
                t0 = time.perf_counter(); o = run_optimizer(ev, opt, float(rng.uniform(-np.pi, np.pi))); t1 = time.perf_counter()
                reconstruct(p, o["alpha"], ev); t2 = time.perf_counter()
                to.append(t1 - t0); trec.append(t2 - t1); ttot.append(t2 - t0); nf.append(o["nfev"])
            cfg = f"SCR={scr}, {mode}" + (f", {S} shots/circuit" if S else "") + f", {opt}"
            add("optimizer(total over all cost evaluations)", cfg, _stat(to), f"median nfev={int(np.median(nf))}")
            add("solution_reconstruction(1 readout = 6 circuits)", cfg, _stat(trec))
            add("vqls_solve_total(optimizer+reconstruction)", cfg, _stat(ttot))
    # total controller update time from the Phase E sequence runs (assembly + solve + acceptance test)
    comp = list(csv.DictReader(open(RES + "phaseE_controller_comparison.csv")))
    for case in ("2", "3"):
        tt = [float(r_["t_update_total_s"]) for r_ in comp if r_["case"] == case and r_["t_update_total_s"] not in ("", "nan")]
        add("total_controller_update(per SCR step: assembly+solve+acceptance, all iterations)", f"Phase E case {case} ({CASES_F[int(case)]})", _stat(tt), "10 SCR steps of the Phase C sequence; classical vs statevector VQLS")
    # offline schedule design cost
    M = json.load(open(RES + "phaseE_main.json"))
    add("offline_schedule_design(4 nodes)", "classical, cold-start adaptation per node", _stat([M["schedule_4node"]["offline_wall_time_s"]]), "single measurement")
    add("offline_schedule_design(8 nodes)", "classical, cold-start adaptation per node", _stat([M["schedule_8node"]["offline_wall_time_s"]]), "single measurement")
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(RES + "phaseF_timing.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    json.dump(env, open(RES + "phaseF_environment.json", "w"), indent=1)
    print("timing done")


# ---------------------------------------------------------------------------------------------------------- F6 ablation
ABL = {"A_fixed_SSDC": 1, "B_classical_gain_only_adaptation": 6, "C_classical_gain_phase_adaptation": 2, "D_VQLS_gain_phase_adaptation_statevector": 3,
       "E_offline_gain_schedule_4node": 4, "E2_offline_gain_schedule_8node": 5, "ref_open_loop": 0}


def ablation():
    modal = list(csv.DictReader(open(RES + "phaseF_modal_analysis.csv")))
    td = list(csv.DictReader(open(RES + "phaseF_time_domain_metrics.csv")))
    rob = list(csv.DictReader(open(RES + "phaseF_robustness.csv")))
    rows = []
    def mrow(scr, case, label):
        return [r for r in modal if float(r["SCR"]) == scr and int(r["case"]) == case and r["label"] == label]
    for name, case in ABL.items():
        for scr in SCR_TD:
            t = [r for r in td if float(r["SCR"]) == scr and int(r["case"]) == case][0]
            d = dict(ablation=name, case=case, SCR=scr, K=t["K"], phi_deg=t["phi_deg"])
            if case == 0:
                m = mrow(scr, 0, "critical_open_loop_mode")[0]
                d.update(zeta_P=m["zeta"], zeta_C="", spec_met=False, gain_margin_upper="")
                d["min_zeta_all"] = m["zeta"]; d["max_re"] = -float(m["stability_margin"])
            else:
                mp, mc = mrow(scr, case, "tracked_PLL_mode")[0], mrow(scr, case, "tracked_controller_mode")[0]
                zp, zc = float(mp["zeta"]), float(mc["zeta"])
                d.update(zeta_P=zp, zeta_C=zc, spec_met=bool(zp >= ZP_T - TOL and zc >= ZC_T - TOL and float(mp["stability_margin"]) >= -SIG_GUARD), gain_margin_upper=mp["gain_margin_upper"])
                allz = [float(r["zeta"]) for r in modal if float(r["SCR"]) == scr and int(r["case"]) == case and float(r["im"]) > 1e-6]
                d["min_zeta_all"] = min(allz); d["max_re"] = -float(mp["stability_margin"])
            for k in ["peak_dP_pu", "peak_dw_Hz", "peak_ud_pu", "rms_ud_pu", "IAE_dP_pu_s", "settle_abs_0p002pu_after_clearing_s", "settle_rel2pct_after_clearing_s", "peak_current_pu", "saturated", "current_over_limit", "unstable_or_diverged"]:
                d[k] = t[k]
            rows.append(d)
    # summary rows (all SCR_TD)
    summ = []
    base = {scr: [r for r in rows if r["ablation"] == "A_fixed_SSDC" and r["SCR"] == scr][0] for scr in SCR_TD}
    for name in ABL:
        rr = [r for r in rows if r["ablation"] == name]
        iae = [float(r["IAE_dP_pu_s"]) for r in rr]
        rel = [float(r["IAE_dP_pu_s"]) / float(base[r["SCR"]]["IAE_dP_pu_s"]) - 1 for r in rr]
        summ.append(dict(ablation=name, SCR="ALL", n_spec_met=sum(bool(r["spec_met"]) for r in rr), n_scr=len(rr),
                         mean_IAE_change_vs_fixed_pct=100 * float(np.mean(rel)), worst_peak_dP_pu=max(float(r["peak_dP_pu"]) for r in rr),
                         n_diverged=sum(r["unstable_or_diverged"] in ("True", True) for r in rr),
                         min_gain_margin_upper=(min(float(r["gain_margin_upper"]) for r in rr) if name != "ref_open_loop" else "")))
    # robustness summary per controller
    cmap = {}
    for r in rob:
        if r["kind"] != "modal" or r["group"] == "nominal" or r["failed"] == "True": continue
        cmap.setdefault(r["controller"], []).append(r)
    rs = []
    for c, rr in sorted(cmap.items()):
        rs.append(dict(controller=c, n_cases=len(rr), n_unstable=sum(x["stable"] != "True" for x in rr), n_spec_met=sum(x["spec_met"] == "True" for x in rr),
                       worst_zeta_P=min(float(x["zeta_P"]) for x in rr), worst_zeta_C=min(float(x["zeta_C"]) for x in rr),
                       worst_min_zeta_all=min(float(x["min_zeta_all"]) for x in rr), n_tracking_suspect=sum(x["tracking_ok"] != "True" for x in rr)))
    # attribution of the solver: case 3 (VQLS statevector) minus case 2 (classical)
    attr = []
    for scr in SCR_TD:
        a = [r for r in rows if r["ablation"].startswith("C_") and r["SCR"] == scr][0]; b = [r for r in rows if r["ablation"].startswith("D_") and r["SCR"] == scr][0]
        attr.append(dict(SCR=scr, dK=float(b["K"]) - float(a["K"]), dphi_deg=float(b["phi_deg"]) - float(a["phi_deg"]),
                         dzeta_P=float(b["zeta_P"]) - float(a["zeta_P"]), dzeta_C=float(b["zeta_C"]) - float(a["zeta_C"]),
                         dpeak_dP=float(b["peak_dP_pu"]) - float(a["peak_dP_pu"]), dIAE=float(b["IAE_dP_pu_s"]) - float(a["IAE_dP_pu_s"])))
    keys = []
    for r in rows + summ:
        for k in r:
            if k not in keys: keys.append(k)
    with open(RES + "phaseF_ablation.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows + summ)
    json.dump(dict(robustness_summary=rs, solver_attribution_case3_minus_case2=attr), open(RES + "phaseF_ablation_extra.json", "w"), indent=1)
    print("ablation done")

if __name__ == "__main__":
    {"modal": modal, "timedomain": timedomain, "robustness": robustness, "timing": timing, "ablation": ablation}[sys.argv[1]]()

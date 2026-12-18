"""
J4 controller definitions (all taken unchanged from J2 / earlier phases; no re-tuning here).
Scheduled controllers select (K, phi) from an OFFLINE table indexed by an SCR estimate: this is gain scheduling / table lookup,
NOT online adaptation (no parameter is identified or optimised online).
"""
import os, sys, csv, json
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
import numpy as np

RESJ = os.path.join(_HERE, "..", "results", "J") + os.sep


def _tables():
    D = json.load(open(RESJ + "J2_designs.json"))
    B = [(n["SCR"], n["K"], n["phi_deg"]) for n in D["B_robust_schedule"]]
    B2 = [(n["SCR"], n["K"], n["phi_deg"]) for n in D["B2_schedule_nominal_perf_robust_stability_POSTHOC"]["nodes"]]
    A = D["A_robust_fixed"]["refined"]; A2 = D["A2_nominal_perf_robust_stability_POSTHOC"]["refined"]
    ca = sorted({(float(r["SCR"]), float(r["K"]), float(r["phi_deg"])) for r in csv.DictReader(open(RESJ + "J2_evaluation.csv"))
                 if r["controller"] == "classical_adaptive_equality"})
    return dict(A=(A["K"], A["phi_deg"]), A2=(A2["K"], A2["phi_deg"]), B=B, B2=B2, CA=ca)


T = _tables()
FIXED = {"none": (0.0, 0.0), "PhaseB_fixed_original": (0.825, 0.0), "F_robust_fixed": (1.80, -26.0), "F_reviewer_fixed": (1.30, -15.0),
         "J2A_robust_fixed": tuple(T["A"]), "J2A2_fixed_POSTHOC": tuple(T["A2"])}
SCHED = {"J2B_schedule": T["B"], "J2B2_schedule_POSTHOC": T["B2"], "Classical_adaptive_offline_table": T["CA"]}
LABELS = {"none": "no SSDC", "PhaseB_fixed_original": "original fixed (Phase B)", "F_robust_fixed": "Phase F robust fixed",
          "F_reviewer_fixed": "Phase F reviewer fixed", "J2A_robust_fixed": "Robust Fixed A (max-min)", "J2A2_fixed_POSTHOC": "Robust Fixed A2 (post-hoc)",
          "J2B_schedule": "Robust Schedule B", "J2B2_schedule_POSTHOC": "Schedule B2 (post-hoc)",
          "Classical_adaptive_offline_table": "Classical 'adaptive' (offline equality table)"}


def theta_of(name, scr_est):
    """(K, phi) for a controller at a (possibly erroneous) SCR estimate; table interpolation is linear and clamped at the end nodes."""
    if name in FIXED: return FIXED[name]
    tab = SCHED[name]; xs = [r[0] for r in tab]
    return float(np.interp(scr_est, xs, [r[1] for r in tab])), float(np.interp(scr_est, xs, [r[2] for r in tab]))


def theta_trajectory(name, t, scr_true, est_delay=0.1, est_err=0.0, rate_K=None, rate_phi=None):
    """Causal parameter trajectory on the step grid t: SCR_est(t) = (1 + err) * SCR(t - est_delay) (initial value before est_delay),
    table lookup, then optional rate limits (pu/s, deg/s).  Initial parameters are the table values at the initial estimate (pre-converged)."""
    dt = t[1] - t[0]; nd = int(round(est_delay / dt))
    est = (1 + est_err) * np.concatenate([np.full(nd, scr_true[0]), scr_true[:len(t) - nd]])
    if name in FIXED:
        K, phi = FIXED[name]; return np.full(len(t), K), np.full(len(t), phi), est
    xs = [r[0] for r in SCHED[name]]
    Kr = np.interp(est, xs, [r[1] for r in SCHED[name]]); Pr = np.interp(est, xs, [r[2] for r in SCHED[name]])
    if rate_K is None and rate_phi is None: return Kr, Pr, est
    K = np.empty_like(Kr); P = np.empty_like(Pr); K[0], P[0] = Kr[0], Pr[0]
    dK = (rate_K or np.inf) * dt; dP = (rate_phi or np.inf) * dt
    for k in range(1, len(t)):
        K[k] = K[k - 1] + np.clip(Kr[k] - K[k - 1], -dK, dK); P[k] = P[k - 1] + np.clip(Pr[k] - P[k - 1], -dP, dP)
    return K, P, est


def add_m4_redesign():
    """Append the POST-HOC M4 re-designs (J4_redesign_M4.py) to FIXED if that result exists (labelled POST-HOC)."""
    f = RESJ + "J4_redesign_M4.json"
    if not os.path.exists(f): return []
    R = json.load(open(f)); added = []
    for key, name in (("R_stab", "J4_Rstab_M4_POSTHOC"), ("R_A2", "J4_RA2_M4_POSTHOC")):
        if R.get(key):
            FIXED[name] = (float(R[key]["K"]), float(R[key]["phi"])); added.append(name)
            LABELS[name] = name.replace("_", " ")
    return added

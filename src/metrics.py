"""
Shared Phase E/F helpers: plants with parameter overrides, controller realisations with filter/delay overrides, modal metrics
with consistent mode tracking, and the gain schedule.  Uses the Phase A-C model and controller code UNCHANGED.

Controller family:  u = -K * Gfix(s; Tw, fc, Td) * G_ll(s; phi) * dw_PLL   (see tracking.py / ssdc.py)
Modes tracked by continuity from the Phase B baseline (K=0.825, phi=0) at the same plant:
    PLL-originating mode (P)   : complex mode with f_dq < 80 Hz
    controller-originating mode (C) : complex mode with f_dq >= 80 Hz
"""
import numpy as np
from adaptive import *            # bridge (plant, Acl, zt, modes_at, ...), tracking, ssdc, vsc_model
from tracking import lead_lag

NOMINAL = dict(Tw=0.5, fc_hz=200.0, Td=1e-3)


def plant_over(scr, **over):
    p = make_params(scr, **over); x0, w0, _ = equilibrium(p); return linearise(p, x0, w0)


def comp_over(phi_deg, Tw=0.5, fc_hz=200.0, Td=1e-3):
    ll = lead_lag(phi_deg)
    return gfix(Tw=Tw, fc_hz=fc_hz, Td=Td, T1=ll[0], T2=ll[1])


def acl_over(pl, K, phi_deg, **ctl):
    return closed_loop(pl, [(0, 0)], [comp_over(phi_deg, **ctl)], [K])[0]


def schedule_theta(nodes_scr, nodes_theta, scr):
    """Linear interpolation in SCR of (K, phi), clamped outside the node range."""
    nodes_scr = np.asarray(nodes_scr, float); nodes_theta = np.asarray(nodes_theta, float)
    return np.array([np.interp(scr, nodes_scr, nodes_theta[:, 0]), np.interp(scr, nodes_scr, nodes_theta[:, 1])])


def tracked_modes(pl, theta, ctl=None, scr_baseline_pl=None, n=60):
    """Return (lP, lC) of A_cl(theta) tracked by continuity from the Phase B baseline of the SAME plant (nominal controller)."""
    lP0, lC0 = baseline_modes(pl, THETA0[0], THETA0[1])
    if ctl is None or ctl == {}:
        return modes_at(pl, np.asarray(theta, float), lP0, lC0, n=n)
    # controller realisation changed (filter / delay): baseline modes of the nominal realisation, then track in the realisation
    # parameter and in theta.  Done in two stages: nominal-controller path to theta, then morph the realisation.
    lP, lC = modes_at(pl, np.asarray(theta, float), lP0, lC0, n=n)
    th = np.asarray(theta, float)
    keys = list(NOMINAL.keys())
    for t in np.linspace(0, 1, 21)[1:]:
        cfg = {k: (NOMINAL[k] + t * (ctl.get(k, NOMINAL[k]) - NOMINAL[k])) for k in keys}
        lam = np.linalg.eigvals(acl_over(pl, th[0], th[1], **cfg))
        lP, lC = nearest(lam, lP), nearest(lam, lC)
    return lP, lC


def modal_summary(pl, theta, lP, lC, ctl=None):
    """Full spectrum + tracked-mode metrics of the closed loop at theta."""
    A = Acl(pl, theta) if not ctl else acl_over(pl, theta[0], theta[1], **ctl)
    lam = np.linalg.eigvals(A)
    cx = lam[lam.imag > 1e-6]
    zmin = float(min(zt(l) for l in cx)) if len(cx) else float("nan")
    return dict(spectrum=lam, max_re=float(lam.real.max()), n_unstable=int((lam.real >= 0).sum()),
                sigma_P=float(lP.real), f_P_Hz=float(abs(lP.imag) / 2 / np.pi), zeta_P=float(zt(lP)),
                sigma_C=float(lC.real), f_C_Hz=float(abs(lC.imag) / 2 / np.pi), zeta_C=float(zt(lC)),
                min_zeta_all=zmin, slowest_real=float(max([l.real for l in lam if abs(l.imag) < 1e-6] or [np.nan])))


def open_loop_summary(pl):
    lam = np.linalg.eigvals(pl[0])
    cx = lam[lam.imag > 1e-6]
    crit = min(cx, key=lambda l: -l.real / abs(l))
    return dict(spectrum=lam, max_re=float(lam.real.max()), n_unstable=int((lam.real >= 0).sum()),
                sigma_P=float(crit.real), f_P_Hz=float(crit.imag / 2 / np.pi), zeta_P=float(zt(crit)),
                sigma_C=float("nan"), f_C_Hz=float("nan"), zeta_C=float("nan"), min_zeta_all=float(zt(crit)), slowest_real=float("nan"))


def design_schedule(nodes_scr, tol=2e-3, maxit=12):
    """Offline schedule: run the Phase C adaptation procedure COLD-STARTED from the Phase B baseline at each node."""
    import time
    t0 = time.perf_counter(); rows = []; n_eig = 0
    for scr in nodes_scr:
        t1 = time.perf_counter()
        pl = plant(scr); lP0, lC0 = baseline_modes(pl, THETA0[0], THETA0[1])
        th, lP, lC, log = adapt_solver(pl, THETA0.copy(), lP0, lC0, classical_solver, tol=tol, maxit=maxit)
        rows.append(dict(SCR=float(scr), K=float(th[0]), phi_deg=float(th[1]), zeta_P=float(zt(lP)), zeta_C=float(zt(lC)),
                         iterations=len(log), converged=bool(log[-1].get("converged", False)), time_s=time.perf_counter() - t1))
    return rows, time.perf_counter() - t0

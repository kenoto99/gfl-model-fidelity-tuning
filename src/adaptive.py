"""
Phase D/E shared: the Phase C adaptation loop with a PLUGGABLE linear solver for the 2x2 update system.

`adapt_solver` is a line-for-line copy of `bridge.adapt` (mu = 0 branch) in which the single statement
        s_step = np.linalg.solve(Ms, r)
is replaced by a call to `solver(Ms, r)`.  Everything else -- trust region, backtracking, admissibility (all poles Re <= -1,
bounds on K and phi), the exact eigenvalue re-validation and the accept/reject rule -- is IDENTICAL for every solver, so a
solver error can change the proposed step but can never bypass the stability acceptance test.

A solver is a callable  solver(Ms, r) -> (s_step, info_dict).
"""
import time
import numpy as np
from bridge import *          # plant, Acl, zt, modes_at, build_system, admissible, SCALE, ZP_T, ZC_T, THETA0, ...

PATH = [3.0, 2.5, 2.0, 1.6, 1.4, 1.3, 1.25, 1.4, 2.0, 3.0]


def classical_solver(Ms, r):
    t0 = time.perf_counter()
    s = np.linalg.solve(Ms, r)
    return s, dict(t_solve=time.perf_counter() - t0, kind="classical")


def adapt_solver(pl, th0, lP0, lC0, solver, tol=2e-3, maxit=12, collect=None):
    th = np.array(th0, dtype=float); lP, lC = lP0, lC0; log = []
    for it in range(maxit):
        t_a = time.perf_counter()
        M, r, info = build_system(pl, th, lP, lC)
        t_assembly = time.perf_counter() - t_a
        lamP, lamC = info[0], info[1]
        err = np.abs(r).max()
        rec = dict(it=it, theta=th.tolist(), zP=float(zt(lamP)), zC=float(zt(lamC)), err=float(err), t_assembly=t_assembly)
        Ms = M * SCALE[None, :]
        rec["cond_M_scaled"] = float(np.linalg.cond(Ms))
        if err < tol:
            rec["converged"] = True; log.append(rec); return th, lP, lC, log
        s_ref = np.linalg.solve(Ms, r)                              # reference (always recorded, never used by the loop)
        t_s = time.perf_counter()
        s_step, sinfo = solver(Ms, r)
        rec['t_solver_wall'] = time.perf_counter() - t_s
        if collect is not None:
            collect.append(dict(Ms=Ms.copy(), M=M.copy(), r=r.copy(), theta=th.copy(), s_ref=s_ref, s_step=np.array(s_step)))
        rec["solver_info"] = {k: v for k, v in sinfo.items() if isinstance(v, (int, float, str, bool))}
        rec["s_ref"] = s_ref.tolist(); rec["s_solver"] = np.asarray(s_step).tolist()
        rec["solver_rel_residual"] = float(np.linalg.norm(Ms @ s_step - r) / np.linalg.norm(r))
        dth = np.asarray(s_step) * np.array([1.0, 10.0])
        dth_ref = s_ref * np.array([1.0, 10.0])
        rec["step_unconstrained_solver"] = dth.tolist(); rec["step_unconstrained_ref"] = dth_ref.tolist()
        f = min(1.0, 0.4 / max(abs(dth[0]), 1e-12), 10.0 / max(abs(dth[1]), 1e-12)); dth = dth * f
        rec["linear_step"] = dth.tolist(); rec["predicted_dzeta"] = (M @ dth).tolist()
        accepted = False; n_rej = 0; t_acc = time.perf_counter()
        for bt in range(6):
            cand = th + dth
            if admissible(pl, cand):
                nlP, nlC = modes_at(pl, cand, lP, lC, n=20, th_from=th)
                if np.abs([ZP_T - zt(nlP), ZC_T - zt(nlC)]).max() < err:
                    rec["actual_dzeta"] = [zt(nlP) - zt(lamP), zt(nlC) - zt(lamC)]; rec["backtracks"] = bt
                    th, lP, lC = cand, nlP, nlC; accepted = True; break
            n_rej += 1
            dth = dth / 2
        rec["rejected_candidates"] = n_rej; rec['t_accept'] = time.perf_counter() - t_acc
        if not accepted:
            rec["stalled"] = True; log.append(rec); return th, lP, lC, log
        log.append(rec)
    log[-1]["converged"] = False
    return th, lP, lC, log


def run_sequence(solver, path=PATH, tol=2e-3, maxit=12, collect=None):
    """Phase C operating-condition sequence (offline/supervisory updates at independently solved operating points,
    warm-started from the previous parameters).  Mirrors phaseC.py section 3."""
    seq = []; th = THETA0.copy(); lP = lC = None
    for scr in path:
        pl = plant(scr)
        if lP is None:
            lP, lC = baseline_modes(pl, THETA0[0], THETA0[1])
        else:
            lam = np.linalg.eigvals(Acl(pl, th)); lP = nearest(lam, lP); lC = nearest(lam, lC)
            assert lP.imag / 2 / np.pi < 80 < lC.imag / 2 / np.pi, "mode tracking lost the bands"
        zPb, zCb = zt(lP), zt(lC)
        stable_before = bool(np.linalg.eigvals(Acl(pl, th)).real.max() < 0)
        th_new, lP, lC, log = adapt_solver(pl, th, lP, lC, solver, tol=tol, maxit=maxit, collect=collect)
        fixed_lP, fixed_lC = baseline_modes(pl, THETA0[0], THETA0[1])
        ev = np.linalg.eigvals(Acl(pl, th_new))
        seq.append(dict(SCR=scr, theta_before=th.tolist(), zP_before=float(zPb), zC_before=float(zCb), stable_before=stable_before,
                        theta_after=th_new.tolist(), zP_after=float(zt(lP)), zC_after=float(zt(lC)),
                        lamP_after=[float(lP.real), float(lP.imag)], lamC_after=[float(lC.real), float(lC.imag)],
                        zP_fixed_baseline=float(zt(fixed_lP)), zC_fixed_baseline=float(zt(fixed_lC)),
                        n_solves=int(sum(1 for l in log if "s_solver" in l)), iterations=len(log),
                        converged=bool(log[-1].get("converged", False)), stalled=bool(log[-1].get("stalled", False)),
                        max_real_pole_after=float(ev.real.max()), log=log))
        th = th_new
    return seq

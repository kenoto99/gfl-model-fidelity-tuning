"""Shared helpers for Phase C/D/E: eigenvalue-sensitivity bridge  M(p) d_theta = r(p)  -- derivation checks, sensitivity validation, classical update loop.
Design variables theta = (K, phi_deg).  Tracked modes: PLL-originating mode (lP) and controller filter/delay mode (lC).
Writes results/phaseC.json"""
import sys, json
import os
_HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(_HERE, "..", "results") + os.sep
sys.path.insert(0, _HERE)
import numpy as np
from tracking import *

OUT = RES
R = {}
THETA0 = np.array([0.825, 0.0])
ZP_T, ZC_T = 0.55, 0.40            # illustrative design targets (damping of PLL mode; setpoint for controller mode)
SIG_GUARD = -1.0                   # all poles must satisfy Re < -1 rad/s
KB = (0.10, 3.00); PB = (-45.0, 45.0)
SCALE = np.array([1.0, 10.0])      # scaled variable s = (K, phi/10deg)

def plant(scr):
    p = make_params(scr); x0, w0, _ = equilibrium(p); return linearise(p, x0, w0)

def Acl(pl, th): return cl_single(pl, th[0], th[1])
zt = lambda l: -l.real / abs(l)

def eig_with_vectors(A):
    lam, V = np.linalg.eig(A); W = np.linalg.inv(V); return lam, V, W

def sens(pl, th, lam_track, h_phi=1e-3):
    """analytic eigenvalue sensitivities dlam/dK, dlam/dphi(deg) of the eigenvalue nearest lam_track"""
    A0 = Acl(pl, th)
    # dA/dK : A_cl is affine in K  -> exact
    EK = Acl(pl, [1.0, th[1]]) - Acl(pl, [0.0, th[1]])
    EP = (Acl(pl, [th[0], th[1] + h_phi]) - Acl(pl, [th[0], th[1] - h_phi])) / (2 * h_phi)
    lam, V, W = eig_with_vectors(A0)
    i = int(np.argmin(np.abs(lam - lam_track)))
    v, w = V[:, i], W[i, :]
    den = w @ v
    SK = (w @ EK @ v) / den; SP = (w @ EP @ v) / den
    # eigenvalue condition number with unit-norm vectors, and separation from other eigenvalues
    kappa_i = np.linalg.norm(v) * np.linalg.norm(w) / abs(den)
    sep = np.min(np.abs(np.delete(lam, i) - lam[i]))
    return lam[i], SK, SP, kappa_i, sep, EK, EP

def dzeta(lam, S):
    s, w = lam.real, lam.imag; a = abs(lam)
    return -(w ** 2) / a ** 3 * S.real + (s * w) / a ** 3 * S.imag

def track_to(pl, th_from, th_to, lam_from, n=24):
    cur = lam_from
    for t in np.linspace(0, 1, n + 1)[1:]:
        th = th_from + t * (th_to - th_from)
        lam = np.linalg.eigvals(Acl(pl, th)); cur = nearest(lam, cur)
    return cur


def modes_at(pl, th, lP, lC, n=30, th_from=None):
    th_from = THETA0 if th_from is None else th_from
    return track_to(pl, th_from, th, lP, n), track_to(pl, th_from, th, lC, n)

def build_system(pl, th, lP, lC):
    lamP, SKp, SPp, kP, sP, _, _ = sens(pl, th, lP); lamC, SKc, SPc, kC, sC, _, _ = sens(pl, th, lC)
    M = np.array([[dzeta(lamP, SKp), dzeta(lamP, SPp)], [dzeta(lamC, SKc), dzeta(lamC, SPc)]])
    r = np.array([ZP_T - zt(lamP), ZC_T - zt(lamC)])
    return M, r, (lamP, lamC, kP, kC, sP, sC)

def admissible(pl, th):
    if not (KB[0] <= th[0] <= KB[1] and PB[0] <= th[1] <= PB[1]): return False
    return np.linalg.eigvals(Acl(pl, th)).real.max() <= SIG_GUARD

def adapt(pl, th0, lP0, lC0, tol=2e-3, maxit=12, mu=0.0, verbose=False):
    th = th0.copy(); lP, lC = lP0, lC0; log = []
    for it in range(maxit):
        M, r, info = build_system(pl, th, lP, lC)
        lamP, lamC = info[0], info[1]
        err = np.abs(r).max()
        rec = dict(it=it, theta=th.tolist(), zP=float(zt(lamP)), zC=float(zt(lamC)), err=float(err))
        Ms = M * SCALE[None, :]            # columns for scaled variable s=(K, phi/10)
        rec["cond_M_scaled"] = float(np.linalg.cond(Ms))
        N = Ms.T @ Ms + mu * np.eye(2)
        rec["cond_normal_matrix"] = float(np.linalg.cond(N))
        if err < tol:
            rec["converged"] = True; log.append(rec); return th, lP, lC, log
        # classical reference solve (square system; regularised normal equations if mu>0)
        s_step = np.linalg.solve(N, Ms.T @ r) if mu > 0 else np.linalg.solve(Ms, r)
        dth = s_step * np.array([1.0, 10.0])
        # trust region
        f = min(1.0, 0.4 / max(abs(dth[0]), 1e-12), 10.0 / max(abs(dth[1]), 1e-12)); dth = dth * f
        rec["linear_step"] = dth.tolist(); rec["predicted_dzeta"] = (M @ dth).tolist()
        accepted = False
        for bt in range(6):
            cand = th + dth
            if admissible(pl, cand):
                nlP, nlC = modes_at(pl, cand, lP, lC, n=20, th_from=th)
                if np.abs([ZP_T - zt(nlP), ZC_T - zt(nlC)]).max() < err:
                    rec["actual_dzeta"] = [zt(nlP) - zt(lamP), zt(nlC) - zt(lamC)]; rec["backtracks"] = bt
                    th, lP, lC = cand, nlP, nlC; accepted = True; break
            dth = dth / 2
        if not accepted:
            rec["stalled"] = True; log.append(rec); return th, lP, lC, log
        log.append(rec)
    log[-1]["converged"] = False
    return th, lP, lC, log


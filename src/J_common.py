"""
Phase J shared helpers.  Builds on the unmodified Phase A-F model (vsc_model.py) and controller structure (ssdc.py, tracking.py).

Changes relative to Phases B-F (all documented in docs/J/J1_Model_Physics_Audit.md and CHANGELOG_J.md):
  * the controller delay is represented by an order-NPADE Pade approximant with closed-form coefficients (default 5) instead of the
    first-order approximant of ssdc.gfix (J1 check C5: first order is inadequate at the 110-170 Hz controller mode);
  * damping constraints are INEQUALITIES applied to ALL oscillatory modes in the physical band |lambda| < 2*pi*BAND_HZ (the poles of
    the Pade approximant itself lie above that band for Td <= 2.5 ms), with the stricter PLL-band limit for modes below F_PLL_BAND Hz:
        zeta(mode) >= 0.55  for 0 < f_dq < 80 Hz,     zeta(mode) >= 0.40  for all oscillatory modes below 400 Hz;
    no mode tracking is needed for the constraints (tracking is used only for reporting the PLL/controller modes).
"""
import os, sys, json, time
from math import factorial
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
import numpy as np
from scipy.linalg import expm
from vsc_model import make_params, equilibrium, linearise, rhs, outputs, DEFAULTS
from ssdc import _ss, series, closed_loop
from tracking import lead_lag

RESJ = os.path.join(_HERE, "..", "results", "J") + os.sep
os.makedirs(RESJ, exist_ok=True)
ZP_MIN, ZALL_MIN = 0.55, 0.40
F_PLL_BAND, BAND_HZ = 80.0, 400.0
NPADE = 5
NOMINAL_CTL = dict(Tw=0.5, fc_hz=200.0, Td=1e-3)
KB, PB = (0.1, 3.0), (-45.0, 45.0)
LIM = 0.10


# ------------------------------------------------------------------------------------------------ delay / controller
def pade_coeffs(n, Td):
    """Closed-form (n,n) Pade approximant of exp(-s Td): returns (num, den) coefficient lists, highest power first."""
    c = [factorial(2 * n - k) * factorial(n) / (factorial(2 * n) * factorial(k) * factorial(n - k)) for k in range(n + 1)]
    num = [c[k] * (-Td) ** k for k in range(n + 1)][::-1]
    den = [c[k] * (Td) ** k for k in range(n + 1)][::-1]
    return num, den


def controller(phi_deg, Tw=0.5, fc_hz=200.0, Td=1e-3, npade=NPADE):
    """washout * LPF * Pade_n(delay) * lead-lag(phi at 38 Hz): strictly proper state-space (A, B, C, D)."""
    Tf = 1.0 / (2 * np.pi * fc_hz); T1, T2 = lead_lag(phi_deg)
    blocks = [_ss([Tw, 0], [Tw, 1]), _ss([1], [Tf, 1])]
    if Td > 0 and npade > 0:
        nu, de = pade_coeffs(npade, Td); blocks.append(_ss(nu, de))
    blocks.append(_ss([T1, 1], [T2, 1]))
    out = blocks[0]
    for b_ in blocks[1:]: out = series(out, b_)
    return out


# ------------------------------------------------------------------------------------------------ plants
_PL = {}
def plant_key(scr, wn=1.0, xr=10.0, ac=1.0, iq0=0.0):
    return (round(scr, 6), round(wn, 6), round(xr, 6), round(ac, 6), round(iq0, 6))


def plant(scr, wn=1.0, xr=10.0, ac=1.0, iq0=0.0):
    """(A, B, C, D) of the linearised plant; wn and ac are multipliers on the nominal PLL natural frequency and current-loop bandwidth."""
    k = plant_key(scr, wn, xr, ac, iq0)
    if k not in _PL:
        p = make_params(scr, wn_pll=DEFAULTS["wn_pll"] * wn, XR=xr, alpha_c=DEFAULTS["alpha_c"] * ac, iq0=iq0)
        x0, w0, _ = equilibrium(p, guess=np.array([1.0, iq0, 0.3, 0, 0, 0]))
        _PL[k] = linearise(p, x0, w0)
    return _PL[k]


def cl_parts(pl, ctl):
    """A_cl(K) = A0 + K * E  (affine in K because D_uu = 0); also returns disturbance input and outputs for linear simulation."""
    A, B, C, D = pl
    Ac, Bc, Cc, Dc = ctl
    n, nc = A.shape[0], Ac.shape[0]
    A0 = np.block([[A, np.zeros((n, nc))], [Bc @ C[[0]], Ac]])
    E = np.block([[np.zeros((n, n)), -B[:, [0]] @ Cc], [np.zeros((nc, n)), -Bc * D[0, 0] @ Cc]])
    BE = np.concatenate([B[:, 2], Bc[:, 0] * D[0, 2]])            # grid-voltage disturbance enters plant and controller input
    return A0, E, BE


def damping_metrics(lam):
    """Inequality-constraint quantities for one closed-loop spectrum."""
    osc = lam[(lam.imag > 1e-6) & (np.abs(lam) < 2 * np.pi * BAND_HZ)]
    z = -osc.real / np.abs(osc); f = osc.imag / 2 / np.pi
    zl = z[f < F_PLL_BAND]
    zall = float(z.min()) if len(z) else 1.0
    zlow = float(zl.min()) if len(zl) else 1.0
    return dict(max_re=float(lam.real.max()), zeta_all_min=zall, zeta_low_min=zlow, margin=min(zlow - ZP_MIN, zall - ZALL_MIN))


# ------------------------------------------------------------------------------------------------ linear sag simulation
def linear_sag(pl, ctl, K, dt=2e-4, T=1.2, t1=0.1, t2=0.2, sag=0.03):
    """Linearised closed-loop response to the grid-voltage sag (E: -sag for t1 <= t < t2), evaluated exactly by modal decomposition:
    z(t) = Phi(t - t1) - Phi(t - t2),  Phi(tau) = V diag((e^{lambda tau} - 1)/lambda) V^-1 BE * (-sag)   (tau > 0; Phi = 0 otherwise).
    Same outputs/metrics as the nonlinear simulation (no output clipping in the linear model)."""
    A, B, C, D = pl
    A0, E, BE = cl_parts(pl, ctl)
    Acl = A0 + K * E; n = A.shape[0]
    lam, V = np.linalg.eig(Acl); w = np.linalg.solve(V, BE * (-sag))
    t = np.arange(0, T, dt)
    def Phi(tau):
        tau = np.maximum(tau, 0.0)[:, None]
        return ((np.expm1(lam[None, :] * tau) / lam[None, :]) * w[None, :]) @ V.T
    Z = (Phi(t - t1) - Phi(t - t2)).real
    dE = np.where((t >= t1) & (t < t2), -sag, 0.0)
    Cc = ctl[2][0]
    u = -K * (Z[:, n:] @ Cc)
    dP = Z[:, :n] @ C[2] + D[2, 0] * u + D[2, 2] * dE
    adP = np.abs(dP); after = t >= t2
    idx = np.where((adP > 0.002) & after)[0]
    stable = bool(lam.real.max() < 0)
    return dict(peak_dP=float(adP.max()), IAE=float(np.sum(adP) * dt), settle_abs=(float(t[idx[-1]] - t2) if len(idx) else 0.0) if stable else float("nan"),
                peak_u=float(np.abs(u).max()), rms_u=float(np.sqrt(np.mean(u ** 2))), stable=stable, t=t, dP=dP, u=u)


def linear_sag_reference(pl, ctl, K, dt=2e-4, T=1.2, t1=0.1, t2=0.2, sag=0.03):
    """Independent check of linear_sag: zero-order-hold discretisation with expm and time stepping."""
    A, B, C, D = pl
    A0, E, BE = cl_parts(pl, ctl)
    Acl = A0 + K * E; N = Acl.shape[0]; n = A.shape[0]
    Ad = expm(Acl * dt); Bd = np.linalg.solve(Acl, Ad - np.eye(N)) @ BE
    Cc = ctl[2][0]; t = np.arange(0, T, dt); z = np.zeros(N); dP = np.empty(len(t))
    for k, tk in enumerate(t):
        dE = -sag if t1 <= tk < t2 else 0.0
        uk = -K * (Cc @ z[n:]); dP[k] = C[2] @ z[:n] + D[2, 0] * uk + D[2, 2] * dE
        z = Ad @ z + Bd * dE
    return dP


# ------------------------------------------------------------------------------------------------ delay margin
def delay_margin(pl, K, phi, Td_max=10e-3, tol=2e-5, **ctlkw):
    """Largest Td (order-NPADE Pade) for which the closed loop stays stable, by bisection; assumes stability at Td -> 0."""
    def stable(Td):
        ctl = controller(phi, Td=Td, **ctlkw)
        A0, E, _ = cl_parts(pl, ctl)
        return np.linalg.eigvals(A0 + K * E).real.max() < 0
    if not stable(1e-5): return 0.0
    if stable(Td_max): return Td_max
    lo, hi = 1e-5, Td_max
    while hi - lo > tol:
        m = 0.5 * (lo + hi)
        lo, hi = (m, hi) if stable(m) else (lo, m)
    return lo


# ------------------------------------------------------------------------------------------------ nonlinear simulation
def nonlinear_sag(scr, K, phi, wn=1.0, xr=10.0, ac=1.0, Td=1e-3, iq0=0.0, T=1.2, sag=0.03, t1=0.1, t2=0.2, fs=5000.0, stop=0.2, theta_fn=None):
    """Nonlinear plant (vsc_model.rhs/outputs, unchanged) + linear controller with order-NPADE delay; output clipped to +/-LIM.
    theta_fn(t) -> (K, phi) allows time-varying parameters (used in J4); here K, phi are constant unless theta_fn is given."""
    from scipy.integrate import solve_ivp
    p = make_params(scr, wn_pll=DEFAULTS["wn_pll"] * wn, XR=xr, alpha_c=DEFAULTS["alpha_c"] * ac, iq0=iq0)
    x0, w0, _ = equilibrium(p, guess=np.array([1.0, iq0, 0.3, 0, 0, 0]))
    a, b, c, d = controller(phi, Td=Td); nc = a.shape[0]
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
    dP = O[:, 2] - y0[2]; adP = np.abs(dP); after = t >= t2
    idx = np.where((adP > 0.002) & after)[0]
    iabs = np.abs(Y[:, 0] + 1j * Y[:, 1])
    settled = stopped is None and (len(idx) == 0 or t[idx[-1]] < t[-1] - 0.3)
    return dict(stopped_at_s=stopped, peak_dP=float(adP.max()), IAE=float(np.trapezoid(adP, t)),
                settle_abs=(float(t[idx[-1]] - t2) if len(idx) else 0.0) if settled else float("nan"), settled=bool(settled),
                peak_u=float(np.abs(ud).max()), rms_u=float(np.sqrt(np.mean(ud ** 2))), saturated=bool(np.abs(ud).max() >= LIM - 1e-9),
                peak_current=float(iabs.max()), peak_dw_Hz=float(np.abs(O[:, 0]).max() * p.f0), t=t, dP=dP, u=ud)

"""
Weak-grid-connected grid-following BESS converter: nonlinear model, equilibrium, linearisation.

ILLUSTRATIVE ENGINEERING MODEL. Parameters are not taken from a validated installation.

Frames
------
Grid frame  : dq rotating at the constant grid angular frequency w0, grid voltage E on the d-axis.
Control frame: dq rotating with the PLL angle; delta = angle(control frame) - angle(grid frame).
Complex notation z = z_d + j z_q. x_c = exp(-j*delta) * x_g.

States   x = [i_d^g, i_q^g, delta, x_pll, gamma_d, gamma_q]
Inputs   w = [i_d_ref, i_q_ref, E]            (per unit)
Outputs  y = [dw_pll, |v_pcc|, P_pcc, Q_pcc]  (per unit)

Network (L filter + Thevenin grid, converter terminal -> PCC -> grid):
    (Xt/wb) di_g/dt = v_c^g - E - Rt*i_g - j*Xt*i_g,   Xt = Xf+Xg, Rt = Rf+Rg
PCC voltage (algebraic, eliminating di/dt):
    v_pcc^g = a*v_c^g + (1-a)*E + (Rg - a*Rt)*i_g,   a = Xg/Xt
Current controller (control frame, PI + decoupling + PCC-voltage feed-forward):
    v_c^c = Kpi*(i_ref - i^c) + Kii*gamma + v_pcc^c + j*Xf*i^c,   dgamma/dt = i_ref - i^c
    (v_c^c and v_pcc^c are algebraically coupled; solved in closed form, see `core`.)
SRF-PLL:
    vq = Im(v_pcc^c);  dx_pll/dt = Kip*vq;  dw_pll = Kpp*vq + x_pll;  ddelta/dt = wb*dw_pll
"""
from types import SimpleNamespace
import numpy as np
from scipy.optimize import fsolve

STATE_NAMES = ["i_d^g", "i_q^g", "delta_PLL", "x_PLL", "gamma_d", "gamma_q"]
INPUT_NAMES = ["i_d_ref", "i_q_ref", "E"]
OUTPUT_NAMES = ["dw_PLL", "|V_pcc|", "P_pcc", "Q_pcc"]

DEFAULTS = dict(
    f0=50.0,        # Hz
    Xf=0.15,        # converter filter reactance, pu on BESS rating
    Rf=0.005,       # converter filter resistance, pu
    XR=10.0,        # grid X/R ratio
    E=1.0,          # infinite-bus voltage, pu
    id0=1.0,        # active-current reference, pu (rated discharge)
    iq0=0.0,        # reactive-current reference, pu
    alpha_c=2 * np.pi * 200.0,  # current-loop bandwidth, rad/s
    wz_c=2 * np.pi * 20.0,      # PI zero of current loop, rad/s
    wn_pll=2 * np.pi * 35.0,    # PLL natural frequency, rad/s
    zeta_pll=0.5,               # PLL damping
)


def make_params(SCR=3.0, **over):
    d = dict(DEFAULTS)
    d.update(over)
    p = SimpleNamespace(**d)
    p.SCR = float(SCR)
    p.wb = 2 * np.pi * p.f0
    Zg = 1.0 / p.SCR                       # |Zg| = 1/SCR  (SCR = S_sc / S_rated at the PCC)
    p.Zg = Zg
    p.Xg = Zg * p.XR / np.sqrt(1 + p.XR ** 2)
    p.Rg = Zg / np.sqrt(1 + p.XR ** 2)
    p.Xt = p.Xf + p.Xg
    p.Rt = p.Rf + p.Rg
    Lf = p.Xf / p.wb                       # filter inductance in seconds (pu)
    p.Kpi = p.alpha_c * Lf
    p.Kii = p.Kpi * p.wz_c
    p.Kpp = 2 * p.zeta_pll * p.wn_pll / (p.wb * p.E)
    p.Kip = p.wn_pll ** 2 / (p.wb * p.E)
    return p


NUMPY_OPS = (1j, np.exp, np.real, np.imag, np.sqrt)


def core(x, w, p, ops=NUMPY_OPS):
    """Return (f, y, aux). Works with numpy (complex) or sympy (ops=(I, exp, re, im, sqrt))."""
    J, exp, re, im, sqrt = ops
    idg, iqg, dl, xp, gd, gq = x
    idr, iqr, E = w
    ig = idg + J * iqg
    ejd, emjd = exp(J * dl), exp(-J * dl)
    ic = emjd * ig
    gam = gd + J * gq
    iref = idr + J * iqr
    upi = p.Kpi * (iref - ic) + p.Kii * gam
    a = p.Xg / p.Xt
    rc = p.Rg - a * p.Rt
    # algebraic loop v_c^c <-> v_pcc^c solved in closed form
    vc_c = (upi + (1 - a) * emjd * E + (rc + J * p.Xf) * ic) / (1 - a)
    vp_c = a * vc_c + (1 - a) * emjd * E + rc * ic
    vc_g, vp_g = ejd * vc_c, ejd * vp_c
    vq = im(vp_c)
    dw = p.Kpp * vq + xp
    dig = (p.wb / p.Xt) * (vc_g - E - p.Rt * ig - J * p.Xt * ig)
    dgam = iref - ic
    f = [re(dig), im(dig), p.wb * dw, p.Kip * vq, re(dgam), im(dgam)]
    S = vp_g * (re(ig) - J * im(ig))
    vmag = sqrt(re(vp_g) ** 2 + im(vp_g) ** 2)
    y = [dw, vmag, re(S), im(S)]
    aux = dict(vq=vq, vp_g=vp_g, vc_c=vc_c, ic=ic)
    return f, y, aux


def rhs(x, w, p):
    f, _, _ = core(x, w, p)
    return np.array(f, dtype=float)


def outputs(x, w, p):
    _, y, _ = core(x, w, p)
    return np.array(y, dtype=float)


def equilibrium(p, w0=None, guess=None):
    if w0 is None:
        w0 = np.array([p.id0, p.iq0, p.E])
    if guess is None:
        guess = np.array([p.id0, p.iq0, 0.15, 0.0, 0.0, 0.0])
    sol, info, ier, msg = fsolve(lambda x: rhs(x, w0, p), guess, xtol=1e-14, full_output=True)
    res = np.linalg.norm(rhs(sol, w0, p))
    if res > 1e-9:
        raise RuntimeError(f"equilibrium failed: ier={ier}, residual={res:.2e}, {msg}")
    return sol, w0, res


def _jac(fun, z0, rel=1e-6):
    n = len(z0)
    f0 = fun(z0)
    J = np.zeros((len(f0), n))
    for k in range(n):
        h = rel * max(1.0, abs(z0[k]))
        zp, zm = z0.copy(), z0.copy()
        zp[k] += h
        zm[k] -= h
        J[:, k] = (fun(zp) - fun(zm)) / (2 * h)
    return J


def linearise(p, x0, w0, rel=1e-6):
    A = _jac(lambda x: rhs(x, w0, p), x0, rel)
    B = _jac(lambda w: rhs(x0, w, p), w0, rel)
    C = _jac(lambda x: outputs(x, w0, p), x0, rel)
    D = _jac(lambda w: outputs(x0, w, p), w0, rel)
    return A, B, C, D


def modal_info(lam):
    """sigma, omega, wn, f, zeta for each eigenvalue."""
    lam = np.asarray(lam, dtype=complex)
    wn = np.abs(lam)
    zeta = np.where(wn > 0, -lam.real / np.where(wn > 0, wn, 1), np.nan)
    return dict(sigma=lam.real, omega=lam.imag, wn=wn, f=np.abs(lam.imag) / (2 * np.pi), zeta=zeta)


def participation(A):
    lam, V = np.linalg.eig(A)
    W = np.linalg.inv(V)          # rows = left eigenvectors (w_i^H v_i = 1)
    Pm = np.abs(W.T * V)          # |W_ik V_ki|, element [k,i]
    Pm = Pm / Pm.sum(axis=0, keepdims=True)
    return lam, V, W, Pm

"""Phase A: physical model verification. Writes results/phaseA.json and results/phaseA_scan.csv"""
import sys, json, csv
import os
_HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(_HERE, "..", "results") + os.sep
sys.path.insert(0, _HERE)
import numpy as np, sympy as sp
from scipy.integrate import solve_ivp
from scipy.linalg import expm
from scipy.optimize import brentq
from vsc_model import *

OUT = RES
R = {}

def crit_mode(lam):
    cx = [l for l in lam if l.imag > 1e-6]
    return min(cx, key=lambda l: -l.real / abs(l))

# ---------------- 1. equilibrium + symbolic/numeric Jacobian check -------------
def sym_jacobians(p):
    xs = sp.symbols("id iq dl xp gd gq", real=True)
    ws = sp.symbols("idr iqr E", real=True)
    ops = (sp.I, sp.exp, lambda z: sp.re(sp.expand_complex(z)), lambda z: sp.im(sp.expand_complex(z)), sp.sqrt)
    f, y, _ = core(list(xs), list(ws), p, ops)
    fm, ym = sp.Matrix(f), sp.Matrix(y)
    mats = [fm.jacobian(xs), fm.jacobian(ws), ym.jacobian(xs), ym.jacobian(ws)]
    fn = [sp.lambdify(list(xs) + list(ws), M, "numpy") for M in mats]
    return fn

jac_check = {}
for scr in [1.5, 3.0]:
    p = make_params(scr)
    x0, w0, res = equilibrium(p)
    A, B, C, D = linearise(p, x0, w0, rel=1e-6)
    A2, B2, C2, D2 = linearise(p, x0, w0, rel=1e-5)
    fn = sym_jacobians(p)
    args = list(x0) + list(w0)
    S = [np.array(f(*args), dtype=float) for f in fn]
    names = ["A", "B", "C", "D"]
    num = [A, B, C, D]; num2 = [A2, B2, C2, D2]
    jac_check[str(scr)] = dict(
        equilibrium_residual=float(res),
        x0=x0.tolist(),
        max_abs_diff_numeric_vs_symbolic={n: float(np.abs(a - s).max()) for n, a, s in zip(names, num, S)},
        max_rel_diff_numeric_vs_symbolic={n: float(np.abs(a - s).max() / max(np.abs(s).max(), 1e-12)) for n, a, s in zip(names, num, S)},
        max_abs_diff_two_step_sizes={n: float(np.abs(a - b).max()) for n, a, b in zip(names, num, num2)},
    )
R["jacobian_check"] = jac_check

# ---------------- 2. operating point sanity -----------------------------------
op = {}
for scr in [1.2, 1.5, 2.0, 3.0]:
    p = make_params(scr)
    x0, w0, res = equilibrium(p)
    _, y, aux = core(x0, w0, p)
    op[str(scr)] = dict(delta_deg=float(np.degrees(x0[2])), P=float(y[2]), Q=float(y[3]), Vpcc=float(y[1]),
                        ic=[float(np.real(aux["ic"])), float(np.imag(aux["ic"]))], vq=float(aux["vq"]),
                        Xg=p.Xg, Rg=p.Rg)
R["operating_points"] = op

# ---------------- 3. linear vs nonlinear small-signal response ----------------
def lin_vs_nonlin(scr, dw, T=0.5, npts=2001):
    p = make_params(scr); x0, w0, _ = equilibrium(p); A, B, C, D = linearise(p, x0, w0)
    t = np.linspace(0, T, npts)
    wst = w0 + dw
    sol = solve_ivp(lambda tt, x: rhs(x, wst, p), [0, T], x0, t_eval=t, method="Radau", rtol=1e-11, atol=1e-13)
    xn = sol.y.T
    yn = np.array([outputs(x, wst, p) for x in xn])
    # linear: dx(t) = A^-1 (e^{At}-I) B du
    du = dw
    Ai = np.linalg.inv(A)
    xl = np.array([x0 + Ai @ (expm(A * tt) - np.eye(6)) @ B @ du for tt in t])
    yl = np.array([outputs(x0, w0, p) + C @ (x - x0) + D @ du for x in xl])
    y0 = outputs(x0, w0, p)
    out = {}
    for k, nm in enumerate(OUTPUT_NAMES):
        peak = np.abs(yn[:, k] - y0[k]).max()
        out[nm] = dict(peak_dev=float(peak), max_err=float(np.abs(yn[:, k] - yl[:, k]).max()),
                       rel_err=float(np.abs(yn[:, k] - yl[:, k]).max() / peak) if peak > 0 else None)
    return out
R["lin_vs_nonlin"] = {
    "SCR2.0_E+0.2%": lin_vs_nonlin(2.0, np.array([0, 0, 0.002])),
    "SCR1.5_E+0.2%": lin_vs_nonlin(1.5, np.array([0, 0, 0.002])),
    "SCR1.5_idref-0.5%": lin_vs_nonlin(1.5, np.array([-0.005, 0, 0])),
}

# ---------------- 4. SCR scan, critical mode ----------------------------------
rows = []
scan = np.round(np.arange(1.10, 5.01, 0.05), 3)
for scr in scan:
    p = make_params(scr)
    try:
        x0, w0, _ = equilibrium(p)
    except Exception:
        continue
    A, B, C, D = linearise(p, x0, w0)
    lam = np.linalg.eigvals(A)
    l = crit_mode(lam)
    m = modal_info([l])
    rows.append(dict(SCR=float(scr), sigma=float(l.real), omega=float(l.imag), wn=float(m["wn"][0]), f_dq_Hz=float(m["f"][0]),
                     zeta=float(m["zeta"][0]), max_real_all=float(lam.real.max()),
                     f_sub_abc_Hz=float(abs(p.f0 - m["f"][0])), f_sup_abc_Hz=float(p.f0 + m["f"][0])))
with open(OUT + "phaseA_scan.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
R["scan_range"] = [rows[0]["SCR"], rows[-1]["SCR"]]

def sigma_at(scr):
    p = make_params(scr); x0, w0, _ = equilibrium(p); A, *_ = linearise(p, x0, w0)
    lam = np.linalg.eigvals(A); return lam.real.max()
R["critical_SCR_stability_boundary"] = float(brentq(sigma_at, 1.2, 1.5, xtol=1e-6))
sel = {}
for scr in [1.2, 1.3, 1.4, 1.5, 1.6, 2.0, 3.0, 5.0]:
    r = [q for q in rows if abs(q["SCR"] - scr) < 1e-9]
    if r: sel[str(scr)] = r[0]
R["critical_mode_selected_SCR"] = sel
R["min_SCR_with_equilibrium_in_scan"] = rows[0]["SCR"]

# ---------------- 5. full eigenvalues + participation -------------------------
part = {}
for scr in [1.3, 1.5, 3.0]:
    p = make_params(scr); x0, w0, _ = equilibrium(p); A, *_ = linearise(p, x0, w0)
    lam, V, W, Pm = participation(A)
    order = np.argsort(-lam.real)
    modes = []
    for i in order:
        if lam[i].imag < -1e-9: continue
        m = modal_info([lam[i]])
        top = np.argsort(-Pm[:, i])[:3]
        modes.append(dict(lam=[float(lam[i].real), float(lam[i].imag)], f_Hz=float(m["f"][0]), zeta=float(m["zeta"][0]),
                          top_participation={STATE_NAMES[k]: float(Pm[k, i]) for k in top}))
    part[str(scr)] = modes
R["modes_and_participation"] = part

# ---------------- 6. mechanism test: PLL bandwidth sweep ----------------------
def boundary_scr(wn_hz, zeta=0.5):
    def s(scr):
        p = make_params(scr, wn_pll=2 * np.pi * wn_hz, zeta_pll=zeta); x0, w0, _ = equilibrium(p)
        A, *_ = linearise(p, x0, w0); return np.linalg.eigvals(A).real.max()
    grid = np.arange(1.10, 6.01, 0.05)
    vals = []
    for g in grid:
        try: vals.append(s(g))
        except Exception: vals.append(np.nan)
    vals = np.array(vals)
    # highest SCR at which max real part >= 0 (stability boundary seen from strong grid)
    idx = [i for i in range(len(grid)) if np.isfinite(vals[i]) and vals[i] >= 0]
    if not idx: return None
    i = max(idx)
    if i == len(grid) - 1: return float(grid[i])
    return float(brentq(s, grid[i], grid[i + 1], xtol=1e-6))
R["PLL_bandwidth_vs_boundary_SCR"] = {str(f): boundary_scr(f) for f in [10, 20, 25, 30, 35, 40, 45]}

# ---------------- 7. what does the model NOT contain --------------------------
R["model_limitations"] = ["constant-current mode (no P/Q/DC-voltage outer loops)", "ideal DC side (constant DC voltage)",
    "no converter switching/PWM delay", "no filter capacitor / LCL", "infinite bus behind a Thevenin R-L impedance",
    "no series compensation (so no SSR LC resonance)", "no shaft/turbine (so no torsional interaction)", "no current or voltage limiters in plant"]
json.dump(R, open(OUT + "phaseA.json", "w"), indent=1)
print(json.dumps(R, indent=1)[:9000])

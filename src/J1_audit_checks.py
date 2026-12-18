"""
Phase J1 — numerical checks supporting the model/physics audit (docs/J/J1_Model_Physics_Audit.md).
Every check uses the UNMODIFIED Phase A-F code (vsc_model.py, ssdc.py, tracking.py).  Writes results/J/J1_checks.json.
    python3 -I src/J1_audit_checks.py
Checks
  C1  algebraic PCC-voltage elimination: v_pcc from `core` vs E + Z_g i + (X_g/w_b) di/dt evaluated from the state derivative
  C2  power convention and balance: P_pcc - P_grid(E) = R_g |i|^2, Q sign, P = Re(v_pcc conj(i)) is injection into the grid
  C3  stiff-grid limits: current-loop and PLL eigenvalues versus their design values (alpha_c, w_z, w_n, zeta)
  C4  dq <-> abc frequency mapping of the critical mode (nonlinear simulation, FFT of phase-a current)
  C5  first-order Pade delay accuracy: phase error versus exact e^{-s Td}; closed-loop eigenvalue convergence in Pade order
  C6  operating-point realism: V_pcc at unity power factor, i_q* needed for |V_pcc| = 1, resulting |i| and stability boundary
  C7  PLL-frame decoupling uses nominal frequency: size of the neglected term at the largest simulated PLL excursion
"""
import os, sys, json
_HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(_HERE, "..", "results", "J") + os.sep
os.makedirs(RES, exist_ok=True)
sys.path.insert(0, _HERE)
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
from vsc_model import *
from ssdc import gfix, closed_loop, _ss, series
from tracking import lead_lag, comp, cl_single, nearest

OUT = {}
rng = np.random.default_rng(20261008)

# ---------------------------------------------------------------- C1
p = make_params(1.4); x0, w0, _ = equilibrium(p)
errs = []
for _ in range(20):
    x = x0 + rng.normal(0, 0.05, 6); w = w0 + rng.normal(0, 0.02, 3)
    f, y, aux = core(x, w, p)
    ig = x[0] + 1j * x[1]; dig = f[0] + 1j * f[1]
    vp_direct = w[2] + (p.Rg + 1j * p.Xg) * ig + (p.Xg / p.wb) * dig
    errs.append(abs(vp_direct - aux["vp_g"]))
OUT["C1_pcc_voltage_elimination"] = dict(max_abs_error=float(max(errs)), n_random_states=20,
    statement="v_pcc computed in core() equals E + (R_g + jX_g) i + (X_g/w_b) di/dt for random non-equilibrium states")

# ---------------------------------------------------------------- C2
rows = []
for scr in [1.25, 1.5, 2.0, 3.0]:
    p = make_params(scr); x0, w0, _ = equilibrium(p); f, y, aux = core(x0, w0, p)
    ig = x0[0] + 1j * x0[1]; vp = aux["vp_g"]
    Sp = vp * np.conj(ig); SE = w0[2] * np.conj(ig)
    rows.append(dict(SCR=scr, P_pcc=float(Sp.real), Q_pcc=float(Sp.imag), P_at_infinite_bus=float(SE.real), Q_at_infinite_bus=float(SE.imag),
                     line_loss_Rg_i2=float(p.Rg * abs(ig) ** 2), balance_error=float(Sp.real - SE.real - p.Rg * abs(ig) ** 2),
                     reactive_balance_error=float(Sp.imag - SE.imag - p.Xg * abs(ig) ** 2), V_pcc=float(abs(vp)), current_magnitude=float(abs(ig))))
OUT["C2_power_convention_balance"] = rows

# ---------------------------------------------------------------- C3
p = make_params(1000.0); x0, w0, _ = equilibrium(p); A, B, C, D = linearise(p, x0, w0)
lam = np.linalg.eigvals(A)
exp_pll = -p.zeta_pll * p.wn_pll + 1j * p.wn_pll * np.sqrt(1 - p.zeta_pll ** 2)
OUT["C3_stiff_grid_eigenvalues"] = dict(SCR=1000.0, eigenvalues=[[float(l.real), float(l.imag)] for l in sorted(lam, key=lambda z: z.real)],
    expected_current_loop=[-p.alpha_c, -p.wz_c], expected_PLL=[float(exp_pll.real), float(exp_pll.imag)],
    nearest_to_PLL=[float(nearest(lam, exp_pll).real), float(nearest(lam, exp_pll).imag)],
    note="with feed-forward and decoupling, the current loop reduces to alpha_c/(s) * (s+w_z)/s ... closed loop poles -alpha_c and -w_z (double, d and q)")

# ---------------------------------------------------------------- C4  dq -> abc
def sim_open(scr, dE=0.01, T=0.8, fs=20000.0):
    p = make_params(scr); x0, w0, _ = equilibrium(p)
    def f(t, x): return rhs(x, np.array([p.id0, p.iq0, p.E - (dE if 0.05 <= t < 0.06 else 0.0)]), p)
    t = np.arange(0, T, 1 / fs)
    sol = solve_ivp(f, [0, T], x0, t_eval=t, method="Radau", rtol=1e-10, atol=1e-12, max_step=1e-4)
    return p, x0, sol.t, sol.y
c4 = []
for scr in [1.4, 2.0]:
    p, x0, t, Y = sim_open(scr)
    lam = np.linalg.eigvals(linearise(p, x0, np.array([p.id0, p.iq0, p.E]))[0])
    crit = max([l for l in lam if l.imag > 1], key=lambda l: l.real)
    ig = Y[0] + 1j * Y[1]; ig0 = x0[0] + 1j * x0[1]
    m = t >= 0.07
    ia = np.real((ig[m] - ig0) * np.exp(1j * p.wb * t[m]))                 # phase-a current deviation (grid frame rotates at w0)
    ia = ia * np.hanning(len(ia))
    N = 2 ** 18; F = np.abs(np.fft.rfft(ia, N)); fr = np.fft.rfftfreq(N, t[1] - t[0])
    band = (fr > 2) & (fr < 150)
    pk = []
    Fb, frb = F[band], fr[band]
    for i in range(1, len(Fb) - 1):
        if Fb[i] > Fb[i - 1] and Fb[i] >= Fb[i + 1] and Fb[i] > 0.05 * Fb.max(): pk.append((float(frb[i]), float(Fb[i] / Fb.max())))
    pk = sorted(pk, key=lambda z: -z[1])[:4]
    fdq = crit.imag / 2 / np.pi
    c4.append(dict(SCR=scr, critical_mode=[float(crit.real), float(crit.imag)], f_dq_Hz=float(fdq), predicted_abc_Hz=[float(p.f0 - fdq), float(p.f0 + fdq)],
                   fft_peaks_Hz_relative_amplitude=pk))
OUT["C4_dq_to_abc_mapping"] = dict(cases=c4, method="nonlinear open-loop simulation, 10 ms 1 % grid-voltage dip, phase-a current deviation i_a = Re((i - i0) e^{j w0 t}), Hann window, zero-padded FFT; resolution limited by the ~0.7 s record (~1.4 Hz)")

# ---------------------------------------------------------------- C5  Pade
from J_common import pade_coeffs
def pade(n, Td):
    nu, de = pade_coeffs(n, Td); return np.poly1d(nu), np.poly1d(de)
ph = []
for Td in [1e-3, 2e-3, 3e-3, 5e-3]:
    for fHz in [25.0, 30.0, 110.0, 130.0, 170.0]:
        w = 2 * np.pi * fHz; s = 1j * w
        exact = -w * Td
        row = dict(Td_ms=Td * 1e3, f_Hz=fHz, exact_phase_deg=float(np.degrees(exact)))
        for n in (1, 2, 3, 5):
            nu, de = pade(n, Td); val = nu(s) / de(s)
            row[f"pade{n}_phase_error_deg"] = float(np.degrees(np.angle(val * np.exp(1j * w * Td))))
        ph.append(row)
OUT["C5a_pade_phase_error"] = ph


def comp_pade(phi_deg, Td, n, Tw=0.5, fc_hz=200.0):
    """Phase B/C compensator with the delay replaced by an order-n Pade approximant (n = 1 reproduces ssdc.gfix exactly)."""
    Tf = 1.0 / (2 * np.pi * fc_hz); T1, T2 = lead_lag(phi_deg)
    nu, de = pade(n, Td)
    blocks = [_ss([Tw, 0], [Tw, 1]), _ss([1], [Tf, 1]), _ss(nu.coeffs, de.coeffs), _ss([T1, 1], [T2, 1])]
    out = blocks[0]
    for b_ in blocks[1:]: out = series(out, b_)
    return out
# consistency: n=1 reproduces ssdc
pl = None
p = make_params(1.25); x0, w0, _ = equilibrium(p); pl = linearise(p, x0, w0)
A1 = closed_loop(pl, [(0, 0)], [comp_pade(-4.10, 1e-3, 1)], [1.033])[0]; A0 = cl_single(pl, 1.033, -4.10)
OUT["C5b_pade1_reproduces_phaseB"] = float(np.max(np.abs(np.sort_complex(np.linalg.eigvals(A1)) - np.sort_complex(np.linalg.eigvals(A0)))))
conv = []
for (scr, K, phi) in [(1.25, 1.033, -4.10), (1.25, 0.825, 0.0), (3.0, 1.688, 13.92), (1.25, 1.80, -26.0)]:
    p = make_params(scr); x0, w0, _ = equilibrium(p); pl = linearise(p, x0, w0)
    for Td in [1e-3, 3e-3, 5e-3]:
        row = dict(SCR=scr, K=K, phi_deg=phi, Td_ms=Td * 1e3)
        for n in (1, 2, 3, 4, 5, 6, 8):
            lam = np.linalg.eigvals(closed_loop(pl, [(0, 0)], [comp_pade(phi, Td, n)], [K])[0])
            osc = lam[(lam.imag > 1e-6) & (np.abs(lam) < 2 * np.pi * 400)]      # physically relevant band (< 400 Hz)
            row[f"n{n}_max_re"] = float(lam.real.max())
            row[f"n{n}_min_zeta_below400Hz"] = float(min(-l.real / abs(l) for l in osc))
        conv.append(row)
OUT["C5c_pade_order_convergence"] = conv

# ---------------------------------------------------------------- C6 operating point
op = []
for scr in [1.1, 1.25, 1.4, 1.6, 2.0, 3.0]:
    p = make_params(scr); x0, w0, _ = equilibrium(p); V_upf = float(outputs(x0, w0, p)[1])
    def vmag(iq):
        pp = make_params(scr, iq0=iq); xx, ww, _ = equilibrium(pp, guess=np.array([1.0, iq, 0.3, 0, 0, 0])); return outputs(xx, ww, pp)[1] - 1.0
    try:
        iq = brentq(vmag, -1.5, 0.0, xtol=1e-10)
        pp = make_params(scr, iq0=iq); xx, ww, _ = equilibrium(pp, guess=np.array([1.0, iq, 0.3, 0, 0, 0])); yy = outputs(xx, ww, pp)
        lam = np.linalg.eigvals(linearise(pp, xx, ww)[0])
        op.append(dict(SCR=scr, V_pcc_unity_pf=V_upf, iq_ref_for_V1=float(iq), Q_pcc=float(yy[3]), P_pcc=float(yy[2]), current_magnitude=float(np.hypot(1.0, iq)),
                       open_loop_max_re_unity_pf=float(np.linalg.eigvals(linearise(p, x0, w0)[0]).real.max()), open_loop_max_re_V1=float(lam.real.max())))
    except Exception as e:
        op.append(dict(SCR=scr, V_pcc_unity_pf=V_upf, failed=str(e)[:80]))
OUT["C6_operating_point"] = op

# ---------------------------------------------------------------- C7
import csv
TDm = [r for r in csv.DictReader(open(os.path.join(_HERE, "..", "results", "phaseF_time_domain_metrics.csv"))) if r["unstable_or_diverged"] != "True"]
dwmax = max(float(r["peak_dw_Hz"]) for r in TDm) / 50.0
OUT["C7_decoupling_frequency"] = dict(note="decoupling term j*X_f*i^c uses the nominal frequency; the exact term is j*X_f*(1+dw)*i^c. The largest |dw| in any non-diverged Phase F sag run bounds the neglected voltage term by |dw|*X_f*|i|.",
                                     largest_stable_dw_pu=dwmax, neglected_voltage_pu_bound=dwmax * 0.15 * 1.031)
json.dump(OUT, open(RES + "J1_checks.json", "w"), indent=1)
print(json.dumps({k: (v if not isinstance(v, list) else f"{len(v)} rows") for k, v in OUT.items()}, indent=1, default=str)[:3000])

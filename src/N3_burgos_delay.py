"""N3.3 - sensitivity of the Burgos-Mellado (Energies 2019) reproduction to the UNSTATED computation/PWM delay (the one parameter the paper
does not give that changes the PLL-mode crossing).  The Phase-M independent SI model (M5_burgos.py: rhs, equilibrium, PLL table, Lg table) is
reused unchanged; the converter voltage is passed through a Pade-3 delay block (scipy tf2ss on the standard [3/3] Pade of e^{-sT}) before the
filter.  Delays 0 (= Phase M), 50, 100, 150, 200, 300 us.  NOT a tuning of the benchmark: every delay value is reported, none is selected.
    python3 -I src/N3_burgos_delay.py -> results/N/N3_burgos_delay_sensitivity.csv
"""
import os, sys, csv, json
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from scipy.signal import tf2ss
from scipy.optimize import fsolve
import M5_burgos as B

RESN = os.path.join(_HERE, "..", "results", "N") + os.sep
NUM3 = np.array([-1.0, 12.0, -60.0, 120.0]); DEN3 = np.array([1.0, 12.0, 60.0, 120.0])      # Pade [3/3] of e^{-s} (unit delay)


def pade_block(T):
    A, Bm, C, D = tf2ss(NUM3, DEN3); return A / T, Bm[:, 0] / T, C[0], float(D[0, 0])


def rhs_delay(x, Lg, kp, ki, idr, Vg, T):
    """states: the 10 of M5_burgos + 3 Pade states per voltage channel (d, q)."""
    x10 = x[:10]; zd = x[10:13]; zq = x[13:16]
    i1 = x10[0] + 1j * x10[1]; gam = x10[2] + 1j * x10[3]; th = x10[4]; g = x10[5]; E1 = x10[6] + 1j * x10[7]; ig = x10[8] + 1j * x10[9]
    e = np.exp(-1j * th); E1c = E1 * e; i1c = i1 * e; wpll = B.W0 + kp * E1c.imag + g
    vc = B.KPI * (idr - i1c) + B.KII * gam + 1j * wpll * B.L1 * i1c; vcmd = vc / e
    if T > 0:
        Ap, Bp, Cp, Dp = pade_block(T)
        vd = Cp @ zd + Dp * vcmd.real; vq = Cp @ zq + Dp * vcmd.imag; v = vd + 1j * vq
        dzd = Ap @ zd + Bp * vcmd.real; dzq = Ap @ zq + Bp * vcmd.imag
    else: v = vcmd; dzd = np.zeros(3); dzq = np.zeros(3)
    di1 = (v - B.R1 * i1 - E1 - 1j * B.W0 * B.L1 * i1) / B.L1; dgam = idr - i1c; dE1 = (i1 - ig - 1j * B.W0 * B.C1 * E1) / B.C1; dig = (E1 - B.RG * ig - Vg - 1j * B.W0 * Lg * ig) / Lg
    return np.concatenate([[di1.real, di1.imag, dgam.real, dgam.imag, kp * E1c.imag + g, ki * E1c.imag, dE1.real, dE1.imag, dig.real, dig.imag], dzd, dzq])


def eig_delay(Lg, kp, ki, idr, Vg, T):
    x0, r0 = B.equilibrium(Lg, kp, ki, idr, Vg); x = np.concatenate([x0, np.zeros(6)])
    if T > 0:                                         # Pade states at steady state: z = -A^-1 B v
        Ap, Bp, Cp, Dp = pade_block(T); e = np.exp(-1j * x0[4]); i1 = x0[0] + 1j * x0[1]; gam = x0[2] + 1j * x0[3]; E1 = x0[6] + 1j * x0[7]
        wpll = B.W0; vc = B.KPI * (idr - i1 * e) + B.KII * gam + 1j * wpll * B.L1 * i1 * e; vcmd = vc / e
        x[10:13] = -np.linalg.solve(Ap, Bp) * vcmd.real; x[13:16] = -np.linalg.solve(Ap, Bp) * vcmd.imag
    x = fsolve(lambda xx: rhs_delay(xx, Lg, kp, ki, idr, Vg, T), x, xtol=1e-13); r = np.linalg.norm(rhs_delay(x, Lg, kp, ki, idr, Vg, T))
    n = len(x); A = np.zeros((n, n))
    for k in range(n):
        h = 1e-6 * max(1.0, abs(x[k])); ev = np.zeros(n); ev[k] = h
        A[:, k] = (rhs_delay(x + ev, Lg, kp, ki, idr, Vg, T) - rhs_delay(x - ev, Lg, kp, ki, idr, Vg, T)) / (2 * h)
    return np.linalg.eigvals(A), r


def main():
    Vg = 230 * np.sqrt(2); rows = []; summ = {}
    for T in (0.0, 50e-6, 100e-6, 150e-6, 200e-6, 300e-6):
        for scr, pub_bw in ((2.5942, 72.136), (1.4463, 30.898)):
            first = None
            for kp, ki, bw in B.PLL:
                if T == 0: lam, _, r = B.eig(B.LG[scr], kp, ki, 18.0, Vg)
                else: lam, r = eig_delay(B.LG[scr], kp, ki, 18.0, Vg, T)
                osc = lam[lam.imag > 1e-3]
                pll = osc[np.abs(osc.imag) < 2 * np.pi * 200]; zpll = float(np.min(-pll.real / np.abs(pll))) if len(pll) else np.nan
                unstable = bool(lam.real.max() >= 0 and r < 1e-6); ku = int(np.argmax(lam.real)); f_unst = float(abs(lam[ku].imag) / 2 / np.pi)
                rows.append(dict(delay_us=T * 1e6, SCR=scr, PLL_BW_Hz=bw, max_re=float(lam.real.max()), f_of_rightmost_Hz=f_unst, zeta_min_below_200Hz=zpll, unstable=unstable, eq_residual=r))
                if unstable and first is None: first = bw
            summ[f"T{T * 1e6:.0f}us_SCR{scr}"] = dict(first_unstable_BW=first, published=pub_bw, match=first == pub_bw)
            fu = [r for r in rows if r["delay_us"] == T * 1e6 and r["SCR"] == scr and r["unstable"]]
            print(f"delay {T * 1e6:4.0f} us SCR {scr}: first unstable BW {first} (published {pub_bw}); rightmost-root freq at first unstable row: {fu[0]['f_of_rightmost_Hz'] if fu else None}", flush=True)
    with open(RESN + "N3_burgos_delay_sensitivity.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    json.dump(summ, open(RESN + "N3_burgos_delay_summary.json", "w"), indent=1)


if __name__ == "__main__":
    main()

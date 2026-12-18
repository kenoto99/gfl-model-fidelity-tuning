"""M5 independent benchmark: Burgos-Mellado et al., Energies 12(7):1227, 2019 (doi 10.3390/en12071227).
Independent SI-unit dq model written for this benchmark only (no project model code imported).  Protocol: results/M/M5B_burgos_protocol.json.
Grid frame rotating at w0; complex dq phasors (amplitude-invariant).  States (10, as the paper's Eq. 44):
  i1 (2)  converter-side current        L1 di1/dt = v - R1 i1 - E1 - j w0 L1 i1
  gam (2) current-PI integrators        dgam/dt = i* - i1c         (control frame)
  th      PLL angle relative to w0 t    dth/dt = kp E1q + g
  g       PLL integrator                dg/dt  = ki E1q
  E1 (2)  PCC (C1) voltage              C1 dE1/dt = i1 - ig - j w0 C1 E1
  ig (2)  grid current                  Lg dig/dt = E1 - Rg ig - Vg - j w0 Lg ig
Control (PLL frame, e^{-j th}): v_c* = kp_i (i* - i1c) + ki_i gam + j w_PLL L1 i1c  (cross-coupling decoupling, no PCC feed-forward), v = v_c* e^{j th}.
"""
import os, sys, json, csv
import numpy as np
from scipy.optimize import fsolve
_HERE = os.path.dirname(os.path.abspath(__file__)); RESM = os.path.join(_HERE, "..", "results", "M") + os.sep
W0 = 2 * np.pi * 50.0
L1, R1, C1, RG = 2.3e-3, 0.2, 10e-6, 0.8
LG = {2.5942: 25.2e-3, 2.1652: 30.4e-3, 1.8577: 35.4e-3, 1.6265: 40.4e-3, 1.4463: 45.6e-3}
PLL = [(0.1388025, 3.0845, 10.277), (0.2710840, 12.322, 20.334), (0.4176300, 27.842, 30.898), (0.5432020, 49.382, 40.723), (0.6963750, 77.375, 51.514),
       (0.8334000, 111.12, 61.697), (0.9735680, 152.12, 72.136), (1.1116560, 198.51, 82.388), (1.2462000, 249.24, 92.336), (1.3856400, 307.92, 102.648)]
KPI, KII = 23.5422, 10701.0


def rhs(x, Lg, kp, ki, idr, Vg):
    i1 = x[0] + 1j * x[1]; gam = x[2] + 1j * x[3]; th = x[4]; g = x[5]; E1 = x[6] + 1j * x[7]; ig = x[8] + 1j * x[9]
    e = np.exp(-1j * th); E1c = E1 * e; i1c = i1 * e; wpll = W0 + kp * E1c.imag + g
    vc = KPI * (idr - i1c) + KII * gam + 1j * wpll * L1 * i1c; v = vc / e
    di1 = (v - R1 * i1 - E1 - 1j * W0 * L1 * i1) / L1; dgam = idr - i1c; dE1 = (i1 - ig - 1j * W0 * C1 * E1) / C1; dig = (E1 - RG * ig - Vg - 1j * W0 * Lg * ig) / Lg
    return np.array([di1.real, di1.imag, dgam.real, dgam.imag, kp * E1c.imag + g, ki * E1c.imag, dE1.real, dE1.imag, dig.real, dig.imag])


def equilibrium(Lg, kp, ki, idr, Vg):
    # steady state: currents/voltages from the network with i1 = idr aligned to E1 (E1q = 0); initial guess from phasor algebra
    Zc = 1 / (1j * W0 * C1); Zg = RG + 1j * W0 * Lg
    def res(z):
        th = z[0]; E1 = (z[1] + 1j * z[2]); i1 = idr * np.exp(1j * th); ig = i1 - E1 / Zc
        r1 = E1 - (Vg + Zg * ig); return [r1.real, r1.imag, (E1 * np.exp(-1j * th)).imag]
    z = fsolve(res, [0.3, Vg, 0.0], xtol=1e-13)
    th = z[0]; E1 = z[1] + 1j * z[2]; i1 = idr * np.exp(1j * th); ig = i1 - E1 / Zc
    v = E1 + (R1 + 1j * W0 * L1) * i1; vc = v * np.exp(-1j * th); gam = (vc - 1j * W0 * L1 * idr) / KII
    x = np.array([i1.real, i1.imag, gam.real, gam.imag, th, 0.0, E1.real, E1.imag, ig.real, ig.imag])
    x = fsolve(lambda xx: rhs(xx, Lg, kp, ki, idr, Vg), x, xtol=1e-13)
    r = np.linalg.norm(rhs(x, Lg, kp, ki, idr, Vg))
    return x, r


def eig(Lg, kp, ki, idr, Vg):
    x, r = equilibrium(Lg, kp, ki, idr, Vg); n = len(x); A = np.zeros((n, n))
    for k in range(n):
        h = 1e-6 * max(1.0, abs(x[k])); e = np.zeros(n); e[k] = h
        A[:, k] = (rhs(x + e, Lg, kp, ki, idr, Vg) - rhs(x - e, Lg, kp, ki, idr, Vg)) / (2 * h)
    return np.linalg.eigvals(A), x, r


def max_stable_id(Lg, kp, ki, Vg, imax=18.0):
    """largest i_d* in [0, imax] for which the linearisation is stable (bisection after a 0.25 A scan)."""
    grid = np.arange(0.25, imax + 1e-9, 0.25); last_ok = 0.0
    for i in grid:
        lam, x, r = eig(Lg, kp, ki, i, Vg)
        if r > 1e-6 or lam.real.max() >= 0: break
        last_ok = i
    else: return imax, None
    lo, hi = last_ok, last_ok + 0.25
    for _ in range(20):
        mid = 0.5 * (lo + hi); lam, x, r = eig(Lg, kp, ki, mid, Vg)
        if r <= 1e-6 and lam.real.max() < 0: lo = mid
        else: hi = mid
    return lo, (hi if hi <= imax else None)


def main():
    P = json.load(open(RESM + "M5B_burgos_protocol.json"))
    T1 = {(1.8577, 10.277): 18, (1.8577, 20.334): 18, (1.8577, 30.898): 18, (1.8577, 40.723): 18, (1.8577, 51.514): 15.7,
          (1.6265, 10.277): 18, (1.6265, 20.334): 18, (1.6265, 30.898): 18, (1.6265, 40.723): 17.5, (1.6265, 51.514): 11.8,
          (1.4463, 10.277): 18, (1.4463, 20.334): 18, (1.4463, 30.898): 18, (1.4463, 40.723): 13.2, (1.4463, 51.514): 8.7}
    rows = []; out = {}
    for label, Vg in (("primary_325V", 230 * np.sqrt(2)), ("secondary_266V", 230 * np.sqrt(2) * np.sqrt(2 / 3))):
        n_ok = 0; n = 0
        for (scr, bw), pub in T1.items():
            kp, ki, _ = next(r for r in PLL if abs(r[2] - bw) < 1e-6); m, _ = max_stable_id(LG[scr], kp, ki, Vg)
            ok = (m >= 17.5) if pub >= 18 else abs(m - pub) <= max(1.5, 0.1 * pub); n += 1; n_ok += ok
            rows.append(dict(assumption=label, test="T1_max_id", SCR=scr, PLL_BW_Hz=bw, published_model_A=pub, ours_A=round(m, 3), match=bool(ok)))
        cross = {}
        for scr, pub_bw in ((2.5942, 72.136), (1.4463, 30.898)):
            zs = []
            for kp, ki, bw in PLL:
                lam, x, r = eig(LG[scr], kp, ki, 18.0, Vg); osc = lam[lam.imag > 1e-3]
                zs.append((bw, float(lam.real.max()), float(np.min(-osc.real / np.abs(osc))) if len(osc) else 1.0, r))
            first = next((z[0] for z in zs if z[1] >= 0), None); idx_pub = [z[0] for z in zs].index(pub_bw)
            ok = first == pub_bw or (first is not None and abs([z[0] for z in zs].index(first) - idx_pub) == 1 and abs(zs[idx_pub][2]) < 0.01)
            cross[scr] = dict(first_unstable_BW=first, published=pub_bw, match=bool(ok), table=[(z[0], round(z[1], 3), round(z[2], 4)) for z in zs])
            rows.append(dict(assumption=label, test="T2_crossing", SCR=scr, PLL_BW_Hz=pub_bw, published_model_A=18, ours_A=None, match=bool(ok), first_unstable_BW=first))
        frac = n_ok / n; both = all(c["match"] for c in cross.values())
        verdict = "REPRODUCED" if frac >= 0.8 and both else ("PARTIALLY REPRODUCED" if frac >= 0.5 else "NOT REPRODUCED")
        out[label] = dict(T1_matched=n_ok, T1_total=n, T2=cross, verdict=verdict)
        print(label, n_ok, "/", n, {s: (c["first_unstable_BW"], c["published"]) for s, c in cross.items()}, verdict, flush=True)
    with open(RESM + "M5B_burgos_results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) + ["first_unstable_BW"]); w.writeheader(); w.writerows(rows)
    json.dump(out, open(RESM + "M5B_burgos_summary.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main()

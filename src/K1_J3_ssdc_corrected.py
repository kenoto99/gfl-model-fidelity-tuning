"""
K1 correction run: J3b/J3c (SSDC applied to the Wu et al. benchmark) recomputed with a WELL-CONDITIONED Pade realisation.

Defect found in K1: src/J3_apply_ssdc.py builds the SSDC Pade-5 block with tf2ss(nu, de) at Td = 1 ms (matrix entries ~Td^-5) and then
obtains the closed-loop matrix by FINITE DIFFERENCES over plant + controller states.  The finite-difference Jacobian is corrupted
(e.g. K = 1, phi = 0: max Re 12.92 1/s vs 4.45 1/s from an analytic plant/controller assembly; see results/K/K1_J3_ssdc_check.json).
J2/J4 are not affected (they assemble plant and controller analytically via J_common.cl_parts; J4_model already uses a time-scaled
realisation).  This script re-runs the unchanged J3b/J3c logic with the time-scaled realisation (Pade for Td = 1, then A/Td, B/Td),
verified against the analytic assembly, and writes NEW files; the original J3 outputs are preserved unchanged.
    python3 -I src/K1_J3_ssdc_corrected.py -> results/K/K1corr_J3_ssdc_on_benchmark.json, K1corr_J3_ssdc_grid.csv,
                                              K1corr_J3_ssdc_nominal.json/.csv, K1_J3_ssdc_check.json
"""
import os, sys, json, csv
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from scipy.signal import tf2ss
import J3_apply_ssdc as S
import J3_benchmark as B
from J_common import pade_coeffs
from ssdc import _ss, series
from tracking import lead_lag

RESK = os.path.join(_HERE, "..", "results", "K") + os.sep; os.makedirs(RESK, exist_ok=True)


def ctl_ss_good(phi, fc_centre, Td=1e-3, Tw=0.5, fc_lp=200.0):
    T1, T2 = lead_lag(phi, wc=2 * np.pi * fc_centre); Tf = 1 / (2 * np.pi * fc_lp)
    nu, de = pade_coeffs(5, 1.0); A, Bm, C, D = tf2ss(nu, de); pd = (A / Td, Bm / Td, C, D)
    out = _ss([Tw, 0], [Tw, 1])
    for b_ in [_ss([1], [Tf, 1]), pd, _ss([T1, 1], [T2, 1])]: out = series(out, b_)
    return out


def analytic_maxre(p, K, phi, fc):
    x0 = B.equilibrium(p, P_ref=1.0, U_ref=1.0); n = 8; h = 1e-7
    f = lambda x, u: B.rhs(x, p, 1.0, 1.0, p["E"], ssdc_u=u)
    y = lambda x, u: (p["kp_pll"] * B.algebra(x, p, 1.0, 1.0, p["E"], ssdc_u=u)["vq"] + x[3]) / B.W0
    A = np.zeros((n, n)); C = np.zeros(n)
    for k in range(n):
        e = np.zeros(n); e[k] = h * max(1, abs(x0[k])); A[:, k] = (f(x0 + e, 0) - f(x0 - e, 0)) / (2 * e[k]); C[k] = (y(x0 + e, 0) - y(x0 - e, 0)) / (2 * e[k])
    Bv = (f(x0, h) - f(x0, -h)) / (2 * h); D = (y(x0, h) - y(x0, -h)) / (2 * h)
    a, b, c, d = ctl_ss_good(phi, fc); den = 1 + K * d[0, 0] * D; ux = -K * d[0, 0] * C / den; uc = -K * c[0] / den
    Acl = np.block([[A + np.outer(Bv, ux), np.outer(Bv, uc)], [np.outer(b[:, 0], C + D * ux), a + np.outer(b[:, 0], D * uc)]])
    return float(np.linalg.eigvals(Acl).real.max())


def check():
    p = B.pu_params(11.0); fc = 4.989434888313607; rows = []
    for K, phi in ((0.25, -70.0), (1.0, 0.0), (4.0, -40.0), (2.0, 20.0)):
        rows.append(dict(K=K, phi=phi, original_fd_raw_tf2ss=float(S.closed_loop_eigs(p, S.ctl_ss(phi, fc), K).real.max()),
                         fd_time_scaled=float(S.closed_loop_eigs(p, ctl_ss_good(phi, fc), K).real.max()), analytic_assembly=analytic_maxre(p, K, phi, fc)))
    json.dump(dict(rows=rows, note="max Re of the nominal benchmark closed loop (PLL 11 Hz, E = 1, SCR 1.1)"), open(RESK + "K1_J3_ssdc_check.json", "w"), indent=1)
    return rows


def nominal():
    p = B.pu_params(11.0); rows = []
    for fc in (3.0, 5.0, 8.0):
        for K in (0.0, 0.25, 0.5, 1, 2, 4, 8, 16):
            for phi in np.arange(-80, 81, 20.0):
                try: mre, z = S.metric(S.closed_loop_eigs(p, S.ctl_ss(phi, fc), K))
                except Exception: mre, z = np.nan, np.nan
                rows.append(dict(centre_Hz=fc, K=K, phi=phi, max_re=mre, zeta_min=z))
    w = csv.DictWriter(open(RESK + "K1corr_J3_ssdc_nominal.csv", "w", newline=""), fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    ok = [r for r in rows if r["max_re"] < 0]
    out = dict(n=len(rows), n_stable=len(ok), stable_points=ok, best=min(rows, key=lambda r: r["max_re"] if r["max_re"] == r["max_re"] else 1e9))
    json.dump(out, open(RESK + "K1corr_J3_ssdc_nominal.json", "w"), indent=1); return out


if __name__ == "__main__":
    print(json.dumps(check(), indent=0))
    S.ctl_ss = ctl_ss_good; S.RESJ = RESK + "K1corr_"           # same J3b logic, corrected realisation, new output names
    S.main()
    print(json.dumps({k: v for k, v in nominal().items() if k != "stable_points"}, indent=1))

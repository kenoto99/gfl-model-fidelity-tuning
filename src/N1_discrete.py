"""Phase N - N1.1 discrete-time (sampled-data) verification of the exact-delay roots, pre-declared in N0_Frozen_Protocol.json.
Sampled-data model: the delay-free part G = (A, B, C, D) (plant + controller, as linearised by CutM) is discretised with a zero-order hold
on the delayed channels at T_s = 1/f_s = 200 us.  The inner delay T_di = n T_s + tau (0 <= tau < T_s) is applied as in a PWM converter: over
[k T_s, k T_s + tau) the plant sees y_d[k - n - 1], over [k T_s + tau, (k+1) T_s) it sees y_d[k - n]  (modified ZOH, two-segment integral).
The controller's own feed-through (predictor: v_act is the controller's last applied command; feed-forward: sampled PCC voltage) uses
y_d[k - n_c], n_c = ceil(T_di / T_s), i.e. the value being applied at the sampling instant.  The SSDC delay T_d = 1 ms = 5 samples (integer).
Lifted state  [x[k]; y_d[k-1]; ...; y_d[k-N]],  N = max(n + 1, n_c, 5).  Eigenvalues z -> s = ln(z)/T_s (principal branch, |Im s| <= w_N).
Comparison with the exact continuous-delay roots (N1_objective.exact_roots) below the Nyquist frequency: for every exact root with f < 1 kHz
the nearest discrete mode is reported with |df|/f and |dzeta| against the pre-declared tolerances (5 %, 0.05); roots in 1-2.5 kHz reported.
    python3 -I src/N1_discrete.py [designs.json]    -> results/N/N1_discrete_check.csv, N1_discrete_summary.json
"""
import os, sys, json, csv
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from scipy.linalg import expm
import M_opt as M, N1_objective as N

RESN = os.path.join(_HERE, "..", "results", "N") + os.sep
TS = 1.0 / N.F_S


def lifted(c, Ts=TS):
    A, B, C, D = c.G; nx = A.shape[0]; Tdi, Td = c.Tdi, c.Td
    n = int(np.floor(Tdi / Ts + 1e-9)); tau = Tdi - n * Ts
    if tau < 1e-12: tau = 0.0
    nc = int(np.ceil(Tdi / Ts - 1e-9)); nd = int(round(Td / Ts)); assert abs(Td / Ts - nd) < 1e-9
    def intexp(T):                                             # int_0^T e^{A s} ds  via the augmented exponential
        Mx = np.zeros((nx + 1, nx + 1)); Mx[:nx, :nx] = A * T; Mx[:nx, nx] = T
        E = expm(Mx); return E[:nx, nx:nx + 1] * np.ones((1, 1))  # (nx,1) = int_0^T e^{As} ds applied to unit vector... use full matrix below
    def Gam(T0, T1):                                           # int_{T0}^{T1} e^{A (Ts - s)} ds B
        if T1 <= T0: return np.zeros((nx, 3))
        Mx = np.zeros((2 * nx, 2 * nx)); Mx[:nx, :nx] = A; Mx[:nx, nx:] = np.eye(nx)
        E1 = expm(Mx * (Ts - T0)); E0 = expm(Mx * (Ts - T1))     # int_0^T e^{As} ds = E[:nx, nx:]
        return (E1[:nx, nx:] - E0[:nx, nx:]) @ B
    Phi = expm(A * Ts)
    G_old = Gam(0.0, tau)                                      # applied during [0, tau): y_d[k-n-1]
    G_new = Gam(tau, Ts)                                       # applied during [tau, Ts): y_d[k-n]
    Nh = max(n + 1, nc, nd, 1); nz = nx + 3 * Nh
    # inner channels (0, 1): plant delays n/n+1; controller feed-through uses lag nc; SSDC channel (2): lag nd for both plant and controller
    def lagsel(ch, lag):                                       # selector of y_d[k-lag] channel ch in the lifted state (lag >= 1)
        v = np.zeros(nz); v[nx + 3 * (lag - 1) + ch] = 1.0; return v
    Phi_l = np.zeros((nz, nz)); Phi_l[:nx, :nx] = Phi
    # plant input contributions
    for ch in (0, 1):
        if n >= 1: Phi_l[:nx, :] += np.outer(G_new[:, ch], lagsel(ch, n))
        Phi_l[:nx, :] += np.outer(G_old[:, ch], lagsel(ch, n + 1))
    Phi_l[:nx, :] += np.outer(Gam(0.0, Ts)[:, 2], lagsel(2, nd))
    # current y_d[k] = C x[k] + D u_c[k], u_c = [y_d[k-nc] (ch 0,1), y_d[k-nd] (ch 2)]  -> becomes y_d[k-1] slot next step
    Ysel = np.zeros((3, nz)); Ysel[:, :nx] = C
    for ch in (0, 1): Ysel += np.outer(D[:, ch], lagsel(ch, nc))
    Ysel += np.outer(D[:, 2], lagsel(2, nd))
    # the n = 0 case (T_di < T_s): the plant sees y_d[k] itself during [tau, Ts) -> algebraic through Ysel
    if n == 0:
        for ch in (0, 1): Phi_l[:nx, :] += np.outer(G_new[:, ch], Ysel[ch])
    Phi_l[nx:nx + 3, :] = Ysel
    for lag in range(2, Nh + 1): Phi_l[nx + 3 * (lag - 1): nx + 3 * lag, nx + 3 * (lag - 2): nx + 3 * (lag - 1)] = np.eye(3)
    return Phi_l, dict(n=n, tau=tau, nc=nc, nd=nd, N=Nh)


def discrete_modes(c, Ts=TS):
    Phi_l, meta = lifted(c, Ts); z = np.linalg.eigvals(Phi_l)
    z = z[np.abs(z) > 1e-12]; s = np.log(z.astype(complex)) / Ts
    return s[s.imag >= -1e-9], meta, z


def compare(c, f_lo=1000.0, tol_f=0.05, tol_z=0.05):
    r = N.exact_roots(c); sd, meta, z = discrete_modes(c)
    rows = []
    for s in r:
        if s.imag < 1e-6 or s.imag > N.W_NYQ: continue
        f = abs(s) / 2 / np.pi; ze = -s.real / abs(s)
        cand = sd[sd.imag > 1e-6]
        if len(cand) == 0: continue
        k = int(np.argmin(np.abs(cand - s))); q = cand[k]; fq = abs(q) / 2 / np.pi; zq = -q.real / abs(q)
        rows.append(dict(f_exact_Hz=f, zeta_exact=ze, f_discrete_Hz=fq, zeta_discrete=zq, df_rel=abs(fq - f) / f, dzeta=abs(zq - ze), band="<1kHz" if f < f_lo else "1-2.5kHz",
                         within_tol=bool(abs(fq - f) / f <= tol_f and abs(zq - ze) <= tol_z)))
    return rows, meta, dict(rho=float(np.abs(np.linalg.eigvals(c.G[3][:2, :2])).max()), max_abs_z=float(np.abs(z).max()), stable_discrete=bool(np.abs(z).max() < 1.0), alpha_exact=float(r.real.max()))


def main(designs):
    out, summ = [], []
    for name, p in designs.items():
        for scr, d in ((1.25, 450), (5.0, 500), (2.0, 100), (3.0, 300), (1.6, 200)):
            c = M.build(p, scr, d); c.linearise(); rows, meta, info = compare(c)
            for r in rows: out.append(dict(design=name, SCR=scr, delay_us=d, **r))
            lo = [r for r in rows if r["band"] == "<1kHz"]; hi = [r for r in rows if r["band"] != "<1kHz"]
            summ.append(dict(design=name, SCR=scr, delay_us=d, n=meta["n"], tau_us=meta["tau"] * 1e6, nc=meta["nc"], n_modes_lt1k=len(lo), n_within_tol_lt1k=sum(r["within_tol"] for r in lo),
                             n_modes_1_2p5k=len(hi), max_df_rel_1_2p5k=max([r["df_rel"] for r in hi], default=np.nan), max_dzeta_1_2p5k=max([r["dzeta"] for r in hi], default=np.nan),
                             worst_zeta_exact=min([r["zeta_exact"] for r in rows], default=np.nan), worst_zeta_discrete=min([r["zeta_discrete"] for r in rows], default=np.nan), **info))
            print(summ[-1], flush=True)
    with open(RESN + "N1_discrete_check.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
    json.dump(summ, open(RESN + "N1_discrete_summary.json", "w"), indent=1, default=float)
    return summ


if __name__ == "__main__":
    if len(sys.argv) > 1: designs = json.load(open(sys.argv[1]))
    else:
        RESM = os.path.join(_HERE, "..", "results", "M") + os.sep
        C = list(csv.DictReader(open(RESM + "M2c_summary.csv"))); R = list(csv.DictReader(open(RESM + "M1_All_Runs.csv")))
        designs = {"M2c_" + a: json.loads(max([r for r in C if r["arch"] == a], key=lambda r: float(r["train_obj"]))["params"]) for a in ("SF_ALL", "SSDC_F")}
        for a in ("SF_ALL", "SSDC_F"):
            g = [r for r in R if (r["tag"], r["arch"], r["cls"], r["opt"]) == ("M1", a, "P30A", "DE")]; designs["M1_" + a] = json.loads(max(g, key=lambda r: float(r["train_obj"]))["params"])
    main(designs)

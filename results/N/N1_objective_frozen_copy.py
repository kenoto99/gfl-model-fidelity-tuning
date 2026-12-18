"""Phase N - corrected robust objective (N1.1) and well-posedness constraint (N1.2).  Pre-registered in results/N/N0_Frozen_Protocol.json.

Model: M_model.CutM (unchanged); delay-free linearisation G = (A, B, C, D) with the two delay channels (inner delay Tdi on v_act, SSDC
delay Td on y_lpf) cut open.  Characteristic function  det M(s),  M(s) = [[sI - A, -B], [-E(s) C, I - E(s) D]].

Well-posedness / strong stability of the neutral part.  The delayed algebraic loop is  u_d(t) = D u_d(t - T) + C x(t - T);  its difference
operator is exponentially stable iff  rho_sup = sup_theta rho(D diag(1, 1, e^{j theta})) < 1  (Hale & Verduyn Lunel; Michiels & Niculescu).
Row 3 of D is zero (the SSDC delay input y_lpf = x_f is a state), so rho_sup = rho(D11), D11 = the 2x2 block v_act -> v_cmd, which is the
real representation of the complex scalar
        D11 = (-Kpi + j XF - Rv) Tp WB/XF (1 - a) + g a,       a = Xg / (Xf + Xg)              (predictor + PCC feed-forward)
(verified against the numerical G[3] in N0).  rho(D11) >= 1 implies an infinite chain of characteristic roots with Re s -> ln(rho)/Tdi > 0
(reproduced in N0 for the Phase-M EXP winners at SCR 5), i.e. the interconnection is not a well-posed stable system.  Because |D11| is convex
in a in [0, a(SCR_min)], the supremum over SCR in [1.1, inf) is attained at SCR = 1.1 or at the stiff limit a = 0.  The return-difference
margin is  sigma_min(I - D11 z), |z| = 1  (reported; the constraint itself is rho(D11) < 1, no tunable threshold).

Mode set.  Roots are found exactly: Newton (log-derivative, K_cutmodel.newton) from (i) all Pade-9 closed-loop eigenvalues with Im >= 0 and
|s| <= 2 pi 5 kHz and (ii) seeds on the neutral chain  s = ln(rho)/Tdi + j 2 pi f, f = 250 ... 2500 Hz; converged roots are de-duplicated.
The physically admissible oscillatory mode set OMEGA is the set of exact roots with 0 < Im s <= 2 pi f_N, f_N = f_s / 2 = 2.5 kHz, the Nyquist
frequency of the 5 kHz sampled controller / PWM used in every EMT model of Phases K-M: the continuous-delay model does not represent the
sampled controller above f_N (its discrete spectrum is periodic), so the chain roots above f_N (whose damping -> 0 as 1/f) are a property of
the continuous idealisation, not of the converter.  No other spectral exclusion is applied; Pade-approximation artefacts cannot enter
because every mode is an exact root.  Completeness is checked post hoc by the argument principle (N1_verify.py).
Per case:  zeta_case = min over OMEGA of -Re s / |s|  (1 if OMEGA is empty: no oscillatory mode below f_N);
           alpha_case = max Re s over ALL found roots (real poles included) = spectral abscissa;
           alpha_case >= 0  ->  zeta_case := -1 (unstable; Phase-M convention kept so that J stays on the same scale).
J = min over the training cases of zeta_case;  ALPHA = max over the cases of alpha_case (supplementary objective, reported, not optimised).
"""
import os, sys, json
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
import K4_2_optimize as O4
import M_opt as M
from J4_model import XF, RF, WB, grid

F_S = 5000.0; F_NYQ = F_S / 2; W_NYQ = 2 * np.pi * F_NYQ; W_SEED = 2 * np.pi * 5000.0
PADE_SEED = (7, 11); CHAIN_F = np.array([500.0, 1000.0, 1500.0, 2000.0, 2500.0])
NEWTON_TOL = 1e-8; DEDUP = 1e-6          # Newton: a relative step < 1e-8 implies a root error ~1e-16 (quadratic convergence)
SCR_MIN, SCR_MAX = 1.1, 5.0          # declared robustness envelope (hold-out envelope); stiff limit reported only
TRAIN_EXTRA = [(4.5, d, {}) for d in (100, 300, 450)]          # N0 pre-registered extension of the training envelope (not in hold-out: 4.0, 5.0; not in validation: 3.5)
CASES = O4.CASES + TRAIN_EXTRA


def D11(p, scr, xr=10.0, xf_plant=1.0):
    Rg, Xg = grid(scr, xr); a = Xg / (XF * xf_plant + Xg)
    Kpi = 2 * np.pi * p["fc_cl"] * XF / WB; Tp = p["Tp_us"] * 1e-6 if p.get("pred") else 0.0
    return (-Kpi + 1j * XF - Rv_of(p)) * Tp * WB / XF * (1 - a) + p.get("g", 1.0) * a


def Rv_of(p): return p.get("Rv", 0.0)


def wellposed(p, xr=10.0):
    """rho(D11) over SCR in [SCR_MIN, SCR_MAX] (|D11| convex in a -> end points), the stiff-limit value and the return-difference margin."""
    r_lo = abs(D11(p, SCR_MIN, xr)); r_hi = abs(D11(p, SCR_MAX, xr)); r_inf = abs(D11(p, 1e12, xr))
    rho = max(r_lo, r_hi)
    return dict(rho_sup=float(rho), rho_at_scr_min=float(r_lo), rho_at_scr_max=float(r_hi), rho_stiff=float(r_inf),
                sigma_min_return_diff=float(1 - rho), wellposed=bool(rho < 1.0))      # sigma_min(I - w D11) over |w| = 1 equals 1 - |D11| (normal 2x2 block)


def ssdc_open_poles(c):
    """Open-loop poles of the disconnected SSDC filter chain (washout, LPF, lead-lag) - removed from alpha_all when K = 0."""
    from J4_model import TW, FC_LP
    return np.array([-1.0 / TW, -2 * np.pi * FC_LP, -1.0 / c.T2])


GRID_F = np.array([400.0, 1000.0, 1600.0, 2200.0]); GRID_Z = (0.15, 0.5, 0.8)       # additional seed grid in the admissible region (completeness; N0 pilot)


def _Ms_T(c, s, Tdi):
    """Characteristic matrices M(s) for seeds s with per-seed inner delay Tdi (array); SSDC delay c.Td."""
    A, B, C, D = c.G; n = A.shape[0]; s = np.asarray(s, complex); Tdi = np.asarray(Tdi, float)
    Ev = np.stack([np.exp(-s * Tdi), np.exp(-s * Tdi), np.exp(-s * c.Td)], 1)
    M = np.zeros((len(s), n + 3, n + 3), complex)
    M[:, :n, :n] = s[:, None, None] * np.eye(n) - A; M[:, :n, n:] = -B
    M[:, n:, :n] = -Ev[:, :, None] * C[None]; M[:, n:, n:] = np.eye(3) - Ev[:, :, None] * D[None]
    return M, Ev


def newton_batch(c, seeds, tol=NEWTON_TOL, maxit=25, Tdi=None):
    """Batched Newton (log-derivative) on the exact characteristic function; Tdi = per-seed inner delay (default c.Tdi).  Returns (roots, ok)."""
    A, B, C, D = c.G; n = A.shape[0]; s = np.array(seeds, complex); N = len(s)
    s = s + 1e-9 * (1.0 + np.abs(s)) * (1 + 1j)          # seeds that are already exact roots (decoupled poles) would make M(s) singular
    Tdi = np.full(N, c.Tdi) if Tdi is None else np.asarray(Tdi, float)
    done = np.zeros(N, bool); ok = np.zeros(N, bool); last = np.full(N, np.inf)
    for it in range(maxit):
        act = ~done
        if not act.any(): break
        sa = s[act]; Ta = Tdi[act]; Ms, Ev = _Ms_T(c, sa, Ta); T3 = np.stack([Ta, Ta, np.full(len(sa), c.Td)], 1)
        Mp = np.zeros_like(Ms); Mp[:, :n, :n] = np.eye(n); Mp[:, n:, :n] = (T3 * Ev)[:, :, None] * C[None]; Mp[:, n:, n:] = (T3 * Ev)[:, :, None] * D[None]
        sing = np.zeros(len(sa), bool)
        with np.errstate(all="ignore"):
            try: X = np.linalg.solve(Ms, Mp)
            except np.linalg.LinAlgError:                       # an iterate landed exactly on a root (M singular): converged if the last step was small
                X = np.empty_like(Mp)
                for k in range(len(sa)):
                    try: X[k] = np.linalg.solve(Ms[k], Mp[k])
                    except np.linalg.LinAlgError: X[k] = np.nan; sing[k] = True
            tr = np.trace(X, axis1=1, axis2=2); step = 1.0 / tr
        bad = ~np.isfinite(step); step[bad] = 0.0
        sa = sa - step; s[act] = sa; bad |= np.abs(sa) > 4 * W_SEED            # diverging iterates are abandoned
        conv = np.abs(step) < tol * np.maximum(1.0, np.abs(sa)); idx = np.where(act)[0]
        exact = sing & (last[act] < 1e-6 * np.maximum(1.0, np.abs(sa)))
        ok[idx[(conv & ~bad) | exact]] = True; done[idx[conv | bad]] = True; last[idx] = np.abs(step)
    return s, ok


def _seeds(c, n_seed=PADE_SEED):
    lam = np.linalg.eigvals(c.pade_cl(*n_seed)[0])
    seeds = [l for l in lam if abs(l) <= W_SEED and l.imag >= -1e-9]
    rho = float(np.abs(np.linalg.eigvals(c.G[3][:2, :2])).max())
    if rho > 1e-12: seeds += [np.log(rho) / c.Tdi + 1j * 2 * np.pi * f for f in CHAIN_F]
    seeds += [2 * np.pi * f * (-z + 1j * np.sqrt(1 - z * z)) for f in GRID_F for z in GRID_Z]
    return seeds


def _dedup(r, ok):
    out = []
    for s, o in zip(r, ok):
        if not o or not np.isfinite(s): continue
        if s.imag < 0: s = np.conj(s)
        if abs(s) > 2 * W_SEED: continue
        if not any(abs(s - q) < DEDUP * max(1.0, abs(s)) for q in out): out.append(s)
    return np.array(out, complex)


def exact_roots_multi(c, delays):
    """Roots for several inner delays (same linearisation) in ONE batched Newton call; returns list of arrays."""
    seeds, T = [], []
    for d in delays:
        c.Tdi = d; sd = _seeds(c); seeds += sd; T += [d] * len(sd)
    r, ok = newton_batch(c, seeds, Tdi=T); T = np.array(T); out = []
    for d in delays: m = T == d; out.append(_dedup(r[m], ok[m]))
    return out


def exact_roots(c, n_seed=PADE_SEED):
    """All converged exact-delay roots (Im >= 0) from Pade seeds, neutral-chain seeds and a coarse seed grid; de-duplicated."""
    if not hasattr(c, "G"): c.linearise()
    r, ok = newton_batch(c, _seeds(c, n_seed)); return _dedup(r, ok)


def case_metrics(c, r=None):
    r = exact_roots(c) if r is None else r
    if len(r) == 0: return dict(zeta=float("nan"), alpha=float("nan"), alpha_omega=float("nan"), n_roots=0, f_worst=float("nan"))
    alpha = float(r.real.max())
    osc = r[(r.imag > 1e-6) & (r.imag <= W_NYQ)]
    if len(osc):
        zs = -osc.real / np.abs(osc); i = int(np.argmin(zs)); zeta = float(zs[i]); fw = float(abs(osc[i]) / 2 / np.pi); a_om = float(osc.real.max())
    else: zeta, fw, a_om = 1.0, float("nan"), float("nan")
    if alpha >= 0: zeta = -1.0
    ra = r
    if c.K == 0.0:
        op = ssdc_open_poles(c); ra = np.array([s for s in r if not (abs(s.imag) < 1e-6 and np.min(np.abs(s.real - op)) < 1e-6 * max(1.0, abs(s)))], complex)
    alpha_all = float(ra.real.max()) if len(ra) else float("nan")
    return dict(zeta=zeta, alpha=alpha, alpha_all=alpha_all, alpha_omega=a_om, n_roots=int(len(r)), f_worst=fw)


def evaluate(p, effort=False, bmin=None, full=False, idbw=None, cases=None):
    """Corrected objective: same structure/penalties as K4_2_optimize.evaluate; metric = case_metrics; + well-posedness constraint."""
    cases = CASES if cases is None else cases
    zs, als, aos, fws = [], [], [], []; viol = 0.0; ue = 0.0 if (effort and (p.get("K", 0) > 0 or p.get("sched"))) else None
    try:
        wp = wellposed(p)
        if not wp["wellposed"]: viol += 1.0 + 10.0 * (wp["rho_sup"] - 1.0)
        groups = {}
        for s, d, over in cases: groups.setdefault((s, json.dumps(over, sort_keys=True)), []).append((d, over))
        for (s, _), lst in groups.items():
            over = lst[0][1]; c = M.build(p, s, lst[0][0], over); c.linearise()
            if not c.limits["inactive"]: viol += 1.0
            roots = exact_roots_multi(c, [d * 1e-6 for d, _ in lst]) if wp["wellposed"] else [None] * len(lst)
            for (d, _), rr in zip(lst, roots):
                c.Tdi = d * 1e-6
                if wp["wellposed"]:
                    m = case_metrics(c, rr); zs.append(m["zeta"]); als.append(m["alpha_all"]); aos.append(m["alpha_omega"]); fws.append(m["f_worst"])
                else: zs.append(-1.0); als.append(float("nan")); aos.append(float("nan")); fws.append(float("nan"))     # ill-posed: no finite spectral abscissa
                if ue is not None: ue = max(ue, O4.effort_of(c, 5))
        if ue is not None: viol += max(0.0, ue - O4.U_MAX) * 10
        pm = None
        if bmin is not None or full:
            pm = O4.classP_metrics(p, 5)
            if bmin is not None: viol += O4.classP_violation(pm, bmin, idbw) * 10
    except Exception as e:
        return -5.0, dict(J=-5.0, failed=True, err=str(e)[:60])
    if any(np.isnan(zs)): return -5.0, dict(J=-5.0, failed=True, err="no roots found")
    J = float(min(zs)); wpk = wp["wellposed"]
    info = dict(J=J, J_mean=float(np.mean(zs)), alpha_all_max=float(np.nanmax(als)) if wpk else float("inf"), alpha_omega_max=float(np.nanmax(aos)) if (wpk and np.isfinite(aos).any()) else float("nan"),
                n_stable=int(sum(z > 0 for z in zs)), u_gain=ue, violation=viol, rho_sup=wp["rho_sup"], rho_stiff=wp["rho_stiff"], sigma_min_rd=wp["sigma_min_return_diff"],
                wellposed=wpk, f_worst_Hz=float(fws[int(np.argmin(zs))]) if wpk else float("nan"))
    if pm: info.update(pm)
    return J - viol, info


def obj(arch, cls, p):
    f, info = evaluate(p, M.ARCH[arch].get("effort", False), O4.CLASSES[cls].get("bmin"), idbw=O4.CLASSES[cls].get("idbw"))
    return float(f), info


def lin_eval(p, cases):
    """Hold-out / validation with the corrected metric: per-case rows + summary."""
    rows = []
    for g, s, d, over in cases:
        over = dict(over)
        try:
            kw = M.params_to_kw(p, s)
            if "Tp_err" in over: e = over.pop("Tp_err"); kw["Tp"] = kw["Tp"] * (1 + e) if kw["pred"] else None
            xr = over.get("xr", 10.0); xfp = over.get("xf_plant", 1.0)
            kw.update(over); c = M.CutM(s, Tdi=d * 1e-6, **kw); c.linearise()
            rho = float(np.abs(np.linalg.eigvals(c.G[3][:2, :2])).max())
            if rho >= 1.0: m = dict(zeta=-1.0, alpha=float("inf"), alpha_all=float("inf"), alpha_omega=float("inf"), n_roots=0, f_worst=float("nan"))
            else: m = case_metrics(c)
            rows.append(dict(group=g, SCR=s, delay_us=d, over=json.dumps(over), valid=True, zeta=m["zeta"], alpha=m["alpha"], alpha_all=m["alpha_all"], alpha_omega=m["alpha_omega"], f_worst_Hz=m["f_worst"], rho=rho, n_roots=m["n_roots"], limits_inactive=c.limits["inactive"]))
        except Exception as e:
            rows.append(dict(group=g, SCR=s, delay_us=d, over=json.dumps(over), valid=False, error=str(e)[:60]))
    ok = [r for r in rows if r["valid"]]
    zs = [r["zeta"] for r in ok]; al = [r["alpha_all"] for r in ok]; ao = [r["alpha_omega"] for r in ok if np.isfinite(r["alpha_omega"])]
    summ = dict(min_zeta=float(min(zs)) if zs else np.nan, p10_zeta=float(np.percentile(zs, 10)) if zs else np.nan, max_alpha_all=float(max(al)) if al else np.nan, max_alpha_omega=float(max(ao)) if ao else np.nan,
                n_stable=int(sum(z > 0 for z in zs)), n_wellposed=int(sum(r["rho"] < 1 for r in ok)), n_valid=len(ok), n_cases=len(cases), n_limits_active=int(sum(not r["limits_inactive"] for r in ok)))
    return summ, rows


def count_rect(c, re_lo, re_hi, im_hi, n0=6000):
    """Argument principle on the rectangle [re_lo, re_hi] x [-im_hi, im_hi]: number of characteristic roots inside (with multiplicity)."""
    def logdet(s):
        sgn, ld = np.linalg.slogdet(c._Ms(s)); return np.angle(sgn)
    corners = [re_lo - 1j * im_hi, re_hi - 1j * im_hi, re_hi + 1j * im_hi, re_lo + 1j * im_hi, re_lo - 1j * im_hi]
    path = np.concatenate([np.linspace(corners[k], corners[k + 1], n0, endpoint=False) for k in range(4)] + [corners[:1]])
    for _ in range(14):
        ph = logdet(path); d = np.angle(np.exp(1j * np.diff(ph))); bad = np.where(np.abs(d) > 0.4)[0]
        if len(bad) == 0: break
        path = np.insert(path, bad + 1, 0.5 * (path[bad] + path[bad + 1]))
    ph = logdet(path); tot = np.sum(np.angle(np.exp(1j * np.diff(ph)))) / (2 * np.pi)
    return int(round(tot)), float(abs(tot - round(tot))), len(path)


def completeness(c, roots=None, re_lo=-0.6 * W_NYQ, re_hi=0.2 * W_NYQ, im_hi=W_NYQ, dense=(25, 60)):
    """Compare the Newton root set with the argument-principle count on the rectangle; on mismatch, run a dense seed sweep and report
    whether any missed root changes zeta_case (oscillatory, in OMEGA, lower damping) or alpha_case."""
    r = exact_roots(c) if roots is None else roots
    rr = np.concatenate([r, np.conj(r[r.imag > 1e-6])]); inside = lambda s: (s.real > re_lo) & (s.real < re_hi) & (np.abs(s.imag) < im_hi)
    n_newton = int(np.sum(inside(rr))); n_ap, resid, npath = count_rect(c, re_lo, re_hi, im_hi)
    res = dict(n_newton=n_newton, n_argument_principle=n_ap, residual=resid, match=n_newton == n_ap, missed=[], metric_changed=False)
    if n_newton != n_ap:
        seeds = [sg + 1j * w for sg in np.linspace(re_lo, re_hi, dense[0]) for w in np.linspace(0, im_hi, dense[1])]
        q, ok = newton_batch(c, seeds, maxit=60); q = q[ok]; found = []
        for s in q:
            if s.imag < -1e-6: s = np.conj(s)
            if not inside(np.array([s]))[0]: continue
            if any(abs(s - x) < 1e-5 * max(1.0, abs(x)) for x in r) or any(abs(s - x) < 1e-6 * max(1.0, abs(s)) for x in found): continue
            found.append(s)
        m0 = _metrics_from_roots(r); m1 = _metrics_from_roots(np.concatenate([r, np.array(found, complex)]) if found else r)
        res["missed"] = [dict(f_Hz=float(abs(s) / 2 / np.pi), re=float(s.real), zeta=float(-s.real / abs(s))) for s in found]
        res["metric_changed"] = bool(abs(m0["zeta"] - m1["zeta"]) > 1e-9 or abs(m0["alpha"] - m1["alpha"]) > 1e-9); res["zeta_before_after"] = [m0["zeta"], m1["zeta"]]
        res["n_dense_total"] = n_newton + 2 * sum(1 for s in found if s.imag > 1e-6) + sum(1 for s in found if s.imag <= 1e-6)
    return res


def _metrics_from_roots(r):
    if len(r) == 0: return dict(zeta=float("nan"), alpha=float("nan"))
    alpha = float(r.real.max()); osc = r[(r.imag > 1e-6) & (r.imag <= W_NYQ)]
    zeta = float(np.min(-osc.real / np.abs(osc))) if len(osc) else 1.0
    return dict(zeta=-1.0 if alpha >= 0 else zeta, alpha=alpha)

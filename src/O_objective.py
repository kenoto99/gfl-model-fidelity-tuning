"""Phase O - O1.2/O1.4 sampled-data objective (pre-registered in results/O/O0_Frozen_Validation_Protocol.json).

Model: O_sampled.Sampled (linearised discrete-time one-sample map of the averaged digital converter, verified against the N3 EMT twin).
Per case:
  * equilibrium by Newton on the map; failure (residual > EQ_TOL) -> case FAILED (counted, penalised like an unstable case)
  * A_d = d step / d state;  rho = spectral radius (all eigenvalues, deadbeat buffer states included - they are |z| = 0)
  * STABILITY  : rho < 1 (hard).  rho >= 1 -> zeta_case = -min(rho, 2) (unstable; <= -1, keeps the Phase-N "-1" scale, adds a gradient)
  * DAMPING    : zeta_case = min over oscillatory modes of -Re s/|s|, s = log(z)/T_s, principal branch |Im s| <= pi/T_s; oscillatory = Im z > 0 or
                 z real negative (Nyquist mode, zeta = -ln|z| / sqrt(ln^2|z| + pi^2)); deadbeat states (|z| < 1e-8) excluded
  * FREQUENCY  : f = |Im s| / 2 pi on the principal branch (an ALIAS-AMBIGUOUS label: f and k f_s +- f are indistinguishable in z)
  * REAL DECAY : decay_min = -max Re s over all kept eigenvalues (reported, not optimised)
J = min over the 28 training cases (= Phase-N N1 training set, unchanged) of zeta_case.
Constraints (same structure and thresholds as Phase N, now computed on the sampled model):
  limits active (+1 each case), SSDC effort max|H(E -> u)| over 1-1000 Hz <= 0.5 (x10, SSDC architectures only),
  Class P30A x10: PLL -3 dB bandwidth (theta_g -> delta) >= 30 Hz and peak <= 2 at REF (SCR 3, 300 us); i_q step rise <= 30 ms and 5 % settle <= 60 ms at
  REF and WEAK (SCR 1.25, 300 us); i_d -3 dB bandwidth (dref -> id) >= 50 Hz at REF and WEAK.
Objective = J - violation (maximised).
"""
import os, sys, json
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
import O_sampled as OS
import M_opt as M
import K4_2_optimize as O4
from K4_model import bandwidth_3dB, step_metrics_lin
import N1_objective as N

TS = OS.TS; EQ_TOL = 1e-6
CASES = list(N.CASES)                                  # 28 training cases, identical to Phase N
REF, WEAK = O4.REF, O4.WEAK
P_RISE_MS, P_SETTLE_MS, P_PEAK, U_MAX = O4.P_RISE_MS, O4.P_SETTLE_MS, O4.P_PEAK, O4.U_MAX
EFFORT_FREQS = O4.EFFORT_FREQS; PLL_FREQS = np.logspace(-0.5, 3, 160); ID_FREQS = np.logspace(0, 3, 100)


PLANT = dict(filt=("L",), isens="i1")         # O2 sets this module-level plant (default = O1 L plant; O1 results unaffected)


def make(p, scr, d_us, over=None, filt=None, K_ad=None, isens=None):
    filt = PLANT["filt"] if filt is None else filt; isens = PLANT["isens"] if isens is None else isens
    K_ad = float(p.get("K_ad", 0.0)) if K_ad is None else K_ad
    S = OS.Sampled(p, scr, d_us, filt=filt, over=over, K_ad=K_ad, isens=isens); S.equilibrium(); return S


def case_metrics(S):
    if not np.isfinite(S.eq_res) or S.eq_res > EQ_TOL:
        return dict(ok=False, rho=float("nan"), zeta=-2.0, zeta_lf=-2.0, f=float("nan"), decay=float("nan"), stable=False, limits_inactive=False, eq_res=S.eq_res)
    Ad = S.linearise(); md = OS.modes(Ad, S.Ts)
    st = md["rho"] < 1.0
    z = md["zeta_min"] if st else -min(md["rho"], 2.0)
    return dict(ok=True, rho=md["rho"], zeta=float(z), zeta_raw=md["zeta_min"], f=md["f_worst"], decay=md["decay_min"], stable=bool(st),
                zeta_lf=md["zeta_lf"] if st else float(z), f_lf=md["f_lf"],
                limits_inactive=S.limits["inactive"], eq_res=S.eq_res, flags=";".join(S.flags), md=md)


def freq_resp(S, freqs, i_in, i_out):
    """discrete transfer C (zI - A)^-1 B + D at z = exp(j w T_s)."""
    A, B, C, D = S.Ad, S.Bm[:, i_in], S.Cm[i_out], S.Dm[i_out, i_in]; n = A.shape[0]; I = np.eye(n)
    zz = np.exp(1j * 2 * np.pi * np.asarray(freqs) * S.Ts)
    return np.array([C @ np.linalg.solve(z * I - A, B) + D for z in zz])


def step_resp(S, i_in, i_out, T=0.3):
    n = int(round(T / S.Ts)); x = np.zeros(S.Ad.shape[0]); y = np.empty(n)
    for k in range(n): y[k] = S.Cm[i_out] @ x + S.Dm[i_out, i_in]; x = S.Ad @ x + S.Bm[:, i_in]
    return np.arange(n) * S.Ts, y


def classP_metrics(p, effort=False):
    out = {}; ue = 0.0
    for tag, (s, d) in (("REF", REF), ("WEAK", WEAK)):
        S = make(p, s, d); S.linearise(); S.io()
        if not np.all(np.isfinite(S.Ad)) or OS.modes(S.Ad, S.Ts)["rho"] >= 1.0:
            out.update({f"iq_rise_{tag}_ms": np.nan, f"iq_settle5_{tag}_ms": np.nan, f"id_bw_{tag}_Hz": np.nan})
            if tag == "REF": out.update(pll_bw_meas_Hz=np.nan, pll_peak=np.inf)
            ue = np.inf if effort else ue; continue
        ii = list(S.in_names); oo = list(S.out_names)
        if tag == "REF":
            H = np.abs(freq_resp(S, PLL_FREQS, ii.index("phi"), oo.index("delta")))
            out.update(pll_bw_meas_Hz=bandwidth_3dB(PLL_FREQS, H, ref=1.0), pll_peak=float(H.max()))
        t, y = step_resp(S, ii.index("qref"), oo.index("iq")); y = y - y[0] if False else y
        sm = step_metrics_lin(t, y, bands=(0.02, 0.05)); out[f"iq_rise_{tag}_ms"] = sm["rise_ms"]; out[f"iq_settle5_{tag}_ms"] = sm["settle5_ms"]
        Hd = np.abs(freq_resp(S, ID_FREQS, ii.index("dref"), oo.index("id"))); out[f"id_bw_{tag}_Hz"] = bandwidth_3dB(ID_FREQS, Hd, ref=1.0)
        if effort: ue = max(ue, float(np.abs(freq_resp(S, EFFORT_FREQS, ii.index("dE"), oo.index("u"))).max()))
    if effort: out["u_gain"] = ue
    return out


def classP_violation(m, bmin=30.0, idbw=50.0):
    return O4.classP_violation(m, bmin, idbw)


def evaluate(p, effort=False, bmin=30.0, idbw=50.0, cases=None, full=False):
    cases = CASES if cases is None else cases
    zs, rows = [], []; viol = 0.0
    try:
        for s, d, over in cases:
            S = make(p, s, d, over); m = case_metrics(S)
            if not m["limits_inactive"]: viol += 1.0
            zs.append(m["zeta"]); rows.append(dict(SCR=s, delay_us=d, over=json.dumps(over), **{k: v for k, v in m.items() if k != "md"}))
        pm = classP_metrics(p, effort)
        viol += classP_violation(pm, bmin, idbw) * 10
        if effort: viol += max(0.0, pm["u_gain"] - U_MAX) * 10 if np.isfinite(pm["u_gain"]) else 10.0
    except Exception as e:
        return -5.0, dict(J=-5.0, failed=True, err=str(e)[:80])
    J = float(min(zs)); k = int(np.argmin(zs))
    info = dict(J=J, J_mean=float(np.mean(zs)), n_stable=int(sum(r["stable"] for r in rows)), n_failed_cases=int(sum(not r["ok"] for r in rows)),
                rho_max=float(np.nanmax([r["rho"] for r in rows])), decay_min=float(np.nanmin([r["decay"] for r in rows])),
                f_worst_Hz=rows[k]["f"], worst_case=f"{rows[k]['SCR']}/{rows[k]['delay_us']}/{rows[k]['over']}", violation=viol, **pm)
    if full: info["rows"] = rows
    return J - viol, info


def obj(arch, cls, p):
    f, info = evaluate(p, M.ARCH[arch].get("effort", False), O4.CLASSES[cls].get("bmin"), O4.CLASSES[cls].get("idbw"))
    return float(f), info


def lin_eval(p, cases, filt=None, K_ad=None, isens=None):
    """hold-out / validation with the sampled metric: per-case rows + summary (same summary keys as Phase N where meaningful)."""
    rows = []
    for g, s, d, over in cases:
        try:
            S = make(p, s, d, dict(over), filt=filt, K_ad=K_ad, isens=isens); m = case_metrics(S)
            rows.append(dict(group=g, SCR=s, delay_us=d, over=json.dumps(over), valid=m["ok"], zeta=m["zeta"], zeta_lf=m["zeta_lf"], f_lf=m.get("f_lf"), rho=m["rho"], f_worst_Hz=m["f"], decay=m["decay"],
                             stable=m["stable"], limits_inactive=m["limits_inactive"], eq_res=m["eq_res"], flags=m.get("flags", "")))
        except Exception as e:
            rows.append(dict(group=g, SCR=s, delay_us=d, over=json.dumps(over), valid=False, zeta=-2.0, zeta_lf=-2.0, stable=False, error=str(e)[:80]))
    zs = [r["zeta"] for r in rows]
    summ = dict(min_zeta=float(min(zs)), min_zeta_lf=float(min(r["zeta_lf"] for r in rows)), p10_zeta=float(np.percentile(zs, 10)), n_stable=int(sum(r["stable"] for r in rows)), n_valid=int(sum(r["valid"] for r in rows)),
                n_cases=len(rows), max_rho=float(np.nanmax([r.get("rho", np.nan) for r in rows])), n_limits_active=int(sum(not r.get("limits_inactive", True) for r in rows)),
                worst=min(rows, key=lambda r: r["zeta"]).get("SCR"), worst_delay=min(rows, key=lambda r: r["zeta"]).get("delay_us"),
                worst_f=min(rows, key=lambda r: r["zeta"]).get("f_worst_Hz"))
    return summ, rows

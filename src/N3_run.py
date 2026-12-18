"""Phase N - N3.2: pre-declared EMT validation of the N1 winners (and the Phase-M BASE winners as references) with the independent N3 EMT.
Declaration (written to results/N/N3_declaration.json before any EMT result is examined): cases, tolerances, mode-identification rule.
Cases per design:
  L1  L filter, SCR 1.25, grid phase jump +2 deg at t = 1.0 s        (small-signal: equilibrium, modes)
  L2  L filter, SCR 3.0,  grid phase jump +2 deg                       (small-signal: equilibrium, modes)
  L3  L filter, SCR 3.0 -> 1.25 step at t = 1.0 s                      (large-signal: transient envelope, survival)
  L4  L filter, SCR 1.25, 0.3 pu sag for 150 ms                        (large-signal: transient envelope, limits)
  C1  L + C_PCC (B_c 0.05), SCR 3.0, phase jump +2 deg                 (filter-fidelity: classification vs N2 prediction)
  X1  LCL_p (0.10/0.05/0.05, R_d 0.3), SCR 3.0, phase jump +2 deg      (filter-fidelity: classification vs N2 prediction)
Sensitivity (design A and B winners, case L2): EMT step T_s/50, T_s/100 (default), T_s/200; measurement 'inst' instead of 'avg'.
Linear predictions: exact-delay model (N1_objective / N2_model) at T_di = 1.5 T_s = 300 us: equilibrium P, Q, |V|, |I|; stability
classification (alpha < 0 and rho < 1); mode set OMEGA (f <= 2.5 kHz); sampled-data model modes (N1_discrete).
Tolerances (pre-declared): equilibrium P, Q within 0.02 pu, |V| 0.02 pu, |I| 0.03 pu; dominant mode frequency within 15 % and damping within
0.10; transient peak |dP| within 0.10 pu of the dq nonlinear model (K_simM) where available; classification identical (stable / unstable / lost).
Mode rule (declared after the pilot on the Phase-M reference designs, before any N1-winner EMT run): every phase-jump case is run twice,
(i) switching (equilibrium, peaks, limits, classification from the one-cycle fundamental P1: |P1 oscillation| in the last 0.3 s <= 0.02 pu
and no voltage-limit activity > 20 %) and (ii) a ripple-free twin with the period-averaged converter voltage (switching=False; everything
else identical).  The linear prediction of the same experiment is the Pade-9 closed-loop response of the exact linearised model to the
2-degree grid-phase step (K4_model.lin_step, inputs 'theta' -> outputs 'dw', 'P').  Both responses (EMT twin at 1 kHz, linear at 1 kHz)
are processed identically: NRMSE and peak error of d(omega_PLL) and dP over t_e ... t_e + 0.5 s, and the matrix-pencil dominant component
(order 8, window t_e + 0.03 ... t_e + 0.8 s) of d(omega_PLL) of EACH response; pass if the two dominant components agree within 15 % in
frequency and 0.10 in damping.  The 5 kHz dq-command record of the twin is fitted (order 12, t_e ... t_e + 40 ms) to look for the linear
least-damped mode (within 15 % of its frequency; damping reported, no pass/fail because near-Nyquist components are not resolvable in 40 ms).
Over-damped responses (pilot finding: the Phase-M designs have no oscillatory component in the 2-degree response, dominant amplitudes
1e-5 .. 1e-10): the mode comparison applies only when the linear response has a resolvable oscillatory component (amplitude >= 5 % of the
response peak); otherwise it is N/A and the WAVEFORM criterion decides: NRMSE of d(omega_PLL) <= 0.25 over t_e .. t_e + 0.5 s and the peak
of d(omega_PLL) within 10 %.
    python3 -I src/N3_run.py designs.json [pilot]   -> results/N/N3_EMT_cases.csv, N3_EMT_sensitivity.csv, N3_EMT_timeseries.npz
"""
import os, sys, json, csv, time
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
import N3_emt as E, M_opt as M, N1_objective as N, N1_discrete as DSC
from N2_model import build_n2
from K4_6_numerics import matrix_pencil
from K4_model import lin_step

RESN = os.path.join(_HERE, "..", "results", "N") + os.sep
TOL = dict(P=0.02, Q=0.02, V=0.02, I=0.03, f_rel=0.15, zeta=0.10, dP=0.10)
CASES = {"L1": dict(filt=("L",), scr=1.25, event=("phase", 2.0)), "L2": dict(filt=("L",), scr=3.0, event=("phase", 2.0)),
         "L3": dict(filt=("L",), scr=3.0, event=("scr", 1.25)), "L4": dict(filt=("L",), scr=1.25, event=("sag", 0.3, 0.15)),
         "C1": dict(filt=("C", 0.05), scr=3.0, event=("phase", 2.0)), "X1": dict(filt=("LCL", 0.10, 0.05, 0.05, 0.3), scr=3.0, event=("phase", 2.0))}
TS = 200e-6; TE = 1.0


def run_of(p, scr, filt, event):
    kw = M.params_to_kw(p, scr)
    r = dict(design=kw["design"], g=kw["g"], pf=kw["pf"], Rv=kw["Rv"], pred=kw["pred"], Tp=kw["Tp"], K=kw["K"], phi=kw["phi"], fll=kw["fll"], Td=1e-3, scr=scr, filt=filt, event=event)
    if kw.get("plead"): r["plead"] = kw["plead"]
    if kw.get("notch"): r["notch"] = kw["notch"]
    return r


def mp_modes(y, dt, M=8, amp_frac=0.05):
    """all oscillatory components (f > 0.5 Hz) with amplitude >= amp_frac of the largest, by matrix pencil."""
    y = np.asarray(y, float); y = y - y[-len(y) // 4:].mean(); n = len(y); L = n // 2
    Y = np.array([y[i:i + L + 1] for i in range(n - L)]); U, S, Vh = np.linalg.svd(Y, full_matrices=False); V = Vh[:M].conj().T
    z = np.linalg.eigvals(np.linalg.pinv(V[:-1]) @ V[1:]); lam = np.log(z.astype(complex)) / dt
    Z = np.vander(z, n, increasing=True).T; a = np.linalg.lstsq(Z, y, rcond=None)[0]
    comp = [(abs(a[i]), lam[i]) for i in range(len(lam)) if lam[i].imag > 2 * np.pi * 0.5 and np.isfinite(lam[i])]
    if not comp: return []
    amax = max(c[0] for c in comp)
    return sorted([dict(amp=float(A), f_Hz=float(l.imag / 2 / np.pi), zeta=float(-l.real / abs(l)), re=float(l.real)) for A, l in comp if A >= amp_frac * amax], key=lambda d: -d["amp"])


def linear_prediction(p, scr, filt, d_us=300):
    c = build_n2(p, scr, d_us, filt); c.linearise(); aux = c.f(c.x0, c.u0)[2]
    rho = float(np.abs(np.linalg.eigvals(c.G[3][:2, :2])).max())
    r = N.exact_roots(c) if rho < 1 else np.array([], complex)
    osc = r[(r.imag > 1e-6) & (r.imag <= N.W_NYQ)] if len(r) else r
    modes = sorted([dict(f_Hz=float(abs(s) / 2 / np.pi), zeta=float(-s.real / abs(s)), re=float(s.real)) for s in osc], key=lambda d: d["zeta"])
    alpha = float(r.real.max()) if len(r) else float("inf")
    try:
        sd, meta, z = DSC.discrete_modes(c); sdo = sd[(sd.imag > 1e-6)]
        dmodes = sorted([dict(f_Hz=float(abs(s) / 2 / np.pi), zeta=float(-s.real / abs(s))) for s in sdo], key=lambda d: d["zeta"])[:6]; dstable = bool(np.abs(z).max() < 1)
    except Exception: dmodes, dstable = [], None
    return dict(P=float(aux["P"]), Q=float(aux["Q"]), V=float(aux["V"]), I=float(aux["i"]), rho=rho, alpha=alpha, stable=bool(rho < 1 and alpha < 0), modes=modes[:8], discrete_modes=dmodes, discrete_stable=dstable)


def emt_metrics(out, i, event):
    t50 = out["t50"]; P1 = out["P1"][:, i]; Q1 = out["Q1"][:, i]; V1 = out["V1"][:, i]; I1 = out["I1"][:, i]
    pre = (t50 > TE - 0.2) & (t50 <= TE); k_end = -1
    rec = dict(alive=bool(out["alive"][i]), P_pre=float(np.mean(P1[pre])), Q_pre=float(np.mean(Q1[pre])), V_pre=float(np.mean(V1[pre])), I_pre=float(np.mean(I1[pre])),
               P_end=float(np.mean(P1[-5:])), V_end=float(np.mean(V1[-5:])), I_end=float(np.mean(I1[-5:])), frac_vlim=float(out["frac_vlim"][i]), frac_ilim=float(out["frac_ilim"][i]), peak_current=float(out["peak_current"][i]))
    t = out["t"]; P = out["P"][:, i]; dw = out["dw"][:, i]
    aft = t > TE; rec["peak_dP"] = float(np.max(np.abs(P[aft] - rec["P_pre"]))) if aft.any() else np.nan
    aft50 = t50 > TE; rec["peak_dP1"] = float(np.max(np.abs(P1[aft50] - rec["P_pre"]))) if aft50.any() else np.nan
    # settled / unstable classification from the one-cycle fundamental P1 (ripple-free): oscillation amplitude in the last 0.3 s
    last = t50 > t50[-1] - 0.3; amp_end = float(np.max(P1[last]) - np.min(P1[last])); rec["P1_osc_end"] = amp_end
    rec["classification"] = "lost" if (not rec["alive"] or rec["I_end"] > 1.2 or abs(rec["V_end"] - rec["V_pre"]) > 0.3) else ("unstable" if (amp_end > 0.02 or rec["frac_vlim"] > 0.2) else "stable")
    seg = (t >= TE + 0.03) & (t <= TE + 0.8)
    try: rec["modes_dw"] = mp_modes(dw[seg], t[1] - t[0], M=8)
    except Exception as e: rec["modes_dw"] = []
    if "tc" in out:
        tc = out["tc"]; vq = out["vcmd_q"][:, i]; segc = (tc >= TE) & (tc <= TE + 0.04)
        try: rec["modes_cmd"] = mp_modes(vq[segc], TS, M=12)
        except Exception: rec["modes_cmd"] = []
    return rec


def lin_response(p, scr, filt, theta_deg=2.0, T=1.0, d_us=300):
    c = build_n2(p, scr, d_us, filt); c.linearise(); th = np.radians(theta_deg)
    t, ydw = lin_step(c, "theta", "dw", T=T, dt=1e-3, n=9); _, yP = lin_step(c, "theta", "P", T=T, dt=1e-3, n=9)
    return t, ydw * th, yP * th


def response_compare(t_emt, dw_emt, P_emt, P0, dw0, t_lin, dw_lin, P_lin):
    """EMT twin (1 kHz) vs linear response (1 kHz), both referred to the pre-event value; identical processing."""
    m = (t_emt > TE) & (t_emt <= TE + 0.5); te = t_emt[m] - TE; e_dw = dw_emt[m] - dw0; e_P = P_emt[m] - P0
    l_dw = np.interp(te, t_lin, dw_lin); l_P = np.interp(te, t_lin, P_lin)
    out = dict(nrmse_dw=float(np.sqrt(np.mean((e_dw - l_dw) ** 2)) / max(1e-9, np.sqrt(np.mean(l_dw ** 2)))), nrmse_P=float(np.sqrt(np.mean((e_P - l_P) ** 2)) / max(1e-9, np.sqrt(np.mean(l_P ** 2)))),
               peak_dP_emt=float(np.max(np.abs(e_P))), peak_dP_lin=float(np.max(np.abs(l_P))), peak_ddw_emt=float(np.max(np.abs(e_dw))), peak_ddw_lin=float(np.max(np.abs(l_dw))))
    seg = (te >= 0.03) & (te <= 0.8)
    try: me = mp_modes(e_dw[(t_emt[m] - TE >= 0.03)], 1e-3, M=8)
    except Exception: me = []
    try: ml = mp_modes(dw_lin[(t_lin >= 0.03) & (t_lin <= 0.8)], 1e-3, M=8)
    except Exception: ml = []
    out["dom_emt"] = me[0] if me else None; out["dom_lin"] = ml[0] if ml else None
    # oscillatory-content precondition (declared after the pilot): the mode comparison applies only when the linear response has a resolvable
    # oscillatory component (dominant amplitude >= 5 % of the response peak); otherwise it is N/A and the waveform criterion decides
    out["oscillatory"] = bool(ml and ml[0]["amp"] >= 0.05 * out["peak_ddw_lin"])
    if me and ml and out["oscillatory"]:
        out["mode_pass"] = bool(abs(me[0]["f_Hz"] - ml[0]["f_Hz"]) / ml[0]["f_Hz"] <= TOL["f_rel"] and abs(me[0]["zeta"] - ml[0]["zeta"]) <= TOL["zeta"])
    else: out["mode_pass"] = None
    out["peak_pass"] = bool(abs(out["peak_dP_emt"] - out["peak_dP_lin"]) <= TOL["dP"])
    out["waveform_pass"] = bool(out["nrmse_dw"] <= 0.25 and abs(out["peak_ddw_emt"] - out["peak_ddw_lin"]) <= 0.10 * max(out["peak_ddw_lin"], 1e-9))
    return out


def compare_case(lin, emt):
    cmp = dict(dP_eq=abs(emt["P_pre"] - lin["P"]), dQ_eq=abs(emt["Q_pre"] - lin["Q"]), dV_eq=abs(emt["V_pre"] - lin["V"]), dI_eq=abs(emt["I_pre"] - lin["I"]))
    cmp["eq_pass"] = bool(cmp["dP_eq"] <= TOL["P"] and cmp["dQ_eq"] <= TOL["Q"] and cmp["dV_eq"] <= TOL["V"] and cmp["dI_eq"] <= TOL["I"])
    cmp["class_pass"] = bool((emt["classification"] == "stable") == lin["stable"])
    dom = emt["modes_dw"][0] if emt.get("modes_dw") else None
    if dom and lin["modes"]:
        near = min(lin["modes"], key=lambda m: abs(m["f_Hz"] - dom["f_Hz"]))
        cmp.update(emt_dom_f=dom["f_Hz"], emt_dom_zeta=dom["zeta"], lin_near_f=near["f_Hz"], lin_near_zeta=near["zeta"], mode_pass=bool(abs(near["f_Hz"] - dom["f_Hz"]) / dom["f_Hz"] <= TOL["f_rel"] and abs(near["zeta"] - dom["zeta"]) <= TOL["zeta"]))
    else: cmp.update(emt_dom_f=np.nan, emt_dom_zeta=np.nan, lin_near_f=np.nan, lin_near_zeta=np.nan, mode_pass=None)
    if lin["modes"] and emt.get("modes_cmd"):
        ld = lin["modes"][0]; cand = [m for m in emt["modes_cmd"] if abs(m["f_Hz"] - ld["f_Hz"]) / ld["f_Hz"] <= TOL["f_rel"]]
        cmp.update(lin_worst_f=ld["f_Hz"], lin_worst_zeta=ld["zeta"], emt_cmd_f=cand[0]["f_Hz"] if cand else np.nan, emt_cmd_zeta=cand[0]["zeta"] if cand else np.nan, worst_found=bool(cand), worst_pass=bool(cand and abs(cand[0]["zeta"] - ld["zeta"]) <= TOL["zeta"]))
    return cmp


def main(designs, pilot=False, tag="N3"):
    decl = dict(declared=time.strftime("%Y-%m-%d %H:%M"), cases=CASES, tolerances=TOL, Ts=TS, dt="Ts/100", t_event=TE, T=2.0, designs=list(designs), mode_rule=__doc__.split("Mode rule")[1].strip())
    json.dump(decl, open(RESN + f"{tag}_declaration.json", "w"), indent=1, default=str)
    rows = []; runs = []; meta = []; lin = {}; p_of = dict(designs)
    for name, p in designs.items():
        for cid, c in CASES.items():
            runs.append(run_of(p, c["scr"], c["filt"], c["event"])); meta.append((name, cid))
            lin[(name, cid)] = linear_prediction(p, c["scr"] if c["event"][0] != "scr" else c["scr"], c["filt"])
            if c["event"][0] == "scr": lin[(name, cid, "post")] = linear_prediction(p, c["event"][1], c["filt"])
    t0 = time.time(); out = E.simulate(runs, T=2.0, Ts=TS, nsub=100, t_event=TE); print("EMT batch", len(runs), "runs", round(time.time() - t0), "s", flush=True)
    twin_idx = [i for i, (name, cid) in enumerate(meta) if CASES[cid]["event"][0] == "phase"]
    t0 = time.time(); tw = E.simulate([runs[i] for i in twin_idx], T=2.0, Ts=TS, nsub=100, t_event=TE, switching=False); print("EMT ripple-free twins", len(twin_idx), round(time.time() - t0), "s", flush=True)
    ts = {}
    for i, (name, cid) in enumerate(meta):
        em = emt_metrics(out, i, CASES[cid]["event"]); L = lin[(name, cid)]; cmp = compare_case(L, em)
        if i in twin_idx:
            j = twin_idx.index(i); c = CASES[cid]; tl, dwl, Pl = lin_response(p_of[name], c["scr"], c["filt"])
            pre = (tw["t"] > TE - 0.2) & (tw["t"] <= TE); rc = response_compare(tw["t"], tw["dw"][:, j], tw["P"][:, j], float(np.mean(tw["P"][pre, j])), float(np.mean(tw["dw"][pre, j])), tl, dwl, Pl)
            emt_tw = emt_metrics(tw, j, c["event"]); cmp.update(twin_classification=emt_tw["classification"], twin_modes_cmd=json.dumps(emt_tw.get("modes_cmd", [])[:4]), **{("resp_" + k): (json.dumps(v) if isinstance(v, dict) else v) for k, v in rc.items()})
            ts[f"{name}|{cid}|twin_dw"] = tw["dw"][:, j]; ts[f"{name}|{cid}|twin_P"] = tw["P"][:, j]; ts[f"{name}|{cid}|lin_dw"] = dwl; ts[f"{name}|{cid}|lin_P"] = Pl; ts[f"{name}|{cid}|twin_vcmd_q"] = tw["vcmd_q"][:, j]
        if CASES[cid]["event"][0] == "scr": cmp["post_lin_stable"] = lin[(name, cid, "post")]["stable"]; cmp["post_class_pass"] = bool((em["classification"] == "stable") == lin[(name, cid, "post")]["stable"])
        rows.append(dict(design=name, case=cid, filt=str(CASES[cid]["filt"]), SCR=CASES[cid]["scr"], event=str(CASES[cid]["event"]), lin_P=L["P"], lin_Q=L["Q"], lin_V=L["V"], lin_I=L["I"], lin_rho=L["rho"], lin_alpha=L["alpha"], lin_stable=L["stable"],
                         lin_modes=json.dumps(L["modes"][:4]), discrete_stable=L["discrete_stable"], discrete_modes=json.dumps(L["discrete_modes"][:3]), **{k: v for k, v in em.items() if not isinstance(v, list)}, modes_dw=json.dumps(em.get("modes_dw", [])[:4]), modes_cmd=json.dumps(em.get("modes_cmd", [])[:4]), **cmp))
        ts[f"{name}|{cid}|P"] = out["P"][:, i]; ts[f"{name}|{cid}|dw"] = out["dw"][:, i]; ts[f"{name}|{cid}|P1"] = out["P1"][:, i]; ts[f"{name}|{cid}|vcmd_q"] = out["vcmd_q"][:, i]
        print(name, cid, em["classification"], "lin stable", L["stable"], "eq", cmp["eq_pass"], "resp-mode", cmp.get("resp_mode_pass"), "peak", cmp.get("resp_peak_pass"), "nrmse dw/P", cmp.get("resp_nrmse_dw"), cmp.get("resp_nrmse_P"), flush=True)
    ts["t"] = out["t"]; ts["t50"] = out["t50"]; ts["tc"] = out["tc"]; ts["t_lin"] = tl
    keys = []; [keys.append(k) for r in rows for k in r if k not in keys]
    with open(RESN + f"{tag}_EMT_cases.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    np.savez_compressed(RESN + f"{tag}_EMT_timeseries.npz", **ts)
    # ---- sensitivity: case L2 for the first two designs: nsub 50/100/200 and meas inst
    sens = []; sd = list(designs.items())[:2]
    for name, p in sd:
        c = CASES["L2"]; L = lin[(name, "L2")]
        for nsub, meas in ((50, "avg"), (100, "avg"), (200, "avg"), (100, "inst")):
            o = E.simulate([run_of(p, c["scr"], c["filt"], c["event"])], T=2.0, Ts=TS, nsub=nsub, t_event=TE, meas=meas); em = emt_metrics(o, 0, c["event"]); cmp = compare_case(L, em)
            sens.append(dict(design=name, case="L2", nsub=nsub, dt_us=TS / nsub * 1e6, meas=meas, **{k: v for k, v in em.items() if not isinstance(v, list)}, modes_dw=json.dumps(em.get("modes_dw", [])[:3]), **cmp))
            print("sens", name, nsub, meas, em["classification"], cmp.get("emt_dom_f"), cmp.get("emt_dom_zeta"), flush=True)
    keys = []; [keys.append(k) for r in sens for k in r if k not in keys]
    with open(RESN + f"{tag}_EMT_sensitivity.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(sens)
    return rows, sens


if __name__ == "__main__":
    designs = json.load(open(sys.argv[1])); pilot = len(sys.argv) > 2 and sys.argv[2] == "pilot"
    main(designs, pilot=pilot, tag="N3pilot" if pilot else "N3")

"""L2B addendum (after the L6 review, issue L6-4): EMT cross-check of the L3 class-P30A winners (ALL_SSDCfree|P30A and F_ALL+SSDC|P30A,
K = 1.584) and F with K = 0, at SCR {1.25, 3.0} x {10 % sag, 10 deg jump}, Ts = 200 us, switching and averaged PWM, against K_sim4
(Tdi = 1.5 Ts). Same declared tolerances (results/L/L2_tolerances.json) applied to the averaged-PWM run (the switching run is reported with its
noise floor as in L2B §3). Output: results/L/L2_emt_L3winners.csv"""
import os, sys, json, csv
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import K_sim4, L2_emt, K4_2_optimize as O4
from L2_emt_compare import metrics, TOL, TE_EMT, T_EMT, TE_DQ, T_DQ, RESL, EVENTS

D = json.load(open(RESL + "L4_designs.json"))
DES = {"ALL_SSDCfree|P30A(L3)": D["ALL_SSDCfree|P30A"], "F_ALL+SSDC|P30A(L3)": D["F_ALL+SSDC|P30A"], "F_ALL+SSDC|P30A(L3)K0": dict(D["F_ALL+SSDC|P30A"], K=0.0)}
C = []
for name, p in DES.items():
    for s in (1.25, 3.0):
        kw = O4.params_to_kw(p, s)
        for en, ev_emt, ev_dq in EVENTS: C.append(dict(design=name, SCR=s, event=en, kw=kw, ev_emt=ev_emt, ev_dq=ev_dq))
runs = [dict(c["kw"], Td=1e-3, scr=c["SCR"], event=c["ev_emt"]) for c in C]
o_sw = L2_emt.simulate(runs, T=T_EMT, Ts=200e-6, nsub=100, t_event=TE_EMT, switching=True)
o_av = L2_emt.simulate(runs, T=T_EMT, Ts=200e-6, nsub=100, t_event=TE_EMT, switching=False)
o_dq = K_sim4.simulate([dict(c["kw"], Td=1e-3, scr=c["SCR"], Tdi=1.5 * 200e-6, **c["ev_dq"]) for c in C], T_DQ, limits=True)
rows = []
for j, c in enumerate(C):
    ms = metrics(o_sw["t"], o_sw["P"][:, j], o_sw["Irms"][:, j], TE_EMT, bool(o_sw["alive"][j]), "sw"); ma = metrics(o_av["t"], o_av["P"][:, j], o_av["Irms"][:, j], TE_EMT, bool(o_av["alive"][j]), "av")
    md = metrics(o_dq["t"], o_dq["P"][:, j], o_dq["i"][:, j], TE_DQ, bool(o_dq["alive"][j]), "dq")
    rel = TOL["peak_dP"]["rel_sag"] if c["event"] == "sag10" else TOL["peak_dP"]["rel_phase"]
    rec = dict(design=c["design"], SCR=c["SCR"], event=c["event"], alive_sw=ms["alive"], alive_av=ma["alive"], alive_dq=md["alive"], P_pre_sw=ms["P_pre"], P_pre_dq=md["P_pre"],
               peak_dP_sw=ms.get("peak_dP"), peak_dP_av=ma.get("peak_dP"), peak_dP_dq=md.get("peak_dP"), IAE_av=ma.get("IAE"), IAE_dq=md.get("IAE"),
               ipk_sw=float(o_sw["peak_current"][j]), ipk_dq=float(o_dq["peak_current"][j]), ph_mode_f_av=ma.get("ph_mode_f"), ph_mode_f_dq=md.get("ph_mode_f"), ph_mode_zeta_av=ma.get("ph_mode_zeta"), ph_mode_zeta_dq=md.get("ph_mode_zeta"))
    if ma["alive"] and md["alive"]:
        rec["pass_eq"] = abs(ms["P_pre"] - md["P_pre"]) <= TOL["equilibrium"]["P_abs_pu"]; rec["pass_peak_dP_av"] = abs(ma["peak_dP"] - md["peak_dP"]) <= max(rel * md["peak_dP"], TOL["peak_dP"]["abs_floor_pu"])
        rec["pass_IAE_av"] = abs(ma["IAE"] - md["IAE"]) <= max(TOL["IAE_P"]["rel"] * md["IAE"], TOL["IAE_P"]["abs_floor_pu_s"]); rec["pass_peak_I_sw"] = abs(rec["ipk_sw"] - rec["ipk_dq"]) <= TOL["peak_current"]["rel"] * rec["ipk_dq"]
    rows.append(rec); print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in rec.items()}, flush=True)
# SSDC effect (K vs K=0) in the three models
for s in (1.25, 3.0):
    for en, _, _ in EVENTS:
        a = next(r for r in rows if r["design"] == "F_ALL+SSDC|P30A(L3)" and r["SCR"] == s and r["event"] == en); b = next(r for r in rows if r["design"] == "F_ALL+SSDC|P30A(L3)K0" and r["SCR"] == s and r["event"] == en)
        rows.append(dict(design="SSDC_effect_F(L3)_K_minus_K0", SCR=s, event=en, peak_dP_sw=(a["peak_dP_sw"] or np.nan) - (b["peak_dP_sw"] or np.nan), peak_dP_av=(a["peak_dP_av"] or np.nan) - (b["peak_dP_av"] or np.nan), peak_dP_dq=(a["peak_dP_dq"] or np.nan) - (b["peak_dP_dq"] or np.nan)))
        print(rows[-1], flush=True)
keys = []
for r in rows:
    for k in r:
        if k not in keys: keys.append(k)
with open(RESL + "L2_emt_L3winners.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
print("done")

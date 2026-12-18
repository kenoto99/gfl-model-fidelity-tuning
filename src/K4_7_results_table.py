"""Stage 4 — consolidated results table: one row per best design (arch|class) and per comparator, from the saved outputs of K4.2-K4.6.
    python3 -I src/K4_7_results_table.py -> results/K/K4_Results_Comparison.csv"""
import os, sys, json, csv
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
import K4_3_validate as K3v, K_s3_validate as V3
R = K3v.RESK
fl = lambda x: float(x) if x not in ("", "None", None) else np.nan
rd = lambda fn: list(csv.DictReader(open(R + fn))) if os.path.exists(R + fn) else []

B, keys = K3v.best_designs(); H = json.load(open(R + "K4_holdout_summary.json")) if os.path.exists(R + "K4_holdout_summary.json") else {}
TD = rd("S4_td_runs.csv"); PE = rd("K4_6_pade_exact.csv"); DX = rd("K4_6_discrete_xval.csv"); CP = {r["design"]: r for r in rd("K4_comparators.csv")}
rows = []
for name, p in B.items():
    key = keys.get(name, name); r = dict(design=name, seed_key=key, ssdc=("yes" if (p.get("K", 0) > 0 or p.get("sched")) else "no"), sched=bool(p.get("sched")),
             J_train=p.get("_J"), objective=p.get("_obj"), feasible=(p.get("_viol", 0.0) == 0.0),
             **{k: p.get(k) for k in ("fc_cl", "fz_cl", "fn_pll", "z_pll", "g", "pf", "Rv", "Tp_us", "K", "phi", "fll", "K0", "K1")})
    if "|" not in name and name[2:] in CP:
        c = CP[name[2:]]; r.update(J_train=fl(c["J"]), objective=fl(c["objective_R"]), feasible=fl(c["violation"]) == 0, effort=fl(c["u_gain"]), pll_bw_meas_Hz=fl(c["pll_bw_meas_Hz"]), pll_peak=fl(c["pll_peak"]),
                                  iq_rise_WEAK_ms=fl(c["iq_rise_WEAK_ms"]), iq_settle5_WEAK_ms=fl(c["iq_settle5_WEAK_ms"]), id_bw_WEAK_Hz=fl(c.get("id_bw_WEAK_Hz", "")))
    else:
        runs = json.load(open(R + "K4_opt_runs.json")) + (json.load(open(R + "K4_opt_runs_P4.json")) if os.path.exists(R + "K4_opt_runs_P4.json") else [])
        a, cls, s = key.split("|"); info = [x for x in runs if x["arch"] == a and x["cls"] == cls and f"s{x['seed']}" == s][0]["info"]
        r.update(effort=info.get("u_gain"), pll_bw_meas_Hz=info.get("pll_bw_meas_Hz"), pll_peak=info.get("pll_peak"), iq_rise_WEAK_ms=info.get("iq_rise_WEAK_ms"), iq_settle5_WEAK_ms=info.get("iq_settle5_WEAK_ms"), id_bw_WEAK_Hz=info.get("id_bw_WEAK_Hz"))
    if key in H: r.update(hold_stable=H[key]["stable"], hold_min_zeta=H[key]["min_zeta"], hold_p10_zeta=H[key]["p10_zeta"], hold_H1=H[key]["by_group"]["H1_scr_delay"]["min_zeta"], hold_H2=H[key]["by_group"]["H2_param_uncert"]["min_zeta"])
    td = [x for x in TD if x["design"] in (name, key)]      # the K4.3 battery labelled C_g+Rv by seed key
    if td:
        r.update(td_runs=len(td), td_settled=sum(x["outcome"] == "settled" for x in td), td_diverged=sum(x["outcome"] == "diverged" for x in td), td_other=sum(x["outcome"] not in ("settled", "diverged") for x in td),
                 td_fail_scenarios=";".join(sorted(set(x["scenario"] for x in td if x["outcome"] != "settled"))), td_max_clip_frac=max(fl(x["frac_u_clipped"]) for x in td), td_peak_current=max(fl(x["peak_current"]) for x in td),
                 td_max_current_limit_frac=max(fl(x["frac_current_limit"]) for x in td))
        for sn in ("V2_sag10_scr1.25", "V3_sag20_scr1.25", "V5_phase25_scr1.25", "V6_scrstep_3to1.25", "V10_rocof5_scr1.25", "V20_upf_scr1.2_d250_sag10"):
            v = [fl(x.get("peak_dP", "")) for x in td if x["scenario"] == sn and x["outcome"] != "diverged"]; r["peak_dP_" + sn] = max(v) if v else np.nan
            v = [fl(x.get("settle_s", "")) for x in td if x["scenario"] == sn and x["outcome"] != "diverged"]; r["settle_s_" + sn] = max(v) if v else np.nan
    pe = [x for x in PE if x["design"] == name]
    if pe: r.update(pade5_max_zeta_err=max(fl(x["err_zeta_pade5"]) for x in pe), AP_consistent_all=all(x["AP_consistent_sigma0"] == "True" and x["AP_consistent_sigma-100"] == "True" for x in pe))
    dx = [x for x in DX if x["design"] == name and x["alive_cont"] == "True" and x["alive_disc"] == "True"]
    if dx: r.update(disc_xval_max_mode_zeta_diff=max(abs(fl(x["mode_zeta_cont"]) - fl(x["mode_zeta_disc"])) for x in dx), disc_xval_max_peakdP_reldiff=max(abs(fl(x["peak_dP_cont"]) - fl(x["peak_dP_disc"])) / max(1e-9, fl(x["peak_dP_cont"])) for x in dx))
    rows.append(r)
V3.wcsv("K4_Results_Comparison.csv", rows)
for r in rows: print(r["design"], {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items() if k in ("J_train", "feasible", "hold_min_zeta", "td_settled", "td_runs", "td_fail_scenarios", "peak_dP_V5_phase25_scr1.25")})

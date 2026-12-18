"""
Stage 4 — K4.1: physical performance characterisation of every Stage-3 comparator design (baselines, winners, POST-HOC widened winners).
Linear metrics (Pade-5 closed loop of K4_model.CutK4, exogenous inputs) at two reference conditions, 300 us inner delay:
    REF  = SCR 3.0 (strongest training grid: the converter-property reference)      WEAK = SCR 1.25
  PLL:   f_n, zeta (design) | analytic stand-alone -3 dB bandwidth, open-loop gain crossover, phase margin | measured in-grid tracking
         bandwidth (-3 dB of theta_g -> delta), tracking-peak |H| and its frequency, dominant PLL-participating mode (descriptive),
         frequency-disturbance rejection: peak |H(theta_g -> P)| 0.3-50 Hz, noise: H2 norm nvq -> dw and peak |H(nvq -> i_d)|
  Current loops: -3 dB bandwidth of i_d* -> i_d and i_q* -> i_q (control frame), peak |H|
  Voltage support: peak |H(E -> |V_pcc|)|, |H(E -> i_q)| at 0.3 Hz
  Stability: in-band minimum damping; exact-delay inner-delay margin (predictor horizon fixed at 300 us: delay-mismatch margin)
Time-domain metrics (K_sim4, exact delays, limits ON, no noise, 1 s): 10 deg and 25 deg phase jumps (PLL angle rise 10-90 %, settling
  to +-10 % of the step, overshoot, peak frequency-estimate error), +0.5 Hz grid-frequency step (90 % time of the PLL frequency estimate,
  final error, peak |dP|), +0.1 pu i_d* step and -0.1 pu i_q* step (rise 10-90 %, settling to +-2 % of the step, overshoot), 10 % sag.
Checks: CutK4 == CutS3 eigenvalues (0.0) and K_sim4 == K_sim3 traces (0.0) are asserted here.
    python3 -I src/K4_1_specs.py -> results/K/K4_1_linear_metrics.csv, K4_1_td_metrics.csv, K4_1_frf.npz, K4_1_td_timeseries.npz
"""
import os, sys, json, csv, time
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from scipy.optimize import brentq
from multiprocessing import Pool
from K_s3_model import CutS3
from K3_model import pade_eval, exact_eval
from K4_model import CutK4, pll_analytic, measured_pll, dominant_pll_mode, bandwidth_3dB, INPUTS, OUTPUTS
import K_s3_validate as V, K_s3_optimize as O
import K_sim3, K_sim4

RESK = O.RESK
REF, WEAK, TDI = 3.0, 1.25, 300e-6


def design_set():
    D = V.designs()
    fr = json.load(open(RESK + "S3_fairness_runs.json"))["runs"]
    for a in ("F5_g+all_zwide", "S3_all+SSDC_sat_zwide", "F5P_g+all_perf_zwide", "S3P_all+SSDC_sat_perf_zwide"):
        D["W_" + a] = max([r for r in fr if r["arch"] == a], key=lambda r: r["best_obj"])["best"]
    order = ["B0_ORIG", "B1_R_fullFF", "B2_Rff_g0.50", "B3_Rff_g0.75", "B4_Rff_g0.75+SSDC", "B5_PLLonly_K3", "W_F1_g", "W_F4_g+pred", "W_F5_g+all",
             "W_S1_g+SSDC", "W_S2_g+SSDC_sat", "W_S3_all+SSDC_sat", "W_F1P_g_perf", "W_F5P_g+all_perf", "W_S2P_g+SSDC_sat_perf", "W_S3P_all+SSDC_sat_perf",
             "W_F5_g+all_zwide", "W_S3_all+SSDC_sat_zwide", "W_F5P_g+all_perf_zwide", "W_S3P_all+SSDC_sat_perf_zwide"]
    return {k: D[k] for k in order}


def mk4(p, scr, Tdi=TDI, **over):
    kw = O.params_to_kw(p); kw.update(over); Tp = Tdi if kw["pred"] else None
    return CutK4(scr, Tdi=Tdi, Tp=Tp, **kw)


def delay_margin(p, scr):
    """Smallest inner delay (us) at which the exact-delay closed loop loses stability (Pade-9 scan in 25 us steps, exact Newton refinement);
    the predictor horizon stays at 300 us (delay-mismatch margin).  None if stable up to 3000 us."""
    c = mk4(p, scr); c.linearise(); first = None
    for T in np.arange(0, 3001, 25):
        c.Tdi = T * 1e-6
        if pade_eval(c, 9)[0] >= 0: first = T; break
    if first is None: return None, ">3000"
    if first == 0: return 0.0, "unstable at 0"
    def f(T): c.Tdi = T * 1e-6; return exact_eval(c)[0]
    try: m = brentq(f, first - 25, first, xtol=0.05); note = "exact"
    except Exception: m, note = first - 12.5, "pade9 bracket only"
    return float(m), note


def linear_metrics(args):
    name, p = args; rows = []
    for tag, scr in (("REF", REF), ("WEAK", WEAK)):
        c = mk4(p, scr); c.linearise(); mre, z = pade_eval(c, 5)
        an = pll_analytic(p["fn_pll"], p["z_pll"]); m = measured_pll(c); dm = dominant_pll_mode(c)
        H, fr = m["H"], m["freqs"]; io = lambda o, i: np.abs(H[:, OUTPUTS.index(o), INPUTS.index(i)])
        A, B, C, D = c.io; dc = -C @ np.linalg.solve(A, B) + D; dc_theta_delta = float(dc[OUTPUTS.index("delta"), INPUTS.index("theta")])
        band = (fr >= 0.3) & (fr <= 50)
        r = dict(design=name, cond=tag, SCR=scr, delay_us=300, fn_pll=p["fn_pll"], z_pll=p["z_pll"], fc_cl=p["fc_cl"], fz_cl=p["fz_cl"], g=p.get("g", 1.0),
                 pf=p.get("pf"), Rv=p.get("Rv", 0.0), pred=bool(p.get("pred", False)), K=p.get("K", 0.0), phi=p.get("phi", 0.0), fll=p.get("fll", 38.0),
                 pll_bw3dB_analytic_Hz=an["bw3dB_Hz"], pll_crossover_analytic_Hz=an["crossover_Hz"], pll_phase_margin_analytic_deg=an["phase_margin_deg"],
                 pll_bw3dB_measured_Hz=m["bw3dB_meas_Hz"], pll_track_peak=m["peak_H"], pll_track_peak_Hz=m["f_peak_Hz"], pll_dc_gain=dc_theta_delta,
                 pll_dominant_mode_Hz=dm["f_Hz"], pll_dominant_mode_zeta=dm["zeta"], pll_dominant_mode_participation=dm["pll_participation"],
                 freq_dist_peak_theta_to_P=float(io("P", "theta")[band].max()), freq_dist_peak_theta_to_err=float(io("err", "theta").max()),
                 noise_H2_nvq_to_dw=c.h2_norm("nvq", "dw"), noise_peak_nvq_to_id=float(io("id_c", "nvq").max()), noise_peak_nvq_to_u=float(io("u", "nvq").max()),
                 noise_peak_ndw_to_u=float(io("u", "ndw").max()) if p.get("K", 0) > 0 else 0.0,
                 id_bw3dB_Hz=bandwidth_3dB(fr, io("id_c", "dref"), ref=1.0), id_track_peak=float(io("id_c", "dref").max()),
                 iq_bw3dB_Hz=bandwidth_3dB(fr, io("iq_c", "qref"), ref=1.0), iq_track_peak=float(io("iq_c", "qref").max()),
                 Vpcc_peak_E_to_V=float(io("V", "E").max()), E_to_u_peak=float(io("u", "E").max()), E_to_i_peak=float(io("i", "E").max()),
                 zeta_min_inband=z, max_re=mre)
        rows.append(r)
    # delay margins
    for tag, scr in (("REF", REF), ("WEAK", WEAK)):
        dm_us, note = delay_margin(p, scr)
        for r in rows:
            if r["cond"] == tag: r["delay_margin_us"] = dm_us; r["delay_margin_note"] = note
    return rows, dict(design=name, H=H, freqs=fr)


# ---------------------------------------------------------------------- time domain
TD_TESTS = [("PJ10", dict(phase_jump=(0.2, 10.0))), ("PJ25", dict(phase_jump=(0.2, 25.0))), ("FS05", dict(freq_step=(0.2, 0.5))),
            ("ID10", dict(dref=(0.2, 0.1))), ("IQ10", dict(qref=(0.2, -0.1))), ("SAG10", dict(sag=(0.2, 0.3, 0.10)))]


def step_metrics(t, y, t1, y0, yf, band_frac, settle_frac=None):
    """rise 10-90 % of (yf - y0), settling to +-band_frac*|yf-y0| (last exit), overshoot in % of the step; nan if not reached."""
    d = yf - y0
    if abs(d) < 1e-12: return dict(rise_ms=np.nan, settle_ms=np.nan, overshoot_pct=np.nan)
    a = t >= t1; tt = t[a]; yy = (y[a] - y0) / d
    i10 = np.where(yy >= 0.1)[0]; i90 = np.where(yy >= 0.9)[0]
    rise = (tt[i90[0]] - tt[i10[0]]) * 1e3 if len(i10) and len(i90) else np.nan
    out = np.where(np.abs(yy - 1) > band_frac)[0]; settle = (tt[out[-1] + 1] - t1) * 1e3 if len(out) and out[-1] + 1 < len(tt) else (0.0 if not len(out) else np.nan)
    return dict(rise_ms=float(rise), settle_ms=float(settle), overshoot_pct=float((yy.max() - 1) * 100))


def td_metrics(D):
    runs, meta = [], []
    for name, p in D.items():
        kw = O.params_to_kw(p)
        for scr in (REF, WEAK):
            base = dict(design=kw["design"], g=kw["g"], pf=kw["pf"], Rv=kw["Rv"], pred=kw["pred"], Tp=TDI, K=kw["K"], phi=kw["phi"], fll=kw["fll"], Tdi=TDI, Td=1e-3, scr=scr)
            for tn, ev in TD_TESTS: runs.append(dict(base, **ev)); meta.append((name, scr, tn))
    T = 1.0; o = K_sim4.simulate(runs, T, limits=True, stop_dw=0.2, persist=0.02); t = o["t"]; rows = []; Z = {}
    for j, (name, scr, tn) in enumerate(meta):
        P, dw, dl, idc, iqc, Vv, u = (o[k][:, j] for k in ("P", "dw", "delta", "idc", "iqc", "V", "u"))
        rec = dict(design=name, SCR=scr, test=tn, diverged=bool(not o["alive"][j]), t_div=float(o["t_div"][j]), peak_current=float(o["peak_current"][j]),
                   frac_u_clipped=float(o["frac_uclip"][j]), frac_current_limit=float(o["frac_ilim"][j]), frac_voltage_limit=float(o["frac_vlim"][j]))
        pre = (t > 0.1) & (t < 0.2); P0 = np.nanmean(P[pre]); after = t >= 0.2
        if not rec["diverged"]:
            rec["peak_dP"] = float(np.nanmax(np.abs(P[after] - P0))); rec["peak_u"] = float(np.nanmax(np.abs(u)))
            if tn.startswith("PJ"):
                step = np.radians(float(tn[2:])); rec.update({"pll_" + k: v for k, v in step_metrics(t, dl, 0.2, dl[pre].mean(), dl[pre].mean() + step, 0.10).items()})
                rec["peak_freq_err_Hz"] = float(np.nanmax(np.abs(dw[after])) * 50.0); rec["final_angle_err_deg"] = float(np.degrees(dl[-1] - dl[pre].mean() - step))
            elif tn == "FS05":
                df = 0.5 / 50.0; rec.update({"dw_" + k: v for k, v in step_metrics(t, dw, 0.2, 0.0, df, 0.10).items()})
                rec["final_freq_err_Hz"] = float((dw[-1] - df) * 50.0); rec["peak_freq_err_Hz"] = float(np.nanmax(np.abs(dw[after] - df)) * 50.0)
            elif tn == "ID10": rec.update({"id_" + k: v for k, v in step_metrics(t, idc, 0.2, idc[pre].mean(), idc[pre].mean() + 0.1, 0.02).items()})
            elif tn == "IQ10": rec.update({"iq_" + k: v for k, v in step_metrics(t, iqc, 0.2, iqc[pre].mean(), iqc[pre].mean() - 0.1, 0.02).items()})
            elif tn == "SAG10":
                rec["min_V"] = float(np.nanmin(Vv)); Pf = np.nanmean(P[t >= T - 0.2]); rec["IAE_P"] = float(np.nansum(np.abs(P[after] - Pf)) * (t[1] - t[0]))
        rows.append(rec); Z[f"{name}|{scr}|{tn}"] = np.vstack([t, P, dw, dl, idc, iqc, Vv, u])
    return rows, Z


def main():
    t0 = time.time(); D = design_set()
    # equivalence checks
    for name in ("B4_Rff_g0.75+SSDC", "W_S3_all+SSDC_sat"):
        kw = O.params_to_kw(D[name]); c3 = CutS3(1.25, Tdi=TDI, Tp=TDI if kw["pred"] else None, **kw); c4 = CutK4(1.25, Tdi=TDI, Tp=TDI if kw["pred"] else None, **kw)
        e3 = np.sort_complex(np.linalg.eigvals(c3.pade_cl(5, 5)[0])); e4 = np.sort_complex(np.linalg.eigvals(c4.pade_cl(5, 5)[0]))
        assert np.max(np.abs(e3 - e4)) == 0.0, "CutK4 != CutS3"
        r = dict(design=kw["design"], g=kw["g"], pf=kw["pf"], Rv=kw["Rv"], pred=kw["pred"], Tp=TDI, K=kw["K"], phi=kw["phi"], fll=kw["fll"], Tdi=TDI, Td=1e-3, scr=1.25, sag=(0.2, 0.3, 0.1))
        a = K_sim3.simulate([r], 0.5, limits=True, sigma_vq=0.002, sigma_dw=1e-3, seed=7); b = K_sim4.simulate([r], 0.5, limits=True, sigma_vq=0.002, sigma_dw=1e-3, seed=7)
        assert max(np.nanmax(np.abs(a[k] - b[k])) for k in ("P", "u", "i", "dw")) == 0.0, "K_sim4 != K_sim3"
    print("equivalence checks passed (CutK4 == CutS3, K_sim4 == K_sim3)", flush=True)
    with Pool(2) as pool: res = pool.map(linear_metrics, list(D.items()), chunksize=1)
    rows = [r for rr, _ in res for r in rr]; V.wcsv("K4_1_linear_metrics.csv", rows)
    np.savez_compressed(RESK + "K4_1_frf.npz", **{f["design"]: f["H"] for _, f in res}, freqs=res[0][1]["freqs"])   # H of the LAST condition in the loop = WEAK (SCR 1.25)
    for r in rows: print(f"{r['design']:34s} {r['cond']:4s} fn {r['fn_pll']:5.1f} z {r['z_pll']:.2f} an_bw {r['pll_bw3dB_analytic_Hz']:5.1f} meas_bw {r['pll_bw3dB_measured_Hz']:5.1f} peak {r['pll_track_peak']:.2f} id_bw {r['id_bw3dB_Hz']:6.1f} dm {r['delay_margin_us']} zmin {r['zeta_min_inband']:.3f}", flush=True)
    td, Z = td_metrics(D); V.wcsv("K4_1_td_metrics.csv", td); np.savez_compressed(RESK + "K4_1_td_timeseries.npz", **Z)
    for r in td:
        if r["test"] in ("PJ10", "IQ10", "FS05"): print(r["design"], r["SCR"], r["test"], {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items() if k not in ("design", "SCR", "test")}, flush=True)
    print("wall", time.time() - t0)


if __name__ == "__main__":
    main()

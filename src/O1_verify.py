"""Phase O - O1.1/O1.2 numerical verification of the sampled-data model (O_sampled) BEFORE it is used as an objective.
  V1 regression     : O_emt (fractional-delay extension) == N3_emt for integer extra_delay (twin and switching)
  V2 time domain    : nonlinear one-sample map vs O_emt averaged twin (switching=False), +0.5 deg grid-phase step, per-sample i_d, i_q, v_cmd,q
                      (the map and the twin are the same averaged system; differences = twin's trapezoidal sub-stepping (nsub 100), DC-link dynamics)
  V3 linearisation  : linear map (A_d, B, C, D) vs nonlinear map for the same step
  V4 modes          : matrix-pencil identification of the twin's v_cmd,q response (controller-rate record) vs eigenvalues of A_d (principal branch)
  V5 Ts -> 0        : sampled model at T_s = 20 us vs continuous exact-delay roots (CutM, N1_objective.exact_roots), modes below 500 Hz
  V6 switching      : O_emt switching (SPWM 5 kHz) vs map: dominant mode and classification
Designs: training-selected Phase-N winners (DE: A, B, C=SF_PLEAD, D_N=SF_PLUS; CMA: B s4009, the basin design).
Outputs: results/O/O1_verify_*.csv, O1_verify_summary.json
"""
import os, sys, json, csv, time, glob
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np, warnings
warnings.filterwarnings("ignore"); np.seterr(all="ignore")
import O_sampled as OS, O_emt as OE, N3_emt as E, M_opt as M, N1_objective as N
from N3_run import run_of, mp_modes

RN = os.path.join(_HERE, "..", "results", "N") + os.sep; RO = os.path.join(_HERE, "..", "results", "O") + os.sep; os.makedirs(RO, exist_ok=True)
TS = 200e-6; TE = 1.0; NK = 600


def winners():
    D = {}
    for arch, lab in (("SF_ALL", "A"), ("SSDC_F", "B"), ("SF_PLEAD", "C"), ("SF_PLUS", "DN")):
        L = [json.load(open(f)) for f in glob.glob(RN + f"runs/N1_{arch}_P30A_DE_s*.json")]
        r = max(L, key=lambda r: r["best_obj"]); D[f"{lab}_DE_s{r['seed']}"] = r["best"]
    D["B_CMA_s4009"] = json.load(open(RN + "runs/N1_SSDC_F_P30A_CMA_s4009.json"))["best"]
    return D


def wcsv(fn, rows):
    keys = []; [keys.append(k) for r in rows for k in r if k not in keys]
    with open(RO + fn, "w", newline="") as f: w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)


def v1_regression(D):
    lab = list(D)[:2]; runs = [run_of(D[l], 5.0, ("L",), ("phase", 2.0)) for l in lab]; out = []
    for sw in (False, True):
        for nx in (0, 1):
            a = E.simulate(runs, T=1.05, t_event=TE, switching=sw, extra_delay=nx); b = OE.simulate(runs, T=1.05, t_event=TE, switching=sw, extra_delay=nx)
            d = max(float(np.nanmax(np.abs(a[k] - b[k]))) for k in ("vcmd_d", "vcmd_q", "id", "iq", "P", "Vdc"))
            out.append(dict(test="V1", switching=sw, extra_delay=nx, max_abs_diff=d, identical=bool(d < 1e-12)))
    return out


def map_run(S, ph_deg, nk=NK):
    z = S.z0[None].copy(); rec = []; ph = np.radians(ph_deg)
    for k in range(nk):
        z, o = S.step(z, {"phi": ph}, out=True); rec.append([o["id"][0], o["iq"][0], o["vcmd"][0].imag])
    return np.array(rec)


def lin_run(S, ph_deg, nk=NK):
    x = np.zeros(S.Ad.shape[0]); ph = np.radians(ph_deg); out = []; ii = list(S.in_names).index("phi")
    oi = [list(S.out_names).index("id"), list(S.out_names).index("iq")]
    for k in range(nk): out.append(S.Cm[oi] @ x + S.Dm[oi, ii] * ph); x = S.Ad @ x + S.Bm[:, ii] * ph
    return np.array(out)


def main():
    D = winners(); json.dump(D, open(RO + "O1_verify_designs.json", "w"), indent=1)
    t0 = time.time(); rows1 = v1_regression(D); wcsv("O1_verify_V1_regression.csv", rows1); print("V1", rows1, round(time.time() - t0), "s", flush=True)
    rows2, rows4, rows6 = [], [], []
    PH = 0.5
    for xd in (0.0, 1.0, 1.5, 2.0):                                   # T_di = 300, 500, 600, 700 us
        meta = [(l, s) for l in D for s in (1.25, 5.0)]
        runs = [run_of(D[l], s, ("L",), ("phase", PH)) for l, s in meta]
        t0 = time.time(); tw = OE.simulate(runs, T=TE + NK * TS + 0.002, t_event=TE, switching=False, extra_delay=xd)
        sw = OE.simulate(runs, T=TE + NK * TS + 0.002, t_event=TE, switching=True, extra_delay=xd); print("EMT", xd, round(time.time() - t0), "s", flush=True)
        tc = tw["tc"]; k0 = int(np.argmin(np.abs(tc - TE)))
        for i, (l, s) in enumerate(meta):
            d_us = (1.5 + xd) * TS * 1e6; S = OS.Sampled(D[l], s, d_us); S.equilibrium(); S.linearise(); S.io(); md = OS.modes(S.Ad, TS)
            nl = map_run(S, PH); ln = lin_run(S, PH)
            _, o0 = S.step(S.z0[None], out=True); base = np.array([o0["id"][0], o0["iq"][0], o0["vcmd"][0].imag])
            em = np.stack([tw["id"][k0:k0 + NK, i], tw["iq"][k0:k0 + NK, i], tw["vcmd_q"][k0:k0 + NK, i]], 1)
            pre = np.stack([tw["id"][k0 - 50:k0, i], tw["iq"][k0 - 50:k0, i], tw["vcmd_q"][k0 - 50:k0, i]], 1).mean(0)
            de = em - pre; dm = nl - base; pk = np.abs(de).max(0)
            rows2.append(dict(design=l, SCR=s, T_di_us=d_us, m=S.m, f=S.f, eq_res=S.eq_res, rho=md["rho"], pre_event_offset_max=float(np.abs(pre - base).max()),
                              nrmse_id=float(np.sqrt(np.mean((de[:, 0] - dm[:, 0]) ** 2)) / pk[0]), nrmse_iq=float(np.sqrt(np.mean((de[:, 1] - dm[:, 1]) ** 2)) / pk[1]),
                              nrmse_vq=float(np.sqrt(np.mean((de[:, 2] - dm[:, 2]) ** 2)) / pk[2]), maxerr_rel_id=float(np.abs(de[:, 0] - dm[:, 0]).max() / pk[0]),
                              maxerr_rel_iq=float(np.abs(de[:, 1] - dm[:, 1]).max() / pk[1]), maxerr_rel_vq=float(np.abs(de[:, 2] - dm[:, 2]).max() / pk[2]),
                              lin_vs_nl_rel=float(np.abs(ln - dm[:, :2]).max() / np.abs(dm[:, :2]).max()), twin_alive=bool(tw["alive"][i])))
            # V4: modes identified from the twin response (first 30 ms after the event, controller-rate record) vs eigenvalues
            seg = de[:150, 2]
            comps = mp_modes(seg + pre[2], TS, M=16) if np.all(np.isfinite(seg)) else []
            so = md["s_osc"]; fz = md["f"]; zz = md["zeta"]
            for c in comps:
                if c["f_Hz"] < 5: continue
                j = int(np.argmin(np.abs(fz - c["f_Hz"]) / c["f_Hz"] + np.abs(zz - c["zeta"]))) if len(fz) else None
                rows4.append(dict(design=l, SCR=s, T_di_us=d_us, emt_f=c["f_Hz"], emt_zeta=c["zeta"], emt_amp=c["amp"], map_f=float(fz[j]) if j is not None else np.nan,
                                  map_zeta=float(zz[j]) if j is not None else np.nan, df_rel=float(abs(fz[j] - c["f_Hz"]) / c["f_Hz"]) if j is not None else np.nan,
                                  dzeta=float(abs(zz[j] - c["zeta"])) if j is not None else np.nan,
                                  match=bool(j is not None and abs(fz[j] - c["f_Hz"]) / c["f_Hz"] <= 0.05 and abs(zz[j] - c["zeta"]) <= 0.03)))
            # V6: switching EMT
            es = np.stack([sw["id"][k0:k0 + NK, i], sw["iq"][k0:k0 + NK, i], sw["vcmd_q"][k0:k0 + NK, i]], 1)
            pres = np.stack([sw["id"][k0 - 250:k0, i], sw["iq"][k0 - 250:k0, i], sw["vcmd_q"][k0 - 250:k0, i]], 1)
            tail = np.abs(es[-150:, 1] - pres.mean(0)[1]).max(); head = np.abs(es[:150, 1] - pres.mean(0)[1]).max()
            rows6.append(dict(design=l, SCR=s, T_di_us=d_us, map_stable=bool(md["rho"] < 1), map_zeta_min=md["zeta_min"], map_f_worst=md["f_worst"],
                              sw_alive=bool(sw["alive"][i]), sw_ripple_iq_pre=float(pres[:, 1].std()), sw_resp_head=float(head), sw_resp_tail=float(tail),
                              sw_frac_vlim=float(sw["frac_vlim"][i]), sw_peak_current=float(sw["peak_current"][i]),
                              sw_nrmse_iq_vs_map=float(np.sqrt(np.mean((es[:, 1] - pres.mean(0)[1] - dm[:, 1]) ** 2)) / max(np.abs(dm[:, 1]).max(), 1e-9))))
            print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in rows2[-1].items()}, flush=True)
        wcsv("O1_verify_V2V3_timedomain.csv", rows2); wcsv("O1_verify_V4_modes.csv", rows4); wcsv("O1_verify_V6_switching.csv", rows6)
    # V5: T_s -> 0 consistency with the continuous exact-delay model
    rows5 = []
    for l in list(D)[:3]:
        for s in (1.25, 3.0):
            c = M.build(D[l], s, 300); c.linearise(); r = N.exact_roots(c); rc = r[(r.imag > 1e-6) & (np.abs(r) < 2 * np.pi * 500)]
            for Ts in (200e-6, 50e-6, 20e-6):
                S = OS.Sampled(D[l], s, 300, Ts=Ts); S.equilibrium(); md = OS.modes(S.linearise(), Ts); so = md["s_osc"]
                for sc in rc:
                    j = int(np.argmin(np.abs(so - sc))) if len(so) else None
                    rows5.append(dict(design=l, SCR=s, Ts_us=Ts * 1e6, cont_f=float(sc.imag / 2 / np.pi), cont_zeta=float(-sc.real / abs(sc)),
                                      samp_f=float(so[j].imag / 2 / np.pi), samp_zeta=float(-so[j].real / abs(so[j])), ds_rel=float(abs(so[j] - sc) / abs(sc))))
                print("V5", l, s, Ts, [round(r_["ds_rel"], 4) for r_ in rows5[-len(rc):]], flush=True)
    wcsv("O1_verify_V5_Ts_to_0.csv", rows5)
    summ = dict(V1_identical=all(r["identical"] for r in rows1),
                V2_max_nrmse=max(max(r["nrmse_id"], r["nrmse_iq"], r["nrmse_vq"]) for r in rows2), V2_max_rel_err=max(max(r["maxerr_rel_id"], r["maxerr_rel_iq"], r["maxerr_rel_vq"]) for r in rows2),
                V2_n=len(rows2), V3_max_lin_vs_nl=max(r["lin_vs_nl_rel"] for r in rows2),
                V4_n_components=len(rows4), V4_n_match=int(sum(r["match"] for r in rows4)),
                V5_by_Ts={str(t): float(np.median([r["ds_rel"] for r in rows5 if r["Ts_us"] == t])) for t in (200.0, 50.0, 20.0)},
                V6_n=len(rows6), V6_map_stable_sw_alive_agree=int(sum(r["map_stable"] == r["sw_alive"] for r in rows6)))
    json.dump(summ, open(RO + "O1_verify_summary.json", "w"), indent=1); print(summ)


if __name__ == "__main__":
    main()

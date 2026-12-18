"""Phase O - O3.1 switching-EMT cross-validation of the sampled-data model (pre-registered case list in the protocol, 'EMT_O3').
For each (design, SCR, T_di): three O_emt runs with identical settings - (a) switching SPWM 5 kHz with the event, (b) switching WITHOUT the event
(deterministic -> identical ripple), (c) averaged twin with the event.  Ripple-cancelled switching response = (a) - (b).
Compared quantities: equilibrium (pre-event P, Q, |V|, |I| of the switching run vs the sampled-model equilibrium), time-domain NRMSE of the
switching response vs the twin and vs the nonlinear sampled map (same event), matrix-pencil components (<= 0.3 damping) of the twin and of the
ripple-cancelled switching response, survival / classification.
Events: grid phase step PH deg (small-signal), 0.3 pu sag 100 ms (large-signal).  Sensitivity: nsub (time step) and f_sw = f_s = 10 kHz.
    python3 -I src/O3_emt.py <tag> <designs.json> [--ph 3] [--delays 300,500,600,700] [--scr 1.25,5] [--nsub 100] [--ts 200]
"""
import os, sys, json, csv, time, argparse
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np, warnings
warnings.filterwarnings("ignore"); np.seterr(all="ignore")
import O_sampled as OS, O_emt as OE, N3_emt as E
from N3_run import run_of, mp_modes

RO = os.path.join(_HERE, "..", "results", "O") + os.sep
TE = 1.0


def wcsv(fn, rows):
    keys = []; [keys.append(k) for r in rows for k in r if k not in keys]
    with open(RO + fn, "w", newline="") as f: w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)


def mkrun(d, s, event):
    r = run_of(d["p"], s, tuple(d.get("filt", ("L",))), event)
    for k in ("isens", "K_ad", "kth", "f_ff"):
        v = d.get(k, d["p"].get(k))
        if v is not None: r[k] = v
    return r


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("tag"); ap.add_argument("designs"); ap.add_argument("--ph", type=float, default=3.0)
    ap.add_argument("--delays", default="300,500,600,700"); ap.add_argument("--scr", default="1.25,5"); ap.add_argument("--nsub", type=int, default=100)
    ap.add_argument("--ts", type=float, default=200.0); ap.add_argument("--sag", action="store_true"); ap.add_argument("--nk", type=int, default=300)
    a = ap.parse_args()
    D = json.load(open(a.designs)); Ts = a.ts * 1e-6; NK = a.nk; rows, comp = [], []
    for d_us in [float(x) for x in a.delays.split(",")]:
        xd = d_us * 1e-6 / Ts - 1.5
        meta = [(l, float(s)) for l in D for s in a.scr.split(",")]
        ev = ("sag", 0.3, 0.1) if a.sag else ("phase", a.ph)
        runs_e = [mkrun(D[l], s, ev) for l, s in meta]; runs_n = [mkrun(D[l], s, None) for l, s in meta]
        T = TE + (0.4 if a.sag else NK * Ts + 0.004); t0 = time.time()
        sw = OE.simulate(runs_e + runs_n, T=T, Ts=Ts, nsub=a.nsub, t_event=TE, switching=True, extra_delay=xd)
        tw = OE.simulate(runs_e, T=T, Ts=Ts, nsub=a.nsub, t_event=TE, switching=False, extra_delay=xd)
        print(a.tag, "T_di", d_us, "EMT", round(time.time() - t0), "s", flush=True)
        n = len(meta); k0 = int(np.argmin(np.abs(sw["tc"] - TE))); i50 = int(np.argmin(np.abs(sw["t50"] - TE)))
        for i, (l, s) in enumerate(meta):
            dd = D[l]; S = OS.Sampled(dd["p"], s, d_us, filt=tuple(dd.get("filt", ("L",))), K_ad=dd.get("K_ad", dd["p"].get("K_ad", 0.0)), isens=dd.get("isens", "i1"), Ts=Ts)
            S.equilibrium(); md = OS.modes(S.linearise(), Ts)
            row = dict(tag=a.tag, design=l, SCR=s, T_di_us=d_us, Ts_us=a.ts, nsub=a.nsub, event=str(ev), samp_rho=md["rho"], samp_stable=bool(md["rho"] < 1), samp_zeta_min=md["zeta_min"],
                       samp_f_worst=md["f_worst"], sw_alive=bool(sw["alive"][i]), tw_alive=bool(tw["alive"][i]), sw_frac_vlim=float(sw["frac_vlim"][i]), sw_frac_ilim=float(sw["frac_ilim"][i]),
                       sw_peak_current=float(sw["peak_current"][i]))
            # equilibrium (one-cycle fundamental phasors, last cycle before the event) vs sampled-model equilibrium
            P1, Q1, V1, I1 = (float(sw[k][i50 - 1, i]) for k in ("P1", "Q1", "V1", "I1"))
            zz = S.unpack(S.z0); x = zz["x"]; ic = complex(x @ S.Ci) / OS.I_PK; vbar = complex(zz["vbar"][0]) / OS.V_PK * np.exp(1j * OS.W_B * Ts / 2)
            Sm = vbar * np.conj(ic); row.update(sw_P=P1, sw_Q=Q1, sw_V=V1, sw_I=I1, samp_P=Sm.real, samp_Q=Sm.imag, samp_V=abs(vbar), samp_I=abs(ic),
                                                eq_dmax=max(abs(P1 - Sm.real), abs(Q1 - Sm.imag), abs(V1 - abs(vbar)), abs(I1 - abs(ic))))
            if not a.sag:
                y_sw = np.stack([sw["id"][k0:k0 + NK, i] - sw["id"][k0:k0 + NK, n + i], sw["iq"][k0:k0 + NK, i] - sw["iq"][k0:k0 + NK, n + i],
                                 sw["vcmd_q"][k0:k0 + NK, i] - sw["vcmd_q"][k0:k0 + NK, n + i]], 1)
                pre = np.stack([tw["id"][k0 - 5:k0, i], tw["iq"][k0 - 5:k0, i], tw["vcmd_q"][k0 - 5:k0, i]], 1).mean(0)
                y_tw = np.stack([tw["id"][k0:k0 + NK, i], tw["iq"][k0:k0 + NK, i], tw["vcmd_q"][k0:k0 + NK, i]], 1) - pre
                z = S.z0[None].copy(); rec = []
                for k in range(NK): z, o = S.step(z, {"phi": np.radians(a.ph)}, out=True); rec.append([o["id"][0], o["iq"][0], o["vcmd"][0].imag])
                _, o0 = S.step(S.z0[None], out=True); y_m = np.array(rec) - np.array([o0["id"][0], o0["iq"][0], o0["vcmd"][0].imag])
                pk = np.maximum(np.abs(y_tw).max(0), 1e-12)
                for j, nm in enumerate(("id", "iq", "vq")):
                    row[f"nrmse_sw_vs_twin_{nm}"] = float(np.sqrt(np.mean((y_sw[:, j] - y_tw[:, j]) ** 2)) / pk[j])
                    row[f"nrmse_sw_vs_map_{nm}"] = float(np.sqrt(np.mean((y_sw[:, j] - y_m[:, j]) ** 2)) / pk[j])
                    row[f"nrmse_twin_vs_map_{nm}"] = float(np.sqrt(np.mean((y_tw[:, j] - y_m[:, j]) ** 2)) / pk[j])
                row["resid_ripple_ratio"] = float(np.abs(y_sw[:, 1] - y_tw[:, 1]).max() / pk[1])
                for lab, y in (("twin", y_tw[:150, 2]), ("switching", y_sw[:150, 2])):
                    cs = mp_modes(y, Ts, M=16) if np.all(np.isfinite(y)) else []
                    for c in cs:
                        if c["f_Hz"] >= 5 and c["zeta"] < 0.3: comp.append(dict(tag=a.tag, design=l, SCR=s, T_di_us=d_us, record=lab, f_Hz=c["f_Hz"], zeta=c["zeta"], amp=c["amp"]))
                for f, zt in zip(md["f"], md["zeta"]):
                    if zt < 0.3: comp.append(dict(tag=a.tag, design=l, SCR=s, T_di_us=d_us, record="sampled_model", f_Hz=f, zeta=zt, amp=np.nan))
            else:
                t1 = sw["t50"]; post = (t1 > TE + 0.25) & (t1 < TE + 0.4)
                row.update(sw_P_end=float(np.mean(sw["P1"][post, i])), sw_P_pre=P1, sw_recovered=bool(abs(np.mean(sw["P1"][post, i]) - P1) < 0.02 and sw["alive"][i]),
                           tw_P_end=float(np.mean(tw["P1"][post, i])), tw_recovered=bool(abs(np.mean(tw["P1"][post, i]) - P1) < 0.02 and tw["alive"][i]),
                           sw_P1_osc_end=float(np.std(sw["P1"][post, i])))
            rows.append(row); print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in row.items() if k not in ("tag", "event")}, flush=True)
        wcsv(f"O3_emt_{a.tag}.csv", rows)
        if comp: wcsv(f"O3_emt_{a.tag}_modes.csv", comp)


if __name__ == "__main__":
    main()

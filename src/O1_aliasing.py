"""Phase O - O1.3 aliasing / measurement-averaging investigation incl. the SCR 5 / 600 us discrepancy.
P1 delay continuation  : sampled-model eigenvalues for T_di = 300 ... 700 us (10 us steps, fractional delay exact) + continuous exact-delay roots
                         (CutM / N1_objective.exact_roots) at the same delays; all roots -> results/O/O1_Sampled_Data_Roots.csv
P2 T_s continuation    : T_di = 600 us (and 500 us), T_s = 200, 100, 50, 25 us; nearest sampled mode to each continuous root below 3 kHz
P3 averaging ablation  : sampled model with PCC measurement = period average (EMT default) vs instantaneous sample; Phase-N N1_discrete model
P4 EMT arbitration     : O_emt averaged twin (meas avg / inst) and switching EMT (ripple cancelled: event run minus identical no-event run) at
                         SCR 5, T_di 500 / 600 / 700 us (600 us = fractional extra delay 1.5 samples, realised by sub-step switching)
Outputs: results/O/O1_Sampled_Data_Roots.csv, O1_alias_continuation.csv, O1_alias_Ts.csv, O1_alias_meas.csv, O1_alias_emt.csv
"""
import os, sys, json, csv, time
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np, warnings
warnings.filterwarnings("ignore"); np.seterr(all="ignore")
import O_sampled as OS, O_emt as OE, M_opt as M, N1_objective as N, N1_discrete as DSC
from N3_run import run_of, mp_modes

RN = os.path.join(_HERE, "..", "results", "N") + os.sep; RO = os.path.join(_HERE, "..", "results", "O") + os.sep
TS = 200e-6; FS = 5000.0


def wcsv(fn, rows):
    keys = []; [keys.append(k) for r in rows for k in r if k not in keys]
    with open(RO + fn, "w", newline="") as f: w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)


def fold(f): f = f % FS; return FS - f if f > FS / 2 else f


def designs():
    return {"A_DE_s3005": json.load(open(RN + "runs/N1_SF_ALL_P30A_DE_s3005.json"))["best"],
            "B_CMA_s4009": json.load(open(RN + "runs/N1_SSDC_F_P30A_CMA_s4009.json"))["best"]}


def cont_roots(p, s, d_us):
    c = M.build(p, s, d_us); c.linearise(); r = N.exact_roots(c); return r[r.imag > 1e-6]


def main():
    D = designs(); roots, cont = [], []
    # ---------------- P1
    for l, p in D.items():
        for s in (5.0, 1.25):
            for d in range(300, 701, 10):
                S = OS.Sampled(p, s, d); S.equilibrium(); md = OS.modes(S.linearise(), TS)
                for z, sv in zip(md["z"], md["s"]):
                    osc = (z.imag > 1e-9) or (abs(z.imag) <= 1e-9 and z.real < 0)
                    if z.imag < -1e-9: continue
                    roots.append(dict(source="sampled", design=l, SCR=s, T_di_us=d, m=S.m, frac=S.f, z_re=z.real, z_im=z.imag, abs_z=abs(z), s_re=sv.real, s_im=abs(sv.imag),
                                      f_Hz=abs(sv.imag) / 2 / np.pi, zeta=(-sv.real / abs(sv)) if osc else np.nan, oscillatory=osc))
                if d % 50 == 0:
                    for r in cont_roots(p, s, d):
                        if abs(r) > 2 * np.pi * 6000: continue
                        roots.append(dict(source="continuous_exact", design=l, SCR=s, T_di_us=d, s_re=r.real, s_im=r.imag, f_Hz=r.imag / 2 / np.pi, f_folded_Hz=fold(r.imag / 2 / np.pi), zeta=-r.real / abs(r), oscillatory=True))
                cont.append(dict(design=l, SCR=s, T_di_us=d, rho=md["rho"], zeta_min=md["zeta_min"], f_worst=md["f_worst"], zeta_lf=md["zeta_lf"], f_lf=md["f_lf"], decay_min=md["decay_min"]))
            print("P1", l, s, flush=True)
    wcsv("O1_Sampled_Data_Roots.csv", roots); wcsv("O1_alias_continuation.csv", cont)
    # ---------------- P2
    rows = []
    for l, p in D.items():
        for d in (500, 600):
            rc = cont_roots(p, 5.0, d); rc = rc[np.abs(rc) < 2 * np.pi * 3000]
            for Ts in (200e-6, 100e-6, 50e-6, 25e-6):
                S = OS.Sampled(p, 5.0, d, Ts=Ts); S.equilibrium(); md = OS.modes(S.linearise(), Ts); so = md["s_osc"]
                for r in rc:
                    j = int(np.argmin(np.abs(so - r)))
                    rows.append(dict(design=l, SCR=5.0, T_di_us=d, Ts_us=Ts * 1e6, f_N=0.5 / Ts, cont_f=r.imag / 2 / np.pi, cont_zeta=-r.real / abs(r), samp_f=so[j].imag / 2 / np.pi,
                                     samp_zeta=-so[j].real / abs(so[j]), ds_rel=abs(so[j] - r) / abs(r), samp_zeta_min=md["zeta_min"], samp_f_worst=md["f_worst"]))
            print("P2", l, d, flush=True)
    wcsv("O1_alias_Ts.csv", rows)
    # ---------------- P3
    rows = []
    for l, p in D.items():
        for d in (300, 500, 600, 700):
            for meas in ("avg", "inst"):
                S = OS.Sampled(p, 5.0, d, meas=meas); S.equilibrium(); md = OS.modes(S.linearise(), TS)
                hi = [(f, z) for f, z in zip(md["f"], md["zeta"]) if f > 1000]
                rows.append(dict(design=l, SCR=5.0, T_di_us=d, model=f"O_sampled meas={meas}", rho=md["rho"], zeta_min=md["zeta_min"], f_worst=md["f_worst"],
                                 hf_modes=json.dumps([(round(f), round(z, 4)) for f, z in sorted(hi)])))
            try:
                c = M.CutM(5.0, Tdi=d * 1e-6, **M.params_to_kw(p, 5.0)); c.linearise(); sd, meta, z = DSC.discrete_modes(c); osc = sd[sd.imag > 1e-6]
                zz = -osc.real / np.abs(osc); hi = [(abs(o.imag) / 2 / np.pi, q) for o, q in zip(osc, zz) if abs(o.imag) / 2 / np.pi > 1000]
                rows.append(dict(design=l, SCR=5.0, T_di_us=d, model="N1_discrete (Phase N ZOH, no averaging)", rho=float(np.abs(z).max()), zeta_min=float(zz.min()), f_worst=float(abs(osc[np.argmin(zz)].imag) / 2 / np.pi),
                                 hf_modes=json.dumps([(round(f), round(q, 4)) for f, q in sorted(hi)])))
            except AssertionError as e:
                rows.append(dict(design=l, SCR=5.0, T_di_us=d, model="N1_discrete (Phase N ZOH, no averaging)", hf_modes="not applicable: " + str(e)[:60]))
            rc = cont_roots(p, 5.0, d); rc = rc[rc.imag <= 2 * np.pi * 2500]; zz = -rc.real / np.abs(rc)
            rows.append(dict(design=l, SCR=5.0, T_di_us=d, model="continuous exact-delay (<= 2.5 kHz)", zeta_min=float(zz.min()), f_worst=float(rc[np.argmin(zz)].imag / 2 / np.pi),
                             hf_modes=json.dumps([(round(r.imag / 2 / np.pi), round(q, 4)) for r, q in zip(rc, zz) if r.imag / 2 / np.pi > 1000])))
        print("P3", l, flush=True)
    wcsv("O1_alias_meas.csv", rows)
    # ---------------- P4
    rows = []; TE = 1.0; NK = 400; PH = 0.5
    for xd in (1.0, 1.5, 2.0):
        meta = [(l, s) for l in D for s in (5.0, 1.25)]
        ev = [run_of(D[l], s, ("L",), ("phase", PH)) for l, s in meta]; ne = [run_of(D[l], s, ("L",), None) for l, s in meta]
        t0 = time.time(); T = TE + NK * TS + 0.002
        tw_a = OE.simulate(ev, T=T, t_event=TE, switching=False, extra_delay=xd)
        tw_i = OE.simulate(ev, T=T, t_event=TE, switching=False, extra_delay=xd, meas="inst")
        sw_e = OE.simulate(ev + ne, T=T, t_event=TE, switching=True, extra_delay=xd)
        print("P4 EMT", xd, round(time.time() - t0), "s", flush=True)
        k0 = int(np.argmin(np.abs(tw_a["tc"] - TE))); n = len(meta)
        for i, (l, s) in enumerate(meta):
            d_us = (1.5 + xd) * TS * 1e6
            for lab, y in (("twin_avg", tw_a["vcmd_q"][k0:k0 + 150, i] - tw_a["vcmd_q"][k0 - 20:k0, i].mean()),
                           ("twin_inst", tw_i["vcmd_q"][k0:k0 + 150, i] - tw_i["vcmd_q"][k0 - 20:k0, i].mean()),
                           ("switching_ripple_cancelled", sw_e["vcmd_q"][k0:k0 + 150, i] - sw_e["vcmd_q"][k0:k0 + 150, n + i])):
                comps = mp_modes(y, TS, M=16) if np.all(np.isfinite(y)) else []
                for c in comps:
                    if c["f_Hz"] < 5: continue
                    rows.append(dict(design=l, SCR=s, T_di_us=d_us, record=lab, f_Hz=c["f_Hz"], zeta=c["zeta"], amp=c["amp"],
                                     alive=bool((tw_a if lab == "twin_avg" else tw_i if lab == "twin_inst" else sw_e)["alive"][i])))
            for meas in ("avg", "inst"):
                S = OS.Sampled(D[l], s, d_us, meas=meas); S.equilibrium(); md = OS.modes(S.linearise(), TS)
                for f, z in zip(md["f"], md["zeta"]):
                    if z < 0.5: rows.append(dict(design=l, SCR=s, T_di_us=d_us, record=f"O_sampled_{meas}", f_Hz=f, zeta=z, amp=np.nan, alive=bool(md["rho"] < 1)))
        wcsv("O1_alias_emt.csv", rows)
    print("done")


if __name__ == "__main__":
    main()

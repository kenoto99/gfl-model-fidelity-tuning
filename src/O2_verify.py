"""Phase O - O2 verification of the sampled-data model for C / LCL plants (incl. grid-side current sensing and capacitor-current
active damping) against the O_emt averaged twin, BEFORE any O2 optimisation (stop rule 1 applied to O2).
Configurations deliberately include unstable ones: the comparison is over the first NK samples after a +0.5 deg phase step, normalised by the
peak EMT deviation in that window; the sampled model's spectral radius is reported next to it.   -> results/O/O2_verify.csv
"""
import os, sys, json, csv, time
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np, warnings
warnings.filterwarnings("ignore"); np.seterr(all="ignore")
import O_sampled as OS, O_emt as OE
from N3_run import run_of

RN = os.path.join(_HERE, "..", "results", "N") + os.sep; RO = os.path.join(_HERE, "..", "results", "O") + os.sep
TS = 200e-6; TE = 1.0; NK = 100; PH = 0.5


def main():
    p0 = json.load(open(RN + "runs/N1_SF_ALL_P30A_DE_s3005.json"))["best"]
    q = dict(p0); q.update(fc_cl=250.0, g=0.0, Rv=0.0, pred=False)
    CFG = [("q", q, ("LCL", 0.10, 0.05, 0.05, 1.0), "i1", 0.0), ("q", q, ("LCL", 0.10, 0.05, 0.05, 0.3), "i1", 0.0),
           ("q", q, ("LCL", 0.10, 0.05, 0.05, 0.0), "i1", -0.5), ("q", q, ("LCL", 0.10, 0.05, 0.05, 0.0), "i2", 0.25),
           ("q", q, ("C", 0.05), "i1", 0.0), ("p0", p0, ("LCL", 0.10, 0.05, 0.05, 0.3), "i1", 0.0), ("p0", p0, ("LCL", 0.10, 0.05, 0.05, 0.0), "i2", 0.5)]
    rows = []
    for xd in (0.0, 1.0):
        meta, runs = [], []
        for lab, p, filt, isens, kad in CFG:
            for s in (1.25, 5.0):
                r = run_of(p, s, filt, ("phase", PH)); r.update(isens=isens, K_ad=kad); runs.append(r); meta.append((lab, p, filt, isens, kad, s))
        t0 = time.time(); tw = OE.simulate(runs, T=TE + NK * TS + 0.002, t_event=TE, switching=False, extra_delay=xd); print("EMT", xd, round(time.time() - t0), "s", flush=True)
        k0 = int(np.argmin(np.abs(tw["tc"] - TE)))
        for i, (lab, p, filt, isens, kad, s) in enumerate(meta):
            d_us = (1.5 + xd) * TS * 1e6
            S = OS.Sampled(p, s, d_us, filt=filt, K_ad=kad, isens=isens); S.equilibrium(); md = OS.modes(S.linearise(), TS)
            z = S.z0[None].copy(); rec = []
            for k in range(NK): z, o = S.step(z, {"phi": np.radians(PH)}, out=True); rec.append([o["id"][0], o["iq"][0], o["vcmd"][0].imag])
            rec = np.array(rec); _, o0 = S.step(S.z0[None], out=True); base = np.array([o0["id"][0], o0["iq"][0], o0["vcmd"][0].imag])
            em = np.stack([tw["id"][k0:k0 + NK, i], tw["iq"][k0:k0 + NK, i], tw["vcmd_q"][k0:k0 + NK, i]], 1)
            pre_raw = np.stack([tw["id"][k0 - 5:k0, i], tw["iq"][k0 - 5:k0, i], tw["vcmd_q"][k0 - 5:k0, i]], 1)
            pre = pre_raw[-1]
            de = em - pre; dm = rec - base; pk = np.maximum(np.abs(de).max(0), 1e-12)
            rows.append(dict(cfg=lab, filt=str(filt), isens=isens, K_ad=kad, SCR=s, T_di_us=d_us, eq_res=S.eq_res, rho=md["rho"], zeta_min=md["zeta_min"], f_worst=md["f_worst"],
                             pre_event_offset=float(np.abs(pre - base).max()), pre_event_drift=float(np.abs(pre_raw[-1] - pre_raw[0]).max()),
                             nrmse_id=float(np.sqrt(np.mean((de[:, 0] - dm[:, 0]) ** 2)) / pk[0]), nrmse_iq=float(np.sqrt(np.mean((de[:, 1] - dm[:, 1]) ** 2)) / pk[1]),
                             nrmse_vq=float(np.sqrt(np.mean((de[:, 2] - dm[:, 2]) ** 2)) / pk[2]), emt_alive=bool(tw["alive"][i])))
            print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in rows[-1].items()}, flush=True)
    keys = list(rows[0])
    with open(RO + "O2_verify.csv", "w", newline="") as f: w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    main()

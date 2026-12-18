"""POST-HOC arbitration (declared N0_Change_Log 04:10, 10-13): which linear model - continuous exact-delay or sampled-data (ZOH) - describes the
near-Nyquist modes of the sampled converter?  EMT (N3_emt, extra_delay n -> T_di = (1.5 + n) T_s) vs both models.  -> results/N/N3_delay_check.csv"""
import os, sys, json, csv, time
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
import N3_emt as E, M_opt as M, N1_objective as N, N1_discrete as DSC
from N3_run import run_of, mp_modes, emt_metrics
RESN = os.path.join(_HERE, "..", "results", "N") + os.sep; TS = 200e-6; TE = 1.0; FN = 2500.0


def fold(f): f = f % (2 * FN); return 2 * FN - f if f > FN else f


def models(p, scr, d_us):
    c = M.build(p, scr, d_us); c.linearise(); r = N.exact_roots(c)
    cont = [dict(f=float(abs(s.imag) / 2 / np.pi), f_fold=fold(float(abs(s.imag) / 2 / np.pi)), zeta=float(-s.real / abs(s))) for s in r if s.imag > 1e-6]
    sd, meta, z = DSC.discrete_modes(c); disc = [dict(f=float(abs(s.imag) / 2 / np.pi), zeta=float(-s.real / abs(s))) for s in sd if s.imag > 1e-6]
    return cont, disc, float(np.abs(z).max()), float(r.real.max())


def main():
    D = {}
    for lab, f in (("A_DE_s3005", "N1_SF_ALL_P30A_DE_s3005"), ("B_DE_s3007", "N1_SSDC_F_P30A_DE_s3007"), ("A_CMA_s4006", "N1_SF_ALL_P30A_CMA_s4006"), ("B_CMA_s4009", "N1_SSDC_F_P30A_CMA_s4009")):
        D[lab] = json.load(open(RESN + f"runs/{f}.json"))["best"]
    rows = []
    for nx in (1, 2):
        runs, meta = [], []
        for lab, p in D.items():
            for scr in (5.0, 1.25): runs.append(run_of(p, scr, ("L",), ("phase", 2.0))); meta.append((lab, scr))
        t0 = time.time(); tw = E.simulate(runs, T=1.6, Ts=TS, nsub=100, t_event=TE, switching=False, extra_delay=nx); sw = E.simulate(runs, T=1.6, Ts=TS, nsub=100, t_event=TE, switching=True, extra_delay=nx)
        print("EMT", nx, round(time.time() - t0), "s", flush=True)
        for i, (lab, scr) in enumerate(meta):
            d_us = (1.5 + nx) * TS * 1e6; cont, disc, zmax, alpha = models(D[lab], scr, d_us)
            tc = tw["tc"]; seg = (tc >= TE) & (tc <= TE + 0.03); comps = mp_modes(tw["vcmd_q"][seg, i], TS, M=12)
            em = emt_metrics(sw, i, ("phase", 2.0))
            hi = [c for c in comps if c["f_Hz"] > 1000]
            for c in hi:
                nc = min(cont, key=lambda m: abs(m["f_fold"] - c["f_Hz"])) if cont else None; nd = min(disc, key=lambda m: abs(m["f"] - c["f_Hz"])) if disc else None
                rows.append(dict(design=lab, SCR=scr, T_di_us=d_us, emt_class=em["classification"], cont_alpha=alpha, disc_max_z=zmax, emt_f=c["f_Hz"], emt_zeta=c["zeta"], emt_amp=c["amp"],
                                 cont_f=nc["f"] if nc else np.nan, cont_f_folded=nc["f_fold"] if nc else np.nan, cont_zeta=nc["zeta"] if nc else np.nan,
                                 cont_explains=bool(nc and abs(nc["f_fold"] - c["f_Hz"]) / c["f_Hz"] <= 0.15 and abs(nc["zeta"] - c["zeta"]) <= 0.10),
                                 disc_f=nd["f"] if nd else np.nan, disc_zeta=nd["zeta"] if nd else np.nan, disc_explains=bool(nd and abs(nd["f"] - c["f_Hz"]) / c["f_Hz"] <= 0.15 and abs(nd["zeta"] - c["zeta"]) <= 0.10)))
                print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in rows[-1].items()}, flush=True)
            if not hi: rows.append(dict(design=lab, SCR=scr, T_di_us=d_us, emt_class=em["classification"], cont_alpha=alpha, disc_max_z=zmax, emt_f=np.nan)); print(lab, scr, d_us, "no >1 kHz component", em["classification"], flush=True)
    keys = []; [keys.append(k) for r in rows for k in r if k not in keys]
    with open(RESN + "N3_delay_check.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    np.seterr(all="ignore"); main()

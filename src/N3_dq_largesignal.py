"""N3.2 large-signal cases L3/L4 (declared in N3_run.py): the dq nonlinear model (K_simM, RK4 25 us, exact delay buffers, same limits) for the
same designs and events, to compare survival and the transient power envelope with the independent EMT.  python3 -I src/N3_dq_largesignal.py designs.json tag"""
import os, sys, json, csv
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
import K_simM, M_opt as M
RESN = os.path.join(_HERE, "..", "results", "N") + os.sep
TE = 1.0


def kw_of(p, scr):
    kw = M.params_to_kw(p, scr); r = dict(design=kw["design"], g=kw["g"], pf=kw["pf"], Rv=kw["Rv"], pred=kw["pred"], Tp=kw["Tp"], K=kw["K"], phi=kw["phi"], fll=kw["fll"], Td=1e-3, Tdi=300e-6)
    for k in ("plead", "notch"):
        if kw.get(k): r[k] = kw[k]
    return r


def main(D, tag):
    runs, meta = [], []
    for n, p in D.items():
        r = dict(kw_of(p, 3.0), scr_t=[0, TE, TE + 1e-4, 3], scr_v=[3.0, 3.0, 1.25, 1.25]); runs.append(r); meta.append((n, "L3"))
        r = dict(kw_of(p, 1.25), scr=1.25, sag=(TE, TE + 0.15, 0.3)); runs.append(r); meta.append((n, "L4"))
    o = K_simM.simulate(runs, 2.0, limits=True, stop_dw=0.2, persist=0.02)
    rows = []; t = o["t"]
    for i, (n, c) in enumerate(meta):
        P = o["P"][:, i]; pre = (t > TE - 0.2) & (t <= TE); aft = t > TE; P0 = float(np.nanmean(P[pre]))
        last = t > t[-1] - 0.3; osc = float(np.nanmax(P[last]) - np.nanmin(P[last])) if o["alive"][i] else np.nan
        rows.append(dict(design=n, case=c, dq_alive=bool(o["alive"][i]), dq_t_div=float(o["t_div"][i]), dq_P_pre=P0, dq_peak_dP=float(np.nanmax(np.abs(P[aft] - P0))), dq_P_end=float(np.nanmean(P[last])), dq_P_osc_end=osc,
                         dq_frac_vlim=float(o["frac_vlim"][i]), dq_frac_ilim=float(o["frac_ilim"][i]), dq_peak_current=float(o["peak_current"][i])))
        print(rows[-1], flush=True)
    with open(RESN + f"{tag}_dq_largesignal.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    main(json.load(open(sys.argv[1])), sys.argv[2])

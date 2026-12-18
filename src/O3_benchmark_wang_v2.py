"""O3.2 CORRECTION (post hoc, after review issue 2, declared in O_change_log): the first mapping (O3_benchmark_wang.py) silently kept the
project's dq decoupling term j X_c i_fb, which the paper's alpha-beta PR loop does not have.  Here: (a) authors' mapping, (b) decoupling removed
(X_c = 0), (c) X_c = 0 and k_i ~ 0 (proportional-only loop, the structure of the paper's analytical w_s/6 condition).  Targets I-III and the
boundary vs k_p for all three.  Project base voltage (690 V) retained and stated.  -> results/O/O3_benchmark_wang_v2.csv/.json"""
import os, sys, json, csv
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np, warnings
warnings.filterwarnings("ignore"); np.seterr(all="ignore")
import O_sampled as OS, N3_emt as E
RN = os.path.join(_HERE, "..", "results", "N") + os.sep; RO = os.path.join(_HERE, "..", "results", "O") + os.sep
W0 = 2 * np.pi * 50; ZB = E.Z_B; TS = 100e-6
P0 = json.load(open(RN + "runs/N1_SF_ALL_P30A_DE_s3005.json"))["best"]


def model(Cf, kp, ki, Xc_zero):
    p = dict(P0); p.update(pred=False, g=0.0, Rv=0.0)
    X1, X2, Xg, Bc = W0 * 1.8e-3 / ZB, W0 * 1.0e-3 / ZB, W0 * 0.8e-3 / ZB, W0 * Cf * ZB
    S = OS.Sampled(p, 1.0 / Xg, 1.5 * TS * 1e6, filt=("LCL", X1, X2, Bc, 0.0), over=dict(xr=1e4, I_op=7.5 / E.I_PK, op="upf"), Ts=TS, isens="i2")
    S.Kpi = kp / ZB; S.Kii = ki / ZB
    if Xc_zero: S.Xc = 0.0
    S.equilibrium(); md = OS.modes(S.linearise(), TS)
    wres = np.sqrt((1.8e-3 + 1.8e-3) / (1.8e-3 * 1.8e-3 * Cf)) * TS / (2 * np.pi)
    return dict(Cf_uF=Cf * 1e6, kp=kp, ki=ki, Xc_zero=Xc_zero, wres_over_ws=wres, rho=md["rho"], stable=bool(md["rho"] < 1), zeta_min=md["zeta_min"], f_worst=md["f_worst"])


rows = []; out = {"targets": {}, "boundary": {}}
for var, (ki, xz) in {"a_authors": (600, False), "b_Xc0": (600, True), "c_Xc0_Ponly": (0.6, True)}.items():
    t = []
    for case, Cf, kp, pub in (("I", 4.7e-6, 16, True), ("II", 9.4e-6, 12, False), ("III", 14.1e-6, 9, False), ("III-TableI", 13.5e-6, 9, False)):
        r = model(Cf, kp, ki, xz); r.update(variant=var, case=case, published_stable=pub, match=(r["stable"] == pub)); rows.append(r); t.append(r["match"])
    out["targets"][var] = f"{sum(t)}/4"
    bd = {}
    for kp in (16, 12, 9, 6, 3, 2, 1, 0.5):
        Cs = np.linspace(4e-6, 20e-6, 161); S = [model(C, kp, ki, xz) for C in Cs]
        tr = [(S[i]["wres_over_ws"] + S[i + 1]["wres_over_ws"]) / 2 for i in range(len(S) - 1) if S[i]["stable"] != S[i + 1]["stable"]]
        bd[kp] = tr; rows.append(dict(variant=var, case="boundary", kp=kp, ki=ki, Xc_zero=xz, boundary=str([round(x, 4) for x in tr])))
        print(var, kp, [round(x, 4) for x in tr], flush=True)
    out["boundary"][var] = {str(k): v for k, v in bd.items()}
out["analytical"] = 1 / 6
keys = []; [keys.append(k) for r in rows for k in r if k not in keys]
with open(RO + "O3_benchmark_wang_v2.csv", "w", newline="") as f: w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
json.dump(out, open(RO + "O3_benchmark_wang_v2.json", "w"), indent=1, default=float); print(out)

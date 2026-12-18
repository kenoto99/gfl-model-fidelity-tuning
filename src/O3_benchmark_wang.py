"""Phase O - O3.2 NEW external benchmark for the sampled-data model (declared in O_change_log before it was computed).
Source (fetched 2026-10-13 from the Aalborg University repository preprint, vbn.aau.dk/ws/files/212136850/Preprint_Single_Loop.pdf):
X. Wang, F. Blaabjerg, P. C. Loh, "Analysis and design of grid-current-feedback active damping for LCL resonance in grid-connected voltage
source converters", Proc. IEEE ECCE 2014, pp. 373-380, DOI 10.1109/ECCE.2014.6953417.
Published parameters (Table I/II): V_g 400 V, 50 Hz, V_dc 750 V, f_sw = f_s = 10 kHz, L1 1.8 mH, L2 1 mH, L_g 0.8 mH, C_f 4.7 / 9.4 / 14.1 uF
(Table I prints 13.5 uF for the third case - inconsistency of the paper; both are evaluated), single-loop GRID-current control, PR controller in
alpha-beta (k_p 16 / 12 / 9, k_i 600), SRF-PLL, 1.5 T_s delay (ZOH DPWM + one-sample computation delay), no damping (k_ad = 0) for the targets.
Published targets (no damping): Case I (C_f 4.7 uF, w_res = 0.24 w_s) STABLE (experiment, Fig. 11a); Case II (9.4 uF, 0.17 w_s) UNSTABLE
(text); Case III (14.1 uF, 0.14 w_s) UNSTABLE (z-domain analysis, Fig. 10); analytical condition: grid-current loop stable without damping
iff w_res > w_s/6.
Mapping to the project's model (stated assumptions, NOT tuned): SI plant -> project per unit (Z_b 0.476 ohm; the base is irrelevant for the
linear current loop); grid purely inductive (X/R 1e4); inductor resistances R_f X/X_f of the project (paper neglects them; 0.019 ohm for L1);
dq PI with K_p = k_p and K_i = k_i (the alpha-beta PR k_p + 2 k_i s/(s^2 + w_0^2) is equivalent to a dq PI k_p + k_i/s); no predictor, no PCC
feed-forward, R_v 0 (single loop, as in the paper); PLL of the project's A design (10.5 Hz) - its bandwidth is not published; operating point
i_d 7.5 A (end of the published 5 -> 7.5 A step), i_q 0; T_s 100 us, T_di 150 us.
-> results/O/O3_benchmark_wang.csv, O3_benchmark_wang.json
"""
import os, sys, json, csv
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np, warnings
warnings.filterwarnings("ignore"); np.seterr(all="ignore")
import O_sampled as OS, N3_emt as E

RN = os.path.join(_HERE, "..", "results", "N") + os.sep; RO = os.path.join(_HERE, "..", "results", "O") + os.sep
W0 = 2 * np.pi * 50; ZB = E.Z_B; TS = 100e-6


def model(Cf, kp, ki, isens="i2", Ts=TS):
    p = json.load(open(RN + "runs/N1_SF_ALL_P30A_DE_s3005.json"))["best"]; p = dict(p); p.update(pred=False, g=0.0, Rv=0.0)
    X1, X2, Xg, Bc = W0 * 1.8e-3 / ZB, W0 * 1.0e-3 / ZB, W0 * 0.8e-3 / ZB, W0 * Cf * ZB
    scr = 1.0 / Xg; I_op = 7.5 / E.I_PK
    S = OS.Sampled(p, scr, 1.5 * Ts * 1e6, filt=("LCL", X1, X2, Bc, 0.0), over=dict(xr=1e4, I_op=I_op, op="upf"), Ts=Ts, isens=isens)
    S.Kpi = kp / ZB; S.Kii = ki / ZB
    S.equilibrium(); md = OS.modes(S.linearise(), Ts)
    L1, L2 = 1.8e-3, 1.0e-3 + 0.8e-3; wres = np.sqrt((L1 + L2) / (L1 * L2 * Cf))
    return dict(Cf_uF=Cf * 1e6, kp=kp, ki=ki, isens=isens, wres_over_ws=wres * Ts / (2 * np.pi), f_res_Hz=wres / 2 / np.pi, eq_res=S.eq_res, rho=md["rho"],
                stable=bool(md["rho"] < 1), zeta_min=md["zeta_min"], f_worst=md["f_worst"])


def main():
    rows = []; targets = []
    for case, Cf, kp, pub in (("I", 4.7e-6, 16, "STABLE (experiment)"), ("II", 9.4e-6, 12, "UNSTABLE (text)"), ("III", 14.1e-6, 9, "UNSTABLE (z-domain analysis)"), ("III-TableI", 13.5e-6, 9, "UNSTABLE (z-domain analysis)")):
        r = model(Cf, kp, 600); r.update(case=case, published=pub, match=(r["stable"] == pub.startswith("STABLE"))); targets.append(r); print(r, flush=True)
    for kp in (16, 12, 9):
        for Cf in np.linspace(3e-6, 16e-6, 131):
            r = model(Cf, kp, 600); r.update(case="sweep"); rows.append(r)
        S = [r for r in rows if r["kp"] == kp]
        trans = [(S[i]["wres_over_ws"], S[i + 1]["wres_over_ws"]) for i in range(len(S) - 1) if S[i]["stable"] != S[i + 1]["stable"]]
        print("kp", kp, "stability transitions at w_res/w_s in", [(round(a, 4), round(b, 4)) for a, b in trans], flush=True)
    keys = []; [keys.append(k) for r in targets + rows for k in r if k not in keys]
    with open(RO + "O3_benchmark_wang.csv", "w", newline="") as f: w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(targets + rows)
    out = dict(targets=targets, transitions={kp: [(a, b) for a, b in [(S[i]["wres_over_ws"], S[i + 1]["wres_over_ws"]) for S in [[r for r in rows if r["kp"] == kp]] for i in range(len(S) - 1) if S[i]["stable"] != S[i + 1]["stable"]]] for kp in (16, 12, 9)},
               analytical_boundary=1 / 6)
    json.dump(out, open(RO + "O3_benchmark_wang.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main()

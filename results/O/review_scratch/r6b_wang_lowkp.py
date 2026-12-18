"""r6b: continuation of r6 - P-only loop without the decoupling term, small k_p: does the boundary tend to w_s/6 = 0.1667?"""
import sys; sys.path.insert(0, "/home/claude/pkgO/src")
import numpy as np, warnings, json; warnings.filterwarnings("ignore"); np.seterr(all="ignore")
import O_sampled as OS, N3_emt as E
RN = "/home/claude/pkgO/results/N/"; W0 = 2 * np.pi * 50; ZB = E.Z_B; TS = 100e-6
def model(Cf, kp, ki, Xc_zero=False, Ts=TS):
    p = json.load(open(RN + "runs/N1_SF_ALL_P30A_DE_s3005.json"))["best"]; p = dict(p); p.update(pred=False, g=0.0, Rv=0.0)
    X1, X2, Xg, Bc = W0 * 1.8e-3 / ZB, W0 * 1.0e-3 / ZB, W0 * 0.8e-3 / ZB, W0 * Cf * ZB
    S = OS.Sampled(p, 1.0 / Xg, 1.5 * Ts * 1e6, filt=("LCL", X1, X2, Bc, 0.0), over=dict(xr=1e4, I_op=7.5 / E.I_PK, op="upf"), Ts=Ts, isens="i2")
    S.Kpi = kp / ZB; S.Kii = ki / ZB
    if Xc_zero: S.Xc = 0.0
    S.equilibrium(); md = OS.modes(S.linearise(), Ts)
    wres = np.sqrt((1.8e-3 + 1.8e-3) / (1.8e-3 * 1.8e-3 * Cf)); return wres * Ts / (2 * np.pi), md["rho"] < 1
def boundary(kp, ki, Xc_zero, Cs):
    S = [model(C, kp, ki, Xc_zero) for C in Cs]
    return [round((S[i][0] + S[i + 1][0]) / 2, 4) for i in range(len(S) - 1) if S[i][1] != S[i + 1][1]]
Cs = np.linspace(6e-6, 22e-6, 161)
for kp in (2, 1.5, 1, 0.7, 0.5, 0.3):
    print(f"kp {kp}: (c) Xc=0, ki~0 {boundary(kp, 0.6, True, Cs)} | (a) authors' mapping {boundary(kp, 600, False, Cs)}", flush=True)

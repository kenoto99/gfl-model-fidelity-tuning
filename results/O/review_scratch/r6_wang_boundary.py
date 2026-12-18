"""r6: Wang/Blaabjerg/Loh 2014 benchmark - is the gap between the sampled model's boundary (0.19-0.22) and the analytical w_s/6
explained by elements the project's controller keeps but the paper's single-loop PR controller does not have?
   (a) authors' mapping (as O3_benchmark_wang.model);
   (b) + dq decoupling term j X_c i_fb removed (S.Xc = 0);
   (c) + integral gain removed (k_i = 0): proportional-only loop, as in the paper's analytical condition;
   (d) + inductor resistances removed (RF -> 0 via a scaled design? not possible without editing: resistances enter via N3_emt.network; kept)."""
import sys, numpy as np, warnings
sys.path.insert(0, "/home/claude/pkgO/src"); warnings.filterwarnings("ignore"); np.seterr(all="ignore")
import O_sampled as OS, N3_emt as E, json
RN = "/home/claude/pkgO/results/N/"; W0 = 2 * np.pi * 50; ZB = E.Z_B; TS = 100e-6
def model(Cf, kp, ki, Xc_zero=False, Ts=TS, pll_scale=1.0):
    p = json.load(open(RN + "runs/N1_SF_ALL_P30A_DE_s3005.json"))["best"]; p = dict(p); p.update(pred=False, g=0.0, Rv=0.0)
    X1, X2, Xg, Bc = W0 * 1.8e-3 / ZB, W0 * 1.0e-3 / ZB, W0 * 0.8e-3 / ZB, W0 * Cf * ZB
    S = OS.Sampled(p, 1.0 / Xg, 1.5 * Ts * 1e6, filt=("LCL", X1, X2, Bc, 0.0), over=dict(xr=1e4, I_op=7.5 / E.I_PK, op="upf", m_pll=pll_scale), Ts=Ts, isens="i2")
    S.Kpi = kp / ZB; S.Kii = ki / ZB
    if Xc_zero: S.Xc = 0.0
    S.equilibrium(); md = OS.modes(S.linearise(), Ts)
    L1, L2 = 1.8e-3, 1.8e-3; wres = np.sqrt((L1 + L2) / (L1 * L2 * Cf))
    return wres * Ts / (2 * np.pi), md["rho"] < 1, md["rho"], md["zeta_min"], md["f_worst"]
print("X1 X2 Xg Bc (pu on project base):", W0 * 1.8e-3 / ZB, W0 * 1.0e-3 / ZB, W0 * 0.8e-3 / ZB, "; Kp(pu) for kp 16:", 16 / ZB, "; decoupling Xc = X1+X2 =", W0 * 2.8e-3 / ZB)
print("\ntargets (Cf uF, kp): (a) authors | (b) Xc=0 | (c) Xc=0, ki=0.6 (~0)")
for Cf, kp in ((4.7e-6, 16), (9.4e-6, 12), (14.1e-6, 9), (13.5e-6, 9)):
    a = model(Cf, kp, 600); b = model(Cf, kp, 600, Xc_zero=True); c = model(Cf, kp, 0.6, Xc_zero=True)
    print(f"  Cf {Cf*1e6:4.1f} kp {kp:2d}: wres/ws {a[0]:.3f} | a stable {a[1]} rho {a[2]:.4f} | b stable {b[1]} rho {b[2]:.4f} | c stable {c[1]} rho {c[2]:.4f}")
def boundary(kp, ki, Xc_zero, pll_scale=1.0, Cs=np.linspace(4e-6, 20e-6, 161)):
    S = [model(C, kp, ki, Xc_zero, pll_scale=pll_scale) for C in Cs]
    tr = [(S[i][0] + S[i + 1][0]) / 2 for i in range(len(S) - 1) if S[i][1] != S[i + 1][1]]
    return [round(t, 4) for t in tr]
print("\nstability boundary w_res/w_s (analytical: 0.1667):")
for kp in (16, 12, 9, 6, 3):
    print(f"  kp {kp:2d}: (a) authors {boundary(kp, 600, False)} | (b) Xc=0 {boundary(kp, 600, True)} | (c) Xc=0, ki=0.6 (~0) {boundary(kp, 0.6, True)} | (d) Xc=0, ki~0, PLL gains x0.01 {boundary(kp, 0.6, True, 0.01)}")

"""r5: the O3_emt_O2.csv rows at T_di 500 us show eq_dmax up to 2.04 pu (B2 s8002, SCR 1.25) while O3_EMT_Validation.md reports
'B designs within 0.0036-0.035 pu'.  Re-run the averaged twin and the switching EMT for B2 s8002 / B1 s8001 at SCR 1.25, T_di 500 us
(no event) and look at the pre-event trajectory; compare with the sampled model's equilibrium, limits and modes."""
import sys, json, time, numpy as np, warnings
sys.path.insert(0, "/home/claude/pkgO/src"); warnings.filterwarnings("ignore"); np.seterr(all="ignore")
import O_sampled as OS, O_emt as OE
from N3_run import run_of
RO = "/home/claude/pkgO/results/O/"; O2 = json.load(open(RO + "O3_designs_O2.json"))
runs = []; labs = []
for key in ("O2_B2_LCL_s8002", "O2_B1_LCL_s8001", "O2_A_LCLp_s8004"):
    d = O2[key]
    for scr in (1.25, 3.0):
        r = run_of(d["p"], scr, tuple(d["filt"]), None); r["isens"] = d["isens"]; r["K_ad"] = d["K_ad"]; runs.append(r); labs.append((key, scr))
for sw in (False, True):
    t0 = time.time(); out = OE.simulate(runs, T=1.0, t_event=0.99, switching=sw, extra_delay=1.0); print(f"{'switching' if sw else 'twin'} {time.time()-t0:.0f} s")
    t50 = out["t50"]
    for i, (key, scr) in enumerate(labs):
        d = O2[key]; S = OS.Sampled(d["p"], scr, 500, filt=tuple(d["filt"]), K_ad=d["K_ad"], isens=d["isens"]); S.equilibrium(); md = OS.modes(S.linearise())
        zz = S.unpack(S.z0); ic = complex(zz["x"] @ S.Ci) / OS.I_PK; vbar = complex(zz["vbar"][0]) / OS.V_PK * np.exp(1j * OS.W_B * 200e-6); Sm = vbar * np.conj(ic)
        sel = (t50 > 0.6) & (t50 < 0.99)
        P1 = out["P1"][sel, i]; I1 = out["I1"][sel, i]; V1 = out["V1"][sel, i]
        print(f"  {key} SCR {scr}: sampled rho {md['rho']:.4f} stable {md['rho']<1} zeta_min {md['zeta_min']:.3f}@{md['f_worst']:.0f} Hz | model P {Sm.real:.3f} I {abs(ic):.3f} V {abs(vbar):.3f} limits {S.limits}")
        print(f"      EMT cycle phasors t 0.6-0.99 s: P mean {P1.mean():.3f} std {P1.std():.4f} min {P1.min():.3f} max {P1.max():.3f}; |I| mean {I1.mean():.3f} max {I1.max():.3f}; |V| mean {V1.mean():.3f}; peak instantaneous current {out['peak_current'][i]:.3f} pu; frac_vlim {out['frac_vlim'][i]:.4f} frac_ilim {out['frac_ilim'][i]:.4f} alive {out['alive'][i]}")
        iq = out["iq"][:, i]; tc = out["tc"]; s2 = (tc > 0.9) & (tc < 0.99)
        print(f"      controller-rate i_q over 0.9-0.99 s: mean {iq[s2].mean():.4f} std {iq[s2].std():.4f} ptp {np.ptp(iq[s2]):.4f}; i_d std {out['id'][s2, i].std():.4f}")

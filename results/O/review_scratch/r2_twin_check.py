"""r2: independent one-sample-map vs averaged-EMT-twin check on cases the authors did NOT run at small signal:
   (a) O1 winner A s6003 (T_p at the 50 us bound) at SCR 1.25 and 5, T_di 600 us (fractional delay), 0.5 deg step;
   (b) O1 winner D s6005 (f_ff, kth) at SCR 5 / 600 us, 0.5 deg;
   (c) O2 winner B2_LCL s8002 (i2 sensing, K_ad = -0.885) at SCR 3 / 300 us, 0.5 deg  -> verifies the i2 + K_ad path at small signal;
   (d) O2 winner B1_LCL s8001 (i1 sensing, K_ad = -1.025) at SCR 3 / 300 us.
   Also: a deliberate SIGN-FLIP test (K_ad -> +0.885 in the twin only) to see whether the EMT and the map disagree when the sign is wrong.
   Plus matrix-pencil modes of the twin vs eigenvalues of A_d."""
import os, sys, json, time, numpy as np, warnings
sys.path.insert(0, "/home/claude/pkgO/src"); warnings.filterwarnings("ignore"); np.seterr(all="ignore")
import O_sampled as OS, O_emt as OE
from N3_run import run_of, mp_modes
RO = "/home/claude/pkgO/results/O/"
TS = 200e-6; TE = 1.0; NK = 600; PH = 0.5
O1 = json.load(open(RO + "O3_designs_O1.json")); O2 = json.load(open(RO + "O3_designs_O2.json"))
print("O1 designs:", list(O1)); print("O2 designs:", list(O2))

def get(D, key):
    d = D[key]; return (d["p"], tuple(d.get("filt", ("L",))), d.get("isens", "i1"), float(d.get("K_ad", 0.0))) if isinstance(d, dict) and "p" in d else (d, ("L",), "i1", 0.0)

def map_run(S, ph_deg, nk=NK):
    z = S.z0[None].copy(); rec = []; ph = np.radians(ph_deg)
    for k in range(nk):
        z, o = S.step(z, {"phi": ph}, out=True); rec.append([o["id"][0], o["iq"][0], o["vcmd"][0].imag])
    return np.array(rec)

cases = []  # (label, p, filt, isens, K_ad, scr, extra_delay, K_ad_twin_override)
kA = [k for k in O1 if "SF_ALL" in k or k.endswith("_A") or "A_" in k][0]; kD = [k for k in O1 if "DFF" in k or "_D" in k][0]
for scr in (1.25, 5.0): cases.append(("O1-A " + kA, *get(O1, kA), scr, 1.5, None))
cases.append(("O1-D " + kD, *get(O1, kD), 5.0, 1.5, None))
cases.append(("O2-B2", *get(O2, "O2_B2_LCL_s8002"), 3.0, 0.0, None))
cases.append(("O2-B1", *get(O2, "O2_B1_LCL_s8001"), 3.0, 0.0, None))
cases.append(("O2-B2 SIGNFLIP(twin K_ad=+0.885)", *get(O2, "O2_B2_LCL_s8002"), 3.0, 0.0, +0.885057505292564))
runs = []; Ss = []
for lab, p, filt, isens, kad, scr, xd, kad_tw in cases:
    r = run_of(p, scr, filt, ("phase", PH)); r["isens"] = isens; r["K_ad"] = kad if kad_tw is None else kad_tw
    if p.get("f_ff"): r["f_ff"] = p["f_ff"]
    if p.get("kth"): r["kth"] = p["kth"]
    runs.append(r)
# group by extra_delay (simulate takes one extra_delay per call)
for xd in sorted(set(c[6] for c in cases)):
    idx = [i for i, c in enumerate(cases) if c[6] == xd]
    t0 = time.time(); tw = OE.simulate([runs[i] for i in idx], T=TE + NK * TS + 0.002, t_event=TE, switching=False, extra_delay=xd); print(f"twin xd {xd}: {time.time()-t0:.0f} s", flush=True)
    tc = tw["tc"]; k0 = int(np.argmin(np.abs(tc - TE)))
    for j, i in enumerate(idx):
        lab, p, filt, isens, kad, scr, _, kad_tw = cases[i]; d_us = (1.5 + xd) * TS * 1e6
        S = OS.Sampled(p, scr, d_us, filt=filt, isens=isens, K_ad=kad); S.equilibrium(); S.linearise(); md = OS.modes(S.Ad, TS)
        nl = map_run(S, PH); _, o0 = S.step(S.z0[None], out=True); base = np.array([o0["id"][0], o0["iq"][0], o0["vcmd"][0].imag])
        em = np.stack([tw["id"][k0:k0 + NK, j], tw["iq"][k0:k0 + NK, j], tw["vcmd_q"][k0:k0 + NK, j]], 1)
        pre = np.stack([tw["id"][k0 - 50:k0, j], tw["iq"][k0 - 50:k0, j], tw["vcmd_q"][k0 - 50:k0, j]], 1).mean(0)
        de = em - pre; dm = nl - base; pk = np.abs(de).max(0)
        nr = np.sqrt(np.mean((de - dm) ** 2, 0)) / pk
        print(f"\n{lab} SCR {scr} T_di {d_us:.0f} us (m {S.m} f {S.f}) eq_res {S.eq_res:.1e} rho {md['rho']:.5f} zeta_min {md['zeta_min']:.4f} @ {md['f_worst']:.0f} Hz zeta_lf {md['zeta_lf']:.3f}")
        print(f"   pre-event offset max {np.abs(pre-base).max():.4f} pu; NRMSE id {nr[0]:.4f} iq {nr[1]:.4f} vq {nr[2]:.4f}; peak dev twin {pk}; twin alive {tw['alive'][j]}")
        seg = de[:150, 2]; comps = mp_modes(seg + pre[2], TS, M=16)
        fz, zz = md["f"], md["zeta"]
        print("   twin matrix-pencil components (f, zeta, amp) -> nearest A_d mode (f, zeta):")
        for c in comps[:6]:
            if c["f_Hz"] < 5: continue
            jj = int(np.argmin(np.abs(fz - c["f_Hz"]) / c["f_Hz"] + np.abs(zz - c["zeta"])))
            print(f"     {c['f_Hz']:8.1f} Hz z {c['zeta']:.4f} amp {c['amp']:.4f} -> {fz[jj]:8.1f} Hz z {zz[jj]:.4f}  {'OK' if abs(fz[jj]-c['f_Hz'])/c['f_Hz']<=0.05 and abs(zz[jj]-c['zeta'])<=0.03 else 'MISS'}")
        print("   A_d lightly-damped modes (zeta<0.35):", [(round(float(f), 1), round(float(z), 4)) for f, z in sorted(zip(fz, zz), key=lambda t: t[1]) if z < 0.35][:8])

# N4 review: sampled-data (ZOH, 5 kHz) check AT the case that sets the primary endpoint (SCR 5, T_di 600 us) - not covered by N1_verify.
import sys, json, numpy as np
SRC, RN = sys.argv[1], sys.argv[2]; sys.path.insert(0, SRC); np.seterr(all="ignore")
import N1_objective as N, N1_discrete as DSC, M_opt as M
for lab, f in (("A_DE_s3005", "N1_SF_ALL_P30A_DE_s3005"), ("B_DE_s3007", "N1_SSDC_F_P30A_DE_s3007"), ("B_DE_s3009", "N1_SSDC_F_P30A_DE_s3009"), ("B_CMA_s4009", "N1_SSDC_F_P30A_CMA_s4009")):
    p = json.load(open(f"{RN}/runs/{f}.json"))["best"]
    for s, d in ((5.0, 600), (4.0, 600), (5.0, 500)):
        c = M.build(p, s, d); c.linearise(); r = N.exact_roots(c); m = N.case_metrics(c, r)
        sd, meta, z = DSC.discrete_modes(c); osc = sd[sd.imag > 1e-6]; zd = -osc.real / np.abs(osc); k = int(np.argmin(zd))
        hi = sorted([(round(abs(q) / 2 / np.pi), round(float(-q.real / abs(q)), 3)) for q in osc if abs(q) / 2 / np.pi > 1000])
        print(f"{lab} SCR {s} T_di {d}: exact min zeta {m['zeta']:.4f} @ {m['f_worst']:.0f} Hz | sampled min zeta {zd[k]:.4f} @ {abs(osc[k])/2/np.pi:.0f} Hz, max|z| {np.abs(z).max():.4f}; sampled modes >1 kHz (f, zeta): {hi}")

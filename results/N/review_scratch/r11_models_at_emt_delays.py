# N4 second pass: what do the continuous and sampled-data models predict for the 150-1000 Hz modes at the EMT delays (500, 700 us), SCR 5?
import sys, json, numpy as np
SRC, RN = sys.argv[1], sys.argv[2]; sys.path.insert(0, SRC); np.seterr(all="ignore")
import warnings; warnings.filterwarnings("ignore")
import N1_objective as N, N1_discrete as DSC, M_opt as M
for lab, f in (("A_DE_s3005", "N1_SF_ALL_P30A_DE_s3005"), ("B_CMA_s4009", "N1_SSDC_F_P30A_CMA_s4009"), ("B_CMA_s4001", "N1_SSDC_F_P30A_CMA_s4001")):
    p = json.load(open(f"{RN}/runs/{f}.json"))["best"]
    for d in (500, 700):
        c = M.build(p, 5.0, d); c.linearise(); r = N.exact_roots(c); sd, meta, z = DSC.discrete_modes(c)
        pick = lambda S: sorted([(round(abs(s.imag) / 2 / np.pi), round(float(-s.real / abs(s)), 3)) for s in S if 150 < abs(s.imag) / 2 / np.pi < 1000])
        print(f"{lab} SCR 5 T_di {d}: continuous 150-1000 Hz {pick(r[r.imag > 0])} | sampled {pick(sd[sd.imag > 0])}")

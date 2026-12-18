# N4 review: (a) sensitivity of the primary endpoint (hold-out min zeta) to the 2.5 kHz admissible-set cutoff;
#            (b) argument-principle completeness at the hold-out case that sets the endpoint (SCR 5, T_di 600 us).
import sys, json, numpy as np, time
SRC, RN = sys.argv[1], sys.argv[2]; sys.path.insert(0, SRC); np.seterr(all="ignore")
import N1_objective as N, M_opt as M, K_s3_validate as V3
N.CHAIN_F = np.array([500.0, 1000.0, 1500.0, 2000.0, 2500.0, 3000.0, 3500.0])     # extra chain seeds so roots up to ~3.5 kHz are found
CUTS = [2000.0, 2250.0, 2400.0, 2500.0, 2600.0, 2750.0, 3000.0]
W = {"A_DE_s3005": "N1_SF_ALL_P30A_DE_s3005", "B_DE_s3007": "N1_SSDC_F_P30A_DE_s3007", "B_DE_s3009": "N1_SSDC_F_P30A_DE_s3009", "B_CMA_s4009": "N1_SSDC_F_P30A_CMA_s4009"}
for lab, f in W.items():
    p = json.load(open(f"{RN}/runs/{f}.json"))["best"]; t0 = time.time(); zmin = {c: 1.0 for c in CUTS}; arg = {}
    for g, s, d, over in V3.holdout_cases():
        over = dict(over); kw = M.params_to_kw(p, s)
        if "Tp_err" in over: e = over.pop("Tp_err"); kw["Tp"] = kw["Tp"] * (1 + e) if kw["pred"] else None
        kw.update(over); c = M.CutM(s, Tdi=d * 1e-6, **kw); c.linearise()
        r = N.exact_roots(c); osc = r[r.imag > 1e-6]
        if r.real.max() >= 0: 
            for cu in CUTS: zmin[cu] = -1.0
            continue
        for cu in CUTS:
            o = osc[osc.imag <= 2 * np.pi * cu]
            if len(o):
                z = (-o.real / np.abs(o)); k = int(np.argmin(z))
                if z[k] < zmin[cu]: zmin[cu] = float(z[k]); arg[cu] = (s, d, json.dumps(over), round(abs(o[k]) / 2 / np.pi))
    print(lab, "hold-out min zeta by cutoff (Hz):", {int(c): round(zmin[c], 4) for c in CUTS}, f"[{time.time()-t0:.0f}s]", flush=True)
    print("     arg-min case (SCR, T_di, over, f):", {int(c): arg.get(c) for c in CUTS}, flush=True)
# (b) completeness at the endpoint case
for lab in ("A_DE_s3005", "B_DE_s3007"):
    p = json.load(open(f"{RN}/runs/{W[lab]}.json"))["best"]
    for s, d in ((5.0, 600), (4.0, 600)):
        c = M.build(p, s, d); c.linearise(); t0 = time.time(); res = N.completeness(c)
        print(f"completeness {lab} SCR {s} T_di {d}us: Newton {res['n_newton']}, argument principle {res['n_argument_principle']} (resid {res['residual']:.1e}), metric changed {res['metric_changed']}, missed {res['missed'][:3]} [{time.time()-t0:.0f}s]", flush=True)

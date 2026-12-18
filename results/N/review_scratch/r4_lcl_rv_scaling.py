# N4 review: is the LCL ill-posedness of the N1 A/B/C winners caused by the commissioning rule (K_pi, K_ii scaled to X1 but R_v kept in absolute pu)?
import sys, os, json, numpy as np, time
SRC, RN = sys.argv[1], sys.argv[2]; sys.path.insert(0, SRC); np.seterr(all="ignore")
import N2_evaluate as E, K_s3_validate as V3
D = json.load(open(RN + "/N2_designs.json")); name = [k for k in D if "A_SF_ALL" in k][0]; p = D[name]
cases = V3.holdout_cases(); filt = E.MODELS["LCL_p"]
for label, pp in (("as implemented (R_v absolute)", p), ("R_v scaled by X1/X_f = 0.10/0.15", dict(p, Rv=p["Rv"] * 0.10 / 0.15))):
    t0 = time.time(); rows = [E.case_eval(pp, filt, g, s, d, over) for g, s, d, over in cases]; ok = [r for r in rows if r["valid"]]
    nwp = sum(r["rho"] < 1 for r in ok); nst = sum(r["zeta"] > 0 for r in ok)
    nom = [r for r in ok if r["over"] == "{}"]
    worst = sorted([r for r in ok if r["rho"] < 1], key=lambda r: r["zeta"])[:3]
    print(f"{name} LCL_p, {label}: valid {len(ok)}/192, well-posed {nwp}, stable {nst}, median rho {np.median([r['rho'] for r in ok]):.4f}, "
          f"nominal-case rho {np.median([r['rho'] for r in nom]):.4f}; worst well-posed cases (zeta, f Hz): {[(round(r['zeta'],3), round(r['f_worst_Hz'] or 0)) for r in worst]}  [{time.time()-t0:.0f}s]", flush=True)

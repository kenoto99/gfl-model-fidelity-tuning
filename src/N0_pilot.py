"""N0 feasibility pilot of the corrected objective (timing + sanity on the Phase-M winners + completeness spot-check).  python3 -I src/N0_pilot.py"""
import os, sys, json, csv, time
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
import N1_objective as N, M_opt as M, K4_2_optimize as O4
import K_s3_validate as V3
RESM = os.path.join(_HERE, "..", "results", "M") + os.sep; RESN = os.path.join(_HERE, "..", "results", "N") + os.sep
out = {}
# analytic D11 vs numeric G[3]
R = list(csv.DictReader(open(RESM + "M1_All_Runs.csv"))); C = list(csv.DictReader(open(RESM + "M2c_summary.csv")))
W = {}
for tag, arch in (("M1", "SF_ALL"), ("M1", "SSDC_F"), ("M2", "SF_ALL"), ("M2", "SSDC_F"), ("M3", "SF_PLEAD"), ("M3", "SF_PLUS")):
    g = [r for r in R if (r["tag"], r["arch"], r["cls"], r["opt"]) == (tag, arch, "P30A", "DE")]; W[tag + "_" + arch] = json.loads(max(g, key=lambda r: float(r["train_obj"]))["params"])
for arch in ("SF_ALL", "SSDC_F"): W["M2c_" + arch] = json.loads(max([r for r in C if r["arch"] == arch], key=lambda r: float(r["train_obj"]))["params"])
err = 0.0
for name, p in W.items():
    for scr in (1.1, 1.25, 3.0, 5.0, 50.0):
        c = M.build(p, scr, 300); c.linearise(); err = max(err, abs(abs(np.linalg.eigvals(c.G[3][:2, :2])).max() - abs(N.D11(p, scr))))
out["D11_analytic_vs_numeric_max_abs_err"] = float(err); print("D11 analytic vs numeric:", err)
# winners under the corrected objective + hold-out
rows = []
for name, p in W.items():
    arch = name.split("_", 1)[1]; t0 = time.time(); f, info = N.obj(arch, "P30A", p); te = time.time() - t0
    t0 = time.time(); hs, hr = N.lin_eval(p, V3.holdout_cases()); th = time.time() - t0
    rows.append(dict(design=name, obj_corrected=f, J=info.get("J"), alpha_all_max=info.get("alpha_all_max"), alpha_omega_max=info.get("alpha_omega_max"), f_worst_Hz=info.get("f_worst_Hz"), rho_sup_envelope=info.get("rho_sup"), rho_stiff=info.get("rho_stiff"), wellposed=info.get("wellposed"), violation=info.get("violation"),
                     hold_min_zeta=hs["min_zeta"], hold_max_alpha_all=hs["max_alpha_all"], hold_max_alpha_omega=hs["max_alpha_omega"], hold_stable=hs["n_stable"], hold_wellposed=hs["n_wellposed"], t_eval_s=te, t_holdout_s=th))
    print(rows[-1])
out["winners_corrected"] = rows
with open(RESN + "N0_pilot_winners_corrected.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
# timing on random designs per architecture (EXP bounds)
rng = np.random.default_rng(1); T = {}
for arch in M.ARCH:
    V, decode, encode = M.codec(arch, "EXP"); ts = []; nf = 0; ni = 0
    for k in range(12):
        p = decode(rng.random(len(V))); t0 = time.time(); f, info = N.obj(arch, "P30A", p); ts.append(time.time() - t0); nf += info.get("failed", False); ni += info.get("violation", 0) > 0
    T[arch] = dict(mean_s=float(np.mean(ts)), max_s=float(np.max(ts)), n_failed=nf, n_infeasible=ni, n=12); print(arch, T[arch])
out["timing_random_EXP"] = T
mean_all = np.mean([T[a]["mean_s"] for a in T]); out["estimate"] = dict(evals_planned=60 * 4000, note="random EXP designs are mostly ill-posed (fast exit); well-posed designs cost 0.30-0.37 s (see N0_pilot.log)", cpu_hours=60 * 4000 * 0.33 / 3600, wall_hours_2cpu=60 * 4000 * 0.33 / 3600 / 2)
print(out["estimate"])
# completeness spot check: Newton root count vs argument principle in the half-disc Re s > -0.6 w_N, |s - sigma| < R  (covers |s| <= w_N)
chk = []
for name in ("M1_SF_ALL", "M1_SSDC_F", "M3_SF_PLEAD", "M3_SF_PLUS", "M2c_SF_ALL", "M2c_SSDC_F", "M2_SSDC_F"):
    p = dict(W[name]); p["Tp_us"] = min(p["Tp_us"], 0.15 / p["fc_cl"] * 1e6)      # M2 winners made well-posed for the root check only
    for scr, d in ((1.25, 450), (5.0, 500), (2.0, 100), (1.1, 600), (3.0, 300), (4.0, 50), (4.5, 450), (1.6, 300)):
        c = M.build(p, scr, d); c.linearise(); t0 = time.time(); res = N.completeness(c); chk.append(dict(design=name, SCR=scr, delay_us=d, t_s=time.time() - t0, **res))
        print({k: v for k, v in chk[-1].items() if k != "missed"})
out["completeness_spot_check"] = chk; out["completeness_summary"] = dict(n=len(chk), count_mismatch=int(sum(not c["match"] for c in chk)), metric_changing=int(sum(c["metric_changed"] for c in chk)))
json.dump(out, open(RESN + "N0_pilot.json", "w"), indent=1, default=float)

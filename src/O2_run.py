"""Phase O - O2.4 co-design on LCL / PCC-capacitance plants with the SAMPLED-DATA objective (protocol O0_Frozen_Validation_Protocol.json
'optimisation_O2', with the declared pre-run changes of O_change_log 23:30: K_ad in [-3, 3], grid-side sensing variant B2).
Designs (DE 5 seeds 8001-8005 x 2000 evaluations, same optimiser, same training set (28 cases on the respective plant), same Class-P30A
constraints computed on the respective plant, fc_cl lower bound 20 Hz):
  A_LCL  : SF_ALL on LCL_p0 (undamped), converter-side current control
  A_LCLp : SF_ALL on LCL_p (passive R_d 0.3)
  B1_LCL : SF_ALL + K_ad on LCL_p0, converter-side current control + capacitor-current feedback
  B2_LCL : SF_ALL + K_ad on LCL_p0, grid-side current control + capacitor-current feedback
  A_C05  : SF_ALL on C05 (L + PCC shunt capacitor) - re-poses N2b with the widened fc bound (secondary)
SSDC variants (C_LCL, D_LCL) are NOT run: O1 verdict decides (stop rule 2) and they are pre-declared conditional.
    python3 -I src/O2_run.py run [design ...]
"""
import os, sys, json, csv, time
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np, warnings
from multiprocessing import Pool
import M_opt as M, K4_2_optimize as O4, O_objective as OO, K_s3_validate as V3

RESO = os.path.join(_HERE, "..", "results", "O") + os.sep
for d in ("runs", "holdout", "ckpt"): os.makedirs(RESO + d, exist_ok=True)
LCL_p0 = ("LCL", 0.10, 0.05, 0.05, 0.0); LCL_p = ("LCL", 0.10, 0.05, 0.05, 0.3); C05 = ("C", 0.05)
DESIGNS = {"A_LCL": (LCL_p0, "i1", False), "A_LCLp": (LCL_p, "i1", False), "B1_LCL": (LCL_p0, "i1", True), "B2_LCL": (LCL_p0, "i2", True), "A_C05": (C05, "i1", False)}
SEEDS = list(range(8001, 8006)); BUDGET = 2000; CLS = "P30A"
M.BOUNDSETS["O2"] = dict(M.BOUNDSETS["EXP"]); M.BOUNDSETS["O2"].update(fc_cl=(20.0, 500.0), K_ad=(-3.0, 3.0))
M.ARCH["SF_AD"] = dict(vars=M.INNER + ["pf", "Rv", "Tp_us", "K_ad"], fixed=dict(pred=True))
M.RESM = RESO


def _obj_finite(arch, cls, p):
    # -inf (unstable REF/WEAK case in the Class-P check) is mapped to -1e6: identical ordering, but keeps DE's 'best' defined when a whole
    # initial population is -inf (crash of O2 after the restart, O_change_log).  O1 is unaffected (O1 used OO.obj directly).
    f, info = OO.obj(arch, cls, p); return (f if np.isfinite(f) else -1e6), info


M.obj = _obj_finite
O4.evaluate = lambda p, effort=False, bmin=None, n=5, full=False, idbw=None: OO.evaluate(p, effort, bmin or 30.0, idbw or 50.0)


def set_plant(name):
    filt, isens, _ = DESIGNS[name]; OO.PLANT.update(filt=filt, isens=isens)


def job(args):
    name, seed = args; filt, isens, ad = DESIGNS[name]; set_plant(name); arch = "SF_AD" if ad else "SF_ALL"
    fn = f"O2_{name}_{arch}_{CLS}_DE_s{seed}.json"
    if os.path.exists(RESO + "runs/" + fn): return fn
    np.seterr(all="ignore"); warnings.filterwarnings("ignore")
    r = M.de_run(arch, CLS, seed, BUDGET, "O2", f"O2_{name}")
    p = r["best"]; t0 = time.time()
    hs, hr = OO.lin_eval(p, V3.holdout_cases()); vs, vr = OO.lin_eval(p, M.validation_cases())
    # filter-parameter uncertainty (O2_Filter_Sensitivity): B_c and X2 +-30 % on the hold-out grid of SCR x delay (H1 only)
    sens = {}
    if filt[0] == "LCL":
        H1 = [c for c in V3.holdout_cases() if c[0] == "H1_scr_delay"]
        for lab, f2 in (("Bc-30", (filt[0], filt[1], filt[2], filt[3] * 0.7, filt[4])), ("Bc+30", (filt[0], filt[1], filt[2], filt[3] * 1.3, filt[4])),
                        ("X2-30", (filt[0], filt[1], filt[2] * 0.7, filt[3], filt[4])), ("X2+30", (filt[0], filt[1], filt[2] * 1.3, filt[3], filt[4]))):
            s_, _ = OO.lin_eval(p, H1, filt=f2); sens[lab] = s_
    r.update(design=name, plant=str(filt), isens=isens, holdout=hs, validation=vs, filter_sensitivity=sens, post_wall_s=time.time() - t0, tag="O2")
    with open(RESO + "holdout/" + fn.replace(".json", "_holdout.csv"), "w", newline="") as fh:
        keys = []; [keys.append(k) for row in hr + vr for k in row if k not in keys]
        w = csv.DictWriter(fh, fieldnames=["set"] + keys); w.writeheader()
        for row in hr: w.writerow(dict(set="holdout", **row))
        for row in vr: w.writerow(dict(set="validation", **row))
    json.dump(r, open(RESO + "runs/" + fn, "w"), indent=1, default=float)
    print(f"[{time.strftime('%H:%M:%S')}] {fn} train {r['best_obj']:.4f} J {r['info'].get('J', float('nan')):.4f} viol {r['info'].get('violation', float('nan')):.3f} "
          f"hold {hs['min_zeta']:.4f} stable {hs['n_stable']}/192 val {vs['n_stable']}/24 K_ad {p.get('K_ad', 0):.3f} fc {p['fc_cl']:.0f} wall {r['wall_s']:.0f}s", flush=True)
    return fn


if __name__ == "__main__":
    names = sys.argv[2:] or ["A_LCL", "A_LCLp", "B1_LCL", "B2_LCL", "A_C05"]
    jobs = [(n, s) for s in SEEDS for n in names]
    if sys.argv[1] == "smoke": BUDGET = 48; SEEDS = [9999]; print(job((names[0], 9999)))
    else:
        t0 = time.time()
        with Pool(2) as pool:
            for fn in pool.imap_unordered(job, jobs, chunksize=1): pass
        print("done", round(time.time() - t0), "s", flush=True)

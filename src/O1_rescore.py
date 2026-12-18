"""Phase O - O1.5 ranking comparison: every design (Phase-N N1 / N1PH winners, Phase-O O1 winners) scored on the SAME hold-out set (192) and
validation set (24) with
  (orig) the original continuous-delay objective of Phases K-M: Pade(5,5) closed loop, in-band damping metric (M_opt.lin_eval, unchanged)
  (corr) the corrected continuous exact-delay objective of Phase N (N1_objective.lin_eval)
  (samp) the sampled-data objective of Phase O (O_objective.lin_eval)
plus the training objective of each model.  -> results/O/O1_rescore.csv     python3 -I src/O1_rescore.py [N|O|all]
"""
import os, sys, json, csv, glob, time
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np, warnings
warnings.filterwarnings("ignore"); np.seterr(all="ignore")
import M_opt as M, N1_objective as N, O_objective as OO, K_s3_validate as V3, K4_2_optimize as O4

ROOT = os.path.join(_HERE, ".."); RN = ROOT + "/results/N/"; RO = ROOT + "/results/O/"


def score(r, src):
    p = r["best"]; arch = r["arch"]; H = V3.holdout_cases(); VC = M.validation_cases(); out = dict(source=src, file=r["_file"], arch=arch, opt=r["opt"], seed=r["seed"], train_obj_native=r["best_obj"],
                                                                                                feasible_native=bool(r["info"].get("violation", 1) == 0), K=p.get("K", 0.0))
    t0 = time.time(); cont_ok = arch != "SF_DFF"          # the continuous models do not contain the D-architecture f_ff / kth elements -> not applicable
    if cont_ok: o = M.lin_eval(p, H); out.update(orig_hold_min=o["min_zeta"], orig_hold_stable=o["n_stable"])
    else: out.update(orig_hold_min=np.nan, orig_hold_stable=np.nan, corr_hold_min=np.nan, corr_hold_stable=np.nan); cv = np.nan
    if not cont_ok: pass
    elif src == "N": c = r["holdout"]; out.update(corr_hold_min=c["min_zeta"], corr_hold_stable=c["n_stable"]); cv = r["validation"]["min_zeta"]
    else: c, _ = N.lin_eval(p, H); out.update(corr_hold_min=c["min_zeta"], corr_hold_stable=c["n_stable"]); cv = N.lin_eval(p, VC)[0]["min_zeta"]
    if src == "O": s = r["holdout"]; sv = r["validation"]["min_zeta"]
    else: s, _ = OO.lin_eval(p, H); sv = OO.lin_eval(p, VC)[0]["min_zeta"]
    out.update(samp_hold_min=s["min_zeta"], samp_hold_lf=s["min_zeta_lf"], samp_hold_stable=s["n_stable"], samp_worst=f"{s['worst']}/{s['worst_delay']}/{s['worst_f']}",
               corr_val_min=cv, samp_val_min=sv, orig_val_min=M.lin_eval(p, VC)["min_zeta"] if cont_ok else np.nan)
    if arch in M.ARCH and src != "O":
        f, info = OO.obj(arch, "P30A", p); out.update(samp_train_obj=f, samp_train_J=info.get("J"), samp_train_viol=info.get("violation"))
    elif src == "O": out.update(samp_train_obj=r["best_obj"], samp_train_J=r["info"].get("J"), samp_train_viol=r["info"].get("violation"))
    if src != "N" and arch in ("SF_ALL", "SSDC_F", "SF_PLEAD", "SF_PLUS"):
        f, info = N.obj(arch, "P30A", p); out.update(corr_train_obj=f)
    elif src == "N": out.update(corr_train_obj=r["best_obj"])
    out["wall_s"] = time.time() - t0
    return out


def main(which="all"):
    if "SF_DFF" not in M.ARCH:
        M.ARCH["SF_DFF"] = dict(vars=M.INNER + ["pf", "Rv", "Tp_us", "f_ff", "kth"], fixed=dict(pred=True))
    rows = []; fn = RO + f"O1_rescore_{which}.csv"
    files = []
    if which in ("N", "all"): files += [("N", f) for f in sorted(glob.glob(RN + "runs/N1_*.json")) + sorted(glob.glob(RN + "runs/N1PH_*.json"))]
    if which in ("O", "all"): files += [("O", f) for f in sorted(glob.glob(RO + "runs/O1_*.json"))]
    for src, f in files:
        r = json.load(open(f)); r["_file"] = os.path.basename(f)
        if r.get("failed") or r.get("best") is None: continue
        rows.append(score(r, src)); print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in rows[-1].items()}, flush=True)
        keys = []; [keys.append(k) for x in rows for k in x if k not in keys]
        with open(fn, "w", newline="") as fh: w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "all")

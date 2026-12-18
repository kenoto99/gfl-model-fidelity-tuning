"""P2 (POST HOC, declared in results/O/O_change_log.txt 2026-10-13 13:01): sampled-data objective at T_s = 100 us (10 kHz switching and sampling).
DE unchanged (M_opt.de_run), bounds EXP, training set CASES (28), constraints P30A, 4000 evaluations, A and B, seeds 6001-6005.
Hold-out (192) and validation (24) scored with the 10 kHz map.  Also re-scores the Phase-N DE designs of A and B on the 10 kHz map.
    python3 -I src/P2_run.py de        python3 -I src/P2_run.py rescore
-> results/O/runs/P2fs10k_*.json, results/O/P2_rescore_N_fs10k.csv
"""
import os, sys, json, csv, time, glob
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np, warnings
from multiprocessing import Pool
import M_opt as M, K4_2_optimize as O4, O_objective as OO, O_sampled as OS, K_s3_validate as V3

TS10 = 100e-6
_make0 = OO.make
def make10(p, scr, d_us, over=None, filt=None, K_ad=None, isens=None):
    filt = OO.PLANT["filt"] if filt is None else filt; isens = OO.PLANT["isens"] if isens is None else isens
    K_ad = float(p.get("K_ad", 0.0)) if K_ad is None else K_ad
    S = OS.Sampled(p, scr, d_us, filt=filt, over=over, K_ad=K_ad, isens=isens, Ts=TS10); S.equilibrium(); return S
OO.make = make10                                           # the only change: T_s = 100 us in every map evaluation
RESO = os.path.join(_HERE, "..", "results", "O") + os.sep
M.ARCH["SF_DFF"] = dict(vars=M.INNER + ["pf", "Rv", "Tp_us", "f_ff", "kth"], fixed=dict(pred=True))
M.BOUNDSETS["EXP"].update(f_ff=(50.0, 2500.0), kth=(-0.5, 0.5)); M.LOGV.add("f_ff")
M.RESM = RESO; M.obj = OO.obj
O4.evaluate = lambda p, effort=False, bmin=None, n=5, full=False, idbw=None: OO.evaluate(p, effort, bmin or 30.0, idbw or 50.0)
TAG = "P2fs10k"


def job(args):
    arch, seed = args; fn = f"{TAG}_{arch}_P30A_DE_s{seed}.json"
    if os.path.exists(RESO + "runs/" + fn): return fn
    np.seterr(all="ignore"); warnings.filterwarnings("ignore")
    r = M.de_run(arch, "P30A", seed, 4000, "EXP", TAG); p = r["best"]
    hs, _ = OO.lin_eval(p, V3.holdout_cases()); vs, _ = OO.lin_eval(p, M.validation_cases())
    r.update(holdout=hs, validation=vs, tag=TAG, Ts_us=100.0); json.dump(r, open(RESO + "runs/" + fn, "w"), indent=1, default=float)
    print(f"[{time.strftime('%H:%M:%S')}] {fn} train {r['best_obj']:.4f} Tp {p['Tp_us']:.1f} Rv {p['Rv']:.3f} fc {p['fc_cl']:.0f} g {p['g']:.3f} hold {hs['min_zeta']:.4f} stable {hs['n_stable']}/192 wall {r['wall_s']:.0f}s", flush=True)
    return fn


def rescore():
    np.seterr(all="ignore"); warnings.filterwarnings("ignore"); H = V3.holdout_cases(); rows = []
    files = sorted(glob.glob(RESO + "../N/runs/N1_SF_ALL_P30A_DE_*.json") + glob.glob(RESO + "../N/runs/N1_SSDC_F_P30A_DE_*.json") + glob.glob(RESO + "runs/O1_SF_ALL_P30A_DE_*.json") + glob.glob(RESO + "runs/O1_SSDC_F_P30A_DE_*.json") + glob.glob(RESO + f"runs/{TAG}_*.json"))
    for f in files:
        r = json.load(open(f)); p = r["best"]; t0 = time.time(); hs, _ = OO.lin_eval(p, H)
        rows.append(dict(file=os.path.basename(f), source=os.path.basename(f).split("_")[0], arch=r["arch"], seed=r["seed"], Tp_us=p["Tp_us"], Rv=p["Rv"], hold_min_fs10k=hs["min_zeta"], hold_lf_fs10k=hs["min_zeta_lf"], hold_stable_fs10k=hs["n_stable"], worst=f"{hs['worst']}/{hs['worst_delay']}/{hs['worst_f']:.0f}", wall_s=time.time() - t0))
        print(rows[-1], flush=True)
    with open(RESO + "P2_rescore_fs10k.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    if sys.argv[1] == "de":
        with Pool(2) as pool:
            for fn in pool.imap_unordered(job, [(a, s) for s in range(6001, 6006) for a in ("SF_ALL", "SSDC_F")], chunksize=1): pass
    elif sys.argv[1] == "rescore": rescore()
    elif sys.argv[1] == "smoke":
        np.seterr(all="ignore"); warnings.filterwarnings("ignore")
        p = json.load(open(RESO + "runs/O1_SF_ALL_P30A_DE_s6002.json"))["best"]; f, info = OO.obj("SF_ALL", "P30A", p); print("10 kHz obj of O s6002:", f, info.get("J"), info.get("violation"))

"""M2c POST-HOC experiment (declared in docs/M/M0_Change_Log.md at 20:55 and RE-DECLARED at 21:20, 2026-10-10, before running; response to review M6-1/M6-2):
EXP bounds, class P30A, SF_ALL and SSDC_F, DE seeds 1001-1005, 4000 evaluations, with
  (i)  the damping-metric window widened from 400 Hz to 1.2 kHz (K3_model.BAND); Pade-7 for the objective (training delays <= 450 us), Pade-9 for
       hold-out/validation (delays <= 600 us) - windows chosen below the lowest Pade artefact pole (the first attempt with 2 kHz/Pade-7 was
       contaminated by artefact poles at 1.6-1.9 kHz and was discarded, see M0_Change_Log 21:20);
  (ii) a well-posedness penalty 10 x max(0, |D|max - 0.9), |D|max = largest eigenvalue magnitude of the 2x2 algebraic feed-through matrix
       (loop v_act -> v_cmd through predictor + feed-forward) over the 7 training (SCR, uncertainty) groups;
  (iii) winners cross-checked with the exact-delay root finder;
  (iv) all existing BASE/EXP winners of M1/M2/M3/M3b re-evaluated under the wide-band metric.
Outputs: results/M/runs/M2c_*.json, results/M/M2c_summary.csv, results/M/M2c_reeval.csv"""
import os, sys, json, csv, time
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
import K3_model
K3_model.BAND = 2 * np.pi * 1200.0                     # (i) wide-band metric (1.2 kHz; re-declared 21:20 after the 2 kHz/Pade-7 artefact finding), applied before any import of the optimiser layer
import M_opt as M, M_run as R, K4_2_optimize as O4
from K3_model import metrics, exact_eval
import K_s3_validate as V3

PADE = 7          # objective (training delays <= 450 us: lowest Pade-7 artefact ~1.6 kHz)
PADE_HOLD = 9     # hold-out/validation (delays <= 600 us: lowest Pade-9 artefact ~1.5 kHz)
GROUPS = []
for s, d, over in O4.CASES:
    key = (s, json.dumps(over, sort_keys=True))
    if key not in [g[0] for g in GROUPS]: GROUPS.append((key, s, d, over))


def dmax(p):
    m = 0.0
    for key, s, d, over in GROUPS:
        c = M.build(p, s, d, over); c.linearise(); Dm = c.G[3]; m = max(m, float(np.abs(np.linalg.eigvals(Dm[:2, :2])).max()))
    return m


_obj_orig = M.obj
def obj_wide(arch, cls, p):
    f, info = O4.evaluate(p, M.ARCH[arch].get("effort", False), O4.CLASSES[cls].get("bmin"), n=PADE, idbw=O4.CLASSES[cls].get("idbw"))
    if not info.get("failed"):
        try:
            dm = dmax(p); pen = 10.0 * max(0.0, dm - 0.9); f -= pen; info["Dmax"] = dm; info["violation"] = info.get("violation", 0.0) + pen
        except Exception as e:
            f, info = -5.0, dict(J=-5.0, failed=True, err=str(e)[:60])
    return float(f), info
M.obj = obj_wide                                         # (ii) used by M.de_run


def lin_eval_wide(p, cases):
    zs, n_st, n_val = [], 0, 0
    for g, s, d, over in cases:
        over = dict(over)
        try:
            kw = M.params_to_kw(p, s)
            if "Tp_err" in over: e = over.pop("Tp_err"); kw["Tp"] = kw["Tp"] * (1 + e) if kw["pred"] else None
            kw.update(over); c = M.CutM(s, Tdi=d * 1e-6, **kw); c.linearise(); m, z = metrics(np.linalg.eigvals(c.pade_cl(PADE_HOLD, PADE_HOLD)[0])); zs.append(z); n_val += 1; n_st += m < 0
        except Exception: pass
    return dict(min_zeta=float(min(zs)) if zs else np.nan, n_stable=int(n_st), n_valid=int(n_val))


def exact_train_min(p):
    zmin = np.inf
    for s, d, over in O4.CASES:
        c = M.build(p, s, d, over); c.linearise(); mre, ze, nrhp, r = exact_eval(c, 9); zmin = min(zmin, ze)
    return float(zmin)


def job(j):
    arch, seed = j; fn = R.fname("M2c", arch, "P30A", "DE", seed)
    if os.path.exists(fn): return fn
    t0 = time.time(); r = M.de_run(arch, "P30A", seed, 4000, "EXP", "M2c"); r["metric"] = "wideband_1200Hz_pade7_hold_pade9_Dmax0.9"; json.dump(r, open(fn, "w"), default=float)
    print(f"M2c {arch} s{seed} best {r['best_obj']:.4f} plateau {r['plateaued']} at_bound {r['at_bound']} Dmax {r['info'].get('Dmax')} {time.time()-t0:.0f}s", flush=True); return fn


def post(fn):
    r = json.load(open(fn)); p = r["best"]
    h = lin_eval_wide(p, V3.holdout_cases()); v = lin_eval_wide(p, M.validation_cases())
    rec = dict(file=os.path.basename(fn), arch=r["arch"], seed=r["seed"], train_obj=r["best_obj"], train_J=r["info"].get("J"), Dmax=dmax(p), plateaued=r["plateaued"], gain_last_25pct=r["gain_last_25pct"],
               at_bound=";".join(r["at_bound"]), K=p.get("K", 0.0), hold_min_zeta_wide=h["min_zeta"], hold_stable=h["n_stable"], hold_valid=h["n_valid"], val_min_zeta_wide=v["min_zeta"], val_stable=v["n_stable"],
               train_exact_min_zeta=exact_train_min(p), params=json.dumps({k: (round(x, 5) if isinstance(x, float) else x) for k, x in p.items()}))
    print(rec, flush=True); return rec


def reeval(fn):
    """existing winners under the wide-band metric (training objective recomputed with the wide band and Pade 7; hold-out wide; Dmax)"""
    r = json.load(open(fn)); p = r["best"]; arch = r["arch"]; cls = r["cls"]
    f, info = O4.evaluate(p, M.ARCH[arch].get("effort", False), O4.CLASSES[cls].get("bmin"), n=PADE, idbw=O4.CLASSES[cls].get("idbw"))
    h = lin_eval_wide(p, V3.holdout_cases())
    try: dm = dmax(p)
    except Exception: dm = np.nan
    return dict(file=os.path.basename(fn), tag=r["tag"], arch=arch, cls=cls, bset=r["bset"], seed=r["seed"], train_obj_inband=r["best_obj"], train_obj_wide=f, train_J_wide=info.get("J"), Dmax=dm,
                hold_min_zeta_inband=np.nan, hold_min_zeta_wide=h["min_zeta"], hold_stable_wide=h["n_stable"])


def wcsv(fn, rows):
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(M.RESM + fn, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)


def main():
    import glob
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("all", "opt"):
        J = [(a, s) for a in ("SF_ALL", "SSDC_F") for s in range(1001, 1006)]
        with Pool(2) as pool: fns = list(pool.imap(job, J, chunksize=1))
        with Pool(2) as pool: rows = pool.map(post, fns, chunksize=1)
        wcsv("M2c_summary.csv", rows)
    if which in ("all", "reeval"):
        fns = [f for f in sorted(glob.glob(R.RUNS + "*.json")) if os.path.basename(f).split("_")[0] in ("M1", "M2", "M3", "M3b", "M2b") and "_DE_" in f]
        with Pool(2) as pool: rows = pool.map(reeval, fns, chunksize=2)
        wcsv("M2c_reeval.csv", rows); print("reeval rows", len(rows))


if __name__ == "__main__":
    t0 = time.time(); main(); print("wall", time.time() - t0)

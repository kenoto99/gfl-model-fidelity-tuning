"""N1.1 verification as pre-registered (N0_Frozen_Protocol.json: mode_set_and_metrics.completeness_verification / discrete_time_verification):
  (a) every training-selected winner (per architecture and optimiser): argument-principle count on the rectangle Re s in [-0.6 w_N, 0.2 w_N],
      |Im s| <= w_N vs the Newton root count at every TRAINING case; on mismatch, dense sweep and metric-change test;
  (b) the same for 20 random evaluated designs per architecture (best-so-far designs sampled from the DE checkpoints' population, rng seed 0);
  (c) winners: full RHP count (sigma 0, R 2 pi 20 kHz) at every hold-out case (192) - confirms the stability classification;
  (d) winners: sampled-data model (N1_discrete) vs exact roots at (SCR 1.25, 450 us), (5, 500 us), (2, 100 us).
    python3 -I src/N1_verify.py [archs...]  -> results/N/N1_verify_completeness.csv, N1_verify_rhp_holdout.csv, N1_verify_discrete.csv, N1_verify_summary.json
"""
import os, sys, json, csv, glob, pickle, time
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
import M_opt as M, N1_objective as N, N1_discrete as DSC
import K_s3_validate as V3

RESN = os.path.join(_HERE, "..", "results", "N") + os.sep


def winners(archs):
    W = {}
    for arch in archs:
        for opt in ("DE", "CMA"):
            R = [json.load(open(f)) for f in glob.glob(RESN + f"runs/N1_{arch}_P30A_{opt}_s*.json")]
            if R: w = max(R, key=lambda r: r["best_obj"]); W[f"{arch}|{opt}|s{w['seed']}"] = w["best"]
    return W


def random_designs(arch, n=20):
    rng = np.random.default_rng(0); V, dec, enc = M.codec(arch, "EXP"); P = []
    for f in sorted(glob.glob(RESN + f"ckpt/N1_{arch}_P30A_DE_s*.pkl")):
        S = pickle.load(open(f, "rb")); P += [dec(z) for z in S["P"]]
    idx = rng.choice(len(P), min(n, len(P)), replace=False); return [P[i] for i in idx]


def comp_rows(name, p, cases):
    rows = []
    for s, d, over in cases:
        c = M.build(p, s, d, over); c.linearise()
        if np.abs(np.linalg.eigvals(c.G[3][:2, :2])).max() >= 1: rows.append(dict(design=name, SCR=s, delay_us=d, over=json.dumps(over), skipped="ill-posed")); continue
        r = N.completeness(c); rows.append(dict(design=name, SCR=s, delay_us=d, over=json.dumps(over), n_newton=r["n_newton"], n_ap=r["n_argument_principle"], match=r["match"],
                                                 metric_changed=r["metric_changed"], missed=json.dumps(r["missed"])[:300]))
    return rows


def main(archs):
    np.seterr(all="ignore"); W = winners(archs); comp, rhp, disc = [], [], []
    for name, p in W.items():
        comp += comp_rows("winner:" + name, p, N.CASES); print(name, "completeness done", flush=True)
        for g, s, d, over in V3.holdout_cases():
            over = dict(over); kw = M.params_to_kw(p, s)
            if "Tp_err" in over: e = over.pop("Tp_err"); kw["Tp"] = kw["Tp"] * (1 + e) if kw["pred"] else None
            kw.update(over); c = M.CutM(s, Tdi=d * 1e-6, **kw); c.linearise()
            n, res, _ = c.rhp_count(R=2 * np.pi * 20e3); rho = float(np.abs(np.linalg.eigvals(c.G[3][:2, :2])).max())
            m = N.case_metrics(c) if rho < 1 else dict(alpha=np.inf)
            rhp.append(dict(design=name, group=g, SCR=s, delay_us=d, over=json.dumps(over), rho=rho, n_rhp_argument_principle=n, residual=res, newton_alpha=m["alpha"], consistent=bool((n == 0) == (m["alpha"] < 0 and rho < 1))))
        print(name, "hold-out RHP done", flush=True)
        for scr, d in ((1.25, 450), (5.0, 500), (2.0, 100)):
            c = M.build(p, scr, d); c.linearise(); rows, meta, info = DSC.compare(c)
            for r in rows: disc.append(dict(design=name, SCR=scr, delay_us=d, **r))
    for arch in archs:
        for k, p in enumerate(random_designs(arch)):
            comp += comp_rows(f"random:{arch}:{k}", p, [N.CASES[i] for i in (0, 7, 15, 20, 26)])
        print(arch, "random designs done", flush=True)
    for fn, rows in (("N1_verify_completeness.csv", comp), ("N1_verify_rhp_holdout.csv", rhp), ("N1_verify_discrete.csv", disc)):
        keys = []; [keys.append(k) for r in rows for k in r if k not in keys]
        with open(RESN + fn, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    ok = [r for r in comp if "match" in r]
    summ = dict(winners=list(W), completeness_checks=len(ok), count_mismatch=sum(not r["match"] for r in ok), metric_changing=sum(r["metric_changed"] for r in ok), skipped_illposed=sum("skipped" in r for r in comp),
                holdout_rhp_checks=len(rhp), holdout_rhp_inconsistent=sum(not r["consistent"] for r in rhp),
                discrete_lt1k=dict(n=sum(r["band"] == "<1kHz" for r in disc), within_tol=sum(r["within_tol"] for r in disc if r["band"] == "<1kHz")),
                discrete_1_2p5k=dict(n=sum(r["band"] != "<1kHz" for r in disc), max_dzeta=max([r["dzeta"] for r in disc if r["band"] != "<1kHz"], default=None), max_df_rel=max([r["df_rel"] for r in disc if r["band"] != "<1kHz"], default=None)))
    json.dump(summ, open(RESN + "N1_verify_summary.json", "w"), indent=1, default=float); print(summ)


if __name__ == "__main__":
    main(sys.argv[1:] or ["SF_ALL", "SSDC_F", "SF_PLEAD", "SF_PLUS"])

"""N1.2 well-posedness audit: (a) fraction of the EXP design space (uniform random in the unit cube, 20 000 designs per architecture's inner
variables) that is ill-posed on SCR [1.1, 5] and at the stiff limit; (b) for every N1 winner: rho at SCR 1.1 / 5 / stiff, crossing SCR,
return-difference margin, and the list of hold-out cases with sigma_min(I - z D11) < 0.1 (ill-conditioned) or rho >= 1 (singular for some
delay phase); (c) consistency of the closed form with the numerical feed-through over the hold-out (X/R, xf_plant, gain multipliers vary).
    python3 -I src/N1_wellposed_audit.py -> results/N/N1_wellposedness.csv, N1_wellposedness_summary.json"""
import os, sys, json, csv, glob
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from scipy.optimize import brentq
import M_opt as M, N1_objective as N
import K_s3_validate as V3
RESN = os.path.join(_HERE, "..", "results", "N") + os.sep


def main():
    np.seterr(all="ignore"); rng = np.random.default_rng(0); out = {}
    V, dec, enc = M.codec("SF_ALL", "EXP"); Z = rng.random((20000, len(V))); wp = np.array([N.wellposed(dec(z))["rho_sup"] for z in Z]); st = np.array([abs(N.D11(dec(z), 1e12)) for z in Z])
    out["design_space_EXP"] = dict(n=20000, frac_illposed_envelope=float(np.mean(wp >= 1)), frac_illposed_stiff=float(np.mean(st >= 1)), frac_sigma_lt_0p1_envelope=float(np.mean((wp < 1) & (wp > 0.9))))
    BASE_V, bdec, _ = M.codec("SF_ALL", "BASE"); Zb = rng.random((20000, len(BASE_V)))
    out["design_space_BASE"] = dict(n=20000, frac_illposed_envelope=float(np.mean([N.wellposed(bdec(z))["rho_sup"] >= 1 for z in Zb])), frac_illposed_stiff=float(np.mean([abs(N.D11(bdec(z), 1e12)) >= 1 for z in Zb])))
    rows = []; ill = []
    for f in sorted(glob.glob(RESN + "runs/N1_*.json")):
        r = json.load(open(f)); p = r["best"]; w = N.wellposed(p)
        try: scr_x = brentq(lambda s: abs(N.D11(p, s)) - 1, 5.0, 1e6) if w["rho_stiff"] > 1 else float("inf")
        except ValueError: scr_x = float("nan")
        n_ill = 0; n_sing = 0; err = 0.0
        for g, s, d, over in V3.holdout_cases():
            over = dict(over); kw = M.params_to_kw(p, s)
            if "Tp_err" in over: e = over.pop("Tp_err"); kw["Tp"] = kw["Tp"] * (1 + e) if kw["pred"] else None
            kw.update(over); c = M.CutM(s, Tdi=d * 1e-6, **kw); c.linearise(); rho = float(np.abs(np.linalg.eigvals(c.G[3][:2, :2])).max())
            n_ill += 1 - rho < 0.1; n_sing += rho >= 1
            if g == "H1_scr_delay": err = max(err, abs(rho - abs(N.D11(p, s))))
            if 1 - rho < 0.1: ill.append(dict(file=os.path.basename(f), group=g, SCR=s, delay_us=d, over=json.dumps(over), rho=rho))
        rows.append(dict(file=os.path.basename(f), arch=r["arch"], opt=r["opt"], seed=r["seed"], train_obj=r["best_obj"], fc_Tp=p["fc_cl"] * p["Tp_us"] * 1e-6, g=p["g"], Rv=p["Rv"],
                         rho_scr1p1=w["rho_at_scr_min"], rho_scr5=w["rho_at_scr_max"], rho_stiff=w["rho_stiff"], sigma_min_rd_envelope=w["sigma_min_return_diff"], scr_crossing_rho1=scr_x,
                         holdout_ill_conditioned=n_ill, holdout_singular=n_sing, closed_form_err_nominal=err))
    with open(RESN + "N1_wellposedness.csv", "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); wr.writeheader(); wr.writerows(rows)
    out["winners_all_runs"] = dict(n=len(rows), max_rho_envelope=max(max(r["rho_scr1p1"], r["rho_scr5"]) for r in rows), n_stiff_illposed=sum(r["rho_stiff"] >= 1 for r in rows),
                                   min_scr_crossing=min(r["scr_crossing_rho1"] for r in rows), n_holdout_ill_conditioned_total=sum(r["holdout_ill_conditioned"] for r in rows),
                                   n_holdout_singular_total=sum(r["holdout_singular"] for r in rows), max_closed_form_err=max(r["closed_form_err_nominal"] for r in rows))
    out["ill_conditioned_cases"] = ill[:200]
    json.dump(out, open(RESN + "N1_wellposedness_summary.json", "w"), indent=1, default=float); print(json.dumps({k: v for k, v in out.items() if k != "ill_conditioned_cases"}, indent=1, default=float))


if __name__ == "__main__":
    main()

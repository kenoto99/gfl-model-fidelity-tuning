"""Phase N - N2.3/N2.4: matched controllers evaluated WITHOUT retuning under the filter-fidelity models.
Models (N2_Parameter_Provenance.csv): L (reference) | C01, C02, C05 (shunt B_c 0.01/0.02/0.05 pu at the PCC) | LCL_p0 (0.10/0.05/0.05, R_d 0) |
LCL_p (R_d 0.3 pu passive damping) | LCL_p_Bc-30/+30, LCL_p_X2-30/+30 (filter-parameter uncertainty).
Per design and model: the 192-condition hold-out with the corrected metric (min zeta_OMEGA, max alpha, n_stable, n_wellposed), the training-set
objective, the stability boundary (lowest stable SCR at 300 us and 450 us on a 0.05 grid 1.0-5.0), the current-loop step response (iq rise /
settle, linear Pade-5 proxy on the fidelity model), command margins (|v_cmd|, |i1| at the equilibrium of the 192 cases), the filter resonance.
Ranking per model: hold-out min zeta of B minus the strongest SSDC-free design.
    python3 -I src/N2_evaluate.py designs.json  -> results/N/N2_Model_Fidelity_Results.csv, N2_holdout_rows.csv, N2_summary.json
"""
import os, sys, json, csv, time
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
import M_opt as M, N1_objective as N, K4_2_optimize as O4
import K_s3_validate as V3
from N2_model import CutN2, build_n2
from K4_model import lin_step, step_metrics_lin

RESN = os.path.join(_HERE, "..", "results", "N") + os.sep
MODELS = {"L": ("L",), "C01": ("C", 0.01), "C02": ("C", 0.02), "C05": ("C", 0.05),
          "LCL_p0": ("LCL", 0.10, 0.05, 0.05, 0.0), "LCL_p": ("LCL", 0.10, 0.05, 0.05, 0.3),
          "LCL_p_Bc-30": ("LCL", 0.10, 0.05, 0.035, 0.3), "LCL_p_Bc+30": ("LCL", 0.10, 0.05, 0.065, 0.3),
          "LCL_p_X2-30": ("LCL", 0.10, 0.035, 0.05, 0.3), "LCL_p_X2+30": ("LCL", 0.10, 0.065, 0.05, 0.3)}


def case_eval(p, filt, g, s, d, over):
    over = dict(over)
    try:
        c = build_n2(p, s, d, filt, over); c.linearise()
        rho = float(np.abs(np.linalg.eigvals(c.G[3][:2, :2])).max())
        if rho >= 1.0: m = dict(zeta=-1.0, alpha=float("inf"), alpha_all=float("inf"), alpha_omega=float("inf"), n_roots=0, f_worst=float("nan"))
        else: m = N.case_metrics(c)
        aux = c.f(c.x0, c.u0)[2]
        return dict(group=g, SCR=s, delay_us=d, over=json.dumps(over), valid=True, zeta=m["zeta"], alpha_all=m["alpha_all"], alpha_omega=m["alpha_omega"], f_worst_Hz=m["f_worst"], rho=rho,
                    vcmd=c.limits["vcmd"], i1=float(aux["i"]), V=float(aux["V"]), limits_inactive=c.limits["inactive"])
    except Exception as e:
        return dict(group=g, SCR=s, delay_us=d, over=json.dumps(over), valid=False, error=str(e)[:60])


def boundary(p, filt, d_us, grid=np.arange(1.0, 5.01, 0.05)):
    """lowest SCR of the grid at which the case is stable AND every SCR above it is stable (stability boundary at delay d_us)."""
    st = []
    for s in grid:
        try:
            c = build_n2(p, s, d_us, filt); c.linearise(); rho = float(np.abs(np.linalg.eigvals(c.G[3][:2, :2])).max())
            st.append(rho < 1.0 and N.case_metrics(c)["alpha"] < 0)
        except Exception: st.append(False)
    st = np.array(st)
    if not st.any(): return float("nan"), 0
    k = len(st) - 1
    while k >= 0 and st[k]: k -= 1
    return float(grid[k + 1]) if k + 1 < len(grid) else float("nan"), int(st.sum())


def iq_step(p, filt, s=3.0, d=300):
    c = build_n2(p, s, d, filt); c.linearise(); t, y = lin_step(c, "qref", "iq_c", T=0.3, n=5); sm = step_metrics_lin(t, y, bands=(0.02, 0.05))
    return dict(iq_rise_ms=sm["rise_ms"], iq_settle5_ms=sm["settle5_ms"])


def design_model(args):
    name, p, mname = args; filt = MODELS[mname]; t0 = time.time(); np.seterr(all="ignore")
    rows = [dict(design=name, model=mname, **case_eval(p, filt, g, s, d, over)) for g, s, d, over in V3.holdout_cases()]
    ok = [r for r in rows if r["valid"]]; zs = [r["zeta"] for r in ok]
    tr = [case_eval(p, filt, "TRAIN", s, d, over) for s, d, over in N.CASES]; trok = [r for r in tr if r["valid"]]
    b300, n300 = boundary(p, filt, 300); b450, n450 = boundary(p, filt, 450)
    try: st = iq_step(p, filt)
    except Exception as e: st = dict(iq_rise_ms=float("nan"), iq_settle5_ms=float("nan"))
    c = build_n2(p, 3.0, 300, filt); fr = c.f_res_Hz()
    summ = dict(design=name, model=mname, hold_min_zeta=float(min(zs)) if zs else float("nan"), hold_p10_zeta=float(np.percentile(zs, 10)) if zs else float("nan"),
                hold_max_alpha_all=float(max(r["alpha_all"] for r in ok)) if ok else float("nan"), hold_n_stable=int(sum(z > 0 for z in zs)), hold_n_wellposed=int(sum(r["rho"] < 1 for r in ok)), hold_n_valid=len(ok),
                hold_max_vcmd=float(max(r["vcmd"] for r in ok)) if ok else float("nan"), hold_max_i1=float(max(r["i1"] for r in ok)) if ok else float("nan"), hold_V_range=f"{min(r['V'] for r in ok):.3f}-{max(r['V'] for r in ok):.3f}" if ok else "",
                train_J=float(min(r["zeta"] for r in trok)) if trok else float("nan"), train_n_stable=int(sum(r["zeta"] > 0 for r in trok)), rho_D11=float(np.median([r["rho"] for r in ok])) if ok else float("nan"),
                boundary_SCR_300us=b300, n_stable_grid_300us=n300, boundary_SCR_450us=b450, n_stable_grid_450us=n450, f_res_textbook_Hz=fr["textbook"], f_res_with_grid_SCR3_Hz=fr["with_grid"],
                worst_f_Hz=float(ok[int(np.argmin(zs))]["f_worst_Hz"]) if ok else float("nan"), wall_s=time.time() - t0, **st)
    print(f"[{time.strftime('%H:%M:%S')}] {name:22s} {mname:12s} hold min zeta {summ['hold_min_zeta']:7.3f} stable {summ['hold_n_stable']:3d}/192 wellposed {summ['hold_n_wellposed']:3d} boundary300 {b300} {time.time() - t0:.0f}s", flush=True)
    return summ, rows


def main(designs, models=None, nproc=2, tag="N2"):
    models = list(MODELS) if models is None else models
    jobs = [(n, p, m) for n, p in designs.items() for m in models]
    with Pool(nproc) as pool: res = pool.map(design_model, jobs, chunksize=1)
    summ = [r[0] for r in res]; rows = [x for r in res for x in r[1]]
    with open(RESN + f"{tag}_Model_Fidelity_Results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summ[0].keys())); w.writeheader(); w.writerows(summ)
    keys = []; [keys.append(k) for r in rows for k in r if k not in keys]
    with open(RESN + f"{tag}_holdout_rows.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    json.dump(summ, open(RESN + f"{tag}_summary.json", "w"), indent=1, default=float)
    return summ


if __name__ == "__main__":
    designs = json.load(open(sys.argv[1])); tag = sys.argv[2] if len(sys.argv) > 2 else "N2"
    main(designs, tag=tag)

"""
K3 — fair delay-aware redesign of the inner current loop and PLL, then the incremental value of an SSDC on top.
All design objectives, sets and grids are declared in CONFIG and written to results/K/K3_config.json BEFORE any evaluation.
Linear screening uses Pade-5 (K2: converged to <= 4.5e-9 1/s vs exact delays in band); selected designs are re-validated with exact delays
(K3_validate.py).  Grid search only: no global-optimality claim.
    python3 -I src/K3_design.py -> results/K/K3_inner_grid.csv, K3_comp_variants.csv, K3_ssdc_grid_<inner>.csv, K3_selection.json
"""
import os, sys, json, csv, time, itertools
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
from K3_model import CutK, ORIG, pade_eval

RESK = os.path.join(_HERE, "..", "results", "K") + os.sep; os.makedirs(RESK, exist_ok=True)
W0 = 2 * np.pi * 50
CONFIG = dict(
    design_set=dict(SCR=[1.25, 1.4, 1.6, 2.0, 3.0], delay_us=[0, 100, 150, 200, 300, 450], plant="nominal Phase A plant, X/R 10, voltage-support op. point (|i*|=1, |V|=1)",
                    ssdc_delay_ms=1.0, ff="full unfiltered PCC-voltage feed-forward (K4 varies this)", angle_comp="ideal at nominal frequency (rot = 0)"),
    case_metric="zeta_min = min damping ratio of oscillatory roots with |lambda| < 2*pi*400 (Pade-5); an unstable real root -> -1",
    objectives=dict(R="robust delay-agnostic design: maximise J_rob = min over all 30 (SCR, delay) cases of zeta_min; tie-break mean",
                    P_d="known-delay design for delay d: maximise J_d = min over the 5 SCRs at delay d",
                    family_PI="PI-only retune (PLL fixed at original 35 Hz / 0.5): maximise J_rob",
                    family_PLL="PLL-only retune (PI fixed at original 200 Hz / 20 Hz): maximise J_rob"),
    inner_grid=dict(fc_cl=[100, 125, 150, 200, 250, 300], fz_cl=[5, 10, 20, 40], fn_pll=[8, 10, 12.5, 15, 20, 25, 35], z_pll=[0.5, 0.707, 1.0]),
    constraints=dict(current_loop_bandwidth_Hz=[100, 300], pll_natural_freq_Hz=[8, 35], pll_damping=[0.5, 1.0],
                     note="100 Hz minimum current-loop bandwidth for current tracking; 300 Hz maximum = fs/16.7 at 5 kHz sampling (Ts = 200 us); PLL >= 8 Hz for synchronisation speed; limits checked inactive at every operating point"),
    compensation_variants=dict(rot=["nominal (rot=0, baseline)", "uncompensated (rot=-w0*Tdi)"], pred=[False, True]),
    ssdc=dict(structure="unchanged J2 SSDC: washout 0.5 s, LPF 200 Hz, delay 1 ms, lead-lag, gain, dw_PLL -> delta i_d*",
              grid=dict(K=[round(0.1 * k, 2) for k in range(1, 31)], phi_deg=list(range(-60, 61, 5)), lead_lag_centre_Hz=[20.0, 38.0]),
              objective="same J as the inner design it is added to (same case set); the SSDC receives the same evaluation budget (1500 points) as the 504-point inner grid x 3",
              inners=["ORIG", "R", "P_300"]),
)


def cases(delays=None):
    return [(s, d) for s in CONFIG["design_set"]["SCR"] for d in (delays or CONFIG["design_set"]["delay_us"])]


def evaluate(args):
    """args = (design, K, phi, fll, rot_mode, pred, delays) -> dict of per-case (max_re, zeta)."""
    design, K, phi, fll, rot_mode, pred, delays = args; out = {}
    for scr in CONFIG["design_set"]["SCR"]:
        c = None
        for d in delays:
            Tdi = d * 1e-6
            rot = -W0 * Tdi if rot_mode == "uncomp" else 0.0
            if c is None or rot_mode == "uncomp" or pred:          # G depends on the delay only through rot / predictor horizon
                c = CutK(scr, design=design, K=K, phi=phi, Td=1e-3, Tdi=Tdi, rot=rot, pred=pred, fll=fll); c.linearise()
            c.Tdi = Tdi
            try: out[(scr, d)] = pade_eval(c)
            except Exception as e: out[(scr, d)] = (float("nan"), -9.0)
    return out


def summarise(res, delays):
    z = np.array([res[(s, d)][1] for s in CONFIG["design_set"]["SCR"] for d in delays])
    per_d = {d: min(res[(s, d)][1] for s in CONFIG["design_set"]["SCR"]) for d in delays}
    return dict(J_rob=float(z.min()), J_mean=float(z.mean()), n_stable=int(sum(res[k][0] < 0 for k in res)), n_cases=len(res), **{f"J_{d}us": v for d, v in per_d.items()})


def inner_grid():
    G = CONFIG["inner_grid"]; designs = [dict(fc_cl=a, fz_cl=b, fn_pll=c, z_pll=d) for a, b, c, d in itertools.product(G["fc_cl"], G["fz_cl"], G["fn_pll"], G["z_pll"])]
    if ORIG not in designs: designs.append(dict(ORIG))
    D = CONFIG["design_set"]["delay_us"]
    with Pool(2) as pool: res = pool.map(evaluate, [(d, 0.0, 0.0, 38.0, "nom", False, D) for d in designs], chunksize=4)
    rows = [dict(**d, **summarise(r, D)) for d, r in zip(designs, res)]
    with open(RESK + "K3_inner_grid.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    return rows, dict(zip([json.dumps(d, sort_keys=True) for d in designs], res))


def pick(rows, key, filt=lambda r: True):
    rr = [r for r in rows if filt(r)]; return max(rr, key=lambda r: (round(r[key], 9), r["J_mean"]))


def dsg(r): return {k: r[k] for k in ("fc_cl", "fz_cl", "fn_pll", "z_pll")}


def main():
    t0 = time.time(); json.dump(CONFIG, open(RESK + "K3_config.json", "w"), indent=1)
    rows, _ = inner_grid()
    D = CONFIG["design_set"]["delay_us"]
    orig = [r for r in rows if dsg(r) == ORIG][0]
    sel = dict(ORIG=dict(design=ORIG, **{k: orig[k] for k in orig if k.startswith("J") or k.startswith("n_")}))
    R = pick(rows, "J_rob"); sel["R"] = dict(design=dsg(R), **{k: R[k] for k in R if k.startswith("J") or k.startswith("n_")})
    pi = pick(rows, "J_rob", lambda r: r["fn_pll"] == 35 and r["z_pll"] == 0.5); sel["family_PI"] = dict(design=dsg(pi), J_rob=pi["J_rob"], n_stable=pi["n_stable"])
    pl = pick(rows, "J_rob", lambda r: r["fc_cl"] == 200 and r["fz_cl"] == 20); sel["family_PLL"] = dict(design=dsg(pl), J_rob=pl["J_rob"], n_stable=pl["n_stable"])
    for d in D:
        p = pick(rows, f"J_{d}us"); sel[f"P_{d}"] = dict(design=dsg(p), J_d=p[f"J_{d}us"], J_rob=p["J_rob"])
    sel["n_designs_with_J_rob_positive"] = sum(r["J_rob"] > 0 for r in rows); sel["n_designs"] = len(rows)
    # compensation variants on ORIG and R
    comp = []
    for name in ("ORIG", "R"):
        for rot_mode in ("nom", "uncomp"):
            for pred in (False, True):
                r = evaluate((sel[name]["design"], 0.0, 0.0, 38.0, rot_mode, pred, D)); comp.append(dict(inner=name, rot=rot_mode, pred=pred, **summarise(r, D)))
    with open(RESK + "K3_comp_variants.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(comp[0])); w.writeheader(); w.writerows(comp)
    # SSDC incremental value
    S = CONFIG["ssdc"]["grid"]; ssdc_sel = {}
    for name in CONFIG["ssdc"]["inners"]:
        dsn = sel[name]["design"]; delays = [300] if name == "P_300" else D
        pts = [(K, phi, fll) for fll in S["lead_lag_centre_Hz"] for K in S["K"] for phi in S["phi_deg"]]
        with Pool(2) as pool: res = pool.map(evaluate, [(dsn, K, phi, fll, "nom", False, delays) for K, phi, fll in pts], chunksize=8)
        rr = [dict(K=K, phi=phi, fll=fll, **summarise(r, delays)) for (K, phi, fll), r in zip(pts, res)]
        with open(RESK + f"K3_ssdc_grid_{name}.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rr[0])); w.writeheader(); w.writerows(rr)
        base = summarise(evaluate((dsn, 0.0, 0.0, 38.0, "nom", False, delays)), delays)
        best = max(rr, key=lambda r: (round(r["J_rob"], 9), r["J_mean"]))
        ssdc_sel[name] = dict(inner=dsn, delays=delays, no_ssdc=base, best_ssdc=best, delta_J_rob=best["J_rob"] - base["J_rob"],
                              n_points=len(rr), n_points_improving=sum(r["J_rob"] > base["J_rob"] + 1e-6 for r in rr),
                              best_on_grid_edge=bool(best["K"] in (S["K"][0], S["K"][-1]) or best["phi"] in (S["phi_deg"][0], S["phi_deg"][-1])))
    sel["ssdc"] = ssdc_sel; sel["wall_s"] = time.time() - t0
    json.dump(sel, open(RESK + "K3_selection.json", "w"), indent=1, default=float)
    print(json.dumps(sel, indent=1, default=float))


if __name__ == "__main__":
    main()

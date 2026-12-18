"""
J4d — POST-HOC diagnostic re-design of the fixed SSDC on the physical model M4 (labelled POST-HOC: performed after observing that every J2
design fails on M4).  Purpose: decide whether the J2 failure on M4 is a tuning artefact (a better fixed (K, phi) exists for M4) or structural.
Same SSDC structure; same J2 design set (SCR {1.25,1.4,1.6,2.0,2.5,3.0} x wn {0.85,1,1.15} x X/R {5,10,20} x alpha_c {0.75,1,1.25} x Td {0.5,1,2} ms).
Grid: K in {0.1..3.0 step 0.1}, phi in {-60..60 step 5} (coarse only; NOT a proof of global (in)feasibility).
Selections (both POST-HOC):
  R_stab : argmin over the grid of the worst-case max Re over the design set (most robustly stable fixed design)
  R_A2   : J2 A2 rule transplanted to M4 with the PLL-band criterion only (zeta_all >= 0.40 is unattainable on M4 because modes at
           ~160-200 Hz have zeta < 0.40 without any SSDC): maximise the nominal worst-node zeta_low subject to: the design-set cases that are
           stable WITHOUT SSDC remain stable (no-harm constraint).
Out-of-sample check on the J2 evaluation set (4,860 cases, M4) vs no SSDC and the J2 designs.
    python3 -I src/J4_redesign_M4.py -> results/J/J4_redesign_M4.json, J4_redesign_M4_grid.csv
"""
import os, sys, json, csv, time
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
from J4_model import ext_plant
from J_common import controller, cl_parts, damping_metrics, ZP_MIN
import J4_controllers as JC

RESJ = JC.RESJ
CFG = json.load(open(RESJ + "J2_config.json")); DS = CFG["design_set"]; EV = CFG["evaluation_set"]
KG = np.round(np.arange(0.1, 3.0001, 0.1), 3); PG = np.arange(-60.0, 60.01, 5.0)


def cases(S):
    return [(scr, wn, xr, ac, Td) for scr in S["SCR"] for wn in S["wn_mult"] for xr in S["XR"] for ac in S["alpha_c_mult"] for Td in S["Td_ms"]]


def eval_theta(K, phi, cs):
    out = []
    for (scr, wn, xr, ac, Td) in cs:
        pl, _ = ext_plant(scr, wn, xr, ac, "M4")
        if K == 0: lam = np.linalg.eigvals(pl[0])
        else:
            A0, E, _ = cl_parts(pl, controller(phi, Td=Td * 1e-3)); lam = np.linalg.eigvals(A0 + K * E)
        out.append(damping_metrics(lam))
    return out


DCASES = cases(DS)
NOM = [i for i, c in enumerate(DCASES) if c[1] == 1.0 and c[2] == 10.0 and c[3] == 1.0 and c[4] == 1.0]


def task(th):
    K, phi = th; m = eval_theta(K, phi, DCASES)
    return dict(K=K, phi=phi, worst_max_re=max(d["max_re"] for d in m), n_stable=sum(d["max_re"] < 0 for d in m),
                stable_mask=[bool(d["max_re"] < 0) for d in m], nom_zlow_min=min(m[i]["zeta_low_min"] for i in NOM),
                nom_zall_min=min(m[i]["zeta_all_min"] for i in NOM), nom_stable_nodes=sum(m[i]["max_re"] < 0 for i in NOM))


def main():
    t0 = time.time(); ref = task((0.0, 0.0)); grid = [(float(K), float(p)) for K in KG for p in PG]
    with Pool(2) as pool: res = pool.map(task, grid, chunksize=8)
    base = np.array(ref["stable_mask"])
    for r in res: r["no_harm"] = bool(np.all(np.array(r["stable_mask"])[base])); r["n_newly_stabilised"] = int(np.sum(np.array(r["stable_mask"]) & ~base))
    with open(RESJ + "J4_redesign_M4_grid.csv", "w", newline="") as f:
        keys = [k for k in res[0] if k != "stable_mask"]; w = csv.DictWriter(f, fieldnames=keys); w.writeheader()
        for r in res: w.writerow({k: r[k] for k in keys})
    Rst = min(res, key=lambda r: r["worst_max_re"])
    feas = [r for r in res if r["no_harm"]]
    RA2 = max(feas, key=lambda r: r["nom_zlow_min"]) if feas else None
    # out-of-sample on M4
    ecs = cases(EV); sel = {"none": (0.0, 0.0), "R_stab_POSTHOC": (Rst["K"], Rst["phi"])}
    if RA2: sel["R_A2_M4_POSTHOC"] = (RA2["K"], RA2["phi"])
    for c in ("J2A_robust_fixed", "J2A2_fixed_POSTHOC"): sel[c] = JC.FIXED[c]
    oos = {}
    for name, (K, phi) in sel.items():
        m = eval_theta(K, phi, ecs)
        oos[name] = dict(K=K, phi=phi, n=len(m), n_stable=int(sum(d["max_re"] < 0 for d in m)),
                         n_stable_and_zlow=int(sum(d["max_re"] < 0 and d["zeta_low_min"] >= ZP_MIN for d in m)),
                         n_full_spec=int(sum(d["margin"] >= 0 and d["max_re"] <= -1 for d in m)),
                         stable_by_SCR={str(s): int(sum(d["max_re"] < 0 for d, c in zip(m, ecs) if c[0] == s)) for s in EV["SCR"]})
    strip = lambda r: {k: v for k, v in r.items() if k != "stable_mask"}
    out = dict(design_set_cases=len(DCASES), grid_points=len(grid), no_ssdc=strip(ref), R_stab=strip(Rst), R_A2=(strip(RA2) if RA2 else None),
               n_no_harm=len(feas), n_robustly_stable_on_design_set=sum(r["worst_max_re"] < 0 for r in res),
               out_of_sample_M4=oos, wall_s=time.time() - t0, labels="ALL SELECTIONS POST-HOC (after observing J2 designs fail on M4)")
    json.dump(out, open(RESJ + "J4_redesign_M4.json", "w"), indent=1, default=float)
    print(json.dumps({k: v for k, v in out.items() if k != "out_of_sample_M4"}, indent=1, default=float))
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "stable_by_SCR"} for k, v in oos.items()}, indent=1))


if __name__ == "__main__":
    main()

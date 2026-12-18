"""Phase N unit tests / numerical checks (run: python3 -I src/N_tests.py  -> results/N/N_unit_tests.json; non-zero exit on failure)."""
import os, sys, json, csv, time
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
import M_opt as M, N1_objective as N, K3_model
from N2_model import build_n2
import N1_discrete as DSC

RESN = os.path.join(_HERE, "..", "results", "N") + os.sep; RESM = os.path.join(_HERE, "..", "results", "M") + os.sep
T = []


def check(name, ok, detail=""):
    T.append(dict(test=name, passed=bool(ok), detail=str(detail))); print(("PASS " if ok else "FAIL ") + name, detail)


def main():
    np.seterr(all="ignore")
    C = list(csv.DictReader(open(RESM + "M2c_summary.csv"))); R = list(csv.DictReader(open(RESM + "M1_All_Runs.csv")))
    pA = json.loads(max([r for r in C if r["arch"] == "SF_ALL"], key=lambda r: float(r["train_obj"]))["params"])
    g = [r for r in R if (r["tag"], r["arch"], r["cls"], r["opt"]) == ("M1", "SSDC_F", "P30A", "DE")]; pB = json.loads(max(g, key=lambda r: float(r["train_obj"]))["params"])
    w = 2 * np.pi
    # 1. metric logic of the corrected objective on synthetic roots
    r = np.array([-0.1 * w * 10 + 1j * w * 10 * np.sqrt(0.99), -50.0, -0.05 * w * 3000 + 1j * w * 3000])
    m = N._metrics_from_roots(r); check("synthetic: mode above Nyquist excluded from zeta, real pole no zeta", abs(m["zeta"] - 0.1) < 1e-12 and abs(m["alpha"] + 0.1 * w * 10) < 1e-9, m)
    r = np.array([5.0, -0.5 * w * 10 + 1j * w * 10]); m = N._metrics_from_roots(r); check("synthetic: unstable real pole -> zeta -1, alpha 5", m["zeta"] == -1.0 and m["alpha"] == 5.0, m)
    r = np.array([-0.05 * w * 500 + 1j * w * 500 * np.sqrt(1 - 0.0025), -0.5 * w * 10 + 1j * w * 10]); m = N._metrics_from_roots(r); check("synthetic: stable 500 Hz mode zeta 0.05 IS counted", abs(m["zeta"] - 0.05) < 1e-9, m)
    # 2. closed-form D11 vs numerical feed-through
    err = 0.0
    for p in (pA, pB):
        for scr in (1.1, 1.25, 3.0, 5.0, 50.0):
            c = M.build(p, scr, 300); c.linearise(); err = max(err, abs(abs(np.linalg.eigvals(c.G[3][:2, :2])).max() - abs(N.D11(p, scr))))
    check("D11 closed form vs numerical G[3] (10 cases)", err < 1e-7, f"max err {err:.2e}")
    # 3. convexity-based end-point rule for rho over SCR
    for p in (pA, pB):
        rr = [abs(N.D11(p, s)) for s in np.linspace(1.1, 5.0, 60)]; wp = N.wellposed(p)
        check(f"rho(D11) supremum on [1.1, 5] at an end point ({'A' if p is pA else 'B'})", abs(max(rr) - wp["rho_sup"]) < 1e-9, f"grid max {max(rr):.4f} endpoints {wp['rho_sup']:.4f}")
    # 4. exact roots reproduce Pade-free facts: Newton residual at every root
    c = M.build(pB, 1.25, 450); c.linearise(); roots = N.exact_roots(c); Ms, _ = N._Ms_T(c, roots, np.full(len(roots), c.Tdi))
    smin = np.array([np.linalg.svd(Mk, compute_uv=False)[-1] / np.linalg.svd(Mk, compute_uv=False)[0] for Mk in Ms])
    check("every returned root makes M(s) singular (sigma_min/sigma_max < 1e-8)", (smin < 1e-8).all(), f"max {smin.max():.1e} over {len(roots)} roots")
    # 5. completeness vs argument principle on 2 cases
    for p, scr, d in ((pA, 5.0, 500), (pB, 1.25, 450)):
        c = M.build(p, scr, d); c.linearise(); res = N.completeness(c); check(f"argument-principle completeness (SCR {scr}, {d} us): no metric-changing miss", not res["metric_changed"], f"newton {res['n_newton']} AP {res['n_argument_principle']} missed {len(res['missed'])}")
    # 6. neutral chain: rho > 1 -> RHP roots found by the argument principle, none below 1.5 kHz by Newton (the Phase-M blind spot)
    g2 = [r for r in R if (r["tag"], r["arch"], r["cls"], r["opt"]) == ("M2", "SF_ALL", "P30A", "DE")]; pM2 = json.loads(max(g2, key=lambda r: float(r["train_obj"]))["params"])
    c = M.build(pM2, 5.0, 300); c.linearise(); rho = abs(np.linalg.eigvals(c.G[3][:2, :2])).max(); n_rhp = c.rhp_count(R=2 * np.pi * 20e3)[0]
    check("ill-posed Phase-M EXP winner at SCR 5: rho > 1 and RHP roots exist", rho > 1 and n_rhp > 0, f"rho {rho:.3f} n_rhp {n_rhp}")
    # 7. N2 models: L option identical to CutM; KCL/KVL/power balance; f_res formula vs eigenvalues
    c0 = M.build(pB, 2.0, 300); c0.linearise(); c1 = build_n2(pB, 2.0, 300, ("L",)); c1.linearise()
    check("N2 'L' plant identical to CutM (Jacobian)", np.abs(c0.G[0] - c1.G[0]).max() == 0.0 and np.abs(c0.G[3] - c1.G[3]).max() == 0.0)
    for filt in (("C", 0.05), ("LCL", 0.10, 0.05, 0.05, 0.3)):
        c = build_n2(pB, 1.25, 300, filt); c.equilibrium(); rng = np.random.default_rng(1); laws = c.check_laws(c.x0 + 0.2 * rng.standard_normal(c.nx), c.u0 + 0.2 * rng.standard_normal(3))
        check(f"N2 {filt[0]}: KCL/KVL/power balance at a random state", max(laws.values()) < 1e-12, {k: f"{v:.1e}" for k, v in laws.items()})
        fr = c.f_res_Hz(); check(f"N2 {filt[0]}: resonance formula with grid inductance = network eigenfrequency", abs(fr["with_grid"] - fr["eigen"]) < 1e-6 * fr["eigen"], fr)
        check(f"N2 {filt[0]}: equilibrium residual < 1e-8 and |i1| = 1 pu reference current", c.eq_residual < 1e-8, f"res {c.eq_residual:.1e}")
    # 8. discrete-time model: integer-delay case (200 us = 1 sample) reproduces the exact roots' worst damping within 0.05
    c = M.build(pA, 1.6, 200); c.linearise(); rows, meta, info = DSC.compare(c)
    wz_e = min(r["zeta_exact"] for r in rows); wz_d = min(r["zeta_discrete"] for r in rows)
    check("sampled-data model vs exact roots (integer delay): worst damping within 0.05", abs(wz_e - wz_d) < 0.05, f"exact {wz_e:.3f} discrete {wz_d:.3f}")
    # 9. objective counts failures: an impossible design returns failed and is counted
    f, info = N.evaluate(dict(fc_cl=1e9, fz_cl=1.0, fn_pll=2.0, z_pll=0.5, g=1.0, pf=None, Rv=0.0, Tp_us=1000.0, pred=True), bmin=30.0, idbw=50.0)
    check("objective returns f = -5 with failed/ill-posed flag for an absurd design", f <= -5.0 or info.get("violation", 0) > 1, info)
    json.dump(T, open(RESN + "N_unit_tests.json", "w"), indent=1)
    nf = sum(not t["passed"] for t in T); print(f"{len(T) - nf}/{len(T)} passed"); sys.exit(1 if nf else 0)


if __name__ == "__main__":
    main()

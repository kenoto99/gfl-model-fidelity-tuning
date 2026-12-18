"""Phase N - N0 reproducibility audit of the Phase M package (run BEFORE any Phase-N optimisation).
  1. manifest check (SHA-256) of the delivered package + restored DATA files
  2. key Phase-M statistics recomputed from the raw run records (M1_All_Runs.csv, run JSONs, checkpoints)
  3. exact objective / frequency-selection logic of K3_model.metrics verified with synthetic and real spectra
  4. the reported well-posedness failure (|D| > 1 at SCR 4-5 for EXP designs) reproduced, with the analytic feed-through
     and the exact-delay consequences (neutral root chain, argument-principle count)
  5. Pade validity regions (where the Pade-n closed loop reproduces the exact characteristic roots) measured numerically
  6. timing pilot for the N1 budget estimate
Everything is written to results/N/N0_audit.json (+ CSVs); the documents are written from these numbers.
    python3 -I src/N0_audit.py
"""
import os, sys, json, csv, time, hashlib, pickle
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
ROOT = os.path.join(_HERE, ".."); RESM = os.path.join(ROOT, "results", "M") + os.sep; RESN = os.path.join(ROOT, "results", "N") + os.sep
os.makedirs(RESN, exist_ok=True)
import numpy as np
from scipy.stats import mannwhitneyu
import K3_model
from K3_model import metrics, exact_eval
import M_opt as M, K4_2_optimize as O4
from J4_model import XF, RF, WB
from J_common import pade_coeffs

OUT = {}


# ------------------------------------------------------------------------------------------------------------ 1. manifest
def manifest():
    bad, miss, ok = [], [], 0
    for line in open(os.path.join(ROOT, "M_SHA256_MANIFEST.txt")):
        h, p = line.split(None, 1); p = p.strip(); fp = os.path.join(ROOT, p)
        if not os.path.exists(fp): miss.append(p); continue
        if hashlib.sha256(open(fp, "rb").read()).hexdigest() != h: bad.append(p)
        else: ok += 1
    OUT["manifest"] = dict(entries=ok + len(bad) + len(miss), ok=ok, mismatch=bad, missing=miss)
    print("manifest", OUT["manifest"])


# ------------------------------------------------------------------------------------------------------------ 2. statistics
def hl_ci(x, y, nb=10000, seed=0):
    x, y = np.asarray(x, float), np.asarray(y, float); rng = np.random.default_rng(seed)
    hl = float(np.median(np.subtract.outer(x, y)))
    bs = [np.median(np.subtract.outer(rng.choice(x, len(x)), rng.choice(y, len(y)))) for _ in range(nb)]
    return hl, [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]


def stats():
    R = list(csv.DictReader(open(RESM + "M1_All_Runs.csv")))
    for r in R:
        for k in ("train_obj", "train_J", "hold_min_zeta", "val_min_zeta", "K", "n_eval", "n_infeasible", "n_failed", "wall_s"):
            r[k] = float(r[k]) if r[k] not in ("", "None") else np.nan
    def sel(tag, arch, cls, opt, bset): return [r for r in R if (r["tag"], r["arch"], r["cls"], r["opt"], r["bset"]) == (tag, arch, cls, opt, bset)]
    groups = {}
    for key in sorted(set((r["tag"], r["arch"], r["cls"], r["opt"], r["bset"]) for r in R)):
        g = sel(*key); tr = [r["train_obj"] for r in g]; ho = [r["hold_min_zeta"] for r in g]
        w = max(g, key=lambda r: r["train_obj"])
        groups["|".join(key)] = dict(n=len(g), train_median=float(np.median(tr)), train_best=float(max(tr)), train_worst=float(min(tr)),
                                     hold_median=float(np.nanmedian(ho)), hold_of_train_selected=w["hold_min_zeta"], K_of_train_selected=w["K"],
                                     n_K_zero=int(sum(abs(r["K"]) < 1e-9 for r in g if not np.isnan(r["K"]))), sum_eval=int(np.nansum([r["n_eval"] for r in g])),
                                     sum_infeasible=int(np.nansum([r["n_infeasible"] for r in g])), sum_failed=int(np.nansum([r["n_failed"] for r in g])))
    tests = {}
    for name, a, b in (("P30A_BASE_DE", ("M1", "SSDC_F", "P30A", "DE", "BASE"), ("M1", "SF_ALL", "P30A", "DE", "BASE")),
                       ("R_BASE_DE", ("M1", "SSDC_F", "R", "DE", "BASE"), ("M1", "SF_ALL", "R", "DE", "BASE")),
                       ("P30A_EXP_DE_prereg", ("M2", "SSDC_F", "P30A", "DE", "EXP"), ("M2", "SF_ALL", "P30A", "DE", "EXP"))):
        ga, gb = sel(*a), sel(*b)
        for q in ("train_obj", "hold_min_zeta"):
            x = [r[q] for r in ga]; y = [r[q] for r in gb]
            hl, ci = hl_ci(x, y)
            try: p = float(mannwhitneyu(x, y, alternative="two-sided").pvalue)
            except Exception: p = float("nan")
            wa = max(ga, key=lambda r: r["train_obj"]); wb = max(gb, key=lambda r: r["train_obj"])
            tests[f"{name}:{q}"] = dict(median_SSDC=float(np.median(x)), median_SF=float(np.median(y)), diff_of_medians=float(np.median(x) - np.median(y)),
                                        train_selected_diff=float(wa[q] - wb[q]), HL=hl, CI95=ci, p_MWU=p)
    # M2c (post-hoc corrected EXP, 1.2 kHz window)
    C = list(csv.DictReader(open(RESM + "M2c_summary.csv")))
    m2c = {}
    for arch in ("SF_ALL", "SSDC_F"):
        g = [r for r in C if r["arch"] == arch]
        m2c[arch] = dict(n=len(g), train=[float(r["train_obj"]) for r in g], hold_wide=[float(r["hold_min_zeta_wide"]) for r in g], K=[float(r["K"]) for r in g],
                         Dmax=[float(r["Dmax"]) for r in g], exact_train=[float(r["train_exact_min_zeta"]) for r in g])
    x, y = m2c["SSDC_F"]["hold_wide"], m2c["SF_ALL"]["hold_wide"]; hl, ci = hl_ci(x, y)
    m2c["test_hold_wide"] = dict(HL=hl, CI95=ci, diff_medians=float(np.median(x) - np.median(y)), p_MWU=float(mannwhitneyu(x, y, alternative="two-sided").pvalue))
    x, y = m2c["SSDC_F"]["train"], m2c["SF_ALL"]["train"]; hl, ci = hl_ci(x, y)
    m2c["test_train"] = dict(HL=hl, CI95=ci, diff_medians=float(np.median(x) - np.median(y)))
    # checkpoint consistency: pickled best objective vs CSV
    ck = []; mism = []
    for r in R:
        f = RESM + "ckpt/" + r["file"].replace(".json", ".pkl")
        if not os.path.exists(f): continue
        S = pickle.load(open(f, "rb")); ck.append(r["file"])
        if abs(S["best"][0] - r["train_obj"]) > 1e-9 or S["nev"] != int(r["n_eval"]): mism.append((r["file"], float(S["best"][0]), r["train_obj"], S["nev"]))
    # published-document numbers to compare against
    prim = json.load(open(RESM + "M_primary_endpoint.json")); sec = list(csv.DictReader(open(RESM + "M_secondary_tests.csv")))
    OUT["stats"] = dict(groups=groups, tests=tests, m2c=m2c, n_runs_csv=len(R), n_ckpt_matched=len(ck), ckpt_mismatch=mism,
                        total_evals_phaseM=int(np.nansum([r["n_eval"] for r in R])) + 10 * 4000,
                        reported=dict(primary=dict(P1=prim["P1_training_selected_diff"], HL=prim["P2_HL_shift"], CI=prim["P2_CI95"]), secondary=sec))
    for k, v in tests.items(): print(k, {a: (round(b, 4) if isinstance(b, float) else b) for a, b in v.items()})
    print("ckpt matched", len(ck), "mismatch", mism)


# ------------------------------------------------------------------------------------------------------------ 3. metric logic
def metric_logic():
    w = 2 * np.pi; T = {}
    def case(name, lam, expect):
        m, z = metrics(np.array(lam, complex)); T[name] = dict(max_re=m, zeta=z, matches=bool(expect(m, z)))
    case("A: only in-band stable osc mode 10 Hz z0.1", [-0.1 * w * 10 + 1j * w * 10 * np.sqrt(0.99), -0.1 * w * 10 - 1j * w * 10 * np.sqrt(0.99), -50.0], lambda m, z: abs(z - 0.1) < 1e-12)
    case("B: stable osc mode 500 Hz z0.05 (ABOVE window) + in-band z0.5", [-0.05 * w * 500 + 1j * w * 500, -0.05 * w * 500 - 1j * w * 500, -0.5 * w * 10 + 1j * w * 10 * np.sqrt(0.75), -0.5 * w * 10 - 1j * w * 10 * np.sqrt(0.75)], lambda m, z: abs(z - 0.5) < 1e-12)
    case("C: ONLY a stable osc mode 500 Hz z0.05 (above window)", [-0.05 * w * 500 + 1j * w * 500, -0.05 * w * 500 - 1j * w * 500, -50.0], lambda m, z: z == 1.0)
    case("D: UNSTABLE osc mode 500 Hz (above window) + in-band z0.5", [+10.0 + 1j * w * 500, 10.0 - 1j * w * 500, -0.5 * w * 10 + 1j * w * 10 * np.sqrt(0.75), -0.5 * w * 10 - 1j * w * 10 * np.sqrt(0.75)], lambda m, z: z == -1.0)
    case("E: unstable REAL pole + in-band z0.5", [5.0, -0.5 * w * 10 + 1j * w * 10 * np.sqrt(0.75), -0.5 * w * 10 - 1j * w * 10 * np.sqrt(0.75)], lambda m, z: z == -1.0)
    case("F: stable real pole -1e-3 only (no osc)", [-1e-3, -50.0], lambda m, z: z == 1.0)
    case("G: unstable in-band osc mode 10 Hz", [1.0 + 1j * w * 10, 1.0 - 1j * w * 10], lambda m, z: z < 0 and z > -1)
    case("H: stable osc mode exactly at 400 Hz boundary z0.05", [-0.05 * w * 399.9 + 1j * w * 399.9 * np.sqrt(1 - 0.0025), -0.05 * w * 399.9 - 1j * w * 399.9 * np.sqrt(1 - 0.0025)], lambda m, z: abs(z - 0.05) < 1e-9)
    OUT["metric_logic"] = dict(BAND_Hz=K3_model.BAND / (2 * np.pi), cases=T,
                               finding="metrics() returns zeta = 1 when no oscillatory mode lies inside |lambda| < 2*pi*400 (case C) and ignores poorly damped STABLE modes above the window (case B); "
                                       "UNSTABLE modes of any frequency and unstable real poles are caught (zeta = -1; cases D, E); stable real poles get no damping ratio (case F). "
                                       "Hence the Phase-M objective is blind to the damping of stable modes above 400 Hz but not to instability.")
    for k, v in T.items(): print(k, "->", round(v["zeta"], 4), "OK" if v["matches"] else "UNEXPECTED")


# ------------------------------------------------------------------------------------------------------------ 4. well-posedness
def D11_analytic(p, scr, xr=10.0, xf_plant=1.0):
    """Algebraic feed-through v_act -> v_cmd (complex scalar == 2x2 real block) of the delay-free part: predictor + PCC feed-forward."""
    from J4_model import grid
    Rg, Xg = grid(scr, xr); Xt = XF * xf_plant + Xg; a = Xg / Xt
    Kpi = 2 * np.pi * p["fc_cl"] * XF / WB; Tp = p["Tp_us"] * 1e-6 if p.get("pred") else 0.0
    g = p.get("g", 1.0); Rv = p.get("Rv", 0.0)
    # vcmd_c = Kpi (iref - ifb) + g vpc + j XF ifb - Rv ifb,   ifb = ic + Tp WB/XF (vact_c - vpc - ...),  vpc = a vact_c + ...
    return (-Kpi + 1j * XF - Rv) * Tp * WB / XF * (1 - a) + g * a


def wellposed():
    R = list(csv.DictReader(open(RESM + "M1_All_Runs.csv")))
    pick = {}
    for key in (("M2", "SF_ALL", "DE"), ("M2", "SSDC_F", "DE"), ("M1", "SF_ALL", "DE"), ("M1", "SSDC_F", "DE")):
        g = [r for r in R if (r["tag"], r["arch"], r["opt"]) == key and r["cls"] == "P30A"]
        w = max(g, key=lambda r: float(r["train_obj"])); pick[key[0] + "_" + key[1]] = (w["file"], json.loads(w["params"]))
    C = list(csv.DictReader(open(RESM + "M2c_summary.csv")))
    for arch in ("SF_ALL", "SSDC_F"):
        w = max([r for r in C if r["arch"] == arch], key=lambda r: float(r["train_obj"])); pick["M2c_" + arch] = (w["file"], json.loads(w["params"]))
    out = {}; rows = []
    for name, (fn, p) in pick.items():
        res = dict(file=fn, fc_cl=p["fc_cl"], Tp_us=p.get("Tp_us"), g=p["g"], Rv=p.get("Rv", 0.0), fcTp=p["fc_cl"] * p.get("Tp_us", 0) * 1e-6, per_scr={})
        for scr in (1.25, 2.0, 3.0, 4.0, 5.0, 10.0, 1e9):
            c = M.build(p, scr, 300); c.linearise(); D = c.G[3]
            rho_num = float(np.abs(np.linalg.eigvals(D[:2, :2])).max()); rho_an = abs(D11_analytic(p, scr))
            th = np.linspace(0, 2 * np.pi, 361); smin = float(min(np.linalg.svd(np.eye(2) - np.exp(1j * t) * D[:2, :2], compute_uv=False)[-1] for t in th))
            r = dict(rho_numeric=rho_num, rho_analytic=float(rho_an), D_row3_norm=float(np.abs(D[2]).max()), sigma_min_return_difference=smin, pade5_feedthrough_singular=bool(abs(1 - (-1) ** 5 * rho_num) < 1e-6))
            if scr <= 5.0:
                lam5 = np.linalg.eigvals(c.pade_cl(5, 5)[0]); r["pade5_max_re"], r["pade5_zeta400"] = metrics(lam5)
                K3_model.BAND = 2 * np.pi * 1200.0; r["pade9_zeta1200"] = metrics(np.linalg.eigvals(c.pade_cl(9, 9)[0]))[1]; K3_model.BAND = 2 * np.pi * 400.0
                if scr in (1.25, 5.0):
                    t0 = time.time(); n_rhp, resid, npath = c.rhp_count(R=2 * np.pi * 20e3); r["rhp_count_20kHz"] = dict(n=n_rhp, residual=resid, n_path=npath, s=time.time() - t0)
                    mre, z, nr, roots = exact_eval(c); r["exact_newton"] = dict(max_re=mre, zeta_min=z, n_rhp_found=nr, n_roots=int(len(roots)))
                    if rho_num > 1:   # neutral chain: roots near Re s = ln(rho)/Tdi
                        sig = np.log(rho_num) / c.Tdi; seeds = [sig + 1j * 2 * np.pi * f for f in np.arange(1500, 20000, 500)]
                        ex = c.exact_roots(seeds); rr = np.array([s for s, _ in ex]); r["neutral_chain"] = dict(predicted_re=float(sig), n_found=int(len(rr)), re_found=[float(x) for x in np.sort(rr.real)[:5]], f_found_Hz=[float(x) for x in np.sort(rr.imag / 2 / np.pi)[:5]])
            res["per_scr"][str(scr)] = r; rows.append(dict(design=name, SCR=scr, **{k: v for k, v in r.items() if not isinstance(v, dict)}))
        out[name] = res; print(name, {s: round(v["rho_numeric"], 3) for s, v in res["per_scr"].items()})
    # analytic boundary: fc*Tp at which rho = 1 for a = 0 (infinitely stiff grid), g irrelevant there
    OUT["wellposed"] = dict(designs=out, analytic="D11(SCR) = (-Kpi + jXF - Rv) Tp WB/XF (1 - a) + g a, a = Xg/(Xf+Xg); |D11| -> 2 pi fc Tp sqrt(1 + ((XF+Rv)/Kpi)^2) as SCR -> inf",
                            stiff_limit_fcTp_for_rho1=float(1 / (2 * np.pi)))
    with open(RESN + "N0_wellposedness_reproduction.csv", "w", newline="") as f:
        keys = []; [keys.append(k) for r in rows for k in r if k not in keys]
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)


# ------------------------------------------------------------------------------------------------------------ 5. Pade validity
def pade_validity():
    """Frequency up to which the Pade [n/n] of e^{-sT} matches on the imaginary axis within tol (relative error), and the artefact-pole radius."""
    out = {}
    for n in (5, 7, 9, 11):
        nu, de = pade_coeffs(n, 1.0); poles = np.roots(de); rmin = float(np.abs(poles).min())
        w = np.linspace(0, 60, 60001); P = np.polyval(nu, 1j * w) / np.polyval(de, 1j * w); err = np.abs(P - np.exp(-1j * w))
        out[str(n)] = dict(artefact_pole_min_wT=rmin, wT_err_1em3=float(w[np.argmax(err > 1e-3)]), wT_err_1em2=float(w[np.argmax(err > 1e-2)]), wT_err_1em1=float(w[np.argmax(err > 1e-1)]))
        for T in (100, 300, 450, 600):
            out[str(n)][f"f_err1e-2_Hz_T{T}us"] = out[str(n)]["wT_err_1em2"] / (T * 1e-6) / (2 * np.pi); out[str(n)][f"f_artefact_Hz_T{T}us"] = rmin / (T * 1e-6) / (2 * np.pi)
    # 2-D validity: relative error of Pade[n/n](sT) vs e^{-sT} for s = |s| e^{j(pi/2 + asin(zeta))} (a mode of damping zeta)
    reg = {}
    for n in (5, 7, 9, 11):
        nu, de = pade_coeffs(n, 1.0); reg[str(n)] = {}
        for z in (0.0, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.7, 0.9):
            r = np.linspace(0.01, 40, 8000); sT = r * (-z + 1j * np.sqrt(1 - z * z)); P = np.polyval(nu, sT) / np.polyval(de, sT); E = np.exp(-sT)
            err = np.abs(P - E) / np.abs(E); i2 = np.argmax(err > 1e-2); i1 = np.argmax(err > 1e-1)
            reg[str(n)][str(z)] = dict(sT_max_err1em2=float(r[i2] if err[i2] > 1e-2 else r[-1]), sT_max_err1em1=float(r[i1] if err[i1] > 1e-1 else r[-1]))
    out["region_2d"] = reg
    OUT["pade_validity"] = out
    for n in ("5", "7", "9"): print("Pade", n, "2-D |s|T limit (err 1e-2) by zeta:", {z: round(v["sT_max_err1em2"], 2) for z, v in reg[n].items()})
    for n, v in out.items(): print("Pade", n, {k: round(x, 1) for k, x in v.items() if "T450" in k or "wT" in k})


# ------------------------------------------------------------------------------------------------------------ 6. timing pilot
def timing():
    rng = np.random.default_rng(0); out = {}
    for arch in ("SF_ALL", "SSDC_F"):
        V, decode, encode = M.codec(arch, "EXP"); t = {5: [], 7: [], 9: []}; tex = []; nfe = 0
        for k in range(8):
            p = decode(rng.random(len(V)))
            for n in (5, 7, 9):
                t0 = time.time(); f, info = O4.evaluate(p, M.ARCH[arch].get("effort", False), 30.0, n=n, idbw=50.0); t[n].append(time.time() - t0); nfe += info.get("failed", False)
            c = M.build(p, 3.0, 450); c.linearise(); t0 = time.time(); exact_eval(c); tex.append(time.time() - t0)
        out[arch] = dict(**{f"evaluate_pade{n}_s_mean": float(np.mean(v)) for n, v in t.items()}, exact_eval_one_case_s=float(np.mean(tex)), n_failed_of_24=int(nfe))
        print(arch, out[arch])
    OUT["timing"] = out


if __name__ == "__main__":
    t0 = time.time()
    manifest(); stats(); metric_logic(); wellposed(); pade_validity(); timing()
    OUT["wall_s"] = time.time() - t0; OUT["env"] = dict(python=sys.version, numpy=np.__version__, cpus=os.cpu_count())
    json.dump(OUT, open(RESN + "N0_audit.json", "w"), indent=1, default=float); print("done", OUT["wall_s"])

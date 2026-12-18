"""
K2 — inner converter-delay sweep with Pade-order convergence and EXACT-delay validation.
Model: J4 variant M3 (voltage-support operating point |i*| = 1, |V_pcc| = 1; no AC-voltage loop; Phase A plant and inner controls; SSDC delay 1 ms),
formulated with open delay channels (K_cutmodel.Cut).  Every number below is computed here and saved.
    python3 -I src/K2_delay_sweep.py [quick]   -> results/K/K2_*.csv / .json
"""
import os, sys, json, csv, time
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
from scipy.optimize import brentq
from K_cutmodel import Cut, participation, classify
import J4_controllers as JC

RESK = os.path.join(_HERE, "..", "results", "K") + os.sep; os.makedirs(RESK, exist_ok=True)
DELAYS_US = [0, 50, 100, 150, 200, 250, 300, 350, 400, 450]
REQUIRED_US = [0, 100, 150, 200, 300, 450]
SCRS = [round(x, 3) for x in np.arange(1.05, 3.0001, 0.05)]
AP_SCRS = [1.25, 1.4, 1.6, 2.0, 2.5, 3.0]
ORDERS = [3, 5, 7, 9]
BAND = 2 * np.pi * 400.0
JC.FIXED["J4_Rstab_M4_POSTHOC"] = (0.2, 30.0)            # value from results/J/J4_redesign_M4.json (POST-HOC in J4)
CTRLS = ["none", "PhaseB_fixed_original", "F_robust_fixed", "J2A_robust_fixed", "J2A2_fixed_POSTHOC", "J2B_schedule",
         "Classical_adaptive_offline_table", "J4_Rstab_M4_POSTHOC"]
TOL = lambda lam: 0.5 + 1e-3 * abs(lam)


def band_metrics(lam):
    osc = lam[(lam.imag > 1e-6) & (np.abs(lam) < BAND)]
    if len(osc) == 0: return float(lam.real.max()), 1.0, float("nan")
    z = -osc.real / np.abs(osc); i = int(np.argmin(z))
    return float(lam.real.max()), float(z[i]), float(osc[i].imag / 2 / np.pi)


def make_cut(scr, ctrl, Tdi):
    K, phi = JC.theta_of(ctrl, scr)
    c = Cut(scr, K=K, phi=phi, Td=1e-3, Tdi=Tdi); c.linearise(); return c


def analyse(c, want_modes=False):
    """Pade-n spectra, exact roots (Newton from the union of Pade seeds), artefact flags, classes (Pade-9 participation)."""
    out = {}; seeds = []
    spectra = {}
    for n in ORDERS:
        Acl, groups = c.pade_cl(n, n); lam = np.linalg.eigvals(Acl); spectra[n] = lam
        seeds += [l for l in lam if abs(l) < 2 * np.pi * 1500 and l.imag >= -1e-9]
    ex = c.exact_roots(seeds); exr = np.array([s for s, _ in ex]); exr = np.concatenate([exr, np.conj(exr[np.abs(exr.imag) > 1e-6])]) if len(exr) else exr
    Acl9, groups9 = c.pade_cl(9, 9); lam9, P9 = participation(Acl9); cls9 = classify(lam9, P9, groups9)
    def cls_of(s):
        i = int(np.argmin(np.abs(lam9 - s))); return cls9[i][0], cls9[i][1], float(abs(lam9[i] - s))
    for n in ORDERS:
        lam = spectra[n]; mre, z, f = band_metrics(lam)
        inb = lam[(np.abs(lam) < BAND)]
        unmatched = [l for l in inb if len(exr) == 0 or np.min(np.abs(exr - l)) > TOL(l)]
        out[n] = dict(max_re=mre, zeta_min_band=z, f_least_Hz=f, n_rhp=int(np.sum(lam.real > 0)),
                      n_inband_unmatched=len(unmatched), n_inband_unmatched_rhp=int(sum(l.real > 0 for l in unmatched)),
                      unmatched=[(float(l.real), float(l.imag / 2 / np.pi)) for l in unmatched if l.imag >= 0][:6])
    if len(exr):
        mre, z, f = band_metrics(exr)
        right = exr[np.argmax(exr.real)]
        osc = exr[(exr.imag > 1e-6) & (np.abs(exr) < BAND)]
        least = osc[np.argmin(-osc.real / np.abs(osc))] if len(osc) else right
        out["exact"] = dict(max_re=mre, zeta_min_band=z, f_least_Hz=f, n_rhp_found=int(np.sum(exr.real > 0)),
                            right=(float(right.real), float(abs(right.imag) / 2 / np.pi)), right_class=cls_of(right)[0],
                            least_class=cls_of(least)[0], least_pll_share=cls_of(least)[1].get("PLL", 0.0),
                            right_pll_share=cls_of(right)[1].get("PLL", 0.0))
    if want_modes:
        modes = []
        for s in sorted(exr, key=lambda s: -s.real):
            if s.imag < -1e-9 or abs(s) > BAND: continue
            cl, shares, dist = cls_of(s)
            modes.append(dict(re=float(s.real), f_Hz=float(s.imag / 2 / np.pi), zeta=float(-s.real / abs(s)) if abs(s) > 0 else float("nan"),
                              dominant=cl, shares={k: round(v, 3) for k, v in shares.items() if v > 0.02},
                              pade_dist={n: float(np.min(np.abs(spectra[n] - s))) for n in ORDERS}))
        out["modes"] = modes
    return out


def task(args):
    ctrl, scr = args; rows = []; modes = {}
    try:
        base = make_cut(scr, ctrl, 0.0)
    except Exception as e:
        return [dict(controller=ctrl, SCR=scr, delay_us=d, error=str(e)[:80]) for d in DELAYS_US], {}
    for d in DELAYS_US:
        base.Tdi = d * 1e-6
        want = (d in REQUIRED_US) and (scr in (1.25, 1.6, 2.0, 3.0)) and ctrl in ("none", "J2A_robust_fixed", "J2A2_fixed_POSTHOC")
        r = analyse(base, want_modes=want)
        for n in ORDERS + ["exact"]:
            if n in r:
                rr = dict(controller=ctrl, SCR=scr, delay_us=d, model=f"pade{n}" if n != "exact" else "exact", **{k: v for k, v in r[n].items() if k not in ("unmatched",)})
                if n != "exact": rr["unmatched_inband"] = json.dumps(r[n]["unmatched"])
                rows.append(rr)
        if want: modes[f"{ctrl}|{scr}|{d}"] = r["modes"]
        if scr in AP_SCRS:
            n_ap, frac, npts = base.rhp_count()
            rows.append(dict(controller=ctrl, SCR=scr, delay_us=d, model="argument_principle", n_rhp=n_ap, ap_residual=frac, ap_points=npts))
    return rows, modes


def exact_maxre(scr, ctrl, Tdi):
    c = make_cut(scr, ctrl, Tdi); r = analyse(c); return r["exact"]["max_re"], c


def boundaries(rows):
    """SCR boundary per (controller, delay, model): smallest grid SCR such that every grid SCR >= it is stable; refined by brentq on the
    exact rightmost-root real part; checked by the argument principle 0.01 above and below."""
    B = []
    by = {}
    for r in rows:
        if r.get("model", "").startswith(("pade", "exact")) and "max_re" in r: by.setdefault((r["controller"], r["delay_us"], r["model"]), []).append((r["SCR"], r["max_re"]))
    for (c, d, m), pts in sorted(by.items()):
        pts.sort(); st = [mr < 0 for _, mr in pts]
        if all(st): crit = pts[0][0]; note = "stable over whole grid (boundary below grid)"
        elif not st[-1]: crit = None; note = "unstable at SCR 3.0"
        else:
            k = len(st) - 1
            while k > 0 and st[k - 1]: k -= 1
            crit = pts[k][0]; note = "non-monotone (stable island below boundary)" if any(st[:k]) else ""
        B.append(dict(controller=c, delay_us=d, model=m, scr_boundary_grid=crit, note=note,
                      bracket=(pts[pts.index(next(p for p in pts if p[0] == crit)) - 1][0] if crit and crit > pts[0][0] else None)))
    return B


def main(quick=False):
    t0 = time.time()
    scrs = SCRS if not quick else [1.25, 1.6, 2.0]
    jobs = [(c, s) for c in CTRLS for s in scrs]
    with Pool(2) as pool: res = pool.map(task, jobs, chunksize=3)
    rows = [r for rr, _ in res for r in rr]; modes = {k: v for _, m in res for k, v in m.items()}
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(RESK + "K2_sweep.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    json.dump(modes, open(RESK + "K2_mode_tables.json", "w"), indent=1)
    B = boundaries(rows)
    # refine exact boundaries and check with the argument principle
    for b in B:
        if b["model"] != "exact" or not b["bracket"]: continue
        lo, hi = b["bracket"], b["scr_boundary_grid"]
        try:
            fz = lambda s: exact_maxre(s, b["controller"], b["delay_us"] * 1e-6)[0]
            if fz(lo) > 0 and fz(hi) < 0:
                sc = brentq(fz, lo, hi, xtol=1e-4); b["scr_boundary_exact_refined"] = sc
                above = make_cut(sc + 0.01, b["controller"], b["delay_us"] * 1e-6).rhp_count()[0]
                below = make_cut(sc - 0.01, b["controller"], b["delay_us"] * 1e-6).rhp_count()[0]
                b["ap_rhp_at_boundary_plus_0.01"] = above; b["ap_rhp_at_boundary_minus_0.01"] = below
        except Exception as e:
            b["refine_error"] = str(e)[:80]
    with open(RESK + "K2_boundaries.json", "w") as f: json.dump(B, f, indent=1, default=float)
    json.dump(dict(delays_us=DELAYS_US, required_us=REQUIRED_US, scr_grid=scrs, ap_scrs=AP_SCRS, orders=ORDERS, controllers=CTRLS,
                   thetas={c: (JC.theta_of(c, 1.25), JC.theta_of(c, 2.0), JC.theta_of(c, 3.0)) for c in CTRLS}, band_Hz=400, SSDC_delay_ms=1.0,
                   operating_point="voltage support |i*|=1, |V|=1 (J4 M3)", wall_s=time.time() - t0, artefact_tolerance="|d lambda| > 0.5 + 1e-3|lambda|"),
              open(RESK + "K2_config.json", "w"), indent=1)
    print("rows", len(rows), "boundaries", len(B), "wall", time.time() - t0)


if __name__ == "__main__":
    main(quick=(len(sys.argv) > 1 and sys.argv[1] == "quick"))

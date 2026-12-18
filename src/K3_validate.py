"""
K3b — exact-delay validation and robustness of the K3-selected configurations (names fixed from results/K/K3_selection.json).
  (a) exact roots (Newton) + argument-principle RHP counts at the 30 design cases
  (b) exact SCR stability boundary vs inner delay (Pade-5 scan on SCR 1.05..3.0 step 0.05, exact refinement, AP check +-0.01)
  (c) inner-delay margin per SCR (Pade-5 scan 0..3000 us step 25 us, exact bisection refinement, AP check)
  (d) exact mode tables with participation classes (SCR 1.25 / 2.0; delay 0 / 300 / 450 us)
  (e) out-of-sample robustness (Pade-5): SCR 1.25..3.0 step 0.05 x X/R {5,10,20} x delay {0,100,200,300,450} us x SSDC delay {0.5,1,2} ms
    python3 -I src/K3_validate.py -> results/K/K3_validation.json, K3_oos.csv, K3_boundaries.csv, K3_delay_margins.csv
"""
import os, sys, json, csv, time
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
from scipy.optimize import brentq
from K3_model import CutK, ORIG, pade_eval, exact_eval
import K2_delay_sweep as K2

RESK = os.path.join(_HERE, "..", "results", "K") + os.sep
SEL = json.load(open(RESK + "K3_selection.json"))
W0 = 2 * np.pi * 50


def configs():
    s = SEL; b = s["ssdc"]
    return {
        "C0_ORIG": dict(design=ORIG),
        "C1_ORIG+SSDC*": dict(design=ORIG, K=b["ORIG"]["best_ssdc"]["K"], phi=b["ORIG"]["best_ssdc"]["phi"], fll=b["ORIG"]["best_ssdc"]["fll"]),
        "C2_PLLonly": dict(design=s["family_PLL"]["design"]),
        "C3_PIonly": dict(design=s["family_PI"]["design"]),
        "C4_R": dict(design=s["R"]["design"]),
        "C5_R+SSDC*": dict(design=s["R"]["design"], K=b["R"]["best_ssdc"]["K"], phi=b["R"]["best_ssdc"]["phi"], fll=b["R"]["best_ssdc"]["fll"]),
        "C6_R+pred": dict(design=s["R"]["design"], pred=True, Tp=300e-6),
        "C7_P300": dict(design=s["P_300"]["design"]),
        "C8_R+PhaseB_SSDC": dict(design=s["R"]["design"], K=0.825, phi=0.0, fll=38.0),
    }


def mk(cfg, scr, Tdi, xr=10.0, Td=1e-3):
    kw = dict(cfg); Tp = kw.pop("Tp", None)
    return CutK(scr, Tdi=Tdi, Td=Td, xr=xr, Tp=(Tp if kw.get("pred") else None), **kw)


def part_a(name):
    cfg = configs()[name]; rows = []
    for scr in (1.25, 1.4, 1.6, 2.0, 3.0):
        for d in (0, 100, 150, 200, 300, 450):
            c = mk(cfg, scr, d * 1e-6); c.linearise(); mp, zp = pade_eval(c); me, ze, nf, _ = exact_eval(c)
            nap = c.rhp_count()[0]
            rows.append(dict(config=name, SCR=scr, delay_us=d, pade5_max_re=mp, pade5_zeta=zp, exact_max_re=me, exact_zeta=ze, exact_rhp_found=nf, ap_rhp=nap,
                             consistent=bool((nap == 0) == (me < 0) and nap == nf)))
    return rows


def part_b(name):
    cfg = configs()[name]; out = []; scrs = [round(x, 3) for x in np.arange(1.05, 3.0001, 0.05)]
    for d in (0, 100, 150, 200, 300, 450):
        st = []
        for s in scrs:
            c = mk(cfg, s, d * 1e-6); st.append(pade_eval(c)[0] < 0)
        if all(st): out.append(dict(config=name, delay_us=d, boundary=None, note="stable on whole grid (<= 1.05)")); continue
        if not st[-1]: out.append(dict(config=name, delay_us=d, boundary=None, note="unstable at SCR 3.0")); continue
        k = len(st) - 1
        while k > 0 and st[k - 1]: k -= 1
        lo, hi = scrs[k - 1], scrs[k]
        f = lambda s: exact_eval(mk(cfg, s, d * 1e-6))[0]
        try: b = brentq(f, lo, hi, xtol=1e-4)
        except Exception: b = hi
        ap_hi = mk(cfg, b + 0.01, d * 1e-6); ap_hi.linearise(); ap_lo = mk(cfg, b - 0.01, d * 1e-6); ap_lo.linearise()
        out.append(dict(config=name, delay_us=d, boundary=b, note=("non-monotone" if any(st[:k]) else ""), ap_plus=ap_hi.rhp_count()[0], ap_minus=ap_lo.rhp_count()[0]))
    return out


def part_c(name):
    cfg = configs()[name]; out = []
    for scr in (1.25, 1.4, 1.6, 2.0, 3.0):
        c = mk(cfg, scr, 0.0); c.linearise(); grid = np.arange(0, 3001, 25)
        first = None
        for T in grid:
            c.Tdi = T * 1e-6
            if pade_eval(c)[0] >= 0: first = T; break
        if first is None: out.append(dict(config=name, SCR=scr, delay_margin_us=None, note=">= 3000 us")); continue
        if first == 0: out.append(dict(config=name, SCR=scr, delay_margin_us=0.0, note="unstable at zero delay")); continue
        def f(T): c.Tdi = T * 1e-6; return exact_eval(c)[0]
        try: m = brentq(f, first - 25, first, xtol=0.05)
        except Exception: m = first - 12.5
        c.Tdi = (m + 2) * 1e-6; n_hi = c.rhp_count()[0]; c.Tdi = max(m - 2, 0) * 1e-6; n_lo = c.rhp_count()[0]
        out.append(dict(config=name, SCR=scr, delay_margin_us=float(m), ap_at_margin_plus_2us=n_hi, ap_at_margin_minus_2us=n_lo))
    return out


def part_d(name):
    cfg = configs()[name]; M = {}
    for scr in (1.25, 2.0):
        for d in (0, 300, 450):
            c = mk(cfg, scr, d * 1e-6); c.linearise(); M[f"{scr}|{d}"] = K2.analyse(c, want_modes=True)["modes"]
    return M


def part_e(name):
    cfg = configs()[name]; ssdc = cfg.get("K", 0) > 0; rows = []
    for scr in [round(x, 3) for x in np.arange(1.25, 3.0001, 0.05)]:
        for xr in (5.0, 10.0, 20.0):
            for Td in ((0.5e-3, 1e-3, 2e-3) if ssdc else (1e-3,)):
                c = None
                for d in (0, 100, 200, 300, 450):
                    if c is None or cfg.get("pred"):
                        c = mk(cfg, scr, d * 1e-6, xr=xr, Td=Td); c.linearise()
                    c.Tdi = d * 1e-6; m, z = pade_eval(c)
                    rows.append(dict(config=name, SCR=scr, XR=xr, Td_ms=Td * 1e3, delay_us=d, max_re=m, zeta=z))
    return rows


def run(args):
    part, name = args
    return part, name, dict(a=part_a, b=part_b, c=part_c, d=part_d, e=part_e)[part](name)


def main():
    t0 = time.time(); names = list(configs())
    jobs = [(p, n) for p in ("a", "b", "c", "d", "e") for n in names]
    with Pool(2) as pool: res = pool.map(run, jobs, chunksize=1)
    R = {}
    for p, n, r in res: R.setdefault(p, {})[n] = r
    def wcsv(fn, rows):
        keys = []
        for r in rows:
            for k in r:
                if k not in keys: keys.append(k)
        with open(RESK + fn, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    wcsv("K3_exact_designset.csv", [r for n in names for r in R["a"][n]])
    wcsv("K3_boundaries.csv", [r for n in names for r in R["b"][n]])
    wcsv("K3_delay_margins.csv", [r for n in names for r in R["c"][n]])
    wcsv("K3_oos.csv", [r for n in names for r in R["e"][n]])
    json.dump(R["d"], open(RESK + "K3_mode_tables.json", "w"), indent=1)
    summ = {}
    for n in names:
        a = R["a"][n]; e = R["e"][n]
        summ[n] = dict(config=configs()[n], designset_exact_stable=sum(r["exact_max_re"] < 0 for r in a), designset_n=len(a),
                       designset_exact_J=min(r["exact_zeta"] for r in a), ap_consistent=sum(r["consistent"] for r in a),
                       max_abs_pade5_vs_exact=max(abs(r["pade5_max_re"] - r["exact_max_re"]) for r in a),
                       oos_n=len(e), oos_stable=sum(r["max_re"] < 0 for r in e), oos_J=min(r["zeta"] for r in e),
                       oos_frac_zeta_ge_0p3=float(np.mean([r["zeta"] >= 0.3 for r in e])), oos_frac_zeta_ge_0p2=float(np.mean([r["zeta"] >= 0.2 for r in e])))
    json.dump(dict(summary=summ, wall_s=time.time() - t0), open(RESK + "K3_validation.json", "w"), indent=1, default=float)
    print(json.dumps(summ, indent=1, default=float))


if __name__ == "__main__":
    main()

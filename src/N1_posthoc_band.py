"""POST-HOC analysis (declared in docs/N/N0_Change_Log.md after the first N1 results were seen; NOT part of the frozen protocol):
band-limited hold-out damping of the N1 winners.  Motivation: in every N1 run the hold-out minimum of zeta_OMEGA is set by the neutral chain
near the Nyquist frequency (2.2-2.5 kHz), which no SSDC can influence; the question whether SSDC improves the band it is designed for
(the PLL / grid modes below 400 Hz, as in Phases K-M, and below 1 kHz) is answered here with the same exact-delay roots, by restricting the
minimum to modes below f_band.  Same hold-out set, same winners, same statistics as the primary endpoint; reported as exploratory.
    python3 -I src/N1_posthoc_band.py -> results/N/N1_posthoc_band.csv, N1_posthoc_band_tests.json
"""
import os, sys, json, csv, glob
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from scipy import stats
import M_opt as M, N1_objective as N
import K_s3_validate as V3
from N1_analyze import hl, boot_hl

RESN = os.path.join(_HERE, "..", "results", "N") + os.sep
BANDS = (400.0, 1000.0, 2500.0)


def band_eval(p, cases):
    out = {f: [] for f in BANDS}; alpha = []
    for g, s, d, over in cases:
        over = dict(over)
        try:
            kw = M.params_to_kw(p, s)
            if "Tp_err" in over: e = over.pop("Tp_err"); kw["Tp"] = kw["Tp"] * (1 + e) if kw["pred"] else None
            kw.update(over); c = M.CutM(s, Tdi=d * 1e-6, **kw); c.linearise()
            rho = float(np.abs(np.linalg.eigvals(c.G[3][:2, :2])).max())
            if rho >= 1:
                for f in BANDS: out[f].append(-1.0)
                continue
            r = N.exact_roots(c); a = float(r.real.max())
            for f in BANDS:
                osc = r[(r.imag > 1e-6) & (r.imag <= 2 * np.pi * f)]
                z = float(np.min(-osc.real / np.abs(osc))) if len(osc) else 1.0
                out[f].append(-1.0 if a >= 0 else z)
        except Exception: pass
    return {f: float(min(v)) for f, v in out.items()}


def main():
    rows = []
    for fn in sorted(glob.glob(RESN + "runs/N1_*.json")) + sorted(glob.glob(RESN + "runs/N1PH_*.json")):
        r = json.load(open(fn))
        if r["opt"] not in ("DE", "CMA") and not os.path.basename(fn).startswith("N1PH"): continue
        if os.path.basename(fn).startswith("N1PH"): r["opt"] = "NM-posthoc"
        b = band_eval(r["best"], V3.holdout_cases())
        rows.append(dict(file=os.path.basename(fn), arch=r["arch"], opt=r["opt"], seed=r["seed"], train_obj=r["best_obj"], K=r["best"].get("K", 0.0), **{f"hold_min_zeta_below_{int(f)}Hz": b[f] for f in BANDS}))
        print(rows[-1], flush=True)
    with open(RESN + "N1_posthoc_band.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    tests = {}
    for opt in ("DE", "CMA"):
        for a in ("SF_ALL", "SF_PLEAD", "SF_PLUS"):
            for fb in BANDS:
                q = f"hold_min_zeta_below_{int(fb)}Hz"; x = [r[q] for r in rows if r["arch"] == "SSDC_F" and r["opt"] == opt]; y = [r[q] for r in rows if r["arch"] == a and r["opt"] == opt]
                if len(x) >= 3 and len(y) >= 3:
                    try: p = float(stats.mannwhitneyu(x, y, alternative="two-sided").pvalue)
                    except Exception: p = float("nan")
                    tests[f"{opt}: SSDC_F vs {a}, {q}"] = dict(n=[len(x), len(y)], median_SSDC=float(np.median(x)), median_SF=float(np.median(y)), HL=hl(x, y), CI95=boot_hl(x, y), p_MWU=p)
    json.dump(tests, open(RESN + "N1_posthoc_band_tests.json", "w"), indent=1)
    for k, v in tests.items(): print(k, {a: (round(b, 4) if isinstance(b, float) else b) for a, b in v.items()})


if __name__ == "__main__":
    main()

"""RC (declared 2026-12-18 14:17 UTC, results/R/R_change_log.txt): delay-to-instability per SCR and drift sensitivity for the
80 DE winners (O1 sampled-objective arm, N1 continuous-objective arm). Analysis only; sampled map (O_sampled / O_objective unchanged).
Resumable: rows already in the output CSVs are skipped.   python3 -I RC_delay_margin.py [max_designs]
"""
import os, sys, json, csv, time, glob
sys.path.insert(0, "/home/claude/pkgO/src")
import numpy as np, warnings
warnings.filterwarnings("ignore"); np.seterr(all="ignore")
import O_objective as OO

RUNS = {"O": "/home/claude/pkgO/results/O/runs/", "N": "/home/claude/pkgO/results/N/runs/"}
OUT = "/home/claude/pkgO/results/R/"; os.makedirs(OUT, exist_ok=True)
F_MARGIN = OUT + "RC_delay_margin.csv"; F_DRIFT = OUT + "RC_drift.csv"
SCRS = (1.1, 1.3, 1.6, 2.0, 3.0, 5.0); D_LO, D_HI, STEP = 100, 1500, 10

def designs():
    D = []
    for src, pat in (("O", "O1_*_P30A_DE_s60??.json"), ("N", "N1_*_P30A_DE_s30??.json")):
        for f in sorted(glob.glob(RUNS[src] + pat)):
            r = json.load(open(f)); D.append((src, os.path.basename(f), r["arch"], r["seed"], r["best"]))
    return D

def rho(p, scr, d):
    try:
        S = OO.make(p, scr, d); m = OO.case_metrics(S)
        return (m["rho"] if m["ok"] else np.inf), m
    except Exception:
        return np.inf, None

def first_unstable(p, scr):
    """smallest T_di on the 10-us grid with rho >= 1 (coarse 50-us scan, then 10-us refinement). None if stable up to D_HI."""
    prev = D_LO
    r0, _ = rho(p, scr, D_LO)
    if r0 >= 1.0: return D_LO, r0
    for d in range(D_LO + 50, D_HI + 1, 50):
        r, _ = rho(p, scr, d)
        if r >= 1.0:
            for dd in range(prev + STEP, d + 1, STEP):
                rr, _ = rho(p, scr, dd)
                if rr >= 1.0: return dd, rr
            return d, r
        prev = d
    return None, r

def done(fn, key):
    if not os.path.exists(fn): return set()
    return {tuple(x[k] for k in key) for x in csv.DictReader(open(fn))}

def main():
    nmax = int(sys.argv[1]) if len(sys.argv) > 1 else 999
    D = designs()[:nmax]; t0 = time.time()
    dm = done(F_MARGIN, ("file", "SCR")); dd = done(F_DRIFT, ("file", "case", "drift"))
    fm = open(F_MARGIN, "a", newline=""); wm = csv.writer(fm)
    if not dm: wm.writerow(["source", "file", "arch", "seed", "SCR", "T_di_unstable_us", "rho_at", "f_unstable_Hz"])
    fd = open(F_DRIFT, "a", newline=""); wd = csv.writer(fd)
    if not dd: wd.writerow(["source", "file", "arch", "seed", "case", "SCR", "T_di_us", "drift", "zeta", "f_worst_Hz", "rho"])
    for src, fn, arch, seed, p in D:
        for scr in SCRS:
            if (fn, str(scr)) in dm: continue
            d, r = first_unstable(p, scr)
            f_un = ""
            if d is not None:
                _, m = rho(p, scr, d); f_un = m["f"] if m else ""
            wm.writerow([src, fn, arch, seed, scr, d if d is not None else f">{D_HI}", f"{r:.4f}", f_un]); fm.flush()
        # drift: training corner (SCR 1.25 / 450 us) and the hold-out worst case (SCR 1.1 / 600 us)
        for cname, scr, d in (("train_corner", 1.25, 450), ("holdout_worst_O", 1.1, 600), ("holdout_worst_N", 5.0, 600)):
            for lab, over, scr_eff in (("nominal", {}, scr),
                                       ("Lg+20%", {}, scr / 1.2), ("Lg-20%", {}, scr / 0.8),
                                       ("Kcl+20%", {"m_cl": 1.2}, scr), ("Kcl-20%", {"m_cl": 0.8}, scr),
                                       ("Lf+20%", {"xf_plant": 1.2}, scr), ("Lf-20%", {"xf_plant": 0.8}, scr)):
                if (fn, cname, lab) in dd: continue
                try:
                    S = OO.make(p, scr_eff, d, over); m = OO.case_metrics(S)
                    wd.writerow([src, fn, arch, seed, cname, f"{scr_eff:.4f}", d, lab, f"{m['zeta']:.5f}", m["f"], f"{m['rho']:.5f}"])
                except Exception as e:
                    wd.writerow([src, fn, arch, seed, cname, f"{scr_eff:.4f}", d, lab, "nan", "", str(e)[:40]])
            fd.flush()
        print(f"[{time.time()-t0:6.0f} s] {fn} done", flush=True)
    fm.close(); fd.close()

if __name__ == "__main__": main()

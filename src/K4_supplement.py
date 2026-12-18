"""
K4c — supplement to K4_ablation:
  (1) critical (least-damped in-band, exact) mode with participation for each FF architecture, ORIG and R_ff, SCR 1.25 / 2.0, delay 0 / 300 us
      (the K4_ablation 'pll_mode' entry is the most PLL-participating mode, which need not be the critical one);
  (2) out-of-sample robustness of the SSDC increment found in K4 on top of R_ff (same OOS set as K3: SCR 1.25..3.0 x X/R 5/10/20 x
      delay 0..450 us x SSDC delay 0.5/1/2 ms), with and without the SSDC.
    python3 -I src/K4_supplement.py -> results/K/K4_critical_modes.json, K4_oos.csv, K4_oos_summary.json
"""
import os, sys, json, csv
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
from K3_model import CutK, ORIG
import K2_delay_sweep as K2
import K3_validate as V
from K4_ablation import FFS

RESK = os.path.join(_HERE, "..", "results", "K") + os.sep
K4 = json.load(open(RESK + "K4_summary.json")); SS = list(csv.DictReader(open(RESK + "K4_ssdc_by_ff.csv")))


def crit(args):
    f, inn, scr, d = args
    des = ORIG if inn == "ORIG" else K4["R_ff_designs"][f]
    c = CutK(scr, design=des, ff=FFS[f], Tdi=d * 1e-6); c.linearise(); r = K2.analyse(c, want_modes=True)
    osc = [m for m in r["modes"] if m["f_Hz"] > 0.5]
    m = min(osc, key=lambda m: m["zeta"]) if osc else None
    return f"{f}|{inn}|{scr}|{d}", (None if m is None else dict(f_Hz=m["f_Hz"], zeta=m["zeta"], re=m["re"], dominant=m["dominant"], shares=m["shares"]))


def main():
    jobs = [(f, inn, scr, d) for f in FFS for inn in ("ORIG", "R_ff") for scr in (1.25, 2.0) for d in (0, 300)]
    with Pool(2) as pool: res = dict(pool.map(crit, jobs, chunksize=4))
    json.dump(res, open(RESK + "K4_critical_modes.json", "w"), indent=1)
    cfgs = {}
    for f in FFS:
        s = [r for r in SS if r["ff"] == f and r["inner"] == "R_ff"][0]
        cfgs[f"{f}|R_ff"] = dict(design=K4["R_ff_designs"][f], ff=FFS[f])
        cfgs[f"{f}|R_ff+SSDC"] = dict(design=K4["R_ff_designs"][f], ff=FFS[f], K=float(s["best_K"]), phi=float(s["best_phi"]), fll=float(s["best_fll"]))
    V.configs = lambda: cfgs
    with Pool(2) as pool: rr = pool.map(V.part_e, list(cfgs), chunksize=1)
    rows = [r for x in rr for r in x]
    with open(RESK + "K4_oos.csv", "w", newline="") as fo:
        w = csv.DictWriter(fo, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    summ = {}
    for n in cfgs:
        e = [r for r in rows if r["config"] == n]
        summ[n] = dict(n=len(e), stable=sum(r["max_re"] < 0 for r in e), J=min(r["zeta"] for r in e), frac_ge_0p3=float(np.mean([r["zeta"] >= 0.3 for r in e])),
                       J_at_Td1ms=min(r["zeta"] for r in e if abs(r["Td_ms"] - 1.0) < 1e-9))
    json.dump(summ, open(RESK + "K4_oos_summary.json", "w"), indent=1, default=float)
    print(json.dumps(summ, indent=1, default=float))
    for k, v in res.items(): print(k, None if v is None else (round(v["f_Hz"], 1), round(v["zeta"], 3), v["dominant"]))


if __name__ == "__main__":
    main()

"""K4d — POST-HOC fairness probe (diagnostic, not a selection): is the SSDC increment on R_ff (reduced-gain FF g = 0.75) replaceable by PLL
damping outside the pre-declared inner grid (z_pll <= 1.0)?  Evaluates J_rob over the K3 design set for fn_pll in {8, 10} Hz and
z_pll in {1.0, 1.2, 1.4, 2.0} with the R_ff current-loop settings, plus a time-domain check of R_ff and R_ff + SSDC (saturation, effort).
    python3 -I src/K4_fairness_probe.py -> results/K/K4_fairness_probe.json, K4s_td_runs.csv"""
import os, sys, json, csv
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import K3_design as D3
from K4_ablation import ev, FFS
import K3_timedomain as TD
RESK = D3.RESK
K4 = json.load(open(RESK + "K4_summary.json")); SS = list(csv.DictReader(open(RESK + "K4_ssdc_by_ff.csv")))
out = {}
for f in ("full_g0.75", "full_g1.0", "off"):
    base = dict(K4["R_ff_designs"][f]); rows = []
    for fn in (8, 10):
        for z in (0.707, 1.0, 1.2, 1.4, 2.0):
            d = dict(base, fn_pll=fn, z_pll=z); s = D3.summarise(ev((d, FFS[f], 0.0, 0.0, 38.0)), D3.CONFIG["design_set"]["delay_us"])
            rows.append(dict(fn_pll=fn, z_pll=z, J_rob=s["J_rob"], n_stable=s["n_stable"]))
    s = [r for r in SS if r["ff"] == f and r["inner"] == "R_ff"][0]
    out[f] = dict(R_ff=base, R_ff_J=K4["per_ff"][f]["R_ff"]["J_rob"], R_ff_plus_SSDC_J=float(s["J_rob_best_ssdc"]), pll_damping_probe=rows,
                  best_probe=max(rows, key=lambda r: r["J_rob"]))
    print(f, out[f]["R_ff_J"], out[f]["R_ff_plus_SSDC_J"], out[f]["best_probe"])
json.dump(out, open(RESK + "K4_fairness_probe.json", "w"), indent=1)
cfgs = {}
for f in ("full_g0.75", "off"):
    s = [r for r in SS if r["ff"] == f and r["inner"] == "R_ff"][0]
    cfgs[f"{f}|R_ff"] = dict(design=K4["R_ff_designs"][f], ff=FFS[f])
    cfgs[f"{f}|R_ff+SSDC"] = dict(design=K4["R_ff_designs"][f], ff=FFS[f], K=float(s["best_K"]), phi=float(s["best_phi"]), fll=float(s["best_fll"]))
TD.main(cfgs, tag="K4s")

"""r4: (a) frozen O_sampled/O_objective copies vs shipped versions on O1 winners (not only Phase-N designs);
       (b) hold-out min / lf-min / stable count recomputed from the per-case hold-out CSVs vs O1_All_Runs.csv;
       (c) the T_di 50 us flag count; (d) overlap between training, hold-out and validation sets."""
import sys, os, json, csv, glob, importlib.util, numpy as np, warnings
sys.path.insert(0, "/home/claude/pkgO/src"); warnings.filterwarnings("ignore"); np.seterr(all="ignore")
RO = "/home/claude/pkgO/results/O/"
import O_sampled as OS, O_objective as OO, N1_objective as N, K_s3_validate as V3, M_opt as M
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
OSf = load("O_sampled_frozen", RO + "O_sampled_frozen_copy.py")
D1 = json.load(open(RO + "O3_designs_O1.json"))
print("(a) frozen vs shipped O_sampled on O1 winners, 6 cases each (rho, zeta_min, f_worst):")
worst = 0.0
for k, d in D1.items():
    for scr, dus in ((1.25, 300), (5.0, 600), (1.1, 600), (5.0, 500), (3.0, 100), (2.0, 450)):
        a = OS.Sampled(d["p"], scr, dus); a.equilibrium(); ma = OS.modes(a.linearise())
        b = OSf.Sampled(d["p"], scr, dus); b.equilibrium(); mb = OSf.modes(b.linearise())
        dif = max(abs(ma["rho"] - mb["rho"]), abs(ma["zeta_min"] - mb["zeta_min"]), abs(ma["f_worst"] - mb["f_worst"]), float(np.abs(a.z0 - b.z0).max()))
        worst = max(worst, dif)
print("   max |difference| over 24 design-cases (rho, zeta_min, f_worst, equilibrium state):", worst)
# full objective: shipped vs frozen O_objective (frozen copy imports O_sampled from src = shipped; so this tests O_objective only)
OOf = load("O_objective_frozen", RO + "O_objective_frozen_copy.py")
for k, d in D1.items():
    fa, ia = OO.evaluate(d["p"], effort=("K" in d["p"])); fb, ib = OOf.evaluate(d["p"], effort=("K" in d["p"]))
    print(f"   {k}: shipped obj {fa:.10f} frozen obj {fb:.10f} identical {fa == fb}")
print("\n(b) hold-out recomputed from per-case CSVs:")
runs = list(csv.DictReader(open(RO + "O1_All_Runs.csv"))); bad = 0; nflag = None
for r in runs:
    fn = RO + "holdout/" + r["file"].replace(".json", "_holdout.csv"); rows = list(csv.DictReader(open(fn)))
    h = [x for x in rows if x["set"] == "holdout"]; v = [x for x in rows if x["set"] == "validation"]
    hm = min(float(x["zeta"]) for x in h); hl = min(float(x["zeta_lf"]) for x in h); ns = sum(x["stable"] == "True" for x in h); vm = min(float(x["zeta"]) for x in v)
    nflag = sum(("not realisable" in x.get("flags", "")) for x in h)
    ok = abs(hm - float(r["hold_min"])) < 1e-12 and abs(hl - float(r["hold_lf"])) < 1e-12 and ns == int(r["hold_stable"]) and abs(vm - float(r["val_min"])) < 1e-12
    bad += (not ok)
    if not ok: print("   MISMATCH", r["file"], hm, r["hold_min"], hl, r["hold_lf"], ns, r["hold_stable"])
print(f"   {len(runs)} runs checked, mismatches {bad}; hold-out rows {len(h)}, validation rows {len(v)}; flagged (T_di 50 us) rows per run: {nflag}")
# which hold-out case sets the minimum, per arm
from collections import Counter
cnt = Counter()
for r in runs:
    fn = RO + "holdout/" + r["file"].replace(".json", "_holdout.csv"); h = [x for x in csv.DictReader(open(fn)) if x["set"] == "holdout"]
    w = min(h, key=lambda x: float(x["zeta"])); cnt[(r["arch"], w["group"], w["SCR"], w["delay_us"], round(float(w["f_worst_Hz"]) / 100) * 100)] += 1
for k, n in sorted(cnt.items()): print("   limiting case:", k, n)
print("\n(c)/(d) set overlap:")
tr = set((s, d, json.dumps(o, sort_keys=True)) for s, d, o in N.CASES); ho = V3.holdout_cases(); va = M.validation_cases()
hs = set((s, d, json.dumps(o, sort_keys=True)) for g, s, d, o in ho); vs = set((s, d, json.dumps(o, sort_keys=True)) for g, s, d, o in va)
print("   training", len(tr), "hold-out", len(hs), "validation", len(vs), "| train∩hold", len(tr & hs), "train∩val", len(tr & vs), "hold∩val", len(hs & vs))
print("   training SCR set", sorted(set(s for s, _, _ in N.CASES)), "delays", sorted(set(d for _, d, _ in N.CASES)))
print("   hold-out SCR set", sorted(set(s for _, s, _, _ in ho)), "delays", sorted(set(d for _, _, d, _ in ho)), "groups", Counter(g for g, _, _, _ in ho))
print("   hold-out cases with T_di 50:", sum(d == 50 for _, _, d, _ in ho))
print("   training over-keys:", Counter(tuple(sorted(o)) for _, _, o in N.CASES))

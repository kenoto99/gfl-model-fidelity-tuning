"""r1: independent recomputation of the O1 primary / secondary endpoints from results/O/O1_All_Runs.csv (no author code imported)."""
import csv, json, sys, numpy as np
from scipy.stats import mannwhitneyu, kendalltau
RO = "/home/claude/pkgO/results/O/"
rows = list(csv.DictReader(open(RO + "O1_All_Runs.csv")))
print("n rows", len(rows))
for r in rows:
    for k in ("train_obj", "train_J", "violation", "hold_min", "hold_lf", "val_min", "K", "gain_last_25pct", "hold_stable", "val_stable", "n_eval", "n_failed", "n_infeasible", "wall_s"):
        try: r[k] = float(r[k])
        except: r[k] = np.nan
by = {}
for r in rows: by.setdefault(r["arch"], []).append(r)
print("\nper-run table (arch seed train_obj hold_min hold_lf val_min K plateaued stable):")
for a in by:
    for r in sorted(by[a], key=lambda r: r["seed"]):
        print(f"{a:9s} {r['seed']} train {r['train_obj']:.4f} viol {r['violation']:.3f} hold {r['hold_min']:.4f} lf {r['hold_lf']:.4f} val {r['val_min']:.4f} K {r['K']:.4f} plateau {r['plateaued']} gain25 {r['gain_last_25pct']:.4f} stable {int(r['hold_stable'])} fail {int(r['n_failed'])} inf {int(r['n_infeasible'])} wall {r['wall_s']:.0f} worst {r['hold_worst']}")
def hl(x, y): return float(np.median(np.subtract.outer(np.asarray(x), np.asarray(y))))
def boot(x, y, n=10000, seed=0):
    rng = np.random.default_rng(seed); x, y = np.asarray(x), np.asarray(y)
    o = np.array([hl(rng.choice(x, len(x)), rng.choice(y, len(y))) for _ in range(n)]); return np.percentile(o, [2.5, 97.5])
med = {a: np.median([r["train_obj"] for r in by[a]]) for a in by}
print("\ntraining medians", med)
sf = max([a for a in by if a != "SSDC_F"], key=lambda a: med[a]); print("strongest SF by training median:", sf)
B, S = by["SSDC_F"], by[sf]
xb = [r["hold_min"] for r in B]; xs = [r["hold_min"] for r in S]
print("hold_min B", np.round(sorted(xb), 4)); print("hold_min A", np.round(sorted(xs), 4))
print("primary HL", hl(xb, xs), "CI", boot(xb, xs), "MW p", mannwhitneyu(xb, xs).pvalue)
print("CI with seed 1 / 2:", boot(xb, xs, seed=1), boot(xb, xs, seed=2))
tb = max(B, key=lambda r: r["train_obj"]); ts = max(S, key=lambda r: r["train_obj"])
print("training-selected B", tb["seed"], "A", ts["seed"], "P1", tb["hold_min"] - ts["hold_min"])
lb = [r["hold_lf"] for r in B]; ls = [r["hold_lf"] for r in S]
print("S1_lf HL", hl(lb, ls), "CI", boot(lb, ls), "P1", tb["hold_lf"] - ts["hold_lf"])
print("S3 val HL", hl([r["val_min"] for r in B], [r["val_min"] for r in S]))
print("hold medians", {a: np.median([r["hold_min"] for r in by[a]]) for a in by})
print("K_B", [r["K"] for r in sorted(B, key=lambda r: r["seed"])], "n<0.06", sum(r["K"] < 0.06 for r in B))
print("plateaued", {a: sum(r["plateaued"] == "True" for r in by[a]) for a in by})
# robustness: drop the worst B seed (the one that drives the CI lower bound)
xb2 = sorted(xb)[1:]; print("HL without worst B seed", hl(xb2, xs), boot(xb2, xs))
# pairwise
LAB = {"SF_ALL": "A", "SSDC_F": "B", "SF_PLEAD": "C", "SF_DFF": "D"}
for a in by:
    for b in by:
        if a < b:
            x = [r["hold_min"] for r in by[b]]; y = [r["hold_min"] for r in by[a]]
            print(f"pair {LAB[b]}-{LAB[a]} HL {hl(x,y):+.4f} p {mannwhitneyu(x,y).pvalue:.4f}")
# training-vs-holdout correlation within arms (does training selection help?)
for a in by:
    t = [r["train_obj"] for r in by[a]]; h = [r["hold_min"] for r in by[a]]
    print(a, "kendall train vs hold", kendalltau(t, h))

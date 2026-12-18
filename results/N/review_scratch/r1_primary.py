# N4 review: recompute primary endpoint from raw run JSONs (independent implementation)
import json, glob, numpy as np, sys
from scipy import stats
RN = sys.argv[1]
def load(arch, opt):
    out = []
    for f in sorted(glob.glob(f"{RN}/runs/N1_{arch}_P30A_{opt}_s*.json")):
        r = json.load(open(f)); out.append((r["seed"], r["best_obj"], r["holdout"]["min_zeta"], r["best"].get("K", None), r["info"].get("violation")))
    return out
def hl(x, y): return np.median(np.subtract.outer(x, y))
def boot(x, y, n=10000, seed=0):
    rng = np.random.default_rng(seed); o = np.empty(n)
    for i in range(n): o[i] = hl(rng.choice(x, len(x)), rng.choice(y, len(y)))
    return np.percentile(o, [2.5, 97.5])
P = json.load(open(f"{RN}/N1_primary_endpoint.json"))
for opt in ("DE", "CMA"):
    A = load("SF_ALL", opt); B = load("SSDC_F", opt)
    xa = np.array([a[2] for a in A]); xb = np.array([b[2] for b in B])
    wa = max(A, key=lambda t: t[1]); wb = max(B, key=lambda t: t[1])
    print(opt, "n", len(A), len(B), "HL", round(hl(xb, xa), 6), "CI", np.round(boot(xb, xa), 6),
          "P1", round(wb[2] - wa[2], 6), "MWU p", round(stats.mannwhitneyu(xb, xa, alternative='two-sided').pvalue, 4))
    print("   A seeds/hold:", [(a[0], round(a[2], 4), round(a[1], 3)) for a in A])
    print("   B seeds/hold:", [(b[0], round(b[2], 4), round(b[1], 3), round(b[3], 3)) for b in B])
    # sensitivity: alternative bootstrap seeds and BCa-free percentile with different rng
    print("   CI rng seeds 1..3:", [np.round(boot(xb, xa, seed=s), 4).tolist() for s in (1, 2, 3)])
print("reported:", P["P2_HL_shift"], P["P2_CI95"], P["P1_training_selected_diff"], "CMA", P["CMA"])
# leave-one-out sensitivity of DE HL
A = load("SF_ALL", "DE"); B = load("SSDC_F", "DE"); xa = np.array([a[2] for a in A]); xb = np.array([b[2] for b in B])
print("DE HL leave-one-B-out range:", round(min(hl(np.delete(xb, i), xa) for i in range(10)), 4), round(max(hl(np.delete(xb, i), xa) for i in range(10)), 4))
# CMA with infeasible runs (-1) excluded
A = load("SF_ALL", "CMA"); B = load("SSDC_F", "CMA")
xa = np.array([a[2] for a in A if a[4] == 0]); xb = np.array([b[2] for b in B if b[4] == 0])
print("CMA feasible-only n", len(xa), len(xb), "HL", round(hl(xb, xa), 4), "CI", np.round(boot(xb, xa), 4), "p", round(stats.mannwhitneyu(xb, xa).pvalue, 4))

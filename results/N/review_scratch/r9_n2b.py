# N4 second pass: N2b numbers vs raw files (runs/N2b_*.json, holdout/N2b_*_holdout.csv), bounds, validation, statistics
import json, glob, csv, sys, os, collections, numpy as np
RN = sys.argv[1]
def hl(x, y): return float(np.median(np.subtract.outer(x, y)))
def boot(x, y, n=10000, seed=0):
    rng = np.random.default_rng(seed); o = np.array([hl(rng.choice(x, len(x)), rng.choice(y, len(y))) for _ in range(n)]); return np.percentile(o, [2.5, 97.5]).round(4).tolist()
S = {}
for arch in ("SF_ALL", "SSDC_F"):
    S[arch] = []
    for f in sorted(glob.glob(f"{RN}/runs/N2b_{arch}_P30A_DE_s*.json")):
        r = json.load(open(f)); tag = os.path.basename(f)[:-5]
        rows = list(csv.DictReader(open(f"{RN}/holdout/{tag}_holdout.csv")))
        H = [x for x in rows if x["set"] == "holdout"]; V = [x for x in rows if x["set"] == "validation"]
        unst = [(x["SCR"], x["delay_us"], x["over"]) for x in H if float(x["zeta"]) <= 0]
        stz = sorted(float(x["zeta"]) for x in H if float(x["zeta"]) > 0)
        vun = collections.Counter((x["delay_us"]) for x in V if float(x["zeta"]) <= 0)
        S[arch].append(dict(seed=r["seed"], J=r["best_obj"], viol=r["info"].get("violation"), stable=r["holdout"]["n_stable"], K=r["best"].get("K", 0.0)))
        print(f"{arch} s{r['seed']}: J {r['best_obj']:+.4f} viol {r['info'].get('violation')} at_bound {r['at_bound']} feasible_frac {r['feasible_frac']:.3f} plateaued {r['plateaued']} gain_last25 {r['gain_last_25pct']:.3f}")
        print(f"     hold-out stable {len(H)-len(unst)}/{len(H)}; unstable delays {collections.Counter(u[1] for u in unst)}; min zeta among stable {stz[0] if stz else None:.4f}; 2nd {stz[1]:.4f}; validation unstable by delay {dict(vun)} ({sum(vun.values())}/{len(V)})")
        print(f"     train delays used (worst-case f): {r['info'].get('f_worst_Hz')}; best {json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r['best'].items()})}")
for key in ("J", "stable"):
    x = np.array([s[key] for s in S["SSDC_F"]], float); y = np.array([s[key] for s in S["SF_ALL"]], float)
    print(f"{key}: B {x.tolist()} A {y.tolist()} HL(B-A) {hl(x, y):+.4f} CI {boot(x, y)}")
    xf = np.array([s[key] for s in S["SSDC_F"] if s["J"] > 0]); yf = np.array([s[key] for s in S["SF_ALL"] if s["J"] > 0])
    print(f"   excluding the J = -1 runs: HL {hl(xf, yf):+.4f} CI {boot(xf, yf)}")

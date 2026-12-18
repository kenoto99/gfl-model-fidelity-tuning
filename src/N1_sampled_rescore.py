# N4 review: re-score the primary endpoint (hold-out min zeta, 192 cases) with the authors' own pre-declared sampled-data model
# (src/N1_discrete.py, ZOH at 5 kHz) instead of the continuous exact-delay roots, for every A/B DE and CMA run; recompute HL + bootstrap CI.
import sys, json, glob, os, numpy as np, time
SRC, RN = sys.argv[1], sys.argv[2]; sys.path.insert(0, SRC); np.seterr(all="ignore")
import warnings; warnings.filterwarnings("ignore")
import N1_discrete as DSC, M_opt as M, K_s3_validate as V3
CASES = V3.holdout_cases(); SKIP = set()
def sampled_holdout(p):
    zmin = 1.0; arg = None
    for g, s, d, over in CASES:
        over = dict(over); kw = M.params_to_kw(p, s)
        if "Tp_err" in over: e = over.pop("Tp_err"); kw["Tp"] = kw["Tp"] * (1 + e) if kw["pred"] else None
        kw.update(over); c = M.CutM(s, Tdi=d * 1e-6, **kw); c.linearise()
        try: sd, meta, z = DSC.discrete_modes(c)
        except AssertionError: SKIP.add((s, d, json.dumps(over), c.Td)); continue          # SSDC delay not an integer number of samples
        if np.abs(z).max() >= 1.0: return -1.0, (s, d, json.dumps(over), "unstable")
        osc = sd[sd.imag > 1e-6]
        if len(osc):
            zz = -osc.real / np.abs(osc); k = int(np.argmin(zz))
            if zz[k] < zmin: zmin = float(zz[k]); arg = (s, d, json.dumps(over), round(abs(osc[k]) / 2 / np.pi))
    return zmin, arg
def hl(x, y): return float(np.median(np.subtract.outer(x, y)))
def boot(x, y, n=10000, seed=0):
    rng = np.random.default_rng(seed); o = np.array([hl(rng.choice(x, len(x)), rng.choice(y, len(y))) for _ in range(n)]); return np.percentile(o, [2.5, 97.5]).round(4).tolist()
out = {}
for opt in ("DE", "CMA"):
    for arch in ("SF_ALL", "SSDC_F"):
        L = []
        for f in sorted(glob.glob(f"{RN}/runs/N1_{arch}_P30A_{opt}_s*.json")):
            r = json.load(open(f)); t0 = time.time(); zs, arg = sampled_holdout(r["best"])
            L.append(dict(seed=r["seed"], train=r["best_obj"], cont=r["holdout"]["min_zeta"], sampled=zs, arg=arg, feasible=r["info"].get("violation") == 0))
            print(f"{arch} {opt} s{r['seed']}: train {r['best_obj']:.3f}  hold-out min zeta continuous {r['holdout']['min_zeta']:.4f}  sampled {zs:.4f} at {arg}  [{time.time()-t0:.1f}s]", flush=True)
        out[(arch, opt)] = L
for opt in ("DE", "CMA"):
    A, B = out[("SF_ALL", opt)], out[("SSDC_F", opt)]
    for lab, key in (("continuous", "cont"), ("sampled", "sampled")):
        xa = np.array([a[key] for a in A]); xb = np.array([b[key] for b in B])
        wa = max(A, key=lambda t: t["train"]); wb = max(B, key=lambda t: t["train"])
        print(f"{opt} {lab:10s}: HL(B-A) {hl(xb, xa):+.4f} CI {boot(xb, xa)}  P1 training-selected {wb[key] - wa[key]:+.4f}  medians B {np.median(xb):.4f} A {np.median(xa):.4f}")
    xa = np.array([a["sampled"] for a in A if a["feasible"]]); xb = np.array([b["sampled"] for b in B if b["feasible"]])
    print(f"{opt} sampled, feasible runs only (n {len(xb)} vs {len(xa)}): HL {hl(xb, xa):+.4f} CI {boot(xb, xa)}")
print('hold-out cases skipped (T_d not an integer multiple of T_s):', sorted(SKIP))

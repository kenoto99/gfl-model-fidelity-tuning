"""
Independent reproduction check of Phases A-C.
Compares every numeric value in the freshly generated results/phase{A,B,C}*.json|csv with the delivered Phase A-C results in
original_ABC/ssi_project/results (which are never modified).  Writes results/reproduction_ABC.json.
Label: REPRODUCED FROM PHASE A-C if every numeric leaf agrees to rel. 1e-9 (abs. 1e-12 near zero); otherwise the discrepancies are listed.
"""
import os, sys, json, csv
_HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(_HERE, "..", "results") + os.sep
ORIG = os.path.join(_HERE, "..", "original_ABC", "ssi_project", "results") + os.sep
FILES = ["phaseA.json", "phaseA_linearity_scaling.json", "phaseA_scan.csv", "phaseB.json", "phaseB_channels.json",
         "phaseC.json", "phaseC_konly.json", "phaseC_td.json"]
RTOL, ATOL = 1e-9, 1e-12


def leaves(x, path=""):
    if isinstance(x, dict):
        for k, v in x.items(): yield from leaves(v, f"{path}/{k}")
    elif isinstance(x, list):
        for i, v in enumerate(x): yield from leaves(v, f"{path}[{i}]")
    else:
        yield path, x


def load(fn):
    if fn.endswith(".json"): return json.load(open(fn))
    return [dict(r) for r in csv.DictReader(open(fn))]


def num(v):
    if isinstance(v, bool) or v is None: return None
    if isinstance(v, (int, float)): return float(v)
    try: return float(v)
    except (TypeError, ValueError): return None


out = {"tolerance": dict(rtol=RTOL, atol=ATOL), "files": {}}
all_ok = True
for f in FILES:
    a, b = load(RES + f), load(ORIG + f)
    la, lb = dict(leaves(a)), dict(leaves(b))
    missing = sorted(set(lb) ^ set(la))
    n = 0; bad = []; maxrel = 0.0; n_text_diff = 0
    for k in lb:
        if k not in la: continue
        x, y = num(la[k]), num(lb[k])
        if x is None or y is None:
            if la[k] != lb[k]: n_text_diff += 1; bad.append((k, str(la[k])[:40], str(lb[k])[:40]))
            continue
        n += 1
        if x != x and y != y: continue           # both NaN
        d = abs(x - y); rel = d / max(abs(y), 1e-300)
        if d > ATOL: maxrel = max(maxrel, rel)
        if d > ATOL and rel > RTOL: bad.append((k, x, y))
    ok = not bad and not missing
    all_ok &= ok
    out["files"][f] = dict(n_numeric_compared=n, max_rel_diff=maxrel, n_mismatch=len(bad), mismatches=bad[:20], structure_differences=missing[:20], identical_within_tol=ok)
out["all_identical_within_tolerance"] = bool(all_ok)
json.dump(out, open(RES + "reproduction_ABC.json", "w"), indent=1, default=str)
print(json.dumps({f: (v["n_numeric_compared"], v["max_rel_diff"], v["n_mismatch"]) for f, v in out["files"].items()}, indent=1))
print("ALL OK" if all_ok else "DISCREPANCIES FOUND")

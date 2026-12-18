"""
Compares the result files of this package with those of another run of the pipeline (e.g. an earlier development run).
    python3 -I src/check_reproducibility.py <other_results_dir> [output_name]   -> results/reproducibility_check.json (default)
Every numeric value present in both runs is compared (rel. 1e-9, abs. 1e-12); wall-clock timing fields are excluded because they are
not reproducible by nature.  Non-numeric fields must match exactly, except optimiser messages and the timing fields.
"""
import os, sys, json, csv, re
_HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(_HERE, "..", "results") + os.sep
OTHER = sys.argv[1].rstrip("/") + "/"
OUTNAME = sys.argv[2] if len(sys.argv) > 2 else "reproducibility_check.json"
TIMING = re.compile(r"(^|/)(t_|time|wall|median_t|setup_wall|circuit_build_time|circuit_transpile_time|offline_wall_time|n_repeats|median_s|p25_s|p75_s|min_s|max_s)|_time_s$|time_s(/|$)|t_solver|t_update|t_assembly|t_accept")
RTOL, ATOL = 1e-9, 1e-12
# Intentional, documented differences between the earlier development run and this package (see CHANGELOG.md):
EXPECTED = {("phaseD_config.json", "/deviations_and_post_hoc_changes"): "change-log text updated for the clean run",
            ("phaseD_setup.json", "/n_local_minima_on_period"): "local-minimum counter fixed (periodic end point was double counted)"}


def leaves(x, path=""):
    if isinstance(x, dict):
        for k, v in x.items(): yield from leaves(v, f"{path}/{k}")
    elif isinstance(x, list):
        for i, v in enumerate(x): yield from leaves(v, f"{path}[{i}]")
    else:
        yield path, x


def load(fn):
    if fn.endswith(".json"): return json.load(open(fn))
    rows = list(csv.DictReader(open(fn)))
    return rows


def num(v):
    if isinstance(v, bool) or v is None: return None
    if isinstance(v, (int, float)): return float(v)
    try: return float(v)
    except (TypeError, ValueError): return None


out = {"other_run": OTHER, "tolerance": dict(rtol=RTOL, atol=ATOL), "files": {}}
nvals = 0; maxrel = 0.0; allok = True
for f in sorted(os.listdir(RES)):
    if not (f.endswith(".json") or f.endswith(".csv")) or f in ("reproducibility_check.json", "rerun_check.json"): continue
    if not os.path.exists(OTHER + f): continue
    a, b = load(RES + f), load(OTHER + f)
    la, lb = dict(leaves(a)), dict(leaves(b))
    n = 0; bad = []; mr = 0.0; expected = []
    for k, vb in lb.items():
        if k not in la or TIMING.search(k): continue
        why = [w for (ff, sub), w in EXPECTED.items() if ff == f and sub in k]
        if why:
            if str(la[k]) != str(vb): expected.append((k, str(la[k])[:40], str(vb)[:40], why[0]))
            continue
        x, y = num(la[k]), num(vb)
        if x is None or y is None:
            if str(la[k]) != str(vb) and "message" not in k: bad.append((k, str(la[k])[:50], str(vb)[:50]))
            continue
        n += 1
        if x != x and y != y: continue
        d = abs(x - y); rel = d / max(abs(y), 1e-300)
        if d > ATOL: mr = max(mr, rel)
        if d > ATOL and rel > RTOL: bad.append((k, x, y))
    struct = len(set(la) ^ set(lb))
    ok = not bad
    allok &= ok; nvals += n; maxrel = max(maxrel, mr)
    out["files"][f] = dict(n_compared=n, max_rel_diff=mr, n_mismatch=len(bad), mismatches=bad[:15], n_keys_only_in_one_run=struct, match=ok, expected_documented_differences=expected)
out.update(n_files_compared=len(out["files"]), n_values_compared=nvals, max_rel_diff=maxrel, all_match=bool(allok),
           wall_time_note="see logs/run_all.out for stage wall times")
json.dump(out, open(RES + OUTNAME, "w"), indent=1, default=str)
for f, v in out["files"].items(): print(f"{f:55s} n={v['n_compared']:7d} maxrel={v['max_rel_diff']:.1e} mismatch={v['n_mismatch']} only-one={v['n_keys_only_in_one_run']}")
print("ALL MATCH" if allok else "DIFFERENCES", nvals)

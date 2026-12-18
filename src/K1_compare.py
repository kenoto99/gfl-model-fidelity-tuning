"""
K1 — compare a CLEAN re-execution of the Phase J3/J4 pipeline (fresh copy of the package with every J3/J4 output deleted, then
`STAGE=J3 bash run_J.sh; STAGE=J4 bash run_J.sh`) against the stored outputs of the delivered Phase J package.
    python3 -I src/K1_compare.py <clean_root> <stored_root>  -> results/K/K1_comparison.json, results/K/K1_file_diffs.csv
Tolerance: numbers equal if |a-b| <= 1e-9 + 1e-7*|b| (deterministic code on the same machine; wall-clock fields excluded).
"""
import os, sys, json, csv, gzip, math
import numpy as np

RTOL, ATOL = 1e-7, 1e-9
SKIP_KEYS = ("wall", "batch_wall_s", "total_wall_s", "definitions", "note")


def close(a, b):
    try:
        a, b = float(a), float(b)
    except (TypeError, ValueError):
        return a == b
    if math.isnan(a) and math.isnan(b): return True
    if math.isinf(a) or math.isinf(b): return a == b
    return abs(a - b) <= ATOL + RTOL * abs(b)


def cmp_json(a, b, path="", out=None):
    out = out if out is not None else dict(n=0, bad=[], maxrel=0.0)
    if isinstance(a, dict) and isinstance(b, dict):
        for k in set(a) | set(b):
            if any(s in k for s in SKIP_KEYS): continue
            if k not in a or k not in b: out["bad"].append(f"{path}/{k}: key missing"); continue
            cmp_json(a[k], b[k], f"{path}/{k}", out)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b): out["bad"].append(f"{path}: length {len(a)} vs {len(b)}"); return out
        for i, (x, y) in enumerate(zip(a, b)): cmp_json(x, y, f"{path}[{i}]", out)
    else:
        out["n"] += 1
        if not close(a, b): out["bad"].append(f"{path}: {a} vs {b}")
        else:
            try:
                fa, fb = float(a), float(b)
                if fb != 0 and math.isfinite(fa) and math.isfinite(fb): out["maxrel"] = max(out["maxrel"], abs(fa - fb) / abs(fb))
            except (TypeError, ValueError):
                pass
    return out


def cmp_csv(fa, fb, opener=open):
    A = list(csv.DictReader(opener(fa, "rt"))); B = list(csv.DictReader(opener(fb, "rt")))
    out = dict(rows=(len(A), len(B)), n=0, bad=[], maxrel=0.0)
    if len(A) != len(B): out["bad"].append("row count differs"); return out
    for i, (x, y) in enumerate(zip(A, B)):
        for k in y:
            if any(s in k for s in SKIP_KEYS): continue
            out["n"] += 1
            if not close(x.get(k), y.get(k)):
                if len(out["bad"]) < 20: out["bad"].append(f"row {i} {k}: {x.get(k)} vs {y.get(k)}")
                else: out["bad"].append("...")
    return out


def cmp_npz(fa, fb):
    A, B = np.load(fa, allow_pickle=False), np.load(fb, allow_pickle=False); out = dict(n=0, bad=[], maxabs=0.0)
    for k in B.files:
        if k not in A.files: out["bad"].append(f"{k} missing"); continue
        a, b = A[k], B[k]; out["n"] += 1
        if a.shape != b.shape: out["bad"].append(f"{k} shape {a.shape} vs {b.shape}"); continue
        if a.dtype.kind in "fc":
            m = np.isfinite(b)
            if not np.array_equal(np.isfinite(a), m): out["bad"].append(f"{k}: NaN pattern differs"); continue
            d = float(np.max(np.abs(a[m] - b[m]))) if m.any() else 0.0; out["maxabs"] = max(out["maxabs"], d)
            if not np.allclose(a[m], b[m], rtol=RTOL, atol=ATOL): out["bad"].append(f"{k}: max abs diff {d}")
        elif not np.array_equal(a, b): out["bad"].append(f"{k}: differs")
    return out


def main(clean, stored, outdir):
    os.makedirs(outdir, exist_ok=True); rows = []
    files = sorted(f for f in os.listdir(os.path.join(stored, "results", "J")) if f.startswith(("J3_", "J4_", "J_provenance")))
    for f in files:
        fa, fb = os.path.join(clean, "results", "J", f), os.path.join(stored, "results", "J", f)
        if not os.path.exists(fa): rows.append(dict(file=f, status="MISSING in clean run")); continue
        if f.endswith(".json"): r = cmp_json(json.load(open(fa)), json.load(open(fb)))
        elif f.endswith(".csv.gz"): r = cmp_csv(fa, fb, opener=gzip.open)
        elif f.endswith(".csv"): r = cmp_csv(fa, fb)
        elif f.endswith(".npz"): r = cmp_npz(fa, fb)
        else: continue
        rows.append(dict(file=f, compared_values=r["n"], mismatches=len(r["bad"]), max_rel_diff=r.get("maxrel", r.get("maxabs")),
                         status="PASS" if not r["bad"] else "FAIL", first_mismatches=json.dumps(r["bad"][:5])))
    with open(os.path.join(outdir, "K1_file_diffs.csv"), "w", newline="") as fo:
        keys = ["file", "status", "compared_values", "mismatches", "max_rel_diff", "first_mismatches"]
        w = csv.DictWriter(fo, fieldnames=keys); w.writeheader(); [w.writerow({k: r.get(k, "") for k in keys}) for r in rows]
    # headline checks (re-read from the CLEAN outputs)
    J = lambda f: json.load(open(os.path.join(clean, "results", "J", f)))
    b = J("J3_benchmark.json"); dv = J("J4_delay_validation.json"); ms = J("J4_modal_summary.json"); rd = J("J4_redesign_M4.json")
    dyn = list(csv.DictReader(open(os.path.join(clean, "results", "J", "J4_dynamic_runs.csv"))))
    cls = lambda r: "diverged" if r["diverged"] == "True" else ("settled" if r["settled_final"] == "True" else "limit_cycle")
    agg = {}
    for r in dyn:
        if r["rate_limited"] == "False": continue
        agg.setdefault(r["controller"], {}).setdefault(cls(r), 0); agg[r["controller"]][cls(r)] += 1
    H = {
        "J3 operating point |i| (reported 1.176)": round(b["operating_point"]["current_magnitude"], 4),
        "J3 R1 11 Hz unstable, Re (reported +4.650)": b["reproduction"]["R1_unstable_at_11Hz"],
        "J3 R2 14 Hz stable (reported NOT reproduced, +3.343)": b["reproduction"]["R2_stable_at_14Hz"],
        "J3 E band (reported [1.022, 1.041])": b["E_band_reproducing_R1_and_R2"],
        "J4 V1 Pade-1 flips (reported 3)": dv["V1_pade_convergence"]["1"]["stability_flips"],
        "J4 V2 agreement Pade-5 (reported 60/60)": dv["V2_exact_vs_pade"]["agree_pade5"],
        "J4 V3 brackets": [(c["SCR"], c["controller"], round(c["pade5_margin_ms"], 3), c["sim_last_stable_ms"], c["sim_first_unstable_ms"]) for c in dv["V3_delay_margin"]["cases"]],
        "J4 M0 vs J2 consistency": ms["M0_vs_J2_consistency"],
        "J4 M4 stable none/A (reported 4175/3977)": (ms["summary"]["M4"]["none"]["n_stable"], ms["summary"]["M4"]["J2A_robust_fixed"]["n_stable"]),
        "J4 redesign R_stab (reported 0.2, 30, worst +22.5)": (rd["R_stab"]["K"], rd["R_stab"]["phi"], round(rd["R_stab"]["worst_max_re"], 3)),
        "J4 dynamic outcome classes (rate-limited, pooled)": agg,
    }
    summ = dict(n_files=len(rows), n_pass=sum(r.get("status") == "PASS" for r in rows), n_fail=sum(r.get("status") == "FAIL" for r in rows),
                n_missing=sum(r.get("status", "").startswith("MISSING") for r in rows), tolerance=dict(rtol=RTOL, atol=ATOL), files=rows, headline=H)
    json.dump(summ, open(os.path.join(outdir, "K1_comparison.json"), "w"), indent=1, default=str)
    print(json.dumps({k: v for k, v in summ.items() if k != "files"}, indent=1, default=str)[:4000])
    for r in rows: print(r["file"], r.get("status"), r.get("mismatches", ""), r.get("max_rel_diff", ""))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "K"))

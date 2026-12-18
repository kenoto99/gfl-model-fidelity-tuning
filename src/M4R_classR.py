"""Class-R nonlinear check (declared 20:55 in M0_Change_Log, response to review M6-5): the class-R BASE training-selected winners of
SF_ALL and SSDC_F through the M4A battery (41 scenarios, noise seed 7).  Output: results/M/M4R_runs.csv"""
import os, sys, json
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import M_run as R, M4_validate as V
D = {}
for arch in ("SF_ALL", "SSDC_F"):
    rr = R.load("M1", arch, "R", "DE", "BASE"); b = max(rr, key=lambda r: r["best_obj"]); D[f"{arch}|R|rank1|s{b['seed']}"] = b["best"]
rows, _ = V.evaluate_runs(list(D), D, V.SCEN, 0.002, 7)
V.wcsv("M4R_runs.csv", rows)
for n in D: print(n, sum(r["sync_status"] == "lost" for r in rows if r["design"] == n), "lost of", sum(r["design"] == n for r in rows), [r["scenario"] for r in rows if r["design"] == n and r["sync_status"] == "lost"])

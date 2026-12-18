"""Stage 3 — time-domain saturation (Task 2) and hold-out (Task 3) tests for the best widened-PLL-damping (POST-HOC) winners, with the same
tests, noise and strict classification as K_s3_validate 'td' / 'tdh'.  -> results/K/S3_td_fair_runs.csv, S3_td_holdout_fair_runs.csv"""
import os, sys, json
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import K_s3_validate as V
fr = json.load(open(V.RESK + "S3_fairness_runs.json"))["runs"]
D = {}
for a in ("F5_g+all_zwide", "S3_all+SSDC_sat_zwide", "F5P_g+all_perf_zwide", "S3P_all+SSDC_sat_perf_zwide"):
    b = max([r for r in fr if r["arch"] == a], key=lambda r: r["best_obj"]); D["W_" + a] = b["best"]
V.designs = lambda: D
V.part_td(names=list(D), tag="S3_td_fair")
import csv, shutil
orig = V.RESK + "S3_td_holdout_runs.csv"; bak = orig + ".bak"; shutil.copy(orig, bak)          # keep the main-run hold-out file intact
V.part_tdh(names=list(D)); shutil.move(orig, V.RESK + "S3_td_holdout_fair_runs.csv"); shutil.move(bak, orig)

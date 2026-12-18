"""Apply the 'wrong_equilibrium' rule (|P_final - P_eq| > 0.05 pu and not diverged) to an existing S4_td_runs.csv (the first K4.3 battery
was run before the rule was added to K4_3_validate._td_chunk; the rule is now part of that function).  python3 -I src/K4_3_relabel.py"""
import os, sys, csv
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import K4_3_validate as K3v, K_s3_validate as V3
rows = list(csv.DictReader(open(K3v.RESK + "S4_td_runs.csv"))); n = 0
for r in rows:
    e = r.get("final_op_error", "")
    if r["outcome"] != "diverged" and e not in ("", "nan", "None") and abs(float(e)) > 0.05: r["outcome"] = "wrong_equilibrium"; n += 1
V3.wcsv("S4_td_runs.csv", rows); print("relabelled", n, "rows as wrong_equilibrium")

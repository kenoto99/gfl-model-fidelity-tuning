"""Extend results/J/J_Results_Comparison.csv with J4 columns (J2 columns kept verbatim; a J2-only copy is kept as J_Results_Comparison_J2only.csv).
Adds rows for the POST-HOC M4 designs (J2 columns empty).  Reads saved results only."""
import os, sys, csv, gzip, json, shutil, collections
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
R = os.path.join(_HERE, "..", "results", "J") + os.sep
src = R + "J_Results_Comparison.csv"; bak = R + "J_Results_Comparison_J2only.csv"
if not os.path.exists(bak): shutil.copy(src, bak)
rows = list(csv.DictReader(open(bak))); j2cols = list(rows[0].keys())
MAP = {"open_loop": ("none", None), "PhaseB_fixed": ("PhaseB_fixed_original", None), "F_robust_fixed": ("F_robust_fixed", None),
       "F_reviewer_fixed": ("F_reviewer_fixed", None), "J2A_robust_fixed": ("J2A_robust_fixed", None), "J2A2_nominal_perf_robust_stab": ("J2A2_fixed_POSTHOC", None),
       "classical_adaptive_equality": ("Classical_adaptive_offline_table", 0.0),
       "J2B_robust_schedule_err+0.0": ("J2B_schedule", 0.0), "J2B_robust_schedule_err-0.1": ("J2B_schedule", -0.1), "J2B_robust_schedule_err+0.1": ("J2B_schedule", 0.1),
       "J2B2_schedule_nomperf_err+0.0": ("J2B2_schedule_POSTHOC", 0.0), "J2B2_schedule_nomperf_err-0.1": ("J2B2_schedule_POSTHOC", -0.1),
       "J2B2_schedule_nomperf_err+0.1": ("J2B2_schedule_POSTHOC", 0.1), "J2B_supervisory_robust_retune": (None, None)}
modal = collections.defaultdict(lambda: [0, 0, 0])
nomst = collections.defaultdict(int)
for r in csv.DictReader(gzip.open(R + "J4_modal_eval.csv.gz", "rt")):
    k = (r["variant"], r["controller"], float(r["sched_error"])); m = modal[k]; m[0] += 1; m[1] += r["stable"] == "True"; m[2] += r["meets_spec"] == "True"
    if r["wn_mult"] == "1.0" and r["XR"] == "10.0" and r["alpha_c_mult"] == "1.0" and r["Td_ms"] == "1.0": nomst[k] += r["stable"] == "True"
dyn = collections.defaultdict(collections.Counter)
for r in csv.DictReader(open(R + "J4_dynamic_runs.csv")):
    if r["rate_limited"] == "False": continue
    e = float(r["est_error"]) if r["est_error"] else None
    o = "diverged" if r["diverged"] == "True" else ("settled" if r["settled_final"] == "True" else "limit_cycle")
    dyn[(r["controller"], e)][o] += 1
RD = json.load(open(R + "J4_redesign_M4.json"))["out_of_sample_M4"]
new = []
def j4cols(c4, e):
    out = {}
    if c4 is None: return out
    for v in ("M3", "M4"):
        m = modal.get((v, c4, e if e is not None else 0.0))
        if m: out.update({f"J4_{v}_cases": m[0], f"J4_{v}_stable": m[1], f"J4_{v}_spec_met": m[2], f"J4_{v}_nominal_stable_SCR_of_36": nomst[(v, c4, e if e is not None else 0.0)]})
    d = dyn.get((c4, e))
    if d: out.update({"J4_dyn_runs": sum(d.values()), "J4_dyn_settled": d["settled"], "J4_dyn_limit_cycle": d["limit_cycle"], "J4_dyn_diverged": d["diverged"]})
    return out
for r in rows:
    c4, e = MAP[r["controller"]]; r.update(j4cols(c4, e)); new.append(r)
for name, key in (("J4_Rstab_M4_POSTHOC", "R_stab_POSTHOC"), ("J4_RA2_M4_POSTHOC", "R_A2_M4_POSTHOC")):
    o = RD[key]; r = {c: "" for c in j2cols}; r.update(controller=name, label=f"J4 M4 re-design* ({o['K']}, {o['phi']} deg) POST-HOC")
    r.update({"J4_M4_cases": o["n"], "J4_M4_stable": o["n_stable"], "J4_M4_spec_met": o["n_full_spec"]})
    d = dyn.get((name, None))
    if d: r.update({"J4_dyn_runs": sum(d.values()), "J4_dyn_settled": d["settled"], "J4_dyn_limit_cycle": d["limit_cycle"], "J4_dyn_diverged": d["diverged"]})
    new.append(r)
cols = j2cols + [c for c in ["J4_M3_cases", "J4_M3_stable", "J4_M3_spec_met", "J4_M3_nominal_stable_SCR_of_36", "J4_M4_cases", "J4_M4_stable", "J4_M4_spec_met",
                              "J4_M4_nominal_stable_SCR_of_36", "J4_dyn_runs", "J4_dyn_settled", "J4_dyn_limit_cycle", "J4_dyn_diverged"]]
with open(src, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(new)
print("rows", len(new))

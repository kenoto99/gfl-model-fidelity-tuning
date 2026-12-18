"""
Phase E supplement (E2): off-node test of the gain schedule on a fine SCR grid.
The Phase C sequence visits only 7 distinct SCRs, 3 of which are nodes of the 4-node schedule and all of which are nodes of the 8-node
schedule, so the sequence alone is a weak test of interpolation.  Here the schedules are evaluated at every SCR on a 0.05 grid from 1.20 to
3.50 (including clamped extrapolation below 1.25 and above 3.0) and compared with a cold-start classical adaptation designed AT that SCR
(the best an exactly informed online update could do) and with the fixed SSDC.
    python3 -I src/phaseE_schedule_scan.py      -> results/phaseE_schedule_scan.csv
Evidence label: NEWLY COMPUTED.
"""
import os, sys, json, csv, time
_HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(_HERE, "..", "results") + os.sep
sys.path.insert(0, _HERE)
import numpy as np
from metrics import *

TOL = 2e-3
M = json.load(open(RES + "phaseE_main.json"))
SCHED = {"gain_scheduled_4node": M["schedule_4node"]["nodes"], "gain_scheduled_8node": M["schedule_8node"]["nodes"]}
GRID = [round(x, 2) for x in np.arange(1.20, 3.5001, 0.05)]


def evaluate(pl, th):
    lP, lC = tracked_modes(pl, th)
    m = modal_summary(pl, th, lP, lC)
    ok = bool(m["zeta_P"] >= ZP_T - TOL and m["zeta_C"] >= ZC_T - TOL and m["max_re"] <= SIG_GUARD)
    return m, ok


rows = []; t0 = time.perf_counter()
for scr in GRID:
    pl = plant(scr)
    lP0, lC0 = baseline_modes(pl, THETA0[0], THETA0[1])
    t1 = time.perf_counter()
    th_ad, _, _, log = adapt_solver(pl, THETA0.copy(), lP0, lC0, classical_solver)
    t_ad = time.perf_counter() - t1
    designs = {"fixed_SSDC": THETA0, "classical_adaptive_at_SCR": th_ad}
    for name, nodes in SCHED.items():
        designs[name] = schedule_theta([n["SCR"] for n in nodes], [[n["K"], n["phi_deg"]] for n in nodes], scr)
    for name, th in designs.items():
        m, ok = evaluate(pl, th)
        rows.append(dict(SCR=scr, controller=name, K=float(th[0]), phi_deg=float(th[1]), zeta_P=m["zeta_P"], zeta_C=m["zeta_C"],
                         min_zeta_all=m["min_zeta_all"], max_re=m["max_re"], spec_met=ok,
                         extrapolated=(name.startswith("gain_sched") and (scr < 1.25 or scr > 3.0)),
                         adaptation_converged=(bool(log[-1].get("converged", False)) if name == "classical_adaptive_at_SCR" else ""),
                         design_time_s=(t_ad if name == "classical_adaptive_at_SCR" else "")))
with open(RES + "phaseE_schedule_scan.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print("schedule scan done", len(rows), time.perf_counter() - t0)
for name in ["fixed_SSDC", "classical_adaptive_at_SCR", "gain_scheduled_4node", "gain_scheduled_8node"]:
    rr = [r for r in rows if r["controller"] == name]
    print(name, "spec met", sum(r["spec_met"] for r in rr), "/", len(rr), "min zP %.4f min zC %.4f" % (min(r["zeta_P"] for r in rr), min(r["zeta_C"] for r in rr)))

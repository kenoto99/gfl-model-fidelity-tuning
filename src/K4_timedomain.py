"""
K4b — nonlinear validation of representative feed-forward architectures (K_sim, exact delays, limits ON): current tracking (i_d* step),
disturbance rejection / voltage sensitivity (3 % grid-voltage sag) and an SCR step 2.0 -> 1.25, for the ORIGINAL inner controls and for the
inner controls re-tuned under each architecture (R_ff, from results/K/K4_summary.json).  Same tests and metrics as K3c.
    python3 -I src/K4_timedomain.py -> results/K/K4_td_runs.csv, K4_td_timeseries.npz
"""
import os, sys, json
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
from K3_model import ORIG
import K3_timedomain as TD
from K4_ablation import FFS

RESK = os.path.join(_HERE, "..", "results", "K") + os.sep
K4 = json.load(open(RESK + "K4_summary.json"))
REP = ["full_g1.0", "full_g0.5", "filt_100Hz", "filt_400Hz", "off"]
cfgs = {}
for f in REP:
    cfgs[f"{f}|ORIG"] = dict(design=ORIG, ff=FFS[f])
    cfgs[f"{f}|R_ff"] = dict(design=K4["R_ff_designs"][f], ff=FFS[f])
TD.main(cfgs, tag="K4")

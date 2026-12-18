"""
Discrepancy check found during the Phase D-F reproduction: the Phase B time-domain table (phaseB.py, `simulate`) evaluated the plant
OUTPUTS (P_pcc, delta-omega) with the UN-modulated current reference w = [i_d0, i_q0, E] instead of [i_d0 + delta i_d*, i_q0, E].
The state trajectories were correct (the ODE used the modulated reference); only the post-processed P_pcc (which depends algebraically on
i_d* through the current-controller PI term) was affected, and with it the P-based settling time.  delta-omega has no direct feed-through
from i_d* (D = 0), so peak delta-omega, delta i_d*, RMS effort and peak current are unaffected.  Open-loop rows (delta i_d* = 0) are unaffected.
This script re-runs the Phase B cases with the corrected post-processing (the Phase C / F simulator) and writes
results/phaseB_td_erratum.json.  Original Phase B files are not modified.
"""
import os, sys, json
_HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(_HERE, "..", "results") + os.sep
sys.path.insert(0, _HERE)
import numpy as np
from phaseF import sim_td

B = json.load(open(os.path.join(_HERE, "..", "original_ABC", "ssi_project", "results", "phaseB.json")))["time_domain_E_sag_3pct_100ms"]
K = 0.825
out = {}
for scr in ["1.25", "1.4", "2.0"]:
    out[scr] = {}
    for key, k in [("OL", 0.0), ("CL", K)]:
        new = sim_td(float(scr), k, 0.0)
        old = B[scr][key]
        out[scr][key] = dict(
            peak_dP_phaseB=old["peak_dP"], peak_dP_corrected=new["peak_dP_pu"],
            settle_phaseB=old["settling_time_after_clearing_s"], settle_corrected=new["settle_rel2pct_after_clearing_s"],
            peak_dw_Hz_phaseB=old["peak_dw_Hz"], peak_dw_Hz_corrected=new["peak_dw_Hz"],
            peak_ud_phaseB=old["peak_ud"], peak_ud_corrected=new["peak_ud_pu"],
            rms_ud_phaseB=old["rms_ud"], rms_ud_corrected=new["rms_ud_pu"],
            peak_current_phaseB=old["peak_Imag"], peak_current_corrected=new["peak_current_pu"])
json.dump(dict(description=__doc__.strip(), cases=out), open(RES + "phaseB_td_erratum.json", "w"), indent=1, default=float)
for scr, v in out.items():
    for key, d in v.items():
        print(scr, key, {k: (round(x, 4) if isinstance(x, float) else x) for k, x in d.items()})

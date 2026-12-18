"""
Discrepancy check found during the Phase D-F work: report A §4 states "no equilibrium exists below SCR ~ 1.1 (power-transfer limit)".
The Phase A scan simply started at SCR 1.10 (phaseA.py), so that sentence was not supported by the scan.

ANALYTICALLY DERIVED: with i = 1 pu injected in phase with v_pcc (i_q* = 0 in the PLL frame) the PCC voltage satisfies
    V e^{j th} = E + Z_g e^{j th}   =>   |V - Z_g| = E,   V = |Z_g| cos(psi) + sqrt(E^2 - |Z_g|^2 sin^2(psi)),   psi = atan(X/R),
which has a real solution only if |Z_g| sin(psi) <= E, i.e. SCR >= sin(psi)/E = 0.995 for X/R = 10.
NEWLY COMPUTED: the numerical equilibrium (vsc_model.equilibrium) is compared with the formula on a grid down to that limit.
Writes results/phaseA_equilibrium_erratum.json.  Original Phase A files are not modified.
"""
import os, sys, json
_HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(_HERE, "..", "results") + os.sep
sys.path.insert(0, _HERE)
import numpy as np
from vsc_model import make_params, equilibrium, outputs, linearise
from tracking import baseline_modes

psi = np.arctan(10.0)
scr_limit = float(np.sin(psi) / 1.0)
rows = []
for scr in [1.30, 1.20, 1.10, 1.05, 1.02, 1.00, 0.998, 0.996, 0.994, 0.99, 0.98]:
    p = make_params(scr)
    Z = 1.0 / scr
    disc = 1.0 - (Z * np.sin(psi)) ** 2
    V_formula = float(Z * np.cos(psi) + np.sqrt(disc)) if disc >= 0 else None
    try:
        x0, w0, res = equilibrium(p)
        V_num = float(outputs(x0, w0, p)[1]); ok = True; d0 = float(np.degrees(x0[2]))
        try:
            baseline_modes(linearise(p, x0, w0), 0.825, 0.0); cls = True
        except Exception:
            cls = False
    except Exception as e:
        V_num, ok, d0, cls = None, False, None, None
    rows.append(dict(SCR=scr, equilibrium_found_numerically=ok, V_pcc_numerical=V_num, V_pcc_formula=V_formula, delta0_deg=d0,
                     abs_diff=(abs(V_num - V_formula) if (V_num is not None and V_formula is not None) else None),
                     PLL_and_controller_mode_classification_defined=cls))
out = dict(description=__doc__.strip(), scr_existence_limit_analytic=scr_limit, rows=rows,
           note="Where PLL_and_controller_mode_classification_defined is False, the Phase B/C mode classification (closed-loop PLL mode below 80 Hz with Im > 150 rad/s at K = 0.825) does not apply, so no adaptive design is defined there.")
json.dump(out, open(RES + "phaseA_equilibrium_erratum.json", "w"), indent=1)
for r in rows: print(r)
print("analytic existence limit SCR =", scr_limit)

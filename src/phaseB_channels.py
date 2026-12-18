import sys, json
import os
_HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(_HERE, "..", "results") + os.sep
sys.path.insert(0, _HERE)
import numpy as np
from vsc_model import *
from ssdc import *
G = gfix(); out = {}
for scr in [1.4, 2.0]:
    p = make_params(scr); x0, w0, _ = equilibrium(p); A, B, C, D = linearise(p, x0, w0)
    lam, V, W, Pm = participation(A)
    i = min([k for k in range(6) if lam[k].imag > 1e-6], key=lambda k: -lam[k].real / abs(lam[k]))
    g = tf_eval(G, lam[i]); rows = []
    for u, un in enumerate(INPUT_NAMES[:2]):
        for yk, yn in enumerate(OUTPUT_NAMES):
            R_ = (C[yk] @ V[:, i]) * (W[i, :] @ B[:, u])
            for sgn in (+1, -1):
                ph = np.degrees(np.angle(sgn * R_ * g))
                rows.append(dict(u=un, y=yn, abs_R=float(abs(R_)), arg_R_deg=float(np.degrees(np.angle(R_))), gain_sign=sgn,
                                 phase_error_with_Gfix_deg=float(ph), eff_cos=float(np.cos(np.radians(ph))), D_uy=float(D[yk, u])))
    out[str(scr)] = dict(lam=[float(lam[i].real), float(lam[i].imag)], arg_Gfix_deg=float(np.degrees(np.angle(g))), rows=rows)
json.dump(out, open(RES + "phaseB_channels.json", "w"), indent=1)
for r in out["1.4"]["rows"]:
    if r["gain_sign"] == 1: print(r)

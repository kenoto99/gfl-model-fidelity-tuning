"""K2d — cross-check of the K cut formulation against the independent J4 implementation (Ext + J_common.cl_parts), Pade-5 and Pade-9.
    python3 -I src/K2_crosscheck_J4.py -> results/K/K2_crosscheck_J4.json"""
import os, sys, json
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from K_cutmodel import Cut
from J4_model import ext_plant
from J_common import controller, cl_parts
out = []
for scr, K, phi in ((1.25, 0, 0), (1.6, 1.22, -18.5), (2.0, 0.59, 0.5), (1.4, 0.825, 0), (3.0, 1.8, -26.0)):
    for n in (5, 9):
        c = Cut(scr, K=K, phi=phi, Td=1e-3, Tdi=300e-6); c.linearise(); l1 = np.linalg.eigvals(c.pade_cl(n, n)[0])
        pl, _ = ext_plant(scr, variant="M3", ni=n)
        l2 = np.linalg.eigvals(pl[0]) if K == 0 else np.linalg.eigvals(sum([cl_parts(pl, controller(phi, Td=1e-3, npade=n))[i] * (K if i == 1 else 1) for i in (0, 1)]))
        err = max(min(abs(a - b) for b in l1) / max(1, abs(a)) for a in l2)
        out.append(dict(SCR=scr, K=K, phi=phi, pade=n, n_eig_cut=len(l1), n_eig_J4=len(l2), max_rel_mismatch_J4_to_cut=float(err), maxre_cut=float(l1.real.max()), maxre_J4=float(l2.real.max())))
json.dump(out, open(os.path.join(_HERE, "..", "results", "K", "K2_crosscheck_J4.json"), "w"), indent=1)
for r in out: print(r)

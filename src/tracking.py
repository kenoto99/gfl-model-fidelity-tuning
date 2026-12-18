"""Mode tracking by continuity + parameterised compensator Gc(s; K, phi)."""
import sys
import os
_HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(_HERE, "..", "results") + os.sep
sys.path.insert(0, _HERE)
import numpy as np
from vsc_model import *
from ssdc import *

WC = 2 * np.pi * 38.0      # centre frequency for the phase network (rad/s), near the plant mode frequency

def lead_lag(phi_deg, wc=WC):
    """(1+sT1)/(1+sT2) giving phase phi at wc with unity gain at wc.  phi>0 lead, phi<0 lag."""
    phi = np.radians(phi_deg)
    if abs(phi) < 1e-12: return (1 / wc, 1 / wc)     # keep the stage (pole-zero cancelled) so dimension is constant
    a = (1 + np.sin(abs(phi))) / (1 - np.sin(abs(phi)))
    T = 1 / (wc * np.sqrt(a))
    return (a * T, T) if phi > 0 else (T, a * T)

def comp(phi_deg):
    ll = lead_lag(phi_deg)
    return gfix(Tw=0.5, fc_hz=200.0, Td=1e-3, T1=ll[0], T2=ll[1])

def cl_single(pl, K, phi_deg):
    return closed_loop(pl, [(0, 0)], [comp(phi_deg)], [K])[0]

def nearest(lam, target):
    return lam[int(np.argmin(np.abs(lam - target)))]

def track_path(build, params_path, lam0):
    """build(param)->A_cl ; follow eigenvalue starting at lam0 (matches build(params_path[0]))."""
    out = []; cur = lam0
    for prm in params_path:
        lam = np.linalg.eigvals(build(prm))
        cur = nearest(lam, cur); out.append(cur)
    return np.array(out)

def baseline_modes(pl, K=0.825, phi=0.0):
    lam = np.linalg.eigvals(cl_single(pl, K, phi))
    cx = [l for l in lam if l.imag > 150]
    pll = min([l for l in cx if l.imag / 2 / np.pi < 80], key=lambda l: -l.real / abs(l))
    ctl = min([l for l in cx if l.imag / 2 / np.pi >= 80], key=lambda l: -l.real / abs(l))
    return pll, ctl

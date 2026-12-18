"""SSDC compensator blocks and augmented closed-loop assembly.

Controller channel j:  u_j = -K_j * Gfix(s) * y_j        (negative-feedback convention)
Gfix(s) = [s Tw/(1+s Tw)] * [1/(1+s Tf)] * [(1 - s Td/2)/(1 + s Td/2)] * [(1+s T1)/(1+s T2)]
  washout, measurement low-pass, execution/communication delay (1st-order Pade), optional lead-lag.
"""
import numpy as np
from scipy.signal import tf2ss

def _ss(num, den):
    A, B, C, D = tf2ss(np.atleast_1d(num), np.atleast_1d(den))
    return np.atleast_2d(A), np.atleast_2d(B), np.atleast_2d(C), np.atleast_2d(D)

def series(s1, s2):
    """s1 first, then s2."""
    A1, B1, C1, D1 = s1; A2, B2, C2, D2 = s2
    n1, n2 = A1.shape[0], A2.shape[0]
    A = np.block([[A1, np.zeros((n1, n2))], [B2 @ C1, A2]])
    B = np.vstack([B1, B2 @ D1])
    C = np.hstack([D2 @ C1, C2])
    D = D2 @ D1
    return A, B, C, D

def gfix(Tw=0.5, fc_hz=200.0, Td=1e-3, T1=None, T2=None):
    Tf = 1.0 / (2 * np.pi * fc_hz)
    blocks = [_ss([Tw, 0], [Tw, 1]), _ss([1], [Tf, 1]), _ss([-Td / 2, 1], [Td / 2, 1])]
    if T1 is not None:
        blocks.append(_ss([T1, 1], [T2, 1]))
    out = blocks[0]
    for b in blocks[1:]:
        out = series(out, b)
    return out

def tf_eval(ss, s):
    A, B, C, D = ss
    return (C @ np.linalg.solve(s * np.eye(A.shape[0]) - A, B) + D)[0, 0]

def closed_loop(plant, chans, comps, gains):
    """
    plant = (A,B,C,D) with inputs [i_d_ref,i_q_ref,E] and outputs [dw,V,P,Q].
    chans = list of (u_index, y_index); comps = list of controller ss (strictly proper); gains = list of K_j.
    u_j = -K_j * comp_j(y_j).  Returns A_cl and the pieces (B_u, Cc_total, Ac, Bc) for sensitivity work.
    Assumes strictly proper controllers: u does not feed through to itself algebraically except via plant D.
    """
    A, B, C, D = plant
    n = A.shape[0]
    nc = [c[0].shape[0] for c in comps]; N = sum(nc)
    Ac = np.zeros((N, N)); Bc = np.zeros((N, len(chans))); Cc = np.zeros((len(chans), N)); off = 0
    for j, (cs, (u, y), K) in enumerate(zip(comps, chans, gains)):
        a, b, c, d = cs
        assert np.allclose(d, 0), "controller must be strictly proper"
        k = a.shape[0]
        Ac[off:off + k, off:off + k] = a; Bc[off:off + k, j] = b[:, 0]; Cc[j, off:off + k] = -K * c[0]
        off += k
    Bu = np.column_stack([B[:, u] for (u, y) in chans])         # n x m
    Cy = np.vstack([C[y] for (u, y) in chans])                  # m x n
    Du = np.array([[D[yi, uj] for (uj, yj) in chans] for (ui, yi) in chans])  # m x m  (y_i from u_j)
    # u = Cc xc ;  y = Cy x + Du u  ->  xc' = Ac xc + Bc (Cy x + Du Cc xc)
    Acl = np.block([[A, Bu @ Cc], [Bc @ Cy, Ac + Bc @ Du @ Cc]])
    return Acl, dict(Bu=Bu, Cy=Cy, Du=Du, Ac=Ac, Bc=Bc, Cc=Cc, n=n, N=N)

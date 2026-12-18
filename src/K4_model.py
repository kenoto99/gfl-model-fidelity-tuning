"""
Phase K Stage 4 model layer.  Extends K_s3_model.CutS3 (unchanged) with
  * additional exogenous inputs for the linear analysis:  grid-voltage magnitude (E), grid-voltage PHASE (theta_g, enters as E e^{j theta}),
    i_d* reference (dref), i_q* reference (qref), additive measurement noise on the PLL input v_q (nvq) and on the SSDC input (ndw);
  * additional measured outputs: PLL angle delta, PLL frequency dw, P, Q, |V_pcc|, SSDC output u, |i|, control-frame i_d / i_q,
    PLL tracking error (theta_g - delta);
  * closed-loop (Pade-n) state-space from every exogenous input to every output, and the frequency response on a log grid;
  * an SCR-scheduled SSDC gain law  K(SCR_est) = clip(K0 + K1 * (1/SCR_est - 1/2), 0, K_MAX)   (architecture G of Stage 4; in the linear
    analysis it is a static gain per case, the estimate error being a case parameter);
  * PLL metric definitions used by K4.1 (natural frequency, analytic -3 dB bandwidth of the stand-alone type-2 PLL, analytic open-loop
    gain-crossover, dominant PLL-participating mode, measured in-grid tracking bandwidth).
With the default inputs CutK4 is identical to CutS3 (checked in K4_1_specs.py: max |eig difference| = 0).
"""
import os, sys
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from K_s3_model import CutS3, op_point
from K3_model import metrics
from K_cutmodel import pade_ss, participation
from J4_model import XF, RF, WB, TW, FC_LP

K_MAX = 3.0
INPUTS = ["E", "theta", "dref", "qref", "nvq", "ndw"]
OUTPUTS = ["delta", "dw", "P", "Q", "V", "u", "i", "id_c", "iq_c", "err"]


def sched_K(K0, K1, scr_est):
    return float(np.clip(K0 + K1 * (1.0 / scr_est - 0.5), 0.0, K_MAX))


class CutK4(CutS3):
    """CutS3 with extra exogenous inputs (see module docstring).  f(x, u, E, dref, qref, nvq, ndw); E may be complex."""

    def f(self, x, u, E=1.0, dref=0.0, qref=0.0, nvq=0.0, ndw=0.0):
        g = self.g; ig = x[0] + 1j * x[1]; dl = x[2]; xp = x[3]; gam = x[4] + 1j * x[5]; xw, xf, xl = x[6], x[7], x[8]
        vact = u[0] + 1j * u[1]; yd = u[2]
        Xt, Rt = self.xfp + self.Xg, RF + self.Rg; a = self.Xg / Xt; rc = self.Rg - a * Rt
        vp = a * vact + (1 - a) * E + rc * ig; emj = np.exp(-1j * dl); vpc = vp * emj; vq = vpc.imag + nvq
        vqf = x[9] if self.pf else vq
        dw = g["Kpp"] * vqf + xp; dwm = dw + ndw
        R = self.T1 / self.T2; yl = R * yd + (1 - R) * xl; usd = -self.K * yl
        iref = (self.id0 + usd + dref) + 1j * (self.iq0 + qref); ic = ig * emj
        if self.pred:
            ifb = ic + self.Tp * (WB / XF) * (vact * emj - vpc - RF * ic - 1j * XF * ic)
        else: ifb = ic
        upi = g["Kpi"] * (iref - ifb) + g["Kii"] * gam
        vcmd_c = upi + self.ff[1] * vpc + 1j * XF * ifb - self.Rv * ifb
        vcmd = vcmd_c / emj * np.exp(1j * self.rot)
        dig = (WB / Xt) * (vact - E - Rt * ig - 1j * Xt * ig); dgam = iref - ifb
        dx = [dig.real, dig.imag, WB * dw, g["Kip"] * vqf, dgam.real, dgam.imag, (dwm - xw) / TW, (dwm - xw - xf) * 2 * np.pi * FC_LP, (yd - xl) / self.T2]
        if self.pf: dx.append(2 * np.pi * self.pf * (vq - x[9]))
        y = np.array([vcmd.real, vcmd.imag, xf])
        S = vp * np.conj(ig)
        aux = dict(dw=dw, V=abs(vp), P=S.real, Q=S.imag, iref=iref, vcmd_c=vcmd_c, vp=vp, ic=ic, u=usd, i=abs(ig),
                   delta=dl, id_c=ic.real, iq_c=ic.imag, err=-dl)        # err = theta_g - delta with theta_g = 0 at the operating point
        return np.array(dx), y, aux

    # ------------------------------------------------------------------ closed-loop exogenous-input model
    def _io_free(self, h=1e-7):
        """Delay-free exogenous-input/output matrices (independent of Tdi, Td): cached."""
        if hasattr(self, "_iof"): return self._iof
        if not hasattr(self, "G"): self.linearise()
        A, B, C, D = self.G; x0, u0 = self.x0, self.u0; nx = len(x0); nw = len(INPUTS); ny = len(OUTPUTS)
        def fx(**kw): return self.f(x0, u0, **kw)
        def pert(name, val): return {"E": dict(E=1 + val), "theta": dict(E=np.exp(1j * val)), "dref": dict(dref=val), "qref": dict(qref=val),
                                     "nvq": dict(nvq=val), "ndw": dict(ndw=val)}[name]
        Bw = np.zeros((nx, nw)); Dw = np.zeros((3, nw)); Yw = np.zeros((ny, nw))
        for j, name in enumerate(INPUTS):
            fp, yp, ap = fx(**pert(name, h)); fm, ym, am = fx(**pert(name, -h))
            Bw[:, j] = (fp - fm) / (2 * h); Dw[:, j] = (yp - ym) / (2 * h); Yw[:, j] = [(ap[k] - am[k]) / (2 * h) for k in OUTPUTS]
        Cy = np.zeros((ny, nx)); Dy = np.zeros((ny, 3))
        for k in range(nx):
            e = np.zeros(nx); e[k] = h * max(1, abs(x0[k])); a1 = self.f(x0 + e, u0)[2]; a2 = self.f(x0 - e, u0)[2]
            Cy[:, k] = [(a1[o] - a2[o]) / (2 * e[k]) for o in OUTPUTS]
        for k in range(3):
            e = np.zeros(3); e[k] = h * max(1, abs(u0[k])); a1 = self.f(x0, u0 + e)[2]; a2 = self.f(x0, u0 - e)[2]
            Dy[:, k] = [(a1[o] - a2[o]) / (2 * e[k]) for o in OUTPUTS]
        Yw[OUTPUTS.index("err"), INPUTS.index("theta")] += 1.0      # theta_g - delta: direct feedthrough +1 from theta
        self._iof = (Bw, Dw, Yw, Cy, Dy); return self._iof

    def cl_io(self, n=5, h=1e-7):
        """Closed-loop (Pade-n) state space  z' = Acl z + Bcl w,  y = Ccl z + Dcl w  with w = INPUTS and y = OUTPUTS (small-signal).
        Rebuilt for the CURRENT Tdi/Td (the delay-free part is cached)."""
        Bw, Dw, Yw, Cy, Dy = self._io_free(h); A, B, C, D = self.G
        Acl, _ = self.pade_cl(n, n)
        blocks = [pade_ss(n, T) if T > 0 else (np.zeros((0, 0)), np.zeros(0), np.zeros(0), 1.0) for T in (self.Tdi, self.Tdi, self.Td)]
        nz = sum(b[0].shape[0] for b in blocks); Cd = np.zeros((3, nz)); Dd = np.zeros((3, 3)); Bd = np.zeros((nz, 3)); i = 0
        for ch, b in enumerate(blocks):
            k = b[0].shape[0]
            if k: Bd[i:i + k, ch] = b[1]; Cd[ch, i:i + k] = b[2]
            Dd[ch, ch] = b[3]; i += k
        W = np.linalg.inv(np.eye(3) - Dd @ D)
        Bx = Bw + B @ W @ Dd @ Dw; Bz = Bd @ (Dw + D @ W @ Dd @ Dw); Bcl = np.vstack([Bx, Bz])
        Ccl = np.hstack([Cy + Dy @ W @ Dd @ C, Dy @ W @ Cd]); Dcl = Yw + Dy @ W @ Dd @ Dw
        self.io = (Acl, Bcl, Ccl, Dcl); self._io_T = (self.Tdi, self.Td, n); return self.io

    def io_for(self, n=5):
        """closed-loop io for the current delays (rebuild if Tdi/Td changed since the last cl_io)"""
        if not hasattr(self, "io") or self._io_T != (self.Tdi, self.Td, n): self.cl_io(n)
        return self.io

    def freq_response(self, freqs, n=5):
        """|H| and phase for every (output, input) on the frequency grid: returns H of shape (nf, ny, nw), complex."""
        A, B, C, D = self.io_for(n); N = A.shape[0]; H = np.zeros((len(freqs), C.shape[0], B.shape[1]), complex)
        for k, fq in enumerate(freqs):
            X = np.linalg.solve(2j * np.pi * fq * np.eye(N) - A, B); H[k] = C @ X + D
        return H

    def h2_norm(self, inp, out, n=5):
        """H2 norm of the closed-loop map inp -> out (zero if a direct feedthrough exists: returns nan then)."""
        A, B, C, D = self.io_for(n); j = INPUTS.index(inp); i = OUTPUTS.index(out)
        if abs(D[i, j]) > 1e-12: return float("nan")
        from scipy.linalg import solve_continuous_lyapunov
        if np.max(np.linalg.eigvals(A).real) >= 0: return float("inf")
        Xg = solve_continuous_lyapunov(A, -np.outer(B[:, j], B[:, j]))
        return float(np.sqrt(max(0.0, C[i] @ Xg @ C[i])))


# ---------------------------------------------------------------------- PLL metric definitions (K4.1)
def pll_analytic(fn, z):
    """Stand-alone type-2 SRF-PLL, open loop L(s) = (2 z wn s + wn^2)/s^2 (unit input voltage).
    Returns dict: natural frequency, closed-loop -3 dB bandwidth, open-loop gain-crossover frequency, closed-loop peak |T|, all in Hz."""
    wn = 2 * np.pi * fn
    bw = wn * np.sqrt(2 * z ** 2 + 1 + np.sqrt((2 * z ** 2 + 1) ** 2 + 1))
    wc = wn * np.sqrt(2 * z ** 2 + np.sqrt(4 * z ** 4 + 1))
    w = np.logspace(-1, 4, 4000); T = (2j * z * wn * w + wn ** 2) / (-w ** 2 + 2j * z * wn * w + wn ** 2)
    pm = 180 + np.degrees(np.angle((2j * z * wn * wc + wn ** 2) / (-wc ** 2)))
    return dict(f_n=fn, zeta=z, bw3dB_Hz=bw / (2 * np.pi), crossover_Hz=wc / (2 * np.pi), peak_T=float(np.max(np.abs(T))), phase_margin_deg=float(pm))


def bandwidth_3dB(freqs, Hmag, ref=None):
    """First frequency at which |H| falls below ref/sqrt(2) (ref = |H| at the lowest frequency unless given); nan if never."""
    ref = Hmag[0] if ref is None else ref
    below = np.where(Hmag < ref / np.sqrt(2))[0]
    if len(below) == 0: return float("nan")
    k = below[0]
    if k == 0: return float(freqs[0])
    # log interpolation between k-1 and k
    f1, f2 = np.log(freqs[k - 1]), np.log(freqs[k]); y1, y2 = Hmag[k - 1], Hmag[k]; yt = ref / np.sqrt(2)
    return float(np.exp(f1 + (yt - y1) / (y2 - y1) * (f2 - f1)))


def dominant_pll_mode(c, n=5, groups_pll=(2, 3)):
    """Oscillatory in-band mode with the largest summed participation of the PLL states (delta, x_pll).  Descriptive label only."""
    Acl, groups = c.pade_cl(n, n); lam, P = participation(Acl)
    best = None
    for i in range(len(lam)):
        if lam[i].imag <= 1e-6 or abs(lam[i]) > 2 * np.pi * 400: continue
        p = float(sum(P[k, i] for k in groups_pll))
        if best is None or p > best[0]: best = (p, lam[i])
    if best is None: return dict(f_Hz=float("nan"), zeta=float("nan"), pll_participation=float("nan"))
    l = best[1]; return dict(f_Hz=float(abs(l.imag) / (2 * np.pi)), zeta=float(-l.real / abs(l)), pll_participation=best[0])


def measured_pll(c, freqs=None, n=5):
    """In-grid tracking: H(theta_g -> delta).  Returns -3 dB bandwidth (Hz), peak |H|, frequency of the peak, and the error-peak |1-H|."""
    freqs = np.logspace(-0.5, 3, 160) if freqs is None else freqs
    H = c.freq_response(freqs, n); i = OUTPUTS.index("delta"); j = INPUTS.index("theta"); Hm = np.abs(H[:, i, j])
    bw = bandwidth_3dB(freqs, Hm, ref=1.0); kp = int(np.argmax(Hm))
    return dict(bw3dB_meas_Hz=bw, peak_H=float(Hm[kp]), f_peak_Hz=float(freqs[kp]), dc_gain=float(Hm[0]), H=H, freqs=freqs)


# ---------------------------------------------------------------------- linear step responses (fast proxies for the Class-P checks)
def lin_step(c, inp, out, T=0.4, dt=2.5e-4, n=5):
    """Unit-step response of the Pade-n closed loop from input inp to output out, by exact discretisation (matrix exponential)."""
    from scipy.linalg import expm
    A, B, C, D = c.io_for(n); j = INPUTS.index(inp); i = OUTPUTS.index(out); N = A.shape[0]
    M = expm(np.block([[A, B[:, [j]]], [np.zeros((1, N + 1))]]) * dt); Ad, Bd = M[:N, :N], M[:N, N]
    ns = int(round(T / dt)); x = np.zeros(N); y = np.empty(ns); t = np.arange(ns) * dt
    for k in range(ns):
        y[k] = C[i] @ x + D[i, j]; x = Ad @ x + Bd
    return t, y


def step_metrics_lin(t, y, bands=(0.02, 0.05, 0.10)):
    """rise 10-90 % (ms), settling (ms) to each +-band of the unit step (last exit), overshoot (%); final value assumed 1."""
    i10 = np.where(y >= 0.1)[0]; i90 = np.where(y >= 0.9)[0]
    out = dict(rise_ms=float((t[i90[0]] - t[i10[0]]) * 1e3) if len(i10) and len(i90) else float("nan"), overshoot_pct=float((y.max() - 1) * 100))
    for b in bands:
        ex = np.where(np.abs(y - 1) > b)[0]
        out[f"settle{int(b * 100)}_ms"] = 0.0 if not len(ex) else (float(t[ex[-1] + 1] * 1e3) if ex[-1] + 1 < len(t) else float("nan"))
    return out

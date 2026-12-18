"""Phase O - O1.1 sampled-data model of the digital grid-following converter.

WHAT IT IS (classification required by the brief): a LINEARISED DISCRETE-TIME model (one-sample map x[k+1] = F(x[k], w)) of the
AVERAGED (switching-cycle-averaged, i.e. PWM replaced by its period average) digitally controlled converter.  It is exact for that
averaged system up to machine precision of the matrix exponential: the continuous plant is integrated EXACTLY over each sampling period
(augmented matrix exponential, no sub-step approximation), the controller is the discrete controller of the N3 EMT, line by line.
It is NOT a switching (PWM-ripple) model and NOT a lifted periodic model; switching ripple is assessed separately in the EMT (O3).

Timing (controller samples at t_k = k T_s, T_s = 200 us, carrier valley):
  * measurements at t_k: converter current sampled instantaneously; PCC (or capacitor-node) voltage = AVERAGE over [t_{k-1}, t_k]
    (anti-alias) rotated by +w_b T_s/2 (group-delay compensation), exactly as N3_emt meas="avg";
  * the command computed at t_k is applied (in the stationary frame, held = period-averaged PWM) from t_k + tau to t_{k+1} + tau,
    tau = m T_s + f T_s (m integer, 0 <= f < 1); the equivalent total delay is T_di = tau + T_s/2; angle compensation w_b T_di;
    T_di = 300 us <-> tau = T_s (the N3 EMT default), T_di = 500/700 us <-> extra_delay 1/2.  T_di < T_s/2 = 100 us is NOT realisable
    and is evaluated at T_di = 100 us (flagged);
  * predictor uses the dq command actually applied during the previous period (time-weighted if f > 0);
  * PLL: trapezoidal integrator and trapezoidal angle update; Tustin PLL filter / notch / lead; SSDC washout-LPF-delay(N_d samples)-lead-lag
    (Tustin); current PI trapezoidal - all as N3_emt.  DC link: the modulator normalises by the measured V_dc and the averaged converter voltage
    therefore does not depend on V_dc (exact cancellation in the averaged model) - omitted.
Plant: N3_emt.network (L / C / LCL, SI), written in the complex alpha-beta frame and integrated over one period in a LOCAL frame rotated by
-w_b t_k, which makes the map time-invariant (grid EMF E e^{j phi} on the d axis).
Optional capacitor-current active damping (O2): v_cmd -= K_ad * i_c (controller frame, pu), i_c = i_1 - i_2 sampled at t_k.
"""
import os, sys
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from scipy.linalg import expm
from K3_model import design_gains
from J4_model import lead_lag_vec
import N3_emt as E
from K_s3_model import op_point as op_point_pu
import M_opt as M

W_B, V_PK, I_PK, XF, RF, TW, FC_LP = E.W_B, E.V_PK, E.I_PK, E.XF, E.RF, E.TW, E.FC_LP
TS = 200e-6
_EXPM_CACHE = {}
F_LF = 100.0          # low-frequency (PLL / grid / SSDC target) band for the pre-registered secondary endpoint


class Sampled:
    def __init__(self, p, scr, T_di_us, filt=("L",), over=None, Ts=TS, K_ad=0.0, xr=10.0, meas="avg", isens="i1"):
        self.over_n2 = {k: v for k, v in dict(over or {}).items() if k in ("xr", "I_op", "V_ref", "op", "xf_plant")}
        over = dict(over or {}); self.p = p; self.scr = scr; self.Ts = Ts; self.filt = tuple(filt); self.meas = meas   # meas: 'avg' (default, = EMT) or 'inst' (O1.3 ablation only)
        kw = M.params_to_kw(p, scr)
        if "Tp_err" in over: e = over.pop("Tp_err"); kw["Tp"] = kw["Tp"] * (1 + e) if kw["pred"] else None
        xr = over.pop("xr", xr); m_cl = over.pop("m_cl", 1.0); m_pll = over.pop("m_pll", 1.0); xfp = over.pop("xf_plant", 1.0)
        I_op = over.pop("I_op", 1.0); V_ref = over.pop("V_ref", 1.0); op = over.pop("op", "vs"); Td = over.pop("Td", 1e-3)
        if over: raise ValueError(f"unsupported override {over}")
        self.flags = []
        T_di = T_di_us * 1e-6
        if T_di < Ts / 2 - 1e-12: self.flags.append(f"T_di {T_di_us} us < T_s/2 not realisable; evaluated at {Ts / 2 * 1e6:.0f} us"); T_di = Ts / 2
        tau = T_di - Ts / 2; self.m = int(np.floor(tau / Ts + 1e-9)); self.f = tau / Ts - self.m
        if self.f < 1e-9: self.f = 0.0
        # architecture D (O1): optional first-order Tustin low-pass on the PCC feed-forward path (f_ff, Hz) and delay-compensation angle trim
        # kth (in samples): th_comp = w_b (T_di + kth T_s).  Absent for A/B/C (f_ff None, kth 0) -> identical to the N3 EMT controller.
        self.f_ff = p.get("f_ff"); self.kth = float(p.get("kth", 0.0))
        self.T_di = T_di; self.th_comp = W_B * (T_di + self.kth * Ts)
        # current-sensor location (O2): 'i1' converter-side (Phase-N convention; controller inductance X1) or 'i2' grid-side (controller
        # inductance X1 + X2, the usual choice with capacitor-current active damping).  L and C plants: i1 only.
        self.isens = isens if filt[0] == "LCL" else "i1"
        g = design_gains(kw["design"]); Xc = (filt[1] + filt[2] if self.isens == "i2" else filt[1]) if filt[0] == "LCL" else XF
        self.Kpi = g["Kpi"] * m_cl * Xc / XF; self.Kii = g["Kii"] * m_cl * Xc / XF; self.Kpp = g["Kpp"] * m_pll; self.Kip = g["Kip"] * m_pll; self.Xc = Xc
        self.gff = kw["g"]; self.Rv = kw["Rv"]; self.pred = kw["pred"]; self.Tp = kw["Tp"] or 0.0; self.K = kw["K"]; self.K_ad = K_ad
        cT = 2 / Ts
        self.pf = kw["pf"]
        if self.pf: w = 2 * np.pi * self.pf; self.a_pf, self.b_pf = (cT - w) / (cT + w), w / (cT + w)
        self.notch = kw.get("notch"); self.plead = kw.get("plead")
        if self.notch:
            wN, zz = 2 * np.pi * self.notch[0], self.notch[1]; nA0 = cT ** 2 + 2 * wN * cT + wN ** 2
            self.nB = [(cT ** 2 + 2 * zz * wN * cT + wN ** 2) / nA0, (2 * wN ** 2 - 2 * cT ** 2) / nA0, (cT ** 2 - 2 * zz * wN * cT + wN ** 2) / nA0]
            self.nA = [(2 * wN ** 2 - 2 * cT ** 2) / nA0, (cT ** 2 - 2 * wN * cT + wN ** 2) / nA0]
        if self.plead:
            T1, T2 = lead_lag_vec(np.array([self.plead[0]]), wc=2 * np.pi * np.array([self.plead[1]])); T1, T2 = float(T1[0]), float(T2[0])
            self.lB0, self.lB1, self.lA1 = (T1 * cT + 1) / (T2 * cT + 1), (1 - T1 * cT) / (T2 * cT + 1), (1 - T2 * cT) / (T2 * cT + 1)
        T1, T2 = lead_lag_vec(np.array([kw["phi"]]), wc=2 * np.pi * np.array([kw["fll"]])); T1, T2 = float(T1[0]), float(T2[0])
        self.a_w = (2 * TW / Ts - 1) / (2 * TW / Ts + 1); self.b_w = (2 * TW / Ts) / (2 * TW / Ts + 1)
        wl = 2 * np.pi * FC_LP; self.a_l, self.b_l = (cT - wl) / (cT + wl), wl / (cT + wl)
        self.a_ll, self.b0, self.b1 = (cT * T2 - 1) / (cT * T2 + 1), (cT * T1 + 1) / (cT * T2 + 1), (1 - cT * T1) / (cT * T2 + 1)
        self.Nd = max(1, int(round(Td / Ts)))
        if self.f_ff: wf = 2 * np.pi * self.f_ff; self.a_ff, self.b_ff = (cT - wf) / (cT + wf), wf / (cT + wf)
        if op == "upf": self.id0, self.iq0 = I_op, 0.0
        else: self.id0, self.iq0 = op_point_pu(scr, xr, I_op, V_ref) if (I_op, V_ref) != (1.0, 1.0) else E.op_point(scr, xr)
        # ---- plant (SI), complex alpha-beta; xf_plant scales the converter-side inductance
        Rg, Lg = E.grid_si(scr, xr)
        if filt[0] == "L":
            Lf, Rf = XF * xfp * E.L_B, RF * E.Z_B; L, R = Lf + Lg, Rf + Rg
            A = np.array([[-R / L]]); Bv = np.array([1 / L]); Be = np.array([-1 / L]); self.Ci = np.array([1.0]); Cv = np.array([(Rg * Lf - Rf * Lg) / L]); Dv, De = Lg / L, Lf / L
        else:
            if filt[0] == "C": X1, X2, Bc, Rd = XF * xfp, 0.0, filt[1], 0.0
            else: _, X1, X2, Bc, Rd = filt; X1 = X1 * xfp; X2 = X2 * xfp      # as N2_model (both inductors scaled)
            A, Bv, Be, Ci, Cv, Dv, De = E.network(("LCL", X1, X2, Bc, Rd), Rg, Lg); self.Ci = Ci if self.isens == "i1" else np.array([0.0, 0.0, 1.0])
        self.nx = A.shape[0]; n = self.nx; self.Cv, self.Dv, self.De = np.asarray(Cv, complex), complex(Dv), complex(De)
        # augmented LTI over a period: z = [X (n), e (1), Y (1), V (1)]
        Aa = np.zeros((n + 3, n + 3), complex)
        Aa[:n, :n] = A; Aa[:n, n] = Be; Aa[:n, n + 2] = Bv; Aa[n, n] = 1j * W_B; Aa[n + 1, :n] = Cv; Aa[n + 1, n] = De; Aa[n + 1, n + 2] = Dv
        key = (Aa.tobytes(), round(self.f, 12), Ts)                                 # plant-only quantity: cached (pure speed-up, identical values)
        if key not in _EXPM_CACHE:
            if len(_EXPM_CACHE) > 4000: _EXPM_CACHE.clear()
            _EXPM_CACHE[key] = (expm(Aa * self.f * Ts) if self.f > 0 else None, expm(Aa * (1 - self.f) * Ts))
        self.Phi1, self.Phi2 = _EXPM_CACHE[key]
        self.E = 1.0; self.L = self.m + 2
        self.names = None

    # ------------------------------------------------------------------ state packing (real vector)
    def layout(self):
        n = self.nx; L = self.L; c = []          # (name, length, complex?)
        c += [("x", n, True), ("vbar", 1, True), ("dl", 1, False), ("xp", 1, False), ("ve_prev", 1, False), ("dw_prev", 1, False)]
        if self.pf: c += [("XQ", 1, False), ("vq_prev", 1, False)]
        if self.notch: c += [("nz", 2, False)]
        if self.plead: c += [("lx", 1, False), ("ly", 1, False)]
        if self.f_ff: c += [("vff", 1, True), ("vffin", 1, True)]
        c += [("ssdc", 6, False), ("buf", self.Nd, False), ("gam", 1, True), ("errp", 1, True), ("hv", L, True), ("hd", L, False)]
        return c

    def unpack(self, z):
        out = {}; i = 0
        for nm, ln, cx in self.layout():
            if cx: out[nm] = z[..., i:i + ln] + 1j * z[..., i + ln:i + 2 * ln]; i += 2 * ln
            else: out[nm] = z[..., i:i + ln]; i += ln
        return out

    def pack(self, d):
        parts = []
        for nm, ln, cx in self.layout():
            v = d[nm]
            parts += ([v.real, v.imag] if cx else [v])
        return np.concatenate(parts, axis=-1)

    def nstate(self): return sum((2 if cx else 1) * ln for _, ln, cx in self.layout())

    # ------------------------------------------------------------------ one-sample map (batched over leading dim)
    def step(self, z, w=None, out=False):
        """w = dict of exogenous inputs (phi [rad], dE, dref, qref).  Returns next state (and outputs if out=True)."""
        w = w or {}; s = self.unpack(z); Ts = self.Ts
        dl = s["dl"][..., 0]; x = s["x"]; ejd = np.exp(-1j * dl)
        if self.meas == "avg": v_dq = s["vbar"][..., 0] / V_PK * ejd * np.exp(1j * W_B * Ts / 2)
        else:                                                    # instantaneous PCC sample at t_k (voltage held just before t_k = history index m+1)
            hv0, hd0 = s["hv"][..., self.m], s["hd"][..., self.m]
            Vk = hv0 * V_PK * np.exp(1j * (hd0 + self.th_comp)) * np.exp(-1j * W_B * Ts * (self.m + 1))
            ek = self.E * (1 + w.get("dE", 0.0)) * V_PK * np.exp(1j * w.get("phi", 0.0))
            v_dq = (x @ self.Cv + self.Dv * Vk + self.De * ek) / V_PK * ejd
        i_dq = (x @ self.Ci) / I_PK * ejd
        vq = v_dq.imag; new = {}
        if self.pf: vqf = self.a_pf * s["XQ"][..., 0] + self.b_pf * (vq + s["vq_prev"][..., 0]); new["XQ"] = vqf[..., None]; new["vq_prev"] = vq[..., None]
        else: vqf = vq
        if self.notch:
            nz1, nz2 = s["nz"][..., 0], s["nz"][..., 1]; yN = self.nB[0] * vqf + nz1
            new["nz"] = np.stack([self.nB[1] * vqf - self.nA[0] * yN + nz2, self.nB[2] * vqf - self.nA[1] * yN], -1); vqf = yN
        if self.plead:
            yL = self.lB0 * vqf + self.lB1 * s["lx"][..., 0] - self.lA1 * s["ly"][..., 0]; new["lx"] = vqf[..., None]; new["ly"] = yL[..., None]; ve = yL
        else: ve = vqf
        xp = s["xp"][..., 0] + 0.5 * Ts * self.Kip * (ve + s["ve_prev"][..., 0]); dw = self.Kpp * ve + xp
        yw, ywi, yl, yli, yll, ylli = [s["ssdc"][..., j] for j in range(6)]
        yw_n = self.a_w * yw + self.b_w * (dw - ywi); yl_n = self.a_l * yl + self.b_l * (yw_n + yli)
        buf = s["buf"]; yd = buf[..., -1]; buf_n = np.concatenate([yl_n[..., None], buf[..., :-1]], -1)
        yll_n = self.a_ll * yll + self.b0 * yd + self.b1 * ylli
        u = -self.K * yll_n
        iref = (self.id0 + u + w.get("dref", 0.0)) + 1j * (self.iq0 + w.get("qref", 0.0))
        hv, hd = s["hv"], s["hd"]; m, f = self.m, self.f
        vprev = (f * hv[..., m + 1] + (1 - f) * hv[..., m]) if f > 0 else hv[..., m]
        resid = vprev - v_dq - RF * i_dq - 1j * self.Xc * i_dq
        ifb = i_dq + self.Tp * (W_B / self.Xc) * resid if self.pred else i_dq
        err = iref - ifb; gam = s["gam"][..., 0] + 0.5 * Ts * (err + s["errp"][..., 0])
        if self.f_ff:
            vff = self.a_ff * s["vff"][..., 0] + self.b_ff * (v_dq + s["vffin"][..., 0]); new["vff"] = vff[..., None]; new["vffin"] = v_dq[..., None]
        else: vff = v_dq
        vcmd = self.Kpi * err + self.Kii * gam + self.gff * vff + 1j * self.Xc * ifb - self.Rv * ifb
        if self.K_ad and self.nx == 3:
            ic = (x[..., 0] - x[..., 2]) / I_PK * ejd; vcmd = vcmd - self.K_ad * ic
        # ---- plant over the period with the applied commands (history incl. the new command at index 0)
        HV = np.concatenate([vcmd[..., None], hv], -1); HD = np.concatenate([dl[..., None], hd], -1)
        def Vloc(j):   # command with history index j (computed j samples ago) in the local frame of t_k
            return HV[..., j] * V_PK * np.exp(1j * (HD[..., j] + self.th_comp)) * np.exp(-1j * W_B * Ts * j)
        n = self.nx; e0 = self.E * (1 + w.get("dE", 0.0)) * V_PK * np.exp(1j * w.get("phi", 0.0))
        Z = np.concatenate([x, np.broadcast_to(e0, x.shape[:-1])[..., None] * np.ones(x.shape[:-1] + (1,)), np.zeros(x.shape[:-1] + (1,), complex), Vloc(m + 1)[..., None]], -1)
        if f > 0:
            Z = Z @ self.Phi1.T; Z[..., n + 2] = Vloc(m)
        else: Z[..., n + 2] = Vloc(m)
        Z = Z @ self.Phi2.T
        rot = np.exp(-1j * W_B * Ts)
        new["x"] = Z[..., :n] * rot; new["vbar"] = (Z[..., n + 1] / Ts * rot)[..., None]
        new["dl"] = (dl + 0.5 * Ts * W_B * (dw + s["dw_prev"][..., 0]))[..., None]; new["dw_prev"] = dw[..., None]
        new["xp"] = xp[..., None]; new["ve_prev"] = ve[..., None]
        new["ssdc"] = np.stack([yw_n, dw, yl_n, yw_n, yll_n, yd], -1); new["buf"] = buf_n
        new["gam"] = gam[..., None]; new["errp"] = err[..., None]
        new["hv"] = HV[..., :self.L]; new["hd"] = HD[..., :self.L]
        zn = self.pack(new)
        if not out: return zn
        return zn, dict(delta=dl, id=i_dq.real, iq=i_dq.imag, u=u, vcmd=vcmd, iref=iref, dw=dw)

    # ------------------------------------------------------------------ equilibrium and linearisation
    def guess(self):
        from N2_model import build_n2
        try:
            c = build_n2(self.p, self.scr, self.T_di * 1e6, self.filt); c.equilibrium()
        except RuntimeError:          # fallback only when the default start fails (never occurred in O1/O2 runs: n_failed = 0); uses the case overrides
            c = build_n2(self.p, self.scr, self.T_di * 1e6, self.filt, over=getattr(self, "over_n2", None)); c.equilibrium()
        aux = c.f(c.x0, c.u0)[2]; dl = float(c.x0[2])
        n = self.nx; x = np.zeros(n, complex)
        x[0] = (c.x0[0] + 1j * c.x0[1]) * I_PK
        if n == 3: k = c.i_f; x[1] = (c.x0[k] + 1j * c.x0[k + 1]) * V_PK; x[2] = (c.x0[k + 2] + 1j * c.x0[k + 3]) * I_PK
        vc = aux["vcmd_c"]
        d = {"x": x, "vbar": np.array([aux["vp"] * V_PK]), "dl": np.array([dl]), "xp": np.zeros(1), "ve_prev": np.zeros(1), "dw_prev": np.zeros(1),
             "ssdc": np.zeros(6), "buf": np.zeros(self.Nd), "gam": np.array([(vc - self.gff * aux["vp"] * np.exp(-1j * dl) - 1j * self.Xc * aux["ic"] + self.Rv * aux["ic"]) / self.Kii]),
             "errp": np.zeros(1, complex), "hv": np.full(self.L, vc, complex), "hd": np.full(self.L, dl)}
        if self.pf: d["XQ"] = np.zeros(1); d["vq_prev"] = np.zeros(1)
        if self.notch: d["nz"] = np.zeros(2)
        if self.plead: d["lx"] = np.zeros(1); d["ly"] = np.zeros(1)
        if self.f_ff: vg = aux["vp"] * np.exp(-1j * dl); d["vff"] = np.array([vg]); d["vffin"] = np.array([vg])
        return self.pack(d)

    def jac(self, z0, h=1e-7, w=None):
        n = len(z0); sc = np.maximum(1.0, np.abs(z0)); H = np.eye(n) * (h * sc)
        Zp = self.step(z0 + H, w); Zm = self.step(z0 - H, w); return ((Zp - Zm) / (2 * h * sc[:, None])).T   # row i = perturbation of state i

    def equilibrium(self, tol=1e-9, maxit=30):
        z = self.guess()
        for it in range(maxit):
            r = self.step(z[None])[0] - z
            if np.max(np.abs(r) / np.maximum(1.0, np.abs(z))) < tol: break
            J = self.jac(z) - np.eye(len(z))
            z = z - np.linalg.lstsq(J, r, rcond=None)[0]
        self.z0 = z; self.eq_res = float(np.max(np.abs(self.step(z[None])[0] - z) / np.maximum(1.0, np.abs(z))))
        s = self.unpack(z); self.limits = dict(iref=float(abs(self.id0 + 1j * self.iq0)), vcmd=float(abs(s["hv"][0])), inactive=bool(abs(self.id0 + 1j * self.iq0) < E.I_MAX and abs(s["hv"][0]) < E.V_MAX))
        return z

    def linearise(self):
        if not hasattr(self, "z0"): self.equilibrium()
        self.Ad = self.jac(self.z0); return self.Ad

    def io(self, inputs=("phi", "qref", "dref", "dE"), h=1e-7):
        """input matrix (finite differences w.r.t. the exogenous inputs) and output rows (delta, id, iq, u) of the linear map."""
        z0 = self.z0; Bm = np.zeros((len(z0), len(inputs)))
        for j, nm in enumerate(inputs): Bm[:, j] = (self.step(z0[None], {nm: h})[0] - self.step(z0[None], {nm: -h})[0]) / (2 * h)
        names = ("delta", "id", "iq", "u"); n = len(z0); Cm = np.zeros((len(names), n)); Dm = np.zeros((len(names), len(inputs)))
        sc = np.maximum(1.0, np.abs(z0)); Hh = np.eye(n) * (h * sc)
        _, op_ = self.step(z0 + Hh, out=True); _, om_ = self.step(z0 - Hh, out=True)
        for i, nm in enumerate(names): Cm[i] = (op_[nm] - om_[nm]) / (2 * h * sc)
        for j, nmi in enumerate(inputs):
            _, op1 = self.step(z0[None], {nmi: h}, out=True); _, om1 = self.step(z0[None], {nmi: -h}, out=True)
            for i, nm in enumerate(names): Dm[i, j] = (op1[nm][0] - om1[nm][0]) / (2 * h)
        self.Bm, self.Cm, self.Dm, self.in_names, self.out_names = Bm, Cm, Dm, inputs, names
        return Bm, Cm, Dm


def modes(Ad, Ts=TS, zero_tol=1e-8):
    """Eigenvalues z; excludes deadbeat (|z| < zero_tol, pure-delay buffer) states.  Principal branch s = log(z)/Ts (|Im s| <= pi/Ts).
    Returns dict: rho, z (kept), s, oscillatory mask (Im z > 0 or negative real z = Nyquist), zeta, f."""
    z = np.linalg.eigvals(Ad); kept = z[np.abs(z) > zero_tol]
    rho = float(np.abs(z).max()) if len(z) else 0.0
    s = np.log(kept.astype(complex)) / Ts
    osc = (kept.imag > 1e-9) | ((np.abs(kept.imag) <= 1e-9) & (kept.real < 0))
    so = s[osc]; so = np.where(so.imag < 0, np.conj(so), so)
    zeta = -so.real / np.abs(so); f = np.abs(so.imag) / (2 * np.pi)
    return dict(rho=rho, z=kept, s=s, s_osc=so, zeta=zeta, f=f, n_deadbeat=int(np.sum(np.abs(z) <= zero_tol)),
                zeta_min=float(zeta.min()) if len(zeta) else 1.0, f_worst=float(f[np.argmin(zeta)]) if len(zeta) else float("nan"),
                decay_min=float(-np.max(s.real)) if len(s) else float("nan"),
                zeta_lf=float(zeta[f < F_LF].min()) if np.any(f < F_LF) else 1.0, f_lf=float(f[f < F_LF][np.argmin(zeta[f < F_LF])]) if np.any(f < F_LF) else float("nan"))

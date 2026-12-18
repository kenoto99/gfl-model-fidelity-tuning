"""
Phase J3 — independent benchmark: an own implementation of the weak-grid VSC of
    G. Wu, H. Sun, B. Zhao, S. Xu, X. Zhang, A. Egea-Alvarez, S. Wang, G. Li, Y. Li, X. Zhou,
    "Low-frequency converter-driven oscillations in weak grids: explanation and damping improvement,"
    IEEE Trans. Power Systems, vol. 36, no. 6, pp. 5944-5947, 2021, doi: 10.1109/TPWRS.2021.3099341.
    (parameters from Table I of the accepted manuscript, Strathprints 77059; bibliographic data from the Strathclyde research portal)

Provenance of every model element is recorded in PROVENANCE (PUBLISHED = Table I value; DERIVED = computed from published values and
checked against another published value; ASSUMED = not stated in the paper, chosen here).
    python3 -I src/J3_benchmark.py       -> results/J/J3_benchmark.json, results/J/J3_pll_sweep.csv, results/J/J3_timeseries.npz
Reproduction targets (pre-declared, from the paper's text and figure captions; the paper gives no eigenvalues or numeric damping):
  R1  SCR 1.1, P = 1.0 pu, Us = 1.0 pu, PI outer power loop (pr = 0) with bandwidth 6 Hz, PLL bandwidth 11 Hz:
      "the power response has increasing oscillations" after a power-reference step 0.9 -> 1.0 pu  => an unstable mode at P = 1.0.
  R2  same with PLL bandwidth 14 Hz: "effective oscillation damping" (Fig. 3)                     => all modes stable.
  R3  "a larger PLL bandwidth results in ... a larger phase margin"                               => damping of the critical mode increases with PLL bandwidth (10-16 Hz).
  R4  the oscillation is associated with the 6 Hz outer-loop bandwidth                             => critical-mode frequency of the order of the outer-loop bandwidth (qualitative).
"""
import os, sys, json, csv
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
import numpy as np
from scipy.optimize import fsolve
from scipy.integrate import solve_ivp

RESJ = os.path.join(_HERE, "..", "results", "J") + os.sep
os.makedirs(RESJ, exist_ok=True)

# ------------------------------------------------------------------------------------------------ parameters (SI from Table I)
S_B, V_LL, F0 = 12e6, 35e3, 50.0
W0 = 2 * np.pi * F0
V_PK = np.sqrt(2.0 / 3.0) * V_LL            # phase peak voltage base (amplitude-invariant dq)
I_PK = 2.0 / 3.0 * S_B / V_PK               # current base (peak)
Z_B = V_LL ** 2 / S_B
TABLE = dict(Rg=0.928, Lg=295.4e-3, Req=1.021, Leq=65e-3, SCR=1.1, wpll=2 * np.pi * 11, kp_pll=3.4e-3, ki_pll=0.1672, wOL_PC=2 * np.pi * 6,
             kp_PC=1.12e-6, ki_PC=8.79e-4, wOL_AC=2 * np.pi * 6, kp_AC=5.17e-4, ki_AC=0.41, wCL=2 * np.pi * 125, kp_cl=51.04, ki_cl=801.76, Ps=1.0, Us=1.0)


def pu_params(pll_hz=11.0, zeta=0.707, scr=None, pc_hz=None):
    T = TABLE; p = {}
    p["Rg"], p["Xg"] = T["Rg"] / Z_B, W0 * T["Lg"] / Z_B
    if scr is not None:                                   # SCR variation at the published X/R
        k = (1.0 / scr) / np.hypot(p["Rg"], p["Xg"]); p["Rg"] *= k; p["Xg"] *= k
    p["Req"], p["Xeq"] = T["Req"] / Z_B, W0 * T["Leq"] / Z_B
    p["kp_cl"], p["ki_cl"] = T["kp_cl"] / Z_B, T["ki_cl"] / Z_B                     # pu ohm, pu ohm/s
    if pll_hz == 11.0 and zeta == 0.707:
        p["kp_pll"], p["ki_pll"] = T["kp_pll"] * V_PK, T["ki_pll"] * V_PK              # rad/s per pu, rad/s^2 per pu  (PUBLISHED values)
    else:
        wn = 2 * np.pi * pll_hz; p["kp_pll"], p["ki_pll"] = 2 * zeta * wn, wn ** 2      # same design rule as the published gains (DERIVED)
    p["kp_P"], p["ki_P"] = T["kp_PC"] * S_B / I_PK, T["ki_PC"] * S_B / I_PK           # pu current / pu power
    if pc_hz is not None:
        s_ = pc_hz / 6.0; p["kp_P"] *= s_; p["ki_P"] *= s_
    p["kp_U"], p["ki_U"] = T["kp_AC"] * V_PK / I_PK, T["ki_AC"] * V_PK / I_PK         # pu current / pu voltage
    p["E"] = 1.0                                                                        # ASSUMED
    p["vff"] = True                                                                     # ASSUMED: PCC-voltage feed-forward in the current controller
    p["vctrl"] = True                                                                   # ASSUMED: AC-voltage loop active
    p["iq_fixed"] = None
    p["P_ref"], p["U_ref"] = T["Ps"], T["Us"]
    return p


PROVENANCE = {
    "topology": "ASSUMED from the paper's Fig. 1 description: converter -> R_eq + jX_eq -> PCC -> R_g + jX_g -> ideal source E; no shunt capacitor",
    "R_g, L_g, R_eq, L_eq, ratings, f0, SCR": "PUBLISHED (Table I); SCR = 1/|Z_g| in pu checked: computed 1.1000",
    "grid source voltage E": "ASSUMED 1.0 pu",
    "pu bases": "ASSUMED amplitude-invariant dq: V_base = sqrt(2/3)*35 kV, I_base = (2/3) S_B / V_base; CHECKED: with these bases the published PLL, power-loop and voltage-loop gains reproduce the published bandwidths (below)",
    "PLL": "SRF-PLL on the PCC voltage; gains PUBLISHED (kp 3.4e-3, ki 0.1672); zeta = 0.707 DERIVED (kp*V/(2*sqrt(ki*V)) = 0.703; Table I lists '1 0.707')",
    "current control": "PI in the PLL frame, gains PUBLISHED (kp 51.04 ohm, ki 801.76 ohm/s = L_eq*w_CL, R_eq*w_CL: IMC design, DERIVED check); decoupling j*X_eq*i and PCC-voltage feed-forward ASSUMED",
    "active-power control": "PI, i_d* = kp_P (P* - P) + ki_P int(P* - P), gains PUBLISHED; ki_P (pu) = w_OL_PC checked; P measured at the PCC, no filter ASSUMED",
    "AC-voltage control": "PI on |V_pcc| acting on i_q* (capacitive injection for low voltage), gains PUBLISHED; loop gain ki_U*X_g = w_OL_AC checked; active in the simulations ASSUMED (Us = 1.0 pu in Table I and the voltage loop enters G_PC0_2)",
    "limits / saturation": "none (small-signal study as in the paper)",
    "PI+CI reset compensator": "NOT reproduced (only the pr = 0 PI case is used)",
}


# ------------------------------------------------------------------------------------------------ model
def algebra(x, p, P_ref, U_ref, E, ssdc_u=0.0):
    """PCC voltage with the feed-forward loop eliminated analytically:
         v_pcc (1 - a) = a e^{j th} u_pi(v_pcc) + a j X_eq i + (1 - a) E + r_c i ,
    where u_pi depends on v_pcc only through the measured P and |V| (outer-loop proportional gains); the remaining fixed-point map has
    contraction factor ~ a/(1-a) * kp_cl * (kp_P + kp_U) ~ 0.1 and is iterated to 1e-15 (convergence asserted)."""
    idg, iqg, th, xp, gd, gq, xP, xU = x[:8]
    ig = idg + 1j * iqg; ejth = np.exp(1j * th); ic = ig / ejth
    a = p["Xg"] / (p["Xg"] + p["Xeq"]); Rt = p["Rg"] + p["Req"]; rc = p["Rg"] - a * Rt
    ff = 1.0 if p.get("vff", True) else 0.0
    def gmap(vp):
        P = (vp * np.conj(ig)).real; Us = abs(vp)
        iq_r = -(p["kp_U"] * (U_ref - Us) + xU) if p.get("vctrl", True) else p["iq_fixed"]
        iref = (p["kp_P"] * (P_ref - P) + xP + ssdc_u) + 1j * iq_r
        upi = p["kp_cl"] * (iref - ic) + p["ki_cl"] * (gd + 1j * gq)
        # v_c^g = e^{j th}(u_pi + ff*v_pcc^c + j X_eq i^c);  v_pcc = a v_c^g + (1-a) E + r_c i
        return (a * ejth * upi + a * 1j * p["Xeq"] * ig + (1 - a) * E + rc * ig) / (1 - a * ff), iref, upi
    vp_g = E + (p["Rg"] + 1j * p["Xg"]) * ig
    ok = False
    for it in range(100):
        vp_new, iref, upi = gmap(vp_g)
        d = abs(vp_new - vp_g); vp_g = vp_new
        if d < 1e-13 * max(1.0, abs(vp_g)): ok = True; break
    if not ok:                                   # fallback: Newton (fsolve) on the 2 real unknowns, residual checked
        z = fsolve(lambda q: [(gmap(q[0] + 1j * q[1])[0] - (q[0] + 1j * q[1])).real, (gmap(q[0] + 1j * q[1])[0] - (q[0] + 1j * q[1])).imag], [vp_g.real, vp_g.imag], xtol=1e-14)
        vp_g = z[0] + 1j * z[1]; vp_new, iref, upi = gmap(vp_g)
        if abs(vp_new - vp_g) > 1e-9: raise RuntimeError("PCC algebraic loop did not converge")
        vp_g = vp_new
    vc_g = ejth * upi + ff * vp_g + 1j * p["Xeq"] * ig
    return dict(vp_g=vp_g, vc_g=vc_g, ig=ig, ic=ic, iref=iref, P=(vp_g * np.conj(ig)).real, Us=abs(vp_g), vq=(vp_g / ejth).imag)


def rhs(x, p, P_ref, U_ref, E, ssdc_u=0.0):
    A_ = algebra(x, p, P_ref, U_ref, E, ssdc_u)
    Xt = p["Xg"] + p["Xeq"]; Rt = p["Rg"] + p["Req"]; ig = A_["ig"]
    dig = (W0 / Xt) * (A_["vc_g"] - E - Rt * ig - 1j * Xt * ig)
    vq = A_["vq"]; dth = p["kp_pll"] * vq + x[3]
    dgam = A_["iref"] - A_["ic"]
    dU = p["ki_U"] * (U_ref - A_["Us"]) if p.get("vctrl", True) else 0.0
    return np.array([dig.real, dig.imag, dth, p["ki_pll"] * vq, dgam.real, dgam.imag, p["ki_P"] * (P_ref - A_["P"]), dU])


def equilibrium(p, P_ref=None, U_ref=None, E=None):
    P_ref = p["P_ref"] if P_ref is None else P_ref; U_ref = p["U_ref"] if U_ref is None else U_ref; E = p["E"] if E is None else E
    # analytic initial guess: PCC phasor with |V| = U_ref delivering P_ref into the grid branch
    best = None
    for d0 in np.linspace(0.1, 1.5, 15):
        g = np.array([P_ref, 0.0, d0, 0.0, 0.0, 0.0, P_ref, 0.3])
        sol, info, ier, msg = fsolve(lambda z: rhs(z, p, P_ref, U_ref, E), g, xtol=1e-13, full_output=True)
        res = np.linalg.norm(rhs(sol, p, P_ref, U_ref, E))
        if res < 1e-9 and (best is None or res < best[1]): best = (sol, res)
    if best is None: raise RuntimeError("no equilibrium")
    return best[0]


def jacobian(p, x0, P_ref=None, U_ref=None, E=None, h=1e-7):
    P_ref = p["P_ref"] if P_ref is None else P_ref; U_ref = p["U_ref"] if U_ref is None else U_ref; E = p["E"] if E is None else E
    n = len(x0); J = np.zeros((n, n))
    for k in range(n):
        e = np.zeros(n); e[k] = h * max(1.0, abs(x0[k]))
        J[:, k] = (rhs(x0 + e, p, P_ref, U_ref, E) - rhs(x0 - e, p, P_ref, U_ref, E)) / (2 * e[k])
    return J


def crit(lam):
    osc = [l for l in lam if l.imag > 1e-6]
    c = max(osc, key=lambda l: l.real / abs(l) if abs(l) > 0 else 0) if osc else max(lam, key=lambda l: l.real)
    return c


def sim_step(p, T=6.0, t_step=2.5, P0=0.9, P1=1.0, fs=2000.0):
    """Nonlinear simulation of the paper's test: P* steps 0.9 -> 1.0 pu at t = 2.5 s (start from the P* = 0.9 equilibrium)."""
    x0 = equilibrium(p, P_ref=P0)
    t = np.arange(0, T, 1 / fs)
    def f(tt, z): return rhs(z, p, P0 if tt < t_step else P1, p["U_ref"], p["E"])
    def big(tt, z): return np.pi - abs(z[2] - x0[2])          # stop if the PLL angle has moved by > pi rad (loss of synchronism)
    big.terminal = True
    sol = solve_ivp(f, [0, T], x0, t_eval=t, method="RK45", rtol=1e-8, atol=1e-10, max_step=5e-4, events=big)
    t = sol.t
    P = np.array([algebra(sol.y[:, k], p, P0 if t[k] < t_step else P1, p["U_ref"], p["E"])["P"] for k in range(len(sol.t))])
    return sol.t, P, sol.status


def main():
    out = dict(reference=dict(citation="G. Wu, H. Sun, B. Zhao, S. Xu, X. Zhang, A. Egea-Alvarez, S. Wang, G. Li, Y. Li, X. Zhou, 'Low-frequency converter-driven oscillations in weak grids: explanation and damping improvement,' IEEE Trans. Power Systems, 36(6), 5944-5947, 2021",
                                   doi="10.1109/TPWRS.2021.3099341", source_of_parameters="Table I, accepted manuscript, https://strathprints.strath.ac.uk/77059/",
                                   note="the accepted manuscript may differ from the published version of record; the published version was not accessed"),
               provenance=PROVENANCE, table_I=TABLE)
    p = pu_params()
    # ---- consistency checks of the published parameter set (DERIVED)
    chk = dict(SCR_from_Rg_Lg=float(1.0 / np.hypot(p["Rg"], p["Xg"])), XR_grid=float(p["Xg"] / p["Rg"]), Xeq_pu=p["Xeq"], Req_pu=p["Req"],
               pll_wn_Hz=float(np.sqrt(p["ki_pll"]) / 2 / np.pi), pll_zeta=float(p["kp_pll"] / (2 * np.sqrt(p["ki_pll"]))),
               current_loop_bw_Hz_from_kp=float(p["kp_cl"] / (p["Xeq"] / W0) / 2 / np.pi), current_loop_R_over_L_check=float((p["ki_cl"] / p["kp_cl"]) / (p["Req"] / (p["Xeq"] / W0))),
               power_loop_ki_pu_over_2pi=float(p["ki_P"] / 2 / np.pi), power_loop_Ti_times_wCL=float(p["kp_P"] / p["ki_P"] * TABLE["wCL"]),
               voltage_loop_ki_times_Xg_over_2pi=float(p["ki_U"] * p["Xg"] / 2 / np.pi), voltage_loop_Ti_times_wCL=float(p["kp_U"] / p["ki_U"] * TABLE["wCL"]))
    out["parameter_consistency_checks"] = chk
    # ---- operating point
    x0 = equilibrium(p); A_ = algebra(x0, p, 1.0, 1.0, 1.0)
    out["operating_point"] = dict(P=float(A_["P"]), Us=float(A_["Us"]), Q=float((A_["vp_g"] * np.conj(A_["ig"])).imag), current_magnitude=float(abs(A_["ig"])),
                                  pcc_angle_deg=float(np.degrees(np.angle(A_["vp_g"]))), residual=float(np.linalg.norm(rhs(x0, p, 1.0, 1.0, 1.0))))
    # ---- R1..R4 : PLL sweep
    rows = []
    for f_pll in [10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0]:
        pp = pu_params(f_pll); xx = equilibrium(pp); lam = np.linalg.eigvals(jacobian(pp, xx)); c = crit(lam)
        osc = sorted([l for l in lam if l.imag > 1e-6], key=lambda l: l.imag)
        rows.append(dict(pll_Hz=f_pll, max_re=float(lam.real.max()), crit_re=float(c.real), crit_f_Hz=float(c.imag / 2 / np.pi), crit_zeta=float(-c.real / abs(c)),
                         oscillatory_modes=[[float(l.real), float(l.imag / 2 / np.pi)] for l in osc]))
    with open(RESJ + "J3_pll_sweep.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["pll_Hz", "max_re", "crit_re", "crit_f_Hz", "crit_zeta", "oscillatory_modes"]); w.writeheader()
        for r in rows: w.writerow({**r, "oscillatory_modes": json.dumps(r["oscillatory_modes"])})
    out["pll_sweep"] = rows
    r11 = [r for r in rows if r["pll_Hz"] == 11.0][0]; r14 = [r for r in rows if r["pll_Hz"] == 14.0][0]
    z = [r["crit_zeta"] for r in rows]
    out["reproduction"] = dict(
        R1_unstable_at_11Hz=dict(result=bool(r11["max_re"] > 0), detail=f"critical mode {r11['crit_re']:.3f} 1/s at {r11['crit_f_Hz']:.2f} Hz"),
        R2_stable_at_14Hz=dict(result=bool(r14["max_re"] < 0), detail=f"critical mode {r14['crit_re']:.3f} 1/s at {r14['crit_f_Hz']:.2f} Hz"),
        R3_damping_increases_with_pll_bw=dict(result=bool(all(np.diff(z) > 0)), detail=f"critical damping {[round(v, 4) for v in z]} for PLL {[r['pll_Hz'] for r in rows]} Hz"),
        R4_frequency_order_of_outer_loop=dict(result=bool(1.0 < r11["crit_f_Hz"] < 15.0), detail=f"critical-mode frequency {r11['crit_f_Hz']:.2f} Hz vs outer-loop bandwidth 6 Hz (qualitative)"))
    # ---- sensitivity of the reproduction to the ASSUMED items
    sens = []
    for lab, kw in [("E = 1.05 pu", dict(E=1.05)), ("E = 0.95 pu", dict(E=0.95))]:
        for f_pll in (11.0, 14.0):
            pp = pu_params(f_pll); pp.update(kw); xx = equilibrium(pp); lam = np.linalg.eigvals(jacobian(pp, xx)); c = crit(lam)
            sens.append(dict(assumption=lab, pll_Hz=f_pll, max_re=float(lam.real.max()), crit_f_Hz=float(c.imag / 2 / np.pi)))
    for lab, zeta in [("PLL zeta = 1.0 (other Table I entry)", 1.0)]:
        for f_pll in (11.0, 14.0):
            pp = pu_params(f_pll, zeta=zeta); xx = equilibrium(pp); lam = np.linalg.eigvals(jacobian(pp, xx)); c = crit(lam)
            sens.append(dict(assumption=lab, pll_Hz=round(f_pll), max_re=float(lam.real.max()), crit_f_Hz=float(c.imag / 2 / np.pi)))
    # explicit modelling-choice variants (all reported, none selected)
    from scipy.optimize import brentq
    def mre(pp):
        xx = equilibrium(pp); lam = np.linalg.eigvals(jacobian(pp, xx)); lam = lam[np.abs(lam) > 1e-9]; return float(lam.real.max()), float(abs(crit(lam).imag) / 2 / np.pi)
    for lab in ["no PCC-voltage feed-forward", "AC-voltage loop disabled (i_q* frozen at the base operating point)"]:
        for f_pll in (11.0, 14.0, 16.0):
            pp = pu_params(f_pll)
            if lab.startswith("no PCC"): pp["vff"] = False
            else:
                xb = equilibrium(pu_params(11.0)); pp["vctrl"] = False; pp["iq_fixed"] = algebra(xb, pu_params(11.0), 1.0, 1.0, 1.0)["iref"].imag
            try: m_, fr = mre(pp); sens.append(dict(assumption=lab, pll_Hz=f_pll, max_re=m_, crit_f_Hz=fr))
            except Exception as e: sens.append(dict(assumption=lab, pll_Hz=f_pll, failed=str(e)[:60]))
    out["assumption_sensitivity"] = sens
    # grid voltage E at which the critical mode crosses the imaginary axis, per PLL bandwidth (POST-HOC sensitivity, not calibration)
    ecross = {}
    for f_pll in (10.0, 11.0, 12.0, 14.0, 16.0):
        def g(E):
            pp = pu_params(f_pll); pp["E"] = E; return mre(pp)[0]
        ecross[str(f_pll)] = float(brentq(g, 1.0, 1.06, xtol=1e-6))
    out["E_at_stability_crossing"] = ecross
    out["E_band_reproducing_R1_and_R2"] = [ecross["14.0"], ecross["11.0"]] if ecross["14.0"] < ecross["11.0"] else None
    # ---- nonlinear time-domain reproduction of Fig. 3 / Fig. 5 (pr = 0)
    ts = {}; td = []
    for f_pll in (11.0, 14.0, 20.0):
        for P0 in (0.9, 0.97, 0.99):
            t, P, st = sim_step(pu_params(f_pll), P0=P0, T=5.0)
            ts[f"t_{int(f_pll)}_{P0}"] = t; ts[f"P_{int(f_pll)}_{P0}"] = P
            seg = lambda a_, b_: float(np.ptp(P[(t > a_) & (t < b_)])) if ((t > a_) & (t < b_)).any() else None
            td.append(dict(pll_Hz=f_pll, P_step_from=P0, P_step_to=1.0, solver_status=int(st), lost_synchronism=bool(st == 1),
                           stopped_at_s=(float(t[-1]) if st == 1 else None), pp_2p6_3p0=seg(2.6, 3.0), pp_4p5_5p0=seg(4.5, 5.0)))
    out["time_domain_step_tests"] = td
    np.savez(RESJ + "J3_timeseries.npz", **ts)
    json.dump(out, open(RESJ + "J3_benchmark.json", "w"), indent=1, default=str)
    print(json.dumps({k: out[k] for k in ["parameter_consistency_checks", "operating_point", "reproduction"]}, indent=1))
    for r in rows: print(r["pll_Hz"], round(r["max_re"], 3), round(r["crit_f_Hz"], 2), round(r["crit_zeta"], 4))
    print(sens); print(out["E_at_stability_crossing"], out["E_band_reproducing_R1_and_R2"]); print(out["time_domain_step_tests"])


if __name__ == "__main__":
    main()

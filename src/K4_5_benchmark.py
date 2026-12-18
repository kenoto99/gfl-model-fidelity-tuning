"""
Stage 4 — K4.5: independent benchmark recovery, G. Wu et al., IEEE Trans. Power Systems 36(6) 2021, doi 10.1109/TPWRS.2021.3099341.
Re-uses the Phase-J3 own implementation (src/J3_benchmark.py: model, pu bases, published Table-I parameters) UNCHANGED and adds
  1. a parameter-provenance table (results/K/K4_Parameter_Provenance.csv): PUBLISHED / DERIVED / ASSUMED with the source location;
  2. the power-loop open-loop transfer function  L(jw) = C_PC(jw) G(jw)  of the full state-space model (loop broken at the active-power
     PI output, all other loops closed), its gain-crossover frequency and phase margin, for PLL 'bandwidth' 10-16 Hz, zeta 0.707 / 1.0,
     grid source voltage E 1.00 / 1.02 / 1.05 pu.  This is the quantity the paper's Fig. 2(c) argument is about (phase margin at
     w_c ~ w_OL_PC = 2 pi 6 rad/s); the paper publishes NO numeric margins, only the sign ('unstable region') and the crossover location.
  3. the critical-mode frequency vs the paper's statement that the outer-loop bandwidth (6 Hz) sets the oscillation frequency;
  4. the two readings of 'PLL bandwidth' (natural frequency of the second-order term vs -3 dB bandwidth) and the zeta ambiguity ('1 0.707').
The paper's own SISO expression (Eq. 1-2) could NOT be transcribed unambiguously from the accepted-manuscript text (fraction layout lost;
units of k2 unclear), so it is NOT re-implemented: an equation reconstructed by guessing would not be an independent benchmark.
No unpublished parameter is tuned.  Everything here is NEWLY COMPUTED with the J3 model.
    python3 -I src/K4_5_benchmark.py -> results/K/K4_Parameter_Provenance.csv, K4_5_loop_margins.csv, K4_5_benchmark.json
"""
import os, sys, json, csv
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
import J3_benchmark as J3

RESK = os.path.join(_HERE, "..", "results", "K") + os.sep
T = J3.TABLE


def provenance_rows():
    p = J3.pu_params()
    R = []
    def add(par, pub, der, asm, src): R.append(dict(parameter=par, published_value=pub, derived_value=der, assumed_value=asm, source_location=src))
    add("Rated power / voltage / frequency", "12 MW / 35 kV / 50 Hz", "", "", "Table I")
    add("Grid impedance Rg, Lg", "0.928 ohm, 295.4 mH", f"Rg {p['Rg']:.5f} pu, Xg {p['Xg']:.5f} pu; SCR = 1/|Zg| = {1 / np.hypot(p['Rg'], p['Xg']):.4f}; X/R = {p['Xg'] / p['Rg']:.1f}", "", "Table I; pu base assumed (see 'pu base')")
    add("SCR", "1.1", f"{1 / np.hypot(p['Rg'], p['Xg']):.4f} from Rg, Lg (consistent)", "", "Table I")
    add("Converter-side Req, Leq", "1.021 ohm, 65 mH", f"Req {p['Req']:.5f} pu, Xeq {p['Xeq']:.5f} pu", "", "Table I")
    add("pu base", "", "", "amplitude-invariant dq, V_base = sqrt(2/3) 35 kV, I_base = (2/3) S_B / V_base (CHECKED: reproduces the published PLL, power-loop and voltage-loop bandwidths)", "not stated")
    add("PLL gains kp, ki", "3.4e-3 rad/(V s), 0.1672 rad/(V s^2)", f"wn = sqrt(ki V_base) = 2 pi {np.sqrt(p['ki_pll']) / 2 / np.pi:.3f} Hz; zeta = kp V/(2 sqrt(ki V)) = {p['kp_pll'] / (2 * np.sqrt(p['ki_pll'])):.3f}", "", "Table I")
    add("PLL 'bandwidth' w_pll", "2 pi 11 rad/s", "equals the NATURAL FREQUENCY of the second-order term (s^2 + 2 zeta w_pll s + w_pll^2); the -3 dB tracking bandwidth of the stand-alone type-2 PLL with zeta 0.703 is "
        f"{11 * np.sqrt(2 * 0.703 ** 2 + 1 + np.sqrt((2 * 0.703 ** 2 + 1) ** 2 + 1)):.1f} Hz", "", "Table I + Eq. (1) form; the paper calls it 'bandwidth' and 'corner frequency'")
    add("PLL damping ratio zeta", "'1  0.707' (two entries, no condition stated)", "0.703 from the published gains", "0.707 used as the base case; 1.0 as a sensitivity", "Table I")
    add("Active-power loop kp, ki", "1.12e-6 A/W, 8.79e-4 A/(W s)", f"ki (pu) / 2 pi = {p['ki_P'] / 2 / np.pi:.3f} Hz (= w_OL_PC); Ti x w_CL = {p['kp_P'] / p['ki_P'] * T['wCL']:.4f}", "", "Table I")
    add("AC-voltage loop kp, ki", "5.17e-4 A/V, 0.41 A/(V s)", f"ki Xg / 2 pi = {p['ki_U'] * p['Xg'] / 2 / np.pi:.3f} Hz (= w_OL_AC); Ti x w_CL = {p['kp_U'] / p['ki_U'] * T['wCL']:.3f}", "acts on i_q* (capacitive for low voltage)", "Table I")
    add("Current loop kp, ki", "51.04 ohm, 801.76 V/(A s)", f"bandwidth kp/Leq = 2 pi {p['kp_cl'] / (p['Xeq'] / J3.W0) / 2 / np.pi:.2f} Hz; ki/kp = Req/Leq x {(p['ki_cl'] / p['kp_cl']) / (p['Req'] / (p['Xeq'] / J3.W0)):.5f} (IMC design)", "decoupling and PCC-voltage feed-forward present", "Table I; structure not stated")
    add("Set points Ps, Us", "1.0 pu, 1.0 pu", "", "Us is the PCC-voltage set point of the AC-voltage loop", "Table I")
    add("Grid source voltage E", "", "", "1.0 pu (DECISIVE: the 11/14 Hz classification depends on it, J3 Sec. 4)", "not stated")
    add("Reactive power / i_q at the operating point", "", f"Q = {J3.algebra(J3.equilibrium(p), p, 1, 1, 1)['vp_g'].imag:.3f}... see K4_5_benchmark.json operating_point", "follows from E, Ps, Us", "not stated")
    add("Network topology", "", "", "converter -> Req + jXeq -> PCC -> Rg + jXg -> ideal source; no shunt capacitor", "Fig. 1 (schematic only)")
    add("Converter delay / sampling", "", "", "none (continuous controller); RTDS time step not published", "not stated")
    add("Model type", "detailed Simulink model + SISO transfer function (Eq. 1-2); RTDS validation", "", "our model: dq average, algebraic network, no PWM", "Sec. II")
    add("Compensator PI+CI (pr)", "Eq. (6)-(8), pr = 0 (PI) and 0.5", "", "only pr = 0 reproduced", "Sec. IV")
    add("Disturbance (Fig. 3 / 5)", "P* step 0.9 -> 1.0 pu at t = 2.5 s", "", "", "Fig. 5 caption / text")
    add("Published numeric results", "none (no eigenvalues, no damping, no margins); qualitative: 11 Hz oscillatory, 14 Hz damped (Fig. 3); unstable region in Fig. 2(c); w_c = w_OL_PC", "", "", "Figs. 2, 3, 5, 7; Eq. (4)")
    return R


def open_loop_P(p, x0, w):
    """L(jw) of the active-power loop: loop broken at the PI output (i_d* injection), P measured at the PCC; all other loops closed."""
    po = dict(p); po["kp_P"] = 0.0; po["ki_P"] = 0.0
    f0 = lambda x, u: J3.rhs(x, po, p["P_ref"], p["U_ref"], p["E"], ssdc_u=u)
    n = len(x0); h = 1e-7; A = np.zeros((n, n)); B = np.zeros(n)
    for k in range(n):
        e = np.zeros(n); e[k] = h * max(1, abs(x0[k])); A[:, k] = (f0(x0 + e, 0.0) - f0(x0 - e, 0.0)) / (2 * e[k])
    B = (f0(x0, h) - f0(x0, -h)) / (2 * h)
    gP = lambda x, u: J3.algebra(x, po, p["P_ref"], p["U_ref"], p["E"], ssdc_u=u)["P"]
    C = np.zeros(n)
    for k in range(n):
        e = np.zeros(n); e[k] = h * max(1, abs(x0[k])); C[k] = (gP(x0 + e, 0.0) - gP(x0 - e, 0.0)) / (2 * e[k])
    D = (gP(x0, h) - gP(x0, -h)) / (2 * h)
    keep = np.ones(n, bool); keep[6] = False                              # the (now decoupled) power-loop integrator state
    A, B, C = A[np.ix_(keep, keep)], B[keep], C[keep]; N = A.shape[0]
    G = np.array([C @ np.linalg.solve(1j * wk * np.eye(N) - A, B) + D for wk in w])
    Cpi = p["kp_P"] + p["ki_P"] / (1j * w)
    return Cpi * G, G


def margins(w, L):
    mag = np.abs(L); ph = np.degrees(np.unwrap(np.angle(L)))
    cross = np.where((mag[:-1] >= 1) & (mag[1:] < 1))[0]
    if len(cross) == 0: return dict(wc_Hz=np.nan, pm_deg=np.nan, n_crossings=0)
    k = cross[-1]; fr = (1 - mag[k]) / (mag[k + 1] - mag[k]); wc = w[k] + fr * (w[k + 1] - w[k]); phc = ph[k] + fr * (ph[k + 1] - ph[k])
    return dict(wc_Hz=float(wc / 2 / np.pi), pm_deg=float(phc + 180.0), n_crossings=int(len(cross)), phase_at_6Hz_deg=float(np.interp(2 * np.pi * 6, w, ph)), gain_at_6Hz=float(np.interp(2 * np.pi * 6, w, mag)))


def main():
    prov = provenance_rows()
    with open(RESK + "K4_Parameter_Provenance.csv", "w", newline="") as f:
        wri = csv.DictWriter(f, fieldnames=list(prov[0])); wri.writeheader(); wri.writerows(prov)
    w = 2 * np.pi * np.logspace(-1, 2.5, 1200); rows = []; out = {}
    p0 = J3.pu_params(); x0 = J3.equilibrium(p0); A_ = J3.algebra(x0, p0, 1, 1, 1)
    out["operating_point_E1"] = dict(P=float(A_["P"]), Us=float(A_["Us"]), Q=float((A_["vp_g"] * np.conj(A_["ig"])).imag), i_mag=float(abs(A_["ig"])),
                                     icd0=float(A_["ic"].real), icq0=float(A_["ic"].imag), k1_paper=float(p0["Xg"] * A_["ic"].imag / A_["Us"]))
    for E in (1.00, 1.02, 1.05):
        for zeta in (0.707, 1.0):
            for f_pll in (10.0, 11.0, 12.0, 14.0, 16.0):
                p = J3.pu_params(f_pll, zeta=zeta); p["E"] = E; x = J3.equilibrium(p); lam = np.linalg.eigvals(J3.jacobian(p, x)); c = J3.crit(lam)
                L, G = open_loop_P(p, x, w); m = margins(w, L)
                rows.append(dict(E=E, zeta=zeta, pll_Hz=f_pll, max_re=float(lam.real.max()), crit_f_Hz=float(c.imag / 2 / np.pi), crit_zeta=float(-c.real / abs(c)),
                                 stable=bool(lam.real.max() < 0), **m))
                print(rows[-1], flush=True)
    with open(RESK + "K4_5_loop_margins.csv", "w", newline="") as f:
        wri = csv.DictWriter(f, fieldnames=list(rows[0])); wri.writeheader(); wri.writerows(rows)
    base = [r for r in rows if r["E"] == 1.0 and r["zeta"] == 0.707]
    out["loop_margins_E1_zeta0707"] = base
    out["checks"] = dict(crossover_near_6Hz=[round(r["wc_Hz"], 2) for r in base], pm_sign_consistent_with_eigenvalues=all((r["pm_deg"] > 0) == r["stable"] for r in rows if np.isfinite(r["pm_deg"])),
                         pm_increases_with_pll_bw=bool(all(np.diff([r["pm_deg"] for r in base]) > 0)), R2_14Hz_positive_PM=bool(base[3]["pm_deg"] > 0))
    out["gate"] = "K5 BENCHMARK GATE: NOT COMPLETED" if not out["checks"]["R2_14Hz_positive_PM"] else "see report"
    json.dump(out, open(RESK + "K4_5_benchmark.json", "w"), indent=1, default=float); print(json.dumps(out["checks"], indent=1), out["gate"])


if __name__ == "__main__":
    main()

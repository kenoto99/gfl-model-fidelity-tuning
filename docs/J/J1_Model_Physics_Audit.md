# J1 — Model and Physical-Validity Audit

**Scope.** The single-converter weak-grid model and the SSDC used in Phases A–F. I read the source code (`src/vsc_model.py`, `ssdc.py`, `tracking.py`, `bridge.py`, `phaseB.py`, `phaseC_td.py`, `phaseF.py`) and ran the new numerical checks in `src/J1_audit_checks.py`, whose results are in `results/J/J1_checks.json`.

**Equations and parameters.** No validated equation or parameter was changed. Where the audit led to a different modelling choice for Phase J (the delay representation and the damping constraints), the change lives only in the new module `src/J_common.py` and is listed under "Modifications" at the end.

**Evidence labels.** NEWLY COMPUTED (J1 checks), REPRODUCED (Phase A–F results), LITERATURE (verified source), NOT VERIFIED.

## 1. Summary

The model's algebra, power convention, small-signal linearisation and dq/abc interpretation are internally consistent; checks C1–C4 pass.

Three problems are material for any publication:
1. **The controller delay is represented by a first-order Padé approximant.** This is inadequate at the 110–170 Hz controller mode. It overstated controller-mode damping in every Phase C–F design and missed instabilities at 3 ms delay (J1-01).
2. **The operating point is unrealistic.** Unity power factor at 1 pu current gives V_pcc = 0.68 pu at SCR 1.25. It also strongly affects the stability boundary (J1-03).
3. **The term "SSCI" is wrong for this phenomenon** under the current IEEE PES classification (J1-15).

The inner-loop delay, current limiting with anti-windup and filtering of the voltage feed-forward are missing (J1-02, J1-04, J1-05). These are realism gaps, to be examined as model variants in J4.

## 2. Issue register

Severity scale:
- **HIGH**: changes a reported conclusion, or blocks publication.
- **MEDIUM**: limits validity or realism.
- **LOW / INFO**: does not affect conclusions.

| ID | File / function (line) | Evidence | Severity | Proposed correction | Status in Phase J |
|---|---|---|---|---|---|
| J1-01 | `ssdc.py::gfix` (l. 26): delay = first-order Padé `(1 − sT_d/2)/(1 + sT_d/2)` | C5 (below): phase error of Padé-1 at 1 ms is 1.5° at 110 Hz and 5.0° at 170 Hz; at 3 ms it is 27–68°. Closed loop, classical adaptive design at SCR 1.25 and 1 ms: min ζ = 0.400 with Padé-1 vs 0.375 with Padé ≥ 3 (converged). The same design at SCR 3.0 gives 0.359. At 3 ms, Padé-1 predicts stability (ζ = 0.073) while the converged model is **unstable** (ζ = −0.009). | **HIGH** | Use Padé order ≥ 3. Order 5 is converged to 3 decimals for T_d ≤ 5 ms in the physical band (C5c). | **Adopted in J2+** (`J_common.controller`, order 5, closed-form coefficients). Phase A–F numbers were not changed. The Phase C–F statement that adaptive designs meet ζ_C ≥ 0.40 is an artefact of the delay model. |
| J1-02 | `vsc_model.py::core` (l. 82–91): converter voltage applied instantly | Inner current control has no computation/PWM delay (typically ~1.5 T_s). This directly affects the high-frequency controller mode. | **HIGH** (realism) | Add an inner-loop delay (Padé, e.g. 1.5/f_sw) as a model variant. | Not implemented in J1/J2; planned as a J4 variant. Conclusions remain conditional on its absence. |
| J1-03 | `vsc_model.py::DEFAULTS` (l. 40–41): i_d* = 1, i_q* = 0 (unity pf, constant current) | C2/C6: V_pcc = 0.685 pu at SCR 1.25 and 0.517 pu at SCR 1.1. Holding \|V_pcc\| = 1 needs i_q* = −0.35 pu at SCR 1.25 (\|i\| = 1.06 pu). Open-loop max Re λ at SCR 1.25 then falls from +15.0 to +1.9 s⁻¹ (still unstable). At SCR 1.4 the mode is more damped (−16.3 → −23.5 s⁻¹). | **HIGH** (realism; changes the stability boundary) | Use operating points with voltage support (Q–V control or a scheduled i_q*), within a current limit. | Not changed in J2 (the comparison stays on the established model). The voltage-support operating point is planned as a J4 variant; `J_common.plant` already accepts `iq0`. |
| J1-04 | `vsc_model.py::core`; `phaseF.py::sim_td` (l. 119) | No converter current limit; the inner PI has no anti-windup. Only the SSDC output is clipped (±0.10 pu). Earlier corner cases exceeded \|i\| = 1.1 pu (Phase F) without any limit acting. | MEDIUM | Add a current-magnitude limit with prioritisation and back-calculation anti-windup. | J4 (nonlinear simulations). Cases above the limit are reported as limitations, not as successes. |
| J1-05 | `vsc_model.py::core` (l. 86): `+ v_pcc^c` feed-forward without filter | Unfiltered voltage feed-forward is known to shape weak-grid behaviour (NOT VERIFIED here: literature to be checked in J5). | MEDIUM | Add a first-order LPF on the feed-forward as a variant and report its effect. | J4 variant. |
| J1-06 | `vsc_model.py::core` (l. 89–90) | SRF-PLL acts on unfiltered v_q; the SSDC uses the internal PLL state δω. | LOW | Model a PLL input filter if hardware uses one. | Noted. |
| J1-07 | `vsc_model.py` (docstring) | Ideal DC source: no DC-link, battery or DC–DC dynamics. | MEDIUM (BESS-specific) | State it as an assumption. A DC-link model is needed if DC-side interaction is claimed. | Stated as an assumption. |
| J1-08 | `vsc_model.py::core` (l. 86): decoupling jX_f i^c at nominal frequency | C7: the neglected term is bounded by \|δω\|·X_f·\|i\| ≤ 0.005 pu over all stable Phase F sag runs. | LOW | none | Accepted. |
| J1-09 | `vsc_model.py::make_params` (l. 62–63): K_pi = α_c L_f, K_ii = K_pi ω_z | C3: closed-loop current poles are −1127 and −140 s⁻¹ (exact roots of s² + (α_c + R_f/L_f)s + α_c ω_z), not −α_c = −1257 and −ω_z = −126 as the names suggest. The PLL pair −110 ± j190.6 matches the design (ω_n = 2π·35, ζ = 0.5) within 0.1 %. | LOW (documentation) | Describe α_c as a gain parameter, not a bandwidth. | Documented. |
| J1-10 | `vsc_model.py::make_params` (l. 64–65): PLL gains normalised by E = 1 | The SRF-PLL loop gain scales with V_pcc, so at SCR 1.25 (V = 0.68 pu) the effective PLL design differs from the nominal ω_n, ζ. This is analytical and is part of the weak-grid mechanism, not an error. | INFO | Report the effective PLL parameters at each operating point. | Noted. |
| J1-11 | `vsc_model.py::make_params` (l. 55): \|Z_g\| = 1/SCR, X/R = 10 | SCR is the short-circuit capacity at the PCC over the converter rating, with E = 1 pu. This is consistent with the conventional definition. | INFO | — | PASS |
| J1-12 | `vsc_model.py::core` (l. 94): S = v_pcc · conj(i) | C2: P_pcc − P_E = R_g\|i\|² and Q_pcc − Q_E = X_g\|i\|² to ≤ 3e-16. P > 0 means injection into the grid (BESS discharging). | — | — | PASS |
| J1-13 | `vsc_model.py::core` (l. 86–87): algebraic elimination of v_pcc | C1: equals E + Z_g i + (X_g/ω_b) di/dt to 7e-15 for 20 random non-equilibrium states. | — | — | PASS |
| J1-14 | interpretation (report A §2) | C4: a nonlinear simulation plus FFT of the phase-a current gives peaks at 10.7 and 89.3 Hz for f_dq = 39.3 Hz at SCR 1.4 (predicted f₀ ∓ f_dq = 10.7 / 89.3 Hz). At SCR 2.0 it gives 12.2 / 88.7 Hz vs 11.4 / 88.6 Hz predicted (resolution ≈ 1.4 Hz). The mode is a coupled sub/super-synchronous pair in abc. | — | Report both abc components, never the dq frequency alone. | PASS (was NOT VERIFIED in Phase A) |
| J1-15 | terminology (reports A–F, title) | LITERATURE: Hatziargyriou et al. (2021) classify SSCI (the ERCOT/Xcel DFIG + series-capacitor events) under **electrical resonance stability**. PLL-driven oscillations in weak grids (example given: SCR < 2, 20–40 Hz) fall under **slow-interaction converter-driven stability**. There is no series capacitor and no induction machine in this model. | **HIGH** (framing) | Replace "SSCI" with "PLL–weak-grid converter-driven oscillation (slow-interaction converter-driven stability)". "Sub-synchronous oscillation (SSO)" may be used for the abc-frame symptom. | Adopted in all Phase J documents. |
| J1-16 | linear vs nonlinear consistency | REPRODUCED (Phase A): relative error 0.1–2.1 % for 0.2 % ΔE / 0.5 % Δi_d* steps, scaling linearly with amplitude (0.10 % at 0.05 % ΔE), i.e. second-order nonlinearity. NEWLY COMPUTED for the Padé-5 controller: J2 nonlinear stage (J2 report §6). | — | — | PASS |
| J1-17 | `phaseB.py::simulate` (l. 125) | P_pcc evaluated with the un-modulated i_d* (erratum found in Phase D, `results/phaseB_td_erratum.json`). | MEDIUM (affects Phase B §6 table only) | Use the modulated reference (as in Phase C/F/J code). | Corrected values documented. `phaseB.py` is kept unchanged so it still reproduces the delivered file. |
| J1-18 | report A §4 | Equilibrium exists down to SCR = sin(atan(X/R)) = 0.995, not 1.1 (`results/phaseA_equilibrium_erratum.json`). | LOW | Correct the sentence. | Documented. |
| J1-19 | `tracking.py::baseline_modes` (l. 41–42): Im λ > 150 rad/s, f < 80 Hz | The classifier fails below SCR ≈ 1.1 and for slow PLLs (Phase F). | MEDIUM | Use inequality constraints on all modes in a band, which needs no classification. | **Adopted in J2** (band-based constraints). Tracking is used for reporting only. |
| J1-20 | `bridge.py::build_system` | Equality targets (ζ_P = 0.55, ζ_C = 0.40) drive the controller-mode damping down to 0.40 at strong grids (Phase F §7a). | **HIGH** (design philosophy) | Use inequality constraints with a max-min robust objective. | **Replaced in J2.** The Phase C equality method is kept as a comparator only. |
| J1-21 | `bridge.py::admissible`: guard Re λ ≤ −1 | Always set by the washout pole (≈ −2 s⁻¹), so the guard is uninformative. | MEDIUM | Add damping constraints on all modes plus a delay margin. | Adopted in J2 (guard kept, plus damping constraints, delay margin reported). |
| J1-22 | `phaseF.py::sim_td` (l. 115–136): stop at \|δω\| > 10 Hz; no limits | Divergent runs in a plant without limits are not physical trajectories. | INFO | Report as instability only. | Kept as is. |

## 3. Numerical checks (NEWLY COMPUTED, `results/J/J1_checks.json`)

**C1 — PCC voltage elimination.** The maximum error is 7.4e-15 over 20 random states.

**C2 — Power balance.** At SCR 1.25 / 1.5 / 2.0 / 3.0, V_pcc = P_pcc = 0.685 / 0.815 / 0.917 / 0.977 pu with Q_pcc = 0. Active and reactive balance close to ≤ 3.3e-16.

**C3 — Stiff-grid limit (SCR 1000).**
- Current-loop poles: −1127.0, −1126.2, −140.1, −140.1 s⁻¹.
- PLL poles: −109.94 ± j190.55 s⁻¹. Design value: −109.96 ± j190.45 s⁻¹.

**C4 — dq ↔ abc mapping.**

| SCR | f_dq (Hz) | predicted abc (Hz) | FFT peaks (Hz) |
|---|---|---|---|
| 1.4 | 39.29 | 10.71 / 89.29 | 10.68 / 89.26 |
| 2.0 | 38.63 | 11.37 / 88.63 | 12.21 / 88.65 |

**C5 — Delay representation.** Phase error (deg) of the Padé approximant relative to e^{−sT_d}, at the controller-mode frequencies:

| T_d | f (Hz) | Padé-1 | Padé-2 | Padé-3 | Padé-5 |
|---|---|---|---|---|---|
| 1 ms | 110 / 170 | 1.47 / 4.99 | 0.012 / 0.10 | 4e-5 / 9e-4 | < 1e-7 |
| 2 ms | 110 / 170 | 9.9 / 28.6 | 0.36 / 2.6 | 0.005 / 0.10 | < 3e-5 |
| 3 ms | 110 / 170 | 26.7 / 67.5 | 2.3 / 13.9 | 0.08 / 1.3 | 2e-5 / 0.0016 |
| 5 ms | 110 / 170 | 78.1 / 167.1 | 18.3 / 71.4 | 2.0 / 20.2 | 0.004 / 0.28 |

Closed-loop minimum damping below 400 Hz versus Padé order. Order 1 is the Phases B–F model; orders 3–8 agree to 3 decimals.

| design (SCR) | T_d | Padé-1 | Padé-3 | Padé-5 | Padé-8 |
|---|---|---|---|---|---|
| classical adaptive (1.033, −4.10°) at 1.25 | 1 ms | 0.400 | 0.375 | 0.375 | 0.375 |
|  | 3 ms | 0.073 | −0.009 (unstable) | −0.009 | −0.009 |
| Phase B fixed (0.825, 0°) at 1.25 | 1 ms | 0.441 | 0.416 | 0.416 | 0.416 |
|  | 3 ms | 0.136 | 0.044 | 0.044 | 0.044 |
| classical adaptive (1.688, +13.92°) at 3.0 | 1 ms | 0.400 | 0.359 | 0.359 | 0.359 |
| Phase F robust fixed (1.80, −26°) at 1.25 | 1 ms | 0.466 | 0.448 | 0.448 | 0.448 |
|  | 3 ms | −0.012 | −0.073 | −0.073 | −0.073 |

Padé-1 inside `J_common` reproduces the Phase B closed-loop eigenvalues to 1.7e-12. The poles of the Padé-5 approximant itself lie above 460 Hz for T_d ≤ 2.5 ms (ζ = 0.55). Damping constraints are therefore applied only below 400 Hz.

**C6 — Operating point.**

| SCR | V_pcc at unity pf (pu) | i_q* for \|V_pcc\| = 1 | Q (pu) | \|i\| (pu) | open-loop max Re λ, unity pf → V = 1 (s⁻¹) |
|---|---|---|---|---|---|
| 1.1 | 0.517 | −0.449 | 0.449 | 1.096 | +66.6 → +40.2 |
| 1.25 | 0.685 | −0.352 | 0.352 | 1.060 | +15.0 → +1.9 |
| 1.4 | 0.775 | −0.289 | 0.289 | 1.041 | −16.3 → −23.5 |
| 2.0 | 0.917 | −0.157 | 0.157 | 1.012 | −70.1 → −70.9 |
| 3.0 | 0.977 | −0.068 | 0.068 | 1.002 | −93.2 → −93.2 |

**C7 — Nominal-frequency decoupling.** The largest \|δω\| over stable Phase F sag runs is 0.033 pu. The neglected voltage term is ≤ 0.005 pu.

## 4. Consequences for earlier results

- Every Phase C–F statement that a design "meets ζ_C ≥ 0.40" or "ζ_C = 0.40" relied on the first-order Padé delay. With an adequate delay model the classical adaptive designs reach about 0.36–0.38 (J1-01).
- The Phase F delay-robustness results at 3–5 ms are qualitatively right (instability at large delay) but quantitatively unreliable. The Phase F robust fixed design (1.80, −26°) is unstable at 3 ms with the corrected model, as before.
- The stability boundary SCR ≈ 1.31 belongs to the unity-power-factor operating point. With voltage support the open-loop instability at SCR 1.25 is much weaker (J1-03), so the "weak-grid" difficulty partly reflects this modelling choice.

## 5. Modifications made in Phase J (all recorded)

| item | where | why |
|---|---|---|
| Order-5 Padé delay with closed-form coefficients | `src/J_common.py::pade_coeffs`, `controller` | J1-01. Order 1 is kept available (`npade=1`) and reproduces Phases B–F exactly. |
| Inequality damping constraints on all oscillatory modes below 400 Hz, with ζ ≥ 0.55 below 80 Hz (dq) | `src/J_common.py::damping_metrics` | J1-19, J1-20, J1-21. No mode tracking needed. This is stricter than the Phase C tracked-mode targets because it applies to *every* low-frequency mode. |
| Exact modal-decomposition linear sag simulation | `src/J_common.py::linear_sag` (checked against expm time-stepping to ≤ 3e-12) | Speed for multi-objective metrics. |
| Delay-margin bisection | `src/J_common.py::delay_margin` | Delay-robustness constraint/objective (J2). |

The plant equations and parameters are unchanged.

## 6. Reference (verified)

- N. Hatziargyriou et al., "Definition and Classification of Power System Stability – Revisited & Extended," *IEEE Trans. Power Systems*, vol. 36, no. 4, pp. 3271–3281, 2021, doi: 10.1109/TPWRS.2020.3041774. Bibliographic data: ASU research portal. Classification statements: the NSF Public Access Repository copy (par.nsf.gov/servlets/purl/10232629), sections on resonance stability and converter-driven stability.

## 7. Gate J1 (self-assessed)

| criterion | status |
|---|---|
| code, equations, parameters, equilibrium, Jacobian and simulation outputs inspected | DONE |
| every issue has a file/function, evidence, severity and correction | DONE (22 items) |
| no silent changes; every modification recorded | DONE (§5) |
| model physically validated against an independent benchmark | **NOT VERIFIED** (task J3) |

**Gate J1: PASSED as an audit.** It found three HIGH-severity modelling issues. One (the delay model) is corrected for Phase J. Two (inner-loop delay and operating point) are deferred to J4 as model variants. Results from J2 remain conditional on those.

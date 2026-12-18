# N2.1–N2.2 — Filter-fidelity models: derivation, verification and parameters

Code: `src/N2_model.py` (class `CutN2`, a plant-selectable extension of `M_model.CutM`; the controller, PLL, SSDC, predictor and feed-forward code paths are those of Phase M, unchanged). Checks: `src/N_tests.py` (→ `results/N/N_unit_tests.json`, 19/19 passed). Parameters and their provenance: `results/N/N2_Parameter_Provenance.csv`.

## 1. Topologies and definitions

All quantities are per-unit on S_b = 1 MVA, V_LL = 690 V, ω_b = 2π·50 rad/s (B_c = ω_0 C Z_b), in the dq frame rotating at the nominal frequency with the grid EMF E on the d axis; three-phase balanced quantities are complex numbers d + jq.

| model | topology (converter → grid) | states added | measured voltage for PLL / feed-forward | controlled / limited current | reported P, Q |
|---|---|---|---|---|---|
| **L** (reference, = Phase M) | X_f, R_f — PCC — X_g, R_g — E | — (i_g 2) | PCC voltage v_p (algebraic divider) | i_g | v_p · conj(i_g) |
| **C** (L + shunt capacitor) | X_f, R_f — PCC node with B_c to ground — X_g, R_g — E | v_c (2), i_2 (2) | capacitor = PCC voltage v_c | converter current i_1 | v_c · conj(i_2) |
| **LCL** | X_1, R_1 — capacitor node (B_c in series with R_d) — X_2, R_2 — PCC — X_g, R_g — E | v_c (2), i_2 (2) | capacitor-node voltage v_n = v_c + R_d (i_1 − i_2) (standard capacitor-voltage measurement) | converter current i_1 | v_n · conj(i_2) |

"Converter current" = i_1 (the current through the converter-side inductor, the one the current controller regulates and the one the 1.1 pu limit applies to); "grid current" = i_2 (through the grid-side inductor and the grid). In the L model they coincide. In the LCL model the PCC proper lies after X_2; its voltage v_pcc = v_n − (R_2 + jX_2) i_2 − (X_2/ω_b) di_2/dt is reported (`aux["Vpcc"]`) but not used by the controller (a capacitor-voltage-measured LCL converter; the PCC-measured variant is a different design and is not claimed).

Not every converter uses an LCL filter: the L model remains the reference, the C model represents an L-filtered converter whose PCC carries a shunt capacitance (filter capacitor bank, cable charging, plant collector capacitance), and the LCL model represents a converter with a full LCL filter.

## 2. Equations

With ω_b scaling (d/dt of pu quantities):

L model (Phase M, unchanged): X_t di_g/dt = ω_b (v_act − E − R_t i_g − j X_t i_g), X_t = X_f + X_g, R_t = R_f + R_g; v_p = a v_act + (1 − a) E + (R_g − a R_t) i_g, a = X_g/X_t.

C model:
- converter loop: X_f di_1/dt = ω_b (v_act − v_c − R_f i_1 − j X_f i_1)
- capacitor node (KCL): dv_c/dt = (ω_b/B_c)(i_1 − i_2) − j ω_b v_c   [from C dv/dt = i_1 − i_2 − jω_0 C v in SI]
- grid loop: X_g di_2/dt = ω_b (v_c − E − R_g i_2 − j X_g i_2)

LCL model: as C with X_f → X_1, R_f → R_1, v_c → v_n = v_c + R_d (i_1 − i_2) in both inductor equations, X_g → X_2 + X_g, R_g → R_2 + R_g.

Controller-to-plant interface: the controller's inductance parameter L_ctrl — used in K_pi = 2π f_c L_ctrl, K_ii = K_pi 2π f_z, the decoupling term j X_ctrl i_fb and the predictor term T_p ω_b/X_ctrl — is the converter-side inductance of the plant the controller is commissioned on: X_f for L and C, X_1 for LCL. A design is specified by bandwidths (f_c, f_z, …), so the gains follow the hardware; this is the only place where the plant enters the controller. The PCC feed-forward gain g, R_v, the PLL and SSDC chains are unchanged.

Delays: the inner delay T_di (computation + PWM) remains on the applied voltage v_act = v_cmd(t − T_di), the SSDC delay T_d on the SSDC chain; both are exact in the characteristic function (`K_cutmodel._Ms`) and are seeded with Padé (7, 11) as in N1.

Switching: not in the linear model; the independent switching EMT of N3 implements the same three topologies (`src/N3_emt.py`, `network()`).

## 3. Verification (N_tests.py, N2_model.check_laws)

| check | result |
|---|---|
| "L" option identical to CutM | Jacobian A and feed-through D bit-identical (max |Δ| = 0) |
| state dimension | L: 9 + n_pf + n_notch + n_lead; C and LCL: + 4 (v_c, i_2); verified by construction (`nx`) and by the equilibrium solve |
| KCL at the capacitor node, KVL of the converter and grid loops | residuals 1e-17 at the equilibrium and at a random state (`check_laws`) |
| energy / power balance P_conv = P_source + losses + dW/dt, W = (X_1|i_1|² + X_g2|i_2|² + B_c|v_c|²)/(2ω_b) | residual ≤ 3e-16 |
| equilibrium | fsolve residual 1e-13–1e-12 for every (model, SCR 1.25/3/5) tested; i_1 = the reference current (|i_1| = 1.0000); the capacitor supplies j B_c v_c so that |i_2| differs by up to 1.7 % (C05, SCR 1.25) and the capacitor-node voltage rises to 1.046 pu (C05, SCR 1.25) / 1.010 (SCR 5) because the Phase-M current references (voltage-support dispatch for the L plant) are kept — the N2 comparison evaluates the same controller with the same references on the different plants; re-dispatching i_q is a change of operating point and is not done |
| per-unit base | all three models share S_b, V_b, ω_b; the SI EMT (N3) uses the same base; L_b = Z_b/ω_b, C_b = 1/(ω_b Z_b) |
| initialisation consistency | the N2 equilibrium is seeded from the Phase-M L-model equilibrium (i_1 = i_g + j B_c v_p, v_c = v_p, i_2 = i_g) and refined; the N3 EMT starts from zero states with the soft start of Phase L and reaches its own steady state |

## 4. Resonance frequency

For the lossless network the eigenfrequency equals the formula with the grid inductance added to the grid-side branch:

f_res = f_0 · sqrt((X_1 + X_2 + X_g) / (X_1 (X_2 + X_g) B_c))   (verified against the eigenvalues of the lossless network to 1e-9 relative, `f_res_Hz`),

whereas the textbook stiff-grid expression f_res = (1/2π) sqrt((L_1 + L_2)/(L_1 L_2 C)) = 1225 Hz for X_1 0.10 / X_2 0.05 / B_c 0.05 over-estimates the in-grid resonance by 46–64 % (748 Hz at SCR 1.25, 794 Hz at SCR 3, 837 Hz at SCR 5). For the C model (X_2 = 0) the textbook formula does not apply; the in-grid resonance is 629/696/765 Hz (B_c 0.05) and 1407/1556/1710 Hz (B_c 0.01) at SCR 1.25/3/5. The grid impedance, the resistances and — above all — the converter control (predictor feed-through, feed-forward, delay) move the closed-loop resonance; N2.3 therefore quantifies the closed-loop modes with the exact-delay root finder and never uses the formula as a stability statement.

## 5. Parameters (classification in `N2_Parameter_Provenance.csv`)

Published design rules (Liserre, Blaabjerg, Hansen 2005, DOI 10.1109/TIA.2005.853373): capacitor ≤ 5 % of rated reactive power → B_c = 0.05; resonance between 10 f_0 and f_s/2 (satisfied: 748–1225 Hz within 500–2500 Hz); passive damping ≈ one third of the capacitor impedance at resonance → R_d ≈ 0.27 → 0.3 pu. Derived: X_1 = 0.10, X_2 = 0.05 so that X_1 + X_2 equals the reference L (0.15) and the fundamental-frequency coupling to the grid is unchanged; R_1, R_2 at the reference resistance per unit reactance. Assumed/illustrative: B_c = 0.01 and 0.02 (small capacitances, sensitivity only). Inherited from Phases A–M (assumed): X_f, R_f, limits, f_s = 5 kHz, T_d = 1 ms. No parameter was measured; no manufacturer datasheet was used.

## 6. Well-posedness with a capacitor

With any capacitor at the measurement node the PCC voltage becomes a state and the algebraic path v_act → v_pcc → v_cmd of the L model disappears; the feed-through reduces to the predictor's own path,

D11 = (−K_pi + j X_ctrl − R_v) · T_p ω_b / X_ctrl,  |D11| ≈ 2π f_c T_p · sqrt(1 + ((X_ctrl + R_v)/K_pi)²),

independent of the grid — i.e. exactly the stiff-grid limit of the L-model feed-through. Consequently every design whose stiff-limit ρ exceeds 1 is ill-posed (neutral chain with Re s = ln ρ / T_di > 0) on any plant with a capacitor, however small (N0 pilot: all Phase-M winners except BASE SSDC_F; N2.3 reports the N1 winners). This is the physical reason why the stiff-limit ρ is reported for every design (N2.4).

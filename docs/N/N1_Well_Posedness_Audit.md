# N1.2 — Well-posedness audit of the converter–controller interconnection

Scripts: `src/N1_objective.py` (`D11`, `wellposed`), `src/N0_audit.py` §4, `src/N1_wellposed_audit.py`, `src/N_tests.py`. Results: `results/N/N0_wellposedness_reproduction.csv`, `N1_wellposedness.csv`, `N1_wellposedness_summary.json`, `N_unit_tests.json`.

## 1. Where the algebraic loop is

The delay-free part of the model (plant + current PI + PLL + SSDC filters), linearised with the delay channels cut open, is

ẋ = A x + B u_d,  y_d = C x + D u_d,  u_d(t) = diag(e^{−sT_di}, e^{−sT_di}, e^{−sT_d}) y_d,

with u_d = [Re v_act, Im v_act, y_dly] (delayed converter voltage, delayed SSDC signal) and y_d = [Re v_cmd, Im v_cmd, y_lpf]. The delay-free part itself has **no** algebraic loop (the inputs u_d are delayed signals), so the ordinary state-space form is exact and no descriptor form is needed for it. The only algebraic loop is

u_d(t) = D u_d(t − T) + C x(t − T),

a **neutral** (difference) equation. Its characteristic roots at large |s| approach the roots of det(I − D e^{−sT}) = 0, i.e. Re s → ln ρ / T with ρ the spectral radius of the feed-through acting on the delayed channels. The interconnection is well-posed as a stable system — "strongly stable" in the sense of Hale & Verduyn Lunel (1993) and Michiels & Niculescu (2007, DOI 10.1137/1.9780898718645) — if and only if the difference operator is exponentially stable for every phase of the delays: sup_θ ρ(D diag(1, 1, e^{jθ})) < 1. The third row of D is identically zero (the SSDC delay input is a filter state, not an algebraic function of u_d), so the supremum equals ρ(D11), D11 = the 2 × 2 block v_act → v_cmd.

Return-difference form: I − D_p D_c with the plant feed-through D_p (v_act → v_pcc, the algebraic divider of the L model) and the controller feed-through D_c (v_pcc, v_act → v_cmd through the predictor and the feed-forward) is exactly I − z D11 for the delay phasor z = e^{−sT_di}. For this 2 × 2 block (the real representation of a complex scalar d, hence normal) the smallest singular value over the unit circle is |1 − |d||. *Corrected after review N4-11:* this is positive also when ρ > 1, so "σ_min > 0 on |z| = 1" is **not** the well-posedness condition. The correct statement is: I − z D11 must be nonsingular on the **closed unit disc** |z| ≤ 1 (z = e^{−sT} with Re s ≥ 0), i.e. 1/|d| > 1 ⇔ ρ(D11) < 1; the reported margin is 1 − ρ(D11), the distance of the singularity z = 1/d from the unit circle. No scalar threshold is involved; the Phase-M penalty 10·max(0, |D|max − 0.9) is not used.

## 2. Closed form

From `CutK4.f` (predictor i_fb = i_c + T_p ω_b/X_f (v_act − v_pcc − R_f i_c − jX_f i_c); v_cmd = K_pi(i* − i_fb) + g v_pcc + jX_f i_fb − R_v i_fb; v_pcc = a v_act + (1 − a)E + …):

D11 = (−K_pi + jX_f − R_v) · T_p ω_b / X_f · (1 − a) + g a,  a = X_g/(X_f + X_g), K_pi = 2π f_c X_f/ω_b.

Verified against the numerical G[3] to ≤ 4e-9 (5 SCRs × 8 Phase-M designs, `N0_pilot.json`; 39 N1 winners × 54 nominal hold-out cases, ≤ 2.5e-9, `N1_wellposedness_summary.json`). Limits: weak grid (a → 1) |D11| → g; stiff grid (a → 0) |D11| → 2π f_c T_p √(1 + ((X_f + R_v)/K_pi)²) — the predictor's self-loop. |D11| is convex in a, so its maximum over an SCR interval lies at an end point (checked on a 60-point grid, `N_tests.py`).

With a capacitor at the PCC (N2 models C and LCL) v_pcc is a state, the plant feed-through D_p vanishes and D11 equals the stiff-grid value for every SCR (`N2_Filter_Model_Derivation.md` §6; numerical check 0.90779 vs closed form 0.90779).

## 3. Reproduction of the Phase-M failure (N0)

Pre-registered EXP winners: ρ(D11) = 0.90 at SCR 4 (σ_min 0.10, ill-conditioned) and 1.13–1.15 at SCR 5 (singular for some delay phase). At SCR 5 the argument principle (R = 2π·20 kHz) counts 24 right-half-plane roots; Newton from chain seeds finds them at Re s ≈ 390–450 s⁻¹ (predicted ln ρ/T_di = 408–464 s⁻¹) at 1.5–8 kHz. The Phase-M exact-delay check (Newton from Padé seeds below 1.5 kHz) found none. The Padé-5 model reported max Re = 8.4·10⁵ s⁻¹ — a spurious real pole of the near-singular W = (I − D_pade D)⁻¹, i.e. the right classification for the wrong reason. Every Phase-M winner except BASE SSDC_F has ρ > 1 at the stiff limit (M1 SF_ALL 1.31, M2c 1.74–1.80, M2/M3 3.7–3.85).

## 4. The constraint in Phase N and what it did

Constraint (frozen): ρ(D11) < 1 at SCR 1.1 and SCR 5 (the declared envelope; X/R 10). Violation: penalty 1 + 10(ρ − 1), every case scored ζ = −1, evaluation counted infeasible. The stiff-limit ρ and the SCR at which ρ crosses 1 are reported, not constrained.

| quantity | value |
|---|---|
| fraction of the EXP design space (20 000 uniform designs) ill-posed on SCR [1.1, 5] | 3.7 % (+ 4.3 % with σ_min < 0.1) |
| fraction of the EXP design space ill-posed at the stiff limit | 56 % |
| fraction of the BASE design space ill-posed on SCR [1.1, 5] / at the stiff limit | 0 % / 4.7 % |
| all 62 N1 run records (DE, CMA, NM; final audit): max ρ over SCR [1.1, 5] | 0.562 (an infeasible CMA run, s4005); 0.286 among the six training-selected winners |
| N1 run records ill-posed at the stiff limit | 15 of 62; lowest crossing SCR 10.9 |
| hold-out cases (192 per winner, incl. X/R 3–30, X_f ±15 %, gain ±20 %, T_p error ±30 %) with σ_min < 0.1 or ρ ≥ 1 | 0 |

So, once instability of the full exact spectrum is penalised, the optimiser stays far from the well-posedness boundary on its own: the corrected objective (which sees the neutral chain below 2.5 kHz, ζ ≈ −ln ρ/(2π f T_di)) already pushes ρ down to 0.07–0.39 in the winners, because the chain's damping at 2–2.5 kHz is the limiting mode of every hold-out case with T_di = 600 µs. The well-posedness constraint was binding only for random/early designs (and for 3.7 % of the design space), never at an optimum. Fifteen of the 62 N1 run records would still be ill-posed on a sufficiently stiff grid (lowest crossing SCR 10.9) (or on any plant with a PCC capacitor — N2); this is reported as a practical-feasibility limitation (N2.4).

## 5. Singular, ill-conditioned or infeasible interconnections — complete list

* Phase-M pre-registered EXP winners (4 designs, 10 seeds each): singular at SCR 5 (ρ 1.13–1.18), ill-conditioned at SCR 4 — reproduced (`N0_wellposedness_reproduction.csv`).
* Phase-M M2c winners: ill-posed for SCR > 14.8 / 15.6 and on every plant with a PCC capacitor.
* Phase-M BASE SF_ALL winner: ill-posed for SCR > ≈ 20 and with any PCC capacitor; BASE SSDC_F winner: well-posed for every SCR (ρ_stiff 0.86) but unstable with a capacitor for other reasons (N2).
* N1 run records: none ill-posed in the envelope or the hold-out; 15/62 ill-posed at the stiff limit (listed in `N1_wellposedness.csv`, column `rho_stiff`).
* Infeasible evaluations during the N1 searches: counted in `N1_All_Runs.csv` (`n_infeasible`, all causes together; the per-cause split was not recorded by the frozen optimiser and is not reconstructed).

## 6. Addendum: the condition also holds for the sampled implementation

The sampled-data model (`N1_discrete.py`) of the Phase-M EXP SF_ALL winner becomes unstable exactly where ρ(D11) crosses 1 or slightly earlier: max |z| = 0.9996 (stable) at SCR 4 / 300 µs, 1.009 at SCR 4 / 500 µs (ρ 0.904), 1.048 at SCR 4.5 (ρ 1.032), 1.09–1.11 at SCR 5 (ρ 1.149), 1.16–1.21 at SCR 6. For the discrete loop u[k] = D u[k − n] the corresponding roots satisfy |z| = ρ^{1/n} — instability for ρ > 1 in both representations. The well-posedness condition is therefore a genuine (necessary) stability condition of the sampled converter, not an artefact of the continuous delay model; in the sampled model it is not sufficient (instability at ρ = 0.90 with T_di = 500 µs), consistent with the EMT finding that near-Nyquist modes are less damped than the continuous model predicts (N1_Corrected_Objective §6).

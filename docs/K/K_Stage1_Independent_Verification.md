# K Stage 1 (K1, K2) — Independent Verification

**Author:** independent verifier agent (not the author of K1/K2). **Date:** 2026-10-09.
**Scope:** `docs/K/K1_Baseline_Reproduction.md`, `docs/K/K2_Inner_Delay_Sweep.md`, the code in `src/K_cutmodel.py`, `src/K2_*.py`, `src/K1_*.py`, and the data in `results/K/`.
**Method:** code reading, re-reading the saved files, and short new computations (scratch scripts, about 1 min CPU in total). No existing file was modified.

## Verdict

**Stage-1 gates K1/K2: CONFIRMED WITH CORRECTIONS.**

The numerical core is sound:
- the exact-delay method;
- the cut model's equivalence to J4;
- the SCR boundaries;
- the J3-SSDC defect diagnosis and its corrected eigenvalues.

Corrections needed:
- One K1 conclusion is overstated: the "survives with SSDC" claim (§4 below).
- One K2 list of findings is factually wrong: the crossing delays in Finding 2 (§3 below).
- One K2 mechanism attribution (M3) is overstated (§5 below).
- One validation statistic is not evidence: the winding residual (§1 below).

All four must be fixed before K3 (§6).

---

## 1. Exact-delay method (Task 1)

### 1a. Is M(s) correct?

M(s) = [[sI − A, −B], [−E C, I − E D]].

Eliminating u gives det M = det(sI − A) · det(I − E(s)H(s)), with H = C(sI − A)⁻¹B + D. This is the correct characteristic function for u = E(s)y.

The derivative used by `newton` is also correct:
- d/ds(−e^{−sT}C) = T e^{−sT} C;
- the step is 1/tr(M⁻¹M′), which is the Newton step on det M.

The Padé closed-loop assembly (`pade_cl`, with W = (I − D_d D)⁻¹) was re-derived and is correct.

### 1b. Independent root check

My check used a different factorisation: det(I − E H)·det(sI − A), evaluated with explicit transfer matrices and solved with my own secant iteration. I also computed the singular values of M at the root.

| Case | Newton (K code) | own secant | \|diff\| | σ_min/σ_max of M at root (at s + 10⁻³) |
|---|---|---|---|---|
| no SSDC, SCR 1.25, 300 µs | 32.636463 + j247.850980 | same | 2e-13 | 9e-18 (3e-10) |
| A2*, SCR 2.0, 300 µs | −35.701431 + j656.676948 | same | 1e-13 | 5e-18 (2e-10) |
| classical table, SCR 1.6, 150 µs | 13.231430 + j823.199549 | same | 5e-14 | 8e-18 (1e-10) |

The roots are genuine zeros of the characteristic function. The A2* root matches the mode table entry (104.5 Hz, ζ = 0.054).

**Boundaries re-checked with my own characteristic function**, evaluated at boundary ± 0.001. Each row gives the rightmost Re s below → above the boundary:

| Case | Reported boundary | Re s below → above |
|---|---|---|
| no SSDC, 300 µs | 1.4256 | +0.176 → −0.185 |
| A2*, 450 µs | 2.4155 | +0.076 → −0.076 |
| no SSDC, 0 µs | 1.1899 | +0.177 → −0.177 |

All three are **CONFIRMED**.

### 1c. Argument principle (`rhp_count`)

**Contour.** The contour is closed and counter-clockwise: an arc from σ − jR through σ + R to σ + jR, then down the line Re s = σ. Positive counts are zeros of the entire function det M. This is correct.

**Sampling.**
- The axis spacing is 0.63 rad/s for |ω| < 2π·2 kHz and 5.7 rad/s above that.
- The arc spacing is ≈ 39 rad/s in Im s.
- The delay phase changes by ≤ 0.003 rad per step on the axis.
- Adaptive bisection removes every step larger than 0.4 rad.

A single root at distance d from a segment can only produce an argument jump smaller than π across that segment. Such a jump is caught by the 0.4-rad test. It could alias only if the root lay essentially on the contour. The sampling is therefore adequate.

**Radius R.** D has eigenvalues {a, a, 0}, where a = X_g/(X_f + X_g) < 1. The asymptotic root chain therefore lies at Re s = ln a / T_di < 0, so no RHP root exists at large |s|. I confirmed the chain numerically:

| Case | a | Predicted Re s | Roots found by Newton |
|---|---|---|---|
| SCR 1.05, 450 µs | 0.863 | −326.5 | −326.5 at 6.7, 22 and 67 kHz |
| SCR 3.0, 100 µs | 0.689 | −3731 | −3724 to −3730 at 30–300 kHz |

The K2 statement about the neutral chain is **CONFIRMED**. R = 2π·20 kHz is adequate.

**Robustness re-runs** on 5 cases, including T_di = 0, SCR 1.05/450 µs, and the classical table at 3.0/450 µs. In every case the same count was obtained with:
- R = 2π·200 kHz;
- σ = −0.5;
- n0 = 400 (very coarse, refinement only);
- my own rectangle contour (uniform sampling, maximum step 0.16 rad);
- Padé-9 eigenvalues.

**T_di = 0.** E is the identity on the inner channels. M is still entire and I − D is invertible (1 − a > 0). The counts are correct in this case.

**Defect in the evidence.** The report cites "winding-number residual ≤ 2.3e-15" as validation. This number carries no information:
- For a closed contour, the sum of wrapped phase increments is an exact multiple of 2π by construction.
- My n0 = 400 run gives the same ≈ 1e-16 residual.

**Fix:** remove the statistic, or replace it with real diagnostics: the maximum phase step and the invariance of the count under changes of R or σ.

**Circularity (minor).** Outside the 480 argument-principle cases, the "exact" roots are Newton-refined from Padé seeds, so the Padé/exact agreement there is not independent. The independent coverage is:
- 480 argument-principle cases at 6 SCRs;
- 98 argument-principle checks at the 49 boundaries.

The report's wording "did not miss any unstable root" should be limited to those cases.

## 2. Model equivalence (Task 2)

**`Cut.f` against `J4_model.Ext.core` and `simulate.stage`**, compared line by line. All of the following match J4:
- PCC voltage: vp = a·v_act + (1 − a)E + r_c·i_g;
- PLL: vq, dw = K_pp·vq + x_p;
- current PI with full feed-forward v_pc and decoupling jX_f·i_c, with the command rotated back to the grid frame;
- network equation;
- integrator;
- delayed signals: v_cmd^g in the grid frame and the LPF *state*.

**SSDC filters** against J4 `simulate` and `J_common.controller`. Both use: washout (T_w = 0.5 s), then LPF (200 Hz) on the washout output, then delay, then lead-lag (state x_l, y_l = R·y_d + (1 − R)·x_l), then −K added to i_d*. They match.

**Numerical cross-check.** I compared Cut Padé-9 against `Ext(…, 'vs', T_di, ni = 9)` + `cl_parts(controller(φ, npade = 9))`. Each has 36 eigenvalues.

| Case | Max relative error (\|λ\| < 2 kHz) | max Re |
|---|---|---|
| A2*, SCR 2.0, 300 µs | 2.4e-8 | identical, −2.00896 |
| original fixed, SCR 1.25, 150 µs | 4.7e-8 | identical, −2.01241 |

The equivalence is **CONFIRMED**. However, the report's figure "≤ 1.2e-8 in four test cases" is not backed by any saved script or output (nothing in `logs/K` or `results/K`). It is a provenance gap; save the check.

**Note on K1 "not affected".** `J_common.controller` (used by J2/J4) also realises the SSDC Padé with raw `tf2ss` at T_d = 1 ms. J2/J4 are unaffected because they assemble the closed loop analytically, without finite differences; the agreement above confirms this. K1 attributes the immunity to "analytic assembly", which is right, but it should say that the raw realisation is still present there.

## 3. Numeric spot-checks (Task 3)

| # | Claim (report) | File | Value found | Result |
|---|---|---|---|---|
| 1 | 21 files, 0 mismatches, max rel diff 0.0 | K1_comparison.json / K1_file_diffs.csv | 21 PASS, 0, 0.0 | OK |
| 2 | "6,592,000+ values compared" | K1_file_diffs.csv | **6,591,709** | MISMATCH (minor: overstated; write ≈ 6.59 M) |
| 3 | J3 \|i\| 1.1758; R1 +4.650 at 4.99 Hz; R2 +3.343; E band [1.022, 1.041] | K1_comparison.json | same | OK |
| 4 | K1 check table (4.598/4.514/4.514 … 46.08/5.339/5.338) | K1_J3_ssdc_check.json | same | OK |
| 5 | Corrected 0/325; −0.042 at (6.0, −50°); −0.038 at (6.25, −52°) | K1corr_J3_ssdc_on_benchmark.json | same | OK |
| 6 | J3 nominal 1 stable (K = 16); corrected 8, all K ≥ 8 | J3_ssdc_nominal.json, K1corr_…nominal.json | 1; 8 (K ∈ {8, 16}, of 54 points with K ≥ 8) | OK (wording, §4) |
| 7 | Padé-n max \|ΔmaxRe\| 4.0e-4 / 4.5e-9 / 3.4e-11 / 1.5e-10; 0 flips; 0 unmatched | K2_sweep.csv (recomputed) | 3.99e-4 / 4.48e-9 / 3.35e-11 / 1.48e-10; 0; 0 | OK |
| 8 | 480 argument-principle runs agree with Newton and with all Padé orders | K2_sweep.csv | 480, 0 disagreements, max n_rhp 2 | OK |
| 9 | 49 refined boundaries; argument principle gives 0 at +0.01 and ≥ 1 at −0.01 | K2_boundaries.json | 49; all 0 / 2 | OK |
| 10 | Boundary table (§3), all entries | K2_summary.json / K2_boundaries.json | match to 3 d.p. | OK |
| 11 | Time domain: 18/18 agree | K2_timedomain.csv | 18/18 | OK |
| 12 | Unstable counts: none 68 (all PLL); 123/132/99/93/260/42; R_stab* 15 (PLL) | K2_sweep.csv | identical; classes as stated | OK |
| 13 | M1 ζ at SCR 1.25: 0.042, −0.006, −0.034, −0.131, −0.228; SCR 1.6: 0.198 → 0.106 | K2_mode_tables.json | identical | OK |
| 14 | M1 PLL share 0.47–0.72 | K2_sweep.csv (unstable no-SSDC, rightmost) | 0.46–0.64 (0.72–0.76 only in stable cases) | MISMATCH (minor) |
| 15 | M2 examples: 151 Hz ζ 0.21 (delay 0.38); 75 Hz ζ 0.34 | mode tables none\|2.0\|450 | 151.1/0.212 (0.364); 75.3/0.337 | OK (0.36, not 0.38) |
| 16 | M3 A2* example: 100.7 Hz ζ 0.71 → 104.5 Hz ζ 0.054 | mode tables | same | OK |
| 17 | M3 PLL share 0.15–0.22 | K2_sweep.csv / mode tables | 0.055–0.25 | MISMATCH (minor) |
| 18 | Finding 2: "original fixed, F, A2* and classical cross the no-SSDC boundary between 150 and 200 µs; B between 300 and 350 µs" | K2_summary.json | original fixed 150–200 ✓; F 150–200 ✓; **A2* 200–250** (1.296 < 1.336 at 200 µs); **classical 100–150** (1.933 > 1.296 at 150 µs); **B 250–300** (1.448 > 1.426 at 300 µs) | **MISMATCH** |
| 19 | Classical table unstable at every SCR for ≥ 200 µs | K2_sweep.csv | 240/240 unstable | OK |
| 20 | Operating points (1.05: 0.922/−0.386; v_conv ≤ 1.071) | K2_operating_points.csv | same | OK |
| 21 | A "stable islands" at 350–450 µs | K2_sweep.csv | island = **only SCR 1.05** (one grid point) | OK, but should be stated |

## 4. J3 SSDC defect and correction (Task 4)

**My independent check.** I linearised the benchmark plant alone (8 states), then solved the **exact-delay** characteristic equation 1 + K·G_c(s)·P(s) = 0 by Newton. G_c includes a true e^{−sT_d}, with no Padé approximant.

| (K, φ) | My exact rightmost | K1 "corrected" | Original |
|---|---|---|---|
| (0.25, −70°) | 4.5137 | 4.514 | 4.598 |
| (1, 0°) | 4.4517 | 4.452 | 12.92 |
| (4, −40°) | 1.8262 | 1.826 | 9.20 |
| (2, 20°) | 5.3384 | 5.338 | 46.08 |

The defect and the corrected numbers are **CONFIRMED**.

**Cause.** The raw realisation has entries up to 6.0e19. Analytic assembly *with the raw realisation* gives the correct 4.4517 at (1, 0°). The corruption is therefore specifically finite differences across the ill-scaled controller states, as K1 says.

The "analytic assembly" check in K1 shares the same time-scaled realisation as the corrected finite-difference run, so it is not fully independent. The exact-delay check above closes that gap.

**Overclaim (must fix).** K1 §4 says "nonlinear P* step 0.99 → 1: **survives with SSDC**" and "stabilises the nominal benchmark at K ≥ 8".

1. At the SSDC point used in the step test (refined best, K = 6.25, φ = −52°, centre 4.99 Hz), the nominal benchmark at P* = 1 is **still linearly unstable**: exact rightmost root +0.595 1/s at 4.25 Hz (for K = 6.0, φ = −50°: +0.715 1/s).
   - The simulation ends 2.5 s after the step, when growth is only ≈ e^{1.5}, and the SSDC output is clipped.
   - "Survives" is therefore a horizon/clipping effect, not stabilisation.
2. The same file shows the SSDC run **loses synchronism** for the 0.97 → 1 and 0.90 → 1 steps. The report omits this.
3. "Stabilises at K ≥ 8" means 8 of the 54 grid points with K ∈ {8, 16}, at lead-lag centres 3/5/8 Hz (not 4.99 Hz), with the output clipped at ±0.10 pu.

**Suggested restatement.** "The corrected analysis shows the SSDC shifts the benchmark mode materially (worst-case ζ −0.159 → −0.04), but no grid point stabilises the uncertainty set, and the best robust point leaves the nominal case unstable (+0.6 1/s). Linear stabilisation of the nominal case only at K ∈ {8, 16}, where the output saturates." The J3 §5 text is then *revised* rather than reversed.

**Also not new evidence.** K1's bit-for-bit reproduction is a same-code, same-environment determinism check. It is valuable for provenance but is not independent validation. The report should say so in one line.

## 5. Mechanism attributions and caveats (Task 5)

### M1 (PLL mode, no SSDC)

**Supported.** All 68 unstable no-SSDC cases have a PLL-dominant rightmost root at 30–45 Hz, and the ζ trends match the saved data.

The causal sentence ("the delay adds phase lag inside the current loop, which reduces PLL damping") is interpretation; no sensitivity or loop-gain analysis was done. Label it as such.

### M2 (delay-created current modes)

**Partly supported.**
- With delay, the in-band set gains a 130–200 Hz pair (network current about 0.5, inner-delay Padé about 0.35–0.42) and a 55–80 Hz PLL/current/delay pair. At 0 µs these are out of band or real.
- "Created" is better phrased as "the 200 Hz real current-loop pole becomes an oscillatory, delay-coupled pair".
- The claim that these are "the modes behind the unattainable ζ_all ≥ 0.40 in J4" is not demonstrated in K2's data. Either cite J4 evidence or soften it.

### M3 (SSDC-induced mixed mode)

**Overstated.** I tracked the critical A2* root by fine Newton continuation in K from 1.22 to 0 (245 steps, maximum step 2.8 rad/s, all converged):

| Case | Critical root with SSDC | Root at K = 0 | Branch |
|---|---|---|---|
| SCR 1.6, 450 µs (unstable, +61.7 1/s, 77.1 Hz) | 77.1 Hz | −2.48 + j·45.75 Hz | the **M1 PLL mode** |
| SCR 2.0, 300 µs (104.5 Hz) | 104.5 Hz | −304 + j·96.2 Hz | an **M2-type** current/delay mode |

So "M3" is not a separate SSDC-created mode family. The SSDC pulls existing plant branches (M1 or M2) up in frequency and destabilises them.

The clean "PLL vs network-current" split between no-SSDC and SSDC cases is largely an artefact of the dominant-group classifier: in M3 cases the network-current share is 0.31–0.35 and the PLL share is up to 0.25.

Further, the "inner-delay states" and "SSDC-delay states" participations are participations in *Padé realisation states*. They depend on the realisation and the order, and should not be quoted as physical shares.

The policy-relevant conclusion survives, and the counterfactual (no SSDC ⇒ stable) supports it: *the SSDC at these gains is what destabilises*. The mechanism statement needs rewording:
- "SSDC-driven destabilisation of existing PLL/current branches";
- "branch identity depends on SCR and delay";
- "participation based on Padé-9 states, realisation-dependent".

### "No Padé artefacts"

Justified **for the in-band (< 400 Hz) roots and for the stability classification**: 0 flips in 3200 cases at every n ≥ 3, and argument-principle agreement in 480 cases. Padé eigenvalues above 400 Hz are not matched one by one. The report states "in the physical band" and should keep that qualifier everywhere, including the gate headline.

### Boundaries "≤ 1.05"

The 1.05 is the **grid floor**: nothing below 1.05 was evaluated. For A at 350–450 µs the "island" is the single point SCR 1.05.

Nominal-plant scope is caveated in §3 (Finding 4) and §5. However, the gate headline and Finding 4's comparison ("1.05 vs 1.43") are easy to quote without the caveat. The table should say "≤ 1.05 (grid floor)" in the cells or in a footnote directly under it.

Other limits to state:
- The 0.05 SCR grid can miss narrower instability islands between grid points.
- The ±0.05 time-domain placement checks boundary location only to ±0.05.

## 6. Must fix before K3

1. **K1 §4:** retract or qualify "survives with SSDC" and "stabilises at K ≥ 8". Report the nominal +0.595 1/s at the refined best point, the 0.97/0.90 loss-of-synchronism results, and the clipping. Revise the "superseded" wording accordingly.
2. **K2 §3 Finding 2:** correct the crossing intervals:
   - A2*: 200–250 µs;
   - classical table: 100–150 µs;
   - B schedule: 250–300 µs.
3. **K2 §4 M3:** reword per §5. Add the K-continuation evidence or an equivalent. State that the Padé-state participations are realisation-dependent. This matters for K3, which will test whether "M1–M3 survive a delay-aware redesign": the three are not independent mode families.
4. **K2 §2:** drop the winding-residual statistic, or replace it with real diagnostics (maximum phase step; invariance in R and σ).
5. **Provenance:** save the cut-vs-Ext+cl_parts cross-check (claimed ≤ 1.2e-8) as a script and output.
6. **Minor:**
   - 6,591,709 values, not "6,592,000+";
   - M1 PLL share among unstable cases 0.46–0.64; M3 PLL share up to 0.25; M2 delay share 0.36;
   - label "≤ 1.05" as the grid floor;
   - state that A's island is SCR 1.05 only.

The method, the code and the data are otherwise sound. **Proceeding to K3 is acceptable once items 1–4 are corrected in the reports.** No recomputation of K2 results is required.

# K1 — Source-Code and Baseline Reproduction

**Gate K1: PASSED, with one numerical defect found and corrected.**

- The J3/J4 pipeline was re-executed from a clean copy. It reproduces all 21 stored J3/J4 output files **bit-for-bit**: 6,591,709 values compared, 0 mismatches, maximum relative difference 0.0.
- The source inspection found that one J3 sub-result was numerically invalid: the SSDC applied to the Wu et al. benchmark (J3 §5). It was recomputed with a verified realisation, and the corrected result changes the J3 §5 conclusion (see §4).
- An independent verifier agent (`docs/K/K_Stage1_Independent_Verification.md`) confirmed K1 and K2 with corrections; those corrections are incorporated.

The original code and outputs are preserved unchanged in `pkgJ/` and in the Phase J ZIP. Phase K works on a copy (`pkgK/`). Corrected results are written to new files prefixed `K1corr_`.

## 1. Environment and commands

| Item | Value |
|---|---|
| OS / CPU | Linux 6.18 (cloud container), 2 cores |
| Python | 3.13.16 |
| numpy / scipy / matplotlib | 2.5.3 / 1.18.1 / 3.11.2 |
| Clean copy | `cp -a pkgJ k1_clean`; every `results/J/J3_*`, `J4_*`, `J_provenance*`, `J_Results_Comparison.csv` moved out; J3/J4 logs and figures deleted |
| Re-execution | `STAGE=J3 bash run_J.sh; STAGE=J4 bash run_J.sh` (04:22–04:56 local; J4 ran alongside K2) |
| Comparison | `python3 -I src/K1_compare.py k1_clean pkgJ` → `results/K/K1_comparison.json`, `K1_file_diffs.csv` |
| Tolerance | \|a − b\| ≤ 1e-9 + 1e-7·\|b\| per value. Wall-clock fields excluded. NaN patterns must match. |

J1/J2 were not re-executed in K1; J2 was re-run in Phase J (`J_rerun_check.json`). J4's M0 consistency check reproduces the J2 evaluation counts exactly, and that check was itself re-executed here.

## 2. Source files and functions inspected

| File | Functions / content inspected |
|---|---|
| `vsc_model.py` | `make_params`, `core` (network, PCC-voltage elimination, current PI with decoupling and feed-forward, SRF-PLL), `equilibrium` (fsolve, xtol 1e-14, residual check 1e-9), `linearise` (central differences, rel 1e-6), `participation` |
| `J_common.py` | `pade_coeffs` (closed form), `controller` (washout → LPF → Padé-n → lead-lag), `cl_parts` (analytic plant/controller assembly), `damping_metrics` (band 400 Hz, ζ_low below 80 Hz), `linear_sag` (modal), `delay_margin` (bisection), `nonlinear_sag` (Radau, rtol 1e-9, atol 1e-12) |
| `J4_model.py` | `Ext.core` (Padé inner delay in the grid frame, algebraic loop through the Padé feed-through), `equilibrium`, `linearise` (rel 1e-7), `pade_ss` (time-scaled), `vs_point`, `vs_iq_given_id`, `simulate` (vectorised RK4, 25 µs, exact delay buffers with linear interpolation, limits, anti-windup, divergence rules) |
| `J4_controllers.py`, `J4_modal.py`, `J4_dynamic.py`, `J4_delay_validation.py`, `J4_redesign_M4.py`, `J4_ff_filter_diag.py` | design tables, evaluation sets, scenario definitions, metrics, classification rules |
| `J3_benchmark.py` | `pu_params` (Table I, derived bases), `algebra` (closed-form feed-forward elimination plus fsolve fallback), `rhs`, `equilibrium` (15 initial guesses), `jacobian` (h = 1e-7), `sim_step` (RK45, rtol 1e-8, atol 1e-10, max_step 5e-4, loss-of-synchronism event) |
| `J3_apply_ssdc.py`, `J3_ssdc_nominal.py` | `ctl_ss`, `closed_loop_eigs` (**finite differences over plant + controller states**), `task`, `main` |

## 3. Reproduction checks

| Check | Reported | Reproduced | Result |
|---|---|---|---|
| All J3/J4 stored files (21) | — | identical, 0 mismatches | PASS |
| J3 operating point \|i\| | 1.176 pu | 1.1758 | PASS |
| J3 R1: PLL 11 Hz unstable | +4.650 1/s at 4.99 Hz | same | PASS |
| J3 R2: PLL 14 Hz stable | NOT reproduced (+3.343) | same | PASS (reproduces the non-reproduction) |
| J3 grid-voltage band giving R1 and R2 | [1.022, 1.041] | same | PASS |
| J4 V1: Padé-1 stability flips | 3 | 3 | PASS |
| J4 V2: exact-delay vs Padé-5 agreement | 60/60 | 60/60 | PASS |
| J4 V3: delay-margin brackets | 6/6 | identical values | PASS |
| J4 M0 vs J2 counts | exact match | exact match | PASS |
| J4 M4 stable cases, none / A | 4175 / 3977 | 4175 / 3977 | PASS |
| J4 POST-HOC R_stab | (0.2, 30°), worst +22.5 | (0.2, 30°), +22.515 | PASS |
| J4 dynamic outcome classes (230 runs) | as reported | identical | PASS |
| Time-series NPZ (J3, J4) | — | identical arrays | PASS |

The reported eigenvalues, damping ratios, operating points, stability classifications and representative transients therefore match the stored outputs exactly. The match between the *report texts* and the stored data was spot-checked by the Phase J independent reviewer (32 claims). K1 relies on that check and did not repeat it.

## 4. Numerical discrepancy found: J3 SSDC-on-benchmark (J3b/J3c) is invalid

**Defect.** `J3_apply_ssdc.ctl_ss` realises the SSDC's Padé-5 block (Td = 1 ms) with a direct `tf2ss` of the polynomial coefficients, so matrix entries are of order Td⁻⁵. `closed_loop_eigs` then forms the closed-loop matrix by **finite differences over plant and controller states together**. The finite-difference Jacobian is corrupted.

This is the same conditioning mechanism found and fixed for the inner-delay Padé block in J4 (CHANGELOG_J, defect 1). It was not recognised in J3, and the clean re-execution reproduces it faithfully.

**Evidence** (`src/K1_J3_ssdc_corrected.py`, `results/K/K1_J3_ssdc_check.json`). Nominal benchmark (PLL 11 Hz, E = 1, SCR 1.1), max Re (1/s) by three methods:

| (K, φ) | original (raw `tf2ss` + finite differences) | time-scaled realisation + finite differences | analytic plant/controller assembly |
|---|---|---|---|
| (0.25, −70°) | 4.598 | 4.514 | 4.514 |
| (1, 0°) | **12.92** | 4.452 | 4.452 |
| (4, −40°) | **9.20** | 1.826 | 1.826 |
| (2, 20°) | **46.08** | 5.339 | 5.338 |

**Not affected:**
- J2 and J4 assemble plant and controller analytically (`cl_parts`).
- J4's own inner delay uses the time-scaled realisation.
- The K-phase code uses the time-scaled realisation and the exact-delay characteristic matrix.

**Corrected J3b/J3c** (same logic, grids and uncertainty set; `results/K/K1corr_*`):

| Quantity | J3 (invalid) | corrected |
|---|---|---|
| Robust max-min over 45 benchmark cases: points stabilising all cases | 0 / 325 | **0 / 325** |
| Best worst-case ζ (coarse grid) | −0.159 at K = 0 (no SSDC) | **−0.042 at K = 6.0, φ = −50°** (grid edge) |
| Best worst-case ζ (refined) | −0.158 | −0.038 at K = 6.25, φ = −52° |
| Nominal-case grid (216 points): stabilising points | 1 (K = 16) | **8** (8 of the 54 grid points with K ≥ 8; output clipped at ±0.10 pu) |
| Nonlinear P* step 0.99 → 1 (nominal), SSDC at (6.25, −52°) | lost synchronism with and without SSDC | no loss of synchronism within the 2.5 s after the step with SSDC; lost without. The closed loop at that setting is still **linearly unstable** (+0.595 1/s at 4.25 Hz), so this is clipping-limited, finite-window behaviour, not stabilisation. |
| Nonlinear P* steps 0.97 → 1 and 0.90 → 1 | lost with and without SSDC | still lost with and without SSDC |

**Consequence.** The J3 §5 statement "no robust benefit within the explored grids" is **superseded**:
- The SSDC moves the benchmark's ~5 Hz critical mode substantially.
- Its best robust point lies on the grid edge (K = 6).
- Only 8 of the 54 nominal grid points with K ≥ 8 are linearly stable; the output is clipped at ±0.10 pu.
- At the best robust setting (K = 6.25, φ = −52°) the nominal benchmark is still unstable (+0.595 1/s).

Whether the SSDC robustly stabilises the benchmark at larger gains is **open**. It is re-examined under K5/K6.

The J3 *reproduction* verdict (NOT COMPLETED: R2 and the transients not reproduced) is **not** affected; it uses no SSDC. J_FINAL_REVIEW's overall verdict does not rest on J3 §5.

## 5. Undocumented or under-documented assumptions found in the inspection

1. **Decoupling term at nominal frequency.** The current controller uses jX_f·i, not jX_f(1 + δω)·i (J1 C7 sized this effect). This affects every phase.
2. **The classical "adaptive" table was designed on the Padé-1 model** (Phase C `adapt_solver`) and evaluated on Padé-5 and exact-delay models in J2/J4/K2. The design/evaluation model mismatch is part of why it performs worst. This is stated in J2 code comments but not in the J4 report.
3. **The damping metric ignores modes above 400 Hz.** This includes the neutral-type root chain created by PCC-voltage feed-forward through the inner delay. K2's argument-principle counts show that these roots are stable in every case examined.
4. **Measurement noise in J4 is held at the integration step,** so its spectral density scales with dt. The dt-check therefore also changed the noise realisation.
5. **Global mutable state.** `J4_controllers.add_m4_redesign()` mutates the global FIXED table, so results depend on running `J4_redesign_M4.py` before `J4_dynamic.py`. `run_J.sh` enforces this order; it is otherwise undocumented.
6. **Initial-SCR operating point in dynamic runs.** J4 dynamic runs keep i_d* at the initial-SCR voltage-support value. Modal evaluations use the voltage-support point of each SCR. This is documented in J4 after review.
7. **J3 assumptions** (grid voltage E = 1.0, feed-forward and decoupling, unfiltered PCC power measurement, active voltage loop). These are documented in J3 and confirmed in the code.
8. **SSDC structure fixed everywhere.** Washout 0.5 s and LPF 200 Hz are never varied; the lead-lag centre is 38 Hz in A–K and 4.99 Hz in J3.

## 6. Gate K1 decision

The baseline is reproducible. All J3/J4 numbers used in Phase K come from the reproduced files. The one defect found is corrected in new, documented files, and the superseded statement is flagged. **Proceed to K2.**

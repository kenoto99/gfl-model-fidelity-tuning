# K3 — Fair Delay-Aware Inner Current-Loop and PLL Redesign

**Gate K3: COMPLETED.** An independent reviewer agent confirmed K3 with corrections (`docs/K/K_Stage2_Independent_Review.md`); those corrections are incorporated.

**Main result.** A delay-aware retune of the inner current loop and the PLL removes every instability found in K2 **without any SSDC**. This holds across SCR 1.25–3.0 and converter delays 0–450 µs. The SSDC adds only a small, condition-dependent increment on top of such a redesign. All numbers are NEWLY COMPUTED and saved in `results/K/K3_*`.

## 1. What was held fixed (K2 formulation preserved)

- **Model.** The K2 exact-delay-validated delay-channel model (`K_cutmodel.Cut`) is unchanged. `K3_model.CutK` only adds design parameters. With the original parameters it reproduces K2 exactly (0.0 eigenvalue difference).
- **Operating points.** Voltage support: |i*| = 1 and |V_pcc| = 1, the same as K2 (`K2_operating_points.csv`). Limits are inactive at every operating point.
- **Constraints.** The same limits apply in every nonlinear run: |i*| ≤ 1.1 pu with reactive priority; |v| ≤ 1.25 pu with back-calculation anti-windup.
- **Design set (declared before evaluation, `K3_config.json`).** 30 cases: SCR {1.25, 1.4, 1.6, 2.0, 3.0} × inner delay {0, 100, 150, 200, 300, 450} µs. Nominal plant, X/R 10, SSDC delay 1 ms.
- **Case metric.** ζ_min = minimum damping ratio of oscillatory roots below 400 Hz. An unstable real root counts as −1.
- **Objectives (declared before evaluation):**
  - **R** (robust, delay-agnostic): maximise J_rob = min over all 30 cases.
  - **P_d** (known delay d): maximise the minimum over the 5 SCRs at delay d.
  - **PI-only family:** PLL fixed at the original 35 Hz / ζ 0.5.
  - **PLL-only family:** PI fixed at the original 200 Hz / 20 Hz zero.
- **Screening and validation.** Screening uses Padé-5. K2 showed Padé-5 is within 4.5e-9 1/s of the exact-delay result in band. Every selected configuration is re-validated with exact delays (§3).

## 2. Search space and tuning budgets

**Inner grid (504 points).** Current-loop bandwidth f_cl ∈ {100, 125, 150, 200, 250, 300} Hz × PI zero f_z ∈ {5, 10, 20, 40} Hz × PLL f_n ∈ {8, 10, 12.5, 15, 20, 25, 35} Hz × ζ_PLL ∈ {0.5, 0.707, 1.0}.

- The original design (200 / 20 / 35 / 0.5) is a grid point.
- **Bounds (declared):**
  - f_cl 100–300 Hz: 100 Hz is the minimum for current tracking; 300 Hz is fs/16.7 at Ts = 200 µs.
  - f_n ≥ 8 Hz, for synchronisation speed.
  - ζ_PLL 0.5–1.0.

**Gains from the design parameters** (same structure as Phase A):
- K_pi = 2π f_cl · L_f
- K_ii = K_pi · 2π f_z
- K_pp = 2ζ ω_n / ω_b
- K_ip = ω_n² / ω_b

**Compensation variants** (on ORIG and R):
- **Angle compensation:** ideal nominal-frequency rotation (the K2/J4 baseline), or uncompensated (residual rotation −ω₀T_di).
- **First-order model-based (derivative) current prediction:** the PI and decoupling use i + T_p·di/dt, computed from the filter equation and the controller's own delayed command.
  - In the K3 design screen and the compensation table, T_p = T_di.
  - In the validated configuration C6, T_p = 300 µs fixed while the actual delay is swept.

**SSDC on top.** The J2 SSDC structure is unchanged. Grid: K ∈ {0.1, …, 3.0} (30 values) × φ ∈ {−60°, …, 60°} step 5° (25) × lead-lag centre {20, 38} Hz = **1500 points**, about 3× the inner-grid budget. It uses the same objective and case set as the inner design it is added to.

Grid search only: **no global-optimality claim.**

## 3. Results without SSDC (`K3_selection.json`, `K3_inner_grid.csv`, `K3_validation.json`)

**Selected designs (Padé-5 screening; exact values in the next table):**

| Configuration | f_cl / f_z / f_n / ζ_PLL | J_rob (30 cases, Padé-5) | stable cases |
|---|---|---|---|
| C0 original (ORIG) | 200 / 20 / 35 / 0.5 | **−0.228** | 23/30 |
| C3 PI-only best | 300 / 5 / 35 / 0.5 | −0.108 | 28/30 |
| C2 PLL-only best | 200 / 20 / **20** / 0.5 | **+0.155** | 30/30 |
| C4 **R** (robust, joint) | **100 / 5 / 8 / 0.5** | **+0.329** | 30/30 |
| C7 P_300 (known 300 µs delay) | 100 / 5 / 8 / 0.707 | +0.328 (+0.426 at 300 µs) | 30/30 |

- 292 of the 504 grid designs have J_rob > 0, i.e. are stable with ζ_min > 0 in all 30 cases.
- **R lies on the lower bounds of the grid** for f_cl, f_z and f_n (`figK3_01`). This is a trade-off, not a free gain.
  - Robust damping rises monotonically as the current-loop bandwidth falls (best J_rob 0.128 at 300 Hz → 0.329 at 100 Hz).
  - It is almost flat in PLL frequency from 8 to 15 Hz (0.329 → 0.325), then falls (0.240 at 20 Hz, −0.108 at 35 Hz).
  - A 15 Hz PLL therefore costs almost nothing in robust damping.
  - R's J_rob is set at 450 µs by a ~104 Hz current/delay mode (ζ 0.329); at ≤ 300 µs it is set by the 7 Hz PLL mode.
- A post-hoc *view* of the same grid (not a selection) shows that keeping f_cl ≥ 200 Hz and f_n ≥ 15–20 Hz still gives J_rob = 0.19–0.20 with all 30 cases stable. The conclusion "retuning removes the instability" therefore does not depend on choosing the slowest loops.

**Compensation variants** (`K3_comp_variants.csv`, J_rob over 30 cases; in this table the predictor horizon T_p equals the actual delay T_di):

| Inner design | nominal angle compensation | uncompensated angle | nominal + predictor | uncompensated + predictor |
|---|---|---|---|---|
| ORIG | −0.228 | −0.489 | −0.129 | −0.364 |
| R | 0.329 | −0.130 (unstable at 450 µs) | 0.351 | −0.008 |

- Without angle compensation, R becomes unstable at 450 µs. At 100–200 µs, however, the uncompensated rotation *raises* R's damping (0.40–0.47 vs 0.35). Residual rotation acts like a tunable phase shift. Compensation is essential only at large delays (≥ ~450 µs for R) and for ORIG at every delay.
- The predictor helps modestly: +0.10 on ORIG, +0.02 on R. It is a first-order model-based (derivative) predictor, not a Smith predictor. It assumes an exact filter model and omits the frame-rotation term over the horizon.

**Exact-delay validation** (`K3_exact_designset.csv`, `K3_boundaries.csv`, `K3_delay_margins.csv`):

| Configuration | design set: stable / 30 (exact) | design set J (exact) | argument-principle agreement | exact SCR boundary at 300 µs / 450 µs | exact inner-delay margin, SCR 1.25 … 3.0 (µs) |
|---|---|---|---|---|---|
| C0 ORIG | 23 | −0.228 | 30/30 | 1.426 / 1.587 | 89 · 273 · 461 · 704 · 930 |
| C3 PI-only | 28 | −0.108 | 30/30 | 1.290 / 1.383 | 231 · 475 · 744 · 1091 · 1054 |
| C2 PLL-only | 30 | 0.155 | 30/30 | ≤ 1.05 / ≤ 1.05 | 861 · 820 · 810 · 832 · 916 |
| C4 R | 30 | 0.329 | 30/30 | ≤ 1.05 / ≤ 1.05 | 1842 · 1816 · 1831 · 1912 · 2115 |
| C6 R + predictor | 30 | 0.351 | 30/30 | ≤ 1.05 / ≤ 1.05 | 2049 · 2048 · 2083 · 2193 · 2440 |
| C7 P_300 | 30 | 0.328 | 30/30 | ≤ 1.05 / ≤ 1.05 | 1477 · 1529 · 1606 · 1756 · 2035 |

Notes on the table:
- "≤ 1.05" is the floor of the SCR grid.
- Delay margins are exact roots refined by root-finding. Every margin is checked by the argument principle: 0 unstable roots 2 µs below the margin, 2 unstable roots 2 µs above.
- Padé-5 and exact results differ by < 1e-10 1/s.

**X/R–SCR interpolation robustness** (`K3_oos.csv`, file name kept; Padé-5). The set is SCR 1.25–3.0 (step 0.05) × X/R {5, 10, 20} × delay {0, 100, 200, 300, 450} µs, i.e. 540 cases. It interpolates within the design ranges; it is not a true out-of-sample set. Variations not yet tested: SCR outside the range, operating point, filter-reactance error, frequency offset, discrete-time sampling.

| Configuration | stable cases | min ζ | share with ζ ≥ 0.3 |
|---|---|---|---|
| ORIG | 499/540 | −0.23 | 39 % |
| PLL-only | 540/540 | 0.14 | 68 % |
| R | 540/540 | 0.31 | 100 % |
| R + predictor | 540/540 | 0.35 | 100 % |

**Mechanism (exact roots with participation, `K3_mode_tables.json`).**
- With ORIG, the critical mode at SCR 1.25 and 300 µs is the 39 Hz PLL–grid mode (ζ = −0.13), as in K2-M1.
- With R it becomes a slow, well-damped ~7 Hz PLL-dominated mode (ζ ≈ 0.35). The delay-shaped current-loop modes of K2-M2 move to ζ ≈ 0.43–0.54.
- Participation labels are indicative only (K2 verifier). They are not evidence of separate mode families.

## 4. Adding the SSDC (incremental value)

| Inner design | J_rob, no SSDC | best SSDC (K, φ, lead-lag centre) | J_rob with SSDC | Δ | grid points improving J_rob |
|---|---|---|---|---|---|
| ORIG | −0.228 | (0.3, 10°, 38 Hz) | 0.079 | +0.308 | 571 / 1500 |
| R | 0.329 | (0.3, 40°, 38 Hz) | 0.362 | +0.034 | 217 / 1500 |
| P_300 (300 µs cases) | 0.426 | (0.2, 35°, 38 Hz) | 0.469 | +0.043 | 311 / 1500 |

None of the best points lies on a grid edge.

**Exact and X/R–SCR robustness checks:**
- **ORIG + SSDC\*** is stable in all 30 design cases (exact) and moves the 300 µs boundary to 1.059. On the X/R–SCR robust set it is stable in 1605/1620 cases (SSDC delay 0.5/1/2 ms) with min ζ = −0.034. Its delay margin at SCR 3.0 falls from 930 to 735 µs.
- **R + SSDC\*** on the X/R–SCR robust set (1620 cases): min ζ = 0.312 overall, against 0.313 for R alone.
  - 0.347 at the design SSDC delay of 1 ms (+0.034);
  - 0.327 at 0.5 ms;
  - 0.312 at 2 ms (no gain).

  The increment is small and depends on the SSDC delay.
- **R with the original Phase B SSDC (0.825, 0°)** lowers the minimum damping: 0.285 in the design set and 0.248 on the X/R–SCR robust set, against 0.329 and 0.313 without SSDC. Adding an untuned SSDC to a good inner design is harmful.

## 5. Nonlinear transient performance (`K3_td_runs.csv`; exact delays, limits on)

**TA — independent small-signal check.** 81 runs: 9 configurations × SCR {1.25, 1.6, 2.0} × delay {150, 300, 450} µs, limits off, 0.5 % sag. The time-domain stable/unstable classification **agrees with the exact roots in 81/81 runs.** This is a classification check only. 5 of the 81 cases are unstable (ORIG and PI-only at SCR 1.25). In the stable cases the rightmost root is the SSDC washout pole at −2 1/s, so this test does not compare damping values.

**TB — large-signal tests** (300 and 450 µs):

| Configuration | i_d* step +0.05 pu: rise 10–90 % / overshoot | 3 % sag at 300 µs: peak \|ΔP\|, SCR 1.25 → 3.0 | sag settling (abs. 0.002 pu band) | SCR step 2.0→1.25 | outcomes, all TB runs |
|---|---|---|---|---|---|
| C0 ORIG | 1.2–1.4 ms / 42–55 % | diverges at 1.25 and 1.4 | 12–81 ms where stable | diverged (2/2) | 8 diverged, 1 limit cycle |
| C1 ORIG + SSDC\* | 1.2–1.4 ms / 41–54 % | 0.076 → 0.041 | 12–118 ms | **diverged (2/2)** | 3 diverged† |
| C2 PLL-only | 1.2–1.6 ms / 43–57 % | 0.058 → 0.036 | 4–74 ms | settled | 0 failures |
| C4 R | **2.2–3.2 ms / 15–27 %** | 0.052 → 0.033 | 4–149 ms | settled | 0 failures |
| C5 R + SSDC\* | 2.2–3.2 ms / 13–20 % | 0.051 → 0.033 | 3–150 ms | settled | 0 failures |
| C6 R + predictor | 2.6–3.4 ms / 10–21 % | 0.052 → 0.033 | 4–150 ms | settled | 0 failures |
| C7 P_300 | 2.4–3.2 ms / 15–28 % | 0.050 → 0.033 | 4–85 ms | settled | 0 failures |

† ORIG + SSDC\* diverges in the SCR step (300 and 450 µs) and in the i_d* step at SCR 1.25 / 450 µs, although these cases are linearly stable (boundary 1.17 at 450 µs). These are large-signal failures. The SSDC output reaches its ±0.10 pu clip in the SCR step.

**Trade-offs and control effort:**
- R tracks current about half as fast as the original (rise 2.2–3.2 ms vs 1.2–1.4 ms) but with less overshoot.
- R settles slowly after a sag at SCR 1.25 (≈ 150 ms) because its PLL is slow (8 Hz). PLL-only and P_300 settle faster (74–85 ms).
- Peak converter current stays ≤ 1.07 pu for the R-type designs (C4–C8) and reaches 1.10 pu for PLL-only, in the SCR step. The current limit is never reached in the TB runs for any redesigned configuration.
- The SSDC on R uses peak |u| ≤ 0.007 pu in steps and sags, and 0.036 pu in the SCR step. It never saturates.

## 6. K3 conclusions (scope: nominal plant model, grid-frame delay, full feed-forward)

1. **For stability, inner-control retuning removes the need for an SSDC** across SCR 1.25–3.0 and delays 0–450 µs, with exact-delay confirmation. It also gives 2–20× larger delay margins than ORIG, and robust damping on the X/R–SCR set (min ζ 0.31 vs −0.23).
   - Reducing the PLL bandwidth alone (35 → 20 Hz) is already sufficient for stability.
   - Retuning the PI alone is not.
2. **On top of a fairly retuned inner loop, the best SSDC adds +0.03 to +0.04 in minimum damping.** The gain disappears when the SSDC delay is 2 ms, and changes transients only marginally (e.g. id overshoot 19 % → 15 % at SCR 1.25 / 300 µs). An untuned SSDC makes damping worse.
3. **The large SSDC benefit seen with the original inner controls (Δ = +0.31) is an artefact of comparing against an untuned baseline.** Even then, ORIG + SSDC\* is worse than PLL-only retuning and fails large-signal SCR-step tests.
4. **Angle compensation of the converter delay is necessary.** A first-order predictor gives a small, consistent improvement.
5. **Open issues:**
   - The best robust design sits at the bandwidth bounds, so its performance cost (slower tracking and PLL response) must be weighed against the requirements of a real application.
   - The bandwidth bounds and the damping metric are design choices, not grid-code requirements.

## Files

| Kind | Files |
|---|---|
| Code | `src/K3_model.py`, `src/K3_design.py`, `src/K3_validate.py`, `src/K_sim.py`, `src/K3_timedomain.py`, `src/make_K34_figs.py` |
| Data | `results/K/K3_config.json`, `K3_inner_grid.csv`, `K3_selection.json`, `K3_comp_variants.csv`, `K3_ssdc_grid_{ORIG,R,P_300}.csv`, `K3_exact_designset.csv`, `K3_boundaries.csv`, `K3_delay_margins.csv`, `K3_mode_tables.json`, `K3_oos.csv`, `K3_validation.json`, `K3_td_runs.csv`, `K3_td_timeseries.npz`, `K34_summary.json` |
| Figures | `figures/K/figK3_01_inner_grid_landscape.png`, `figK3_02_delay_margin_oos.png`, `figK3_03_time_domain.png` |
| Logs | `logs/K/K3_design.log`, `K3_validate.log`, `K3_timedomain.log` |

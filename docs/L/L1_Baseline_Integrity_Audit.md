# L1 — Baseline Integrity Audit and Reproduction (Phase K Stage 4 package)

**Status: COMPLETED — 19 checks, 19 PASS, 0 FAIL** (`src/L1_audit.py` → `results/L/L1_Reproduction_Checks.json`, log `logs/L/L1_audit.log`). Nothing below relies on an earlier PASS statement: every count was regenerated from the raw CSV/JSON files and every re-run was executed in a fresh process.

Environment: Python 3.13.16, NumPy 2.5.3, SciPy 1.18.1, Linux x86_64, 2 CPUs. The Phase L package is a copy of the Stage-4 package (`pkgK` → `pkgL`); Stage 1–4 files are untouched.

## A. Counts and summary statistics regenerated from raw results

| Check | Raw source → reported file | Result |
|---|---|---|
| A1 | `K4_holdout_linear.csv` (71 designs × 192/300 rows) → `K4_holdout_summary.json` (n, stable, min ζ, p10) | identical for all 71 designs |
| A2 | `K4_opt_runs*.json` + hold-out → `K4_Statistical_Comparison.csv` (n_seeds, J best/median, hold worst) | identical for all 22 architecture rows |
| A3 | `S4_td_runs.csv` (2325 rows) → `K4_Results_Comparison.csv` (td_runs, td_settled) | identical for every design; outcome classes present: diverged / settled / wrong_equilibrium |
| A4 | `K4_6_pade_exact.csv` (156 cases) → K4.6 §1–2 | max Padé-5 error 5.17e-8; AP consistent at σ = 0 and −100 in 156/156 |
| A5 | `S4_td_runs.csv` → K4.3 §3.2 | exactly 30 `wrong_equilibrium` rows, all class-R 25° jumps |

## B. Clean re-runs (fresh process, stored seeds)

| Check | What was re-run | Result |
|---|---|---|
| B1 | DE run A_g, class R, seed 11, budget 1000 | best objective 0.582017 — identical to the stored run (bit-for-bit, all parameters) |
| B2 | `evaluate()` of four winners (ALL\|R, F\|P30, G\|P30, F\|P30A): J, effort, PLL bandwidth, i_q settling | identical to the stored `info` |
| B3 | six random (design, hold-out condition) pairs | ζ identical to 1e-9 |
| B4 | nonlinear runs (seed 7) of three designs, four stored rows compared | outcome and peak ΔP identical |
| B5 | exact-delay Newton root vs Padé-5, F\|P30A at SCR 1.25 / 450 µs | ζ 0.76363602 both; RHP count 0 |

The package is deterministic and the stored results regenerate from the stored code.

## C. Labels, bounds, objectives, scenarios, failure criteria

- Bounds, architectures and the 25 training cases in `K4_config.json` equal the code constants (C1, C2).
- Class P30A is absent from the declared configuration: it was added after the declaration (disclosed in K4.2 §1); this is recorded as an open item, not corrected retroactively (C3).
- 25 scenarios, noise seeds [7, 11, 23], strict classification plus the `wrong_equilibrium` rule are in the code (C4).
- The `C_` prefix collision is fixed and the Stage-2 file `K4_td_runs.csv` is untouched (C5).

**Label meanings (verified in code):** `A_g … G_ALL+schedSSDC` as defined in K4.2 §1; `ALL_SSDCfree` = inner loop + g + PLL filter + R_v + predictor; `E` = fixed Stage-2 SSDC (K 2.7, φ −30°, 38 Hz) on an optimised inner loop; `F` = co-optimised SSDC; `G` = SCR-scheduled SSDC K = clip(K0 + K1(1/SCR − ½), 0, 3); classes R (no performance floor), P20/P30/P45 (measured PLL bandwidth floor + reactive-current response + M_T ≤ 2), P30A (P30 + active-current bandwidth ≥ 50 Hz). Comparators `C_<Stage-3 name>` are evaluated with the predictor horizon fixed at 300 µs. Failure criteria: `diverged` (|Δω| > 0.2 pu for 20 ms, non-finite state, |i| > 5 pu, or PLL angle > 2π from the grid phase), `clipped_at_end`, `sustained_oscillation`, `growing`, `wrong_equilibrium` (|P_final − P_eq| > 0.05 pu), otherwise `settled` (finite-horizon classification, 3 s).

## D. Simulator consistency (running code, not the report)

- D1: a no-event run drifts 3.3e-16 pu in 0.6 s (exact-equilibrium initialisation).
- D2: a 30 % sag run keeps the current reference at ≤ 1.1 pu by construction and the converter voltage ≤ 1.25 pu; the limiter flags are consistent with the recorded peaks.
- D3: P is computed from the true PCC voltage and current; back-calculation acts on the voltage limit; the current limiter has reactive priority.
- D4: the loss-of-synchronism test is relative to the moving grid phase.

## E. Discrepancies found (none corrected silently; all carried to `L1_Errata_and_Open_Issues.md`)

No numerical discrepancy between raw results and reports was found in the regenerated quantities. The open issues are methodological (post-declaration class, budget-limited optimisation, comparator handicap, step-response proxies affected by the Padé feed-through, single model form), listed in the errata file.

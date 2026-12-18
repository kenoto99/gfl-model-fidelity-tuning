# O0 — Baseline audit and reproduction of Phase N

Inputs: `Phase_N_Decision_Package.zip`, `Phase_N_DATA.zip` and `Phase_N_CHECKPOINTS.zip`, unpacked into one tree.

- The Phase-N SHA-256 manifest (`N_SHA256_MANIFEST.txt`) verifies 297/297 files.
- It was re-checked after the O0 re-runs, with the same result: the re-runs did not alter any Phase-N file.
- Scripts: `src/O0_verify.py`, giving `results/O/O0_claims.json`, `O0_recomputed.csv`, `O0_rerun_N1_sampled_rescore.txt` and `O0_N_tests_output.txt`.

## 1. Recomputed values (from scratch, not read from records)

| quantity | stored (Phase N) | recomputed (O0) |
|---|---|---|
| hold-out min ζ, training-selected DE A (s3005), corrected continuous objective | 0.132744 | 0.132744 (Δ = 0) |
| training objective, DE A s3005 | 0.519134 | 0.519134 (Δ = 0) |
| hold-out min ζ, training-selected DE B (s3007) | 0.131929 | 0.131929 (Δ = 0) |
| training objective, DE B s3007 | 0.514975 | 0.514975 (Δ = 0) |
| primary endpoint HL(B − A), DE, 10 vs 10 | +0.000338, CI [−0.0062, +0.0286] | identical |
| N4 sampled re-score (`N1_sampled_rescore.py`, full re-run, 205 s) | `review_scratch/r7_output.txt` | all summary lines identical |
| Phase-N unit tests (`N_tests.py`) | 19/19 | 19/19 |

## 2. The nine Phase-N findings (brief §2) checked against the records

| # | finding | O0 status | evidence |
|---|---|---|---|
| 1 | DE found little robust SSDC advantage | **REPRODUCED** | HL +0.0003 [−0.006, +0.029]. K < 0.06 in 5/10 B winners. CMA: HL +0.001 [−0.067, +0.116] overall; feasible runs only +0.089 [−0.009, +0.129] (n 7 vs 8). |
| 2 | Sampled-data evaluation could reverse controller rankings | **PARTIALLY REPRODUCED** | The numbers reproduce exactly. DE HL +0.0003 → −0.0061; CMA +0.0012 → −0.0207; training-selected CMA difference +0.129 → +0.017. Every CI includes 0. "Reverse rankings" overstates this: only the sign of a non-significant difference changes. The model used, `N1_discrete`, is itself shown in O1 to be an inadequate sampled-data model (it keeps the controller continuous). |
| 3 | Exact continuous-delay roots near 2.3–2.5 kHz were sensitive to the sampled-data representation | **REPRODUCED (record)** | `N3_delay_check.csv`, SCR 5 / 500 µs: continuous root 2.85 kHz (above f_N), ζ 0.139; `N1_discrete` 2.47 kHz, ζ 0.153; EMT twin 2.50 kHz, ζ 0.074–0.086. At SCR 1.25 neither model matches the EMT. |
| 4 | Aliasing and measurement averaging created discrepancies near the Nyquist frequency | **PARTIALLY SUPPORTED** | The discrepancy is real (#3), but Phase N never isolated its cause. O1.3 tests it: at 500 µs the averaging is **not** the cause; at 600 µs it is a large effect (see `O1_Aliasing_Investigation.md`). |
| 5 | PCC capacitance and LCL dynamics substantially changed the stability of L-designed controllers | **REPRODUCED (record)** | Every one of 8 L-designed controllers is stable in 192/192 hold-out cases on the L plant, and in at most 72/192 on any C or LCL plant (A/B/C ≤ 18). |
| 6 | Some redesigned controllers remained unstable without suitable active damping | **REPRODUCED (record)** | N2b on C05: 8/10 runs reach training J ≈ 0.002–0.033 with f_c at the 100 Hz bound; 172–181/192 hold-out cases stable and 12/24 validation cases stable. Two runs (s5004 A/B) were infeasible. No architecture contained active damping. |
| 7 | EMT agreement promising for low-frequency PLL/grid modes, incomplete for higher-frequency modes | **PARTIALLY REPRODUCED** | Equilibrium passes in the L cases; the classification flag passes in 10/12 cases (it fails for L4 in both designs). The response-based comparison (`resp_*`) passes for L1/L2 (4 of 12 rows). The ring-down flags `mode_pass` / `worst_pass` are **False** in every L row: switching sidebands at 100–400 Hz dominate the ring-down identification. See D-O-1. |
| 8 | External benchmark reproduction remained incomplete | **REPRODUCED** | Wu et al.: not completed. Burgos-Mellado: T1 15/15; the crossing statements T2 0/2. The delay sweep (`N3_burgos_delay_summary.json`) matches the published crossing only at T = 100 µs, SCR 2.59. |
| 9 | The incremental SSDC benefit was not confirmed | **REPRODUCED** | Endpoint as #1. The basin ablation (K → 0) changes EMT damping by ≤ 0.022 at SCR 5 / 500–700 µs. |

## 3. Source and model-consistency audit (O0.1 / O0.2)

| item | finding |
|---|---|
| Per-unit bases | Consistent across CutM/N2 (pu, ω_b = 2π·50) and N3_emt/O_emt (S_b 1 MVA, V_LL 690 V, Z_b, L_b, C_b derived). `O_sampled` uses the EMT's SI network and the EMT's pu conversion: **identical by construction** (shared `N3_emt.network`, `grid_si`, `op_point`). |
| Operating point | All models use the same reactive set-point rule (`op_point`: \|V_PCC\| = 1 at I = 1 pu); the equilibria agree (O1 V2: pre-event offset ≤ 0.001 pu). |
| dq frame | Continuous models: PLL-frame dq with δ = θ − ω_b t. EMT and sampled model: the same angle (trapezoidal θ update). The sampled model works in a local frame rotated by −ω_b t_k, which makes the one-sample map time-invariant. |
| Sampling | 5 kHz single-update at the carrier valley in the EMT, the sampled model and `N1_discrete`. |
| PCC measurement | EMT: average of the previous period, rotated by +ω_b T_s/2. Sampled model: identical. The continuous models (CutM/N2) and **`N1_discrete` have no averaging and no discrete measurement**: the controller is continuous, and only the actuation path is ZOH-sampled. |
| Controller discretisation | EMT and sampled model: trapezoidal PLL and PI integrators, Tustin filters, discrete SSDC buffer. Continuous models: continuous. `N1_discrete`: continuous controller states discretised **together with the plant** by ZOH. This is not the implemented controller, and O1.3 shows it is the main cause of finding #3. |
| Feed-through / algebraic loop | In the continuous model it is the closed-form D11, with ρ(D11) < 1 as the Phase-N constraint. In the sampled model the predictor uses the command **actually applied** in the previous period, so there is no algebraic loop: the feed-through appears as a one-sample delay loop, and ill-posedness shows up as ρ(A_d) ≥ 1. The well-posedness condition is therefore contained in the discrete stability criterion and needs no separate constraint. |
| Delay meaning | T_di = computation delay plus ZOH half-sample. EMT: T_di = (1.5 + n) T_s. Sampled model: τ = T_di − T_s/2 = (m + f) T_s, fractional f exact. T_di < 100 µs (< T_s/2) cannot be realised with 5 kHz single-update PWM. The hold-out's 50 µs cases are evaluated at 100 µs and flagged. |
| Anti-windup and limits | EMT: conditional integration, 1.1 pu current limit, 1.25 pu voltage limit, SSDC ±0.1 clip. The linear models check that the limits are inactive at the equilibrium. |
| Objectives | Phase M: Padé(5,5) in-band ζ. Phase N: exact-delay roots ≤ 2.5 kHz, plus well-posedness. Phase O: sampled-data spectrum with ρ < 1 hard (`O_objective.py`). The training set (28), hold-out set (192), validation set (24), Class-P30A thresholds and bounds are unchanged from Phase N. |

## 4. Gate O0

**PASS.** The baseline reproduces: all re-computed values are identical, the manifest is intact and the tests pass. The protocol was frozen at 2026-10-12 22:50:56 UTC (`O0_Frozen_Validation_Protocol.json`, sha256 `8ba08eb9…`), before any O1 or O2 optimisation run.

Two qualifications are recorded rather than hidden: findings #2, #4 and #7 are only partially reproduced (`O0_Unresolved_Discrepancies.md`), and the post-freeze changes are listed in `results/O/O_change_log.txt`.

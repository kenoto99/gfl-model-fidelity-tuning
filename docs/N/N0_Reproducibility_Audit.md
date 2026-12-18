# N0 — Reproducibility audit of the Phase M package

Scope: the supplied `Phase_M_Decision_Package.zip` (code, results, documents), `Phase_M_DATA.zip` (time series) and `Phase_M_CHECKPOINTS_and_Appendix.zip` (optimiser pickles), audited before any Phase-N experiment. Scripts: `src/N0_audit.py` (→ `results/N/N0_audit.json`, `N0_wellposedness_reproduction.csv`), `src/N0_pilot.py` (→ `results/N/N0_pilot.json`, `N0_pilot_winners_corrected.csv`). All numbers below are read from those files. Discrepancies are collected separately in `N0_PhaseM_Discrepancies.md`; the frozen protocol is `results/N/N0_Frozen_Protocol.json`.

## 1. Provenance of the starting point

| item | result |
|---|---|
| SHA-256 manifest (`M_SHA256_MANIFEST.txt`, 215 entries) | 214 match; 1 mismatch: `CHANGELOG_M.md` (edited at the 22:30 closure after the manifest was written — D1); 2 entries (`M4_timeseries_ds10.npz`, `M4_emt_timeseries.npz`) were absent from the Decision Package and are supplied by `Phase_M_DATA.zip` with matching hashes |
| optimiser checkpoints | 120 pickles; the 100 that correspond to rows of `M1_All_Runs.csv` (the 4 Nelder–Mead rows have no checkpoint) agree with the CSV in best objective (|Δ| < 1e-9) and evaluation count (4000) — 0 mismatches; the other 20 are the 10 M2c runs and 10 M2/M2b duplicates |
| Phase-M evaluation count | 442 000 objective evaluations (104 CSV rows + 10 M2c runs), all counted (failed 0, infeasible 134 000 ≈ 30 %) |
| source code | 122 files in `src/`; the chain `K_cutmodel.Cut → K3_model.CutK → K_s3_model.CutS3 → K4_model.CutK4 → M_model.CutM` and `K4_2_optimize.evaluate → M_opt.obj` was read line by line (sections 3–4) |

## 2. Key Phase-M statistics recomputed from the raw run records

Recomputed from `M1_All_Runs.csv` (10 000-resample bootstrap, rng seed 0, as pre-registered in Phase M) and compared with `M_primary_endpoint.json` / `M_secondary_tests.csv` / the Phase-M documents:

| comparison (class, bounds, DE 10 vs 10 seeds) | quantity | recomputed | reported | agrees |
|---|---|---|---|---|
| SSDC_F vs SF_ALL, P30A, BASE | training, training-selected winners | +0.0563 | +0.056 | yes |
| | training, HL shift [95 % CI] | +0.0336 [−0.0000, +0.0534] | — | — |
| | hold-out, training-selected winners | +0.0100 | +0.010 | yes |
| | hold-out, HL shift [CI], MWU p | +0.0051 [−0.0139, +0.0143], p 0.385 | +0.0051, p 0.385 | yes |
| SSDC_F vs SF_ALL, R, BASE | hold-out, HL shift [CI], p | +0.1070 [−0.0000, +0.1125], p 0.064 | +0.1070, p 0.064 | yes |
| SSDC_F vs SF_ALL, P30A, EXP (pre-registered primary) | hold-out | both −1.0 in 10/10 seeds (degenerate) | degenerate | yes |
| M2c (post hoc, 1.2 kHz window, 5 + 5 seeds) | training medians | SSDC_F 0.9090 vs SF_ALL 0.9089 (HL −0.0000 [−0.0025, +0.0021]) | 0.905–0.909 vs 0.905–0.912 | yes |
| | hold-out (wide metric) HL [CI], p | −0.0025 [−0.0182, +0.0134], p 0.69 | 0.33–0.36 both | yes |
| | K of the 5 SSDC_F winners | 0, 0, 0, 0, 0 | K = 0 in 5/5 | yes |

Additional facts read from the records: at BASE/P30A the SSDC gain collapses to zero in 3 of 10 DE seeds and in 0 of 5 CMA seeds; at EXP/P30A (pre-registered M2) in 4 of 10; the EXP training objective is saturated at J = 1.0 (median 1.000 SF_ALL, 0.998 SSDC_F) — the pre-registered EXP comparison carried no information even before the hold-out failure.

**Conclusion of §2:** every Phase-M headline number is reproduced from the raw records to the printed precision. The Phase-M arithmetic is not in question; its *metric* and *constraint scope* are (§§3–4).

## 3. The exact objective function and frequency-selection logic

`K4_2_optimize.evaluate` (unchanged through Phases K4, L, M): for each of 7 (SCR, uncertainty) training groups the delay-free model is linearised once, then for each of the group's delays the Padé-5 closed-loop eigenvalues are formed and scored by `K3_model.metrics`:

```python
BAND = 2*pi*400
def metrics(lam):
    mre = lam.real.max()
    osc = lam[(lam.imag > 1e-6) & (abs(lam) < BAND)]
    z = min(-osc.real/abs(osc)) if len(osc) else 1.0
    if mre >= 0 and (len(osc) == 0 or osc.real.max() < mre - 1e-9): z = min(z, -1.0)
    return mre, z
```

Synthetic-spectrum tests (`N0_audit.json: metric_logic`, 8 cases, all behaving as the code reads):

| spectrum | returned ζ | meaning |
|---|---|---|
| only a stable 500 Hz mode with ζ = 0.05 | **1.0** | a poorly damped mode above 400 Hz is invisible and the case is scored as perfectly damped |
| stable 500 Hz ζ 0.05 + in-band ζ 0.5 | 0.5 | the out-of-band mode is ignored |
| unstable 500 Hz mode + in-band ζ 0.5 | −1 | instability at any frequency IS caught (max Re ≥ 0 rule) |
| unstable real pole | −1 | caught |
| stable real pole only | 1.0 | real poles never receive a damping ratio (correct) |

So the Phase-M objective is **blind to the damping, but not to the instability, of modes above 400 Hz**, and it reports ζ = 1 whenever no oscillatory mode lies below 400 Hz. This is exactly the mechanism of the M6-1 finding and of the saturated EXP objective (J = 1): at the EXP bounds the optimiser moved every oscillatory mode above the window.

M2c (post hoc) widened the window to 1.2 kHz with Padé-7/9. The "artefact poles" that forced the re-declaration from 2 kHz to 1.2 kHz are identified in this audit (D2): they are the open-loop poles of the Padé block of the **1 ms SSDC delay channel**, present in every architecture (the block is built even when K = 0), at the same frequencies for every design — 1202/1356 Hz (n = 5), 1613/1712/1926 Hz (n = 7), 2028/2103/2246/2507 Hz (n = 9) — with no exact-delay root within 25 % of them (argument-principle count 0 in every disc). The measured Padé validity of the *inner* delay channel is much wider than those frequencies (relative error < 1e-2 up to |s|T = 5.8 (n = 5), 9.0 (n = 7), 12.3 (n = 9); i.e. 2.0, 3.2, 4.4 kHz at 450 µs).

Exact-delay roots of the Phase-M winners that **both** windows exclude (`N0_pilot_winners_corrected.csv`): the BASE SF_ALL winner at (SCR 1.25, 450 µs) has exact roots at 2240 Hz (ζ 0.140) and 2284 Hz (ζ 0.131); the M2c winners have their worst root at 2303–2305 Hz (ζ 0.140–0.147). These are the neutral root chain of the predictor/feed-forward feed-through (§4): Re s → ln ρ(D11)/T_di, so ζ → −ln ρ/(2π f T_di), e.g. ρ = 0.42, T_di = 450 µs → ζ = 0.13 at 2.3 kHz. They lie below the 2.5 kHz Nyquist frequency of the 5 kHz sampled controller that every Phase K–M EMT model implements, so they cannot be dismissed as above the model's reach; the frozen protocol therefore counts every exact root up to the Nyquist frequency and verifies the chain against a sampled-data model in N1.

Scored with the corrected metric (same designs, no re-tuning): BASE SF_ALL J = 0.131 (hold-out min ζ 0.118), BASE SSDC_F 0.104 (0.096), M2c SF_ALL 0.140 (0.120), M2c SSDC_F 0.147 (0.126); the four pre-registered EXP winners are ill-posed at SCR 5 (J = −1).

## 4. The reported well-posedness failure, reproduced

The algebraic feed-through of the delay-free part from the delayed converter voltage `v_act` to the command `v_cmd` is, in closed form (derived from `CutK4.f`; verified against the numerical `G[3][:2,:2]` to 4.2e-9 over 5 SCRs × 8 designs):

D11 = (−K_pi + j X_f − R_v) · T_p ω_b / X_f · (1 − a) + g · a,  a = X_g / (X_f + X_g)

i.e. |D11| → 2π f_c T_p √(1 + ((X_f + R_v)/K_pi)²) on a stiff grid (a → 0) and → g on an infinitely weak one. The delayed loop u_d(t) = D u_d(t − T) + … is a neutral difference equation; its characteristic roots at large |s| approach Re s = ln ρ(D11)/T_di. ρ ≥ 1 therefore means infinitely many right-half-plane roots — the interconnection is not a stable well-posed system, independent of any gain threshold. Row 3 of D is zero (the SSDC delay input is a filter state), so the strong-stability supremum over the two delay phases equals ρ(D11) exactly.

| training-selected winner | f_c·T_p | ρ(D11) at SCR 1.25 / 3 / 4 / 5 / 10 / ∞ | consequence |
|---|---|---|---|
| M2 SF_ALL (EXP, pre-registered) | 0.496 | 0.11 / 0.61 / 0.90 / **1.15** / 1.93 / 3.76 | at SCR 5: 24 RHP roots by the argument principle (R = 20 kHz, residual 0), chain roots found at Re ≈ 392–447 s⁻¹ (predicted ln ρ/T_di = 464); the Phase-M `exact_eval` (Newton from Padé seeds below 1.5 kHz) finds **0** RHP roots; Padé-5 reports max Re = 8.4e5 (a spurious huge real pole from the near-singular Padé interconnection), i.e. flagged unstable for the wrong reason |
| M2 SSDC_F (EXP) | 0.489 | 0.12 / 0.59 / 0.89 / **1.13** / 1.91 / 3.72 | same (24 RHP roots) |
| M2c SF_ALL (post hoc, |D|max ≤ 0.9 over training SCR ≤ 3) | 0.282 | 0.39 / 0.10 / 0.21 / 0.34 / 0.77 / **1.80** | well-posed on the hold-out envelope; crosses ρ = 1 at SCR 14.8 |
| M2c SSDC_F | 0.27 | 0.37 / 0.09 / 0.20 / 0.33 / 0.75 / **1.74** | crosses at SCR 15.6 |
| M1 SF_ALL (BASE) | 0.180 | 0.42 / 0.12 / 0.08 / 0.16 / 0.50 / **1.31** | well-posed to SCR ≈ 20 |
| M1 SSDC_F (BASE) | — | 0.51 / 0.27 / 0.17 / 0.11 / 0.23 / 0.86 | well-posed for every SCR |

The return-difference margin min_{|z|=1} σ_min(I − z D11) equals 1 − |D11| for this (normal) 2 × 2 block; at SCR 4 the pre-registered EXP winners have σ_min ≈ 0.10 (ill-conditioned) and at SCR 5 the interconnection is singular for some delay phase.

Implications carried into the frozen protocol: (i) the well-posedness condition is ρ(D11) < 1 over the declared envelope SCR 1.1–5 (end points, by convexity in a) with no tunable threshold; the Phase-M penalty 10·max(0, |D|max − 0.9) over the training SCRs (≤ 3) was non-binding at the M2c optima (|D|max 0.40–0.45) and did not cover the stiff end of the hold-out; (ii) the stiff-limit ρ and the crossing SCR are reported for every design (N2.4), because every Phase-M winner except BASE SSDC_F is ill-posed on a sufficiently stiff grid.

## 5. Design-space bounds, constraints, architecture labels and parameter interpretation

* Bounds (`M_opt.BASE/EXP`) and the log-scaled variables (`pf`, `fP`, `fN`) read as documented in M2; the EXP set is kept unchanged in Phase N. Observation: at EXP, f_c ≤ 500 Hz and T_p ≤ 1 ms admit f_c·T_p up to 0.5, whereas ρ(D11) < 1 at SCR 5 needs roughly f_c·T_p ≲ 0.3 (design dependent) — the bound set itself is not the error; the missing constraint was.
* Class P30A (`K4_2_optimize.CLASSES`, `classP_violation`) applies identically to all architectures (bandwidth ≥ 30 Hz, peak ≤ 2, rise ≤ 30 ms, settle ≤ 60 ms, i_d bandwidth ≥ 50 Hz) with linear Padé-5 proxies; unchanged.
* Architecture labels (`M_opt.ARCH`): SF_ALL = Stage-4 `ALL_SSDCfree` (vars fc_cl, fz_cl, fn_pll, z_pll, g, pf, Rv, Tp_us; pred = True); SSDC_F = `F_ALL+SSDC` (+K, phi, fll; effort constraint); SF_PLEAD (+phiP, fP); SF_PLUS (+fN, zN). Parameter interpretation re-read in `M_model.CutM.f`/`pll_err`: signal order v_q → pf → notch → lead → PLL PI; the SSDC acts on i_d* with the 1 ms delay T_d; the predictor horizon T_p is held fixed across the delay cases (no perfect delay knowledge) — consistent with the documents. The brief's architecture "D: delay compensation / feed-forward filtering" is contained in SF_ALL (predictor + PLL input filter + R_v); SF_PLUS is used as the fourth arm.
* Training/validation/hold-out sets and the selection rule read as documented (`K4_2_optimize.CASES`, `M_opt.validation_cases`, `K_s3_validate.holdout_cases`, `S3_config.json`).

## 6. Feasibility pilot and budget

Corrected objective (frozen version): 0.30–0.37 s per well-posed evaluation on one core (28 training cases; exact roots by batched Newton 7–8 ms per case; class-P proxies 35 ms). Plan: 40 DE runs + 20 CMA runs × 4000 evaluations = 240 000 evaluations ≈ 22 CPU-h ≈ 11 h on the 2 available cores (checkpointed every 500 evaluations). Completeness of the root finder on 56 (design, case) checks against the argument principle: 8 count mismatches (all real or double poles) and **0 metric-changing misses**.

## 7. Gate N0

| requirement | status |
|---|---|
| all Phase-M code, results, checkpoints and reviews inspected | done |
| key statistics recomputed from raw records | done — all reproduced |
| exact objective and frequency-selection logic verified | done — blind to stable modes above 400 Hz; instability caught |
| well-posedness failure reproduced | done — closed form, neutral chain, 24 RHP roots at SCR 5 |
| bounds, constraints, labels verified | done |
| protocol frozen before new runs | done — SHA-256 `a10db34e…` at 20:35 |

Gate N0: **PASSED** (with the discrepancies D1–D7 recorded).

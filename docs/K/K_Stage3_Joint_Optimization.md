# K Stage 3 — Task 1: Joint Optimisation with Equal Budgets

**Status: COMPLETED.**

Every number in this report is NEWLY COMPUTED and saved in `results/K/S3_*`. No result claims global optimality; every result comes from a budget-limited stochastic search.

## 1. Declared set-up (`results/K/S3_config.json`, written before any run)

**Objective (common to all architectures).** J_rob is the minimum, over 30 training cases, of the least in-band damping ratio. The training cases are SCR {1.25, 1.4, 1.6, 2.0, 3.0} × inner delay {0, 100, 150, 200, 300, 450} µs. Plant and modelling assumptions:
- nominal plant, X/R 10, voltage-support operating point;
- SSDC delay 1 ms;
- Padé-5 delay model (validated: |ζ_Padé5 − ζ_exact| ≤ 2.8e-8 over all 510 verification cases, §4);
- an unstable real root counts as ζ = −1.

**Constraints:**
- Current and voltage limits must be inactive at every operating point (|i*| ≤ 1.1, |v| ≤ 1.25).
- In the saturation-aware SSDC architectures (`*_sat`), the peak disturbance-to-supplementary-current gain max_ω |H_{E→u}(jω)| (1–1000 Hz) is limited to ≤ 0.5 pu/pu. The rationale: a 10 % grid-voltage step must not use more than half of the ±0.10 pu SSDC authority. The gain is checked at SCR {1.25, 2.0} × {300, 450} µs, and any excess is penalised at 10 × the excess.

**Search variables and bounds:**

| Variable | Range |
|---|---|
| Current-loop bandwidth f_cl | 100–300 Hz |
| PI zero f_z | 5–40 Hz |
| PLL natural frequency f_n | 8–35 Hz |
| PLL damping ζ_PLL | 0.5–1.0 |
| PCC feed-forward gain g | 0.3–1.0 (continuous) |
| PLL input filter f_pf | 10–300 Hz (log scale) |
| Virtual-resistance active damping R_v | 0–0.2 pu |
| SSDC gain K | 0–3 |
| SSDC phase φ | ±60° |
| Lead-lag centre | 15–45 Hz |

**Performance class.** The `*_perf` architectures additionally require f_cl ≥ 200 Hz and f_n ≥ 15 Hz.
- **This is a design assumption with no physical justification given here** *(added after independent review)*.
- In practice only the f_n floor is active, because relaxed winners already sit at f_cl ≈ 300 Hz.
- f_n is not a bandwidth measure when ζ_PLL is free. The relaxed F5z design (f_n 8 Hz, ζ 2) has a PLL −3 dB bandwidth of about 34 Hz, close to F5P's 37 Hz (reviewer's calculation).
- The performance-class conclusions are therefore conditional on this parametrisation-dependent constraint. It should be restated as a physical specification (PLL bandwidth or response time, current-loop rise time, grid-code response time).

**Delay compensation (`pred`).** A first-order derivative predictor whose horizon equals the known inner delay of each case.

**Optimiser and budget.**
- Differential evolution (rand/1/bin, F 0.7, CR 0.9, population 24, Latin-hypercube start).
- **1200 evaluations per run, 3 seeds (11, 22, 33) per architecture.**
- The budget is equal regardless of dimension. Because the SSDC architectures have 3 extra parameters, this is conservative against the SSDC.
- Convergence check: 2× budget reruns (seed 44) of the two decisive architectures.

**Architectures:**

| Label | Type | What is optimised | Search space |
|---|---|---|---|
| F0 | SSDC-free | full feed-forward, inner loop only | 4-D |
| F1 | SSDC-free | + g | 5-D |
| F2 | SSDC-free | + g + PLL input filter | 6-D |
| F3 | SSDC-free | + g + R_v | 6-D |
| F4 | SSDC-free | + g + predictor | 5-D |
| F5 | SSDC-free | + g + PLL filter + R_v + predictor (strongest) | 7-D |
| S1 | SSDC | g + SSDC, unconstrained effort | 8-D |
| S2 | SSDC | g + SSDC, saturation-aware | 8-D |
| S3 | SSDC | F5 + SSDC, saturation-aware | 10-D |

Performance-class versions: F1P, F5P, S2P, S3P.

**Mandatory baselines** (evaluated with the same objective):

| Label | Design |
|---|---|
| B1 | R, full feed-forward |
| B2 | R_ff, g = 0.5 |
| B3 | R_ff, g = 0.75 |
| B4 | R_ff, g = 0.75 + SSDC (K = 2.7, φ = −30°) |
| B5 | K3 PLL-only design |
| B0 | ORIG |

## 2. Results (`S3_opt_best.csv`, `S3_opt_trace.csv`, `S3_baselines.csv`, `figS3_01`)

| Architecture | J_rob per seed (11 / 22 / 33) | Spread | 2× budget |
|---|---|---|---|
| F0 full feed-forward | 0.329 / 0.329 / 0.329 | 0.000 | |
| F1 + g | 0.609 / 0.599 / 0.604 | 0.010 | |
| F2 + g + PLL filter | 0.637 / 0.625 / 0.619 | 0.018 | |
| F3 + g + R_v | 0.623 / 0.622 / 0.615 | 0.008 | |
| F4 + g + predictor | 0.762 / 0.762 / 0.761 | 0.001 | |
| **F5 strongest SSDC-free** | **0.786 / 0.792 / 0.809** | 0.023 | 0.796 |
| S1 g + SSDC (no effort limit) | 0.672 / 0.673 / 0.667 | 0.006 | |
| S2 g + SSDC, saturation-aware | 0.626 / 0.633 / 0.627 | 0.008 | |
| **S3 F5 + SSDC, saturation-aware** | **0.811 / 0.808 / 0.798** | 0.013 | 0.813 (with K = 0.14) |
| F1P (performance class) | 0.410 / 0.451 / 0.410 | 0.041 | |
| S2P (performance class) | 0.442 / 0.518 / 0.496 | 0.077 | |
| **F5P (performance class)** | **0.601 / 0.605 / 0.592** | 0.013 | |
| **S3P (performance class)** | **0.797 / 0.770 / 0.766** | 0.031 | |

**Baselines (same objective):**

| Baseline | J_rob | Note |
|---|---|---|
| B1 | 0.329 | |
| B2 | 0.516 | |
| B3 | 0.483 | |
| B4 | 0.637 | violates the effort limit: \|H_{E→u}\| = 0.571 > 0.5 |
| B5 | 0.155 | |
| B0 | −0.228 | |

**Joint SSDC-free optimisation exceeds every Stage-2 baseline:**
- Continuous g alone (F1, 0.60–0.61) beats B4, the SSDC design from Stage 2, under the saturation-aware rules. It is close to B4 under the unconstrained rules.
- The predictor (F4, 0.76) and all SSDC-free measures together (F5, 0.79–0.81) go far beyond B4.

**On the training set, the joint SSDC benefit is small or absent when slow PLLs are allowed:**
- S3 − F5 = +0.002 (best vs best, 0.8106 vs 0.8085), within the seed spread. *(Corrected after independent review: previously stated as +0.005.)*
- The 2× budget S3 run drove the SSDC gain almost to zero (K = 0.14) and still gained only +0.018 over the 2× F5 run.

**The training-set benefit is large under the performance constraint:**
- S3P − F5P = +0.19 (best vs best).
- S2P − F1P = +0.07.

**Convergence** *(corrected after independent review)*.
- **No run is converged.** All results are budget-limited optima.
- Evaluations needed to come within 0.005 of each run's final value (`S3_opt_trace.csv`):
  - SSDC-free architectures (F1–F5, F5P): 649–1033;
  - SSDC architectures: 769–1200;
  - the 2× budget S3 run was still improving at evaluation 2149 of 2400.
- Seed spread of the final value: ≤ 0.023 (relaxed class), ≤ 0.041 (F1P) and ≤ 0.077 (S2P) in the performance class.
- The 2× budget changed the best value by < 0.02.
- Equal budgets with more dimensions put the SSDC architectures at the larger disadvantage.

**Bound activity** *(made per variable after independent review)*.
- **On a bound in essentially every winner:** f_cl → 300 Hz, and f_n → 8 Hz (relaxed) or 15 Hz (performance floor).
- **Interior in several winners:**
  - R_v is 0.038 in F5 s11 and 0.031 in F5P s22, although it sits at 0.2 elsewhere.
  - f_pf is 51–57 Hz in F2 and in F5 s11/s33.
  - ζ_PLL is 0.81–0.93 in the relaxed class.
- **Back on its bound:** ζ_PLL returns to the 2.0 bound in the relaxed widened runs (F5z s33, S3z s11/s22).
- J is therefore **bound-limited** (f_cl, f_n) and depends on the declared ranges.
- The reviewer's coarse one-at-a-time extensions all lowered J (R_v 0.2 → 0.6, f_cl → 400 Hz, ζ_PLL 2 → 3). There is no evidence that these bounds starve the SSDC-free designs, but this was not a joint re-optimisation.

## 3. POST-HOC fairness extension — wider PLL damping (`src/K_s3_fairness.py`, `S3_fairness_*`)

**Why.** Two observations motivated this extension:
- The SSDC-free performance-class winners sat on ζ_PLL = 1.0.
- Root continuation (Task 4) shows that the SSDC damps the slow PLL-synchronisation root family.

So the SSDC could be getting credit for damping that the PLL itself could provide. All six decisive architectures were therefore re-run with ζ_PLL ∈ [0.5, 2.0], using the same budget and seeds. **This step is labelled POST-HOC.**

| Pair (ζ_PLL ≤ 2) | SSDC-free J per seed | SSDC J per seed | Difference (best vs best) |
|---|---|---|---|
| F5z vs S3z (relaxed) | 0.815 / 0.815 / 0.816 | 0.829 / 0.818 / 0.812 | +0.013 |
| F5Pz vs S3Pz (performance) | 0.721 / 0.717 / 0.718 | 0.757 / 0.767 / 0.766 | **+0.046** |
| F1Pz vs S2Pz (performance, g only) | 0.519 / 0.518 / 0.519 | 0.562 / 0.561 / 0.588 | +0.068 |

**With a stronger SSDC-free competitor, the SSDC's training-set advantage in the performance class shrinks from +0.19 to +0.05.** It stays positive in every seed.

## 4. Exact verification of the winners (`S3_verify_exact.csv`, `S3_verify_summary.json`)

The check covers 17 designs (all baselines except B0, and every Task-1 winner) at all 30 training cases (510 cases).
- Exact-delay Newton roots and argument-principle counts agree in **510/510** cases.
- All 510 cases are stable.
- Maximum |ζ_Padé-n − ζ_exact|: 1.4e-4 for n = 3, 2.8e-8 for n = 5, 4.0e-12 for n = 7, 2.0e-11 for n = 9.
- **The Padé-5 objective is therefore exact to 3e-8.**

## 5. Task 1 conclusion

1. **Joint versus sequential optimisation.** The Stage-2 SSDC result (B4, sequential: inner loop first, then SSDC) is surpassed by SSDC-free joint designs. The g = 0.75 "niche" was an artefact of the coarse g grid and sequential tuning.
2. **Relaxed bounds, slow PLL allowed.** The jointly optimised SSDC gives no meaningful training-set benefit over the strongest SSDC-free design: +0.002 at 1× budget and +0.018 at 2× budget, both within the seed spread.
3. **Performance class (f_cl ≥ 200 Hz, f_n ≥ 15 Hz).** A saturation-aware SSDC adds +0.05 (with ζ_PLL ≤ 2) to +0.19 (with ζ_PLL ≤ 1) in J_rob. **This is the only training-set regime in which the SSDC adds a consistent margin.** That regime is defined by an f_n floor that is not physically justified (§1).
4. All results are budget-limited, not converged optima.

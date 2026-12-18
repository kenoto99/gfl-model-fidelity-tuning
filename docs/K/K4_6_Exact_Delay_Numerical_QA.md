# K4.6 — Exact-Delay and Numerical QA

**Status: COMPLETED.** Code `src/K4_6_numerics.py` (parts pade / jac / branch / disc), `src/K4_6_smallsignal.py`. Results `results/K/K4_6_pade_exact.csv`, `K4_6_artefacts.csv`, `K4_6_jacobian.csv`, `K4_6_smallsignal.csv`, `K4_6_branches.json`, `K4_6_discrete_xval.csv`. Logs `logs/K/K4_6_*.log`. QA set: the best designs of ALL / F / G in classes R, P30 and (ALL, F) P30A, and the comparators F5, S3, F5P, S3P, B4 (13 designs).

## 1. Padé order vs exact-delay roots (13 designs × 12 cases: SCR {1.25, 2.0, 3.0} × delay {100, 300, 450, 600} µs)

| Padé order n | max \|ζ_min(Padé-n) − ζ_min(exact)\| over 156 cases |
|---|---|
| 3 | 9.8e-5 |
| 5 | **5.2e-8** (the order used in every optimisation and hold-out) |
| 7 | 4.0e-12 |
| 9 | 7.9e-12 (round-off floor) |

Exact roots: Newton iteration on the characteristic matrix seeded from the Padé-9 eigenvalues (10–14 distinct roots found per case); all 156 cases are stable in the exact model (max Re < 0).

## 2. Argument-principle counts and completeness of the root set

Two contours per case: Re s > 0 and Re s > −100 s⁻¹, both with \|s − σ\| < 2π·1500 rad/s.
- Re s > 0: count 0 in 156/156 cases, consistent with the exact roots (no unstable root).
- **Re s > −100: the count (3–5 roots) equals the number of exact roots found in that region in 156/156 cases** (winding-number residual ≤ 2e-15). The root set used for ζ_min is therefore complete for every root with Re s > −100 s⁻¹, i.e. for every in-band root with ζ < 100/(2π f): all roots with ζ < 0.04 up to 400 Hz, ζ < 0.4 up to 40 Hz, ζ < 1.6 up to 10 Hz. A poorly damped root missed by the Padé seeds would have been detected. (Stage 3 counted only Re s > 0.) *Qualification (review correction 6):* the guarantee is weaker for the long-delay cases, where the critical 70–180 Hz family has Re ≈ −580 to −610 s⁻¹ (ζ ≈ 0.6) and lies outside the −100 s⁻¹ contour; for those cases completeness rests on the Padé seeding and the Padé-5/7/9 agreement, not on the count.

## 3. Approximation artefacts vs physical modes

Padé-9 eigenvalues without an exact-root partner within 1 % of \|λ\|: 1870 over the 156 cases (the Padé chains), **none in band** (\|λ\| < 2π·400 rad/s). Their frequencies are 62 Hz–90 kHz and their damping ≥ 0.037, but every one with f < 400 Hz has \|λ\| > 2π·400 because of its large real part. **The reported ζ_min is never a Padé artefact**: in every case the least-damped in-band Padé-5 root has an exact-delay partner (Table 1) and the artefacts are out of band.

**A second artefact, documented in §4:** the Padé approximant has a direct feed-through (D = ±1 per delay block), so a *linear step response* of the Padé model starts with a spurious instantaneous jump (−0.20 to −0.62 per unit i_d* step in P) that the true delay system does not show; it vanishes within about two inner delays. It affects step-response *proxies* (the K4.2 Class-P checks use rise/settling times, which are evaluated after the jump has decayed and were validated against the nonlinear model in K4.1 to ≤ 1.2 ms), not eigenvalues or frequency responses.

## 4. Jacobian verification and small-signal consistency

- Central-difference Jacobians with h = 1e-5, 1e-6, 1e-7 (default) and 1e-8: the least-damped in-band ζ changes by ≤ 7e-8 and its frequency by ≤ 6e-5 Hz across the four step sizes, for all 13 designs at SCR 1.25 and 3.0. A Richardson-extrapolated Jacobian (h = 1e-6 and 2e-6) differs from the h = 1e-7 Jacobian by ≤ 6e-10 in relative Frobenius norm. The Jacobian is converged to round-off.
- Linear (Padé-5) vs nonlinear (K_sim4) responses to i_d* steps, after the first 5 ms (Padé feed-through excluded), per unit step: **≤ 0.010 (max) / 0.003 (median) for a 0.002 pu step**; 0.11 / 0.03 for 0.02 pu; 0.75 / 0.16 for 0.1 pu. The linear model is consistent with the nonlinear model in the small-signal limit; the growth with step size is the physical nonlinearity of P(i_d) in the weak grid (the final P per unit step falls from 0.26 to 0.06 at SCR 1.25 between 0.002 and 0.1 pu), not a modelling error.

## 5. Eigenvalue-branch tracking along the inner delay (0 → 600 µs, predictor horizon fixed)

Padé-9 eigenvalues matched by the Hungarian method in 10 µs steps; exact Newton confirmation of the least-damped root every 100 µs: **all converged, max deviation 1.5e-9 rad/s** (26 paths). The least-damped in-band root changes family one to three times along every path; the switches are listed in `K4_6_branches.json`. At SCR 1.25:

| Design | ζ_min at 0 / 300 / 600 µs | f of the least-damped root (Hz) | family switches (µs: f_from → f_to) |
|---|---|---|---|
| ALL_SSDCfree, R | 0.874 / 0.896 / 0.623 | 38 → 8.6 → 123 | 100: 38 → 8.5; 380: 8.6 → 115; 420: 117 → 83 |
| F_ALL+SSDC, R (K 0.06) | 0.841 / 0.920 / 0.625 | 41 → 10 → 127 | 300: 39 → 10; 430: 10 → 67 |
| ALL_SSDCfree, P30A | 0.883 / 0.872 / 0.579 | 4.6 → 149 → 121 | 270: 4.5 → 140; 400: 156 → 102 |
| F_ALL+SSDC, P30A (K 0.68) | 0.885 / 0.875 / 0.601 | 3.4 → 179 → 123 | 270: 3.4 → 180; 400: 168 → 96 |
| S3 (Stage 3) | 0.810 / 0.811 / 0.610 | 4.2 → 4.1 → 134 | 430: 4.1 → 129 |
| B4 (Stage 2) | 0.637 / 0.641 / 0.467 | 4.7 → 4.7 → 92 | 470: 4.7 → 82 |

Reading: below ≈ 300–450 µs the critical root is a slow (3–10 Hz) PLL-participating family; beyond it a 70–180 Hz current/delay family takes over and damping falls steeply. The co-optimised SSDC in P30A moves the slow family (3.4 vs 4.6 Hz) but the delay-driven family, which decides the long-delay margin, is the same for the SSDC-free and SSDC designs. Family labels close to a switch remain ambiguous (eigenvalue-distance matching, no eigenvector matching), as in Stage 3.

## 6. Discrete-time cross-validation (model form) — labelled cross-validation, NOT a benchmark

`K_sim4d`: sampled-data controller (regular sampling, one-sample computation delay, zero-order hold → average delay 1.5 T_s; PLL and PI by forward Euler, filters by Tustin, SSDC delay in samples) vs `K_sim4` (continuous controller + pure delay T_di = 1.5 T_s). Six designs (ALL and F in classes R and P30A, F5, S3) × SCR {1.25, 3.0} × {10 % sag, 10° jump} × T_s {100, 200, 400} µs = 72 pairs; both models start from the same exact equilibrium (pre-event drift ≤ 4e-15).

| T_s (↔ T_di) | pairs | max rel. difference of peak \|ΔP\| | max rel. difference of IAE | both alive |
|---|---|---|---|---|
| 100 µs (150 µs) | 24 | 1.7 % | 1.2 % | 24 / 24 |
| 200 µs (300 µs, the nominal case of the whole project) | 24 | 6.6 % | 2.2 % | 24 / 24 |
| 400 µs (600 µs) | 24 | 22 %; 8 of the 24 pairs exceed 10 % (all of them 10° phase jumps, 12–22 %); median 0.8 % | 4.6 % | 24 / 24 |

The dominant post-event mode identified by the matrix-pencil method agrees in damping to a median of 0.002 (46 pairs where both fits return a mode); the two outliers (differences 0.18 and 0.28) are cases where the response is nearly aperiodic (ζ ≈ 1) and the pencil picks different low-amplitude components, i.e. a limitation of the identification, not of the models. Maximum pointwise difference of P(t): 0.042 pu (at the sag edges); median relative peak difference over all 72 pairs 0.4 %. **The continuous-controller idealisation does not change any conclusion at the nominal 300 µs; at 600 µs the two model forms begin to differ quantitatively, which bounds the validity of the long-delay results.**

## 7. Time-step and tolerance

K4.3 §4: dt = 25 / 12.5 / 6.25 µs give identical outcomes and peak values to four decimals (max pointwise difference ≤ 1.8e-4 pu except at discontinuities). Equilibria are solved to a residual ≤ 1e-8 (asserted) and the exact-root Newton iteration to 1e-10 relative.

## 8. Conclusion of K4.6

Padé-5 is exact to 5e-8 in ζ for every design and case tested; the exact-root set is complete for Re s > −100 s⁻¹ by the argument principle; the minimum damping is always a physical (exact-delay) root and never a Padé artefact; the Jacobian is converged; linear and nonlinear models agree in the small-signal limit; the sampled-data model confirms the continuous model at the nominal delay. Agreement among Padé orders is not treated as physical validation: the physical validation that is still missing is an independent benchmark (K4.5) and an EMT/switching model.

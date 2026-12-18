# K Stage 3 — Final Decision: Does the SSDC Add a Genuine Incremental Benefit?

**Decision date:** 2026-10-09. This decision follows the independent review (`K_Stage3_Independent_Review.md`). All 17 required corrections from that review were applied before this document was written.

**What was asked.** Does the reduced-PCC-feed-forward + SSDC design deliver a genuine, reproducible advantage over the strongest independently optimised SSDC-free alternatives? The advantage has to survive (1) joint optimisation, (2) improved SSDC-free competitors, (3) saturation constraints and (4) genuine hold-out.

## 1. Evidence summary

All values below are damping ratios (ζ) unless stated otherwise.

| Test | Relaxed class (slow PLL allowed) | Performance class (f_n ≥ 15 Hz, f_cl ≥ 200 Hz) | Verdict |
|---|---|---|---|
| **(1) Joint optimisation** (equal budget, 3 seeds; `K_Stage3_Joint_Optimization.md`) | The Stage-2 SSDC design B4 (0.637) is beaten by SSDC-free joint designs: F4 0.762, F5 0.809. Joint S3 − F5 = **+0.002** (1×) and +0.018 (2×), within seed spread. | S3P − F5P = **+0.19**. Consistent in every seed. | PARTIALLY |
| **(2) Improved SSDC-free competitors** (POST-HOC wider PLL damping, ζ_PLL ≤ 2) | +0.013 on training. On hold-out, the worst SSDC seed vs the best SSDC-free seed gives **−0.021** (the seed ranges overlap). | Training gap +0.19 → **+0.046**, still positive in every seed. On hold-out, the worst SSDC seed beats the best SSDC-free seed by +0.046. | PARTIALLY |
| **(3) Saturation constraints** (`K_Stage3_Saturation_Robustness.md`) | All 26 time-domain tests settle for B4, F5 and S3. Clip ≤ 1 % of the horizon and never at the end. | S3P and F5P both diverge in the 20 % sag at SCR 1.25; S3P reached the clip before diverging. | PARTIALLY |
| **(4) Genuine hold-out** (192 linear conditions + 24 time-domain runs; `K_Stage3_Holdout_Validation.md`) | S3 beats F5 by +0.13 (best vs best), **but S3 with the SSDC removed (K = 0) still beats F5** (0.549–0.584 vs ≤ 0.527). The gap comes from the training objective, not from the SSDC. | S3P 0.48–0.52 vs F5P 0.23–0.37. With K = 0, S3P falls to 0.19, so the margin depends on the SSDC. In the time domain S3P fails HT9 (SCR 1.2, unity power factor, 10 % sag), where F5P survives. | PARTIALLY |

**Saturation details for test (3):**
- The effort limit (≤ 0.5) is enforced at only 4 design points. Off-design it is exceeded by up to 47 %.
- The current limit cannot bind in this set-up, so the fact that it was never reached shows nothing.
- The SSDC lowers peak ΔP by 19–65 % for phase jumps and for steps to a weaker grid. It raises peak ΔP by 31–68 % for steps to a stronger grid.

**Model-level numerics are sound:**
- Padé-5 and exact-delay roots agree to ≤ 5.7e-8 in ζ.
- The argument-principle counts agree in every case where they were made: 510/510 training cases and 239/380 hold-out cases.
- The reviewer independently recomputed the hold-out ζ, training J, effort and exact roots, and reproduced them.

## 2. What the evidence shows

1. **No benefit from the SSDC when slow PLLs are allowed.** If the inner loop and PLL are co-designed and a slow PLL is permitted, the SSDC adds no incremental benefit that can be attributed to it. The earlier "g = 0.75 + SSDC" niche came from sequential tuning on a coarse g grid. A continuous g plus a delay predictor beats it without any SSDC.
2. **A benefit when the PLL natural frequency is bounded below.** If f_n ≥ 15 Hz is required, a low-effort SSDC (K ≈ 1, effort ≤ 0.48 at the design points) adds a consistent, seed-robust margin, and that margin depends on the SSDC:
   - on training: +0.05 after the fairness correction;
   - on hold-out: the worst SSDC seed beats the best SSDC-free seed by +0.05 to +0.11.

   The SSDC also gives clear transient improvements for phase jumps and steps to a weaker grid.
3. **That regime rests on an assumption.** The f_n floor has no physical justification in this work. f_n is not a bandwidth measure when ζ_PLL is free: the relaxed F5z PLL has about the same −3 dB bandwidth as F5P (34 vs 37 Hz). Until the class is redefined by physical specifications, the advantage is **conditional on a design assumption**.
4. **The SSDC does not prevent large-signal failure.** Its damping benefit is linear and local. Survival under deep sags and near-loadability operating points (20 % sag at SCR 1.25; HT9) depends on the design, not on whether an SSDC is present.
5. **The validation covers operating conditions only, not model form.** Everything is in one averaged model. EMT, discrete-time control, PWM, frequency offset, LVRT current logic and the independent benchmark (K5) were not tested.

## 3. Required before any stronger claim (ranked)

1. Replace the f_n floor with physical performance specifications: PLL −3 dB bandwidth or response time, current-loop rise time, and grid-code reactive-current response. Then redo the F5P vs S3P comparison.
2. Use a robust training objective for both sides: parameter uncertainty, SCR ≤ 1.15, long delays, and the unity-power-factor operating point. Then re-compare.
3. Add stronger SSDC-free competitors:
   - damping of the frequency signal inside the PLL, which is the closest analogue of the SSDC;
   - higher-order or notch PLL prefilters;
   - SCR-scheduled gains with estimation error;
   - impedance-reshaping feedback;
   - a predictor trained with model and delay mismatch.
4. Make the saturation constraint cover the whole operating envelope and the phase and SCR disturbance channels. Test whether the clip causes the 20 % sag divergences. Add LVRT current logic.
5. Run time-domain tests across several noise seeds, with sustained sags, frequency offset, discrete-time control and PWM/EMT.
6. Use more budget or seeds until the optimisation traces plateau, since none is converged now. Add eigenvector-based continuation matching and a shifted-contour argument-principle check.
7. Complete K5 (independent benchmark agreement).

## 4. Limits of this decision

- **No global optimality is claimed.** All optima are budget-limited and sit on bounds (f_cl, f_n).
- **No quantum advantage is claimed.** VQLS remains outside the contribution.
- **No claim of readiness for IEEE Access submission is made.** The manuscript has not been drafted.
- **POST-HOC elements are labelled as such:** the ζ_PLL widening, the HT9 diagnostic and the reviewer's probes.
- **All failed, diverged and clipped runs are kept** in the result files.

---

## FINAL CONCLUSION

**B. SSDC incremental benefit CONDITIONAL and needs further validation.**

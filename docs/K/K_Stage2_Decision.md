# Phase K Stage 2 (K3–K4) — Decision

*2026-10-09. Author agent. The independent review (`K_Stage2_Independent_Review.md`) returned CONFIRMED WITH CORRECTIONS; its corrections are incorporated into K3 and K4. K5–K9 have not been started.*

## Question 1 — Do the redesigned inner controls eliminate the apparent need for an SSDC?

**For stability: yes, within the stated scope.** The scope is the nominal Phase A plant, the voltage-support operating point, a grid-frame delay with nominal angle compensation, SCR 1.25–3.0, delays 0–450 µs, and an X/R–SCR interpolation set.

- **No SSDC is needed.** A fair re-tune of the current PI and PLL, with the same budget and constraints as before, makes all 30 design cases stable (exact delays plus argument principle, 30/30). It also makes all 540 interpolation cases stable and gives 2–20× the original delay margin.
- **The PLL bandwidth alone does it.** Reducing the PLL bandwidth from 35 to 20 Hz already gives stability everywhere in that set.
- **The original "SSDC benefit" was an untuned-baseline artefact.** With the original inner controls, the best SSDC raises J_rob by +0.31 (K3) and by up to +0.73 (K4). The same comparison against re-tuned inner controls shows this benefit comes from the untuned baseline. Original controls plus the best SSDC also fail large-signal SCR-step tests.

**For damping: largely, but not entirely.** On top of re-tuned inner controls, the best SSDC adds +0.02 to +0.15 in minimum damping ratio, depending on the feed-forward architecture:
- **Full feed-forward:** +0.03. The gain vanishes when the SSDC delay is 2 ms.
- **Increment reverses** on the robustness set for 4 of 10 architectures.
- **Largest and robust:** reduced feed-forward with g = 0.75, at +0.15 on the design set and +0.10 on the robustness set. It also gives better transients: i_d* overshoot falls from 17–41 % to 4–12 %. That result relies on a high SSDC gain, K = 2.7, which reaches the output clip in an SCR step.

## Question 2 — Does a new controller-design contribution remain plausible?

**Plausible, but not established.**

**The candidate:** a jointly designed weak-grid current controller. It combines:
- reduced-gain PCC-voltage feed-forward (g ≈ 0.5–0.8);
- delay-aware current-PI and PLL tuning;
- optionally, a supplementary PLL-frequency damping loop.

The exact-delay validated design and assessment method would come with it.

- **Best results in Phase K:**
  - SSDC-free: J_rob 0.516, robustness-set min ζ 0.499, with a faster current loop (300 Hz) than the full-feed-forward design.
  - With SSDC: J_rob 0.637 and min ζ 0.557.

**What is not yet shown:**
1. A joint search over continuous g, the inner controls and the SSDC, in which the strongest SSDC-free alternatives get an equal or larger budget: a finer grid, a PLL pre-filter, active damping.
2. A performance-constrained objective (bandwidth or response limits) in place of the pure damping metric. The pure damping metric pushes the design to the bandwidth bounds.
3. A saturation-aware SSDC, and a time-domain stability criterion that is not a finite-window "settled" label.
4. True out-of-sample robustness: SCR outside 1.25–3.0, operating point, filter-reactance error, frequency offset, discrete-time sampling and PWM.
5. Independent benchmark agreement (K5 is still NOT COMPLETED from J3 and K1).
6. **Novelty against the literature (K9).** Partial or filtered feed-forward, reduced PLL bandwidth and delay compensation are long-studied weak-grid remedies. Phase K has *not* verified any reference for them, so no novelty claim can be made until K9.

**VQLS** plays no role in any K3–K4 result and stays outside the contribution.

**Recommendation for the next stage**, subject to the user's review of K3–K4:
- The K5–K9 contribution test should centre on the co-design question in item 1, not on the SSDC alone.
- An SSDC-only manuscript is not supported by the evidence.

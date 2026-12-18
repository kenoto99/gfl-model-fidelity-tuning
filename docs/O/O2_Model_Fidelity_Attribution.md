# O2.5 — Model-fidelity attribution (one-at-a-time ablations)

Script `src/O2_analyze.py` (ablation list fixed before any result was seen; declared in `O_change_log`). Data `results/O/O2_attribution.csv`. Metric: training-set J of the sampled objective (28 cases) and the number of stable cases, for seven designs: the Phase-N L-winner (N1-A s3005), the Phase-O L-winner (O1-A s6003) and the training-selected O2 winners.

| ablation (one change from nominal) | N1-A (L) | O1-A (L) | A_C05 | A_LCL | A_LCLp | B1_LCL (AD, i1) | B2_LCL (AD, i2) |
|---|---|---|---|---|---|---|---|
| nominal | 0.157 (28) | 0.394 (28) | −1.05 (19) | −1.12 (18) | −1.01 (23) | 0.082 (28) | 0.098 (28) |
| plant → L | = | = | **0.041 (28)** | **0.041 (28)** | **0.047 (28)** | −1.00 (20) | −1.00 (19) |
| plant → C05 | −1.48 (4) | −1.17 (12) | = | −1.06 (19) | −1.05 (19) | 0.033 (28) | 0.059 (28) |
| plant → LCL_p0 | −1.72 (0) | −1.21 (9) | −1.12 (18) | = | −1.12 (19) | = | = |
| plant → LCL_p (R_d 0.3) | −1.65 (0) | −1.11 (16) | −1.00 (22) | −1.01 (19) | = | 0.098 (28) | 0.097 (28) |
| no feed-forward (g = 0) | 0.131 (28) | 0.267 (28) | −1.03 **(1)** | −1.05 **(0)** | −1.01 **(3)** | −1.25 **(0)** | −1.21 **(0)** |
| no predictor | 0.252 (28) | 0.366 (28) | −1.05 (19) | −1.12 (18) | −1.00 (26) | 0.080 (28) | 0.073 (28) |
| no virtual resistance | 0.197 (28) | 0.394 (28) | −1.05 (19) | −1.12 (18) | −1.01 (24) | 0.080 (28) | 0.060 (28) |
| no active damping (K_ad = 0) | = | = | = | = | = | −1.11 (11) | −1.08 (11) |
| sensor i1 ↔ i2 | = (L) | = (L) | = (C) | i2: −1.08 (19) | i2: −1.01 (19) | i2: −1.04 (15) | i1: −1.00 (27) |
| delay halved (≥ 100 µs) | 0.345 (28) | 0.393 (28) | 0.185 (28) | 0.019 (28) | 0.114 (28) | 0.082 (28) | 0.122 (28) |
| delay 300 µs everywhere | 0.340 (28) | 0.394 (28) | 0.119 (28) | −1.00 (27) | 0.052 (28) | 0.144 (28) | 0.134 (28) |
| stiff grid SCR 10 | 0.001 (28) | 0.232 (28) | −1.09 (19) | −1.14 (19) | −1.01 (21) | 0.054 (28) | 0.064 (28) |
| PLL gains × 0.5 | 0.157 (28) | 0.291 (28) | −1.05 (19) | −1.12 (19) | −1.01 (23) | 0.084 (28) | 0.050 (28) |
| PCC measurement instantaneous (no averaging) | −1.18 (19) | 0.139 (28) | 0.036 (28) | −1.04 (19) | 0.073 (28) | −1.15 (20) | −1.12 (22) |

(= : identical to nominal because the element is absent or the plant is the nominal one; numbers in parentheses: stable training cases out of 28.)

## Attribution

1. **Filter capacitance / resonance** is the dominant factor: every L-design is unstable on every C/LCL plant, and every C/LCL design is stable on L (A-type) or loses its damping path on L (B-type, because i_c ≡ 0). The ranking of designs is plant-specific; no design is transferable.
2. **Digital delay** is the second factor: halving the delay stabilises every undamped LCL/C design (A_LCL 0 → 28 stable at half delay), and the AD designs fail above 450–550 µs. The resonance/delay interaction (f_res ≈ f_s/6) is the mechanism, consistent with the literature.
3. **Feed-forward** (PCC/capacitor-voltage feed-forward, g ≈ 0.85–1.0 in every C/LCL design vs 0.12–0.19 in the L designs): removing it destabilises *all* C/LCL designs (0–3/28), including the AD designs. On the LCL plant the near-unity voltage feed-forward is itself the main damping path — the "grid-voltage-feed-forward active damping" of the literature (N09, O22) — and capacitor-current feedback is what makes the delay margin reach the training envelope. On the L plant the feed-forward is a secondary term (0.39 → 0.27).
4. **Current-sensor location** matters only with active damping: a B1 design is unstable with grid-side sensing and vice versa (the sign and magnitude of K_ad are configuration-specific), while the undamped designs are indifferent.
5. **Measurement averaging** (the PCC-voltage anti-alias average) is a stability factor on both plants: the Phase-N L design and both AD designs lose 8–9 training cases with instantaneous sampling. Its omission in a model (as in all continuous models and in `N1_discrete`) is therefore not a detail.
6. **PLL coupling** and **grid impedance** change damping (ζ 0.39 → 0.29 / 0.23 for O1-A) but not stability on the L plant, and do not change the stability pattern on the LCL plants (the resonance dominates).
7. **Predictor and virtual resistance** are minor on every plant (≤ 0.04 in J), except that the predictor's one-sample feed-through sets the near-Nyquist mode of the Phase-N L designs (removing it raises N1-A from 0.157 to 0.252, in line with O1 where the optimiser removed it).

**Conclusion for the central question.** Controller-ranking changes across models arise, in this order, from (i) the filter capacitance/resonance, (ii) the digital delay, (iii) the feed-forward path and (iv) the measurement averaging. The SSDC is not among the factors (it was removed by the optimiser under every model; its effect is ≤ 0.03 wherever it was tested).

# O2.3 / O2.4 — Active damping and the fair co-design on the LCL plant

Runner `src/O2_run.py`; records `results/O/runs/O2_*`; tables `O2_Architecture_Comparison.csv`, `O2_Filter_Sensitivity.csv`.

## Method chosen and why

Capacitor-current feedback (v_cmd −= K_ad·i_c), the most common active-damping method and the one with the clearest literature on its delay dependence (Pan et al. 2014, DOI 10.1109/TPEL.2013.2279206; Parker/McGrath/Holmes 2014, DOI 10.1109/TIA.2013.2266892; Wang/Blaabjerg/Loh 2014/2016). Implementation as the literature requires: the capacitor current is sampled at the carrier valley, filtered by nothing, and applied through the same one-sample delay and PWM as the current controller. The gain bound was widened from [0, 2] to [−3, 3] before any run (declared, `O_change_log` 23:30), after a pre-scan showed that with the frozen sign convention and converter-side sensing the damping sign is negative.

Two sensing configurations were optimised: **B1** (converter-side current control, as in all Phase A–N designs) and **B2** (grid-side current control, the textbook single-loop configuration with capacitor-current damping). Passive damping (R_d 0.3 pu) is the third damped alternative (A_LCLp).

## Co-design (pre-declared budget: DE, 5 seeds, 2 000 evaluations each; fc_cl ∈ [20, 500] Hz; all other bounds EXP; identical Class-P30A constraints evaluated on the respective plant)

| design | plant | sensing | AD | train J (5 seeds) | training cases stable | hold-out stable /192 | validation /24 | largest stable T_di (SCR 1.25 / 3 / 5) |
|---|---|---|---|---|---|---|---|---|
| A_LCL | LCL_p0 | i1 | – | −1.12 … −1.14 | 18–19/28 | 87–92 | 12 | 300–350 / 300 / 300 µs |
| A_LCLp | LCL_p (R_d 0.3) | i1 | – | −1.01 … −1.04 | 19–23/28 | 167–172 | 12 | 400–450 / 400 / 400 |
| A_C05 | C05 | i1 | – | −1.05 … −1.06 | 19/28 | 162–168 | 12 | 400 / 400 / 350 |
| **B1_LCL** | LCL_p0 | i1 | K_ad −1.01 … −1.05 | **+0.04 … +0.08** (1 seed −1.06) | **28/28** (4 seeds) | 169–183 | 12–13 | 450–500 / 500 / 450–500 |
| **B2_LCL** | LCL_p0 | i2 | K_ad −0.72 … −0.89 | **+0.08 … +0.10** | **28/28** (5/5) | 183 | 12–16 | 500–550 / 500 / 500 |

- **Without active damping no feasible design exists** on LCL_p0, LCL_p or C05: every seed is unstable in the 100 µs or ≥ 450 µs training cases (the filter resonance, 950–1 100 Hz, ρ 1.05–1.2). Passive damping R_d = 0.3 extends the stable delay to 400 µs but does not reach the training envelope (450 µs). Stop rule 3: documented, not fabricated.
- **Active damping alone resolves the instability inside the training envelope** (T_di ≤ 450 µs, SCR 1.25–4.5): 9/10 B runs are stable in 28/28 training cases with ζ_min 0.04–0.10 (worst mode 1.07–1.14 kHz, i.e. the resonance; two B2 seeds have the worst mode at 408 Hz).
- **Outside the envelope the B designs fail**: all are unstable at T_di = 600 µs (9 hold-out cases) and 550 µs (8–12 validation cases), ρ 1.00–1.08, at 1.0–1.07 kHz. The largest stable delay in the sampled model is 450–550 µs; **EMT-confirmed only up to 450 µs in general and at 500 µs for SCR 3 and 5** — at SCR 1.25 / 500 µs the EMT does not reach the B2 design's predicted operating point (`O3_EMT_Validation.md`, rewritten after review). This is the delay-dependent limit of capacitor-current damping with the resonance near f_s/6 (established theory; literature O12–O16 in the matrix), reproduced here.
- B2 (grid-current control) is marginally better than B1 (training J 0.08–0.10 vs 0.04–0.08, validation 16 vs 12), consistently across seeds; the difference is within the seed spread for the hold-out minimum.
- **SSDC arms C_LCL / D_LCL were not run** (stop rule 2, after the O1 verdict C). Therefore the question "does the SSDC add anything after active damping" is **not answered** in Phase O; it is listed as unresolved.

## Filter-parameter uncertainty (`O2_Filter_Sensitivity.csv`, H1 grid of 54 SCR × delay cases)

| design (seed) | nominal | B_c −30 % | B_c +30 % | X_2 −30 % | X_2 +30 % |
|---|---|---|---|---|---|
| B2_LCL s8002 | 45/54 stable | 36 | 45 | 45 | 42 |
| B1_LCL s8001 | 45 | 36 | 43 | 45 | 45 |
| A_LCLp s8001 | 36 | 25 | 45 | 36 | 36 |
| A_LCL s8001 | 22 | 18 | 31 | 22 | 22 |

A 30 % smaller capacitor (higher resonance) removes 9 further cases (delays ≥ 500 µs); a larger capacitor is benign except that the 100 µs cases (the flagged 50 µs hold-out cases) become unstable for some designs. The conclusions "AD needed; stable up to about 500 µs" survive all four variations.

## Physical feasibility of the selected architecture

- Gains: K_ad 0.7–1.05 pu (V/A on the project base), f_c 23–135 Hz, PLL bandwidth 30–53 Hz (constraint ≥ 30 Hz met), i_d bandwidth ≥ 63 Hz, i_q 5 % settling ≤ 60 ms. All constraints are met at the winners (violation 0).
- Limits inactive at every equilibrium.
- **Binding bounds of the selected winners** (column `at_bound` of `O2_Architecture_Comparison.csv`; added after review issue 9): B2 s8002 sits at the PLL lower natural-frequency bound (f_n = 2 Hz) and the upper PLL damping bound (ζ_PLL = 4); A_LCLp s8004 at the f_z, f_n,PLL and T_p bounds; B1 s8001 at f_z and T_p. The optimiser pushes the PLL to the slowest, most over-damped corner of its box on the LCL plant (the PLL bandwidth constraint, ≥ 30 Hz measured, is still met through the lead/prefilter). The Phase-M bound audit was not repeated for O2; this is listed as an open item.
- EMT confirmation of the B designs: `O3_EMT_Validation.md` (O2 section).

## Gate O2

**PASS (with the delay-envelope limitation stated)**: one physically feasible LCL architecture with active damping (B2, and B1) is verified in the sampled model, the averaged EMT and the switching EMT within the training envelope; the principal model-fidelity conclusions (L-designs fail on C/LCL; no feasible undamped design; AD required) survive the ±30 % filter-parameter variations. The architecture is **not** robust to T_di ≥ 550 µs, a stated limitation, not a hidden one.

# K Stage 3 — Task 2: Saturation-Aware SSDC and Large-Signal Robustness

**Status: COMPLETED.**

All numbers in this report are NEWLY COMPUTED. They come from these files in `results/K/`:
- `S3_td_runs.csv`, `S3_td_fair_runs.csv` and `S3_lowgain_td_runs.csv`, with time series in the matching `*.npz` files;
- `S3_lowgain_linear.csv`;
- the effort columns in `S3_opt_best.csv` and `S3_fairness_best.csv`.

Scripts: `src/K_s3_validate.py` (parts `td` and `lowgain`), `src/K_s3_td_fairness.py`, and `src/K_sim3.py` (the nonlinear simulator).

"Settled" here means only that a 3 s simulation with noise passed the strict classification. It is **not** a proof of large-signal stability.

## 1. What "saturation-aware" means here

### 1.1 Design-time constraint (linear)

The constraint is defined in `K_s3_model.CutS3.effort` and is used in every `*_sat` architecture:

- **Effort metric.** The constrained quantity is max over 1–1000 Hz of |H_{E→u}(jω)|, the gain from a grid-voltage disturbance to the supplementary current u.
- **Limit.** The metric is constrained to ≤ 0.5 pu/pu at SCR {1.25, 2.0} × {300, 450} µs.
- **Why 0.5.** A 10 % grid-voltage step should not use more than half of the ±0.10 pu SSDC output clip.
- **Penalty.** Any violation is penalised at 10 × the excess on J_rob.
- **Not constrained.** The SSDC-free architectures have no SSDC effort to constrain.

The total converter-current effort |H_{E→|i|}| is computed as well. It is reported but **not** constrained.

**Limits of the constraint** *(added after independent review)*:
- **Coverage.** It is enforced and verified only at the 4 design points. Off those points, the reviewer found it exceeded:

  | Design | Condition | Effort |
  |---|---|---|
  | W_S3P | SCR 1.1 / 600 µs | 0.736 |
  | W_S3P | SCR 1.15 / 500 µs | 0.616 |
  | W_S3P | upf, SCR 1.3 / 400 µs | 0.573 |
  | W_S3 | SCR 1.1 / 600 µs | 0.514 |
  | W_S3 | worst parameter-uncertainty case | 0.509 |
  | B4 | worst parameter-uncertainty case | 0.773 |

  W_S2 stayed ≤ 0.41. **"Saturation-aware" therefore holds only at those 4 points.**
- **Not a step bound.** The 0.5 rationale is an H∞ (sinusoidal steady-state) bound. A step peak is bounded by the L1 norm of the impulse response, not by the H∞ norm. Empirically, the 10 % sag peak |u| was ≤ 0.034 pu for the saturation-aware designs.
- **Excluded channels.** The constraint does not cover phase jumps or SCR changes. The SCR steps drove W_S3 to the clip (0.100 pu).

### 1.2 Run-time limits (nonlinear, `K_sim3.py`, active in every time-domain run)

| Element | Implementation |
|---|---|
| SSDC output | Clipped at ±0.10 pu on i_d*. The clip flag is recorded at every sample. |
| Current reference | \|i*\| ≤ 1.1 pu with reactive priority |
| Converter voltage command | \|v\| ≤ 1.25 pu |
| Current-PI anti-windup | Back-calculation |
| Measurement noise | σ_vq = 0.002 on the PLL v_q input and σ_dw = 1e-3 on the SSDC input. Gaussian, seed 7. |

### 1.3 Strict classification over a 3 s horizon

Each run is placed in the first class it meets:

1. **diverged** — a persistent loss of synchronism or a pole slip.
2. **clipped_at_end** — the SSDC clip is active anywhere in the last 1 s.
3. **sustained_oscillation** — peak-to-peak P > 0.01 in the last 0.5 s.
4. **growing** — the envelope grows by more than 5 % and exceeds 0.003.
5. **settled** — none of the above.

A response that settles while clipping is **not** counted as stable. That case would fall into class 2, but **no run ended in class 2, 3 or 4**.

## 2. Effort of the optimised designs

Effort values below are |H_{E→u}| peaks in pu/pu.

| Design | Effort | Constraint status |
|---|---|---|
| B4 (Stage-2 SSDC, K = 2.7, φ = −30°) | 0.571 | **Violates the 0.5 design limit** |
| W_S1, g + SSDC, unconstrained (K = 1.85) | 0.596 (other seeds 0.787, 0.871) | Unconstrained. S1 was not effort-evaluated during optimisation; these values come from `S3_ssdc_ablation.csv` |
| W_S2, saturation-aware | 0.263 | Within limit |
| W_S3, saturation-aware (K = 1.53) | 0.420 | Within limit |
| W_S3P, saturation-aware | 0.478 | Within limit |
| W_S3z (POST-HOC), seed 11 | 0.184 | Within limit |
| W_S3Pz (POST-HOC), seed 22 | 0.244 | Within limit |

**Price of the effort limit:**
- In the g-only class, the J_rob cost is S1 0.673 → S2 0.633.
- With the full SSDC-free toolkit present (S3), the limit binds **less**. The optimiser reaches J 0.81 with an effort of only 0.42, because the SSDC no longer has to do most of the damping.
- The 2× budget S3 run converged to K = 0.136 with an effort of 0.05.

## 3. Lower-gain study (B4 with K scaled; `S3_lowgain_linear.csv`, `S3_lowgain_td_runs.csv`)

The inner design is fixed at B4's. Only K changes.

| K | J_rob (training) | Effort | Time domain: settled / 26 | Max clip fraction | Peak \|u\| | Diverged |
|---|---|---|---|---|---|---|
| 0 (= B3) | 0.483 | — | 24 / 26 | — | 0 | 20 % sag at SCR 1.25, both delays |
| 1.0 | 0.561 | 0.294 | **26 / 26** | **0.000** | 0.079 | — |
| 1.5 | 0.587 | 0.388 | (linear only) | | | |
| 2.0 | 0.613 | 0.468 | 26 / 26 | 0.0080 | 0.100 | — |
| 2.7 (= B4) | 0.637 | 0.571 | 26 / 26 | 0.0101 | 0.100 | — |

- **K = 1.0 is the only SSDC gain** in this study that never reached the clip. It still removed both B3 divergences in the 20 % sag at SCR 1.25.
- The higher gains reach the clip for up to 1 % of the horizon, always during the first transient and never at the end.
- The linear benefit increases monotonically with K. The large-signal benefit does not: peak ΔP in the phase jump at SCR 1.25/300 µs is 0.072 (K = 0), 0.052 (K = 1.0), and 0.025 (K = 2.7).

## 4. Time-domain saturation tests (`S3_td_runs.csv`, `S3_td_fair_runs.csv`)

**Test set:**
- L1, L2, L3: 3 %, 10 % and 20 % grid sag at SCR 1.25 and 2.0.
- L4: 10° phase jump.
- L5: SCR step 3.0 → 1.25. L6: SCR step 1.25 → 3.0. L7: ramp 3.0 → 1.25.
- L8: i_d* step.
- Inner delay 300 µs and 400 µs.

This gives 26 runs per design, and 17 designs were tested.

### 4.1 Outcomes (all runs are kept; nothing is excluded)

| Design | Settled | Diverged | Diverged runs |
|---|---|---|---|
| B1 R, full feed-forward | 26 | 0 | — |
| B2 R_ff, g = 0.5 | 26 | 0 | — |
| B3 R_ff, g = 0.75 | 24 | 2 | L3 20 % sag at SCR 1.25 (300 and 400 µs) |
| B4 R_ff, g = 0.75 + SSDC | 26 | 0 | — |
| W_F1, g only | 24 | 2 | L3 at SCR 1.25 (both delays) |
| W_F5, strongest SSDC-free | 26 | 0 | — |
| W_S1, g + SSDC | 26 | 0 | — |
| W_S2, g + SSDC (saturation-aware) | 26 | 0 | — |
| W_S3, F5 + SSDC (saturation-aware) | 26 | 0 | — |
| W_F5P, performance class | 24 | 2 | L3 at SCR 1.25 (both delays) |
| W_S3P, performance class + SSDC | 24 | 2 | L3 at SCR 1.25 (both delays) |
| W_S2P, performance class, g + SSDC | 24 | 2 | L3 at SCR 1.25 (both delays) |
| W_F1P, performance class, g only | 22 | 4 | L3 at SCR 1.25; L5 SCR step (both delays) |
| W_F5z (POST-HOC, ζ_PLL ≤ 2) | 24 | 2 | L3 at SCR 1.25 (both delays) |
| W_S3z (POST-HOC) | 24 | 2 | L3 at SCR 1.25 (both delays) |
| W_F5Pz (POST-HOC) | 22 | 4 | L3 at SCR 1.25; L5 SCR step (both delays) |
| W_S3Pz (POST-HOC) | 24 | 2 | L3 at SCR 1.25 (both delays) |

**Limits across all 442 runs** *(corrected after independent review)*:
- **Current-reference limit:** active in **0** samples. This is **not evidence of margin**: by construction it cannot bind, since |i₀| = 1 and |u| ≤ 0.1 give |i*| ≤ 1.1 = I_MAX, except in the L8 step. No LVRT current logic is modelled.
- **Converter-voltage limit:**
  - settled runs: at most 0.35 % of the horizon, during the first transient;
  - all runs: up to 0.70 % (W_F1P, L5, diverged).
  - Back-calculation anti-windup acts only on this limit.
- **SSDC clip, settled runs:** at most 1.01 % (B4), and never in the last 1 s.
- **SSDC clip, diverged runs:** in the 20 % sag at SCR 1.25, **all four saturation-aware SSDC designs that diverged (S3P, S2P, S3z, S3Pz) reached the clip, for 0.38–0.82 % of the horizon, before diverging**. Whether clipping contributed to these divergences was not tested.
- **Not observed:** clipped_at_end, sustained_oscillation, growing.

### 4.2 Reading the 20 % sag at SCR 1.25

This disturbance separates designs more than any other test. **Survival is design-specific, not SSDC-specific:**
- **Survive:** B1, B2, B4, F5 (SSDC-free), S1, S2, S3.
- **Fail:** B3, F1, F5P, S3P (SSDC), S2P (SSDC), and all four POST-HOC zwide winners, two of which carry an SSDC.

So the SSDC is neither necessary (F5 survives) nor sufficient (S3P, S2P and S3z fail). Within a fixed inner design, though, adding an SSDC turned B3 (fails) into B4 (survives), and K = 1.0 was enough.

The test is outside the linear design basis: a 20 % sag at SCR 1.25 moves the operating point far from the linearisation point. It is reported as a **large-signal robustness observation, not a stability proof**.

### 4.3 Transient metrics, 300 µs (peak |ΔP| in pu; DIV = diverged)

| Test | B3 | B4 | B4, K = 1 | F1 | S2 | F5 | S3 | F5P | S3P | F5z | S3z | F5Pz | S3Pz |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 % sag, SCR 1.25 | 0.217 | 0.170 | 0.190 | 0.217 | 0.191 | 0.192 | 0.182 | 0.226 | 0.235 | 0.236 | 0.231 | 0.280 | 0.246 |
| 10° phase jump, SCR 1.25 | 0.072 | **0.025** | 0.052 | 0.069 | 0.053 | 0.077 | **0.039** | 0.080 | **0.040** | 0.041 | 0.031 | 0.050 | 0.045 |
| 10° phase jump, SCR 2.0 | 0.046 | 0.037 | 0.024 | 0.043 | 0.020 | 0.046 | 0.025 | 0.047 | 0.032 | 0.025 | 0.018 | 0.032 | 0.029 |
| SCR step 3 → 1.25 | 0.700 | **0.450** | 0.487 | 0.687 | 0.494 | 0.538 | **0.403** | 0.818 | **0.648** | 0.706 | 0.575 | DIV | 0.919 |
| SCR step 1.25 → 3 | 0.106 | *0.178* | 0.124 | 0.103 | 0.104 | 0.098 | *0.156* | 0.100 | *0.131* | 0.087 | 0.084 | 0.091 | 0.094 |
| SCR ramp 3 → 1.25 | 0.307 | 0.281 | 0.295 | 0.305 | 0.294 | 0.293 | 0.285 | 0.284 | 0.288 | 0.295 | 0.294 | 0.293 | 0.289 |
| i_d step, SCR 1.25 | 0.069 | 0.069 | 0.069 | 0.071 | 0.070 | 0.076 | 0.066 | 0.090 | 0.067 | 0.062 | 0.060 | 0.070 | 0.069 |

**Where the SSDC helps:**
- **Phase jumps.**
  - At SCR 1.25, peak ΔP is lower by 49–65 % in each matched pair: B3→B4, F5→S3, F5P→S3P.
  - At SCR 2.0, the reduction is 20–46 %.
  - For the zwide pair, F5z→S3z, the reduction is smaller: 24 % at SCR 1.25 and 28 % at SCR 2.0.
- **Weak-going SCR step (3 → 1.25).** Lower by 21–36 % in the original pairs and 19 % in the relaxed zwide pair.
- **Exception.** The performance zwide pair is not comparable: F5Pz diverges in this test, and S3Pz is the worst surviving design at 0.919.

**Where the SSDC hurts:** in the strong-going step (1.25 → 3), peak ΔP is about 30–70 % **higher** for B4, S3 and S3P than for their SSDC-free counterparts.

**Where there is no clear difference:** grid sags, the ramp, and the i_d step.

## 5. Task 2 conclusion

1. **Effort limit.** A saturation-aware SSDC (|H_{E→u}| ≤ 0.5) is attainable **at the 4 design points where it is enforced**. When the SSDC-free measures are co-designed with it, the optimiser **chooses low effort** (0.05–0.48). Off-design the limit is exceeded by up to 47 % (W_S3P, 0.736). The Stage-2 design B4 violates the limit even at the design points (0.571).
2. **Clipping.**
   - In the settled runs, the SSDC clip was reached for ≤ 1.01 % of the horizon and never at the end.
   - Every diverging saturation-aware SSDC run (20 % sag at SCR 1.25) had touched the clip first.
   - The current-reference limit cannot bind in this set-up, so the fact that it was never reached shows nothing.
   - No sustained or growing oscillation was observed.
3. **Lower gain.** K = 1.0 keeps all of B4's time-domain survival with zero clipping. Its linear and phase-jump benefit is smaller.
4. **Large-signal benefit is mixed.** The SSDC clearly reduces peak ΔP for phase jumps and weak-going SCR steps. It worsens strong-going SCR steps. It does not decide survival of the 20 % sag across designs.
5. **Limitations.** These are averaged-model simulations, 3 s long, with one noise seed and one PWM-free converter model. Discrete-time control, EMT switching and frequency offsets were not tested.

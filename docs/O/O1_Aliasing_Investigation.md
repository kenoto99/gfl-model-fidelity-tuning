# O1.3 — Aliasing, measurement averaging and the SCR 5 / 600 µs discrepancy

- Script: `src/O1_aliasing.py`.
- Data:
  - `results/O/O1_Sampled_Data_Roots.csv`: every eigenvalue of the sampled model, plus continuous exact-delay roots, for 2 designs × 2 SCR × 41 delays;
  - `O1_alias_continuation.csv`, `O1_alias_Ts.csv`, `O1_alias_meas.csv` and `O1_alias_emt.csv`;
  - the switching EMT runs in `O3_emt_N*.csv`.
- Designs: Phase-N A DE s3005 (the training-selected SSDC-free winner) and B CMA s4009 (the delay-robust "basin" design).
- Branch convention: principal branch, |Im s| ≤ π/T_s (f ≤ 2.5 kHz). Each mode's identity across delay is fixed by continuation in 10 µs steps.

## 1. What the continuous model calls "the hold-out minimum" is the wrong modal branch

Delay continuation for A DE s3005 at SCR 5, sampled model:

| T_di (µs) | lightly-damped modes (f Hz, ζ) |
|---|---|
| 480 | (619, 0.261), **(2471, 0.110)** |
| 500 | (601, 0.234), **(2467, 0.089)** ← minimum of the Phase-O metric for this design |
| 520 | (566, 0.233), (2458, 0.121) |
| 550 | (454, 0.297), (526, 0.216), (2323, 0.231) |
| 600 | (411, 0.254), **(479, 0.168)**, (1963, 0.195), (1974, 0.204) |
| 700 | (358, 0.139), **(424, 0.063)**, (1812, 0.089), (1862, 0.085) |

The near-Nyquist pair approaches f_s/2 as the delay grows towards about 500 µs. Between 520 and 550 µs it reaches the negative real axis and splits into two real negative poles (a Nyquist mode). It then re-emerges as two complex pairs moving down from about 2.3 kHz to 1.8 kHz.

The continuous exact-delay model has no counterpart to this behaviour:
- its chain roots sit at 2.85–2.92 kHz (500 µs), **above** f_N;
- at 600 µs a chain root lies at 2.41 kHz with ζ 0.133, and Phase N took that as the hold-out minimum.

Under T_s continuation (§3) the 2.41 kHz continuous root is the T_s → 0 limit of the sampled pair at 1.96/1.97 kHz (ζ 0.195–0.204). At T_s = 200 µs this pair is **not** the least-damped mode. The least-damped mode is a **different branch**: the 479 Hz mode. The continuous model also has that mode (480 Hz), but with ζ 0.242 instead of 0.168.

**Conclusion on the SCR 5 / 600 µs discrepancy.** It arises from (i) **different modal branches**: the continuous model's worst mode is a chain root whose sampled counterpart is well damped, and (ii) the **discrete-time representation**, which lowers the damping of the 480 Hz mode from 0.242 to 0.168.

It is **not** a numerical artefact. The averaged EMT twin, run at a genuinely fractional 600 µs delay, gives 484 Hz ζ 0.160, 418 Hz 0.247 and 1965 Hz 0.200 (`O1_alias_emt.csv`), against the sampled model's 479 Hz 0.168, 411 Hz 0.254 and 1963 Hz 0.195. Pole correspondence follows the frequencies, which agree within 1.6 %.

## 2. Measurement averaging: decisive at 600 µs, irrelevant at 500 µs

PCC-voltage measurement taken as the period average (EMT default) vs an instantaneous sample, sampled model, SCR 5:

| design, T_di | sampled, average | sampled, instantaneous | Phase-N `N1_discrete` | continuous exact-delay (≤ 2.5 kHz) | EMT twin, average | EMT twin, instantaneous |
|---|---|---|---|---|---|---|
| A, 500 µs | 2467 Hz **0.0889** | 2479 Hz **0.0887** | 2473 Hz 0.153 | 575 Hz 0.396 | 2468 Hz 0.0876 (V4) | — |
| A, 600 µs | 479 Hz **0.168** | 479 Hz **0.035**; 1833 Hz 0.051 | 402 Hz 0.167 | 2411 Hz 0.133 | 484 Hz 0.160 | 483 Hz 0.032; 1834 Hz 0.050 |
| A, 700 µs | 424 Hz 0.063 | 423 Hz 0.050 | 372 Hz 0.046 | 419 Hz 0.126 | 428 Hz 0.059 | 428 Hz 0.046 |
| B s4009, 600 µs | 345 Hz 0.281 | 1897 Hz 0.209 | 318 Hz 0.169 | 2184 Hz 0.261 | 347 Hz 0.291 | 357 Hz 0.274 |

- **500 µs.** Averaging has **no** effect on the near-Nyquist mode (0.0889 vs 0.0887). Phase N's hypothesis that the averaging lag explains the discrepancy is rejected. The Phase-N sampled model overestimates the damping (0.153) because it keeps the controller continuous: continuous PLL, PI and measurement, with only the actuation path ZOH-sampled. The near-Nyquist damping is set by the discrete controller itself.
- **600 µs.** The averaging filter is worth +0.13 in ζ. With instantaneous sampling the 480 Hz and 1.83 kHz modes fall to ζ 0.03–0.05. The EMT twin confirms both versions independently: 0.032 instantaneous vs 0.160 averaged.
- The effect is therefore **case-dependent**. Neither "averaging creates the discrepancy" nor "averaging is irrelevant" holds in general. Both are now quantified, and both agree with the EMT.

## 3. T_s continuation: the sampled model converges to the continuous model

Sampled model at T_s = 200, 100, 50 and 25 µs with T_di fixed (`O1_alias_Ts.csv`). Relative distance to the nearest continuous root:

| T_di | continuous root (Hz, ζ) | T_s 200 µs | 100 µs | 50 µs | 25 µs |
|---|---|---|---|---|---|
| 500 | 2850, 0.139 | 0.147 (2467 Hz) | 0.071 | 0.025 | **0.011** |
| 600 | 2411, 0.132 | 0.183 (1974 Hz) | 0.072 | 0.037 | **0.019** |
| 600 | 480, 0.242 | 0.078 (479 Hz, 0.168) | 0.047 | 0.026 | **0.015** |

The near-Nyquist sampled mode is the continuation of the continuous chain root (same branch), pulled below f_N and de-damped by sampling. **This convergence holds per tracked mode only** (review issue 7): the model's global ζ_min does *not* converge — at 600 µs it falls from 0.168 (479 Hz, T_s 200 µs) to 0.122 (3.7 kHz, 100 µs), 0.068 (7.1 kHz, 50 µs) and 0.036 (13.8 kHz, 25 µs), because the predictor feed-through chain re-appears near each new Nyquist frequency; this is the continuous neutral chain of Phase N (`review_scratch/r3_output.txt`), consistent with the mechanism and expected. The continuous root is *not* a folded image: 2850 Hz would fold to 2150 Hz. The "fold" rule of Phase N (frequency mapped to 5 kHz − f) is therefore wrong as a pole-correspondence rule, as the N4 reviewer suspected.

## 4. Aliasing

- All frequencies above are principal-branch values. A mode at f is indistinguishable in z from k·5 kHz ± f.
- The physical branch is identified by continuation, in delay and in T_s, from the continuous model, where the frequency is unambiguous.
- No case required a branch other than the principal one: all modes continue to continuous roots below 3 kHz.
- Aliasing of the averaged system's *own* modes is therefore not the mechanism. The mechanism is that the discrete controller places the chain-root continuation near or at the Nyquist line.

## 5. Switching EMT (PWM) — what remains unexplained

The switching EMT (5 kHz SPWM, regular sampling at the carrier valley) confirms the following:
- stability classification: 24/24 stable, as predicted;
- equilibria: within 0.0031 pu, below the 0.01 pu tolerance.

It does **not** confirm the averaged-model damping values. For a 3° phase step, the switching response minus an otherwise identical no-event switching run still contains components of the order of the response itself (residual/peak 0.5–1.6).

The likely cause is that the valley-sampled current contains aliased switching-harmonic components that depend on the operating point, so they do not cancel between runs. That is the aliasing of switching ripple that is known from multisampling studies (`O3_Verified_Literature_Matrix`, O09–O11). Matrix-pencil identification on these records returns many low-damped components at 100–1000 Hz with small amplitude; none can be attributed to a model mode with confidence.

A 10° step was added to raise the signal-to-ripple ratio (declared in `O_change_log`). Its results are in `O3_EMT_Validation.md`.

**Status.** The damping values used by the O1 objective are validated against the **averaged** EMT, with independent code. Their validity for the **switching** converter is not established beyond stability classification and equilibrium.

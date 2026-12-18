# O3.1 — Switching-EMT cross-validation

- Model: `src/O_emt.py` = the Phase-N independent EMT `N3_emt.py` (abc trapezoidal network, DC link with a regulating source, SPWM 5 kHz, discrete controller) plus four additions that are off by default (fractional delay, k_th/f_ff, K_ad, `isens`); bit-identical to N3_emt at the defaults (O1 V1).
- Script: `src/O3_emt.py`. Case list pre-registered (protocol `EMT_O3`); one declared change: the phase step is **10°** instead of 0.5° (change log 23:53 / 00:03 / 04:24) because the 0.5–3° responses are of the order of the PWM ripple and the ripple does not cancel between runs.
- Results: `results/O/O3_emt_{N,N10deg,O1,O1_10deg,O2,O1sag,O1_sag,O1nsub50,O1nsub200,O1fs10k}.csv` and the `_modes.csv` companions; `O3_band_decay.csv/.npz`.
- Comparisons: (a) switching run with event minus identical switching run without event ("ripple-cancelled"), (b) averaged twin (switching=False), (c) the nonlinear sampled map with the same event. NRMSE values are normalised by the peak of the twin's deviation.

## Modelling independence (critical review, as the brief asks)

The EMT is independent from the sampled model in the **plant integration** (abc trapezoidal with 50–200 sub-steps vs a matrix exponential in the rotated complex frame), in the **modulation** (SPWM switching vs averaged) and in the **DC link** (explicit vs omitted). It is **not** independent in the controller equations: both implement the same discrete controller line by line, as they must, since the controller is the object under test. Agreement therefore validates the plant/timing representation and the averaging assumption, not the controller design equations against an outside reference.

## Results on the L plant (6 designs, SCR 1.25 / 5, T_di 300–700 µs, 10° step)

| quantity | tolerance | result |
|---|---|---|
| equilibrium P, Q, \|V\|, \|I\| (one-cycle phasors vs sampled model) | 0.01 pu | max deviation **0.0034 pu** over 56 L cases (D design 0.0144 at SCR 1.25 / 600 µs, where its i_d operating point drifts by the feed-forward filter: 1 case above tolerance) |
| stability classification | identical | **56/56 agree** (all stable in both); no divergence; the reference current limiter never acted (`sw_frac_ilim` = 0 in every row); the D design's *measured* peak current exceeds the 1.1 pu reference limit (1.13–1.21 pu at SCR 5 / 600–700 µs), so its small-signal result there is near the limit |
| switching response vs averaged twin, i_q, 60 ms window | — | NRMSE **0.040–0.088** (N and O1 designs); D design up to 0.115. v_cmd,q 0.015–0.117. i_d 0.04–0.27 (i_d carries the larger ripple) |
| twin vs nonlinear sampled map (same event) | 0.05 | SCR 5: ≤ 0.006. SCR 1.25: 0.046–0.115, growing with delay. Cause: the DC-link dynamics (omitted in the map) interact with the 10° step at the weak grid; at 0.5° (O1 V2) the same cases agree to ≤ 0.044. |
| ripple-cancelled residual / peak | — | 0.10–0.27 (N and O1 designs): the switching converter differs from the averaged one by a stationary 300–600 Hz content that does **not** decay (band-RMS floor 0.009–0.014 pu for 200 ms, `O3_band_decay.csv`) and does not grow; the twin's band-RMS decays to zero within 20 ms |
| lightly damped modes (ζ < 0.3) identified from the twin | 5 % / 0.03 | O1 designs: 285–304 Hz at SCR 5 / 700 µs, ζ 0.18–0.24 vs sampled 0.17–0.23 → agree; N designs: as in O1 V4 (37/37) |
| the same from the switching record | — | **not reproducible**: the matrix pencil returns 100–450 Hz components with ζ 0.0–0.1 and amplitude 0.004–0.07, which are the non-decaying ripple content above, not modes (no growth over 200 ms; stationary spectrum, `O3_band_decay.npz`) |

## Timestep convergence (SCR 5 / 500 µs, O1 designs)

| sub-steps per T_s | switching vs twin NRMSE (i_q) | ripple residual |
|---|---|---|
| 50 (dt 4 µs) | 0.064–0.078 | 0.18–0.23 |
| 100 (dt 2 µs, default) | 0.043–0.052 | 0.13–0.16 |
| 200 (dt 1 µs) | **0.021–0.026** | 0.057–0.067 |

The switching-vs-averaged difference halves with each halving of the time step: a large part of it is the time-discretisation of the PWM edges, and the switching response converges **towards** the averaged twin. The classification and the equilibria do not change with the time step.

## Switching = sampling frequency 10 kHz (SCR 5 / 500 µs, T_s 100 µs, nsub 50)

The sampled model re-evaluated at T_s = 100 µs gives ζ_min 0.25–0.28 (worst mode 4.07–4.33 kHz, i.e. the near-Nyquist mode moved with f_s/2); the switching EMT at 10 kHz agrees with the twin to NRMSE 0.035–0.048 (i_q), 4/4 stable. The model is not tied to the 5 kHz case.

## Large signal (0.3 pu sag, 100 ms, SCR 3 / 300 µs)

All six designs (N-A, N-B, O1-A/B/C/D) survive and recover in both the switching EMT and the twin; measured peak current 1.14–1.22 pu (the reference limiter did not act, `sw_frac_ilim` = 0; the voltage limiter did not act either); post-sag P within 0.002 pu of pre-sag (D: 0.006, with a 0.0017 pu residual oscillation). This is the Phase-N L4 case re-run at the training delay: the Phase-N statement "both designs lose the 0.3 pu sag" referred to T_di = 500 µs, which was not repeated here.

## LCL plant (O2 winners B1 s8001, B2 s8002, A_LCLp s8004; SCR 1.25 / 3 / 5; 300 and 500 µs)

This section was **rewritten after the independent review (O4, issue 3)**, which found that its first version reported the 300 µs rows as if they covered 500 µs and called non-stationary EMT outcomes "stable". Criterion used now: *equilibrium reached* = the EMT's pre-event one-cycle phasors within 0.01 pu of the sampled-model equilibrium **and** no limiter active; "alive" (no divergence) is reported separately. Data: `O3_emt_O2.csv`; the reviewer's independent re-run `review_scratch/r5_output.txt`.

| case | sampled model | EMT (switching and twin) | agreement |
|---|---|---|---|
| B1, B2 at SCR 3 and 5, **300 µs** | stable, ζ 0.32–0.36 | equilibrium reached (0.004–0.012 pu), alive, no limiter | **yes** |
| B1, B2 at SCR 1.25, **300 µs** | stable | equilibrium reached within 0.020–0.035 pu (**above the 0.01 tolerance**), alive, no limiter | yes for classification; equilibrium tolerance **missed** |
| A_LCLp at SCR 3 and 5, 300 µs | stable, ζ 0.14–0.15 | equilibrium reached (0.008 pu), alive | yes |
| A_LCLp at SCR 1.25, 300 µs | stable, ζ 0.16 | alive but **not at the model equilibrium** (P = −0.83 pu, voltage limiter active 99 %): a saturated operating state | **no** (the sampled model's small-signal result is not confirmed) |
| B1 at SCR 1.25 / 3 / 5, **500 µs** | stable, ζ 0.03–0.06 | equilibrium reached (0.013–0.024 pu, above tolerance at SCR 1.25 and 3), alive, voltage limiter 0–1.7 % | classification yes; damping not checked (twin-vs-map i_q 0.04–0.23) |
| B2 at SCR 3 and 5, 500 µs | stable, ζ 0.04 | equilibrium reached (0.004–0.023 pu), alive | yes |
| B2 at SCR 1.25, **500 µs** | stable, ζ 0.07 @ 1 090 Hz, limits inactive | alive but **not at the model equilibrium**: P = −1.15 pu, \|I\| = 1.43–1.50 pu, voltage limiter active 90–97 % | **no — a genuine disagreement** (reachability / large-signal: the EMT start-up does not reach the predicted equilibrium) |
| A_LCLp at SCR 1.25 / 3 / 5, **500 µs** | **unstable** (ρ 1.045) | alive, voltage limiter active 98–99 %, P = −0.75 … −1.48 pu: saturated non-equilibrium states | consistent with instability (no stationary equilibrium reached) |
| twin vs nonlinear map, i_q | — | 300 µs: 0.005–0.065; 500 µs: 0.037–0.48 (the 0.48 is the B2/1.25 case above) | — |
| switching vs twin, i_q | — | 0.07–0.71: on the LCL plant the switching ripple in i_1 and i_c is an order of magnitude larger (resonant filter) and the 10° response does not dominate it | — |

Small-signal (0.5°) twin checks of B1 and B2 at SCR 3 / 300 µs by the reviewer: i_q NRMSE 0.0055 / 0.0069, i_d 0.034 / 0.027 (`r2_output.txt`), and a deliberate K_ad sign flip in the twin produces a 1.1 kHz limit cycle, which confirms the sign and delay conventions of the active-damping path.

**Consequences.** (i) The LCL/AD architecture is confirmed by the EMT **inside the training envelope (T_di ≤ 450 µs; checked at 300 µs)** for classification, equilibrium (within 0.035 pu at SCR 1.25) and, against the averaged twin, for its response. (ii) At 500 µs the B2 design's stability is confirmed at SCR 3 and 5 only; at SCR 1.25 the EMT does not reach the predicted operating point, so the O2 statement "largest stable T_di 500–550 µs" is **not EMT-confirmed at SCR 1.25** and is narrowed in `O2_Active_Damping_Design.md`. (iii) Damping values on the LCL plant are not validated against the switching converter.

## Verdicts

| aspect | status |
|---|---|
| equilibrium (L) | PASS (≤ 0.0034 pu; 1 case 0.014) |
| equilibrium (LCL) | PARTIAL: within tolerance at SCR 3 and 5; 0.02–0.035 pu at SCR 1.25 / 300 µs; not reached in 4 cases (A_LCLp 1.25/300, B2 1.25/500, and the 3 A_LCLp 500 µs cases, which the model calls unstable) |
| classification (L) | PASS (56/56) |
| classification (LCL) | PASS for 14/18 cases; 3 unstable-predicted cases consistent (saturated, non-stationary); **1 disagreement** (B2, SCR 1.25 / 500 µs) |
| dominant modes and damping | PASS against the **averaged** EMT (independent integration); NOT ESTABLISHED against the **switching** EMT (ripple-limited; sidebands not representable in either model) |
| transient envelopes | PASS (L, i_q, NRMSE ≤ 0.09; D 0.115) |
| current limiter | reference limiter inactive in all L cases; measured peaks above 1.1 pu reported (D design) |
| switching-frequency sensitivity | PASS (10 kHz case consistent) |
| timestep convergence | PASS (monotone convergence toward the averaged model) |
| hardware | **none** (no hardware validation is claimed) |

**Disagreements preserved**: (i) the switching converter carries a stationary 300–600 Hz content that none of the linear models represents; (ii) the sampled map omits the DC link, which shows up at large steps on very weak grids; (iii) LCL equilibria at SCR 1.25 differ by up to 0.035 pu; (iv) the A_LCLp saturated state at SCR 1.25 / 300 µs and the B2 unreachable equilibrium at SCR 1.25 / 500 µs.

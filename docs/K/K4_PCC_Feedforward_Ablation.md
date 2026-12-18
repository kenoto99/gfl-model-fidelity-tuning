# K4 — PCC-Voltage Feed-Forward Ablation

**Gate K4: COMPLETED.** An independent reviewer agent confirmed K4 with corrections (`docs/K/K_Stage2_Independent_Review.md`); those corrections are incorporated. One headline claim of the first draft was wrong and has been corrected: the highest robust damping in Phase K uses an SSDC (see §5).

The feed-forward (FF) architecture strongly changes the PLL–grid mode and the delay sensitivity. **Whether a given FF architecture helps or hurts depends entirely on whether the inner loop is re-tuned for it:**
- With the original inner controls, every departure from full unfiltered FF is destabilising.
- With a fair re-tune per architecture, **reduced-gain FF (g = 0.5–0.75) gives the highest robust damping of any SSDC-free design** (J_rob 0.516 at g = 0.5).
- The highest robust damping overall is **R_ff(g = 0.75) plus SSDC**: 0.637 on the design set, 0.557 X/R–SCR robust.
- SSDC effectiveness depends on the architecture. Its increment on top of re-tuned inner controls ranges from +0.016 to +0.154; it is robust in 4 architectures and reverses in 5.

All numbers are NEWLY COMPUTED and saved in `results/K/K4_*`.

## 1. Architectures and consistent re-derivation

| Label | Feed-forward term in the current controller |
|---|---|
| full_g1.0 | g·v_pcc with g = 1 (baseline, J4/K2/K3) |
| full_g0.75 / 0.5 / 0.25 | reduced gain g |
| filt_50 … filt_800 Hz | first-order low-pass on v_pcc (control frame), corner 0.25×–4× the original 200 Hz current-loop bandwidth; adds 2 states |
| off | no PCC-voltage feed-forward (the PI integrator supplies the steady-state voltage) |

**Re-derivation.** For every architecture `K3_model.CutK`:
- re-solves the steady state of the full nonlinear equations;
- recomputes the Jacobian of the delay-free part G by central differences;
- keeps the delay channels and the exact-delay characteristic matrix unchanged.

No previous Jacobian is corrected algebraically.

**Consistency checks** (`K4_summary.json → consistency`):
- **Full FF with g = 0 is identical to "off"** (max Re 59.625 = 59.625 1/s at SCR 1.25 / 0 µs, and in all 4 cases).
- **A filter at 100 kHz converges to full FF:** −2.000 vs −2.000 1/s at 0 µs; 32.83 vs 32.64 1/s at SCR 1.25 / 300 µs, where the residual filter lag still matters.
- **Exact roots and argument-principle counts agree** in 300/300 checks of the re-tuned designs (`K4_exact_Rff.csv`).

**Fair re-tune per architecture.** Each architecture gets the same 504-point inner grid, the same objective (J_rob over the 30 K3 design cases) and the same bounds as K3. The result is called **R_ff**.

## 2. Robust damping per architecture (`K4_summary.json`, `figK4_01`)

| FF | ORIG inner: J_rob (stable / 30) | K3 design R, not re-tuned | **R_ff re-tuned**: J_rob | R_ff design f_cl / f_z / f_n / ζ | grid designs with J_rob > 0 |
|---|---|---|---|---|---|
| full g = 1 | −0.228 (23) | 0.329 | 0.329 | 100 / 5 / 8 / 0.5 | 292 |
| full g = 0.75 | −0.337 (11) | −0.159 | **0.483** | 150 / 20 / 8 / 0.707 | 258 |
| full g = 0.5 | −0.429 (6) | −0.460 | **0.516** | **300 / 40 / 10 / 0.707** | 107 |
| full g = 0.25 | −0.510 (6) | −0.643 | 0.445 | 300 / 40 / 8 / 0.707 | 38 |
| filt 50 Hz | −0.565 (0) | −0.237 | 0.295 | 300 / 5 / 8 / 0.5 | 26 |
| filt 100 Hz | −0.513 (4) | 0.031 | 0.267 | 300 / 5 / 15 / 0.5 | 61 |
| filt 200 Hz | −0.444 (7) | 0.173 | 0.229 | 250 / 5 / 15 / 0.5 | 118 |
| filt 400 Hz | −0.371 (15) | 0.243 | 0.263 | 100 / 5 / 10 / 0.5 | 182 |
| filt 800 Hz | −0.311 (20) | 0.288 | 0.295 | 100 / 5 / 10 / 0.5 | 235 |
| off | −0.580 (5) | −0.771 (0) | 0.352 | 300 / 40 / 8 / 0.707 | 18 |

- With fixed inner gains (ORIG or R), every FF change is harmful or at best neutral. **An FF ablation that does not re-tune the inner loop is therefore not a fair comparison.** This explains the J4 diagnostic, which tested filtering and removal with the original gains only.
- With re-tuning, partial FF (g = 0.5–0.75) beats full FF by +0.15 to +0.19 in J_rob.
- The g = 0.5 design also allows the **fastest current loop on the grid** (300 Hz bandwidth, 40 Hz zero).
- Filtering is inferior to gain reduction at every corner tested.
- **Reduced gain shrinks the set of acceptable designs even more than filtering does:** designs with J_rob > 0 number 292 (full), 107 (g 0.5), 38 (g 0.25) and 18 (off), against 26–235 for the filters. The reduced-FF optima are therefore more sensitive to tuning.
- On the X/R–SCR interpolation set (`K4_oos_summary.json`; 540 cases, same set as K3; not a true out-of-sample set), R_ff is stable in all cases for every architecture. Min ζ: 0.499 (g 0.5), 0.458 (g 0.75), 0.313 (full), 0.326 (off), 0.21–0.28 (filtered).

## 3. Does FF change the PLL–grid mode? (`K4_critical_modes.json`, `figK4_02`)

Critical (least-damped in-band) exact root at SCR 1.25 / 300 µs:

| FF | ORIG inner | R_ff inner |
|---|---|---|
| full g = 1 | 39.4 Hz, ζ −0.131, PLL-dominated (0.54) | 6.7 Hz, ζ 0.352, PLL (0.89) |
| g = 0.75 | 27.1 Hz, ζ −0.300, PLL (0.52) | 7.7 Hz, ζ 0.509, PLL (0.72) |
| g = 0.5 | 20.5 Hz, ζ −0.410, PLL (0.49) | 8.7 Hz, ζ 0.542, PLL (0.82) |
| g = 0.25 | 16.4 Hz, ζ −0.499, PLL (0.47) | 22.5 Hz, ζ 0.465, current-PI integrator (0.51) |
| filt 50 / 100 / 200 Hz | 23.7 / 28.5 / 33.6 Hz, ζ −0.55 / −0.49 / −0.41, PLL-dominated with FF-filter participation 0.18 / 0.17 / 0.13 | 23.6 Hz FF-filter-dominated (ζ 0.32) / 15.6 Hz PLL-dominated (ζ 0.27) / 101.7 Hz network-current-dominated (ζ 0.27) |
| filt 400 / 800 Hz | 37.6 / 39.4 Hz, ζ −0.31 / −0.23, PLL-dominated | 34.0 Hz network current + FF filter (ζ 0.31) / 8.8 Hz PLL-dominated (ζ 0.33) |
| off | 13.5 Hz, ζ −0.574, PLL (0.45) + current-PI integrator (0.37) | 18.5 Hz, ζ 0.367, current-PI integrator (0.49) |

**Answer: yes.** With fixed inner gains, the FF path sets the frequency and damping of the PLL–grid mode:
- Reducing, filtering or removing the FF lowers its frequency (39 → 14–34 Hz) and its damping.
- Removing the FF shifts participation towards the current-PI integrator.

After re-tuning, the PLL–grid mode becomes a slow (6–9 Hz) well-damped mode for g = 0.5–1.0.

For g ≤ 0.25 and "off", the critical mode is a current-integrator-dominated mode (18–30 Hz).

For the filtered variants it depends on the corner:
- PLL-dominated for 100 and 800 Hz;
- FF-filter-dominated for 50 Hz;
- network-current-dominated, with FF-filter participation, for 200 and 400 Hz.

Participation labels describe where each root sits for these settings. No root continuation between architectures was computed, so the statement "the PLL–grid mode moves" means the least-damped PLL-participating root changes. It does not establish the identity of a single mode family.

## 4. Does FF change the current-loop delay sensitivity? (`K4_delay_margins.csv`, `K4_boundaries.csv`, `figK4_03`)

Exact inner-delay margin (µs; "0" = unstable even without delay), and exact SCR boundary:

| FF | ORIG margin at SCR 1.25 / 2.0 | R_ff margin at SCR 1.25 / 2.0 | ORIG SCR boundary at 0 / 300 / 450 µs | R_ff SCR boundary |
|---|---|---|---|---|
| full g = 1 | 89 / 704 | 1842 / 1912 | 1.19 / 1.43 / 1.59 | ≤ 1.05 at all delays |
| g = 0.75 | 0 / 431 | 1837 / 1816 | 1.63 / 1.88 / 2.02 | ≤ 1.05 |
| g = 0.5 | 0 / 0 | 1530 / 1377 | 2.02 / 2.25 / 2.39 | ≤ 1.05 |
| g = 0.25 | 0 / 0 | 1956 / 1693 | 2.37 / 2.60 / 2.73 | ≤ 1.05 |
| filt 50 Hz | 0 / 0 | 2293 / 2664 | unstable to SCR 3.0 | ≤ 1.05 |
| filt 100 Hz | 0 / 0 | 1358 / 1906 | 2.54 / unstable / unstable | ≤ 1.05 |
| filt 200 Hz | 0 / 95 | 1559 / 1621 | 1.83 / 2.41 / 2.77 | ≤ 1.05 |
| filt 400 Hz | 0 / 382 | 1328 / 1672 | 1.38 / 1.83 / 2.16 | ≤ 1.05 |
| filt 800 Hz | 0 / 541 | 1512 / 1797 | 1.26 / 1.57 / 1.81 | ≤ 1.05 |
| off | 0 / 0 | 2352 / 1990 | 2.70 / 2.93 / unstable | ≤ 1.05 |

- With ORIG gains, every FF change shrinks the stable region, often to "unstable at zero delay".
- After re-tuning, every architecture tolerates 1.25–2.66 ms of inner delay, i.e. 4.2–8.9× the assumed 300 µs. Each margin is the first crossing found by a Padé-5 scan in 25 µs steps, refined with exact roots and checked by the argument principle at margin ± 2 µs.
- Delay sensitivity is therefore governed by the inner-loop/PLL tuning paired with the FF architecture, not by the FF architecture alone.

## 5. Does FF change SSDC effectiveness? (`K4_ssdc_by_ff.csv`, `K4_oos_summary.json`)

The best SSDC uses the same 1500-point grid and objective as K3.

| FF | ΔJ_rob from SSDC on ORIG (ORIG + SSDC stable / 30) | ΔJ_rob from SSDC on R_ff (J_rob with SSDC) | best SSDC on R_ff (K, φ, centre) | X/R–SCR robust set (1620 cases): R_ff → R_ff + SSDC, min ζ |
|---|---|---|---|---|
| full g = 1 | +0.308 (30) | +0.034 (0.362) | 0.3, 40°, 38 Hz | 0.313 → 0.312 |
| g = 0.75 | +0.559 (30) | **+0.154 (0.637)** | 2.7, −30°, 38 Hz | **0.458 → 0.557** |
| g = 0.5 | +0.664 (30) | +0.029 (0.544) | 0.8, −10°, 38 Hz | 0.499 → **0.426** (worse) |
| g = 0.25 | +0.732 (30) | +0.043 (0.487) | 0.2, 20°, 20 Hz | 0.423 → 0.463 |
| filt 50 Hz | +0.569 (30) | +0.093 (0.388) | 0.9, 25°, 20 Hz | 0.272 → 0.353 |
| filt 100 Hz | +0.476 (**15**) | +0.034 (0.301) | 0.6, 30°, 20 Hz | 0.249 → **0.168** (worse) |
| filt 200 Hz | +0.375 (**9**) | +0.016 (0.245) | 0.3, 40°, 38 Hz | 0.212 → **0.164** (worse) |
| filt 400 Hz | +0.323 (**14**) | +0.042 (0.304) | 0.4, 45°, 20 Hz | 0.243 → 0.245 |
| filt 800 Hz | +0.300 (**29**) | +0.027 (0.323) | 0.5, 35°, 38 Hz | 0.277 → **0.268** (worse) |
| off | +0.690 (30; grid edge, K = 3.0) | +0.073 (0.425) | 0.3, 25°, 20 Hz | 0.326 → 0.397 |

- **On the original inner controls the SSDC looks very effective (ΔJ +0.30 to +0.73). This is an artefact of the untuned baseline.** Re-tuning the inner loop alone achieves far more in every architecture. With ORIG gains and filtered FF, the best SSDC still leaves 1–21 of the 30 design cases unstable (filt 100/200/400/800 Hz).
- **On re-tuned inner controls the increment varies by architecture:**
  - robust (positive on both sets): g = 0.75 (+0.15 design / +0.10 robust set), filt 50 Hz (+0.09 / +0.08), off (+0.07 / +0.07), g = 0.25 (+0.04 / +0.04);
  - reverses on the robust set: g = 0.5, filt 100, 200 and 800 Hz;
  - marginal: full g = 1 (+0.034 / −0.001) and filt 400 Hz (+0.04 / +0.002).
  
  The independent reviewer's probes on a finer FF-gain grid found SSDC increments of +0.07 at g = 0.7 and +0.14 at g = 0.8, while no SSDC-free design on g ∈ [0.6, 0.9] exceeded 0.516. These are reviewer computations, not saved in the package; K5 must reproduce them.
- **Exception: g = 0.75 FF.** There the SSDC (K = 2.7, φ = −30°) adds +0.154 on the design set and +0.10 on the X/R–SCR robust set. It also improves transients (`K4s_td_runs.csv`, exact delays, limits on):
  - i_d* step overshoot falls from 17–41 % to 4–12 %;
  - the largest sag peak |ΔP| falls from 0.059 to 0.049 pu;
  - the longest sag settling falls from 109 to 78 ms;
  - in the SCR step 2.0 → 1.25 the peak current falls from 1.095 to 1.014 pu, but the SSDC output **is clipped for 1.6 % of the run**.
- **POST-HOC fairness probe** (`K4_fairness_probe.json`). Raising PLL damping beyond the declared grid (ζ up to 2.0) does not reproduce the g = 0.75 increment: the best stays at ζ = 0.707, J = 0.483. Other inner-loop measures were *not* tested: a finer grid, a second PLL filter, or active damping.

## 6. Nonlinear validation of representative architectures (`K4_td_runs.csv`; exact delays, limits on)

Architectures tested: full, g = 0.5, filt 100 Hz, filt 400 Hz, off; each with ORIG and R_ff (160 runs).

| FF | ORIG: failed runs / 16 | R_ff: failed runs / 16 | R_ff i_d* step rise / overshoot | R_ff sag peak \|ΔP\| (SCR 1.25–3.0, 300 and 450 µs) |
|---|---|---|---|---|
| full g = 1 | 9 (8 diverged, 1 limit cycle) | 0 | 2.2–3.2 ms / 15–27 % | 0.033–0.053 |
| g = 0.5 | 14 diverged | 0 | **1.4–2.0 ms** / 18–36 % | 0.033–0.054 |
| filt 100 Hz | 15 diverged + 1 limit cycle | 0 | 2.0–3.0 ms / 25–59 % | 0.036–0.072 |
| filt 400 Hz | 12 diverged | 0 | 3.2–4.4 ms / 25–52 % | 0.035–0.057 |
| off | 14 diverged + 1 limit cycle | 0 | 2.4–4.2 ms / 26–58 % | 0.034–0.063 |

- Every R_ff run settles. Peak current is ≤ 1.14 pu, reached only in the SCR step. The current-reference limit is never active in any R_ff run.
- The g = 0.5 design is the only one that combines the highest robust damping with faster current tracking than R.
- **Disturbance rejection.** The voltage-sensitivity proxy (peak |ΔP| for a 3 % sag) is similar across the full, g = 0.5 and filt 400 Hz designs. It is worst for filt 100 Hz.

## 7. K4 conclusions

1. **The FF architecture changes the PLL–grid mode, its damping and its delay sensitivity.** The direction of the change depends on the inner tuning, so FF and the inner loop must be designed jointly.
2. **A standard FF redesign** (reduced gain 0.5–0.75 plus re-tuning of PI and PLL) gives the best robust damping of any **SSDC-free** design in Phase K: J_rob 0.48–0.52, X/R–SCR robust min ζ 0.46–0.50, delay margins of 1.25–1.84 ms.
3. **For stability, the apparent SSDC benefit disappears after a standard inner/FF redesign. For damping, it shrinks to +0.02 to +0.15, depending on the architecture.** That is the case the user's safeguard anticipates, and it is reported here directly. The largest increment, at g = 0.75 (overall best 0.637), is a plausible but unconfirmed contribution:
   - it holds on the X/R–SCR robust set and in the time domain;
   - it uses a high SSDC gain (K = 2.7) that reaches the output clip for 1.6 % of the SCR-step run. That run is "settled" only within a 1 s window and is not proof of a stable response;
   - it was tuned *after* the inner loop with a fixed 1 ms SSDC delay;
   - a joint search over continuous g, the inner loop and the SSDC, with an equal budget for stronger SSDC-free alternatives, has not been done.

## Files

| Kind | Files |
|---|---|
| Code | `src/K4_ablation.py`, `src/K4_supplement.py`, `src/K4_fairness_probe.py`, `src/K4_timedomain.py`, `src/make_K34_figs.py`, `src/K3_model.py`, `src/K_sim.py` |
| Data | `results/K/K4_summary.json`, `K4_inner_grid_by_ff.csv` (5,040 rows), `K4_ssdc_by_ff.csv`, `K4_critical_modes.json`, `K4_boundaries.csv`, `K4_delay_margins.csv`, `K4_exact_Rff.csv`, `K4_oos.csv`, `K4_oos_summary.json`, `K4_fairness_probe.json`, `K4_td_runs.csv`, `K4s_td_runs.csv`, `K4_td_timeseries.npz`, `K4s_td_timeseries.npz` |
| Figures | `figures/K/figK4_01_ff_ablation.png`, `figK4_02_pll_mode_vs_ff.png`, `figK4_03_delay_margin_vs_ff.png` |
| Logs | `logs/K/K4_ablation.log`, `K4_supplement.log`, `K4_fairness_probe.log`, `K4_timedomain.log` |

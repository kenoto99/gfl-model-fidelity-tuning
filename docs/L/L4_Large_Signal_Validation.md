# L4 — Grid-Code-Relevant Large-Signal Validation

Protocol: `results/L/L4_protocol.json` (declared before the run). Code: `src/L4_validate.py`, `src/L4_analyze.py`; the only model change is an optional voltage-recovery event (`vrec`) added to `K_sim4.py` (existing keys untouched; L1 checks still pass). Results: `results/L/L4_runs.csv` (1254 runs: 11 designs × 38 scenarios × 3 noise seeds, every run kept incl. diverged), `L4_summary.csv` (design × scenario), `L4_family_summary.csv`, `L4_paired.csv`, `L4_designs.json`, `L4_timeseries_ds10.npz` (seed 7). Figures: `figL4_01_survival.png`, `figL4_02_amplitude.png`, `figL4_03_traces.png`. Log: `logs/L/L4_validate.log` (66 min on 2 CPUs; also kept at `results/L/logs/`).

Designs: the L3 DE winners, re-verified feasible (ALL, D, F, G in classes R and P30A; E in class R — E|P30A is infeasible), plus the Stage-2/3 comparators F5 (SSDC-free) and S3 (SSDC). Model: nonlinear averaged dq (`K_sim4`) with exact delays, current limit 1.1 pu (reactive priority), voltage-command limit 1.25 pu with anti-windup, SSDC clip ±0.10, PLL-input noise, 3 noise seeds, T = 3 s.

**Compliance statement.** The model has no fault-ride-through functionality (no LVRT reactive-current injection profile, no PLL freeze, no reference re-dispatch, no protection, no outer loops). Compliance with any ride-through, recovery or disturbance requirement is therefore **NOT ASSESSED** for every scenario (`L4_Grid_Code_Relevance_Matrix.md`); what follows is the behaviour of the control loops, nothing more. "Survives" is a finite-window (3 s) observation and is reported with the post-event linearised minimum damping; it is not an asymptotic-stability claim.

## 1. Outcome overview (fraction of runs keeping synchronism, per family; identical across the 3 noise seeds in every case — the noise is small relative to the disturbances)

| Design | F1 sags 3–15 % | F2 severe sags | F3 voltage recovery | F4 phase jumps | F5 SCR steps | F6 SCR ramps | F7 frequency | F8 noise | F9 mismatch | F10 limits/refs |
|---|---|---|---|---|---|---|---|---|---|---|
| ALL\|R, D\|R, F\|R, G\|R | 1.00 | 0.50 | 0.33 | **0.50** | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 |
| E\|R | 1.00 | **0.75** | 0.33 | 0.50 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 |
| ALL\|P30A | 1.00 | 0.50 | 0.33 | 0.75 | **0.67** | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 |
| D\|P30A | 1.00 | **0.25** | 0.33 | 0.75 | 0.67 | 1.00 | 1.00 | 1.00 | 1.00 | **0.50** |
| F\|P30A | 1.00 | 0.50 | 0.33 | 0.75 | **1.00** | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 |
| G\|P30A | 1.00 | 0.50 | 0.33 | 0.75 | 0.67 | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 |
| F5 (SSDC-free comparator) | 1.00 | 0.50 | 0.33 | 0.75 | 0.67 | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 |
| S3 (SSDC comparator) | 1.00 | 0.50 | 0.33 | 0.75 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 |

Scenarios lost by **every** design in every seed: 30 % and 50 % sags (100–150 ms), both voltage-recovery cases (30 %/200 ms ramp, 50 %/500 ms ramp), the 40° phase jump, the 30 % sag at unity power factor. These are the scenarios for which a real converter relies on FRT logic the model does not have; they do not discriminate between designs. One exception: **E|R survives the 30 % sag** (0 lost of 3) where every other design diverges — the fixed Stage-2 SSDC (K 2.7) on a re-tuned slow-PLL inner loop; its SSDC output reaches the ±0.10 clip for 56 ms in that run and the peak ΔP is 1.05 pu (P swings through zero).

Design-discriminating scenarios:
- **25° phase jump at SCR 1.25:** every class-R design (slow PLL, f_n = 4 Hz) loses synchronism to the spurious saturated equilibrium (wrong_equilibrium), with or without SSDC — the Stage-4 finding reproduced for the converged L3 designs; every class-P30A design and both comparators survive.
- **SCR step 3 → 1.1:** ALL|P30A, D|P30A, G|P30A and F5 diverge in all seeds; **F|P30A survives** (peak ΔP 0.71 pu, SSDC output at its clip for 5 ms; the reviewer confirmed with the package code that the SSDC causes the survival: ALL|P30A with F's SSDC added also survives, and F with K ≤ 0.6 diverges), as do S3 and every class-R design. By the protocol rule this makes F|P30A "more robust than ALL" in family F5 (one scenario, all seeds). G|P30A, whose scheduled gain is K ≈ 0.6 at SCR 3 rising with 1/SCR, does not survive it.
- **20 % sag and 10 % sag at unity power factor:** D|P30A (predictor only, no PLL filter/R_v) diverges where ALL|P30A survives — "less robust than ALL" (two scenarios).

## 2. Excursion metrics where both designs survive (`L4_paired.csv`; practical thresholds: 0.02 pu peak ΔP, 0.005 pu·s IAE)

| Class | Pair | scenarios both survive | median Δpeak ΔP | better than threshold / worse | median ΔIAE | notable scenarios |
|---|---|---|---|---|---|---|
| P30A | F − ALL | 31 | −0.006 | **5 / 1** (4 distinct events: the SCR-estimate-error scenario is the same event as the SCR step for a non-scheduled design) | −0.0002 | 20 % sag −0.108 (0.48 vs 0.59 pu); SCR step 3→1.25 −0.059; upf sag −0.053; 15 % sag −0.022; **SCR step 1.25→3 +0.046** |
| P30A | G − ALL | 31 | −0.003 | 4 / 0 | −0.0003 | 20 % sag −0.110; upf sag −0.058; 15 % sag −0.022; delay-500 sag −0.021 |
| P30A | D − ALL | 29 | +0.001 | 1 / 4 | −0.0003 | — |
| R | F − ALL | 31 | +0.000 | 0 / 1 | +0.0001 | the class-R F winner has K = 0.48 and behaves like ALL |
| R | E − ALL | 31 | −0.006 | 8 / 2 | −0.0002 | SCR step 3→1.1 −0.095; 20 % sag −0.035; SCR step 1.25→3 **+0.083** (SSDC at clip 21 ms) |
| R | G − ALL | 31 | −0.004 | 6 / 2 | −0.0002 | SCR step 3→1.1 −0.091; SCR step 1.25→3 +0.069 |

The SSDC designs reduce the active-power excursion by 10–20 % in the deep-sag and SCR-decrease scenarios (where the PLL-grid mode is excited) and increase it by 50–100 % in the SCR-*increase* step (0.08 → 0.13–0.17 pu), where the SSDC reacts to the frequency transient (F|P30A does not reach its clip there; E|R and G|R do, for 12–21 ms). Settling times (1 % band) have medians of 0.11–0.17 s over the surviving scenarios for every design; IAE differences are below the practical threshold in all but 1–2 scenarios per pair.

## 3. Limits, saturation, control effort, equilibrium

- Peak converter current in surviving runs ≤ 1.13 pu (limit 1.1; the 1–3 % overshoot is the predictor/feed-forward path acting faster than the reference limiter); the current limiter engaged only for S3 (18 ms); in diverged runs the current reaches 1.27–1.34 pu before the divergence criterion stops the run.
- Voltage-command saturation: up to 48 ms in surviving runs (SCR step 3→1.1, 25° jump, 20 % sag); 2.8 s (the whole post-event window) in diverged runs.
- SSDC clip in surviving runs: F|P30A 5 ms (SCR step 3→1.1), G|P30A 5 ms, E|R 56 ms (30 % sag) and 12–33 ms (SCR steps), G|R up to 30 ms; the class-R F winner ≤ 16 ms; the larger values in `L4_summary.csv` (36 ms F|P30A, 0.10 s E|R/G|R) belong to diverged runs. No design's SSDC clip persists at the end of a surviving run (no `clipped_at_end`).
- Control effort: rms SSDC output ≤ 0.021 pu in every surviving run (E|R highest); peak 0.10 (clip) in the cases above; rms voltage-command deviation 0.01–0.05 pu for surviving runs, 0.3 for diverged ones.
- Final equilibrium error: ≤ 0.010 pu in every surviving run; PLL frequency excursion in surviving runs up to 3.6–4 Hz for class-R designs and 6–13 Hz for the fast-PLL P30A designs and comparators (largest in the SCR step 3→1.1 and the 25° jump).
- Noise: at σ_vq = 0.002 / 0.01 / 0.02 the outcomes and the peak ΔP of the 10 % sag are unchanged to 3 decimals for every design; the noise amplitudes used are below the level at which the predictor-equipped designs would be affected (not swept higher).

## 4. What this establishes and what it does not

Established (within the model, 3 s windows, no FRT logic):
1. The L3 converged designs reproduce the Stage-4 mechanism finding: damping-optimal slow-PLL designs (class R) lose synchronism under a 25° phase jump through voltage saturation, with or without SSDC; performance-constrained designs (P30A) do not.
2. In class P30A the co-optimised SSDC (F) gives (a) 10–20 % smaller active-power excursions in deep sags and SCR decreases (noise-seed-independent, 4 distinct events past the practical threshold vs 1 against), and (b) survival of the SCR 3 → 1.1 step where the SSDC-free design diverges (attribution to the SSDC confirmed by the reviewer's K-sweep and transplant test, L6 S14–S15). This is consistent with, and adds a large-signal dimension to, the L3 linear finding (+0.05 training, +0.02…+0.06 hold-out). It is a single-design-pair comparison (the DE winners): the Stage-4 lesson that best-seed-pair advantages may not be seed-robust applies, and the other four L3 seeds of each architecture were **not** run through this battery (compute; O-L4-1).
3. The scheduled SSDC (G|P30A) shows the excursion benefit but not the SCR-step survival; the fixed Stage-2 SSDC (E|R) is the only design surviving the 30 % sag, at the price of the largest excursion increase in the SCR-increase step.
4. The predictor-only architecture (D) is the least robust SSDC-free design in P30A (loses 2 scenarios ALL survives).

Not established:
- any grid-code compliance (NOT ASSESSED throughout);
- asymptotic stability (finite window; the post-event linearised damping is positive in every surviving run, which is the stated proxy);
- seed-robustness of the P30A SSDC advantages across the L3 seeds (O-L4-1);
- behaviour in the EMT model for these scenarios (L2B ran 10 % sag / 10° jump only; O-L2-1).

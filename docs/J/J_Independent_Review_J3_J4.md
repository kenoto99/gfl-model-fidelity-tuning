# Independent Review of Phases J3 and J4

**Reviewer:** independent reviewer agent (Claude). I did not author any part of this work.
**Date:** 2026-10-09
**Scope:** J3 (independent benchmark) and J4 (extended physical model, delay validation, modal re-evaluation, M4 re-design, dynamic-SCR runs). J1 and J2 were read for context only.
**Method:**
- I read both reports and the code `src/J3_*.py` and `src/J4_*.py`.
- I spot-checked numerical claims against the saved result files.
- I recomputed a few unsaved claims with short eigenvalue calculations.
- I ran one small confirmatory time-domain check of the divergence criterion: 5 runs, about 150 s CPU, with the script kept in my scratchpad.
- I fetched Table I of the Wu et al. accepted manuscript (Strathprints 77059) to check the parameters labelled PUBLISHED.
- I did not modify any package file. This review is the only file I created.

---

## 1. Spot-check of numerical claims (32 claims)

Status codes:
- **OK**: the value matches the saved file within its rounding.
- **OK\***: the value matches, but only by my recomputation, because it is not saved in any result or log file (a provenance gap).
- **MISMATCH**: the report differs from the data.
- **UNVERIFIABLE**: no saved artefact holds the value.

| # | Claim (report) | File | Value found | Status |
|---|---|---|---|---|
| 1 | J3: SCR from Rg, Lg = 1.09995; X/R = 100.0 | J3_benchmark.json → parameter_consistency_checks | 1.099950; 100.003 | OK |
| 2 | J3: PLL fn 11.001 Hz, ζ 0.703; current BW 124.97 Hz; power-loop ki/2π 5.997; voltage-loop 6.06 Hz | same | 11.0014; 0.70282; 124.973; 5.9968; 6.0557 | OK |
| 3 | J3 operating point: P 1.000, U 1.000, Q 0.618, \|i\| 1.176, angle 64.6°, residual 2.6e-13 | J3_benchmark.json → operating_point | 1.0, 1.0, 0.6185, 1.1758, 64.617°, 2.56e-13 | OK |
| 4 | R1: +4.650 1/s at 4.99 Hz; R2: +3.343 1/s at 5.47 Hz | J3_benchmark.json → reproduction | 4.650 @ 4.99; 3.343 @ 5.47 | OK |
| 5 | R3: ζ_crit −0.160 … −0.061, monotone (10–16 Hz) | J3_pll_sweep.csv | −0.1595, −0.1467, −0.1308, −0.1142, −0.0968, −0.0790, −0.0611 | OK |
| 6 | E at stability crossing 1.048 / 1.041 / 1.034 / 1.022 / 1.013; band [1.022, 1.041] | J3_benchmark.json → E_at_stability_crossing | 1.0481 / 1.0411 / 1.0340 / 1.0221 / 1.0126 | OK |
| 7 | Sensitivity table (E ±5 %, ζ = 1, no feed-forward, voltage loop off) | J3_benchmark.json → assumption_sensitivity | −0.89/−3.58; 12.18/13.26; 3.17/2.08; 26.18/31.66; −15.71/29.16 | OK |
| 8 | Time domain: every step to P = 1 loses synchronism within 0.1–0.66 s at 11 and 14 Hz | J3_benchmark.json → time_domain_step_tests | 0.102/0.314/0.521 s (11 Hz); **0.089**/0.297/0.658 s (14 Hz) | OK (lower bound 0.089 s, not 0.1 s) |
| 9 | At P = 0.9: −7.36 and −11.76 1/s; "linearly stable 20 Hz PLL" at P = 1 | not saved in any J3 result or log | recomputed: −7.358, −11.760; 20 Hz: max Re **−0.116** (barely stable) | OK\* |
| 10 | SSDC on benchmark: 9/45 open-loop unstable; 0/325 all-stable; best −0.159 at K = 0; refined −0.158 at (0.25, −70°) | J3_ssdc_on_benchmark.json | 9; 0; −0.1593 at K = 0; −0.1582 at (0.25, −70°) | OK |
| 11 | Nominal diagnostic: 1/216 stable; K = 16, φ = −80°, centre 8 Hz, ζ = 0.010 | J3_ssdc_nominal.json | n_stable 1; (8 Hz, 16, −80°), ζ 0.01006 | OK |
| 12 | SSDC nonlinear step: synchronism lost at the same instants within 6 ms | J3_ssdc_on_benchmark.json → nonlinear_step_tests | 3.020 vs 3.026; 2.813 vs 2.815; 2.602 vs 2.602 s | OK |
| 13 | V1 Padé convergence: n = 1 gives 16.3 and 3 flips; n = 2 gives 1.28; n = 3 gives 0.036; n = 5 gives 5.2e-6; n = 7 gives 2.0e-6 | J4_delay_validation.json → V1 | 16.28/3; 1.281; 0.0364; 5.19e-6; 1.98e-6 | OK |
| 14 | V2: 60/60 agreement (Padé-5 and Padé-9); 23 runs both stable; peak ≤ 0.41 %, IAE ≤ 2.5 % | J4_delay_validation.json → V2 | 60, 60, 23, 0.408 %, 2.47 % | OK |
| 15 | V3 delay margins: 0.23 / 0.62 / 0 and 1.62 / 3.56 / 0 ms, with brackets as stated | J4_delay_validation.json → V3 | 0.231/0.625/0; 1.620/3.556/0; brackets match | OK (see §2.6 on weak brackets) |
| 16 | dt check: "All **21** outcome classifications identical; metric differences ≤ 1.3 % for non-chaotic runs" | J4_dynamic_runs_dtcheck.csv | **23** runs per dt, all 23 classes identical; ptp_P_last300ms of the *settled* A, R_stab*, R_A2* runs differs by **19 %, 25 %, 8 %** | **MISMATCH** (stale count; the 1.3 % bound does not hold for every metric) |
| 17 | M0 reproduces J2 counts exactly (A 187/4857, A2 3826/4811, B 6571/14562, classical 418/4746) | J4_modal_summary.json → M0_vs_J2_consistency | identical | OK |
| 18 | Modal table rows for M3/M4 (all 14 rows: stable / spec / nominal-stable / robust) | J4_modal_summary.json → summary | all match (e.g. M4 A 3977/0/33/0; M3 classical 614/0/0/0) | OK |
| 19 | M3 SCR 1.25 no SSDC: +32.6 1/s vs −10.0 without delay (M1) | J4_modal_eval.csv.gz (nominal rows) | +32.636; −10.003 | OK |
| 20 | Only 50 of 4175 stable M4 no-SSDC cases have ζ_all ≥ 0.40 | J4_modal_eval.csv.gz | 50 / 4175 | OK |
| 21 | A2 SCR 1.6 M4: ζ = −0.034 at 93 Hz; classical SCR 2.0: ζ = −0.137 at 117 Hz | J4_modal_eval.csv.gz | ζ −0.0342 and −0.1370 match; **frequencies are not stored** | OK (ζ) / UNVERIFIABLE (Hz) |
| 22 | New modes at ~95–130 Hz and ~160–220 Hz; M0 eigenvalues match vsc_model to 1.7e-6; DC gains agree to 1e-6 after the fix | none | no saved artefact | UNVERIFIABLE |
| 23 | M4 re-design: 0/750 robust; best worst-case +22.5 at (0.2, +30°); 95 no-harm points | J4_redesign_M4.json | 0; 22.515 at (0.2, 30); n_no_harm 95 | OK, but R_stab* itself has **no_harm = false** (108 newly stabilised cases, and some harmed), which the report does not state |
| 24 | M4 out-of-sample: R_stab* 4596, R_A2* 4575, A 3977 (155 with ζ_low), A2* 3276 (2909) | J4_redesign_M4.json → out_of_sample_M4 | identical | OK |
| 25 | Feed-forward-filter diagnostic: +32.6 → +53.6 / +85.8 / +101.5 | J4_ff_filter_diag.json | 32.64 → 53.56 / 85.79 / 101.52 | OK |
| 26 | Dynamic outcome table, all 11 controller rows (settled / limit cycle / diverged) | J4_dynamic_runs.csv | all 11 rows reproduced exactly (230 runs) | OK |
| 27 | Saturation: 227/230 runs touch a limit; SSDC clip 214, voltage limit 215, current limit 87 | J4_dynamic_runs.csv | 227; 214; 215; 87 | OK |
| 28 | Parameter-induced jump ≤ 1.8e-5 pu with rate limits, 0.034 pu without; rate limits change no outcome class | J4_dynamic_runs.csv | 1.807e-5; 0.0336; zero class changes | OK |
| 29 | Frozen-parameter check agrees in 217/230 runs; the 13 disagreements are frozen-stable runs that diverged (10 in S5, 2 in S4, 1 in S1 on P1) | J4_dynamic_runs.csv (frozen_final_max_re) | 217/230 **if a limit cycle counts as "not stable"**; the 13 cases are as stated | OK (the definition is implicit) |
| 30 | Schedules under P0 in S1/S2/S4: limit cycle with peak-to-peak P ≈ 0.4–0.6 pu, or divergence | J4_dynamic_runs.csv | limit-cycle ptp **0.27–0.58 pu**; no schedule settles | MISMATCH (minor: lower bound 0.27, not 0.4) |
| 31 | S3: every SSDC raises the post-sag peak to 0.042–0.064 pu vs 0.036 pu without SSDC | J4_dynamic_runs.csv | none 0.0357; settled SSDC runs 0.0418–0.0643 | OK |
| 32 | Voltage-support operating point at SCR 1.25: i_d* 0.952, i_q* −0.307; B averages 3473 of 4860 per variant on M4 | recomputed `vs_point`; summary | (0.9518, −0.3068); 10418/3 = 3472.7 | OK |

**PUBLISHED parameters (J3):** every Table I value in the J3 report matches the accepted manuscript I fetched: 12 MW/35 kV; Rg 0.928 Ω; Lg 295.4 mH; Req 1.021 Ω; Leq 65 mH; and the PLL, power-loop, AC-voltage-loop and current-loop gains and bandwidths. The reference exists at the cited repository.

**Summary of §1:**
- No fabricated number was found.
- Two minor mismatches (#16, #30) and one undisclosed property (#23, R_stab* fails no-harm).
- Six claims (#9, #21 frequencies, #22) have **no saved provenance**. Three of them I could recompute and they are correct. The rest must be saved before publication.

---

## 2. Code review — physics and numerics

### 2.1 Inner-converter delay and its reference frame (`J4_model.py`)

**What the code does.** `v_act^g(t) = v_cmd^g(t − Tdi)` in the grid dq frame.
- A real digital delay acts in the stationary frame. Expressed in the grid frame it is `e^{−jω0·Tdi}·v_cmd^g(t − Tdi)`: a −5.4° rotation at 300 µs.
- The model therefore assumes **ideal nominal-frequency angle compensation**. The report states this correctly.

**Problems.**
- Many industrial controllers compensate only partially, or not at all.
- The uncompensated case and the PLL-frame variant `v_act^c(t) = v_cmd^c(t − Tdi)` were not evaluated.
- The delay also acts on the **unfiltered, delayed PCC-voltage feed-forward**. This is a well-known destabilising path in weak grids.
- The headline result depends on this one assumed number. M3 at SCR 1.25 moves from −10.0 to +32.6 1/s when the 300 µs delay is added.
- There is **no sweep of Tdi** (for example 0/100/150/200/300/450 µs) and no frame or compensation variant.

**Could change conclusions: yes.** The whole J4 verdict that "J2 designs do not survive" rests on a single assumed delay value with a single assumed compensation.

### 2.2 Inner loop not re-designed for the delay

- The current PI (bandwidth 200 Hz, zero at 20 Hz) and the 35 Hz, ζ 0.5 PLL are the Phase A delay-free designs.
- With 300 µs the current loop loses about 22° of phase at crossover. The feed-forward loop gain a = Xg/(Xg+Xf) approaches 1 at low SCR.
- A practitioner would retune the inner loop, or weight or remove the feed-forward, before adding an SSDC.
- The feed-forward diagnostic only tested **low-pass filtering** the feed-forward, which made things worse. It did **not** test removing the feed-forward or using a gain below 1.

**Overreach.** "The instability is caused by the weak grid combined with the delayed current loop. It is not an artefact of an unfiltered feed-forward." A filter making things worse does not exclude the feed-forward path as the cause. The decisive test (feed-forward off, or a feed-forward gain sweep) is missing.

### 2.3 Algebraic loop with Padé feedthrough

- `vact = (cd·xd + dd·kk)/(1 − dd·a)` correctly eliminates the PCC-voltage/feed-forward algebraic loop.
  - With D = −1 for odd n, the denominator is 1 + a > 0, so the loop is always well posed.
  - The exact delay has no algebraic loop, and its time-domain implementation correctly has none.
- The time-scaled Padé realisation is a sound fix. The 60/60 Padé-vs-exact agreement supports it.
- No defect found.

### 2.4 RK4 with delay buffers

**Correct.**
- The buffer stores the post-saturation converter voltage (grid frame) at step boundaries.
- Stage values at t, t + h/2 and t + h are taken from boundary samples, with linear interpolation for the midpoint, so the scheme is second order in the delayed term.
- Ni = 12 and Ns = 40–80 steps, so the "just written" sample case (Ni = 1) never occurs in reported runs.
- Delays are asserted to be integer multiples of dt.

**Limitations.**
- The dt check halves dt but also changes the noise power spectral density, because σ is fixed per sample. Noise-floor metrics therefore cannot be compared across dt (see #16).
- This is minor. The classifications are robust.

### 2.5 Limits and anti-windup

- Current-reference limit: 1.1 pu with reactive priority.
- Converter-voltage limit: 1.25 pu, with back-calculation `dγ = e + (v_sat − v_cmd)/Kpi`. This equals the textbook Tt = Kpi/Kii form, so it is correct.
- AC-voltage integrator clamp: correct.

**Issues.**
- **The actual current is not limited.** The current limit acts on references only, and the peak current reaches **1.27 pu** (two settled runs exceed 1.15 pu). No over-current trip or protection is modelled.
- The 5 pu divergence threshold is far looser than any real converter protection. Some "settled" runs could trip in practice.
- **The linear model contains no limits.** It is checked only at the equilibrium (`limits_inactive_at_op` is all True), which is fine for small-signal analysis. However, the frozen check in S5 sits at 1.0885 pu, inside the 0.012 pu margin below the limit, and is not representative of the large-signal path.

### 2.6 Divergence and "settled" criteria

**Criteria used.**
- Diverged: non-finite state, \|i\| > 5 pu, a PLL slip > 2π, or \|δω\| > 0.2 pu for more than 20 ms (the persistence window is labelled post-hoc).
- 90 of the 126 divergences are declared 19–23.5 ms after the SCR step, which is exactly when the persistence window expires. That is suspicious.

**My check.** I re-ran five decisive runs with the persistence window disabled (persist = 10 s; the slip and current tests kept), using the same noise seed:
- S4/P0: A, R_stab*, R_A2*.
- S5/P0: A, no SSDC.

**Result.** All five keep their class:
- A settles, with ptp 0.0027 pu.
- R_stab* and R_A2* still diverge at 0.417 s and 0.402 s, against 0.413 s and 0.394 s originally.
- S5 A and no-SSDC still diverge at 0.3207 s and 0.3213 s.
- The diverging runs reach \|δω\| of 82–91 Hz, which is a genuine loss of synchronism.

**So the post-hoc persistence window does not drive the A-vs-post-hoc ranking.** This strengthens J4.

**"Settled" is weak.**
- It means peak-to-peak P < 0.01 pu in the last 0.3 s, and that window ends only 0.6 s after the sag clears.
- There is no damping or settling-time requirement. A slowly growing mode would pass.
- The frozen check mitigates this: no frozen-unstable run was classed "settled".

**V3 delay-margin brackets are weak.** In 3 of the 6 cases the exact-delay sweep finds **no stable grid point** at all; it starts at 0.25 ms. "Agreement" there means only "both unstable from ~0.25 ms". Only three cases are genuinely bracketed.

### 2.7 Time-varying impedance

- The model uses `L(t)·di/dt` and drops the `i·dL/dt` term, so current is continuous by assumption. This is stated.
- For the 1 s ramp the dropped term is about 1.5e-3 pu: negligible.
- For an impedance step it is a modelling idealisation of a line trip. Real trips redistribute current and produce an electromagnetic transient. This idealisation also produces the PCC-voltage jump and the "algebraic δω spike".
- This is acceptable for a phasor-type study, but it must be presented as an idealised event. Electromagnetic-transient (EMT) confirmation is needed.

### 2.8 Operating-point dependence (not discussed in the report)

The dynamic runs keep i_d* at its **pre-event** value. At SCR 1.25 the final point is:
- S4: (0.988, −0.340), \|i\| = 1.045.
- S2: (0.998, −0.349), \|i\| = 1.057.

The modal set uses (0.952, −0.307) at \|i\| = 1.

Robust Fixed A is:
- **unstable** on nominal M4 at SCR 1.25 at the modal operating point: max Re +4.40 (also +2.74 at 1.30 and +0.38 at 1.35);
- **stable** at the dynamic operating point: frozen −2.01.

Consequences:
- The stability classification is sensitive to the operating point.
- The J4 verdict sentence "can extend the nominal stable region … at SCR 1.25–1.4" combines two different operating points. On linear M4 at the modal operating point, A extends the nominal stable range by only **one SCR node (1.4)**.

### 2.9 J3 benchmark implementation (`J3_benchmark.py`)

**What is correct.**
- The per-unit bases (amplitude-invariant, V_base = √(2/3)·35 kV) are well supported by six independent bandwidth checks.
- The algebraic elimination of the PCC voltage is correct.
- The fixed-point map's convergence is asserted, with a Newton fallback.

**Issues.**
- **Inconsistent PLL tuning in the sweep.** The 11 Hz point uses the published gains (ζ = 0.703); every other bandwidth uses ζ = 0.707. This is negligible but should be uniform.
- **Topology assumption.** "No shunt capacitor": the manuscript's Fig. 1 uses "cf"-subscripted quantities, which may imply a filter capacitor. This must be checked against the figure. A shunt capacitor at SCR 1.1 could change the ~5 Hz mode's classification as much as E does.
- **Reproduction targets.** As fetched, the manuscript's Fig. 5 compares the reset compensator pr = 0 vs 0.5 at an 11 Hz PLL, not 11 vs 14 Hz. The text also mentions 10/12/14/16 Hz while the Fig. 2 captions use 11/16 Hz. The report's phrase "Figs. 3/5: 11 Hz growing, 14 Hz damped" should be re-checked against the paper and stated precisely. My reading came from an automated text extraction, so the authors should re-read the figures manually.
- **SSDC injection channel.** On the benchmark the SSDC is added to Δi_d* *downstream of the 6 Hz power PI*. The power loop rejects that injection near the critical-mode frequency. A null result is therefore expected structurally and is weak evidence about "generalisation".
- **The nonlinear SSDC step test uses K = 0.25.** At that gain the controller is effectively off, so "lost synchronism at the same instants" carries no information.
- **The search range is too narrow.** The robust grid stops at K = 6. The only nominally stabilising point lies at the **edge** of the nominal grid (K = 16). "No measurable benefit" should read "no benefit for K ≤ 6 (robust) / K ≤ 16 (nominal) on the coarse grids explored".
- **A wording error** compares the gain K = 16 to the "±0.10 pu authority". These are different quantities: a gain and an output clip.

---

## 3. Compliance with the user's mandatory rules

| Rule | Assessment |
|---|---|
| Never fabricate references, outputs or benchmark agreement | **Complied.** The reference exists; the Table I values match; every checked output exists. Several numbers lack saved provenance (§1 #9, #21, #22), so this is a reproducibility gap, not fabrication. Agreement is explicitly *not* claimed. |
| Report NOT COMPLETED if the benchmark cannot be reproduced | **Complied.** J3 says NOT COMPLETED; E-calibration is shown and explicitly rejected. |
| Do not claim that the coarse search proves global infeasibility | **Complied in J4** (explicit statements). **Partly in J3:** "no measurable benefit" is an infeasibility-type conclusion drawn from a truncated grid (K ≤ 6), and the only stabilising nominal point lies on the grid boundary. The wording should be narrowed. |
| Separate nominal damping success, robust damping success and closed-loop stability | **Complied** in the modal tables. The dynamic outcome table pools P0, P1 and estimation errors, but per-condition text follows. |
| Label all post-hoc tuning | **Mostly complied.** A2*, B2*, R_stab*, R_A2*, the persistence window and the operating-point fix are labelled. The J3 lead-lag re-centring and the J3 nominal diagnostic are described but not tagged POST-HOC. R_stab*'s failure of its own no-harm criterion is not disclosed. |
| Preserve every failed, unstable or saturated run | **Largely complied.** 230/230 dynamic runs and 364,500 modal rows are kept. **However**, the report admits that the first frozen-check run "was overwritten". That conflicts with the rule even though the run was faulty. Time series are decimated and NaN after divergence, which is acceptable. |
| No online-adaptation claim for offline tables | **Complied.** Schedules are described as offline tables with a delayed, biased estimate. |
| Evaluate reproducible benefit beyond the best fixed design | **Complied, but understated.** The report correctly finds no controller beats A. It describes A as "about equal to no SSDC" on M3/M4, yet out of sample A is **worse than no SSDC**: 4074 vs 4190 on M3 and 3977 vs 4175 on M4 (−4.7 %). A's only demonstrated benefit is on the nominal plant (3 dynamic scenarios, 1 noise seed; M3 nominal SCR 1.25–1.4). |
| Keep VQLS secondary | **Complied.** No J3/J4 result uses VQLS. |
| README / CHANGELOG consistency | README_J still lists J_Results_Comparison.csv as "PARTIALLY COMPLETED … J4 columns to follow", although the J4 columns are present. This is stale. |

---

## 4. Strongest threats to validity (ranked)

1. **The single assumed inner delay (300 µs), its frame and its compensation** decide the outcome. M3 moves from stable to strongly unstable, and the delay creates ~100 Hz modes. There is no sweep, no uncompensated or PLL-frame variant, and no inner-loop redesign.
2. **The baseline plant is not credibly designed for the delay.** The current loop and the feed-forward are untouched, and the PLL is aggressive (35 Hz, ζ 0.5) for SCR ≈ 1.25. A reviewer will ask why an SSDC is preferable to (a) a lower PLL bandwidth, (b) feed-forward removal or weighting, or (c) active damping or virtual impedance. None of these standard remedies is compared.
3. **The specification is partly infeasible by construction.** ζ_all ≥ 0.40 below 400 Hz is unattainable on M3/M4 even without an SSDC: 50/4175 cases. "Spec met = 0" for every controller on M3/M4 is therefore uninformative about the SSDC. A PLL-band-only metric (ζ_low) should be the primary measure, and its thresholds (0.55/0.40) need justification from a grid code or literature.
4. **There is only one benchmark, and it was not reproduced.** It also covers a different mechanism (a ~5 Hz outer-loop mode at X/R 100, against 25–40 Hz at X/R 10), which makes it a weak test of the SSDC in any case. There is no electromagnetic-transient or switching-model cross-check of either model.
5. **Operating-point dependence (§2.8).** Linear classifications at the modal operating point and the dynamic final operating points disagree for the key controller A at SCR 1.25–1.35. The fixed |i*| = 1 voltage-support rule is one arbitrary dispatch policy.
6. **The dynamic evidence is thin.**
   - One noise seed.
   - One nominal and one adverse plant.
   - The adverse corner P1 combines four factors (ωn ×1.15, X/R 20, current-loop bandwidth ×0.75, Td 2 ms) with no attribution of which one causes the universal failure.
   - The horizon is 0.6 s after the sag, with a pass/fail "settled" test.
   - The benefit of A rests on 3 matched runs.
7. **The frozen-parameter check** linearises at a quasi-static operating point that ignores the limits. It is useful as a consistency test but not as a stability proof. The 13 disagreements show large-signal failures that the linear study cannot see.
8. **X/R and grid representation.** Grid X/R 10 (5–20) is a single Thevenin source with no shunt capacitance or series compensation. An idealised impedance step is used as the SCR event.
9. **Provenance gaps.** Mode frequencies, the eigenvalue-match figure, the P = 0.9 eigenvalues and the 20 Hz stability are quoted but not saved. The stale "21" count and the "≤ 1.3 %" claim are inaccurate.

---

## 5. Publication-readiness assessment (IEEE Access)

### Verdict: **REFRAME THE RESEARCH CONTRIBUTION**

**Justification.**
- The package's own evidence refutes the original contribution: an adaptive, VQLS-supported SSDC that improves damping across SCR.
  - On the physically extended model, no controller meets the damping specification.
  - Every scheduled or "adaptive" controller is harmful under realistic estimation delay.
  - The best fixed design, A, is worse than no SSDC over the out-of-sample set. It helps only at the nominal plant near SCR 1.25–1.4.
  - The independent benchmark was not reproduced. On that benchmark's mechanism the SSDC shows no benefit within the gains explored.
- "Revise and validate" would imply that the existing claim can be rescued with more evidence. The data point the other way.
- The defensible and potentially publishable contribution is different: a **cautionary/methodological** result. SSDC and gain-scheduled damping designs tuned on delay-free averaged models lose their benefit, and can destabilise delay-induced modes, once the converter delay, the realistic operating point and estimation delay are included.
- J3 and J4 are commendably honest. However, even that reframed paper cannot yet go to submission without the minimum evidence below, mainly because threats 1 and 2 could reverse its central finding.

### Minimum additional evidence before any manuscript

1. **Delay-sensitivity study.**
   - Tdi ∈ {0, 100, 150, 200, 300, 450} µs.
   - Compensated vs uncompensated vs PLL-frame delay.
   - Results reported as stability or ζ_low maps against SCR.
2. **A competently designed baseline inner loop for the delay.**
   - Current-loop retune, feed-forward removed or weighted (gain sweep), and a PLL-bandwidth reduction.
   - Each compared with no SSDC and with SSDC A. This establishes whether an SSDC is needed at all.
3. **A justified, feasible specification.** ζ_low for the PLL band as the primary metric, with a documented threshold. Separate the plant-intrinsic delay modes from the SSDC's responsibility.
4. **Independent validation.** At least one of:
   - (a) a successfully reproduced published benchmark with numeric eigenvalues or the authors' model;
   - (b) an EMT/switching-model (e.g. Simulink/PSCAD-class) cross-check of M4 at 3–4 key cases (S1/S4 with A and with no SSDC), including a real line-trip event and over-current protection.
5. **Statistically meaningful dynamic tests.**
   - At least 10 noise seeds.
   - Several operating points: dispatch policies and pre-event currents.
   - A one-factor-at-a-time decomposition of the P1 corner.
   - A horizon of at least 3 s, with a settling or envelope-decay criterion.
6. **Provenance.** Save every number quoted in the reports: mode frequencies, the eigenvalue-match residual, P = 0.9 eigenvalues, 20 Hz stability, DC-gain check. Fix the stale dt-check count, the "≤ 1.3 %" statement, the limit-cycle range, and the README status. Disclose that R_stab* fails no-harm.
7. **J3 corrections.**
   - Verify the topology ("cf" in Fig. 1) and the exact figure targets.
   - Widen the gain range, or state the truncation explicitly.
   - Test at least one alternative SSDC injection channel (e.g. ΔP*) before making any generalisation statement.
   - Re-run the nonlinear SSDC test with a meaningful gain.

---

*Confirmatory computations performed by the reviewer (not saved to the package):*
- J3 eigenvalues at P = 0.9 (11/14 Hz) and at P = 1 with a 20 Hz PLL.
- Voltage-support operating points at SCR 1.25 / 1.4 / 2.0 / 2.5 / 3.0 and the S2/S4 final i_q*.
- Five M4 dynamic runs with the δω-persistence stop disabled (§2.6).

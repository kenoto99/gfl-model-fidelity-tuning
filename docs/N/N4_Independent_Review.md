# N4 — Independent adversarial review of Phase N

Reviewer role: independent IEEE Access reviewer and numerical-reproducibility auditor. I did not produce the Phase-N work. I read every Phase-N document, the frozen protocol, the raw run records and the code that produces the headline numbers. I re-ran the statistics, and I re-scored the primary endpoint with the authors' own sampled-data model. The N2b experiment (re-optimisation on the C05 plant) was still running and is **not** reviewed here.

All review scripts and their outputs are in `results/N/review_scratch/` (`r1`–`r8`, `*_output.txt`). Each was run as `nice -n 19 python3 -I <script> …` from `/tmp/claude-0/n4`. Together they took about 4 CPU-minutes. Nothing under `pkgN` was modified apart from this file and `review_scratch/`.

## 1. Summary verdict per evaluation area

| area | verdict | one-line reason |
|---|---|---|
| Statistics: primary endpoint arithmetic | **pass** | HL +0.000338, CI [−0.00616, +0.02865], P1 −0.000814 reproduced to every printed digit (N4-R1) |
| Corrected damping objective: Nyquist mode set, excluded modes, completeness | **fail** | The endpoint is set by a continuous-model chain root 70–160 Hz below the 2.5 kHz cut. The sampled-data model puts that mode at ζ ≈ 0.38–0.40 instead of 0.13 and finds an aliased Nyquist mode that the cut excludes (N4-2). The completeness check is one-directional |
| Primary-endpoint validity, i.e. can it detect an SSDC effect at all | **fail** | In 57/57 feasible runs one hold-out case sets the endpoint. In 53/57 runs it is a closed-form function of ρ(D11) that contains no SSDC parameter (N4-1) |
| Stability completeness: argument principle, hold-out RHP counts | pass | 568/4/0 and 1152/0 reproduced from the JSON. My own check at the endpoint case: 18 = 18 roots, metric unchanged |
| Well-posedness: ρ(D11) < 1, scope SCR 1.1–5, closed form | **pass with concerns** | The condition is correct for a single-delay neutral loop and for its discrete counterpart. The closed form is verified. The return-difference statement in the text is wrong (N4-11). Reported numbers are stale, 7/39 versus 15/62 at the stiff limit (N4-12) |
| Filter-model physics (N2) | **concern** | KCL/KVL and the equilibrium are fine. The text misstates ρ on the C plants. The LCL ill-posedness comes from the R_v convention (N4-5). An N2 probe went unreported (N4-6) |
| Optimisation fairness and convergence | **concern** | The DE gate was not met, and B converged less than A. The CMA gate counts infeasible runs as "plateaued". CMA statistics mix infeasible runs into hold-out data. The post-hoc NM interpretation needs an oracle (N4-3, N4-4) |
| Nonlinear robustness | **concern** | Both winners lose the operating point for a 0.3 pu, 150 ms sag at SCR 1.25 and under instantaneous PCC sampling. This is reported as "pass" rather than as a practical-feasibility failure (N4-8) |
| EMT agreement | **concern** | Tolerances are met for the 7–10 Hz mode at T_di = 300 µs only. The case and mode that decide the endpoint (SCR 5, 600 µs, about 2.4 kHz) are never simulated. L4 fails the coded classification flag, and the doc reports it as a pass through a comparator written after the run (N4-7) |
| Benchmark recovery (Burgos-Mellado delay) | **concern** | This is effectively one-parameter tuning of a marginal eigenvalue. The "explaining" delay degrades the 15 published model values from ≤ 0.08 A error to 0.50–0.66 A (N4-9) |
| Novelty and attribution | **concern** | Contribution (ii) is an internal bug fix. Contribution (i) partly rests on a continuous-model artefact. No systematic search was done (N4-10) |
| Documents vs CSV/JSON (36 numbers spot-checked, §4) | **concern** | 28 agree. 8 disagree or are stale: N2 ρ on C plants, stiff-limit count, max ρ, literature count, "each verified", EMT 12/12, "damping is the same" near Nyquist, CMA HL message |
| Post-hoc labelling and time stamps | **concern** | Every declared post-hoc item comes before its results. However, the N2probe and N3ssdc runs are missing from the change log. Freeze and launch times in the log are about 20 min later than the file evidence. Analysis code was modified after the first result (N4-6, N4-13) |

## 2. Issues

Severities: CRITICAL means it invalidates a headline claim or the method as stated. MAJOR means a claim must change or substantial new work is needed. MINOR means correct the text or numbers.

### N4-1 — CRITICAL — The pre-registered primary endpoint cannot respond to the SSDC by construction

**Evidence.** For every A/B/C/D DE run and every feasible A/B CMA run (57 runs), the hold-out minimum ζ_Ω occurs at **one** of the 192 hold-out cases: SCR 5.0, T_di = 600 µs, nominal parameters. In 53 of the 57 runs the limiting root is the neutral-chain root at 2336–2483 Hz. Its damping equals the chain asymptote −ln ρ(D11)/(2π f T_di) within about 0.005. For example, A s3005 gives ρ = 0.283, f = 2433 Hz, predicted 0.1377 against observed 0.1327. ρ(D11) at SCR 5 is a closed-form function of (f_c, T_p, R_v, g) only, as shown in `N1_Well_Posedness_Audit.md` §2. K, φ and f_ll do not appear in it. The DE comparison therefore compares how far each arm happened to push ρ(D11, SCR 5) down, and B's extra degrees of freedom cannot help.

The authors noticed this after 16 runs (change log 23:45, post hoc). Even so, `N1_Fair_Optimization.md` §3 still argues "the upper CI bound (+0.029) is below the +0.050 threshold, so an improvement of practical size is also unlikely". That inference is invalid, because the metric cannot register an SSDC improvement of any size.

**Check** (`review_scratch/r2_endpoint_mechanism.py`, output `r2_output.txt`):
```
case that sets the hold-out min (count over feasible A/B/C/D DE + A/B CMA runs):
   ('H1_scr_delay', '5.0', '600', '{}') 57
('SF_ALL_P30A_DE_s3005', 'H1_scr_delay', '5.0', '600', '{}', 0.1327, 2433, 0.283, 0.1377, 0.1583)
('SSDC_F_P30A_DE_s3007', 'H1_scr_delay', '5.0', '600', '{}', 0.1319, 2433, 0.285, 0.1369, 0.1572)
...  (53/57 limiting roots at 2336-2483 Hz; the 4 exceptions are the CMA "low-feed-forward" B designs at 371-397 Hz and D s3004 at 408 Hz)
```
**Required action.**
- Say plainly in every document that P1/P2 cannot measure an SSDC effect.
- Remove the "improvement of practical size unlikely" sentence.
- Base the SSDC conclusion on the evidence that can see the SSDC, each item labelled as it is:
  - the K → 0 ablations;
  - the K-collapse frequency;
  - the post-hoc band-limited analysis;
  - the EMT-confirmed effect on the target mode.
- A future confirmatory test needs an endpoint the SSDC can move, pre-specified, for example worst-case ζ of the PLL/grid modes below 100 Hz with the near-Nyquist chain as a separate constraint.

### N4-2 — CRITICAL — The corrected objective is not validated in the band that decides it: the sampled-data model contradicts the continuous metric at the endpoint case, and the 2.5 kHz cut excludes a mode the sampled system has

**Evidence.** The protocol justifies Ω = {0 < Im s ≤ 2π·2.5 kHz} on the grounds that the continuous model "does not represent the sampled controller above f_N". `N1_Corrected_Objective.md` §4/§5 states that the near-Nyquist mode "exists in the sampled-data model with almost the same damping". That check was run at (SCR 1.25, 450 µs), (5, 500 µs) and (2, 100 µs), and mostly on Phase-M designs. It was **never** run at the case that sets the endpoint (SCR 5, 600 µs). `N1_discrete.compare` is also one-directional. It matches each exact root to its nearest sampled mode, so a mode present only in the sampled model, or present in the continuous model above the cut, is never reported.

Running the authors' own `N1_discrete.discrete_modes` (ZOH, 5 kHz, unchanged) gives three results.

1. **At the endpoint case** the chain mode has ζ_sampled ≈ 0.38–0.40, against 0.13 in the continuous model. The sampled minimum is a different mode at about 400 Hz.

   (`r6_discrete_at_endpoint.py`)
   ```
   A_DE_s3005  SCR 5.0 T_di 600: exact min zeta 0.1327 @ 2433 Hz | sampled min zeta 0.1669 @ 408 Hz; sampled modes >1 kHz: [(2202, 0.398), (2259, 0.376)]
   A_DE_s3005  SCR 5.0 T_di 500: exact min zeta 0.3962 @ 626 Hz  | sampled min zeta 0.1529 @ 2503 Hz
   B_CMA_s4009 SCR 5.0 T_di 600: exact min zeta 0.2608 @ 2262 Hz | sampled min zeta 0.1686 @ 322 Hz
   ```
2. **At 500 µs** the continuous chain root lies just above 2.5 kHz and is therefore excluded. The sampled model aliases it to the Nyquist frequency (2503 Hz) with ζ ≈ 0.15, and it becomes the sampled hold-out minimum for 30 of 40 A/B runs (the other 10 are about 320–400 Hz modes at 600 µs, or unstable runs). "The neutral root chain above f_N is a property of the continuous idealisation" is therefore not correct: it folds into the band rather than disappearing.
3. **Re-scoring the whole 192-case hold-out** with the sampled model changes every endpoint value. It also removes the only result in which B beat A (`r7_sampled_holdout_endpoint.py`, `r7_output.txt`):
   ```
   DE  continuous: HL(B-A) +0.0003 CI [-0.0062, 0.0286]  P1 -0.0008
   DE  sampled   : HL(B-A) -0.0061 CI [-0.0305, 0.0047]  P1 -0.0010
   CMA continuous: HL(B-A) +0.0012 CI [-0.0669, 0.1161]  P1 +0.1287
   CMA sampled   : HL(B-A) -0.0207 CI [-0.086, 0.0076]   P1 +0.0165
   CMA sampled, feasible runs only (n 7 vs 8): HL -0.0087 CI [-0.0303, 0.0142]
   B CMA s4001: continuous 0.2481 -> sampled 0.1365;  s4009: 0.2608 -> 0.1686;  A DE s3005: 0.1327 -> 0.1529
   ```
   Six of the 192 cases (SSDC delay 0.5 ms, not an integer number of samples) cannot be represented by `N1_discrete` and were skipped. None of them is a limiting case in the continuous model.

**Cut-off sensitivity** (`r5_cutoff_sensitivity.py`). The endpoint for A/B DE winners is 0.24 for cut-offs ≤ 2.25 kHz and 0.133 for 2.5–3.0 kHz. For B s3009 a 3.0 kHz cut moves the minimum to a 2888 Hz root at 500 µs (0.1927 → 0.1885). The limiting root sits about 90 Hz below an arbitrary boundary in a region where the authors' own sampled model disagrees by Δζ ≈ 0.25.

**Reproducible checks:** `r5`, `r6` and `r7` as above. My argument-principle check at the endpoint case found 18 = 18 roots and no metric change, so the continuous root set is complete. The problem is model validity, not root-finding.

**Consequence.** The verdict C survives, and in fact strengthens: the sampled HL is ≤ 0 for both optimisers. The following do not survive:
- the absolute endpoint values;
- the CMA "basin" story;
- the claim that the corrected objective "counts every physically admissible mode";
- the "near-Nyquist neutral chain" mechanism as a property of the converter.

**Required action.**
1. Use a sampled-data (lifted ZOH) spectrum as the metric, or as a co-primary.
2. Alternatively, validate the continuous metric against an EMT that can realise T_di = 500/600 µs at SCR 5. The current EMT is hard-wired to 1.5 T_s.
3. Make the discrete comparison two-directional: sampled modes against exact roots and the reverse.
4. Re-issue every endpoint number with the model stated.

### N4-3 — MAJOR — The CMA comparison mixes infeasible runs into the hold-out statistic, and the post-hoc "basin, not SSDC" interpretation needs an oracle

**Evidence.**
- The reported CMA HL (+0.001, CI [−0.067, +0.116]) treats the 2 infeasible A runs and the 3 infeasible B runs as data points of −1, or 0.065 for the infeasible B s4005 with best_obj −4.16. Restricted to feasible runs, the continuous-model CMA HL is **+0.089 [−0.009, +0.129]**, p = 0.23 (`r1_output.txt`). That is above the 0.05 threshold and is not visible in any document.
- The post-hoc NM designs that "match" B's hold-out damping (0.254 and 0.257) have training J of 0.407 and 0.405. The SF arms' training-selected winners have 0.519 (DE) and 0.521 (CMA). Under the pre-registered training-only selection rule, an SSDC-free search would never select that basin. It was reached only by starting from B's solution.
- The K → 0 ablation shows the SSDC adds +0.31 to training J in that basin (0.238 → 0.547). So the SSDC is what made the basin win under training selection.

The text "an SSDC-free controller started in the same basin matches…" is accurate but omits this. Under the sampled model (N4-2) the basin is no better anyway (0.137 and 0.169 against 0.153), which makes the point moot for the verdict but not for the text.

**Check:** `r1_primary.py`:
```
CMA n 10 10 HL 0.001207 CI [-0.066908 0.116061] P1 0.128718
CMA feasible-only n 8 7 HL 0.0889 CI [-0.0094 0.1287] p 0.2319
```
**Required action.**
- Report the feasible-only statistic next to the all-runs one.
- State that the SSDC-free basin was found only by seeding from B, or test this with unaided SF restarts.
- Present the basin story as model-dependent (N4-2).

### N4-4 — MAJOR — The convergence gate is unmet for the arm the verdict uses and favours A; the CMA gate is met only by counting infeasible runs

**Evidence** (`N1_Convergence.csv`):
- **DE:** 2/10 runs plateaued for A and for B, 0/10 for C and D. The mean gain over the last 25 % of the budget is 0.013 (A), 0.033 (B), 0.044 (C) and 0.058 (D). B is measurably less converged than A, and its training HL is −0.021 against A. The unconverged comparison is therefore biased against the arm with 3 extra parameters.
- **CMA A:** n_plateaued = 10/10 includes the 2 runs that ended infeasible at −21.0.
- The verdict rule is applied anyway (candidate "C"), while `convergence_gate_both = false`.

**Required action.**
- Label the verdict "C (unconverged DE)".
- Either extend the DE budget until the gate is met for A and B, or redefine the gate to exclude infeasible runs and report it for CMA again.

### N4-5 — MAJOR — The N2 mechanism text contradicts the CSV, and the LCL ill-posedness is an artefact of the R_v commissioning convention

**Evidence.**
- `N2_Controller_Ranking_Analysis.md` §2 says "the N1 A/B/C designs have ρ ≈ 1.02 there [C/LCL] … ill-posed on every C/LCL plant". `N2_Model_Fidelity_Results.csv` shows ρ = 0.9075–0.9102 on **C01/C02/C05**, which is well-posed at nominal gains (162/192 hold-out cases well-posed). Only the LCL plants give 1.019–1.023. `N2_Filter_Model_Derivation.md` §6 itself quotes 0.90779 for the C plant.
- The N2.4 table says "ill-posed … with any capacitor in most". On C plants only the designs with ρ_stiff > 1 are ill-posed: 7/39 at the time of the audit and 15/62 over all runs.
- On LCL, `CutN2` scales K_pi and K_ii by X1/X_f but keeps R_v in absolute pu. |D11| depends on R_v/X_ctrl, which gives 1.019 against 0.908. With R_v scaled by the same factor, ρ returns to 0.908 and well-posedness to 162/192. The plant is still unstable in 174/192 cases, so "every design fails" survives through mechanism (b). The attribution "on the LCL plants mechanism (a)" does not survive.

**Check** (`r4_lcl_rv_scaling.py`):
```
N1_A_SF_ALL_DE_s3005 LCL_p, as implemented (R_v absolute): well-posed 30, stable 0, nominal-case rho 1.0190
N1_A_SF_ALL_DE_s3005 LCL_p, R_v scaled by X1/X_f:           well-posed 162, stable 18, nominal-case rho 0.9078
```
Closed form by hand gives (−1.0 − 0.490 + j0.10)/0.10 × T_pω_b = 1.019 and (−1.5 − 0.490 + j0.15)/0.15 × T_pω_b = 0.908, with T_pω_b = 0.0682.

**Required action.**
- Correct the ρ statements for the C plants.
- Declare the R_v convention as an assumption and report both conventions.
- Restate contribution (iii) to say "unstable" rather than "ill-posed" for the N1 winners on C plants.

### N4-6 — MAJOR — Post-hoc analyses are missing from the change log and documents (protocol `post_hoc_policy` violated)

**Evidence.**
- `results/N/N2probe_*` was run at 10-12 23:02 (Bangkok mtime) and is mentioned in no document or change-log entry (`r8_output.txt`: "N2probe mentioned in docs: False"). It evaluated three designs under N2: B CMA s4001 with and without K, and D s3004 "lowFF". These low-feed-forward designs are far more capacitor-tolerant (C05 81/192 stable, LCL_p 85–93/192, against 18 and 0 for the reported winners), and K versus K = 0 makes no difference. The change-log entry at 01:30 quotes this probe's K → 0 ablation numbers without naming the run.
- The N3 supplementary SSDC-effect EMT (`N3ssdc_*`, 10-12 21:27–21:51) is labelled "not pre-declared" in `N3_EMT_Validation.md` but has no change-log entry ("N3ssdc in change log: False").
- `N2partial_*` and `N2test_*` are likewise unlisted.

**Required action.**
- Add dated change-log entries for N2probe, N3ssdc, N2partial and N2test.
- Report N2probe in `N2_Controller_Ranking_Analysis.md`. It directly qualifies "no design survives" and is relevant to N2b.

### N4-7 — MAJOR — The EMT validates only modes that never set the objective, and the "12/12" count uses a comparator written after the run

**Evidence.**
- The N3 EMT has a fixed T_di = 1.5 T_s = 300 µs and runs only SCR 1.25 and 3. The endpoint case (SCR 5, 600 µs) and its about 2.4 kHz mode are never simulated. The verified 7–10 Hz modes (ζ 0.6–0.8) are never the limiting mode of any objective or endpoint.
- In `N3_EMT_cases.csv` the coded flag `class_pass` is **False** for L4 for both designs (EMT "lost", linear "stable"). The document reports "pass (both lose)" by comparing with `N3_dq_largesignal.py`. That script was created at 21:26 and its output written at 21:27, both after `N3_EMT_cases.csv` (21:24). The declaration text in `N3_run.py` does mention the dq model "where available" for peaks, but the classification code compares with the linear model.
- The L4 transient peaks differ by 0.58 pu (EMT 2.245/2.261 against dq 1.669/1.671; tolerance 0.10). This is not reported. The statement "large-signal peaks agree within 0.04 pu" holds for L3 only.

**Check:** `r8_output.txt`:
```
EMT coded flags: L4 'lost' class_pass=False (A, B);  peak_dP 2.245 / 2.261
dq large-signal: L4 alive False, dq_peak_dP 1.669 / 1.671
N3_EMT_cases.csv 10-12 21:24:14;  src/N3_dq_largesignal.py 10-12 21:26:04;  N3_dq_largesignal.csv 10-12 21:27:34
```
**Required action.**
- Report the classification as 10/12 by the coded criterion, plus 2/2 against the dq model, with the comparator's timing disclosed.
- Report the L4 peak disagreement.
- Change "Gate N3.2 MET" to "met for the 7–10 Hz PLL mode at T_di = 300 µs; the endpoint-defining case and mode are unvalidated".
- An EMT with configurable delay (3 samples) at SCR 5 is required before any endpoint value is published.

### N4-8 — MAJOR — Nonlinear robustness failures of both winners are reported as passes

**Evidence.**
- Both training-selected winners lose the operating point for a 0.3 pu, 150 ms sag at SCR 1.25. The EMT voltage limit is active 39 % of the time, P_end is −0.37, and the dq model diverges at 1.056/1.057 s.
- Both become unstable under instantaneous PCC sampling, with the voltage limit active 44 % of the time.
- The hold-out operating points include a steady-state PCC voltage down to 0.72 pu on the L plant (`hold_V_range 0.720-1.050`).

Together with N2 (unstable with ≥ 1 % PCC capacitance), the "robust" designs fail common practical conditions such as fault ride-through, measurement implementation and plant structure. None of these is in the N2.4 feasibility table as a failure.

**Required action.** List the sag and sampling failures as practical-feasibility failures. No paper may describe the designs as robust without these qualifiers.

### N4-9 — MAJOR — The Burgos-Mellado delay "explanation" is one-parameter fitting of a marginal eigenvalue, and it degrades the published table it should preserve

**Evidence.**
- At T = 0 the 72.136 Hz row already has max Re = −8.48 s⁻¹ (ζ 0.020). At 50 µs it is −3.42 and at 100 µs +1.67. The "exact match" is a sign change of a nearly marginal root, and any delay of roughly 85–140 µs would produce it.
- With T = 100 µs, the 15 T1 values (the paper's own delay-free model outputs) still pass the ±1.5 A gate. The errors on the 5 non-saturated values worsen, however, from +0.01…+0.08 A (Phase M, T = 0) to **−0.50…−0.66 A**, systematically low.
- The SCR-1.45 statement is matched by no delay.
- "Explained by one missing parameter (delay)" is therefore a post-hoc fit that conflicts with the more numerous published values.

**Check** (`r3_burgos_T1_with_delay.py 100`):
```
T=100us SCR 1.8577 BW 51.514: published 15.7 A, model 15.08 A ... SCR 1.4463 BW 51.514: published 8.7 A, model 8.12 A
T=100us: T1 15/15 within the Phase-M gate; errors on the 5 non-saturated values: [-0.62, -0.5, -0.66, -0.58, -0.58]
```
The T = 0 reference is `results/M/M5B_burgos_results.csv`: 15.777, 17.569, 11.81, 13.219 and 8.757 A.

**Required action.**
- Present the delay sweep as sensitivity only.
- Drop "explained", and report the T1 degradation.
- Verify the claimed internal inconsistency of the source (Table 6 against the text) against the publisher PDF before attributing an error to the authors.

### N4-10 — MAJOR — The novelty claims overreach: (ii) is an internal bug fix, (i) partly rests on a continuous-model artefact, and no systematic search was done

**Evidence.**
- Candidate contribution (ii), "a complete exact-delay spectrum … reverses the conclusions of a previous optimisation", refers to the project's own Phase-M objective with its 400 Hz window. `N3_Novelty_Assessment.md` §2 itself says such corrections are not findings.
- Contribution (i)'s "neutral root chain near the Nyquist frequency" is not reproduced as a low-damped mode by the sampled-data model at the endpoint case (N4-2).
- What remains, ρ(D11) < 1 as a well-posedness condition, is in discrete time the standard stability condition of an algebraic feed-through loop across a z^−n delay (roots z^n = D11). It is likely known in digital-control and neutral-system practice.
- The literature matrix is a targeted sample. The systematic search is "required … not completed".

**Required action.**
- Remove (ii) as a contribution.
- Reformulate (i) in sampled-data terms.
- Complete and document a systematic search (database, query strings, counts) before any novelty claim.

### N4-11 — MINOR — The return-difference statement is mathematically wrong

`N1_Well_Posedness_Audit.md` §1 and the protocol state that min over |z| = 1 of σ_min(I − z D11) "equals 1 − |D11|", and "σ_min > 0 ⇔ ρ(D11) < 1". For a scalar d the minimum over |z| = 1 of |1 − z d| is |1 − |d||, which is also positive for |d| > 1. The authors' own CSV shows this (`N0_wellposedness_reproduction.csv`): M2_SF_ALL at SCR 5 has ρ = 1.149 and σ_min = 0.149, and at SCR 10 it has ρ = 1.934 and σ_min = 0.934. The correct criterion is that I − z D11 is nonsingular for all |z| ≤ 1. The code uses the signed value 1 − ρ and is correct. **Action:** fix the text and the protocol commentary.

### N4-12 — MINOR — Stale or incorrect numbers in documents

- **Well-posedness audit and N2.4:** "7 of 39 winners ill-posed at the stiff limit; max ρ 0.371". Over all 62 runs (`N1_All_Runs.csv`) the figures are 15/62, and max ρ_sup among feasible winners is 0.386 (`r8_output.txt`).
- **Literature:** "59 entries (48 + 11), each verified". The CSV has 61 entries (48 + 13), one of them "PARTIALLY VERIFIED".
- **Discrete verification:** "within 0.006–0.05 where set by that mode" holds only for Phase-M designs at 450 µs (see N4-2).
- **N2 CSV:** step-response metrics are recorded for unstable plants (iq_rise 0.0, settle 1.0 ms on LCL), which is meaningless.
- **LCL predictor:** uses R_f instead of R_1. This is negligible.

**Action:** regenerate the tables from the final files.

### N4-13 — MINOR — Time stamps in the change log do not match the file evidence, and analysis code has no freeze hash

- `N0_Frozen_Protocol.json` and `src/N1_objective.py` have mtime 10-11 20:14:50 (Bangkok). The first optimisation runs started at 20:14:52 (end time minus wall time: s3001 ended 20:39:30 after 1476 s).
- The change log says "frozen 20:35, plan launched 20:35", and describes pilot iterations "20:05–20:35" that overlap running optimisations.
- `src/N0_pilot.py` (20:17) and `src/N1_analyze.py` (20:41, two minutes after the first result) were modified after launch. Only the objective has a frozen copy, which I confirmed byte-identical with `diff`.
- `N3_declaration.json` "declared: 2026-10-12 14:20" is the run time in UTC, not the declaration time. Its content is supported by `src/N3_run.py` (mtime 10-11 21:21, before any N1 winner existed).
- Precedence otherwise holds:
  - NM post hoc: declared 01:30, `N1_nm.py` 01:23, runs 02:07 and 02:13;
  - N2b: declared 00:55, after N2partial results at 00:55:13;
  - N1 band analysis: declared 10-11 23:45, results 10-13 02:16, but code last modified 02:13, after all results.

**Action:**
- Correct the log times.
- Publish SHA-256 values of the analysis scripts at freeze (or state that none exist).
- Rename "declared" to "run_time_utc".

### N4-14 — MINOR — The threshold and operating points are weakly grounded

The 0.05 ζ threshold is inherited from Phase K and is acknowledged as non-physical. The hold-out contains steady-state PCC voltages of 0.72 pu. Both choices affect how "robust" is interpreted. **Action:** state them as limitations in any manuscript.

## 3. Recompute of the primary endpoint (requested check)

`review_scratch/r1_primary.py` is an independent implementation reading `results/N/runs/N1_*_DE_*.json`. It uses HL as the median of pairwise differences B − A and a percentile bootstrap with 10 000 resamples within each arm, `default_rng(0)`.

| quantity | recomputed | `N1_primary_endpoint.json` |
|---|---|---|
| HL (B − A), DE 10 vs 10 | +0.000338 | +0.000338012 |
| 95 % CI | [−0.006159, +0.028648] | [−0.006159259, +0.028647788] |
| P1 (training-selected) | −0.000814 | −0.000814384 |
| MWU p | 0.9097 | 0.9097 (secondary CSV) |
| CMA HL / CI / P1 | +0.001207 / [−0.066908, +0.116061] / +0.128718 | identical |

The CI is stable across bootstrap seeds 1–3 (upper bound 0.028–0.035). Leaving out one B seed moves the HL within [−0.0008, +0.0020]. The arithmetic is correct. Its meaning is limited by N4-1, N4-2 and N4-3.

## 4. Spot-check of document numbers against the raw files (36 numbers)

Agree (28): P1, HL, CI; CMA HL, CI, P1; K median 0.05 and 5/10 (DE B); K median 0.27 and 2/10 (CMA B); plateau counts 2/2/0/0; top-3 spreads 0.004/0.009/0.010/0.054; hold-out ranges for A/B/C/D DE; infeasible fraction 30–55 %; N1_verify 568/4/0, 1152/0, 37/62, 6 modes with 0.13/17 %; design-space fractions 3.7 %/56 %/4.7 %; NM post-hoc 0.254/0.257 and training 0.407/0.405; EMT mode 9.60/0.624 against 9.31/0.633; N3ssdc ζ 0.534→0.371 (EMT) and 0.564→0.393 (linear); N2 hold-out stable counts for all 8 designs × 10 models; Burgos table rows; 37/60 runs complete before suspension; frozen-copy identity; protocol SHA-256.

Disagree or stale (8): N2 ρ on C plants (1.02 against 0.908); stiff-limit count (7/39 against 15/62); max ρ (0.371 against 0.386); literature count (59 against 61); "each verified" (one PARTIALLY); EMT "12/12" (coded 10/12); "near-Nyquist damping is the same" (not at 600 µs); CMA "HL +0.001" (feasible-only +0.089 not reported).

## 5. Recommendation

**SSDC verdict: C — not supported (confirmed, on a different basis from the one in the documents).** The pre-registered primary endpoint cannot detect an SSDC effect (N4-1), so its "C" carries no information about the SSDC. Verdict C is still the right call, for four reasons:

1. Wherever K > 0 was ablated (CMA s4001; the N3ssdc designs), the hold-out damping does not depend on K.
2. K collapses to ≈ 0 in 5/10 DE winners, and the DE training-selected B winner has K = 0.
3. In the band the SSDC targets (below 400 Hz, post hoc) B is not better (DE HL −0.030), and with CMA it is worse.
4. Re-scored with the sampled-data model, B is not better under either optimiser (HL −0.006 DE, −0.009 CMA feasible-only; N4-2).

This is absence of evidence for a robust benefit at this plant, architecture and robustness set. It is not evidence that the SSDC is ineffective. The SSDC does damp its target 10–15 Hz mode (+0.03 to +0.17, EMT-confirmed).

**Publication decision: 2 — reframe as a validated methodological study, but not yet ready. If N4-2 cannot be resolved, the decision becomes 3 (stop or redirect).** In its current state the methodological core is not validated:

- The corrected objective disagrees with the sampled-data model in the band that decides every endpoint, and excludes an aliased Nyquist mode (N4-2).
- The novelty of the feed-through condition is unestablished (N4-10).
- The designs fail capacitor, sag and sampling conditions (N4-5, N4-8).

A methodological paper becomes defensible only after five conditions are met:

- (a) the metric is moved to a sampled-data (lifted) spectrum, or an EMT with configurable delay confirms the continuous metric at SCR 5 / 500–600 µs;
- (b) the statistics are re-issued with feasible-only CMA results and the convergence caveat;
- (c) the systematic literature search is done;
- (d) the N4-5 to N4-9 text corrections are made and all post-hoc runs are logged;
- (e) the paper frames its result as "how a Padé-window objective misranks designs, and what a complete sampled spectrum plus a well-posedness condition changes", not as an SSDC design result.

If (a) shows that the endpoint-defining modes are artefacts in both directions, the remaining contribution is too thin for IEEE Access, and the recommendation is 3.

---

# Second pass (after N2b, N3_delay_check and the authors' responses)

Scope: N2b results (`runs/N2b_*.json`, `holdout/N2b_*_holdout.csv`, `N2_Controller_Ranking_Analysis.md` §4); `src/N3_delay_check.py` / `results/N/N3_delay_check.csv` and `N1_Corrected_Objective.md` §6 / `N3_EMT_Validation.md` §5b; `N4_Issue_Response_Matrix.md`; edited N1/N2/N3 documents; `N_FINAL_DECISION.md`; `N_IEEE_Access_Readiness.md`. New review scripts: `review_scratch/r9_n2b.py`, `r10_emt_nyquist_robustness.py` (ripple-free EMT twin re-run with the authors' `extra_delay`, about 2 CPU-min), `r11_models_at_emt_delays.py`. Each has a matching `_output.txt`. The first pass above is unchanged except for the correction in S2-1.

## A. Summary

| item | verdict |
|---|---|
| N2b numbers vs raw files | **reproduce**: training J, stable counts, K values, training HL −0.0063 [−0.031, +0.0034], stable-count HL 0 [−15, +1] |
| N2b interpretation and fairness | **concern**: optimum on the lower f_c bound; 12/24 validation cases unstable in every design (unreported); declared statistic degenerate and silently replaced; limiting mode outside the SSDC's band (S2-3) |
| N3_delay_check: "the near-Nyquist mode is physical" | **supported at SCR 5**. My refits give ζ 0.071–0.099 at 500 µs across 9 order/window combinations |
| "less damped than both models" | **true only at SCR 5**. At SCR 1.25 the EMT is *more* damped (0.48–0.51 vs 0.36–0.38) (S2-2) |
| folding argument | **not correct as stated**. A 2850 Hz root folds to 2150 Hz, not 2500 Hz. The script pairs the folded frequency with the unfolded ζ, and "fold the continuous roots" is not a valid remedy (S2-2) |
| completeness of the arbitration | **fails**. Only components above 1 kHz were extracted. The EMT's least-damped mode at 700 µs (A/B DE: about 428 Hz, ζ 0.056–0.059) and the low-feed-forward B CMA designs' modes were never reported. Those modes reverse the "CMA advantage disappears" conclusion (S2-1) |
| response matrix | 9 of 14 responses resolve their issue. N4-2, N4-3, N4-7 and N4-13 are partly misstated, and N4-14 remains open as inherent (section C) |
| verdict C / decision 2-conditional | **still agree**, with the evidence for C restated (section D) |

## B. Remaining and new issues

### S2-1 — MAJOR (new; corrects my first-pass N4-2 consequence) — The EMT arbitration was filtered to >1 kHz. The full EMT spectrum restores the CMA B advantage that the sampled model removed.

`N3_delay_check.py` keeps only matrix-pencil components above 1 kHz. I re-ran the same ripple-free twin (same code, `extra_delay` 1 and 2, SCR 5, +2° phase jump) and refitted with orders 8/12/16 over windows of 20/30/40 ms (`r10_output.txt`):

| design | EMT, 500 µs: least-damped mode | EMT, 700 µs: least-damped mode |
|---|---|---|
| A DE s3005 | 2500 Hz, ζ 0.073–0.099 (also 605 Hz, 0.22) | **428 Hz, ζ 0.058** (near-Nyquist mode 1838 Hz, 0.081–0.094) |
| B DE s3007 | 2500 Hz, ζ 0.071–0.098 | **429 Hz, ζ 0.056** |
| B CMA s4009 (training-selected, low feed-forward) | 368–376 Hz, ζ 0.47–0.50; no >1 kHz component | 328 Hz, ζ 0.164 |
| B CMA s4001 | 400 Hz, ζ 0.42–0.44 | 341 Hz, ζ 0.127 |

The SCR-5 EMT therefore ranks the training-selected CMA B design well above A at both delays: about 0.47 vs 0.07–0.10, and 0.16 vs 0.06. That is the same direction as the frozen continuous metric (0.261 vs 0.132) and the opposite of the sampled-data rescoring (0.169 vs 0.152).

The sampled model under-damps this basin's 300–400 Hz mode (`r11_output.txt`: B CMA s4009 at 500 µs, sampled 337 Hz ζ 0.29; continuous 351 Hz ζ 0.46; EMT 0.47–0.50). At 700 µs the A/B DE 428 Hz mode is predicted by neither model: continuous 419 Hz ζ 0.126, sampled 372 Hz ζ 0.046. Neither linear model is a reliable stand-in for the EMT above about 300 Hz at long delays, and neither is uniformly better.

**Consequences.**
- `N_FINAL_DECISION.md` §2 item 4 ("… and disappears under sampled-data scoring") and `N1_Corrected_Objective.md` §6 ("with the EMT's lower damping it would not change either, because the mode is the same for A and B") are wrong for the CMA comparison. They hold only for DE A vs DE B.
- My first-pass statement in N4-2 that sampled rescoring "removes the only result in which B beat A" is withdrawn. It was true of the sampled model, which the EMT does not support for this basin.

**Why C still holds.** The advantage belongs to the low-feed-forward, short-horizon basin (g ≈ 0.001, T_p ≈ 50 µs), not to the SSDC:
- K → 0 leaves the hold-out unchanged (0.2481 → 0.2480);
- SF designs started in the basin reach the same hold-out damping.

What the SSDC does is lift the basin's *training* objective (0.238 → 0.547), so that B's training-only selection lands there while A's does not. This points to a mismatch between the training envelope (T_di ≤ 450 µs) and the hold-out delays, not to an SSDC damping benefit.

**Action.**
- Rewrite item 4 and §6 accordingly.
- Extract all EMT components, not only those above 1 kHz.
- Report the 428 Hz / 700 µs mode.
- Add "training envelope does not cover the hold-out delays" to the open items.

### S2-2 — MAJOR — The folding argument and the "less damped than both models" generalisation are wrong as stated

- **Frequency.** The EMT component at 500 µs sits exactly at 2500 Hz, a sample-alternating mode (negative real z). The continuous root at 2850 Hz aliases to 5000 − 2850 = 2150 Hz. It "explains" the EMT only through the 15 % frequency tolerance (14 % off).
- **Damping.** `N3_delay_check.py` stores `cont_zeta = −Re s/|s|` computed at the *unfolded* |s| (2850 Hz) next to the folded frequency. Recomputed at the folded frequency it is ζ ≈ 0.139 × 2850/2150 ≈ 0.185. That gives Δζ against the two EMT components of 0.098 and 0.111, so the declared 0.10 rule passes one row and fails the other.
- **Remedy.** "Score the sampled-data spectrum (or fold the continuous roots)" is therefore not a valid remedy: folding does not reproduce either the frequency or the damping. The sampled converter's mode is a root of the discrete loop, not an image of a continuous root.
- **Generalisation.** "Less damped than both linear models" and "sampled model over-estimates damping by ≈ 0.06" hold at SCR 5 only. At SCR 1.25 / 500 µs (the authors' own CSV rows) the EMT gives ζ 0.48–0.51 at 2500 Hz, against continuous 0.36 and sampled 0.38 at 1.8 kHz (28 % off in frequency).
- **Mechanism.** The attribution of the gap to the averaged PCC-measurement lag is plausible but untested.

**Action.**
- Drop the folding remedy.
- State the SCR dependence.
- Note that the 600 µs endpoint case is still unsimulated. 600 µs = 3 T_s; it is non-integer only relative to the EMT's 1.5 T_s base, so the response "600 µs is not an integer-sample delay at 5 kHz" is a misstatement. A half-sample shift of the PWM update would realise it.

### S2-3 — MAJOR — N2b: the numbers reproduce, but the interpretation overreaches and the endpoint was substituted

Evidence from `r9_output.txt`:
1. **Bounds.** f_c sits on its EXP lower bound (100 Hz) in 7 of the 8 runs with J > 0, and f_z and/or R_v are at bounds in most. "The best achievable worst-case damping on the capacitor plant is ζ ≈ 0.03" is a property of the bounded design space, not of the plant.
2. **Validation.** Every N2b design, including all eight with J > 0, is unstable in **12 of the 24 validation cases** (all at T_di = 550 µs). This is not reported.
3. **Hold-out damping.** Stable hold-out ζ_min is 0.0008–0.0068, not "0.002–0.005". All ten designs have hold-out min ζ = −1.
4. **Undeclared endpoint swap.** The declared statistics were "the same as N1", i.e. HL of hold-out min ζ. That statistic is degenerate here (all −1), and the document instead uses "number of stable hold-out conditions" without saying it is a substitute endpoint.
5. **SSDC insensitivity.** The training worst case of every design is the C05 filter/grid mode at 990–1090 Hz (`f_worst_Hz`), far outside the band an i_d-modulating SSDC with an 80 Hz-limited lead-lag can act on. As in N4-1, the comparison cannot detect an SSDC effect. `N_FINAL_DECISION.md` §2 item 5 ("identical with and without SSDC") is therefore not evidence about the SSDC.
6. **Labels and convergence.**
   - The two "infeasible (−1)" runs have violation 0. They are feasible designs with an unstable training case.
   - B s5002 and s5003 were still improving (gain in the last 25 % of the budget 1.00 and 0.85: they first became stable late).
   - There are 5 seeds per arm.

Declaration precedence is fine: declared 00:55 10-12; `N2b_run.py` 01:03; first result 10-13 02:52.

**Action.**
- Report validation and bound hits.
- Label the stable-count endpoint as post hoc.
- Remove N2b from the evidence for C, or restate it as "on C05 no architecture in this design space reaches usable damping".

### S2-4 — MINOR — Misstatements in the responses and stale text

- **N4-12.** "max ρ 0.562 over all records" comes from the infeasible s4005. The maximum over feasible winners is 0.386, and 0.286 over the six training-selected winners. Acceptable as worded, but the feasible maximum should be given.
- **N4-13.** The explanation "UTC→local conversion error" cannot account for a 21-minute gap (20:35 vs 20:14:50) or a 1-hour gap (04:10 vs 03:10). A 7-hour error would be expected. The change-log file was last modified at 03:25:54 yet contains entries timed 03:30, so log times are not wall-clock times.
  - For the 03:10 declaration, precedence rests on file times: review received 03:07:22, `N3_emt.py` 03:08:40, `N3_delay_check.py` 03:09:06, result 03:14:58. That is plausible.
- **N4-2.** "Reproduced exactly" by `src/N1_sampled_rescore.py`: that script is my r7 with comments changed. It is a re-execution, not an independent reproduction.
- **Stale or over-general statements:**
  - `N3_EMT_Validation.md` gate line still says "the near-Nyquist mode's damping is not resolvable in the EMT and is verified only by the sampled-data model", which §5b contradicts.
  - "Large-signal peaks agree within 0.04 pu" holds for L3 only.
  - `N_FINAL_DECISION.md` (e) states "classification 12/12" without the comparator caveat, and "the near-Nyquist mode … is less damped than both linear models" without the SCR-5 restriction.

## C. Response matrix check

| id | response resolves the issue? | remark |
|---|---|---|
| N4-1 | **yes** (re-worded) | §2 of the final decision still lists items 4 and 5 as evidence, and both fail (S2-1, S2-3) |
| N4-2 | **partly** | accepted and carried to U-N-1, correctly; the arbitration is incomplete and its folding claim is wrong (S2-1, S2-2) |
| N4-3 | **yes** in `N1_Fair_Optimization.md` | `N_FINAL_DECISION.md` §2 item 4 still uses the oracle-dependent "SF controllers also reach" phrasing |
| N4-4 | yes | |
| N4-5 | yes | C ρ = 0.908 and the R_v interface effect are now stated |
| N4-6 | yes | N2probe and the others are logged and reported |
| N4-7 | **partly** | L4 is now honest; "600 µs not an integer-sample delay" is a misstatement; the endpoint case is still unsimulated |
| N4-8 | yes | |
| N4-9 | yes | explanation retracted |
| N4-10 | yes (kept open) | |
| N4-11 | yes | correctly restated (closed unit disc) |
| N4-12 | yes | minor: give the feasible maximum ρ (S2-4) |
| N4-13 | disclosure yes, explanation **no** | S2-4 |
| N4-14 | open (inherent) | |

## D. Verdict and decision

**SSDC verdict C — still agree.** The basis is now narrower and should be stated as follows:
- every comparison where the SSDC can act shows no benefit: the K → 0 ablations, the target band below 400 Hz, and K collapse in 5/10 DE winners;
- the one robust hold-out advantage of B (CMA, SCR 5, confirmed by the EMT in S2-1) is caused by a feed-forward/predictor basin that is SSDC-independent in the hold-out;
- the SSDC acts as designed on its 10–15 Hz target mode.

Neither the pre-registered endpoint (N4-1) nor N2b (S2-3) can carry the verdict. The sampled rescoring is no longer evidence for C either, because the EMT contradicts it for the decisive basin (S2-1).

**Publication decision 2-conditional — still agree, with three additions.**
1. U-N-1 must use a model validated against the EMT over the full spectrum. Neither the continuous nor the ZOH sampled model qualifies; the measurement averaging must be included and EMT-checked at 500/600/700 µs and SCR 1.25–5.
2. The training envelope must cover the hold-out delays, or the training/hold-out mismatch must be made an explicit study variable. S2-1 shows that this mismatch, not the SSDC, decides the CMA result.
3. N2b must be re-posed with f_c bounds that do not bind, and with active damping (U-N-4), before any capacitor-plant claim.

If (1) cannot be achieved, the recommendation becomes 3.

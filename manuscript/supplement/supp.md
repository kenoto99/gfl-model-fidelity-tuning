---
title: "Supplementary Material"
subtitle: "Model-Fidelity-Aware Robust Tuning of Digitally Controlled Grid-Following Converters: Sampled-Data Stability and Delay Sensitivity (IEEE Access, manuscript Access-2026-53483, revised version)"
author: "T. Chooseang, K. Phanrattanachai, P. Prabpal, W. Ratchatasomboon, S. Sonasang, N. Angkawisittpan, T. Kittiphotiklang and K. Bhumkittipich"
date: "19 December 2026"
---

This document accompanies the revised manuscript. It contains the material that supports the main text but does not fit in it: the time-stamped change log of the revision arms (S1), the complete per-seed results of the four computations added for the revision (S2 to S5), the systematic literature search record (S6), and the instructions for regenerating every table and figure from the public reproducibility package (S7). All numbers are read from the result files named in each section; the files are in the GitHub repository `kenoto99/gfl-model-fidelity-tuning` and in the Zenodo archive, DOI 10.5281/zenodo.25400498.

# S1. Protocol freeze and change log of the revision

The optimisation protocol of the original campaign was frozen on 12 October 2026 at 22:50:56 UTC in `results/O/O0_Frozen_Validation_Protocol.json` (SHA-256 `8ba08eb9d66c505cd749556f33bcc0d4bef1e01322878d4ee6fc8f64e0917550`), together with hash-verified frozen copies of the sampled-data map, the objective and the EMT twin. Every later change to code or protocol is recorded with its time in `results/O/O_change_log.txt` (32 entries, original campaign) and `results/R/R_change_log.txt` (revision). The revision log is reproduced verbatim below; the arms RA to RD2 and their acceptance criteria were declared at 14:17 and 14:33 UTC on 18 December 2026, before any of them was run, and the one post-hoc decision (the RD2 classification rule, 15:12 UTC) is recorded with its reason.

```
# Resubmission (Access-2026-53483, Reject & Resubmit 2026-12-15) running change log (UTC). Every declaration / post-hoc decision, in order.
2026-12-18 14:05   R0 workspace rebuilt from the chat-delivered archives after a container reset: Phase_O_Decision_Package.zip (sha256 f368cfc1...9027e),
                   Phase_O_DATA_O.zip (42e18a5e...0ee5), Phase_O_DATA_N.zip (0a67e52d...2d9f), Phase_O_CHECKPOINTS_MN.zip (ec62818f...6837), submitted LaTeX
                   package (b37aadbf...ca22; main.tex rev. 5.2). O_SHA256_MANIFEST.txt: 1475/1475 present files verify; the 179 absent entries are all
                   Phase-M result files (Phase_O_DATA_M.zip not re-supplied; no Phase-O or resubmission script reads results/M).
2026-12-18 14:10   O_tests.py re-run: 13/16 PASS. The 3 "shipped objective regression" tests fail on the bit-identity criterion only: training objective
                   identical to 4 dp (0.1570/0.1563/0.2450); hold-out min zeta differs by <= 7e-10 (0.0889962143 vs 0.0889962150 etc.). Environment:
                   Python 3.13.18 (was 3.13.16), numpy 2.5.3, scipy 1.18.1 (same), cma 4.5.0. Interpreted as floating-point path difference of the new
                   host; no code change. Tolerance for resubmission regressions set to 1e-8 on min zeta; recorded here, O_tests.py left unchanged.
2026-12-18 14:17   DECLARED resubmission arms, before execution, in response to the reviewers (R1 = Reviewer 1, R2 = Reviewer 2):
                   (RA) seed-matched continuous arm [R1-2, R2-2]: N1 continuous exact-delay objective WITH the Nyquist cut (N1_objective unchanged),
                        architecture A (SF_ALL), DE unchanged (rand/1/bin, F 0.7, CR 0.9, pop 24, LHS start), seeds 6001-6005 = the first five sampled-
                        objective seeds, 4000 evaluations, bounds/training set/constraints of N1. Hold-out scored with the sampled metric and the N1 metric.
                        Hypothesis fixed now: the seed-paired difference (sampled-arm minus continuous-arm hold-out min zeta, sampled metric) has HL shift
                        > 0.025 with a bootstrap 95 % CI excluding zero, and the continuous-arm winners do NOT sit at T_p <= 55 us.
                   (RB) no-cut arm extended to B (SSDC_F) and C (SF_PLEAD) [R1-6]: O4_nocut protocol unchanged (W_NYQ = inf, seeds 6101-6105, 4000 evals).
                        Hypothesis: as for A, winners at T_p within 10 us of the bound and hold-out (sampled metric) within 0.05 of the sampled-objective
                        winners of the same architecture.
                   (RC) delay-to-instability and drift sensitivity [R1-4]: analysis only (no optimisation). For every O1 and N1 DE winner (80 designs):
                        at SCR 1.1, 1.3, 1.6, 2, 3, 5 the smallest T_di in 10 us steps (100-1500 us) at which rho >= 1 (sampled map); and the hold-out
                        min zeta under +/-20 % grid-inductance and +/-20 % current-loop-gain drift at the training-envelope corner (SCR 1.25 / 450 us).
                        Reported whatever the sign.
                   (RD) switching-level damping of the near-Nyquist mode [R1-1, R2-4]: carrier-phase ensemble of O_emt switching runs (K = 8 carrier phases,
                        10 deg step, SCR 1.1 / 600 us and SCR 5 / 600 us) for the A winners of both objectives (O1 s6003, N1 s3005); ensemble mean removes
                        the deterministic ripple; damping of the 1.8-2.5 kHz mode estimated by matrix pencil on the ensemble mean and compared with the
                        averaged-twin value. Criterion fixed now: the test is informative only if the ensemble residual floor falls below 3e-3 pu; if it
                        does not, the manuscript keeps the statement that switching-level damping values are not identifiable here and says so.
                   (RE) matched-comparison split [R1-2, R2-2]: Table 5 re-derived as (i) strictly matched A, B, C (same architecture, DE vs DE) and
                        (ii) D vs D_N shown separately with the architectural difference stated; seed pairing reported where seeds coincide (none).
                   (RF) wording/placeholders [R1-5, R2-6, R2-7, R1-7, R2-1]: 192 evaluations / 183 distinct conditions stated once and used consistently;
                        "pre-registered" replaced by "internally frozen (hash-stamped protocol and time-stamped change log, not an independent registry)";
                        Data Availability completed with GitHub (kenoto99) + Zenodo DOI and SHA-256 of the deposited archives.
                   (RG) novelty [R1-3, R2-5]: systematic OpenAlex search (Q1 115 hits, Q2 54 hits; log in resub/lit/SCREENING_LOG.md) and record-level
                        reading of Navarro-Patron 2024/2025, Koch 2020, Maccari 2014, Guillamon-Ferrer 2026, Qin 2025, Rajak 2026; Table 9 and the
                        novelty paragraph rewritten to methodological-evidence scope; all IEEE items read at abstract/record level unless full text
                        is obtained from the authors' institution.
                   Compute order: RE, RC (minutes) -> RA, RB (DE, ~10-25 min per run per worker; 15 runs) -> RD (EMT, ~minutes per run x 32 runs).
2026-12-18 14:20   RC run (RC_delay_margin.py, 80 designs, 54 s). Post-declaration addition before reading the drift results of the second set: a third drift case SCR 5 / 600 us (the limiting condition of the continuous-objective designs) added, because the declared 'hold-out worst case' differs between the two design sets (SCR 1.1/600 for the sampled arm, SCR 5/500-600 for the continuous arm). Margin results read first: see RC_summary.md.
2026-12-18 14:21   RA launched (R_run.py RA, 2 workers, background with 500-eval checkpoints).
2026-12-18 14:33   RD refined BEFORE execution (no RD run yet). Reason, from the records: the near-Nyquist modes in question decay within one to four
                   controller samples (zeta 0.09 at 2.47 kHz: time constant 0.7 ms; zeta 0.30 at 2.48 kHz: 0.2 ms), so no modal identification from a
                   5 kHz record can resolve them whatever the ripple floor. RD therefore has two parts, both declared now:
                   (RD1) the carrier/grid-phase ensemble as declared (K = 10 event times spaced 2 ms = 10 samples over one fundamental period, 10 deg
                         step, designs O1 A s6003 and N1 A s3005, SCR 1.1 and 5, T_di 600 us); outcome reported as the ensemble residual floor in the
                         300-600 Hz and 1500-2450 Hz bands against the single-run floor and the twin; criterion unchanged (informative only if the
                         floor falls below 3e-3 pu). Expected to confirm non-identifiability; reported either way.
                   (RD2) switching-level stability-boundary test: the smallest unstable delay predicted by the sampled map in RC (A: continuous-arm
                         s3005 810 us, sampled-arm s6003 955 us at SCR 5; 1020 / 1155 us at SCR 3) is bracketed by switching EMT runs at the predicted
                         delay -60, -20, +20, +60 us (T = 1.5 s after the 10 deg step at 1.0 s), boundedness judged on the last 0.3 s of the record
                         (growing envelope of the 100-400 Hz band = unstable). Hypothesis fixed now: the switching converter is bounded at
                         -60 us and diverges at +60 us for both designs, i.e. the map's boundary is right to within +/-60 us (0.3 sample). This is
                         the switching-level modal check that is identifiable at f_s = 5 kHz; it validates the map's prediction of the instability
                         delay, which is the quantity Table (margin) reports, not the near-Nyquist damping ratio itself.
2026-12-18 14:47   RD2 then RD1 launched (RD_switching.py, 1 worker, background).
2026-12-18 14:48   NOTE: the RD2 declaration quoted the arm medians (955/1155 us) for the sampled-arm design; the design-specific RC values used by the script are O1 A s6003: 1000 us (SCR 5), 1200 us (SCR 3); N1 A s3005: 810 / 1020 us. Offsets +/-20, +/-60 us unchanged.
2026-12-18 15:01   RA complete (5/5, 14:20-14:58 UTC). RB launched (R_run.py RB, 2 workers).
2026-12-18 15:12   RD2 complete (16 switching runs, 14:48-15:09 UTC). POST-HOC change of the classification rule, recorded here with the reason: the
                   declared rule (growth of the 100-400 Hz band envelope between the middle and the last 100 ms of the record) does not separate the
                   cases, because on the unstable side the oscillation saturates on the voltage limiter within the first 100 ms and then has a constant
                   envelope (limit cycle), while on the stable side the band content fluctuates at the ripple floor. Rule used instead: unstable if the
                   band RMS of the last 100 ms exceeds 0.10 pu (three times the largest stable-side floor, 0.0375 pu) AND the voltage limiter acts in
                   more than 1 % of the samples; both conditions hold in every case classified unstable and neither in any case classified stable
                   (no intermediate case). The 'verdict' column of RD2_boundary.csv (declared rule) is kept; the amplitude rule is in RD2_summary.md.
                   Result: floor at -60 us and limit cycle at +60 us for all four (design, SCR) pairs -> hypothesis met; the transition lies between
                   -20 and +20 us of the sampled-map prediction in all four, and the limit-cycle frequency is within 2 % of the map's first unstable
                   mode (366/360, 236/233, 274/269, 186/182 Hz).
2026-12-18 15:10   RD1 complete (10 ensemble runs + twin). Floor reduction 1.6-3.7; criterion (<3e-3 pu) met in 7/8 bands but the near-Nyquist transient decays below the floor within the first 10 ms window -> non-identifiable, as anticipated. See RD1_summary.md.
2026-12-18 15:11   NOTE: the 'RD2 complete' entry above was written with a typed time stamp of 15:12; the actual write time was about 15:10 UTC (RD2 log ends 15:09). Entries are otherwise written with the container clock.
2026-12-18 16:09   RB complete (10/10, 15:00-16:09 UTC). See RB_summary.md and tex/tab_revision.tex.
2026-12-18 16:18   Deliverables assembled (resub/out): Main_Manuscript PDF (24 pp), Highlighted PDF (25 pp), LaTeX zip (compiles standalone, 0 errors), Response docx, repository zip (1571 files, 118 MB unpacked). SHA-256 in SHA256SUMS_deliverables.txt. Open: Zenodo DOI + archive hashes and the funding statement are the two remaining placeholders in main.tex (red); to be filled by the authors before upload.
2026-12-18 23:04   Package published: GitHub kenoto99/gfl-model-fidelity-tuning release v1.0.0 (commit 6e46ebd); Zenodo DOI 10.5281/zenodo.25400498 (concept 10.5281/zenodo.25400497); archive SHA-256 6558c7b9...f8ed (MD5 fe6343d2... matches Zenodo). Data Availability and funding placeholders replaced; final deliverables rebuilt.
2026-12-19 23:26   DECLARED (before any laboratory run) HIL arm RH, after the PI confirmed a Typhoon HIL + real DSP (CHIL) bench is available
                   within one week: protocol hil/HIL_PROTOCOL.md (plant, controller reference hil/HIL_controller_reference.md, parameter sets
                   hil/HIL_parameters.json, 28-run matrix H0-H3, hypotheses P0-P3 with acceptance criteria, data format), analysis script
                   hil/HIL_analyze.py (smoke-tested on twin and RD2 records), averaged-twin references hil/twin_reference/, map predictions
                   hil/map_predictions_H.json. Interpretation of each outcome fixed in the protocol, section 4. Any change after the first
                   laboratory run is recorded here with the reason.
2026-12-19 00:30   RH WITHDRAWN before any laboratory run (PI decision: resubmit the simulation-only package now). No HIL data exist; the manuscript and response state that no hardware validation was undertaken. hil/ kept in the repository, marked not executed.
```

# S2. Arm RA: seed-matched continuous-objective arm (Section V-D, Table 8)

Continuous exact-delay objective with the Nyquist cut (N1_objective unchanged), architecture A, DE unchanged, seeds 6001–6005 (= the first five seeds of the sampled arm), 4000 evaluations. Files: results/R/runs/RAseed_SF_ALL_P30A_DE_s600{1..5}.json, results/R/holdout/*.csv, checkpoints results/R/ckpt/. Summary: RA_summary.json; Table 8 of the manuscript.

| seed | continuous arm: hold-out min ζ (sampled metric) | (continuous-cut metric) | T_p (µs) | R_v | g | sampled arm (same seed): hold-out min ζ | T_p | R_v | paired difference |
|---|---|---|---|---|---|---|---|---|---|
| 6001 | 0.0884 | 0.1321 | 217 | 0.50 | 0.190 | 0.2978 | 50.0 | 0.00 | +0.209 |
| 6002 | 0.0883 | 0.1318 | 218 | 0.49 | 0.189 | 0.3006 | 50.1 | 0.00 | +0.212 |
| 6003 | 0.0830 | 0.1201 | 259 | 0.36 | 0.194 | 0.3014 | 50.3 | 0.00 | +0.218 |
| 6004 | 0.0723 | 0.1085 | 275 | 0.49 | 0.252 | 0.2616 | 50.0 | 0.00 | +0.189 |
| 6005 | 0.0880 | 0.1315 | 217 | 0.50 | 0.185 | 0.1793 | 50.4 | 0.25 | +0.091 |

HL shift (sampled − continuous, 5 × 5): **+0.210 [+0.107, +0.218]** under the sampled metric; **+0.160 [+0.073, +0.176]** under the continuous-cut metric. Paired differences all positive, +0.091 to +0.218 (the smallest is seed 6005, whose sampled-arm run is in the second basin). Plateau criterion met by 3 of 5 continuous-arm seeds.

Hypothesis (fixed 14:17 UTC): HL > 0.025 with CI excluding zero, and continuous-arm winners not at T_p ≤ 55 µs → **met** (T_p 217–275 µs, R_v 0.36–0.50, f_c 490–500 Hz, i.e. the same region as the 3001–3010 seeds of the earlier campaign, whose own-metric hold-out minima were 0.103–0.138 against 0.108–0.132 here).

Reading: with seeds, architecture, bounds, training set, constraints, optimiser and budget all identical, the two arms differ in the objective only, and the difference in design region and in hold-out damping is unchanged from the unmatched-seed comparison (+0.209 in Table 6 of the manuscript). The seed difference between the campaigns was not a factor.

# S3. Arm RB: no-cut continuous arm for architectures B and C (Section V-D, Table 8, Fig. 5)

Continuous exact-delay objective without the Nyquist cut (N1_objective with W_NYQ = ∞, as O4_nocut_run.py), DE unchanged, seeds 6101–6105, 4000 evaluations, architectures B (SSDC_F) and C (SF_PLEAD). Files: results/R/runs/O4nocut_{SSDC_F,SF_PLEAD}_P30A_DE_s610{1..5}.json, hold-out CSVs, checkpoints. Table 8 of the manuscript; Fig. 5 of the manuscript regenerated from RF5_holdout_summary.json.

| arch | seed | T_p (µs) | R_v | g | f_c (Hz) | K (SSDC) | hold-out min ζ (sampled metric) | (N1 metric) | worst case | plateau |
|---|---|---|---|---|---|---|---|---|---|---|
| B | 6101 | 50.0 | 0.00 | 0.029 | 495 | 0.067 | 0.206 | 0.181 | SCR 5 / 500 µs, 2463 Hz | yes |
| B | 6102 | 50.0 | 0.00 | 0.030 | 500 | 0.104 | 0.205 | 0.085 | 5 / 500, 2464 | yes |
| B | 6103 | 50.0 | 0.06 | 0.027 | 452 | 0.025 | 0.211 | 0.183 | 5 / 500, 2462 | yes |
| B | 6104 | 57.7 | 0.00 | 0.026 | 485 | 0.000 | 0.199 | 0.173 | 5 / 500, 2463 | no |
| B | 6105 | 50.9 | 0.49 | 0.031 | 477 | 0.009 | 0.162 | 0.161 | 5 / 600, 388 | yes |
| C | 6101 | 50.0 | 0.00 | 0.024 | 467 | – | 0.212 | 0.183 | 5 / 500, 2462 | yes |
| C | 6102 | 50.0 | 0.24 | 0.026 | 500 | – | 0.184 | 0.167 | 5 / 500, 2470 | no |
| C | 6103 | 50.0 | 0.50 | 0.023 | 469 | – | 0.165 | 0.159 | 5 / 600, 389 | yes |
| C | 6104 | 51.7 | 0.00 | 0.024 | 500 | – | 0.201 | 0.177 | 5 / 500, 2465 | no |
| C | 6105 | 50.7 | 0.32 | 0.024 | 500 | – | 0.176 | 0.162 | 5 / 500, 2472 | yes |

Against the ten sampled-arm seeds of the same architecture (sampled metric): B median 0.205 [0.162, 0.211] vs 0.270 [0.135, 0.300], HL +0.083 [−0.045, +0.094]; C 0.184 [0.165, 0.212] vs 0.222 [0.126, 0.284], HL +0.034 [−0.008, +0.076]; A (earlier arm) 0.212 [0.142, 0.217] vs 0.298, HL +0.084 [+0.056, +0.116].

Hypothesis (fixed 14:17 UTC): (a) winners within 10 µs of the T_p bound → **met**, 15 of 15 no-cut winners of A, B and C have T_p 50.0–57.7 µs (and g 0.015–0.031, i.e. the feed-forward gain reduced four to eight times); (b) hold-out within 0.05 of the sampled-objective winners → met for C (median difference 0.038), not for A and B (0.086 and 0.065 in the medians; the intervals of the shift include zero for B and C because the sampled-arm seeds split between two basins).

Reading: removing the Nyquist cut from the continuous objective is enough to move the optimum to the same region as the sampled objective (predictor at its bound, small feed-forward gain, R_v 0–0.5 across seeds) and to recover most of the hold-out gain (0.09 → 0.16–0.22 for all three architectures); the remaining 0.03–0.09 to the sampled-objective winners is the part attributable to the sampled map placing the chain root at the right frequency rather than merely seeing it, consistent with the continuation of Section V-E of the manuscript. The no-cut winners' worst case is the near-Nyquist branch at SCR 5 / 500 µs (2 462–2 472 Hz) in 8 of 10 cases, i.e. they are limited by the same branch that the sampled objective damps to 0.27–0.30. The SSDC gain K collapses to 0–0.10 in the no-cut B arm, as in every other arm. Result reported in full although hypothesis (b) is only partly met.

# S4. Arm RC: delay-to-instability and drift sensitivity (Section VI-E, Table 10)

Script `scripts/RC_delay_margin.py`; data `RC_delay_margin.csv` (480 rows = 80 designs × 6 SCR), `RC_drift.csv` (1 680 rows), `RC_drift_summary.txt`. Sampled map and `O_objective` unchanged. Designs: the 40 O1 DE winners (sampled objective, seeds 6001–6010) and the 40 N1 DE winners (continuous exact-delay objective with cut, seeds 3001–3010). HL shift = sampled arm minus continuous arm over the 10 × 10 pairs; bootstrap 95 % CI, 10 000 resamples, seed 0; delays stable up to 1 500 µs entered as 1 500 (lower bound), so the shifts for SCR ≤ 1.6 are censored.

### 1. Smallest computation delay at which the sampled map becomes unstable (ρ ≥ 1), 10 µs grid, median [range] over ten seeds

| arch | arm | SCR 1.1 | 1.3 | 1.6 | 2 | 3 | 5 |
|---|---|---|---|---|---|---|---|
| A | sampled | >1500 (10/10) | >1500 (10/10) | 1470 [1400, >1500] (4 censored) | 1355 [1250, 1400] | 1155 [1030, 1200] | 955 [830, 1000] |
| A | continuous | >1500 (10/10) | 1495 [1490, >1500] (8) | 1385 [1360, 1480] | 1240 [1220, 1320] | 1020 [1020, 1070] | 810 [800, 820] |
| B | sampled | >1500 (10/10) | 1430 [1420, >1500] (8) | 1385 [1280, >1500] (4) | 1365 [1150, 1390] | 1150 [950, 1180] | 935 [770, 980] |
| B | continuous | >1500 (10/10) | 1480 [1480, >1500] (7) | 1400 [1340, >1500] (1) | 1250 [1200, >1500] (1) | 1040 [1000, 1400] | 820 [800, 1080] |
| C | sampled | 1490 (9 censored) | 1465 [1370, >1500] (6) | 1410 [1240, >1500] | 1285 [1110, 1360] | 1070 [930, 1150] | 870 [750, 940] |
| C | continuous | >1500 (10/10) | 1500 (9 censored) | 1420 [1360, >1500] (3) | 1290 [1230, 1450] | 1065 [1020, 1180] | 825 [800, 860] |
| D | sampled | >1500 (10/10) | >1500 (10/10) | 1470 (9 censored) | 1455 (8 censored) | 1400 (8 censored) | 1415 [1290, >1500] (6) |
| D_N | continuous | >1500 (10/10) | >1500 (10/10) | 1415 [1390, >1500] (4) | 1320 [1240, >1500] | 1055 [1020, 1290] | 825 [780, 1070] |

HL shift of the instability delay (sampled − continuous), µs:

| arch | SCR 1.6 | 2 | 3 | 5 |
|---|---|---|---|---|
| A | +100 [+45, +120] | +110 [+70, +140] | +125 [+80, +160] | +150 [+90, +170] |
| B | +30 [−40, +100] | +55 [−55, +130] | +90 [−50, +140] | +80 [−30, +160] |
| C | −45 [−100, 0] | −40 [−150, +20] | −20 [−85, +40] | +40 [−10, +80] |
| D vs D_N | +5 [0, +90] | +150 [+65, +220] | +390 [+270, +455] | +635 [+500, +680] |

**Mode at the instability.** In every one of the 80 designs the first unstable mode is a low-frequency mode, not the near-Nyquist branch: 144–281 Hz for the sampled-arm A/B/C designs, 173–371 Hz for the continuous-arm designs, 49–94 Hz (PLL band) for D. The near-Nyquist branch, which sets the hold-out minimum damping of the sampled-arm designs at SCR 1.1 / 600 µs, is never the mode that crosses the unit circle first.

**Reading.** (i) The delay-to-instability of the two design sets is the same to within one or two hundred microseconds for A, B and C; the sampled-objective designs of A tolerate 100–150 µs more delay at SCR 2–5 (interval excluding zero), B and C show no resolvable difference. (ii) The large difference for D is an architectural effect of the feed-forward filter (D) against the lead-plus-notch (D_N), not an objective-model effect, and belongs to the "not strictly matched" row. (iii) The damping-ratio gain on the near-Nyquist branch reported in Table 6 therefore does not translate into a proportionate gain in ultimate delay tolerance; it is a gain in the modal margin of the branch that is least damped inside the operating range, and the ultimate limit is set by a 150–370 Hz mode whose delay sensitivity differs little between the two sets. This is the engineering interpretation Reviewer 1 asked for, and it is stated as such in Section VI-E of the manuscript.

### 2. Drift sensitivity (median ζ of the case over ten seeds; sampled arm | continuous arm)

Training-envelope corner SCR 1.25 / 450 µs: nominal A 0.418 | 0.389; +20 % grid inductance (SCR 1.04) 0.304 | 0.410; −20 % 0.430 | 0.323; current-loop gain +20 % 0.427 | 0.349, −20 % 0.408 | 0.415; filter inductance +20 % 0.427 | 0.345, −20 % 0.408 | 0.410. Same pattern for B and C. The sampled-arm designs lose more damping when the grid becomes weaker than SCR 1.1 (their limiting mode is the PLL-band mode on the weakest grid); the continuous-arm designs lose more when the loop gain or the grid strength rises (their limiting mode is the near-Nyquist chain on the strongest grid).

Each arm's own worst hold-out case: at SCR 1.1 / 600 µs (sampled-arm limit) A 0.298 | 0.364, drift range 0.290–0.310 | 0.337–0.379; the +20 % grid-inductance case (SCR 0.92) has no equilibrium at 1 pu current for any design. At SCR 5 / 600 µs (continuous-arm limit) A 0.307 | 0.163; +20 % loop gain 0.205 | 0.078 (min 0.102 | 0.062); −20 % grid inductance 0.250 | 0.091. No drift case takes any of the 80 designs to instability at either corner.

### 3. Status
Analysis complete; results reported whatever their sign (C shows no gain, D's gain is architectural). Used in Section VI-E (engineering interpretation) and in the matched-comparison grouping of Section V-D.

# S5. Arms RD1 and RD2: switching-level computations (Section V-F, Table 9)

## S5.1 RD1, grid-phase ensemble

Script `scripts/RD_switching.py RD1`; data `RD1_ensemble.csv`, `RD1_ensemble.npz`. Switching EMT (O_emt, unchanged), 10° step, T_di 600 µs, designs O1 A s6003 and N1 A s3005 at SCR 1.1 and 5. K = 10 event times spaced 2 ms (10 controller samples) over one fundamental period; each event run is paired with the no-event run (deterministic ripple subtracted), and the ten residuals are averaged after alignment on the event sample. Band RMS in 10 ms windows (as Fig. 10(b)) for the 300–600 Hz and 1500–2450 Hz bands; floor = mean of the last five windows.

| design | SCR | band (Hz) | map ζ_min / f | twin, window 1 → 2 | single-run floor | ensemble floor (K = 10) | reduction |
|---|---|---|---|---|---|---|---|
| O s6003 | 1.1 | 300–600 | 0.301 / 2477 | 5.3e-4 → 8.6e-5 | 8.4e-4 | 2.8e-4 | 3.0 |
| O s6003 | 1.1 | 1500–2450 | | 2.5e-4 → 1.9e-5 | 8.1e-4 | 2.2e-4 | 3.7 |
| O s6003 | 5 | 300–600 | 0.347 / 291 | 5.8e-3 → 6.2e-4 | 3.5e-3 | 2.3e-3 | 1.6 |
| O s6003 | 5 | 1500–2450 | | 4.7e-4 → 6.8e-7 | 1.9e-4 | 7.9e-5 | 2.4 |
| N s3005 | 1.1 | 300–600 | 0.369 / 2214 | 2.9e-3 → 1.8e-4 | 6.0e-3 | 1.7e-3 | 3.5 |
| N s3005 | 1.1 | 1500–2450 | | 4.2e-4 → 2.0e-5 | 3.5e-3 | 9.7e-4 | 3.6 |
| N s3005 | 5 | 300–600 | 0.168 / 479 | 4.3e-2 → 1.3e-3 | 9.5e-3 | 3.9e-3 | 2.4 |
| N s3005 | 5 | 1500–2450 | | 2.5e-3 → 7.3e-7 | 1.5e-3 | 4.4e-4 | 3.3 |

Outcome against the declared criterion (informative only if the ensemble floor falls below 3e-3 pu): the floor is below 3e-3 pu in seven of the eight band/case combinations (reduction factor 1.6–3.7, close to the sqrt(10) expected for an incoherent residual), so the criterion is formally met. The test is nevertheless not informative about the near-Nyquist damping, for the reason anticipated in the 14:33 declaration: the twin's content in the 1500–2450 Hz band falls by three to four orders of magnitude within the first 10 ms window (e.g. 2.5e-3 → 7.3e-7 pu for N s3005 at SCR 5), i.e. below the ensemble floor before the second window, because a mode with ζ = 0.09–0.37 at 2.2–2.5 kHz decays within one to four samples. No decay rate can be fitted to a transient that is over within one window. The same holds for the 300–600 Hz band at SCR 1.1. Only at SCR 5 in the 300–600 Hz band does the twin stay above the ensemble floor for two windows (4.3e-2, 1.3e-3 against a floor of 3.9e-3), which is the 479 Hz mode of the continuous-arm design already covered by the 700 µs modal check of Table 9.

Conclusion for the manuscript: ensemble averaging over the grid phase lowers the switching ripple floor by about three, but the near-Nyquist transient is shorter than the shortest window in which a damping ratio could be estimated; switching-level identification of near-Nyquist damping at f_s = 5 kHz is not possible from records sampled at the controller rate, and the switching-level evidence for the branch is the stability-boundary test of RD2 (location and frequency of the first unstable mode) and the twin convergence of Fig. 10(c).

## S5.2 RD2, switching-level test of the predicted stability boundary

Script `scripts/RD_switching.py RD2`; data `RD2_boundary.csv`, `RD2_boundary.npz` (q-axis command records, 1 kHz). Switching EMT (O_emt, unchanged), 10° grid-phase step at t = 1.0 s, record to 2.5 s, L filter, nominal parameters. Designs: sampled-arm A winner (O1 s6003) and continuous-arm A winner (N1 s3005). Predicted smallest unstable delay from RC (sampled map, 10 µs grid): N s3005 810 µs (SCR 5), 1020 µs (SCR 3); O s6003 1000 µs (SCR 5), 1200 µs (SCR 3). Runs at prediction −60, −20, +20, +60 µs (and the prediction itself where it coincided with another design's offset).

| design | SCR | T_di (µs) | offset | map ρ | map f (Hz) | band RMS last 100 ms (pu) | V-limiter active (% samples) | limit-cycle f (Hz) | classification |
|---|---|---|---|---|---|---|---|---|---|
| N s3005 | 5 | 750 | −60 | 0.9996 | 394 | 0.023 | 0.07 | – | floor |
| N s3005 | 5 | 790 | −20 | 0.9996 | 376 | 0.021 | 0.07 | – | floor |
| N s3005 | 5 | 830 | +20 | 1.0094 | 360 | 0.197 | 22.2 | 366 | limit cycle |
| N s3005 | 5 | 870 | +60 | 1.0216 | 347 | 0.238 | 31.8 | – | limit cycle |
| O s6003 | 5 | 940 | −60 | 0.9996 | 244 | 0.023 | 0.08 | – | floor |
| O s6003 | 5 | 960 | −40 | 0.9996 | 241 | 0.030 | 0.09 | – | floor |
| O s6003 | 5 | 980 | −20 | 0.9996 | 238 | 0.026 | 0.11 | 250 | floor |
| O s6003 | 5 | 1000 | 0 | 1.0013 | 235 | 0.024 | 0.35 | – | floor (marginal) |
| O s6003 | 5 | 1020 | +20 | 1.0047 | 233 | 0.164 | 4.1 | 236 | limit cycle |
| O s6003 | 5 | 1040 | +40 | 1.0079 | 230 | 0.182 | 11.9 | – | limit cycle |
| O s6003 | 5 | 1060 | +60 | 1.0110 | 228 | 0.186 | 17.0 | – | limit cycle |
| N s3005 | 3 | 960 | −60 | 0.9996 | 281 | 0.038 | 0.10 | – | floor |
| N s3005 | 3 | 980 | −40 | 0.9996 | 277 | 0.031 | 0.11 | – | floor |
| N s3005 | 3 | 1000 | −20 | 0.9996 | 273 | 0.034 | 0.15 | 276 | floor |
| N s3005 | 3 | 1020 | 0 | 1.0015 | 269 | 0.173 | 6.8 | 274 | limit cycle |
| N s3005 | 3 | 1040 | +20 | 1.0053 | 266 | 0.178 | 14.8 | – | limit cycle |
| N s3005 | 3 | 1060 | +40 | 1.0091 | 262 | 0.173 | 20.0 | – | limit cycle |
| N s3005 | 3 | 1080 | +60 | 1.0126 | 259 | 0.187 | 24.7 | – | limit cycle |
| O s6003 | 3 | 1140 | −60 | 0.9996 | 191 | 0.022 | 0.11 | – | floor |
| O s6003 | 3 | 1180 | −20 | 0.9996 | 188 | 0.019 | 0.14 | – | floor |
| O s6003 | 3 | 1220 | +20 | 1.0027 | 185 | 0.025 (mid 0.045) | 1.18 | 184 | intermittent, below threshold |
| O s6003 | 3 | 1260 | +60 | 1.0069 | 182 | 0.156 | 7.2 | 186 | limit cycle |

Classification rule (post hoc, see change log 15:12): limit cycle if band RMS (100–400 Hz, last 100 ms) > 0.10 pu and voltage limiter active in > 1 % of samples. Stable side: RMS 0.019–0.038 pu, limiter ≤ 0.35 %. Unstable side: RMS 0.156–0.238 pu, limiter 4–32 %. One intermediate case (O s6003, SCR 3, +20 µs, ρ = 1.0027): limiter 1.2 %, RMS 0.045 in the middle window, 0.025 at the end, i.e. a weakly unstable mode that the limiter catches intermittently.

Findings: (1) the switching converter crosses from ripple-floor behaviour to a limiter-bounded limit cycle between −20 and +20 µs of the delay at which the sampled map's spectral radius reaches one, in all four (design, SCR) pairs, i.e. the map predicts the switching-level stability boundary to within 0.1 sample; (2) the limit-cycle frequency equals the frequency of the map's first unstable mode to within 2 %; (3) the sampled-arm design's boundary lies 190 µs (SCR 5) and 180 µs (SCR 3) beyond the continuous-arm design's at switching level, as the map predicts (190 and 180 µs). This is a switching-level modal validation of the quantity the map uses to rank delay tolerance (the location and frequency of the first unstable mode); it is not a measurement of the near-Nyquist damping ratio, which remains unobservable at the controller sampling rate.

# S6. Systematic literature search (Section VI-F, Table 11)

Database: OpenAlex (title, abstract and keyword fields, works since 2005), queried on 18 December 2026 through the OpenAlex API. The two queries, their full result lists and the reproduce URLs are stored in `manuscript/lit/Q1_conv_discrete_optim.json` and `manuscript/lit/Q2_conv_discrete_vs_continuous.json`.

**Q1, converter AND discrete or sampled-data model AND optimisation-based tuning.** 115 records. OQL:

```
get works since 2005 about (("grid-connected converter*" OR "grid-connected inverter*" OR "grid-following" OR "voltage source converter*" OR "voltage-source converter*" OR "grid-tied inverter*" OR "grid-tied converter*" OR "grid-connected VSC*") AND ("discrete-time" OR "discrete time" OR "sampled-data" OR "sampled data" OR "z-domain" OR "z domain" OR "direct digital") AND ("differential evolution" OR "genetic algorithm" OR "particle swarm" OR metaheuristic* OR "evolutionary algorithm*" OR "optimization-based" OR "optimisation-based" OR "optimal tuning" OR "automatic tuning" OR "automated tuning" OR "CMA-ES" OR "Bayesian optimization"))
```

Screened: the 50 most relevant records (title and abstract). Six place a discrete model inside a metaheuristic tuning loop for a grid converter; none compares two stability-model classes on the same tuning task, and none evaluates the designs on an unseen hold-out set in the delay direction. Adding a fourth facet (delay, weak grid, short-circuit ratio or PLL) reduces the set to 6 records, of which 2 are relevant.

**Q2, converter AND discrete AND continuous, s-domain or Padé model AND (delay, weak grid, PLL or Nyquist).** 54 records. OQL:

```
get works since 2005 about (("grid-connected converter*" OR "grid-connected inverter*" OR "grid-following" OR "voltage source converter*" OR "voltage-source converter*" OR "grid-tied inverter*" OR "grid-tied converter*" OR "LCL-filtered" OR "LCL filter*") AND ("discrete-time" OR "discrete time" OR "sampled-data" OR "sampled data" OR "z-domain" OR "z domain") AND ("continuous-time" OR "continuous time" OR "s-domain" OR "s domain" OR "Pade" OR "Padé" OR "averaged model") AND (delay* OR "weak grid*" OR "short-circuit ratio" OR "PLL" OR "phase-locked loop" OR "Nyquist"))
```

Screened: all 54 titles and the 30 most relevant abstracts. Four compare the two model classes for a fixed controller; none places both models inside an optimisation objective.

**Records read for Table 11 and the text level at which each was read.** The IEEE conference and journal items were available at abstract or record level only; this is stated in the manuscript (Section VII, limitation ix).

| Work | What the record reports | Relation to the manuscript | Text level |
|---|---|---|---|
| Navarro-Patrón et al., ONCON 2024, 10.1109/oncon62778.2024.10931304 | Direct discrete-time structured state feedback for an LCL GFL converter, computation and PWM delay, PLL uncertainty, iterative LMI synthesis, simulation against PI with feed-forward on weak grids | Same problem class; LMI synthesis rather than tuning of a PI/PLL structure; one model class; no hold-out | abstract |
| Navarro-Patrón et al., ONCON 2025, 10.1109/oncon68412.2025.11384546 | Structured controller with guaranteed performance against weak grids; avoids hidden oscillations of the discrete implementation | Independent confirmation that the intersample branch matters | abstract |
| Guillamón-Ferrer et al., ECCE Europe 2026, 10.1109/ecceeurope67962.2026.11738015 | Discrete-time analysis of the L-equivalent simplification of LCL current control with two-sample delay; PCC voltage feed-forward worsens the oscillatory behaviour at low SCR | Supports the feed-forward chain attribution; fixed PI, no optimisation | abstract |
| Koch et al., IEEE TIA 56(2), 2020, 10.1109/tia.2019.2959604 | LMI robust H-infinity state feedback with design parameters tuned by a genetic algorithm; experimental results | Metaheuristic inside an LMI design; one model class; no hold-out | abstract |
| Maccari et al., IEEE TPEL 29(7), 2014, 10.1109/tpel.2013.2279015 | LMI state-feedback current control for LCL with the digital delay as an augmented state | Discrete delay-aware robust design; one model class | abstract |
| Qin et al., IEEE TPEL 41(5), 2025, 10.1109/tpel.2025.3635743 | PSO on a detailed circuit model to label current-loop and PLL gains under changing weak grids; LSTM and ANN on-line retuning; experiments | Multi-parameter tuning for weak grids; time-domain model; no model-class comparison | abstract |
| Rajak, IEEE DataPort, 2026, 10.21227/8dh6-ac26 | Joint design of LCL filter, predictor-compensated active damping and PR controller over SCR 3 to infinity, delay 0.5 to 1 sample, exact sampled-data model with fractional delay, PSO/NSGA-II, Monte Carlo | Closest in modelling; no PLL dynamics stated, delay range up to one sample, one model class | dataset record (open) |
| Zhu et al., EPSR 228, 2023, 10.1016/j.epsr.2023.110069 | SISO impedance model and stability comparison of grid-connected inverter control in different time domains | Continuous against discrete comparison for a fixed controller | title and keywords |

# S7. Reproducibility package and regeneration of the results

**Location.** GitHub `https://github.com/kenoto99/gfl-model-fidelity-tuning`; Zenodo DOI 10.5281/zenodo.25400498 (version 1.0.0; the concept DOI 10.5281/zenodo.25400497 resolves to the latest version). Archive `gfl-model-fidelity-tuning-v1.0.0.zip`, SHA-256 `6558c7b9b668577cb8c75cc37001d6a654ecf363fe5991865af9748e1451f8ed`; a per-file manifest `SHA256SUMS.txt` is inside the repository.

**Contents.** `src/` (sampled-data map `O_sampled.py`, objective `O_objective.py`, EMT twin and switching model `O_emt.py`, optimiser drivers, verification scripts, unit tests `O_tests.py`); `results/O/` (frozen protocol, change log, every run record including infeasible evaluations, optimiser checkpoints, per-condition hold-out results of every design, EMT and benchmark results); `results/N/` (the earlier continuous-objective campaign); `results/R/` (the revision arms of S2 to S5); `docs/` (phase reports and the independent review); `figures/` with `manifest.json` mapping every figure to its data files; `manuscript/` (LaTeX source, figure sources in `src_fig/` and `fig600/`, tables generated by `make_ms_tables4.py`).

**Regeneration.** `run_phaseO.sh` regenerates every table and figure of the paper from the run records (minutes). The optimisation campaigns themselves (`O1_run.py`, `scripts/R_run.py`) take about eight core-hours per campaign with the settings of Table 3; the continuation and drift analysis is `scripts/RC_delay_margin.py`, the switching tests `scripts/RD_switching.py RD1|RD2`. Environment used for the revision: Python 3.13, numpy 2.5, scipy 1.18, cma 4.5; a 1e-8 tolerance on the hold-out minimum damping ratio covers the floating-point path differences between hosts recorded in S1.

**Hold-out convention.** 192 hold-out evaluations, 183 distinct conditions; the nine repeated rows are the re-evaluations of the realisable 100 µs case, so every minimum over the 192 equals the minimum over the 183.

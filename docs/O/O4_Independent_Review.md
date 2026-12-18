# O4 — Independent adversarial review of Phase O

Reviewer role: independent scientific reviewer and numerical auditor. I had no part in producing Phase O. I read the frozen protocol, the change log, every `docs/O/*.md`, the Phase-O source (`O_sampled`, `O_objective`, `O_emt` vs `N3_emt`, `O1_run`, `O2_run`, `O1_verify`, `O1_aliasing`, `O1_analyze`, `O2_analyze`, `O3_emt`, `O3_benchmark_wang*`, `N1_discrete`), the run records, the hold-out CSVs and the O3 result tables, and the Phase-N decision and N4 review for context. I ran my own numerical checks with the project's code: scripts `r1`–`r7` and their outputs `r*_output.txt` in this directory (about 12 CPU-minutes in total; nothing under `pkgO` was modified apart from this directory).

Crossref note: `api.crossref.org` rate-limited me (HTTP 429) on 2 of 4 DOI look-ups, as the brief anticipated. Two DOIs were confirmed (O06, O33); the Wang/Blaabjerg/Loh ECCE 2014 DOI was confirmed from the Aalborg repository record instead (see §4.11).

---

## (a) Summary verdicts

| question | my verdict | one-line reason |
|---|---|---|
| SSDC verdict | **C** (concur) | Primary HL −0.0022 [−0.131, +0.0016] and S1_lf HL −0.0044 [−0.013, +0.005] reproduce exactly; the training-selected B design has K = 0.000, i.e. it *is* an A design. But the verdict answers a narrower question than the documents state (§4.7, issue 4). |
| Contribution verdict | **2 — conditional methodological** | The sampled-data map is genuinely verified (my own twin checks: NRMSE ≤ 0.0095 on cases the authors never ran at small signal, including the i2/K_ad path). But the headline "ranking reversal" of candidate A is confounded with the Phase-N ≤ 2.5 kHz cut rule, which the authors themselves classify as a bug fix (issue 1). The benchmark mapping is incomplete (issue 2) — ironically, fixing it *reproduces* the published boundary. |
| IEEE Access decision | **CONDITIONAL GO** (candidate A, narrow form) ; **NO-GO** for any SSDC-centred paper | No Critical issue; five Major issues, all resolvable with modest work and honest rewording; the novelty gate is still "incomplete" by the authors' own account. |

**Critical issues: 0. Major: 5. Minor: 9.**

---

## (b) Issues

Severity: CRITICAL = invalidates a headline claim or the method; MAJOR = a claim must change or new work is needed; MINOR = correct the text/numbers.

### Issue 1 — MAJOR — The "objective-model reverses the design ranking" result (novelty row 10, candidate A) is confounded with the Phase-N ≤ 2.5 kHz cut, which the authors exclude as a contribution (row 7)

**Evidence** (`r7_cut_vs_sampled.py`, `r7_output.txt`). Training-set J of the two training-selected winners under three objectives:

| design | continuous, Phase-N cut (f ≤ 2.5 kHz) | continuous, **no cut** (all converged roots) | sampled (Phase O) |
|---|---|---|---|
| N-A s3005 (T_p 217 µs) | **0.519** | 0.146 | 0.157 |
| O1-A s6003 (T_p 50 µs) | 0.336 | **0.193** | 0.394 |
| N-B CMA s4009 | 0.552 | 0.255 | 0.245 |

Without the cut, the *continuous* exact-delay objective already ranks O1-A above N-A on the training set (0.193 vs 0.146) — the same direction as the sampled model — because it then sees the predictor feed-through chain roots at 3–5 kHz (ζ 0.15–0.4). The "reversal between design sets" is therefore produced primarily by the 2.5 kHz exclusion rule, i.e. by the authors' own earlier objective error, and only secondarily by the continuous-vs-sampled model class. What *is* a model-class effect is that the no-cut continuous model is over-pessimistic (it penalises super-Nyquist roots that the digital controller cannot have: O1-A 0.193 vs the EMT-validated 0.394) while the cut model is over-optimistic; the sampled model is the only one of the three that is right in both directions. That is a weaker, but defensible, thesis.

**What would resolve it.** Either (i) run one additional arm (A only, 5 seeds suffice) on the continuous exact-delay objective *without* the cut and show whether it also drives T_p to its bound — if it does, candidate A must be restated as "continuous exact-delay objectives cannot represent the near-Nyquist chain correctly in either direction; the sampled map does"; or (ii) restate row 10 and `O3_Contribution_Selection.md` accordingly now, without the extra arm. The sentence "the Phase-N correction, not the sampling per se, is what changed the ranking" (O1_Optimization_Comparison §4) already concedes this for the *within-set* ranking; the between-set claim must say the same.

### Issue 2 — MAJOR — The Wang/Blaabjerg/Loh benchmark mapping is incomplete, and the stated reason for "boundary not reproduced" is wrong; when the loop matches the paper the analytical boundary *is* reproduced

**Evidence** (`r6_wang_boundary.py`, `r6b_wang_lowkp.py`). `O3_benchmark_wang.model` keeps the project's dq decoupling term `+ j X_c i_fb` (X_c = X_1 + X_2 = 1.85 pu on the project base, ≈ 5 % of K_p = 33.6 pu for k_p 16) and the project's 690 V grid voltage; neither is among the "assumptions (stated, not tuned)" in `O3_External_Benchmark.md`, and the paper's αβ PR controller has no such term. The doc attributes the non-convergence of the boundary to ω_s/6 for small k_p to "the PI integral and PLL dynamics". My test:

| k_p | authors' mapping | decoupling removed (X_c = 0) | X_c = 0 and k_i ≈ 0 (P-only, as the analytical condition) |
|---|---|---|---|
| 16 | 0.2157 | 0.2193 | 0.2193 |
| 9 | 0.1944 | 0.1931 | 0.1944 |
| 6 | 0.1906 | 0.1847 | 0.1858 |
| 3 | **0.197** (rises) | 0.1754 | 0.1773 |
| 2 | 0.2073 | — | 0.1744 |
| 1 | no transition | — | 0.1708 |
| 0.5 | no transition | — | **0.1665** (analytical 0.1667) |

Scaling the PLL gains by 0.01 changes nothing (column (d) in `r6_output.txt`). The rise at low k_p is caused by the retained decoupling term, not by the PI/PLL. With the paper's loop structure the sampled model's boundary converges to ω_s/6 from above as k_p → 0, exactly as the theory says (the condition is necessary; the admissible gain shrinks as ω_res → ω_s/6). The 4/4 classification targets are unchanged by the correction (all four remain matched, `r6_output.txt`).

**What would resolve it.** Correct the mapping (set X_c = 0 for the benchmark, state the 690 V base), replace "not reproduced / not comparable" by the converged-boundary result, and delete the PI/PLL explanation. This *strengthens* the paper: it becomes the one quantitative external validation of the sampled model.

### Issue 3 — MAJOR — `O3_EMT_Validation.md` misreports the LCL (O2) EMT results; the B2 winner does not reach its operating point in the EMT at SCR 1.25 / 500 µs

**Evidence** (`results/O/O3_emt_O2.csv`; my re-run `r5_lcl_500us.py`, `r5_output.txt`). The doc says "equilibrium: B designs within 0.0036–0.035 pu", "twin vs map (i_q) 0.005–0.065" and "classification 18/18 agree (all alive/stable as the sampled model predicts for T_di ≤ 500 µs)". The record says:

| case | sampled model | EMT record (`O3_emt_O2.csv`) | my re-run (twin, no event, t = 0.6–0.99 s) |
|---|---|---|---|
| B2 s8002, SCR 1.25, 500 µs | stable, ζ 0.071 @ 1090 Hz, limits inactive, P 0.885 | eq_dmax **2.04 pu**, peak current 1.52 pu, frac_vlim 0.90, twin-vs-map i_q NRMSE **0.477** | P = **−1.17 pu**, \|I\| = 1.50 pu, i_q = −1.10 (at I_MAX), voltage limiter active 97 % of the time: a different, saturated operating point |
| B1 s8001, SCR 1.25, 500 µs | stable, ζ 0.061 | eq_dmax 0.023, twin-vs-map 0.225 | at the model equilibrium (P 0.951 vs 0.948) |
| B2 / B1 at SCR 3 and 5, 500 µs | stable | twin-vs-map 0.037–0.138 | — |
| A_LCLp s8004, SCR 1.25 / 3 / 5, 500 µs | **unstable** (ρ 1.045, ζ −0.03) | "alive", eq_dmax 1.75–2.48 pu, frac_vlim 0.98–0.99 | saturated wrong operating point (P −0.93 / −1.38 pu) |

So (i) the doc's equilibrium and twin-vs-map ranges describe the 300 µs rows only, although the section header claims 300 and 500 µs; (ii) the sampled model predicts A_LCLp *unstable* at 500 µs, so "all alive/stable as the sampled model predicts for T_di ≤ 500 µs" is false as written (the EMT outcome — a voltage-saturated non-equilibrium state — is in fact consistent with instability, but then "alive" is not "stable" and the doc must say which criterion it uses); (iii) for B2 at SCR 1.25 / 500 µs the sampled model says stable and the EMT never reaches that equilibrium — a genuine disagreement (reachability/large-signal, not small-signal), which is not mentioned anywhere. The O2 claim "largest stable T_di 500–550 µs" for B2 is therefore not EMT-confirmed at SCR 1.25. At 300 µs (inside the training envelope) my own 0.5° small-signal check confirms B2 and B1 against the twin to NRMSE ≤ 0.037 (`r2_output.txt`), so the O2 gate statement "verified within the training envelope" survives.

**What would resolve it.** Rewrite the LCL section from the CSV (separate 300 and 500 µs rows; list the three A_LCLp and the B2/1.25/500 cases as non-equilibrium outcomes), define "classification agreement" as equilibrium-reached-and-stationary rather than "alive", and narrow the O2 delay-margin claim for B2 to "≤ 450 µs EMT-confirmed; 500 µs confirmed at SCR 3 and 5 only".

### Issue 4 — MAJOR — "No incremental SSDC benefit … including in the SSDC's own band (< 100 Hz)" (novelty row 12, candidate C) is an overclaim: the SSDC gain was never selected for that band

**Evidence.** The training objective is the *global* minimum damping over 28 cases; for every A and B winner the training minimum is set by the ≈ 2 476 Hz near-Nyquist mode of the (SCR 1.25, 300 µs, m_cl = m_pll = 0.8) case (`O1_All_Runs.csv`, column `train_f_worst`, `r1_output.txt`). A mode at 2.5 kHz is not affected by K, φ, f_ll; the optimiser therefore had no gradient toward the low-frequency band and left K ≈ 0 in 7/10 runs (the training-selected B has K = 0.000). S1_lf is a *reported* endpoint on designs selected by the global objective, not an *optimised* one. The Phase-N reviewer's N4-1 and the carried-forward U-N-2/U-N-8 asked for an endpoint the SSDC can move *and* a matched search in that band; Phase O did the first half only. Verdict C is correct for "no SSDC benefit on the global worst-case damping", which was already implied by N4-1; it is not evidence about the SSDC's own band.

**What would resolve it.** Either run the pre-declared U-N-8 test (lf-band objective with global ρ < 1 and a global ζ floor as constraints, A vs B, equal budget), or reword row 12 and candidate C to "no benefit on the global worst-case metric; the band-limited question remains open". Row 12 should not be called "new negative evidence … in the SSDC's own band".

### Issue 5 — MAJOR (carried from N4) — The training envelope (T_di 100–450 µs) still does not cover the hold-out delays (500–600 µs) that decide every primary-endpoint value

**Evidence** (`r4_output.txt`, "limiting case" counts). For 39/40 O1 winners the hold-out minimum is set by a T_di = 500 or 600 µs case (SCR 1.1 / 600 near-Nyquist mode for the basin-1 designs; SCR 5 / 600, 300–400 Hz mode for basin-2); the only exceptions are D designs limited by a PLL-band mode at SCR 1.3 / 400 µs. The B-vs-A comparison is thus decided by extrapolation in delay, as in Phase N (the N4 reviewer required that "the training envelope must cover the hold-out delays"). The protocol declares the set "identical to Phase N" to keep comparability, which is legitimate, but the consequence is not stated: the hold-out endpoint measures delay-extrapolation robustness, and the very large negative CI bound (−0.131) is a basin-lottery artefact (B landed in the low basin in 5/10 seeds, A in 3/10) rather than an SSDC effect. Dropping the worst B seed moves HL only to −0.0013 but the CI to [−0.111, +0.002] (`r1_output.txt`).

**What would resolve it.** State it, and report the HL on the within-envelope hold-out subset (T_di ≤ 450 µs) next to the pre-registered one. (A training set extended to 600 µs would be the clean fix, declared as a new phase.)

### Issue 6 — MINOR — "current limit active" statements are not supported by the recorded flag

`O3_emt_O1.csv` and `O3_emt_O1sag.csv`: `sw_frac_ilim` = 0.0 in every row, including the D design at SCR 5 / 600–700 µs (peak current 1.13–1.21 pu) and in the sag (1.215 pu). The reference limiter never acted; the *measured* current exceeded 1.1 pu. "current limit active, its linear result there is not applicable" and "limiter active during the sag for the D design only" should read "measured peak current above the 1.1 pu reference limit".

### Issue 7 — MINOR — T_s → 0 continuation: the doc's "converges to the continuous model" holds for the tracked modes only

`r3_output.txt`: for N-A s3005 at SCR 5 / 600 µs the tracked 480 Hz and 2.41 kHz modes converge as stated, but the model's global ζ_min falls with T_s (0.168 @ 479 Hz at 200 µs → 0.122 @ 3.7 kHz → 0.068 @ 7.1 kHz → 0.036 @ 13.8 kHz at 25 µs): the predictor feed-through chain re-appears near each new Nyquist frequency. This is physically expected (it is the continuous neutral chain) and consistent with the paper's own mechanism, but §3 of `O1_Aliasing_Investigation.md` should say that the convergence statement is per mode and that ζ_min does not converge.

### Issue 8 — MINOR — Design-parameter summary in `O1_Optimization_Comparison.md` §3 describes one basin only

"R_v ≈ 0, f_c 390–500 Hz, g 0.12–0.17" is true for the basin-1 winners; basin-2 winners have R_v 0.25–0.50 (A s6005/s6007; B s6002/6004/6006/6007/6009) and g up to 0.19. T_p at the 50 µs bound in 20/20 A/B runs is confirmed.

### Issue 9 — MINOR — Binding bounds of the O2 training-selected winners are not disclosed

`O2_Architecture_Comparison.csv`, column `at_bound`: B2 s8002 (the selected winner) sits at f_n,PLL = 2 Hz (lower bound) and ζ_PLL = 4.0 (upper bound); A_LCLp s8004 at f_z, f_n,PLL and T_p bounds; B1 s8001 at f_z and T_p. The doc discusses only the widened f_c bound. A PLL pushed to the slowest, most over-damped corner of its box is a design-space statement the Phase-M bound audit (M2) should be re-applied to.

### Issue 10 — MINOR — f_s/6 statement in `O2_LCL_Model_Derivation.md` applies to grid-current feedback, while the undamped baseline A_LCL uses converter-current feedback

"f_res/f_s = 0.15–0.17, i.e. at or below the f_s/6 critical frequency of single-loop grid-current control" is quoted for plants controlled from i_1, for which the stable region without damping is the *opposite* side (f_res < f_crit = 1/(4 T_d)). The reason A_LCL fails inside the training envelope is the 450 µs case (f_crit = 555 Hz < f_res), which the doc could state directly.

### Issue 11 — MINOR — The O2 pre-scan scripts that justified the post-freeze bound change are outside the package

`O_change_log.txt` 23:30 cites `work/lcl_scan*.py`; they exist at `/home/claude/work/`, not under `pkgO`. They scan SCR 1.25/3/5 (SCR 5 is a hold-out value) for ρ only, to fix the K_ad sign; no design was selected from them, so this is not leakage, but they should ship with the package.

### Issue 12 — MINOR — Secondary CMA arm not run; convergence gate unmet for A (5/10) and C (3/10)

Declared honestly. Note that the plateau rule (gain in last 25 % < 0.01) passes B 8/10 while B's basin-2 seeds plateau at lower training values — "plateaued" is not "converged to the global optimum", which the doc already says for A and C but not for B.

### Issue 13 — MINOR — Literature verification status

11 of the 32 new entries were checked against Crossref; the rest against repository records. I confirmed O06 (Pirsto 2021, TIE 68(11):11348) and O33 (Osório 2020, CBA) via Crossref; Crossref refused O10 and the ECCE 2014 DOI (429). The ECCE 2014 record at vbn.aau.dk prints the DOI 10.1109/ECCE.2014.6953417, the title, the authors and the parameter tables used in `O3_benchmark_wang.py` (Table I 13.5 µF vs text 14.1 µF inconsistency confirmed). The matrix is credible; the "focused, not systematic" caveat stands.

### Issue 14 — MINOR — Shipped `O_sampled.py` / `O_objective.py` / `O_emt.py` differ from the frozen hashes

Declared (22:55, 23:30, 23:40, 00:07 entries). I verified: the three frozen copies match the protocol hashes; frozen vs shipped `O_sampled` gives bit-identical ρ, ζ_min, f_worst and equilibrium states for the four O1 winners on 6 cases each, and bit-identical objective values (`r4_output.txt`). The O1 DE workers were resumed after the 00:30 kill with the modified module; the regression makes this benign.

---

## (c) Recomputations

| quantity | authors' value | my value | agreement |
|---|---|---|---|
| protocol sha256 | 8ba08eb9…7550 | 8ba08eb9…7550 | identical |
| frozen-copy sha256 (O_sampled / O_objective / O_emt) | b9442a32… / 5f289c2a… / aa8b5f6b… | same | identical |
| primary HL B − A (DE, 10 vs 10) | −0.002159 | −0.002159 | identical |
| primary bootstrap CI (10 000, seed 0) | [−0.1309, +0.00157] | [−0.1309, +0.00157] (seed 1/2: same lower bound) | identical |
| P1 training-selected | −0.001726 | −0.001726 | identical |
| S1_lf HL / CI / P1 | −0.00439 / [−0.0133, +0.0050] / +0.0187 | same | identical |
| S3 validation HL | −0.00111 | −0.00111 | identical |
| Mann–Whitney p | 0.385 | 0.385 | identical |
| hold-out medians A/B/C/D | 0.298/0.270/0.222/0.236 | same | identical |
| K of B winners < 0.06 | 7/10 | 7/10 | identical |
| pairwise C−A / D−A HL, p | −0.0539, 0.0091 / −0.0410, 0.0452 | same | identical |
| hold-out min / lf / stable / val from per-case CSVs, 40 runs | as `O1_All_Runs.csv` | 0 mismatches | identical |
| flagged T_di 50 µs hold-out cases | 9/192 | 9/192, evaluated at 100 µs (ζ identical to the 100 µs case to 1e-9) | identical |
| training ∩ hold-out ∩ validation | disjoint | 0/0/0 overlaps | confirmed |
| A s3005 SCR 5 continuation: 480/500/520/550/600/700 µs | (2471, 0.110) (2467, 0.089) (2458, 0.121) (526, 0.216) (479, 0.168) (424, 0.063) | same to 3 decimals | identical |
| averaging ablation A s3005 500 µs avg/inst | 0.0889 / 0.0887 | 0.0890 / 0.0888 | agree (rounding) |
| averaging ablation 600 µs avg/inst | 0.168 / 0.035 (1833 Hz 0.051) | 0.1677 / 0.0350 (1833 Hz 0.051) | identical |
| B s4009 600 µs avg/inst | 345 Hz 0.281 / 1897 Hz 0.209 | same | identical |
| T_s continuation 600 µs, 480 Hz mode at 200/100/50/25 µs | 0.168 → (converges to 0.242) | 0.168/0.197/0.217/0.228 | agree; but global ζ_min 0.168→0.122→0.068→0.036 (issue 7) |
| V2 twin NRMSE (my own cases: O1-A 1.25 & 5 / 600 µs, O1-D 5 / 600, 0.5°) | ≤ 0.044 (authors, N designs) | 0.0004–0.0095 | pass |
| twin NRMSE B2 / B1 at SCR 3 / 300 µs, 0.5° | not run by authors at small signal | i_q 0.0055 / 0.0069, i_d 0.034 / 0.027, v_q 0.037 / 0.039 | pass (i2 + K_ad path verified) |
| K_ad sign flip in the twin (+0.885) | — | 1 099 Hz undamped oscillation, pre-event offset 2.39 pu | sign convention consistent |
| twin modes vs A_d, O1-A SCR 5 / 600 µs | — | 8.6/29.3/208.6/292.9 Hz all within 1 % f, 0.02 ζ | pass |
| O3 O1 modes SCR 5 / 700 µs (A/B/C twin vs model) | 285–304 Hz, 0.18–0.24 vs 0.17–0.23 | 285/0.237 vs 281/0.226; 290/0.22 vs 286/0.209; 304/0.183 vs 300/0.173 | identical |
| N-A 700 µs twin vs model | 428 Hz 0.058 vs 424 Hz 0.063 | same | identical |
| nsub 50/100/200 switching-vs-twin i_q | 0.064–0.078 / 0.043–0.052 / 0.021–0.026 | 0.065–0.079 / 0.040–0.053 / 0.022–0.027 | agree |
| 10 kHz case ζ_min, NRMSE | 0.25–0.28 @ 4.07–4.33 kHz; 0.035–0.048 | 0.252–0.282 @ 4.07–4.33 kHz; 0.036–0.048 | identical |
| LCL EMT equilibrium at 500 µs | "within 0.0036–0.035 pu" | B2/1.25: 2.04 pu (P = −1.17 pu); A_LCLp: 1.75–2.48 pu | **disagree** (issue 3) |
| LCL twin-vs-map i_q | "0.005–0.065" | 300 µs: 0.005–0.065; 500 µs: 0.037–0.477 | **disagree** (issue 3) |
| O2 table (train J, stable counts, K_ad, hold-out/validation counts) | as `O2_Active_Damping_Design.md` | all 25 rows match the CSV | identical |
| filter sensitivity B2 s8002 nominal/Bc−30/Bc+30/X2−30/X2+30 | 45/36/45/45/42 | same | identical |
| attribution table (N1-A, O1-A, A_C05 … rows) | as `O2_Model_Fidelity_Attribution.md` | spot-checked 20 cells | identical |
| ranking medians N / O under orig, corr, samp | 0.44/0.27, 0.13/0.27, 0.088/0.25 | 0.439/0.265, 0.132/0.265, 0.088/0.246 | agree (rounding) |
| Wang benchmark targets I–III (+Table-I value) | 4/4 match | 4/4 (also with X_c = 0 and k_i ≈ 0) | identical |
| Wang boundary k_p 16/12/9 | 0.216/0.202/0.194 | 0.2157/0.2012/0.1944 | identical |
| Wang boundary, paper's loop structure, k_p → 0.5 | "does not converge to 1/6" | 0.1665 | **disagree** (issue 2) |
| LCL resonances 1225 / 748 / 794 / 837 Hz; C05 629–765 Hz | as doc | 1225 / 747 / 794 / 837 Hz (pu arithmetic) | identical |
| N1_discrete keeps the controller continuous | claimed | confirmed by reading `lifted()`: Φ = expm(A T_s) of the CutM (plant + controller) G matrix | confirmed |

---

## (d) Falsification attempts per major claim

1. **"The protocol was frozen before any optimisation run."** Attempt: compare the hash on disk, file mtimes and the DE log. Protocol sha256 matches; `O1_run.py` mtime 22:43 (before 22:50); `O1_de.log` first result 23:09:08 with wall 876 s → launch ≈ 22:54:30, after the freeze; only the two labelled smoke checkpoints predate it. **Not falsified.** Post-freeze changes are all in the change log and I verified the regression (issue 14).

2. **"The sampled map is exact for the averaged converter and agrees with the independent twin."** Attempt: run the twin on cases the authors never ran at small signal (O1 winners at the fractional 600 µs delay; the O2 i2/K_ad winners), and flip the K_ad sign in the twin only. NRMSE 0.0004–0.037; sign flip produces a limit cycle. **Not falsified.** Caveat: the twin shares the controller equations (stated by the authors).

3. **"ρ(A_d) < 1 with deadbeat states excluded only from damping."** Attempt: read `modes()`; count |z| < 1e-8 eigenvalues (8–17 per case, all buffer/history states) and check ρ uses the full set. **Not falsified.** No algebraic loop: the feed-forward uses the previous period's averaged measurement, the predictor uses `hv[m]`; with m = 0 (the flagged 100 µs case) the new command enters the plant only after computation. **Not falsified.**

4. **"The SCR 5 / 600 µs discrepancy is a branch effect + discrete-controller damping, and averaging is irrelevant at 500 µs."** Attempt: recompute the continuation and the `meas='inst'` ablation. All values reproduce; the twin at 600 µs (10°) gives 482–493 Hz ζ 0.13–0.14 against the model's 0.168, which is at the edge of the 0.03 tolerance (the 0.5° twin run in `O1_alias_emt.csv` gives 0.160). **Not falsified**, with the caveat of issue 7.

5. **"LCL physics are consistent."** Attempt: re-derive the state matrix from KVL/KCL and the resonances. **Not falsified.** Issue 10 is a wording error.

6. **"Active damping goes through the same delay with a consistent sign and consistent i2 sensing in map and EMT."** Attempt: diff `O_emt` vs `N3_emt`, compare with `O_sampled.step`, and test numerically. **Not falsified.**

7. **"Optimisation was fair; no hold-out leakage."** Attempt: check constraints, budgets, bounds, the strongest-SF rule, set overlap and the pre-scan. Identical objective and budget for A–D; strongest SF = A by training median (0.387), as frozen; sets disjoint; pre-scan not used for design selection. **Not falsified.** D's lower training medians are genuine (its feed-forward low-pass moves the worst case into the PLL band). The −inf → −1e6 fix is order-preserving.

8. **"Hold-out endpoints are as reported."** Attempt: recompute from the per-case CSVs and the bootstrap. **Not falsified.** But the endpoint is decided outside the training delay envelope in 39/40 runs (issue 5).

9. **"EMT: ripple cancellation failed and is reported; nsub converges toward the averaged model."** Attempt: read the CSVs. The failure is reported at length and honestly; nsub 50→100→200 halves the switching-vs-twin NRMSE each time toward the twin. **Not falsified** for the L plant. **Falsified for the LCL section's text** (issue 3).

10. **"External benchmark: nothing tuned; boundary not reproducible."** Attempt: reduce the loop to the paper's structure. Nothing tuned (confirmed), but the mapping retains the decoupling term; with it removed the boundary converges to ω_s/6. **The 'not reproduced' statement is falsified in the authors' favour** (issue 2).

11. **"Novelty rows are justified."** Rows 1–7 (established / own corrections) are correctly classified. Row 8 (quantitative near-Nyquist mechanism) is supported. Row 9 (sampled map as the optimisation objective) is stated modestly and is plausible. Row 10 is confounded (issue 1). Row 11 is supported. Row 12 overclaims the band-limited statement (issue 4). Row 13 is correctly marked "not established".

12. **"Documents match the data."** 40+ numbers checked (table (c)): all O1/O2 numbers match; the LCL EMT paragraph and the benchmark explanation do not.

---

## (e) Overclaim check — sentences I consider unsupported as written

1. `O3_EMT_Validation.md`, LCL table: "classification | 18/18 agree (all alive/stable as the sampled model predicts for T_di ≤ 500 µs)" — the sampled model predicts A_LCLp unstable at 500 µs (3 cases), and B2 at SCR 1.25 / 500 µs never reaches the predicted equilibrium.
2. Same table: "equilibrium | B designs within 0.0036–0.035 pu" — B2 at SCR 1.25 / 500 µs: 2.04 pu (P = −1.17 pu, |I| = 1.50 pu, voltage limiter active 97 %).
3. Same table: "twin vs map (i_q) | 0.005–0.065" — 0.037–0.477 at 500 µs.
4. `O3_EMT_Validation.md`: "no divergence, no limit activity except the D design (…): **current limit active**" and "limiter active during the sag for the D design only" — `sw_frac_ilim` = 0 in every row.
5. `O3_External_Benchmark.md`: "It does not converge to 1/6 as k_p decreases: the minimum is 0.190 at k_p ≈ 6, and it rises again for k_p ≤ 2 because the PI integral and PLL dynamics then dominate." — the rise is caused by the retained decoupling term; with the paper's loop the boundary reaches 0.1665 at k_p = 0.5.
6. `O3_External_Benchmark.md`: "Assumptions (stated, not tuned): … there is no predictor and no feed-forward, as in the paper." — incomplete: the dq decoupling term j X_c i_fb and the 690 V base voltage are retained.
7. `O3_Novelty_Assessment.md` row 12 and `O3_Contribution_Selection.md` candidate C: "No robust incremental SSDC benefit … **including in the SSDC's own band (< 100 Hz)**" / "no effect in the SSDC's own band" — the SSDC gain was never optimised for that band (issue 4).
8. `O3_Novelty_Assessment.md` row 10: "**The objective model reverses the design ranking and the reversal generalises.**" — the between-set reversal is produced mainly by the ≤ 2.5 kHz cut (issue 1); "objective model" should read "objective mode set and model".
9. `O1_Optimization_Comparison.md` §3: "under the sampled objective … R_v ≈ 0, f_c 390–500 Hz, g 0.12–0.17" — basin-1 only (issue 8).
10. `O1_Aliasing_Investigation.md` §3 title "the sampled model converges to the continuous model" — per tracked mode only; the global ζ_min does not (issue 7).
11. `O2_Active_Damping_Design.md`: "one physically feasible LCL architecture … is verified in the sampled model, the averaged EMT and the switching EMT within the training envelope" — true at 300 µs; the switching EMT on the LCL plant confirms survival only (the doc says so elsewhere), and the 450 µs envelope edge was not simulated in the EMT at all (300 and 500 µs only).

Sentences I checked and consider **supported**: the O1 primary/secondary endpoints and verdict rule; "T_p sits at its lower bound in 10/10 A and 10/10 B runs"; "stability classification never differs on the L plant"; the Kendall τ table; the O1.3 continuation and averaging tables; the O2 co-design table and filter-sensitivity table; the attribution table; the L-plant EMT table (56/56, NRMSE ranges, nsub and 10 kHz rows); the 4/4 benchmark classification; the V1–V5 verification statements.

---

## Recommendation and rationale

- **SSDC verdict C**: concur. The number is right and the rule was applied as frozen. The interpretation must be narrowed to the global worst-case metric (issue 4); the "SSDC does nothing in its own band" phrasing should go.
- **Contribution verdict 2 (conditional methodological)**: the verified sampled-data objective, its verification chain (twin, T_s continuation, external classification benchmark — and, once issue 2 is fixed, a quantitative external boundary) and the quantified near-Nyquist mechanism are real and, within the authors' focused search, not shown to be prior art. What must change before it can be called validated: (i) disentangle the cut-rule confound (issue 1; one extra 5-seed arm or an honest restatement); (ii) correct the benchmark mapping (issue 2); (iii) rewrite the LCL EMT section from the record and narrow the B2 delay claim (issue 3); (iv) state the delay-extrapolation nature of the endpoint (issue 5); (v) the systematic literature search the authors themselves list (O05, O06, "sampled-data objective in converter controller optimisation").
- **IEEE Access: CONDITIONAL GO** for a manuscript built on candidate A in its narrow form, with the SSDC and the LCL/AD results as supporting material; **NO-GO** for any manuscript whose title or main claim is the SSDC or the LCL active-damping design. No Critical issue was found; the computational work is reproducible to the digit; the five Major issues are documentation and framing problems plus one modest extra computation, not flaws in the method.

Scripts: `r1_endpoint.py` (endpoints), `r2_twin_check.py` (map vs twin, sign flip), `r3_continuation.py` (continuation, averaging, T_s, flags, ρ), `r4_regression_holdout.py` (frozen vs shipped; hold-out CSVs; set overlap), `r5_lcl_500us.py` (LCL EMT at 500 µs), `r6_wang_boundary.py` / `r6b_wang_lowkp.py` (benchmark mapping), `r7_cut_vs_sampled.py` (cut rule vs sampled model). Outputs `r*_output.txt`.

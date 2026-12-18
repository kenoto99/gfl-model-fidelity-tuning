# Phase K Stage 4 — Independent Reviewer Report

**Reviewer role:** independent technical reviewer (power-electronics control, weak-grid stability, numerical methods). I did not produce any part of Stage 4. Every number below is either read from a file in this package (file named) or recomputed by me (scripts in the session scratchpad, `recompute1.py`–`recompute3.py`; marked **[own]**). No optimisation or full battery was re-run.

**Scope:** K4.1–K4.7 reports, the code in `src/`, the results in `results/K/`, the logs in `logs/K/`, against the Stage-3 context (`K_Stage3_Final_Decision.md`, `K_Stage3_Independent_Review.md`).

---

## 1. Spot-checks of reported numbers (reports vs. result files)

| # | Report, statement | File | Result |
|---|---|---|---|
| 1 | K4.1 §3: B0 measured −3 dB 93.0 / 75.3 Hz, tracking peak 2.09 / 5.83, i_d bw 276 / 37 Hz, delay margin 930 / 89 µs | `K4_1_linear_metrics.csv` rows 0–1: 93.013/75.281; 2.090/5.827; 276.5/36.75; 929.9/88.8 | PASS |
| 2 | K4.1 §3: F5z measured bw 49.6 / 28.4 Hz; i_d bw 117 / 27 Hz; S3P 51.7 / 34.1, i_d 151 / 24 | rows 32–33, 30–31: 49.604/28.411; 116.8/26.7; 51.684/34.097; 151.3/23.9 | PASS |
| 3 | K4.1 §3 finding 5: PLL participation 0.37 for F5 at REF | row 16: 0.370 | PASS |
| 4 | K4.1 §4: B3 10° jump REF 14.8 / 72.8 ms / 25 % / 1.9 Hz; i_q step 2.0 / 21.6 / 17 %; WEAK 3.8 / 76.2 / 20 % | `K4_1_td_metrics.csv` rows 36, 40, 46 | PASS |
| 5 | K4.1 §4: F5z i_q step 5.6 / 85.6 / 0 %; F5P 25° settle 36 / 51 ms | rows 196, 157, 163 (35.8 / 50.8) | PASS |
| 6 | K4.1 §5.3: B4 violation at B_min 20/30/45 = 0.25/0.50/0.67; F5 0/0.14/0.43 | `K4_comparators.csv` bw 15.014, 25.849 → (20−15)/20 = 0.25, (30−15)/30 = 0.50, (45−15)/45 = 0.67; (30−25.85)/30 = 0.14 **[own]** | PASS |
| 7 | K4.2 §2: per-seed J, class R: A 0.582/0.580/0.583; ALL 0.785/0.799/0.807; F 0.862 (K 0.06)/0.765 (K 0.00)/0.754 (K 0.28); G 0.823/0.819/0.815 | `K4_opt_best.csv` | PASS |
| 8 | K4.2 §2: class P30: E infeasible 0.165/0.336/0.221 (violation 1.5–2.9); F 0.763 (K 0)/0.726 (K 3.0)/infeasible 0.099; G 0.788/0.525/0.765 | `K4_opt_best.csv` (violations 1.63/2.91/1.50) | PASS |
| 9 | K4.2 §2: G K(1.25) = 0 / 0.5 / 0.9 (R), 2.1 / 0 / 1.7 (P30) | from K0, K1 in `K4_opt_best.csv` with K = clip(K0 + K1(1/1.25 − 0.5), 0, 3): 0, 0.479, 0.9; 2.12, 0 (−0.69 clipped), 1.66 **[own]** | PASS |
| 10 | K4.2 §2: P30A ALL 0.716/0.724/0.657; F 0.673 (0.16)/0.723 (0.77)/0.764 (0.68) | `K4_opt_best_P4.csv` | PASS |
| 11 | K4.2 §1: 66 runs, 66 000 evaluations, 22 876 infeasible, 0 failures, 10 485 CPU-s | sums over `K4_opt_best.csv` + `K4_opt_best_P4.csv`: 66 / 66 000 / 22 876 / 0 / 10 485 **[own]** | PASS |
| 12 | K4.2 §1: convergence 291–1000, median ≈ 890, 2 runs at the last evaluation, "across the 66 runs" | `K4_opt_trace.csv` holds 60 runs: 291–1000, median 891, 2 at the last evaluation; the 6 P30A traces are only in `K4_opt_runs_P4.json` (771–981) **[own]** | PASS (minor: "66" should read "60 + 6") |
| 13 | K4.2 §2: comparators F5 0.419, S3 0.640 (effort 0.557), F5P 0.209, S3P 0.487 (0.562), B4 0.531 (0.752), F5z 0.585, S3z 0.573 | `K4_comparators.csv` | PASS |
| 14 | K4.2 §4 paired table: R F vs ALL +0.055/−0.034/−0.031, hold −0.002/0.000/0.000, strict −0.027; E vs ALL +0.019/+0.011/−0.011, hold +0.075/+0.060/+0.064, strict +0.036; P30A +0.040/+0.007/+0.016, hold +0.025/+0.014/−0.003, strict −0.064 | `K4_Statistical_Comparison.csv` rows 22, 23, 30 | PASS |
| 15 | K4.3 §2 hold-out table: R ALL 0.614/0.601/0.587; E 0.689/0.662/0.651; P30 G 0.691/0.601/0.417; P30A ALL 0.558/0.548/0.498, F 0.583/0.562/0.494 | `K4_Statistical_Comparison.csv` | PASS |
| 16 | K4.3 §2: 71 designs, 192/192 stable (300/300 for G); comparators 0.455/0.422/0.510/0.215/0.523 | `K4_holdout_summary.json`: 71 entries, no design with stable < n **[own]** | PASS |
| 17 | K4.3 §3.1 outcome counts: 2025 runs; class R 72/75 (wrong_equilibrium ×3); P30 ALL/F 72/75 (V3); G P30 75/75; C_g+Rv P30 60–66; S3P 69/75; 30 rows relabelled | `S4_td_runs.csv` value counts **[own]**: identical; wrong_equilibrium = 30 | PASS |
| 18 | K4.3 §3.2: P settles at −0.17 pu, voltage limit active 93 % | `S4_td_runs.csv`: final_op_error −1.1246 (P_eq 0.952), frac_voltage_limit 0.9332 | PASS |
| 19 | K4.3 §3.3 peak-ΔP table (all 15 rows × 5 columns checked) | `K4_Results_Comparison.csv` / `S4_td_runs.csv` max over noise seeds, e.g. ALL P30A V3 0.966, F P30A 0.527, G P30 V6 0.356/0.17, S3P V6 0.649 | PASS |
| 20 | K4.3 §3.1: clip fractions B4 1.01 %, E\|P30 0.85 %, S3P 0.82 %, E\|R 0.76 %, S3 0.43 %; current limiter ≤ 1.7 % | `S4_td_runs.csv` max per design: 0.0101/0.0085/0.0082/0.0076/0.0043; B4 0.0172 | PASS |
| 21 | K4.4 §3: ALL R V5 1.211 → 0.117 (no limits); B4 V6 0.451 → 0.361 (no clip) / 0.555 (clip 0.05); S3 V6 0.403 → 0.399 / 0.496; G P30 V6 no-K-rate 0.307; V17 T_rep = 0 0.342 | `K4_4_ablation.csv` | PASS |
| 22 | K4.4 §3: ALL P30 V3 diverges with I_peak 1.24 (limits) / 1.19 (no limits) | `K4_4_ablation.csv` rows 12, 120: 1.2407 / 1.1943 | PASS |
| 23 | K4.4 §3 item 2: "every design's peak falls by a factor 2–4" with limits removed (V5) | F5: 0.262 → 0.142 = 1.8× | FAIL (minor; 1.8–3.9) |
| 24 | K4.5 §4 loop-margin table (all 6 rows) | `K4_5_loop_margins.csv` | PASS |
| 25 | K4.5 §4/§5: crossover "reproduced within 25 %" at E = 1 | 7.553 Hz vs 6 Hz = +25.9 % (ζ 0.707, 12 Hz) | FAIL (minor; "within 26 %") |
| 26 | K4.6 §1: Padé-3/5/7/9 max ζ error 9.8e-5 / 5.2e-8 / 4.0e-12 / 7.9e-12; 156 cases; all stable | `K4_6_pade_exact.csv` **[own]**: 9.81e-5 / 5.17e-8 / 4.05e-12 / 7.93e-12; max Re = −2.0 | PASS |
| 27 | K4.6 §2: AP counts consistent 156/156 on both contours; 3–5 roots in Re s > −100 | `K4_6_pade_exact.csv` **[own]** | PASS |
| 28 | K4.6 §3: 1870 artefacts, none in band, 62 Hz–90 kHz, ζ ≥ 0.037 | `K4_6_artefacts.csv` **[own]**: 1870; in_band all False; min \|λ\|/2π = 1503 Hz; f 61.9–90 070 Hz; ζ min 0.037 | PASS |
| 29 | K4.6 §6: discrete cross-validation max rel. peak difference 1.7 % / 6.6 % / 22 %, IAE 1.2 / 2.2 / 4.6 %, 24/24 alive; mode-damping median 0.002, outliers 0.18 / 0.28; max pointwise 0.042 pu | `K4_6_discrete_xval.csv` **[own]**: 1.74 / 6.64 / 22.1 %; 1.2 / 2.2 / 4.6 %; median 0.0021, outliers 0.184 / 0.276; 0.0418 | PASS |
| 30 | K4.6 §6: at 400 µs "22 % (one case; median 0.4 %)" | **[own]**: 8 of the 24 pairs at 400 µs exceed 10 % (all eight 10° phase jumps: 11.8–22.1 %, median of the phase-jump cases 13.3 %); the 400 µs median is 0.78 %; 0.42 % is the median over all 72 pairs | **FAIL** (misleading) |
| 31 | K4.7 Q1: in the P classes the co-optimised SSDC changes the training median by "−0.02 to −0.03" | `K4_Statistical_Comparison.csv`: P30 −0.022, P45 −0.033, **P20 +0.020** | **FAIL** (P20 omitted) |
| 32 | K4.7 Q1: hold-out best-vs-best "+0.03 to +0.05" in the P classes | P30 +0.029, P20 +0.053, P45 +0.053, P30A +0.025 | PASS (rounding) |
| 33 | `K4_Results_Comparison.csv` consistency with `K4_opt_best*.csv`, `K4_holdout_summary.json`, `S4_td_runs.csv`, `K4_6_*.csv` (J, hold-out, td counts, peak tables, Padé error, AP flags, discrete-xval maxima) | cross-read for all 27 rows **[own]** | PASS |

**Tally: 30 PASS, 4 FAIL** (two minor wording/rounding, one misleading statistic in K4.6 §6, one omission in K4.7 Q1). No transcription error that changes a conclusion was found.

## 2. Independent recomputations

| Quantity | Reported | Recomputed [own] | Agreement |
|---|---|---|---|
| Training J of F_ALL+SSDC\|P30A s33 via `K4_2_optimize.evaluate(full=True)` | 0.7636, effort 0.200, violation 0 | 0.7636, 0.2002, 0 | exact |
| Class-P metrics of the same design (`classP_metrics`): PLL bw / peak / i_q rise–settle5 REF, WEAK / i_d bw REF, WEAK | 31.60 Hz / 1.053 / 4.0–6.5, 6.25–9.0 ms / 127.3, 94.1 Hz | 31.604 / 1.053 / 4.0–6.5, 6.25–9.0 / 127.285, 94.093 | exact |
| Training J of ALL_SSDCfree\|R s33, E\|R s22, G\|P30 s11 | 0.8072 / 0.8260 / 0.7885 | 0.8072 / 0.8260 / 0.7885 | exact |
| Hold-out min ζ (binding group H1, 54 cases) of ALL\|R s33 and F\|P30A s33 via `K4_3_validate.mk` | 0.6013 / 0.5828 | 0.6013 / 0.5828, both at SCR 1.10, 600 µs | exact |
| Exact-delay ζ_min vs Padé-5 at SCR 1.25, 600 µs (`K3_model.exact_eval`) | K4.6 §5: ALL\|R 0.623, F\|P30A 0.601; Padé-5 error ≤ 5.2e-8 | 0.62347308 (Padé-5 0.62347308, diff 3e-13); 0.60103263 (diff 5e-13); critical exact root −614 ± j2π·122.6 Hz and −581 ± j2π·123.0 Hz | exact |
| 25° phase jump, ALL\|R, SCR 1.25, 2 s, limits ON (noise seed 7) | wrong_equilibrium, P → −0.17 pu, voltage limit 93 % | alive, P_final −0.173 pu, peak \|ΔP\| 1.211, voltage limit active 90 % of the 2 s horizon | confirmed |
| Same, limits OFF | settled, peak 0.117 | P_final 0.952, peak 0.117 | confirmed |
| 20 % sag at SCR 1.25, P30A pair (best seeds), 2 s | ALL 0.966 / F 0.527 | 0.955 / 0.526 (2 s horizon) | confirmed |
| **20 % sag at SCR 1.25 for the OTHER P30A optimiser seeds, 3 s** | not run by the authors | ALL s11 (J 0.716): **diverged** at 0.288 s; ALL s33 (J 0.657): settled, peak **0.470**; F s11 (K 0.16): 0.547; F s22 (K 0.77): 0.600 | new |
| **upf sag (V20) for the other P30A seeds** | not run | ALL s11 0.478, ALL s33 **0.309**; F s11 0.355, F s22 0.367 (battery: ALL s22 0.405, F s33 0.332) | new |

The two new rows matter: the "10–45 % smaller excursions" of K4.3 §3.3 is a best-training-seed pair. Across optimiser seeds the SSDC-free P30A designs span 0.470–0.966 pu (one diverges) and the SSDC designs 0.527–0.600 pu on the 20 % sag; on the upf sag the SSDC-free span (0.309–0.478) brackets the SSDC span (0.332–0.367). An SSDC-free seed has the smallest excursion in both scenarios. What may survive is a difference in spread/survival (F 3/3 vs ALL 2/3 on V3), which with three seeds is not evidence.

## 3. Fairness and methodology audit

**Equal budgets and convergence.** 1000 evaluations with a population of 24 is ≈ 41 DE generations for 5–12 dimensions. The authors state that no run converged; the traces quantify it [own, `K4_opt_trace.csv`, `K4_opt_runs_P4.json`]: between evaluations 500 and 1000 the best-so-far still rose by 0.03–0.12 (ALL), 0.07–0.16 (F, feasible runs) and 0.03–0.23 (G); in the last 200 evaluations by 0.006–0.026 (ALL), 0.011–0.053 (F), and in class P30A by 0.001–0.052 (ALL) and 0.052–0.063 (F). **The resolution of every training comparison is therefore ≈ 0.05 in ζ, the same size as every reported difference.** Two consequences follow. (i) F\|R s11 (K = 0.06, effort 0.006, i.e. an SSDC-free design in all but name) reached J = 0.862, above every ALL seed (≤ 0.807); since ALL's search space contains that design, the ALL runs are at least 0.055 short of their optimum. (ii) The authors' reading that "the optimiser switched the SSDC off" demonstrates absence of benefit is not justified: F\|R s22 landed at K = 0 with J = 0.765, *below* ALL's worst seed, which is a budget-starved local optimum, not a verdict on the SSDC. The symmetric statement is the only defensible one: **this study cannot detect an SSDC benefit or penalty smaller than about 0.05 in J_rob**, and none larger was found. The equal-evaluation budget is fair in the accounting sense but, with 41 generations, it handicaps the 11–12-D architectures more than the 5–8-D ones; that is acknowledged in K4.2 §1 but not carried into the conclusions of K4.7.

**Class P definition.** P1 (SDLWindV 30/60 ms) is published; the ±5 % band is an assumption and is labelled as such. P2 (30 Hz measured in-grid bandwidth at SCR 3.0) rests on one paper's avoidance band and is correctly treated as a sensitivity (20/30/45). P3 (M_T ≤ 2) is a loop-shaping convention. P2/P3 are checked only at the strongest grid (SCR 3.0) although K4.1 shows the measured bandwidth falls 20–50 % at SCR 1.25; a P-class design can therefore be a 20 Hz PLL in the weak grid. **P4 (actuator bandwidth ≥ 50 Hz) is post hoc relative to the declaration:** `K4_config.json` (09:46) lists R/P30/P20/P45 only; `K4_2_optimize.py` and `K4_2_sensP4.py` were modified at 09:55, nine minutes after the main optimisation started, and the sensitivity run finished at 11:16. The docstring says P4 was added "before any K4.2 result was examined"; this is plausible from the timestamps (the first effort-constrained runs take 160–270 s each) but cannot be verified, and the config file was never updated. The physical motivation (the current loop is the actuator of any damping signal) is sound and K4.1 finding 4 is a genuine discovery; but P30A is one of five classes, it is the one in which the SSDC did best, the 50 Hz threshold is an assumption, and its gains (+0.040/+0.007/+0.016) are inside the late-stage drift of the optimiser. It must be reported as an exploratory class, not as "the one regime in which a small, consistent training benefit ... appears".

**Class R.** Every class-R design, SSDC or not, locks onto a saturated equilibrium under the 25° jump (confirmed [own]). The authors are right that this makes class R unusable as a product class; it also means that the E-architecture result (the only seed-robust hold-out advantage, +0.036 under the strict test) is a result about designs that fail a grid-code test, and that the class-R training/hold-out comparisons carry no engineering weight. Note that the failure mechanism (slow PLL plus converter-voltage saturation, no PLL freeze or LVRT current logic) is a known one and partly a modelling choice: the simulator has no LVRT current-injection logic and no PLL anti-windup, so "class R fails" is a statement about this controller family, not about slow PLLs in general.

**Architecture E.** E is feasible only in class R and its +0.06 hold-out advantage comes with an inner loop that the ablation shows depends on the SSDC (J 0.826 → 0.52–0.57 when K is set to 0). F, whose search space contains E, did not find E's region within budget — another sign of budget starvation rather than evidence either way.

**SSDC-free competitor set.** The Stage-3 reviewer's list (PLL-internal frequency damping, higher-order/notch prefilters, impedance-reshaping feedback, Smith predictor) was not implemented; the set remains {g, first-order PLL filter, R_v, derivative predictor}. The scheduled-gain competitor exists only on the SSDC side (G). The conclusion "SSDC-free measures reproduce the damping" is therefore established against a weaker competitor set than requested, which strengthens rather than weakens a negative verdict on the SSDC.

**Predictor horizon.** T_p is bounded 50–600 µs and 14 of the 18 ALL/F/G winners in R/P30/P30A sit at 580–600 µs, including designs whose training delays are 100–450 µs. The predictor is being used as a generic lead element and is bound-limited; it affects both sides equally, but the physical meaning of a 600 µs horizon with a 100 µs delay deserves a sentence, and the hold-out's ±30 % T_p error is the only test of it.

**Effort constraint on all 25 cases.** Correct and an improvement on Stage 3 (4 cases). It is a constraint on the SSDC side only, by design; the Stage-3 SSDC comparators (S3, S3P, B4) become infeasible under it, which is disclosed.

**Comparators with T_p = 300 µs fixed.** The label is explained (K4.1 §1). It removes the perfect-delay-knowledge advantage of Stage 3, but the comparators were not allowed to re-choose T_p whereas every Stage-4 design chose ≈ 600 µs; S3 loses 0.14 on hold-out for this reason. "Every Stage-4 ALL design beats every Stage-3 comparator" is therefore partly a T_p/objective artefact and should be labelled as such.

**Mid-task corrections (K4.3).** (1) The loss-of-synchronism detector: the original compared δ with δ(0), so a +0.5 Hz offset "diverged" at ≈ 2 s for all 81 V10 runs (`logs/K/K4_3_td.log` shows exactly that); the fix (`K_sim4.py` lines 142–143, angle relative to the unwrapped grid phase) is correct and V10 was re-run for every design (`K4_3_rerunV10.log`). Legitimate and disclosed. (2) `wrong_equilibrium`: before the rule, the first battery labelled the class-R 25° runs "settled" (log: class-R designs 72/75 with only V10 failures); the rule (|P_final − P_eq| > 0.05) changed exactly 30 rows. Legitimate, disclosed, and confirmed at three time steps (`S4_td_convergence.csv`: P_end −0.17276 at 25/12.5/6.25 µs). (3) **The `C_` prefix collision is not disclosed in the report.** The TD battery contains all three seeds of C_g+Rv in classes R and P30 (6 designs instead of 2) because an earlier `best_designs()` treated the architecture label as a comparator prefix; the current code (`"|" not in k`) is fixed. I verified that the extra designs only add runs: the best C_g+Rv seeds (R s11, P30 s22) are present, the hold-out statistics are built per architecture label and are unaffected, and `K4_Results_Comparison.csv` picks the correct seed keys. Benign, but it should be stated, as the table entry "(3 seeds)" is otherwise unexplained.

## 4. K4.5 (benchmark)

The gate verdict (NOT COMPLETED) is correct. Refusing to transcribe Eq. (1)–(2) from a text-extracted accepted manuscript is reasonable; a guessed SISO expression would not be a benchmark. The provenance table is the most useful artefact of the task. Two overclaims: "crossover reproduced within 25 %" is 26 % at (E = 1, ζ 0.707, 12 Hz), and the crossover sitting at ω_OL,PC is largely a consequence of the published PI design rule (T_i·ω_CL ≈ 1, k_i → 6 Hz), so it is a consistency check of the parameter transcription, not a reproduction of a dynamic result. The decisive published contrast (11 Hz unstable / 14 Hz stable at the published operating point) is **not** reproduced: at E = 1.0 all ten cases are unstable with phase margins of −6° to −67°. The honest reading is that the J3 model disagrees qualitatively with the paper at the stated operating point and agrees only at an unpublished E ≈ 1.02–1.04; the report says this. The phase-margin sign check against eigenvalues (30/30) is an internal-consistency check, not validation.

## 5. K4.6 (numerics)

Padé-5 vs exact-delay roots (≤ 5.2e-8), the Jacobian step study, the artefact census (all 1870 Padé chains at |λ|/2π ≥ 1503 Hz) and the feed-through handling (first 5 ms excluded from the linear-vs-nonlinear step comparison; Class-P proxies validated against nonlinear runs to ≤ 1.2 ms) are sound. Two reservations. (a) **The argument-principle contour at σ = −100 s⁻¹ does not cover the family that sets ζ_min in the long-delay cases.** The critical exact root at 600 µs is at −581 ± j2π·123 Hz (F\|P30A) and −614 ± j2π·123 Hz (ALL\|R) [own], far outside Re s > −100; the report's own bound (ζ < 100/(2πf)) admits this, but the sentence "a poorly damped root missed by the Padé seeds would have been detected" is true only for ζ < 0.13 at 123 Hz. A missed root with ζ ≈ 0.3 at 100 Hz would not be detected. A second contour at σ ≈ −ζ_min·ω (≈ −600 to −1500 s⁻¹) is needed before "complete" can be claimed for the delay-driven family. (b) The discrete cross-validation is honestly labelled as model-form cross-validation, but §6 understates the 400 µs result (see check 30): all eight 10° phase-jump pairs differ by 12–22 % in peak ΔP, so the continuous idealisation is already quantitatively off at T_s = 400 µs for phase events. The matrix-pencil mode comparison (median 0.002 on 46 pairs) is reliable except for near-aperiodic responses, as stated. The family labels in §5 are, as the authors say, eigenvalue-distance matching and remain ambiguous near switches.

## 6. Code audit for comparison-biasing defects

Read: `K4_2_optimize.py`, `K4_model.py`, `K_sim4.py`, `K4_3_validate.py`, `K4_3_relabel.py`, `K4_3_rerunV10.py`, `K4_4_ablation.py`, `K4_6_numerics.py` (part), `K4_5_benchmark.py` (part), `K4_7_results_table.py`.

- `evaluate`: penalties are applied symmetrically (limits 1/case; Class P 10× normalised violation) and the effort constraint only to SSDC architectures, as declared. Exceptions return −5.0 with `failed=True` (n_failed = 0 in all 66 runs), so failures cannot become passes. The effort is skipped when K = 0.0 exactly (`p.get("K",0) > 0`), which is correct (u ≡ 0).
- `params_to_kw(p, scr)`: for G the static gain K(SCR) is evaluated per training case with the true SCR and per hold-out case with `scr_err`; `classP_metrics` evaluates G at SCR 3.0 (REF) and 1.25 (WEAK) with the corresponding scheduled gains. Consistent.
- `K_sim4`: the scheduled gain uses the SCR delayed by T_rep, scaled by (1 + scr_err), rate-limited; the current limiter removes the SSDC contribution before the PI (reactive priority); back-calculation anti-windup acts on the voltage limit only. Divergence rule |Δω| > 0.2 pu for > 20 ms (persist = 0.02 in `_td_chunk`, not 0 as the K4.4 docstring implies), |i| > 5, or |δ − δ0 − θ_g| > 2π. No asymmetry between architectures.
- `post_condition` / P_eq: the post-event equilibrium is solved with the converter's actual references (pre-event dispatch plus any step), at the post-event SCR; for SCR ramps/steps `scr_v[-1]` is used. Correct. For the `vmeas` scenario the P_eq is computed without the measurement error, which is the right physical reference (P/Q from true voltages).
- `K4_7_results_table.py`: `peak_dP` for the wrong-equilibrium runs (1.21 pu) is included as a number in the CSV while the K4.3 table prints "wrong eq."; fine, but a reader of the CSV alone may mistake 1.21 for a survived excursion.
- `S4_` vs `K4_` prefixes: explained (`K4_td_*` belongs to the Stage-2 feed-forward ablation); no file collision found.
- No bug was found that biases the SSDC/SSDC-free comparison in either direction.

## 7. Verdicts on the seven questions of K4.7

| Q | Authors' answer | Reviewer | Evidence |
|---|---|---|---|
| Q1 damping at identical requirements | no robust improvement; small conditional one in P30A | **PARTIALLY AGREE** | Agree: no seed-robust gain in any class (strict test negative for F in every class). Disagree with "consistent" for P30A: +0.040/+0.007/+0.016 is inside the 0.03–0.06 late-stage drift of the F runs; hold-out worst −0.003; P20 median is +0.020, not "−0.02 to −0.03". The correct statement is "undetectable at the study's ≈ 0.05 resolution". |
| Q2 large-signal under limits | yes, modestly, in P30A and for G in P30 | **DISAGREE** | Single best-seed pairs. My seed check: ALL\|P30A s33 has the smallest 20 % sag (0.470) and upf-sag (0.309) excursions of all six P30A designs; ALL s11 diverges. G\|P30's 75/75 is one design (its s22 twin has K = 0 and J 0.525, untested). Survival 3/3 vs 2/3 is not evidence. |
| Q3 minimum stable SCR | not shown | **AGREE** | 192/192 stable for every design; test set does not resolve it. |
| Q4 robustness to ζ_PLL, delay, feed-forward | not robust | **AGREE** | +0.19 → +0.05 → −0.005…+0.04 across Stage 3 → Stage 4. |
| Q5 simpler SSDC-free equivalent | yes for damping; not for the large-signal margins | **AGREE on damping; the exception is not established** (see Q2). Note the competitor set is still the Stage-3 set; the stronger competitors requested by the Stage-3 review were not implemented. |
| Q6 reproducible trade-off / novelty | reproducible trade-off, novelty not shown | **AGREE** | K4.1 finding 4 (damping-optimal designs with 24–30 Hz actuator bandwidth) and the saturated-equilibrium failure are reproducible within the model (confirmed [own]); the latter is a known mechanism and depends on the absence of LVRT/PLL-freeze logic. |
| Q7 independent benchmark | no | **AGREE** | K5 gate not completed; the base case disagrees qualitatively with the paper at E = 1.0. |

## 8. Recommended final verdict

**C — SSDC incremental benefit NOT SUPPORTED** (within this model and this study design). Justification: after fair co-optimisation the only positive signals are (i) a class-R fixed-SSDC hold-out gain in a class whose every member fails a grid-code phase jump; (ii) a P30A training gain inside the optimiser's own drift, with a negative worst-seed hold-out; (iii) large-signal excursion reductions that do not survive a check across optimiser seeds; (iv) a single scheduled design surviving two scenarios, requiring an SCR estimator. None of these is reproducible in the sense the project itself defined (seed-robust, same requirements, same budget). "Not supported" is not "disproved": the study's resolution is ≈ 0.05 in ζ and the competitor set is incomplete, so a benefit of that size in either direction remains undetermined. I disagree with the authors' residual "conditional in P30A" (K4.7 §3) because the condition is a post-declaration class, a best-seed pair, and a difference smaller than the method's noise.

**Readiness: REFRAME RESEARCH CONTRIBUTION.** The defensible content is the specification/co-design method (measured in-grid PLL bandwidth replacing f_n, robust training set, effort limit on all cases, exact-delay verification), the actuator-bandwidth trade-off of K4.1, and the negative result itself (a carefully controlled null result on supplementary damping for grid-following converters, against jointly re-tuned inner loops). A manuscript on the SSDC advantage would not be supported. Further validation (benchmark, EMT/discrete, stronger competitors) is required for the method paper as well, but the first step is the reframing. No global-optimality, quantum-advantage or submission-readiness claim is supported, and finite-window survival in the nonlinear battery is not asymptotic stability.

## 9. Required corrections (ranked)

1. **K4.3 §3.3, K4.7 Q2/§3/§4:** label the P30A large-signal comparison as a single best-seed pair; either run the battery for all P30A seeds or report the reviewer's seed results (ALL s11 diverges on V3; ALL s33 0.470/0.309 vs F 0.527–0.600/0.332–0.367) and withdraw "10–45 % smaller excursions" as an SSDC property.
2. **K4.2 §3, §6, K4.7 Q1:** replace "the optimiser switched the SSDC off" as evidence with a resolution statement: report the best-so-far gain in the last 200/500 evaluations per run (0.01–0.06) and state that no difference below ≈ 0.05 is resolvable; note that F\|R s11 (K ≈ 0) exceeding every ALL seed proves ALL is ≥ 0.055 from its optimum.
3. **K4.2 §1, K4_config.json:** disclose that P30A/P4 was added after the declared configuration (file timestamps 09:46 vs 09:55), add it to the config record, and label P30A exploratory (one of five classes).
4. **K4.6 §6:** correct "22 % (one case; median 0.4 %)" to "8 of 24 pairs at 400 µs exceed 10 % (all 10° phase jumps, 12–22 %); median 0.8 % at 400 µs, 0.4 % over all 72 pairs".
5. **K4.7 Q1:** "−0.02 to −0.03 at the median" → "−0.03 to +0.02" (P20 is +0.020).
6. **K4.6 §2:** qualify completeness: the critical root family at long delays (Re ≈ −580 to −610 s⁻¹ at 123 Hz) lies outside the −100 s⁻¹ contour; add a deeper contour or restate the guarantee.
7. **K4.3:** disclose the `C_` prefix collision as the reason for six C_g+Rv designs in the battery and that it was benign; state that the first battery had labelled the class-R 25° runs "settled" before the rule.
8. **K4.5 §4/§5:** "within 25 %" → "within 26 %"; state that the crossover location follows from the published PI design rule and is a transcription check.
9. **K4.2 §2, K4.3 §2:** label the Stage-3 comparator numbers (T_p fixed at 300 µs) as handicapped relative to Stage-4 designs that chose T_p ≈ 600 µs.
10. **K4.4 §3:** "factor 2–4" → "1.8–3.9"; K4.4 §1/K4.3: state persist = 20 ms in the divergence rule.
11. **K4.2 §1:** "across the 66 runs" → 60 runs in `K4_opt_trace.csv` plus 6 in `K4_opt_runs_P4.json`.
12. **K4.1 §5.3 / K4.2:** state that P2/P3 are enforced at SCR 3.0 only and that the measured bandwidth of the P-class winners at SCR 1.25 is 20–50 % lower.

## 10. Recommended further work (ranked)

1. Run each decisive pair (ALL vs F, R-free classes) to a plateau (e.g. 5000–10 000 evaluations or until the best-so-far changes < 0.005 over 1000 evaluations) with ≥ 5 seeds, and report distributions, not best/median/worst of three.
2. Run the nonlinear battery for every seed winner of the decisive classes, so that large-signal claims are seed-robust by construction.
3. Implement the SSDC-free competitors requested in Stage 3: PLL-internal frequency damping (the direct analogue of the SSDC), notch/second-order prefilters, impedance-reshaping feedback, a Smith predictor with mismatch; and an SCR-scheduled SSDC-free design to pair with G.
4. Enforce P2/P3 at SCR 1.25 as well, or justify REF-only; test B_min at the weak grid.
5. Add LVRT current-injection logic and a PLL freeze/anti-windup under voltage saturation, then re-test the 25° jump; otherwise the class-R failure is a property of the missing logic as much as of the slow PLL.
6. Argument-principle contour at σ ≈ −ζ_min·ω_max per case; eigenvector-based family matching in the branch tracking.
7. Discrete-time controller with PWM/EMT plant for the nominal 200 µs sampling, since phase-jump responses already differ by 12–22 % at T_s = 400 µs.
8. A benchmark with published eigenvalues or the authors' model for Wu et al.; until then every result is "validated within the stated model".
9. Release T_p's upper bound (or justify 600 µs physically) and report the sensitivity of both sides to it.

---

**Summary.** 30 PASS / 4 FAIL on 34 spot-checks (one misleading statistic, one omission, two minor). Verdicts: Q1 PARTIALLY AGREE, Q2 DISAGREE, Q3 AGREE, Q4 AGREE, Q5 AGREE (damping) / exception not established, Q6 AGREE, Q7 AGREE. Final: **C — NOT SUPPORTED**; **REFRAME RESEARCH CONTRIBUTION**.

---

## Author response (added after the review; the reviewer's text above is unchanged)

All 12 required corrections were applied to the reports; corrected passages are marked "(review correction n)" or "after the independent review". In addition, correction 1 was met by running the nonlinear battery for the remaining P30A seeds (`src/K4_3_td_P30A_allseeds.py`, K4.3 §3.4), which confirmed the reviewer's finding (ALL s11 diverges on the 20 % sag; ALL s33 has the smallest excursions of the six P30A designs). The reviewer's final verdict (C) and readiness assessment (REFRAME RESEARCH CONTRIBUTION) are adopted in `K4_FINAL_DECISION.md`.

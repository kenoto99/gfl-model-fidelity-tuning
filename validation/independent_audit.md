# Independent adversarial audit: "Hybrid quantum-classical VQLS-based adaptive BESS damping controller" (Phase D–F package)

Auditor scope: `/home/claude/pkg` (read-only). Independent checks were run from a scratch copy (`/tmp/audit/src`, `/tmp/audit/results`) with `python3 -I`. The audit scripts are `/tmp/audit/chk_vqls.py`, `/tmp/audit/chk_fixed.py` and `/tmp/audit/chk_fixed2.py`; the remaining checks were inline one-liners whose outputs are quoted below.

**Bottom line.** The package is unusually candid about the quantum component, and most of the numbers I spot-checked are correct. It still has three problems:

1. It reaches the right negative verdict on VQLS for a partly wrong reason.
2. It misses the most damaging finding: on this model, one *fixed*, properly tuned SSDC beats the adaptive and scheduled designs. So the "two-parameter modal design method" claimed as the real contribution is not the source of any benefit.
3. Several pieces of evidence it cites do not exist in the package.

Recommendation (ranked): **(1) REFRAME THE RESEARCH CONTRIBUTION**, **(2) ADDITIONAL VALIDATION REQUIRED**, **(3) RECONSIDER THE TARGET JOURNAL** if the quantum framing is kept. **Not** PROCEED TO MANUSCRIPT.

---

## CRITICAL

### C1. A single re-tuned *fixed* SSDC meets the specification everywhere and dominates the adaptive and scheduled designs. The "fixed SSDC" baseline is a straw man.

**Evidence (NEWLY COMPUTED by the auditor with the package's own code: `metrics.tracked_modes`, `modal_summary`, `phaseF.eval_modes`, `phaseF.sim_td`, `phaseF.gain_margins`).**

- **The schedule's own SCR 1.25 node, θ = (1.034, −4.10°), used as a constant controller.**
  - ζ_P/ζ_C at each SCR:

    | SCR | ζ_P | ζ_C |
    |---|---|---|
    | 1.25 | 0.550 | 0.400 |
    | 1.4 | 0.566 | 0.455 |
    | 1.6 | 0.572 | 0.515 |
    | 2.0 | 0.570 | 0.602 |
    | 3.0 | 0.555 | 0.722 |

  - It meets the spec at every SCR from 1.25 to 3.0, with damping equal to or higher than the adaptive design at every point.
  - Robustness grid (same 100 perturbations as F §5): spec met in 55/100 cases, 1 unstable case. The adaptive/scheduled nominal design meets 27/100 with 2 unstable.
- **A coarse min-max search over constant θ (K 0.9–1.8, φ −15…15°) finds θ = (1.30, −15°).**
  - Nominal: min ζ_P = 0.591 and min ζ_C = 0.455 over SCR 1.25–3.0, i.e. a margin of ≥ 0.04 above both targets.
  - Upper gain margins: 2.88, 3.50, 6.02 and 10.18 at SCR 1.25, 1.4, 2.0 and 3.0. The adaptive design has 2.71, 2.88, 3.15 and 3.25.
  - Robustness: spec met in 85/100 cases (adaptive 27/100). Unstable only at 5 ms delay, at SCR 1.25 and 1.4, which is the same as the adaptive design.
  - Nonlinear 3 % sag:

    | SCR | peak ΔP fixed (1.30, −15°) | peak ΔP adaptive | settling fixed | settling adaptive |
    |---|---|---|---|---|
    | 1.25 | 0.0713 | 0.0706 | 0.0162 s | 0.0194 s |
    | 2.0 | 0.0455 | 0.0536 | — | — |
    | 3.0 | 0.0384 | 0.0486 | — | — |

    IAE is equal or lower at every tested SCR.

**Consequences.**

- E §1 ("benefit over the fixed controller comes from the controller-design method"), F §7 attribution (i)–(ii) ("improvements … come entirely from the two-parameter modal design method"), and the "fixed SSDC 0/5" counts in E §1 and F §1 are artefacts. The fixed baseline is the Phase B controller (K = 0.825, φ = 0), which was never designed for ζ_P = 0.55.
- On this model, neither adaptation nor scheduling is needed. The adaptive design is also *worse* than a robust fixed design, because its equality setpoint on ζ_C actively removes damping at strong grids (C3).

**Fix.**

- Add a robust fixed-gain baseline: min-max over the SCR range, or H∞/structured-singular-value or multi-model pole placement, designed with the same model information.
- Report a damping/margin-versus-SCR curve for it alongside the others.
- Any claim for adaptation must be made against that baseline.

### C2. The "shots^(−1/4)" explanation and the "~10⁹ shots" headline attribute an optimiser artefact to VQLS.

**What the package says.** D §1, §6 and §7.2, and UNRESOLVED #2, state that a variational loop "converges as ≈ shots^(−1/4)" and "would need about 1.2e+09 shots per circuit".

**Why this is the optimiser, not VQLS.**

- This is a property of *COBYLA/Nelder–Mead comparing single noisy cost values with ~15–20 evaluations*. Data: median nfev 15–19 for COBYLA at every shot count (`phaseD_seed_runs.csv`).
- For a one-parameter ansatz, N(α) and D(α) are first-order trigonometric polynomials. A standard VQA optimiser that exploits this (Rotosolve / Nakanishi–Fujii–Todo sequential minimal optimisation, or parameter-shift gradient descent with averaging) recovers shots^(−1/2).
- The package's own "diagnostic direct estimator" (slope −0.49) is essentially such an analytic step. It is not "NOT a variational algorithm" in any deep sense, but it *does* contain a classical 2×2 solve G y = w (`vqls_solver.direct_estimator_solve`, line 280), so it is not a quantum solver either.
- The large sampled errors also come from the known VQLS cost-to-error amplification, ‖x − x*‖² ≲ κ²·C. This is visible in the data: the first sampled run in `phaseD_seed_runs.csv` stops at an α ≈ π away from α* (solution direction orthogonal to the true one) with exact cost only 0.31. The landscape is flat because κ ≈ 5.7. The report never mentions this mechanism.

**Fix.**

- Re-state the result as "COBYLA/NM on a noisy global cost", or add a structure-aware optimiser (Rotosolve/SPSA with averaging).
- Report total shots per solve, not shots per circuit.
- Explain the κ² amplification.
- Remove the 1.2e9 extrapolation, or give it with a fitted-slope CI. It extrapolates 17× beyond the largest run from 7 medians with a post-hoc chosen fit range: the all-points slope is −0.28, which gives 7.8e8 from the fit line versus 1.16e9 from the last point.

### C3. The design objective is ill-posed and drives the comparison.

- `bridge.build_system` uses r = (ζ_P* − ζ_P, ζ_C* − ζ_C), a 2×2 square system with **equality** targets.
- The spec in `phaseE.spec_met` is an **inequality** (ζ ≥ target − 2e-3).
- Effects:
  - The adaptive controller deliberately lowers ζ_C from 0.74 to 0.40 at SCR 3.0, and its upper gain margin from 10.2 to 3.25 (F §3).
  - Every adaptive design sits exactly on the boundary, so robustness "spec met" is ~50 % by construction. F §5(a) admits this.
- The package acknowledges the issue (UNRESOLVED #4) but still reports "spec met" counts as headline results (E §1, F §1.1, F §7).

**Fix.** Use an inequality or active-set (or max-min-damping) formulation. That changes the linear-algebra subproblem: it becomes an LP/QP, not a square solve, which further undermines the VQLS motivation.

---

## MAJOR

### M1. Cited reproducibility and review evidence is missing from the package.

| Cited in | Item | Present? |
|---|---|---|
| README, CHANGELOG, F §9 | `validation/dev_run_results.tar.gz` | **No** (no `validation/` directory) |
| VERIFICATION_CHECKLIST "Rep", CHANGELOG | `results/rerun_check.json` | **No** |
| VERIFICATION_CHECKLIST "Rev", README | `docs/FINAL_REVIEW.md` | **No** |

- F §1 says results "agree with an earlier development run **and a second re-execution (§9)**". §9 contains no re-execution sentence, because `make_report_F.py:194` silently omits it when `rerun_check.json` is absent.
- `reproducibility_check.json` points to `/home/claude/prev_session_results/`, outside the package, so it is unverifiable.

**Fix.** Ship the files, or delete the claims and change the checklist items to NOT VERIFIED.

### M2. The nonlinear corner check reports a saturated, unstable case as "ok" (F §5 corner table, `make_report_F.py:159`).

- The row "SCR 1.25, Controller delay 5 ms, fixed_SSDC" shows "ok". `phaseF_robustness.csv` for that row has:
  - `saturated=True`
  - `current_over_limit=True` (peak |i| 1.109 > 1.10)
  - peak δω 9.25 Hz, just under the 10 Hz stop
  - "settling 0.9998 s", i.e. it never settles (t_end − t₂ = 0.9998)
- The linear model says this case is unstable (max Re λ = +23.3 s⁻¹, F §5). The run is a limiter-bounded limit cycle, not a stable response.
- The "result" column only tests `unstable_or_diverged`. Also, "SAT 0 runs, I>1.1 0 runs" in F §4 applies only to the nominal table, and nothing in the corner table flags these.

**Fix.** Label the result DIVERGED/SAT/LIMIT-CYCLE (with no settling value) and report the saturation and current flags in the corner table.

### M3. The oracle study is mis-specified and its interpretation is overstated (F §5(d), Fig. 9 caption, UNRESOLVED #3).

- `phaseF.oracle_readapt` re-runs the same equality-target adaptation on the exactly known perturbed plant, warm-started from the nominal design. Meeting the spec in 60/60 cases is tautological: it converges to tolerance by construction.
- It is not an "upper bound on what online adaptation could add" (Fig. 9 caption). It hits the same targets, not maximum damping.
- It confounds **information** with **online-ness**. An offline schedule given the same plant knowledge, e.g. scheduled on PLL bandwidth, would do exactly as well. The sentence "the only result … where online model-based adaptation would add something over a nominal schedule" is therefore unsupported.
- Unequal denominators in the summary table: oracle 60 plant-only cases vs. nominal 100 (which includes controller-side cases). On the *same* 60 cases the nominal design meets spec in 20/60 with 0 unstable (auditor recount).
- C1 shows that a robust fixed design meets spec in 85/100 cases without any identification.

**Fix.**

- Compare oracle vs nominal vs robust-fixed on identical case sets.
- Rename the oracle "exact-model re-design".
- Add an identification-error study, e.g. estimated PLL bandwidth ±x %.

### M4. The stability guard and the "0 violations" claims carry no information.

- The guard is max Re λ ≤ −1 s⁻¹, but every closed loop has a washout pole at ≈ −2 s⁻¹ (E §3, F §3). Data: max Re λ ∈ [−2.02, −2.00] for all designs and all sampled sequences.
- So "0 inadmissible steps out of 1,680", "largest change in max Re λ 0.004 s⁻¹" (E §5.1) and "0 guard violations in 210 sequences" (E §1, §7) are statements about the washout pole.
- Gain margins are computed only for scaling K at fixed φ (`phaseF.gain_margins`). There is no phase or delay margin, yet delay is the only perturbation that destabilises anything.

**Fix.**

- Use a guard on the oscillatory modes (e.g. min ζ ≥ ζ_min, Re λ_osc ≤ σ_min).
- Report delay margin and disk or phase margins.
- Drop or qualify the "0 violations" headline.

### M5. The delay model is inadequate for the conclusions drawn from it.

- The 5 ms controller delay is the only destabilising perturbation (F §5(b)), but it uses a **1st-order Padé** (`ssdc.gfix`). At the controller mode (110–170 Hz), ωT_d ≈ 3.5–5.3 rad for 5 ms. A first-order Padé is badly wrong there in both phase and magnitude.
- The inner current loop has **no** computation/PWM delay (`vsc_model.py`). That is optimistic for a 200 Hz bandwidth loop and affects the very modes being tuned.

**Fix.** Use ≥ 3rd-order Padé or exact-delay frequency-domain or DDE analysis. Add an inner-loop delay of 1.5 T_s.

### M6. The physical model and terminology are open to attack.

- The SRF-PLL weak-grid mode at 25–40 Hz *in dq* is called "subsynchronous control interaction (SSCI)". In the literature, SSCI normally refers to converter interaction with series-compensated networks. The package itself flags this as REQUIRES REFERENCE VERIFICATION (UNRESOLVED #1).
- The operating point is 1 pu active current at unity PF with V_pcc ≈ 0.64 pu at SCR 1.2. This is not a credible grid-code-compliant operating point, since a real converter would inject reactive current or curtail.
- PCC-voltage feed-forward is unfiltered (`vsc_model.core`), which is known to dominate weak-grid stability.
- The PLL tuning was chosen to place the instability between SCR 1.2 and 1.5 (UNRESOLVED #1).
- There is no EMT run and no benchmark.

**Fix.** Validate against a published weak-grid GFL benchmark (eigenvalues or EMT), use a realistic P/Q operating point with V-support, and correct the terminology.

### M7. Time-domain conclusions depend on the metric chosen.

- F §1.3 and §4 say adaptation shortens settling "materially only at SCR 1.25" using the 0.002 pu absolute threshold.
- With the package's *other* settling metric (2 % of peak, same table) the adaptive design improves settling by 35–43 % at SCR 1.4, 1.6 and 2.0 (0.0296→0.0184, 0.0264→0.0164, 0.0238→0.0136 s).
- Neither metric is justified. The 2 % metric is biased in favour of designs with larger peaks.

**Fix.** Pick one metric up front with a justification (e.g. grid-code envelope) and report both, with the caveat.

### M8. Fig. 9 legend is ambiguous and the "ζ_P" curves are misleading.

- Line styles are duplicated in `fig09_robustness_scr125.png`:
  - "Oracle re-adaptation" and "Schedule, wrong SCR" are both green dashed.
  - "Adaptive/scheduled (nominal design)" and "Adaptive, wrong SCR" are both red solid.
- In the delay panel the tracked ζ_P of the adaptive design climbs to ≈ 0.9 at 5 ms while the loop is unstable (min ζ < 0). Those points are TRACKING SUSPECT (F §5 list) but are plotted without marking.

**Fix.** Use distinct styles and mark or omit tracking-suspect points.

### M9. "Measurement-based reconstruction" is partly classical.

- The circuits are correct; see the Q1 answer below.
- `vqls_solver.reconstruct` (line 227) measures only the scale √D and the sign of N. The solution *vector* is `prob.x_of(alpha)`, computed classically from the optimiser parameter.
- In addition, β (state preparation), all c_k and all g_k (including AᵀA, formed classically) are classical.
- D §4 and §7.3 disclose most of this, but the docstring and D §3 call the update "measurement-based" without qualification.
- In a scalable setting, read-out of x would need tomography or observables, and AᵀA terms would need Hadamard tests on A_l†A_m. Neither is exercised.

**Fix.** Say explicitly that only N and D are measured, and that the 1-qubit read-out is parameter read-out.

---

## MINOR

- **m1. Shots vs binomial "agree statistically" (D §5.3).** No test is reported. Auditor Mann–Whitney on the 120 pooled runs gives p = 0.96 (1,024 shots), p = 0.096 (4,096) and **p = 0.041 (16,384)**: Qiskit sampler 15.7 % vs binomial 18.1 % median. KS gives p = 0.10. Report the tests and correct for multiplicity. The binomial back-end carries every result above 16k shots.
- **m2. No confidence intervals.** There are no CIs on medians or percentages anywhere in D/E. Example: the bootstrap 95 % CI for the median error at 16,384 shots (binomial, COBYLA) is [16.2 %, 21.4 %]. D §6's own sensitivity table gives 20.5 % for the *same* default configuration with other seeds, vs 18.1 % in §5.3. The 4 SCRs × 30 seeds are pooled as 120 i.i.d. runs although they are clustered by system.
- **m3. Pooling hides the hard cases in E §5.1.** The 24.9 % median at 1,024 shots pools "base" systems (52.8 %) with easier "off" systems (15.5 %), while D §5.3 reports 45 % for the base systems alone. State the per-group medians.
- **m4. "Wrong-sign" counts are defined differently.** D uses `sign_ok`; E uses a sign flip of either unscaled component. Harmonise the definitions.
- **m5. Why the loop tolerates large solver error is not explained.** E §5.2 shows 0 rejected candidates even at 1,024 shots (relative solution error up to 112 %). This is because the relevant quantity is the *residual* relative error (max 0.55 < 1): the loop is an inexact Newton iteration with forcing term η < 1. The package gives no argument for this. Cite Dembo–Eisenstat–Steihaug and report η per step; stability "under solver error" is guaranteed only while η < 1.
- **m6. Post-hoc protocol changes.** The shot ladder was extended, the slope fit range chosen and the oracle tracking repaired after the results were seen. These are disclosed in the CHANGELOG but should be flagged in the reports' main text.
- **m7. Timing comparison.** 5.5 µs (LAPACK) vs 0.45 s (Qiskit statevector) is a comparison of Python overheads, and nothing more; this is correctly disclaimed. More useful framing: one assembly (8 ms of eigen-analysis) costs ~1,500 classical solves, so VQLS replaces the cheapest step of an update that needs the full classical model anyway. A hardware-relevant figure is also missing: at ~1.2e9 shots/circuit × ~120 circuits per solve ≈ 1.4e11 shots per solve, which is months at 10⁴ shots/s.
- **m8. Mode classifier is undefined at the edges.** `tracking.baseline_modes` uses hard thresholds (Im λ > 150 rad/s; 80 Hz split) and fails below SCR ≈ 1.1 (F §5 evaluation failure at SCR_est = 1.0) and for slow PLLs. Every evaluation re-tracks from the nominal K = 0.825 controller, so results depend on the morphing path. 19/435 cases are suspect.
- **m9. Classical adaptive meets spec by a hair at SCR 1.4.** ζ_P = 0.54804 vs a threshold of 0.548 (`phaseE_controller_comparison.csv`), and it reaches different θ on the second visit (hysteresis 0.042). A 4e-5 margin makes "10/10" fragile.
- **m10. Display rounding.** F §1.3 prints "−0.0 %"; the value is −0.03 %.
- **m11. Self-awarded gates.** "Gate D/E/F: PASS" verdicts are self-awarded and should not appear in a manuscript.

---

## Answers to the specific questions

1. **Is the VQLS objective genuinely measurement-compatible?** Yes, for the overlap and the AᵀA terms.
   - Independent check (`/tmp/audit/chk_vqls.py`): 200 random 2×2 systems × 5 angles, with P(0)−P(1) compared against b̃ᵀU_k x, ⟨X⟩ against 2x₀x₁ and ⟨Z⟩ against x₀²−x₁². The reconstruction was checked at α* and α*+2π (both global signs). Maximum discrepancy 4.6e-11.
   - The anti-controlled CRY(β), controlled CRY(α) and controlled U_k give P(0)−P(1) = Re⟨b̃|U_k|x⟩.
   - `_apply_Uk('ZX')` (CX then CZ) gives the ancilla-1 block [[0, 1], [−1, 0]] = ZX = iY, which matches c_ZX = (A01 − A10)/2.
   - The sign handling σ_b·sgn(N) is correct.
   - The classical parts are listed in M9. Nothing is *hidden*, but the solution vector itself is never measured.
2. **Is the classical vs VQLS comparison fair?** Yes.
   - `adaptive.adapt_solver` matches `bridge.adapt` (μ = 0) apart from the solver call and logging.
   - It uses the same M_s and r, trust region, admissibility test, re-tracking and decrease test, so the solver cannot bypass acceptance. A NaN step fails the bounds test.
   - However, the acceptance test is weak (M4), and the "fair" comparison is between two solvers of a 2×2 system whose answer is identical to 5e-8 (E §1).
3. **Is a 2×2 VQLS contribution scientifically meaningful?** No.
   - One qubit and one angle. The cost is a closed-form ratio of first-order trigonometric polynomials, κ ≤ 6.1, and the classical solve takes µs.
   - It contributes no accuracy, speed or scaling evidence.
   - At most it is a pedagogical or negative-result demonstration. C2 shows even the negative result is mis-attributed.
4. **Does adaptation outperform gain scheduling?** No. On the nominal model the 4-node schedule meets spec at 36/36 in-range SCRs (verified from `phaseE_schedule_scan.csv`).
   - The schedule test is fair: it uses the same procedure, the same exact SCR knowledge and an off-node grid (47 SCRs).
   - The out-of-range failures (5/11) are an extrapolation artefact that adding nodes would fix.
   - More importantly, a robust *fixed* design beats both (C1).
5. **Does the controller remain stable under solver error?** Yes, in the data.
   - 210 sequences gave 0 stalls, 0 non-converged steps and 0 accepted unstable states.
   - The maximum deviation from the classical parameters is 0.018 in K and 0.29° in φ (verified from `phaseE_sequence_robustness.csv`).
   - This follows from the residual error staying below 1 and from re-validation, not from any guarantee (m5). The "guard" evidence is vacuous (M4).
6. **Are the reports' conclusions supported by the result files?** Mostly, with the exceptions listed below.

   Spot-checks that **agree** (≥ 20):
   - D: median 1.11e-8 (max 1.38e-7) over 2430/2430 runs; per-optimiser medians 1.45e-8, 1.20e-8 and 7.77e-9.
   - D: all §5.3 rows, e.g. 1,024 binom 45.4 %, 4/120, 22 wrong-sign; 67M COBYLA 2.07 %, 110/120.
   - D: κ range 2.90–6.12; sign patterns 10/7/4/6; σ-ratio ≥ 0.163.
   - D: slopes −0.49 and −0.26.
   - E: Case 2 vs Case 3 Δθ 4.78e-8 and Δζ 7.91e-10; hysteresis 0.020/0.025/0.042; schedule times 0.59 s and 1.03 s; interpolation errors.
   - E: off-node scan counts and worst values (0.5393, 0.3799).
   - E §5.1: medians, maxima and 41/9/3 sign flips; max ΔRe λ 0.004.
   - E: model-uncertainty table; sequence stalls 0 and max ΔK 0.0179, Δφ 0.293°.
   - F: solver attribution 2.0e-9, 4.8e-8°, 3.0e-11 pu.
   - F: TD values at SCR 1.25 and 3.0; robustness summary 100/2/27/−0.111; 435 modal rows (15 nominal + 1 failed); timing 5.495e-6 s and 0.455 s.

   **Not supported or misleading:**
   - F §1 "second re-execution" and the checklist evidence files (M1).
   - Corner-table "ok" (M2).
   - Oracle "upper bound" and "only result where online adaptation adds something" (M3).
   - "Benefit comes from the controller-design method" and "fixed 0/5" (C1).
   - "Settling improves materially only at SCR 1.25" (M7).
   - "Shots and binom agree statistically" (m1).
   - "Variational loop needs ~1.2e9 shots" (C2).
   - "0 guard violations" as safety evidence (M4).
   - Fig. 9 legend (M8).
7. **Is there enough engineering-design novelty for MDPI *Designs*?** Not in the current form.
   - The quantum element contributes nothing (the package agrees).
   - Online adaptation contributes nothing over scheduling (the package agrees).
   - The modal two-parameter design contributes nothing over a robust fixed design (this audit).
   - What remains is an eigenvalue-sensitivity tuning procedure on an illustrative, unbenchmarked single-converter model.

## Recommendation (ranked)

1. **REFRAME THE RESEARCH CONTRIBUTION** (primary). Drop "hybrid quantum-classical adaptive controller" as the contribution. Two viable framings:
   - (a) A robust, fixed/structured SSDC design method for GFL BESS in weak grids, validated against a published benchmark and EMT, with adaptive and scheduled designs as comparisons.
   - (b) An explicit negative-result or methodology paper: "when does a quantum linear solver make sense inside a control-design loop?" This must use structure-aware optimisers, total-shot accounting and the κ² amplification, and must not stop at a 2×2 straw man.
2. **ADDITIONAL VALIDATION REQUIRED** before either framing:
   - a robust fixed baseline (C1);
   - an inequality design objective (C3);
   - an independent benchmark and EMT (M6);
   - a proper delay model and margins (M4, M5);
   - repaired reproducibility evidence (M1);
   - corrected corner-table and figure issues (M2, M8);
   - CIs and tests (m1, m2).
3. **RECONSIDER THE TARGET JOURNAL**, if the quantum framing is retained. A 1-qubit VQLS demonstration is not an engineering-design contribution. Framing (b) belongs in a quantum-engineering or computational venue. Framing (a) could fit *Designs* or a power-electronics/energies journal once validated.
4. PROCEED TO MANUSCRIPT: **not recommended**.

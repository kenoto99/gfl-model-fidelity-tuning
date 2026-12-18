# Final adversarial review and recommendation (Phases D–F)

**How this review was done.** The package was first audited by a separate reviewer agent that had not taken part in producing it. That agent had read-only access to the code, results, figures and reports. It re-derived the circuit identities with its own script (200 random systems, agreement to 4.6e-11), spot-checked more than 20 report numbers against the result files, and tested alternative controller designs with the package's own functions. Its full report is reproduced unchanged in `validation/independent_audit.md`. Below, each finding is followed by the response made in this package. Afterwards the seven questions of the master prompt are answered and a recommendation is given.

## 1. Findings and responses

| finding (reviewer) | severity | response in this package |
|---|---|---|
| C1. The "fixed SSDC" baseline is a straw man: a single constant (K, φ) meets the targets at all SCRs and dominates adaptation | critical | **Confirmed and added.** New post-hoc baseline `src/phaseF_robust_fixed.py`: a min-max design over SCR with the targets as inequalities gives θ = (1.80, −26°) with +0.065 margin at every SCR. The reviewer's point (1.30, −15°) and the schedule's 1.25-node used as a constant were also evaluated. F §7a; E §1 caveat; Fig. 4 and Fig. 9. |
| C2. The shots^(−1/4) law and the "~10⁹ shots" figure come from the optimiser (COBYLA, ~18 evaluations), not from VQLS; the κ² cost-to-error amplification is not mentioned | critical | **Accepted.** D §1 and §6–7 rewritten: two mechanisms (optimiser protocol; κ·√C amplification, illustrated from the data). The extrapolation is labelled post-hoc and given as a range from two fits. Total shots per solve and bootstrap CIs were added. The "diagnostic" is re-described as the structure-exploiting estimate, which still needs a classical 2×2 solve. |
| C3. Equality targets with an inequality specification drive the comparison down (ζ_C pulled to 0.40, gain margin cut from 10 to 3.25) | critical | **Accepted.** Stated in E §1, F §7a and UNRESOLVED #4. The robust-fixed baseline uses the inequality form. The adaptation itself was not re-formulated (it would become an LP/QP rather than a square solve, which further removes the VQLS motivation). |
| M1. Cited evidence files are missing | major | Fixed: `validation/dev_run_results.tar.gz`, `results/rerun_check.json` and this file are now in the package. |
| M2. A saturated limit-cycle corner case is labelled "ok" | major | Fixed: the corner table now labels DIVERGED / NOT SETTLED (saturated, current flag) / ok, with a definition. |
| M3. The oracle study is circular and is not an "upper bound" | major | Accepted: re-described as "exact-model re-design (value of plant information)". The nominal design is now compared on the same 60 cases. |
| M4. The Re ≤ −1 guard is always set by the washout pole, so "0 violations" says little | major | Accepted: qualified in E §1 and the E checklist. Oscillatory-mode real parts and gain margins are reported in F §3. A delay or phase margin was **not** added (UNRESOLVED #5). |
| M5. A first-order Padé at 5 ms is inaccurate at 110–170 Hz; the inner loop has no delay | major | Not fixed. Added to UNRESOLVED #6. The 5 ms delay results are therefore indicative only. |
| M6. Terminology (SSCI), operating point (V_pcc 0.64 pu), unfiltered feed-forward, no benchmark | major | Not fixed (Phase A model). Listed in UNRESOLVED #1 and #6. |
| M7. Settling conclusions depend on the metric | major | Accepted: both metrics are now reported side by side in F §1 and F §7a, with the bias of the 2 %-of-peak metric stated. |
| M8. Fig. 9 legend is ambiguous; tracking-suspect points are unmarked | major | Fixed: distinct styles, black crosses mark suspect points, robust-fixed curve added. |
| M9. The "measurement-based" reconstruction measures only scale and sign | major | Accepted: stated explicitly in D §7 item 3 and in the Gate D checklist row. |
| m1. Sampler vs binomial "agree" without a test (p = 0.041 at 16,384 shots) | minor | Mann–Whitney p-values are reported in D §5.3 and the wording is corrected. |
| m2. No confidence intervals; clustering | minor | Bootstrap CIs on the pooled medians were added, with a clustering caveat. |
| m3. Pooled one-step statistics hide the harder systems | minor | Per-group medians were added (E §5). |
| m4. Sign-error definitions differ | minor | The definitions were harmonised in E §5. |
| m5. Solver-error tolerance is unexplained | minor | Inexact-Newton explanation added with the measured η (max 0.79 < 1), E §5. |
| m6. Post-hoc changes are not flagged in the main text | minor | Post-hoc items are labelled in the reports and listed in CHANGELOG.md. |
| m7. Timing framing | minor | Kept as disclaimed. Assembly (≈ 7 ms) versus solve (≈ 5.5 µs) is visible in F §6. |
| m8. The mode classifier is undefined at the edges | minor | UNRESOLVED #7. The failing case is listed in F §5. |
| m9. SCR 1.4 meets the specification by 4e-5 | minor | Stated in E §3. |
| m10. Display rounding | minor | Fixed. |
| m11. Self-awarded gates | minor | Gates are now labelled "self-assessed". This review is the independent check. |

## 2. Answers to the seven questions

1. **Is the quantum objective genuinely measurement-compatible?**
   - Yes, as far as the cost is concerned. The overlap ⟨b̃|A|x⟩ comes from four Hadamard-type circuits and ⟨x|AᵀA|x⟩ from X- and Z-basis measurements. Both the package and the independent reviewer checked this.
   - The limits: the Pauli coefficients of A and AᵀA are computed classically. Forming AᵀA would not scale; a scalable version needs pairwise Hadamard tests.
   - The solution direction is read from the classical circuit parameter α, so for one qubit the "quantum output" is a classical number.
2. **Is the classical comparison fair?**
   - Yes for the solver comparison: one shared adaptation and acceptance function, the same matrices, and the solver is the only difference.
   - The fixed-controller comparison in the original E/F design was **not** fair. It has been completed with a robust fixed baseline (F §7a).
3. **Is a 2×2 VQLS contribution scientifically meaningful?** No.
   - One qubit, one angle, κ ≤ 6.1.
   - The statevector version reproduces a microsecond classical solve. The sampled version is less accurate at any practical shot count.
   - Any structure-exploiting improvement reduces it to estimating Aᵀb̃ followed by a classical solve.
   - It has no accuracy, speed or scaling argument. At most it is a pedagogical or negative-result demonstration.
4. **Does the adaptive controller outperform gain scheduling?**
   - No. A 4-node schedule meets the targets wherever adaptation does inside its node range.
   - A single well-tuned constant controller also meets them everywhere, with more damping and gain margin than the adaptive design.
5. **Does the controller remain stable under numerical error?**
   - Yes in all 210 sequences (0 stalls, 0 non-converged steps, all accepted states stable). This is because every proposed step had a relative residual η < 1 and the exact re-validation is retained.
   - It is not a guarantee: it would fail for solvers with η ≥ 1.
6. **Are the conclusions supported by the data?**
   - After the corrections above, yes. Every number in the D/E/F tables is generated from `results/`.
   - Sentences that depend on facts are guarded by assertions in the report generators.
   - The two Phase A–C errata are documented (D §1a).
7. **Is there enough engineering-design novelty for MDPI *Designs*?**
   - Not for the original framing. The quantum solver, online adaptation and the equality-target modal update each add nothing over simpler alternatives on this model.
   - What remains is an eigenvalue-sensitivity tuning procedure on an illustrative, unbenchmarked single-converter model.

## 3. Recommendation

Ranked:

1. **REFRAME THE RESEARCH CONTRIBUTION** (primary). Do not present a "hybrid quantum–classical adaptive controller" as the contribution. Two defensible framings:
   - **(a)** A design-method paper: a structured or robust SSDC tuning procedure for grid-following BESS in weak grids, using eigenvalue sensitivities and inequality targets, compared honestly with fixed, scheduled and adaptive variants.
   - **(b)** An explicitly negative or methodological study of when a variational linear solver could make sense inside a control-design loop. This needs structure-aware optimisers, total-shot accounting and problems larger than 2×2.
2. **ADDITIONAL VALIDATION REQUIRED** before either framing can be submitted:
   - an independently documented benchmark or EMT comparison;
   - a realistic operating point with voltage support;
   - a proper delay model with delay and phase margins;
   - an inequality design formulation;
   - literature verification of the SSCI terminology.
3. **RECONSIDER THE TARGET JOURNAL** if the quantum framing is kept. A one-qubit VQLS demonstration is not an engineering-design contribution for *Designs*. Framing (a) could suit *Designs* or an energy/power-electronics journal once validated.

**PROCEED TO MANUSCRIPT: not recommended.** Phases G–I should not start on the current framing. They can start after the reframing decision and the validation items in point 2.

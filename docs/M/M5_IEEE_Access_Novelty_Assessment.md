# M5B — IEEE Access Novelty Assessment

Inputs: `M5_Research_Gap_and_Contribution.md` (48-row verified matrix), `M5_Independent_Benchmark.md`, the M1–M4 results (`M_FINAL_REVIEW.md` for the numbers). IEEE Access reviews for technical soundness, a clear statement of what is new, comparison with existing approaches and reproducibility; novelty may be incremental if the evidence is sound. The journal's current guidelines were not re-read here.

| Criterion | Contribution A (new controller) | Contribution B (co-design method) | Contribution C (fidelity / fair-comparison study) |
|---|---|---|---|
| Novelty beyond the verified sample | **none**: every element exists (M02–M05, M07, M12–M14, M16, L07, L12, L20, L21) | partial: the combination (delay horizon as a design variable under mismatch; measured-requirement classes; pre-registered equal-budget attribution) is not in the sample, but each piece is (M09, M10, L08, L29, L30, M01) | **yes within the sample**: no controlled, pre-registered comparison of supplementary damping against re-optimised baselines across bounds, training envelope and model fidelity was found (G1–G3); Phase M adds the methodological finding that such a comparison is fragile to the damping-metric window and to feed-through well-posedness once tuning bounds are expanded (M6-1/M6-2, M2c) |
| Demonstrated superiority / result | SSDC increment at or below the pre-registered 0.05 threshold; bound- and envelope-conditional (M1–M2); no external benchmark of the project's plant | the method is reproducible (M0 15/15; all Phase-M tables regenerate from `results/M`) but its *advantage over other methods* is not demonstrated | the controlled results are reproducible and the decisive numbers are pre-registered; the negative/conditional outcome is itself the result |
| Independent validation | none for the plant (M5A); EMT is model-internal | same | same — stated as a limitation; the Burgos-Mellado reproduction validates the modelling method, not the plant |
| Risk at review | "the proposed controller is not better than existing ones" — fatal | "why this method rather than H∞/LMI (M09, M10) or Nyquist-constrained optimisation (L30)?" — must be answered with the attribution use-case, not with performance | "a simulation study of one plant" — must be answered by the pre-registration, the fidelity chain (averaged → sampled-data → switching) and the benchmark method validation; the missing PCC capacitor (M5A §3) will be raised |
| Verdict | **not publishable as the paper's contribution** | **publishable only as the vehicle of C** | **the defensible contribution** |

## Recommendation on framing (for M7)

The paper, if written, should be framed as **Contribution C carried by Contribution B**: "a pre-registered, model-fidelity-controlled assessment of supplementary damping control for grid-following converters in weak grids, showing that the apparent benefit is conditional on optimisation budget, tuning bounds and training envelope, and that a jointly re-tuned conventional controller closes most of the gap." The title proposed in the brief ("…A Fair Assessment of Supplementary Damping Control") fits that framing. Contribution A must not appear in the title, abstract or conclusions.

## Conditions under which even C is not sufficient (from M7)

C requires that the fair comparison itself is sound: convergence on both sides (M1 gate), physically justified bounds (M2 gate), the strongest conventional baselines fairly optimised (M3 gate), nonlinear/EMT consistency (M4 gate) and traceability (M0). Where any of these is unmet, C degrades to "preliminary". The M7 gate checklist records which are met.

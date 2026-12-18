# L2A — Independent Benchmark Report (Phase L)

**Status: BENCHMARK NOT REPRODUCED AT THE DECISIVE POINT (classification: qualitative agreement only; the decisive published contrast is a FAILED reproduction).** This confirms the Phase-K Stage-4 finding (`K4_5_Independent_Benchmark_Recovery.md`); Phase L adds (i) the result-by-result classification required by the L2A brief, (ii) a bounded search for an alternative benchmark, and (iii) the failed-reproduction log. No unpublished parameter was tuned, no agreement was invented, and no Phase-K result was changed.

Benchmark: G. Wu et al., "Frequency-converter-driven oscillations in weak grids — an explanation", IEEE Trans. Power Syst., 2021, doi 10.1109/TPWRS.2021.3099341 (accepted manuscript read from Strathprints 77059; the version of record was not accessible). Implementation: `src/J3_benchmark.py` (Phase J) and `src/K4_5_benchmark.py` (Phase K), unchanged in Phase L. Data: `results/K/K4_Parameter_Provenance.csv` (21 rows: published / derived / assumed, with source location), `results/K/K4_5_loop_margins.csv`, `results/K/K4_5_benchmark.json`.

## 1. Classification of every published result that can be compared

| # | Published statement (Wu et al. 2021) | Our result | Class | Notes |
|---|---|---|---|---|
| B1 | Loop bandwidths implied by the published gains: PLL ω_n 11 Hz, P-loop 6 Hz, U-loop 6 Hz, current loop 125 Hz | 11.00 / 6.00 / 6.06 / 124.97 Hz | **exact** | Parameter-consistency check, not a dynamic result. |
| B2 | SCR = 1.1 from R_g, L_g | 1.1000 | **exact** | Confirms the pu base assumption (V_base = √(2/3)·35 kV). |
| B3 | k₁ = X_g i_cq0 / u_sd0 inside (−1, 1) | −0.562 | **exact (inequality)** | Depends on the assumed grid voltage E = 1.0 pu. |
| B4 | Active-power-loop crossover at ω_c ≈ ω_OL,PC = 2π·6 rad/s (Eq. 4) | 7.07 / 7.45 / 7.55 / 7.05 / 6.43 Hz for PLL 10–16 Hz at E = 1, ζ 0.707; 5.84–6.01 Hz at ζ 1.0 | **approximate** (≤ 26 %) | Largely a consequence of the published PI design rule. |
| B5 | Phase margin of the P loop increases with PLL bandwidth (R3) | monotone in every row of the 30-case table | **qualitative** | The paper gives no numeric margins. |
| B6 | Oscillation frequency set by the 6 Hz outer-loop bandwidth (R4) | critical mode 4.8–5.9 Hz | **qualitative** | No published number. |
| B7 | PLL 11 Hz: oscillatory / unstable (R1) | unstable at E = 1.0 for both ζ (max Re s = +4.65 at ζ 0.707) | **qualitative** (sign agrees) | |
| B8 | **PLL 14 Hz: damped / stable (R2)** at the published operating point | **unstable at E = 1.0 for both ζ** (max Re s = +3.34, PM −30° at ζ 0.707; PM −12° at ζ 1.0). The contrast appears only for E ∈ [1.022, 1.041] (ζ 0.707) or E ≥ 1.02 (ζ 1.0). E is not published. | **FAILED** | Decisive contrast of the paper. Adopting E = 1.02–1.04 would be calibration to the target and was not done. |
| B9 | Simulink / RTDS transient waveforms (Figs. 5, 7) | not comparable: no numeric data published; our model is dq-average with an algebraic network | **not comparable** | |

Summary: 3 exact (all parameter-derived), 1 approximate, 3 qualitative, 1 failed (the decisive one), 1 not comparable. The benchmark therefore validates the transcription of the paper's parameters and the qualitative direction of the PLL-bandwidth effect; it does not validate the project's model against an independently published dynamic result.

## 2. Why the decisive contrast fails, and why it was not forced

Established in K4.5 §3 and unchanged: the paper does not publish the grid-source voltage E, the converter delay/sampling, the current-loop feed-forward topology, or any eigenvalue, damping ratio or margin. The 11-vs-14 Hz classification at SCR 1.1 is sensitive to E at the 2–4 % level. Three of the four unpublished items were fixed by the most standard choice (E = 1.0 pu, no delay, PCC feed-forward present); each alternative that could be argued for (converter delay, no feed-forward) moves the result *away* from agreement. The only change that produces agreement is a non-published E in a narrow band, i.e. a free parameter chosen for the outcome — excluded by the Phase-L rules ("do not tune unpublished parameters to force benchmark agreement").

## 3. Alternative benchmark search (bounded, Phase L)

Criteria: single grid-following converter in a weak grid, complete parameter table (ratings, filter, grid impedance, PLL and current-loop gains, operating point), and at least one *numeric* small-signal result (eigenvalues, damping ratios or a stability boundary) that is accessible from this environment.

| Candidate | Checked | Outcome |
|---|---|---|
| Wu et al. 2021 (TPWRS letter) | full | decisive parameter E unpublished; no numeric eigenvalues → above |
| Wu et al. 2021 ref. [6] (IEEE Trans. Sustain. Energy 12(2)) — the SISO model source | not accessible (paywalled) | — |
| Fan & Miao, "Wind in weak grids: 4 Hz or 30 Hz oscillations?", IEEE TPWRS 2018 | search only; full text not accessible from this environment (the open hits were secondary sources) | parameter table not verifiable → not usable |
| Yang et al., "Impacts of grid structure on PLL-synchronization stability", arXiv 1903.05489 (open) | read (ar5iv excerpt) | multi-converter network formulation, symbolic parameters, no numeric eigenvalues in the accessible part → not usable as a single-converter numeric benchmark |
| TU Hamburg / VDE 2023, "Converter-driven small-signal stability … weak and strong grids" | search only (conference proceedings, paywalled) | not accessible |
| Standard test systems (IEEE/CIGRE) with GFL converter data | Phase J/K searches | none with a complete converter-level parameter set and numeric eigenvalues obtained |

**No alternative benchmark meeting the criteria was obtained.** The search was bounded (one session, open sources only) and is not a claim that none exists; it is recorded so that a reviewer can see what was tried.

## 4. What stands in place of the benchmark

- Model-form cross-validation of the project's own averaged dq model against two independently structured implementations: the sampled-data model (`K4_6_discrete_xval.csv`, Phase K) and, new in Phase L, the three-phase abc switching EMT model (`L2_EMT_or_Discrete_Time_Validation.md`). These validate the *implementation* and the *averaging and delay assumptions* of the dq model, not its agreement with an external published result.
- All quantitative claims of the project therefore remain "validated within the stated model family", as stated in `K4_FINAL_DECISION.md`.

## 5. Failed-reproduction log

| Attempt | Phase | Configuration | Result |
|---|---|---|---|
| J3-1 | J | E = 1.0, ζ 0.707, continuous, FF on | 11 Hz and 14 Hz both unstable |
| J3-2 | J | E sweep 0.98–1.06 | contrast only for E ∈ [1.022, 1.041] |
| J3-3 | J | FF off | both far more unstable |
| K4.5-1 | K | ζ 1.0 (second Table-I entry), E = 1.0 | both unstable (PM −24° / −12°) |
| K4.5-2 | K | loop-margin method (loop broken at the P-PI output) E ∈ {1.0, 1.02, 1.05} × ζ ∈ {0.707, 1.0} | sign of PM consistent with eigenvalues in 30/30; contrast at E = 1.02 (ζ 1.0) and E ≥ 1.022 (ζ 0.707) |
| L2A-1 | L | re-read of the accepted manuscript for any statement of E or the source impedance ratio at the operating point | none found; Eq. (1)–(2) still not transcribable unambiguously from the text extraction |
| L2A-2 | L | alternative-benchmark search (§3) | none obtained |

## 6. Verdict for the L2A gate

**NOT COMPLETED** (unchanged from K5). Required to complete: either the authors' model / the unpublished operating-point data, or a benchmark that publishes a complete parameter set with numeric eigenvalues. Further effort on this benchmark within the present environment would not resolve the blocker (the missing datum is not derivable), so, per the Phase-L instruction, the blocker is reported and the remaining Phase-L tasks proceed with the explicit caveat that the model is validated internally (L2B) but not externally.

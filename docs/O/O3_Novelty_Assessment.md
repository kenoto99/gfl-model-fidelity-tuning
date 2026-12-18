# O3.3 — Verified literature and novelty matrix

## Literature base

`results/O/O3_Verified_Literature_Matrix.csv` holds **93 entries**: the 61 Phase-N entries plus 32 new Phase-O entries.
- 84 are VERIFIED and 2 PARTIAL; the remaining Phase-N standards and books carry their own status.
- The Phase-O search covered seven topics (T1–T7), with about 46 candidates examined, 34 kept and 2 dropped as duplicates of existing entries (`results/O/O3_lit_search_notes.md` lists the queries, sources and rejections).

**Verification caveat.** Crossref rate-limited the search. 11 of the new entries were verified against Crossref; 23 against institutional repository records that print the DOI. An independent spot-check against Crossref in O3 confirmed O04 and O06; O23 was refused (HTTP 429).

The search was a **focused, not systematic, review**: no database export, no PRISMA-style screening and no citation chasing. A novelty claim must be read with this limitation.

## Novelty matrix

| # | item | classification | evidence / prior art |
|---|---|---|---|
| 1 | Discrete-time (z-domain / sampled-data) models of digitally controlled grid converters predict instabilities that averaged continuous models miss | **ESTABLISHED THEORY** | O01 (TIE 2013), O02, O18, O34; O06 (Pirsto et al., TIE 2021: inter-sample admittance with measurement interface, delay and PLL — the closest prior art) |
| 2 | Continuous or ZOH models mis-estimate near-Nyquist damping; sampling and acquisition choices change high-frequency behaviour | **ESTABLISHED** (qualitative) | O06–O11 (multisampling, aliasing, acquisition filters, sidebands) |
| 3 | LCL resonance near or below f_s/6 needs active damping with grid-current feedback; delay-induced negative damping | **ESTABLISHED** | O12–O16, N08; reproduced here as an external benchmark (Wang et al. 2014, 4/4) |
| 4 | PCC-voltage feed-forward destabilises weak-grid operation; its effect depends on the resonance band in discrete models | **ESTABLISHED** | O20–O25 |
| 5 | L-filter-optimised controllers fail once PCC capacitance or an LCL filter is added (Phase N; O2) | **REPRODUCTION OF A KNOWN PHENOMENON** in this project's designs (a consequence of rows 3–4) | N2, O2 |
| 6 | Model class (LTI vs LTP vs averaged) changes stability conclusions | **ESTABLISHED** | O26, O27, O08, O06 |
| 7 | Errors in this project's own earlier objectives: the Phase-M Padé in-band metric; the Phase-N "fold" rule and ≤ 2.5 kHz exclusion; `N1_discrete` with a continuous controller | **CORRECTIONS TO OWN MODELS — not a contribution** (brief O3.3) | O0, O1.3 |
| 8 | Quantitative near-Nyquist mechanism for a GFL converter with predictor + PCC feed-forward + period-averaged measurement. A chain root at 2.85–2.92 kHz in the continuous model continues to a mode pinned at about 2.47 kHz with ζ 0.089 (EMT 0.088), hits the Nyquist line at about 525 µs, and re-emerges below 2 kHz. Measurement averaging is irrelevant at 500 µs but worth +0.13 in ζ at 600 µs. | **NEW NUMERICAL EVIDENCE** (specific configuration; the mechanism class is known, rows 1–2) | O1_Aliasing_Investigation; averaged EMT agreement 37/37 lightly damped components |
| 9 | Delay-robust optimisation **with the verified sampled-data map as the objective**, plus a pre-registered verification protocol (EMT twin, T_s → 0 continuation, external classification benchmark) | **NEW METHODOLOGICAL ELEMENT, modest**. O30/O33-type tuning uses continuous or reduced models; T1 papers model but do not optimise. The search found no paper using a sampled-data map as the robust-tuning objective, but absence of evidence from a focused search is weak. | O1 |
| 10 | **The objective model reverses the design ranking and the reversal generalises** — with the confound found by the review (issue 1): the reversal is produced primarily by the Phase-N ≤ 2.5 kHz cut (an own-model error, row 7) and only secondarily by the model class; the sampled map is the only objective right in both directions (see O1_Optimization_Comparison §4). Designs optimised on the corrected continuous objective score 0.51 vs 0.20 on it, but on unseen delays and validation conditions they are worse even by that same continuous model (hold-out 0.13 vs 0.29; validation 0.26 vs 0.31) and by the sampled model (0.088 vs 0.298). The switching EMT confirms stability and the averaged-twin responses for both design sets (i_q NRMSE 0.04-0.09) and the twin confirms the sampled-objective designs' lightly damped modes (285-304 Hz, zeta 0.18-0.24 at SCR 5 / 700 us) and the Phase-N designs' (424-428 Hz, zeta 0.056-0.063); the EMT therefore rates the sampled-objective designs better at long delays, as the sampled model does. Mechanism: the continuous objective's mode set hides the near-Nyquist continuation at training delays. | **NEW NUMERICAL EVIDENCE + methodological lesson.** The T7 search found no paper reporting ranking reversals induced by the objective model. | O1_Optimization_Comparison |
| 11 | Within a design family, the corrected continuous and sampled rankings agree (τ 0.94–0.97, 0 meaningful reversals). The Phase-M Padé metric does not (τ ≈ 0, 501 meaningful reversals on the Phase-N designs). | **NEW NUMERICAL EVIDENCE** (project-specific; the Padé-truncation issue is generic) | O1 |
| 12 | No robust incremental SSDC benefit on the global worst-case damping after fair, matched optimisation on a verified objective (the < 100 Hz band endpoint is reported, not optimised: the SSDC gain was never selected for that band, review issue 4) | **NEW NEGATIVE EVIDENCE** for this architecture, envelope and global metric only. Says nothing about a band-targeted SSDC design (U-N-8, unexecuted). | O1 §2, Phase N |
| 13 | Predictor + feed-forward feed-through as a neutral or well-posedness condition (ρ(D11) < 1) | **POSSIBLY NEW, NOT ESTABLISHED.** Converter-specific prior work was not found (about 3 queries). In the sampled model it is subsumed by ρ(A_d) < 1 and is not a separate result. | N1, O1.1 |

## Assessment

- What is solidly new is **numerical evidence** (rows 8, 11; row 10 in its restated form; row 12 for the global metric) and a **modest methodological element** (row 9).
- The underlying theory is established (rows 1–4, 6). No new stability theory and no new controller is claimed.
- Rows 7 and 5 must not be presented as contributions.
- **Stop rule 5 (no novelty) is not triggered**: verified literature does not show that row 10 or row 9 is already established. But the novelty rests on a focused search and on one plant and controller family.
- **Novelty gate: INCOMPLETE** (credible but not verified by a systematic search). Before any submission it needs:
  - a full read of O05 and O06;
  - a systematic search on "sampled-data objective / discrete-time model in controller optimisation of grid-connected converters".

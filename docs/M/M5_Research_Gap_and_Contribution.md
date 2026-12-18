# M5B — Research Gap and Contribution Assessment

Basis: `results/M/M5_Verified_Literature_Matrix.csv` — 48 rows (30 Phase-L rows re-verified, 18 new rows M01–M18), 45 VERIFIED with a DOI read from a fetched Crossref/OpenAlex/publisher record, 3 VERIFIED-NO-DOI (L14 Buso & Mattavelli book, L23 IEEE Std 2800-2022, M09 H∞ paper — bibliographic data confirmed, DOI not printed on a fetched page); per-row URLs and outcomes in `results/M/M5_verification_log.md`. Access limits are recorded there (Semantic Scholar unusable; Crossref rate-limited after one query; IEEE Xplore full texts not reachable). This is a focused, verifiable sample of ~50 papers, not a systematic review; every "not found" below means "not found in this sample".

## 1. What the verified literature already establishes, by topic (the nine topics of the brief)

| Topic | Rows | Established |
|---|---|---|
| PLL-driven instability in weak grids | L01, L02, L06, L08, L10, L28, M01, M17, M18 | mechanism (PLL negative resistance / phase lag of the synchronisation loop), SCR–PLL-bandwidth boundaries (M01 with a gain table and hardware confirmation), bandwidth-interaction regions (L08), loss of synchronism under current limiting (M17, M18) |
| Converter delay modelling | L11, L12, L13, L14, M10 | computation/PWM delay as the limiting factor for current-loop and active-damping design; delay-aware robust current-loop synthesis across SCR with hardware validation (M10) |
| Joint PLL / current-loop / feed-forward design | L07, L08, L10, L21, L22, M04, M14 | co-tuned enhanced PLL with current and power loops (M04); PCC-voltage perturbation-path compensation in the current loop (M14); robust vector control including PLL dynamics at SCR 1 (L21) |
| Robust co-design | L21, L29, L30, M09, M10 | H∞ / LMI synthesis of GFL controls incl. synchronisation (M09) and delay-aware current control (M10); optimisation-based transient-stability tuning (L29, L30) |
| Active damping / impedance shaping | L04, L11, L12, L15, L20, M03, M04, M12, M13, M16 | PLL-based impedance reshaping (M03, M04), q-axis active damping of PLL dynamics (M12), state-feedback reshaping into the current reference (M13, hardware), lead-compensated PCC-voltage feedback (M16) |
| Impedance-based stability | L03, L04, L05, L15, L20 | dq/SISO impedance models with PLL and delay; passivity assessment |
| Supplementary damping control | L01, L16, L17, L18, M11, M12, M13 | supplementary/added damping loops damp weak-grid, SSO and inter-area modes; **in every row the comparator is the un-retuned baseline controller** (M11 states this explicitly) |
| Converter nonlinear constraints | L09, L26, M17, M18 | loss of synchronism under current limiting during faults, with assessment methods |
| EMT-validated controller optimisation | L29, L30, M06, M13 (hardware) | optimisation-based or adaptive designs validated in simulation or hardware; none of the verified rows validates an *optimised SSDC-vs-baseline ranking* in a switching model |

Benchmark reproduction (M5A): Wu et al. 2021 NOT COMPLETED (unpublished grid-source voltage); Burgos-Mellado et al. 2019 PARTIALLY REPRODUCED (15/15 maximum-stable-current values within 0.08 A; 0/2 crossing statements, one of which contradicts the paper's own Table 6).

## 2. Gaps as they appear from the sample

| Gap | Evidence in the sample | Phase-M status |
|---|---|---|
| G1 **Fair attribution of supplementary damping against a re-optimised conventional baseline** | M11, M12, M13, L01, L16–L18 compare against un-retuned baselines; M11 explicitly keeps the standard controls unchanged | addressed: equal-budget, equal-constraint co-optimisation with pre-registered endpoints; the attribution result is the content of M7 |
| G2 **Bound- and envelope-conditionality of an SSDC/PLL-remedy ranking** | no verified row reports whether the ranking of competing remedies changes with the tuning bounds or the training envelope | addressed (M2, M2b): the ranking is shown to depend on the bounds and on the SCR envelope of the training set |
| G3 **Ranking stability across model fidelity levels (averaged exact-delay, sampled-data, switching EMT) for the same designs** | L05/L15 discuss fidelity; no row compares a *controller ranking* across model forms | addressed (K4.6, L2B, M4B) for sag/jump/SCR-step events, with a switching-realisation spread quantified |
| G4 **Measured-requirement design classes instead of parameter floors** | L08, L10, M01 give design regions in parameter space | addressed (K4.1); novelty vs. the literature not established |
| G5 **PCC-capacitance effect on the PLL stability boundary** | M15 includes the capacitor but does not sweep it; M01's benchmark has one | partly: the M5A post-hoc test shows the project's no-capacitor model class over-estimates the benchmark's limits by up to 37 % — a fidelity caveat, not a contribution |
| (not a gap) PLL-internal damping / lead / notch / impedance reshaping as weak-grid remedies | M02–M05, M07, M12, M16 | the Phase-M strong baselines SF_PLEAD and SF_PLUS are established ideas; only their fair comparison is new |
| (not a gap) delay-aware current-loop design | L11–L14, M10 | established |

## 3. Three candidate contributions

**Contribution A — a new or significantly improved robust controller with verified superiority.** Not supported. Every control element in the package (PCC feed-forward gain, PLL input filter, virtual resistance, delay predictor, PLL lead, PLL notch, SSDC lead-lag on the PLL frequency) exists in the verified literature (L07, L12, L20, L21, M02–M05, M12–M14, M16). The SSDC's measured advantage over the strongest re-optimised SSDC-free design is at or below the pre-registered threshold and is bound- and envelope-conditional (M7); no element shows verified superiority over an external published design (M5A: no benchmark of the project's own plant was reproduced).

**Contribution B — a reproducible co-design methodology** (delay as a design variable with mismatch, measured-requirement classes, robust training set, exact-delay verification, hold-out, equal-budget attribution). Partly supported. The pieces are not new (M09, M10, L21, L29, L30 are robust/optimisation-based designs; L08/M01 give design regions), but the sample contains no method that (i) treats the predictor horizon as a design variable under delay uncertainty, (ii) defines the design class by measured in-grid PLL bandwidth and grid-code reactive-current response, and (iii) attributes a supplementary loop by equal-budget co-optimisation with pre-registered endpoints. Whether this combination is "significant" novelty is a judgement the sample cannot settle; it is a credible methods contribution, not a demonstrated one.

**Contribution C — a model-fidelity and fair-comparison study** showing when apparent SSDC benefits appear or disappear after physically consistent modelling and optimised-baseline comparison. Supported by the Phase K–M chain: (i) the Stage-4 null result and the Phase-L reversal were both artefacts of the optimisation budget/basin coverage; (ii) at the Phase-L bounds a converged comparison gives a +0.03…+0.06 SSDC increment in class P30A and none in class R; (iii) at physically justified expanded bounds the training objective saturates and the hold-out ranking is decided by the training envelope (M2/M2b), not by the SSDC; (iv) the switching EMT reproduces the averaged model's SSDC effect within a quantified realisation spread, while the benchmark comparison shows the model class is optimistic without a PCC capacitor. No verified row contains this kind of controlled comparison for supplementary damping (G1–G3). **This is the contribution with demonstrable novelty beyond the sample**, with the stated limits (sample size; single plant; L-filter model class).

## 4. What must not be claimed

- That PLL lead/notch, feed-forward shaping, virtual resistance or predictors are new (M02–M05, M07, M14, M16, L12).
- That supplementary damping of PLL/weak-grid modes is new (M11–M13, L01).
- That optimisation-based or H∞ robust GFL design is new (M09, M10, L29, L30).
- That the project's plant has been validated against a published result (M5A).
- Any quantum/VQLS or real-time-adaptation advantage (none tested in Phase M; Phases D–F found none).

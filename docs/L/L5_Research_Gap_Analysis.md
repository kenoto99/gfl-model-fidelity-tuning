# L5 — Research Gap Analysis (verified literature only)

Basis: `results/L/L5_Verified_Literature_Matrix.csv` (30 rows; 23 VERIFIED with DOI read from a fetched publisher/repository record, 4 VERIFIED-NO-DOI, 1 PARTIAL, 2 NOT VERIFIED — see `results/L/L5_verification_log.md`). Only rows marked VERIFIED or VERIFIED-NO-DOI are used to support a statement below; PARTIAL/NOT VERIFIED rows (L13 Pan et al. 2014, L24 Feltes et al. 2009, L25 VDE-AR-N 4120) are cited only as "reported, not verified". Access limits: `api.crossref.org`, `doi.org` and IEEE Xplore were not reachable from this environment; verification used institutional repositories, DOAJ and publisher landing pages that print the DOI. Full texts were read only where open (Wu 2021 accepted manuscript, Morris 2020 abstract/accepted text, Rosso 2021, Wang 2020 OJIA, Hatziyaldeniye 2022 OAJPE). This is a **sampled** survey of ~30 papers, not a systematic review; the gap statements are therefore "not found in the verified sample", never "absent from the literature".

## 1. What the verified literature establishes, by topic

| Topic (brief) | Verified rows | State of knowledge |
|---|---|---|
| Converter-driven instability in weak grids | L01, L02, L05, L06, L07, L08, L10, L28 | Low-frequency (2–10 Hz) and PLL-driven instability of GFL converters at low SCR is well explained: PLL phase lag reduces the damping of the outer-loop / synchronisation mode (L01), SCR and PLL gains jointly set the margin (L02, L10), 4 Hz vs 30 Hz modes distinguished by the loops involved (L06), controller-bandwidth interaction regions ("avoid 5–30 Hz PLL bandwidth in very weak grids") (L08), overviews in L05, L28. |
| Impedance-based analysis | L03, L04, L05, L15, L20 | dq and SISO impedance/admittance models of GFL converters including PLL and delay are mature (L03, L04); passivity-based assessment (L15); a symmetrical PLL yields a SISO model and better weak-grid stability (L20). |
| Delay-aware control | L11, L12, L14, L15, L20 | Computation/PWM delay as the limiting factor for current-loop and active-damping design is established for LCL filters (L11, L12, L14); delay compensation (prediction) is standard (L12; L13 reported). |
| PLL / current-loop co-design and PCC feed-forward | L07, L08, L10, L20, L21, L22 | Co-design regions (L08), parameter-design criteria for weak-grid current control (L10), robust vector control explicitly including PLL dynamics (L21), a "universal" controller (L22), advanced vector control with AC-voltage support (L07). Feed-forward reshaping and PLL input filtering are known levers (L20, L21). |
| Robust control under SCR uncertainty | L21, L22, L29, L30 | Robust vector control for very weak grids (L21); optimisation-based tuning for large-signal robustness (L29) and for post-fault recovery (L30) under weak-grid conditions. |
| Supplementary damping control | L01, L16, L17, L18 | Supplementary/additional damping on converters: compensator in the power loop (L01), SSI damping on DFIG converters (L16), SSCI mitigation by MTDC (L17), coordinated POD via offshore-wind HVDC (L18). The baselines in these works are the *unchanged* standard controls. |
| Joint multi-objective optimisation | L29, L30 | Optimal controller design for GFL transient stability (L29), Nyquist-constrained optimisation of controllers for transient recovery of GFL inverters in weak grids (L30). |
| Nonlinear stability and current limits | L09, L26, L28, L29 | PLL transient (large-signal) stability of GFL converters, with design-oriented criteria (L09); current-limit effects discussed in GFM reviews (L26); synchronisation stability overview (L28). |
| Grid-code performance requirements | L23 (standard), L24 PARTIAL, L25 NOT VERIFIED | IEEE 2800-2022 defines reactive-current response time requirements; SDLWindV 30/60 ms figures are *reported* via secondary citation only. |

## 2. Gaps as they appear from the verified sample

G1 — **Fair attribution of supplementary damping against re-optimised conventional loops.** In every verified supplementary-damping paper (L01, L16, L17, L18) the comparator is the standard controller with its original tuning; none re-optimises the inner loop / PLL / feed-forward with the same requirements, budget and uncertainty set before adding the supplementary controller. The Phase-K/L equal-budget co-optimisation with a null result is not found in the sample. (Supports Framing C.)

G2 — **Measured-requirement design classes instead of parameter floors.** L08 and L10 give design regions in parameter space (PLL bandwidth, gains); L29/L30 optimise with transient-stability objectives. A design class defined by *measured* closed-loop quantities (in-grid PLL tracking bandwidth, grid-code reactive-current rise/settling time, actuator bandwidth) across the uncertainty set, rather than by PLL natural frequency or gain bounds, is not found in the sample. However, the finding that a damping-only objective pushes the PLL to its slowest allowed setting is consistent with L08's avoidance band and is a quantification, not a new mechanism. (Supports Framing B partially.)

G3 — **Delay as a design variable with mismatch.** Delay compensation (L12, L13) assumes a known delay; L10 treats delay as a parameter. Optimising a predictor horizon as a design variable held fixed across a delay-uncertainty set, with exact-delay verification, was not found in the sample. This is a methodological detail rather than a stand-alone contribution.

G4 — **Model-fidelity effect on controller *rankings*.** L05/L15/L28 discuss model fidelity for stability analysis; none of the verified rows reports whether the ranking of competing controllers changes between an averaged model with exact delay, a sampled-data model and a switching EMT model. Phase K4.6 and Phase L2B provide that comparison for one plant **with the Stage-4 designs**: their ranking and the small SSDC effect of those designs are unchanged between the three model forms; the L3 winners were cross-checked in the EMT only in the addendum `L2_emt_L3winners.csv` (review L6-4). (Supports Framing B.)

G5 — **Saturation-induced loss of synchronism of damping-optimal slow-PLL designs under a grid-code phase jump.** L09 and L28 establish PLL transient instability mechanisms and L26 discusses current limits for GFM; the specific observation that the *highest small-signal damping* designs of a damping-only optimisation fail a 25° jump through voltage-limit-induced spurious equilibria, while performance-constrained designs survive, is a reproducible finding within the project's model. Its novelty relative to the full literature is not established (L09-type analyses may already predict it).

## 3. What is NOT a gap (claims the project must not make)

- That PCC feed-forward reduction, PLL input filtering, virtual resistance or a delay predictor improve weak-grid stability: all are established levers (L07, L12, L20, L21).
- That supplementary damping controllers can damp weak-grid or sub-synchronous oscillations: established (L01, L16–L18).
- That optimisation-based GFL tuning for weak grids is new: L29 and L30 precede this work.
- That the project's benchmark agrees with a published result: it does not (L2A).
- Anything concerning quantum/VQLS advantage: no verified row concerns it and the project claims none.

## 4. Coverage limits of this survey

- ~30 papers, sampled by topic; systematic coverage of 2022–2026 was not possible (IEEE Xplore not reachable; search results biased to open repositories).
- Three rows unverified or partial; grid-code numeric requirements (SDLWindV, VDE-AR-N 4120) rest on secondary citation.
- No paper on "supplementary damping vs re-optimised inner loop" was found, but the absence of a found paper is weak evidence at this sample size. An IEEE Access submission would require a systematic search (Scopus/IEEE Xplore) before asserting G1 as a gap.

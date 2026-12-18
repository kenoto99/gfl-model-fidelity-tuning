# N3.3 — Published benchmark recovery

Three kinds of evidence are kept apart throughout Phase N:

| kind | what it tests | Phase-N items |
|---|---|---|
| published benchmark reproduction | our modelling method against numbers published by others (and, for Burgos-Mellado, confirmed on their rig) | §1 (Wu et al. 2021), §2 (Burgos-Mellado et al. 2019) |
| independent switching-model cross-validation | our own plant/controller linear results against an independently written switching EMT of the same system | `N3_EMT_Validation.md` |
| internal numerical consistency | Padé seeds vs exact roots, argument-principle completeness, sampled-data model, unit tests | `N1_Corrected_Objective.md`, `N_unit_tests.json` |

Scripts: `src/M5_burgos.py` (Phase-M independent SI model, unchanged), `src/N3_burgos_delay.py` (delay sensitivity, new). Results: `results/M/M5B_*`, `results/N/N3_burgos_delay_sensitivity.csv`, `N3_burgos_delay_summary.json`.

## 1. Wu et al. 2021 (IEEE TPWRS 36(6) 5944–5947, DOI 10.1109/TPWRS.2021.3099341) — status NOT COMPLETED (unchanged)

Parameter provenance (re-checked against the Phase-M record, which was read from the Strathprints copies 77059 / 74448 / 73298):

| parameter | status | effect on reproduction |
|---|---|---|
| control gains (current loop, PLL, P and V outer loops) | published (Table I of the letter / TSTE companion); loop bandwidths reproduced exactly in K4.5 | — |
| grid impedance, SCR 1.1, X/R | published; per-unit reproduced | — |
| digital delay 0.4 ms | published in the TSTE companion only | included |
| **grid source voltage u_g** | **not published** (U_s = 1.0 pu is the regulated PCC voltage) | the 11 Hz vs 14 Hz contrast exists only for u_g ∈ [1.022, 1.041] pu (K4.5) — the decisive published number depends on an unpublished quantity |
| converter operating point (Q, i_d, i_q) | not published (follows from u_g) | same |
| feed-forward architecture | not stated in the letter | secondary |
| numeric dynamic results | none (Simulink/RTDS figures only) | no tabulated target |

No supplemental material is attached to the letter on IEEE Xplore according to the Phase-M survey, and the authors' data were not obtained. Choosing u_g to obtain agreement would be calibration to the target and is excluded by the brief. The benchmark remains NOT COMPLETED; nothing in Phase N changes this.

## 2. Burgos-Mellado et al. 2019 (Energies 12(7):1227, DOI 10.3390/en12071227) — PARTIALLY REPRODUCED, with the missing parameter now identified

Exact parameter provenance (every value as transcribed in `results/M/M5_benchmark_candidates.md` from the publisher PDF; the MDPI HTML page could not be re-fetched in this session because the fetch needed an interactive permission that was not available — the Phase-M transcription is used; no value was changed):

| parameter | value | source in the paper | status |
|---|---|---|---|
| L1, R1 | 2.3 mH, 0.2 Ω | Table 1 | published |
| C1 (shunt at the PCC; PLL measures its voltage) | 10 µF | Table 1 | published |
| R_g | 0.8 Ω | Table 1 | published |
| L_g ↔ SCR | 25.2/30.4/35.4/40.4/45.6 mH ↔ 2.5942/2.1652/1.8577/1.6265/1.4463 | Table 3 | published |
| V_g | "230√2 V (line to line)" as printed | Table 1 | ambiguous — primary reading 325.3 V dq amplitude (makes Table-2 gains consistent with the published PLL bandwidths to 1.3 %); secondary 265.6 V run and reported |
| frequency | 50 Hz | not stated | assumed (both institutions on 50 Hz systems) |
| PLL (k_p, k_i, bandwidth) ×10 | Table 2 | published | — |
| current PI | k_p 23.5422, k_i 10701 (200 Hz loop) | text | published |
| operating point | i_d* 18 A nominal, i_q* 0 | text | published |
| PCC feed-forward | none | Eqs. 8–9 | published (absent) |
| **computation / PWM delay, sampling** | **not stated**; average model "ΔV* ≈ ΔV" | — | **missing** — the only free structural parameter |
| C1 connection | star | not stated | assumed |
| P_rated in the SCR definition | not stated numerically (rig 5 kW) | — | not needed (SCR table given) |

Reproduction status (Phase M, unchanged, gate declared before computation): T1 — all 15 published model values of the maximum stable current reproduced within 0.08 A; T2 — the two "crossing" statements (first unstable Table-2 bandwidth at nominal current: 72.136 Hz at SCR 2.5942, 30.898 Hz at SCR 1.4463) not matched: our model gives the next row (82.388 Hz, 40.723 Hz). The paper's own Table 6 lists 30.898 Hz at SCR 1.4463 as stable at 18 A, which our model reproduces and which contradicts its crossing sentence; the 72.136 Hz statement is read from a damping-vs-bandwidth figure where our damping is +0.020.

### How the missing delay affects the reproduction (new, `N3_burgos_delay.py`)

The commanded voltage is passed through a Padé-[3/3] delay of T before the filter, everything else unchanged; every delay value is reported, none is selected:

| delay T | first unstable PLL-table row at 18 A, SCR 2.5942 (published 72.136 Hz) | SCR 1.4463 (published 30.898 Hz) | note |
|---|---|---|---|
| 0 (Phase M) | 82.388 | 40.723 | PLL mode (70.6 Hz / 30.8 Hz) |
| 50 µs | 82.388 | 40.723 | |
| **100 µs** | **72.136 (matches)** | 40.723 | PLL mode |
| 150 µs | 10.277 (every row unstable) | 10.277 | the L1–C1 resonance (1.92 kHz) becomes unstable for every PLL setting |
| 200 µs | 10.277 | 10.277 | resonance at 1.65 kHz |
| 300 µs | 10.277 | 10.277 | resonance at 1.33 kHz |

Reading (corrected after review N4-9): the 100 µs row that "matches" the SCR-2.59 sentence is not evidence for a 100 µs delay. At the published 72.136 Hz row the zero-delay model's PLL root is only marginally stable (Re ≈ −8.5 s⁻¹); a small delay flips it (Re ≈ +1.7 s⁻¹), so almost any perturbation would produce the "match". At the same time the 100 µs delay degrades the main published target: the five finite maximum-current values move from ≤ 0.08 A error (zero delay) to 0.50–0.66 A error (reviewer's check `results/N/review_scratch/r3_*`; root values from the reviewer, not re-run independently). Selecting the delay that matches one sentence while worsening the table would be calibration to the target, which the brief excludes. Conclusions: (i) the unpublished delay is the parameter that matters for the crossing statements, and the paper's results are most consistent with a negligible delay in their small-signal model (as their "ΔV* ≈ ΔV" assumption states); (ii) the SCR-1.45 sentence contradicts the paper's own Table 6; (iii) with this filter, delays ≥ 150 µs destabilise the LC resonance for every PLL setting. The benchmark remains **PARTIALLY REPRODUCED**; the T2 mismatch is **not explained**.

Relevance to Phase N: this benchmark is the only external, hardware-confirmed point of comparison the project has, and it contains a PCC capacitor. Phase M's post-hoc finding that removing the capacitor over-estimates the stability limits by up to 37 % motivated the N2 filter-fidelity study; N2 finds the stronger effect in the opposite direction for the project's own designs (a capacitor makes the predictor feed-through loop ill-posed).

## 3. Other benchmarks

The two other candidates of the Phase-M survey (Z. Wang, USF dissertation 2022; Huang, Xin, Dong, Dörfler, arXiv 1903.05489) have outer loops and large shunt capacitances that put them outside the fixed-current GFL model class, and give single critical values without tabulated eigenvalues; they were not pursued. No additional independently published numerical benchmark with a complete parameter set for a fixed-current GFL converter with a delay-compensating current controller was found in the Phase-M/N literature samples (`N3_Verified_Literature_Matrix.csv`, gap (g)).

## 4. Statement of what is and is not validated externally

| claim | external validation |
|---|---|
| modelling method (averaged dq, numerical linearisation, PLL–weak-grid interaction) | supported by Burgos-Mellado (15/15 table values) |
| the project's plant, bounds and controller designs | none (different plant, no hardware) |
| the N0/N1 well-posedness mechanism (predictor feed-through, neutral chain) | not externally benchmarked; verified internally (exact roots, argument principle, sampled-data model, independent EMT) |
| the N2 capacitor result (instability of the Phase-M designs with any C_PCC) | consistent in direction with the Burgos-Mellado capacitor sensitivity; verified by the independent EMT (N3_EMT_Validation.md); no external hardware |

# M5A — Independent Benchmark

**Status.**
- **Wu et al. 2021 (TPWRS): NOT COMPLETED** — the reason is now pinned down: none of the three Wu et al. papers that define the model publishes the grid source voltage, the reactive operating point or the current operating point (§1).
- **Burgos-Mellado et al. 2019 (Energies, open access): PARTIALLY REPRODUCED by the pre-declared gate** — 15/15 published maximum-stable-current values reproduced within 0.08 A; 0/2 "crossing" statements matched as declared (§2).
- **What this benchmark validates:** the modelling *method* (averaged dq, PLL–weak-grid interaction, numerical linearisation) by an independent implementation against a published model that the authors themselves confirmed on a laboratory rig. It does **not** validate the project's plant, whose parameters, filter topology and control structure differ.
- **Key side result (post hoc, labelled):** removing the benchmark's 10 µF PCC capacitor — which turns it into the project's model class — over-estimates the published stability limits by 2.3–4.8 A (up to 37 %).

Code: `src/M5_burgos.py` (independent implementation; imports no project model code), `src/M5_burgos_noC.py` (post-hoc sensitivity). Protocol declared before computation: `results/M/M5B_burgos_protocol.json`. Results: `results/M/M5B_burgos_results.csv`, `M5B_burgos_summary.json`, `M5B_burgos_noC.csv`. Source survey: `results/M/M5_benchmark_candidates.md` (written by a separate search agent; every number there carries the URL it was read from).

## 1. Wu et al. — exact reason for non-reproduction

| Item | Finding (sources re-read 2026-10-10: Strathprints 77059 = TPWRS letter; 74448 = TSTE 12(2) 2021 companion, doi 10.1109/TSTE.2020.3034791; 73298 = TPWRD 2020, doi 10.1109/TPWRD.2020.3009517) |
|---|---|
| Model structure | SISO transfer-function model from the TSTE companion; active-power and AC-voltage outer loops; PCC voltage feeds the PLL |
| Control gains | published (Table I); consistency verified in K4.5 (loop bandwidths reproduced exactly) |
| PLL bandwidth interpretation | ω_pll is the natural frequency of the second-order PLL term (K4.5); the −3 dB bandwidth is about twice as large |
| **Grid source voltage** | **not published in any of the three papers.** U_s = 1.0 pu is the PCC voltage, regulated by the AC-voltage loop (TSTE: "u_g, u_s, u_c are the grid voltage, the PCC voltage and the VSC output voltage"); u_g, Q, i_d and i_q are never given numerically |
| Converter operating point | follows from the unpublished u_g; the 11 Hz vs 14 Hz contrast exists only for u_g ∈ [1.022, 1.041] pu at ζ 0.707 (J3/K4.5) |
| Per-unit bases | reproduced (SCR 1.1000 from the R_g, L_g data) |
| Disturbance / simulation setup | P* step 0.9 → 1.0 pu at 2.5 s; Simulink/RTDS; no numeric dynamic results |
| Feed-forward architecture | not stated in the letter |
| Digital delay | 0.4 ms in the TSTE companion; not stated in the letter |

Conclusion: the decisive published contrast depends on a quantity that is not published. Choosing u_g to obtain agreement would be calibration to the target, and that is excluded. **NOT COMPLETED** (unchanged from K5/L2A; no further effort can resolve it without the authors' data).

## 2. Alternative benchmark — Burgos-Mellado et al., Energies 12(7):1227, 2019, doi 10.3390/en12071227

Selected from three candidates (`M5_benchmark_candidates.md`) as the only open-access paper found with all of the following: fixed current references, no outer loops, a complete PLL gain table, an explicit L_g ↔ SCR table, and numeric stability-boundary results corroborated on hardware.

**Independent model.** SI-unit dq, 10 states as in the paper's Eq. (44): converter current, current-PI integrators, PLL angle and integrator, PCC capacitor voltage, grid current. PI current control in the PLL frame with cross-coupling decoupling and no PCC feed-forward; average model with no delay.

**Declared assumptions (before computation).**
- Grid voltage |V_g| = 230√2 = 325.3 V as the dq amplitude. This was chosen because it makes the published PLL gains consistent with their published bandwidths to 1.3 %; a 265.6 V reading is run as a secondary.
- 50 Hz.
- Star-connected C1.

### Results (primary reading)

| SCR | PLL BW (Hz) | published max stable i_d (model / rig), A | ours, A | match |
|---|---|---|---|---|
| 1.8577 | 10.3–40.7 | 18 / 18 (no limit) | ≥ 18 | yes ×4 |
| 1.8577 | 51.5 | 15.7 / 14.5 | 15.78 | yes |
| 1.6265 | 10.3–30.9 | 18 / 18 | ≥ 18 | yes ×3 |
| 1.6265 | 40.7 | 17.5 / 16.5 | 17.57 | yes |
| 1.6265 | 51.5 | 11.8 / 10.0 | 11.81 | yes |
| 1.4463 | 10.3–30.9 | 18 / 18 (30.9 Hz rig: 16.5) | ≥ 18 | yes ×3 |
| 1.4463 | 40.7 | 13.2 / 13.5 | 13.22 | yes |
| 1.4463 | 51.5 | 8.7 / 8.5 | 8.76 | yes |

**T1: 15/15 within tolerance; every finite limit within 0.08 A of the published model value.**

**T2 (crossing statements).** At 18 A, the first unstable Table-2 row is 82.4 Hz (published: 72.1 Hz) at SCR 2.59 and 40.7 Hz (published: 30.9 Hz) at SCR 1.45.
- At the published rows our damping is +0.020 (SCR 2.59) and +0.138 (SCR 1.45). The declared adjacent-row rule required |ζ| < 0.01, so **0/2 match**.
- The paper is internally inconsistent here. Its own Table 6 lists 30.9 Hz at SCR 1.45 as stable at 18 A, which agrees with our result and contradicts its text. Its 72.1 Hz statement is read from a damping-vs-bandwidth figure (Fig. 7) where our damping is 0.020, i.e. nearly zero.
- This is reported as a mismatch, as declared, and not re-interpreted.

**Secondary reading (265.6 V):** T1 13/15, T2 1/2 (PARTIALLY REPRODUCED). The primary reading matches the table far better (max error 0.08 A vs 1.55 A); both readings were declared before computation.

**Gate (declared): PARTIALLY REPRODUCED** (T1 ≥ 80 %, T2 not met).

## 3. Post-hoc sensitivity: the project's model class on the benchmark (labelled; not part of the gate)

The project's plant has an L filter and an algebraic PCC, with no shunt capacitance. Re-running the benchmark with C1 reduced 1000× (10 nF):

| SCR, BW | published model | with C1 = 10 µF (ours) | without C1 (project's model class) |
|---|---|---|---|
| 1.8577, 51.5 Hz | 15.7 A | 15.78 | 18.0 (+2.3) |
| 1.6265, 40.7 Hz | 17.5 A | 17.57 | 18.0 (+0.5) |
| 1.6265, 51.5 Hz | 11.8 A | 11.81 | 15.96 (+4.2) |
| 1.4463, 40.7 Hz | 13.2 A | 13.22 | 18.0 (+4.8) |
| 1.4463, 51.5 Hz | 8.7 A | 8.76 | 12.67 (+4.0) |

A PCC capacitor of about 0.06 pu susceptance moves the PLL weak-grid stability boundary by up to 37 % in current. A model class without it is optimistic for this system.

This does not show by itself that the project's plant is mis-modelled: the project's plant has no PCC capacitor by assumption. It does show that **the project's stability margins are conditional on that assumption**, and that the omission of filter or cable capacitance is a first-order fidelity question for PLL-driven weak-grid stability. The verified literature sample did not contain a study that maps PCC capacitance against the PLL boundary (M5 literature, gap (f)).

## 4. What counts as independent validation in Phase M

| Evidence | Kind | Status |
|---|---|---|
| Wu et al. 2021 | external published result for a similar plant | NOT COMPLETED (unpublished datum) |
| Burgos-Mellado et al. 2019 | external published model + hardware, different plant | PARTIALLY REPRODUCED (strong on the main table) — validates the method, not the project's plant |
| Switching EMT vs dq (M4B) | cross-validation of the project's own model by an independent implementation | model-internal agreement, **not** independent physical validation |
| Hardware | — | none |

The project's specific plant and controller results therefore remain **without independent physical validation**.

# K4.5 — Independent Benchmark Recovery (G. Wu et al., IEEE TPWRS 2021)

**Gate status: K5 BENCHMARK GATE: NOT COMPLETED.** The decisive published contrast ("PLL 11 Hz oscillatory, 14 Hz damped" at the published operating point) is still not reproduced under the documented assumptions. What was recovered, what was newly reproduced, and why the gate stays closed are set out below. No unpublished parameter was tuned.

Code: `src/K4_5_benchmark.py` (re-uses the Phase-J3 implementation `src/J3_benchmark.py` unchanged). Results: `results/K/K4_Parameter_Provenance.csv`, `K4_5_loop_margins.csv`, `K4_5_benchmark.json`. Log: `logs/K/K4_5_benchmark.log`.

## 1. Sources retrieved

| Item | Status |
|---|---|
| Version of record, IEEE Xplore (doi 10.1109/TPWRS.2021.3099341) | **not accessible** from this environment (paywalled) |
| Accepted manuscript, University of Strathclyde repository (Strathprints 77059) | retrieved and read (text extraction); Table I and the text were transcribed |
| Supplementary information | none exists for this letter |
| Reference [6] (Wu et al., IEEE Trans. Sustainable Energy 12(2), 2021, the source of the SISO model) | not accessible |

The accepted manuscript may differ from the version of record. The text extraction of the 4-page letter loses the fraction layout of Eq. (1)–(2), so **the paper's own SISO expression could not be transcribed unambiguously** (the unit of k₂ = 1/ω_OL,AC − 1.5(i_cd0 X_g)²/(u_sd0 m) is unclear from the extracted text, and m is only given as "m ≈ 1.5 u_sd0"). It was therefore **not re-implemented**: an equation reconstructed by guessing is not an independent benchmark.

## 2. Parameter provenance

Full table: `results/K/K4_Parameter_Provenance.csv` (21 rows). Summary:

| Parameter | Published value | Derived value | Assumed value | Source location |
|---|---|---|---|---|
| Ratings, f | 12 MW / 35 kV / 50 Hz | | | Table I |
| R_g, L_g; SCR | 0.928 Ω, 295.4 mH; 1.1 | SCR from R_g, L_g = 1.1000; X/R = 100 | | Table I |
| R_eq, L_eq | 1.021 Ω, 65 mH | | | Table I |
| pu base | | | amplitude-invariant dq; V_base = √(2/3)·35 kV (checked: reproduces all published loop bandwidths) | not stated |
| PLL k_p, k_i | 3.4e-3, 0.1672 | ω_n = 2π·11.00 Hz, ζ = 0.703 | | Table I |
| "PLL bandwidth" ω_pll = 2π·11 | | **equals the natural frequency** of the second-order term; the stand-alone −3 dB bandwidth at ζ 0.703 is 22.7 Hz | | Table I; Eq. (1) form |
| PLL ζ | "1 0.707" (two entries, condition not stated) | 0.703 from the gains | 0.707 base; 1.0 sensitivity | Table I |
| P loop k_p, k_i | 1.12e-6, 8.79e-4 | k_i (pu)/2π = 6.00 Hz; T_i·ω_CL = 1.0007 | | Table I |
| U loop k_p, k_i | 5.17e-4, 0.41 | k_i X_g/2π = 6.06 Hz; T_i·ω_CL = 0.990 | acts on i_q* | Table I |
| Current loop k_p, k_i | 51.04, 801.76 | 124.97 Hz; k_i/k_p = R/L (IMC) | decoupling + PCC feed-forward | Table I; structure not stated |
| P*, U* | 1.0, 1.0 pu | | U* is the PCC-voltage set point | Table I |
| Grid source voltage E | | | **1.0 pu (decisive; not stated)** | — |
| Operating point | | Q = 0.618 pu, \|i\| = 1.176 pu, i_cq0 = −0.618; k₁ = X_g i_cq0/u_sd0 = −0.562 (inside the paper's stated range (−1, 1)) | follows from E | — |
| Delay / sampling / RTDS step | | | none / not published | — |
| Published numeric results | none: no eigenvalues, damping or margins; qualitative figures only | | | Figs. 2, 3, 5, 7 |

## 3. The 11 Hz vs 14 Hz question, re-examined point by point

| Check requested | Finding |
|---|---|
| PLL bandwidth definition | The paper's ω_pll is the natural frequency of (s² + 2ζω_pll s + ω_pll²) and is called "bandwidth" and "corner frequency". With the published gains the stand-alone −3 dB bandwidth is 22.7 Hz (11 Hz) and ≈ 29 Hz (14 Hz). Our reproduction scales k_p, k_i with the same design rule, so the comparison is like for like. |
| PI gains | Published; consistency checks pass (Table above). |
| Current-loop implementation | IMC design confirmed (k_i/k_p = R_eq/L_eq to 5e-5); decoupling and feed-forward assumed present. Without feed-forward both PLL settings are far more unstable (J3 §4), so the assumption is conservative for agreement. |
| Grid impedance and pu base | Consistent (SCR 1.1000 reproduced). |
| Grid source voltage and PCC operating point | **E is not published.** The classification depends on it: at ζ 0.707 the R1+R2 contrast (11 unstable, 14 stable) appears only for E ∈ [1.022, 1.041] pu (J3); at ζ 1.0 it appears at E = 1.02 (this stage, §4). |
| Converter operating mode | Active-power control with AC-voltage control (as stated). |
| Feed-forward topology | Assumed PCC-voltage feed-forward in the current loop (standard; not stated). |
| Digital delay / sampling | Not published; not modelled (our J3 model is continuous). A converter delay would reduce the phase margin further, i.e. move the result away from agreement, not towards it. |
| RMS / phasor / instantaneous | The paper uses a detailed Simulink model and RTDS; ours is a dq-average model with an algebraic network. The difference cannot be quantified without the authors' model. |

## 4. New quantitative comparison: the active-power-loop open-loop margins

The paper's argument (its Fig. 2(c), Eq. (4)) is about the open-loop transfer function of the active-power loop: gain crossover at ω_c ≈ ω_OL,PC = 2π·6 rad/s and a phase margin that becomes negative ("unstable region") for small PLL bandwidth. With the full J3 state-space model the loop was broken at the power-PI output (all other loops closed) and L(jω) = C_PC(jω)·G(jω) computed. The paper publishes no numeric margins, so only the crossover location and the margin sign/trend can be compared.

| E (pu) | ζ_PLL | PLL 10 / 11 / 12 / 14 / 16 Hz: crossover f_c (Hz) | phase margin (°) | critical mode f (Hz) | stable |
|---|---|---|---|---|---|
| 1.00 | 0.707 | 7.07 / 7.45 / 7.55 / 7.05 / 6.43 | −67 / −63 / −54 / −30 / −13 | 4.8 / 5.0 / 5.2 / 5.5 / 5.7 | no / no / no / no / no |
| 1.00 | 1.0 | 5.84 / 5.96 / 6.01 / 5.98 / 5.88 | −27 / −24 / −20 / −12 / −6 | 4.9–5.6 | no ×5 |
| 1.02 | 0.707 | 5.98 / 6.04 / 5.95 / 5.73 / 5.54 | −30 / −22 / −14 / −2 / +6 | 5.0–5.8 | no / no / no / no / **yes** |
| 1.02 | 1.0 | 5.27 / 5.33 / 5.36 / 5.36 / 5.32 | −7 / −4 / −1 / **+4.5** / +8.5 | 5.0–5.7 | no / no / no / **yes** / yes |
| 1.05 | 0.707 | 5.17 / 5.18 / 5.16 / 5.09 / 5.02 | +1 / +6 / +11 / +17 / +21 | 5.2–5.9 | yes ×5 |
| 1.05 | 1.0 | 4.84–4.93 | +12 / +14 / +16 / +20 / +22 | 5.2–5.7 | yes ×5 |

Checks (`K4_5_benchmark.json → checks`):
- the sign of the computed phase margin agrees with the eigenvalue stability in all 30 cases (internal consistency of the loop computation);
- the crossover frequency is 5.0–7.6 Hz, i.e. at the outer-loop bandwidth as the paper states (Eq. 4: ω_c = ω_OL,PC) — **reproduced** (within 26 % at E = 1; note that this follows largely from the published PI design rule k_i/2π = ω_OL,PC, so it is a transcription/consistency check rather than an independent dynamic result);
- the phase margin increases monotonically with PLL bandwidth in every row — the paper's R3 **reproduced** (sign/trend only; the paper gives no numbers);
- the critical-mode frequency is 4.8–5.9 Hz, consistent with the statement that the 6 Hz outer-loop bandwidth sets the oscillation frequency — R4 **reproduced** (qualitative);
- **R2 (14 Hz stable at the published operating point) not reproduced at E = 1.0 for either ζ.** The contrast appears at E = 1.02 with ζ = 1.0 (one of the two ζ entries in Table I) and at E ∈ [1.022, 1.041] with ζ = 0.707. Since E is unpublished, adopting such a value would be calibration to the target; it is reported, not adopted.

## 5. What "reproduce at least one independently published quantitative result" amounts to here

The only quantitative published statements are (i) the parameter-derived loop bandwidths (reproduced exactly from the gains: 11.00 Hz, 6.00 Hz, 6.06 Hz, 124.97 Hz), (ii) the crossover location ω_c = ω_OL,PC (reproduced within 26 %, largely a consequence of the published design rule), and (iii) the inequality k₁ ∈ (−1, 1) (k₁ = −0.562). The modal/transient statements are qualitative (figures without numbers) and the decisive one is not reproduced. **This does not meet the bar of an independently validated benchmark.**

## 6. Alternatives tried / not available

- No other published weak-grid grid-following benchmark with a complete, accessible parameter table and numeric eigenvalues was obtained in this environment (the Stage-3 and J3 searches found none; IEEE/CIGRE test systems were not accessible with full data).
- **Discrete-time cross-validation of the project's own model** (sampled-data controller + ZOH vs continuous + pure delay) was performed instead and is reported in `K4_6_Exact_Delay_Numerical_QA.md` §5. **It is labelled as model-form cross-validation, not as benchmark reproduction.**

## 7. Gate verdict

**K5 BENCHMARK GATE: NOT COMPLETED.**

Required to complete: the authors' model or the unpublished grid-source voltage and topology; or a benchmark that publishes numeric eigenvalues. Everything else in this project remains "validated within the stated model", not against an independent published result.

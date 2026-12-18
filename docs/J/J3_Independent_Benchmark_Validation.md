# J3 — Independent Benchmark Validation

**Gate status: NOT COMPLETED.** No published weak-grid grid-following benchmark has been reproduced closely enough to count as independent validation. The partial results below are reported in full, but they do not amount to benchmark agreement and must not be presented as such.

Evidence labels used here:
- **PUBLISHED** — taken from the cited source.
- **DERIVED** — computed from published values.
- **ASSUMED** — not stated in the source.
- **NEWLY COMPUTED** — produced by this phase's code.
- **POST-HOC** — a sensitivity explored after seeing the results.

An independent reviewer agent spot-checked this report (`docs/J/J_Independent_Review_J3_J4.md`). Its corrections are incorporated: POST-HOC tags, the grid-limited wording of §5, and provenance of the P = 0.9 and 20 Hz values.

## 1. Benchmark selection

| Item | Value |
|---|---|
| Reference | G. Wu, H. Sun, B. Zhao, S. Xu, X. Zhang, A. Egea-Alvarez, S. Wang, G. Li, Y. Li, X. Zhou, "Low-frequency converter-driven oscillations in weak grids: explanation and damping improvement," *IEEE Trans. Power Systems*, 36(6), 5944–5947, 2021 |
| DOI | 10.1109/TPWRS.2021.3099341 |
| Parameter source | Table I of the accepted manuscript: https://strathprints.strath.ac.uk/77059/ |
| Caveat | The accepted manuscript may differ from the version of record. The version of record was not accessed. |

Why this benchmark was chosen:
- It is a grid-following VSC on a very weak grid (SCR 1.1, X/R about 100).
- It uses an SRF-PLL, a PI current loop, and PI active-power and AC-voltage outer loops.
- Its full parameter table is publicly accessible.
- It states falsifiable small-signal and time-domain claims.

Limitations of the benchmark itself:
- It is not a BESS model: there is no DC side or battery.
- It publishes **no numeric eigenvalues**. Its claims are qualitative and come from time-domain figures.

Other candidates were considered but are not used. These include the IEEE/CIGRE weak-grid test systems and the Hatziargyriou et al. task-force examples. We could not obtain them with complete parameter tables in this environment, and we have not reproduced any of them.

## 2. Parameter provenance

All values are stored in `results/J/J3_benchmark.json → table_I, provenance`.

**PUBLISHED (Table I):**
- 12 MW, 35 kV, 50 Hz.
- Grid impedance: Rg = 0.928 Ω, Lg = 295.4 mH.
- Converter-side impedance: Req = 1.021 Ω, Leq = 65 mH.
- SCR = 1.1.
- PLL: kp = 3.4e-3, ki = 0.1672 (ω = 2π·11).
- Power loop: kp = 1.12e-6, ki = 8.79e-4 (2π·6).
- AC-voltage loop: kp = 5.17e-4, ki = 0.41 (2π·6).
- Current loop: kp = 51.04, ki = 801.76 (2π·125).
- Ps = Us = 1.0.

**DERIVED consistency checks (all pass):**

| Check | Computed |
|---|---|
| SCR from Rg, Lg | 1.09995 |
| Grid X/R | 100.0 |
| PLL natural frequency | 11.001 Hz |
| PLL ζ | 0.703 (Table I lists "1 0.707") |
| Current-loop bandwidth from kp | 124.97 Hz (IMC design; R/L check 1.00005) |
| Power-loop ki (pu) / 2π | 5.997 Hz |
| Voltage-loop ki·Xg / 2π | 6.06 Hz |
| Ti·ωCL, power loop | 1.0007 |
| Ti·ωCL, voltage loop | 0.990 |

These checks confirm the per-unit base assumption: amplitude-invariant dq, with V_base = √(2/3)·35 kV.

**ASSUMED (not stated in the paper):**
- **Grid source voltage:** E = 1.0 pu. *This assumption is decisive* (see §4).
- **Network topology:** no shunt capacitor.
- **Current loop:** decoupling and PCC-voltage feed-forward are present.
- **Power measurement:** taken at the PCC, without a filter.
- **Voltage loop:** active.
- **Limits:** none.
- **Compensator scope:** the PI+CI reset compensator is not reproduced.

## 3. Reproduction results (NEWLY COMPUTED, `src/J3_benchmark.py`)

**Operating point:**
- P = 1.000, U_pcc = 1.000, Q = 0.618.
- |i| = 1.176 pu; PCC angle 64.6°.
- Residual 2.6e-13.

| Published claim | Our result (E = 1.0 assumed) | Status |
|---|---|---|
| R1: PI outer loop with PLL 11 Hz is unstable at P = 1 (growing oscillation after P* 0.9 → 1.0) | critical mode +4.650 1/s at 4.99 Hz | agrees |
| R2: PLL 14 Hz gives effective damping (stable) | critical mode **+3.343 1/s at 5.47 Hz (unstable)** | **does not agree** |
| R3: larger PLL bandwidth improves damping | ζ_crit −0.160, −0.147, −0.131, −0.114, −0.097, −0.079, −0.061 for PLL 10–16 Hz (monotone) | agrees (qualitative) |
| R4: oscillation is tied to the ~6 Hz outer loops | 4.99 Hz critical mode | agrees (qualitative) |
| Time domain (Figs. 3/5): 11 Hz shows growing oscillation, 14 Hz shows damped oscillation | **every P* step to 1.0 loses synchronism within 0.1–0.66 s at both 11 and 14 Hz**; even a linearly stable 20 Hz PLL loses synchronism for steps from 0.9 and 0.97 | **does not agree** |

The decisive published contrast is "11 Hz unstable, 14 Hz stable", and the time-domain behaviour was not reproduced either.

**Linear vs large-signal behaviour** (the P = 0.9 and 20 Hz values are saved in `results/J/J_provenance_checks.json → P3`):
- At P = 0.9, both PLL settings are linearly stable (−7.36 and −11.76 1/s).
- At P = 1, the static transfer limit is close: |V||E|/X ≈ 1.1 pu.
- Our large-signal model is therefore much less robust than the published traces suggest.

## 4. Sensitivity to the assumptions (POST-HOC; reported, not used for calibration)

| Assumption changed | PLL 11 Hz max Re | PLL 14 Hz max Re |
|---|---|---|
| E = 1.05 | −0.89 (stable) | −3.58 |
| E = 0.95 | +12.2 | +13.3 |
| PLL ζ = 1.0 | +3.17 | +2.08 |
| no PCC feed-forward | +26.2 | +31.7 |
| voltage loop disabled | −15.7 | +29.2 (non-monotone; treated as unreliable) |

E at the stability crossing:

| PLL (Hz) | E crossing (pu) |
|---|---|
| 10 | 1.048 |
| 11 | 1.041 |
| 12 | 1.034 |
| 14 | 1.022 |
| 16 | 1.013 |

The R1 + R2 classification is obtained only if E lies in **[1.022, 1.041] pu**. That value is not published. Choosing it after seeing the results would be calibration to the target, so **we do not adopt it** and do not claim agreement. This sensitivity also shows that the stability classification hinges on a value the paper does not give. That is a reproducibility limitation of the benchmark, as well as of our implementation.

## 5. Proposed SSDC applied to the benchmark (NEWLY COMPUTED; secondary)

This step is reported only because the user's instruction orders it *after* reproduction. Reproduction failed, so these results characterise the SSDC on an independently *parameterised* model, not on an independently *validated* one.

**Controller structure:**
- The structure is unchanged (δω_PLL → Δi_d*; washout, LPF, Padé-5 1 ms delay, lead-lag; ±0.10 pu clip).
- The lead-lag centre is moved to the benchmark's open-loop critical mode (4.99 Hz). This is a documented re-design, **POST-HOC**: chosen after observing the benchmark mode.

**Uncertainty set:** 45 cases.
- PLL {10, 11, 12, 14, 16} Hz × E {1.0, 1.02, 1.05} × SCR {1.1, 1.25, 1.5}.
- Without the SSDC, 9 of the 45 cases are open-loop unstable, all at SCR 1.1.

**Max-min design, coarse grid (K 0–6, φ ±60°, 325 points):**
- **0 of 325 points stabilise all 45 cases.**
- The best worst-case ζ is −0.159 at K = 0, i.e. no SSDC.
- Local refinement (K 0.25, φ −70°) improves this only to −0.158.

**Nominal-only diagnostic, POST-HOC** (`src/J3_ssdc_nominal.py`; 216 points over centre {3, 5, 8} Hz, K up to 16, φ ±80°):
- Only 1 of 216 points stabilises the nominal case: K = 16, φ = −80°, centre 8 Hz, with ζ = 0.010.
- That point sits at the edge of the grid, and its gain is far beyond the ±0.10 pu authority used everywhere else.

**Nonlinear step tests:**
- With the SSDC, synchronism is lost at the same instants as without it (within 6 ms).

**Conclusion:** within the explored grids, the proposed Δi_d*-channel SSDC gives **no robust benefit** on this benchmark's ~5 Hz outer-loop/PLL mode:
- robust grid: K ≤ 6, |φ| ≤ 60°, refined to φ = −70°;
- nominal grid: K ≤ 16, |φ| ≤ 80°.

The only nominally stabilising point lies at the grid edge, so a higher-gain stabilising region beyond the grid cannot be excluded. Such gains would act far beyond the ±0.10 pu authority used everywhere else. This mechanism differs from the 25–40 Hz dq PLL/current mode that the SSDC was designed for in Phases A–J2. The proposed controller's benefit is therefore **not shown to generalise**.

## 6. Differences from the project model (Phase A)

| Aspect | Wu et al. benchmark | Phase A model |
|---|---|---|
| Outer loops | PI P and PI U (6 Hz) | none (i_d*, i_q* fixed) |
| Critical mode | ~5 Hz, outer loop with PLL | 25–40 Hz dq PLL/current |
| Grid X/R | 100 | 10 |
| Operating point | P = 1, U = 1 with Q injection | unity power factor |

The benchmark therefore cannot validate the Phase A eigen-structure directly, even if it had been reproduced.

## 7. Gate verdict

**J3: NOT COMPLETED.**

- **Sub-results achieved:** the operating point was computed; R1, R3 and R4 agree qualitatively.
- **Not achieved:**
  - R2 (14 Hz stable) and the published transient behaviour were not reproduced under the documented assumptions.
  - The SSDC shows no robust benefit on the benchmark.

**Required to complete:**
- Obtain the authors' model, or the unpublished E and topology details.
- Alternatively, reproduce a benchmark that publishes numeric eigenvalues, such as an IEEE/CIGRE task-force test case with full data. Then repeat §3–§5.

## Files

| Kind | Files |
|---|---|
| Code | `src/J3_benchmark.py`, `src/J3_apply_ssdc.py`, `src/J3_ssdc_nominal.py`, `src/make_J3_figs.py` |
| Data | `results/J/J3_benchmark.json`, `J3_pll_sweep.csv`, `J3_timeseries.npz`, `J3_ssdc_on_benchmark.json`, `J3_ssdc_grid.csv`, `J3_ssdc_nominal.{csv,json}` |
| Figures | `figures/J/figJ3_01_pll_sweep.png`, `figJ3_02_E_sensitivity.png`, `figJ3_03_time_domain.png`, `figJ3_04_ssdc_grid.png` |
| Logs | `logs/J/J3_benchmark.log`, `logs/J/J3_apply.log` |

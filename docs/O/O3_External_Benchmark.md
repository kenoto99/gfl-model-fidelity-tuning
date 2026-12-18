# O3.2 — External benchmark

Three kinds of evidence are kept apart, as in Phase N:
- **published external benchmarks**, covered here;
- **independent switching-EMT cross-validation** (`O3_EMT_Validation.md`);
- **internal numerical consistency** (`O1_Digital_Stability_Verification.md`).

## 1. Wu et al. 2021 (IEEE TPWRS 36(6):5944–5947, DOI 10.1109/TPWRS.2021.3099341) — **NOT COMPLETED** (unchanged)

The decisive published contrast (11 Hz vs 14 Hz) exists only for an unpublished grid-source voltage, u_g ∈ [1.022, 1.041] pu (Phase K4.5/N). No new authoritative source with u_g or the authors' data was found. Choosing u_g to reproduce the target would be calibration and is excluded by the brief.

## 2. Burgos-Mellado et al. 2019 (Energies 12(7):1227, DOI 10.3390/en12071227) — **PARTIALLY REPRODUCED** (unchanged)

- T1: 15/15 published maximum-current values reproduced within 0.08 A.
- T2: the two crossing statements, 0/2.
- The only free structural parameter, the computation/PWM delay, is not published. Phase N showed that no delay value reproduces both T1 and T2, and that the SCR 1.45 statement contradicts the paper's own Table 6.

**What this benchmark does and does not test.** It tests the averaged continuous model class, not the sampled-data model. The paper's small-signal model is itself delay-free and continuous, so it cannot arbitrate the O1 sampled-data findings.

## 3. NEW — Wang, Blaabjerg, Loh, ECCE 2014 (DOI 10.1109/ECCE.2014.6953417) — **COMPLETED for the classification targets; analytical boundary NOT reproduced**

The benchmark was declared in `O_change_log` before computation (2026-10-13). Script: `src/O3_benchmark_wang.py` plus `_kp.py`. Results: `results/O/O3_benchmark_wang.csv`, `.json` and `_kp.csv`.

- **Source and provenance.** The Aalborg University repository preprint (vbn.aau.dk/ws/files/212136850/Preprint_Single_Loop.pdf), which prints the ECCE 2014 citation and DOI. The journal follow-up, Wang/Blaabjerg/Loh, TPEL 2016, DOI 10.1109/TPEL.2015.2411851, is already in the matrix as N08. The DOI 10.1109/ECCE.2014.6953417 itself was **not** re-checked against Crossref (rate-limited).
- **Why it is relevant.** It is the only published, hardware-backed target found in which **sampling and digital delay** decide stability (single-loop grid-current control of an LCL converter, 1.5 T_s delay). It exercises exactly the parts that distinguish the sampled-data model from continuous models: ZOH, the one-sample computation delay, the exact plant integration and the grid-side sensing path.
- **Published parameters used (all printed in the paper):** V_g 400 V; 50 Hz; f_sw = f_s = 10 kHz; L1 1.8 mH; L2 1 mH; L_g 0.8 mH; C_f 4.7 / 9.4 / 14.1 µF (Table I prints 13.5 µF for the third case, an inconsistency in the paper; both values were evaluated); PR controller k_p 16 / 12 / 9, k_i 600.
- **Assumptions (stated, not tuned):**
  - the dq PI equals the αβ PR;
  - the inductor resistances follow the project's R/X (the paper neglects them);
  - the PLL is the project's 10.5 Hz design (not published);
  - the operating point is the 7.5 A end of the published current step;
  - there is no predictor and no feed-forward, as in the paper;
  - the project's per-unit base (1 MVA, 690 V) is retained for the pu conversion — the linear current loop does not depend on it;
  - **first mapping (`O3_benchmark_wang.py`)**: the project's dq decoupling term +jX_c·i_fb was *kept* (an element the paper's αβ loop does not have). The independent review (O4, issue 2) found this; the corrected mapping (`O3_benchmark_wang_v2.py`, declared post hoc) removes it (X_c → 0) and also evaluates a proportional-only loop (k_i → 0), the structure of the paper's analytical condition.

| case | C_f | ω_res/ω_s | published (no damping) | sampled model | match |
|---|---|---|---|---|---|
| I | 4.7 µF | 0.245 | STABLE (experiment, Fig. 11a) | stable, ρ 0.9998, ζ_min 0.120 (1.95 kHz) | yes |
| II | 9.4 µF | 0.173 | UNSTABLE (text) | unstable, ρ 1.065 (1.49 kHz) | yes |
| III | 14.1 µF | 0.141 | UNSTABLE (z-domain analysis) | unstable, ρ 1.077 | yes |
| III (Table I value) | 13.5 µF | 0.144 | UNSTABLE | unstable, ρ 1.073 | yes |

**Quantitative boundary** (`O3_benchmark_wang_v2.json`). The paper's analytical condition is that the loop is stable without damping only if ω_res > ω_s/6 = 0.1667, a necessary condition that the admissible gain approaches as k_p → 0. Stability boundary ω_res/ω_s of the sampled model vs k_p:

| k_p | (a) first mapping (decoupling kept) | (b) decoupling removed | (c) decoupling removed, P-only |
|---|---|---|---|
| 16 | 0.216 | 0.219 | 0.219 |
| 9 | 0.194 | 0.193 | 0.194 |
| 3 | 0.197 (rises) | 0.175 | 0.177 |
| 1 | 0.236 | 0.165 | 0.171 |
| 0.5 | no transition | 0.155 | **0.1665** |

With the paper's loop structure the boundary **converges to ω_s/6 from above as k_p → 0** (0.1665 vs 0.1667). The non-convergence of the first mapping was caused by the retained decoupling term, not — as the first version of this document said — by the PI integral or the PLL (the reviewer's PLL × 0.01 test, `review_scratch/r6_output.txt`, changes nothing; the first explanation is withdrawn). The classification targets remain 4/4 under all three mappings.

This makes the benchmark the **one quantitative external validation of the sampled model** (boundary and classification), for the LCL / grid-current / delay / sampling part of the model.

**What this benchmark validates.** The classification of three published cases (2 by experiment or text, 1 by the authors' own z-domain analysis), for the current-loop, LCL, delay and sampling part of the sampled model with grid-side sensing.

**What it does not validate.** The parts that carry the O1 findings: the PLL-predictor-feed-forward interaction, the near-Nyquist mode of the L-filter converter, and the averaging of the measurement. No published benchmark for those was found.

## Gate O3.2

**PARTIALLY COMPLETED.**
- Wu et al.: NOT COMPLETED.
- Burgos-Mellado: PARTIAL.
- Wang et al. 2014: classification 4/4 (3 independent targets) and the analytical ω_s/6 boundary reproduced (0.1665) once the loop structure matches the paper (post-hoc correction after review).

There is no external benchmark for the specific mechanisms claimed. Stop rule 4 applies: **no claim of full physical validation**.

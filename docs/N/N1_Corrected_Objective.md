# N1.1 — Corrected robust damping objective

Code: `src/N1_objective.py` (frozen copy `results/N/N1_objective_frozen_copy.py`, protocol SHA-256 `a10db34e…`), verification `src/N0_pilot.py`, `src/N1_verify.py`, `src/N1_discrete.py`, `src/N_tests.py`. Results: `results/N/N0_pilot.json`, `N1_verify_*.csv`, `N1_verify_summary.json`, `N1_discrete_*`, `N_unit_tests.json`.

## 1. What was wrong with the Phase-M objective (N0)

`K3_model.metrics` scored the Padé-5 closed loop by the minimum damping of oscillatory modes with |λ| < 2π·400 Hz and returned ζ = 1 when no such mode existed; instability at any frequency was caught by the max-Re rule. It was therefore blind to the damping of stable modes above 400 Hz (N0 synthetic tests) — the mechanism behind the saturated EXP objective (J = 1) and the M6-1 finding. The post-hoc M2c widened the window to 1.2 kHz; the "Padé artefacts" that forced that choice were the open-loop Padé poles of the 1 ms SSDC-delay channel (D2), and the true limiting modes of every Phase-M winner — the neutral root chain of the predictor/feed-forward feed-through at 2.2–2.3 kHz, ζ 0.10–0.15 — lay above both windows (D4).

## 2. The corrected objective

Per case (SCR, T_di, uncertainty):

1. **Well-posedness first** (N1_Well_Posedness_Audit.md): ρ(D11) < 1 over SCR 1.1–5; otherwise the design is infeasible (no finite spectral abscissa exists).
2. **Exact characteristic roots** of det M(s) = 0, M(s) = [[sI − A, −B], [−E(s)C, I − E(s)D]], E(s) = diag(e^{−sT_di}, e^{−sT_di}, e^{−sT_d}) — found by batched Newton on the log-derivative from three seed families: (i) eigenvalues of the Padé (7 inner, 11 SSDC) closed loop with |s| ≤ 2π·5 kHz, (ii) neutral-chain seeds ln ρ/T_di + j2π{500 … 2500} Hz, (iii) a grid at 400/1000/1600/2200 Hz × ζ {0.15, 0.5, 0.8}. Padé is used **only to seed**; no Padé eigenvalue enters the metric, so Padé artefacts cannot contaminate it.
3. **Admissible oscillatory set Ω** = exact roots with 0 < Im s ≤ 2π·2.5 kHz. Justification: 2.5 kHz is the Nyquist frequency of the 5 kHz sampled controller/PWM assumed in every EMT model of Phases K–N; above it the continuous-delay idealisation does not describe a sampled converter (the discrete spectrum folds), and the neutral chain there has ζ → 0 as 1/f by construction. This is the only exclusion; it is not a tunable cutoff: it is fixed by the implementation the model represents and is verified in §4 against a sampled-data model.
4. **Two separate quantities**: damping ζ_case = min over Ω of −Re s/|s| (1 if Ω is empty); spectral abscissa α_case = max Re s over **all** roots, real poles included. Real poles get no damping ratio; α_case ≥ 0 ⇒ ζ_case := −1 (unstable, whatever the frequency or whether the pole is real). Supplementary: α_Ω (decay rate of the slowest oscillatory mode) and α_all (with the disconnected SSDC filter poles removed when K = 0).
5. J = min over the 28 training cases of ζ_case; the Phase-M penalties (limits, SSDC effort, class P30A) are unchanged; the training set adds 3 cases at SCR 4.5.

The six items of the brief map as follows: all unstable modes regardless of frequency → α over all exact roots; low-frequency PLL/grid modes, current-controller modes, filter- and delay-related modes → all in Ω up to 2.5 kHz (no lower window); non-oscillatory unstable poles → α; delay-approximation artefacts → excluded by construction (exact roots).

## 3. Completeness and correctness checks

| check | result |
|---|---|
| synthetic spectra (stable mode above the old window counted; mode above Nyquist excluded; unstable real pole → −1; real stable pole no ζ) | pass (`N_unit_tests.json`) |
| every returned root makes M(s) singular | σ_min/σ_max ≤ 4e-17 |
| Newton set vs argument-principle count on [−0.6 ω_N, 0.2 ω_N] × [−ω_N, ω_N], N0 pilot (7 Phase-M designs × 8 cases) | 8 count mismatches (real or repeated poles), **0 metric-changing** |
| same for the N1 winners at all 28 training cases and 20 random designs per architecture | see `N1_verify_summary.json` (§5) |
| stability classification vs full RHP count (σ = 0, R = 2π·20 kHz) at all 192 hold-out cases of each winner | see `N1_verify_summary.json` |
| ill-posed design (Phase-M EXP winner, SCR 5) | 24 RHP roots by the argument principle; scored infeasible |

## 4. Sampled-data verification (discrete time)

`src/N1_discrete.py`: the delay-free part is discretised with a zero-order hold at T_s = 200 µs, the inner delay applied as integer + fractional samples with the controller's own feed-through lag, the SSDC delay as 5 samples; eigenvalues mapped by ln z/T_s. Results on the Phase-M reference designs (`N1_discrete_summary.json`) and the N1 winners (`N1_verify_discrete.csv`):

* the near-Nyquist least-damped mode exists in the sampled-data model with almost the same damping (e.g. M2c SF_ALL at SCR 1.25/450 µs: exact ζ 0.140 at 2303 Hz, sampled 0.144; M1 SSDC_F 0.104 vs 0.107), but at a **lower frequency** (≈ 1.7 kHz instead of 2.2–2.3 kHz, i.e. 22–25 % off) — the fold-back of the continuous chain at the sampling rate. The **minimum damping** of a design is reproduced within 0.006–0.05 in the cases where it is set by this mode;
* well-damped modes below 1 kHz (ζ > 0.6) are matched less well in damping (differences up to 0.16), as expected for heavily damped modes whose eigenvalue position is sensitive to the ZOH vs continuous-delay representation;
* the pre-declared tolerance (modes below 1 kHz: 5 % in frequency, 0.05 in damping) is met for a minority of the modes below 1 kHz (counts in the JSON) — the criterion is therefore **not met as declared**. What the check does establish is the point that matters for the objective: the limiting mode near Nyquist is a real property of the sampled system, not an artefact of the continuous model, and its damping is the same.

## 5. Verification of the N1 winners (`N1_verify_summary.json`)

Training-selected winners checked: A DE s3005, A CMA s4006, B DE s3007, B CMA s4009, C DE s3005, D DE s3008.

| check | result |
|---|---|
| Newton root set vs argument-principle count, every winner × 28 training cases + 20 random designs per architecture × 5 cases (568 checks) | 4 count mismatches (real/repeated poles), **0 metric-changing** |
| stability classification (exact roots + well-posedness) vs full RHP count, every winner × 192 hold-out cases (1152 checks) | **0 inconsistent** |
| sampled-data model, modes below 1 kHz (pre-declared tolerance 5 % / 0.05) | 37 of 62 within tolerance (60 %) — criterion **not met as declared** |
| sampled-data model, modes 1–2.5 kHz | 6 modes; max frequency difference 17 %, max damping difference 0.13 |

Interpretation: the exact-delay metric is complete and correctly classifies stability on every case checked. The sampled-data model agrees on the existence and damping of the limiting near-Nyquist modes within the accuracy needed for the conclusions (worst-case damping differences ≤ 0.05 where the minimum is set by that mode in the reference designs), but a continuous-delay model and a ZOH sampled model are not interchangeable mode by mode: 40 % of the low-frequency modes differ by more than the declared tolerance (mostly heavily damped modes, ζ > 0.6). The N3 EMT (which is sampled) agrees with the continuous model on the dominant 7–10 Hz modes within 3 %.

## 6. Addendum after the independent review (N4-1, N4-2) — the near-Nyquist modes

The review showed that (a) the hold-out minimum of every feasible N1 run is set by one condition (SCR 5, T_di 600 µs) and, in 53/57 runs, by the near-Nyquist neutral-chain root whose damping follows −ln ρ(D11)/(2πfT_di) — a quantity with no SSDC parameter; (b) the sampled-data model disagrees with the continuous model exactly there; and (c) at T_di = 500 µs the continuous chain root lies at ≈ 2.85 kHz, i.e. **above** the 2.5 kHz cut, and is therefore excluded from Ω, whereas the sampled-data model places a mode at 2.47–2.50 kHz with ζ ≈ 0.15.

**Arbitration by the independent EMT (post hoc, declared 03:10; `src/N3_delay_check.py`, `results/N/N3_delay_check.csv`).** The EMT was extended with whole-sample extra controller delay (T_di = 500 and 700 µs) and run for the A/B DE winners, the A CMA winner and the B CMA winner at SCR 5 and 1.25; the 5 kHz command record of the ripple-free twin was fitted (rule fixed before the run).

| design | SCR | T_di | EMT component above 1 kHz (f, ζ) | continuous model (f, folded f, ζ) | sampled-data model (f, ζ) |
|---|---|---|---|---|---|
| A DE / B DE / A CMA | 5 | 500 µs | **2500 Hz, ζ 0.071–0.087** (Nyquist, sample-alternating) | 2850 Hz (folds to 2150), 0.139–0.140 — **excluded by the 2.5 kHz cut** | 2473 Hz, 0.152–0.153 |
| A DE / B DE / A CMA | 5 | 700 µs | **1838 Hz, ζ 0.092–0.094** | 2003 Hz, 0.137–0.138 | 1828 Hz, 0.145–0.146 |
| A DE / B DE / A CMA | 1.25 | 500 µs | 2500 Hz, ζ 0.49–0.51 (small amplitude) | 2295–2310 Hz, 0.36 | 1803–1809 Hz, 0.38 |
| B CMA (low feed-forward) | 5, 1.25 | 500/700 µs | none resolvable | — | — |

Conclusions: (1) the near-Nyquist mode is **physical** — the switching-converter EMT has it, at SCR 5 even less damped (ζ ≈ 0.07–0.10 over nine fit orders/windows, reviewer r10) than either linear model (0.14–0.15); at SCR 1.25 the EMT is *more* damped (0.48–0.51 vs 0.36–0.38), so "less damped than both models" holds at SCR 5 only; the SCR-5 difference is consistent with the half-period group delay of the averaged PCC-voltage measurement that neither linear model contains. (2) The **2.5 kHz exclusion rule of the frozen protocol is wrong** for delays above ≈ 450 µs: the sampled converter has a lightly damped mode at the Nyquist frequency where the continuous model has a root above it (2.85 kHz). *Corrected after S2-2:* simple frequency folding does not explain the pairing (2850 Hz folds to 2150 Hz, not 2500 Hz; the script compared the folded frequency with the unfolded damping, and with the folded root's own damping ≈ 0.185 the declared match fails for one of the two EMT components); the near-Nyquist mode of the sampled loop is a discrete-time property that the continuous model does not represent. The correct treatment is to score the sampled-data spectrum checked against the EMT, not to discard or fold continuous roots. (3) The sampled-data model is the better predictor of frequency (within 1–2 % of the EMT) but over-estimates the damping of these modes by ≈ 0.06. (4) In the frozen metric the hold-out values at T_di = 500 µs are therefore optimistic, and the 600 µs values are a continuous approximation of a sampled phenomenon.

**Consequence for the primary endpoint (reviewer's re-scoring with the sampled-data model, re-executed (the reviewer's script, unchanged) as `src/N1_sampled_rescore.py`, `logs/N/N1_sampled_rescore.log`):** DE B − A: HL −0.006 [−0.031, +0.005], training-selected −0.001; CMA (feasible runs only, 7 vs 8): HL −0.009 [−0.030, +0.014], training-selected +0.017. For the DE winners the SSDC verdict does not change under the corrected scoring, and in the EMT the near-Nyquist mode is the same for A and B (Δζ ≤ 0.002). *Corrected after S2-1:* for the CMA arm the sampled re-scoring and the EMT disagree — the EMT (all components 150 Hz–2.5 kHz, `N3_basin_ablation.csv`) gives the training-selected B CMA design min ζ 0.45–0.48 at SCR 5 / 500 µs and 0.16 at 700 µs, against 0.07 and 0.06 for the A winners; so in the EMT the CMA B design **is** more robust at long delays. The EMT ablation shows this is not an SSDC effect: the same design with K = 0 gives 0.454 / 0.164 (vs 0.476 / 0.160 with K). Neither linear model is reliable above ≈ 300 Hz at long delays; the EMT is the arbiter (U-N-1).

**Status of the objective.** The completeness and stability-classification checks of §§3, 5 remain valid (no root missed, 0/1152 inconsistent classifications), but the *mode set* rule (exclusion above 2.5 kHz) is invalidated by the EMT for T_di ≥ 500 µs. A methodologically correct Phase-N objective needs the sampled-data spectrum (including the measurement-averaging lag) as its basis; the N1 optimisation was **not** re-run with such an objective. This is the main open issue for any methodological publication (U-N-1).

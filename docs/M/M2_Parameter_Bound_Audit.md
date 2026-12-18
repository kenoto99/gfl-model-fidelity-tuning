# M2 — Parameter-Bound Audit and Bound Sensitivity

Data: `results/M/M2_bound_audit_detail.csv` (per variable × architecture × bound set: number of seed winners at the lower/upper bound within 0.1 % of the range, median normalised position, min/median/max value), `M2_Bound_Sensitivity.csv`, `M2b_summary.csv`, `M1_All_Runs.csv`. Physical justification of every bound: `M2_Physical_Feasibility.md` (declared before the runs). Gate M2 (protocol): the SSDC benefit cannot be classified as confirmed if the strongest SSDC-free results remain constrained by unjustified bounds.

## 1. Boundary hits at the Phase-L bounds (BASE), class P30A, 10 DE seed winners each

| Variable (BASE range) | SF_ALL: at bound / median | SSDC_F: at bound / median | Physically required bound? |
|---|---|---|---|
| f_c,cl (100–300 Hz) | **upper 9/10**, 300 | upper 2/10, 300 | no (conservative habit) |
| f_z,cl (5–40 Hz) | **lower 10/10**, 5.0 | lower 7/10, 5.0 | no |
| f_n,PLL (4–35 Hz) | 0/10, 5.2 | 0/10, 5.8 | — |
| ζ_PLL (0.5–2) | **upper 9/10**, 2.0 | upper 6/10, 2.0 | no |
| g (0.3–1) | 0/10, 0.74 | 0/10, 0.74 | — |
| f_pf (10–300 Hz) | 0/10, 118 | **upper 6/10**, 299 | no |
| R_v (0–0.2 pu) | 0/10, 0.13 | upper 1/10, 0.09 | — |
| T_p (50–600 µs) | **upper 10/10**, 600 | upper 6/10, 600 | no |
| K (0–3) | — | lower 3/10 (K = 0), median 0.53 | — |
| φ (±60°) | — | lower 2, upper 1 | no |
| f_ll (15–45 Hz) | — | 0/10, 27 | — |

The Phase-L/L6-3 finding is confirmed with 10 seeds: the SSDC-free P30A optimum is a box-bound-active point on four variables (f_c,cl, f_z,cl, ζ_PLL, T_p), none of which is a physical limit. The SSDC optimum is interior on ζ_PLL (4/10), f_c,cl (8/10) and f_z,cl (3/10) and active on the PLL-filter and predictor-horizon bounds instead. The SSDC therefore supplied, at BASE, phase lead that the SSDC-free side could only obtain through clamped variables — the hypothesis the M2 experiment tests.

## 2. Boundary hits at the expanded bounds (EXP)

| Variable (EXP range) | SF_ALL at bound / median | SSDC_F at bound / median | Comment |
|---|---|---|---|
| f_c,cl (100–500 Hz) | upper 9/10, 500 | upper 5/10, 500 | 500 Hz is the declared digital ceiling (f_s/10); the optimum wants the fastest allowed current loop |
| f_z,cl (1–60 Hz) | lower 4/10, 4.5 | 0/10, 4.3 | interior for the SSDC; near the floor for SF |
| f_n,PLL (2–50 Hz) | 0/10, 7.7 | 0/10, 7.5 | interior (was near the 4 Hz floor at BASE only in class R) |
| ζ_PLL (0.5–4) | 0/10, 1.54 | 1/10, 1.57 | **interior** — the BASE ceiling of 2 was binding |
| g (0–1.2) | 0/10, 0.83 | 0/10, 0.82 | interior |
| f_pf (5–1000 Hz) | 0/10, 520 | upper 3/10, 930 | — |
| R_v (0–0.5) | lower 1/10, 0.31 | lower 1 / upper 1, 0.30 | interior |
| T_p (50–1000 µs) | upper 6/10, 999 | upper 6/10, 999 | the 1 ms ceiling (declared: > 2× the largest training delay) is binding for both |
| K (0–6) | — | **lower 5/10 (K = 0)**, median 0.026 | the optimiser removes the SSDC in half the seeds |
| φ, f_ll | — | lower 2/10; upper 1/10 | — |

## 3. Effect of the expansion on the comparison (`M2_Bound_Sensitivity.csv`, `M2b_summary.csv`)

| Quantity | SF_ALL BASE → EXP | SSDC_F BASE → EXP |
|---|---|---|
| training best | 0.747 → **1.000** (+0.253) | 0.804 → 1.000 (+0.197) |
| training median | 0.747 → 1.000 | 0.781 → 0.998 |
| hold-out, training-selected winner | 0.595 → −1.000 (unstable at SCR 4–5) | 0.605 → −1.000 |
| validation (24 conditions inside the training envelope) | 0.664 → 0.872 | 0.677 → 0.869 |
| M2b (EXP + SCR 4.5 training), hold-out restricted to SCR < 4 | 0.724–0.730 (1 trapped seed 0.613) | 0.716–0.739 |
| M2b, hold-out conditions still unstable | SCR 5.0 × 6 delays (all seeds; one seed only 1) | same |

Reading:
- The expansion removes the entire BASE-bound SSDC advantage: at EXP the training objective of the SSDC-free design rises by 0.25 and saturates; the SSDC-free validation and SCR < 4 hold-out damping (0.87 / 0.73) equal the SSDC's (0.87 / 0.73); and the SSDC optimiser sets K = 0 in half the seeds. **The SSDC's BASE-bound benefit was a bound effect** — specifically of the ζ_PLL ≤ 2, f_c,cl ≤ 300 Hz and T_p ≤ 600 µs limits — which M2_Physical_Feasibility shows were not physical limits.
- The expansion exposes a second problem: EXP designs of every family extrapolate badly to SCR 4–5 (hold-out H1 conditions outside the training range). This is a training-envelope deficiency of the pre-registered protocol (the 25-case set was designed for the weak-grid question and has no case above SCR 3). The labelled post-hoc M2b experiment shows that a single SCR-4.5 training line fixes SCR 4 but not SCR 5; a strong-grid envelope must be part of the training set in any future design. Because the extrapolation failure is common to both families, it does not alter the attribution conclusion, but it does mean that **no EXP design in this package is a deployable design**.
- A consequence for the pre-registered primary endpoint: it is degenerate (−1 vs −1), as reported in M1 §3.

## 4. Gate M2 verdict (revised after review M6-1, M6-2, M6-6)

**The SSDC benefit cannot be classified as confirmed**, because the strongest SSDC-free results at the Phase-L bounds were constrained by unjustified bounds (four box-active variables). **The second half of the original verdict — that the expansion eliminates the SSDC advantage — is withdrawn:** the independent review showed that at the EXP bounds (i) the objective's 400 Hz window no longer sees the designs' dominant 0.5–1.1 kHz delay-chain modes (ζ 0.14–0.25 at training cases), so J = 1 is a metric-window artefact, not critical damping; (ii) the hold-out collapse at SCR 4–5 is caused by the algebraic feed-through gain |D| exceeding 1 (T_p 1 ms × f_c,cl 500 Hz), i.e. by the EXP ceilings, not by SCR extrapolation; and (iii) the EXP SF optimum is itself box-bound-active on T_p (a software parameter, not a physical limit — `M2_Physical_Feasibility` and this audit had applied the gate asymmetrically). Neither arm therefore has a bound-free, metric-consistent SSDC-free optimum. The corrected experiment M2c (wide-band metric, Padé-7, well-posedness constraint |D| ≤ 0.9; declared 20:55) replaces §3 as far as its results go (`M_FINAL_REVIEW.md`).

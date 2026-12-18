# M0 — Baseline Reproduction and Pre-Registration

**Gate M0 status: PASSED.** 15/15 integrity checks pass (`results/M/M0_Integrity_Checks.json`); the Phase-L headline numbers were regenerated from the raw Phase-L files, not copied from the reports; the Phase-M protocol was frozen (SHA-256 recorded) before any Phase-M optimisation; no Phase-M candidate is selected with hold-out or validation data (selection rule in the protocol). Script: `src/M0_baseline.py`; numbers: `results/M/M0_reproduced_numbers.json`.

## 1. Phase-L findings verified from source data

| Reported in Phase L | Recomputed from raw data | Source file | Status |
|---|---|---|---|
| P30A F − ALL median-vs-median +0.031 | **+0.0313** | `results/L/L3_de_runs.json` | confirmed |
| mean paired +0.041 | **+0.0414** | same | confirmed |
| best-vs-best +0.052 | **+0.0515** | same | confirmed |
| stored seed-paired median +0.054; range over the 120 equivalent pairings 0.028–0.054; 20 % of pairings ≥ 0.05 | +0.0540; 0.0280–0.0540; 0.200 | same | confirmed |
| worst F seed − best ALL seed +0.005 | +0.0050 | same | confirmed |
| plateau counts (ALL\|P30A 3/5, F\|P30A 2/5, F\|R 2/5, ALL\|R 5/5) | identical (all 16 arch/class counts reproduced) | traces in `L3_de_runs.json` | confirmed |
| class R: little consistent SSDC benefit | F − ALL median-vs-median +0.036, best-vs-best +0.044 (training); like-for-like +0.013 after the K = 0 ablation (Phase L) | same | confirmed |
| hold-out F − ALL (P30A) paired −0.028, +0.039, +0.021, +0.025, +0.053 | identical to 4 decimals | `L3_holdout_summary.json` | confirmed |
| — (not reported as such in Phase L) | **hold-out median-vs-median F − ALL = +0.018; training-selected winners +0.020** | same | **new**: on the primary-endpoint metric the Phase-L increment was well below 0.05 |
| L4: F\|P30A survives SCR 3→1.1, ALL\|P30A diverges; 1254 runs | confirmed | `L4_runs.csv` | confirmed |
| L2B declared pass counts 44/44/22/0/44; post-hoc 28/28 | confirmed | `L2_emt_compare.csv`, `L2_emt_posthoc.csv` | confirmed |
| SSDC-free P30A optimum at bounds | ALL\|P30A winners at 2–5 bounds each (f_c,cl upper in 4/5, f_z,cl lower 4/5, ζ_PLL upper 4/5, T_p upper 4/5, R_v lower 1/5); F\|P30A winners at 0–2 bounds | `L3_de_runs.json` | confirmed; drives M2 |

No discrepancy with the Phase-L reports was found. The one material addition is the hold-out statistic in row 10: Phase L reported the hold-out paired values but did not state that their median-vs-median difference is +0.018.

## 2. Code-path verification

| Check | Result |
|---|---|
| B1 damping metric: min damping of oscillatory modes below 400 Hz; an unstable real root returns −1 | PASS |
| B2 eight stored L3 winners (ALL and F, R and P30A, seeds 11/44) re-evaluated through the Phase-M path (`CutM` + unchanged `evaluate`) | identical objective (max deviation 0.0) |
| B3 objective = min over 25 training cases; penalties 1 per limit-active case, 10 × effort excess, 10 × normalised Class-P violation | PASS (after correcting the check string, change log 11:00) |
| B4 limits: |i*| ≤ 1.1 with reactive priority, |v| ≤ 1.25 with back-calculation anti-windup, SSDC clip ±0.10 | PASS |
| B5 outcome classifier: settled / sustained oscillation / diverged / growing on synthetic signals | PASS |
| B6 `CutM` without new options equals `CutK4` | max eigenvalue difference 0 |
| B7 neutral lead (φ_P = 0) and neutral notch (ζ_z = 1) reproduce SF_ALL | PASS |
| B8 hold-out evaluation through the Phase-M path equals the Phase-L hold-out (F\|P30A s44: 0.613757) | PASS |
| C1 two stored Phase-L EMT cases re-run (switching model, 2.4 s each) | peak ΔP identical to machine precision |

## 3. Pre-registration

`results/M/M0_Preregistered_Protocol.json` (frozen 11:02, SHA-256 `5c866912e95db19ee74a1bb7e41af50b41739e9d98ce260eb4fc3036431d51f2`) declares: the primary hypothesis (SSDC_F improves the **held-out** worst-case damping over the strongest feasible SSDC-free architecture by ≥ 0.050 at physically justified bounds); the unchanged objective, constraints and threshold; four architectures (SF_ALL, SSDC_F, and the new strong baselines SF_PLEAD and SF_PLUS); two bound sets (BASE = Phase L; EXP = expanded with per-variable physical justification); optimisers (DE 10 seeds × 4000 evaluations; CMA-ES 5 seeds × 4000; Nelder–Mead cross-starts); training / validation / hold-out sets (validation = 24 new conditions disjoint from both); the training-only selection rule; primary statistics (P1 training-selected difference; P2 Hodges–Lehmann shift over 10 × 10 unpaired seed winners with bootstrap CI — unpaired because Phase L showed seed pairing across dimensions is arbitrary); Holm correction for the secondary family; verdict rules for A/B/C; the convergence gate; the M4 design list, scenarios, outcome classes; and **re-declared EMT tolerances** based on cycle-averaged power (closing the Phase-L issue U-L2-2 by declaration, not post hoc).

## 4. Integrity incident

An earlier, interrupted Phase-M attempt had written 13 scripts and other material into the Phase-L package before this request was received. All of it was quarantined unused; the Phase-L package was restored to its delivered state; details in `M0_Change_Log.md` (entry 11:05).

# M4C — Stochastic Robustness (measurement noise)

Protocol block M4C: 10 % sag at SCR 1.25 (inner delay 300 µs) with PLL-input noise σ_vq ∈ {0.01, 0.02, 0.05} pu (5–25× the battery's 0.002) × **8 independent noise seeds** (301–308) for every M4A design (22) = 528 runs, all kept (`results/M/M4_noise_runs.csv`); summary `M4_noise_summary.csv` (regenerated after review M6-4: the winner-selection prefix matched `rank10` as well as `rank1`; corrected). No separate noise figure is produced (the review found a stale reference to one). Paired statistic: same-seed difference SSDC_F|EXP winner minus SF_ALL|EXP winner in peak ΔP, with a percentile bootstrap 95 % CI over the 8 seeds.

## 1. Outcomes

| σ_vq | runs | lost (diverged / wrong equilibrium) | classified "growing" or "sustained_oscillation" | median peak ΔP, SSDC_F / SF_ALL (all seed designs) | within-design SD over noise seeds |
|---|---|---|---|---|---|
| 0.01 | 176 | **0** | 0 | 0.1675 / 0.1689 | 0.0005 |
| 0.02 | 176 | **0** | 1 (growing) | 0.1678 / 0.1692 | 0.0009 |
| 0.05 | 176 | **0** | 70 (55 growing, 15 sustained_oscillation), both families (SSDC_F 37, SF_ALL 33) | 0.1691 / 0.1701 | 0.0020 |

No run diverged or lost synchronism at any noise level (`t_div` is NaN in all 528 runs; final operating-point error ≤ 0.0009 pu in every run). The "growing"/"sustained_oscillation" labels at σ_vq = 0.05 are the outcome classifier reacting to the noise-driven fluctuation of P (its 0.01 pu peak-to-peak and growth tests are applied to the last 1.5 s of a signal whose noise-induced ripple exceeds 0.01 pu at this noise level): peak ΔP, IAE and final error of those runs are indistinguishable from the "settled" runs (peak ΔP 0.171 ± 0.006 vs 0.170 ± 0.006; IAE 0.0199 vs 0.0198). They are reported as classified (the classifier is pre-registered) and interpreted as noise-dominated, not as instability. PLL-frequency excursions grow from 2.5 Hz (σ 0.01) to 3.3 Hz (σ 0.05) identically in both families.

## 2. Paired comparison of the training-selected winners (same noise seed)

| σ_vq | mean paired difference, peak ΔP (SSDC_F − SF_ALL) | 95 % bootstrap CI |
|---|---|---|
| 0.01 | −0.0022 | [−0.0026, −0.0017] |
| 0.02 | −0.0018 | [−0.0027, −0.0009] |
| 0.05 | −0.0009 | [−0.0030, +0.0011] |

The SSDC_F|EXP winner's excursion is smaller by 0.001–0.002 pu — statistically resolvable at low noise (the noise-seed variance is tiny), but an order of magnitude below the 0.02 pu practical threshold and below the switching-EMT realisation spread (0.012 pu). Over all 10 × 10 seed designs the medians differ by 0.0010–0.0014 pu.

## 3. Separation of uncertainty sources

| Source | Effect on peak ΔP (10 % sag, SCR 1.25) | Evidence |
|---|---|---|
| Measurement noise (random) | SD 0.0005–0.0020 pu per design | this section |
| Optimiser seed (design-to-design, same architecture) | SD ≈ 0.005 pu (10 seed designs) | `M4_noise_runs.csv` grouped by design |
| Operating point / plant uncertainty (deterministic) | 0.12–0.29 pu across the F9/F10/F11 variants of the same 10 % sag | M4A, `M4_All_Scenarios.csv` |
| Switching realisation (EMT) | SD 0.001–0.017 pu | M4B replicas |

Operating-point and plant uncertainty dominate; noise and switching realisation are second-order; the SSDC-vs-SSDC-free difference at EXP (≤ 0.002 pu) is smaller than every one of them.

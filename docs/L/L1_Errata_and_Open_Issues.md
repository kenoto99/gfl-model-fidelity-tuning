# L1 — Errata and Open Issues carried into Phase L

## Errata of the Stage-4 package (already disclosed in Stage 4; restated here so that nothing is assumed resolved)

| # | Item | Where | Status |
|---|---|---|---|
| E1 | Class P30A (requirement P4) was defined after the declared K4.2 configuration (09:46 vs 09:55 UTC) | K4.2 §1 | disclosed; treated as exploratory; Phase L L3 re-runs P30A with the same declaration as the other classes |
| E2 | The first K4.3 battery misclassified a sustained frequency offset (V10) as divergence (detector relative to the initial PLL angle) | K4.3 header | detector corrected in `K_sim4`/`K_sim4d`; V10 re-run; no other scenario affected |
| E3 | The first K4.3 battery labelled runs that settle at a different operating point as `settled` (30 class-R 25°-jump rows) | K4.3 header | `wrong_equilibrium` rule added and applied |
| E4 | Architecture label `C_g+Rv` collided with the comparator prefix `C_` in one helper: six C_g+Rv seeds (not the best per class) entered the battery | K4.3 header | benign (extra runs), fixed |
| E5 | Stage-4 time-domain outputs renamed `S4_*` because the Stage-2 feed-forward ablation owns `K4_td_*` (caught before any overwrite) | README_K | fixed |
| E6 | The Stage-3 comparators are evaluated with T_p = 300 µs fixed, a handicap relative to Stage-4 designs that chose T_p ≈ 600 µs | K4.2 §2 | labelled |
| E7 | The Padé model has a direct feed-through: linear step responses start with a spurious jump (−0.2 … −0.6 per unit step); the Class-P proxies use rise/settling times after the jump and were validated against the nonlinear model (≤ 1.2 ms) | K4.6 §3–4 | documented |
| E8 | `K4_1_frf.npz` stores the SCR 1.25 responses (last condition in the loop), not SCR 3.0; the figure labels were corrected | make_K4_figs | documented |
| E9 | Four reviewer spot-check failures (discrete cross-validation statistic, Q1 median range, 25 → 26 %, factor 2–4 → 1.8–3.9) | K4 reviewer report | corrected |
| E10 | The K4.1 noise metric H2(n_vq → Δω) is undefined (direct feed-through) for designs without a PLL input filter; only the peak gains are usable | K4_1_linear_metrics.csv | documented |

## Open issues (to be addressed or explicitly left open in Phase L)

| # | Issue | Phase L task |
|---|---|---|
| O1 | **No independent validation of the plant**: Wu et al. 2021 not reproduced at the decisive point (E unpublished); only a sampled-data cross-check of the same averaged model exists | L2A, L2B |
| O2 | **No optimisation run converged** (best-so-far still rising ≤ 0.076 in the last 200 evaluations); comparison resolution ≈ 0.05 equals every reported SSDC difference | L3 |
| O3 | Single seed-pair evidence for the large-signal P30A advantage; all-seed battery shows it is not seed-robust | L4 (all designs, all seeds) |
| O4 | SSDC-free competitor set incomplete (no PLL-internal damping, notch/higher-order prefilter, Smith predictor with mismatch, LVRT/PLL-freeze logic) | L3 (partly) / left open |
| O5 | Class thresholds rest on one grid code (SDLWindV), one study (Morris 2020) and two conventions (±5 % band, M_T ≤ 2); P2/P3 enforced at SCR 3.0 only | L4 grid-code matrix |
| O6 | Bound-limited optima (f_cl → 300 Hz, T_p → 600 µs, ζ_PLL → 2.0) | L3 (bound sensitivity) |
| O7 | Model form: dq average model, constant DC link, L filter, no switching, no LCL resonance, continuous controller (+ one sampled-data cross-check) | L2B |
| O8 | Literature only sampled; novelty not established | L5 |
| O9 | The AP completeness guarantee does not cover the long-delay critical family (Re ≈ −600 s⁻¹) | left open (documented) |

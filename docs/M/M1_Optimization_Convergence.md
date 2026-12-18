# M1 — Optimisation Convergence (pre-registered protocol, class P30A primary, class R secondary)

Data: `results/M/M1_All_Runs.csv` (104 runs: 90 DE/CMA + 4 NM cross-starts + 10 M2b), `M1_Convergence_Traces.csv` (every 10th evaluation of every run, with best-so-far, candidate objective and violation), `M1_Optimizer_Comparison.csv`, `M1_convergence_summary.csv`, `M_primary_endpoint.json`, `M_secondary_tests.csv`, `results/M/runs/*.json` (full records incl. parameter trajectories), checkpoints `results/M/ckpt/*.pkl` (resumable). Figures: `figures/M/figM1_convergence_P30A.png`. Logs: `logs/M/M_run_main.log` (wall 24 161 s = 6.7 h on 2 CPUs for the 90-run queue), `M_run_cross.log`, `M_run_post.log`.

Problem definition unchanged from Stage 4 / Phase L (M0 check B2/B3). Budget: **4000 evaluations per run, 10 DE seeds per architecture and bound set** (plus 5 CMA-ES seeds for the P30A/BASE pair), every evaluation counted (failed and infeasible included); CPU time reported per run (`wall_s`, `mean_cpu_s_per_eval` in `M3_Complexity_Costs.csv`: SF_ALL 0.136 s, SSDC_F 0.165 s, SF_PLEAD 0.133 s, SF_PLUS 0.141 s per evaluation — the SSDC side costs 22 % more per evaluation because of the effort constraint, so equal evaluation budgets give the SSDC side 22 % more CPU).

## 1. Convergence per architecture (DE, 10 seeds × 4000 evaluations; CMA 5 × 4000)

| Arch | Class | Bounds | Opt | train best / median / worst | plateaued (gain < 0.01 in last 25 %) | top-3 spread | mean gain 2000→4000 | converged (gate: ≥ 7/10 plateaued and top-3 within 0.02) | K median |
|---|---|---|---|---|---|---|---|---|---|
| SF_ALL | P30A | BASE | DE | 0.7472 / 0.7470 / 0.7464 | 10/10 | 0.0001 | 0.015 | **yes** | — |
| SF_ALL | P30A | BASE | CMA | 0.7474 / 0.7473 / 0.7472 | 5/5 | 0.0000 | 0.001 | yes (agrees with DE to 0.0002) | — |
| SSDC_F | P30A | BASE | DE | 0.8035 / 0.7805 / 0.7463 | 8/10 | 0.0035 | 0.026 | **yes** (bimodal: 5 seeds at 0.798–0.804 with K 1.0–2.1; 3 seeds at 0.746 with K = 0; 2 seeds at 0.762 with K ≈ 0.05) | 0.53 |
| SSDC_F | P30A | BASE | CMA | 0.8091 / 0.8015 / (1 infeasible) | 5/5 | 0.0076 | 0.012 | yes (best within 0.006 of DE) | 1.27 |
| SF_ALL | R | BASE | DE | 0.8691 / 0.8691 / 0.8286 | 10/10 | 0.0000 | 0.004 | yes (8 seeds at 0.8691, 2 in the Phase-L 0.8286 basin) | — |
| SSDC_F | R | BASE | DE | 0.8964 / 0.8825 / 0.8424 | 9/10 | 0.0138 | 0.013 | yes (6 seeds at 0.8825 with K ≈ 3, 3 seeds at the SF solution with K ≈ 0) | 2.98 |
| SF_ALL | P30A | EXP | DE | 1.0000 / 1.0000 / 0.9879 | 9/10 | 0.0000 | 0.017 | yes — **objective saturated** (J = 1 = every in-band mode real/critically damped at all 25 training cases) | — |
| SSDC_F | P30A | EXP | DE | 1.0000 / 0.9981 / 0.9707 | 9/10 | 0.0000 | 0.018 | yes — saturated | 0.03 (5/10 seeds at K = 0) |
| SF_PLEAD | P30A | EXP | DE | 1.0000 / 0.9965 / 0.9222 | 7/10 | 0.0000 | 0.035 | yes — saturated | — |
| SF_PLUS | P30A | EXP | DE | 1.0000 / 0.9937 / 0.9478 | 7/10 | 0.0019 | 0.028 | yes — saturated | — |
| SF_ALL | P30A | EXP + SCR 4.5 training (M2b, post hoc) | DE | 0.9978 / 0.9952 / 0.8709 | 4/5 | 0.0026 | — | 5 seeds only | — |
| SSDC_F | P30A | EXP + SCR 4.5 (M2b) | DE | 0.9985 / 0.9907 / 0.9872 | 5/5 | 0.0079 | — | 5 seeds only | 0.16 |

Findings against the five convergence questions of the brief:
1. **Does the apparent advantage persist with a larger budget?** At BASE bounds, yes in the training objective: SSDC_F best 0.8035–0.8091 vs SF_ALL 0.7472–0.7474 (+0.056 best-vs-best, HL shift of the training objective +0.034). The Phase-L value (+0.052 best-vs-best) is reproduced at 2× the Phase-L budget and 2× the seeds. In the **hold-out** metric (the pre-registered primary metric) the advantage is +0.010 (training-selected winners: 0.6046 vs 0.5946) with HL shift +0.005 and 95 % CI [−0.014, +0.014] — see §3.
2. **Do SSDC-free solutions keep improving near the limit?** No. SF_ALL at BASE is plateaued in 10/10 DE and 5/5 CMA runs with a seed spread of 0.0008; the mean gain from 2000 to 4000 evaluations is 0.015 (all of it before evaluation ≈ 2500). Phase-L's "ALL|P30A unconverged" is resolved: the Phase-L seed 55 basin (0.707) is not reached by any of the 15 Phase-M runs.
3. **Do SSDC-enabled solutions genuinely plateau?** Yes (8/10 DE, 5/5 CMA), but the DE lands in two basins: the SSDC-active basin (0.80, K 1–2) and the SSDC-free basin (0.746, K ≈ 0). Half of the DE seeds and 4/5 CMA seeds find the active basin; the Phase-L "unconverged" SSDC runs were runs still travelling between the basins.
4. **Do independent optimisers agree?** Yes: CMA-ES and DE agree to 0.0002 (SF_ALL) and 0.006 (SSDC_F) on the best objective; CMA finds the SSDC-active basin more reliably (4/5 vs 5/10) but one CMA seed ended infeasible (−20.2: a Class-P violation it never repaired — kept in the CSV).
5. **Do cross-starts change the ranking?** No. Nelder–Mead from the SSDC winner with K = 0 (in the SF_ALL space) reaches only 0.697 — the SSDC winner's inner loop is a worse SSDC-free design than SF_ALL's own optimum (0.747); Nelder–Mead from the SF_ALL winner with a small SSDC added reaches 0.7466 (it cannot climb into the 0.80 basin locally). At EXP bounds both cross-starts return to J ≈ 1 (saturation). The two basins are therefore distinct, and the SSDC-active basin is not reachable by local search from the SSDC-free optimum — which also means the SSDC benefit in the training objective is real within the BASE box, not an optimiser artefact (contrast with the Phase-L class-R artefact).

## 2. The EXP-bound saturation and the hold-out collapse — **superseded by review M6-1/M6-2 and M2c** (kept as written for traceability; see the note at the end of the section)

With the physically justified expanded bounds (M2) every architecture reaches J = 1.0 on the training set: the designs (f_c,cl → 500 Hz, T_p → 1000 µs, f_z,cl → 1–5 Hz, PLL ≈ 7.5 Hz / ζ 1.5, g ≈ 0.82, R_v ≈ 0.3) make every in-band mode non-oscillatory at all 25 training cases (SCR 1.25–3, delay 100–450 µs). The training objective can then no longer rank the architectures (differences ≤ 0.01 are the saturation residue), and **every EXP seed winner of every architecture is unstable on the hold-out set** — specifically on the 8 conditions at SCR 4–5 (the H1 group: SCR 4.0 at 500/600 µs and SCR 5.0 at every delay), i.e. outside the training SCR range. Adding four SCR-4.5 training cases (M2b, post hoc) removes the SCR-4 failures but not the SCR-5 ones (6 conditions), for SF_ALL and SSDC_F alike. On the hold-out conditions with SCR < 4, the M2b designs reach min ζ 0.716–0.739 (SSDC_F) and 0.724–0.730 (SF_ALL; one trapped seed 0.613) — **no SSDC difference**, and both ≈ 0.13 above the BASE-bound designs (0.59–0.61).

Interpretation (original): the failure at SCR 5 is a training-envelope (extrapolation) problem common to both families.

**Correction after review (M6-1, M6-2):** the "J = 1" saturation is an artefact of the 400 Hz metric window — the EXP winners have exact-delay modes at 964–1074 Hz with ζ 0.14–0.22 at the training case SCR 3 / 450 µs that the objective does not count — and the SCR 4–5 instability is caused by the feed-through gain |D| of the predictor + feed-forward loop exceeding 1 (1.15 at SCR 5 with T_p 993 µs and f_c,cl 500 Hz; T_p = 800 µs restores stability), i.e. by the EXP ceilings. On a metric that counts all modes below 1.5 kHz the EXP designs are *worse* than the BASE designs (hold-out SCR < 4: 0.24 vs 0.60). Every EXP-based statement in this section and in M2 §3 is therefore withdrawn; M2c repeats the EXP arm with a 2 kHz window, Padé-7 and a well-posedness constraint.

## 3. Pre-registered endpoints (`M_primary_endpoint.json`, `M_secondary_tests.csv`)

| Endpoint | Definition (protocol) | Result | Rule |
|---|---|---|---|
| Strongest SSDC-free architecture at EXP | highest median training objective | SF_ALL (1.000) > SF_PLEAD (0.996) > SF_PLUS (0.994) — within saturation residue | — |
| **P1** | hold-out min ζ, training-selected SSDC_F\|EXP minus SF_ALL\|EXP | **0.000** (−1.000 vs −1.000: both unstable at SCR 5) | P1 ≥ 0.05: **no** |
| **P2** | Hodges–Lehmann shift over 10 × 10 seed winners, bootstrap 95 % CI | **0.000, CI [0, 0]** (all 20 values −1) | HL ≥ 0.05 and CI > 0: **no**; HL ≥ 0.025: no |
| training HL (EXP) | same designs, training objective | −0.001 | saturated |
| validation HL (EXP; 24 new conditions, SCR 1.4–3.5) | | +0.002 | no difference inside the training envelope |
| Secondary: P30A BASE | hold-out, SSDC_F vs SF_ALL | P1 +0.010; HL +0.005, CI [−0.014, +0.014]; Mann–Whitney p 0.38 (Holm 1.0) | not significant, not practically relevant |
| Secondary: class R BASE | hold-out, SSDC_F vs SF_ALL | **P1 +0.055 and HL +0.107 both meet the 0.05 threshold**; CI [−0.000007, +0.112] (the lower bound is a structural point mass at zero: the 4 SSDC seeds with K ≈ 0 coincide with the SF_ALL solution — review M6-5); Mann–Whitney p 0.064 (Holm 0.32); reviewer's permutation p 0.0016 | a **conditional positive secondary result**: 6/10 SSDC seeds sit at the K = 3 upper bound (bound-limited, not audited in M2), the class has no performance floor, the Phase-M class-R designs' nonlinear behaviour is tested in `M4R_runs.csv` (added after review) |
| Secondary: SSDC_F vs SF_PLEAD / SF_PLUS (EXP) | | all −1 vs −1 | degenerate |

Verdict by the pre-registered rules: **C — NOT SUPPORTED** (P2 CI includes 0 on the primary endpoint; the secondary P30A test at BASE has HL +0.005 with a CI that includes 0; with the 5 CMA runs included in the selection, which the protocol permits, P1 +0.016 / HL +0.012, CI [−0.0004, +0.015] — review M6-10). The degenerate form of the primary endpoint (all EXP designs unstable at SCR 4–5) is, per review M6-2, caused by the EXP ceilings (feed-through gain |D| > 1 at T_p 1 ms / f_c,cl 500 Hz), not by SCR extrapolation; the EXP arm is re-run with a corrected objective in M2c. The non-degenerate evidence is the BASE comparison (+0.005…+0.012 hold-out, +0.034 training), which supports C. The class-R hold-out result (+0.107) is a conditional positive secondary finding (table above).

## 4. Why the training and hold-out pictures differ in class P30A

The training objective is a minimum over 25 cases and is set, for every P30A design, by the weakest-grid / longest-delay case; the SSDC raises that minimum by 0.05 (0.747 → 0.80). The hold-out minimum over 192 conditions is set by other conditions (H2 parameter uncertainty and H4 operating points, `M3_Complexity_Costs.csv`: hold_min_H2 0.84–0.86, H4 ≈ 0.75–0.77 for the EXP designs; for the BASE designs the overall minimum is 0.59–0.61 in both families), where the SSDC adds +0.010. A training-set increment of 0.05 therefore does not transfer to the held-out worst case. This is the same statistic (hold-out median-vs-median +0.018) that M0 found in the Phase-L data and that Phase L had not stated.

## 5. Convergence verdict for the publication gate

- SSDC-free architectures: converged at both bound sets (gate met: 10/10, 9/10, 7/10, 7/10 plateaued; top-3 spreads ≤ 0.002; optimiser agreement 0.0002).
- SSDC_F: converged at both bound sets (8/10 and 9/10 plateaued; top-3 spread 0.0035; optimiser agreement 0.006); bimodality is a property of the landscape, resolved by 15 runs.
- The ranking at BASE (SSDC_F > SF_ALL by 0.056 training, by 0.010 hold-out) and at EXP (no difference; both saturated; both fail at SCR 5) is supported by converged runs. Optimisation uncertainty is **not** the limiting factor of the Phase-M conclusion; the training-envelope limitation (§2) is.

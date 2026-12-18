# Phase N — IEEE Access readiness

Overall: **NOT READY. Do not draft the manuscript.** Decision 2 (reframe as a validated methodological study) is conditional on open items U-N-1 and U-N-5 (`N_FINAL_DECISION.md` §4).

| criterion | status | evidence / gap |
|---|---|---|
| clear, novel contribution | **not met** | candidate (feed-through strong-stability condition of predictor + PCC feed-forward; capacitor fragility; SSDC negative result) narrowed after review; no systematic literature search (N3_Novelty_Assessment §5) |
| technically sound method | **partly met** | exact-delay spectrum complete and verified (0/1152 inconsistent classifications); well-posedness condition correct and confirmed in sampled model and EMT; but the near-Nyquist mode-set rule is invalid for T_di ≥ 500 µs (N4-2) — the objective must move to a sampled-data basis |
| fair comparison | **partly met** | equal budgets/seeds/constraints, two optimisers for A/B; DE unconverged; CMA for C/D missing; pre-registered endpoint insensitive to SSDC |
| statistical reporting | met | all runs reported incl. infeasible; HL shifts with bootstrap CIs; Holm family; post-hoc items labelled |
| model fidelity | **negative finding** | conclusions valid for the L-filter plant only; no studied design survives PCC capacitance / LCL |
| independent EMT validation | met for the L plant | equilibrium, dominant modes, waveforms, classification; near-Nyquist damping lower in EMT than in both linear models |
| external benchmark | **not met** | Wu et al. not reproducible (unpublished datum); Burgos-Mellado partial (T2 unexplained); nothing external tests the feed-through mechanism |
| hardware | none | — |
| reproducibility package | met | code, protocol + hash, all run records and checkpoints, logs, unit tests (19/19), figures with data manifest, SHA-256 manifest, run script |
| honest scope statements | met | change log with every post-hoc decision; discrepancy list; review response matrix |

Minimum work before drafting: U-N-1 (sampled-data objective, re-run A–D with ≥ 10 seeds), U-N-2 (SSDC-sensitive pre-registered endpoint), U-N-5 (systematic search). Strongly recommended: U-N-4 (architectures with active damping, evaluated on C/LCL plants) — without it the paper's design conclusions apply to an idealised plant only.

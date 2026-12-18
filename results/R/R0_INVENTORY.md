# R0 — workspace recovery inventory (2026-12-18)

Container was reset after Phase O; the user re-supplied archives from the chat cards. Each archive is extracted into its own directory under `/home/claude/pkgO_in/` (untrusted-archive handling; scripts live elsewhere, `python3 -I`).

| archive | SHA-256 | extracted to | contents |
|---|---|---|---|
| submitted manuscript (Overleaf export) | b37aadbf e41608e9 … ca22 | `/home/claude/resub/incoming/sub/` | `main.tex` rev. 5.2 (745 lines, 7 authors, Table 7, co-author refs), `main_preview.pdf` 19 pp, figures/, tab_*.tex/.csv, refs.bib, data_posthoc/ (P1P2_runs.csv, P2_rescore_fs10k.csv, P2_run.py, O_change_log_excerpt.txt), make_ms_*.py, RESPONSE_TO_PRESUBMISSION_REVIEW.md. Also contains unrelated files from other papers (V2.tex, access.tex, Confet.tex, modbus/node_red/ph images) — exclude from the resubmission package. `src_fig/` (TikZ sources of Fig. 1–2) absent; compiled PDFs present. |
| Phase_O_DATA_O.zip | 42e18a5e c6e6aa2e … 0ee5 | `pkgO_in/dataO/results/O/` | `holdout/` 68 per-case hold-out CSVs (217 rows each: 192 hold-out + 24 validation + header): O1 DE 10×{SF_ALL, SSDC_F, SF_PLEAD, SF_DFF}, 2 smoke, O2 LCL/C05 arms (26); `ckpt/` 73 DE checkpoints (.pkl) incl. O4nocut_SF_ALL 5 seeds |
| Phase_O_DATA_N.zip | 0a67e52d 168eacd0 … 2d9f | `pkgO_in/dataN/results/N/` | N0–N3 result tables (N1_All_Runs.csv 58+ designs with hold-out endpoints, N1_objective_frozen_copy.py, N2 fidelity, N3 EMT), `holdout/` 74 per-case CSVs (N1 DE 10×{SF_ALL, SSDC_F, SF_PLEAD, SF_PLUS}, CMA 10×{SF_ALL, SSDC_F}, NM 4, N2b 10), `runs/` 74 JSON, review_scratch/ r1–r11 |
| Phase_O_CHECKPOINTS_MN.zip | ec62818f 7d545c64 … 6837 | `pkgO_in/ckpt/results/{M,N}/ckpt/` | 120 Phase-M and 70 Phase-N optimiser checkpoints (.pkl) |

## Still missing (needed before any new optimisation run)
`Phase_O_Decision_Package.zip` → `src/` (O_sampled.py, O_objective.py, O1_run.py, O_emt*.py, M_opt.py, N1 runner), `results/O/` tables (O1_All_Runs.csv, O1_rescore_N.csv, O1_rescore_O.csv, O1_Holdout_Statistics, O3/O4 files), `O_change_log.txt` (full), `O_SHA256_MANIFEST.txt`, docs, figures, tests.

## What can already be done with the present data
- R2 / R1-2: strictly matched split (A, B, C DE-vs-DE; D vs D_N shown separately) from the per-case hold-out CSVs of dataO and dataN (sampled metric). The continuous-metric and Padé re-scoring columns need `O1_rescore_*.csv` or the code.
- R5: 192/183 wording check (flags column of the hold-out CSVs: "T_di 50 us < T_s/2 not realisable; evaluated at 100 us").
- R8 / R2-3: basin membership and variability statistics from the 40 O1 and 40 N1 DE hold-out endpoints.
- No-cut arm (A, 5 seeds) hold-out exists in ckpt only (O4nocut .pkl), no hold-out CSV in DATA_O → re-scoring needs the code.

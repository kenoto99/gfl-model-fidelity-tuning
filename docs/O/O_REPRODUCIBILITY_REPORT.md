# O — Reproducibility report

## Package

One tree (`Phase_O_Package.zip`, split into ≤ 30 MB archives if necessary: `Phase_O_Decision_Package.zip` = code, docs, figures, results tables, run records; `Phase_O_DATA.zip` = per-case hold-out CSVs, EMT time series, large CSVs; `Phase_O_CHECKPOINTS.zip` = optimiser checkpoints). All Phase A–N files are kept unchanged (`N_SHA256_MANIFEST.txt` verifies 297/297 before and after Phase O). `O_SHA256_MANIFEST.txt` covers every file; `python3 -I src/O_checksums.py --verify`.

## Environment

`results/O/O_environment.json`: Python 3.13.16, numpy 2.5.3, scipy 1.18.1, matplotlib 3.11.2, cma 4.5.0, Linux x86-64, 2 CPUs, no GPU. Every script is run with `python3 -I`. Random seeds are fixed in the protocol (DE 6001–6010 / 8001–8005 / 6101–6105, bootstrap seed 0); DE results are bit-reproducible for a given numpy version; matrix exponentials and eigenvalues may differ at the 1e-12 level across BLAS builds.

## Exact reproduction

`./run_phaseO.sh` (about 8 h on 2 CPUs). Each step is independent and resumable:

| step | script | output | wall |
|---|---|---|---|
| O0 | `O0_verify.py` | `O0_claims.json`, `O0_recomputed.csv`, `O0_rerun_N1_sampled_rescore.txt`, `O0_N_tests_output.txt` | 5 min |
| O1 model | `O1_verify.py`, `O1_aliasing.py`, `O2_verify.py` | `O1_verify_*.csv/json`, `O1_Sampled_Data_Roots.csv`, `O1_alias_*.csv`, `O2_verify.csv` | 45 min |
| O1 optimisation | `O1_run.py de` | `runs/O1_*.json`, `holdout/O1_*_holdout.csv`, `ckpt/O1_*.pkl` | 4.5 h |
| O1 analysis | `O1_rescore.py N/O`, `O1_analyze.py` | `O1_rescore_{N,O}.csv`, `O1_All_Runs.csv`, `O1_primary_endpoint.json`, `O1_Controller_Ranking.csv`, `O1_ranking_summary.json` | 20 min |
| O2 | `O2_run.py run`, `O2_analyze.py` | `runs/O2_*.json`, `O2_Architecture_Comparison.csv`, `O2_Filter_Sensitivity.csv`, `O2_attribution.csv` | 3 h |
| O3 EMT | `O3_emt.py` (via `run_o3.sh`), `O3_band_decay.py` | `O3_emt_*.csv`, `O3_band_decay.csv/.npz` | 1 h |
| O3 benchmark | `O3_benchmark_wang*.py` | `O3_benchmark_wang*.csv/json` | 20 min |
| O4 post hoc | `O4_nocut_run.py` | `runs/O4nocut_*.json` | 1 h |
| tests, figures, checksums | `O_tests.py`, `make_O_figs.py`, `O_checksums.py` | `O_unit_tests.json` (16/16), `figures/O/*.png` + `figO_manifest.json`, `O_SHA256_MANIFEST.txt` | 5 min |

Literature search: `results/O/O3_lit_search_notes.md` lists the 34 queries, sources and rejections; it is not re-runnable (web access).

## Figure-to-data manifest

`figures/O/figO_manifest.json` maps each of the 6 figures to the result files it was drawn from; no figure uses anything but those files.

## Provenance and declarations

- Frozen protocol `results/O/O0_Frozen_Validation_Protocol.json` (sha256 `8ba08eb9…`, 2026-10-12 22:50:56 UTC) and the code hashes it records; frozen copies `O_{sampled,objective,emt}_frozen_copy.py` (hash-verified by `O_tests.py`).
- Every post-freeze change and every post-hoc analysis is in `results/O/O_change_log.txt` with its time; the independent reviewer verified that the shipped and frozen code give bit-identical results on the O1 winners.
- Failed / infeasible evaluations: none failed (`n_failed` = 0 in all 65 runs + 2 smoke runs); infeasible counts per run are in `O1_All_Runs.csv` and `O2_Architecture_Comparison.csv`; the two labelled smoke runs and the pre-scan scripts (`src/prescan/`) are kept.
- Interruptions: the container was interrupted at 00:30 UTC; all optimisations resumed from checkpoints (change log 00:31, 03:23, 04:22). One bug fix during the resume (`O2_run.py`: −inf objective mapped to −1e6, order-preserving) is declared.
- The independent review and its scripts: `results/O/review_scratch/` (`O4_Independent_Review.md`, `r1`–`r7` with outputs), unchanged after delivery.

## What is not reproducible from the package

- The web-based literature verification (Crossref was rate-limited; 11 of 32 new entries verified against Crossref, the rest against repository records — listed per entry).
- The Phase-M/N raw EMT time series beyond the summary npz files (shipped as in Phase N).

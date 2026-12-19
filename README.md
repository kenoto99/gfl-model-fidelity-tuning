# gfl-model-fidelity-tuning

Reproducibility package for

> T. Chooseang, K. Phanrattanachai, P. Prabpal, W. Ratchatasomboon, S. Sonasang, N. Angkawisittpan, T. Kittiphotiklang and K. Bhumkittipich, "Model-Fidelity-Aware Robust Tuning of Digitally Controlled Grid-Following Converters: Sampled-Data Stability and Delay Sensitivity," submitted to *IEEE Access* (manuscript Access-2026-53483, revised version December 2026).

Everything in the paper (tables, figures, statistics) is generated from the files in this repository by the scripts in `src/` and `manuscript/`. No value in the manuscript was typed from memory; the figure-to-data manifest `manuscript/figures/manifest.json` names the source file of every figure.

## Layout

| path | content |
|---|---|
| `src/` | Python sources. `O_sampled.py` (one-sample sampled-data map), `O_objective.py` (objective, constraints, hold-out scoring), `M_opt.py` (DE and CMA-ES drivers with checkpoints), `N1_objective.py` (continuous exact-delay objective with and without the Nyquist cut), `O_emt.py` (independently coded averaged twin and switching model), `O1_run.py`, `O2_run.py`, `O3_*.py`, `O4_nocut_run.py` (campaign runners), `O_tests.py` (unit and regression tests), earlier-phase sources (`J*`, `K*`, `M*`, `N*`) on which Phase O builds |
| `results/O/` | Phase O: frozen protocol (`O0_Frozen_Validation_Protocol.json`, hash in `O0_protocol.sha256`), change log (`O_change_log.txt`), all run records (`runs/*.json`, including infeasible evaluations in the traces), optimiser checkpoints (`ckpt/*.pkl`), per-condition hold-out results (`holdout/*.csv`, 192 rows per design), re-scoring tables (`O1_rescore_N.csv`, `O1_rescore_O.csv`), verification, EMT, benchmark and attribution results, parameter provenance (`O2_Parameter_Provenance.csv`) |
| `results/N/` | the earlier continuous-objective campaign (designs, run records, hold-out, EMT) that the matched comparison uses |
| `results/R/` | the arms added for the revision: `R_change_log.txt` (declarations before execution, outcomes, post-hoc rule changes with reasons), RA seed-matched arm, RB no-cut arm for B and C, RC delay-to-instability and drift (`RC_delay_margin.csv`, `RC_drift.csv`), RD1 grid-phase ensemble, RD2 switching-level stability boundary, with a summary `.md` for each |
| `results/J,K,L,M/` | earlier project phases (kept for traceability; Phase M run records are partial, see below) |
| `docs/` | phase reports, independent review reports and issue-response matrices |
| `figures/` | generated figures of every phase |
| `logs/` | run logs |
| `manuscript/` | LaTeX source of the revised manuscript (`main.tex`, `ieeeaccess.cls`, `refs.bib`, `figures/`), the generated tables (`tab_*.tex/.csv`) and their generators (`make_ms_tables2.py`, `make_ms_tables3.py`, `make_ms_tables4.py`, `make_ms_figs*.py`), the post-hoc arm summaries (`data_posthoc/`), the literature search log (`lit/`) and the edit scripts of the revision (`revision_scripts/`) |
| `O_SHA256_MANIFEST.txt`, `SHA256SUMS.txt` | hash manifests: the Phase O manifest frozen at delivery (1 654 files) and the manifest of this repository |
| `run_phaseO.sh` | regenerates the Phase O results from the run records (analysis only, minutes) or re-runs the campaigns (about 8 core-hours) |

## Environment

Python 3.13, numpy 2.5.3, scipy 1.18.1, matplotlib 3.11, cma 4.5.0 (`results/O/O_environment.json`). `python3 -I src/O_tests.py` runs the 16 unit and regression tests; on a host other than the one that produced the records the three "shipped objective regression" tests may fail their bit-identity criterion by about 1e-9 in the hold-out minimum damping ratio (see `results/R/R_change_log.txt`, 2026-12-18 14:10 UTC).

## Reproducing the paper

```
python3 -I src/O_tests.py                       # tests
python3 -I src/O1_analyze.py                    # Table 4, Fig. 5, Fig. 11 from results/O/runs and holdout
python3 -I src/O1_rescore.py                    # O1_rescore_N/O.csv (three metrics, all designs)
python3 manuscript/make_ms_tables2.py           # Table 6 (matched comparison)
python3 manuscript/make_ms_tables3.py           # Table 7 (P1 CMA-ES, P2 10 kHz) from data_posthoc/
python3 manuscript/make_ms_tables4.py           # Table 8 (seed-matched and no-cut arms)
python3 -I manuscript/revision_scripts/RC_delay_margin.py     # Table 10, Section VI-E
python3 -I manuscript/revision_scripts/RD_switching.py RD2    # switching-level boundary (Table 9 row)
python3 -I manuscript/revision_scripts/RD_switching.py RD1    # grid-phase ensemble
```

To re-run an optimisation arm from scratch delete its checkpoint in `results/*/ckpt/` and call the runner (`src/O1_run.py de`, `src/O4_nocut_run.py`, `manuscript/revision_scripts/R_run.py RA|RB`); every runner resumes from its checkpoints.

## Known gaps, stated for the record

* The per-run JSON records and checkpoints of the post-hoc arms P1 (CMA-ES on the sampled objective) and P2 (10 kHz) were lost in a reset of the authoring container between submission and revision; the run summary (`manuscript/data_posthoc/P1P2_runs.csv`, one row per run with all parameters and endpoints), the 10 kHz re-scoring (`P2_rescore_fs10k.csv`) and the runner (`P2_run.py`) survive and are what Table 7 is built from. The arms can be re-run with the runner in about three core-hours.
* Phase M run records (`results/M/runs`) are not included (the Phase O manifest lists them; they are not read by any Phase O or revision script).
* Full texts of the IEEE items of the literature table were not accessible from the authoring environment; the entries rest on abstracts and records, as the table states.

## Licence

Code: MIT. Data and documents: CC BY 4.0.

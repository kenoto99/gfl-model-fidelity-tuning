#!/usr/bin/env bash
# Phase O reproduction (2 CPUs: ~8 h in total; the DE campaigns resume from results/O/ckpt if present).  Run from the package root.
set -e; cd "$(dirname "$0")"
PY="python3 -I"
$PY src/O0_verify.py                       # O0: claims, recomputations, N tests          (~5 min)
$PY src/O1_verify.py                       # O1.2: V1-V6 model verification               (~25 min)
$PY src/O1_aliasing.py                     # O1.3: continuation, T_s, averaging, EMT       (~15 min)
$PY src/O1_run.py de                       # O1.4: 40 DE runs (4 archs x 10 seeds x 4000)  (~4.5 h, resumable)
$PY src/O1_rescore.py N; $PY src/O1_rescore.py O; $PY src/O1_analyze.py     # O1.5
$PY src/O2_verify.py                       # O2 model check vs twin                        (~5 min)
$PY src/O2_run.py run                      # O2: 25 DE runs (5 designs x 5 seeds x 2000)   (~3 h, resumable)
$PY src/O2_analyze.py                      # O2 tables + attribution                       (~10 min)
$PY src/O3_emt.py N results/O/O3_designs_N.json --ph 3
$PY src/O3_emt.py N10deg results/O/O3_designs_N2.json --ph 10 --scr 5
$PY src/O3_band_decay.py
./run_o3.sh                                # O3 EMT campaign on the O1/O2 winners (~45 min)
$PY src/O3_benchmark_wang.py; $PY src/O3_benchmark_wang_kp.py; $PY src/O3_benchmark_wang_v2.py
$PY src/O4_nocut_run.py                    # post-hoc arm after review (~1 h)
$PY src/O_tests.py; $PY src/make_O_figs.py; $PY src/O_checksums.py

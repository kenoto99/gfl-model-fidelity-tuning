# E — Closed-Loop Integration and Fair Comparison

**Phase:** E. Plant, operating points, disturbances, controller constraints and adaptation objectives are those of Phases A–C (REPRODUCED FROM PHASE A–C); all comparisons below are NEWLY COMPUTED.  
**Execution environment.** CPU: Intel(R) Xeon(R) Processor @ 2.80GHz (2 logical cores); RAM 7.84 GB; Python 3.13.16; NumPy 2.5.3; SciPy 1.18.1; Qiskit 2.5.2; OS Linux-6.18.44-fc-v80-x86_64-with-glibc2.39. Simulator backends: qiskit.quantum_info.Statevector (exact), qiskit.primitives.StatevectorSampler (shots), numpy binomial emulation (>=65536 shots).

## 1. Verdict (Gate E)

**Gate E (self-assessed against the prompt's criteria): PASS.** Solver outputs enter the actual closed-loop controller parameters; every accepted update is re-validated with the exact eigenvalues of the updated closed loop; classical and VQLS adaptation use one and the same acceptance code (`adaptive.adapt_solver`, only the callable that returns the 2×2 solution differs); a gain-scheduled baseline is included.

- **Case 3 (VQLS, statevector) is indistinguishable from Case 2 (classical).** Over the 10-step SCR sequence the largest difference in (K, φ) is 4.78e-08, in ζ 7.91e-10; iteration counts are identical at every step.
- **A precomputed gain schedule does as well as online adaptation on this model.** The specification (ζ_P ≥ 0.55 − 2e-3, ζ_C ≥ 0.40 − 2e-3, all poles Re ≤ −1) is met at 10/10 sequence points by the 4-node schedule, 10/10 by the 8-node schedule, 10/10 by classical and 10/10 by VQLS adaptation, but only 0/10 by the Phase B fixed controller (K = 0.825, φ = 0), which was never tuned for these targets. The schedule costs 0.59 s offline (4 cold-start adaptations) and needs no online solve. None of the difference comes from the solver, and online adaptation adds nothing over the schedule on this model. **Caveat found by the independent review (Phase F §7a):** a single *fixed* (K, φ) designed with the same targets posed as inequalities over the whole SCR range meets the specification everywhere as well; the 'fixed 0/10' count therefore reflects the untuned Phase B baseline, not a limitation of fixed-gain control.
- **Solver error is absorbed by the closed-loop re-validation, at a price.** With sampled VQLS the one-step update is noticeably wrong (§5.1), but the loop re-evaluates the exact eigenvalues and iterates. In 210 complete SCR sequences (7 solver variants × 30 seeds): 0 sequences with a stalled step, 0 with a non-converged step, 0 with an accepted state violating the stability guard (a weak test: the Re ≤ −1 s⁻¹ guard is always determined by the washout pole at ≈ −2 s⁻¹; the oscillatory modes stay near the damping targets, see §5.2). The price is extra iterations (median total 30–35 for the sampled variants versus 29 for the classical solver) and final parameters that differ from the classical ones by up to 0.018 in K and 0.29° in φ — all within the 2e-3 damping tolerance.

## 2. Experimental design

| case | name | definition |
|---|---|---|
| 0 | open loop | no supplementary damping controller (Phase A critical mode) |
| 1 | fixed SSDC | Phase B controller, K = 0.825, φ = 0 |
| 2 | classical adaptive | Phase C adaptation, update system solved by `numpy.linalg.solve` |
| 3 | VQLS adaptive | same adaptation, update system solved by the Phase D VQLS (statevector evaluation, COBYLA, random start α₀; the sampled variants are in §5) |
| 4 | gain schedule, 4 nodes | SCR nodes [1.25, 1.5, 2.0, 3.0]; θ at each node from the Phase C adaptation cold-started from the Phase B baseline; linear interpolation in SCR (clamped) |
| 5 | gain schedule, 8 nodes | SCR nodes [1.25, 1.3, 1.4, 1.5, 1.6, 2.0, 2.5, 3.0]; same procedure |

**Identical for all cases:** plant (`vsc_model.py`), operating points, controller structure (washout, 200 Hz low-pass, 1 ms Padé delay, lead-lag with phase φ at 38 Hz), bounds K ∈ [0.1, 3], φ ∈ [−45°, 45°], mode-tracking by continuity, design targets (ζ_P* = 0.55 for the PLL-originating mode, ζ_C* = 0.40 setpoint for the controller-originating mode; **illustrative, not from a standard**), guard Re(λ) ≤ −1 s⁻¹ for all poles.

**Acceptance rule (identical for Cases 2 and 3, E3).** At each iteration: (1) assemble M_s and r from the current closed loop (exact eigenvectors, tracked modes); (2) solve M_s s = r with the case's solver; (3) apply the trust region |ΔK| ≤ 0.4, |Δφ| ≤ 10° by scaling the step; (4) for the candidate θ: reject unless bounds hold and *all* eigenvalues of the recomputed A_cl satisfy Re ≤ −1; (5) track the two critical modes by continuity along the step; (6) accept only if max|ζ* − ζ| decreases; otherwise halve the step (up to 6 times); (7) stop when max|ζ* − ζ| < 2e-3. A solver error can change the proposed step but cannot bypass steps (4)–(6).

**Update class (E4).** Every “update” here is an **offline / supervisory** parameter update: the closed-loop model is rebuilt at each independently specified SCR and the controller is re-tuned, warm-started from the previous parameters. The sequence is **not** a continuous real-time adaptive simulation; no sensor-in-the-loop estimation of SCR or of the model is included, and **no embedded real-time execution is claimed or measured**. Timings in this report are wall-clock times of Python code on a shared cloud CPU.

## 3. The SCR sequence 3.0 → 2.5 → 2.0 → 1.6 → 1.4 → 1.3 → 1.25 → 1.4 → 2.0 → 3.0 (E4)

| step | SCR | case | θ before (K, φ) | θ after (K, φ) | ζ_P | ζ_C | max Re λ (1/s) | iterations* | solves | rejected candidates | converged | max solver residual | update time (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 3.0 | 2 classical | (0.8250, +0.00°) | (1.6881, +13.92°) | 0.5500 | 0.4000 | -2.01 | 5 | 4 | 0 | yes | 1.6e-16 | 0.176 |
| 0 | 3.0 | 3 VQLS | (0.8250, +0.00°) | (1.6881, +13.92°) | 0.5500 | 0.4000 | -2.01 | 5 | 4 | 0 | yes | 1.8e-08 | 2.013 |
| 1 | 2.5 | 2 classical | (1.6881, +13.92°) | (1.4684, +11.60°) | 0.5500 | 0.4000 | -2.01 | 3 | 2 | 0 | yes | 1.3e-16 | 0.096 |
| 1 | 2.5 | 3 VQLS | (1.6881, +13.92°) | (1.4684, +11.60°) | 0.5500 | 0.4000 | -2.01 | 3 | 2 | 0 | yes | 1.2e-08 | 1.062 |
| 2 | 2.0 | 2 classical | (1.4684, +11.60°) | (1.2570, +8.01°) | 0.5500 | 0.4000 | -2.01 | 3 | 2 | 0 | yes | 1.5e-16 | 0.088 |
| 2 | 2.0 | 3 VQLS | (1.4684, +11.60°) | (1.2570, +8.01°) | 0.5500 | 0.4000 | -2.01 | 3 | 2 | 0 | yes | 1.8e-08 | 0.901 |
| 3 | 1.6 | 2 classical | (1.2570, +8.01°) | (1.1070, +3.26°) | 0.5500 | 0.4001 | -2.01 | 3 | 2 | 0 | yes | 1.3e-16 | 0.091 |
| 3 | 1.6 | 3 VQLS | (1.2570, +8.01°) | (1.1070, +3.26°) | 0.5500 | 0.4001 | -2.01 | 3 | 2 | 0 | yes | 1.1e-08 | 0.816 |
| 4 | 1.4 | 2 classical | (1.1070, +3.26°) | (1.0451, -0.34°) | 0.5480 | 0.4020 | -2.01 | 2 | 1 | 0 | yes | 1.1e-16 | 0.049 |
| 4 | 1.4 | 3 VQLS | (1.1070, +3.26°) | (1.0451, -0.34°) | 0.5480 | 0.4020 | -2.01 | 2 | 1 | 0 | yes | 1.2e-08 | 0.436 |
| 5 | 1.3 | 2 classical | (1.0451, -0.34°) | (1.0345, -2.73°) | 0.5494 | 0.4007 | -2.02 | 2 | 1 | 0 | yes | 1.4e-16 | 0.045 |
| 5 | 1.3 | 3 VQLS | (1.0451, -0.34°) | (1.0345, -2.73°) | 0.5494 | 0.4007 | -2.02 | 2 | 1 | 0 | yes | 5.7e-09 | 0.540 |
| 6 | 1.25 | 2 classical | (1.0345, -2.73°) | (1.0333, -4.10°) | 0.5498 | 0.4002 | -2.02 | 2 | 1 | 0 | yes | 2.5e-16 | 0.047 |
| 6 | 1.25 | 3 VQLS | (1.0345, -2.73°) | (1.0333, -4.10°) | 0.5498 | 0.4002 | -2.02 | 2 | 1 | 0 | yes | 4.0e-08 | 0.750 |
| 7 | 1.4 | 2 classical | (1.0333, -4.10°) | (1.0518, -0.38°) | 0.5500 | 0.4000 | -2.01 | 3 | 2 | 0 | yes | 1.6e-16 | 0.098 |
| 7 | 1.4 | 3 VQLS | (1.0333, -4.10°) | (1.0518, -0.38°) | 0.5500 | 0.4000 | -2.01 | 3 | 2 | 0 | yes | 1.2e-08 | 1.047 |
| 8 | 2.0 | 2 classical | (1.0518, -0.38°) | (1.2568, +7.98°) | 0.5501 | 0.4004 | -2.01 | 3 | 2 | 0 | yes | 3.4e-17 | 0.126 |
| 8 | 2.0 | 3 VQLS | (1.0518, -0.38°) | (1.2568, +7.98°) | 0.5501 | 0.4004 | -2.01 | 3 | 2 | 0 | yes | 7.0e-09 | 0.980 |
| 9 | 3.0 | 2 classical | (1.2568, +7.98°) | (1.6877, +13.90°) | 0.5501 | 0.4003 | -2.01 | 3 | 2 | 0 | yes | 7.1e-17 | 0.106 |
| 9 | 3.0 | 3 VQLS | (1.2568, +7.98°) | (1.6877, +13.90°) | 0.5501 | 0.4003 | -2.01 | 3 | 2 | 0 | yes | 4.2e-09 | 0.892 |

*Iterations include the final convergence check (iterations = solves + 1 when no step stalls). “Rejected candidates” counts trust-region/back-tracking rejections inside accepted updates; no update was abandoned (all steps converged, none stalled). The “update time” is Python wall-clock on this machine: assembly + solve + acceptance test, summed over iterations. For Case 3 it is dominated by the simulated 6-circuit cost evaluations; it is not a hardware time.

**Margin to the tolerance.** At step 4 (SCR 1.4) the classical and VQLS adaptations stop at ζ_P = 0.54804, i.e. just inside the 0.548 acceptance threshold; the '10/10' count is therefore sensitive to the tolerance.

**Hysteresis.** The same SCR visited twice gives slightly different θ because the target error tolerance is 2e-3 and the iteration is warm-started: SCR 3.0: |Δθ|max = 0.020; SCR 2.0: |Δθ|max = 0.025; SCR 1.4: |Δθ|max = 0.042 (K, φ in deg). A schedule is single-valued by construction.

### Cases 0, 1, 4, 5 on the same sequence (modal metrics, tracked modes)

| SCR | 0 open loop (critical mode) | 1 fixed | 4 schedule (4 nodes) | 5 schedule (8 nodes) |
|---|---|---|---|---|
| 3.0 | ζ_P=0.380; max Re=-93.2 | ζ_P=0.521, ζ_C=0.736; max Re=-2.0; K=0.825, φ=+0.00° | ζ_P=0.550, ζ_C=0.400; max Re=-2.0; K=1.688, φ=+13.92° | ζ_P=0.550, ζ_C=0.400; max Re=-2.0; K=1.688, φ=+13.92° |
| 2.5 | ζ_P=0.344; max Re=-85.5 | ζ_P=0.521, ζ_C=0.691; max Re=-2.0; K=0.825, φ=+0.00° | ζ_P=0.553, ζ_C=0.406; max Re=-2.0; K=1.473, φ=+10.97° | ζ_P=0.550, ζ_C=0.400; max Re=-2.0; K=1.468, φ=+11.59° |
| 2.0 | ζ_P=0.277; max Re=-70.1 | ζ_P=0.517, ζ_C=0.625; max Re=-2.0; K=0.825, φ=+0.00° | ζ_P=0.550, ζ_C=0.400; max Re=-2.0; K=1.257, φ=+8.01° | ζ_P=0.550, ζ_C=0.400; max Re=-2.0; K=1.257, φ=+8.01° |
| 1.6 | ζ_P=0.168; max Re=-42.5 | ζ_P=0.503, ζ_C=0.545; max Re=-2.0; K=0.825, φ=+0.00° | ζ_P=0.553, ζ_C=0.403; max Re=-2.0; K=1.112, φ=+2.87° | ζ_P=0.550, ζ_C=0.400; max Re=-2.0; K=1.106, φ=+3.24° |
| 1.4 | ζ_P=0.066; max Re=-16.3 | ζ_P=0.483, ζ_C=0.490; max Re=-2.0; K=0.825, φ=+0.00° | ζ_P=0.554, ζ_C=0.401; max Re=-2.0; K=1.059, φ=-0.69° | ζ_P=0.550, ζ_C=0.400; max Re=-2.0; K=1.052, φ=-0.38° |
| 1.3 | ζ_P=-0.013; max Re=3.0 | ζ_P=0.464, ζ_C=0.458; max Re=-2.0; K=0.825, φ=+0.00° | ζ_P=0.553, ζ_C=0.401; max Re=-2.0; K=1.042, φ=-2.96° | ζ_P=0.550, ζ_C=0.400; max Re=-2.0; K=1.036, φ=-2.73° |
| 1.25 | ζ_P=-0.064; max Re=15.0 | ζ_P=0.450, ζ_C=0.441; max Re=-2.0; K=0.825, φ=+0.00° | ζ_P=0.550, ζ_C=0.400; max Re=-2.0; K=1.034, φ=-4.10° | ζ_P=0.550, ζ_C=0.400; max Re=-2.0; K=1.034, φ=-4.10° |

Open loop is unstable at SCR 1.25, 1.3 (Phase A boundary 1.314). The fixed controller stabilises every case but misses the ζ_P target at every point (ζ_P = 0.450–0.521). The largest real part of every closed loop lies between -2.02 and -2.00 s⁻¹: this is the washout pole (≈ −1/T_w = −2 s⁻¹), not an oscillatory mode, so it is not a useful stability margin; gain margins are in the Phase F report.

## 4. Gain-scheduled baseline (E2)

Nodes of the 8-node schedule (the 4-node schedule's nodes 1.25, 1.5, 2.0, 3.0 were computed in a separate run; maximum difference from the same nodes in this table: 0.0e+00):

| node SCR | K | φ (deg) | ζ_P reached | ζ_C reached | iterations | time (s) |
|---|---|---|---|---|---|---|
| 1.25 | 1.0337 | -4.096 | 0.5499 | 0.4001 | 3 | 0.106 |
| 1.3 | 1.0360 | -2.734 | 0.5499 | 0.4001 | 3 | 0.095 |
| 1.4 | 1.0515 | -0.378 | 0.5499 | 0.4001 | 3 | 0.085 |
| 1.5 | 1.0762 | +1.583 | 0.5499 | 0.4002 | 3 | 0.153 |
| 1.6 | 1.1065 | +3.238 | 0.5500 | 0.4005 | 3 | 0.088 |
| 2.0 | 1.2571 | +8.011 | 0.5500 | 0.4000 | 4 | 0.153 |
| 2.5 | 1.4675 | +11.595 | 0.5500 | 0.4003 | 4 | 0.181 |
| 3.0 | 1.6881 | +13.921 | 0.5500 | 0.4000 | 5 | 0.172 |

*Offline computation cost:* 4-node schedule 0.59 s, 8-node 1.03 s (Python wall-clock, includes plant linearisation, eigen-decompositions and tracking). *Interpolation:* linear in SCR for K and φ, clamped outside the node range. The schedule is given exactly the same model information and constraints as the adaptive controller (it *is* the same adaptation procedure, run offline). *Interpolation error* of the 4-node schedule against a cold-start adaptation at off-node SCRs: SCR 1.3: ΔK = +0.0061, Δφ = -0.23°; SCR 1.4: ΔK = +0.0076, Δφ = -0.31°; SCR 1.6: ΔK = +0.0059, Δφ = -0.37°; SCR 2.5: ΔK = +0.0051, Δφ = -0.63°. On the sequence, the 4-node schedule's damping deviates from the targets by -0.0001 … +0.0038 (ζ_P) and +0.0000 … +0.0060 (ζ_C).

**Off-node test on a fine SCR grid (E2 supplement, `src/phaseE_schedule_scan.py`, NEWLY COMPUTED).** The sequence visits only seven distinct SCRs, all of which are nodes of the 8-node schedule, so it is a weak test of interpolation. Every SCR from 1.20 to 3.50 in steps of 0.05 was therefore evaluated with each design; the reference is a cold-start classical adaptation computed *at that SCR* (what an exactly informed online update would reach):

| design | SCR range | points | spec met | min ζ_P | min ζ_C | max Re λ (1/s) |
|---|---|---|---|---|---|---|
| fixed_SSDC | 1.25–3.00 (inside node range) | 36 | 0 | 0.4498 | 0.4412 | -2.00 |
| fixed_SSDC | 1.20 and 3.05–3.50 (outside; schedule clamped) | 11 | 0 | 0.4307 | 0.4234 | -2.00 |
| classical_adaptive_at_SCR | 1.25–3.00 (inside node range) | 36 | 36 | 0.5496 | 0.4000 | -2.01 |
| classical_adaptive_at_SCR | 1.20 and 3.05–3.50 (outside; schedule clamped) | 11 | 11 | 0.5499 | 0.4000 | -2.01 |
| gain_scheduled_4node | 1.25–3.00 (inside node range) | 36 | 36 | 0.5499 | 0.4000 | -2.01 |
| gain_scheduled_4node | 1.20 and 3.05–3.50 (outside; schedule clamped) | 11 | 6 | 0.5393 | 0.3799 | -2.01 |
| gain_scheduled_8node | 1.25–3.00 (inside node range) | 36 | 36 | 0.5499 | 0.4000 | -2.01 |
| gain_scheduled_8node | 1.20 and 3.05–3.50 (outside; schedule clamped) | 11 | 6 | 0.5393 | 0.3799 | -2.01 |

Inside its node range the 4-node schedule meets the specification at 36/36 points (online adaptation: 36/36). Outside the range, with clamped extrapolation, it misses the specification at 5/11 points (SCR 1.2, 3.35, 3.4, 3.45, 3.5; worst ζ_P = 0.539, worst ζ_C = 0.380) while remaining stable. Adding nodes outside the current range is cheap offline, but its effect was not tested here.

**Consequence (ANSWERS the Phase C open question).** On this model a precomputed schedule achieves the same control performance as the online update, with no online solve, no eigenvector computation in the loop and no solver. What online adaptation could add — robustness to a plant that differs from the model — is examined in Phase F (oracle re-adaptation, SCR-estimate errors).

## 5. Solver-error propagation (E5)

### 5.1 One update step (8 systems × 7 solvers × 30 seeds = 1,680 steps; NEWLY COMPUTED)

Each VQLS update is applied (with the same trust-region scaling) to the exact closed loop and compared with the classical update from the same state. Columns: relative solution error, errors in the *unscaled* parameter step, and the resulting differences in the exactly recomputed, tracked damping ratios. “Sampled” rows use the statistically equivalent binomial back-end with COBYLA (Phase D).

| solver | steps | median rel. solution error | 95th pct | \|ΔK error\| median / max | \|Δφ error\| deg, median / max | \|Δζ_P\| median / 95th / max | \|Δζ_C\| median / 95th / max | steps with a sign flip | inadmissible after step (stability guard) |
|---|---|---|---|---|---|---|---|---|---|
| statevector | 240 | 1.1e-08 | 5.6e-08 | 3.8e-09 / 8.9e-08 | 1.2e-07 / 2.9e-06 | 6.4e-10 / 2.6e-09 / 5.0e-09 | 1.1e-09 / 5.5e-09 / 1.5e-08 | 0 | 0 |
| sampled, 1024 | 240 | 24.86 % | 112.3 % | 0.0880 / 1.9786 | 3.07 / 45.86 | 1.4e-02 / 6.3e-02 / 1.1e-01 | 2.0e-02 / 6.8e-02 / 1.2e-01 | 41 | 0 |
| sampled, 4096 | 240 | 13.20 % | 58.5 % | 0.0448 / 1.1151 | 1.43 / 24.04 | 8.2e-03 / 3.5e-02 / 5.8e-02 | 1.0e-02 / 4.5e-02 / 7.1e-02 | 9 | 0 |
| sampled, 16384 | 240 | 8.26 % | 36.8 % | 0.0367 / 0.8400 | 0.86 / 15.29 | 5.0e-03 / 2.0e-02 / 3.8e-02 | 7.7e-03 / 3.4e-02 / 5.5e-02 | 3 | 0 |
| sampled, 65536 | 240 | 6.64 % | 28.0 % | 0.0236 / 0.4368 | 0.63 / 9.45 | 3.5e-03 / 1.3e-02 / 2.7e-02 | 6.5e-03 / 2.6e-02 / 5.5e-02 | 0 | 0 |
| sampled, 262144 | 240 | 4.12 % | 18.0 % | 0.0121 / 0.3350 | 0.37 / 11.47 | 2.3e-03 / 9.1e-03 / 3.0e-02 | 4.1e-03 / 1.7e-02 / 4.0e-02 | 0 | 0 |
| sampled, 1048576 | 240 | 3.29 % | 12.9 % | 0.0121 / 0.3860 | 0.32 / 7.64 | 1.9e-03 / 6.4e-03 / 9.6e-03 | 3.4e-03 / 1.5e-02 / 2.3e-02 | 0 | 0 |

The *unfiltered* one-step candidate generated by every solver, including the worst sampled one, was within bounds and stable in every case (0 inadmissible steps out of 1,680). This is because the trust region limits |ΔK| ≤ 0.4 and |Δφ| ≤ 10° and the plant has wide gain margins around these operating points; the largest change in max Re λ relative to the classical step is 0.004 s⁻¹. The acceptance test is nevertheless applied in every loop iteration, so this property is not relied upon.

**Scale of the reference quantities:**
- *Acceptance tolerance* on ζ: 2e-3.
- *Linearisation error of the update itself* (REPRODUCED/NEWLY COMPUTED from the classical sequence logs): the predicted Δζ = MΔθ differs from the exact tracked Δζ by a median 4.3 % and maximum 12.3 % (19 steps).

- *Plant-model uncertainty* (change of ζ at **fixed** θ, descending sequence SCR 3.0…1.25, max over SCR):

| perturbation of the true plant | max \|Δζ_P\| | max \|Δζ_C\| |
|---|---|---|
| PLL wn x0.90 | 0.0323 | 0.0602 |
| PLL wn x1.10 | 0.0361 | 0.0650 |
| SCR x0.90 | 0.0378 | 0.0526 |
| SCR x0.95 | 0.0140 | 0.0255 |
| SCR x1.05 | 0.0088 | 0.0239 |
| SCR x1.10 | 0.0145 | 0.0462 |
| current-loop bw x0.90 | 0.0035 | 0.0256 |
| current-loop bw x1.10 | 0.0027 | 0.0209 |

**Reading.** At fixed θ, a ±5 % error in the SCR of the model moves ζ_P by up to 0.014 and ζ_C by up to 0.026; a ±10 % error in the PLL bandwidth moves ζ_P by up to 0.036. The statevector solver's effect (|Δζ| ≤ 2e-08) is irrelevant. A sampled solver at 16,384 shots perturbs ζ_P / ζ_C by a median 5.0e-03 / 7.7e-03 per step (95th percentile 2.0e-02 / 3.4e-02); at 1,048,576 shots by a median 1.9e-03 / 3.4e-03. At practical shot counts the solver error is therefore **not negligible** relative to the 2e-3 acceptance tolerance; it is of the same order as a few-percent modelling error, and the closed-loop iteration corrects it at the cost of extra iterations (§5.2).

**Why the loop tolerates large solver errors.** Each iteration is an inexact Newton step on ζ(θ) = ζ*: what matters is the relative *residual* η = ‖M_s ŝ − r‖/‖r‖ of the proposed step, not the relative solution error. If η < 1 the step still reduces the linearised target error. In the 210 sequences the largest η of any solve was 0.79 (median of per-sequence maxima 0.13), so every proposed step was a descent step for the linear model; the acceptance test then guards against the linearisation error. Robustness to solver error is therefore conditional on η < 1, which is not guaranteed for very low shot counts.

**Per-system note.** The pooled one-step statistics above mix the 'base' systems (θ₀ = (0.825, 0°)) with the 'off' systems (θ = (1.2, −12°)); median relative solution errors per group: sampled_1024: base 52.8 %, off 15.5 %; sampled_16384: base 16.8 %, off 5.1 %; sampled_1048576: base 6.1 %, off 2.0 %. 'Sign flip' here and 'wrong sign' in Phase D both mean that at least one component of the step has the opposite sign to the classical solution.

### 5.2 Full SCR sequence in the loop, 30 independent sequences per solver (210 sequences; 19 solves per sequence with the classical solver)

| solver | sequences | total iterations: median / max | rejected candidates: median / max | sequences with a stalled step | sequences with a non-converged step | max \|K − K_classical\| over the sequence: median / max | max \|φ − φ_classical\| deg: median / max | worst final \|ζ_P−0.55\| / \|ζ_C−0.40\| | worst final max Re λ (1/s) | final states violating Re ≤ −1 | median cost evaluations |
|---|---|---|---|---|---|---|---|---|---|---|---|
| statevector | 30 | 29 / 29 (classical: 29) | 0 / 0 | 0 | 0 | 0.000 / 0.000 | 0.00 / 0.00 | 0.0020 / 0.0020 | -2.01 | 0 | 982 |
| sampled, 1024 | 30 | 35 / 41 (classical: 29) | 0 / 0 | 0 | 0 | 0.008 / 0.018 | 0.16 / 0.27 | 0.0020 / 0.0020 | -2.01 | 0 | 424 |
| sampled, 4096 | 30 | 33 / 35 (classical: 29) | 0 / 0 | 0 | 0 | 0.007 / 0.017 | 0.15 / 0.29 | 0.0020 / 0.0019 | -2.01 | 0 | 400 |
| sampled, 16384 | 30 | 30 / 34 (classical: 29) | 0 / 0 | 0 | 0 | 0.007 / 0.012 | 0.13 / 0.25 | 0.0019 / 0.0019 | -2.01 | 0 | 357 |
| sampled, 65536 | 30 | 30 / 33 (classical: 29) | 0 / 0 | 0 | 0 | 0.007 / 0.010 | 0.08 / 0.26 | 0.0020 / 0.0019 | -2.01 | 0 | 368 |
| sampled, 262144 | 30 | 30 / 31 (classical: 29) | 0 / 0 | 0 | 0 | 0.007 / 0.015 | 0.09 / 0.22 | 0.0019 / 0.0020 | -2.01 | 0 | 360 |
| sampled, 1048576 | 30 | 30 / 31 (classical: 29) | 0 / 0 | 0 | 0 | 0.007 / 0.013 | 0.06 / 0.16 | 0.0020 / 0.0020 | -2.01 | 0 | 357 |

`results/phaseE_sequence_robustness.csv` has every sequence. The stability guard is never violated by any accepted state (column “final states violating Re ≤ −1” = 0 in every row), by construction of the acceptance test and confirmed by re-computing the eigenvalues after each step. Stalls are counted as failures to reach the 2e-3 tolerance within the iteration budget (12 iterations, 6 back-tracks); a stalled step leaves the controller at the last accepted (stable, admissible) parameters.

## 6. What this phase does not establish

1. The comparison uses the exact plant model at each SCR for the adaptive loop and for the schedule alike. Identification of the grid strength or of the closed-loop model from measurements is **not** included; an online scheme would additionally need it (not an advantage of the VQLS solver in any case).
2. “Adaptive” here means offline/supervisory re-tuning at independently solved operating points. No continuous adaptive simulation, no real-time or embedded timing.
3. The design targets are illustrative; the ζ_C row is an equality setpoint, so the adaptive controllers deliberately *reduce* ζ_C at strong grids (0.74 → 0.40). This lowers the upper gain margin (Phase F).
4. Computation times are simulator-on-CPU wall-clock times; they say nothing about quantum hardware.
5. Single converter, infinite bus, illustrative parameters; no EMT validation.

## 7. Gate E checklist

| criterion | status | evidence |
|---|---|---|
| solver outputs enter the actual closed-loop controller | PASS | s → Δθ → A_cl(θ); eigenvalues of the updated A_cl recomputed at every iteration (`adaptive.adapt_solver`) |
| stability is checked after updates | PASS | admissibility (bounds + Re ≤ −1 for all poles) and exact re-tracking before acceptance; 0 violations in 210 sequences. NOTE: the Re ≤ −1 guard is always set by the washout pole (≈ −2 s⁻¹) and is a weak safety test; oscillatory-mode real parts and gain margins are in Phase F |
| classical and VQLS use identical acceptance rules | PASS | one shared function; solver is the only argument that differs; Case 2 vs 3 differ by ≤ 5e-08 in θ |
| gain scheduling included as a fair baseline | PASS | 4- and 8-node schedules from the same procedure with the same model information and constraints; offline cost reported |

## 8. Reproduction
```
python3 -I src/phaseE.py main          # ~20 s
python3 -I src/phaseE.py propagation   # ~5 min on 2 cores
python3 -I src/phaseE.py sequences     # ~10 min on 2 cores
python3 -I src/phaseE_schedule_scan.py # ~30 s
python3 -I src/phaseE.py uncertainty   # ~1 min
python3 -I src/phaseE.py summarise
```
Files: `src/phaseE.py`, `src/adaptive.py`, `src/solvers.py`, `src/metrics.py`, `results/phaseE_controller_comparison.csv`, `results/phaseE_solver_error_propagation.csv`, `results/phaseE_sequence_robustness.csv`, `results/phaseE_summary.json`, `results/phaseE_main.json`, `results/phaseE_sequences_case2_case3.json`, `results/phaseE_model_uncertainty_reference.json`, `results/phaseE_schedule_scan.csv`.

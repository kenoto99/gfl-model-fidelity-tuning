# D — VQLS: Methodology and Verification

**Project:** Hybrid quantum-classical adaptive BESS damping controller for converter-driven subsynchronous control interaction in weak grids (target: MDPI *Designs*).  
**Phase:** D. Builds on the Phase A–C reports and code; the Phase A–C numbers were first reproduced (see §1a).  
**Evidence labels:** REPRODUCED FROM PHASE A–C · NEWLY COMPUTED · ANALYTICALLY DERIVED · NOT VERIFIED · NOT COMPLETED.

**Execution environment.** CPU: Intel(R) Xeon(R) Processor @ 2.80GHz (2 logical cores); RAM 7.84 GB; Python 3.13.16; NumPy 2.5.3; SciPy 1.18.1; Qiskit 2.5.2; OS Linux-6.18.44-fc-v80-x86_64-with-glibc2.39. Simulator backends: qiskit.quantum_info.Statevector (exact), qiskit.primitives.StatevectorSampler (shots), numpy binomial emulation (>=65536 shots).

## 1. Verdict (Gate D)

**Gate D (self-assessed against the prompt's criteria): PASS for what it tests — correct formulation, valid reconstruction, same-matrix comparison, multi-seed statistics, disclosed limitations. The result for the sampled solver is negative. An independent review is in `docs/FINAL_REVIEW.md`.**

- **NEWLY COMPUTED.** A one-qubit, real-amplitude VQLS reproduces the classical update of the Phase C system `M_s s = r` to a median relative error of 1.11e-08 (maximum 1.38e-07) in 2430/2430 noiseless-statevector runs (27 update systems × 30 random starts × 3 optimizers), including systems whose solution has negative components.
- **NEWLY COMPUTED.** With sampled (finite-shot) circuit measurements the same algorithm is *inaccurate* at practical shot counts: median relative solution error 18.1 % at 16,384 shots per circuit and 2.1 % even at 6.7×10⁷ shots (COBYLA, 30 seeds × 4 systems). With COBYLA or Nelder–Mead minimising the noisy cost value (≈15–20 evaluations per run), the error falls only as ≈ shots^(−1/4). This is a property of that optimisation protocol, not of the measurements: a structure-exploiting estimate from the same circuits falls as ≈ shots^(−1/2), but it reduces the quantum part to estimating w = Aᵀb̃ followed by a classical 2×2 solve (§6).
- **NOT COMPLETED.** Execution on quantum hardware, device noise, error mitigation, transpilation to a device topology. The sampled runs use a noiseless simulator; nothing in this report is a hardware result.
- **ANALYTICALLY DERIVED.** The problem is a 2×2 real linear system (condition number 2.9–6.1 over all 27 systems). Its solution direction is a single angle, so the variational part is a one-parameter optimisation. This is a valid numerical-method exercise; it provides no argument for computational advantage (§7).

## 1a. Reproduction of Phases A–C before extending them

All Phase A–C scripts were re-executed from scratch (`run_all.sh`, first stage) and every numeric value of the eight Phase A–C result files was compared with the delivered files (`original_ABC/`, unmodified): 2726 numbers, all identical within rel. 1e-9 (maximum relative difference 0.0e+00; `results/reproduction_ABC.json`). This is a re-execution in the same software environment, so it confirms determinism and the absence of hidden manual steps, not correctness; correctness rests on the independent checks inside Phases A–C (symbolic-versus-numerical Jacobian, linear-versus-nonlinear simulation, finite-difference checks of the sensitivities) and on the new checks below.

**Discrepancy found (documented, REPRODUCED and corrected).** The Phase B time-domain table (B §6) computed P_pcc from the simulated states with the *un-modulated* current reference, although the simulation itself used the modulated one. P_pcc depends algebraically on i_d* through the current-controller PI term, so the closed-loop peak ΔP and the ΔP-based settling time in B §6 are wrong; δω, Δi_d*, RMS effort and current are unaffected (no direct feed-through), and so are all open-loop rows and all Phase C and Phase F simulations, which use the correct post-processing. Corrected values (fixed SSDC, K = 0.825; `results/phaseB_td_erratum.json`):

| SCR | peak \|ΔP\| B §6 (pu) | peak \|ΔP\| corrected (pu) | open loop (pu) | settling B §6 (s) | settling corrected (s) |
|---|---|---|---|---|---|
| 1.25 | 0.0683 | 0.0668 | 0.3863 | 0.043 | 0.034 |
| 1.4 | 0.0537 | 0.0580 | 0.0750 | 0.039 | 0.030 |
| 2.0 | 0.0379 | 0.0437 | 0.0417 | 0.024 | 0.024 |

Consequence for the Phase B narrative: at SCR 2.0 the fixed SSDC *increases* the peak ΔP slightly relative to open loop (it does not reduce it), and at SCR 1.4 the reduction is smaller than reported. The modal results of Phase B are unaffected.

**Second discrepancy (Phase A §4, documented).** Report A states that no equilibrium exists below SCR ≈ 1.1. The Phase A scan simply *started* at SCR 1.10, so the statement was not supported. ANALYTICALLY DERIVED: with 1 pu current in phase with v_pcc, |V_pcc − Z_g| = E, so an equilibrium exists iff |Z_g|·sin(atan(X/R)) ≤ E, i.e. SCR ≥ 0.995; NEWLY COMPUTED: the numerical equilibrium agrees with this formula to 1e-15 and is found down to SCR 0.996 (`results/phaseA_equilibrium_erratum.json`). Those low-SCR equilibria have |V_pcc| ≈ 0.14–0.41 pu and no practical meaning, and below SCR 1.1 the PLL/controller mode classification of Phases B–C is not defined (tested at SCR 1.05, 1.02, 1, 0.998, 0.996). No Phase A–C number changes; only the sentence is wrong.

## 2. D1 — The controller-update systems (REPRODUCED FROM PHASE A–C)

The matrices were generated by calling the Phase C code (`bridge.build_system`, mode tracking `modes_at`) at the four representative SCRs and two parameter points θ = (K, φ) = (0.825, 0°) ("base", the fixed Phase B controller) and (1.2, −12°) ("off"). They were compared with the entries saved in `phaseC.json` (`conditioning`): maximum absolute difference in M_s = 0.00e+00, in r = 0.00e+00 (bit-identical). In addition, 19 systems were collected from the 19 non-converged iterations of the Phase C adaptation sequence 3.0 → 2.5 → 2.0 → 1.6 → 1.4 → 1.3 → 1.25 → 1.4 → 2.0 → 3.0 (the sequence reproduces the saved θ and iteration counts exactly).

**Scaling and units.** M_ij = ∂ζ_i/∂θ_j with θ = (K, φ in degrees). The solver works with s = (ΔK, Δφ/10°) and M_s = M·diag(1, 10), so Δθ = s·(1, 10) (`SCALE = [1, 10]` in `bridge.py`). Consistency check (NEWLY COMPUTED): the unscaled M was compared with central finite differences of the *recomputed, tracked* damping ratios ζ_P(θ), ζ_C(θ) (h_K = 1e-4, h_φ = 0.01°), independent of the eigenvector-sensitivity formula; maximum relative difference over all eight primary systems = 7.81e-09. M_s = M·diag(1, 10) holds for all of them.

| system | θ=(K, φ) | M_s | r | σ₁ / σ₂ | κ(M_s) | κ(M_sᵀM_s) | classical ΔK | classical Δφ (deg) | ‖M_s s−r‖/‖r‖ |
|---|---|---|---|---|---|---|---|---|---|
| base_SCR1.25 | (0.825, 0.0°) | [[0.4004, -0.0413], [-0.5149, -0.1375]] | [0.1002, -0.0412] | 0.658 / 0.116 | 5.67 | 32.1 | +0.2028 | -4.599 | 0.0e+00 |
| off_SCR1.25 | (1.200, -12.0°) | [[0.4371, -0.0213], [-0.4047, -0.1559]] | [-0.1062, -0.0466] | 0.603 / 0.127 | 4.74 | 22.4 | -0.2028 | +8.256 | 1.2e-16 |
| base_SCR1.5 | (0.825, 0.0°) | [[0.2910, -0.0353], [-0.4457, -0.1262]] | [0.0548, -0.1190] | 0.540 / 0.097 | 5.55 | 30.8 | +0.2120 | +1.941 | 5.3e-17 |
| off_SCR1.5 | (1.200, -12.0°) | [[0.3235, -0.0059], [-0.3437, -0.1444]] | [-0.0949, -0.1346] | 0.483 / 0.101 | 4.79 | 23.0 | -0.2649 | +15.630 | 3.4e-16 |
| base_SCR2.0 | (0.825, 0.0°) | [[0.2055, -0.0239], [-0.3606, -0.1102]] | [0.0326, -0.2245] | 0.424 / 0.074 | 5.74 | 33.0 | +0.2867 | +10.995 | 0.0e+00 |
| off_SCR2.0 | (1.200, -12.0°) | [[0.2300, 0.0056], [-0.2654, -0.1233]] | [-0.0664, -0.2485] | 0.365 / 0.074 | 4.96 | 24.6 | -0.3570 | +27.840 | 1.1e-16 |
| base_SCR3.0 | (0.825, 0.0°) | [[0.1364, -0.0130], [-0.2641, -0.0868]] | [0.0290, -0.3364] | 0.306 / 0.050 | 6.12 | 37.5 | +0.4509 | +25.035 | 1.0e-17 |
| off_SCR3.0 | (1.200, -12.0°) | [[0.1487, 0.0091], [-0.1810, -0.0913]] | [-0.0303, -0.3613] | 0.247 / 0.048 | 5.11 | 26.1 | -0.5073 | +49.645 | 1.8e-16 |

`results/phaseD_systems.csv` lists all 27 systems (8 primary + 19 sequence systems); `results/phaseD_systems.npz` stores them in full floating-point precision. The classical reference solution is `numpy.linalg.solve(M_s, r)`. Sign patterns of the classical solutions (ΔK, Δφ) over the 27 systems: (+,+) ×10, (+,-) ×7, (-,+) ×4, (-,-) ×6, so negative components of both parameters are exercised.

## 3. D2 — Formulation: direct, regularised, or normal equations

**Decision (ANALYTICALLY DERIVED).** The system is square and non-singular (κ ≤ 6.1), so it is solved *directly*: A := M_s, b := r. The VQLS cost used below already contains AᵀA (through ⟨x|AᵀA|x⟩), i.e. it is a normalised least-squares residual, so no explicit normal-equation system is formed or needed. Forming (MᵀWM + μI) Δs = MᵀWr would square the condition number and, for μ > 0, change the answer. The numbers (NEWLY COMPUTED, W = I):

| system | μ | κ(M_s) | κ(normal matrix) | deviation of solution from direct solve | ΔK | Δφ (deg) | residual of the *original* system |
|---|---|---|---|---|---|---|---|
| base_SCR1.25 | 0.0 | 5.67 | 32.1 | 0.00 % | +0.2028 | -4.599 | 0.00 % |
| base_SCR1.25 | 0.0001 | 5.67 | 31.9 | 0.71 % | +0.2023 | -4.563 | 0.38 % |
| base_SCR1.25 | 0.001 | 5.67 | 30.0 | 6.63 % | +0.1981 | -4.269 | 3.58 % |
| base_SCR1.25 | 0.01 | 5.67 | 18.9 | 40.90 % | +0.1728 | -2.565 | 22.10 % |
| base_SCR3.0 | 0.0 | 6.12 | 37.5 | 0.00 % | +0.4509 | +25.035 | 0.00 % |
| base_SCR3.0 | 0.0001 | 6.12 | 36.1 | 3.52 % | +0.4713 | +24.162 | 1.33 % |
| base_SCR3.0 | 0.001 | 6.12 | 27.1 | 26.14 % | +0.5994 | +18.553 | 9.88 % |
| base_SCR3.0 | 0.01 | 6.12 | 8.3 | 73.20 % | +0.7986 | +6.743 | 28.95 % |

With μ = 0 the normal-equation condition number is κ² (32 and 38 for these two systems). Regularisation with μ = 10⁻³ changes the update by 7 % and 26 % and leaves a residual of 3.6 % and 9.9 % in the original system. It is therefore *not* a free numerical safeguard for this well-conditioned problem, and all VQLS results below use the direct formulation.

**Real-valued ansatz, sign and normalisation (ANALYTICALLY DERIVED + NEWLY COMPUTED).**
- A, r real ⇒ A⁻¹r real. The ansatz |x(α)⟩ = R_y(α)|0⟩ = (cos α/2, sin α/2) is real; all amplitudes in the cost are real, so no imaginary part is discarded. Check: a complex two-parameter ansatz (R_y then R_z) optimised from 20 random starts for each baseline system always converged to a real state (max |sin γ| = 1.09e-07, cost ≤ 1e-15 in magnitude).
- *Global sign.* |x⟩ and −|x⟩ are the same quantum state and give the same cost. The sign of the physical solution is recovered from the sign of the measured overlap ⟨b̃|A|x⟩ (below). The right-hand side is prepared as b̃ = σ_b·b̂ with b̃₀ ≥ 0 and σ_b = ±1 stored classically; α covers the full circle.
- *Normalisation.* The quantum state is unit-norm; the physical step is s = σ_b·sgn(⟨b̃|A|x⟩)·‖r‖/√⟨x|AᵀA|x⟩ · x(α), using the measured ⟨x|AᵀA|x⟩ = ‖Ax‖² (so that A s = r at the optimum).

## 4. D3 — The VQLS objective and its two implementations

**Cost (ANALYTICALLY DERIVED).** C(α) = 1 − |⟨b̃|A|x(α)⟩|² / ⟨x(α)|AᵀA|x(α)⟩. *Well defined* iff r ≠ 0 (so b̂ exists) and ‖Ax‖ > 0 for every unit x, i.e. A non-singular (checked: σ_min/σ_max ≥ 0.16 for all systems). 0 ≤ C ≤ 1, C = 0 iff Ax ∥ b̃. For a real 2×2 A the cost is 2π-periodic in α with exactly one minimum per period, so there are no spurious local minima. Analytically: C = 1 − (wᵀx)²/(xᵀGx) with w = Aᵀb̃ and G = AᵀA positive definite, i.e. one minus a rank-one generalised Rayleigh quotient, which is maximal only at x ∝ ±G⁻¹w. Numerically: a 4000-point grid over one period finds 1 local minimum in each of the eight primary systems.

**Pauli decomposition with real coefficients and unitary terms:** A = c_I·I + c_X·X + c_Z·Z + c_ZX·(ZX), with ZX = [[0,1],[−1,0]] = iY, and AᵀA = g₀I + g₁X + g₂Z. Both reconstructions were checked to 1e-13. **Disclosure:** the Pauli coefficients c_k of A and g_j of AᵀA are computed classically from the 2×2 matrix (standard VQLS also assumes a classically known linear-combination-of-unitaries decomposition of A). For a large system, forming AᵀA classically would cost as much as solving the system; a scalable implementation would measure ⟨x|A_l†A_m|x⟩ for each pair of terms with Hadamard tests instead. For one qubit the two routes give identical expectation values.

**D3-A: exact statevector reference (COMPLETED).** The six circuits below are evaluated with `qiskit.quantum_info.Statevector` (exact probabilities). This is a numerical reference implementation of the algorithm's cost, not evidence of a measurement-based quantum procedure by itself. Agreement with the closed-form cost b̃ᵀAx etc.: max |difference| over eight primary systems × 41 angles = 3.33e-15.

**D3-B: measurement-based evaluation (COMPLETED on a noiseless simulator; hardware NOT COMPLETED).**
- *State preparation:* data qubit R_y(α)|0⟩; right-hand side R_y(β)|0⟩.
- *Circuits per cost evaluation (6):* four 2-qubit Hadamard-type overlap circuits (one per Pauli term U_k ∈ {I, X, Z, ZX}) — ancilla H, ancilla-multiplexed state preparation (ancilla 0 → R_y(β), ancilla 1 → R_y(α)) built from two controlled-R_y gates, ancilla-controlled U_k, ancilla H, measure the ancilla; P(0)−P(1) = ⟨b̃|U_k|x⟩ (real because all data are real). Two 1-qubit circuits measure ⟨Z⟩ (R_y(α), measure) and ⟨X⟩ (R_y(α), H, measure); ⟨x|AᵀA|x⟩ = g₀ + g₁⟨X⟩ + g₂⟨Z⟩ (⟨Y⟩ = 0 for real states).
- *Measurement operators:* ancilla Z (overlap circuits), data-qubit Z after optional H (ZX-basis pair).
- *Estimator:* sample means of the single-bit outcomes; standard error of each term = √((1−v²)/shots) with v = P(0)−P(1); cost C = 1 − N²/D with N = Σc_k h_k, D = g₀ + g₁X̂ + g₂Ẑ.
- *Sampling back-ends (labels in the data):* `shots` = Qiskit `StatevectorSampler` on the logical circuits (noiseless); `binom` = counts drawn as Binomial(shots, p) using Qiskit-computed exact probabilities (O(1) in the shot count, used for ≥ 65,536 shots and for the extended shot scan). Equivalence check at 4096 shots, 200 repeats of the same circuits: standard deviation of N̂ = 0.0056 (sampler) vs 0.0058 (binomial) vs 0.0053 (first-order prediction); Kolmogorov–Smirnov p-values 0.79 (N̂), 0.18 (D̂): no difference detected.
- *Cost per evaluation:* 6 circuits × shots. *Sampling uncertainty:* see §5–6.
- *A bug found and fixed during development:* with an integer seed, `StatevectorSampler` returned identical counts for repeated calls (frozen noise, std = 0 over 200 repeats); the evaluator now passes a NumPy `Generator`, after which repeats are independent. Results of the first (frozen-noise) draft were discarded and are not in any table.

| circuit | qubits | depth (logical) | depth (transpiled to ry, rz, sx, x, cx, h) | CX count | gate counts |
|---|---|---|---|---|---|
| overlap_I | 2 | 7 | 10 | 4 | ry:5, cx:4, x:1, h:1 |
| overlap_X | 2 | 8 | 8 | 3 | ry:5, cx:3, x:1, h:1 |
| overlap_Z | 2 | 8 | 12 | 5 | ry:5, cx:5, h:3, x:1 |
| overlap_ZX | 2 | 9 | 11 | 4 | ry:5, cx:4, h:3, x:1 |
| meas_Z | 1 | 2 | 2 | 0 | ry:1 |
| meas_X | 1 | 3 | 3 | 0 | ry:1, h:1 |

Total qubits: 2 (1 data + 1 ancilla); maximum depth 12. The transpilation to this generic basis was done only to report depth; no device coupling map, noise model, or hardware was used. **The method is not described as hardware-ready.**

## 5. D4/D5 — Reconstruction accuracy and multi-seed statistics

**Protocol (pre-registered before the runs, in `phaseD_config.json`).** 30 independent initial angles α₀ ~ U(−π, π) per (system, solver configuration), each with its own evaluator RNG stream; seeds are deterministic functions of (system, mode, shots, optimizer, seed index). All runs are retained. A run is *successful* if the relative solution error ‖s − s_cl‖/‖s_cl‖ of the measurement-based reconstruction is below 1e-4 (exact mode) or 5 % (sampled mode; the 5 % level is arbitrary and Phase E judges adequacy in closed loop). Optimiser termination messages and objective-evaluation counts are stored per run (`phaseD_seed_runs.csv`).

### 5.1 Noiseless statevector evaluation, all 27 systems (810 runs per optimizer)

| optimizer | runs | successful | optimizer-reported failures | wrong-sign solutions | median rel. solution error | 95th pct | max | max \|ΔK error\| | max \|Δφ error\| (deg) | max rel. residual | median evaluations | total evaluations |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| COBYLA | 810 | 810 | 0 | 0 | 1.45e-08 | 6.05e-08 | 1.38e-07 | 1.02e-07 | 2.59e-06 | 6.14e-08 | 52 | 42180 |
| Nelder-Mead | 810 | 810 | 0 | 0 | 1.20e-08 | 4.59e-08 | 1.03e-07 | 7.64e-08 | 1.52e-06 | 4.58e-08 | 75 | 59748 |
| Powell | 810 | 810 | 0 | 0 | 7.77e-09 | 3.85e-08 | 8.26e-08 | 1.05e-07 | 1.95e-06 | 3.83e-08 | 105 | 92929 |

Every run of every optimizer succeeded; there were no wrong-sign solutions. The residuals and parameter errors are far below any controller-relevant scale (ΔK error < 1e-6, Δφ error < 1e-5 deg at the worst case). Termination messages: “Optimization terminated successfully.” ×1620; “Return from COBYLA because the trust region radius reaches its lower bound.” ×810.

### 5.2 Per representative SCR, baseline system θ=(0.825, 0°), statevector (30 seeds)

| SCR | optimizer | runs | successful | median rel. error | 95th pct | max | median final cost | max final cost | median evaluations | total evaluations |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.25 | COBYLA | 30 | 30 | 1.76e-08 | 5.01e-08 | 6.49e-08 | 3.33e-16 | 1.67e-15 | 55.0 | 1639 |
| 1.25 | Nelder-Mead | 30 | 30 | 1.04e-08 | 3.46e-08 | 5.03e-08 | 1.11e-16 | 9.99e-16 | 77.0 | 2223 |
| 1.25 | Powell | 30 | 30 | 8.65e-09 | 2.54e-08 | 3.28e-08 | 1.11e-16 | 4.44e-16 | 115.5 | 3775 |
| 1.5 | COBYLA | 30 | 30 | 3.58e-08 | 9.44e-08 | 1.38e-07 | 0.00e+00 | 7.77e-16 | 50.5 | 1509 |
| 1.5 | Nelder-Mead | 30 | 30 | 3.38e-08 | 9.16e-08 | 1.03e-07 | 0.00e+00 | 5.55e-16 | 72.0 | 2192 |
| 1.5 | Powell | 30 | 30 | 2.03e-08 | 7.99e-08 | 8.26e-08 | 0.00e+00 | 2.22e-16 | 126.5 | 3527 |
| 2.0 | COBYLA | 30 | 30 | 2.23e-08 | 5.36e-08 | 6.98e-08 | 2.22e-16 | 6.66e-16 | 55.0 | 1626 |
| 2.0 | Nelder-Mead | 30 | 30 | 2.51e-08 | 5.76e-08 | 6.39e-08 | 2.22e-16 | 6.66e-16 | 78.5 | 2240 |
| 2.0 | Powell | 30 | 30 | 1.04e-08 | 4.35e-08 | 5.18e-08 | 2.22e-16 | 5.55e-16 | 135.5 | 3779 |
| 3.0 | COBYLA | 30 | 30 | 2.41e-08 | 5.96e-08 | 1.07e-07 | 2.22e-16 | 1.78e-15 | 52.5 | 1569 |
| 3.0 | Nelder-Mead | 30 | 30 | 2.18e-08 | 5.20e-08 | 5.87e-08 | 2.22e-16 | 5.55e-16 | 78.0 | 2258 |
| 3.0 | Powell | 30 | 30 | 1.36e-08 | 3.75e-08 | 5.81e-08 | 2.22e-16 | 5.55e-16 | 99.5 | 3453 |

### 5.3 Sampled evaluation (noiseless simulator, finite shots), baseline systems, 4 SCRs pooled (120 runs per row)

| back-end | shots / circuit | optimizer | runs | within 5 % | wrong-sign | median rel. error [95 % bootstrap CI] | 5th–95th pct | max | total shots per solve (median) | median \|ΔK error\| | median \|Δφ error\| (deg) | median evaluations | optimizer-reported failures |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| shots | 1,024 | COBYLA | 120 | 4/120 | 17 | 49.8 % [45.4 %, 58.1 %] | 6.1 % – 140.8 % | 282.9 % | 9.8e+04 | 0.0618 | 3.52 | 15 | 0 |
| shots | 4,096 | COBYLA | 120 | 14/120 | 7 | 24.9 % [19.1 %, 29.8 %] | 1.6 % – 76.8 % | 116.1 % | 4.3e+05 | 0.0269 | 1.61 | 16 | 0 |
| shots | 16,384 | COBYLA | 120 | 20/120 | 0 | 15.7 % [11.5 %, 19.2 %] | 1.5 % – 39.4 % | 85.4 % | 1.8e+06 | 0.0137 | 1.04 | 17 | 0 |
| binom | 1,024 | COBYLA | 120 | 4/120 | 22 | 45.4 % [38.7 %, 58.6 %] | 9.6 % – 135.6 % | 249.5 % | 9.8e+04 | 0.0574 | 3.39 | 15 | 0 |
| binom | 1,024 | Nelder-Mead | 120 | 4/120 | 53 | 90.6 % [80.5 %, 99.4 %] | 7.4 % – 192.9 % | 399.0 % | 7.4e+05 | 0.1342 | 6.46 | 120 | 119 |
| binom | 4,096 | COBYLA | 120 | 7/120 | 7 | 29.6 % [22.3 %, 34.5 %] | 4.7 % – 88.5 % | 157.1 % | 4.2e+05 | 0.0436 | 2.24 | 16 | 0 |
| binom | 4,096 | Nelder-Mead | 120 | 3/120 | 51 | 81.3 % [72.8 %, 89.9 %] | 6.8 % – 162.5 % | 220.2 % | 3.0e+06 | 0.0659 | 5.49 | 120 | 117 |
| binom | 16,384 | COBYLA | 120 | 14/120 | 1 | 18.1 % [16.2 %, 21.4 %] | 3.2 % – 49.2 % | 85.2 % | 1.9e+06 | 0.0231 | 1.28 | 18 | 0 |
| binom | 16,384 | Nelder-Mead | 120 | 8/120 | 32 | 42.6 % [30.2 %, 65.8 %] | 4.5 % – 137.0 % | 225.8 % | 1.2e+07 | 0.0440 | 3.23 | 120 | 113 |
| binom | 65,536 | COBYLA | 120 | 24/120 | 1 | 12.0 % [10.6 %, 14.7 %] | 2.0 % – 35.0 % | 69.4 % | 7.5e+06 | 0.0137 | 0.81 | 18 | 0 |
| binom | 65,536 | Nelder-Mead | 120 | 21/120 | 17 | 21.9 % [16.1 %, 40.7 %] | 0.9 % – 106.1 % | 131.1 % | 4.8e+07 | 0.0323 | 1.65 | 120 | 102 |
| binom | 262,144 | COBYLA | 120 | 46/120 | 0 | 6.4 % [5.4 %, 7.1 %] | 0.3 % – 21.3 % | 40.7 % | 3.0e+07 | 0.0054 | 0.40 | 18 | 0 |
| binom | 262,144 | Nelder-Mead | 120 | 36/120 | 9 | 8.2 % [6.6 %, 10.5 %] | 0.9 % – 98.8 % | 111.6 % | 1.9e+08 | 0.0152 | 0.74 | 120 | 99 |
| binom | 1,048,576 | COBYLA | 120 | 66/120 | 0 | 4.6 % [4.0 %, 5.5 %] | 0.9 % – 15.2 % | 20.5 % | 1.2e+08 | 0.0066 | 0.34 | 18 | 0 |
| binom | 1,048,576 | Nelder-Mead | 120 | 62/120 | 9 | 4.9 % [4.2 %, 6.6 %] | 0.3 % – 97.7 % | 109.0 % | 7.6e+08 | 0.0108 | 0.45 | 120 | 90 |
| binom | 4,194,304 | COBYLA | 120 | 80/120 | 0 | 3.6 % [3.0 %, 4.2 %] | 0.8 % – 11.9 % | 18.9 % | 5.0e+08 | 0.0037 | 0.26 | 19 | 0 |
| binom | 4,194,304 | Nelder-Mead | 120 | 75/120 | 5 | 3.6 % [3.0 %, 4.5 %] | 0.4 % – 85.5 % | 98.9 % | 3.0e+09 | 0.0057 | 0.25 | 120 | 80 |
| binom | 16,777,216 | COBYLA | 120 | 94/120 | 0 | 2.9 % [1.9 %, 3.5 %] | 0.4 % – 8.2 % | 14.8 % | 1.9e+09 | 0.0034 | 0.20 | 18 | 0 |
| binom | 16,777,216 | Nelder-Mead | 120 | 91/120 | 8 | 2.9 % [2.1 %, 3.8 %] | 0.3 % – 71.8 % | 102.9 % | 8.4e+09 | 0.0036 | 0.20 | 82 | 52 |
| binom | 67,108,864 | COBYLA | 120 | 110/120 | 0 | 2.1 % [1.6 %, 2.6 %] | 0.3 % – 6.5 % | 8.8 % | 8.1e+09 | 0.0021 | 0.15 | 19 | 0 |
| binom | 67,108,864 | Nelder-Mead | 120 | 113/120 | 0 | 1.6 % [1.3 %, 1.8 %] | 0.1 % – 5.8 % | 68.3 % | 2.0e+10 | 0.0018 | 0.10 | 48 | 32 |

Per-SCR values for every configuration are in `phaseD_seed_statistics.csv` (all runs in `phaseD_seed_runs.csv`). Observations (NEWLY COMPUTED):
- The bootstrap intervals resample the 120 pooled runs as if independent; the runs are clustered by system (4 systems), so the intervals are optimistic. Total shots per solve = (median evaluations + 1 read-out) × 6 circuits × shots per circuit.
- `shots` (Qiskit sampler) versus `binom` at equal shot counts, two-sided Mann–Whitney test on the relative errors: 1,024 shots p = 0.964; 4,096 shots p = 0.096; 16,384 shots p = 0.041. The single-circuit equivalence test (§4) found no difference, but at 16,384 shots the end-to-end error distributions differ at the 5 % level (uncorrected for three comparisons). The binomial back-end carries every result above 16,384 shots, so those rows should be read as an emulation whose agreement with the Qiskit sampler is approximate.
- COBYLA stops after only ~15–20 cost evaluations in sampled mode and reports *success* (trust-region radius reached its lower bound) while being far from the solution. The optimiser's own success flag is therefore not a reliable indicator for a noisy cost. Nelder–Mead is capped at 120 evaluations in sampled mode and mostly ends because the cap is reached.
- Small-shot runs sometimes return the wrong sign of one component (column “wrong-sign”), which in a controller would reverse the update direction for that parameter.
- Δφ errors are the more critical ones: at SCR 3.0 the Δφ step is ≈ 25° (before trust-region scaling) and a 4–5 % relative error at ~10⁶ shots is still ≈ 1°.

## 6. Why the sampled solver is inaccurate: noise floor of the cost versus noise floor of the measurements

**Two mechanisms (ANALYTICALLY DERIVED, checked on the data).** (1) *Optimiser protocol.* Near its minimum the cost is quadratic in the angle error δα: C ≈ c·δα². A derivative-free optimiser that compares single noisy cost values (σ_C per evaluation) cannot resolve δα below ≈ √(σ_C/c) ∝ shots^(−1/4), and COBYLA additionally stops after ≈15–20 evaluations. Structure-aware variational optimisers (e.g. sequential single-parameter minimisation that fits the known trigonometric form, or averaged parameter-shift gradients) are expected to recover the ≈ shots^(−1/2) rate; they were not run here. (2) *Cost-to-error amplification.* A small cost does not imply a small solution error: the solution-direction error is bounded only by roughly κ·√C (the standard VQLS bound), and κ ≈ 3–6 here. In the sampled runs with exact final cost below 0.01, the relative solution error still reaches 44.9 % (n = 1716).

**Structure-exploiting estimate (diagnostic; not a variational loop, and it contains a classical 2×2 solve).** The real one-qubit numerator is N(α) = w·x(α) with w = Aᵀb̃ = (N(0), N(π)), so the same Hadamard circuits evaluated at α = 0 and α = π give w directly, and s = σ_b‖r‖G⁻¹w/(wᵀG⁻¹w) with G = AᵀA from the classical Pauli coefficients. This is what any structure-exploiting minimisation of this cost reduces to, and it shows that the quantum circuits then serve only to estimate the two numbers Aᵀb̃ — after which a classical 2×2 solve is still needed. Its error is limited only by measurement noise. Fitted log–log slopes of the median relative error versus shots (4 SCR × 30 seeds, 1,024 … 6.7×10⁷ shots): **diagnostic estimator -0.49** (≈ −1/2, as expected), **COBYLA-minimised VQLS -0.26** (≈ −1/4, for shots ≥ 16,384).

| shots / circuit | structure-exploiting estimate (median) | VQLS + COBYLA (median) | VQLS + Nelder–Mead (median) |
|---|---|---|---|
| 1,024 | 12.03 % | 45.36 % | 90.62 % |
| 4,096 | 6.42 % | 29.61 % | 81.26 % |
| 16,384 | 3.15 % | 18.06 % | 42.64 % |
| 65,536 | 1.81 % | 12.04 % | 21.86 % |
| 262,144 | 0.75 % | 6.44 % | 8.16 % |
| 1,048,576 | 0.47 % | 4.62 % | 4.85 % |
| 4,194,304 | 0.18 % | 3.60 % | 3.57 % |
| 16,777,216 | 0.11 % | 2.89 % | 2.87 % |
| 67,108,864 | 0.05 % | 2.07 % | 1.60 % |

**Optimiser-hyper-parameter sensitivity (documented a-posteriori sensitivity analysis; not used in the main tables).** Median relative solution error, 4 SCR × 30 seeds, `binom` back-end:

| setting | 16,384 shots | 262,144 shots | 4,194,304 shots |
|---|---|---|---|
| COBYLA(rhobeg0.5,rhoend2e-4) | 14.4 % (n_eval 22) | 8.7 % (n_eval 23) | 3.6 % (n_eval 23) |
| COBYLA(rhobeg0.5,rhoend3e-2) | 15.9 % (n_eval 14) | 6.9 % (n_eval 14) | 3.4 % (n_eval 16) |
| COBYLA(rhobeg1.0,rhoend2e-3) | 16.6 % (n_eval 18) | 8.8 % (n_eval 19) | 3.4 % (n_eval 19) |
| COBYLA_default(rhobeg0.5,rhoend2e-3) | 20.5 % (n_eval 17) | 7.5 % (n_eval 19) | 3.3 % (n_eval 19) |
| NelderMead(default) | 50.0 % (n_eval 120) | 13.7 % (n_eval 120) | 2.8 % (n_eval 120) |
| NelderMead(maxfev400) | 55.2 % (n_eval 400) | 11.9 % (n_eval 400) | 3.7 % (n_eval 169) |

No tested setting changes the conclusion: the best median error at 4.2×10⁶ shots is 2.8 %.

## 7. Interpretation and limits

1. **What was verified.** The circuits implement the stated cost (agreement with the closed form to 1e-14); the real ansatz and sign/normalisation handling reproduce the classical update including negative components; results are consistent across three optimizers and 810 starts per optimizer in statevector mode; the sampled estimator behaves as a sampling-noise model predicts.
2. **What the sampled results mean.** With the COBYLA protocol used here, a 1 % median error was not reached at the largest tested 6.7×10⁷ shots per circuit. A rough, post-hoc extrapolation (fit range chosen after seeing the data; not run) puts it at 5e+08–1e+09 shots per circuit (slope -0.26 from the last point, or the all-points fit with slope -0.28), i.e. 10¹⁰–10¹¹ shots per solve at ≈ 120 circuits per solve; a structure-aware optimiser would need far fewer, as the diagnostic shows. The same circuits used non-variationally reach a median 0.47 % at 1,048,576 shots. In neither case is the simulated quantum evaluation faster or more accurate than `numpy.linalg.solve` (median 5–6 µs per call including Python overhead, Phase F timing), which is exact to machine precision.
3. **One-qubit triviality and what is actually measured.** The solution direction is a single angle; the optimised circuit parameter α itself *is* the answer, read out classically. In the 'measurement-based' reconstruction only the scale ‖r‖/√⟨x|AᵀA|x⟩ and the sign of ⟨b̃|A|x⟩ come from measurements; the direction x(α) does not (no state tomography is performed or needed). ‖Ax‖ and the sign could equally be computed classically from α and A in O(1) (columns `param_*` in the data). For one qubit the 'quantum' output is therefore a classical number produced by a classical optimiser.
4. **No quantum-advantage claim.** A 2×2 solve has no computational need for a quantum solver, and no scaling statement follows from a 2×2 benchmark (Phase F, F5 timing).
5. **Not verified.** Hardware execution; noise; larger systems (a controller with more tunable parameters would give a larger system, but would still be tiny for any realistic SSDC).

## 8. Reproduction
```
pip install numpy scipy sympy qiskit matplotlib        # qiskit 2.x; no qiskit-aer required
python3 -I src/phaseD.py setup        # ~30 s
python3 -I src/phaseD.py study        # ~27 min on 2 cores (4,950 runs)
for s in summarise traces diagnostic tuning config; do python3 -I src/phaseD.py $s; done
```
Files: `src/vqls_solver.py` (solver), `src/phaseD.py` (driver), `src/adaptive.py` (shared loop), `results/phaseD_solver_accuracy.csv`, `results/phaseD_seed_statistics.csv`, `results/phaseD_seed_runs.csv`, `results/phaseD_config.json`, `results/phaseD_systems.csv|npz`, `results/phaseD_setup.json`, `results/phaseD_diagnostic_direct_estimator.csv`, `results/phaseD_optimizer_sensitivity.csv`, `results/phaseD_convergence_traces.json`.

## 9. Gate D checklist

| criterion | status | evidence |
|---|---|---|
| numerical formulation correct | PASS | circuit cost = closed form (≤2e-14); decomposition checks; one minimum per period; real-ansatz check |
| solution reconstruction valid (direction from α, scale and sign measured) | PASS | 2430/2430 statevector runs within 1e-4 (max 1.38e-07); signs preserved in all |
| classical and VQLS compared on the same matrices | PASS | same M_s, r from the Phase C code; classical reference = np.linalg.solve(M_s, r) |
| multi-seed statistics available | PASS | 30 seeds × configuration, all runs kept, failures and termination messages reported |
| quantum implementation limitations disclosed | PASS | noiseless simulator only; hardware NOT COMPLETED; sampled accuracy poor; 2×2 triviality stated |

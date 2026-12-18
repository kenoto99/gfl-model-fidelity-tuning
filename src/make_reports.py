"""
Generates the Phase D / E / F reports from the saved result files so that every number in a table is read from data, not typed.
    python3 -I src/make_reports.py D|E|F|S      (S = executive summary / verification checklist)
Narrative sentences that interpret numbers were written after inspecting the result files; where a sentence quotes a number it is
formatted from the data in this script.
"""
import os, sys, json, csv
_HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(_HERE, "..", "results") + os.sep
DOC = os.path.join(_HERE, "..", "docs") + os.sep
os.makedirs(DOC, exist_ok=True)
import numpy as np
from collections import defaultdict, Counter


def rd(n): return list(csv.DictReader(open(RES + n)))
def fl(x): return float(x)
def e(x, d=2): return f"{x:.{d}e}"
def f_(x, d=3): return f"{x:.{d}f}"
def pct(x, d=1): return f"{100 * x:.{d}f} %"
def md_table(head, rows):
    esc = lambda c: str(c).replace("|", "\\|")          # literal pipes inside cells (|x|) must be escaped in Markdown tables
    out = ["| " + " | ".join(esc(h) for h in head) + " |", "|" + "|".join(["---"] * len(head)) + "|"]
    for r in rows: out.append("| " + " | ".join(esc(c) for c in r) + " |")
    return "\n".join(out)
def q(a, p): return float(np.percentile(np.asarray(a, float), p))


def env_block():
    E = json.load(open(RES + "phaseF_environment.json")) if os.path.exists(RES + "phaseF_environment.json") else {}
    if not E: return "(environment file not yet generated)"
    return (f"CPU: {E['cpu']} ({E['logical_cores']} logical cores); RAM {E['ram_GB']} GB; Python {E['python']}; NumPy {E['numpy']}; SciPy {E['scipy']}; "
            f"Qiskit {E['qiskit']}; OS {E['os']}. Simulator backends: {E['simulator_backends']}.")


# ============================================================================================================== REPORT D
def report_D():
    S = json.load(open(RES + "phaseD_setup.json")); sy = [r for r in rd("phaseD_systems.csv")]
    runs = rd("phaseD_seed_runs.csv"); st = rd("phaseD_seed_statistics.csv"); diag = rd("phaseD_diagnostic_direct_estimator.csv")
    tun = rd("phaseD_optimizer_sensitivity.csv") if os.path.exists(RES + "phaseD_optimizer_sensitivity.csv") else []
    primary = [r for r in sy if r["group"] != "path"]
    L = []
    L.append("# D — VQLS: Methodology and Verification\n")
    L.append("**Project:** Hybrid quantum-classical adaptive BESS damping controller for converter-driven subsynchronous control interaction in weak grids (target: MDPI *Designs*).  \n**Phase:** D. Builds on the Phase A–C reports and code; the Phase A–C numbers were first reproduced (see §1a).  \n**Evidence labels:** REPRODUCED FROM PHASE A–C · NEWLY COMPUTED · ANALYTICALLY DERIVED · NOT VERIFIED · NOT COMPLETED.\n")
    L.append("**Execution environment.** " + env_block() + "\n")
    # ---------------------------------------------------------------------------------------------------------- verdict
    ex = [r for r in runs if r["mode"] == "exact"]
    exok = sum(r["ok"] == "True" for r in ex)
    exmax = max(fl(r["meas_rel_solution_error"]) for r in ex)
    exmed = np.median([fl(r["meas_rel_solution_error"]) for r in ex])
    samp = [r for r in runs if r["mode"] == "binom" and r["optimizer"] == "COBYLA" and int(r["shots"]) == 16384]
    samp_med = np.median([fl(r["meas_rel_solution_error"]) for r in samp])
    top = [r for r in runs if r["mode"] == "binom" and r["optimizer"] == "COBYLA" and int(r["shots"]) == 67108864]
    top_med = np.median([fl(r["meas_rel_solution_error"]) for r in top])
    L.append("## 1. Verdict (Gate D)\n")
    L.append(f"**Gate D (self-assessed against the prompt's criteria): PASS for what it tests — correct formulation, valid reconstruction, same-matrix comparison, multi-seed statistics, disclosed limitations. The result for the sampled solver is negative. An independent review is in `docs/FINAL_REVIEW.md`.**\n")
    L.append(f"- **NEWLY COMPUTED.** A one-qubit, real-amplitude VQLS reproduces the classical update of the Phase C system `M_s s = r` to a median relative error of {e(exmed)} (maximum {e(exmax)}) in {exok}/{len(ex)} noiseless-statevector runs (27 update systems × 30 random starts × 3 optimizers), including systems whose solution has negative components.")
    L.append(f"- **NEWLY COMPUTED.** With sampled (finite-shot) circuit measurements the same algorithm is *inaccurate* at practical shot counts: median relative solution error {pct(samp_med)} at 16,384 shots per circuit and {pct(top_med)} even at 6.7×10⁷ shots (COBYLA, 30 seeds × 4 systems). With COBYLA or Nelder–Mead minimising the noisy cost value (≈15–20 evaluations per run), the error falls only as ≈ shots^(−1/4). This is a property of that optimisation protocol, not of the measurements: a structure-exploiting estimate from the same circuits falls as ≈ shots^(−1/2), but it reduces the quantum part to estimating w = Aᵀb̃ followed by a classical 2×2 solve (§6).")
    L.append("- **NOT COMPLETED.** Execution on quantum hardware, device noise, error mitigation, transpilation to a device topology. The sampled runs use a noiseless simulator; nothing in this report is a hardware result.")
    L.append("- **ANALYTICALLY DERIVED.** The problem is a 2×2 real linear system (condition number " + f"{min(fl(r['cond']) for r in sy):.1f}–{max(fl(r['cond']) for r in sy):.1f} over all {len(sy)} systems" + "). Its solution direction is a single angle, so the variational part is a one-parameter optimisation. This is a valid numerical-method exercise; it provides no argument for computational advantage (§7).\n")
    # ---------------------------------------------------------------------------------------------------------- A-C reproduction
    RA = json.load(open(RES + "reproduction_ABC.json")); EB = json.load(open(RES + "phaseB_td_erratum.json"))["cases"]
    nnum = sum(v["n_numeric_compared"] for v in RA["files"].values())
    L.append("## 1a. Reproduction of Phases A–C before extending them\n")
    L.append(f"All Phase A–C scripts were re-executed from scratch (`run_all.sh`, first stage) and every numeric value of the eight Phase A–C result files was compared with the delivered files (`original_ABC/`, unmodified): {nnum} numbers, {'all identical within rel. 1e-9' if RA['all_identical_within_tolerance'] else 'DISCREPANCIES — see results/reproduction_ABC.json'} (maximum relative difference {max(v['max_rel_diff'] for v in RA['files'].values()):.1e}; `results/reproduction_ABC.json`). This is a re-execution in the same software environment, so it confirms determinism and the absence of hidden manual steps, not correctness; correctness rests on the independent checks inside Phases A–C (symbolic-versus-numerical Jacobian, linear-versus-nonlinear simulation, finite-difference checks of the sensitivities) and on the new checks below.\n")
    L.append("**Discrepancy found (documented, REPRODUCED and corrected).** The Phase B time-domain table (B §6) computed P_pcc from the simulated states with the *un-modulated* current reference, although the simulation itself used the modulated one. P_pcc depends algebraically on i_d* through the current-controller PI term, so the closed-loop peak ΔP and the ΔP-based settling time in B §6 are wrong; δω, Δi_d*, RMS effort and current are unaffected (no direct feed-through), and so are all open-loop rows and all Phase C and Phase F simulations, which use the correct post-processing. Corrected values (fixed SSDC, K = 0.825; `results/phaseB_td_erratum.json`):\n")
    L.append(md_table(["SCR", "peak |ΔP| B §6 (pu)", "peak |ΔP| corrected (pu)", "open loop (pu)", "settling B §6 (s)", "settling corrected (s)"],
                      [[s_, f"{v['CL']['peak_dP_phaseB']:.4f}", f"{v['CL']['peak_dP_corrected']:.4f}", f"{v['OL']['peak_dP_corrected']:.4f}", f"{v['CL']['settle_phaseB']:.3f}", f"{v['CL']['settle_corrected']:.3f}"] for s_, v in EB.items()]) + "\n")
    L.append("Consequence for the Phase B narrative: at SCR 2.0 the fixed SSDC *increases* the peak ΔP slightly relative to open loop (it does not reduce it), and at SCR 1.4 the reduction is smaller than reported. The modal results of Phase B are unaffected.\n")
    EA = json.load(open(RES + "phaseA_equilibrium_erratum.json"))
    lowest = min(r["SCR"] for r in EA["rows"] if r["equilibrium_found_numerically"])
    ncls = [r["SCR"] for r in EA["rows"] if r["PLL_and_controller_mode_classification_defined"] is False]
    L.append(f"**Second discrepancy (Phase A §4, documented).** Report A states that no equilibrium exists below SCR ≈ 1.1. The Phase A scan simply *started* at SCR 1.10, so the statement was not supported. ANALYTICALLY DERIVED: with 1 pu current in phase with v_pcc, |V_pcc − Z_g| = E, so an equilibrium exists iff |Z_g|·sin(atan(X/R)) ≤ E, i.e. SCR ≥ {EA['scr_existence_limit_analytic']:.3f}; NEWLY COMPUTED: the numerical equilibrium agrees with this formula to {max(r['abs_diff'] for r in EA['rows'] if r['abs_diff'] is not None):.0e} and is found down to SCR {lowest:g} (`results/phaseA_equilibrium_erratum.json`). Those low-SCR equilibria have |V_pcc| ≈ 0.14–0.41 pu and no practical meaning, and below SCR 1.1 the PLL/controller mode classification of Phases B–C is not defined (tested at SCR {', '.join(f'{x:g}' for x in ncls)}). No Phase A–C number changes; only the sentence is wrong.\n")
    # ---------------------------------------------------------------------------------------------------------- D1
    L.append("## 2. D1 — The controller-update systems (REPRODUCED FROM PHASE A–C)\n")
    chk = S["reproduction_of_PhaseC_matrices"]
    L.append(f"The matrices were generated by calling the Phase C code (`bridge.build_system`, mode tracking `modes_at`) at the four representative SCRs and two parameter points θ = (K, φ) = (0.825, 0°) (\"base\", the fixed Phase B controller) and (1.2, −12°) (\"off\"). They were compared with the entries saved in `phaseC.json` (`conditioning`): maximum absolute difference in M_s = {e(max(c['max_abs_diff_Ms'] for c in chk))}, in r = {e(max(c['max_abs_diff_r'] for c in chk))} (bit-identical). In addition, {S['n_systems'] - len(primary)} systems were collected from the 19 non-converged iterations of the Phase C adaptation sequence 3.0 → 2.5 → 2.0 → 1.6 → 1.4 → 1.3 → 1.25 → 1.4 → 2.0 → 3.0 (the sequence reproduces the saved θ and iteration counts exactly).\n")
    L.append("**Scaling and units.** M_ij = ∂ζ_i/∂θ_j with θ = (K, φ in degrees). The solver works with s = (ΔK, Δφ/10°) and M_s = M·diag(1, 10), so Δθ = s·(1, 10) (`SCALE = [1, 10]` in `bridge.py`). Consistency check (NEWLY COMPUTED): the unscaled M was compared with central finite differences of the *recomputed, tracked* damping ratios ζ_P(θ), ζ_C(θ) (h_K = 1e-4, h_φ = 0.01°), independent of the eigenvector-sensitivity formula; maximum relative difference over all eight primary systems = "
             + e(max(c['max_rel_diff_M_vs_FD'] for c in S['unit_consistency_FD_check_of_M'])) + ". M_s = M·diag(1, 10) holds for all of them.\n")
    rows = []
    for r in primary:
        rows.append([r["id"], f"({fl(r['theta_K']):.3f}, {fl(r['theta_phi_deg']):.1f}°)",
                     f"[[{fl(r['M11']):.4f}, {fl(r['M12']):.4f}], [{fl(r['M21']):.4f}, {fl(r['M22']):.4f}]]", f"[{fl(r['r1']):.4f}, {fl(r['r2']):.4f}]",
                     f"{fl(r['sv1']):.3f} / {fl(r['sv2']):.3f}", f"{fl(r['cond']):.2f}", f"{fl(r['cond_normal']):.1f}",
                     f"{fl(r['dK']):+.4f}", f"{fl(r['dphi_deg']):+.3f}", e(fl(r['classical_rel_residual']), 1)])
    L.append(md_table(["system", "θ=(K, φ)", "M_s", "r", "σ₁ / σ₂", "κ(M_s)", "κ(M_sᵀM_s)", "classical ΔK", "classical Δφ (deg)", "‖M_s s−r‖/‖r‖"], rows) + "\n")
    L.append("`results/phaseD_systems.csv` lists all 27 systems (8 primary + 19 sequence systems); `results/phaseD_systems.npz` stores them in full floating-point precision. The classical reference solution is `numpy.linalg.solve(M_s, r)`. Sign patterns of the classical solutions (ΔK, Δφ) over the 27 systems: " + ", ".join(f"({p[0]},{p[1]}) ×{c}" for p, c in sorted(Counter(r['sign_pattern'] for r in sy).items())) + ", so negative components of both parameters are exercised.\n")
    # ---------------------------------------------------------------------------------------------------------- D2
    L.append("## 3. D2 — Formulation: direct, regularised, or normal equations\n")
    L.append("**Decision (ANALYTICALLY DERIVED).** The system is square and non-singular (κ ≤ " + f"{max(fl(r['cond']) for r in sy):.1f}" + "), so it is solved *directly*: A := M_s, b := r. The VQLS cost used below already contains AᵀA (through ⟨x|AᵀA|x⟩), i.e. it is a normalised least-squares residual, so no explicit normal-equation system is formed or needed. Forming (MᵀWM + μI) Δs = MᵀWr would square the condition number and, for μ > 0, change the answer. The numbers (NEWLY COMPUTED, W = I):\n")
    form = S["formulation_normal_equations_vs_direct"]
    rows = []
    for sid in ["base_SCR1.25", "base_SCR3.0"]:
        for f in form:
            if f["id"] == sid and f["mu"] in (0.0, 1e-4, 1e-3, 1e-2):
                rows.append([sid, f["mu"], f"{f['cond_Ms']:.2f}", f"{f['cond_normal']:.1f}", pct(f["rel_dev_from_direct"], 2), f"{f['dK']:+.4f}", f"{f['dphi_deg']:+.3f}", pct(f["rel_residual_original_system"], 2)])
    L.append(md_table(["system", "μ", "κ(M_s)", "κ(normal matrix)", "deviation of solution from direct solve", "ΔK", "Δφ (deg)", "residual of the *original* system"], rows) + "\n")
    f0 = [f for f in form if f["id"] in ("base_SCR1.25", "base_SCR3.0")]
    L.append("With μ = 0 the normal-equation condition number is κ² (" + " and ".join(f"{f['cond_normal']:.0f}" for f in f0 if f["mu"] == 0.0) + " for these two systems). Regularisation with μ = 10⁻³ changes the update by " + " and ".join(pct(f["rel_dev_from_direct"], 0) for f in f0 if f["mu"] == 1e-3) + " and leaves a residual of " + " and ".join(pct(f["rel_residual_original_system"], 1) for f in f0 if f["mu"] == 1e-3) + " in the original system. It is therefore *not* a free numerical safeguard for this well-conditioned problem, and all VQLS results below use the direct formulation.\n")
    L.append("**Real-valued ansatz, sign and normalisation (ANALYTICALLY DERIVED + NEWLY COMPUTED).**\n- A, r real ⇒ A⁻¹r real. The ansatz |x(α)⟩ = R_y(α)|0⟩ = (cos α/2, sin α/2) is real; all amplitudes in the cost are real, so no imaginary part is discarded. Check: a complex two-parameter ansatz (R_y then R_z) optimised from 20 random starts for each baseline system always converged to a real state (max |sin γ| = "
             + e(max(v['max_abs_sin_gamma'] for v in S['complex_ansatz_check'].values())) + ", cost ≤ 1e-15 in magnitude).\n- *Global sign.* |x⟩ and −|x⟩ are the same quantum state and give the same cost. The sign of the physical solution is recovered from the sign of the measured overlap ⟨b̃|A|x⟩ (below). The right-hand side is prepared as b̃ = σ_b·b̂ with b̃₀ ≥ 0 and σ_b = ±1 stored classically; α covers the full circle.\n- *Normalisation.* The quantum state is unit-norm; the physical step is s = σ_b·sgn(⟨b̃|A|x⟩)·‖r‖/√⟨x|AᵀA|x⟩ · x(α), using the measured ⟨x|AᵀA|x⟩ = ‖Ax‖² (so that A s = r at the optimum).\n")
    # ---------------------------------------------------------------------------------------------------------- D3
    L.append("## 4. D3 — The VQLS objective and its two implementations\n")
    L.append("**Cost (ANALYTICALLY DERIVED).** C(α) = 1 − |⟨b̃|A|x(α)⟩|² / ⟨x(α)|AᵀA|x(α)⟩. *Well defined* iff r ≠ 0 (so b̂ exists) and ‖Ax‖ > 0 for every unit x, i.e. A non-singular (checked: σ_min/σ_max ≥ 0.16 for all systems). 0 ≤ C ≤ 1, C = 0 iff Ax ∥ b̃. For a real 2×2 A the cost is 2π-periodic in α with exactly one minimum per period, so there are no spurious local minima. Analytically: C = 1 − (wᵀx)²/(xᵀGx) with w = Aᵀb̃ and G = AᵀA positive definite, i.e. one minus a rank-one generalised Rayleigh quotient, which is maximal only at x ∝ ±G⁻¹w. Numerically: a 4000-point grid over one period finds " + "/".join(sorted(set(str(l["n_local_minima_on_period"]) for l in S["cost_landscape_and_circuit_vs_numpy"]))) + " local minimum in each of the eight primary systems.\n")
    L.append("**Pauli decomposition with real coefficients and unitary terms:** A = c_I·I + c_X·X + c_Z·Z + c_ZX·(ZX), with ZX = [[0,1],[−1,0]] = iY, and AᵀA = g₀I + g₁X + g₂Z. Both reconstructions were checked to 1e-13. **Disclosure:** the Pauli coefficients c_k of A and g_j of AᵀA are computed classically from the 2×2 matrix (standard VQLS also assumes a classically known linear-combination-of-unitaries decomposition of A). For a large system, forming AᵀA classically would cost as much as solving the system; a scalable implementation would measure ⟨x|A_l†A_m|x⟩ for each pair of terms with Hadamard tests instead. For one qubit the two routes give identical expectation values.\n")
    L.append("**D3-A: exact statevector reference (COMPLETED).** The six circuits below are evaluated with `qiskit.quantum_info.Statevector` (exact probabilities). This is a numerical reference implementation of the algorithm's cost, not evidence of a measurement-based quantum procedure by itself. Agreement with the closed-form cost b̃ᵀAx etc.: max |difference| over eight primary systems × 41 angles = "
             + e(max(l['max_abs_diff_circuit_vs_closed_form'] for l in S['cost_landscape_and_circuit_vs_numpy'])) + ".\n")
    L.append("**D3-B: measurement-based evaluation (COMPLETED on a noiseless simulator; hardware NOT COMPLETED).**\n- *State preparation:* data qubit R_y(α)|0⟩; right-hand side R_y(β)|0⟩.\n- *Circuits per cost evaluation (6):* four 2-qubit Hadamard-type overlap circuits (one per Pauli term U_k ∈ {I, X, Z, ZX}) — ancilla H, ancilla-multiplexed state preparation (ancilla 0 → R_y(β), ancilla 1 → R_y(α)) built from two controlled-R_y gates, ancilla-controlled U_k, ancilla H, measure the ancilla; P(0)−P(1) = ⟨b̃|U_k|x⟩ (real because all data are real). Two 1-qubit circuits measure ⟨Z⟩ (R_y(α), measure) and ⟨X⟩ (R_y(α), H, measure); ⟨x|AᵀA|x⟩ = g₀ + g₁⟨X⟩ + g₂⟨Z⟩ (⟨Y⟩ = 0 for real states).\n- *Measurement operators:* ancilla Z (overlap circuits), data-qubit Z after optional H (ZX-basis pair).\n- *Estimator:* sample means of the single-bit outcomes; standard error of each term = √((1−v²)/shots) with v = P(0)−P(1); cost C = 1 − N²/D with N = Σc_k h_k, D = g₀ + g₁X̂ + g₂Ẑ.\n- *Sampling back-ends (labels in the data):* `shots` = Qiskit `StatevectorSampler` on the logical circuits (noiseless); `binom` = counts drawn as Binomial(shots, p) using Qiskit-computed exact probabilities (O(1) in the shot count, used for ≥ 65,536 shots and for the extended shot scan). Equivalence check at 4096 shots, 200 repeats of the same circuits: standard deviation of N̂ = "
             + f"{S['sampler_vs_binomial']['sampler']['std_N']:.4f} (sampler) vs {S['sampler_vs_binomial']['binomial']['std_N']:.4f} (binomial) vs {S['sampler_vs_binomial']['predicted_std_N']:.4f} (first-order prediction); Kolmogorov–Smirnov p-values {S['sampler_vs_binomial']['KS_pvalue_N']:.2f} (N̂), {S['sampler_vs_binomial']['KS_pvalue_D']:.2f} (D̂): no difference detected.\n- *Cost per evaluation:* 6 circuits × shots. *Sampling uncertainty:* see §5–6.\n- *A bug found and fixed during development:* with an integer seed, `StatevectorSampler` returned identical counts for repeated calls (frozen noise, std = 0 over 200 repeats); the evaluator now passes a NumPy `Generator`, after which repeats are independent. Results of the first (frozen-noise) draft were discarded and are not in any table.\n")
    cr = S["circuit_resources"]
    rows = [[k, v["qubits"], v["depth_logical"], v["depth_transpiled"], v["two_qubit_gates"], ", ".join(f"{g}:{n}" for g, n in v["gate_counts"].items())] for k, v in cr.items()]
    L.append(md_table(["circuit", "qubits", "depth (logical)", "depth (transpiled to ry, rz, sx, x, cx, h)", "CX count", "gate counts"], rows) + "\n")
    L.append(f"Total qubits: 2 (1 data + 1 ancilla); maximum depth {max(v['depth_transpiled'] for v in cr.values())}. The transpilation to this generic basis was done only to report depth; no device coupling map, noise model, or hardware was used. **The method is not described as hardware-ready.**\n")
    # ---------------------------------------------------------------------------------------------------------- D4/D5 exact
    L.append("## 5. D4/D5 — Reconstruction accuracy and multi-seed statistics\n")
    L.append("**Protocol (pre-registered before the runs, in `phaseD_config.json`).** 30 independent initial angles α₀ ~ U(−π, π) per (system, solver configuration), each with its own evaluator RNG stream; seeds are deterministic functions of (system, mode, shots, optimizer, seed index). All runs are retained. A run is *successful* if the relative solution error ‖s − s_cl‖/‖s_cl‖ of the measurement-based reconstruction is below 1e-4 (exact mode) or 5 % (sampled mode; the 5 % level is arbitrary and Phase E judges adequacy in closed loop). Optimiser termination messages and objective-evaluation counts are stored per run (`phaseD_seed_runs.csv`).\n")
    L.append("### 5.1 Noiseless statevector evaluation, all 27 systems (810 runs per optimizer)\n")
    rows = []
    for opt in ["COBYLA", "Nelder-Mead", "Powell"]:
        g = [r for r in runs if r["mode"] == "exact" and r["optimizer"] == opt]
        rows.append([opt, len(g), sum(r["ok"] == "True" for r in g), sum(r["optimizer_success"] != "True" for r in g), sum(r["sign_ok"] != "True" for r in g),
                     e(np.median([fl(r["meas_rel_solution_error"]) for r in g])), e(q([fl(r["meas_rel_solution_error"]) for r in g], 95)), e(max(fl(r["meas_rel_solution_error"]) for r in g)),
                     e(max(fl(r["meas_dK_error"]) for r in g)), e(max(fl(r["meas_dphi_error_deg"]) for r in g)), e(max(fl(r["meas_rel_residual"]) for r in g)),
                     int(np.median([int(r["nfev"]) for r in g])), sum(int(r["nfev"]) for r in g)])
    L.append(md_table(["optimizer", "runs", "successful", "optimizer-reported failures", "wrong-sign solutions", "median rel. solution error", "95th pct", "max", "max |ΔK error|", "max |Δφ error| (deg)", "max rel. residual", "median evaluations", "total evaluations"], rows) + "\n")
    L.append("Every run of every optimizer succeeded; there were no wrong-sign solutions. The residuals and parameter errors are far below any controller-relevant scale (ΔK error < 1e-6, Δφ error < 1e-5 deg at the worst case). Termination messages: " + "; ".join(f"“{m}” ×{c}" for m, c in Counter(r["message"] for r in runs if r["mode"] == "exact").most_common()) + ".\n")
    L.append("### 5.2 Per representative SCR, baseline system θ=(0.825, 0°), statevector (30 seeds)\n")
    rows = []
    for r in st:
        if r["mode"] == "exact":
            rows.append([r["SCR"], r["optimizer"], r["n_runs"], r["n_ok"], e(fl(r["rel_sol_err_meas_median"])), e(fl(r["rel_sol_err_meas_p95"])), e(fl(r["rel_sol_err_meas_max"])),
                         e(fl(r["cost_exact_final_median"])), e(fl(r["cost_exact_final_max"])), r["nfev_median"], r["total_nfev"]])
    L.append(md_table(["SCR", "optimizer", "runs", "successful", "median rel. error", "95th pct", "max", "median final cost", "max final cost", "median evaluations", "total evaluations"], rows) + "\n")
    L.append("### 5.3 Sampled evaluation (noiseless simulator, finite shots), baseline systems, 4 SCRs pooled (120 runs per row)\n")
    rows = []
    def pooled(mode, S_, opt):
        return [r for r in runs if r["mode"] == mode and int(r["shots"]) == S_ and r["optimizer"] == opt and r["group"] == "base"]
    cfgs = [("shots", 1024, "COBYLA"), ("shots", 4096, "COBYLA"), ("shots", 16384, "COBYLA")] + [("binom", s, o) for s in [1024, 4096, 16384, 65536, 262144, 1048576, 4194304, 16777216, 67108864] for o in ["COBYLA", "Nelder-Mead"]]
    from scipy.stats import mannwhitneyu
    def mwu(S_):
        a = [fl(r["meas_rel_solution_error"]) for r in pooled("shots", S_, "COBYLA")]; b_ = [fl(r["meas_rel_solution_error"]) for r in pooled("binom", S_, "COBYLA")]
        return float(mannwhitneyu(a, b_, alternative="two-sided").pvalue)
    rng_b = np.random.default_rng(2026)
    def boot_ci(v, n=4000):
        v = np.asarray(v, float); m = [np.median(rng_b.choice(v, len(v))) for _ in range(n)]
        return np.percentile(m, 2.5), np.percentile(m, 97.5)
    for mode, S_, opt in cfgs:
        g = pooled(mode, S_, opt)
        errs = [fl(r["meas_rel_solution_error"]) for r in g]
        lo_, hi_ = boot_ci(errs)
        rows.append([mode, f"{S_:,}", opt, len(g), f"{sum(r['ok'] == 'True' for r in g)}/{len(g)}", sum(r["sign_ok"] != "True" for r in g),
                     pct(np.median(errs)) + f" [{pct(lo_)}, {pct(hi_)}]", pct(q(errs, 5)) + " – " + pct(q(errs, 95)), pct(max(errs)), f"{(np.median([int(r['nfev']) for r in g]) + 1) * 6 * S_:.1e}",
                     f"{np.median([fl(r['meas_dK_error']) for r in g]):.4f}", f"{np.median([fl(r['meas_dphi_error_deg']) for r in g]):.2f}",
                     int(np.median([int(r["nfev"]) for r in g])), sum(r["optimizer_success"] != "True" for r in g)])
    L.append(md_table(["back-end", "shots / circuit", "optimizer", "runs", f"within 5 %", "wrong-sign", "median rel. error [95 % bootstrap CI]", "5th–95th pct", "max", "total shots per solve (median)", "median |ΔK error|", "median |Δφ error| (deg)", "median evaluations", "optimizer-reported failures"], rows) + "\n")
    L.append("Per-SCR values for every configuration are in `phaseD_seed_statistics.csv` (all runs in `phaseD_seed_runs.csv`). Observations (NEWLY COMPUTED):\n"
             "- The bootstrap intervals resample the 120 pooled runs as if independent; the runs are clustered by system (4 systems), so the intervals are optimistic. Total shots per solve = (median evaluations + 1 read-out) × 6 circuits × shots per circuit.\n"
             + "- `shots` (Qiskit sampler) versus `binom` at equal shot counts, two-sided Mann–Whitney test on the relative errors: " + "; ".join(f"{S_:,} shots p = {mwu(S_):.3f}" for S_ in (1024, 4096, 16384)) + ". The single-circuit equivalence test (§4) found no difference, but at 16,384 shots the end-to-end error distributions differ at the 5 % level (uncorrected for three comparisons). The binomial back-end carries every result above 16,384 shots, so those rows should be read as an emulation whose agreement with the Qiskit sampler is approximate.\n"
             "- COBYLA stops after only ~15–20 cost evaluations in sampled mode and reports *success* (trust-region radius reached its lower bound) while being far from the solution. The optimiser's own success flag is therefore not a reliable indicator for a noisy cost. Nelder–Mead is capped at 120 evaluations in sampled mode and mostly ends because the cap is reached.\n"
             "- Small-shot runs sometimes return the wrong sign of one component (column “wrong-sign”), which in a controller would reverse the update direction for that parameter.\n"
             "- Δφ errors are the more critical ones: at SCR 3.0 the Δφ step is ≈ 25° (before trust-region scaling) and a 4–5 % relative error at ~10⁶ shots is still ≈ 1°.\n")
    # ---------------------------------------------------------------------------------------------------------- D6 floor
    L.append("## 6. Why the sampled solver is inaccurate: noise floor of the cost versus noise floor of the measurements\n")
    Ss = sorted(set(int(r["shots"]) for r in diag))
    xs = np.log(Ss); yd = np.log([np.median([fl(r["rel_solution_error"]) for r in diag if int(r["shots"]) == s_]) for s_ in Ss])
    yc = np.log([np.median([fl(r["meas_rel_solution_error"]) for r in runs if r["mode"] == "binom" and r["optimizer"] == "COBYLA" and int(r["shots"]) == s_ and r["group"] == "base"]) for s_ in Ss])
    sl_d = np.polyfit(xs, yd, 1)[0]; sl_c = np.polyfit(xs[2:], yc[2:], 1)[0]
    small_cost = [r for r in runs if r["mode"] != "exact" and fl(r["cost_exact_final"]) < 0.01]
    L.append(f"**Two mechanisms (ANALYTICALLY DERIVED, checked on the data).** (1) *Optimiser protocol.* Near its minimum the cost is quadratic in the angle error δα: C ≈ c·δα². A derivative-free optimiser that compares single noisy cost values (σ_C per evaluation) cannot resolve δα below ≈ √(σ_C/c) ∝ shots^(−1/4), and COBYLA additionally stops after ≈15–20 evaluations. Structure-aware variational optimisers (e.g. sequential single-parameter minimisation that fits the known trigonometric form, or averaged parameter-shift gradients) are expected to recover the ≈ shots^(−1/2) rate; they were not run here. (2) *Cost-to-error amplification.* A small cost does not imply a small solution error: the solution-direction error is bounded only by roughly κ·√C (the standard VQLS bound), and κ ≈ 3–6 here. In the sampled runs with exact final cost below 0.01, the relative solution error still reaches {pct(max(fl(r['meas_rel_solution_error']) for r in small_cost))} (n = {len(small_cost)}).\n")
    L.append(f"**Structure-exploiting estimate (diagnostic; not a variational loop, and it contains a classical 2×2 solve).** The real one-qubit numerator is N(α) = w·x(α) with w = Aᵀb̃ = (N(0), N(π)), so the same Hadamard circuits evaluated at α = 0 and α = π give w directly, and s = σ_b‖r‖G⁻¹w/(wᵀG⁻¹w) with G = AᵀA from the classical Pauli coefficients. This is what any structure-exploiting minimisation of this cost reduces to, and it shows that the quantum circuits then serve only to estimate the two numbers Aᵀb̃ — after which a classical 2×2 solve is still needed. Its error is limited only by measurement noise. Fitted log–log slopes of the median relative error versus shots (4 SCR × 30 seeds, 1,024 … 6.7×10⁷ shots): **diagnostic estimator {sl_d:.2f}** (≈ −1/2, as expected), **COBYLA-minimised VQLS {sl_c:.2f}** (≈ −1/4, for shots ≥ 16,384).\n")
    rows = []
    for s_ in Ss:
        dd = [fl(r["rel_solution_error"]) for r in diag if int(r["shots"]) == s_]
        cc = [fl(r["meas_rel_solution_error"]) for r in runs if r["mode"] == "binom" and r["optimizer"] == "COBYLA" and int(r["shots"]) == s_ and r["group"] == "base"]
        nn = [fl(r["meas_rel_solution_error"]) for r in runs if r["mode"] == "binom" and r["optimizer"] == "Nelder-Mead" and int(r["shots"]) == s_ and r["group"] == "base"]
        rows.append([f"{s_:,}", pct(np.median(dd), 2), pct(np.median(cc), 2), pct(np.median(nn), 2)])
    L.append(md_table(["shots / circuit", "structure-exploiting estimate (median)", "VQLS + COBYLA (median)", "VQLS + Nelder–Mead (median)"], rows) + "\n")
    if tun:
        L.append("**Optimiser-hyper-parameter sensitivity (documented a-posteriori sensitivity analysis; not used in the main tables).** Median relative solution error, 4 SCR × 30 seeds, `binom` back-end:\n")
        rows = []
        for setting in sorted(set(r["setting"] for r in tun)):
            row = [setting]
            for s_ in [16384, 262144, 4194304]:
                g = [fl(r["rel_solution_error"]) for r in tun if r["setting"] == setting and int(r["shots"]) == s_]
                row.append(pct(np.median(g), 1) + f" (n_eval {int(np.median([int(r['nfev']) for r in tun if r['setting'] == setting and int(r['shots']) == s_]))})")
            rows.append(row)
        L.append(md_table(["setting", "16,384 shots", "262,144 shots", "4,194,304 shots"], rows) + "\n")
        best = min(np.median([fl(r["rel_solution_error"]) for r in tun if r["setting"] == s_name and int(r["shots"]) == 4194304]) for s_name in set(r["setting"] for r in tun))
        L.append(f"No tested setting changes the conclusion: the best median error at 4.2×10⁶ shots is {pct(best, 1)}.\n")
    # ---------------------------------------------------------------------------------------------------------- limitations
    L.append("## 7. Interpretation and limits\n")
    L.append("1. **What was verified.** The circuits implement the stated cost (agreement with the closed form to 1e-14); the real ansatz and sign/normalisation handling reproduce the classical update including negative components; results are consistent across three optimizers and 810 starts per optimizer in statevector mode; the sampled estimator behaves as a sampling-noise model predicts.")
    S_need = 67108864 * (0.01 / top_med) ** (1.0 / sl_c)
    sl_all = np.polyfit(xs, yc, 1)
    S_need_all = float(np.exp((np.log(0.01) - sl_all[1]) / sl_all[0]))
    d1m = np.median([fl(r["rel_solution_error"]) for r in diag if int(r["shots"]) == 1048576])
    tsolve = ""
    if os.path.exists(RES + "phaseF_timing.csv"):
        tt = [fl(r["median_s"]) for r in rd("phaseF_timing.csv") if r["component"].startswith("classical_linear_solve")]
        tsolve = f" (median {min(tt) * 1e6:.0f}–{max(tt) * 1e6:.0f} µs per call including Python overhead, Phase F timing)"
    L.append(f"2. **What the sampled results mean.** With the COBYLA protocol used here, a 1 % median error was not reached at the largest tested 6.7×10⁷ shots per circuit. A rough, post-hoc extrapolation (fit range chosen after seeing the data; not run) puts it at {min(S_need, S_need_all):.0e}–{max(S_need, S_need_all):.0e} shots per circuit (slope {sl_c:.2f} from the last point, or the all-points fit with slope {sl_all[0]:.2f}), i.e. 10¹⁰–10¹¹ shots per solve at ≈ 120 circuits per solve; a structure-aware optimiser would need far fewer, as the diagnostic shows. The same circuits used non-variationally reach a median {pct(d1m, 2)} at 1,048,576 shots. In neither case is the simulated quantum evaluation faster or more accurate than `numpy.linalg.solve`{tsolve}, which is exact to machine precision.")
    L.append("3. **One-qubit triviality and what is actually measured.** The solution direction is a single angle; the optimised circuit parameter α itself *is* the answer, read out classically. In the 'measurement-based' reconstruction only the scale ‖r‖/√⟨x|AᵀA|x⟩ and the sign of ⟨b̃|A|x⟩ come from measurements; the direction x(α) does not (no state tomography is performed or needed). ‖Ax‖ and the sign could equally be computed classically from α and A in O(1) (columns `param_*` in the data). For one qubit the 'quantum' output is therefore a classical number produced by a classical optimiser.")
    L.append("4. **No quantum-advantage claim.** A 2×2 solve has no computational need for a quantum solver, and no scaling statement follows from a 2×2 benchmark (Phase F, F5 timing).")
    L.append("5. **Not verified.** Hardware execution; noise; larger systems (a controller with more tunable parameters would give a larger system, but would still be tiny for any realistic SSDC).\n")
    L.append("## 8. Reproduction\n```\npip install numpy scipy sympy qiskit matplotlib        # qiskit 2.x; no qiskit-aer required\npython3 -I src/phaseD.py setup        # ~30 s\npython3 -I src/phaseD.py study        # ~27 min on 2 cores (4,950 runs)\nfor s in summarise traces diagnostic tuning config; do python3 -I src/phaseD.py $s; done\n```\nFiles: `src/vqls_solver.py` (solver), `src/phaseD.py` (driver), `src/adaptive.py` (shared loop), `results/phaseD_solver_accuracy.csv`, `results/phaseD_seed_statistics.csv`, `results/phaseD_seed_runs.csv`, `results/phaseD_config.json`, `results/phaseD_systems.csv|npz`, `results/phaseD_setup.json`, `results/phaseD_diagnostic_direct_estimator.csv`, `results/phaseD_optimizer_sensitivity.csv`, `results/phaseD_convergence_traces.json`.\n")
    L.append("## 9. Gate D checklist\n")
    L.append(md_table(["criterion", "status", "evidence"], [
        ["numerical formulation correct", "PASS", "circuit cost = closed form (≤2e-14); decomposition checks; one minimum per period; real-ansatz check"],
        ["solution reconstruction valid (direction from α, scale and sign measured)", "PASS", f"{exok}/{len(ex)} statevector runs within 1e-4 (max {e(exmax)}); signs preserved in all"],
        ["classical and VQLS compared on the same matrices", "PASS", "same M_s, r from the Phase C code; classical reference = np.linalg.solve(M_s, r)"],
        ["multi-seed statistics available", "PASS", "30 seeds × configuration, all runs kept, failures and termination messages reported"],
        ["quantum implementation limitations disclosed", "PASS", "noiseless simulator only; hardware NOT COMPLETED; sampled accuracy poor; 2×2 triviality stated"]]) + "\n")
    open(DOC + "D_VQLS_Methodology_and_Verification.md", "w").write("\n".join(L))
    print("D written", len("\n".join(L)))


# ============================================================================================================== REPORT E
def report_E():
    M = json.load(open(RES + "phaseE_main.json")); CC = rd("phaseE_controller_comparison.csv"); SUM = json.load(open(RES + "phaseE_summary.json"))
    J = json.load(open(RES + "phaseE_sequences_case2_case3.json")); P = rd("phaseE_solver_error_propagation.csv"); SQ = rd("phaseE_sequence_robustness.csv")
    U = json.load(open(RES + "phaseE_model_uncertainty_reference.json"))
    L = []
    L.append("# E — Closed-Loop Integration and Fair Comparison\n")
    L.append("**Phase:** E. Plant, operating points, disturbances, controller constraints and adaptation objectives are those of Phases A–C (REPRODUCED FROM PHASE A–C); all comparisons below are NEWLY COMPUTED.  \n**Execution environment.** " + env_block() + "\n")
    c23 = M["case2_vs_case3"]
    allspec = lambda case: [r for r in CC if int(r["case"]) == case]
    spec_ok = {c: sum(r["spec_met"] == "True" for r in allspec(c)) for c in (1, 2, 3, 4, 5)}
    L.append("## 1. Verdict (Gate E)\n")
    L.append("**Gate E (self-assessed against the prompt's criteria): PASS.** Solver outputs enter the actual closed-loop controller parameters; every accepted update is re-validated with the exact eigenvalues of the updated closed loop; classical and VQLS adaptation use one and the same acceptance code (`adaptive.adapt_solver`, only the callable that returns the 2×2 solution differs); a gain-scheduled baseline is included.\n")
    L.append(f"- **Case 3 (VQLS, statevector) is indistinguishable from Case 2 (classical).** Over the 10-step SCR sequence the largest difference in (K, φ) is {e(c23['max_abs_theta_diff'])}, in ζ {e(c23['max_abs_zeta_diff'])}; iteration counts are identical at every step.")
    L.append(f"- **A precomputed gain schedule does as well as online adaptation on this model.** The specification (ζ_P ≥ 0.55 − 2e-3, ζ_C ≥ 0.40 − 2e-3, all poles Re ≤ −1) is met at {spec_ok[4]}/10 sequence points by the 4-node schedule, {spec_ok[5]}/10 by the 8-node schedule, {spec_ok[2]}/10 by classical and {spec_ok[3]}/10 by VQLS adaptation, but only {spec_ok[1]}/10 by the Phase B fixed controller (K = 0.825, φ = 0), which was never tuned for these targets. The schedule costs {M['schedule_4node']['offline_wall_time_s']:.2f} s offline (4 cold-start adaptations) and needs no online solve. None of the difference comes from the solver, and online adaptation adds nothing over the schedule on this model. **Caveat found by the independent review (Phase F §7a):** a single *fixed* (K, φ) designed with the same targets posed as inequalities over the whole SCR range meets the specification everywhere as well; the 'fixed 0/10' count therefore reflects the untuned Phase B baseline, not a limitation of fixed-gain control.")
    sq = SUM["sequences"]; samp = [k for k in sq if k != "exact"]
    n_seq = sum(sq[k]["n"] for k in sq); n_stall = sum(sq[k]["n_sequences_with_any_stall"] for k in sq); n_nc = sum(sq[k]["n_sequences_with_nonconverged_step"] for k in sq); n_guard = sum(sq[k]["n_sequences_final_state_violates_guard"] for k in sq)
    L.append(f"- **Solver error is absorbed by the closed-loop re-validation, at a price.** With sampled VQLS the one-step update is noticeably wrong (§5.1), but the loop re-evaluates the exact eigenvalues and iterates. In {n_seq} complete SCR sequences ({len(sq)} solver variants × 30 seeds): {n_stall} sequences with a stalled step, {n_nc} with a non-converged step, {n_guard} with an accepted state violating the stability guard (a weak test: the Re ≤ −1 s⁻¹ guard is always determined by the washout pole at ≈ −2 s⁻¹; the oscillatory modes stay near the damping targets, see §5.2). The price is extra iterations (median total {min(sq[k]['total_iterations_median'] for k in samp):.0f}–{max(sq[k]['total_iterations_median'] for k in samp):.0f} for the sampled variants versus {sq['exact']['ref_total_iterations']:.0f} for the classical solver) and final parameters that differ from the classical ones by up to {max(sq[k]['max_dK_vs_classical_max'] for k in samp):.3f} in K and {max(sq[k]['max_dphi_deg_vs_classical_max'] for k in samp):.2f}° in φ — all within the 2e-3 damping tolerance.\n")
    # ---------------------------------------------------------------------------------------------------------- definitions
    L.append("## 2. Experimental design\n")
    L.append(md_table(["case", "name", "definition"], [
        [0, "open loop", "no supplementary damping controller (Phase A critical mode)"],
        [1, "fixed SSDC", "Phase B controller, K = 0.825, φ = 0"],
        [2, "classical adaptive", "Phase C adaptation, update system solved by `numpy.linalg.solve`"],
        [3, "VQLS adaptive", "same adaptation, update system solved by the Phase D VQLS (statevector evaluation, COBYLA, random start α₀; the sampled variants are in §5)"],
        [4, "gain schedule, 4 nodes", f"SCR nodes {[n['SCR'] for n in M['schedule_4node']['nodes']]}; θ at each node from the Phase C adaptation cold-started from the Phase B baseline; linear interpolation in SCR (clamped)"],
        [5, "gain schedule, 8 nodes", f"SCR nodes {[n['SCR'] for n in M['schedule_8node']['nodes']]}; same procedure"]]) + "\n")
    L.append("**Identical for all cases:** plant (`vsc_model.py`), operating points, controller structure (washout, 200 Hz low-pass, 1 ms Padé delay, lead-lag with phase φ at 38 Hz), bounds K ∈ [0.1, 3], φ ∈ [−45°, 45°], mode-tracking by continuity, design targets (ζ_P* = 0.55 for the PLL-originating mode, ζ_C* = 0.40 setpoint for the controller-originating mode; **illustrative, not from a standard**), guard Re(λ) ≤ −1 s⁻¹ for all poles.\n")
    L.append("**Acceptance rule (identical for Cases 2 and 3, E3).** At each iteration: (1) assemble M_s and r from the current closed loop (exact eigenvectors, tracked modes); (2) solve M_s s = r with the case's solver; (3) apply the trust region |ΔK| ≤ 0.4, |Δφ| ≤ 10° by scaling the step; (4) for the candidate θ: reject unless bounds hold and *all* eigenvalues of the recomputed A_cl satisfy Re ≤ −1; (5) track the two critical modes by continuity along the step; (6) accept only if max|ζ* − ζ| decreases; otherwise halve the step (up to 6 times); (7) stop when max|ζ* − ζ| < 2e-3. A solver error can change the proposed step but cannot bypass steps (4)–(6).\n")
    L.append(f"**Update class (E4).** Every “update” here is an **offline / supervisory** parameter update: the closed-loop model is rebuilt at each independently specified SCR and the controller is re-tuned, warm-started from the previous parameters. The sequence is **not** a continuous real-time adaptive simulation; no sensor-in-the-loop estimation of SCR or of the model is included, and **no embedded real-time execution is claimed or measured**. Timings in this report are wall-clock times of Python code on a shared cloud CPU.\n")
    # ---------------------------------------------------------------------------------------------------------- sequence table
    L.append("## 3. The SCR sequence 3.0 → 2.5 → 2.0 → 1.6 → 1.4 → 1.3 → 1.25 → 1.4 → 2.0 → 3.0 (E4)\n")
    rows = []
    for i, scr in enumerate([3.0, 2.5, 2.0, 1.6, 1.4, 1.3, 1.25, 1.4, 2.0, 3.0]):
        r2 = [r for r in CC if int(r["case"]) == 2 and int(r["path_index"]) == i][0]; r3 = [r for r in CC if int(r["case"]) == 3 and int(r["path_index"]) == i][0]
        for r, nm in ((r2, "2 classical"), (r3, "3 VQLS")):
            rows.append([i, scr, nm, f"({fl(r['theta_before_K']):.4f}, {fl(r['theta_before_phi']):+.2f}°)", f"({fl(r['K']):.4f}, {fl(r['phi_deg']):+.2f}°)", f"{fl(r['zeta_P']):.4f}", f"{fl(r['zeta_C']):.4f}",
                         f"{fl(r['max_re']):.2f}", r["iterations"], r["n_solves"], r["n_rejected_candidates"], "yes" if r["converged"] == "True" else "NO", e(fl(r["max_solver_rel_residual"]), 1), f"{fl(r['t_update_total_s']):.3f}"])
    L.append(md_table(["step", "SCR", "case", "θ before (K, φ)", "θ after (K, φ)", "ζ_P", "ζ_C", "max Re λ (1/s)", "iterations*", "solves", "rejected candidates", "converged", "max solver residual", "update time (s)"], rows) + "\n")
    assert all(r["converged"] == "True" and r["stalled"] == "False" for r in CC if int(r["case"]) in (2, 3)), "narrative below assumes all case 2/3 steps converged"
    L.append("*Iterations include the final convergence check (iterations = solves + 1 when no step stalls). “Rejected candidates” counts trust-region/back-tracking rejections inside accepted updates; no update was abandoned (all steps converged, none stalled). The “update time” is Python wall-clock on this machine: assembly + solve + acceptance test, summed over iterations. For Case 3 it is dominated by the simulated 6-circuit cost evaluations; it is not a hardware time.\n")
    L.append("**Margin to the tolerance.** At step 4 (SCR 1.4) the classical and VQLS adaptations stop at ζ_P = " + f"{fl([r for r in CC if int(r['case']) == 2 and int(r['path_index']) == 4][0]['zeta_P']):.5f}" + ", i.e. just inside the 0.548 acceptance threshold; the '10/10' count is therefore sensitive to the tolerance.\n")
    L.append("**Hysteresis.** The same SCR visited twice gives slightly different θ because the target error tolerance is 2e-3 and the iteration is warm-started: " + "; ".join(f"SCR {k}: |Δθ|max = {v['max_abs_diff']:.3f}" for k, v in M["hysteresis_classical_adaptive"].items()) + " (K, φ in deg). A schedule is single-valued by construction.\n")
    L.append("### Cases 0, 1, 4, 5 on the same sequence (modal metrics, tracked modes)\n")
    rows = []
    for i, scr in enumerate([3.0, 2.5, 2.0, 1.6, 1.4, 1.3, 1.25]):
        row = [scr]
        for case in (0, 1, 4, 5):
            r = [x for x in CC if int(x["case"]) == case and int(x["path_index"]) == i][0]
            row.append(f"ζ_P={fl(r['zeta_P']):.3f}" + ("" if case == 0 else f", ζ_C={fl(r['zeta_C']):.3f}") + f"; max Re={fl(r['max_re']):.1f}" + ("" if case == 0 else f"; K={fl(r['K']):.3f}, φ={fl(r['phi_deg']):+.2f}°"))
        rows.append(row)
    L.append(md_table(["SCR", "0 open loop (critical mode)", "1 fixed", "4 schedule (4 nodes)", "5 schedule (8 nodes)"], rows) + "\n")
    fz = [fl(r["zeta_P"]) for r in CC if int(r["case"]) == 1]; cl_re = [fl(r["max_re"]) for r in CC if int(r["case"]) > 0]
    ol_bad = sorted(set(fl(r["SCR"]) for r in CC if int(r["case"]) == 0 and fl(r["max_re"]) > 0))
    L.append(f"Open loop is unstable at SCR {', '.join(f'{x:g}' for x in ol_bad)} (Phase A boundary 1.314). The fixed controller stabilises every case but misses the ζ_P target at every point (ζ_P = {min(fz):.3f}–{max(fz):.3f}). The largest real part of every closed loop lies between {min(cl_re):.2f} and {max(cl_re):.2f} s⁻¹: this is the washout pole (≈ −1/T_w = −2 s⁻¹), not an oscillatory mode, so it is not a useful stability margin; gain margins are in the Phase F report.\n")
    # ---------------------------------------------------------------------------------------------------------- schedule
    L.append("## 4. Gain-scheduled baseline (E2)\n")
    rows = [[n["SCR"], f"{n['K']:.4f}", f"{n['phi_deg']:+.3f}", f"{n['zeta_P']:.4f}", f"{n['zeta_C']:.4f}", n["iterations"], f"{n['time_s']:.3f}"] for n in M["schedule_8node"]["nodes"]]
    L.append("Nodes of the 8-node schedule (the 4-node schedule's nodes 1.25, 1.5, 2.0, 3.0 were computed in a separate run; maximum difference from the same nodes in this table: " + f"{max(max(abs(a['K'] - b['K']), abs(a['phi_deg'] - b['phi_deg'])) for a in M['schedule_4node']['nodes'] for b in M['schedule_8node']['nodes'] if a['SCR'] == b['SCR']):.1e}" + "):\n\n" + md_table(["node SCR", "K", "φ (deg)", "ζ_P reached", "ζ_C reached", "iterations", "time (s)"], rows) + "\n")
    L.append(f"*Offline computation cost:* 4-node schedule {M['schedule_4node']['offline_wall_time_s']:.2f} s, 8-node {M['schedule_8node']['offline_wall_time_s']:.2f} s (Python wall-clock, includes plant linearisation, eigen-decompositions and tracking). *Interpolation:* linear in SCR for K and φ, clamped outside the node range. The schedule is given exactly the same model information and constraints as the adaptive controller (it *is* the same adaptation procedure, run offline). *Interpolation error* of the 4-node schedule against a cold-start adaptation at off-node SCRs: "
             + "; ".join(f"SCR {j['SCR']}: ΔK = {j['dK']:+.4f}, Δφ = {j['dphi_deg']:+.2f}°" for j in M["schedule4_interpolation_vs_adaptive_cold_start"])
             + ". On the sequence, the 4-node schedule's damping deviates from the targets by " + f"{min(fl(r['zeta_P']) - 0.55 for r in CC if int(r['case']) == 4):+.4f} … {max(fl(r['zeta_P']) - 0.55 for r in CC if int(r['case']) == 4):+.4f} (ζ_P) and {min(fl(r['zeta_C']) - 0.40 for r in CC if int(r['case']) == 4):+.4f} … {max(fl(r['zeta_C']) - 0.40 for r in CC if int(r['case']) == 4):+.4f} (ζ_C).\n")
    SS = rd("phaseE_schedule_scan.csv")
    def ss(ctrl, inside=None):
        g = [r for r in SS if r["controller"] == ctrl and (inside is None or (1.25 <= fl(r["SCR"]) <= 3.0) == inside)]
        return g, sum(r["spec_met"] == "True" for r in g), min(fl(r["zeta_P"]) for r in g), min(fl(r["zeta_C"]) for r in g)
    L.append("**Off-node test on a fine SCR grid (E2 supplement, `src/phaseE_schedule_scan.py`, NEWLY COMPUTED).** The sequence visits only seven distinct SCRs, all of which are nodes of the 8-node schedule, so it is a weak test of interpolation. Every SCR from 1.20 to 3.50 in steps of 0.05 was therefore evaluated with each design; the reference is a cold-start classical adaptation computed *at that SCR* (what an exactly informed online update would reach):\n")
    rows = []
    for ctrl in ["fixed_SSDC", "classical_adaptive_at_SCR", "gain_scheduled_4node", "gain_scheduled_8node"]:
        for inside, lab in [(True, "1.25–3.00 (inside node range)"), (False, "1.20 and 3.05–3.50 (outside; schedule clamped)")]:
            g, n_ok, zp, zc = ss(ctrl, inside)
            rows.append([ctrl, lab, len(g), n_ok, f"{zp:.4f}", f"{zc:.4f}", f"{max(fl(r['max_re']) for r in g):.2f}"])
    L.append(md_table(["design", "SCR range", "points", "spec met", "min ζ_P", "min ζ_C", "max Re λ (1/s)"], rows) + "\n")
    g_in, n_in, _, _ = ss("gain_scheduled_4node", True); a_in, na_in, _, _ = ss("classical_adaptive_at_SCR", True)
    g_out, n_out, zp_o, zc_o = ss("gain_scheduled_4node", False)
    miss = [r for r in g_out if r["spec_met"] != "True"]
    L.append(f"Inside its node range the 4-node schedule meets the specification at {n_in}/{len(g_in)} points (online adaptation: {na_in}/{len(a_in)}). Outside the range, with clamped extrapolation, it misses the specification at {len(miss)}/{len(g_out)} points (SCR {', '.join(f'{fl(r['SCR']):g}' for r in miss)}; worst ζ_P = {zp_o:.3f}, worst ζ_C = {zc_o:.3f}) while remaining stable. Adding nodes outside the current range is cheap offline, but its effect was not tested here.\n")
    L.append("**Consequence (ANSWERS the Phase C open question).** On this model a precomputed schedule achieves the same control performance as the online update, with no online solve, no eigenvector computation in the loop and no solver. What online adaptation could add — robustness to a plant that differs from the model — is examined in Phase F (oracle re-adaptation, SCR-estimate errors).\n")
    # ---------------------------------------------------------------------------------------------------------- E5
    L.append("## 5. Solver-error propagation (E5)\n")
    L.append("### 5.1 One update step (8 systems × 7 solvers × 30 seeds = 1,680 steps; NEWLY COMPUTED)\n")
    L.append("Each VQLS update is applied (with the same trust-region scaling) to the exact closed loop and compared with the classical update from the same state. Columns: relative solution error, errors in the *unscaled* parameter step, and the resulting differences in the exactly recomputed, tracked damping ratios. “Sampled” rows use the statistically equivalent binomial back-end with COBYLA (Phase D).\n")
    order = ["exact"] + [f"sampled_{s}" for s in (1024, 4096, 16384, 65536, 262144, 1048576)]
    rows = []
    for sv in order:
        o = SUM["one_step"][sv]
        rows.append([sv.replace("sampled_", "sampled, ") if sv != "exact" else "statevector", o["n"], pct(o["rel_sol_err_median"], 2) if sv != "exact" else e(o["rel_sol_err_median"], 1), pct(o["rel_sol_err_p95"], 1) if sv != "exact" else e(o["rel_sol_err_p95"], 1), (f"{o['dK_err_median']:.4f} / {o['dK_err_max']:.4f}" if sv != "exact" else f"{e(o['dK_err_median'], 1)} / {e(o['dK_err_max'], 1)}"),
                     (f"{o['dphi_err_deg_median']:.2f} / {o['dphi_err_deg_max']:.2f}" if sv != "exact" else f"{e(o['dphi_err_deg_median'], 1)} / {e(o['dphi_err_deg_max'], 1)}"), f"{e(o['abs_dzP_median'], 1)} / {e(o['abs_dzP_p95'], 1)} / {e(o['abs_dzP_max'], 1)}", f"{e(o['abs_dzC_median'], 1)} / {e(o['abs_dzC_p95'], 1)} / {e(o['abs_dzC_max'], 1)}",
                     o["n_sign_flips"], o["n_inadmissible_v"]])
    L.append(md_table(["solver", "steps", "median rel. solution error", "95th pct", "|ΔK error| median / max", "|Δφ error| deg, median / max", "|Δζ_P| median / 95th / max", "|Δζ_C| median / 95th / max", "steps with a sign flip", "inadmissible after step (stability guard)"], rows) + "\n")
    maxre = max(abs(SUM['one_step'][sv]['abs_dmax_re_max']) for sv in order)
    n_inad = sum(SUM["one_step"][sv]["n_inadmissible_v"] for sv in order); n_steps = sum(SUM["one_step"][sv]["n"] for sv in order)
    L.append(f"The *unfiltered* one-step candidate generated by every solver, including the worst sampled one, was {'within bounds and stable in every case' if n_inad == 0 else 'inadmissible in ' + str(n_inad) + ' cases'} ({n_inad} inadmissible steps out of {n_steps:,}). This is because the trust region limits |ΔK| ≤ 0.4 and |Δφ| ≤ 10° and the plant has wide gain margins around these operating points; the largest change in max Re λ relative to the classical step is {maxre:.3f} s⁻¹. The acceptance test is nevertheless applied in every loop iteration, so this property is not relied upon.\n")
    L.append("**Scale of the reference quantities:**\n- *Acceptance tolerance* on ζ: 2e-3.\n- *Linearisation error of the update itself* (REPRODUCED/NEWLY COMPUTED from the classical sequence logs): the predicted Δζ = MΔθ differs from the exact tracked Δζ by a median "
             + pct(np.median([np.linalg.norm(np.array(l['actual_dzeta']) - np.array(l['predicted_dzeta'])) / np.linalg.norm(l['predicted_dzeta']) for s_ in J['classical'] for l in s_['log'] if 'actual_dzeta' in l]), 1)
             + " and maximum " + pct(max(np.linalg.norm(np.array(l['actual_dzeta']) - np.array(l['predicted_dzeta'])) / np.linalg.norm(l['predicted_dzeta']) for s_ in J['classical'] for l in s_['log'] if 'actual_dzeta' in l), 1) + " (19 steps).\n")
    rows = []
    for name in sorted(set(u["perturbation"] for u in U)):
        uu = [u for u in U if u["perturbation"] == name]
        rows.append([name, f"{max(abs(u['dzeta_P']) for u in uu):.4f}", f"{max(abs(u['dzeta_C']) for u in uu):.4f}"])
    L.append("- *Plant-model uncertainty* (change of ζ at **fixed** θ, descending sequence SCR 3.0…1.25, max over SCR):\n\n" + md_table(["perturbation of the true plant", "max |Δζ_P|", "max |Δζ_C|"], rows) + "\n")
    def umax(prefix, key): return max(abs(u[key]) for u in U if u["perturbation"].startswith(prefix))
    o16, o1m, oex = SUM["one_step"]["sampled_16384"], SUM["one_step"]["sampled_1048576"], SUM["one_step"]["exact"]
    L.append(f"**Reading.** At fixed θ, a ±5 % error in the SCR of the model moves ζ_P by up to {max(umax('SCR x0.95', 'dzeta_P'), umax('SCR x1.05', 'dzeta_P')):.3f} and ζ_C by up to {max(umax('SCR x0.95', 'dzeta_C'), umax('SCR x1.05', 'dzeta_C')):.3f}; a ±10 % error in the PLL bandwidth moves ζ_P by up to {max(umax('PLL wn x0.90', 'dzeta_P'), umax('PLL wn x1.10', 'dzeta_P')):.3f}. "
             f"The statevector solver's effect (|Δζ| ≤ {max(oex['abs_dzP_max'], oex['abs_dzC_max']):.0e}) is irrelevant. A sampled solver at 16,384 shots perturbs ζ_P / ζ_C by a median {o16['abs_dzP_median']:.1e} / {o16['abs_dzC_median']:.1e} per step (95th percentile {o16['abs_dzP_p95']:.1e} / {o16['abs_dzC_p95']:.1e}); at 1,048,576 shots by a median {o1m['abs_dzP_median']:.1e} / {o1m['abs_dzC_median']:.1e}. "
             "At practical shot counts the solver error is therefore **not negligible** relative to the 2e-3 acceptance tolerance; it is of the same order as a few-percent modelling error, and the closed-loop iteration corrects it at the cost of extra iterations (§5.2).\n")
    eta = [fl(x["max_solver_rel_residual"]) for x in SQ]
    L.append(f"**Why the loop tolerates large solver errors.** Each iteration is an inexact Newton step on ζ(θ) = ζ*: what matters is the relative *residual* η = ‖M_s ŝ − r‖/‖r‖ of the proposed step, not the relative solution error. If η < 1 the step still reduces the linearised target error. In the 210 sequences the largest η of any solve was {max(eta):.2f} (median of per-sequence maxima {np.median(eta):.2f}), so every proposed step was a descent step for the linear model; the acceptance test then guards against the linearisation error. Robustness to solver error is therefore conditional on η < 1, which is not guaranteed for very low shot counts.\n")
    L.append("**Per-system note.** The pooled one-step statistics above mix the 'base' systems (θ₀ = (0.825, 0°)) with the 'off' systems (θ = (1.2, −12°)); median relative solution errors per group: " + "; ".join(f"{sv}: base {pct(np.median([fl(x['rel_solution_error']) for x in P if x['solver'] == sv and x['system'].startswith('base')]), 1)}, off {pct(np.median([fl(x['rel_solution_error']) for x in P if x['solver'] == sv and x['system'].startswith('off')]), 1)}" for sv in ("sampled_1024", "sampled_16384", "sampled_1048576")) + ". 'Sign flip' here and 'wrong sign' in Phase D both mean that at least one component of the step has the opposite sign to the classical solution.\n")
    L.append("### 5.2 Full SCR sequence in the loop, 30 independent sequences per solver (210 sequences; 19 solves per sequence with the classical solver)\n")
    rows = []
    for sv in order:
        o = SUM["sequences"][sv]
        rows.append([sv.replace("sampled_", "sampled, ") if sv != "exact" else "statevector", o["n"], f"{o['total_iterations_median']:.0f} / {o['total_iterations_max']:.0f} (classical: {o['ref_total_iterations']:.0f})", f"{o['rejected_median']:.0f} / {o['rejected_max']:.0f}",
                     o["n_sequences_with_any_stall"], o["n_sequences_with_nonconverged_step"],
                     f"{o['max_dK_vs_classical_median']:.3f} / {o['max_dK_vs_classical_max']:.3f}", f"{o['max_dphi_deg_vs_classical_median']:.2f} / {o['max_dphi_deg_vs_classical_max']:.2f}",
                     f"{o['max_zP_err_final_max']:.4f} / {o['max_zC_err_final_max']:.4f}", f"{o['worst_max_re_final']:.2f}", o["n_sequences_final_state_violates_guard"], f"{o['total_nfev_median']:.0f}"])
    L.append(md_table(["solver", "sequences", "total iterations: median / max", "rejected candidates: median / max", "sequences with a stalled step", "sequences with a non-converged step",
                       "max |K − K_classical| over the sequence: median / max", "max |φ − φ_classical| deg: median / max", "worst final |ζ_P−0.55| / |ζ_C−0.40|", "worst final max Re λ (1/s)", "final states violating Re ≤ −1", "median cost evaluations"], rows) + "\n")
    assert all(SUM["sequences"][k]["n_sequences_final_state_violates_guard"] == 0 for k in SUM["sequences"]), "narrative below assumes no guard violation"
    L.append("`results/phaseE_sequence_robustness.csv` has every sequence. The stability guard is never violated by any accepted state (column “final states violating Re ≤ −1” = 0 in every row), by construction of the acceptance test and confirmed by re-computing the eigenvalues after each step. Stalls are counted as failures to reach the 2e-3 tolerance within the iteration budget (12 iterations, 6 back-tracks); a stalled step leaves the controller at the last accepted (stable, admissible) parameters.\n")
    # ---------------------------------------------------------------------------------------------------------- limits
    L.append("## 6. What this phase does not establish\n")
    L.append("1. The comparison uses the exact plant model at each SCR for the adaptive loop and for the schedule alike. Identification of the grid strength or of the closed-loop model from measurements is **not** included; an online scheme would additionally need it (not an advantage of the VQLS solver in any case).\n2. “Adaptive” here means offline/supervisory re-tuning at independently solved operating points. No continuous adaptive simulation, no real-time or embedded timing.\n3. The design targets are illustrative; the ζ_C row is an equality setpoint, so the adaptive controllers deliberately *reduce* ζ_C at strong grids (0.74 → 0.40). This lowers the upper gain margin (Phase F).\n4. Computation times are simulator-on-CPU wall-clock times; they say nothing about quantum hardware.\n5. Single converter, infinite bus, illustrative parameters; no EMT validation.\n")
    L.append("## 7. Gate E checklist\n")
    L.append(md_table(["criterion", "status", "evidence"], [
        ["solver outputs enter the actual closed-loop controller", "PASS", "s → Δθ → A_cl(θ); eigenvalues of the updated A_cl recomputed at every iteration (`adaptive.adapt_solver`)"],
        ["stability is checked after updates", "PASS", "admissibility (bounds + Re ≤ −1 for all poles) and exact re-tracking before acceptance; 0 violations in 210 sequences. NOTE: the Re ≤ −1 guard is always set by the washout pole (≈ −2 s⁻¹) and is a weak safety test; oscillatory-mode real parts and gain margins are in Phase F"],
        ["classical and VQLS use identical acceptance rules", "PASS", f"one shared function; solver is the only argument that differs; Case 2 vs 3 differ by ≤ {c23['max_abs_theta_diff']:.0e} in θ"],
        ["gain scheduling included as a fair baseline", "PASS", "4- and 8-node schedules from the same procedure with the same model information and constraints; offline cost reported"]]) + "\n")
    L.append("## 8. Reproduction\n```\npython3 -I src/phaseE.py main          # ~20 s\npython3 -I src/phaseE.py propagation   # ~5 min on 2 cores\npython3 -I src/phaseE.py sequences     # ~10 min on 2 cores\npython3 -I src/phaseE_schedule_scan.py # ~30 s\npython3 -I src/phaseE.py uncertainty   # ~1 min\npython3 -I src/phaseE.py summarise\n```\nFiles: `src/phaseE.py`, `src/adaptive.py`, `src/solvers.py`, `src/metrics.py`, `results/phaseE_controller_comparison.csv`, `results/phaseE_solver_error_propagation.csv`, `results/phaseE_sequence_robustness.csv`, `results/phaseE_summary.json`, `results/phaseE_main.json`, `results/phaseE_sequences_case2_case3.json`, `results/phaseE_model_uncertainty_reference.json`, `results/phaseE_schedule_scan.csv`.\n")
    open(DOC + "E_Closed_Loop_Integration.md", "w").write("\n".join(L))
    print("E written", len("\n".join(L)))


if __name__ == "__main__":
    for w in sys.argv[1:]:
        {"D": report_D, "E": report_E}[w]()

"""
Phase D: one-qubit, real-valued Variational Quantum Linear Solver (VQLS) for the controller-update system

        M_s s = r ,          M_s = M * diag(1, 10)  (2x2 real),   s = (dK, dphi/10deg)

Mathematical specification
--------------------------
Data register: 1 qubit.  A := M_s (real, 2x2, generally non-symmetric).  |b~> = Ry(beta)|0> = (cos(beta/2), sin(beta/2)),
beta in (-pi, pi], so that b_hat := r/||r|| = sigma_b * b~ with sigma_b = +/-1 (b~_0 >= 0).
Ansatz: |x(alpha)> = Ry(alpha)|0> = (cos(alpha/2), sin(alpha/2)).  Real by construction.

Why a real ansatz loses nothing here: A and b are real, so A^{-1} b is real; the minimiser of the cost over complex states
(up to a global phase) lies in the real subspace.  `complex_ansatz_check` verifies this numerically (Ry+Rz ansatz).
Global sign: x and -x are the same quantum state; the sign of the physical solution is recovered from the sign of <b~|A|x>.

Pauli decomposition of a real 2x2 matrix with REAL coefficients and unitary (real orthogonal) terms:
        A = c_I I + c_X X + c_Z Z + c_ZX (ZX),      ZX = [[0,1],[-1,0]] = i Y   (unitary, Z applied after X)
        c_I=(A00+A11)/2, c_Z=(A00-A11)/2, c_X=(A01+A10)/2, c_ZX=(A01-A10)/2
and A^T A = g0 I + g1 X + g2 Z  (real symmetric).

Cost (normalised, "global" VQLS cost):
        C(alpha) = 1 - |<b~|A|x>|^2 / <x|A^T A|x>
Well defined iff <x|A^T A|x> = ||A x||^2 > 0 for every unit x, i.e. A non-singular, and r != 0 (so b_hat exists).
C in [0,1]; C = 0 iff A x is parallel to b.  For the exact cost, C(alpha) is 2*pi-periodic with one minimum per period.

Measurement-compatible evaluation (every term below is a probability estimated from circuit measurements):
  * <b~|U_k|x> = h_k = P(0) - P(1) of the Hadamard-type overlap circuit (2 qubits):
        ancilla H ; ancilla-controlled multiplexed state prep (anc=0 -> Ry(beta), anc=1 -> Ry(alpha)) ; ancilla-controlled U_k ;
        ancilla H ; measure ancilla.        h_k = Re <0|Ry(beta)^T U_k Ry(alpha)|0>  (real for real data -> nothing discarded).
    <b~|A|x> = sum_k c_k h_k .
  * <x|A^T A|x> = g0 + g1 <X> + g2 <Z>, with <Z> from a Z-basis measurement and <X> from an H-then-Z-basis measurement
    of Ry(alpha)|0>   (<Y> = 0 for real states and is not needed).
Per cost evaluation: 4 overlap circuits + 2 single-qubit circuits = 6 circuits.

Reconstruction of the physical (signed) update:
        s = sigma_b * sgn(<b~|A|x>) * ||r|| / sqrt(<x|A^T A|x>) * x(alpha)
(since at the optimum A x = sgn * ||A x|| b~ and A s = r).  Signs of both components are preserved.

Evaluation modes (labels used in all reports):
  'exact'  : Qiskit noiseless Statevector evaluation of the SAME circuits (probabilities exact).  Numerical reference only.
  'binom'  : same noiseless-simulator probabilities (Qiskit Statevector), counts drawn as Binomial(shots, p) with a seeded RNG.
             Statistically equivalent to 'shots' for single-bit outcomes (checked in phaseD.py) but O(1) in the shot count;
             used only where 'shots' is too slow (>= 65536 shots).
  'shots'  : Qiskit StatevectorSampler, finite shots per circuit, seeded.  This is a sampled-measurement emulation on a
             noiseless simulator.  It is NOT hardware execution and includes no device noise, no transpilation to a device
             connectivity, and no error mitigation.
"""
import time
import numpy as np
from scipy.optimize import minimize
from qiskit import QuantumCircuit, transpile
from qiskit.circuit import ParameterVector
from qiskit.primitives import StatevectorSampler
from qiskit.quantum_info import Statevector

TERMS = ["I", "X", "Z", "ZX"]


# ----------------------------------------------------------------------------------------------------------------- problem
class VQLSProblem:
    def __init__(self, A, r):
        A = np.asarray(A, dtype=float); r = np.asarray(r, dtype=float)
        assert A.shape == (2, 2) and r.shape == (2,)
        self.A, self.r = A, r
        self.rnorm = float(np.linalg.norm(r))
        if self.rnorm == 0.0:
            raise ValueError("r = 0: cost undefined (nothing to solve)")
        sv = np.linalg.svd(A, compute_uv=False)
        if sv[-1] <= 1e-14 * sv[0]:
            raise ValueError("A singular: VQLS cost not well defined")
        self.sv, self.cond = sv, float(sv[0] / sv[-1])
        bh = r / self.rnorm
        self.sigma_b = 1.0 if bh[0] >= 0 else -1.0
        bt = self.sigma_b * bh
        self.beta = float(2.0 * np.arctan2(bt[1], bt[0]))          # in (-pi, pi]
        self.b_tilde = np.array([np.cos(self.beta / 2), np.sin(self.beta / 2)])
        self.c = dict(I=(A[0, 0] + A[1, 1]) / 2, Z=(A[0, 0] - A[1, 1]) / 2, X=(A[0, 1] + A[1, 0]) / 2, ZX=(A[0, 1] - A[1, 0]) / 2)
        G = A.T @ A
        self.g0, self.g1, self.g2 = (G[0, 0] + G[1, 1]) / 2, G[0, 1], (G[0, 0] - G[1, 1]) / 2
        self.s_classical = np.linalg.solve(A, r)
        # decomposition self-checks
        Ar = self.c["I"] * np.eye(2) + self.c["X"] * np.array([[0, 1], [1, 0]]) + self.c["Z"] * np.diag([1.0, -1.0]) + self.c["ZX"] * np.array([[0, 1], [-1, 0]])
        Gr = self.g0 * np.eye(2) + self.g1 * np.array([[0, 1], [1, 0]]) + self.g2 * np.diag([1.0, -1.0])
        assert np.allclose(Ar, A, atol=1e-13) and np.allclose(Gr, G, atol=1e-13)

    # direct (closed-form numpy) cost: used only as an independent check of the circuit-based cost
    def x_of(self, alpha):
        return np.array([np.cos(alpha / 2), np.sin(alpha / 2)])

    def cost_numpy(self, alpha):
        x = self.x_of(alpha); Ax = self.A @ x
        return 1.0 - float(self.b_tilde @ Ax) ** 2 / float(Ax @ Ax)

    def alpha_star(self):
        """alpha giving the exact solution direction (classical reference for the angle)."""
        s = self.s_classical / np.linalg.norm(self.s_classical)
        if s[0] < 0: s = -s
        return float(2.0 * np.arctan2(s[1], s[0]))


# ----------------------------------------------------------------------------------------------------------------- circuits
def _apply_Uk(qc, k, ctrl, tgt):
    if k == "I": return
    if k == "X": qc.cx(ctrl, tgt)
    elif k == "Z": qc.cz(ctrl, tgt)
    elif k == "ZX": qc.cx(ctrl, tgt); qc.cz(ctrl, tgt)      # X first, then Z  -> matrix Z.X = [[0,1],[-1,0]]
    else: raise ValueError(k)


class Circuits:
    """Parametric circuits (parameters: alpha; beta is bound at construction because it is fixed by the problem)."""
    def __init__(self, beta):
        self.alpha = ParameterVector("alpha", 1)
        a = self.alpha[0]
        self.overlap = {}
        for k in TERMS:
            qc = QuantumCircuit(2, 1, name=f"overlap_{k}")        # qubit 0 = ancilla, qubit 1 = data
            qc.h(0)
            qc.x(0); qc.cry(beta, 0, 1); qc.x(0)                  # anc = 0 branch : Ry(beta)|0>
            qc.cry(a, 0, 1)                                       # anc = 1 branch : Ry(alpha)|0>
            _apply_Uk(qc, k, 0, 1)                                # anc = 1 branch : U_k Ry(alpha)|0>
            qc.h(0)
            qc.measure(0, 0)
            self.overlap[k] = qc
        qz = QuantumCircuit(1, 1, name="meas_Z"); qz.ry(a, 0); qz.measure(0, 0)
        qx = QuantumCircuit(1, 1, name="meas_X"); qx.ry(a, 0); qx.h(0); qx.measure(0, 0)
        self.meas = dict(Z=qz, X=qx)
        self.all = [self.overlap[k] for k in TERMS] + [self.meas["Z"], self.meas["X"]]

    def resources(self):
        basis = ["ry", "rz", "sx", "x", "cx", "h"]
        out = {}
        for qc in self.all:
            tq = transpile(qc, basis_gates=basis, optimization_level=1)
            ops = dict(tq.count_ops())
            out[qc.name] = dict(qubits=qc.num_qubits, depth_logical=qc.depth(), depth_transpiled=tq.depth(),
                                two_qubit_gates=int(ops.get("cx", 0)), gate_counts={k: int(v) for k, v in ops.items() if k != "measure"})
        return out


# ----------------------------------------------------------------------------------------------------------------- evaluator
class CostEvaluator:
    """Evaluates the VQLS cost from circuit results.  mode='exact' (statevector probabilities) or 'shots' (sampled counts)."""
    def __init__(self, prob, mode="exact", shots=None, seed=None, circuits=None):
        self.p = prob; self.mode = mode; self.shots = shots
        t0 = time.perf_counter()
        self.circ = circuits if circuits is not None else Circuits(prob.beta)
        self.t_build = time.perf_counter() - t0
        if mode == "shots":
            assert shots and shots > 0
            # NOTE: an int seed makes StatevectorSampler return IDENTICAL counts on every call (frozen noise); pass a Generator so that
            # each call draws fresh samples (found and fixed during Phase D development).
            self.sampler = StatevectorSampler(default_shots=shots, seed=np.random.default_rng(seed))
        if mode == "binom":
            assert shots and shots > 0
            self.rng = np.random.default_rng(seed)
        self.nfev = 0; self.n_circuits = 0; self.t_circuit = 0.0; self.t_post = 0.0

    # -- raw measurement results: dict(h=[4], X, Z, and (if shots) standard errors)
    def terms(self, alpha):
        al = float(alpha); t0 = time.perf_counter()
        if self.mode in ("exact", "binom"):
            p0 = []
            for qc in self.circ.all:
                bound = qc.remove_final_measurements(inplace=False).assign_parameters([al])
                pr = Statevector.from_instruction(bound).probabilities([0])      # probabilities of qubit 0 (ancilla / data)
                p0.append(float(pr[0]))
            if self.mode == "binom":      # sampling emulation: one-bit outcome of a noiseless circuit is Binomial(shots, p0)
                p0 = [float(self.rng.binomial(self.shots, min(max(p, 0.0), 1.0))) / self.shots for p in p0]
            se = [0.0] * 6
        else:
            pubs = [(qc, [al], self.shots) for qc in self.circ.all]
            res = self.sampler.run(pubs).result()
            p0 = []
            for r_ in res:
                cnt = r_.data.c.get_counts()
                p0.append(cnt.get("0", 0) / self.shots)
            se = [2.0 * np.sqrt(max(p * (1 - p), 0.0) / self.shots) for p in p0]
        self.t_circuit += time.perf_counter() - t0; self.n_circuits += 6
        v = [2.0 * p - 1.0 for p in p0]                       # P(0)-P(1)
        return dict(h=v[:4], Z=v[4], X=v[5], se=se)

    def combine(self, T):
        p = self.p; h = T["h"]
        N = sum(p.c[k] * hk for k, hk in zip(TERMS, h))                 # <b~|A|x>
        D = p.g0 + p.g1 * T["X"] + p.g2 * T["Z"]                        # <x|A^T A|x> = ||A x||^2
        return N, D

    def cost(self, alpha):
        T = self.terms(alpha); t0 = time.perf_counter()
        N, D = self.combine(T); self.nfev += 1
        D = max(D, 1e-12)
        out = 1.0 - N * N / D
        self.t_post += time.perf_counter() - t0
        return float(out)


# ----------------------------------------------------------------------------------------------------------------- optimisation
OPT_DEFAULTS = {
    "exact": dict(COBYLA=dict(tol=1e-10, options=dict(maxiter=500, rhobeg=0.5)),
                  **{"Nelder-Mead": dict(tol=1e-12, options=dict(maxiter=500, xatol=1e-9, fatol=1e-14))},
                  Powell=dict(tol=1e-12, options=dict(maxiter=500, xtol=1e-9, ftol=1e-14))),
    "shots": dict(COBYLA=dict(tol=2e-3, options=dict(maxiter=120, rhobeg=0.5)),
                  **{"Nelder-Mead": dict(tol=None, options=dict(maxiter=120, maxfev=120, xatol=2e-3, fatol=1e-4))}),
}


def run_optimizer(ev, method, alpha0, mode=None, cfg=None):
    mode = mode or ("shots" if ev.mode == "binom" else ev.mode)
    cfg = cfg if cfg is not None else OPT_DEFAULTS[mode][method]
    t0 = time.perf_counter(); ev.nfev = 0
    kw = dict(method=method, options=dict(cfg["options"]))
    if cfg["tol"] is not None: kw["tol"] = cfg["tol"]
    res = minimize(lambda a: ev.cost(a[0]), np.array([alpha0]), **kw)
    t_opt = time.perf_counter() - t0
    return dict(alpha=float(res.x[0]), cost_reported=float(res.fun), nfev=int(res.nfev), nit=int(getattr(res, "nit", -1)),
                success=bool(res.success), message=str(res.message).replace("\n", " "), t_opt=t_opt)


# ----------------------------------------------------------------------------------------------------------------- reconstruction
def reconstruct(prob, alpha, readout_ev):
    """Measurement-based reconstruction of the signed physical update s from the optimised alpha."""
    t0 = time.perf_counter()
    T = readout_ev.terms(alpha)
    N, D = readout_ev.combine(T)
    sgn = 1.0 if N >= 0 else -1.0
    s = prob.sigma_b * sgn * prob.rnorm / np.sqrt(max(D, 1e-12)) * prob.x_of(alpha)
    return s, dict(N=N, D=D, sgn=sgn, t_recon=time.perf_counter() - t0)


def reconstruct_param_readout(prob, alpha):
    """Same formula, but ||A x|| and the sign are computed CLASSICALLY from alpha and A.  For one qubit the circuit parameter
    alpha already specifies the state, so this needs no measurement; it is reported separately to show how much of the
    reconstruction accuracy is due to measurement noise."""
    x = prob.x_of(alpha); Ax = prob.A @ x
    N = float(prob.b_tilde @ Ax); D = float(Ax @ Ax)
    return prob.sigma_b * (1.0 if N >= 0 else -1.0) * prob.rnorm / np.sqrt(D) * x


def accuracy(prob, s):
    """Metrics versus the classical solve of the SAME scaled system.  Unscaled quantities: dK, dphi_deg = 10*s[1]."""
    sc = prob.s_classical
    res = prob.A @ s - prob.r
    return dict(abs_residual=float(np.linalg.norm(res)), rel_residual=float(np.linalg.norm(res) / prob.rnorm),
                rel_solution_error=float(np.linalg.norm(s - sc) / np.linalg.norm(sc)),
                dK=float(s[0]), dphi_deg=float(10.0 * s[1]),
                dK_error=float(abs(s[0] - sc[0])), dphi_error_deg=float(10.0 * abs(s[1] - sc[1])))


# ----------------------------------------------------------------------------------------------------------------- checks
def complex_ansatz_check(prob, n_starts=20, seed=0):
    """Ry+Rz ansatz x = (cos(a/2), e^{i g} sin(a/2)); exact cost with complex amplitudes.  Confirms the minimiser is real
    (g -> 0 or pi) and equals the real-ansatz solution.  Returns max |cost| at optimum and max dist of |sin g| from 0."""
    rng = np.random.default_rng(seed); A, b = prob.A.astype(complex), prob.b_tilde.astype(complex)
    def cost(p):
        a, g = p
        x = np.array([np.cos(a / 2), np.exp(1j * g) * np.sin(a / 2)])
        Ax = A @ x
        return 1.0 - abs(np.vdot(b, Ax)) ** 2 / float(np.vdot(Ax, Ax).real)
    rows = []
    for _ in range(n_starts):
        p0 = [rng.uniform(-np.pi, np.pi), rng.uniform(-np.pi, np.pi)]
        r = minimize(cost, p0, method="Nelder-Mead", options=dict(xatol=1e-10, fatol=1e-15, maxiter=2000))
        rows.append((r.fun, abs(np.sin(r.x[1])), r.x[0]))
    rows = np.array(rows)
    return dict(max_cost=float(rows[:, 0].max()), max_abs_sin_gamma=float(rows[:, 1].max()), n_starts=n_starts)


# ----------------------------------------------------------------------------------------------------------------- diagnostic
def direct_estimator_solve(prob, ev):
    """DIAGNOSTIC ONLY -- NOT a variational algorithm.  For a real one-qubit ansatz the numerator is N(alpha) = w . x(alpha) with
    w = A^T b~ = (N(0), N(pi)), because x(0) = (1,0) and x(pi) = (0,1).  Measuring N at alpha = 0 and pi with the SAME Hadamard-test
    circuits gives w; the cost minimiser is x* ~ (A^T A)^{-1} w and the physical update is
        s = sigma_b * ||r|| * G^{-1} w / (w^T G^{-1} w),    G = A^T A (known classical Pauli coefficients g0, g1, g2).
    It shows the noise floor of the measurements themselves (error ~ 1/sqrt(shots)) as opposed to the floor created by minimising a
    noisy cost with a derivative-free optimiser."""
    u, _ = ev.combine(ev.terms(0.0)); v, _ = ev.combine(ev.terms(np.pi))
    w = np.array([u, v])
    G = np.array([[prob.g0 + prob.g2, prob.g1], [prob.g1, prob.g0 - prob.g2]])
    y = np.linalg.solve(G, w)
    return prob.sigma_b * prob.rnorm * y / float(w @ y)

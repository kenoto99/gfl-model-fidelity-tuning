"""Solver factories for the adaptation loop (Phase E/F).  The classical solver lives in adaptive.py."""
import time
import numpy as np
from vqls_solver import *


def make_vqls_solver(mode="exact", shots=None, optimizer="COBYLA", seed=0):
    """VQLS solver callable for adapt_solver.  mode in {'exact','shots','binom'}.  Each call: fresh random start alpha0 ~ U(-pi, pi),
    fresh evaluator RNG stream, optimise, measurement-based reconstruction (same evaluator, same shot count)."""
    rng = np.random.default_rng(seed)

    def solver(Ms, r):
        t0 = time.perf_counter()
        p = VQLSProblem(Ms, r)
        ev = CostEvaluator(p, mode, shots=shots, seed=int(rng.integers(0, 2 ** 31 - 1)))
        o = run_optimizer(ev, optimizer, float(rng.uniform(-np.pi, np.pi)))
        n_opt = ev.n_circuits
        s, ri = reconstruct(p, o["alpha"], ev)
        return s, dict(kind="vqls", mode=mode, shots=shots or 0, optimizer=optimizer, t_solve=time.perf_counter() - t0, nfev=o["nfev"],
                       n_circuits=ev.n_circuits, opt_success=bool(o["success"]), cost_reported=o["cost_reported"], alpha=o["alpha"],
                       t_opt=o["t_opt"], t_circuit=ev.t_circuit, t_recon=ri["t_recon"], t_build=ev.t_build)
    return solver

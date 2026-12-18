"""
Phase M optimisation layer.  The objective, training set (25 cases), constraints (limits inactive, SSDC effort <= 0.5 at all 25 cases,
Class-P30A requirements) and penalties are those of Stage 4 / Phase L: K4_2_optimize.evaluate is used UNCHANGED; only the model it builds
is swapped to M_model.CutM (identical to CutK4 when the new PLL options are absent; checked in M0_baseline.py).
New in Phase M:
  * architectures SF_PLEAD (ALL + PLL loop-filter lead) and SF_PLUS (ALL + lead + notch on v_q)        [M3 strong SSDC-free baselines]
  * bound sets BASE (Stage-4/L bounds + bounds of the new variables) and EXP (physically justified expansion, M2)
  * checkpointed DE (rand/1/bin, F 0.7, CR 0.9, pop 24, LHS start: the Stage-4 algorithm) and checkpointed CMA-ES (second optimiser)
  * Nelder-Mead cross-start local search from the competing architecture's best design
  * validation set (24 conditions, disjoint from training and hold-out) and hold-out evaluation (192 conditions, S3 set)
Every objective evaluation is counted (failed and constraint-violating included); wall time is recorded per run.
"""
import os, sys, json, time, pickle
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
import K4_2_optimize as O4
from M_model import CutM
from K3_model import metrics, exact_eval
import K_s3_validate as V3

RESM = os.path.join(_HERE, "..", "results", "M") + os.sep
POP, F_DE, CR_DE = 24, 0.7, 0.9

BASE = dict(O4.BOUNDS); BASE.update(phiP=(0.0, 60.0), fP=(2.0, 60.0), fN=(2.0, 40.0), zN=(0.02, 1.0))
EXP = dict(fc_cl=(100, 500), fz_cl=(1, 60), fn_pll=(2, 50), z_pll=(0.5, 4.0), g=(0.0, 1.2), pf=(5, 1000), Rv=(0.0, 0.5), Tp_us=(50, 1000),
           K=(0.0, 6.0), phi=(-75, 75), fll=(5, 80), K0=(0.0, 6.0), K1=(-6.0, 6.0), phiP=(0.0, 75.0), fP=(1.0, 80.0), fN=(1.0, 60.0), zN=(0.02, 1.0))
BOUNDSETS = {"BASE": BASE, "EXP": EXP}
LOGV = {"pf", "fP", "fN"}
INNER = O4.INNER
ARCH = {
    "SF_ALL": dict(vars=INNER + ["pf", "Rv", "Tp_us"], fixed=dict(pred=True)),                                  # = Stage-4 ALL_SSDCfree
    "SSDC_F": dict(vars=INNER + ["pf", "Rv", "Tp_us", "K", "phi", "fll"], fixed=dict(pred=True), effort=True),  # = Stage-4 F_ALL+SSDC
    "SF_PLEAD": dict(vars=INNER + ["pf", "Rv", "Tp_us", "phiP", "fP"], fixed=dict(pred=True)),                   # M3: PLL-internal damping
    "SF_PLUS": dict(vars=INNER + ["pf", "Rv", "Tp_us", "phiP", "fP", "fN", "zN"], fixed=dict(pred=True)),       # M3: lead + notch
}


def params_to_kw(p, scr=None):
    kw = O4._params_to_kw_orig(p, scr)
    if "phiP" in p: kw["plead"] = (float(p["phiP"]), float(p["fP"]))
    if "fN" in p: kw["notch"] = (float(p["fN"]), float(p["zN"]))
    return kw


def build(p, scr, d_us, over=None):
    kw = params_to_kw(p, scr); kw.update(over or {}); return CutM(scr, Tdi=d_us * 1e-6, **kw)


# route Stage-4 evaluate() through CutM (evaluate/classP_metrics look up the module-level name `build`)
if not hasattr(O4, "_params_to_kw_orig"): O4._params_to_kw_orig = O4.params_to_kw
O4.build = build


def evaluate(p, cls, n=5, full=False):
    A = ARCH[p["_arch"]] if "_arch" in p else None
    return O4.evaluate({k: v for k, v in p.items() if k != "_arch"}, (A or {}).get("effort", False), O4.CLASSES[cls].get("bmin"), n=n, full=full, idbw=O4.CLASSES[cls].get("idbw"))


def codec(arch, bset):
    A = ARCH[arch]; V = A["vars"]; Bd = BOUNDSETS[bset]
    lo = np.array([Bd[v][0] for v in V], float); hi = np.array([Bd[v][1] for v in V], float); logv = np.array([v in LOGV for v in V])
    llo = np.log(np.where(logv, lo, 1.0)); lhi = np.log(np.where(logv, hi, 1.0))
    def decode(z):
        z = np.clip(np.asarray(z, float), 0, 1); x = np.where(logv, np.exp(llo + z * (lhi - llo)), lo + z * (hi - lo))
        p = dict(zip(V, map(float, x))); p.update(A.get("fixed", {})); return p
    def encode(p):
        x = np.array([p[v] for v in V], float)
        with np.errstate(divide="ignore", invalid="ignore"): z = np.where(logv, (np.log(np.maximum(x, 1e-12)) - llo) / (lhi - llo), (x - lo) / (hi - lo))
        return np.clip(z, 0, 1)
    return V, decode, encode


def obj(arch, cls, p):
    f, info = O4.evaluate(p, ARCH[arch].get("effort", False), O4.CLASSES[cls].get("bmin"), idbw=O4.CLASSES[cls].get("idbw"))
    return float(f), info


def _ckpt(path, state):
    tmp = path + ".tmp"
    with open(tmp, "wb") as fh: pickle.dump(state, fh)
    os.replace(tmp, path)


def de_run(arch, cls, seed, budget, bset, tag, ckpt_every=500):
    """Stage-4 DE (rand/1/bin, F 0.7, CR 0.9, pop 24, LHS start) with checkpoint/resume. Returns the run record."""
    os.makedirs(RESM + "ckpt", exist_ok=True); ck = RESM + f"ckpt/{tag}_{arch}_{cls}_DE_s{seed}.pkl"
    V, decode, encode = codec(arch, bset); n = len(V)
    if os.path.exists(ck):
        with open(ck, "rb") as fh: S = pickle.load(fh)
        rng = np.random.default_rng(); rng.bit_generator.state = S["rng"]
    else:
        rng = np.random.default_rng(seed)
        P = (rng.permuted(np.tile(np.arange(POP), (n, 1)), axis=1).T + rng.random((POP, n))) / POP
        S = dict(P=P, fit=np.full(POP, np.nan), i_init=0, nev=0, best=(-np.inf, None, None), trace=[], nfail=0, ninf=0, wall=0.0, i_gen=0, ptraj=[])
    t0 = time.time(); last_ck = S["nev"]
    def save():
        S["rng"] = rng.bit_generator.state; S["wall"] += time.time() - t0_[0]; t0_[0] = time.time(); _ckpt(ck, S)
    t0_ = [t0]
    def ev(z):
        p = decode(z); f, info = obj(arch, cls, p); S["nev"] += 1; S["nfail"] += bool(info.get("failed", False)); S["ninf"] += info.get("violation", 0) > 0
        if f > S["best"][0]: S["best"] = (f, p, info)
        S["trace"].append((S["nev"], S["best"][0], f, float(info.get("violation", np.nan) if not info.get("failed") else np.nan)))
        return f
    while S["i_init"] < POP:
        S["fit"][S["i_init"]] = ev(S["P"][S["i_init"]]); S["i_init"] += 1
        if S["nev"] - last_ck >= ckpt_every: save(); last_ck = S["nev"]
    while S["nev"] < budget:
        i = S["i_gen"] % POP
        a, b, c = rng.choice([j for j in range(POP) if j != i], 3, replace=False)
        mut = np.clip(S["P"][a] + F_DE * (S["P"][b] - S["P"][c]), 0, 1); cross = rng.random(n) < CR_DE; cross[rng.integers(n)] = True
        trial = np.where(cross, mut, S["P"][i]); f = ev(trial)
        if f >= S["fit"][i]: S["P"][i], S["fit"][i] = trial, f
        S["i_gen"] += 1
        if S["i_gen"] % POP == 0: S["ptraj"].append((S["nev"], encode(S["best"][1]).tolist()))
        if S["nev"] - last_ck >= ckpt_every: save(); last_ck = S["nev"]
    save()
    return finish(arch, cls, seed, budget, bset, tag, "DE", S)


def cma_run(arch, cls, seed, budget, bset, tag, ckpt_every=500):
    """CMA-ES (pycma 4.x) on the unit cube with repair at the bounds; sigma0 0.25, default population; checkpoint/resume."""
    import cma
    os.makedirs(RESM + "ckpt", exist_ok=True); ck = RESM + f"ckpt/{tag}_{arch}_{cls}_CMA_s{seed}.pkl"
    V, decode, encode = codec(arch, bset); n = len(V)
    if os.path.exists(ck):
        with open(ck, "rb") as fh: S = pickle.load(fh)
    else:
        rng = np.random.default_rng(seed)
        es = cma.CMAEvolutionStrategy(rng.random(n).tolist(), 0.25, dict(bounds=[0, 1], seed=int(seed), verbose=-9, maxfevals=10 ** 9, tolfun=0, tolx=0, tolfunhist=0, tolstagnation=10 ** 9))
        S = dict(es=es, nev=0, best=(-np.inf, None, None), trace=[], nfail=0, ninf=0, wall=0.0, restarts=0, ptraj=[])
    t0 = time.time(); last_ck = S["nev"]
    while S["nev"] < budget:
        es = S["es"]; X = es.ask(); F = []
        for z in X:
            if S["nev"] >= budget: F.append(1e9); continue
            p = decode(z); f, info = obj(arch, cls, p); S["nev"] += 1; S["nfail"] += bool(info.get("failed", False)); S["ninf"] += info.get("violation", 0) > 0
            if f > S["best"][0]: S["best"] = (f, p, info)
            S["trace"].append((S["nev"], S["best"][0], f, float(info.get("violation", np.nan) if not info.get("failed") else np.nan))); F.append(-f)
        es.tell(X, F); S["ptraj"].append((S["nev"], encode(S["best"][1]).tolist()))
        if es.sigma < 1e-4 and S["nev"] < budget:          # converged early: IPOP-style restart (same seed stream), counted in the same budget
            S["restarts"] += 1; S["es"] = cma.CMAEvolutionStrategy(np.random.default_rng(seed * 1000 + S["restarts"]).random(n).tolist(), 0.25,
                                                                   dict(bounds=[0, 1], seed=int(seed * 1000 + S["restarts"]), verbose=-9, popsize=int(es.popsize * 2), tolfun=0, tolx=0, tolfunhist=0, tolstagnation=10 ** 9))
        if S["nev"] - last_ck >= ckpt_every: S["wall"] += time.time() - t0; t0 = time.time(); _ckpt(ck, S); last_ck = S["nev"]
    S["wall"] += time.time() - t0; _ckpt(ck, S)
    return finish(arch, cls, seed, budget, bset, tag, "CMA", S)


def nm_cross(arch, cls, start_p, budget, bset, tag, label):
    """Nelder-Mead (adaptive) on the unit cube from a given design (cross-start from the competing architecture's best)."""
    from scipy.optimize import minimize
    V, decode, encode = codec(arch, bset); S = dict(nev=0, best=(-np.inf, None, None), trace=[], nfail=0, ninf=0, wall=0.0, ptraj=[])
    t0 = time.time()
    def fobj(z):
        pen = float(np.sum(np.maximum(0, -z) + np.maximum(0, z - 1))); p = decode(z); f, info = obj(arch, cls, p); f -= pen; S["nev"] += 1
        S["nfail"] += bool(info.get("failed", False)); S["ninf"] += info.get("violation", 0) > 0
        if f > S["best"][0]: S["best"] = (f, p, info)
        S["trace"].append((S["nev"], S["best"][0], f, float(info.get("violation", np.nan) if not info.get("failed") else np.nan))); return -f
    z0 = encode({**{v: start_p.get(v, (BOUNDSETS[bset][v][0] if v not in ("zN",) else 1.0)) for v in V}})
    f0 = -fobj(z0)
    minimize(fobj, z0, method="Nelder-Mead", options=dict(maxfev=budget - 1, xatol=1e-5, fatol=1e-6, adaptive=True))
    S["wall"] = time.time() - t0
    r = finish(arch, cls, 0, budget, bset, tag, "NM:" + label, S); r["start_obj"] = f0; return r


def finish(arch, cls, seed, budget, bset, tag, opt, S):
    f, p, info = S["best"]
    if p is None: return dict(tag=tag, arch=arch, cls=cls, seed=seed, opt=opt, bset=bset, failed=True)
    fb, ib = O4.evaluate(p, ARCH[arch].get("effort", False), O4.CLASSES[cls].get("bmin"), full=True, idbw=O4.CLASSES[cls].get("idbw"))
    tr = np.array([t[:2] for t in S["trace"]]); B = S["nev"]
    def best_at(m): return float(tr[min(len(tr), int(m)) - 1, 1]) if len(tr) else np.nan
    Bd = BOUNDSETS[bset]; V = ARCH[arch]["vars"]
    at_bound = [v for v in V if (abs(p[v] - Bd[v][0]) <= 1e-3 * (Bd[v][1] - Bd[v][0])) or (abs(p[v] - Bd[v][1]) <= 1e-3 * (Bd[v][1] - Bd[v][0]))]
    return dict(tag=tag, arch=arch, cls=cls, seed=int(seed), opt=opt, bset=bset, budget=int(budget), n_eval=int(B), best_obj=float(f), best=p,
                info={k: (float(v) if isinstance(v, (int, float, np.floating)) else v) for k, v in ib.items()}, n_failed=int(S["nfail"]), n_infeasible=int(S["ninf"]),
                feasible_frac=float(1 - S["ninf"] / max(1, B)), wall_s=float(S["wall"]),
                best_at_50pct=best_at(0.5 * B), best_at_75pct=best_at(0.75 * B), gain_last_25pct=float(f - best_at(0.75 * B)), plateaued=bool(f - best_at(0.75 * B) < 0.01),
                best_at_1000=best_at(1000), best_at_2000=best_at(2000), at_bound=at_bound,
                trace=[list(map(float, t)) for t in S["trace"][::10]] + [list(map(float, S["trace"][-1]))], ptraj=S.get("ptraj", [])[::5])


# ---------------------------------------------------------------- validation and hold-out
def validation_cases():
    C = []
    for s in (1.4, 2.2, 3.5):
        for d in (150, 550):
            for over in ({}, dict(m_cl=0.9, m_pll=1.1), dict(xr=12.0), dict(I_op=0.8)): C.append(("VAL", s, d, over))
    return C


def lin_eval(p, cases):
    zs, n_st, n_val, lim = [], 0, 0, 0
    for g, s, d, over in cases:
        over = dict(over); kw_extra = {}
        try:
            kw = params_to_kw(p, s)
            if "Tp_err" in over:
                e = over.pop("Tp_err"); kw["Tp"] = kw["Tp"] * (1 + e) if kw["pred"] else None
            kw.update(over); c = CutM(s, Tdi=d * 1e-6, **kw); c.linearise(); m, z = metrics(np.linalg.eigvals(c.pade_cl(5, 5)[0]))
            zs.append(z); n_val += 1; n_st += m < 0; lim += not c.limits["inactive"]
        except Exception:
            pass
    return dict(min_zeta=float(min(zs)) if zs else np.nan, p10_zeta=float(np.percentile(zs, 10)) if zs else np.nan, n_stable=int(n_st), n_valid=int(n_val), n_cases=len(cases), n_limits_active=int(lim))


def holdout(p):
    return lin_eval(p, V3.holdout_cases())


def validation(p):
    return lin_eval(p, validation_cases())

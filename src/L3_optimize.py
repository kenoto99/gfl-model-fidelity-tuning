"""Phase L — L3: optimisation convergence and fairness.  Problem definition = Stage 4 (K4_2_optimize: evaluate, de_run, ARCH, CLASSES,
BOUNDS, LOGV, POP) unchanged.  Protocol: results/L/L3_protocol.json (declared before this script was run).
  part de   : DE 2000 evals x 5 seeds (R, P30A: all 8 archs; P30: ALL/E/F/G)              -> L3_de_runs.json, L3_de_trace.csv
  part nm   : Nelder-Mead polish of the 5 DE winners + 3 random starts, 250 evals each       -> L3_nm_runs.json
  part check: Pade-order / exact-delay sensitivity, objective noise, independent re-verification of the winners -> L3_winner_checks.csv
Usage: python3 -I src/L3_optimize.py de|nm|check
"""
import os, sys, json, csv, time
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from multiprocessing import Pool
import K4_2_optimize as O4
from K4_2_optimize import evaluate, de_run, ARCH, CLASSES, BOUNDS, LOGV, POP

RESL = os.path.join(_HERE, "..", "results", "L") + os.sep
PROT = json.load(open(RESL + "L3_protocol.json"))
BUDGET = PROT["optimiser_1"]["budget_evals"]; SEEDS = PROT["optimiser_1"]["seeds"]; NM_BUDGET = PROT["optimiser_2"]["budget_evals_per_start"]
JOBS = [(a, c) for c in ("R", "P30A") for a in PROT["architectures"]]


def wcsv(fn, rows):
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(RESL + fn, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)


def codec(name):
    A = ARCH[name]; V = A["vars"]; lo = np.array([BOUNDS[v][0] for v in V], float); hi = np.array([BOUNDS[v][1] for v in V], float); logv = np.array([v in LOGV for v in V])
    def decode(z):
        z = np.clip(z, 0, 1); x = lo + z * (hi - lo)
        if logv.any(): x = np.where(logv, np.exp(np.log(np.where(logv, lo, 1.0)) + z * (np.log(np.where(logv, hi, 1.0)) - np.log(np.where(logv, lo, 1.0)))), x)
        p = dict(zip(V, x)); p.update(A.get("fixed", {})); return p
    def encode(p):
        x = np.array([p[v] for v in V], float)
        z = np.where(logv, (np.log(np.maximum(x, 1e-12)) - np.log(np.where(logv, lo, 1.0))) / (np.log(np.where(logv, hi, 1.0)) - np.log(np.where(logv, lo, 1.0))), (x - lo) / (hi - lo)); return np.clip(z, 0, 1)
    return V, decode, encode


def part_de():
    jobs = [(a, c, s, BUDGET) for a, c in JOBS for s in SEEDS]
    jobs.sort(key=lambda j: -(3 if ARCH[j[0]].get("effort") else 1))
    t0 = time.time()
    with Pool(2) as pool: res = pool.map(de_run, jobs, chunksize=1)
    json.dump(res, open(RESL + "L3_de_runs.json", "w"), indent=1, default=float)
    with open(RESL + "L3_de_trace.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["arch", "cls", "seed", "budget", "n_eval", "best_obj"])
        for r in res:
            for n_, b_ in r["trace"]: w.writerow([r["arch"], r["cls"], r["seed"], r["budget"], n_, b_])
    print("DE wall", time.time() - t0)


def nm_task(args):
    name, cls, tag, z0, budget = args; A = ARCH[name]; V, decode, encode = codec(name); bmin = CLASSES[cls].get("bmin"); idbw = CLASSES[cls].get("idbw")
    from scipy.optimize import minimize
    cnt = [0]; best = [(-np.inf, None, None)]; trace = []
    def fobj(z):
        cnt[0] += 1; pen = float(np.sum(np.maximum(0, -z) + np.maximum(0, z - 1)))
        f, info = evaluate(decode(z), A.get("effort", False), bmin, idbw=idbw); f -= pen
        if f > best[0][0]: best[0] = (f, decode(z), info)
        trace.append((cnt[0], best[0][0])); return -f
    t0 = time.time(); f_start = -fobj(np.asarray(z0, float))
    try:
        minimize(fobj, np.asarray(z0, float), method="Nelder-Mead", options=dict(maxfev=budget, xatol=1e-4, fatol=1e-5, adaptive=True, initial_simplex=None))
    except Exception as e:
        print("NM error", name, cls, tag, e, flush=True)
    f, p, info = best[0]
    if p is None: return dict(arch=name, cls=cls, start=tag, failed=True)
    fb, ib = evaluate(p, A.get("effort", False), bmin, full=True, idbw=idbw)
    print(f"NM {name:18s} {cls:4s} {tag:8s} best {f:.4f} J {ib['J']:.4f} viol {ib['violation']:.3f} n {cnt[0]} {time.time()-t0:.0f}s", flush=True)
    return dict(arch=name, cls=cls, start=tag, start_obj=float(f_start), best_obj=float(f), best={k: float(v) if not isinstance(v, bool) else v for k, v in p.items()},
                info=ib, n_eval=cnt[0], wall_s=time.time() - t0, trace=trace[::5] + [trace[-1]])


def part_nm():
    de = json.load(open(RESL + "L3_de_runs.json")); jobs = []
    for a, c in JOBS:
        V, decode, encode = codec(a)
        for r in [r for r in de if r["arch"] == a and r["cls"] == c]: jobs.append((a, c, f"de_s{r['seed']}", encode(r["best"]).tolist(), NM_BUDGET))
        for s in (101, 102, 103): rng = np.random.default_rng(s); jobs.append((a, c, f"rand{s}", rng.random(len(V)).tolist(), NM_BUDGET))
    jobs.sort(key=lambda j: -(3 if ARCH[j[0]].get("effort") else 1)); t0 = time.time()
    with Pool(2) as pool: res = pool.map(nm_task, jobs, chunksize=1)
    json.dump(res, open(RESL + "L3_nm_runs.json", "w"), indent=1, default=float); print("NM wall", time.time() - t0)


def winners():
    """best run per (arch, cls) from DE and from NM, plus the Stage-4 winners for reference."""
    de = json.load(open(RESL + "L3_de_runs.json")); nm = json.load(open(RESL + "L3_nm_runs.json")); W = {}
    for a, c in JOBS:
        rd = max([r for r in de if r["arch"] == a and r["cls"] == c], key=lambda r: r["best_obj"]); W[f"{a}|{c}|DE"] = rd
        rn = [r for r in nm if r["arch"] == a and r["cls"] == c and not r.get("failed")]
        if rn: W[f"{a}|{c}|NM"] = max(rn, key=lambda r: r["best_obj"])
    return W


def check_task(args):
    key, p, cls = args; name = key.split("|")[0]; A = ARCH[name]; bmin = CLASSES[cls].get("bmin"); idbw = CLASSES[cls].get("idbw")
    import K4_6_numerics as Q6, K4_3_validate as K3v, K_sim4
    from K3_model import exact_eval
    rec = dict(key=key, arch=name, cls=cls); t0 = time.time()
    # (a) Pade-order sensitivity of the objective
    for n in (3, 5, 7, 9):
        f, info = evaluate(p, A.get("effort", False), bmin, n=n, idbw=idbw); rec[f"obj_n{n}"] = f; rec[f"J_n{n}"] = info.get("J")
    # (b) exact-delay minimum damping over the 25 training cases (branch / argument-principle root finder of K4.6)
    try:
        zmin = np.inf
        for s, d, over in O4.CASES:
            c = O4.build(p, s, d, over); c.linearise()
            mre, ze, nrhp, r = exact_eval(c, 9); zmin = min(zmin, ze)
        rec["J_exact"] = float(zmin)
    except Exception as e:
        rec["J_exact"] = np.nan; rec["J_exact_err"] = str(e)[:80]
    # (c) objective noise: 20 random points within +-1 % of the winner
    rng = np.random.default_rng(7); V = ARCH[name]["vars"]; js = []
    for _ in range(20):
        q = dict(p)
        for v in V: q[v] = float(np.clip(p[v] * (1 + 0.01 * rng.uniform(-1, 1)), BOUNDS[v][0], BOUNDS[v][1]))
        js.append(evaluate(q, A.get("effort", False), bmin, idbw=idbw)[0])
    rec["noise_std"] = float(np.std(js)); rec["noise_range"] = float(np.ptp(js)); rec["noise_mean_minus_obj"] = float(np.mean(js) - rec["obj_n5"])
    # (d) independent constraint re-verification
    f, info = evaluate(p, A.get("effort", False), bmin, full=True, idbw=idbw)
    rec["viol_declared"] = info.get("violation"); rec["u_gain"] = info.get("u_gain"); rec["n_stable_of_25"] = info.get("n_stable")
    ok = True
    for s, d, o in O4.CASES:
        c = O4.build(p, s, d, o); c.linearise(); ok = ok and bool(c.limits["inactive"])
    rec["limits_inactive_all25"] = ok
    if bmin is not None:
        for k in ("pll_bw_meas_Hz", "pll_peak", "iq_rise_REF_ms", "iq_settle5_REF_ms", "iq_rise_WEAK_ms", "iq_settle5_WEAK_ms", "id_bw_REF_Hz", "id_bw_WEAK_Hz"): rec[k] = info.get(k)
        # nonlinear time-domain i_q* step (0.1 pu) at REF and WEAK with the full K_sim4 model (limits on)
        runs = []
        for s, d in (O4.REF, O4.WEAK):
            kw = O4.params_to_kw(p, s); runs.append(dict(kw, scr=s, Tdi=d * 1e-6, Td=1e-3, qref=(0.2, 0.1)))
        o = K_sim4.simulate(runs, 0.5, limits=True)
        for j, tag in enumerate(("REF", "WEAK")):
            t = o["t"]; y = o["iqc"][:, j]; y0 = np.nanmean(y[(t > 0.15) & (t < 0.2)]); yf = np.nanmean(y[t > 0.45]); dy = yf - y0
            if abs(dy) > 1e-6:
                yn = (y - y0) / dy; aft = t >= 0.2
                try:
                    t10 = t[aft][np.argmax(yn[aft] >= 0.1)]; t90 = t[aft][np.argmax(yn[aft] >= 0.9)]; rec[f"td_iq_rise_{tag}_ms"] = float((t90 - t10) * 1e3)
                    out = np.where(aft & (np.abs(yn - 1) > 0.05))[0]; rec[f"td_iq_settle5_{tag}_ms"] = float((t[out[-1]] - 0.2) * 1e3) if len(out) else 0.0
                except Exception: rec[f"td_iq_rise_{tag}_ms"] = np.nan; rec[f"td_iq_settle5_{tag}_ms"] = np.nan
            else: rec[f"td_iq_rise_{tag}_ms"] = np.nan; rec[f"td_iq_settle5_{tag}_ms"] = np.nan
        rec["reverified_classP"] = bool(all(np.isfinite(rec.get(f"td_iq_rise_{t}_ms", np.nan)) and rec[f"td_iq_rise_{t}_ms"] <= O4.P_RISE_MS and rec[f"td_iq_settle5_{t}_ms"] <= O4.P_SETTLE_MS for t in ("REF", "WEAK"))
                                        and info.get("pll_bw_meas_Hz", 0) >= bmin and info.get("pll_peak", 9) <= O4.P_PEAK
                                        and (idbw is None or all(info.get(f"id_bw_{t}_Hz", 0) >= idbw for t in ("REF", "WEAK"))))
    rec["reverified_feasible"] = bool(rec["limits_inactive_all25"] and (rec["u_gain"] is None or rec["u_gain"] <= O4.U_MAX + 1e-9) and rec.get("n_stable_of_25") == 25 and rec.get("reverified_classP", True))
    rec["wall_s"] = time.time() - t0; print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in rec.items()}, flush=True); return rec


def part_check():
    W = winners(); jobs = [(k, r["best"], k.split("|")[1]) for k, r in W.items()]
    with Pool(2) as pool: rows = pool.map(check_task, jobs, chunksize=1)
    wcsv("L3_winner_checks.csv", rows)


if __name__ == "__main__":
    t0 = time.time(); {"de": part_de, "nm": part_nm, "check": part_check}[sys.argv[1]](); print("wall", time.time() - t0)

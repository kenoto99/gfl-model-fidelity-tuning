"""
Stage 4 — K4.6: exact-delay and numerical QA for the K4.2 best designs and the comparators.
Parts (python3 -I src/K4_6_numerics.py <part>):
  pade   : Pade 3/5/7/9 closed-loop zeta_min vs exact-delay Newton roots at 12 cases per design (SCR {1.25, 2.0, 3.0} x delay {100, 300, 450,
           600} us); argument-principle root counts on two contours (Re s > 0 and Re s > -100 1/s, |s - sigma| < 2 pi 1500) compared with the
           number of exact roots found from the Pade-9 seeds (completeness of the root set); Pade-only eigenvalues without an exact partner
           (approximation artefacts) are listed with their frequency and damping.  -> K4_6_pade_exact.csv, K4_6_artefacts.csv
  jac    : independent Jacobian check: central differences with h = 1e-5, 1e-6, 1e-7 (the model's default), 1e-8 and Richardson extrapolation;
           the eigenvalue of the least-damped mode under each; plus a linear-vs-nonlinear small-signal consistency test (i_d* steps of
           0.002, 0.02 and 0.1 pu: max |P_nonlinear - P_linear| / step).  -> K4_6_jacobian.csv, K4_6_smallsignal.csv
  branch : eigenvalue-branch tracking of the least-damped in-band root along the inner delay 0 -> 600 us (Pade-9, Hungarian matching,
           exact Newton confirmation every 100 us), reporting family switches and the physical/approximation nature of the critical root.
           -> K4_6_branches.json
  disc   : DISCRETE-TIME CROSS-VALIDATION (model form): sampled-data controller + ZOH (K_sim4d, Ts = 100 / 200 / 400 us, average delay
           1.5 Ts) vs continuous controller + pure delay (K_sim4, Tdi = 150 / 300 / 600 us): 10 % sag and 10 deg phase jump at SCR 1.25
           and 3.0; peak dP, IAE, and the dominant post-event mode (frequency, damping) identified by the matrix-pencil method from P(t) in
           both models.  Labelled cross-validation, NOT an independent benchmark.  -> K4_6_discrete_xval.csv
"""
import os, sys, json, csv, time
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
from scipy.optimize import linear_sum_assignment
from multiprocessing import Pool
import K4_2_optimize as O4
import K4_3_validate as K3v
from K4_model import CutK4, lin_step
from K3_model import metrics, exact_eval
import K_s3_validate as V3
import K_sim4, K_sim4d

RESK = O4.RESK
QA_SET = ["ALL_SSDCfree|R", "F_ALL+SSDC|R", "G_ALL+schedSSDC|R", "ALL_SSDCfree|P30", "F_ALL+SSDC|P30", "G_ALL+schedSSDC|P30", "ALL_SSDCfree|P30A", "F_ALL+SSDC|P30A",
          "C_W_F5_g+all", "C_W_S3_all+SSDC_sat", "C_W_F5P_g+all_perf", "C_W_S3P_all+SSDC_sat_perf", "C_B4_Rff_g0.75+SSDC"]
CASES = [(s, d) for s in (1.25, 2.0, 3.0) for d in (100, 300, 450, 600)]


def qa_designs():
    B, _ = K3v.best_designs(); return {k: B[k] for k in QA_SET if k in B}


def pade_task(args):
    name, p = args; rows = []; arts = []
    for s, d in CASES:
        c = K3v.mk(p, s, d); c.linearise(); rec = dict(design=name, SCR=s, delay_us=d)
        for n in (3, 5, 7, 9):
            lam = np.linalg.eigvals(c.pade_cl(n, n)[0]); m, z = metrics(lam); rec[f"zeta_pade{n}"] = z; rec[f"maxre_pade{n}"] = m
        mre, ze, nrhp, r = exact_eval(c, 9); rec.update(zeta_exact=ze, maxre_exact=mre, n_exact_roots_found=len(r))
        for n in (3, 5, 7, 9): rec[f"err_zeta_pade{n}"] = abs(rec[f"zeta_pade{n}"] - ze)
        for sig in (0.0, -100.0):
            try:
                cnt, frac, npts = c.rhp_count(R=2 * np.pi * 1500, sigma=sig)
                found = int(np.sum((r.real > sig) & (np.abs(r - sig) < 2 * np.pi * 1500)))
                rec[f"AP_count_sigma{int(sig)}"] = cnt; rec[f"found_sigma{int(sig)}"] = found; rec[f"AP_consistent_sigma{int(sig)}"] = (cnt == found); rec[f"AP_frac_sigma{int(sig)}"] = frac
            except Exception as e: rec[f"AP_count_sigma{int(sig)}"] = None; rec[f"AP_consistent_sigma{int(sig)}"] = None
        # artefacts: Pade-9 eigenvalues (upper half plane) with no exact root within 1 % of |lambda|
        lam9 = np.linalg.eigvals(c.pade_cl(9, 9)[0]); lam9 = lam9[lam9.imag > 1e-6]
        for l in lam9:
            if len(r) and np.min(np.abs(r - l)) < 1e-2 * max(1.0, abs(l)): continue
            arts.append(dict(design=name, SCR=s, delay_us=d, re=float(l.real), f_Hz=float(l.imag / 2 / np.pi), zeta=float(-l.real / abs(l)), in_band=bool(abs(l) < 2 * np.pi * 400)))
        rows.append(rec)
    print(name, "max err pade5 %.1e" % max(r_["err_zeta_pade5"] for r_ in rows), "AP ok", all(r_.get("AP_consistent_sigma0") for r_ in rows), all(r_.get("AP_consistent_sigma-100") for r_ in rows), flush=True)
    return rows, arts


def part_pade():
    D = qa_designs()
    with Pool(2) as pool: res = pool.map(pade_task, list(D.items()), chunksize=1)
    V3.wcsv("K4_6_pade_exact.csv", [r for rr, _ in res for r in rr]); V3.wcsv("K4_6_artefacts.csv", [a for _, aa in res for a in aa])


def part_jac():
    D = qa_designs(); rows = []; ss = []
    for name, p in D.items():
        for s, d in ((1.25, 300), (3.0, 300)):
            lam_ref = None
            for h in (1e-5, 1e-6, 1e-7, 1e-8):
                c = K3v.mk(p, s, d); c.linearise(h=h); A = c.G[0]; lam = np.linalg.eigvals(c.pade_cl(9, 9)[0]); m, z = metrics(lam)
                osc = lam[(lam.imag > 1e-6) & (np.abs(lam) < 2 * np.pi * 400)]; crit = osc[np.argmin(-osc.real / np.abs(osc))] if len(osc) else lam[np.argmax(lam.real)]
                rows.append(dict(design=name, SCR=s, delay_us=d, h=h, zeta_min=z, crit_re=float(crit.real), crit_f_Hz=float(crit.imag / 2 / np.pi), A_fro=float(np.linalg.norm(A))))
            # Richardson from h = 1e-6 and 2e-6 (central differences: error ~ h^2)
            c1 = K3v.mk(p, s, d); c1.linearise(h=2e-6); A1 = c1.G[0]; c2 = K3v.mk(p, s, d); c2.linearise(h=1e-6); A2 = c2.G[0]; AR = (4 * A2 - A1) / 3
            c7 = K3v.mk(p, s, d); c7.linearise(h=1e-7); A7 = c7.G[0]
            rows.append(dict(design=name, SCR=s, delay_us=d, h="richardson(1e-6,2e-6) vs 1e-7", zeta_min=None, crit_re=None, crit_f_Hz=None, A_fro=float(np.linalg.norm(A7)),
                             rel_diff_A=float(np.linalg.norm(AR - A7) / np.linalg.norm(A7))))
            # small-signal consistency: nonlinear K_sim4 vs linear step (Pade-5) for i_d* steps
            kw = O4.params_to_kw(p, s); base = dict(design=kw["design"], g=kw["g"], pf=kw["pf"], Rv=kw["Rv"], pred=kw["pred"], Tp=kw["Tp"], K=kw["K"], phi=kw["phi"], fll=kw["fll"], Tdi=d * 1e-6, Td=1e-3, scr=s)
            c = K3v.mk(p, s, d); c.linearise(); tl, yl = lin_step(c, "dref", "P", T=0.5)
            runs = [dict(base, dref=(0.1, a)) for a in (0.002, 0.02, 0.1)]; o = K_sim4.simulate(runs, 0.6, limits=True); t = o["t"]
            for j, a in enumerate((0.002, 0.02, 0.1)):
                P = o["P"][:, j]; P0 = np.nanmean(P[(t > 0.05) & (t < 0.1)]); dP = (P[t >= 0.1] - P0) / a; yi = np.interp(t[t >= 0.1] - 0.1, tl, yl)
                ss.append(dict(design=name, SCR=s, delay_us=d, step_pu=a, max_abs_err_per_unit_step=float(np.nanmax(np.abs(dP - yi))), final_lin=float(yl[-1]), final_nl=float(dP[-1])))
        print(name, "done", flush=True)
    V3.wcsv("K4_6_jacobian.csv", rows); V3.wcsv("K4_6_smallsignal.csv", ss)


def part_branch():
    D = qa_designs(); out = {}
    for name, p in D.items():
        for s in (1.25, 3.0):
            c = K3v.mk(p, s, 300); c.linearise(); Ts = np.arange(0, 601, 10); prev = None; fam = None; tracks = {}; least = []; switches = []; exact_ok = []
            for i, T in enumerate(Ts):
                c.Tdi = T * 1e-6; lam = np.linalg.eigvals(c.pade_cl(9, 9)[0]); lam = lam[lam.imag >= -1e-9]
                if prev is None: fam = np.arange(len(lam)); nxt = len(lam)
                else:
                    cost = np.abs(prev[:, None] - lam[None, :]); ri, ci = linear_sum_assignment(cost); newfam = -np.ones(len(lam), int); newfam[ci] = fam[ri]
                    for k in range(len(lam)):
                        if newfam[k] < 0: newfam[k] = nxt; nxt += 1
                    fam = newfam
                prev = lam
                ib = [(k, l) for k, l in enumerate(lam) if l.imag > 1e-6 and abs(l) < 2 * np.pi * 400]
                if not ib: continue
                k, l = min(ib, key=lambda kl: -kl[1].real / abs(kl[1])); z = -l.real / abs(l); f = l.imag / 2 / np.pi
                least.append(dict(T_us=int(T), family=int(fam[k]), f_Hz=float(f), zeta=float(z)))
                if len(least) > 1 and least[-1]["family"] != least[-2]["family"]: switches.append(dict(T_us=int(T), from_family=least[-2]["family"], to_family=least[-1]["family"], f_from=least[-2]["f_Hz"], f_to=float(f)))
                if T % 100 == 0:
                    sr, ok = c.newton(l); exact_ok.append(dict(T_us=int(T), pade9=[float(l.real), float(l.imag)], exact=[float(sr.real), float(sr.imag)], converged=bool(ok), diff=float(abs(sr - l))))
            out[f"{name}|{s}"] = dict(least_damped=least, switches=switches, exact_checks=exact_ok)
            print(name, s, "switches", [(w["T_us"], round(w["f_from"], 1), round(w["f_to"], 1)) for w in switches], "exact max diff %.1e" % max(e["diff"] for e in exact_ok), flush=True)
    json.dump(out, open(RESK + "K4_6_branches.json", "w"), indent=1)


def matrix_pencil(y, dt, M=6):
    """dominant mode (largest-amplitude oscillatory component) of a uniformly sampled signal by the matrix-pencil method (order M)."""
    y = y - y[-len(y) // 4:].mean(); N = len(y); L = N // 2
    Y = np.array([y[i:i + L + 1] for i in range(N - L)]); U, S, Vh = np.linalg.svd(Y, full_matrices=False); V = Vh[:M].conj().T
    V1, V2 = V[:-1], V[1:]; z = np.linalg.eigvals(np.linalg.pinv(V1) @ V2); lam = np.log(z) / dt
    Z = np.vander(z, N, increasing=True).T; a = np.linalg.lstsq(Z, y, rcond=None)[0]
    osc = [(abs(a[i]), lam[i]) for i in range(len(lam)) if lam[i].imag > 2 * np.pi * 0.5]
    if not osc: return dict(f_Hz=np.nan, zeta=np.nan, re=np.nan)
    amp, l = max(osc); return dict(f_Hz=float(l.imag / 2 / np.pi), zeta=float(-l.real / abs(l)), re=float(l.real))


DISC_SET = ["ALL_SSDCfree|R", "F_ALL+SSDC|R", "ALL_SSDCfree|P30A", "F_ALL+SSDC|P30A", "C_W_F5_g+all", "C_W_S3_all+SSDC_sat"]


def part_disc():
    D = {k: v for k, v in qa_designs().items() if k in DISC_SET}; rows = []
    tests = [("sag10", dict(sag=(0.2, 0.3, 0.10))), ("phase10", dict(phase_jump=(0.2, 10.0)))]; TSS = (100e-6, 200e-6, 400e-6)
    for name, p in D.items():
        runs, meta = [], []
        for s in (1.25, 3.0):
            kw = O4.params_to_kw(p, s)
            for tn, ev in tests:
                for Ts in TSS:
                    base = dict(design=kw["design"], g=kw["g"], pf=kw["pf"], Rv=kw["Rv"], pred=kw["pred"], Tp=kw["Tp"], K=kw["K"], phi=kw["phi"], fll=kw["fll"], Td=1e-3, scr=s, Tdi=1.5 * Ts, **ev)
                    if p.get("sched"): base.update(K=O4.sched_K(p["K0"], p["K1"], s))
                    runs.append(base); meta.append((s, tn, Ts))
        oc = K_sim4.simulate(runs, 1.5, limits=True)                                    # all 12 continuous runs of the design in one vectorised call
        od = {Ts: K_sim4d.simulate([r for r, m in zip(runs, meta) if m[2] == Ts], 1.5, Ts=Ts, dt=10e-6 if Ts > 100e-6 else 5e-6, limits=True) for Ts in TSS}
        idx = {Ts: [i for i, m in enumerate(meta) if m[2] == Ts] for Ts in TSS}
        for j, (s, tn, Ts) in enumerate(meta):
            jd = idx[Ts].index(j); o_d = od[Ts]
            rec = dict(design=name, SCR=s, test=tn, Ts_us=Ts * 1e6, Tdi_cont_us=1.5 * Ts * 1e6, alive_cont=bool(oc["alive"][j]), alive_disc=bool(o_d["alive"][jd]))
            for tag, o, jj in (("cont", oc, j), ("disc", o_d, jd)):
                t = o["t"]; P = o["P"][:, jj]; P0 = np.nanmean(P[(t > 0.1) & (t < 0.2)]); aft = t >= 0.2
                if o["alive"][jj]:
                    Pf = np.nanmean(P[t >= 1.3]); rec[f"peak_dP_{tag}"] = float(np.nanmax(np.abs(P[aft] - P0))); rec[f"IAE_{tag}"] = float(np.nansum(np.abs(P[aft] - Pf)) * (t[1] - t[0]))
                    seg = (t >= 0.32) & (t <= 1.3); mp = matrix_pencil(P[seg], t[1] - t[0]); rec[f"mode_f_{tag}"] = mp["f_Hz"]; rec[f"mode_zeta_{tag}"] = mp["zeta"]
            if rec["alive_cont"] and rec["alive_disc"]:
                rec["max_abs_diff_P"] = float(np.nanmax(np.abs(oc["P"][:, j] - np.interp(oc["t"], o_d["t"], o_d["P"][:, jd]))))
            rows.append(rec); print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in rec.items()}, flush=True)
    V3.wcsv("K4_6_discrete_xval.csv", rows)


if __name__ == "__main__":
    t0 = time.time(); {"pade": part_pade, "jac": part_jac, "branch": part_branch, "disc": part_disc}[sys.argv[1]](); print("wall", time.time() - t0)

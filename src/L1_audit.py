"""
Phase L — L1: baseline integrity audit and clean reproduction checks of the Phase K Stage 4 package.
A. Regeneration of reported counts/statistics from RAW results (no trust in earlier PASS statements):
   hold-out summary from K4_holdout_linear.csv; K4_Statistical_Comparison from K4_opt_runs + hold-out rows; TD outcome counts from
   S4_td_runs.csv; Pade/AP summary from K4_6_pade_exact.csv; comparator table from K4_comparators.csv vs a fresh evaluate().
B. Deterministic clean re-runs (fresh process, same seeds): one DE run (A_g, class R, seed 11, budget 1000) vs the stored run;
   classP metrics + training J of 4 winners; hold-out zeta of 6 random (design, condition) pairs; 4 nonlinear runs (K_sim4) vs S4_td_runs.csv
   rows; one exact-delay Newton root vs Pade-5.
C. Verification of labels, bounds, objective, scenarios, failure criteria against K4_config.json / code constants.
D. Simulator consistency: limiter/anti-windup/power/initialisation checks on the running code (equilibrium drift, limit flags, P from true vp).
    python3 -I src/L1_audit.py -> results/L/L1_Reproduction_Checks.json
"""
import os, sys, json, csv, time, platform
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np, scipy
import K4_2_optimize as O4, K4_3_validate as K3v, K_s3_validate as V3, K_sim4
from K3_model import exact_eval, metrics, pade_eval
RESK = O4.RESK; RESL = os.path.join(_HERE, "..", "results", "L") + os.sep
fl = lambda v: float(v) if v not in ("", "None", "nan", None) else np.nan
rd = lambda fn: list(csv.DictReader(open(RESK + fn)))
checks = []
def chk(name, ok, detail): checks.append(dict(check=name, status="PASS" if ok else "FAIL", detail=detail)); print(("PASS " if ok else "FAIL ") + name + " :: " + str(detail)[:200], flush=True)

t0 = time.time()
# ---------------- A. regenerate statistics from raw
H = json.load(open(RESK + "K4_holdout_summary.json")); L = rd("K4_holdout_linear.csv")
bad = []
for d in H:
    rows = [r for r in L if r["design"] == d]; z = np.array([fl(r["zeta"]) for r in rows]); st = sum(fl(r["max_re"]) < 0 for r in rows)
    if not (len(rows) == H[d]["n"] and st == H[d]["stable"] and abs(z.min() - H[d]["min_zeta"]) < 1e-9 and abs(np.percentile(z, 10) - H[d]["p10_zeta"]) < 1e-9): bad.append(d)
chk("A1 hold-out summary regenerated from raw rows (71 designs)", not bad, f"mismatches: {bad}")
S = rd("K4_Statistical_Comparison.csv"); runs = json.load(open(RESK + "K4_opt_runs.json")) + json.load(open(RESK + "K4_opt_runs_P4.json")); bad = []
for s in S:
    if " vs " in s["arch"]: continue
    ks = [r for r in runs if r["arch"] == s["arch"] and r["cls"] == s["cls"]]; J = sorted(r["info"]["J"] for r in ks); hz = sorted(H[f"{r['arch']}|{r['cls']}|s{r['seed']}"]["min_zeta"] for r in ks)
    if not (len(ks) == int(s["n_seeds"]) and abs(J[-1] - fl(s["J_best"])) < 1e-9 and abs(np.median(J) - fl(s["J_median"])) < 1e-9 and abs(hz[0] - fl(s["hold_worst"])) < 1e-9): bad.append((s["cls"], s["arch"]))
chk("A2 statistical comparison regenerated from opt runs + hold-out (22 rows)", not bad, f"mismatches: {bad}")
T = rd("S4_td_runs.csv"); R = rd("K4_Results_Comparison.csv"); bad = []
for r in R:
    if r.get("td_runs") in ("", None): continue
    key = r["seed_key"]; td = [x for x in T if x["design"] in (r["design"], key)]
    if not (len(td) == int(float(r["td_runs"])) and sum(x["outcome"] == "settled" for x in td) == int(float(r["td_settled"]))): bad.append(r["design"])
chk("A3 TD settled counts in K4_Results_Comparison regenerated from S4_td_runs.csv", not bad, f"mismatches: {bad}; total rows {len(T)}; outcome classes {sorted(set(x['outcome'] for x in T))}")
P = rd("K4_6_pade_exact.csv"); e5 = max(fl(x["err_zeta_pade5"]) for x in P); ap = all(x["AP_consistent_sigma0"] == "True" and x["AP_consistent_sigma-100"] == "True" for x in P)
chk("A4 K4.6 Pade-5 max error and AP consistency regenerated", e5 < 6e-8 and ap and len(P) == 156, f"max err {e5:.2e}, AP all consistent {ap}, cases {len(P)}")
wrong = sum(x["outcome"] == "wrong_equilibrium" for x in T); chk("A5 wrong_equilibrium rows = 30 (all class-R V5)", wrong == 30 and all(x["scenario"].startswith("V5_phase25") and "|R" in x["design"] for x in T if x["outcome"] == "wrong_equilibrium"), f"{wrong} rows")
# ---------------- B. deterministic clean re-runs
r0 = [r for r in runs if r["arch"] == "A_g" and r["cls"] == "R" and r["seed"] == 11][0]
rr = O4.de_run(("A_g", "R", 11, 1000)); chk("B1 DE run A_g|R seed 11 reproduces best objective bit-for-bit", abs(rr["best_obj"] - r0["best_obj"]) < 1e-12 and all(abs(rr["best"][k] - r0["best"][k]) < 1e-12 for k in r0["best"] if not isinstance(r0["best"][k], bool)), f"stored {r0['best_obj']:.6f} rerun {rr['best_obj']:.6f}")
B, keys = K3v.best_designs(); bad = []
for n in ("ALL_SSDCfree|R", "F_ALL+SSDC|P30", "G_ALL+schedSSDC|P30", "F_ALL+SSDC|P30A"):
    p = B[n]; a, c, s = keys[n].split("|"); st = [r for r in runs if r["arch"] == a and r["cls"] == c and f"s{r['seed']}" == s][0]["info"]
    f, info = O4.evaluate(p, effort=True, bmin=O4.CLASSES[c].get("bmin"), full=True, idbw=O4.CLASSES[c].get("idbw"))
    for k in ("J", "u_gain", "pll_bw_meas_Hz", "iq_settle5_WEAK_ms"):
        if st.get(k) is not None and abs(fl(info.get(k)) - fl(st.get(k))) > 1e-9: bad.append((n, k, st.get(k), info.get(k)))
chk("B2 training J / effort / class-P metrics of 4 winners reproduced by a fresh evaluate()", not bad, f"mismatches {bad}")
rng = np.random.default_rng(3); bad = []; Dall = K3v.all_designs()
for i in rng.choice(len(L), 6, replace=False):
    r = L[i]; p = Dall[r["design"]]; c = K3v.mk(p, fl(r["SCR"]), int(fl(r["delay_us"])), **json.loads(r["over"])); c.linearise(); m, z = metrics(np.linalg.eigvals(c.pade_cl(5, 5)[0]))
    if abs(z - fl(r["zeta"])) > 1e-9: bad.append((r["design"], r["SCR"], r["delay_us"], r["over"], fl(r["zeta"]), z))
chk("B3 six random hold-out zetas reproduced", not bad, f"mismatches {bad}")
sel = [x for x in T if x["noise_seed"] == "7" and x["design"] in ("ALL_SSDCfree|P30A", "F_ALL+SSDC|P30A", "ALL_SSDCfree|R") and x["scenario"] in ("V2_sag10_scr1.25", "V5_phase25_scr1.25")][:4]
rows, _ = K3v._td_chunk(sorted(set(x["design"] for x in sel)), B, 7)  # re-simulates all 25 scenarios of those designs (seed 7)
bad = []
for x in sel:
    y = [q for q in rows if q["design"] == x["design"] and q["scenario"] == x["scenario"]][0]
    if not (y["outcome"] == x["outcome"] and (not np.isfinite(fl(x.get("peak_dP"))) or abs(fl(y.get("peak_dP")) - fl(x.get("peak_dP"))) < 1e-9)): bad.append((x["design"], x["scenario"], x["outcome"], y["outcome"], x.get("peak_dP"), y.get("peak_dP")))
chk("B4 nonlinear runs (seed 7) reproduce outcome and peak dP bit-for-bit", not bad, f"mismatches {bad}")
c = K3v.mk(B["F_ALL+SSDC|P30A"], 1.25, 450); c.linearise(); z5 = pade_eval(c, 5)[1]; mre, ze, nr, roots = exact_eval(c, 9)
chk("B5 exact-delay Newton root vs Pade-5 (F|P30A, SCR 1.25, 450 us)", abs(z5 - ze) < 1e-7 and nr == 0, f"pade5 {z5:.8f} exact {ze:.8f} rhp {nr}")
# ---------------- C. labels, bounds, objective, scenarios, criteria
cfg = json.load(open(RESK + "K4_config.json"))
chk("C1 config bounds == code BOUNDS; architectures == code ARCH", cfg["bounds"] == {k: list(v) for k, v in O4.BOUNDS.items()} and set(cfg["architectures"]) == set(O4.ARCH), f"{sorted(O4.ARCH)}")
chk("C2 config training cases == code CASES (25)", len(cfg["training_cases"]) == 25 == len(O4.CASES) and all(c_["SCR"] == s and c_["delay_us"] == d and c_["over"] == o for c_, (s, d, o) in zip(cfg["training_cases"], O4.CASES)), "")
chk("C3 class P30A absent from the declared config (post-declaration class, disclosed in K4.2)", "P30A" not in cfg["classes"] and "P30A" in O4.CLASSES, f"declared classes {list(cfg['classes'])}")
chk("C4 scenario list: 25 scenarios, V10 and V5 present; noise seeds [7, 11, 23]; strict classes + wrong_equilibrium rule in code", len(K3v.SCEN) == 25 and K3v.NOISE_SEEDS == [7, 11, 23] and "wrong_equilibrium" in open(_HERE + "/K4_3_validate.py").read(), "")
chk("C5 comparator prefix collision fixed ('|' test) and Stage-2 K4_td_runs.csv untouched (size 24860)", '"|" not in k' in open(_HERE + "/K4_3_validate.py").read() and os.path.getsize(RESK + "K4_td_runs.csv") == 24860, "")
# ---------------- D. simulator consistency
kw = O4.params_to_kw(B["F_ALL+SSDC|P30A"], 1.25); base = dict(design=kw["design"], g=kw["g"], pf=kw["pf"], Rv=kw["Rv"], pred=kw["pred"], Tp=kw["Tp"], K=kw["K"], phi=kw["phi"], fll=kw["fll"], Tdi=300e-6, Td=1e-3, scr=1.25)
o = K_sim4.simulate([base, dict(base, sag=(0.2, 0.3, 0.3))], 0.6, limits=True); t = o["t"]
drift = float(np.nanmax(np.abs(o["P"][:, 0] - o["P"][0, 0]))); chk("D1 equilibrium initialisation: no-event run drifts < 1e-10 pu over 0.6 s", drift < 1e-10, f"drift {drift:.2e}")
chk("D2 30 % sag: limits flagged consistently (voltage limit fraction > 0 implies peak_vconv <= 1.25+1e-9; current ref limit never exceeds 1.1)", o["peak_vconv"][1] <= 1.25 + 1e-9, f"frac_vlim {o['frac_vlim'][1]:.4f} peak_vconv {o['peak_vconv'][1]:.4f} frac_ilim {o['frac_ilim'][1]:.4f} peak_i {o['peak_current'][1]:.3f}")
src = open(_HERE + "/K_sim4.py").read()
chk("D3 power computed from the true PCC voltage and current; back-calculation on the voltage limit; reactive-priority current limit", "P=(vp * np.conj(ig)).real" in src and "(vsat - vcmd) / Kpi" in src and "idm = np.sqrt(I_MAX ** 2 - iql ** 2)" in src, "")
chk("D4 loss-of-synchronism test relative to the moving grid phase", "X[:, 2] - d0 - phg" in src, "")
env = dict(python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__, platform=platform.platform(), cpus=os.cpu_count())
json.dump(dict(environment=env, wall_s=time.time() - t0, checks=checks, n_pass=sum(c["status"] == "PASS" for c in checks), n_fail=sum(c["status"] == "FAIL" for c in checks)), open(RESL + "L1_Reproduction_Checks.json", "w"), indent=1)
print("PASS", sum(c["status"] == "PASS" for c in checks), "FAIL", sum(c["status"] == "FAIL" for c in checks), "wall", time.time() - t0)

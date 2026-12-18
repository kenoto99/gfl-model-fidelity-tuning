"""M0 - baseline reproduction and integrity checks (before any Phase-M optimisation).
Recomputes the Phase-L summaries from the RAW Phase-L files (not from the reports), re-evaluates stored winners through the Phase-M model
path, checks the metric, penalties, limits and outcome rules, and re-runs two EMT cases.  Output: results/M/M0_Integrity_Checks.json,
results/M/M0_reproduced_numbers.json."""
import os, sys, json, csv, itertools, time
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
RL = os.path.join(_HERE, "..", "results", "L") + os.sep; RM = os.path.join(_HERE, "..", "results", "M") + os.sep
os.makedirs(RM, exist_ok=True)
checks = []; nums = {}
def chk(cid, desc, ok, **kw):
    checks.append(dict(id=cid, desc=desc, status="PASS" if ok else "FAIL", **kw)); print(("PASS " if ok else "FAIL ") + cid, desc, kw, flush=True)

# ---------------- 1. L3 statistics from raw runs
de = json.load(open(RL + "L3_de_runs.json"))
def objs(a, c): return {r["seed"]: r["best_obj"] for r in de if r["arch"] == a and r["cls"] == c}
F = objs("F_ALL+SSDC", "P30A"); A = objs("ALL_SSDCfree", "P30A")
f = np.array([F[s] for s in sorted(F)]); a = np.array([A[s] for s in sorted(A)])
mm = float(np.median(f) - np.median(a)); mean = float(np.mean(f - a)); bb = float(f.max() - a.max())
perm = [float(np.median(f - a[list(pp)])) for pp in itertools.permutations(range(5))]
nums["P30A_F_minus_ALL"] = dict(median_vs_median=mm, mean_paired=mean, best_vs_best=bb, paired_median_stored=float(np.median(f - a)),
                                paired_median_range=[min(perm), max(perm)], frac_pairings_ge_0p05=float(np.mean(np.array(perm) >= 0.05)), worstF_minus_bestALL=float(f.min() - a.max()))
chk("A1", "P30A F-ALL: median-vs-median, mean, best-vs-best as reported in Phase L (0.031 / 0.041 / 0.052)", abs(mm - 0.031) < 0.0015 and abs(mean - 0.041) < 0.0015 and abs(bb - 0.052) < 0.0015,
    median_vs_median=round(mm, 4), mean=round(mean, 4), best_vs_best=round(bb, 4))
chk("A2", "pairing range 0.028-0.054 and 20 % of pairings >= 0.05", abs(min(perm) - 0.028) < 0.001 and abs(max(perm) - 0.054) < 0.001 and abs(np.mean(np.array(perm) >= 0.05) - 0.2) < 0.01,
    range=[round(min(perm), 4), round(max(perm), 4)], frac=round(float(np.mean(np.array(perm) >= 0.05)), 3))
Fr = objs("F_ALL+SSDC", "R"); Ar = objs("ALL_SSDCfree", "R")
nums["R_F_minus_ALL"] = dict(median_vs_median=float(np.median(list(Fr.values())) - np.median(list(Ar.values()))), best_vs_best=float(max(Fr.values()) - max(Ar.values())))
plate = {}
for r in de:
    tr = np.array(r["trace"]); B = r["budget"]; b75 = tr[np.searchsorted(tr[:, 0], 0.75 * B), 1]; plate.setdefault((r["arch"], r["cls"]), []).append(r["best_obj"] - b75 < 0.01)
nums["plateau_counts"] = {f"{k[0]}|{k[1]}": int(sum(v)) for k, v in plate.items()}
chk("A3", "plateau counts (ALL|P30A 3/5, F|P30A 2/5, F|R 2/5, ALL|R 5/5)", plate[("ALL_SSDCfree", "P30A")].count(True) == 3 and plate[("F_ALL+SSDC", "P30A")].count(True) == 2
    and plate[("F_ALL+SSDC", "R")].count(True) == 2 and plate[("ALL_SSDCfree", "R")].count(True) == 5, counts=nums["plateau_counts"])
# bound activity of the L3 winners
O = {}
import K4_2_optimize as O4
for r in de:
    if r["arch"] in ("ALL_SSDCfree", "F_ALL+SSDC") and r["cls"] == "P30A":
        hits = [v for v in O4.ARCH[r["arch"]]["vars"] if min(abs(r["best"][v] - O4.BOUNDS[v][0]), abs(r["best"][v] - O4.BOUNDS[v][1])) <= 1e-3 * (O4.BOUNDS[v][1] - O4.BOUNDS[v][0]) + 1e-9]
        O[f"{r['arch']}|s{r['seed']}"] = hits
nums["L3_P30A_bound_hits"] = O
# hold-out
H = json.load(open(RL + "L3_holdout_summary.json"))
hp = {s: H[f"F_ALL+SSDC|P30A|s{s}"]["min_zeta"] - H[f"ALL_SSDCfree|P30A|s{s}"]["min_zeta"] for s in (11, 22, 33, 44, 55)}
hf = [H[f"F_ALL+SSDC|P30A|s{s}"]["min_zeta"] for s in (11, 22, 33, 44, 55)]; ha = [H[f"ALL_SSDCfree|P30A|s{s}"]["min_zeta"] for s in (11, 22, 33, 44, 55)]
nums["holdout_P30A"] = dict(F=hf, ALL=ha, paired=list(hp.values()), median_vs_median=float(np.median(hf) - np.median(ha)),
                            trainingselected=float(H[f"F_ALL+SSDC|P30A|s{max(F, key=F.get)}"]["min_zeta"] - H[f"ALL_SSDCfree|P30A|s{max(A, key=A.get)}"]["min_zeta"]))
chk("A4", "hold-out F-ALL P30A paired values (-0.028, +0.039, +0.021, +0.025, +0.053)", np.allclose(list(hp.values()), [-0.0275, 0.0385, 0.0211, 0.0245, 0.0530], atol=6e-4), paired=[round(v, 4) for v in hp.values()])
# L4
rows = list(csv.DictReader(open(RL + "L4_runs.csv")))
lost = {}
for r in rows: lost.setdefault(r["design"], []).append(r["sync_status"] == "lost")
nums["L4_lost_fraction"] = {k: float(np.mean(v)) for k, v in lost.items()}
scr11 = {r["design"]: r["outcome"] for r in rows if r["scenario"] == "F5_scrstep_3to1.1" and r["noise_seed"] == "7"}
chk("A5", "L4: F|P30A survives SCR 3->1.1, ALL|P30A diverges; 1254 rows", scr11["F_ALL+SSDC|P30A"] == "settled" and scr11["ALL_SSDCfree|P30A"] == "diverged" and len(rows) == 1254, n=len(rows))
# L2
l2 = list(csv.DictReader(open(RL + "L2_emt_compare.csv"))); ph = list(csv.DictReader(open(RL + "L2_emt_posthoc.csv")))
cnt = {k: sum(r.get(k) == "True" for r in l2) for k in ("pass_equilibrium", "pass_stability", "pass_peak_dP", "pass_IAE", "pass_peak_I")}
chk("A6", "L2B declared pass counts 44/44/22/0/44 and post-hoc 28/28", [cnt[k] for k in ("pass_equilibrium", "pass_stability", "pass_peak_dP", "pass_IAE", "pass_peak_I")] == [44, 44, 22, 0, 44]
    and sum(r["peak_dP_averaged_within_declared_tol"] == "True" for r in ph) == 28, counts=cnt)
nums["L2_counts"] = cnt

# ---------------- 2. code-path checks
import M_opt as M
from K3_model import BAND, metrics
chk("B1", "damping metric band = 400 Hz, unstable real root -> -1", abs(BAND - 2 * np.pi * 400) < 1e-9 and metrics(np.array([0.5 + 0j, -1 + 10j, -1 - 10j]))[1] == -1.0)
dev = []
for r in de:
    if r["arch"] in ("ALL_SSDCfree", "F_ALL+SSDC") and r["seed"] in (11, 44):
        arch = "SF_ALL" if r["arch"] == "ALL_SSDCfree" else "SSDC_F"; fv, _ = M.obj(arch, r["cls"], dict(r["best"])); dev.append(abs(fv - r["best_obj"]))
chk("B2", "stored L3 winners re-evaluated through the Phase-M path (CutM + unchanged evaluate) reproduce best_obj", max(dev) < 1e-9, max_abs_dev=float(max(dev)), n=len(dev))
import inspect
src = inspect.getsource(O4.evaluate)
chk("B3", "objective = min over the 25 training cases; penalties: 1 per case with limits active, 10x effort excess, 10x Class-P violation",
    "J = float(min(zs))" in src and "viol += 1.0" in src and "max(0.0, ue - U_MAX) * 10" in src and "classP_violation(pm, bmin, idbw) * 10" in src and len(O4.CASES) == 25)
from J4_model import I_MAX, V_MAX
from J_common import LIM
chk("B4", "limits: |i*| <= 1.1 (reactive priority), |v| <= 1.25 with back-calculation, SSDC clip 0.10", I_MAX == 1.1 and V_MAX == 1.25 and LIM == 0.1)
import K_s3_validate as V3
t = np.linspace(0, 3, 15001)
c1 = V3.classify(t, 1 + 0 * t, np.zeros_like(t, bool), np.nan, 3.0); c2 = V3.classify(t, 1 + 0.02 * np.sin(2 * np.pi * 5 * t), np.zeros_like(t, bool), np.nan, 3.0)
c3 = V3.classify(t, 1 + 0 * t, np.zeros_like(t, bool), 1.0, 3.0); c4 = V3.classify(t, 1 + 0.001 * np.exp(1.5 * t) * np.sin(2 * np.pi * 5 * t), np.zeros_like(t, bool), np.nan, 3.0)
chk("B5", "outcome classifier: constant->settled, sustained 0.02 sine->sustained_oscillation, t_div->diverged, growing->growing/sustained", (c1, c2, c3) == ("settled", "sustained_oscillation", "diverged") and c4 in ("growing", "sustained_oscillation"), got=[c1, c2, c3, c4])
from K4_model import CutK4
import K4_3_validate as K3v
B, _ = K3v.best_designs(); mx = 0
for nm in ("ALL_SSDCfree|P30A", "F_ALL+SSDC|P30A", "ALL_SSDCfree|R"):
    kw = O4._params_to_kw_orig(B[nm], 1.25); a = CutK4(1.25, Tdi=300e-6, **kw); b = M.CutM(1.25, Tdi=300e-6, **kw); a.linearise(); b.linearise()
    mx = max(mx, float(np.max(np.abs(np.sort_complex(np.linalg.eigvals(a.pade_cl(5, 5)[0])) - np.sort_complex(np.linalg.eigvals(b.pade_cl(5, 5)[0]))))))
chk("B6", "CutM with no new options == CutK4 (closed-loop eigenvalues)", mx == 0.0, max_abs=mx)
p = dict(B["ALL_SSDCfree|P30A"]); f0 = M.obj("SF_ALL", "P30A", p)[0]; f1 = M.obj("SF_PLEAD", "P30A", dict(p, phiP=0.0, fP=10.0))[0]; f2 = M.obj("SF_PLUS", "P30A", dict(p, phiP=0.0, fP=10.0, fN=5.0, zN=1.0))[0]
chk("B7", "neutral new options (phi_P = 0, zeta_z = 1) reproduce SF_ALL", abs(f0 - f1) < 1e-9 and abs(f0 - f2) < 1e-6, f=[f0, f1, f2])
# hold-out reproduction through the M path
hm = M.holdout(dict(json.load(open(RL + "L4_designs.json"))["F_ALL+SSDC|P30A"]))["min_zeta"]
chk("B8", "hold-out min zeta of the L3 F|P30A winner via the M path equals L3_holdout_summary (s44)", abs(hm - H["F_ALL+SSDC|P30A|s44"]["min_zeta"]) < 1e-6, m=hm, l=H["F_ALL+SSDC|P30A|s44"]["min_zeta"])

# ---------------- 3. EMT re-run of two stored cases
import L2_emt, K4_2_optimize
from L2_emt_compare import metrics as m2, TE_EMT, T_EMT
D4 = json.load(open(RL + "L4_designs.json")); t0 = time.time()
stored = {(r["design"], r["SCR"], r["event"]): r for r in csv.DictReader(open(RL + "L2_emt_L3winners.csv"))}
runs = [dict(O4._params_to_kw_orig(D4["F_ALL+SSDC|P30A"], 1.25), Td=1e-3, scr=1.25, event=("sag", 0.10, 0.10)), dict(O4._params_to_kw_orig(D4["ALL_SSDCfree|P30A"], 3.0), Td=1e-3, scr=3.0, event=("phase", 10.0))]
o = L2_emt.simulate(runs, T=T_EMT, Ts=200e-6, nsub=100, t_event=TE_EMT, switching=True)
r0 = m2(o["t"], o["P"][:, 0], o["Irms"][:, 0], TE_EMT, bool(o["alive"][0]), "a"); r1 = m2(o["t"], o["P"][:, 1], o["Irms"][:, 1], TE_EMT, bool(o["alive"][1]), "b")
s0 = float(stored[("F_ALL+SSDC|P30A(L3)", "1.25", "sag10")]["peak_dP_sw"]); s1 = float(stored[("ALL_SSDCfree|P30A(L3)", "3.0", "phase10")]["peak_dP_sw"])
chk("C1", "EMT re-run reproduces two stored L3-winner EMT cases (peak dP, switching model) bit-for-bit", abs(r0["peak_dP"] - s0) < 1e-9 and abs(r1["peak_dP"] - s1) < 1e-9, new=[r0["peak_dP"], r1["peak_dP"]], stored=[s0, s1], wall=time.time() - t0)

import platform, scipy
env = dict(python=sys.version, numpy=np.__version__, scipy=scipy.__version__, platform=platform.platform(), cpus=os.cpu_count())
json.dump(dict(checks=checks, n_pass=sum(c["status"] == "PASS" for c in checks), n_fail=sum(c["status"] == "FAIL" for c in checks), environment=env), open(RM + "M0_Integrity_Checks.json", "w"), indent=1, default=float)
json.dump(nums, open(RM + "M0_reproduced_numbers.json", "w"), indent=1, default=float)
print("PASS", sum(c["status"] == "PASS" for c in checks), "FAIL", sum(c["status"] == "FAIL" for c in checks))

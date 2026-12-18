"""Phase O unit / regression tests  ->  results/O/O_unit_tests.json      python3 -I src/O_tests.py"""
import os, sys, json, hashlib
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np, warnings
warnings.filterwarnings("ignore"); np.seterr(all="ignore")
import O_sampled as OS, O_objective as OO, K_s3_validate as V3
RO = os.path.join(_HERE, "..", "results", "O") + os.sep; RN = os.path.join(_HERE, "..", "results", "N") + os.sep
T = []
def t(name, ok, detail=""): T.append(dict(test=name, passed=bool(ok), detail=str(detail)[:200])); print("PASS" if ok else "FAIL", name, detail)

# 1 synthetic modes(): Nyquist mode, deadbeat exclusion, rho from the full set
Ad = np.diag([0.5, -0.9, 0.0, 0.0, 0.98]); md = OS.modes(Ad, 200e-6)
t("modes: deadbeat states excluded from damping, counted", md["n_deadbeat"] == 2 and len(md["z"]) == 3, md["n_deadbeat"])
t("modes: rho uses the full set", abs(md["rho"] - 0.98) < 1e-12, md["rho"])
zn = -np.log(0.9) / np.sqrt(np.log(0.9) ** 2 + np.pi ** 2); t("modes: negative real z counted as Nyquist mode with the right zeta", abs(md["zeta_min"] - zn) < 1e-12 and abs(md["f_worst"] - 2500) < 1e-9, (md["zeta_min"], zn))
Ad = np.diag([1.0001, 0.5]); t("modes: rho >= 1 detected", OS.modes(Ad)["rho"] >= 1.0)
# 2 frozen protocol hashes
P = json.load(open(RO + "O0_Frozen_Validation_Protocol.json"))
h = hashlib.sha256(open(RO + "O0_Frozen_Validation_Protocol.json", "rb").read()).hexdigest(); t("protocol sha256 matches O0_protocol.sha256", h == open(RO + "O0_protocol.sha256").read().split()[0], h[:12])
for f in ("O_sampled", "O_objective", "O_emt"):
    hh = hashlib.sha256(open(RO + f"{f}_frozen_copy.py", "rb").read()).hexdigest(); t(f"frozen copy of {f}.py matches the protocol hash", hh == P["code_sha256"][f + ".py"], hh[:12])
# 3 regression of the shipped objective vs the values recorded at freeze time (three Phase-N designs)
ref = {"N1_SF_ALL_P30A_DE_s3005": ("SF_ALL", 0.1570, 0.08899621495523072), "N1_SSDC_F_P30A_DE_s3007": ("SSDC_F", 0.1563, 0.08828053234962663), "N1_SSDC_F_P30A_CMA_s4009": ("SSDC_F", 0.2450, 0.18591517255948897)}
for k, (arch, fo, ho) in ref.items():
    p = json.load(open(RN + f"runs/{k}.json"))["best"]; f, _ = OO.obj(arch, "P30A", p); hs, _ = OO.lin_eval(p, V3.holdout_cases())
    t(f"shipped objective regression {k}", abs(round(f, 4) - fo) < 1e-9 and abs(hs["min_zeta"] - ho) < 1e-12, (round(f, 4), hs["min_zeta"]))
# 4 equilibrium residual and no algebraic loop: the map step with m = 0 (100 us) runs and converges
p = json.load(open(RN + "runs/N1_SF_ALL_P30A_DE_s3005.json"))["best"]; S = OS.Sampled(p, 3.0, 100); S.equilibrium(); t("equilibrium residual <= 1e-9 at T_di 100 us (m = 0)", S.eq_res <= 1e-9, S.eq_res)
S = OS.Sampled(p, 5.0, 600); S.equilibrium(); t("fractional delay (600 us -> m 2, f 0.5)", S.m == 2 and abs(S.f - 0.5) < 1e-9 and S.eq_res <= 1e-9, (S.m, S.f, S.eq_res))
S = OS.Sampled(p, 5.0, 50); t("T_di < T_s/2 flagged and evaluated at 100 us", S.flags and abs(S.T_di - 1e-4) < 1e-12, S.flags)
# 5 linearisation consistency: linear vs nonlinear step (0.5 deg) within 1 %
S = OS.Sampled(p, 5.0, 500); S.equilibrium(); S.linearise(); S.io(); ph = np.radians(0.5); z = S.z0[None].copy(); x = np.zeros(len(S.z0)); e = 0.0; mx = 0.0
ii = list(S.in_names).index("phi"); oi = list(S.out_names).index("iq")
for k in range(300):
    z, o = S.step(z, {"phi": ph}, out=True); yl = S.Cm[oi] @ x + S.Dm[oi, ii] * ph; x = S.Ad @ x + S.Bm[:, ii] * ph
    _, o0 = S.step(S.z0[None], out=True); e = max(e, abs(o["iq"][0] - o0["iq"][0] - yl)); mx = max(mx, abs(o["iq"][0] - o0["iq"][0]))
t("linear map vs nonlinear map (0.5 deg step) within 1 % of peak", e / mx < 0.01, e / mx)
# 6 LCL active damping sign test: K_ad with the wrong sign must be worse than nominal for the B2 winner
import glob
r = json.load(open(sorted(glob.glob(RO + "runs/O2_B2_LCL_SF_AD_P30A_DE_s8002.json"))[0])); q = r["best"]
S1 = OS.Sampled(q, 3.0, 300, filt=("LCL", 0.10, 0.05, 0.05, 0.0), K_ad=q["K_ad"], isens="i2"); S1.equilibrium(); r1 = OS.modes(S1.linearise())["rho"]
S2 = OS.Sampled(q, 3.0, 300, filt=("LCL", 0.10, 0.05, 0.05, 0.0), K_ad=-q["K_ad"], isens="i2"); S2.equilibrium(); r2 = OS.modes(S2.linearise())["rho"]
t("active damping: sign flip destabilises (B2 winner, SCR 3 / 300 us)", r1 < 1 <= r2, (r1, r2))
json.dump(T, open(RO + "O_unit_tests.json", "w"), indent=1); print(f"{sum(x['passed'] for x in T)}/{len(T)} passed")

"""Phase C: eigenvalue-sensitivity bridge validation. Writes results/phaseC.json"""
import sys, json
import os
_HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(_HERE, "..", "results") + os.sep
sys.path.insert(0, _HERE)
import numpy as np
from bridge import *
R = {}
# ---------------------------------------------------------------- 1. structure: A_cl affine in K ------------------
pl = plant(2.0); th = np.array([0.825, -10.0])
chk = {}
for K in [0.3, 1.7]:
    lin = Acl(pl, [0.0, th[1]]) + K * (Acl(pl, [1.0, th[1]]) - Acl(pl, [0.0, th[1]]))
    chk[f"K={K}"] = float(np.abs(Acl(pl, [K, th[1]]) - lin).max())
R["affine_in_K_max_abs_dev"] = chk
# analytic structure of E_K: [[0, Bu*c~],[0, Bc*Du*c~]] (sign included)  -> compare with numerical
A, B, C, D = pl; comp_ = comp(th[1]); a_, b_, c_, d_ = comp_
Bu = B[:, [0]]; Du = np.array([[D[0, 0]]]); Bc = b_; ctil = c_
EK_formula = np.block([[np.zeros((6, 6)), -Bu @ ctil], [np.zeros((a_.shape[0], 6)), -Bc @ Du @ ctil]])
# the Bc*C row also has no K-dependence; only the -K*c~ columns depend on K
EK_formula[6:, 6:] = -Bc @ Du @ ctil
_, EK_num = Acl(pl, th), Acl(pl, [1.0, th[1]]) - Acl(pl, [0.0, th[1]])
R["EK_formula_vs_numeric_max_abs_dev"] = float(np.abs(EK_formula - EK_num)[:, :].max()) if EK_formula.shape == EK_num.shape else "shape mismatch"

# ---------------------------------------------------------------- 2. validate dlam/dtheta vs finite differences ----------------
val = []
for scr in [1.25, 1.5, 2.0, 3.0]:
    pl = plant(scr)
    for th in [np.array([0.825, 0.0]), np.array([1.2, -10.0]), np.array([0.6, 15.0])]:
        lp0, lc0 = baseline_modes(pl, 0.825, 0.0)
        for name, l0 in [("PLL", lp0), ("CTL", lc0)]:
            lt = track_to(pl, THETA0, th, l0, n=60)
            lam, SK, SP, kap, sep, _, _ = sens(pl, th, lt)
            hK, hP = 1e-5, 1e-3
            fdK = (nearest(np.linalg.eigvals(Acl(pl, th + [hK, 0])), lam) - nearest(np.linalg.eigvals(Acl(pl, th - [hK, 0])), lam)) / (2 * hK)
            fdP = (nearest(np.linalg.eigvals(Acl(pl, th + [0, hP])), lam) - nearest(np.linalg.eigvals(Acl(pl, th - [0, hP])), lam)) / (2 * hP)
            val.append(dict(SCR=scr, theta=th.tolist(), mode=name, lam=[lam.real, lam.imag], dK_formula=[SK.real, SK.imag], dK_fd=[fdK.real, fdK.imag],
                            dP_formula=[SP.real, SP.imag], dP_fd=[fdP.real, fdP.imag],
                            rel_err_K=float(abs(SK - fdK) / abs(fdK)), rel_err_P=float(abs(SP - fdP) / abs(fdP)),
                            eig_condition=float(kap), min_separation=float(sep)))
R["sensitivity_validation"] = val
R["sensitivity_validation_summary"] = dict(max_rel_err_K=float(max(v["rel_err_K"] for v in val)), max_rel_err_P=float(max(v["rel_err_P"] for v in val)),
                                           max_eig_condition=float(max(v["eig_condition"] for v in val)), min_separation=float(min(v["min_separation"] for v in val)))

# ---------------------------------------------------------------- 3. classical update loop -----------------------------------
path = [3.0, 2.5, 2.0, 1.6, 1.4, 1.3, 1.25, 1.4, 2.0, 3.0]
seq = []; th = THETA0.copy(); lP = lC = None; prev_scr = None
for scr in path:
    pl = plant(scr)
    if lP is None:
        lP, lC = baseline_modes(pl, THETA0[0], THETA0[1])
    else:
        # operating condition changed: re-identify the same two modes at the current theta by tracking in SCR
        lam = np.linalg.eigvals(Acl(pl, th)); lP = nearest(lam, lP); lC = nearest(lam, lC)
        # sanity: tracked modes must stay in their frequency bands
        assert lP.imag / 2 / np.pi < 80 < lC.imag / 2 / np.pi, "mode tracking lost the bands"
    zP_before, zC_before = zt(lP), zt(lC)
    stable_before = bool(np.linalg.eigvals(Acl(pl, th)).real.max() < 0)
    th_new, lP, lC, log = adapt(pl, th, lP, lC, mu=0.0)
    fixed_lP, fixed_lC = baseline_modes(pl, THETA0[0], THETA0[1])
    seq.append(dict(SCR=scr, theta_before=th.tolist(), zP_before=float(zP_before), zC_before=float(zC_before), stable_before=stable_before,
                    theta_after=th_new.tolist(), zP_after=float(zt(lP)), zC_after=float(zt(lC)),
                    lamP_after=[lP.real, lP.imag], lamC_after=[lC.real, lC.imag],
                    zP_fixed_baseline=float(zt(fixed_lP)), zC_fixed_baseline=float(zt(fixed_lC)),
                    iterations=len(log), converged=bool(log[-1].get("converged", False)), stalled=bool(log[-1].get("stalled", False)),
                    max_real_pole_after=float(np.linalg.eigvals(Acl(pl, th_new)).real.max()), log=log))
    th = th_new
R["adaptation_sequence"] = dict(targets=dict(zeta_P=ZP_T, zeta_C=ZC_T), sigma_guard=SIG_GUARD, bounds=dict(K=KB, phi_deg=PB), runs=seq)

# ---------------------------------------------------------------- 4. conditioning vs SCR and effect of regularisation ---------
cond = []
for scr in [1.25, 1.5, 2.0, 3.0]:
    pl = plant(scr)
    for thc in [THETA0, np.array([1.2, -12.0])]:
        lP0, lC0 = baseline_modes(pl, THETA0[0], THETA0[1])
        lP_, lC_ = modes_at(pl, thc, lP0, lC0, n=60)
        M, r, info = build_system(pl, thc, lP_, lC_)
        Ms = M * SCALE[None, :]
        sv = np.linalg.svd(Ms, compute_uv=False)
        s_sq = np.linalg.solve(Ms, r); s_reg = np.linalg.solve(Ms.T @ Ms + 1e-3 * np.eye(2), Ms.T @ r)
        cond.append(dict(SCR=scr, theta=thc.tolist(), M_scaled=Ms.tolist(), sing_vals=sv.tolist(), cond=float(sv[0] / sv[1]),
                         cond_normal=float((sv[0] / sv[1]) ** 2), r=r.tolist(),
                         step_square=(s_sq * [1, 10]).tolist(), step_regularised_mu_1em3=(s_reg * [1, 10]).tolist(),
                         tracked_mode_condition=[float(info[2]), float(info[3])]))
R["conditioning"] = cond
json.dump(R, open(OUT + "phaseC.json", "w"), indent=1, default=float)
print("saved")

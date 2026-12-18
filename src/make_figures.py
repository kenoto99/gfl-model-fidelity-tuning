"""
Generates every figure of the Phase D-F package from SAVED numerical results only (results/*.csv, *.json, *.npz).  No curve is typed in.
    python3 -I src/make_figures.py
Writes figures/*.png (300 dpi) and figures/*.pdf (vector) and figures/FIGURE_MANIFEST.md (source script, data files, caption per figure).
"""
import os, sys, json, csv
_HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(_HERE, "..", "results") + os.sep
FIG = os.path.join(_HERE, "..", "figures") + os.sep
os.makedirs(FIG, exist_ok=True)
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
from collections import defaultdict

plt.rcParams.update({"font.family": "serif", "font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8, "legend.fontsize": 6.5,
                     "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.grid": True, "grid.alpha": 0.25, "grid.linewidth": 0.4,
                     "axes.linewidth": 0.6, "lines.linewidth": 1.1, "figure.dpi": 120, "savefig.bbox": "tight"})
CASE_STYLE = {0: ("Open loop", "k", ":"), 1: ("Fixed SSDC (K=0.825)", "tab:blue", "-"), 2: ("Classical adaptive", "tab:red", "-"),
              3: ("VQLS adaptive (statevector)", "tab:orange", "--"), 4: ("Gain schedule (4 nodes)", "tab:green", "-."),
              5: ("Gain schedule (8 nodes)", "tab:olive", ":"), 6: ("Gain-only adaptive", "tab:purple", "-")}
MAN = []


def rd(name): return list(csv.DictReader(open(RES + name)))


def save(fig, name, caption, data, script="src/make_figures.py"):
    fig.savefig(FIG + name + ".png", dpi=300); fig.savefig(FIG + name + ".pdf"); plt.close(fig)
    MAN.append((name, caption, data, script))


# ------------------------------------------------------------------------------------------------ Fig 1: VQLS error vs shots
def fig1():
    runs = rd("phaseD_seed_runs.csv")
    scrs = [1.25, 1.5, 2.0, 3.0]; cols = dict(zip(scrs, ["tab:red", "tab:orange", "tab:green", "tab:blue"]))
    fig, ax = plt.subplots(1, 3, figsize=(7.2, 2.5))
    for k, (key, lab) in enumerate([("meas_rel_solution_error", "Relative solution error  ||s - s_cl|| / ||s_cl||"), ("meas_dK_error", "|ΔK error|"), ("meas_dphi_error_deg", "|Δφ error| (deg)")]):
        for scr in scrs:
            xs, med, lo, hi = [], [], [], []
            for S in sorted(set(int(r["shots"]) for r in runs if r["mode"] == "binom")):
                v = np.array([float(r[key]) for r in runs if r["mode"] == "binom" and r["optimizer"] == "COBYLA" and int(r["shots"]) == S and float(r["SCR"]) == scr and r["group"] == "base"])
                xs.append(S); med.append(np.median(v)); lo.append(np.percentile(v, 5)); hi.append(np.percentile(v, 95))
            ax[k].plot(xs, med, "-o", ms=2.5, color=cols[scr], label=f"SCR {scr}"); ax[k].fill_between(xs, lo, hi, color=cols[scr], alpha=0.15, lw=0)
            ex = np.array([float(r[key]) for r in runs if r["mode"] == "exact" and r["optimizer"] == "COBYLA" and float(r["SCR"]) == scr and r["group"] == "base"])
            ax[k].axhline(np.median(ex), color=cols[scr], ls=":", lw=0.7)
        ax[k].set_xscale("log"); ax[k].set_yscale("log"); ax[k].set_xlabel("shots per circuit"); ax[k].set_ylabel(lab)
    ax[0].legend(loc="center left", ncol=1, frameon=False)
    ax[0].set_title("(a)"); ax[1].set_title("(b)"); ax[2].set_title("(c)")
    fig.tight_layout()
    save(fig, "fig01_vqls_solution_error_vs_shots",
         "VQLS update error versus shots per circuit for the Phase C controller-update system at θ0=(0.825, 0°), 30 seeds per point (COBYLA). Lines: median; bands: 5th-95th percentile. Dotted horizontal lines: median error of the noiseless statevector evaluation. Sampling emulated on a noiseless simulator (binomial counts from Qiskit-computed probabilities); not hardware.",
         ["results/phaseD_seed_runs.csv"])


# ------------------------------------------------------------------------------------------------ Fig 2: convergence over seeds
def fig2():
    T = json.load(open(RES + "phaseD_convergence_traces.json"))["runs"]
    scrs = [1.25, 1.5, 2.0, 3.0]
    fig, ax = plt.subplots(2, 4, figsize=(7.2, 3.6), sharey="row")
    for r in T:
        j = scrs.index(r["SCR"]); i = 0 if r["mode"] == "exact" else 1
        h = np.array(r["history"])
        ax[i, j].semilogy(np.arange(1, len(h) + 1), np.maximum(h[:, 2], 1e-16), lw=0.6, alpha=0.6)
    for j, scr in enumerate(scrs):
        ax[0, j].set_title(f"SCR {scr}")
    ax[0, 0].set_ylabel("exact cost C(α)\nstatevector runs"); ax[1, 0].set_ylabel("exact cost C(α)\n16384-shot runs")
    for j in range(4): ax[1, j].set_xlabel("cost evaluation #")
    fig.tight_layout()
    save(fig, "fig02_vqls_convergence_30_seeds",
         "COBYLA convergence of the one-qubit VQLS on the baseline update system for 30 random initial angles per SCR. Top: noiseless statevector cost. Bottom: the optimiser sees a 16384-shots-per-circuit sampled cost; the plotted quantity is the exact cost at the visited angle α. All 30 seeds are drawn (no seed selection).",
         ["results/phaseD_convergence_traces.json"], "src/phaseD.py traces; src/make_figures.py")


# ------------------------------------------------------------------------------------------------ Fig 3/4: modal
def fig3_4():
    rows = rd("phaseF_modal_analysis.csv")
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.9))
    for case in [0, 1, 2, 4, 6]:
        lab, c, ls = CASE_STYLE[case]
        for a, label in [(ax[0], "tracked_PLL_mode"), (ax[1], "tracked_controller_mode")]:
            if case == 0 and a is ax[1]: continue
            lbl = "critical_open_loop_mode" if case == 0 else label
            pts = sorted([(float(r["SCR"]), float(r["re"]), float(r["im"])) for r in rows if int(r["case"]) == case and r["label"] == lbl and float(r["im"]) > 0])
            a.plot([p[1] for p in pts], [p[2] / 2 / np.pi for p in pts], ls=ls if ls != ":" else "-", marker="o", ms=2.5, color=c, label=lab)
            for p in pts[::3] + [pts[-1]]: a.annotate(f"{p[0]:g}", (p[1], p[2] / 2 / np.pi), fontsize=5, xytext=(2, 2), textcoords="offset points")
    ax[0].set_title("(a) PLL-originating / open-loop critical mode"); ax[1].set_title("(b) controller-originating mode")
    for a in ax: a.set_xlabel("σ (1/s)"); a.set_ylabel("f in dq frame (Hz)")
    ax[0].legend(frameon=False, loc="upper left")
    fig.tight_layout()
    save(fig, "fig03_eigenvalue_loci", "Tracked closed-loop eigenvalues (upper half plane, f=Im(λ)/2π in the dq frame) for SCR = 1.25...3.0 (labels give SCR). Open-loop curve: Phase A critical mode (positive σ = unstable). Modes followed by continuity from the Phase B baseline. Classical-adaptive, VQLS-statevector and scheduled designs overlap with the classical-adaptive curve.", ["results/phaseF_modal_analysis.csv"])
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.6))
    for case in [0, 1, 2, 4, 6]:
        lab, c, ls = CASE_STYLE[case]
        for a, label in [(ax[0], "tracked_PLL_mode"), (ax[1], "tracked_controller_mode")]:
            if case == 0 and a is ax[1]: continue
            lbl = "critical_open_loop_mode" if case == 0 else label
            pts = sorted([(float(r["SCR"]), float(r["zeta"])) for r in rows if int(r["case"]) == case and r["label"] == lbl and float(r["im"]) > 0])
            a.plot([p[0] for p in pts], [p[1] for p in pts], ls=ls if ls != ":" else "-", marker="o", ms=2.5, color=c, label=lab)
    if os.path.exists(RES + "phaseF_robust_fixed_eval.csv"):
        RF = [r for r in rd("phaseF_robust_fixed_eval.csv") if r["kind"] == "modal" and r["controller"] == "robust_fixed"]
        pts = sorted((float(r["SCR"]), float(r["zeta_P"]), float(r["zeta_C"])) for r in RF)
        ax[0].plot([p[0] for p in pts], [p[1] for p in pts], color="tab:brown", ls="--", marker="s", ms=2.5, label=f"Robust fixed (min-max, K={float(RF[0]['K']):.2f}, φ={float(RF[0]['phi_deg']):+.0f}°)")
        ax[1].plot([p[0] for p in pts], [p[2] for p in pts], color="tab:brown", ls="--", marker="s", ms=2.5)
    ax[0].axhline(0.55, color="grey", lw=0.6, ls="--"); ax[1].axhline(0.40, color="grey", lw=0.6, ls="--"); ax[0].axhline(0, color="k", lw=0.5);
    ax[0].set_title("(a) PLL-originating mode ζ_P (target 0.55)"); ax[1].set_title("(b) controller-originating mode ζ_C (target 0.40)")
    for a in ax: a.set_xlabel("short-circuit ratio SCR"); a.set_ylabel("damping ratio ζ")
    ax[0].legend(frameon=False, loc="lower right")
    fig.tight_layout()
    save(fig, "fig04_damping_vs_scr", "Damping ratio of the tracked modes versus SCR for each controller case. Dashed lines: illustrative design targets. Open-loop curve: Phase A critical mode (negative below SCR 1.314). Classical adaptive, VQLS statevector and schedules coincide to plotting accuracy. Robust fixed: one constant (K, φ) designed by min-max over SCR with the targets as inequalities (post-hoc baseline, F report §7a).", ["results/phaseF_modal_analysis.csv", "results/phaseF_robust_fixed_eval.csv"])


# ------------------------------------------------------------------------------------------------ Fig 5: time domain
def fig5():
    Z = np.load(RES + "phaseF_timeseries.npz")
    fig, ax = plt.subplots(3, 3, figsize=(7.2, 5.0), sharex=True)
    for j, scr in enumerate([1.25, 1.6, 3.0]):
        for case in [0, 1, 2, 6]:
            lab, c, ls = CASE_STYLE[case]
            t = Z[f"scr{scr}_case{case}_t"]
            ax[0, j].plot(t, Z[f"scr{scr}_case{case}_dP"], color=c, ls=ls, label=lab)
            ax[1, j].plot(t, Z[f"scr{scr}_case{case}_dw_Hz"], color=c, ls=ls)
            ax[2, j].plot(t, Z[f"scr{scr}_case{case}_ud"], color=c, ls=ls)
        ax[0, j].set_title(f"SCR {scr}")
        ax[2, j].set_xlabel("time (s)")
        for i in range(3): ax[i, j].axvspan(0.1, 0.2, color="grey", alpha=0.12, lw=0)
    ax[0, 0].set_ylabel("ΔP_pcc (pu)"); ax[1, 0].set_ylabel("δω_PLL (Hz)"); ax[2, 0].set_ylabel("Δi_d* (pu)")
    h, l = ax[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=4, frameon=False)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "fig05_time_domain_sag", "Nonlinear response to a 3 % grid-voltage sag (shaded, 100 ms). Open loop at SCR 1.25 diverges and the run stops at |δω| = 10 Hz (a plant without limiters; not a physical prediction). Classical adaptive = VQLS statevector = gain schedules in this view (identical to plotting accuracy).", ["results/phaseF_timeseries.npz", "results/phaseF_time_domain_metrics.csv"])


# ------------------------------------------------------------------------------------------------ Fig 6: parameter trajectories
def fig6():
    J = json.load(open(RES + "phaseE_sequences_case2_case3.json")); M = json.load(open(RES + "phaseE_main.json"))
    n = len(J["classical"]); x = np.arange(n); lab = [f"{r['SCR']:g}" for r in J["classical"]]
    fig, ax = plt.subplots(1, 3, figsize=(7.2, 2.4))
    for key, (name, c, ls) in [("classical", ("Classical adaptive", "tab:red", "-")), ("vqls_exact", ("VQLS adaptive (statevector)", "tab:orange", "--"))]:
        ax[0].plot(x, [r["theta_after"][0] for r in J[key]], color=c, ls=ls, marker="o", ms=3, label=name)
        ax[1].plot(x, [r["theta_after"][1] for r in J[key]], color=c, ls=ls, marker="o", ms=3)
    nodes = M["schedule_8node"]["nodes"]; sc = [r["SCR"] for r in J["classical"]]
    ax[0].plot(x, np.interp(sc, [q["SCR"] for q in nodes], [q["K"] for q in nodes]), "g-.", marker="s", ms=2.5, label="Gain schedule (8 nodes)")
    ax[1].plot(x, np.interp(sc, [q["SCR"] for q in nodes], [q["phi_deg"] for q in nodes]), "g-.", marker="s", ms=2.5)
    ax[0].axhline(0.825, color="tab:blue", lw=0.8); ax[1].axhline(0.0, color="tab:blue", lw=0.8)
    ax[2].bar(x - 0.2, [r["iterations"] for r in J["classical"]], 0.4, color="tab:red", label="classical"); ax[2].bar(x + 0.2, [r["iterations"] for r in J["vqls_exact"]], 0.4, color="tab:orange", label="VQLS")
    for a, yl in zip(ax, ["K", "φ (deg)", "iterations (incl. final check)"]):
        a.set_xticks(x); a.set_xticklabels(lab, rotation=45); a.set_xlabel("SCR at each step of the sequence"); a.set_ylabel(yl)
    ax[0].legend(frameon=False)
    fig.tight_layout()
    save(fig, "fig06_adaptive_trajectories", "Controller parameters (K, φ) after each step of the Phase C SCR sequence 3.0→...→1.25→...→3.0 (offline/supervisory updates, warm-started). Horizontal blue line: fixed SSDC. Right: update iterations per step.", ["results/phaseE_sequences_case2_case3.json", "results/phaseE_main.json"])


# ------------------------------------------------------------------------------------------------ Fig 7: comparison
def fig7():
    ab = [r for r in rd("phaseF_ablation.csv") if r["SCR"] != "ALL"]
    names = ["A_fixed_SSDC", "B_classical_gain_only_adaptation", "C_classical_gain_phase_adaptation", "E_offline_gain_schedule_4node", "ref_open_loop"]
    short = {"A_fixed_SSDC": "Fixed", "B_classical_gain_only_adaptation": "Gain-only adaptive", "C_classical_gain_phase_adaptation": "Adaptive = VQLS = schedule*",
             "E_offline_gain_schedule_4node": "Schedule 4 nodes", "ref_open_loop": "Open loop"}
    col = {"A_fixed_SSDC": "tab:blue", "B_classical_gain_only_adaptation": "tab:purple", "C_classical_gain_phase_adaptation": "tab:red", "E_offline_gain_schedule_4node": "tab:green", "ref_open_loop": "grey"}
    scrs = sorted(set(float(r["SCR"]) for r in ab))
    fig, ax = plt.subplots(1, 4, figsize=(7.2, 2.4))
    for k, (key, yl) in enumerate([("zeta_P", "ζ_P"), ("zeta_C", "ζ_C"), ("peak_dP_pu", "peak |ΔP| (pu)"), ("settle_abs_0p002pu_after_clearing_s", "settling to 0.002 pu (s)")]):
        for i, nm in enumerate(names):
            vals = []
            for scr in scrs:
                r = [q for q in ab if q["ablation"] == nm and float(q["SCR"]) == scr][0][key]
                vals.append(float(r) if r not in ("", "nan") else np.nan)
            ax[k].bar(np.arange(len(scrs)) + (i - 2) * 0.16, vals, 0.16, color=col[nm], label=short[nm])
        ax[k].set_xticks(np.arange(len(scrs))); ax[k].set_xticklabels([f"{s:g}" for s in scrs]); ax[k].set_xlabel("SCR"); ax[k].set_ylabel(yl)
    h, l = ax[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=5, frameon=False)
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    save(fig, "fig07_fixed_vs_adaptive_vs_scheduled", "Modal damping and nonlinear sag metrics for open loop, fixed SSDC, gain-only adaptation, classical gain-and-phase adaptation (identical to the VQLS-statevector case and to the schedule to plotting accuracy) and the 4-node schedule. Open-loop ζ_P is the Phase A critical-mode damping; open loop at SCR 1.25 diverges (no settling value). * classical adaptive, VQLS statevector and 8-node schedule overlap.", ["results/phaseF_ablation.csv"])


# ------------------------------------------------------------------------------------------------ Fig 8: timing
def fig8():
    T = rd("phaseF_timing.csv")
    pick = [("classical_linear_solve(np.linalg.solve 2x2)", "SCR=1.5", "classical solve (np.linalg.solve)"),
            ("matrix_assembly(build_system)", "SCR=1.5", "matrix assembly"),
            ("objective_evaluation(1 VQLS cost = 6 circuits)", "SCR=1.5, exact", "VQLS cost eval, statevector"),
            ("objective_evaluation(1 VQLS cost = 6 circuits)", "SCR=1.5, shots, 4096 shots/circuit", "VQLS cost eval, 4096 shots"),
            ("vqls_solve_total(optimizer+reconstruction)", "SCR=1.5, exact, COBYLA", "VQLS total, statevector"),
            ("vqls_solve_total(optimizer+reconstruction)", "SCR=1.5, shots, 4096 shots/circuit, COBYLA", "VQLS total, 4096 shots"),
            ("quantum_circuit_preparation(build 6 parametric circuits)", "SCR=1.5", "circuit preparation")]
    lab, med, lo, hi = [], [], [], []
    for comp, cfg, nm in pick:
        r = [x for x in T if x["component"] == comp and x["config"] == cfg][0]
        lab.append(nm); med.append(float(r["median_s"])); lo.append(float(r["p25_s"])); hi.append(float(r["p75_s"]))
    fig, ax = plt.subplots(figsize=(6.0, 2.6))
    y = np.arange(len(lab))
    ax.barh(y, med, xerr=[np.array(med) - np.array(lo), np.array(hi) - np.array(med)], color="tab:blue", ecolor="k", error_kw=dict(lw=0.6))
    ax.set_yticks(y); ax.set_yticklabels(lab); ax.set_xscale("log"); ax.set_xlabel("wall-clock time (s), median and interquartile range"); ax.invert_yaxis()
    fig.tight_layout()
    save(fig, "fig08_computational_timing", "Measured wall-clock times for one controller-update system (SCR 1.5, baseline θ0), single process on the documented CPU (results/phaseF_environment.json). Classical LAPACK solve versus simulator-based VQLS: these are different tasks on a classical CPU and do not indicate hardware speed or scaling behaviour.", ["results/phaseF_timing.csv", "results/phaseF_environment.json"])


# ------------------------------------------------------------------------------------------------ Fig 9: robustness
def fig9():
    R = [r for r in rd("phaseF_robustness.csv") if r["kind"] == "modal" and r["failed"] != "True"]
    groups = ["PLL natural frequency [rad/s]", "Grid X/R", "Current-loop bandwidth [rad/s]", "Measurement filter cut-off [Hz]", "Controller delay [s]", "SCR estimate error (relative)"]
    if os.path.exists(RES + "phaseF_robust_fixed_eval.csv"):
        R = R + [dict(r, kind="modal") for r in rd("phaseF_robust_fixed_eval.csv") if r["kind"] == "robustness" and r["controller"] == "robust_fixed" and r["failed"] != "True"]
    ctrls = [("fixed_SSDC", "tab:blue", "Fixed (Phase B)", "-"), ("adaptive_or_scheduled_nominal", "tab:red", "Adaptive/scheduled (nominal design)", "-"), ("oracle_readapted", "tab:green", "Oracle re-design (exact perturbed plant)", "--"),
             ("gain_only", "tab:purple", "Gain-only", "-"), ("robust_fixed", "tab:brown", "Robust fixed (min-max)", "--"),
             ("adaptive_designed_for_SCR_est", "tab:red", "Adaptive, designed at wrong SCR", ":"), ("scheduled_4node_at_SCR_est", "tab:olive", "Schedule, evaluated at wrong SCR", "-.")]
    scr = 1.25
    fig, ax = plt.subplots(2, 6, figsize=(7.2, 3.4))
    for j, g in enumerate(groups):
        for i, key in enumerate(["zeta_P", "min_zeta_all"]):
            for cn, c, lab, lsty in ctrls:
                conv = {"PLL natural frequency [rad/s]": 1 / (2 * np.pi), "Current-loop bandwidth [rad/s]": 1 / (2 * np.pi), "Controller delay [s]": 1e3}.get(g, 1.0)
                sel = sorted([r for r in R if r["group"] == g and r["controller"] == cn and float(r["SCR"]) == scr], key=lambda r: float(r["value"]))
                if not sel: continue
                xs_ = [float(r["value"]) * conv for r in sel]; ys_ = [float(r[key]) for r in sel]
                ax[i, j].plot(xs_, ys_, marker="o", ms=2, color=c, label=lab, ls=lsty)
                sus = [(x_, y_) for x_, y_, r in zip(xs_, ys_, sel) if r.get("tracking_ok") != "True"]
                if sus: ax[i, j].plot([p[0] for p in sus], [p[1] for p in sus], "kx", ms=4, mew=0.8, label="mode tracking suspect")
            ax[i, j].axhline(0, color="k", lw=0.5)
        ax[0, j].set_title({"PLL natural frequency [rad/s]": "PLL natural freq. (Hz)", "Grid X/R": "grid X/R", "Current-loop bandwidth [rad/s]": "current-loop bw (Hz)",
                            "Measurement filter cut-off [Hz]": "filter cut-off (Hz)", "Controller delay [s]": "controller delay (ms)", "SCR estimate error (relative)": "SCR estimate error (rel.)"}[g], fontsize=6)
    ax[0, 0].set_ylabel("ζ_P"); ax[1, 0].set_ylabel("min ζ (all modes)")
    h, l = ax[0, 1].get_legend_handles_labels(); h2, l2 = ax[0, 5].get_legend_handles_labels()
    seen = set(); hh, ll = [], []
    for a_, b_ in zip(h + h2, l + l2):
        if b_ not in seen: seen.add(b_); hh.append(a_); ll.append(b_)
    from matplotlib.lines import Line2D
    if "mode tracking suspect" not in ll: hh.append(Line2D([], [], color="k", marker="x", ls="none", ms=4)); ll.append("mode tracking suspect")
    fig.legend(hh, ll, loc="lower center", ncol=4, frameon=False, fontsize=5.5)
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    save(fig, "fig09_robustness_scr125", "Linear-model robustness at SCR 1.25: damping of the PLL-originating mode (top) and the minimum damping over all oscillatory modes (bottom) when the true plant or controller differs from the nominal design model. x-axes: PLL natural frequency in Hz, X/R, current-loop bandwidth in Hz, filter cut-off in Hz, delay in ms, relative SCR-estimate error. Oracle points exist only for plant-side parameters. Designs are made on the nominal model; 'oracle' re-runs the design procedure on the exactly known perturbed plant, so it meets the targets by construction (value of exact plant information). Black crosses: points where the continuity tracking may have swapped mode labels (stability is judged on the full spectrum). Robust fixed: post-hoc min-max constant design (F report §7a).", ["results/phaseF_robustness.csv", "results/phaseF_robustness_config.json", "results/phaseF_robust_fixed_eval.csv"])


# ------------------------------------------------------------------------------------------------ Fig 10: solver error propagation
def fig10():
    P = rd("phaseE_solver_error_propagation.csv"); U = json.load(open(RES + "phaseE_model_uncertainty_reference.json"))
    solvers = ["exact"] + [f"sampled_{S}" for S in (1024, 4096, 16384, 65536, 262144, 1048576)]
    xs = [1] + [1024, 4096, 16384, 65536, 262144, 1048576]
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.7))
    for k, (key, lab, c) in enumerate([("dzP", "|Δζ_P| caused by solver error (one step, after trust-region scaling)", "tab:red"), ("dzC", "|Δζ_C| ...", "tab:blue")]):
        med, p95, mx = [], [], []
        for sv in solvers:
            v = np.abs([float(r[key]) for r in P if r["solver"] == sv]); med.append(np.median(v)); p95.append(np.percentile(v, 95)); mx.append(v.max())
        ax[0].plot(xs[1:], np.maximum(med[1:], 1e-12), "-o", ms=2.5, color=c, label=("ζ_P" if key == "dzP" else "ζ_C") + " median"); ax[0].plot(xs[1:], np.maximum(p95[1:], 1e-12), "--", color=c, label=("ζ_P" if key == "dzP" else "ζ_C") + " 95th pct")
        ax[0].axhline(max(med[0], 1e-12), color=c, lw=0.6, ls=":")
    ax[0].axhline(2e-3, color="k", lw=0.8); ax[0].text(1100, 2.4e-3, "acceptance tolerance 2e-3", fontsize=5.5)
    ax[0].set_xscale("log"); ax[0].set_yscale("log"); ax[0].set_xlabel("shots per circuit"); ax[0].set_ylabel("|Δζ| (solver vs classical update)")
    ax[0].legend(frameon=False, fontsize=5.5, ncol=2, loc="lower left"); ax[0].set_title("(a) one-step effect of solver error (dotted: statevector)")
    # (b) comparison with model-uncertainty scale
    names = sorted(set(u["perturbation"] for u in U)); vals = [max(abs(u["dzeta_P"]) for u in U if u["perturbation"] == n_) for n_ in names]
    ax[1].barh(range(len(names)), vals, color="tab:grey"); ax[1].set_yticks(range(len(names))); ax[1].set_yticklabels(names, fontsize=5.5); ax[1].set_xscale("log"); ax[1].xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax[1].axvline(2e-3, color="k", lw=0.8); ax[1].set_xlabel("max over SCR of |Δζ_P| at fixed θ"); ax[1].set_title("(b) scale of plant-model uncertainty")
    fig.tight_layout()
    save(fig, "fig10_solver_error_vs_model_uncertainty", "(a) Effect of VQLS solver error on the damping reached by one controller update (8 update systems × 30 seeds per solver), compared with the damping acceptance tolerance (2e-3). (b) For scale: change in ζ_P at fixed controller parameters under plant-model perturbations (SCR ±5/10 %, PLL bandwidth ±10 %, current-loop bandwidth ±10 %) on the descending Phase C sequence.", ["results/phaseE_solver_error_propagation.csv", "results/phaseE_model_uncertainty_reference.json"])


if __name__ == "__main__":
    which = sys.argv[1:] or ["1", "2", "3", "5", "6", "7", "8", "9", "10"]
    fns = {"1": fig1, "2": fig2, "3": fig3_4, "5": fig5, "6": fig6, "7": fig7, "8": fig8, "9": fig9, "10": fig10}
    for w in which:
        try: fns[w]()
        except FileNotFoundError as e: print("skipped fig", w, "missing data:", e)
    prev = []
    if os.path.exists(FIG + "FIGURE_MANIFEST.md") and which != ["1", "2", "3", "5", "6", "7", "8", "9", "10"]:
        pass
    with open(FIG + "FIGURE_MANIFEST.md", "w") as f:
        f.write("# Figure manifest (Phase D-F)\n\nEvery figure is generated by `src/make_figures.py` from saved data only.\n\n")
        for n, cap, data, script in MAN:
            f.write(f"## {n}\n- Script: `{script}`\n- Source data: {', '.join('`' + d + '`' for d in data)}\n- Caption: {cap}\n- Files: `figures/{n}.png`, `figures/{n}.pdf`\n\n")
    print("figures:", [m[0] for m in MAN])

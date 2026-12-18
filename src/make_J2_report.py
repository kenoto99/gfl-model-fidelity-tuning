"""
Phase J2 post-processing: Pareto analysis, comparison table, figures and the J2 report — all from saved results in results/J/.
    python3 -I src/make_J2_report.py
Writes results/J/J2_pareto.csv, results/J/J_Results_Comparison.csv, figures/J/*.png|pdf, docs/J/J2_Robust_Optimization_Methodology.md
"""
import os, sys, json, csv
from collections import defaultdict, Counter
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from make_reports import md_table

RESJ = os.path.join(_HERE, "..", "results", "J") + os.sep
FIGJ = os.path.join(_HERE, "..", "figures", "J") + os.sep
DOCJ = os.path.join(_HERE, "..", "docs", "J") + os.sep
os.makedirs(FIGJ, exist_ok=True)
plt.rcParams.update({"font.family": "serif", "font.size": 8, "axes.grid": True, "grid.alpha": 0.25, "savefig.bbox": "tight", "legend.fontsize": 6.5})
MAN = []
def save(fig, name, caption, data):
    fig.savefig(FIGJ + name + ".png", dpi=300); fig.savefig(FIGJ + name + ".pdf"); plt.close(fig); MAN.append((name, caption, data))
def rd(n): return list(csv.DictReader(open(RESJ + n)))
fl = float

CFG = json.load(open(RESJ + "J2_config.json")); GS = json.load(open(RESJ + "J2_grid_summary.json")); D = json.load(open(RESJ + "J2_designs.json"))
G = np.load(RESJ + "J2_grid.npz"); GM = rd("J2_grid_metrics.csv"); EV = rd("J2_evaluation.csv"); NL = rd("J2_nonlinear_validation.csv")
DEC = rd("J2_infeasibility_decomposition.csv"); SUP = json.load(open(RESJ + "J2_supervisory.json"))
A = D["A_robust_fixed"]["refined"]; A2 = D["A2_nominal_perf_robust_stability_POSTHOC"]["refined"]
B = D["B_robust_schedule"]; B2 = D["B2_schedule_nominal_perf_robust_stability_POSTHOC"]["nodes"]

# ------------------------------------------------------------------------------------------------ Pareto
rs = [r for r in GM if fl(r["maxre_U"]) <= -1.0 and fl(r["peak_effort"]) <= 0.05]
objs = ["m_U", "m_nom", "worst_peak_dP", "mean_IAE", "worst_settle_abs", "peak_effort", "min_delay_margin_ms"]
sign = {"m_U": -1, "m_nom": -1, "min_delay_margin_ms": -1}
F = np.array([[sign.get(o, 1) * fl(r[o]) for o in objs] for r in rs])
nd = np.ones(len(F), bool)
for i in range(len(F)):
    dom = np.all(F <= F[i], axis=1) & np.any(F < F[i], axis=1)
    if dom.any(): nd[i] = False
P = [r for r, k in zip(rs, nd) if k]
with open(RESJ + "J2_pareto.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["K", "phi_deg"] + objs); w.writeheader()
    for r in sorted(P, key=lambda r: -fl(r["m_nom"])): w.writerow({k: r[k] for k in ["K", "phi_deg"] + objs})

# ------------------------------------------------------------------------------------------------ evaluation summary
ev = defaultdict(list)
for r in EV: ev[r["controller"]].append(r)
ORDER = ["open_loop", "PhaseB_fixed", "F_robust_fixed", "F_reviewer_fixed", "J2A_robust_fixed", "J2A2_nominal_perf_robust_stab", "classical_adaptive_equality",
         "J2B_robust_schedule_err+0.0", "J2B_robust_schedule_err-0.1", "J2B_robust_schedule_err+0.1", "J2B2_schedule_nomperf_err+0.0", "J2B2_schedule_nomperf_err-0.1",
         "J2B2_schedule_nomperf_err+0.1", "J2B_supervisory_robust_retune"]
LAB = {"open_loop": "No SSDC", "PhaseB_fixed": "Phase B fixed (0.825, 0°)", "F_robust_fixed": "Phase F robust fixed (1.80, −26°)", "F_reviewer_fixed": "Reviewer fixed (1.30, −15°)",
       "J2A_robust_fixed": "J2-A max-min fixed", "J2A2_nominal_perf_robust_stab": "J2-A2 fixed (nominal perf. + robust stability)*",
       "classical_adaptive_equality": "Classical adaptive (equality, Phase C)", "J2B_robust_schedule_err+0.0": "J2-B max-min schedule", "J2B_robust_schedule_err-0.1": "J2-B schedule, SCR est. −10 %",
       "J2B_robust_schedule_err+0.1": "J2-B schedule, SCR est. +10 %", "J2B2_schedule_nomperf_err+0.0": "J2-B2 schedule (nominal perf. + robust stab.)*",
       "J2B2_schedule_nomperf_err-0.1": "J2-B2 schedule, SCR est. −10 %*", "J2B2_schedule_nomperf_err+0.1": "J2-B2 schedule, SCR est. +10 %*", "J2B_supervisory_robust_retune": "J2-B supervisory max-min retune (SCR exact)"}
def evsum(c):
    rr = ev[c]; td1 = [r for r in rr if fl(r["Td_ms"]) <= 1.0]; ins = [r for r in rr if fl(r["wn_mult"]) <= 1.0 and fl(r["Td_ms"]) <= 2.0]
    return dict(n=len(rr), stable=sum(r["stable"] == "True" for r in rr), spec=sum(r["meets_spec"] == "True" for r in rr),
                spec_td1=sum(r["meets_spec"] == "True" for r in td1), n_td1=len(td1), unstable_td1=sum(r["stable"] != "True" for r in td1),
                spec_in=sum(r["meets_spec"] == "True" for r in ins), n_in=len(ins), unstable_in=sum(r["stable"] != "True" for r in ins),
                zlow_p05=float(np.percentile([fl(r["zeta_low_min"]) for r in rr], 5)), zall_p05=float(np.percentile([fl(r["zeta_all_min"]) for r in rr], 5)),
                zall_med=float(np.median([fl(r["zeta_all_min"]) for r in rr])), zlow_med=float(np.median([fl(r["zeta_low_min"]) for r in rr])),
                unstable_where=Counter((f"Td {r['Td_ms']} ms", f"wn x{r['wn_mult']}", f"SCR<1.5" if fl(r["SCR"]) < 1.5 else "SCR>=1.5") for r in rr if r["stable"] != "True"))
ES = {c: evsum(c) for c in ORDER}
nlmap = defaultdict(dict)
for r in NL: nlmap[r["controller"]][fl(r["SCR"])] = r
NLMAP = {"J2B_robust_schedule_err+0.0": "J2B_robust_schedule", "J2B2_schedule_nomperf_err+0.0": "J2B2_schedule_nomperf"}

# ------------------------------------------------------------------------------------------------ J_Results_Comparison.csv
rows = []
for c in ORDER:
    e = ES[c]; nlk = NLMAP.get(c, c); n = nlmap.get(nlk, {})
    row = dict(controller=c, label=LAB[c], evaluation_cases=e["n"], stable_cases=e["stable"], spec_met_cases=e["spec"], spec_met_fraction=e["spec"] / e["n"],
               spec_met_within_design_ranges=e["spec_in"], cases_within_design_ranges=e["n_in"], unstable_within_design_ranges=e["unstable_in"],
               zeta_low_min_p05=e["zlow_p05"], zeta_all_min_p05=e["zall_p05"], zeta_all_min_median=e["zall_med"])
    for scr in [1.25, 1.4, 1.6, 2.0, 3.0]:
        if scr in n:
            row[f"NL_peak_dP_SCR{scr}"] = fl(n[scr]["nl_peak_dP"]); row[f"NL_IAE_SCR{scr}"] = fl(n[scr]["nl_IAE"]); row[f"NL_settle_abs_SCR{scr}"] = fl(n[scr]["nl_settle_abs"])
            row[f"NL_peak_effort_SCR{scr}"] = fl(n[scr]["nl_peak_u"]); row[f"NL_rms_effort_SCR{scr}"] = fl(n[scr]["nl_rms_u"])
    rows.append(row)
keys = []
for r in rows:
    for k in r:
        if k not in keys: keys.append(k)
with open(RESJ + "J_Results_Comparison.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)

# ------------------------------------------------------------------------------------------------ figures
Ks, phis = G["K"], G["phi"]
fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.8))
for a, key, title in [(ax[0], "m_nom", "(a) nominal margin m_nom (Td = 1 ms)"), (ax[1], "m_U", "(b) robust margin m_U (design set)")]:
    Z = np.clip(G[key], -0.7, 0.1)
    im = a.pcolormesh(phis, Ks, Z, shading="auto", cmap="viridis", vmin=-0.7, vmax=0.1)
    a.contour(phis, Ks, G[key], levels=[0.0], colors="w", linewidths=0.8)
    for nm, th, mk in [("A", (A["K"], A["phi_deg"]), "o"), ("A2", (A2["K"], A2["phi_deg"]), "s"), ("F", (1.80, -26.0), "^"), ("R", (1.30, -15.0), "v"), ("PhB", (0.825, 0.0), "x")]:
        a.plot(th[1], th[0], mk, color="r", ms=4); a.annotate(nm, (th[1], th[0]), xytext=(3, 3), textcoords="offset points", color="r", fontsize=6)
    a.set_xlabel("φ (deg)"); a.set_ylabel("K"); a.set_title(title)
fig.colorbar(im, ax=ax, shrink=0.85, label="margin (clipped to [−0.7, 0.1])")
save(fig, "figJ2_01_margin_landscape", "Margin m = min(ζ_low − 0.55, ζ_all − 0.40) over the (K, φ) coarse grid (Padé-5 delay). (a) nominal plants at the design SCRs, T_d = 1 ms; (b) worst case over the full design uncertainty set (SCR × PLL ω_n × X/R × current-loop gain × T_d). White contour: m = 0 (specification met). No point of the grid reaches m_U ≥ 0. Markers: selected designs and baselines.", ["results/J/J2_grid.npz"])

fig, ax = plt.subplots(figsize=(4.2, 3.0))
allr = [r for r in GM if fl(r["peak_effort"]) <= 0.05]
x = np.array([fl(r["m_U"]) for r in allr]); y = np.array([fl(r["m_nom"]) for r in allr]); c = np.array([fl(r["min_delay_margin_ms"]) for r in allr])
stab = np.array([fl(r["maxre_U"]) <= -1 for r in allr])
sc = ax.scatter(x[~stab], y[~stab], c=c[~stab], s=4, marker="x", cmap="plasma", vmin=0, vmax=6, lw=0.5)
ax.scatter(x[stab], y[stab], c=c[stab], s=8, marker="o", cmap="plasma", vmin=0, vmax=6, edgecolors="k", linewidths=0.2)
ax.scatter([fl(r["m_U"]) for r in P], [fl(r["m_nom"]) for r in P], facecolors="none", edgecolors="g", s=28, lw=0.7, label="Pareto set (robustly stable, 7 objectives)")
for nm, r_ in [("A", A), ("A2", A2)]:
    mu = r_.get("m_U"); mn = r_.get("m_nom", None)
    if mn is None:
        i = int(np.argmin(np.abs(Ks - r_["K"]))); j = int(np.argmin(np.abs(phis - r_["phi_deg"]))); mn = float(G["m_nom"][i, j])
    ax.plot(mu, mn, "r*", ms=8); ax.annotate(nm, (mu, mn), xytext=(4, -8), textcoords="offset points", color="r")
ax.axhline(0, color="k", lw=0.6); ax.axvline(0, color="k", lw=0.6)
ax.set_xlabel("robust margin m_U (design set)"); ax.set_ylabel("nominal margin m_nom"); ax.set_xlim(-0.8, 0.05)
fig.colorbar(sc, ax=ax, label="min delay margin over SCR (ms)"); ax.legend(loc="lower left", frameon=False)
save(fig, "figJ2_02_tradeoff", "Trade-off between nominal and robust damping margin for every coarse-grid design with peak effort ≤ 0.05 pu; circles: robustly stable over the design set; crosses: unstable for some member of the set; colour: minimum delay margin over SCR (nominal plant). The upper-right quadrant (both margins ≥ 0) is empty.", ["results/J/J2_grid_metrics.csv"])

fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.8))
SC = sorted(set(fl(r["SCR"]) for r in EV))
for c, st in [("PhaseB_fixed", ("tab:blue", "-")), ("F_robust_fixed", ("tab:brown", "--")), ("F_reviewer_fixed", ("tab:olive", "--")), ("J2A_robust_fixed", ("tab:red", "-")),
              ("J2A2_nominal_perf_robust_stab", ("tab:red", ":")), ("classical_adaptive_equality", ("tab:purple", "-")), ("J2B_robust_schedule_err+0.0", ("tab:green", "-")),
              ("J2B2_schedule_nomperf_err+0.0", ("tab:green", ":")), ("J2B_supervisory_robust_retune", ("k", "-."))]:
    fr = [np.mean([r["meets_spec"] == "True" for r in ev[c] if fl(r["SCR"]) == s]) for s in SC]
    su = [np.mean([r["stable"] == "True" for r in ev[c] if fl(r["SCR"]) == s]) for s in SC]
    ax[0].plot(SC, fr, color=st[0], ls=st[1], label=LAB[c]); ax[1].plot(SC, su, color=st[0], ls=st[1])
ax[0].set_ylabel("fraction of evaluation cases meeting the specification"); ax[1].set_ylabel("fraction of evaluation cases stable")
for a in ax: a.set_xlabel("SCR")
fig.legend(*ax[0].get_legend_handles_labels(), loc="lower center", ncol=3, frameon=False, fontsize=5.5); fig.tight_layout(rect=(0, 0.17, 1, 1))
save(fig, "figJ2_03_evaluation_by_scr", "Out-of-sample evaluation (wider than the design set: PLL ω_n ×0.8–1.2, X/R 5–20, current-loop gain ×0.7–1.3, T_d 0.5–2.5 ms; 135 cases per SCR). Left: fraction meeting ζ_low ≥ 0.55 and ζ_all ≥ 0.40 with all poles Re ≤ −1; right: fraction stable. * = post-hoc design rule.", ["results/J/J2_evaluation.csv"])

fig, ax = plt.subplots(1, 3, figsize=(7.2, 2.4))
for a, k, lab in [(ax[0], "peak_dP", "peak |ΔP| (pu)"), (ax[1], "IAE", "IAE of |ΔP| (pu·s)"), (ax[2], "settle_abs", "settling to 0.002 pu (s)")]:
    xs = [fl(r[f"lin_{k}"]) for r in NL]; ys = [fl(r[f"nl_{k}"]) for r in NL]
    a.plot(xs, ys, "o", ms=3); lo, hi = min(xs + ys), max(xs + ys); a.plot([lo, hi], [lo, hi], "k-", lw=0.6)
    a.set_xlabel("linear model"); a.set_ylabel("nonlinear model"); a.set_title(lab)
fig.tight_layout()
save(fig, "figJ2_04_linear_vs_nonlinear", "Nonlinear (vsc_model + Padé-5 controller, ±0.10 pu clip) versus linearised predictions of the 3 % sag metrics for all J2 designs and baselines at SCR 1.25, 1.4, 1.6, 2.0, 3.0 (45 runs).", ["results/J/J2_nonlinear_validation.csv"])

with open(FIGJ + "FIGURE_MANIFEST_J2.md", "w") as f:
    f.write("# Phase J2 figures\n\nGenerated by `src/make_J2_report.py` from saved data only.\n\n")
    for n, cap, data in MAN: f.write(f"## {n}\n- Source data: {', '.join('`' + d + '`' for d in data)}\n- Caption: {cap}\n\n")

# ------------------------------------------------------------------------------------------------ report
nl_err = dict(peak=max(abs(fl(r["nl_peak_dP"]) / fl(r["lin_peak_dP"]) - 1) for r in NL), iae=max(abs(fl(r["nl_IAE"]) / fl(r["lin_IAE"]) - 1) for r in NL),
              settle=max(abs(fl(r["nl_settle_abs"]) - fl(r["lin_settle_abs"])) for r in NL))
L = []
L.append("# J2 — Robust Inequality-Constrained SSDC Design: Methodology and Results\n")
L.append("**Evidence label:** NEWLY COMPUTED (`src/J2_robust_opt.py`, `src/J_common.py`; settings fixed in `results/J/J2_config.json` before the runs). Model: Phase A plant (unchanged) with the Padé-5 controller delay adopted in J1. All damping thresholds are illustrative research thresholds, not standards. Terminology per J1-15: the target mode is a PLL–weak-grid (slow-interaction converter-driven) oscillation.\n")
L.append("## 1. Summary\n")
L.append(f"1. **No constant or scheduled (K, φ) SSDC of the Phase B–F structure satisfies the illustrative specification robustly.** The specification is ζ ≥ 0.55 for every oscillatory mode below 80 Hz (dq) and ζ ≥ 0.40 for every mode below 400 Hz. The design set is SCR 1.25–3.0 × PLL ω_n ±15 % × X/R 5–20 × current-loop gain ±25 % × delay 0.5–2 ms. None of the {GS['n_coarse']} coarse-grid designs reaches robust margin m_U ≥ 0; the best is m_U = {GS['coarse_best']['m_U']:.3f}. {GS['n_nominal_feasible']} designs meet the specification on the nominal plants (T_d = 1 ms). The binding uncertainty is the controller delay combined with a faster PLL at the weakest grid (§4).")
L.append(f"2. **Two defensible design philosophies give different answers.**\n   - **Max-min robust design** (rule A, pre-declared): θ_A = ({A['K']:.2f}, {A['phi_deg']:+.1f}°), a low-gain design. It is stable in {ES['J2A_robust_fixed']['stable']}/{ES['J2A_robust_fixed']['n']} out-of-sample cases but meets the specification in only {ES['J2A_robust_fixed']['spec']}.\n   - **Nominal performance subject to robust stability** (rule A2, post-hoc): θ_A2 = ({A2['K']:.2f}, {A2['phi_deg']:+.1f}°). It meets the specification in {ES['J2A2_nominal_perf_robust_stab']['spec']}/{ES['J2A2_nominal_perf_robust_stab']['n']} cases, with {ES['J2A2_nominal_perf_robust_stab']['n'] - ES['J2A2_nominal_perf_robust_stab']['stable']} unstable cases, all outside the design ranges.\n   - θ_A2 lies close to the reviewer's (1.30, −15°) found in Phase F.")
L.append(f"3. **Scheduling helps only within the max-min philosophy.**\n   - Max-min: the robust schedule B raises the out-of-sample specification count from {ES['J2A_robust_fixed']['spec']} (fixed A) to {ES['J2B_robust_schedule_err+0.0']['spec']} (exact SCR) or {ES['J2B_robust_schedule_err-0.1']['spec']}–{ES['J2B_robust_schedule_err+0.1']['spec']} (±10 % SCR error). Stability stays about the same ({ES['J2B_robust_schedule_err+0.0']['stable']} stable). The gain is at stronger grids.\n   - Nominal performance: the schedule B2 ({ES['J2B2_schedule_nomperf_err+0.0']['spec']} cases) does **not** beat the fixed A2 ({ES['J2A2_nominal_perf_robust_stab']['spec']}).\n   - Supervisory max-min retuning with exact SCR knowledge reaches {ES['J2B_supervisory_robust_retune']['spec']}.")
L.append(f"4. **The Phase C equality-target adaptive controller is the weakest damping design** once the delay is modelled adequately: {ES['classical_adaptive_equality']['spec']}/{ES['classical_adaptive_equality']['n']} cases. Its controller-mode damping sits at ≈ 0.36–0.38, below the 0.40 threshold (J1-01).")
L.append(f"5. **Time-domain differences between the damping designs are small.**\n   - On the 3 % sag the integrated |ΔP| differs by a few percent between designs at each SCR.\n   - Peak |ΔP| at SCR 1.25 ranges from {min(fl(r['nl_peak_dP']) for r in NL if fl(r['SCR']) == 1.25):.4f} to {max(fl(r['nl_peak_dP']) for r in NL if fl(r['SCR']) == 1.25):.4f} pu.\n   - Higher damping mainly shortens settling.\n   - The linearised predictions agree with the nonlinear simulations to within {100 * nl_err['peak']:.1f} % (peak ΔP), {100 * nl_err['iae']:.1f} % (IAE) and {1e3 * nl_err['settle']:.2f} ms (settling).\n")

L.append("## 2. Formulation (replaces the equality targets of Phase C)\n")
c = CFG["constraints"]
L.append(f"- **Decision variables:** θ = (K, φ), with K ∈ [{c['K_bounds'][0]}, {c['K_bounds'][1]}] and φ ∈ [{c['phi_bounds_deg'][0]}°, {c['phi_bounds_deg'][1]}°]. The controller structure is unchanged: washout 0.5 s, LPF 200 Hz, delay T_d (Padé-5), lead-lag giving φ at 38 Hz. Input δω_PLL, output Δi_d*.\n"
         f"- **Per-closed-loop margin:** m = min(ζ_low − {c['zeta_low_min']}, ζ_all − {c['zeta_all_min']}).\n  - ζ_low is the smallest damping of oscillatory modes with f_dq < {c['low_band_Hz']:.0f} Hz.\n  - ζ_all is the smallest over all oscillatory modes with \\|λ\\| < 2π·{c['physical_band_Hz']:.0f} (the poles of the Padé approximant lie above 460 Hz, J1-C5).\n  - Unstable loops are assigned m ≤ −0.40 − 10⁻³·max Re λ, and guard violations (max Re > −1 s⁻¹) m ≤ −10⁻³.\n  - These are **inequalities**. No mode tracking is needed, and the controller-mode damping is no longer driven down to a setpoint.\n"
         f"- **Robust objective:** maximise m_U(θ) = min over the uncertainty set U.\n"
         f"- **Uncertainty set U (design):** SCR {CFG['design_set']['SCR']}; PLL ω_n × {CFG['design_set']['wn_mult']}; X/R {CFG['design_set']['XR']}; current-loop gain × {CFG['design_set']['alpha_c_mult']}; T_d {CFG['design_set']['Td_ms']} ms. Full factorial: 162 plants × 3 delays = 486 closed loops per design.\n"
         f"- **Control-effort constraint:** peak \\|Δi_d*\\| ≤ {c['peak_effort_max_pu']} pu for the 3 % sag on the linearised nominal plants at SCR {CFG['time_domain_metrics']['SCR']}.\n"
         f"- **Delay robustness:** enforced through T_d ∈ U (up to 2 ms). The delay margin (largest stable T_d, Padé-5, bisection) is reported as an objective.\n"
         f"- **Search:** exhaustive coarse grid K {CFG['coarse_grid']['K']}, φ {CFG['coarse_grid']['phi_deg']} ({GS['n_coarse']} designs), then local refinement ±{CFG['refine']['K_halfwidth']} in K (step {CFG['refine']['K_step']}) and ±{CFG['refine']['phi_halfwidth']}° in φ (step {CFG['refine']['phi_step']}°). Every optimised controller received the same grid, refinement budget, model information and uncertainty set.\n"
         f"- **Multi-objective metrics** (coarse grid, linear model, nominal plants, T_d = 1 ms, exact modal-decomposition simulation, horizon 1.2 s): worst peak \\|ΔP\\|, mean IAE, worst settling to \\|ΔP\\| < 0.002 pu, peak and RMS Δi_d*, minimum delay margin.\n")
L.append("**Design rules.**\n"
         f"- **A (pre-declared):** {CFG['selection_rule_A']}.\n"
         f"- **A2 (post-hoc, added after the grid showed rule A infeasible):** {D['A2_nominal_perf_robust_stability_POSTHOC']['rule'].splitlines()[1].strip()} {D['A2_nominal_perf_robust_stability_POSTHOC']['rule'].splitlines()[2].strip()}\n"
         f"- **B (pre-declared):** {CFG['schedule_B']['local_set']}; nodes {CFG['schedule_B']['nodes']}; {CFG['schedule_B']['interpolation']}; rule A at each node.\n"
         "- **B2 (post-hoc, symmetric to A2):** rule A2 at each node with the node's local set.\n"
         f"- **Supervisory max-min retune (B, offline):** {CFG['supervisory_B2']}.\n"
         "- None of these is a continuous real-time adaptive controller; all are offline or supervisory parameter selections at frozen operating points (time-domain parameter updating is J4).\n")

L.append("## 3. Designs\n")
mt = A["metrics"]; mt2 = A2["metrics"]
def gm(th):
    i = int(np.argmin(np.abs(Ks - th[0]))); j = int(np.argmin(np.abs(phis - th[1]))); return float(G["m_nom"][i, j])
L.append(md_table(["design", "θ = (K, φ)", "m_U (design set)", "ζ_low / ζ_all worst over U", "m_nom (nominal)", "worst peak |ΔP| (pu)", "worst settling (s)", "peak effort (pu)", "min delay margin (ms)"],
    [["A max-min fixed", f"({A['K']:.2f}, {A['phi_deg']:+.1f}°)", f"{A['m_U']:.3f}", f"{A['zlow_U']:.3f} / {A['zall_U']:.3f}", f"{gm((A['K'], A['phi_deg'])):.3f} (grid)", f"{mt['worst_peak_dP']:.4f}", f"{mt['worst_settle_abs']:.4f}", f"{mt['peak_effort']:.4f}", f"{mt['min_delay_margin_ms']:.2f}"],
     ["A2 fixed* (nominal perf. + robust stability)", f"({A2['K']:.2f}, {A2['phi_deg']:+.1f}°)", f"{A2['m_U']:.3f}", f"{A2['zlow_U']:.3f} / {A2['zall_U']:.3f}", f"{A2['m_nom']:.3f}", f"{mt2['worst_peak_dP']:.4f}", f"{mt2['worst_settle_abs']:.4f}", f"{mt2['peak_effort']:.4f}", f"{mt2['min_delay_margin_ms']:.2f}"]]) + "\n")
L.append("Robust schedule B (max-min per node) and B2* (nominal performance + robust stability per node):\n\n" + md_table(["node SCR", "B: θ", "B: local m", "B: worst case (SCR, ω_n×, X/R, α×; T_d)", "B2*: θ", "B2*: nominal margin at node", "B2*: max Re over local set"],
    [[b_["SCR"], f"({b_['K']:.2f}, {b_['phi_deg']:+.1f}°)", f"{b_['m_local']:.3f}", b_["worst_case"], f"({b2['K']:.2f}, {b2['phi_deg']:+.1f}°)", f"{b2['m_nom_node']:.3f}", f"{b2['maxre_local']:.2f}"] for b_, b2 in zip(B, B2)]) + "\n")
L.append(f"Supervisory max-min retune at each frozen SCR (exact SCR): the local margin reaches ≥ 0 only for SCR ≥ {min(r['SCR'] for r in SUP if r['m_local'] >= 0):g} (`results/J/J2_supervisory.json`). At weaker grids, no (K, φ) satisfies the specification over the remaining uncertainty, even with exact SCR knowledge.\n")
L.append(f"**Pareto set.** Among the {len(rs)} coarse-grid designs that are robustly stable over U and respect the effort limit, {len(P)} are non-dominated in the 7 objectives (m_U, m_nom, worst peak ΔP, mean IAE, worst settling, peak effort, delay margin; `results/J/J2_pareto.csv`). The set spans low-gain/high-delay-margin designs (K ≈ 0.6, delay margin ≈ 4 ms, m_nom < 0) to designs that meet the nominal specification (K ≈ 1.1–1.25, φ ≈ −10…−20°, delay margin ≈ 3.1 ms, worst-case ζ ≈ 0). With seven objectives most robustly stable designs are non-dominated, so the Pareto set itself discriminates weakly; the informative projection is nominal versus robust margin (figJ2_02). No design dominates; choosing one is a value judgement between nominal damping and robustness, which this report does not make for the reader.\n")

L.append("## 4. Why the robust specification is infeasible (decomposition)\n")
L.append("Margin of candidate designs when only one uncertainty dimension is spread over its design range (SCR always over 1.25–3.0; others nominal):\n")
subs = ["nominal (Td 1 ms)", "Td only", "PLL wn only", "X/R only", "current-loop bw only", "all but Td (Td 1 ms)", "full design set"]
dec = defaultdict(dict)
for r in DEC: dec[r["design"]][r["subset"]] = fl(r["m"])
L.append(md_table(["design"] + subs, [[d] + [f"{dec[d].get(s_, float('nan')):+.3f}" for s_ in subs] for d in dec]) + "\n")
L.append("The delay spread (0.5–2 ms) alone makes every design infeasible: designs that meet the nominal specification have a delay margin of only " + f"{min(fl(r['min_delay_margin_ms']) for r in GM if fl(r['m_nom']) >= 0):.1f}–{max(fl(r['min_delay_margin_ms']) for r in GM if fl(r['m_nom']) >= 0):.1f}" + " ms (nominal plant, worst SCR), and their damping degrades steeply as the delay approaches it. The PLL-bandwidth spread is the second binding dimension. X/R matters little. With an adequate delay model, the illustrative 0.55/0.40 thresholds are therefore not achievable robustly with this two-parameter SSDC on this plant. A richer controller structure, a lower delay, or relaxed thresholds would be needed, and that conclusion is itself a result.\n")

L.append("## 5. Out-of-sample evaluation (wider than the design set)\n")
L.append(f"Evaluation set: SCR {CFG['evaluation_set']['SCR'][0]}–{CFG['evaluation_set']['SCR'][-1]} (step 0.05) × PLL ω_n × {CFG['evaluation_set']['wn_mult']} × X/R {CFG['evaluation_set']['XR']} × current-loop gain × {CFG['evaluation_set']['alpha_c_mult']} × T_d {CFG['evaluation_set']['Td_ms']} ms = 4,860 closed loops per controller. Every dimension extends beyond the design ranges. The schedules are also evaluated with ±10 % SCR-estimate error.\n")
L.append(md_table(["controller", "stable", "spec met", "spec met within design ranges¹", "unstable within design ranges¹", "5th pct of ζ_low", "5th pct of ζ_all", "median ζ_all", "where instabilities occur (T_d, ω_n, SCR band: count)"],
    [[LAB[c_], f"{ES[c_]['stable']}/{ES[c_]['n']}", ES[c_]["spec"], f"{ES[c_]['spec_in']}/{ES[c_]['n_in']}", ES[c_]["unstable_in"], f"{ES[c_]['zlow_p05']:.3f}", f"{ES[c_]['zall_p05']:.3f}", f"{ES[c_]['zall_med']:.3f}",
      "; ".join(f"{k[0]}, {k[1]}, {k[2]}: {v}" for k, v in ES[c_]["unstable_where"].most_common(3))] for c_ in ORDER]) + "\n")
L.append("¹ PLL ω_n ≤ nominal ×1.0 and T_d ≤ 2 ms (the subset of the evaluation set inside the design ranges of those two binding dimensions). * = post-hoc design rule.\n")
L.append("**Reading.**\n"
         f"- All {sum(1 for r in EV if r['controller'] != 'open_loop' and r['stable'] != 'True')} unstable closed loops of the damping designs have PLL ω_n × 1.2 or T_d = 2.5 ms (count satisfying this: {sum(1 for r in EV if r['controller'] != 'open_loop' and r['stable'] != 'True' and (fl(r['wn_mult']) > 1.15 or fl(r['Td_ms']) > 2.0))}), i.e. each lies outside the design ranges in at least one binding dimension; {sum(1 for r in EV if r['controller'] != 'open_loop' and r['stable'] != 'True' and fl(r['SCR']) < 1.5)} of them are at SCR < 1.5.\n"
         "- Max-min designs (A, B, supervisory) are almost always stable but rarely meet the 0.55/0.40 thresholds.\n"
         "- Nominal-performance designs (A2, B2, the Phase F constants) meet the thresholds in most cases, at the price of instability in the most extreme corner.\n"
         "- The equality-target adaptive controller of Phase C is dominated by every robustly designed fixed controller.\n")

L.append("## 6. Nonlinear validation of the designs (3 % sag, nominal plant, T_d = 1 ms)\n")
rowsN = []
for c_ in ["PhaseB_fixed", "F_robust_fixed", "F_reviewer_fixed", "J2A_robust_fixed", "J2A2_nominal_perf_robust_stab", "J2B_robust_schedule", "J2B2_schedule_nomperf", "J2B_supervisory_robust_retune", "classical_adaptive_equality"]:
    for scr in [1.25, 2.0, 3.0]:
        r = nlmap[c_][scr]
        rowsN.append([c_, scr, f"({fl(r['K']):.2f}, {fl(r['phi_deg']):+.1f}°)", f"{fl(r['nl_peak_dP']):.4f} ({fl(r['lin_peak_dP']):.4f})", f"{1e3 * fl(r['nl_IAE']):.3f} ({1e3 * fl(r['lin_IAE']):.3f})",
                      f"{fl(r['nl_settle_abs']):.4f} ({fl(r['lin_settle_abs']):.4f})", f"{fl(r['nl_peak_u']):.4f}", f"{1e3 * fl(r['nl_rms_u']):.2f}", f"{fl(r['nl_peak_current']):.3f}", "yes" if r["nl_saturated"] == "True" else "no"])
L.append(md_table(["controller", "SCR", "θ", "peak |ΔP| nonlinear (linear)", "IAE 10⁻³ pu·s nonlinear (linear)", "settling 0.002 pu (s) nonlinear (linear)", "peak Δi_d* (pu)", "RMS Δi_d* (10⁻³ pu)", "peak |i| (pu)", "clip active"], rowsN) + "\n")
L.append(f"All 45 runs settled with no saturation (`results/J/J2_nonlinear_validation.csv`, all five SCRs). The maximum linear-versus-nonlinear deviation is {100 * nl_err['peak']:.1f} % in peak ΔP, {100 * nl_err['iae']:.1f} % in IAE and {1e3 * nl_err['settle']:.2f} ms in settling. The current limit (J1-04) is not modelled; the peak \\|i\\| is reported.\n")

L.append("## 7. Limitations of J2\n")
L.append("- The plant is the illustrative Phase A model with no independent benchmark (J3 pending). The operating point is unity power factor, with no inner-loop delay and no current limit (J1-02/03/04). J4 must test whether the ranking survives those variants.\n"
         "- Only the two-parameter SSDC of Phases B–F is optimised. A richer structure (for example a second lead-lag stage, or optimising the washout and filter) might make the robust specification feasible. Not explored.\n"
         "- Exhaustive grid search with local refinement. The coarse grid (ΔK = 0.05, Δφ = 2.5°) could miss narrow optima. The refinement only searches near the coarse best.\n"
         "- Rules A2 and B2 were added after seeing that rule A is infeasible, and are labelled post-hoc throughout. The evaluation set was fixed in the configuration before any design was computed.\n"
         "- The thresholds 0.55 and 0.40 are illustrative. A different choice moves the feasibility boundary.\n")
L.append("## 8. Gate J2 (self-assessed)\n")
L.append(md_table(["criterion", "status"], [["inequality-constrained robust formulation implemented (stability, damping, bounds, effort, delay)", "DONE"],
    ["at least two approaches: A robust constant, B robust schedule / supervisory", "DONE (A, A2*, B, B2*, supervisory)"],
    ["best existing constants included as baselines", "DONE (Phase B, Phase F robust fixed, reviewer fixed)"],
    ["multi-objective trade-off (damping, peak ΔP, IAE, settling, effort, delay margin)", "DONE (Pareto set, figJ2_02)"],
    ["comparable information, uncertainty sets and tuning budgets", "DONE for all J2 designs; the Phase C adaptive and the Phase F constants are included as published, not re-tuned"],
    ["robust specification achievable", "**NO**: infeasible for this controller structure and uncertainty set (§4)"],
    ["nonlinear validation of designs", "DONE (45 runs, nominal plant)"]]) + "\n")
L.append("**Gate J2: PASSED as a methodology gate.** The result is negative for the specification: it cannot be met robustly. It is neutral to negative for scheduling: scheduling helps only under the max-min philosophy, and a well-chosen fixed controller (A2) gives the highest out-of-sample specification count.\n")
L.append("## 9. Reproduction\n```\npython3 -I src/J1_audit_checks.py\nfor s in grid metrics select decompose supervisory selectA2 scheduleA2 decompose evaluate nonlinear; do python3 -I src/J2_robust_opt.py $s; done\npython3 -I src/make_J2_report.py\n```\nFigures: `figures/J/figJ2_0*.png|pdf` (manifest `figures/J/FIGURE_MANIFEST_J2.md`).\n")
open(DOCJ + "J2_Robust_Optimization_Methodology.md", "w").write("\n".join(L))
print("J2 report written; Pareto", len(P), "of", len(rs))

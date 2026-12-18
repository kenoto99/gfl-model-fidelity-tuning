"""M3 complexity accounting.  Structural counts per architecture (control states, tunable and fixed parameters, measurements, per-sample
operations) and, for the training-selected P30A/EXP winner of each architecture, the hold-out minimum damping per uncertainty group
(SCR/delay, parameter uncertainty, X/R, operating point, SSDC-delay, predictor-delay error), i.e. sensitivity to model and SCR errors.
Output: results/M/M3_Complexity_Costs.csv"""
import os, sys, json, csv, glob
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np
import M_opt as M, K_s3_validate as V3

STRUCT = {  # controller states / tunables / fixed parameters / extra sensing / approx. multiply-adds per control sample (dq frame, excl. transforms)
    "SF_ALL": dict(control_states=5, states_note="PLL angle+integrator (2), current-PI integrators (2), PLL input filter (1); predictor algebraic", tunables=8, fixed=1,
                   measurements="PCC voltage (abc), converter current (abc)", extra_sensing="none", ops_per_sample=40),
    "SSDC_F": dict(control_states=8, states_note="SF_ALL (5) + SSDC washout, LPF, lead-lag (3) + 1 ms delay buffer (5 samples at 5 kHz)", tunables=11, fixed=5,
                   measurements="as SF_ALL (SSDC input = PLL frequency, internal)", extra_sensing="none", ops_per_sample=55),
    "SF_PLEAD": dict(control_states=6, states_note="SF_ALL (5) + PLL lead compensator (1)", tunables=10, fixed=1, measurements="as SF_ALL", extra_sensing="none", ops_per_sample=44),
    "SF_PLUS": dict(control_states=8, states_note="SF_ALL (5) + PLL lead (1) + notch (2)", tunables=12, fixed=2, measurements="as SF_ALL", extra_sensing="none", ops_per_sample=52),
    "G_sched (Phase L, not re-run)": dict(control_states=8, states_note="SSDC_F + SCR estimator (not modelled)", tunables=12, fixed=5, measurements="as SF_ALL", extra_sensing="online SCR / grid-impedance estimate", ops_per_sample=np.nan),
}


def group_min(p):
    out = {}
    for g, s, d, over in V3.holdout_cases():
        r = M.lin_eval(p, [(g, s, d, over)]); out[g] = min(out.get(g, 9), r["min_zeta"]) if np.isfinite(r["min_zeta"]) else out.get(g, 9)
    return out


def main():
    rows = []
    for a, tag in (("SF_ALL", "M2"), ("SSDC_F", "M2"), ("SF_PLEAD", "M3"), ("SF_PLUS", "M3")):
        rr = [json.load(open(fn)) for fn in glob.glob(M.RESM + f"runs/{tag}_{a}_P30A_DE_s*.json")]
        rec = dict(arch=a, **STRUCT[a])
        if rr:
            b = max(rr, key=lambda r: r["best_obj"]); gm = group_min(b["best"]); rec.update(train_selected_seed=b["seed"], train_obj=b["best_obj"], **{f"hold_min_{k}": v for k, v in gm.items()})
            rec["mean_cpu_s_per_eval"] = float(np.mean([r["wall_s"] / r["n_eval"] for r in rr]))
        rows.append(rec)
    rows.append(dict(arch="G_sched (Phase L, not re-run)", **STRUCT["G_sched (Phase L, not re-run)"]))
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(M.RESM + "M3_Complexity_Costs.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    for r in rows: print(r)


if __name__ == "__main__":
    main()

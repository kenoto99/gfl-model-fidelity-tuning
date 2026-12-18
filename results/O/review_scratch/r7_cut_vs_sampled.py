"""r7: is the 'ranking reversal between design sets' (novelty row 10, candidate A) a sampled-vs-continuous MODEL effect, or an effect of
the Phase-N <= 2.5 kHz mode-set cut?  Test: corrected continuous exact-delay roots of the N-A s3005 (Phase-N winner, T_p 217 us) and the
O1-A s6003 (Phase-O winner, T_p 50 us) designs on the 28 TRAINING cases, with (a) the Phase-N cut (f <= 2.5 kHz) and (b) no cut (all
converged roots, up to 10 kHz), and the sampled model for comparison."""
import sys, json, numpy as np, warnings, time
sys.path.insert(0, "/home/claude/pkgO/src"); warnings.filterwarnings("ignore"); np.seterr(all="ignore")
import N1_objective as N, M_opt as M, O_objective as OO, O_sampled as OS
RO = "/home/claude/pkgO/results/O/"
D = {"N-A s3005": json.load(open(RO + "O1_verify_designs.json"))["A_DE_s3005"], "O1-A s6003": json.load(open(RO + "O3_designs_O1.json"))["O1_A_s6003"]["p"],
     "N-B CMA s4009": json.load(open(RO + "O1_verify_designs.json"))["B_CMA_s4009"]}
for lab, p in D.items():
    t0 = time.time(); zc, zn, zs, rows = [], [], [], []
    groups = {}
    for s, d, over in N.CASES: groups.setdefault((s, json.dumps(over, sort_keys=True)), []).append((d, over))
    for (s, _), lst in groups.items():
        over = lst[0][1]; c = M.build(p, s, lst[0][0], over); c.linearise()
        roots = N.exact_roots_multi(c, [d * 1e-6 for d, _ in lst])
        for (d, _), r in zip(lst, roots):
            osc = r[r.imag > 1e-6]; z = -osc.real / np.abs(osc); f = osc.imag / 2 / np.pi
            cut = f <= 2500.0; zc.append(z[cut].min()); zn.append(z.min())
            S = OO.make(p, s, d, dict(over)); m = OO.case_metrics(S); zs.append(m["zeta"])
            rows.append((s, d, round(float(z[cut].min()), 3), round(float(f[cut][np.argmin(z[cut])])), round(float(z.min()), 3), round(float(f[np.argmin(z)])), round(m["zeta"], 3), round(m["f"])))
    print(f"\n{lab}: training J  continuous cut2.5k {min(zc):.4f} | continuous no-cut {min(zn):.4f} | sampled {min(zs):.4f}   ({time.time()-t0:.0f} s)")
    print("   per case (SCR, T_di, z_cut, f, z_nocut, f, z_samp, f):")
    for r in sorted(rows): print("   ", r)

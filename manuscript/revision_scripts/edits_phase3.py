"""Phase-3 edits: no-cut arm extended to B and C (RB) in Sections IV-E, V-A (Fig. 5 text and caption), V-B, V-C.  python3 edits_phase3.py main.tex"""
import sys, json
fn = sys.argv[1]; s = open(fn).read(); log = []
def rep(old, new, tag):
    global s
    n = s.count(old); assert n == 1, f"{tag}: {n} matches for: {old[:80]}"
    s = s.replace(old, new); log.append(dict(tag=tag, old=old, new=new))
R = lambda t: "\\rev{" + t + "}"

rep("the no-cut arm (architecture A, five seeds, continuous objective without the Nyquist cut)",
    "the no-cut arm (architecture A, five seeds, continuous objective without the Nyquist cut" + R("; extended to B and C with five seeds each for this revision") + ")", "design-nocut")
rep("The five post-hoc no-cut designs (squares) sit between the two, at 0.14 to 0.22.",
    "The " + R("fifteen") + " post-hoc no-cut designs (squares" + R("; five seeds for each of A, B and C") + ") sit between the two, at 0.14 to 0.22" + R(" for every architecture") + ".", "fig5-text")
rep("the no-cut designs rise to 0.25--0.28 for four of the five seeds and remain at 0.14 for the fifth.",
    "the no-cut designs rise to 0.25--0.28 for four of the five " + R("A") + " seeds and remain at 0.14 for the fifth" + R(", and the B and C no-cut designs behave in the same way (0.27--0.30 for four B seeds, 0.21--0.29 for four C seeds, 0.16 for the fifth of each)") + ".", "fig5-text-b")
rep("and for the post-hoc no-cut arm (squares)", "and for the post-hoc no-cut arm (squares" + R("; A, B and C") + ")", "fig5-caption")
rep("and the post-hoc no-cut arm drives $T_p$ to the bound in all five seeds, with $g$ reduced to 0.015--0.023.",
    "and the post-hoc no-cut arm drives $T_p$ to the bound in all " + R("fifteen seeds of A, B and C (50.0--57.7~$\\mu$s)") + ", with $g$ reduced to " + R("0.015--0.031") + ".", "objective-nocut")
rep("and the five no-cut designs 0.212 (0.142--0.217).",
    "and the " + R("fifteen") + " no-cut designs " + R("0.205 (0.142--0.217; medians 0.212, 0.205 and 0.184 for A, B and C)") + ".", "sets-nocut")
rep("The no-cut arm, previously run for A only, was extended to B and C; its results are in the last rows of Table~\\ref{tab:revision} and are discussed with the attribution in Section~\\ref{sec:fidelity}.",
    "The no-cut arm, previously run for A only, was extended to B and C with the same protocol (last rows of Table~\\ref{tab:revision}). Its fifteen winners all sit at the predictor bound ($T_p$ 50.0--57.7~$\\mu$s) with the feed-forward gain reduced to 0.015--0.031 and $R_v$ anywhere between 0 and 0.5\\,pu, and their hold-out minima are 0.142--0.217 for every architecture (medians 0.212, 0.205 and 0.184 for A, B and C), against 0.088--0.090 for the cut objective and 0.222--0.298 for the sampled objective; in eight of the ten B and C winners the limiting condition is the near-Nyquist branch at SCR 5 and 500~$\\mu$s (2\\,462--2\\,472\\,Hz). The hypothesis fixed before the runs, that the no-cut winners would sit at the bound and within 0.05 of the sampled-objective winners, is met in its first part for all fifteen and in its second part for C only (median differences 0.086, 0.065 and 0.038 for A, B and C; the shift intervals for B and C include zero because the sampled-arm seeds split between two basins). The attribution is therefore the same for the three strictly matched architectures: seeing the feed-through chain at all, which the no-cut continuous objective does, moves the optimum to the right region and recovers most of the gain; placing the chain root at the right frequency, which only the sampled map does, accounts for the remaining 0.03--0.09.", "posthoc-RB")

open(fn, "w").write(s); json.dump(log, open(fn.replace("main.tex", "edits_phase3.json"), "w"), indent=1); print(len(log), "edits applied")

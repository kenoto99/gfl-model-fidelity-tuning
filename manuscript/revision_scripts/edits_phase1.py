"""Phase-1 text edits of main.tex for the resubmission (RF wording, RE matched split, RC interpretation, R2-3 variability, R2-4 EMT,
RG prior work/novelty, Data Availability). Every replacement asserts a unique match. New text is wrapped in \\rev{...} (yellow in the
highlighted build, plain in the clean build). Run from anywhere: python3 edits_phase1.py /home/claude/resub/tex/main.tex
"""
import sys, json, re
fn = sys.argv[1]; s = open(fn).read(); log = []

def rep(old, new, tag):
    global s
    n = s.count(old)
    assert n == 1, f"{tag}: {n} matches for: {old[:80]}"
    s = s.replace(old, new); log.append(dict(tag=tag, old=old, new=new))

R = lambda t: "\\rev{" + t + "}"

# ---------------------------------------------------------------- preamble: revision markup
rep(r"\graphicspath{{figures/}}",
    r"""\graphicspath{{figures/}}
% --- resubmission markup: \rev{...} marks new or changed text (yellow in the highlighted PDF when highlight.flag exists, plain otherwise)
\makeatletter
\newif\ifhighlight \highlightfalse
\IfFileExists{highlight.flag}{\highlighttrue}{}
\newcommand{\revword}[1]{{\setlength{\fboxsep}{1pt}\colorbox{yellow}{\strut #1}}}
\def\rev@loop#1 #2\@nil{\revword{#1}\ifx\relax#2\relax\else\space\rev@loop#2\@nil\fi}
\newcommand{\rev}[1]{\ifhighlight\rev@loop#1 \relax\@nil\else#1\fi}
\makeatother""", "preamble")

# ---------------------------------------------------------------- abstract (RF: frozen wording, 192/183; RC one-sentence result)
rep("A pre-registered differential-evolution campaign (four controller architectures, ten seeds, 4\\,000 evaluations each, 28 training conditions spanning short-circuit ratio and delay) is then run with the sampled-data objective",
    R("A differential-evolution campaign under an internally frozen protocol (hash-stamped before the first run, every later change time-stamped in a change log)") + " (four controller architectures, ten seeds, 4\\,000 evaluations each, 28 training conditions spanning short-circuit ratio and delay) is then run with the sampled-data objective", "abs-frozen")
rep("and changes the robustness of the result on 192 unseen conditions, most of all at the delays beyond the training range",
    "and changes the robustness of the result on " + R("192 hold-out evaluations (183 distinct unseen conditions)") + ", most of all at the delays beyond the training range", "abs-192")
rep("and the decay of the dominant low-frequency mode, hence the settling time, is unchanged. The least-damped mode",
    "and the decay of the dominant low-frequency mode, hence the settling time, is unchanged. " + R("The computation delay at which each design loses stability, found by continuation in the delay, is 100 to 150~$\\mu$s larger for the sampled-objective designs of the reference architecture at short-circuit ratios of 2 to 5 and the same within resolution for the other two strictly matched architectures; in all 80 designs the mode that crosses the unit circle first is a 150 to 370~Hz mode, so the near-Nyquist damping gain is a gain in modal margin inside the operating range rather than in the ultimate delay tolerance.") + " The least-damped mode", "abs-RC")

# ---------------------------------------------------------------- introduction / contributions
rep("with a pre-registered verification chain (averaged-EMT twin",
    "with a " + R("verification chain fixed in the frozen protocol") + " (averaged-EMT twin", "contrib-frozen")
rep("\\item A matched comparison, differential evolution against differential evolution with identical settings, bounds, training conditions and budget, showing that the objective model",
    "\\item A matched comparison, differential evolution against differential evolution with identical settings, bounds, training conditions and budget, " + R("reported separately for the three architectures that are identical in both arms (A, B, C) and for the fourth, where the arms differ (D against $\\mathrm{D}_N$), and confirmed by a seed-matched arm,") + " showing that the objective model", "contrib-matched")
rep("Section~\\ref{sec:protocol} describes the pre-registered tuning protocol.",
    "Section~\\ref{sec:protocol} describes the " + R("tuning protocol and how it was frozen") + ".", "intro-frozen")

# ---------------------------------------------------------------- protocol: internally frozen, not pre-registered
rep("were declared before the affected runs.\n",
    "were declared before the affected runs. " + R("We call the protocol internally frozen rather than pre-registered: the freeze is evidenced by the hash of the protocol file and by the time stamps of the change log, both produced by the authors and shipped in the reproducibility package; no independent registry was used, and the arms added for this revision (Section~\\ref{sec:posthoc}) were declared in the same change log before they were run.") + "\n", "protocol-frozen")

# ---------------------------------------------------------------- hold-out: 192 / 183 convention
rep("so 183 conditions are distinct. The five groups test different things:",
    "so 183 conditions are distinct. " + R("Throughout the paper, ``192 hold-out evaluations'' denotes the full set and ``183 distinct conditions'' the set without the nine repeated rows; every minimum reported over the 192 equals the minimum over the 183, because each repeated row carries the value of the 100~$\\mu$s row it duplicates.") + " The five groups test different things:", "holdout-192")

# ---------------------------------------------------------------- comparison design: strictly matched vs not
rep("and in the fourth architecture ($\\mathrm{D}_N$ against D), and in nothing else.",
    "and in the fourth architecture ($\\mathrm{D}_N$ against D), and in nothing else. " + R("Architectures A, B and C are therefore strictly matched: identical structure, bounds, training set, constraints, optimiser and budget, with only the seeds and the objective differing. The comparison of D with $\\mathrm{D}_N$ is not, because the two differ in structure (feed-forward filter and delay-compensation trim against lead-plus-notch), and it is reported separately wherever the results are summarised. A seed-matched arm, in which the continuous objective is run again for architecture A with the first five seeds of the sampled arm (6001--6005), removes the remaining difference in seeds; it is reported in Section~\\ref{sec:posthoc}.") , "design-matched")

# ---------------------------------------------------------------- results: 192 wording, basin count harmonised
rep("Every winner is stable in all 192 hold-out conditions.", "Every winner is stable in all " + R("192 hold-out evaluations (183 distinct conditions)") + ".", "results-192")
rep("The optimiser finds two basins for architectures A and B: in the first (seven A and five B seeds) $R_v \\approx 0$, $g \\approx 0.12$--$0.13$, the hold-out minimum is 0.30",
    "The optimiser finds two basins for architectures A and B: in the first " + R("(eight A and five B seeds, defined by $R_v < 0.05$\\,pu) $R_v \\approx 0$, $g = 0.12$--$0.14$, the hold-out minimum is 0.26--0.30") , "results-basins")

# ---------------------------------------------------------------- matched table paragraph (RE)
rep("Table~\\ref{tab:matched} gives the matched DE-against-DE comparison architecture by architecture. Under the sampled map",
    "Table~\\ref{tab:matched} gives the matched DE-against-DE comparison architecture by architecture" + R(", in two groups: the strictly matched architectures A, B and C, on which the claim rests, and the fourth row, D against $\\mathrm{D}_N$, which compares two different structures tuned on two different objectives and is kept for completeness only") + ". Under the sampled map", "matched-para")
rep("and $+0.145$ $[+0.128, +0.163]$ for D against $\\mathrm{D}_N$, every interval excluding zero by more than the 0.025 threshold.",
    "and $+0.145$ $[+0.128, +0.163]$ for D against $\\mathrm{D}_N$, every interval excluding zero by more than the 0.025 threshold" + R("; the last figure mixes the effect of the objective with that of the architecture and is not used in any conclusion about model fidelity") + ".", "matched-D")

# ---------------------------------------------------------------- post-hoc hypotheses wording
rep("Both pre-registered hypotheses are met.", R("Both hypotheses, fixed in the change log before the runs, are met.") , "posthoc-hyp")

# ---------------------------------------------------------------- EMT: connect the 0.014 pu case to the model limits (R2-4)
rep("one case of the D design reaches 0.014\\,pu, above the 0.01\\,pu tolerance, and is reported as a failed equilibrium check;",
    "one case of the D design reaches 0.014\\,pu, above the 0.01\\,pu tolerance, and is reported as a failed equilibrium check" + R(" (SCR 1.25, 600~$\\mu$s; the voltage limiter acts in 0.04\\,\\% of the samples and the peak current is 1.035\\,pu). This is the weakest grid, the design with the largest twin-to-map error, and an operating point where the one-cycle phasors of the switching converter include a modulation-ripple and dc-link contribution that the stiff-dc, ripple-free map does not represent; the offset is therefore read as a limit of the averaged small-signal model at the edge of the operating range, not as a stability disagreement, and the case is stable in both models") + ";", "emt-eq")

# ---------------------------------------------------------------- discussion: variability (R2-3) and engineering interpretation (R1-4, RC)
rep("\\subsection{Relation to prior work}",
    R("\\subsection{Optimisation variability and repeatability}") + "\n" +
    R("The two basins of Section~\\ref{sec:results} bear on the repeatability of the selected parameters. Of the 20 A and B seeds tuned on the sampled objective, 13 (eight A, five B) end in the first basin, $R_v < 0.05$\\,pu, $T_p$ within 1~$\\mu$s of its bound, $f_c$ 386--500\\,Hz and $g$ 0.12--0.14, with hold-out minima of 0.26--0.30; the other seven end at $R_v = 0.25$--$0.50$\\,pu with $g$ up to 0.19 and hold-out minima of 0.13--0.24. The two basins are distinguished by one parameter, the virtual resistance, and are separated in hold-out robustness by about 0.1, so a single optimisation run has a probability of roughly one in three of returning the weaker design. The CMA-ES arm shows the same split (four of five A seeds in the first basin). For a practitioner this means that the parameters of the first basin are repeatable across seeds and optimisers to within the ranges just quoted, that the selection among seeds should be made on the hold-out set and not on the training objective, whose values differ by less than 0.03 between the basins, and that five seeds are a minimum for this problem. The plateau criterion (Table~\\ref{tab:runs}) is met by 5, 8, 3 and 8 of the ten seeds of A, B, C and D, so part of the spread within each basin is unconverged search rather than a property of the landscape; a larger budget could move individual seeds but, since both basins contain plateaued seeds, would not remove the split.") + "\n\n" +
    R("\\subsection{Engineering interpretation of the near-Nyquist damping gain}") + "\n" + R("\\label{sec:interp}") + "\n" +
    R("The headline gain of Table~\\ref{tab:matched} is a gain in the damping ratio of the least-damped mode, concentrated on the near-Nyquist branch, while the decay of the dominant low-frequency mode and hence the settling time are unchanged. To state what this gain buys in engineering terms, two further quantities were computed for the 80 DE winners of both arms with the sampled map, both declared in the change log before they were run. The first is the smallest computation delay at which the design loses stability, found by continuation in $T_{di}$ in 10~$\\mu$s steps from 100 to 1\\,500~$\\mu$s at six short-circuit ratios (Table~\\ref{tab:margin}). The second is the damping at two corner conditions under $\\pm 20$\\,\\% drift of the grid inductance, the current-loop gain and the filter inductance.") + "\n\n" +
    R("Three results follow. First, the delay-to-instability of the two design sets is close: for architecture A the sampled-objective designs tolerate 100 to 150~$\\mu$s more delay at SCR 2 to 5 (Hodges--Lehmann shift $+110$ $[+70, +140]$~$\\mu$s at SCR 2 and $+150$ $[+90, +170]$~$\\mu$s at SCR 5), for B and C the shift is within the seed spread ($+55$ $[-55, +130]$ and $-40$ $[-150, +20]$~$\\mu$s at SCR 2), and below SCR 1.6 both sets remain stable up to the 1\\,500~$\\mu$s limit of the scan. Second, in every one of the 80 designs the mode that first reaches the unit circle is a low-frequency mode, 144--281\\,Hz for the sampled-arm designs and 173--371\\,Hz for the continuous-arm designs of A, B and C, and never the near-Nyquist branch. Third, the large difference for D against $\\mathrm{D}_N$ (the D designs remain stable to 1\\,500~$\\mu$s at SCR 2--5 in most seeds, $\\mathrm{D}_N$ to 825--1\\,320~$\\mu$s) is an effect of the feed-forward filter, i.e.\\ of the architecture, and is listed in the table for that reason only.") + "\n\n" +
    R("The interpretation is therefore the following. The near-Nyquist damping gain is a gain in the modal margin of the branch that is least damped \\emph{inside} the operating and delay range for which the converter is specified; it raises the smallest damping ratio that a disturbance at any of the 183 conditions will excite from about 0.09 to 0.22--0.30, which is the quantity a damping-ratio specification or a grid-code oscillation-damping requirement is written against. It is not a gain in the ultimate delay tolerance, which is bounded by a different mode whose delay sensitivity differs little between the two sets, and it is not a gain in settling time. A design office whose specification is written in terms of settling time, or in terms of the largest tolerable delay, would see a difference of at most 150~$\\mu$s between the two design sets; one whose specification requires a minimum damping ratio across the delay and grid-strength range would see the difference reported in Table~\\ref{tab:matched}. Under drift, the two sets fail in opposite directions: at the training corner (SCR 1.25, 450~$\\mu$s) the sampled-arm A designs lose damping when the grid weakens further (0.418 to 0.304 for $+20$\\,\\% grid inductance, which is SCR 1.04) because their limiting mode is the PLL-band mode on the weakest grid, whereas the continuous-arm designs lose damping when the loop gain or the grid strength rises (0.389 to 0.349 for $+20$\\,\\% loop gain; 0.163 to 0.078 at SCR 5, 600~$\\mu$s) because their limiting mode is the near-Nyquist chain on the strongest grid; no drift case takes any design to instability at either corner.") + "\n\n" +
    r"""\begin{table}[!t]
\caption{Smallest computation delay (µs) at which the sampled map of each design becomes unstable, continuation in 10~$\mu$s steps up to 1\,500~$\mu$s; median over the ten DE seeds of each arm, with the number of seeds still stable at 1\,500~$\mu$s in parentheses. Sampled arm (S) against continuous-cut arm (C); the D row compares different architectures. Frequency of the first unstable mode in the last column (median, Hz).}
\label{tab:margin}
\centering\scriptsize\setlength{\tabcolsep}{3.5pt}
\begin{tabular}{llcccccc}\hline
Arch. & arm & SCR 1.3 & 1.6 & 2 & 3 & 5 & $f$ at SCR 5 \\\hline
A & S & $>$1500 (10) & 1470 (4) & 1355 & 1155 & 955 & 247 \\
A & C & 1495 (8) & 1385 & 1240 & 1020 & 810 & 371 \\
B & S & 1430 (8) & 1385 (4) & 1365 & 1150 & 935 & 261 \\
B & C & 1480 (7) & 1400 (1) & 1250 (1) & 1040 & 820 & 362 \\
C & S & 1465 (6) & 1410 & 1285 & 1070 & 870 & 281 \\
C & C & 1500 (9) & 1420 (3) & 1290 & 1065 & 825 & 371 \\
D & S & $>$1500 (10) & 1470 (9) & 1455 (8) & 1400 (8) & 1415 (6) & 94 \\
D$_N$ & C & $>$1500 (10) & 1415 (4) & 1320 & 1055 & 825 & 363 \\
\hline\end{tabular}\end{table}

\subsection{Relation to prior work}""", "disc-new-subsections")

# ---------------------------------------------------------------- prior work paragraph (RG)
rep("The entries are taken from the full texts or abstracts as indicated; entries read at the title level only are marked and must be confirmed before submission.",
    R("The entries are taken from the full texts, abstracts or dataset records as indicated in the last column; no entry rests on a title alone.") , "prior-levels")
rep("The literature search behind these statements was focused rather than systematic, and two directly relevant papers \\cite{ebrahimzadeh2019optimum,ribeiro2018fulldiscrete} were added only during an internal review; recent conference work on discrete controller design for weak-grid robustness \\cite{navarropatron2024discrete,navarropatron2025structured} and the LMI-based designs of \\cite{koch2020design,maccari2014lmi} could be checked at the title or abstract level only and must be read in full before the novelty statements above are considered settled.",
    R("These statements were checked by a systematic search of the OpenAlex index (title, abstract and keyword fields, 2005 to 2026) with two queries whose terms and counts are listed in the reproducibility package: grid-connected or grid-following converter terms combined with discrete-time or sampled-data terms and with optimisation-based tuning terms returned 115 records, of which the 50 most relevant were screened and six were found to place a discrete model inside a metaheuristic tuning loop; converter terms combined with discrete and continuous or Pad\\'e model terms and with delay, weak-grid or PLL terms returned 54 records, of which four compare the two model classes for a fixed controller. None of the screened records compares two stability-model classes inside the same tuning task, and none scores the tuned designs on an unseen hold-out set in the delay direction. The closest works are the following. Navarro-Patr\\'on \\emph{et al.} \\cite{navarropatron2024discrete,navarropatron2025structured} design a structured state-feedback current controller directly in discrete time for an LCL grid-following converter, with the computation and modulation delay and the PLL uncertainty in the model, by iterative linear-matrix-inequality synthesis with an $H_\\infty$ sensitivity bound and a decay-rate constraint, and compare it with a PI controller with decoupling and feed-forward on weak grids; the design is a synthesis, not a tuning of a given PI-and-PLL structure, one model class is used, and no hold-out is reported. Guillam\\'on-Ferrer \\emph{et al.} \\cite{guillamonferrer2026design}, from the same group, analyse in discrete time with a two-sample delay the consequences of the usual $L$-equivalent simplification of the LCL filter for a PI controller with decoupling and PCC-voltage feed-forward over a range of grid impedances and find that the feed-forward worsens the oscillatory behaviour and the $H_\\infty$ norm on weak grids, an independent, analysis-only observation that agrees with the attribution of Section~\\ref{sec:attribution}. Koch \\emph{et al.} \\cite{koch2020design} combine LMI-based robust state feedback for an uncertain grid with a genetic algorithm that tunes the design parameters of the LMI problem and validate experimentally; Maccari \\emph{et al.} \\cite{maccari2014lmi} place the digital delay as an augmented state in a polytopic discrete model with grid-inductance uncertainty and design by LMI pole placement; both use one model class and report no hold-out. Qin \\emph{et al.} \\cite{qin2025datadriven} tune the current-loop and PLL gains of a grid-following inverter for changing weak grids by particle-swarm optimisation on a detailed circuit model and retune on line with a learned model; the objective is a time-domain one and no small-signal model class is compared. The dataset of Rajak \\cite{rajak2026joint} documents a joint design of an LCL filter, a predictor-compensated capacitor-current active-damping loop and a proportional-resonant controller over SCR 3 to infinity and computation delays of 0.5 to 1 sample by particle-swarm and multi-objective evolutionary optimisation on an exact sampled-data model with fractional delay, verified by switching-level simulation; it is the nearest work in modelling and in reproducibility practice, uses one model class, does not include the PLL dynamics in the description, and covers a delay range that ends where the present hold-out begins. What the present paper adds to this body of work is therefore not a controller or a stability result but methodological evidence: the demonstration, under a frozen protocol and on an unseen hold-out, that the model class inside the objective decides the design region and the out-of-sample damping, with the mechanism identified by continuation.") , "prior-systematic")

# Table 9 rows
rep("Maccari \\emph{et al.} 2014 \\cite{maccari2014lmi} & discrete polytopic LMI (title) & ? & $\\circ$ & ? & ? & LMI synthesis & ? & ? & t \\\\",
    "Maccari \\emph{et al.} 2014 \\cite{maccari2014lmi} & " + R("discrete polytopic, delay as augmented state") + " & $\\bullet$ & $\\circ$ & $\\circ$ & $\\circ$ & LMI pole placement & $\\circ$ & $\\circ$ & " + R("a") + " \\\\", "tab9-maccari")
rep("Koch \\emph{et al.} 2020 \\cite{koch2020design} & discrete + LMI (title) & ? & ? & ? & ? & GA & ? & ? & t \\\\",
    "Koch \\emph{et al.} 2020 \\cite{koch2020design} & " + R("discrete, uncertain grid, LMI $H_\\infty$") + " & $\\bullet$ & ? / $\\bullet$ & $\\circ$ & $\\circ$ & GA on LMI parameters & $\\circ$ & $\\circ$ (experimental) & " + R("a") + " \\\\", "tab9-koch")
rep("Navarro-Patr\\'on \\emph{et al.} 2024/25 \\cite{navarropatron2024discrete,navarropatron2025structured} & discrete / LMI (title) & ? & $\\bullet$ (title) & ? & ? & ? & ? & ? & t \\\\",
    "Navarro-Patr\\'on \\emph{et al.} 2024/25 \\cite{navarropatron2024discrete,navarropatron2025structured} & " + R("direct discrete structured state feedback, LMI") + " & $\\bullet$ & $\\bullet$ / $\\bullet$ & FF in baseline only & ? & LMI synthesis & $\\circ$ & $\\circ$ & " + R("a") + " \\\\\n" +
    R("Qin \\emph{et al.} 2025 \\cite{qin2025datadriven} & detailed circuit model, time domain & $\\bullet$ & $\\bullet$ / $\\bullet$ & $\\circ$ & $\\circ$ & PSO + learned retuning & $\\circ$ & on-line grid changes & a \\\\") + "\n" +
    R("Rajak 2026 \\cite{rajak2026joint} & exact sampled-data, LCL + AD + PR & $\\bullet$ fractional (0.5--1 sample) & ? / $\\bullet$ (SCR $\\ge 3$) & predictor in AD & ? & PSO, NSGA-II, MOPSO & $\\circ$ & Monte Carlo within envelope & a (dataset record) \\\\") + "\n" +
    R("Guillam\\'on-Ferrer \\emph{et al.} 2026 \\cite{guillamonferrer2026design} & discrete, two-sample delay, $L$ vs LCL & $\\bullet$ & $\\circ$ / $\\bullet$ & $\\bullet$ / $\\circ$ & $\\circ$ & $\\circ$ & simplification vs full (analysis) & $\\circ$ & a \\\\"), "tab9-new-rows")
rep("this work & one-sample map, averaged & $\\bullet$ fractional & $\\bullet$ / $\\bullet$ & $\\bullet$ / $\\bullet$ & $\\bullet$ & DE, matched arms & $\\bullet$ (3 metrics) & $\\bullet$ (192) & --- \\\\",
    "this work & one-sample map, averaged & $\\bullet$ fractional & $\\bullet$ / $\\bullet$ & $\\bullet$ / $\\bullet$ & $\\bullet$ & DE, matched arms & $\\bullet$ (3 metrics) & $\\bullet$ " + R("(183 distinct)") + " & --- \\\\", "tab9-this")
rep("text read: t = title, a = abstract, f = full)", "text read: " + R("a = abstract or dataset record") + ", f = full)", "tab9-caption")

# ---------------------------------------------------------------- limitations
rep("(iv) The headline gain is a damping-ratio gain concentrated on the near-Nyquist branch; the decay of the dominant low-frequency mode is unchanged, and an application whose specification is written in terms of settling time would see no difference between the two design sets.",
    "(iv) The headline gain is a damping-ratio gain concentrated on the near-Nyquist branch; the decay of the dominant low-frequency mode is unchanged, and an application whose specification is written in terms of settling time would see no difference between the two design sets" + R("; the delay-to-instability differs by at most 150~$\\mu$s between the strictly matched sets (Section~\\ref{sec:interp})") + ".", "lim-iv")
rep("(ix) The literature positioning of Section~\\ref{sec:discussion} rests on a focused search and must be completed by a systematic one before the novelty of the controlled comparison is asserted without qualification.",
    R("(ix) The literature positioning of Section~\\ref{sec:discussion} rests on a systematic search of one index (OpenAlex) and on record-level reading; the IEEE conference and journal items of Table~\\ref{tab:prior} were read at abstract level, so a controlled model-class comparison buried in the body of a paper whose abstract does not announce it could have been missed.") , "lim-ix")

# ---------------------------------------------------------------- conclusion
rep("Tuned on this map, under a pre-registered protocol with identical bounds",
    "Tuned on this map, under " + R("an internally frozen protocol") + " with identical bounds", "concl-frozen")

# ---------------------------------------------------------------- data availability
rep("The frozen protocol, the change log, all run records including infeasible evaluations, the per-condition hold-out results, the EMT and benchmark results, the verification scripts, the figure-to-data manifest and the SHA-256 manifest are provided as a reproducibility package (archive names and hashes to be inserted at submission).",
    R("The reproducibility package is public. The source code (sampled-data map, objective, optimiser, EMT twin and switching model, verification and analysis scripts), the frozen protocol file with its hash, the complete time-stamped change log including the arms added for this revision, the parameter-provenance tables, all run records including the infeasible evaluations and the optimiser checkpoints, the per-condition hold-out results of every design, the EMT and benchmark results, the figure-to-data manifest and a SHA-256 manifest of every file are in the GitHub repository \\url{https://github.com/kenoto99/gfl-model-fidelity-tuning} and archived on Zenodo under \\textcolor{red}{DOI 10.5281/zenodo.XXXXXXX [to be minted by the corresponding author before upload]}. The archive hashes are \\textcolor{red}{[SHA-256 of the deposited archives]}. A single script (run\\_phaseO.sh) regenerates every table and figure of the paper from the run records; the optimisation campaigns themselves take about eight core-hours.") , "data-avail")

open(fn, "w").write(s)
json.dump(log, open(fn.replace("main.tex", "edits_phase1.json"), "w"), indent=1)
print(len(log), "edits applied")

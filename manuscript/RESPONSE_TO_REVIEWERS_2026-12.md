Original Manuscript ID: Access-2026-53483
Original Article Title: "Model-Fidelity-Aware Robust Tuning of Digitally Controlled Grid-Following Converters: Sampled-Data Stability and Delay Sensitivity"

To: IEEE Access Editor
Re: Response to reviewers

Dear Editor,

Thank you for the opportunity to resubmit. We are uploading (a) this point-by-point response (Author's Response Files), (b) the revised manuscript with changed text in colour (Highlighted PDF: red answers Reviewer 1, blue Reviewer 2, green both), and (c) the clean manuscript (Main Manuscript, LaTeX and PDF).

Four computations were added, each declared in the change log before it ran: a seed-matched continuous-objective arm (A, seeds 6001 to 6005); the no-cut continuous arm extended to B and C; delay-to-instability and drift sensitivity for all 80 tuned designs; a switching-level stability-boundary test and a grid-phase ensemble. The matched comparison is now split into strictly matched (A, B, C) and D against D_N; the hold-out set is stated as 192 evaluations of 183 distinct conditions throughout; "pre-registered" is replaced by "internally frozen"; the literature table was rebuilt after a systematic search; the reproducibility package is public (GitHub kenoto99/gfl-model-fidelity-tuning, Zenodo DOI 10.5281/zenodo.25400498). No hardware validation was performed and none is claimed.

Best regards,
Thunyaput Kittiphotiklang, on behalf of the authors

---

## Reviewer#1, Concern # 1
*The principal improvement is concentrated in the near-Nyquist modes, whereas quantitative validation of their damping ratios remains limited to averaged EMT simulations. Additional switching-level modal validation or hardware-in-the-loop evidence would substantially strengthen the central contribution.*

**Author response:** We agree this is the main limitation. No hardware test was performed for this revision and none is claimed. Two facts bound what a switching-level test can show. (1) The near-Nyquist modes whose damping differs between the two design sets decay within 1 to 4 controller samples (zeta 0.09 at 2.47 kHz: time constant 0.7 ms), so their damping cannot be identified from any record sampled at the controller rate. (2) What the map predicts and a switching model can check is the stability boundary: the delay at which the spectral radius reaches one and the frequency of the mode that crosses.

We therefore added two switching-level computations, declared before execution. Stability-boundary test: for the A winners of both arms at SCR 3 and 5, switching EMT runs at the map's predicted boundary minus 60, minus 20, plus 20 and plus 60 us. In all four cases the converter changes from ripple-floor behaviour (band RMS 0.019 to 0.038 pu, voltage limiter inactive) to a limiter-bounded limit cycle (0.16 to 0.24 pu, limiter active in 4 to 32 % of samples) between minus 20 and plus 20 us of the prediction, i.e. within 0.1 sample; the limit-cycle frequency matches the map's first unstable mode within 2 % (366/360, 236/233, 274/269, 186/182 Hz). Grid-phase ensemble: averaging ten event phases lowers the ripple floor by 1.6 to 3.7, but the near-Nyquist transient is over before the second 10 ms window, so no damping can be fitted; this confirms the identifiability limit and is reported as such.

**Author action:** Added the two tests to Section V-F and Table 9; added one sentence to the Abstract; stated the identifiability limit explicitly; kept limitation (i) with the new evidence. Declarations and acceptance criteria are in the change log (2026-12-18, 14:17 and 14:33 UTC) in the public package.

## Reviewer#1, Concern # 2
*The optimization campaigns are described as matched; however, they employ different random seeds and different fourth controller architectures (DN versus D). Please distinguish the strictly matched architectural comparisons from the remaining comparisons and discuss their implications.*

**Author response:** Correct on both points. The comparison is now reported in two groups: strictly matched A, B, C (same structure, bounds, training set, constraints, optimiser, budget; only seeds and objective differ) and D against D_N, which mixes architecture and objective and is no longer used for any model-fidelity statement.

To remove the seed difference we ran a seed-matched arm (declared before execution): continuous exact-delay objective with the Nyquist cut, architecture A, DE unchanged, seeds 6001 to 6005 (the sampled arm's first five). Result: the continuous winners sit where the earlier campaign's did (T_p 217 to 275 us, R_v 0.36 to 0.50 pu, f_c 490 to 500 Hz), hold-out minima 0.072 to 0.088 under the sampled map; shift against the sampled-arm winners of the same seeds +0.210 [+0.107, +0.218] (sampled metric), +0.160 [+0.073, +0.176] (continuous metric); all five seed-paired differences positive, +0.091 to +0.218. Seeds were not a factor.

**Author action:** Rewrote the comparison paragraph in Section IV; regrouped Table 6 and its text (Section V-C); added the seed-matched arm as Table 8 and Section V-D; stated in Section VI-E that the D row's delay-margin difference is architectural.

## Reviewer#1, Concern # 3
*The novelty relative to existing discrete-time robust controller design and sampled-data stability studies should be articulated more explicitly, particularly because neither a new controller structure nor a new stability theory is proposed.*

**Author response:** Agreed. Section VI-F now opens with the statement: no new controller, no new stability result; the contribution is controlled evidence, under a frozen protocol and on an unseen hold-out, that the model class inside the tuning objective sets the design region and the out-of-sample damping, with the mechanism identified by continuation.

Supporting work: (1) Systematic OpenAlex search (title/abstract/keywords, 2005 to 2026). Converter AND discrete/sampled-data AND optimisation-based tuning: 115 records, 50 screened, 6 place a discrete model inside a metaheuristic loop. Converter AND discrete AND continuous/Pade AND delay/weak-grid/PLL: 54 records, 4 compare the two model classes for a fixed controller. None compares two model classes inside one tuning task or scores designs on an unseen hold-out in delay. Queries and counts are in the package. (2) The four entries previously assessed at title level (Navarro-Patron 2024, 2025; Koch 2020; Maccari 2014) were re-read at record and abstract level and their rows rewritten; the discrete-time LMI synthesis of Navarro-Patron et al. is the closest design-oriented work and is discussed in the text. (3) Three works added: Guillamon-Ferrer et al. 2026 (discrete analysis, two-sample delay; feed-forward worsens weak-grid behaviour, consistent with our attribution), Qin et al. 2025 (PSO tuning of current-loop and PLL gains on a circuit model), Rajak 2026 (exact sampled-data model with fractional delay inside PSO/NSGA-II; one model class, delays 0.5 to 1 sample). IEEE full texts were not accessible from the authoring environment; the table says "abstract level" where that is the case, and limitation (ix) states what could have been missed.

**Author action:** Rewrote Section VI-F; rebuilt the literature table (now Table 11) with four re-read rows and three new rows, no title-level entries; added three references; rewrote limitation (ix); added the search log to the package.

## Reviewer#1, Concern # 4
*Please provide a clearer engineering interpretation of the improved near-Nyquist damping, considering that the decay of the dominant low-frequency mode and the overall settling time remain essentially unchanged.*

**Author response:** Computed for all 80 tuned designs of both arms (declared before execution): the smallest delay at which each design loses stability (continuation in 10 us steps to 1500 us, six SCR values) and the damping at two corner conditions under plus/minus 20 % drift of grid inductance, loop gain and filter inductance.

Result. Delay-to-instability: architecture A, sampled-objective designs tolerate 100 to 150 us more delay at SCR 2 to 5 (HL shift +110 [+70, +140] us at SCR 2, +150 [+90, +170] us at SCR 5); B and C within seed spread; below SCR 1.6 both sets stable to 1500 us. In all 80 designs the first unstable mode is a 144 to 371 Hz mode, never the near-Nyquist branch.

Interpretation (new Section VI-E): the near-Nyquist gain raises the smallest damping ratio any condition in the specified range will excite, from about 0.09 to 0.22 to 0.30. That is the quantity a damping-ratio or grid-code oscillation-damping requirement is written against. It is not a gain in ultimate delay tolerance (bounded by a different mode, at most 150 us apart between the sets) and not a gain in settling time. A specification written in settling time or largest tolerable delay sees little difference; one written as a minimum damping ratio across the range sees Table 6. Drift: the sets fail in opposite directions (sampled-arm designs when the grid weakens below SCR 1.1, continuous-arm designs when loop gain or grid strength rises), which follows from which branch each objective can see.

**Author action:** Added Section VI-E with Table 10 (delay-to-instability per SCR, both arms); one sentence in the Abstract; extended limitation (iv); added RC_delay_margin.csv and RC_drift.csv to the package.

## Reviewer#1, Concern # 5
*The manuscript reports 192 hold-out conditions, although only 183 are distinct. Please ensure consistent and transparent reporting throughout the manuscript.*

**Author response:** One convention now: "192 hold-out evaluations" for the full set, "183 distinct conditions" for the set without the nine 50 us rows evaluated at the realisable 100 us. Each repeated row carries the value of the row it duplicates, so every minimum over the 192 equals the minimum over the 183; Section IV says so. Abstract, Section I, Section V-B, the caption of Fig. 5 and the literature table were corrected.

**Author action:** Added the convention sentence to Section IV and corrected the wording in the places listed.

## Reviewer#1, Concern # 6
*The continuous exact-delay optimization without Nyquist truncation is evaluated using a relatively limited supplementary campaign. Extending this comparison to additional controller architectures would strengthen the attribution of the observed improvements to model fidelity.*

**Author response:** Done: no-cut arm extended to B and C, five seeds each, same protocol, declared before execution with the hypothesis that the winners would sit at the predictor bound and within 0.05 of the sampled-objective winners.

Result: all 15 no-cut winners of A, B, C at T_p 50.0 to 57.7 us, feed-forward gain 0.015 to 0.031, R_v spread over 0 to 0.5 pu; hold-out minima 0.142 to 0.217 (A), 0.162 to 0.211 (B), 0.165 to 0.212 (C), medians 0.212 / 0.205 / 0.184, against 0.088 to 0.090 for the cut objective and 0.222 to 0.298 for the sampled objective; 8 of 10 B and C winners are limited by the near-Nyquist branch at SCR 5, 500 us. Hypothesis part (a) met for all 15; part (b) met for C only (median differences 0.086, 0.065, 0.038), reported as is. Attribution for the three matched architectures: seeing the feed-through chain (no-cut continuous objective) moves the optimum to the right region and recovers most of the gain; placing the chain root at the right frequency (sampled map only) accounts for the remaining 0.03 to 0.09.

**Author action:** Added the B and C results to Table 8, Fig. 5 (squares) and Sections V-C and V-D; named the extension in Section IV.

## Reviewer#1, Concern # 7
*Please ensure that the simulation codes, optimization settings, parameter provenance tables, frozen protocol, and change logs are accessible to support independent reproduction of the reported results.*

**Author response:** Public: GitHub kenoto99/gfl-model-fidelity-tuning, archived on Zenodo, DOI 10.5281/zenodo.25400498 (concept DOI 10.5281/zenodo.25400497), archive gfl-model-fidelity-tuning-v1.0.0.zip, SHA-256 6558c7b9b668577cb8c75cc37001d6a654ecf363fe5991865af9748e1451f8ed. Contents: source code (sampled-data map, objective, optimiser, EMT twin and switching model, verification and analysis scripts), frozen protocol file with hash, complete time-stamped change log including this revision's declarations, parameter-provenance tables, all run records including infeasible evaluations and checkpoints, per-condition hold-out results of every design, EMT and benchmark results, figure-to-data manifest, SHA-256 manifest. One script regenerates every table and figure.

**Author action:** Replaced the Data Availability section with the repository, DOI and archive hash.

## Reviewer#2, Concern # 1 (Reproducibility documentation)
*The manuscript refers to a reproducibility package containing the frozen experimental protocol, optimization records, verification scripts, and supporting results. However, the Data Availability section still indicates that archive names and hashes are to be inserted. Please provide the completed repository or archive information and clarify how the supporting materials can be accessed.*

**Author response:** See Reviewer 1, Concern 7. The placeholder is replaced by the repository address, the Zenodo DOI and the archive hash.

**Author action:** Completed the Data Availability section.

## Reviewer#2, Concern # 2 (Comparison of controller architectures)
*The matched optimization comparison is an important strength of the study. However, the continuous-objective and sampled-data campaigns use different fourth-architecture configurations (DN and D). Please clarify this distinction wherever the results are summarized and ensure that conclusions about model fidelity are primarily supported by directly comparable architectures.*

**Author response:** See Reviewer 1, Concern 2. D against D_N is kept apart wherever results are summarised (Sections I, IV, V-C, VI-E, Table 6); model-fidelity conclusions rest on A, B, C and the seed-matched arm only.

**Author action:** Regrouped Table 6 and its text; added the seed-matched arm (Table 8).

## Reviewer#2, Concern # 3 (Optimization variability)
*The results show multiple optimization basins and differences in convergence behavior across architectures. Although the manuscript acknowledges these observations, a more concise discussion of their implications for the stability and repeatability of the selected controller parameters would improve the interpretation of the optimization results.*

**Author response:** New Section VI-D states the implications in one place. Of the 20 A and B seeds on the sampled objective, 13 (8 A, 5 B) end in the first basin: R_v below 0.05 pu, T_p within 1 us of its bound, f_c 386 to 500 Hz, g 0.12 to 0.14, hold-out minima 0.26 to 0.30. Seven end in the second: R_v 0.25 to 0.50 pu, hold-out minima 0.13 to 0.24. The basins differ in one parameter and by about 0.1 in hold-out robustness; a single run has about one chance in three of returning the weaker design; the CMA-ES arm shows the same split. The training objective of the first basin is higher by only 0.02 to 0.05, so training-objective selection does land in the first basin but understates the robustness gap by two to five times; the hold-out set reveals it. Five seeds are a minimum. Both basins contain plateaued seeds, so a larger budget would not remove the split. The basin count in Section V-B was harmonised to the R_v below 0.05 pu criterion (eight A seeds, not seven).

**Author action:** Added Section VI-D; corrected the basin count in Section V-B.

## Reviewer#2, Concern # 4 (Switching-level validation)
*The distinction between averaged-model damping verification and switching-level stability confirmation is appropriately acknowledged. Please ensure that the conclusions consistently maintain this distinction. The reported equilibrium discrepancies in some switching simulations should also be clearly connected to the limitations of the small-signal model.*

**Author response:** Checked every damping statement in the Abstract, Sections V-F, VI and VII; the averaged-model versus switching-level distinction is kept, and the new switching-level results are reported under the same distinction. The 0.014 pu equilibrium discrepancy is now explained in Section V-F: design D at SCR 1.25 and 600 us, the weakest grid and the design with the largest twin-to-map error; the switching converter's one-cycle phasors contain modulation-ripple and dc-link contributions absent from the stiff-dc, ripple-free map (voltage limiter active in 0.04 % of samples). It is a limit of the averaged small-signal model at the edge of the operating range, not a stability disagreement; the case is stable in both models.

**Author action:** Added the explanation to Section V-F; added the switching-level results to Section V-F and Table 9.

## Reviewer#2, Concern # 5 (Literature comparison)
*Table 9 provides a useful overview of related studies. However, several entries are based on title- or abstract-level assessments. Please verify the most directly relevant publications in greater detail and revise the novelty discussion where necessary.*

**Author response:** See Reviewer 1, Concern 3. Four title-level entries re-read and rewritten, three works added, no title-level entries remain, novelty paragraph rewritten around the systematic search.

**Author action:** Rebuilt Table 11; rewrote Section VI-F.

## Reviewer#2, Concern # 6 (Hold-out evaluation)
*The manuscript reports 192 hold-out conditions, including nine conditions that are re-evaluations of an equivalent realizable delay. Please maintain a consistent distinction between the total evaluated conditions and the 183 distinct operating conditions, particularly when summarizing robustness results.*

**Author response:** See Reviewer 1, Concern 5. The convention (192 evaluations, 183 distinct conditions) is stated once in Section IV and applied throughout, robustness summaries included.

**Author action:** Added the convention sentence; corrected the wording where needed.

## Reviewer#2, Concern # 7 (Presentation and terminology)
*Please clarify whether the experimental protocol was independently preregistered or internally frozen before the optimization campaign. A final editorial review should also address remaining submission placeholders and improve the consistency of terminology and notation.*

**Author response:** Internally frozen, not independently preregistered: the protocol file was hash-stamped before the first optimisation run and every later change is time-stamped in a change log; both were produced by the authors and are in the package; no independent registry was used. "Pre-registered" is replaced throughout (Abstract, Sections I, IV, V-A, V-D, VII, caption of Table 3) and the explanation is in Section IV. The arms added for this revision were declared in the same change log before running. Placeholders removed: Data Availability (repository, DOI, hash) and the funding footnote. Notation and terminology (T_di, T_s, T_p, R_v, f_c, g, SCR; hold-out evaluations versus distinct conditions; sampled map, averaged twin, switching converter) were checked for consistency.

**Author action:** Replaced the term and added the explanation in Section IV; completed Data Availability and the funding footnote; editorial corrections.

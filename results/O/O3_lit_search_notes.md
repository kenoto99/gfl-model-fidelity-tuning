# O3 – Literature search notes (raw, phase O)

Output: `O3_lit_search_raw.csv`, 34 entries (O01–O34). 32 are VERIFIED and 2 are PARTIAL (O05, O07). No entries are NOT VERIFIED. None of these entries repeats a DOI that is already in the project matrix.

## Sources and how each entry was verified
- **Crossref REST API (api.crossref.org) through WebFetch.** Used for O01, O02, O03, O09, O12, O14, O15, O16, O17, O20 and O21. Crossref rate-limited WebFetch hard (HTTP 429) after a few calls. Several queries were refused, so some entries were verified another way.
- **Institutional repository records.** I used Pure/DSpace/EPrints records or author copies that print the DOI. These were Aalborg University VBN, Aalto ACRIS, EPFL Infoscience, Nottingham Worktribe, PolyU Pure, Cyprus Univ. of Technology KTISIS, Strathclyde Strathprints, UAH portal, UPNA observatorio and SBA OJS. They cover all the other entries. Each entry's `verification_method` column gives the exact URL and the fields that matched.
- **WebSearch (standard mode)** was used only to discover candidates. No entry relies on a search snippet alone.
- Blocked hosts: OpenAlex, dblp and the HIT scholar portal asked for permissions that were never granted. IEEE Xplore returned empty pages. I did not use curl.

## Queries used (WebSearch unless noted)
1. discrete-time z-domain small-signal model grid-following converter PLL computation delay IEEE Transactions
2. sampled-data model grid-connected inverter stability PLL lifted multirate IEEE
3. grid voltage feedforward instability weak grid LCL grid-connected inverter IEEE Transactions
4. "Impact of Digital Control Delay on Stability of Grid Following Converters"
5. "High-Fidelity Averaged Model of Grid-Following Inverter for Stability Analysis Considering the PLL Influence"
6. "Small-signal modeling of digitally controlled grid-connected inverters"
7. Wang Blaabjerg Loh "Virtual RC damping" LCL-filtered … 2015 doi
8. "A review of multisampling techniques in power electronics applications"
9. Salis Costabeber Cox Zanchetta "Stability assessment … LTP theory"
10. Fan Miao "Admittance-Based Stability Analysis: Bode Plots, Nyquist Diagrams or Eigenvalue Analysis" (no record found)
11. phase-locked loop computation delay coupling grid-connected inverter weak grid delay compensation
12. Smith predictor delay compensation grid-connected inverter current control LCL
13. "Influence of delay on system stability and delay optimization of grid-connected inverters with LCL filter"
14. "Design considerations of digitally controlled LCL-filtered inverter with capacitor-current-feedback active damping"
15. metaheuristic particle swarm optimization tuning PLL and current controller grid-following converter weak grid eigenvalue
16. H-infinity robust controller design grid-connected converter LCL weak grid uncertain grid impedance
17. neutral-type time-delay system algebraic loop grid-connected converter voltage feedforward stability
18. grid voltage feedforward PLL interaction weak grid … feedforward
19. "Evaluations of current control in weak grid case for grid-connected LCL-filtered inverter"
20. PCC voltage feedforward filter design weak grid grid-following inverter stability
21. "An Improved Feedforward Control Method Considering PLL Dynamics …" (host blocked, so not verified)
22. averaged model versus switching EMT model discrepancy stability prediction … Nyquist
23. high-frequency resonance near Nyquist frequency digitally controlled grid-connected inverter sampling
24. eigenvalue sensitivity based optimization of control parameters grid-connected VSC weak grid
25. discrete-time state-space model three-phase grid-connected inverter PLL computation delay eigenvalue z-domain 2023–2025
26. Automatic Design of Robust Controllers for Grid-Tied Inverters based on PSO and Kharitonov's Theorem
27. "current controller for input admittance shaping of VSC-based grid applications"
28. "Small-Signal Stability Manifolds in Converter-Dominated Power Systems" (arXiv only, so rejected)
29. accuracy continuous-time Padé delay approximation versus discrete-time model stability prediction
30. Kwon Wang Blaabjerg Bak harmonic state-space
31. "Understanding small-signal stability of low-inertia systems"
32. "Full feedforward of grid voltage …"; "A real-time computation method with dual sampling mode …"
33. "Impedance-based analysis of interconnected power electronics systems" Zhang Molinas
34. Maccari Montagner "LMI-based control … LCL … uncertain parameters"; z-domain impedance GFL PLL 2024

Crossref `query.bibliographic` / `query.title` was also used for: Parker regions; Corradini; Xin grid-current feedback; Wang J. delay-dependent; Unified impedance; Design considerations (Wang/Bao/Ruan); Zou delay optimisation; Yang/Ruan/Wu impedance shaping; PCC voltage perturbation. The last one is already in the matrix (10.1109/TIE.2020.3045593), so it was dropped.

## Counts
- About 46 distinct candidates were looked at.
- **34 were kept**: 32 VERIFIED and 2 PARTIAL. O05 has no abstract or pages. O07 is missing volume, issue and pages.
- **About 12 were rejected or dropped**:
  - Already in the matrix: 10.1109/TPEL.2019.2917945 (symmetrical PLL) and 10.1109/TIE.2020.3045593 (PCC perturbation).
  - Not verifiable with an allowed source: Zhang/Xia/… "Improved feedforward considering PLL dynamics" (TIA?); Yang/Ruan/Wu dual-sampling real-time computation; Maccari et al. LMI (IEEE doc 6587559, empty page); Fan & Miao (no record found); Zhang C. et al. impedance-network operator (arXiv record, no journal DOI seen).
  - Preprints or out of scope: Liu/Zhou/Molinas arXiv 1807.05744; "Small-signal stability manifolds" (arXiv 2026); Borin et al. 2020 (a PMSM application, not grid); Yu et al. 2025 (a frequency-locked loop, not stability).
  - Dannehl et al. TIA 2010 was not searched for lack of time. It is suggested for a follow-up.

## Assessment per topic: what is already established and what is not
I have tried not to overclaim. Several of the project's "findings" are already known in principle.

**T1 – Sampled-data / z-domain models.** Prior work already shows that z-domain models of digitally controlled grid converters predict instabilities that averaged continuous models miss (O01; O02 and O34 for LCL; O18 standalone). O06 (Pirsto et al., TIE 2021) is a full sampled-data (inter-sample) admittance model. It covers the measurement interface, a one-sample delay and a PLL, validated above Nyquist. That is the closest prior art, and the project cannot claim "discrete-time GFL modelling with PLL + delay" as new. What appears *not* covered: an explicit one-sample state map that combines all of the following, used as an optimisation objective:
- SRF-PLL;
- a dq PI controller with a first-order predictor;
- PCC-voltage feed-forward;
- a **period-averaged** PCC-voltage measurement;
- a fractional delay;
- optional supplementary damping and capacitor-current active damping.

This should be confirmed by reading O06 and O05 in full.

**T2 – Delay, PLL coupling and compensation.** PLL frequency coupling with a 1.5Ts delay is standard in continuous form (O03). O04 shows the Padé-delay practice and its delay-stability trend. Treating delay as a design variable (O16, O17) and compensating it with a Smith predictor or lead in discrete time (O18) is established. Not found: an analysis of the **feed-through created by a predictor + feed-forward path** in a sampled GFL model. Also not found: the condition that its spectral radius must be < 1 for well-posedness or stability. This looks uncovered, but the searches here were not exhaustive (query 17 found nothing specific).

**T3 – Near-Nyquist, aliasing and the sampling scheme.** It is well established that sampling and acquisition details change high-frequency and near-Nyquist admittance and stability. This includes multisampling (O09, O10), aliasing of switching ripple (O11), acquisition low-pass effects on the admittance (O07), sideband effects (O08) and inter-sample effects (O06). O08 explicitly shows a near-Nyquist resonance that averaged/ZOH models cannot predict. So "continuous or ZOH models mis-estimate near-Nyquist damping" is **not novel as a qualitative claim**. What may be new is narrower and quantitative: modelling the *period-averaged measurement* moves the near-Nyquist damping from ≈0.15 to ≈0.08, in agreement with EMT, for a GFL with PLL and feed-forward. Caveat: the project's EMT is averaged, so the sideband effects in O08 are outside its validation scope.

**T4 – LCL resonance and active damping with delay.** This is mature. The fs/6 critical frequency and delay-induced negative virtual resistance are established (O12, O13, O15). So are grid-current alternatives (O14) and delay-dependent single-loop stability (O16). Robust weak-grid designs without active damping exist (O19, O34). The finding that designs optimised for an L filter fail once PCC capacitance or an LCL filter is added follows from this literature. It should be framed as a *consequence / caution*, not a discovery.

**T5 – PCC voltage feed-forward and well-posedness.** These points are firmly established:
- Grid-voltage feed-forward lowers the output impedance and destabilises weak-grid operation (O20, O21, O24).
- Its effect depends on the resonance band: it helps below fs/4 to fs/3 and destabilises above fs/3, as shown in a *discrete* model by O23.
- Implementation choices can even turn it into a damping aid (O25).
- O22 is the original full feed-forward scheme.

Not found: a treatment of the algebraic-loop / neutral-type (feed-through) well-posedness of predictor + feed-forward in GFL converters. The general neutral-type theory (Michiels & Niculescu) is already in the matrix. Converter-specific coverage looks thin, but absence of evidence from about 3 queries is weak evidence.

**T6 – Model fidelity.** Several papers already show that model class changes stability conclusions:
- LTI vs LTP/HSS models (O26, O27);
- averaged vs sideband-aware models (O08);
- continuous vs inter-sample models (O06);
- discrete vs averaged models (O01).

O05 claims a "high-fidelity averaged GFL+PLL model" and must be read before any fidelity claim is made. O28 and O29 are general context. A systematic *benchmark comparison* of continuous-exact-delay vs ZOH vs averaged-measurement sampled models against EMT for a GFL with PLL and feed-forward was not found. That comparison is a plausible, modest contribution.

**T7 – Robust or optimisation-based tuning.** Many methods already exist:
- surrogate/black-box optimisation (O30);
- LMI H∞ robust to delay and grid impedance (O31);
- H∞ admittance shaping (O32);
- PSO with a Kharitonov certificate under grid-impedance uncertainty (O33).

None of the verified papers reports that **controller rankings or comparative conclusions change with the modelling assumptions** used inside the objective. No paper was found on this. It is the most defensible gap, but it is a methodological point, not a new controller. Note that O30 and O33 use reduced or continuous models, which is exactly the kind of setup whose ranking stability the project questions.

## Caveats
- O02's content description comes from its title only, because the abstract was not retrieved.
- O05's relevance is judged from its title only.
- O28's relevance to model fidelity is not confirmed by its abstract.
- Volume, issue and pages for O07 still need completing.
- Crossref throttling meant that 23 entries rest on repository records rather than Crossref. These should be re-checked against Crossref (`https://api.crossref.org/works/<DOI>`) before submission.

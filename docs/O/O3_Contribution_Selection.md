# O3.4 — Candidate scientific contribution: selection

The brief offers three candidates and asks for **one**.

| candidate | what Phase O can support | what it cannot support |
|---|---|---|
| **A. Sampled-data stability methodology** — a validated approach for choosing and verifying controller optimisation objectives | A verified linearised sampled-data map (exact ZOH plant integration, fractional delay, period-averaged measurement, discrete controller) used *as the objective* of a matched robust optimisation; a pre-registered verification chain (averaged-EMT twin NRMSE ≤ 0.044, 37/37 lightly damped modes, T_s → 0 continuation to the continuous model, one external classification benchmark 4/4); the demonstration that the objective model moves the optimum (T_p driven to its bound) and changes the hold-out damping of the resulting designs from 0.09 to 0.30 while the original objective ranks the two design sets the other way round. | Novelty of the *modelling* (established: O01, O06 …); validation of damping values against the switching converter (ripple-limited); a systematic literature search. |
| B. Model-fidelity-aware co-design — how filter dynamics, delay and feedback architecture change robust rankings | The attribution table (O2.5): filter capacitance/resonance ≫ delay > feed-forward > measurement averaging; no undamped feasible LCL design; AD required and delay-limited. | Everything here reproduces established LCL/AD theory (f_s/6, delay-induced negative damping, voltage feed-forward as damping). It is a sound *caution*, not a method; and the SSDC-after-AD question is unanswered (stop rule 2). |
| C. Negative/methodological comparison — SSDC benefits vanish under stronger baselines and better models | Verdict C reproduced under a third objective model, with the SSDC gain collapsing in 7/10 B winners and no effect in the SSDC's own band. | A negative result on one SSDC structure and one envelope; the previous phases already established it under two models; the literature (M11 etc.) studies other SSDC designs. Thin as a stand-alone paper. |

## Selection: **A**, in its narrow form

The one contribution the evidence supports is the **objective-model dependence of robust controller optimisation for digitally controlled grid-following converters, demonstrated with a verified sampled-data objective**: the same optimiser, bounds, training set and constraints yield designs whose ranking against the previous designs reverses between the continuous objective and the sampled-data objective, and the independent averaged EMT — and, for stability and transients, the switching EMT — side with the sampled-data objective. The near-Nyquist branch mechanism (chain-root continuation, Nyquist pinning, measurement-averaging dependence) is the explanatory core and is new as *quantified evidence* for this converter class.

Candidate B's attribution results and candidate C's negative SSDC result are **supporting evidence** of A's thesis ("the objective model decides the ranking"), not separate contributions; they would be reported as such, briefly, and the SSDC would not appear in the title.

## What is **not** claimed

- No new stability theory, no new controller, no new LCL damping method.
- No hardware or switching-level validation of damping values.
- No claim that finding the error in the Phase-M/N objectives is itself a contribution (brief O3.3).
- No generalisation beyond the L/LCL, 5 kHz, SRF-PLL, dq-PI-with-predictor converter class studied.

## Preconditions (from the novelty assessment) before the contribution can be called validated

1. Full reading of O05 (Goñi et al. 2023) and O06 (Pirsto et al. 2021) and a systematic search on "discrete-time / sampled-data model as the objective of controller optimisation for grid-connected converters".
2. Either a switching-level damping validation method that handles the stationary ripple content, or an explicit statement that the damping values are validated at the averaged level only.
3. Convergence of the A and C arms (gate not met) or a statement that the comparison is at equal budget.

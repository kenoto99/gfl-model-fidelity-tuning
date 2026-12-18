# K4.4 — Saturation-Aware Control and Implementation Audit

**Status: COMPLETED.** Code reviewed: `src/K_sim4.py` (continuous controller + exact delays; the Stage-4 simulator, bit-identical to Stage-3 `K_sim3.py` with the new options off — asserted in `K4_1_specs.py`), `src/K_sim4d.py` (sampled-data variant, K4.6), `src/K4_model.py` (linear model). Ablation: `src/K4_4_ablation.py` → `results/K/K4_4_ablation.csv`, log `logs/K/K4_4_ablation.log`.

## 1. What the implementation actually does (line-level review of `K_sim4.simulate`)

| Feature | Implementation | Verdict |
|---|---|---|
| Total current-magnitude limiting | `iql = clip(iq*, ±1.1); idm = sqrt(1.1² − iql²); idl = clip(id*, ±idm)` — the SSDC output u is added to i_d* **before** the limiter, so the limiter can remove the SSDC contribution; the limited reference is used both in the PI error and in the integrator | reactive priority, algebraically consistent |
| Active/reactive priority | reactive first (see above) | as declared |
| Converter-voltage limit | magnitude scaling `v_sat = v_cmd · min(1, 1.25/\|v_cmd\|)` (angle preserved) | standard |
| Back-calculation anti-windup | integrator derivative `dγ = (i* − i_fb) + (v_sat − v_cmd)/K_pi` (tracking gain 1/K_pi) | correct; applies to the voltage limit only. The current-reference limiter needs no anti-windup because it acts on the reference, not on an integrator output; the SSDC chain (washout, LPF, lead-lag) contains no integrator, so clipping its output cannot wind anything up |
| SSDC output limiting | `u = clip(−K·y_ll, ±0.10)`; the clip flag is recorded every step and the "clipped_at_end" class is applied | consistent |
| Divergence rule | \|Δω\| > 0.2 pu persisting for 20 ms (`persist`), non-finite state, \|i\| > 5 pu, or PLL angle more than 2π from the grid phase | as Stage 3, plus the frequency-offset correction of K4.3 |
| Controller state initialisation | every run starts at the exact equilibrium of the same configuration (`CutS3.equilibrium`); SSDC filter states 0 (u = 0 at equilibrium through the washout); delay buffers pre-filled with the equilibrium voltage; PLL filter state initialised | pre-event drift ≤ 1e-14 pu |
| Bumpless transfer | the only switched quantity is the scheduled gain K(t); its change is applied as a multiplicative gain on a non-zero filter output, so a step in K is a step in u. Mitigation: a gain rate limit `K_rate` (20 s⁻¹ in K4.3). No other bumpless logic exists | documented limitation; its effect is quantified in §3 |
| Gain / phase rate limitation | only K is scheduled; φ and f_ll are fixed; dK/dt ≤ K_rate | as declared |
| State consistency during scheduling | filter states are not touched when K changes | consistent |
| Delay and sampling | continuous controller, pure transport delays (inner T_di multiple of dt, SSDC 1 ms) with half-step interpolation inside RK4; the sampled-data model is a separate simulator (K4.6 §5) | continuous idealisation; cross-validated |
| Measurement error / noise | Gaussian noise added to v_q (PLL input) and to the SSDC input every step; a measurement-gain step on the PCC voltage can be applied as an event (affects PLL, feed-forward and predictor; P/Q/V are computed from the true voltage) | consistent |

**Algebraic consistency checks:**
- P, Q and \|V_pcc\| are always computed from the true network voltage and current; the limiter affects only what enters the delay buffer and the integrator.
- The exact equilibrium used for initialisation satisfies the limited equations because the limits are inactive at every operating point (checked in the linear model, `limits["inactive"]`).
- The linear model (`CutK4`) and the nonlinear simulator agree in the small-signal regime (K4.6 §3: ≤ 0.6 % of the step for 0.002–0.1 pu reference steps), which would not hold if the limiter, states and power calculation were inconsistent.

## 2. Hardware, sensing, estimation, computation and maintenance

| Architecture | Extra sensing | Extra estimation | Extra computation / states | Extra tuning / maintenance | Failure modes added |
|---|---|---|---|---|---|
| A (g), B (PLL filter), C (R_v) | none (uses the PCC voltage and converter current already measured) | none | 0–1 filter state | 1–2 parameters | none |
| D (predictor) | none | needs the filter model (X_f, R_f) and a delay estimate T_p | 0 states, one algebraic correction | T_p; sensitive to filter-parameter error (hold-out H2: x_f ±15 %) | mismatch degrades damping, does not destabilise in the tests |
| E / F (SSDC) | none (uses the PLL frequency, an internal signal) | none | 4 filter states + a 1 ms delay buffer + output clip | K, φ, f_ll; must be re-verified with the inner loop (E's inner loop depends on it) | clip-induced nonlinearity; its own delay is a sensitivity (Stage 3 H5a) |
| G (scheduled SSDC) | none | **an SCR estimate** (impedance estimation or a TSO signal), with reporting delay and error | as F + the schedule | K0, K1 and the estimator | wrong or late estimate (V17 in K4.3 and H6 in the hold-out) |

The SSDC adds no sensor, but it is the only option whose benefit (where any) depends on a correctly tuned interaction with the inner loop, and the scheduled version is the only option that requires an estimator.

## 3. Ablation of the implementation features (`K4_4_ablation.csv`)

Scenarios: 20 % sag at SCR 1.25 (V3), 25° phase jump at SCR 1.25 (V5), SCR step 3 → 1.25 (V6), SCR step with a −20 % SCR estimate reported 100 ms late (V17, scheduled designs). Entries: outcome, peak |ΔP| (pu); the SSDC clip fraction is given where it is non-zero. Seed 7 of the noise.

| Design | Scenario | base | no SSDC clip | clip ±0.05 | no current/voltage limits (no anti-windup) | no noise | no K rate limit (G) | T_rep = 0 (G) |
|---|---|---|---|---|---|---|---|---|
| ALL_SSDCfree, R | V3 | settled 0.408 | = | = | settled 0.408 | = | | |
| ALL_SSDCfree, R | V5 | **wrong eq. 1.211** | = | = | **settled 0.117** | wrong eq. | | |
| ALL_SSDCfree, R | V6 | settled 0.350 | = | = | 0.351 | = | | |
| F_ALL+SSDC, R (K 0.06) | V3 / V5 / V6 | 0.410 / wrong eq. 1.214 / 0.364 | = | = | 0.410 / **settled 0.131** / 0.365 | = | | |
| G_ALL+schedSSDC, R | V3 / V5 / V6 / V17 | 0.416 / wrong eq. / 0.379 / 0.371 | = | = | 0.416 / **settled 0.134** / 0.380 / 0.372 | = | 0.416 / wrong eq. / 0.380 / 0.371 | 0.416 / wrong eq. / 0.379 / 0.380 |
| ALL_SSDCfree, P30 | V3 | diverged (I_peak 1.24) | = | = | diverged (I_peak 1.19) | = | | |
| ALL_SSDCfree, P30 | V5 | settled 0.227 | = | = | settled 0.078 | = | | |
| ALL_SSDCfree, P30 | V6 | 0.430 | = | = | 0.445 | = | | |
| F_ALL+SSDC, P30 (K 0.00) | V3 / V5 / V6 | diverged / 0.227 / 0.419 | = | = | diverged / 0.080 / 0.430 | = | | |
| G_ALL+schedSSDC, P30 (K(1.25) 2.1) | V3 | settled 0.417 | = | 0.426 (clip 1.8 %) | 0.417 | = | 0.417 | 0.417 |
| G_ALL+schedSSDC, P30 | V5 | 0.241 | = | 0.241 (clip 0.3 %) | 0.043 | = | = | = |
| G_ALL+schedSSDC, P30 | V6 | 0.355 | = | 0.366 (clip 0.6 %) | 0.360 | = | **0.307** (clip 0.3 %) | 0.355 |
| G_ALL+schedSSDC, P30 | V17 | 0.360 | = | 0.361 (clip 0.3 %) | 0.361 | = | 0.360 | **0.342** |
| F5 (Stage 3) | V3 / V5 / V6 | 0.535 / 0.262 / 0.539 | = | = | 0.535 / 0.142 / 0.558 | = | | |
| S3 (Stage 3, K 1.53) | V3 | 0.459 | = | 0.466 (clip 1.7 %) | 0.459 | = | | |
| S3 | V5 | 0.259 | = | 0.259 | 0.066 | = | | |
| S3 | V6 | 0.403 (clip 0.4 %) | **0.399** | **0.496** (clip 1.1 %) | 0.408 | = | | |
| B4 (Stage 2, K 2.7) | V3 | 0.418 (clip 0.8 %) | 0.418 | 0.440 (clip 2.5 %) | 0.418 | = | | |
| B4 | V5 | 0.280 | = | 0.280 (clip 1.2 %) | 0.080 | = | | |
| B4 | V6 | 0.451 (clip 1.0 %) | **0.361** | **0.555** (clip 1.4 %) | 0.454 | = | | |

**What the ablation shows:**
1. **The SSDC clip costs performance for the high-gain designs and is irrelevant for the co-optimised ones.** Removing the ±0.10 pu clip lowers B4's SCR-step peak from 0.451 to 0.361 pu (−20 %) and S3's from 0.403 to 0.399; halving it raises them to 0.555 and 0.496. The Stage-4 winners (F, G with K ≤ 2.1, effort ≤ 0.44) never reach the clip, so the clip neither helps nor hurts them.
2. **The converter-voltage limit decides the 25° phase jump.** With the limits removed, the class-R designs ride through (peak 0.12–0.13 pu) and every design's peak falls by a factor 1.8–3.9; with the limits on, the slow-PLL designs lock onto a spurious saturated equilibrium. The limit is physical (1.25 pu converter voltage); the result is a property of the slow PLL, not of the limiter implementation (the P-class designs ride through with the same limiter).
3. **The current limit is never the deciding element** in these scenarios (fraction ≤ 1.7 %, severity ≤ 0.15 pu); the 20 % sag divergence of the P30 pair occurs with and without limits (peak current 1.24 vs 1.19 pu), so it is a dynamic loss of synchronism, not a limiter artefact.
4. **Noise** changes no outcome and no peak by more than 0.001 pu.
5. **Scheduling logic (G):** the gain rate limit *slows* the beneficial gain increase after a step to a weaker grid (peak 0.355 with the limit vs 0.307 without, V6) — a trade-off between bumpless transfer and response; a zero reporting delay improves the V17 peak from 0.360 to 0.342. Neither changes any outcome. The scheduling adds no artificial instability in these tests, but an estimate that is wrong in the other direction (SCR over-estimated → K too small) was not tested beyond the ±20 % linear hold-out (H6: 300/300 stable).

## 4. Artificial vs physical transients

- Gain scheduling with the 100 ms reporting delay produces a **controller-caused** transient when K jumps after the SCR has already changed; with the rate limit (20 s⁻¹) it is a ramp. The comparison "Trep_0 vs base" in §3 isolates this from the grid-caused transient of the SCR step itself.
- No other switching exists in the implementation; every other transient in K4.3 is caused by the grid event.

## 5. Conclusion of K4.4

1. The limiter, anti-windup, initialisation and power calculation are algebraically consistent; the linear and nonlinear models agree in the small-signal regime; every run starts from the exact equilibrium.
2. The implementation has no bumpless-transfer logic beyond a gain rate limit, and only K is scheduled; this is documented and its effect quantified (≤ 0.05 pu in peak ΔP, no outcome change).
3. The SSDC output clip is a real constraint only for the Stage-2/3 high-gain designs; the Stage-4 saturation-aware designs stay far from it (effort ≤ 0.44, clip 0 %).
4. The converter-voltage limit, not the SSDC, is the element that separates the design classes in the large-signal tests: it turns the damping-optimal slow-PLL designs into designs that lose synchronism under a 25° phase jump.
5. **Hardware/sensing:** the SSDC needs no extra sensor; the scheduled SSDC needs an SCR estimator (an additional algorithm with its own latency and error); the predictor needs the filter parameters and a delay estimate. The SSDC-free alternatives need nothing beyond the standard measurements.

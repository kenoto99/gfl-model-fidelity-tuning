# K Stage 2 — Independent Review of K3 (Inner-Loop/PLL Redesign) and K4 (PCC Feed-Forward Ablation)

**Reviewer:** independent reviewer agent, not the author of K3/K4.
**Date:** 2026-10-09
**Scope:** `docs/K/K3_Current_Loop_PLL_Redesign.md`, `docs/K/K4_PCC_Feedforward_Ablation.md`, the code they cite, and `results/K/K3_*`, `K4_*`, `K34_summary.json`. No existing file was modified. Reviewer scripts were run from a separate scratch directory with `python3 -I`. Total compute was about 3 min on 2 cores.

## Verdict: K3/K4 CONFIRMED WITH CORRECTIONS

- **Numbers.** The saved numbers reproduce. Of 34 spot checks, 28 match and 6 do not; all 6 are wording, range or coverage errors, not computational ones. Two key claims were also re-derived with an independent model implementation.
- **K3's main claim is supported within its stated scope:** delay-aware retuning of the PI and PLL stabilises SCR 1.25–3.0 × 0–450 µs without an SSDC, confirmed with exact delays.
- **K4's conclusions understate the SSDC:**
  - **Wrong claim.** K4 says reduced-gain FF without an SSDC gives "the highest robust damping found in Phase K". That is false. The highest J_rob in Phase K is **R_ff(g = 0.75) + SSDC: 0.637 on the design set and 0.557 out of sample**, against 0.516 and 0.499 for the best SSDC-free design (g = 0.5).
  - **Not a one-point niche.** The reviewer's probes show that this SSDC increment covers a band of FF gains (g ≈ 0.7–0.8), and that no SSDC-free design on a finer g grid reaches it.

---

## 1. Physics and code review (Task 1)

| Item | Finding | Severity |
|---|---|---|
| PI/PLL gain parametrisation (`K3_model.design_gains`) | K_pi = 2πf_cl·X_f/ω_b gives an open loop of ω_c/s on the filter inductance. K_pp = 2ζω_n/ω_b and K_ip = ω_n²/ω_b give s² + 2ζω_n s + ω_n² with δ' = ω_b·Δω and |V| = 1. The parametrisation is correct, and identical in CutK and K_sim (both call `design_gains`). | OK |
| Angle rotation `rot` | For an uncompensated delay, v^g(t) = v^g_cmd(t−T)·e^{−jω₀T}. A constant complex scalar commutes with an identical scalar delay on both axes, so applying the rotation on the command side, before the buffer, is exact. CutK (`vcmd = vcmd_c/emj·e^{j rot}`) and K_sim (`vsat_g = vsat/emj·rot`, stored in the buffer) agree. Caveats: "ideal compensation" uses the nominal ω₀ rather than ω_PLL, so the dynamic ω_PLL·T term is not modelled; ω₀ = 2π·50 is correct (F0 = 50 Hz). | OK, scope caveat |
| Predictor `pred` | i_p = i + T_p·(ω_b/X_f)(v_act − v_pcc − R_f i − jX_f i) equals i + T_p·di/dt exactly; the reviewer verified that it matches the plant equation in the grid frame. It omits the frame-rotation term −jω_b·Δω·i_c in the control frame (second order). **It is not a Smith predictor:** it uses only the already-applied voltage v_act, not the commands in flight during [t−T, t]. It is a model-based derivative (lead) feedback with an ideal model (no X_f mismatch tested). The "Smith-type" label should be dropped. | Wording |
| T_p inconsistency | K3 §2 says T_p = 300 µs for the compensation-variant table. `K3_design.evaluate` builds CutK without `Tp`, so **T_p = T_di (delay-matched)** in `K3_comp_variants.csv`, while C6 in `K3_validate`/K_sim uses T_p = 300 µs. Effect: J_rob 0.3514 (variants) vs 0.3507 (C6). Small, but the table caption is wrong. | Minor defect |
| FF variants | full: v_ff = g·v_pc. off: v_ff = 0, and the integrator absorbs the steady state; `equilibrium` re-solves with an fsolve residual guard of 1e-9 and raises on failure. No −9 failure flags were found in any grid file. filtered: first-order LPF in the control frame with 2 states, initialised at v_pc. CutK and K_sim implement identical equations. Checks g = 0 ≡ off and 100 kHz filter → full are reproduced. | OK |
| Neutral-type delay loop | With PCC-voltage FF (no filter capacitor), v_pcc depends algebraically on v_act, so D ≠ 0 in the delay channel (a neutral DDE). The difference operator has gain ≈ g·X_g/X_t < 1 (≈ 0.84 at SCR 1.25, g = 1), so the essential spectrum lies at Re ≈ ln(0.84)/T < 0. This is safe in the studied range, but it should be stated, because Padé screening of neutral systems needs that condition. | Add statement |
| Padé-5 screening + exact re-validation | Adequate for the design set. In every validated case (570 rows), Padé-5 vs exact differs by ≤ 1.1e-11 in both ζ_min and max Re. Two caveats. (i) In 471/570 rows max Re is the washout pole −2 1/s, so the "max Re agreement" headline mostly compares that real pole; the ζ agreement is the meaningful one, and it also holds. (ii) Delay margins use a Padé-5 scan up to 3 ms, where ωT reaches about 5 rad at 400 Hz. The AP check at m − 2 µs confirms stability there, but it cannot exclude an earlier unstable delay window if Padé-5 missed it. Low risk, but the margins should be labelled "first crossing found". | Minor |
| K_sim at T_di = 0 | `Ni = max(1, round(Tdi/dt))` gives zero-delay runs a 25 µs delay. No K3/K4 time-domain run uses 0 µs, so there is no current impact; it is a latent defect. | Latent |
| TA small-signal check | The 81/81 agreement is real but weakly discriminating. Only 5 runs are unstable, and every stable run's exact max Re is −2 (the washout pole). TA confirms the classification only, not the damping. | Wording |
| Outcome classifier | "settled" means ptp(P) < 0.01 pu over the last 0.3 s of a 1 s window. This is a finite-window criterion, and a slowly growing mode below 0.01 pu would pass. | Wording (see §5) |
| Bugs that change conclusions | **None found.** | — |

## 2. Spot checks of reported numbers against saved files (Task 2)

| # | Claim (doc) | File | Saved value | Result |
|---|---|---|---|---|
| 1 | ORIG J_rob −0.228, 23/30 (K3 §3) | K3_selection.json | −0.22849, 23 | OK |
| 2 | R = 100/5/8/0.5, J_rob 0.329 | K3_selection.json | 0.32873 | OK |
| 3 | PLL-only 200/20/20/0.5, J_rob 0.155, 30/30 | K3_selection.json | 0.15471, 30 | OK |
| 4 | PI-only 300/5/35/0.5, J_rob −0.108, 28/30 | K3_selection.json | −0.10769, 28 | OK |
| 5 | 292/504 designs with J_rob > 0 | K3_selection.json | 292 | OK |
| 6 | Post-hoc: f_cl ≥ 200, f_n ≥ 15–20 gives J 0.19–0.20, 30/30 | K3_inner_grid.csv | 0.196 (200/5/15), 0.194 (200/5/20) | OK |
| 7 | "Robust damping improves monotonically as PLL **and** current-loop bandwidths fall" | K3_inner_grid.csv | f_cl monotone (0.329 → 0.128); **f_n flat** (best J 0.329/0.327/0.326/0.325 for f_n = 8/10/12.5/15 Hz) | **MISMATCH** |
| 8 | Comp. variants R uncompensated −0.130, unstable at 450 µs | K3_comp_variants.csv | −0.1304, 28/30; **but J_100…200 = 0.40–0.47 > nominal 0.35** | OK; incomplete (§4) |
| 9 | Delay margins ORIG 89/273/461/704/930; R 1842…2115 | K3_delay_margins.csv | 88.8/272.8/460.6/703.8/929.9; 1841.7/…/2115.1 | OK |
| 10 | ORIG boundary 1.426 / 1.587; ORIG+SSDC\* 1.059 / 1.17 | K3_boundaries.csv | 1.4256 / 1.5870; 1.0594 / 1.1717 | OK |
| 11 | OOS: ORIG 499/540, −0.23, 39 %; R 540/540, 0.31, 100 % | K3_validation.json | 499, −0.2285, 0.389; 540, 0.3131, 1.0 | OK |
| 12 | SSDC on ORIG/R/P_300: Δ +0.308/+0.034/+0.043; 571/217/311 improving | K3_selection.json | 0.3077/0.0337/0.0429; 571/217/311 | OK |
| 13 | R+SSDC\* OOS 0.347 / 0.327 / 0.312 at Td 1/0.5/2 ms | K3_oos.csv | 0.3471/0.3274/0.3116 | OK |
| 14 | R + Phase-B SSDC: 0.285 design, 0.248 OOS | K3_validation.json | 0.2846/0.2481 | OK |
| 15 | Mechanism: with R the critical mode is ~7 Hz PLL (ζ ≈ 0.35); current-loop modes at ζ ≈ 0.43–0.54 | K3_mode_tables.json | True at 300 µs. **At 450 µs (the J_rob-binding case) the critical mode is 103.5 Hz, ζ = 0.329, "network current"**, plus a 46 Hz mode at ζ = 0.354 | **MISMATCH** (incomplete) |
| 16 | TB: ORIG 8 diverged + 1 limit cycle; ORIG+SSDC\* 3 diverged | K3_td_runs.csv | 8 + 1; 3 | OK |
| 17 | id-step rise/overshoot: R 2.2–3.2 ms / 15–27 %; R+SSDC 13–20 %; C6 10–21 % | K3_td_runs.csv | 2.2–3.2 / 15.2–26.6; 12.6–19.6; 9.5–20.6 | OK |
| 18 | SSDC on R peak \|u\| ≤ 0.007 (steps, sags), 0.036 (SCR step) | K3_td_runs.csv | 0.0066, 0.0042, 0.0359 | OK |
| 19 | K4: g = 0 ≡ off (59.625); 100 kHz filter 32.83 vs 32.64 | K4_summary.json | 59.6253 both; 32.832 vs 32.636 | OK |
| 20 | K4 R_ff J_rob: g0.75 0.483, g0.5 0.516, off 0.352; designs as tabled | K4_summary.json | 0.4827, 0.5156, 0.3517; designs match | OK |
| 21 | Exact/AP agreement 300/300 | K4_summary.json | 300/300 | OK |
| 22 | "Filtering … shrinks the set of acceptable designs" | K4_summary.json | filt: 26–235; **but g0.5: 107, g0.25: 38, off: 18** are smaller still | **MISMATCH** (one-sided) |
| 23 | Critical modes: full ORIG 39.4 Hz, ζ −0.131, PLL 0.54; g0.25 R_ff 22.5 Hz current-PI 0.51 | K4_critical_modes.json | 39.4/−0.131/0.54; 22.5/0.465/0.51 | OK |
| 24 | "filt 200 Hz: no FF-filter participation listed" (ORIG) | K4_critical_modes.json | FF-filter share 0.13 | MISMATCH (minor) |
| 25 | "For … filtered variants the critical mode moves to a current-integrator or FF-filter/network-current mode" (R_ff) | K4_critical_modes.json | **filt100 R_ff: 15.6 Hz PLL 0.72; filt800 R_ff: 8.8 Hz PLL 0.83** | **MISMATCH** |
| 26 | "every architecture tolerates 1.3–2.7 ms"; concl. 2 "1.4–1.8 ms" for g = 0.5–0.75 | K4_delay_margins.csv | min 1247 µs (g0.5, SCR 3.0); g0.5–0.75 range 1247–1837 µs | **MISMATCH** (1.25–2.66 ms; 1.25–1.84 ms) |
| 27 | SSDC ΔJ on R_ff: g0.75 +0.154 (2.7, −30°, 38 Hz), off +0.073 | K4_ssdc_by_ff.csv | 0.1542, 0.0733 | OK |
| 28 | "small (+0.02 to +0.07) in 8 of 10 … reverses OOS in 4" | K4_ssdc_by_ff.csv, K4_oos_summary.json | 8/10 only with rounding (0.016, 0.073). **filt50 +0.093 also holds OOS (0.272 → 0.353)**. Full g = 1 also drops OOS (0.3131 → 0.3116), so 5 reversals if marginal ones count. | Partial MISMATCH |
| 29 | OOS g0.75: 0.458 → 0.557; g0.5: 0.499 → 0.426 | K4_oos_summary.json | 0.4576 → 0.5575; 0.4987 → 0.4261 | OK |
| 30 | K4 TD ORIG failures 9/14/16/12/15; R_ff 0 | K4_td_runs.csv | 9/14/16/12/15; 0 | OK |
| 31 | R_ff peak current ≤ 1.14 pu, current limit never active | K4_td_runs.csv | max 1.134; frac_ilim = 0 | OK |
| 32 | K4s g0.75: overshoot 17–41 → 4–12 %; sag peak 0.059 → 0.049; settling 109 → 78 ms | K4s_td_runs.csv | 16.9–40.6 → 4.5–12.0; 0.059 → 0.049; 109 → 77.6 | OK |
| 33 | K4s SCR step peak current 1.095 → 1.014; SSDC clipped 1.6 % | K4s_td_runs.csv | 1.0952 → 1.0142; 0.0162 | OK |
| 34 | Fairness probe: best stays at ζ = 0.707, J = 0.483 | K4_fairness_probe.json | 8 Hz/0.707, 0.4827 | OK |

**Score:** 28 OK, 6 mismatches (7, 15, 22, 25, 26, 28). Also partial: #24, and the T_p caption issue in §1.

## 3. Independent verification (Task 3)

The reviewer wrote a separate implementation (scratch `indep.py`). It has its own:
- operating-point solve (|i| = 1, |V_pcc| = 1, v_q = 0);
- PCC voltage written as E + Z_g·i + (X_g/ω_b)·di/dt, not the author's a/r_c form;
- Jacobian;
- Padé realisation (order 6–8);
- Newton on det M(s) with a numerical derivative;
- rectangle argument-principle count (Re 0…3000 1/s, |Im| ≤ 2π·5 kHz).

| Check | Reviewer result | Author | Agreement |
|---|---|---|---|
| ORIG, g = 0.5 FF, **zero inner delay** (pure ODE) | Unstable at SCR 1.25 (+53.5 1/s, 21.6 Hz), 1.6 (+26.4), 2.0 (+0.97, 32.5 Hz); stable at 2.05 | boundary 2.017 at 0 µs; "unstable at zero delay" at SCR ≤ 2.0 | ✔ |
| R at SCR 1.25 / 450 µs, exact delays | max Re −2.000; ζ_min = 0.3287, set by a **103.5 Hz** mode; AP RHP count 0.000 | J_450 = 0.3287 | ✔ (exposes item 15) |
| R at SCR 1.25/300, 2.0/300–450, 3.0/300–450 (exact + AP) | all stable, AP = 0; ζ 0.352 / 0.439 / 0.405 / 0.469 / 0.469 | consistent | ✔ |
| R_ff(g0.75) vs + SSDC (2.7, −30°, 38 Hz), 30 design cases | J_rob 0.4827 → **0.6369** (both binding at SCR 1.25 / 0 µs) | 0.4827 → 0.6369 | ✔ |
| Same, exact, SCR 1.25 / 450 µs, Td 1 and 2 ms | ζ 0.643 / 0.613, AP = 0 | — | robust to Td |
| Strong grid (outside the design/OOS range), 450 µs, SCR 3/5/10/20 | all stable; R: 0.47–0.50; R_ff g0.5: 0.52 → 0.36 (decreasing); g0.25: 0.69 → 0.48; off: 0.58–0.70 | not tested | new; no failure |

**Reviewer fairness probes** (author's evaluator, same 30 cases and the same 1500-point SSDC grid):

| Probe | Result |
|---|---|
| SSDC on bandwidth-constrained full-FF designs (f_cl = 200 Hz, f_n = 20 Hz) | 200/5/20/0.5: 0.194 → 0.226 (+0.032). 200/20/20/0.5 (C2): 0.155 → 0.163 (+0.008). With full FF, the SSDC does **not** recover the bandwidth trade-off. This supports K3. |
| SSDC-free re-tune on a finer FF-gain grid g ∈ {0.6, 0.65, 0.7, 0.8, 0.9} (504 designs each) | best J_rob 0.493 / 0.479 / 0.497 / 0.485 / 0.445. **No SSDC-free design exceeds 0.516.** |
| SSDC on those re-tuned designs | g 0.7: 0.497 → 0.564 (+0.067). g 0.8: 0.485 → **0.622 (+0.137)**. |

**Conclusion of the probes:** the g ≈ 0.75 SSDC gain is **not a single-point niche**. It persists over g ≈ 0.7–0.8, and the resulting J_rob (0.56–0.64) beats every SSDC-free design the grid search found.

## 4. Fairness (Task 4)

1. **R on the lower bounds.** The trade-off is reported qualitatively (K3 §3, §5, §6.5), with time-domain cost (rise 2.2–3.2 ms vs 1.2–1.4 ms; 150 ms sag settling). Three corrections are needed:
   - (a) J_rob is flat in f_n from 8 to 15 Hz (Δ ≤ 0.004). The 8 Hz PLL is chosen by a numerically insignificant tie, and it causes the slow 150 ms recovery. A bandwidth-aware rule, such as the fastest design within 0.01 of the maximum, would pick 100/5/15.
   - (b) The binding mode at 450 µs is the ~104 Hz current/delay mode. J_rob therefore increases as f_cl falls toward and beyond the 100 Hz bound. The min-ζ metric structurally rewards slow loops, and this should be said explicitly.
   - (c) "PI-only is not sufficient" is a bound-limited statement: the PI-only optimum sits on f_cl = 300 Hz and f_z = 5 Hz.
2. **SSDC budget (1500) vs inner grid (504).** Point count is not the right fairness yardstick. The real asymmetries are:
   - (i) the design is sequential: inner loops are maximised for the same min-ζ metric first, and the SSDC only gets the residue;
   - (ii) the SSDC carries a fixed 1 ms delay, against 0–450 µs for the inner loop, and its washout and LPF are fixed;
   - (iii) no joint inner + SSDC search was done.

   With full FF the reviewer probe shows that this does not change the conclusion (+0.03 at f_cl = 200 Hz). With reduced FF it does matter (§3). The reverse fairness, re-tuning the inner loop before crediting the SSDC, is done correctly, and the "artefact of an untuned baseline" finding for ORIG + SSDC is valid.
3. **Out-of-sample set.** It is weak as an OOS test. It reuses the design SCR range (1.25–3.0) and a subset of the design delays, and varies only X/R (5/10/20) and the SSDC delay. Missing:
   - SCR < 1.25 and SCR > 3 (the reviewer checked SCR 5–20 above: fine);
   - delays > 450 µs (covered by the margins);
   - operating point and power level;
   - filter-parameter error (which matters for the predictor);
   - grid-frequency offset (which matters for nominal-ω angle compensation);
   - discrete-time sampling/ZOH (which matters for f_cl near fs/16.7).

   Rename it "X/R and SCR-interpolation robustness", or extend it.
4. **The g = 0.75 "niche" is under-characterised:**
   - It yields the **highest J_rob of Phase K** (0.637 design set, 0.557 OOS, 0.613 exact at Td = 2 ms), but the K4 table shows only Δ.
   - It holds over g = 0.7–0.8 (reviewer).
   - filt-50 Hz (+0.093 design, +0.081 OOS) and off (+0.073 / +0.071) are further robust positive cases.

   On the other side, it uses K = 2.7 and saturates the ±0.10 pu clip in the SCR step (1.6 % of the run). The time-domain "settled" outcome is a finite-window result with transient saturation, not proof of a stable response.
5. **Unstable cases not fully documented in K4:**
   - ORIG + best SSDC remains **unstable** for filt 100/200/400/800 Hz (stable 15, 9, 14, 29 of 30, J_rob < 0). The K4 §5 table gives only ΔJ.
   - The K3-R-not-re-tuned column gives stable counts only for "off". Saved values: g0.75 18/30, g0.5 6, g0.25 6, filt50 13.

## 5. Assessment of final claims (Task 5)

**(a) "Redesigned inner controls eliminate the apparent need for SSDC."**
- **Supported for stability** within the stated scope: nominal plant; no AC-voltage loop (J4 variant M3); voltage-support operating point; ideal nominal-frequency angle compensation; continuous-time control; SCR 1.25–3.0; delays ≤ 450 µs. It is exact-delay-confirmed and survives the reviewer's strong-grid check.
- **Overstated as a general statement about damping.** With reduced FF (g ≈ 0.7–0.8), an SSDC adds +0.07 to +0.15 in J_rob. The resulting design is the best found in Phase K and is not matched by any SSDC-free grid design (reviewer probe up to 0.516).
- **Required rewording:** "Inner/FF redesign removes the need for an SSDC *for stability*. An SSDC can still add damping beyond the best SSDC-free design found, in a reduced-FF region, at the price of a high gain that saturates in large disturbances."
- The K4 sentence "reduced-gain FF gives the highest robust damping found in Phase K … without any SSDC" is **factually wrong** and must be corrected.
- K4 conclusion 3, "the apparent SSDC benefit largely disappears", is correct for full FF and filtered FF, **understated** for g ≈ 0.7–0.8 and filt-50, and overstated in its framing of g = 0.75 as the single exception.

**(b) "A new controller-design contribution remains plausible."**
- **Plausible, and understated by K4**, but not yet demonstrated. The candidate contribution is no longer "SSDC versus no SSDC". It is a co-designed reduced-gain PCC feed-forward plus inner/PLL retune plus SSDC, which beats every SSDC-free design that was searched.
- To claim it, the following are needed:
  - a joint (not sequential) search with continuous g, together with the strongest SSDC-free alternatives the authors list as untested (finer grid, extra PLL filter, active damping);
  - an SSDC design with explicit saturation-aware or anti-windup handling, or a lower-gain variant, showing no large-signal degradation;
  - a wider robustness set (§4.3);
  - a bandwidth- or performance-constrained metric, so that the gain is not bought with slow loops.
- Until then, describe it as a "candidate". Novelty against the reduced-FF literature has not been assessed.

**Safeguard compliance:**

| Safeguard | Status |
|---|---|
| K1 erratum for the J3 SSDC Jacobian | Retained in K1. K3/K4 do not use J3 and do not restate the erratum; add a one-line cross-reference in any Phase-K synthesis. |
| No global-optimality claims | Complied with in K3 §2. K4 §2/§7 ("highest … found in Phase K") is phrased relative to the search, but it is wrong (§5a). |
| Participation labels | Disclaimers are present. However, K3 "the critical mode … becomes a slow 7 Hz mode" and K4 §3 "FF … sets the frequency of the PLL–grid mode … lowers its frequency (39 → 14–34 Hz)" treat the labelled root as one continuing mode **without continuation evidence** (Stage 1 item 3). Provide a root locus in g (1 → 0) and in the design parameters, or soften to "the least-damped root". |
| Finite-window survival with saturation | K4s "settled" with a clipped SSDC is presented as improved transients. Label it "finite-window (1 s) settling with 1.6 % SSDC saturation". |
| Untuned vs tuned comparisons | Handled well for ORIG + SSDC. Reverse fairness for the SSDC is only partial (§4.2). |
| Unstable, failed or saturated cases documented | K3: yes. K4: incomplete (§4.5). |
| VQLS outside the main contribution | Complied with: no VQLS content in K3/K4. |

## 6. Corrections required before K5–K9 (Task 6)

1. **K4 §1 lead, §2 bullet 2 and §7.2–7.3.** Replace "highest robust damping found in Phase K" with the correct ranking: R_ff(g0.75) + SSDC 0.637 / OOS 0.557, then R_ff(g0.5) 0.516 / 0.499. Add J_rob-with-SSDC and OOS-with-SSDC columns to the K4 §5 table.
2. **K4 §5 and §7.3.** Re-characterise the SSDC increment:
   - robust positive cases: g0.75 (+0.15 / +0.10 OOS), filt50 (+0.09 / +0.08), off (+0.07 / +0.07), g0.25 (+0.04 / +0.04);
   - reversals OOS: g0.5, filt100, filt200, filt800, and marginally full g = 1;
   - include the reviewer probe showing the increment over g = 0.7–0.8, or re-run it in K5;
   - state the high gain (K = 2.7) and the clip saturation.
3. **K4 §5.** Document that ORIG + best SSDC stays unstable for filt100/200/400/800 (15/9/14/29 of 30 stable). Add the stable counts to the "R not re-tuned" column.
4. **K4 §2.** "Filtering shrinks the set of acceptable designs": add that reduced gain shrinks it more (g0.5: 107, g0.25: 38, off: 18 vs 292). Reduced-FF optima are more tuning-sensitive.
5. **K4 §3.** Correct the filtered R_ff critical-mode description: filt100 and filt800 are PLL-dominated. Fix the "none listed" note for filt200 ORIG (FF-filter share 0.13). Either add continuation evidence or soften the "same PLL–grid mode moves" language.
6. **K4 §4 and §7.2.** Correct the delay-margin ranges to 1.25–2.66 ms (all architectures) and 1.25–1.84 ms (g = 0.5–0.75), i.e. 4.2–8.9× 300 µs. Label them "first crossing found by the Padé-5 scan, AP-checked at m ± 2 µs".
7. **K3 §3.**
   - Replace "improves monotonically as PLL and current-loop bandwidths fall" with: monotone in f_cl, flat in f_n from 8 to 15 Hz.
   - State that J_rob is set at 450 µs by a ~104 Hz current/delay mode (ζ 0.329).
   - Report the f_n = 15 Hz alternative (J 0.325).
8. **K3 §3, compensation variants.**
   - Correct the T_p description (the table uses T_p = T_di).
   - Report that uncompensated rotation *raises* R's damping at 100–200 µs (0.40–0.47 vs 0.35). "Essential" holds only at ≥ ~450 µs; residual rotation is effectively a tunable phase.
   - Rename the predictor "first-order model-based (derivative) predictor", not Smith-type, and note that it assumes an ideal model.
9. **K3 §5 TA.** State that the 81/81 agreement is a stability-classification check only: 5 unstable cases, and stable max Re = washout pole.
10. **Both reports.** Rename "out-of-sample" to "X/R / SCR-interpolation robustness", or extend the set in K5: SCR < 1.25 and > 3, operating point, X_f error, grid-frequency offset, discrete-time sampling.
11. **K3 §6.1 and the K4 conclusions.** Rephrase claim (a) as "for stability", per §5a.
12. **Code (latent).** In `K_sim.simulate`, refuse T_di = 0 or handle it explicitly instead of silently using 25 µs. Add the frame-rotation term to the predictor, or document its omission.
13. **For the K5+ contribution test.**
    - Run a joint search over (g continuous, inner grid, SSDC), with an equal or larger budget for the strongest SSDC-free alternatives (finer grid, PLL pre-filter, active damping).
    - Use a performance-constrained objective: minimum f_cl and f_n, or rise/settling limits.
    - Use a saturation-aware SSDC.
    - Validate in the time domain without a finite-window "settled" label, e.g. with an envelope-slope criterion over a longer horizon.

*Reviewer scripts (scratch, not part of the package): `indep.py` (independent model), `run1.py`–`run5.py`.*

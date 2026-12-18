# K2 — Inner Converter-Delay Sweep

**Gate K2: PASSED** for the stated model. Within that model, every instability reported here is a characteristic root of the exact-delay closed loop. None is a Padé artefact.

- The SCR boundaries were located with Padé orders 3, 5, 7 and 9.
- The same boundaries were confirmed with exact delays by two independent methods:
  - frequency domain: argument-principle root counts and Newton-refined roots;
  - time domain: delay-buffer RK4 simulation.

An independent verifier agent confirmed K2 with corrections (`docs/K/K_Stage1_Independent_Verification.md`); they are incorporated. The verifier also checked: the crossing delays, the M3 attribution, the argument-principle evidence and the provenance of the J4 cross-check.

**Scope.** All results are for the nominal plant at the J4 voltage-support operating point (variant M3). Settings:
- Phase A plant and Phase A inner controls (current loop 200 Hz with PI zero at 20 Hz; PLL ωn = 2π·35, ζ = 0.5);
- SSDC delay 1 ms;
- X/R 10;
- no AC-voltage loop;
- no limits (checked inactive at every operating point).

Robustness to parameter uncertainty is not part of K2. It was covered in J2/J4 and will be revisited in K6.

Evidence labels:
- Every number is **NEWLY COMPUTED** and saved in `results/K/K2_*`.
- The R_stab* setting (K = 0.2, φ = 30°) is the **POST-HOC** J4 design; it is used here only for comparison.

## 1. Method (`src/K_cutmodel.py`, `src/K2_delay_sweep.py`)

**Delay-channel formulation.** The delay-free part G is linearised with its three delay channels cut open:
- the converter voltage, d and q components;
- the SSDC filter output.

The two delays are:
- v_act^g(t) = v_cmd^g(t − T_di), applied in the grid frame (ideal angle compensation at nominal frequency, as in J4);
- y_dly(t) = y_lpf(t − T_d).

From G, two closed-loop models are built:
- **Padé-n closed loop**, n ∈ {3, 5, 7, 9}, using a well-conditioned time-scaled realisation. The same n is used for both delays.
- **Exact delays**, via the characteristic matrix M(s) = [[sI − A_g, −B_g], [−E(s)C_g, I − E(s)D_g]] with E(s) = diag(e^{−sT_di}, e^{−sT_di}, e^{−sT_d}). M(s) is entire, so det M(s) = 0 exactly at the closed-loop roots. Two methods use it:
  - **Newton refinement** of roots, seeded from the union of all Padé spectra. It uses the log-derivative 1/tr(M⁻¹M′) with tolerance 1e-10.
  - **Argument-principle count** of roots with Re s > 0 and |s| < 2π·20 kHz. The contour is refined adaptively so that every phase step is below 0.4 rad. It returns the number of unstable roots *without* using any Padé information.

**Independent cross-check.** The cut formulation reproduces the J4 `Ext` + `cl_parts` eigenvalues (a different implementation) to a relative error ≤ 5.9e-8 in 10 cases: 5 operating points × Padé 5/9 (`src/K2_crosscheck_J4.py`, `results/K/K2_crosscheck_J4.json`).

**Sweep definition:**

| Item | Values |
|---|---|
| Inner delay | 0, 50, **100**, **150**, **200**, 250, **300**, 350, 400, **450** µs (bold = required) |
| SCR grid | 1.05–3.0, step 0.05 |
| Controllers | no SSDC; original fixed (Phase B, 0.825/0°); Phase F robust fixed (1.80/−26°); A (0.59/0.5°); A2* (1.22/−18.5°); B schedule and classical equality table, both evaluated at the true SCR; R_stab* (0.2/30°) |

- **Cases:** 3,200 (controller × SCR × delay), each with four Padé orders plus exact roots.
- **Argument-principle runs:** 480, at SCR {1.25, 1.4, 1.6, 2.0, 2.5, 3.0}.
- **Operating points** (`K2_operating_points.csv`): |i*| = 1 and |V_pcc| = 1. For example:

| SCR | i_d* | i_q* | P (pu) |
|---|---|---|---|
| 1.05 | 0.922 | −0.386 | 0.922 |
| 1.25 | 0.952 | −0.307 | 0.952 |
| 3.0 | 0.998 | −0.068 | 0.998 |

  The converter voltage is ≤ 1.071 pu, so the limits are inactive at every point. The operating points do not depend on the delay, because delays are identity at steady state.
- **Mode classes:** each mode is classed by its dominant summed participation factor in the Padé-9 model. The groups are: network current, PLL, current-PI integrator, SSDC filters, inner-delay states, SSDC-delay states. A mode is classed by its dominant group; exact roots inherit the class of the nearest Padé-9 eigenvalue.

## 2. Delay-model convergence and exact-delay validation (`K2_summary.json`)

| Padé order | max \|max Re(Padé) − max Re(exact)\| (1/s) | stability flips vs exact | in-band Padé eigenvalues with no exact counterpart |
|---|---|---|---|
| 3 | 4.0e-4 | 0 / 3200 | 0 |
| 5 | 4.5e-9 | 0 / 3200 | 0 |
| 7 | 3.4e-11 | 0 / 3200 | 0 |
| 9 | 1.5e-10 | 0 / 3200 | 0 |

**Validation results:**
- **Argument principle.** In all 480 cases the number of unstable roots equals:
  - the number of unstable Newton-refined exact roots; and
  - the number of unstable Padé-n eigenvalues, for every n ≥ 3.

  The Newton search therefore did not miss any unstable root. The independent verifier repeated the counts with R = 2π·200 kHz, with σ = −0.5, with a coarse grid, and with its own rectangular contour, and got the same counts.
- **Boundary checks.** 49 exact SCR boundaries were refined by root-finding on the exact rightmost root. All 49 are confirmed by the argument principle: 0 unstable roots at boundary + 0.01, and ≥ 1 at boundary − 0.01.
- **Time-domain check** (`src/K2_timedomain.py`, `K2_timedomain.csv`). 18 exact-delay simulations placed 0.05 below and 0.05 above the exact boundary:
  - controllers: no SSDC, A2*, original fixed;
  - delays: 150, 300, 450 µs;
  - J4 delay-buffer RK4 at 25 µs, limits off, 0.5 % sag.

  **All 18 agree with the exact frequency-domain classification.**

**Interpretation, and its limit.**
- In the physical band (< 400 Hz) and for delays ≤ 450 µs, ωT ≤ 1.13 rad, so Padé-3 is already adequate.
- First-order Padé is *not* adequate: J4-V1 found 3 stability flips with it. That is the realisation used in Phases B–F.
- The roots above 400 Hz include the neutral-type chain created by the PCC feed-forward through the delay, at Re s ≈ ln|a|/T_di with a = X_g/(X_f + X_g). These roots are not used in any damping metric. The argument principle shows that none of them is unstable within |s| < 2π·20 kHz.

## 3. SCR stability boundary vs inner delay (exact; `K2_boundaries.json`, `figK2_01`)

The boundary is the lowest SCR above which the closed loop is stable on the 0.05 grid, refined by root-finding. "≤ 1.05" means stable over the whole grid. "—" means unstable even at SCR 3.0.

| Controller | 0 µs | 100 µs | 150 µs | 200 µs | 300 µs | 450 µs |
|---|---|---|---|---|---|---|
| **no SSDC** | **1.190** | **1.258** | **1.296** | **1.336** | **1.426** | **1.587** |
| original fixed (Phase B) | ≤ 1.05 | ≤ 1.05 | 1.220 | 1.443 | 1.889 | 2.645 |
| Phase F robust fixed | ≤ 1.05 | 1.064 | 1.288 | 1.502 | 1.937 | 2.672 |
| A (max-min, pre-declared) | ≤ 1.05 | ≤ 1.05 | ≤ 1.05 | ≤ 1.05 | ≤ 1.05 | 2.036† |
| A2* | ≤ 1.05 | ≤ 1.05 | 1.074 | 1.296 | 1.718 | 2.415 |
| B schedule (true SCR) | ≤ 1.05 | ≤ 1.05 | ≤ 1.05 | ≤ 1.05 | 1.448 | 2.922 |
| classical equality table (true SCR) | ≤ 1.05 | 1.109 | 1.933 | — | — | — |
| R_stab* (0.2, 30°) | ≤ 1.05 | ≤ 1.05 | 1.051 | 1.074 | 1.124 | 1.217 |

"≤ 1.05" is the floor of the SCR grid, not a computed boundary.

† Non-monotone. For A at 350–450 µs, the isolated grid point SCR 1.05 is stable below the boundary.

**Findings:**
1. **Without SSDC, the inner delay raises the weak-grid stability limit monotonically,** from SCR 1.19 (no delay) to 1.43 at 300 µs and 1.59 at 450 µs.
2. **The higher-gain SSDC designs become worse than no SSDC once the delay passes a design-dependent value.** The boundary crosses the no-SSDC boundary at:
   - 100–150 µs for the classical table;
   - 150–200 µs for the original fixed and Phase F fixed designs;
   - 200–250 µs for A2*;
   - 250–300 µs for the B schedule.

   This holds whether the design was pre-declared or post-hoc.
3. **The classical equality-target table is unstable at every SCR on the grid for delays ≥ 200 µs.**
4. **Two designs keep a lower boundary than no SSDC up to the largest delay tested, on the nominal plant only:**
   - The low-gain A gives ≤ 1.05 up to 300 µs, against 1.43 without SSDC.
   - R_stab* gives 1.22 at 450 µs, against 1.59 without SSDC.

   This is a nominal-plant result only. Out of sample, J4 found A slightly *less* stable than no SSDC (3977 vs 4175 cases on M4). This tension is carried forward to K6.

## 4. Mechanisms (exact roots with participation; `K2_mode_tables.json`, `figK2_02`, `figK2_04`)

**M1 — PLL–grid mode destabilised by the inner delay.**
- This is the mode that fails first **without SSDC**, in every unstable no-SSDC case (68 of 68).
- It is the 30–45 Hz mode with PLL participation about 0.46–0.72 and network-current participation about 0.25–0.32. The inner-delay states participate 0.03–0.13, rising with delay.
- At SCR 1.25 its damping falls from ζ = +0.042 (0 µs) to −0.006 (100 µs), −0.034 (150 µs), −0.131 (300 µs) and −0.228 (450 µs).
- At SCR 1.6 it falls from 0.198 (0 µs) to 0.106 (300 µs).
- The delay adds phase lag inside the current loop, which reduces the damping of the PLL synchronisation dynamics in a weak grid. This mechanism is physical within the model.

**M2 — delay-created current-loop modes.**
- With delay, two additional in-band modes appear, dominated by the network current and the inner-delay states. They are absent or well damped at 0 µs. For example, at SCR 2.0 and 450 µs, without SSDC:
  - 151 Hz, ζ = 0.21 (inner-delay participation about 0.38);
  - 75 Hz, ζ = 0.34 (mixed PLL/current).
- These are the modes behind the unattainable ζ_all ≥ 0.40 target in J4.
- They are exact characteristic roots, not Padé artefacts: they are matched to exact roots within tolerance at every Padé order ≥ 3, and the root counts are confirmed by the argument principle.

**M3 — SSDC-induced destabilisation of existing delay-shaped modes (58–155 Hz).**
- In **every** unstable case with any SSDC design except R_stab*, the critical mode is a mixed mode, dominated by the network current:
  - 58–112 Hz for the fixed and B designs;
  - 65–155 Hz for the classical table.

  Typical participation (examples in `K2_mode_tables.json`):
  - network current about 0.34;
  - inner-delay states about 0.21–0.31 (realisation-dependent, see below);
  - PLL about 0.15–0.25;
  - SSDC filter and SSDC-delay states 0.05–0.10 each.

  The independent verifier tracked the critical A2* root as K → 0. It lands on an existing plant mode:
  - at SCR 1.6 / 450 µs, the M1 PLL mode (45.8 Hz);
  - at SCR 2.0 / 300 µs, an M2-type 96 Hz current-loop mode.

  M3 is therefore **not a separate mode family**. The SSDC pushes existing delay-shaped plant modes (M1 or M2) across the axis. The neat split into "PLL" and "network current" cases partly reflects the dominant-group classifier.

  Participation shares assigned to the delay states depend on the Padé realisation and are indicative only.
- Count of unstable cases per design: original fixed 123, F 132, A2* 99, B 93, classical table 260, A 42.
- Example (A2*, SCR 2.0): the mode is 100.7 Hz with ζ = 0.71 at 0 µs, and 104.5 Hz with ζ = 0.054 at 300 µs.
- The SSDC injects the PLL-frequency signal into the current reference. Once the delay erodes the current-loop phase margin, that path closes a loop around this mode. The higher the SSDC gain, the lower the delay at which it goes unstable.
- **Within this model, M3 is a destabilisation caused by the SSDC.** The modes it acts on exist without the SSDC (M1/M2), but they are stable at these SCRs without it.

**R_stab*.** Its 15 unstable cases are the M1 PLL mode. Its gain is too low to push the current-loop modes unstable.

## 5. Gate K2 statement

**Physical within the stated model:**
- **M1 and M2** are physical (exact-delay roots, argument-principle and time-domain confirmed). They arise from the delay acting on the original inner controls.
- **M3** is real in the exact-delay model, but it is caused by the SSDC (an implementation choice) acting on the M1/M2 modes.

**Approximation artefacts:**
- None at Padé order ≥ 3 in the physical band.
- The only artefact-level risk identified so far is first-order Padé (J4-V1). J1 had already identified it in the Phase B–F results.

**Open points carried to K3 and K4:**
1. All results use the *original* inner current loop and PLL, which were not designed for a delayed converter. Whether M1, M2 and M3 survive a fair delay-aware redesign is the K3 question.
2. All results use full PCC-voltage feed-forward. K4 will test whether feed-forward architecture changes M1–M3.
3. Nominal plant only. The boundaries in §3 are not robust boundaries.
4. The delay is modelled in the grid frame with ideal nominal-frequency angle compensation. A control-frame delay (no compensation) was not modelled.

## Files

| Kind | Files |
|---|---|
| Code | `src/K_cutmodel.py`, `src/K2_delay_sweep.py`, `src/K2_timedomain.py`, `src/K2_operating_points.py`, `src/make_K2_figs.py` |
| Data | `results/K/K2_sweep.csv` (16,480 rows), `K2_boundaries.json`, `K2_mode_tables.json`, `K2_operating_points.csv`, `K2_timedomain.csv`, `K2_config.json`, `K2_summary.json` |
| Figures | `figures/K/figK2_01_scr_boundary_vs_delay.png`, `figK2_02_exact_mode_map.png`, `figK2_03_pade_convergence.png`, `figK2_04_pll_mode_vs_delay.png` |
| Log | `logs/K/K2_delay_sweep.log` |

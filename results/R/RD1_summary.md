# RD1 — grid-phase ensemble of switching runs (declared 14:17 / 14:33 UTC; run 15:09–15:14 UTC)

Script `resub/scripts/RD_switching.py RD1`; data `RD1_ensemble.csv`, `RD1_ensemble.npz`. Switching EMT (O_emt, unchanged), 10° step, T_di 600 µs, designs O1 A s6003 and N1 A s3005 at SCR 1.1 and 5. K = 10 event times spaced 2 ms (10 controller samples) over one fundamental period; each event run is paired with the no-event run (deterministic ripple subtracted), and the ten residuals are averaged after alignment on the event sample. Band RMS in 10 ms windows (as Fig. 7(b)) for the 300–600 Hz and 1500–2450 Hz bands; floor = mean of the last five windows.

| design | SCR | band (Hz) | map ζ_min / f | twin, window 1 → 2 | single-run floor | ensemble floor (K = 10) | reduction |
|---|---|---|---|---|---|---|---|
| O s6003 | 1.1 | 300–600 | 0.301 / 2477 | 5.3e-4 → 8.6e-5 | 8.4e-4 | 2.8e-4 | 3.0 |
| O s6003 | 1.1 | 1500–2450 | | 2.5e-4 → 1.9e-5 | 8.1e-4 | 2.2e-4 | 3.7 |
| O s6003 | 5 | 300–600 | 0.347 / 291 | 5.8e-3 → 6.2e-4 | 3.5e-3 | 2.3e-3 | 1.6 |
| O s6003 | 5 | 1500–2450 | | 4.7e-4 → 6.8e-7 | 1.9e-4 | 7.9e-5 | 2.4 |
| N s3005 | 1.1 | 300–600 | 0.369 / 2214 | 2.9e-3 → 1.8e-4 | 6.0e-3 | 1.7e-3 | 3.5 |
| N s3005 | 1.1 | 1500–2450 | | 4.2e-4 → 2.0e-5 | 3.5e-3 | 9.7e-4 | 3.6 |
| N s3005 | 5 | 300–600 | 0.168 / 479 | 4.3e-2 → 1.3e-3 | 9.5e-3 | 3.9e-3 | 2.4 |
| N s3005 | 5 | 1500–2450 | | 2.5e-3 → 7.3e-7 | 1.5e-3 | 4.4e-4 | 3.3 |

Outcome against the declared criterion (informative only if the ensemble floor falls below 3e-3 pu): the floor is below 3e-3 pu in seven of the eight band/case combinations (reduction factor 1.6–3.7, close to the sqrt(10) expected for an incoherent residual), so the criterion is formally met. The test is nevertheless not informative about the near-Nyquist damping, for the reason anticipated in the 14:33 declaration: the twin's content in the 1500–2450 Hz band falls by three to four orders of magnitude within the first 10 ms window (e.g. 2.5e-3 → 7.3e-7 pu for N s3005 at SCR 5), i.e. below the ensemble floor before the second window, because a mode with ζ = 0.09–0.37 at 2.2–2.5 kHz decays within one to four samples. No decay rate can be fitted to a transient that is over within one window. The same holds for the 300–600 Hz band at SCR 1.1. Only at SCR 5 in the 300–600 Hz band does the twin stay above the ensemble floor for two windows (4.3e-2, 1.3e-3 against a floor of 3.9e-3), which is the 479 Hz mode of the continuous-arm design already covered by the 700 µs modal check of Table 7.

Conclusion for the manuscript: ensemble averaging over the grid phase lowers the switching ripple floor by about three, but the near-Nyquist transient is shorter than the shortest window in which a damping ratio could be estimated; switching-level identification of near-Nyquist damping at f_s = 5 kHz is not possible from records sampled at the controller rate, and the switching-level evidence for the branch is the stability-boundary test of RD2 (location and frequency of the first unstable mode) and the twin convergence of Fig. 7(c).

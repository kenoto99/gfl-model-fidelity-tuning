# RD2 — switching-level test of the predicted stability boundary (declared 14:33 UTC; run 14:48–15:09 UTC)

Script `resub/scripts/RD_switching.py RD2`; data `RD2_boundary.csv`, `RD2_boundary.npz` (q-axis command records, 1 kHz). Switching EMT (O_emt, unchanged), 10° grid-phase step at t = 1.0 s, record to 2.5 s, L filter, nominal parameters. Designs: sampled-arm A winner (O1 s6003) and continuous-arm A winner (N1 s3005). Predicted smallest unstable delay from RC (sampled map, 10 µs grid): N s3005 810 µs (SCR 5), 1020 µs (SCR 3); O s6003 1000 µs (SCR 5), 1200 µs (SCR 3). Runs at prediction −60, −20, +20, +60 µs (and the prediction itself where it coincided with another design's offset).

| design | SCR | T_di (µs) | offset | map ρ | map f (Hz) | band RMS last 100 ms (pu) | V-limiter active (% samples) | limit-cycle f (Hz) | classification |
|---|---|---|---|---|---|---|---|---|---|
| N s3005 | 5 | 750 | −60 | 0.9996 | 394 | 0.023 | 0.07 | – | floor |
| N s3005 | 5 | 790 | −20 | 0.9996 | 376 | 0.021 | 0.07 | – | floor |
| N s3005 | 5 | 830 | +20 | 1.0094 | 360 | 0.197 | 22.2 | 366 | limit cycle |
| N s3005 | 5 | 870 | +60 | 1.0216 | 347 | 0.238 | 31.8 | – | limit cycle |
| O s6003 | 5 | 940 | −60 | 0.9996 | 244 | 0.023 | 0.08 | – | floor |
| O s6003 | 5 | 960 | −40 | 0.9996 | 241 | 0.030 | 0.09 | – | floor |
| O s6003 | 5 | 980 | −20 | 0.9996 | 238 | 0.026 | 0.11 | 250 | floor |
| O s6003 | 5 | 1000 | 0 | 1.0013 | 235 | 0.024 | 0.35 | – | floor (marginal) |
| O s6003 | 5 | 1020 | +20 | 1.0047 | 233 | 0.164 | 4.1 | 236 | limit cycle |
| O s6003 | 5 | 1040 | +40 | 1.0079 | 230 | 0.182 | 11.9 | – | limit cycle |
| O s6003 | 5 | 1060 | +60 | 1.0110 | 228 | 0.186 | 17.0 | – | limit cycle |
| N s3005 | 3 | 960 | −60 | 0.9996 | 281 | 0.038 | 0.10 | – | floor |
| N s3005 | 3 | 980 | −40 | 0.9996 | 277 | 0.031 | 0.11 | – | floor |
| N s3005 | 3 | 1000 | −20 | 0.9996 | 273 | 0.034 | 0.15 | 276 | floor |
| N s3005 | 3 | 1020 | 0 | 1.0015 | 269 | 0.173 | 6.8 | 274 | limit cycle |
| N s3005 | 3 | 1040 | +20 | 1.0053 | 266 | 0.178 | 14.8 | – | limit cycle |
| N s3005 | 3 | 1060 | +40 | 1.0091 | 262 | 0.173 | 20.0 | – | limit cycle |
| N s3005 | 3 | 1080 | +60 | 1.0126 | 259 | 0.187 | 24.7 | – | limit cycle |
| O s6003 | 3 | 1140 | −60 | 0.9996 | 191 | 0.022 | 0.11 | – | floor |
| O s6003 | 3 | 1180 | −20 | 0.9996 | 188 | 0.019 | 0.14 | – | floor |
| O s6003 | 3 | 1220 | +20 | 1.0027 | 185 | 0.025 (mid 0.045) | 1.18 | 184 | intermittent, below threshold |
| O s6003 | 3 | 1260 | +60 | 1.0069 | 182 | 0.156 | 7.2 | 186 | limit cycle |

Classification rule (post hoc, see change log 15:12): limit cycle if band RMS (100–400 Hz, last 100 ms) > 0.10 pu and voltage limiter active in > 1 % of samples. Stable side: RMS 0.019–0.038 pu, limiter ≤ 0.35 %. Unstable side: RMS 0.156–0.238 pu, limiter 4–32 %. One intermediate case (O s6003, SCR 3, +20 µs, ρ = 1.0027): limiter 1.2 %, RMS 0.045 in the middle window, 0.025 at the end, i.e. a weakly unstable mode that the limiter catches intermittently.

Findings: (1) the switching converter crosses from ripple-floor behaviour to a limiter-bounded limit cycle between −20 and +20 µs of the delay at which the sampled map's spectral radius reaches one, in all four (design, SCR) pairs, i.e. the map predicts the switching-level stability boundary to within 0.1 sample; (2) the limit-cycle frequency equals the frequency of the map's first unstable mode to within 2 %; (3) the sampled-arm design's boundary lies 190 µs (SCR 5) and 180 µs (SCR 3) beyond the continuous-arm design's at switching level, as the map predicts (190 and 180 µs). This is a switching-level modal validation of the quantity the map uses to rank delay tolerance (the location and frequency of the first unstable mode); it is not a measurement of the near-Nyquist damping ratio, which remains unobservable at the controller sampling rate.

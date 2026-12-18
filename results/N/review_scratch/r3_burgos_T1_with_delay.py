# NOTE: T = 0 must not be run through N3_burgos_delay.eig_delay (its 6 idle Pade states give zero eigenvalues);
# the T = 0 reference values are the Phase-M results in results/M/M5B_burgos_results.csv (errors +0.01 ... +0.08 A).
# N4 review: does the 100 us delay that "explains" the T2 crossing preserve the 15 T1 (max stable current) values?
import sys, os, numpy as np
SRC = sys.argv[1]; sys.path.insert(0, SRC)
import M5_burgos as B, N3_burgos_delay as D
Vg = 230 * np.sqrt(2)
T1 = {(1.8577, 10.277): 18, (1.8577, 20.334): 18, (1.8577, 30.898): 18, (1.8577, 40.723): 18, (1.8577, 51.514): 15.7,
      (1.6265, 10.277): 18, (1.6265, 20.334): 18, (1.6265, 30.898): 18, (1.6265, 40.723): 17.5, (1.6265, 51.514): 11.8,
      (1.4463, 10.277): 18, (1.4463, 20.334): 18, (1.4463, 30.898): 18, (1.4463, 40.723): 13.2, (1.4463, 51.514): 8.7}
def stable(Lg, kp, ki, i, T):
    try: lam, r = D.eig_delay(Lg, kp, ki, i, Vg, T)
    except Exception: return False
    return r < 1e-6 and lam.real.max() < 0
def max_id(Lg, kp, ki, T, imax=18.0):
    last = 0.0
    for i in np.arange(0.5, imax + 1e-9, 0.5):
        if not stable(Lg, kp, ki, i, T): break
        last = i
    else: return imax
    lo, hi = last, last + 0.5
    for _ in range(10):
        m = 0.5 * (lo + hi)
        if stable(Lg, kp, ki, m, T): lo = m
        else: hi = m
    return lo
for T in (float(t) * 1e-6 for t in sys.argv[2:]):
    n_ok = 0; errs = []
    for (scr, bw), pub in T1.items():
        kp, ki, _ = next(r for r in B.PLL if abs(r[2] - bw) < 1e-6); m = max_id(B.LG[scr], kp, ki, T)
        ok = (m >= 17.5) if pub >= 18 else abs(m - pub) <= max(1.5, 0.1 * pub); n_ok += ok
        if pub < 18: errs.append(round(m - pub, 2))
        print(f"T={T*1e6:.0f}us SCR {scr} BW {bw}: published {pub} A, model {m:.2f} A, gate {'pass' if ok else 'FAIL'}", flush=True)
    print(f"T={T*1e6:.0f}us: T1 {n_ok}/15 within the Phase-M gate; errors on the 5 non-saturated values: {errs}")

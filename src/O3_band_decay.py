"""Phase O - O3.1 supplementary (declared post hoc, O_change_log): does the SWITCHING converter have a lightly damped ~400-500 Hz mode at
SCR 5 / 600 us that the averaged models do not have?  Matrix-pencil on short ripple-contaminated windows (O3_emt_N10deg) suggested 447 Hz,
zeta 0.017 for the switching EMT vs 0.13-0.17 for the twin / sampled model.  Test: band-limited (B Hz) RMS envelope of the ripple-cancelled
switching response vs the twin response, in 10 ms windows over 200 ms after a 10 deg phase step, plus the same band RMS of the switching
no-event run's sample-to-sample fluctuation as the noise floor.  A mode with zeta 0.017 at 447 Hz decays by only exp(-0.017*2pi*447*0.1) = 0.008
per 100 ms -> e-folding time 21 ms; a mode with zeta 0.14 decays with e-folding time 2.5 ms.
-> results/O/O3_band_decay.csv, O3_band_decay.npz
"""
import os, sys, json, csv
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
import numpy as np, warnings
warnings.filterwarnings("ignore"); np.seterr(all="ignore")
import O_emt as OE
from N3_run import run_of
from scipy.signal import butter, filtfilt

RO = os.path.join(_HERE, "..", "results", "O") + os.sep; TS = 200e-6; TE = 1.0


def main():
    D = json.load(open(RO + "O3_designs_N2.json")); rows = []; store = {}
    for d_us in (500.0, 600.0, 700.0):
        xd = d_us * 1e-6 / TS - 1.5; meta = list(D)
        ev = [run_of(D[l]["p"], 5.0, ("L",), ("phase", 10.0)) for l in meta]; ne = [run_of(D[l]["p"], 5.0, ("L",), None) for l in meta]
        sw = OE.simulate(ev + ne, T=TE + 0.25, t_event=TE, switching=True, extra_delay=xd)
        tw = OE.simulate(ev, T=TE + 0.25, t_event=TE, switching=False, extra_delay=xd)
        k0 = int(np.argmin(np.abs(sw["tc"] - TE))); n = len(meta); NK = 1200
        for i, l in enumerate(meta):
            ysw = sw["vcmd_q"][k0:k0 + NK, i] - sw["vcmd_q"][k0:k0 + NK, n + i]; ytw = tw["vcmd_q"][k0:k0 + NK, i] - tw["vcmd_q"][k0 - 5:k0, i].mean()
            ynoise = np.diff(sw["vcmd_q"][k0 - 2000:k0, n + i])                           # pre-event fluctuation of the no-event run
            store[f"{l}_{int(d_us)}_sw"] = ysw; store[f"{l}_{int(d_us)}_tw"] = ytw
            for lo, hi in ((300.0, 600.0), (1500.0, 2450.0)):
                b, a = butter(4, [lo / 2500, hi / 2500], btype="band")
                fs_, ft_ = filtfilt(b, a, ysw), filtfilt(b, a, ytw); fn_ = filtfilt(b, a, ynoise) / np.sqrt(2)
                floor = float(np.sqrt(np.mean(fn_ ** 2)))
                for w0 in range(0, 200, 10):
                    s0, s1 = int(round(w0 * 1e-3 / TS)), int(round((w0 + 10) * 1e-3 / TS))
                    rows.append(dict(design=l, SCR=5.0, T_di_us=d_us, band=f"{int(lo)}-{int(hi)}", t_ms=w0, rms_switching=float(np.sqrt(np.mean(fs_[s0:s1] ** 2))),
                                     rms_twin=float(np.sqrt(np.mean(ft_[s0:s1] ** 2))), rms_noise_floor=floor))
            print(l, d_us, flush=True)
    with open(RO + "O3_band_decay.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    np.savez_compressed(RO + "O3_band_decay.npz", **store)


if __name__ == "__main__":
    main()

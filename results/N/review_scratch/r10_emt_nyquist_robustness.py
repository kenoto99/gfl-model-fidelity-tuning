# N4 second pass: robustness of the N3_delay_check EMT damping estimates (matrix-pencil order / window) and the EMT damping of the
# low-frequency (200-600 Hz) modes, which set the sampled-model minimum of the low-feed-forward B CMA design. Ripple-free twin only.
import sys, json, time, numpy as np
SRC, RN = sys.argv[1], sys.argv[2]; sys.path.insert(0, SRC); np.seterr(all="ignore")
import warnings; warnings.filterwarnings("ignore")
import N3_emt as E
from N3_run import run_of, mp_modes
TS = 200e-6; TE = 1.0
D = {lab: json.load(open(f"{RN}/runs/{f}.json"))["best"] for lab, f in (("A_DE_s3005", "N1_SF_ALL_P30A_DE_s3005"), ("B_DE_s3007", "N1_SSDC_F_P30A_DE_s3007"), ("B_CMA_s4009", "N1_SSDC_F_P30A_CMA_s4009"), ("B_CMA_s4001", "N1_SSDC_F_P30A_CMA_s4001"))}
for nx in (1, 2):
    runs, meta = [], []
    for lab, p in D.items(): runs.append(run_of(p, 5.0, ("L",), ("phase", 2.0))); meta.append(lab)
    t0 = time.time(); tw = E.simulate(runs, T=TE + 0.06, Ts=TS, nsub=100, t_event=TE, switching=False, extra_delay=nx)
    print(f"--- T_di = {(1.5 + nx) * TS * 1e6:.0f} us, SCR 5, twin, {time.time() - t0:.0f}s", flush=True)
    tc = tw["tc"]
    for i, lab in enumerate(meta):
        out = []
        for win in (0.02, 0.03, 0.04):
            seg = (tc >= TE) & (tc <= TE + win)
            for M in (8, 12, 16):
                c = mp_modes(tw["vcmd_q"][seg, i], TS, M=M)
                hi = [x for x in c if x["f_Hz"] > 1000]; lo = [x for x in c if 150 < x["f_Hz"] < 1000]
                out.append((win, M, [(round(x["f_Hz"]), round(x["zeta"], 3)) for x in hi][:3], [(round(x["f_Hz"]), round(x["zeta"], 3)) for x in lo][:3]))
        zs_hi = [z for o in out for f, z in o[2]]
        print(f"{lab}: >1 kHz zeta over 9 fits: min {min(zs_hi) if zs_hi else None} max {max(zs_hi) if zs_hi else None}")
        for o in out: print("    win", o[0], "M", o[1], ">1kHz", o[2], "| 150-1000 Hz", o[3])

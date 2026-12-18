"""HIL analysis (pre-registered with HIL_PROTOCOL.md). Ingests the lab's capture folders and evaluates P0-P3.
Folder layout: <root>/H{1,2,3,0}_{O-A|N-A}_SCR{scr}_Tdi{us}_r{rep}/capture.csv
CSV: header row, first column time [s]; required columns (case-insensitive, any order): i_d, i_q (pu, controller dq frame) and
vcmd_q (pu); optional i_a,i_b,i_c, v_a,v_b,v_c, V_dc, dw, theta. Event (grid phase step) at t = 1.0 s in the record (or pass --t_event).
Usage: python3 -I HIL_analyze.py <root> [--t_event 1.0] [--fs 20000]
Writes <root>/HIL_results.csv and <root>/fig_*.png. No value in the manuscript is taken from anywhere else.
"""
import os, sys, re, csv, glob, json, argparse
import numpy as np
from scipy.signal import butter, filtfilt
from scipy.interpolate import interp1d
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__)); TWIN = os.path.join(HERE, "twin_reference"); PRED = json.load(open(os.path.join(HERE, "map_predictions_H.json")))
BOUND = {("N-A", 5.0): (810, 360), ("O-A", 5.0): (1000, 235), ("N-A", 3.0): (1020, 269), ("O-A", 3.0): (1200, 182)}   # map: smallest unstable delay (us), first unstable mode (Hz)

def load(fn):
    with open(fn) as f: r = csv.reader(f); hdr = [h.strip().lower() for h in next(r)]; data = np.array([[float(x) for x in row] for row in r if row])
    col = {h: data[:, i] for i, h in enumerate(hdr)}; t = data[:, 0]
    def pick(*names):
        for n in names:
            for h in col:
                if h.replace(" ", "").replace("_", "") == n.replace("_", ""): return col[h]
        return None
    return t, dict(id=pick("i_d", "id", "i_d_pu"), iq=pick("i_q", "iq", "i_q_pu"), vq=pick("vcmd_q", "v_cmd_q", "vcmdq", "vcmd_q_pu"), vdc=pick("v_dc", "vdc"))

def resample(t, y, fs, t0, t1):
    tt = np.arange(t0, t1, 1.0 / fs); return tt, interp1d(t, y, bounds_error=False, fill_value="extrapolate")(tt)

def band_rms(y, fs, lo, hi, win=0.1):
    b, a = butter(4, [lo / (fs / 2), hi / (fs / 2)], btype="band"); f = filtfilt(b, a, y); n = int(win * fs)
    return f, [float(np.sqrt(np.mean(f[i:i + n] ** 2))) for i in range(0, len(f) - n + 1, n)]

def matrix_pencil(y, fs, M=10, lo=20.0, hi=600.0):
    """modes in [lo, hi] Hz of a short record, ranked by fitted amplitude (largest first): list of (zeta, f_Hz, amplitude)."""
    y = y - y[-max(5, len(y) // 10):].mean(); N = len(y); L = N // 3
    Y = np.array([y[i:i + L + 1] for i in range(N - L)]); U, s_, Vh = np.linalg.svd(Y, full_matrices=False); M = min(M, int((s_ > s_[0] * 1e-3).sum()))
    V = Vh[:M].conj().T; V1, V2 = V[:-1], V[1:]; z = np.linalg.eigvals(np.linalg.pinv(V1) @ V2)
    n = np.arange(N); Z = np.power.outer(z, n).T; amp = np.linalg.lstsq(Z, y.astype(complex), rcond=None)[0]; sdom = np.log(z) * fs
    out = []
    for sv, a in zip(sdom, amp):
        f = abs(sv.imag) / 2 / np.pi
        if lo <= f <= hi and sv.real < 0: out.append((float(-sv.real / abs(sv)), float(f), float(abs(a))))
    return sorted(out, key=lambda x: -x[2])

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("root"); ap.add_argument("--t_event", type=float, default=1.0); ap.add_argument("--fs", type=float, default=20000.0); A = ap.parse_args()
    rows = []; bounded_floor = []
    runs = sorted(glob.glob(os.path.join(A.root, "H*_*_SCR*_Tdi*_r*")))
    for d in runs:
        m = re.match(r"H(\w)_(O-A|N-A)_SCR([\d.]+)_Tdi(\d+)_r(\d+)", os.path.basename(d))
        if not m: continue
        hset, des, scr, tdi, rep = m.group(1), m.group(2), float(m.group(3)), int(m.group(4)), int(m.group(5))
        fn = glob.glob(os.path.join(d, "*.csv"))[0]; t, S = load(fn); fs = A.fs; te = A.t_event
        res = dict(set=hset, design=des, SCR=scr, T_di_us=tdi, rep=rep, file=os.path.relpath(fn, A.root))
        tt, iq = resample(t, S["iq"], fs, te - 0.05, min(t[-1], te + 1.5)); _, idd = resample(t, S["id"], fs, te - 0.05, min(t[-1], te + 1.5))
        k0 = int(0.05 * fs)
        # equilibrium before the event and 0.5 s after
        res["iq_pre"] = float(iq[:k0].mean()); res["id_pre"] = float(idd[:k0].mean())
        if len(iq) > k0 + int(0.6 * fs): res["id_post_dev"] = float(abs(idd[k0 + int(0.5 * fs):k0 + int(0.6 * fs)].mean() - res["id_pre"]))
        # boundedness / oscillation (P2 rule); vq preferred, iq otherwise
        sig = S["vq"] if S["vq"] is not None else S["iq"]; _, y = resample(t, sig, fs, te, min(t[-1], te + 1.5)); y = y - y[: int(0.05 * fs)].mean()
        fy, w = band_rms(y, fs, 100, 400); res["band_rms_last100ms"] = w[-1] if w else np.nan; res["band_rms_first100ms"] = w[0] if w else np.nan
        seg = fy[-int(0.5 * fs):] if len(fy) > int(0.5 * fs) else fy; F = np.fft.rfft(seg * np.hanning(len(seg))); fr = np.fft.rfftfreq(len(seg), 1 / fs); res["dominant_f_last500ms"] = float(fr[np.argmax(np.abs(F[1:])) + 1])
        if hset in "130": bounded_floor.append(res["band_rms_last100ms"])
        # twin comparison (H1, H3, H0)
        tw = os.path.join(TWIN, f"twin_{des}_SCR{scr}_Tdi{tdi}.csv")
        if os.path.exists(tw):
            T = np.loadtxt(tw, delimiter=",", skiprows=1); ttw, iqtw = resample(T[:, 0], T[:, 2], fs, te, te + 0.1); _, iqh = resample(t, S["iq"], fs, te, te + 0.1)
            iqtw -= iqtw[:5].mean(); iqh -= iqh[:5].mean(); res["NRMSE_iq_0_100ms"] = float(np.sqrt(np.mean((iqh - iqtw) ** 2)) / max(np.ptp(iqtw), 1e-9))
            plt.figure(figsize=(5, 2.4)); plt.plot((ttw - te) * 1e3, iqtw, "k", lw=1, label="averaged twin"); plt.plot((ttw - te) * 1e3, iqh, "C3", lw=0.8, label="HIL"); plt.xlabel("ms after step"); plt.ylabel("i_q deviation (pu)"); plt.legend(fontsize=7); plt.title(os.path.basename(d), fontsize=8); plt.tight_layout(); plt.savefig(os.path.join(A.root, f"fig_{os.path.basename(d)}.png"), dpi=150); plt.close()
            _, iqm = resample(t, S["iq"], fs, te, te + 0.03); modes = matrix_pencil(iqm, fs)
            if modes: res["mp_zeta"], res["mp_f"], res["mp_amp"] = modes[0]
            key = f"{des} {scr}/{tdi}"; res["map_zeta_min"] = PRED.get(key, {}).get("zeta_min"); res["map_lf_mode"] = str(PRED.get(key, {}).get("lf_mode"))
        if hset == "2":
            b, f0 = BOUND[(des, scr)]; res["map_boundary_us"] = b; res["map_f_unstable"] = f0
        rows.append(res)
    floor = float(np.mean(bounded_floor)) if bounded_floor else np.nan
    for r in rows:
        if r["set"] == "2":
            osc = (r["band_rms_last100ms"] > 0.10) and (r["band_rms_last100ms"] > 3 * floor); r["classification"] = "oscillation" if osc else "bounded"
            r["f_within_10pct"] = bool(abs(r["dominant_f_last500ms"] - r["map_f_unstable"]) <= 0.1 * r["map_f_unstable"]) if osc else ""
    keys = sorted({k for r in rows for k in r}, key=lambda k: (k not in ("set", "design", "SCR", "T_di_us", "rep"), k))
    with open(os.path.join(A.root, "HIL_results.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    # P2 verdict per (design, SCR)
    for (des, scr), (b, f0) in BOUND.items():
        rs = sorted([r for r in rows if r["set"] == "2" and r["design"] == des and r["SCR"] == scr], key=lambda r: r["T_di_us"])
        if rs: print(des, scr, "map", b, "us:", [(r["T_di_us"], r.get("classification"), round(r["dominant_f_last500ms"])) for r in rs])
    print("bounded-run floor (band RMS)", floor); print("written", os.path.join(A.root, "HIL_results.csv"))

if __name__ == "__main__": main()

"""r3: re-derive the delay-continuation / averaging-ablation points of O1_Aliasing_Investigation.md with the shipped O_sampled
(A DE s3005 and B CMA s4009 at SCR 5), and check the 'principal branch' / Nyquist-mode handling and the T_di<100us flag."""
import sys, json, numpy as np, warnings
sys.path.insert(0, "/home/claude/pkgO/src"); warnings.filterwarnings("ignore"); np.seterr(all="ignore")
import O_sampled as OS
D = json.load(open("/home/claude/pkgO/results/O/O1_verify_designs.json"))
TS = 200e-6
def light(md, zmax=0.32, fmin=50):
    return sorted([(round(float(f), 0), round(float(z), 3)) for f, z in zip(md["f"], md["zeta"]) if z < zmax and f > fmin], key=lambda t: t[0])
for lab in ("A_DE_s3005",):
    for d in (480, 500, 520, 550, 600, 700):
        S = OS.Sampled(D[lab], 5.0, d); S.equilibrium(); md = OS.modes(S.linearise(), TS)
        print(f"{lab} SCR 5 T_di {d}: rho {md['rho']:.5f} zeta_min {md['zeta_min']:.4f} @ {md['f_worst']:.0f} Hz; light modes {light(md)}; n_deadbeat {md['n_deadbeat']}")
        # Nyquist-mode check: negative real z
        zneg = [z for z in md['z'] if abs(z.imag) < 1e-9 and z.real < 0]
        if zneg: print("    negative-real z:", [round(float(z.real), 4) for z in zneg], "-> zeta", [round(-np.log(abs(z)) / np.sqrt(np.log(abs(z))**2 + np.pi**2), 4) for z in zneg])
print("\n--- measurement averaging ablation (meas='inst') ---")
for lab, d in (("A_DE_s3005", 500), ("A_DE_s3005", 600), ("A_DE_s3005", 700), ("B_CMA_s4009", 600)):
    for meas in ("avg", "inst"):
        S = OS.Sampled(D[lab], 5.0, d, meas=meas); S.equilibrium(); md = OS.modes(S.linearise(), TS)
        print(f"{lab} T_di {d} meas {meas}: zeta_min {md['zeta_min']:.4f} @ {md['f_worst']:.0f} Hz; light {light(md, 0.3)}")
print("\n--- T_s continuation at T_di 600, A s3005 (nearest to continuous 480 Hz zeta 0.242 and 2411 Hz zeta 0.132) ---")
for Ts in (200e-6, 100e-6, 50e-6, 25e-6):
    S = OS.Sampled(D["A_DE_s3005"], 5.0, 600, Ts=Ts); S.equilibrium(); md = OS.modes(S.linearise(), Ts)
    f, z = md["f"], md["zeta"]
    j1 = np.argmin(np.abs(f - 480)); j2 = np.argmin(np.abs(f - 2411) + 1e3 * (z > 0.5))
    print(f"T_s {Ts*1e6:.0f} us: nstate {S.nstate()} near-480: {f[j1]:.0f} Hz z {z[j1]:.3f}; near-2411: {f[j2]:.0f} Hz z {z[j2]:.3f}; zeta_min {md['zeta_min']:.3f} @ {md['f_worst']:.0f}")
print("\n--- T_di < 100 us flag ---")
S = OS.Sampled(D["A_DE_s3005"], 5.0, 50); print("flags:", S.flags, "m", S.m, "f", S.f, "T_di", S.T_di)
S2 = OS.Sampled(D["A_DE_s3005"], 5.0, 100); S.equilibrium(); S2.equilibrium()
print("zeta_min at 50 (flagged) vs 100:", OS.modes(S.linearise())["zeta_min"], OS.modes(S2.linearise())["zeta_min"])
print("\n--- rho includes deadbeat? count eigenvalues ---")
S = OS.Sampled(D["B_CMA_s4009"], 5.0, 600); S.equilibrium(); Ad = S.linearise(); z = np.linalg.eigvals(Ad)
print("nstate", Ad.shape[0], "n |z|<1e-8:", int(np.sum(np.abs(z) < 1e-8)), "Nd", S.Nd, "L", S.L, "max|z|", np.abs(z).max())

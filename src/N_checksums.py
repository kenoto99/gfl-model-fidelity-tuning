"""SHA-256 manifest of every Phase-N file (src/N*, src/make_N_figs.py, results/N/**, docs/N/**, figures/N/**, logs/N/**, run_phaseN.sh, README_N.md).
    python3 -I src/N_checksums.py -> N_SHA256_MANIFEST.txt"""
import os, hashlib, glob
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
pats = ["src/N*.py", "src/make_N_figs.py", "results/N/**/*", "docs/N/**/*", "figures/N/**/*", "logs/N/**/*", "run_phaseN.sh", "README_N.md"]
files = sorted({f for p in pats for f in glob.glob(os.path.join(ROOT, p), recursive=True) if os.path.isfile(f) and "/ckpt/" not in f})
with open(os.path.join(ROOT, "N_SHA256_MANIFEST.txt"), "w") as fh:
    for f in files: fh.write(hashlib.sha256(open(f, "rb").read()).hexdigest() + "  " + os.path.relpath(f, ROOT) + "\n")
print(len(files), "files")

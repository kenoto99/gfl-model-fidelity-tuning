"""SHA-256 manifest of Phase-M code, configuration, documents, results and figures -> M_SHA256_MANIFEST.txt (package root)."""
import os, hashlib, glob
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
pats = ["src/M*.py", "src/K_simM.py", "src/M_emt.py", "run_phaseM.sh", "README_M.md", "CHANGELOG_M.md", "docs/M/*.md", "results/M/*.json", "results/M/*.csv",
        "results/M/*.md", "results/M/*.sha256", "results/M/*.npz", "results/M/runs/*.json", "figures/M/*.png", "figures/M/*.json"]
lines = []
for p in pats:
    for fn in sorted(glob.glob(os.path.join(ROOT, p))):
        h = hashlib.sha256(open(fn, "rb").read()).hexdigest(); lines.append(f"{h}  {os.path.relpath(fn, ROOT)}")
open(os.path.join(ROOT, "M_SHA256_MANIFEST.txt"), "w").write("\n".join(sorted(set(lines))) + "\n"); print(len(set(lines)), "files")

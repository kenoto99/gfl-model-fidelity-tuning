"""SHA-256 manifest of every file in the package (excluding the manifest itself) -> O_SHA256_MANIFEST.txt;  --verify checks it."""
import os, sys, hashlib
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()
MAN = os.path.join(ROOT, "O_SHA256_MANIFEST.txt")
if "--verify" in sys.argv:
    bad = 0; n = 0
    for l in open(MAN):
        h, f = l.rstrip("\n").split("  ", 1); n += 1
        try:
            if sha(os.path.join(ROOT, f)) != h: bad += 1; print("DIFF", f)
        except FileNotFoundError: bad += 1; print("MISSING", f)
    print(f"{n} files, {bad} failures"); sys.exit(1 if bad else 0)
lines = []
for d, _, fs in os.walk(ROOT):
    for f in fs:
        p = os.path.join(d, f); r = os.path.relpath(p, ROOT)
        if r == "O_SHA256_MANIFEST.txt" or "__pycache__" in r: continue
        lines.append(f"{sha(p)}  {r}")
open(MAN, "w").write("\n".join(sorted(lines)) + "\n"); print(len(lines), "files")

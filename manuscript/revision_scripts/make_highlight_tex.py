r"""Produce main_hl.tex from main.tex for the highlighted build (coloured text per reviewer). The \rev macro itself does the colouring;
this step only rewrites the two forms that cannot sit inside \textcolor: \rev[c]{\subsection{T}} -> \subsection{\textcolor{col}{T}} and
\rev[c]{\label{..}} -> \label{..}.          python3 make_highlight_tex.py main.tex main_hl.tex
"""
import sys, re
src, dst = sys.argv[1], sys.argv[2]; s = open(src).read()
COL = {"R1": "hlRone", "R2": "hlRtwo", "R12": "hlBoth", "ED": "hlEd"}
pat = re.compile(r"\\rev(?:\[([A-Za-z0-9]+)\])?\{")
out = []; i = 0; n = 0
while True:
    m = pat.search(s, i)
    if not m: out.append(s[i:]); break
    j = m.end(); depth = 1
    while j < len(s) and depth:
        if s[j] == "\\": j += 2; continue
        if s[j] == "{": depth += 1
        elif s[j] == "}": depth -= 1
        j += 1
    body = s[m.end():j - 1]; code = m.group(1) or "R1"
    if body.startswith("\\subsection{") and body.endswith("}"):
        title = body[len("\\subsection{"):-1]; out.append(s[i:m.start()] + "\\subsection{\\textcolor{%s}{%s}}" % (COL.get(code, "hlRone"), title)); n += 1
    elif body.startswith("\\label{"):
        out.append(s[i:m.start()] + body); n += 1
    else:
        out.append(s[i:j])
    i = j
open(dst, "w").write("".join(out)); print("written", dst, "heading/label rewrites:", n)

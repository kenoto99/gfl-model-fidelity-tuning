"""Produce main_hl.tex from main.tex for the highlighted build: inside every \\rev{...} argument, spaces that lie inside braces or math
are replaced by '~' so that the word-wise \\colorbox loop never splits a group; \\rev around \\subsection/\\label is removed (section
titles are highlighted by a coloured rule instead).   python3 make_highlight_tex.py main.tex main_hl.tex
"""
import sys, re
src, dst = sys.argv[1], sys.argv[2]; s = open(src).read()
out = []; i = 0; n = len(s)
def transform(body):
    if body.startswith("\\subsection") or body.startswith("\\label"):
        return "\\highlightedheading " + body if body.startswith("\\subsection") else body
    res = []; depth = 0; math = False; j = 0
    while j < len(body):
        c = body[j]
        if c == "\\" and j + 1 < len(body):
            res.append(c + body[j + 1]); j += 2; continue
        if c == "$": math = not math
        elif c == "{": depth += 1
        elif c == "}": depth -= 1
        if c == " " and (depth > 0 or math): res.append("~")
        else: res.append(c)
        j += 1
    return "".join(res)
while i < n:
    m_ = re.compile(r"\\rev(\[[A-Za-z0-9]+\])?\{").search(s, i); k = m_.start() if m_ else -1
    if k < 0: out.append(s[i:]); break
    out.append(s[i:k]); opt = m_.group(1) or ""; j = m_.end(); depth = 1; k5 = j
    while j < n and depth:
        if s[j] == "\\": j += 2; continue
        if s[j] == "{": depth += 1
        elif s[j] == "}": depth -= 1
        j += 1
    body = s[k5:j - 1]
    t = transform(body)
    out.append(t if (body.startswith("\\subsection") or body.startswith("\\label")) else "\\rev" + opt + "{" + t + "}")
    i = j
r = "".join(out)
r = r.replace("\\expandafter\\def\\csname hl@R1\\endcsname{hlRone}", "\\newcommand{\\highlightedheading}{\\noindent{\\color{hlRone}\\rule{\\columnwidth}{3pt}}\\par\\nobreak}\n\\expandafter\\def\\csname hl@R1\\endcsname{hlRone}")
open(dst, "w").write(r); print("written", dst, "rev groups:", len(re.findall(r"\\rev(\[[A-Za-z0-9]+\])?\{", s)))

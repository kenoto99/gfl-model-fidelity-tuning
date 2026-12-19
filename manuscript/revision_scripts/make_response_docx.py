"""Build the IEEE Access response-to-reviewers .docx from RESPONSE_FINAL.md using the journal template's header block.
Structure follows the template: header lines, cover letter, then for each concern: 'Reviewer#N, Concern # k:' (bold), the concern text
(italic), 'Author response:' (bold) + text, 'Author action:' (bold) + text.    python3 make_response_docx.py RESPONSE_FINAL.md out.docx
"""
import sys, re
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
md = open(sys.argv[1]).read(); out = sys.argv[2]
doc = Document()
st = doc.styles["Normal"]; st.font.name = "Times New Roman"; st.font.size = Pt(11)
def para(text="", bold=False, italic=False, size=None, align=None, space_after=6):
    p = doc.add_paragraph(); r = p.add_run(text); r.bold = bold; r.italic = italic
    if size: r.font.size = Pt(size)
    if align: p.alignment = align
    p.paragraph_format.space_after = Pt(space_after); return p
def rich(label, text):
    parts = [x.strip() for x in text.split("\n\n") if x.strip()]
    p = doc.add_paragraph(); r = p.add_run(label); r.bold = True
    p.add_run(parts[0] if parts else ""); p.paragraph_format.space_after = Pt(6)
    for x in parts[1:]:
        q = doc.add_paragraph(); q.add_run(x); q.paragraph_format.space_after = Pt(6)
    return p
lines = md.splitlines()
# header block
hdr = {}
for l in lines[:12]:
    m = re.match(r"(Original Manuscript ID|Original Article Title): (.*)", l)
    if m: hdr[m.group(1)] = m.group(2)
para(f"Original Manuscript ID: {hdr.get('Original Manuscript ID','')}", bold=True)
para(f"Original Article Title: {hdr.get('Original Article Title','')}", bold=True)
para("To: IEEE Access Editor"); para("Re: Response to reviewers", space_after=12)
# cover letter: paragraphs between 'Dear Editor,' and the first '---'
i0 = next(i for i, l in enumerate(lines) if l.startswith("Dear Editor")); i1 = next(i for i, l in enumerate(lines) if l.strip() == "---")
buf = []
for l in lines[i0:i1]:
    if l.strip(): buf.append(l.strip())
    elif buf: para(" ".join(buf)); buf = []
if buf: para(" ".join(buf))
doc.add_page_break()
# concerns
body = lines[i1 + 1:]; i = 0
while i < len(body):
    l = body[i]
    if l.startswith("## "):
        title = l[3:].strip(); i += 1
        concern = []; resp = []; act = []; mode = None
        while i < len(body) and not body[i].startswith("## "):
            t = body[i].strip()
            if t.startswith("*") and t.endswith("*") and mode is None: concern.append(t.strip("*"))
            elif t.startswith("**Author response:**"): mode = "r"; resp.append(t.replace("**Author response:**", "").strip())
            elif t.startswith("**Author action:**"): mode = "a"; act.append(t.replace("**Author action:**", "").strip())
            elif mode == "r": resp.append(t if t else "\n\n")
            elif mode == "a": act.append(t if t else "\n\n")
            elif t and mode is None: concern.append(t)
            i += 1
        para(title + ":", bold=True, space_after=2)
        if concern: para(" ".join(concern), italic=True)
        rich("Author response: ", " ".join(resp))
        rich("Author action: ", " ".join(act))
        para("", space_after=4)
    else: i += 1
doc.save(out); print("written", out)

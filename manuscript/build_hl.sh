#!/bin/bash
# highlighted build: main.tex -> main_hl.tex (spaces protected inside groups) -> main_hl.pdf with yellow marks
cd "$(dirname "$0")"
python3 ../scripts/make_highlight_tex.py main.tex main_hl.tex > /dev/null
touch highlight.flag
( pdflatex -interaction=nonstopmode main_hl.tex && bibtex main_hl && pdflatex -interaction=nonstopmode main_hl.tex && pdflatex -interaction=nonstopmode main_hl.tex && pdflatex -interaction=nonstopmode main_hl.tex ) > build_hl.log 2>&1
rm -f highlight.flag
grep -c "^!" build_hl.log | sed 's/^/errors: /'; grep "Output written" build_hl.log | tail -1

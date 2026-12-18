#!/bin/bash
# build main.tex -> main.pdf (pdflatex + bibtex), log in build.log
cd "$(dirname "$0")"
( pdflatex -interaction=nonstopmode main.tex && bibtex main && pdflatex -interaction=nonstopmode main.tex && pdflatex -interaction=nonstopmode main.tex ) > build.log 2>&1
grep -c "^!" build.log | sed 's/^/errors: /'; grep "Output written" build.log | tail -1

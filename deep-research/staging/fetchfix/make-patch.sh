#!/bin/bash
# make-patch.sh - writes staging/fetchfix/0007-fetch-fixes.patch: the staged site/ files against the installed files 0007
# expects (staging/fetchfix/base/: html.py = LDR 1.10.7 + 0006, direct_pdf.py = pristine, tools/fetch/__init__.py =
# LDR 1.10.7 + 0003, deep/claims.py = 0001's; install.sh checks the venv still holds exactly these) + fetch_fixes.py (new).
set -euo pipefail
WS=/home/USER/ai/deep-research; G=$WS/staging/fetchfix; L=local_deep_research/research_library/downloaders
FT=local_deep_research/advanced_search_system/tools/fetch/__init__.py
out=$G/0007-fetch-fixes.patch; : > $out
for f in $L/html.py $L/direct_pdf.py $FT local_deep_research/deep/claims.py; do
  diff -uN --label a/$f --label b/$f $G/base/$f $G/site/$f >> $out || true
done
diff -uN --label /dev/null --label b/$L/extraction/fetch_fixes.py /dev/null $G/site/$L/extraction/fetch_fixes.py >> $out || true
echo "$(basename $out): $(grep -c '^+[^+]' $out) added / $(grep -c '^-[^-]' $out) removed lines"

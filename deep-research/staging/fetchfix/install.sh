#!/bin/bash
# install.sh [--no-test] - install the LDR fetch fixes (patch 0007) staged in staging/fetchfix/. Read INSTALL.md first.
# It installs them OFF: LDR fetches exactly as before until ldr-web starts with LDR_FETCH_FIXES=1.
#   1. refuses if LDR's web UI is up (127.0.0.1:5000 or an ldr-web process), or if any file 0007 changes is not exactly the
#      one it was made from (staging/fetchfix/base/: html.py, direct_pdf.py, tools/fetch/__init__.py, deep/claims.py,
#      patches/ldr/apply.sh),
#      or fetch_fixes.py / patches/ldr/0007 exist already
#   2. backs up those files to tmp/backup-fetchfix-<time>/ and writes UNDO.sh there
#   3. dry-runs 0007 against the venv, applies it, checks the five files equal site/ byte for byte
#   4. copies 0007 and the new apply.sh (knows 0007; a status check that judges stacked patches) into patches/ldr/
#   5. runs the offline tests against the installed package (tests/run-tests.sh installed, ~20 s, LDR's folder read-only)
# Any failure after step 2 names UNDO.sh. Not touched: baseline/site, tools/, settings, any running process.
set -euo pipefail
WS=/home/USER/ai/deep-research
G=$WS/staging/fetchfix
SP=$WS/.venv/lib/python3.12/site-packages
L=local_deep_research/research_library/downloaders
FT=local_deep_research/advanced_search_system/tools/fetch/__init__.py
CHANGED=($L/html.py $L/direct_pdf.py $FT local_deep_research/deep/claims.py)
NEW=$L/extraction/fetch_fixes.py
TEST=1
for a in "$@"; do case $a in --no-test) TEST=0;; *) sed -n 2,11p "$0"; exit 2;; esac; done
die() { echo "install: $*" >&2; exit 1; }

# 1. nothing of LDR running; every file exactly as 0007 expects
if ss -ltn 2>/dev/null | grep -q '127.0.0.1:5000 '; then die "something listens on 127.0.0.1:5000 (LDR up?) - stop it first (./run-ldr.sh stop)"; fi
if pgrep -x ldr-web > /dev/null; then die "an ldr-web process is running - stop it first"; fi
for f in "${CHANGED[@]}"; do cmp -s $G/base/$f $SP/$f || die "$f is not the file 0007 was made from (staging/fetchfix/base)"; done
cmp -s $G/base/apply.sh $WS/patches/ldr/apply.sh || die "patches/ldr/apply.sh changed since 0007 was staged"
[ -e $SP/$NEW ] && die "$NEW exists - 0007 installed already?"
[ -e $WS/patches/ldr/0007-fetch-fixes.patch ] && die "patches/ldr/0007-fetch-fixes.patch exists already"

# 2. backups + UNDO.sh
B=$WS/tmp/backup-fetchfix-$(date +%Y%m%d-%H%M%S); mkdir -p $B/venv
for f in "${CHANGED[@]}"; do mkdir -p $B/venv/$(dirname $f); cp -p $SP/$f $B/venv/$f; done
cp -p $WS/patches/ldr/apply.sh $B/apply.sh
{ echo '#!/bin/bash'
  echo "# undo the fetch-fixes install of $(date '+%F %T'): the four changed files back, fetch_fixes.py out, apply.sh back,"
  echo "# 0007 out of patches/ldr. Run it while LDR is stopped."
  echo 'set -euo pipefail'
  for f in "${CHANGED[@]}"; do echo "cp -p $B/venv/$f $SP/$f"; done
  echo "rm -f $SP/$NEW"
  echo "cp -p $B/apply.sh $WS/patches/ldr/apply.sh"
  echo "rm -f $WS/patches/ldr/0007-fetch-fixes.patch"
  echo 'echo "fetch fixes (0007) removed"'
} > $B/UNDO.sh
chmod 755 $B/UNDO.sh
undo="undo with $B/UNDO.sh"

# 3. the patch: a dry run first, then for real, then byte for byte against site/
patch -d $SP -p1 --dry-run -s -f < $G/0007-fetch-fixes.patch > /dev/null || die "0007 does not apply cleanly (dry run) - nothing changed"
patch -d $SP -p1 -s -f < $G/0007-fetch-fixes.patch || die "patching failed part-way - $undo"
for f in "${CHANGED[@]}" $NEW; do
  cmp -s $G/site/$f $SP/$f || die "$f differs from staging/fetchfix/site after patching - $undo"
done

# 4. the patch series knows 0007
cp -p $G/0007-fetch-fixes.patch $WS/patches/ldr/0007-fetch-fixes.patch
cp -p $G/apply.sh $WS/patches/ldr/apply.sh.new && mv $WS/patches/ldr/apply.sh.new $WS/patches/ldr/apply.sh
echo "install: 0007 installed (OFF until ldr-web starts with LDR_FETCH_FIXES=1); backup + UNDO.sh in $B"

# 5. the offline tests on the installed package
if [ $TEST = 1 ]; then
  bash $G/tests/run-tests.sh installed > $B/tests.out 2>&1 || { tail -12 $B/tests.out; die "the tests FAILED - $undo"; }
  tail -1 $B/tests.out
fi

#!/bin/bash
# apply.sh apply|revert|status — the deep-research patches on LDR 1.10.7 in the workspace venv.
#   apply   pristine install -> patched (refuses if the install is neither pristine nor already patched)
#   revert  patched -> pristine (copies the files back from the pristine wheel in src/whl)
#   status  which state the install is in
# The patches only act with LDR_DEEP=1 (run-ldr.sh's default "deep" profile); without it LDR behaves as upstream.
set -euo pipefail
WS=/home/USER/ai/deep-research
SP=$WS/.venv/lib/python3.12/site-packages; A=$WS/src/whl; P=$WS/patches/ldr
PATCHES=($P/0001-deep-package.patch $P/0002-langgraph-agent-deep-mode.patch $P/0003-fetch-deep-mode.patch
         $P/0004-fetch-one-page-at-a-time.patch $P/0005-search-fallback.patch $P/0006-fetch-guard.patch
         $P/0007-fetch-fixes.patch)
FILES=(local_deep_research/advanced_search_system/strategies/langgraph_agent_strategy.py
       local_deep_research/advanced_search_system/tools/fetch/__init__.py
       local_deep_research/content_fetcher/fetcher.py
       local_deep_research/web_search_engines/engines/search_engine_searxng.py
       local_deep_research/research_library/downloaders/html.py
       local_deep_research/research_library/downloaders/playwright_html.py
       local_deep_research/research_library/downloaders/extraction/pipeline.py
       local_deep_research/research_library/downloaders/direct_pdf.py)
# 0006 (2026-11-03) and 0007 (2026-11-30) add these files (not in the wheel): removed on revert, absent when pristine
NEWFILES=(local_deep_research/research_library/downloaders/extraction/fetch_guard.py
          local_deep_research/research_library/downloaders/extraction/fetch_fixes.py)
# 0004 (2026-10-18) is also applied to the baseline profile's copy (baseline/site): one page at a time in both profiles
# (lxml parsing in parallel threads corrupted the heap). It acts without LDR_DEEP too.
# 0006 (2026-11-03, the fetch guard: skip pages over 16 MiB / 400k tags before parsing; watchdog log at 60 s) acts
# without LDR_DEEP too; LDR_FETCH_GUARD=0 turns its skips off. staging/fetchguard/INSTALL.md says whether baseline/site
# gets it as well.
# 0007 (2026-11-30, the fetch fixes: browser headers, 429/503 retry, text/JSON, a labelled Internet Archive copy <= 12 months
# old on 403/404/410) is applied on top of 0006 (html.py) and changes direct_pdf.py; it acts only with LDR_FETCH_FIXES=1 and
# never in baseline/site. staging/fetchfix/INSTALL.md.
# (11-30: `status` now applies the series to a copy of the pristine files and compares - stacked patches (0006 + 0007 on
# html.py) are judged right. 0001 regenerated 11-30 (Karl's OK) with the two 11-10 checks.py version-check fixes and
# deep/engines/strata.json (enginescope's table: in no patch before, so revert lost it for good). Earlier versions:
# .before-versionfix1110 (11-05), .before-strata-json (with the 11-10 fixes, without strata.json). Since the 11-30 review,
# status compares deep/'s file lists both ways. make-patches.sh is retired (make-patches.sh.retired-1130): it predated
# 0004-0007 and would have folded 0007's claims.py / fetch-tool changes into 0001 / 0003.)
state() {   # (rewritten 11-30 with 0007: the old one could not judge stacked patches and exited silently)
  local f
  if [ ! -d $SP/local_deep_research/deep ] && (for f in "${NEWFILES[@]}"; do [ ! -e $SP/$f ] || exit 1; done) \
     && (for f in "${FILES[@]}"; do cmp -s $A/$f $SP/$f || exit 1; done); then echo pristine; return; fi
  # patched = the whole series applied in order to copies of the pristine files gives exactly the installed files
  local T; T=$(mktemp -d $WS/tmp/apply-state.XXXXXX)
  trap 'rm -rf "$T"; trap - RETURN' RETURN   # (the copy goes even if the check is cut short; the trap then unsets itself)
  if (for f in "${FILES[@]}"; do mkdir -p $T/$(dirname $f); cp $A/$f $T/$f; done
      for p in "${PATCHES[@]}"; do patch -d $T -p1 -s -f --no-backup-if-mismatch < $p > /dev/null 2>&1 || exit 1; done
      for f in "${FILES[@]}" "${NEWFILES[@]}"; do cmp -s $T/$f $SP/$f || exit 1; done
      # deep/ both ways (11-30 review): the same file list (installed: without __pycache__ and the *.before-* backups),
      # then every file equal - a file 0001 leaves out (or the installed package lacks) is "modified" too
      d=local_deep_research/deep
      [ "$(find $T/$d -type f -printf '%P\n' | sort)" = \
        "$(find $SP/$d -type f -not -path '*/__pycache__/*' -not -name '*.before-*' -printf '%P\n' | sort)" ] || exit 1
      for f in $(find $T/$d -type f -printf '%P\n'); do cmp -s $T/$d/$f $SP/$d/$f || exit 1; done); then
    echo patched
  else echo modified; fi
}
case ${1:-status} in
  status) state;;
  apply)
    s=$(state); [ $s = patched ] && { echo "already patched"; exit 0; }
    [ $s = pristine ] || { echo "install is neither pristine nor patched; not touching it"; exit 1; }
    for p in "${PATCHES[@]}"; do patch -d $SP -p1 -s -f < $p; done
    find $SP/local_deep_research -name __pycache__ -path '*strategies*' -prune -exec rm -rf {} + ; echo "applied: $(state)";;
  revert)
    for f in "${FILES[@]}"; do cp $A/$f $SP/$f; done
    for f in "${NEWFILES[@]}"; do rm -f $SP/$f; done
    rm -rf $SP/local_deep_research/deep
    find $SP/local_deep_research -name __pycache__ -path '*strategies*' -prune -exec rm -rf {} + ; echo "reverted: $(state)";;
  *) sed -n 2,6p $0; exit 2;;
esac

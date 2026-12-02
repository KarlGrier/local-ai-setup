#!/bin/bash
# check-series.sh OLD|NEW - apply.sh's `status` check with 0001 taken from patches/ldr (OLD) or staging/patch0001 (NEW):
# the whole series applied to copies of the pristine files must give exactly the installed files. Prints patched|modified.
set -euo pipefail
WS=/home/USER/ai/deep-research; G=$WS/staging/patch0001
SP=$WS/.venv/lib/python3.12/site-packages; A=$WS/src/whl; P=$WS/patches/ldr
eval "$(sed -n '/^PATCHES=(/,/^state() {/p' $P/apply.sh | sed '$d')"
[ "${1:-}" = NEW ] && PATCHES[0]=$G/0001-deep-package.patch
[ -f "${1:-}" ] && PATCHES[0]=$1   # a given patch file (the negative controls)
echo "0001 = ${PATCHES[0]}"
T=$(mktemp -d $G/review/state.XXXXXX); trap 'rm -rf "$T"' EXIT
for f in "${FILES[@]}"; do mkdir -p $T/$(dirname $f); cp $A/$f $T/$f; done
for p in "${PATCHES[@]}"; do patch -d $T -p1 -s -f < $p > /dev/null 2>&1 || { echo "modified ($(basename $p) does not apply)"; exit 0; }; done
bad=0
for f in "${FILES[@]}" "${NEWFILES[@]}"; do cmp -s $T/$f $SP/$f || { echo "  differs: $f"; bad=1; }; done
for f in $(find $T/local_deep_research/deep -name '*.py' -printf '%P\n'); do
  cmp -s $T/local_deep_research/deep/$f $SP/local_deep_research/deep/$f || { echo "  differs: deep/$f"; bad=1; }; done
[ $bad = 0 ] && echo patched || echo modified

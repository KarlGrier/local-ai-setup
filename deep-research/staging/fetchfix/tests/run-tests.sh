#!/bin/bash
# run-tests.sh [staged|installed] - patch 0007's offline tests under bwrap: LDR's workspace READ-ONLY except this run's
# tests/out/<mode>/ (Karl 11-30: test code never writes into LDR's real logs or data). ~20 s of one core.
set -euo pipefail
WS=/home/USER/ai/deep-research; T=$WS/staging/fetchfix/tests; MODE=${1:-staged}
case $MODE in staged|installed) ;; *) echo "usage: run-tests.sh [staged|installed]" >&2; exit 2;; esac
OUT=$T/out/$MODE; mkdir -p "$OUT"
exec nice -n 19 timeout 300 bwrap --dev-bind / / --unshare-net --ro-bind $WS $WS --bind "$OUT" "$OUT" -- \
  $WS/.venv/bin/python -I -B -W ignore $T/test_fetch_fixes.py "$OUT" "$MODE"

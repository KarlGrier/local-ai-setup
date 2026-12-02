#!/bin/bash
# controls.sh - run the REAL state() function of an apply.sh (taken from the file by sed, not copied) with only its inputs
# swapped: 0001 (PATCHES[0]) and/or the installed tree (SP). Usage: controls.sh APPLY_SH PATCH0001 [FAKE_SP]
# Prints patched|modified|pristine. Temp folders go to $WS/tmp (state()'s own mktemp) and are removed by its trap.
set -euo pipefail
APPLY=$1; P1=$2; FAKE=${3:-}
eval "$(sed -n '/^WS=/,/^case /p' "$APPLY" | sed '$d')"
PATCHES[0]=$P1; WS=/home/USER/ai/deep-research/staging/patch0001/v2/review
[ -n "$FAKE" ] && SP=$FAKE
state

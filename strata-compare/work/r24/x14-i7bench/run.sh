#!/bin/sh
# X14 i7 expert-kernel benchmark - one run with the default settings. Linux or WSL; no root, no network, nothing to install.
# Writes x14-result-YYYYMMDD-HHMMSS.txt into this folder (bring that file back). Extra options pass through, e.g.
#   sh run.sh --configs P8,C20      (see README.md)
cd "$(dirname "$0")" || exit 1
chmod +x ./x14bench 2>/dev/null
exec ./x14bench --dir . --out "x14-result-$(date +%Y%m%d-%H%M%S).txt" "$@"

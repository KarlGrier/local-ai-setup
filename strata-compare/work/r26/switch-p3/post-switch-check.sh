#!/bin/bash
# post-switch-check.sh - r26 (2026-11-23, NOT RUN on 8080; the mock ran it against a fake server): right after
# work/r26/switch-p3/served-p3.sh p3, with 8080 serving P3. Runs psc.py run (the checks: the config is P3, /health, the engine
# f078f2684360 and its environment (the fork ON, v2, POOL_DEP, ADAPT_FETCH=2, U), the start lines, the model guard + a short
# answer, one generated picture through the own reader at 2,000, a tool call in Jan's and in DS Harness's request shape,
# chat-busy.py on the new server, the kernel check; psc.py's header says each rule). Results:
# results/r26/switch-p3/post-switch-<time>/{checks.txt, checks.json, guard.json, picture.json, tools/}. 127.0.0.1:8080 only;
# changes nothing. Exit = psc.py's: 0 PASS, 1 FAIL, 3 not run (a gap open or a chat being answered: try again later).
# Then, on Karl's Windows PC: work/r26/switch-p3/opencode-lan-check.ps1 (an OpenCode-shape tool call through the LAN gateway).
set -u -o pipefail
WS=/home/USER/ai-speed-testing/strata-compare
exec 8>&- 9>&-
exec env -u HTTP_PROXY -u HTTPS_PROXY -u http_proxy -u https_proxy "$WS/.venv/bin/python" -I -B "$WS/work/r26/switch-p3/psc.py" run "$@" < /dev/null

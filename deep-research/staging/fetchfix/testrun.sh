#!/bin/bash
# testrun.sh - Karl 11-30: "one short real research run with a product question, to confirm the label shows up and nothing
# breaks". Test question shop-7e s4 (results/bench2/questions-shop-7e.jsonl), deep profile, a 20-min research budget, on
# LDR started with LDR_FETCH_FIXES=1 (patch 0007 installed OFF by install.sh). Results: results/fetchfix-1130-s4/ (ldr-client's
# own folder; nothing read from deep-runs). Afterwards LDR + strata-proxy are stopped again (both were stopped before), so
# the next start is the default (fixes OFF). No paid-search route is set (as bench2 without --paid-route). The proxy's
# capture (every model call's input / output) goes to staging/fetchfix/testrun-capture/: where the label is checked.
set -euo pipefail
WS=/home/USER/ai/deep-research
SC=/home/USER/ai-speed-testing/strata-compare
TAG=${1:-fetchfix-1130-s4}
BUDGET_S=1200
CAPDIR=$WS/staging/fetchfix/capture-$TAG
# 11-30 14:31: attempt 1 lost LDR after 15 min - the research runner's idle stop (no Jan job, LDR older than 15 min, no
# measurement holding run/bench.lock) stopped it. A measurement holds run/bench.lock, as tools/bench2.py does: the runner
# then leaves LDR running (and Jan jobs wait until the lock is free). Children start with fd 9 closed (lock-fd rule).
exec 9>> $WS/run/bench.lock
flock -n 9 || { echo "testrun: run/bench.lock is held (a measurement runs) - not starting"; exit 1; }
[ -e $WS/results/$TAG ] && { echo "testrun: results/$TAG exists already"; exit 1; }
if ss -ltn 2>/dev/null | grep -q '127.0.0.1:5000 '; then echo "testrun: LDR is up already (not started by me) - not touching it"; exit 1; fi
[ -e $WS/.venv/lib/python3.12/site-packages/local_deep_research/research_library/downloaders/extraction/fetch_fixes.py ] \
  || { echo "testrun: 0007 is not installed"; exit 1; }
Q=$($WS/.venv/bin/python -I -c "import json; print([json.loads(l)['question'] for l in open('$WS/results/bench2/questions-shop-7e.jsonl') if json.loads(l)['id'] == 's4'][0])")
echo "testrun: $(date '+%F %T') Strata"
env -u HTTP_PROXY -u HTTPS_PROXY $SC/configs/usability/bin/strata-ensure.sh "Deep research" 9>&-
echo "testrun: $(date '+%F %T') LDR with LDR_FETCH_FIXES=1"
LDR_FETCH_FIXES=1 $WS/run-ldr.sh start 9>&-
p=$(ss -ltnp 2>/dev/null | grep '127.0.0.1:5000 ' | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2)
n=$(tr '\0' '\n' < /proc/$p/environ | grep -c '^LDR_FETCH_FIXES=1$' || true)
echo "testrun: ldr-web pid $p has LDR_FETCH_FIXES=1: $n"
rc=0
if [ "$n" = 1 ]; then
  cd $WS
  LDR_DEEP_TIME_BUDGET_S=$BUDGET_S WATCHDOG_MIN=30 $WS/.venv/bin/python $WS/tools/ldr-client.py research $TAG "$Q" \
    --budget-s $BUDGET_S --max-minutes 140 --watchdog-min 30 --capture-dir $CAPDIR \
    > $WS/staging/fetchfix/client-$TAG.out 2>&1 9>&- || rc=$?
else
  rc=9; echo "testrun: the switch did not reach ldr-web - no research run"
fi
echo "testrun: $(date '+%F %T') client rc $rc; stopping LDR + strata-proxy (back to how they were)"
$WS/run-ldr.sh stop 9>&-
exit $rc

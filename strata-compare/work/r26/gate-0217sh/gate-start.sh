#!/bin/bash
# gate-start.sh - r26 (2026-11-23, by work/r26/gate-0217sh/scratch/make_gate0217sh.py from the reviewed
# work/r25/gate-0216s2s/gate-start.sh, every change counted there: the names, P3 for P2 ("p3 <12>"), the stock build script
# ("stock <12>"), the build units: r26's builds, r25's list, this gate's sh0217-* units). The r25 text:
# gate-start.sh - the starter of the v0.2.17 port's gate 2C-shapes (work/r26/gate-0217sh/gap-shape0217.sh;
# work/r25/gate-0216s2b/gate-start.sh, copied, then changed: the files it names, the build units). Started by Claude as a user
# unit (no argument), after the prep (shape_prep0217.sh all -> results/r26/gate-0217sh-prep/READY.json):
#   systemd-run --user --unit=gate0217sh --description="v0.2.17 gate 2C-shapes" /bin/bash <this file>
# 1 refuses (exit 6, an alert) unless work/r26/gate-0217sh/gap-shape0217.sh.ready (Claude's review) names the current sha256
#   (first 12 hex) of the driver ("sha256 <12>"), shape_rules0217.py ("rules <12>"), shape_prep0217.sh ("prep <12>"),
#   build-shapes0217.sh ("build <12>"), build-stock0217.sh ("stock <12>": the q2n confirmation's stock builds), the port
#   tree's terminal/tools/q4geo_synth.py ("synth <12>"),
#   results/r26/port0217/r26-port0217-p3.json ("p3 <12>": the smoke configs' base), the prep record READY.json ("ready <12>")
#   and this starter itself ("starter <12>"), and bash -n passes;
# 2 waits (every 60 s, up to 24 h, then an alert) until the build units (the r26 builds and this gate's sh0217-* units) are
#   inactive and no gap is open (tmp/port-gap.lockpid); then 30 s;
# 3 runs a snapshot copy of the driver (results/r26/run-copies/, cp -p; the snapshot's own sha256 must be the reviewed one)
#   with 8>&- 9>&- and stdin from /dev/null, checking the .ready again before each try. Exit 1 with a fresh "not started"
#   result (busy: a lock, a gap, another model server, a build unit, a held queue, OUTSIDE THE WORKING WINDOW) -> again 15
#   min later, for up to 6 h from the first try, then an alert. Exit 8 (the priority rule) is FINAL. Exit 5 (engines still
#   running after 8080 stopped) -> an alert, no retry. Exit 9 (another driver instance) -> an alert, no retry. A try that
#   writes no result line (a crash) -> an alert, exit 3, no retry. Any other exit is final (the driver alerts itself).
# Holds no lock; children get no fd 8 / 9. Log: results/r26/gate-0217sh-starter.log. Test overrides (gap-mock-test.sh only):
# GTS_DRIVER, GTS_RULES, GTS_PREP, GTS_BUILD, GTS_STOCKB, GTS_SYNTH, GTS_P3, GTS_READY, GTS_STARTER, GTS_BUILD_UNITS, GTS_LOCKPID, GTS_LOG,
# GTS_COPIES, GTS_RESULT, GTS_POLL_S, GTS_RETRY_S, GTS_RETRY_FOR_S, GTS_WAIT_S, GTS_SETTLE_S, GTS_NOTIFY, GTS_TEST_CORRUPT_SNAPSHOT.
set -u
exec 8>&- 9>&-
WS=/home/USER/ai-speed-testing/strata-compare; GD=$WS/work/r26/gate-0217sh
DRV=${GTS_DRIVER:-$GD/gap-shape0217.sh}; RULES=${GTS_RULES:-$GD/shape_rules0217.py}; PREPF=${GTS_PREP:-$GD/shape_prep0217.sh}
BUILDF=${GTS_BUILD:-$GD/build-shapes0217.sh}; SYNTHF=${GTS_SYNTH:-$WS/strata-r26p0217/terminal/tools/q4geo_synth.py}
P3F=${GTS_P3:-$WS/results/r26/port0217/r26-port0217-p3.json}; STOCKBF=${GTS_STOCKB:-$GD/build-stock0217.sh}; READYF=${GTS_READY:-$WS/results/r26/gate-0217sh-prep/READY.json}
SELF=${GTS_STARTER:-$(readlink -f "$0")}   # the starter checks its own sha too
BUILD_UNITS=${GTS_BUILD_UNITS:-build-r26p0217 build-r26p0217t build-v0217stock build-vision0217 build-r25p0216s2 build-r25p0216s2t build-r25p0216rr build-r25p0216rr-tests shape-prep0216 build-vision0216 sh0217-prep1 sh0217-b-flash_next sh0217-b-q4_mid sh0217-b-q4_big sh0217-b-q4_deep sh0217-b-q4_mid-4l sh0217-b-q4_big-4l sh0217-b-q4_deep-4l sh0217-s-q4_mid sh0217-s-q4_big sh0217-s-q4_deep sh0217-prep2}; LOCKPID=${GTS_LOCKPID:-$WS/tmp/port-gap.lockpid}
LOG=${GTS_LOG:-$WS/results/r26/gate-0217sh-starter.log}; COPIES=${GTS_COPIES:-$WS/results/r26/run-copies}
RESULT=${GTS_RESULT:-$WS/results/r26/gate-0217sh/result.txt}
POLL=${GTS_POLL_S:-60}; RETRY_S=${GTS_RETRY_S:-900}; RETRY_FOR_S=${GTS_RETRY_FOR_S:-21600}; WAIT_S=${GTS_WAIT_S:-86400}
SETTLE=${GTS_SETTLE_S:-30}; NOTIFY=${GTS_NOTIFY:-notify-send}
mkdir -p $(dirname $LOG) $COPIES
say() { echo "$(date '+%F %T') gate-start: $*" >> $LOG; }
alert() { say "ALERT: $1 - $2"; $NOTIFY -a "Strata gaps" -u critical "$1" "$2" 2> /dev/null || say "(notify-send failed)"; }
sha12() { sha256sum "$1" | cut -c1-12; }
named() { [ -f "$2" ] && grep -qE "(^|[ ,(:])$1 $(sha12 $2)([^0-9a-f]|$)" "$DRV.ready"; }   # named KEY FILE: the .ready names FILE's current sha under KEY
ready_ok() { [ -f "$DRV.ready" ] && bash -n "$DRV" 2> /dev/null && named sha256 $DRV && named rules $RULES && named prep $PREPF \
             && named build $BUILDF && named stock $STOCKBF && named synth $SYNTHF && named p3 $P3F && named ready $READYF && named starter $SELF; }
build_active() { local u; for u in $BUILD_UNITS; do systemctl --user is-active -q $u 2> /dev/null && return 0; done; return 1; }
gap_open() { [ -s $LOCKPID ] && kill -0 "$(cat $LOCKPID)" 2> /dev/null; }

say "start (pid $$): driver $DRV; waiting for the build units ($BUILD_UNITS) to be inactive and for no gap being open"
ready_ok || { alert "v0.2.17 gate 2C-shapes not started" "the review file does not name the current sha256 of the driver, the rules, the prep and build scripts (port and stock), q4geo_synth.py, the P3 config, READY.json and this starter (or bash -n fails); nothing started"; exit 6; }
t0=$(date +%s); n=0
while :; do
  ! build_active && ! gap_open && break
  if [ $(( $(date +%s) - t0 )) -ge $WAIT_S ]; then
    alert "v0.2.17 gate 2C-shapes not started" "a build unit stayed active or a gap stayed open after $(( WAIT_S / 3600 )) h of waiting; nothing started"
    exit 1
  fi
  n=$((n + 1)); [ $((n % 30)) = 1 ] && say "waiting ($(( ($(date +%s) - t0) / 60 )) min): a build unit $(build_active && echo active || echo 'not active'); a gap open: $(gap_open && echo yes || echo no)"
  sleep $POLL
done
say "the build units are inactive and no gap is open - starting in $SETTLE s"
sleep $SETTLE
first=$(date +%s); try=0
while :; do
  try=$((try + 1))
  ready_ok || { alert "v0.2.17 gate 2C-shapes not started" "the driver, the rules, the prep / build scripts (port and stock), the generator, the P3 config, READY.json or this starter changed after the review (try $try); nothing started"; exit 6; }
  snap=$COPIES/gap-shape0217-$(date +%m%d-%H%M%S).sh; cp -p "$DRV" "$snap"
  [ "${GTS_TEST_CORRUPT_SNAPSHOT:-0}" = 1 ] && echo "# (test: the snapshot changed)" >> "$snap"
  grep -qE "sha256 $(sha12 "$snap")([^0-9a-f]|$)" "$DRV.ready" || { alert "v0.2.17 gate 2C-shapes not started" "the driver's snapshot is not the reviewed file (try $try); nothing started"; exit 6; }
  say "try $try: running the snapshot $snap (reviewed: $(head -c 200 "$DRV.ready" | tr '\n' ' '))"
  tt=$(date +%s)
  bash "$snap" 8>&- 9>&- < /dev/null >> $LOG 2>&1; rc=$?
  if [ $rc = 9 ]; then
    alert "v0.2.17 gate 2C-shapes not started" "another gate-2C-shapes driver is running (its pid file is in tmp/); this one touched nothing - check what started it"
    exit 9
  fi
  fresh=0; [ -f $RESULT ] && [ $(stat -c %Y $RESULT) -ge $tt ] && fresh=1
  say "try $try: exit $rc ($([ $fresh = 1 ] && head -1 $RESULT | cut -c1-240 || echo 'NO result line from this try'))"
  if [ $fresh = 0 ]; then
    alert "v0.2.17 gate 2C-shapes: no result" "the driver ended (exit $rc) without a result line - it may have crashed; check the gap's summary and tmp/port-gap.lockpid before anything else"
    exit 3
  fi
  case $rc in
    1) if head -1 $RESULT | grep -q '^not started'; then
         if [ $(( $(date +%s) - first + RETRY_S )) -gt $RETRY_FOR_S ]; then
           alert "v0.2.17 gate 2C-shapes not started" "the PC stayed busy (or outside the working window) for $(( RETRY_FOR_S / 3600 )) h of retries; nothing changed"
           exit 1
         fi
         say "busy: the next try in $(( RETRY_S / 60 )) min"; sleep $RETRY_S; continue
       fi
       alert "v0.2.17 gate 2C-shapes: not run" "the driver ended with exit 1 after the gap had opened ($(head -1 $RESULT | cut -c1-100)); no retry"
       exit 1;;
    5) alert "v0.2.17 gate 2C-shapes not run" "engine processes were still running after 8080 stopped: nothing was measured, the daily is back; no retry"
       exit 5;;
    8) say "the priority rule (final; the driver alerted): no retry - the day-one work goes first"; exit 8;;
    *) say "done (exit $rc): no retry"; exit $rc;;
  esac
done

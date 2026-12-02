#!/bin/bash
# gate-start.sh - r26 (written 2026-11-20 by work/r26/gate-helper/scratch/make_gatehelper.py from gate 2D-v17's reviewed starter
# work/r26/gate-0217s2d/gate-start.sh, every change counted there): the starter of THE HELPER GATE
# (work/r26/gate-helper/gap-gatehelper.sh). Started by Claude as a user unit:
#   systemd-run --user --unit=gatehelper --description="r26 helper gate" /bin/bash <this file>
# 0 no argument (else exit 2, nothing started);
# 1 refuses (exit 6, an alert) unless work/r26/gate-helper/gap-gatehelper.ready (Claude's review) says "part helper" and names
#   the current sha256 (first 12 hex) of the driver ("sha256 <12>"), gatehelper_rules.py ("rules <12>"), make_configs_helper.py
#   ("mkcfg <12>"), prompt_client.py ("client <12>"), base_rules0217s2d.py ("base <12>"), configs/P028x.json ("daily <12>"),
#   work/r23/switch-gap/switch_rules.py ("switch <12>"), work/r23/port0211_rules.py ("ru <12>"), work/r22/g17_rules.py ("g17 <12>"),
#   work/r23/sampled-qwen/sq.py ("sq <12>"), work/r24/gaps/r24_rules.py ("r24 <12>"), work/r23/basalt_rules.py ("br <12>"),
#   work/r23/confirm-0213/confirm0213_rules.py ("cr <12>"), work/r23/confirm-0213/confirm_client.py ("dclient <12>"),
#   results/r25/gate-0216s1/coldplan.json ("s1plan <12>") and this starter itself ("starter <12>"), and bash -n passes;
# 2 waits (every 60 s, up to 24 h, then an alert) until the build units are inactive, NO OTHER GATE'S USER UNIT (gate*, 2D-v17's
#   gate0217s2d-PART among them; this one's own gatehelper.service apart) is active or starting, and no gap is open
#   (tmp/port-gap.lockpid); then 30 s. THE LATEST START: past 16:50 on a weekday, or on a weekend, it gives up (an alert, exit 1:
#   "start it again on the next weekday morning") - the gap's worst case must end by 18:00;
# 3 runs a snapshot copy of the driver (results/r26/run-copies/, cp -p; the snapshot's own sha256 must be the reviewed one),
#   8>&- 9>&- and stdin from /dev/null, checking the .ready again before each try. Exit 1 with a fresh "not started" result
#   (busy: a lock, a gap, another model server, a build unit, another gate's unit, a held queue, OUTSIDE THE WORKING WINDOW) ->
#   again 15 min later, for up to 6 h from the first try AND NOT PAST THE LATEST START, then an alert. Exit 8 (the priority
#   rule) is FINAL (the driver alerted). Exit 5 (engines still running after 8080 stopped) -> an alert, no retry. Exit 9
#   (another driver instance) -> an alert, no retry. A try that writes no result line (a crash) -> an alert, exit 3, no retry.
#   Any other exit is final (the driver alerts itself).
# Holds no lock; children get no fd 8 / 9. Log: results/r26/gate-helper-starter.log (the gap's own:
# results/r26/gate-helper/summary.txt). Exit: the driver's last exit, 2 a bad argument, 6 not reviewed / changed, 1 gave up
# waiting / busy / past the latest start, 3 no result.
# Test overrides (work/r26/gate-helper/gap-mock-test.sh only; unset in the real run): GTS_DRIVER, GTS_READY, GTS_RULES,
# GTS_MKCFG, GTS_CLIENT, GTS_BASE, GTS_DAILY, GTS_STARTER, GTS_BUILD_UNITS, GTS_GATE_UNITS_CMD, GTS_LOCKPID, GTS_LOG, GTS_COPIES,
# GTS_RESULT, GTS_POLL_S, GTS_RETRY_S, GTS_RETRY_FOR_S, GTS_WAIT_S, GTS_SETTLE_S, GTS_NOTIFY, GTS_NOW_HM, GTS_NOW_DOW,
# GTS_TEST_CORRUPT_SNAPSHOT.
set -u
exec 8>&- 9>&-
case "$#" in 0) ;; *) echo "usage: gate-start.sh (no arguments; got '$*'): nothing started"; exit 2;; esac
PART=helper; GN=helper
WS=/home/USER/ai-speed-testing/strata-compare; GD=$WS/work/r26/gate-helper
DRV=${GTS_DRIVER:-$GD/gap-gatehelper.sh}; READY=${GTS_READY:-$GD/gap-gatehelper.ready}
RULES=${GTS_RULES:-$GD/gatehelper_rules.py}; MKCFG=${GTS_MKCFG:-$GD/make_configs_helper.py}; CLI=${GTS_CLIENT:-$GD/prompt_client.py}
BASEF=${GTS_BASE:-$GD/base_rules0217s2d.py}; DAILYF=${GTS_DAILY:-$WS/configs/P028x.json}
CRF=${GTS_CR:-$WS/work/r23/confirm-0213/confirm0213_rules.py}; DCLIF=${GTS_DCLIENT:-$WS/work/r23/confirm-0213/confirm_client.py}
SWITCH=${GTS_SWITCH:-$WS/work/r23/switch-gap/switch_rules.py}; RUF=${GTS_RU:-$WS/work/r23/port0211_rules.py}
G17F=${GTS_G17:-$WS/work/r22/g17_rules.py}; SQF=${GTS_SQ:-$WS/work/r23/sampled-qwen/sq.py}; R24F=${GTS_R24:-$WS/work/r24/gaps/r24_rules.py}
BRF=${GTS_BR:-$WS/work/r23/basalt_rules.py}
S1PLANF=${GTS_S1PLAN:-$WS/results/r25/gate-0216s1/coldplan.json}
SELF=${GTS_STARTER:-$(readlink -f "$0")}   # the starter checks its own sha too
BUILD_UNITS=${GTS_BUILD_UNITS:-build-r26p0217 build-r26p0217t build-v0217stock build-vision0217 build-r25p0216s2 build-r25p0216s2t build-r25p0216rr build-r25p0216rr-tests}; LOCKPID=${GTS_LOCKPID:-$WS/tmp/port-gap.lockpid}
GATE_UNITS_CMD=${GTS_GATE_UNITS_CMD:-systemctl --user list-units --plain --no-legend --state=active,activating,reloading gate*}; OWN_UNIT=gatehelper.service
LATEST=1650
LOG=${GTS_LOG:-$WS/results/r26/gate-helper-starter.log}; COPIES=${GTS_COPIES:-$WS/results/r26/run-copies}
RESULT=${GTS_RESULT:-$WS/results/r26/gate-helper/result.txt}
POLL=${GTS_POLL_S:-60}; RETRY_S=${GTS_RETRY_S:-900}; RETRY_FOR_S=${GTS_RETRY_FOR_S:-21600}; WAIT_S=${GTS_WAIT_S:-86400}
SETTLE=${GTS_SETTLE_S:-30}; NOTIFY=${GTS_NOTIFY:-notify-send}
mkdir -p $(dirname $LOG) $COPIES
say() { echo "$(date '+%F %T') gate-start: $*" >> $LOG; }
alert() { say "ALERT: $1 - $2"; $NOTIFY -a "Strata gaps" -u critical "$1" "$2" 2> /dev/null || say "(notify-send failed)"; }
sha12() { sha256sum "$1" | cut -c1-12; }
named() { [ -f "$2" ] && grep -qE "(^|[ ,(:])$1 $(sha12 $2)([^0-9a-f]|$)" "$READY"; }   # named KEY FILE: the .ready names FILE's current sha under KEY
ready_ok() { [ -f "$READY" ] && grep -qE "(^|[ ,(:])part $PART([^0-9a-z]|$)" "$READY" && bash -n "$DRV" 2> /dev/null && named sha256 $DRV \
             && named rules $RULES && named mkcfg $MKCFG && named client $CLI && named base $BASEF && named daily $DAILYF \
             && named switch $SWITCH && named ru $RUF && named g17 $G17F && named sq $SQF \
             && named r24 $R24F && named br $BRF && named cr $CRF && named dclient $DCLIF && named s1plan $S1PLANF && named starter $SELF; }
build_active() { local u; for u in $BUILD_UNITS; do systemctl --user is-active -q $u 2> /dev/null && return 0; done; return 1; }
gap_open() { [ -s $LOCKPID ] && kill -0 "$(cat $LOCKPID)" 2> /dev/null; }
gates_on() { ( set -f; $GATE_UNITS_CMD ) 2> /dev/null | awk '{print $1}' | grep -vxF "$OWN_UNIT" | tr '\n' ' '; }   # another gate's unit (gate*)
gate_active() { [ -n "$(gates_on | tr -d ' ')" ]; }
past_latest() { local hm=${GTS_NOW_HM:-$(date +%H%M)} dow=${GTS_NOW_DOW:-$(date +%u)}; [ "$dow" -gt 5 ] || [ $((10#$hm)) -gt $LATEST ]; }   # (a weekend, or past 16:50)
give_up_late() { alert "r26 helper gate not started" "past the latest start ($1: a weekday by 16:50, the worst case must end by 18:00); nothing changed - start it again on the next weekday morning"; exit 1; }

say "start (pid $$): the helper gate, driver $DRV; waiting for the build units ($BUILD_UNITS) to be inactive, for no other gate's unit (gate*) and for no gap being open"
ready_ok || { alert "r26 helper gate not started" "the review file $(basename $READY) does not name part helper and the current sha256 of the driver, the rules, the config maker, the prompt client, the base rules copy, configs/P028x.json, the shared rules files, the decode client and its plan rules, stage 1's cold plan and this starter (or bash -n fails); nothing started"; exit 6; }
t0=$(date +%s); n=0
while :; do
  past_latest && give_up_late "while waiting"
  ! build_active && ! gate_active && ! gap_open && break
  if [ $(( $(date +%s) - t0 )) -ge $WAIT_S ]; then
    alert "r26 helper gate not started" "a build unit or another gate's unit stayed active or a gap stayed open after $(( WAIT_S / 3600 )) h of waiting; nothing started"
    exit 1
  fi
  n=$((n + 1)); [ $((n % 30)) = 1 ] && say "waiting ($(( ($(date +%s) - t0) / 60 )) min): a build unit $(build_active && echo active || echo 'not active'); another gate's unit: $(gates_on | grep . || echo none); a gap open: $(gap_open && echo yes || echo no)"
  sleep $POLL
done
say "the build units are inactive, no other gate's unit and no gap is open - starting in $SETTLE s"
sleep $SETTLE
first=$(date +%s); try=0
while :; do
  try=$((try + 1))
  past_latest && give_up_late "try $try"
  ready_ok || { alert "r26 helper gate not started" "the driver, the rules, the config maker, the prompt client, the base rules copy, configs/P028x.json, a shared file, stage 1's cold plan or this starter changed after the review (try $try); nothing started"; exit 6; }
  snap=$COPIES/gap-gatehelper-$(date +%m%d-%H%M%S).sh; cp -p "$DRV" "$snap"
  [ "${GTS_TEST_CORRUPT_SNAPSHOT:-0}" = 1 ] && echo "# (test: the snapshot changed)" >> "$snap"
  grep -qE "sha256 $(sha12 "$snap")([^0-9a-f]|$)" "$READY" || { alert "r26 helper gate not started" "the driver's snapshot is not the reviewed file (try $try); nothing started"; exit 6; }
  say "try $try: running the snapshot $snap (reviewed: $(head -c 200 "$READY" | tr '\n' ' '))"
  tt=$(date +%s)
  bash "$snap" 8>&- 9>&- < /dev/null >> $LOG 2>&1; rc=$?
  if [ $rc = 9 ]; then
    alert "r26 helper gate not started" "another helper-gate driver is running (its pid file is in tmp/); this one touched nothing - check what started it"
    exit 9
  fi
  fresh=0; [ -f $RESULT ] && [ $(stat -c %Y $RESULT) -ge $tt ] && fresh=1
  say "try $try: exit $rc ($([ $fresh = 1 ] && head -1 $RESULT | cut -c1-240 || echo 'NO result line from this try'))"
  if [ $fresh = 0 ]; then
    alert "r26 helper gate: no result" "the driver ended (exit $rc) without a result line - it may have crashed; check the gap's summary and tmp/port-gap.lockpid before anything else"
    exit 3
  fi
  case $rc in
    1) if head -1 $RESULT | grep -q '^not started'; then
         if [ $(( $(date +%s) - first + RETRY_S )) -gt $RETRY_FOR_S ]; then
           alert "r26 helper gate not started" "the PC stayed busy (or outside the working window) for $(( RETRY_FOR_S / 3600 )) h of retries; nothing changed"
           exit 1
         fi
         say "busy: the next try in $(( RETRY_S / 60 )) min"; sleep $RETRY_S; continue
       fi
       alert "r26 helper gate: not run" "the driver ended with exit 1 after the gap had opened ($(head -1 $RESULT | cut -c1-100)); no retry"
       exit 1;;
    5) alert "r26 helper gate not run" "engine processes were still running after 8080 stopped: nothing was measured, the daily is back; no retry"
       exit 5;;
    8) say "the priority rule (final; the driver alerted): no retry - the day-one work goes first"; exit 8;;
    *) say "done (exit $rc): no retry"; exit $rc;;
  esac
done

#!/bin/bash
# confirm-start.sh - the starter of the v0.2.13 port's decode confirmation gap (Karl 11-10; work/r23/confirm-0213/
# gap-confirm0213.sh; the form of work/r23/gate-0213/gate-start.sh, reviewed 11-10). Started by Claude as a user unit (no
# argument):
#   systemd-run --user --unit=confirm0213 --description="v0.2.13 decode confirmation gap" /bin/bash <this file>
# 1 refuses (exit 6, an alert) unless work/r23/confirm-0213/gap-confirm0213.sh.ready (Claude's review) names the current
#   sha256 (first 12 hex) of the driver ("sha256 <12>"), confirm0213_rules.py ("rules <12>"), make_configs_confirm.py
#   ("mkcfg <12>"), confirm_client.py ("client <12>"), work/r23/switch-gap/c2_client.py ("c2 <12>"), switch_rules.py
#   ("switch <12>"), work/r23/gate-0213/make_configs0213.py ("mk13 <12>"), gate0213_rules.py ("gr <12>"),
#   work/r23/port0211_rules.py ("ru <12>"), work/r22/g17_rules.py ("g17 <12>") and this starter itself ("starter <12>"), and
#   bash -n passes;
# 2 waits (every 60 s, up to 24 h, then an alert) until no gap is open (tmp/port-gap.lockpid) and the baseline gate's unit
#   gate0213 is not active; then 30 s;
# 3 runs a snapshot copy of the driver (results/r23/run-copies/, cp -p; the snapshot's own sha256 must be the reviewed one)
#   with 8>&- 9>&- and stdin from /dev/null, checking the .ready again before each try. Exit 1 with a fresh "not started"
#   result (busy: a lock, a gap, another model server, a held queue) -> again 15 min later, for up to 6 h from the first try,
#   then an alert. Exit 8 (the priority rule) is FINAL (the driver alerted). Exit 5 (engines still running after 8080
#   stopped) -> an alert, no retry. Exit 9 (another driver instance) -> an alert, no retry. A try that writes no result line
#   (a crash) -> an alert, exit 3, no retry. Any other exit is final (the driver alerts itself).
# Holds no lock; children get no fd 8 / 9. Log: results/r23/port-0213/confirm-starter.log (the gap's own:
# results/r23/port-0213/confirm/summary.txt). Exit: the driver's last exit, 6 not reviewed / changed, 1 gave up waiting /
# busy, 3 no result.
# Test overrides (work/r23/confirm-0213/gap-mock-test.sh only; unset in the real run): CTS_DRIVER, CTS_RULES, CTS_MKCFG,
# CTS_CLIENT, CTS_C2, CTS_SWITCH, CTS_MK13, CTS_GR, CTS_RU, CTS_G17, CTS_STARTER, CTS_UNIT, CTS_LOCKPID, CTS_LOG, CTS_COPIES,
# CTS_RESULT, CTS_POLL_S, CTS_RETRY_S, CTS_RETRY_FOR_S, CTS_WAIT_S, CTS_SETTLE_S, CTS_NOTIFY, CTS_TEST_CORRUPT_SNAPSHOT.
set -u
exec 8>&- 9>&-
WS=/home/USER/ai-speed-testing/strata-compare; CD=$WS/work/r23/confirm-0213
DRV=${CTS_DRIVER:-$CD/gap-confirm0213.sh}; RULES=${CTS_RULES:-$CD/confirm0213_rules.py}; MKCFG=${CTS_MKCFG:-$CD/make_configs_confirm.py}
CLIENT=${CTS_CLIENT:-$CD/confirm_client.py}; C2F=${CTS_C2:-$WS/work/r23/switch-gap/c2_client.py}
SWITCH=${CTS_SWITCH:-$WS/work/r23/switch-gap/switch_rules.py}; MK13=${CTS_MK13:-$WS/work/r23/gate-0213/make_configs0213.py}
GRF=${CTS_GR:-$WS/work/r23/gate-0213/gate0213_rules.py}; RUF=${CTS_RU:-$WS/work/r23/port0211_rules.py}
G17F=${CTS_G17:-$WS/work/r22/g17_rules.py}
SELF=${CTS_STARTER:-$(readlink -f "$0")}   # the starter checks its own sha too
UNIT=${CTS_UNIT:-gate0213}; LOCKPID=${CTS_LOCKPID:-$WS/tmp/port-gap.lockpid}
LOG=${CTS_LOG:-$WS/results/r23/port-0213/confirm-starter.log}; COPIES=${CTS_COPIES:-$WS/results/r23/run-copies}
RESULT=${CTS_RESULT:-$WS/results/r23/port-0213/confirm/result.txt}
POLL=${CTS_POLL_S:-60}; RETRY_S=${CTS_RETRY_S:-900}; RETRY_FOR_S=${CTS_RETRY_FOR_S:-21600}; WAIT_S=${CTS_WAIT_S:-86400}
SETTLE=${CTS_SETTLE_S:-30}; NOTIFY=${CTS_NOTIFY:-notify-send}
mkdir -p $(dirname $LOG) $COPIES
say() { echo "$(date '+%F %T') confirm-start: $*" >> $LOG; }
alert() { say "ALERT: $1 - $2"; $NOTIFY -a "Strata gaps" -u critical "$1" "$2" 2> /dev/null || say "(notify-send failed)"; }
sha12() { sha256sum "$1" | cut -c1-12; }
named() { [ -f "$2" ] && grep -qE "(^|[ ,(:])$1 $(sha12 $2)([^0-9a-f]|$)" "$DRV.ready"; }   # named KEY FILE: the .ready names FILE's current sha under KEY
ready_ok() { [ -f "$DRV.ready" ] && bash -n "$DRV" 2> /dev/null && named sha256 $DRV && named rules $RULES && named mkcfg $MKCFG \
             && named client $CLIENT && named c2 $C2F && named switch $SWITCH && named mk13 $MK13 && named gr $GRF \
             && named ru $RUF && named g17 $G17F && named starter $SELF; }
unit_active() { systemctl --user is-active -q $UNIT 2> /dev/null; }
gap_open() { [ -s $LOCKPID ] && kill -0 "$(cat $LOCKPID)" 2> /dev/null; }

say "start (pid $$): driver $DRV; waiting for no gap being open and the unit $UNIT not active"
ready_ok || { alert "v0.2.13 decode confirmation not started" "the review file does not name the current sha256 of the driver, the rules, the config maker, the client, c2_client.py, switch_rules.py, make_configs0213.py, gate0213_rules.py, port0211_rules.py, g17_rules.py and this starter (or bash -n fails); nothing started"; exit 6; }
t0=$(date +%s); n=0
while :; do
  ! unit_active && ! gap_open && break
  if [ $(( $(date +%s) - t0 )) -ge $WAIT_S ]; then
    alert "v0.2.13 decode confirmation not started" "a gap stayed open or the unit $UNIT stayed active after $(( WAIT_S / 3600 )) h of waiting; nothing started"
    exit 1
  fi
  n=$((n + 1)); [ $((n % 30)) = 1 ] && say "waiting ($(( ($(date +%s) - t0) / 60 )) min): the unit $UNIT $(unit_active && echo active || echo 'not active'); a gap open: $(gap_open && echo yes || echo no)"
  sleep $POLL
done
say "no gap is open and $UNIT is not active - starting in $SETTLE s"
sleep $SETTLE
first=$(date +%s); try=0
while :; do
  try=$((try + 1))
  ready_ok || { alert "v0.2.13 decode confirmation not started" "the driver, the rules, the config maker, the client or a shared file changed after the review (try $try); nothing started"; exit 6; }
  snap=$COPIES/gap-confirm0213-$(date +%m%d-%H%M%S).sh; cp -p "$DRV" "$snap"
  [ "${CTS_TEST_CORRUPT_SNAPSHOT:-0}" = 1 ] && echo "# (test: the snapshot changed)" >> "$snap"
  grep -qE "sha256 $(sha12 "$snap")([^0-9a-f]|$)" "$DRV.ready" || { alert "v0.2.13 decode confirmation not started" "the driver's snapshot is not the reviewed file (try $try); nothing started"; exit 6; }
  say "try $try: running the snapshot $snap (reviewed: $(head -c 200 "$DRV.ready" | tr '\n' ' '))"
  tt=$(date +%s)
  bash "$snap" 8>&- 9>&- < /dev/null >> $LOG 2>&1; rc=$?
  if [ $rc = 9 ]; then
    alert "v0.2.13 decode confirmation not started" "another confirmation driver is running (its pid file is in tmp/); this one touched nothing - check what started it"
    exit 9
  fi
  fresh=0; [ -f $RESULT ] && [ $(stat -c %Y $RESULT) -ge $tt ] && fresh=1
  say "try $try: exit $rc ($([ $fresh = 1 ] && head -1 $RESULT | cut -c1-240 || echo 'NO result line from this try'))"
  if [ $fresh = 0 ]; then
    alert "v0.2.13 decode confirmation: no result" "the driver ended (exit $rc) without a result line - it may have crashed; check the gap's summary and tmp/port-gap.lockpid before anything else"
    exit 3
  fi
  case $rc in
    1) if head -1 $RESULT | grep -q '^not started'; then
         if [ $(( $(date +%s) - first + RETRY_S )) -gt $RETRY_FOR_S ]; then
           alert "v0.2.13 decode confirmation not started" "the PC stayed busy for $(( RETRY_FOR_S / 3600 )) h of retries (a test lock, a gap, another model server, a held queue); nothing changed"
           exit 1
         fi
         say "busy: the next try in $(( RETRY_S / 60 )) min"; sleep $RETRY_S; continue
       fi
       alert "v0.2.13 decode confirmation: not run" "the driver ended with exit 1 after the gap had opened ($(head -1 $RESULT | cut -c1-100)); no retry"
       exit 1;;
    5) alert "v0.2.13 decode confirmation not run" "engine processes were still running after 8080 stopped: nothing was measured, the daily is back; no retry"
       exit 5;;
    8) say "the priority rule (final; the driver alerted): no retry - the day-one work goes first"; exit 8;;
    *) say "done (exit $rc): no retry"; exit $rc;;
  esac
done

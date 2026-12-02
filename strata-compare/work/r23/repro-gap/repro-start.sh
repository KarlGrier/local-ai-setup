#!/bin/bash
# repro-start.sh - the starter of the repro gap, Design B (Karl 11-11: "Gap: design B, low priority, when convenient";
# work/r23/repro-gap/gap-repro1111.sh; the form of work/r23/confirm-0213/confirm-start.sh, reviewed 11-10). Started by
# Claude as a user unit (no argument):
#   systemd-run --user --unit=repro1111 --description="repro gap (Design B)" /bin/bash <this file>
# 1 refuses (exit 6, an alert) unless work/r23/repro-gap/gap-repro1111.sh.ready (Claude's review) names the current sha256
#   (first 12 hex) of the driver ("sha256 <12>"), repro_rules.py ("rules <12>"), make_configs_repro.py ("mkcfg <12>"),
#   work/r23/confirm-0213/confirm_client.py ("client <12>"), confirm0213_rules.py ("crules <12>"),
#   work/r23/switch-gap/c2_client.py ("c2 <12>"), switch_rules.py ("switch <12>"), work/r23/port0211_rules.py ("ru <12>"),
#   work/r22/g17_rules.py ("g17 <12>"), work/r23/afetch-gap/afetch_rules.py ("afr <12>") and this starter itself
#   ("starter <12>"), and bash -n passes;
# 2 waits (every 60 s, up to 24 h, then an alert) until no gap is open (tmp/port-gap.lockpid) and none of the units
#   gate0213 / confirm0213 is active; then 30 s;
# 3 runs a snapshot copy of the driver (results/r23/run-copies/, cp -p; the snapshot's own sha256 must be the reviewed one)
#   with 8>&- 9>&- and stdin from /dev/null, checking the .ready again before each try. Exit 1 with a fresh "not started"
#   result (busy: a lock, a gap, another model server, a held queue, a unit) -> again 15 min later, for up to 6 h from the
#   first try, then an alert. Exit 8 (the priority rule) is FINAL (the driver alerted). Exit 5 (engines still running after
#   8080 stopped) -> an alert, no retry. Exit 9 (another driver instance) -> an alert, no retry. A try that writes no result
#   line (a crash) -> an alert, exit 3, no retry. Any other exit is final (the driver alerts itself).
# Holds no lock; children get no fd 8 / 9. Log: results/r23/port-0213/repro-starter.log (the gap's own:
# results/r23/port-0213/repro/summary.txt). Exit: the driver's last exit, 6 not reviewed / changed, 1 gave up waiting /
# busy, 3 no result.
# Test overrides (work/r23/repro-gap/gap-mock-test.sh only; unset in the real run): RPS_DRIVER, RPS_RULES, RPS_MKCFG,
# RPS_CLIENT, RPS_CRULES, RPS_C2, RPS_SWITCH, RPS_RU, RPS_G17, RPS_AFR, RPS_STARTER, RPS_UNITS, RPS_LOCKPID, RPS_LOG,
# RPS_COPIES, RPS_RESULT, RPS_POLL_S, RPS_RETRY_S, RPS_RETRY_FOR_S, RPS_WAIT_S, RPS_SETTLE_S, RPS_NOTIFY,
# RPS_TEST_CORRUPT_SNAPSHOT.
set -u
exec 8>&- 9>&-
WS=/home/USER/ai-speed-testing/strata-compare; RDIR=$WS/work/r23/repro-gap
DRV=${RPS_DRIVER:-$RDIR/gap-repro1111.sh}; RULES=${RPS_RULES:-$RDIR/repro_rules.py}; MKCFG=${RPS_MKCFG:-$RDIR/make_configs_repro.py}
CLIENT=${RPS_CLIENT:-$WS/work/r23/confirm-0213/confirm_client.py}; CRULES=${RPS_CRULES:-$WS/work/r23/confirm-0213/confirm0213_rules.py}
C2F=${RPS_C2:-$WS/work/r23/switch-gap/c2_client.py}; SWITCH=${RPS_SWITCH:-$WS/work/r23/switch-gap/switch_rules.py}
RUF=${RPS_RU:-$WS/work/r23/port0211_rules.py}; G17F=${RPS_G17:-$WS/work/r22/g17_rules.py}
AFRF=${RPS_AFR:-$WS/work/r23/afetch-gap/afetch_rules.py}
SELF=${RPS_STARTER:-$(readlink -f "$0")}   # the starter checks its own sha too
UNITS=${RPS_UNITS:-"gate0213 confirm0213"}; LOCKPID=${RPS_LOCKPID:-$WS/tmp/port-gap.lockpid}
LOG=${RPS_LOG:-$WS/results/r23/port-0213/repro-starter.log}; COPIES=${RPS_COPIES:-$WS/results/r23/run-copies}
RESULT=${RPS_RESULT:-$WS/results/r23/port-0213/repro/result.txt}
POLL=${RPS_POLL_S:-60}; RETRY_S=${RPS_RETRY_S:-900}; RETRY_FOR_S=${RPS_RETRY_FOR_S:-21600}; WAIT_S=${RPS_WAIT_S:-86400}
SETTLE=${RPS_SETTLE_S:-30}; NOTIFY=${RPS_NOTIFY:-notify-send}
mkdir -p $(dirname $LOG) $COPIES
say() { echo "$(date '+%F %T') repro-start: $*" >> $LOG; }
alert() { say "ALERT: $1 - $2"; $NOTIFY -a "Strata gaps" -u critical "$1" "$2" 2> /dev/null || say "(notify-send failed)"; }
sha12() { sha256sum "$1" | cut -c1-12; }
named() { [ -f "$2" ] && grep -qE "(^|[ ,(:])$1 $(sha12 $2)([^0-9a-f]|$)" "$DRV.ready"; }   # named KEY FILE: the .ready names FILE's current sha under KEY
ready_ok() { [ -f "$DRV.ready" ] && bash -n "$DRV" 2> /dev/null && named sha256 $DRV && named rules $RULES && named mkcfg $MKCFG \
             && named client $CLIENT && named crules $CRULES && named c2 $C2F && named switch $SWITCH && named ru $RUF \
             && named g17 $G17F && named afr $AFRF && named starter $SELF; }
unit_active() { local u; for u in $UNITS; do systemctl --user is-active -q $u 2> /dev/null && return 0; done; return 1; }
gap_open() { [ -s $LOCKPID ] && kill -0 "$(cat $LOCKPID)" 2> /dev/null; }

say "start (pid $$): driver $DRV; waiting for no gap being open and none of the units $UNITS active"
ready_ok || { alert "repro gap not started" "the review file does not name the current sha256 of the driver, the rules, the config maker, the client, confirm0213_rules.py, c2_client.py, switch_rules.py, port0211_rules.py, g17_rules.py, afetch_rules.py and this starter (or bash -n fails); nothing started"; exit 6; }
t0=$(date +%s); n=0
while :; do
  ! unit_active && ! gap_open && break
  if [ $(( $(date +%s) - t0 )) -ge $WAIT_S ]; then
    alert "repro gap not started" "a gap stayed open or one of the units $UNITS stayed active after $(( WAIT_S / 3600 )) h of waiting; nothing started"
    exit 1
  fi
  n=$((n + 1)); [ $((n % 30)) = 1 ] && say "waiting ($(( ($(date +%s) - t0) / 60 )) min): a unit of $UNITS $(unit_active && echo active || echo 'not active'); a gap open: $(gap_open && echo yes || echo no)"
  sleep $POLL
done
say "no gap is open and none of $UNITS is active - starting in $SETTLE s"
sleep $SETTLE
first=$(date +%s); try=0
while :; do
  try=$((try + 1))
  ready_ok || { alert "repro gap not started" "the driver, the rules, the config maker, the client or a shared file changed after the review (try $try); nothing started"; exit 6; }
  snap=$COPIES/gap-repro1111-$(date +%m%d-%H%M%S).sh; cp -p "$DRV" "$snap"
  [ "${RPS_TEST_CORRUPT_SNAPSHOT:-0}" = 1 ] && echo "# (test: the snapshot changed)" >> "$snap"
  grep -qE "sha256 $(sha12 "$snap")([^0-9a-f]|$)" "$DRV.ready" || { alert "repro gap not started" "the driver's snapshot is not the reviewed file (try $try); nothing started"; exit 6; }
  say "try $try: running the snapshot $snap (reviewed: $(head -c 200 "$DRV.ready" | tr '\n' ' '))"
  tt=$(date +%s)
  bash "$snap" 8>&- 9>&- < /dev/null >> $LOG 2>&1; rc=$?
  if [ $rc = 9 ]; then
    alert "repro gap not started" "another repro driver is running (its pid file is in tmp/); this one touched nothing - check what started it"
    exit 9
  fi
  fresh=0; [ -f $RESULT ] && [ $(stat -c %Y $RESULT) -ge $tt ] && fresh=1
  say "try $try: exit $rc ($([ $fresh = 1 ] && head -1 $RESULT | cut -c1-240 || echo 'NO result line from this try'))"
  if [ $fresh = 0 ]; then
    alert "repro gap: no result" "the driver ended (exit $rc) without a result line - it may have crashed; check the gap's summary and tmp/port-gap.lockpid before anything else"
    exit 3
  fi
  case $rc in
    1) if head -1 $RESULT | grep -q '^not started'; then
         if [ $(( $(date +%s) - first + RETRY_S )) -gt $RETRY_FOR_S ]; then
           alert "repro gap not started" "the PC stayed busy for $(( RETRY_FOR_S / 3600 )) h of retries (a test lock, a gap, another model server, a held queue); nothing changed"
           exit 1
         fi
         say "busy: the next try in $(( RETRY_S / 60 )) min"; sleep $RETRY_S; continue
       fi
       alert "repro gap: not run" "the driver ended with exit 1 after the gap had opened ($(head -1 $RESULT | cut -c1-100)); no retry"
       exit 1;;
    5) alert "repro gap not run" "engine processes were still running after 8080 stopped: nothing was measured, the daily is back; no retry"
       exit 5;;
    8) say "the priority rule (final; the driver alerted): no retry - the day-one work goes first"; exit 8;;
    *) say "done (exit $rc): no retry"; exit $rc;;
  esac
done

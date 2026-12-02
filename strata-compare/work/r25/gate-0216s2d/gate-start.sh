#!/bin/bash
# gate-start.sh PART - the starter of the v0.2.16 port's gate 2D (work/r25/gate-0216s2d/gap-gate0216s2d.sh; PART d1 = 2D-1, PD =
# P2 + STRATA_KV_HOST_DMA=1; d2 = 2D-2, PK = P2 + STRATA_KV_PREFETCH=1; work/r25/gate-0216s2b/gate-start.sh, copied, then changed:
# the part, the files it names). Started by Claude as a user unit, one part at a time, d1 first:
#   systemd-run --user --unit=gate0216s2d-d1 --description="v0.2.16 gate 2D-1" /bin/bash <this file> d1
# 1 refuses (exit 6, an alert) unless work/r25/gate-0216s2d/gap-gate0216s2d-PART.ready (Claude's review) names "part PART" and
#   the current sha256 (first 12 hex) of the driver ("sha256 <12>"), gate0216s2d_rules.py ("rules <12>"), make_configs0216s2d.py
#   ("mkcfg <12>"), prompt_client.py ("client <12>"), gate 2A's make_configs0216s2a.py ("mk2a <12>"), gate 2B's
#   make_configs0216s2b.py ("mk2b <12>"), gate 2B's rules ("rules2b <12>": the window rule's source), work/r23/switch-gap/
#   switch_rules.py ("switch <12>"), work/r23/port0211_rules.py ("ru <12>"), work/r22/g17_rules.py ("g17 <12>"),
#   work/r23/sampled-qwen/sq.py ("sq <12>": the test form's builder), work/r24/gaps/r24_rules.py ("r24 <12>"),
#   work/r23/basalt_rules.py ("br <12>": envcli), results/r25/port0216/r25-port0216-s1.json ("s1 <12>"), r25-port0216-s2.json
#   ("s2 <12>"), gate 2A's results/r25/gate-0216s2a/e7ref.json ("e7ref <12>"), stage 1's results/r25/gate-0216s1/coldplan.json
#   ("s1plan <12>") and this starter itself ("starter <12>"), and bash -n passes;
# 2 waits (every 60 s, up to 24 h, then an alert) until the build units build-r25p0216s2, build-r25p0216s2t, build-r25p0216rr
#   and build-r25p0216rr-tests are inactive and no gap is open (tmp/port-gap.lockpid); then 30 s;
# 3 runs a snapshot copy of the driver (results/r25/run-copies/, cp -p; the snapshot's own sha256 must be the reviewed one)
#   with the part, 8>&- 9>&- and stdin from /dev/null, checking the .ready again before each try. Exit 1 with a fresh "not
#   started" result (busy: a lock, a gap, another model server, a build unit, a held queue, OUTSIDE THE WORKING WINDOW) ->
#   again 15 min later, for up to 6 h from the first try, then an alert (a window that closes for the day ends the retries:
#   the starter is started again on a later weekday morning). Exit 8 (the priority rule) is FINAL (the driver alerted).
#   Exit 5 (engines still running after 8080 stopped) -> an alert, no retry. Exit 9 (another driver instance, of either
#   part) -> an alert, no retry. A try that writes no result line (a crash) -> an alert, exit 3, no retry. Any other exit is
#   final (the driver alerts itself).
# Holds no lock; children get no fd 8 / 9. Log: results/r25/gate-0216s2d-PART-starter.log (the gap's own:
# results/r25/gate-0216s2d-PART/summary.txt). Exit: the driver's last exit, 2 a bad argument, 6 not reviewed / changed, 1 gave
# up waiting / busy, 3 no result.
# Test overrides (work/r25/gate-0216s2d/gap-mock-test.sh only; unset in the real run): GTS_DRIVER, GTS_READY, GTS_RULES,
# GTS_MKCFG, GTS_CLIENT, GTS_MK2A, GTS_MK2B, GTS_RULES2B, GTS_SWITCH, GTS_RU, GTS_G17, GTS_SQ, GTS_R24, GTS_BR, GTS_S1, GTS_S2,
# GTS_E7REF, GTS_S1PLAN, GTS_STARTER, GTS_BUILD_UNITS, GTS_LOCKPID, GTS_LOG, GTS_COPIES, GTS_RESULT, GTS_POLL_S, GTS_RETRY_S,
# GTS_RETRY_FOR_S, GTS_WAIT_S, GTS_SETTLE_S, GTS_NOTIFY, GTS_TEST_CORRUPT_SNAPSHOT.
set -u
exec 8>&- 9>&-
case "$#:${1:-}" in 1:d1|1:d2) ;; *) echo "usage: gate-start.sh d1|d2 (got '$*'): nothing started"; exit 2;; esac
PART=$1; GN=$([ $PART = d1 ] && echo 2D-1 || echo 2D-2)
WS=/home/USER/ai-speed-testing/strata-compare; GD=$WS/work/r25/gate-0216s2d
DRV=${GTS_DRIVER:-$GD/gap-gate0216s2d.sh}; READY=${GTS_READY:-$GD/gap-gate0216s2d-$PART.ready}
RULES=${GTS_RULES:-$GD/gate0216s2d_rules.py}; MKCFG=${GTS_MKCFG:-$GD/make_configs0216s2d.py}; CLI=${GTS_CLIENT:-$GD/prompt_client.py}
MK2AF=${GTS_MK2A:-$WS/work/r25/gate-0216s2a/make_configs0216s2a.py}; MK2BF=${GTS_MK2B:-$WS/work/r25/gate-0216s2b/make_configs0216s2b.py}
R2BF=${GTS_RULES2B:-$WS/work/r25/gate-0216s2b/gate0216s2b_rules.py}
SWITCH=${GTS_SWITCH:-$WS/work/r23/switch-gap/switch_rules.py}; RUF=${GTS_RU:-$WS/work/r23/port0211_rules.py}
G17F=${GTS_G17:-$WS/work/r22/g17_rules.py}; SQF=${GTS_SQ:-$WS/work/r23/sampled-qwen/sq.py}; R24F=${GTS_R24:-$WS/work/r24/gaps/r24_rules.py}
BRF=${GTS_BR:-$WS/work/r23/basalt_rules.py}
S1F=${GTS_S1:-$WS/results/r25/port0216/r25-port0216-s1.json}; S2F=${GTS_S2:-$WS/results/r25/port0216/r25-port0216-s2.json}
E7F=${GTS_E7REF:-$WS/results/r25/gate-0216s2a/e7ref.json}; S1PLANF=${GTS_S1PLAN:-$WS/results/r25/gate-0216s1/coldplan.json}
SELF=${GTS_STARTER:-$(readlink -f "$0")}   # the starter checks its own sha too
BUILD_UNITS=${GTS_BUILD_UNITS:-build-r25p0216s2 build-r25p0216s2t build-r25p0216rr build-r25p0216rr-tests}; LOCKPID=${GTS_LOCKPID:-$WS/tmp/port-gap.lockpid}
LOG=${GTS_LOG:-$WS/results/r25/gate-0216s2d-$PART-starter.log}; COPIES=${GTS_COPIES:-$WS/results/r25/run-copies}
RESULT=${GTS_RESULT:-$WS/results/r25/gate-0216s2d-$PART/result.txt}
POLL=${GTS_POLL_S:-60}; RETRY_S=${GTS_RETRY_S:-900}; RETRY_FOR_S=${GTS_RETRY_FOR_S:-21600}; WAIT_S=${GTS_WAIT_S:-86400}
SETTLE=${GTS_SETTLE_S:-30}; NOTIFY=${GTS_NOTIFY:-notify-send}
mkdir -p $(dirname $LOG) $COPIES
say() { echo "$(date '+%F %T') gate-start: $*" >> $LOG; }
alert() { say "ALERT: $1 - $2"; $NOTIFY -a "Strata gaps" -u critical "$1" "$2" 2> /dev/null || say "(notify-send failed)"; }
sha12() { sha256sum "$1" | cut -c1-12; }
named() { [ -f "$2" ] && grep -qE "(^|[ ,(:])$1 $(sha12 $2)([^0-9a-f]|$)" "$READY"; }   # named KEY FILE: the .ready names FILE's current sha under KEY
ready_ok() { [ -f "$READY" ] && grep -qE "(^|[ ,(:])part $PART([^0-9a-z]|$)" "$READY" && bash -n "$DRV" 2> /dev/null && named sha256 $DRV \
             && named rules $RULES && named mkcfg $MKCFG && named client $CLI && named mk2a $MK2AF && named mk2b $MK2BF \
             && named rules2b $R2BF && named switch $SWITCH && named ru $RUF && named g17 $G17F && named sq $SQF && named r24 $R24F \
             && named br $BRF && named s1 $S1F && named s2 $S2F && named e7ref $E7F && named s1plan $S1PLANF && named starter $SELF; }
build_active() { local u; for u in $BUILD_UNITS; do systemctl --user is-active -q $u 2> /dev/null && return 0; done; return 1; }
gap_open() { [ -s $LOCKPID ] && kill -0 "$(cat $LOCKPID)" 2> /dev/null; }

say "start (pid $$): part $PART (gate $GN), driver $DRV; waiting for the build units ($BUILD_UNITS) to be inactive and for no gap being open"
ready_ok || { alert "v0.2.16 gate $GN not started" "the review file $(basename $READY) does not name part $PART and the current sha256 of the driver, the rules, the config maker, the prompt client, 2A's / 2B's makers, 2B's rules, the shared rules files, the s1 / s2 configs, 2A's e7ref.json, stage 1's cold plan and this starter (or bash -n fails); nothing started"; exit 6; }
t0=$(date +%s); n=0
while :; do
  ! build_active && ! gap_open && break
  if [ $(( $(date +%s) - t0 )) -ge $WAIT_S ]; then
    alert "v0.2.16 gate $GN not started" "a build unit stayed active or a gap stayed open after $(( WAIT_S / 3600 )) h of waiting; nothing started"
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
  ready_ok || { alert "v0.2.16 gate $GN not started" "the driver, the rules, the config maker, the prompt client, a shared file, the configs, 2A's reference, stage 1's cold plan or this starter changed after the review (try $try); nothing started"; exit 6; }
  snap=$COPIES/gap-gate0216s2d-$PART-$(date +%m%d-%H%M%S).sh; cp -p "$DRV" "$snap"
  [ "${GTS_TEST_CORRUPT_SNAPSHOT:-0}" = 1 ] && echo "# (test: the snapshot changed)" >> "$snap"
  grep -qE "sha256 $(sha12 "$snap")([^0-9a-f]|$)" "$READY" || { alert "v0.2.16 gate $GN not started" "the driver's snapshot is not the reviewed file (try $try); nothing started"; exit 6; }
  say "try $try: running the snapshot $snap $PART (reviewed: $(head -c 200 "$READY" | tr '\n' ' '))"
  tt=$(date +%s)
  bash "$snap" $PART 8>&- 9>&- < /dev/null >> $LOG 2>&1; rc=$?
  if [ $rc = 9 ]; then
    alert "v0.2.16 gate $GN not started" "another gate-2D driver (either part) is running (its pid file is in tmp/); this one touched nothing - check what started it"
    exit 9
  fi
  fresh=0; [ -f $RESULT ] && [ $(stat -c %Y $RESULT) -ge $tt ] && fresh=1
  say "try $try: exit $rc ($([ $fresh = 1 ] && head -1 $RESULT | cut -c1-240 || echo 'NO result line from this try'))"
  if [ $fresh = 0 ]; then
    alert "v0.2.16 gate $GN: no result" "the driver ended (exit $rc) without a result line - it may have crashed; check the gap's summary and tmp/port-gap.lockpid before anything else"
    exit 3
  fi
  case $rc in
    1) if head -1 $RESULT | grep -q '^not started'; then
         if [ $(( $(date +%s) - first + RETRY_S )) -gt $RETRY_FOR_S ]; then
           alert "v0.2.16 gate $GN not started" "the PC stayed busy (or outside the working window) for $(( RETRY_FOR_S / 3600 )) h of retries; nothing changed"
           exit 1
         fi
         say "busy: the next try in $(( RETRY_S / 60 )) min"; sleep $RETRY_S; continue
       fi
       alert "v0.2.16 gate $GN: not run" "the driver ended with exit 1 after the gap had opened ($(head -1 $RESULT | cut -c1-100)); no retry"
       exit 1;;
    5) alert "v0.2.16 gate $GN not run" "engine processes were still running after 8080 stopped: nothing was measured, the daily is back; no retry"
       exit 5;;
    8) say "the priority rule (final; the driver alerted): no retry - the day-one work goes first"; exit 8;;
    *) say "done (exit $rc): no retry"; exit $rc;;
  esac
done

#!/bin/bash
# gate-start.sh - r26 (written 2026-11-23 evening by work/r26/gate-p3cu/scratch/make_gatep3cu.py from gate 2D-v17's reviewed
# starter work/r26/gate-0217s2d/gate-start.sh, every change counted there): the starter of THE CATCH-UP STEP 1 GATE ON P3
# (work/r26/gate-p3cu/gap-gatep3cu.sh PART). Started by Claude as a user unit:
#   ONE PART:  systemd-run --user --unit=gatep3cu-PART --description="catch-up gate CU-PART" /bin/bash <this file> PART
#   THE NIGHT CHAIN (Karl's 11-23 night window): systemd-run --user --unit=gatep3cu-chain --description="catch-up gate chain"
#              /bin/bash <this file> c1 --chain-until 06:30
#     = PART, then each next part (c1 -> c2 -> ... -> c9) once the part before ended done (its driver's exit 0: its verdict
#     written - the driver itself refuses a part whose previous verdict is missing). THE CHAIN STOPS (no alert; a line in the
#     part's starter log, exit 0) at the first busy refusal that says "outside the working window" (the next part does not fit
#     before the window's end: its whole worst case is checked by the driver), when a busy part's next try would be past HH:MM,
#     or when HH:MM passes while a part waits for a build unit / an open gap; any other end of a part stops it as one part's
#     starter would (the driver alerts itself). HH:MM = the next such time after the start (tonight 06:30 Tue 11-24): nothing of
#     this chain starts after it, so it never rolls into a weekday window. Busy retries every 5 min in a chain (15 in one part).
# 0 PART must be c1..c9, optionally followed by --chain-until HH:MM (else exit 2, nothing started);
# 1 refuses (exit 6, an alert) unless work/r26/gate-p3cu/gap-gatep3cu.ready (Claude's review; ONE file for every part) says
#   "part PART" for the part about to run and names the current sha256 (first 12 hex) of the driver ("sha256 <12>"),
#   gatep3cu_rules.py ("rules <12>"), make_configsp3cu.py ("mkcfg <12>"), prompt_client.py ("client <12>"),
#   work/r26/gate-0217id/make_configs0217id.py ("mkid <12>"), work/r25/gate-0216s2b/make_configs0216s2b.py ("mk2b <12>"),
#   work/r25/gate-0216s2b/gate0216s2b_rules.py ("rules2b <12>"), work/r25/gate-0216s2d/gate0216s2d_rules.py ("rules2d <12>"),
#   work/r23/switch-gap/switch_rules.py ("switch <12>"), work/r23/port0211_rules.py ("ru <12>"), work/r22/g17_rules.py ("g17
#   <12>"), work/r23/sampled-qwen/sq.py ("sq <12>"), work/r24/gaps/r24_rules.py ("r24 <12>"), work/r23/basalt_rules.py ("br
#   <12>"), work/r23/confirm-0213/confirm0213_rules.py ("cr <12>"), work/r23/confirm-0213/confirm_client.py ("dclient <12>"),
#   results/r25/port0216/r25-port0216-s2.json ("s2a <12>"), results/r26/port0217/r26-port0217-s2.json ("s2 <12>"),
#   results/r26/port0217/r26-port0217-p3.json ("p3 <12>"), work/r26/gate-0217p3f/make_configs0217p3f.py ("mkp3f <12>"),
#   work/r26/p3/make_p3.py ("mkp3 <12>"), results/r25/gate-0216s1/coldplan.json ("s1plan <12>") and this starter itself
#   ("starter <12>"), and bash -n passes - checked again before every part and every try;
# 2 waits (every 60 s, up to 24 h - in a chain only until HH:MM -, then an alert) until the build units are inactive and no gap
#   is open (tmp/port-gap.lockpid); then 30 s;
# 3 runs a snapshot copy of the driver (results/r26/run-copies/, cp -p; the snapshot's own sha256 must be the reviewed one) with
#   the part, 8>&- 9>&- and stdin from /dev/null. Exit 1 with a fresh "not started" result (busy: a lock, a gap, another model
#   server, a build unit, a held queue, OUTSIDE THE WORKING WINDOW) -> again 15 min later (a chain: 5 min, and see above), for
#   up to 6 h from the first try, then an alert. Exit 8 (the priority rule) is FINAL (the driver alerted). Exit 5 (engines
#   still running after 8080 stopped) -> an alert, no retry. Exit 9 (another driver instance) -> an alert, no retry. A try
#   that writes no result line (a crash) -> an alert, exit 3, no retry. Any other exit is final (the driver alerts itself;
#   exit 6 includes "the part before has no verdict yet").
# Holds no lock; children get no fd 8 / 9. Log: results/r26/gate-p3cu-PART-starter.log (the gap's own:
# results/r26/gate-p3cu-PART/summary.txt). Exit: the driver's last exit (0 also for a chain that ended at the window / HH:MM),
# 2 a bad argument, 6 not reviewed / changed, 1 gave up waiting / busy, 3 no result.
# Test overrides (work/r26/gate-p3cu/gap-mock-test.sh only; unset in the real run): GTS_DRIVER, GTS_READY, GTS_RULES,
# GTS_MKCFG, GTS_CLIENT, GTS_STARTER, GTS_BUILD_UNITS, GTS_LOCKPID, GTS_LOG, GTS_COPIES, GTS_RESULT (%PART% = the part),
# GTS_POLL_S, GTS_RETRY_S, GTS_RETRY_FOR_S, GTS_WAIT_S, GTS_SETTLE_S, GTS_NOTIFY, GTS_TEST_CORRUPT_SNAPSHOT, GTS_NOW_END (an
# epoch for HH:MM).
set -u
exec 8>&- 9>&-
case "$#:${1:-}:${2:-}:${3:-}" in 1:c[1-9]::|3:c[1-9]:--chain-until:[0-2][0-9]:[0-5][0-9]) ;; *) echo "usage: gate-start.sh c1..c9 [--chain-until HH:MM] (got '$*'): nothing started"; exit 2;; esac
PART=$1; UNTIL=""; END=""
if [ $# = 3 ]; then   # (the chain: no try of it starts after HH:MM - the next such time after now)
  UNTIL=$3; END=$(date -d "today $UNTIL" +%s) || exit 2
  [ $END -gt $(date +%s) ] || END=$(date -d "tomorrow $UNTIL" +%s)
  [ -n "${GTS_NOW_END:-}" ] && END=$GTS_NOW_END
fi
WS=/home/USER/ai-speed-testing/strata-compare; GD=$WS/work/r26/gate-p3cu
DRV=${GTS_DRIVER:-$GD/gap-gatep3cu.sh}; READY=${GTS_READY:-$GD/gap-gatep3cu.ready}
RULES=${GTS_RULES:-$GD/gatep3cu_rules.py}; MKCFG=${GTS_MKCFG:-$GD/make_configsp3cu.py}; CLI=${GTS_CLIENT:-$GD/prompt_client.py}
MKIDF=${GTS_MKID:-$WS/work/r26/gate-0217id/make_configs0217id.py}; MK2BF=${GTS_MK2B:-$WS/work/r25/gate-0216s2b/make_configs0216s2b.py}
R2BF=${GTS_RULES2B:-$WS/work/r25/gate-0216s2b/gate0216s2b_rules.py}; R2DF=${GTS_RULES2D:-$WS/work/r25/gate-0216s2d/gate0216s2d_rules.py}
CRF=${GTS_CR:-$WS/work/r23/confirm-0213/confirm0213_rules.py}; DCLIF=${GTS_DCLIENT:-$WS/work/r23/confirm-0213/confirm_client.py}
SWITCH=${GTS_SWITCH:-$WS/work/r23/switch-gap/switch_rules.py}; RUF=${GTS_RU:-$WS/work/r23/port0211_rules.py}
G17F=${GTS_G17:-$WS/work/r22/g17_rules.py}; SQF=${GTS_SQ:-$WS/work/r23/sampled-qwen/sq.py}; R24F=${GTS_R24:-$WS/work/r24/gaps/r24_rules.py}
BRF=${GTS_BR:-$WS/work/r23/basalt_rules.py}
S2AF=${GTS_S2A:-$WS/results/r25/port0216/r25-port0216-s2.json}; S2F=${GTS_S2:-$WS/results/r26/port0217/r26-port0217-s2.json}
P3F=${GTS_P3:-$WS/results/r26/port0217/r26-port0217-p3.json}; S1PLANF=${GTS_S1PLAN:-$WS/results/r25/gate-0216s1/coldplan.json}
MKP3FF=${GTS_MKP3F:-$WS/work/r26/gate-0217p3f/make_configs0217p3f.py}; MKP3P=${GTS_MKP3:-$WS/work/r26/p3/make_p3.py}
SRCLF=${GTS_SRCLIENT:-$GD/sr_client.py}   # (v6's follow-up client: named in v6's .ready only)
SELF=${GTS_STARTER:-$(readlink -f "$0")}   # the starter checks its own sha too
BUILD_UNITS=${GTS_BUILD_UNITS:-build-r26p0217 build-r26p0217t build-v0217stock build-vision0217 build-r25p0216s2 build-r25p0216s2t build-r25p0216rr build-r25p0216rr-tests}; LOCKPID=${GTS_LOCKPID:-$WS/tmp/port-gap.lockpid}
COPIES=${GTS_COPIES:-$WS/results/r26/run-copies}
part_vars() {   # GN, LOG, RESULT of the current $PART
  GN=CU-$PART
  LOG=${GTS_LOG:-$WS/results/r26/gate-p3cu-$PART-starter.log}; LOG=${LOG//%PART%/$PART}
  RESULT=${GTS_RESULT:-$WS/results/r26/gate-p3cu-$PART/result.txt}; RESULT=${RESULT//%PART%/$PART}
  mkdir -p $(dirname $LOG) $COPIES
}
POLL=${GTS_POLL_S:-60}; RETRY_S=${GTS_RETRY_S:-$([ -n "$END" ] && echo 300 || echo 900)}; RETRY_FOR_S=${GTS_RETRY_FOR_S:-21600}; WAIT_S=${GTS_WAIT_S:-86400}
SETTLE=${GTS_SETTLE_S:-30}; NOTIFY=${GTS_NOTIFY:-notify-send}
part_vars
say() { echo "$(date '+%F %T') gate-start: $*" >> $LOG; }
alert() { say "ALERT: $1 - $2"; $NOTIFY -a "Strata gaps" -u critical "$1" "$2" 2> /dev/null || say "(notify-send failed)"; }
sha12() { sha256sum "$1" | cut -c1-12; }
named() { [ -f "$2" ] && grep -qE "(^|[ ,(:])$1 $(sha12 $2)([^0-9a-f]|$)" "$READY"; }   # named KEY FILE: the .ready names FILE's current sha under KEY
ready_ok() { [ -f "$READY" ] && grep -qE "(^|[ ,(:])part $PART([^0-9a-z]|$)" "$READY" && bash -n "$DRV" 2> /dev/null && named sha256 $DRV \
             && named rules $RULES && named mkcfg $MKCFG && named client $CLI && named mkid $MKIDF && named mk2b $MK2BF \
             && named rules2b $R2BF && named rules2d $R2DF && named switch $SWITCH && named ru $RUF && named g17 $G17F && named sq $SQF \
             && named r24 $R24F && named br $BRF && named cr $CRF && named dclient $DCLIF && named s2a $S2AF && named s2 $S2F \
             && named p3 $P3F && named mkp3f $MKP3FF && named mkp3 $MKP3P && named s1plan $S1PLANF && named starter $SELF; }
build_active() { local u; for u in $BUILD_UNITS; do systemctl --user is-active -q $u 2> /dev/null && return 0; done; return 1; }
gap_open() { [ -s $LOCKPID ] && kill -0 "$(cat $LOCKPID)" 2> /dev/null; }

run_one() {   # run_one: the current $PART through 2D's starter flow; returns 0 when its driver ended done (exit 0); every other end exits
  say "start (pid $$): part $PART (gate $GN), driver $DRV$([ -n "$END" ] && echo "; chain mode until $UNTIL ($(date -d @$END '+%a %H:%M'))"); waiting for the build units ($BUILD_UNITS) to be inactive and for no gap being open"
  ready_ok || { alert "catch-up gate $GN not started" "the review file $(basename $READY) does not name part $PART and the current sha256 of the driver, the rules, the config maker, the prompt client, the identity gate's / 2B's / p3f's makers, make_p3.py, 2B's / 2D's rules, the shared rules files, the decode client and its plan rules, 2A's / r26's P2 and P3's configs, stage 1's cold plan and this starter (or bash -n fails); nothing started"; exit 6; }
  local t0 n first try snap tt rc fresh
  t0=$(date +%s); n=0
  while :; do
    ! build_active && ! gap_open && break
    if [ -n "$END" ] && [ $(date +%s) -ge $END ]; then
      say "the chain ends: $UNTIL passed while $PART waited for a build unit or an open gap; nothing started"; exit 0
    fi
    if [ $(( $(date +%s) - t0 )) -ge $WAIT_S ]; then
      alert "catch-up gate $GN not started" "a build unit stayed active or a gap stayed open after $(( WAIT_S / 3600 )) h of waiting; nothing started"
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
    if [ -n "$END" ] && [ $(date +%s) -ge $END ]; then say "the chain ends: $UNTIL has passed before $PART's try $try; nothing started"; exit 0; fi
    ready_ok || { alert "catch-up gate $GN not started" "the driver, the rules, the config maker, the prompt client, a shared file, the configs, stage 1's cold plan or this starter changed after the review (try $try); nothing started"; exit 6; }
    snap=$COPIES/gap-gatep3cu-$PART-$(date +%m%d-%H%M%S).sh; cp -p "$DRV" "$snap"
    [ "${GTS_TEST_CORRUPT_SNAPSHOT:-0}" = 1 ] && echo "# (test: the snapshot changed)" >> "$snap"
    grep -qE "sha256 $(sha12 "$snap")([^0-9a-f]|$)" "$READY" || { alert "catch-up gate $GN not started" "the driver's snapshot is not the reviewed file (try $try); nothing started"; exit 6; }
    say "try $try: running the snapshot $snap $PART (reviewed: $(head -c 200 "$READY" | tr '\n' ' '))"
    tt=$(date +%s)
    bash "$snap" $PART 8>&- 9>&- < /dev/null >> $LOG 2>&1; rc=$?
    if [ $rc = 9 ]; then
      alert "catch-up gate $GN not started" "another catch-up gate driver (any part) is running (its pid file is in tmp/); this one touched nothing - check what started it"
      exit 9
    fi
    fresh=0; [ -f $RESULT ] && [ $(stat -c %Y $RESULT) -ge $tt ] && fresh=1
    say "try $try: exit $rc ($([ $fresh = 1 ] && head -1 $RESULT | cut -c1-240 || echo 'NO result line from this try'))"
    if [ $fresh = 0 ]; then
      alert "catch-up gate $GN: no result" "the driver ended (exit $rc) without a result line - it may have crashed; check the gap's summary and tmp/port-gap.lockpid before anything else"
      exit 3
    fi
    case $rc in
      0) say "done (exit 0)"; return 0;;
      1) if head -1 $RESULT | grep -q '^not started'; then
           if [ -n "$END" ] && head -1 $RESULT | grep -q 'outside the working window'; then
             say "the chain ends: $PART does not fit the window now ($(head -1 $RESULT | cut -c1-160)); nothing changed"; exit 0
           fi
           if [ -n "$END" ] && [ $(( $(date +%s) + RETRY_S )) -ge $END ]; then
             say "the chain ends: $PART was busy and its next try would be past $UNTIL; nothing changed"; exit 0
           fi
           if [ $(( $(date +%s) - first + RETRY_S )) -gt $RETRY_FOR_S ]; then
             alert "catch-up gate $GN not started" "the PC stayed busy (or outside the working window) for $(( RETRY_FOR_S / 3600 )) h of retries; nothing changed"
             exit 1
           fi
           say "busy: the next try in $(( RETRY_S / 60 )) min"; sleep $RETRY_S; continue
         fi
         alert "catch-up gate $GN: not run" "the driver ended with exit 1 after the gap had opened ($(head -1 $RESULT | cut -c1-100)); no retry"
         exit 1;;
      5) alert "catch-up gate $GN not run" "engine processes were still running after 8080 stopped: nothing was measured, the daily is back; no retry"
         exit 5;;
      8) say "the priority rule (final; the driver alerted): no retry - the day-one work goes first"; exit 8;;
      *) say "done (exit $rc): no retry$([ -n "$END" ] && echo '; the chain stops here')"; exit $rc;;
    esac
  done
}

while :; do
  part_vars
  run_one   # (returns only when the part's driver ended done, exit 0)
  [ -n "$END" ] || exit 0
  if [ ${PART#c} -ge 9 ]; then say "the chain is complete: c9 done"; exit 0; fi
  PART=c$(( ${PART#c} + 1 ))
  part_vars
  say "(chain) next: $PART"
done

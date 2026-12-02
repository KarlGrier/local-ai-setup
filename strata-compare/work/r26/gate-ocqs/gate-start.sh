#!/bin/bash
# (2026-11-30, ocq) the OCQ speed gate's starter: the final speed comparison's, renamed by work/r26/gate-ocqs/scratch/make_gateocqs.py.
# gate-start.sh - the starter of the final speed comparison P3 v the daily (work/r26/gate-ocqs/gap-gateocqs.sh; gate 2B's
# work/r25/gate-0216s2b/gate-start.sh, copied by work/r26/gate-ocqs/scratch/make_gateocqs.py, then changed: the files it names, the
# build units, the part). Started by Claude as a user unit, with the part as its one argument (none = the whole gate):
#   systemd-run --user --unit=gateocqs-a --description="OCQ speed gate part A" /bin/bash <this file> --part-a
#   systemd-run --user --unit=gateocqs-b --description="OCQ speed gate part B" /bin/bash <this file> --part-b
#   (the whole gate: --unit=gateocqs, no argument). Any other argument: nothing runs (exit 2).
# 1 refuses (exit 6, an alert) unless work/r26/gate-ocqs/gap-gateocqs.sh.ready (Claude's review) names the current
#   sha256 (first 12 hex) of the driver ("sha256 <12>"), gateocqs_rules.py ("rules <12>"), make_configsocqs.py ("mkcfg
#   <12>"), prompt_client.py ("client <12>"), work/r24/gaps/r24_rules.py ("r24 <12>"), work/r23/confirm-0213/confirm0213_rules.py
#   ("cr <12>"), confirm_client.py ("dclient <12>"), work/r23/switch-gap/switch_rules.py ("switch <12>"),
#   work/r23/port0211_rules.py ("ru <12>"), work/r22/g17_rules.py ("g17 <12>"), work/r23/sampled-qwen/sq.py ("sq <12>": the
#   test form's builder), results/r25/port0216/r25-port0216-s2.json ("s2a <12>"), results/r26/port0217/r26-port0217-s2.json
#   ("s2 <12>"), results/r26/port0217/r26-port0217-p3.json ("p3 <12>"), work/r26/p3/make_p3.py ("mkp3 <12>"),
#   work/r26/gate-0217id/make_configs0217id.py ("mkid <12>"), stage 1's stored results/r25/gate-0216s1/coldplan.json ("s1plan
#   <12>") and this starter itself ("starter <12>"), and bash -n passes;
# 2 waits (every 60 s, up to 24 h, then an alert) until the build units (BUILD_UNITS: the 2C-serve gate on P3's list) are
#   inactive and no gap is open (tmp/port-gap.lockpid); then 30 s;
# 3 runs a snapshot copy of the driver (results/r26/run-copies/, cp -p; the snapshot's own sha256 must be the reviewed one) with
#   the part's argument
#   with 8>&- 9>&- and stdin from /dev/null, checking the .ready again before each try. Exit 1 with a fresh "not started"
#   result (busy: a lock, a gap, another model server, a build unit, a held queue, OUTSIDE THE WORKING WINDOW) -> again 15
#   min later, for up to 6 h from the first try, then an alert (a window that closes for the day ends the retries: the
#   starter is started again on a later weekday morning). Exit 8 (the priority rule) is FINAL (the driver alerted). Exit 5
#   (engines still running after 8080 stopped) -> an alert, no retry. Exit 9 (another driver instance) -> an alert, no
#   retry. A try that writes no result line (a crash) -> an alert, exit 3, no retry. Any other exit is final (the driver
#   alerts itself).
# Holds no lock; children get no fd 8 / 9. Log: results/r26/gate-ocqs[-a|-b]-starter.log (the gap's own:
# results/r26/gate-ocqs[-a|-b]/summary.txt). Exit: the driver's last exit, 6 not reviewed / changed, 1 gave up waiting / busy,
# 3 no result.
# Test overrides (work/r26/gate-ocqs/gap-mock-test.sh only; unset in the real run): GTS_DRIVER, GTS_RULES, GTS_MKCFG,
# GTS_CLIENT, GTS_R24, GTS_CR, GTS_DCLIENT, GTS_SWITCH, GTS_RU, GTS_G17, GTS_SQ, GTS_S2A, GTS_S2, GTS_P3, GTS_MKP3, GTS_MKID,
# GTS_S1PLAN, GTS_STARTER,
# GTS_BUILD_UNITS, GTS_LOCKPID, GTS_LOG, GTS_COPIES, GTS_RESULT, GTS_POLL_S, GTS_RETRY_S, GTS_RETRY_FOR_S, GTS_WAIT_S,
# GTS_SETTLE_S, GTS_NOTIFY, GTS_TEST_CORRUPT_SNAPSHOT.
set -u
exec 8>&- 9>&-
case "${1:-}" in ""|--part-a|--part-b) ;; *) echo "usage: gate-start.sh [--part-a | --part-b] (got '$*'): nothing run"; exit 2;; esac
PARG=${1:-}; SUF=""; [ "$PARG" = --part-a ] && SUF=-a; [ "$PARG" = --part-b ] && SUF=-b
PNAME=""; [ "$SUF" = -a ] && PNAME=" part A"; [ "$SUF" = -b ] && PNAME=" part B"
WS=/home/USER/ai-speed-testing/strata-compare; GD=$WS/work/r26/gate-ocqs
DRV=${GTS_DRIVER:-$GD/gap-gateocqs.sh}; RULES=${GTS_RULES:-$GD/gateocqs_rules.py}; MKCFG=${GTS_MKCFG:-$GD/make_configsocqs.py}
CLI=${GTS_CLIENT:-$GD/prompt_client.py}; R24F=${GTS_R24:-$WS/work/r24/gaps/r24_rules.py}
CRF=${GTS_CR:-$WS/work/r23/confirm-0213/confirm0213_rules.py}; DCLIF=${GTS_DCLIENT:-$WS/work/r23/confirm-0213/confirm_client.py}
SWITCH=${GTS_SWITCH:-$WS/work/r23/switch-gap/switch_rules.py}; RUF=${GTS_RU:-$WS/work/r23/port0211_rules.py}
G17F=${GTS_G17:-$WS/work/r22/g17_rules.py}; SQF=${GTS_SQ:-$WS/work/r23/sampled-qwen/sq.py}
S2AF=${GTS_S2A:-$WS/results/r25/port0216/r25-port0216-s2.json}; S2F=${GTS_S2:-$WS/results/r26/port0217/r26-port0217-s2.json}
P3F=${GTS_P3:-$WS/results/r26/port0217/r26-port0217-p3.json}; MKP3F=${GTS_MKP3:-$WS/work/r26/p3/make_p3.py}
MKIDF=${GTS_MKID:-$WS/work/r26/gate-0217id/make_configs0217id.py}
S1PLANF=${GTS_S1PLAN:-$WS/results/r25/gate-0216s1/coldplan.json}
SELF=${GTS_STARTER:-$(readlink -f "$0")}   # the starter checks its own sha too
BUILD_UNITS=${GTS_BUILD_UNITS:-build-r26p0217ocq build-r26p0217 build-r26p0217t build-v0217stock build-vision0217 build-r25p0216s2 build-r25p0216s2t build-r25p0216rr build-r25p0216rr-tests shape-prep0216 build-vision0216 sh0217-prep1 sh0217-b-flash_next sh0217-b-q4_mid sh0217-b-q4_big sh0217-b-q4_deep sh0217-b-q4_mid-4l sh0217-b-q4_big-4l sh0217-b-q4_deep-4l sh0217-s-q4_mid sh0217-s-q4_big sh0217-s-q4_deep sh0217-prep2}; LOCKPID=${GTS_LOCKPID:-$WS/tmp/port-gap.lockpid}
LOG=${GTS_LOG:-$WS/results/r26/gate-ocqs$SUF-starter.log}; COPIES=${GTS_COPIES:-$WS/results/r26/run-copies}
RESULT=${GTS_RESULT:-$WS/results/r26/gate-ocqs$SUF/result.txt}
POLL=${GTS_POLL_S:-60}; RETRY_S=${GTS_RETRY_S:-900}; RETRY_FOR_S=${GTS_RETRY_FOR_S:-21600}; WAIT_S=${GTS_WAIT_S:-86400}
SETTLE=${GTS_SETTLE_S:-30}; NOTIFY=${GTS_NOTIFY:-notify-send}
mkdir -p $(dirname $LOG) $COPIES
say() { echo "$(date '+%F %T') gate-start: $*" >> $LOG; }
alert() { say "ALERT: $1 - $2"; $NOTIFY -a "Strata gaps" -u critical "$1" "$2" 2> /dev/null || say "(notify-send failed)"; }
sha12() { sha256sum "$1" | cut -c1-12; }
named() { [ -f "$2" ] && grep -qE "(^|[ ,(:])$1 $(sha12 $2)([^0-9a-f]|$)" "$DRV.ready"; }   # named KEY FILE: the .ready names FILE's current sha under KEY
ready_ok() { [ -f "$DRV.ready" ] && bash -n "$DRV" 2> /dev/null && named sha256 $DRV && named rules $RULES && named mkcfg $MKCFG \
             && named client $CLI && named r24 $R24F && named cr $CRF && named dclient $DCLIF && named switch $SWITCH && named ru $RUF \
             && named g17 $G17F && named sq $SQF && named s2a $S2AF && named s2 $S2F && named p3 $P3F && named mkp3 $MKP3F \
             && named mkid $MKIDF && named s1plan $S1PLANF && named starter $SELF; }
build_active() { local u; for u in $BUILD_UNITS; do systemctl --user is-active -q $u 2> /dev/null && return 0; done; return 1; }
gap_open() { [ -s $LOCKPID ] && kill -0 "$(cat $LOCKPID)" 2> /dev/null; }

say "start (pid $$): driver $DRV ${PARG:-(the whole gate)}; waiting for the build units ($BUILD_UNITS) to be inactive and for no gap being open"
ready_ok || { alert "OCQ speed gate$PNAME not started" "the review file does not name the current sha256 of the driver, the rules, the config maker, the prompt client, r24_rules.py, confirm0213_rules.py, confirm_client.py, switch_rules.py, port0211_rules.py, g17_rules.py, sq.py, 2A's P2 / P2 / P3, make_p3.py, make_configs0217id.py, stage 1's cold plan and this starter (or bash -n fails); nothing started"; exit 6; }
t0=$(date +%s); n=0
while :; do
  ! build_active && ! gap_open && break
  if [ $(( $(date +%s) - t0 )) -ge $WAIT_S ]; then
    alert "OCQ speed gate$PNAME not started" "a build unit stayed active or a gap stayed open after $(( WAIT_S / 3600 )) h of waiting; nothing started"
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
  ready_ok || { alert "OCQ speed gate$PNAME not started" "the driver, the rules, the config maker, the prompt client, a shared rules file, the configs (2A's P2, P2, P3) or their makers, stage 1's cold plan or this starter changed after the review (try $try); nothing started"; exit 6; }
  snap=$COPIES/gap-gateocqs$SUF-$(date +%m%d-%H%M%S).sh; cp -p "$DRV" "$snap"
  [ "${GTS_TEST_CORRUPT_SNAPSHOT:-0}" = 1 ] && echo "# (test: the snapshot changed)" >> "$snap"
  grep -qE "sha256 $(sha12 "$snap")([^0-9a-f]|$)" "$DRV.ready" || { alert "OCQ speed gate$PNAME not started" "the driver's snapshot is not the reviewed file (try $try); nothing started"; exit 6; }
  say "try $try: running the snapshot $snap (reviewed: $(head -c 200 "$DRV.ready" | tr '\n' ' '))"
  tt=$(date +%s)
  bash "$snap" $PARG 8>&- 9>&- < /dev/null >> $LOG 2>&1; rc=$?
  if [ $rc = 9 ]; then
    alert "OCQ speed gate$PNAME not started" "another P3 speed-gate driver is running (its pid file is in tmp/); this one touched nothing - check what started it"
    exit 9
  fi
  fresh=0; [ -f $RESULT ] && [ $(stat -c %Y $RESULT) -ge $tt ] && fresh=1
  say "try $try: exit $rc ($([ $fresh = 1 ] && head -1 $RESULT | cut -c1-240 || echo 'NO result line from this try'))"
  if [ $fresh = 0 ]; then
    alert "OCQ speed gate$PNAME: no result" "the driver ended (exit $rc) without a result line - it may have crashed; check the gap's summary and tmp/port-gap.lockpid before anything else"
    exit 3
  fi
  case $rc in
    1) if head -1 $RESULT | grep -q '^not started'; then
         if [ $(( $(date +%s) - first + RETRY_S )) -gt $RETRY_FOR_S ]; then
           alert "OCQ speed gate$PNAME not started" "the PC stayed busy (or outside the working window) for $(( RETRY_FOR_S / 3600 )) h of retries; nothing changed"
           exit 1
         fi
         say "busy: the next try in $(( RETRY_S / 60 )) min"; sleep $RETRY_S; continue
       fi
       alert "OCQ speed gate$PNAME: not run" "the driver ended with exit 1 after the gap had opened ($(head -1 $RESULT | cut -c1-100)); no retry"
       exit 1;;
    5) alert "OCQ speed gate$PNAME not run" "engine processes were still running after 8080 stopped: nothing was measured, the daily is back; no retry"
       exit 5;;
    8) say "the priority rule (final; the driver alerted): no retry - the day-one work goes first"; exit 8;;
    *) say "done (exit $rc): no retry"; exit $rc;;
  esac
done

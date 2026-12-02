#!/bin/bash
# gate-start.sh - r26 (P3T, 2026-11-23: work/r26/gate-0217p3c/gate-start.sh (bc140fa652f6) with the names only, by
# work/r26/gate-0217p3t/scratch/make_gate0217p3t.py - the same .ready keys; the unit gate0217p3t). p3c's text:
# gate-start.sh - r26 (written 2026-11-23 by work/r26/gate-0217p3t/scratch/make_gate0217p3t.py from the live, reviewed
# work/r26/gate-0217s2c/gate-start.sh (292bb3a7d5f7), every change counted there: the names, + P3 ("p3 <12>") and make_p3.py ("mkp3
# <12>") in the .ready. The 2C history: written 2026-11-20 by work/r26/gate-0217s2c/scratch/make_gate0217s2c.py from the reviewed
# work/r25/gate-0216s2c/gate-start.sh, every change counted there: the names, the build units, mkid for mk2b, s2a for s1).
# The r25 text, renamed: the starter of the v0.2.17 port's gate 2C-serve (work/r26/gate-0217p3t/gap-gate0217p3t.sh;
# work/r25/gate-0216s2b/gate-start.sh, copied, then changed: the files it names, the build units). Started by Claude as a user
# unit (no argument):
#   systemd-run --user --unit=gate0217p3t --description="v0.2.17 P3 tool-call gate" /bin/bash <this file>
# 1 refuses (exit 6, an alert) unless work/r26/gate-0217p3t/gap-gate0217p3t.sh.ready (Claude's review) names the current
#   sha256 (first 12 hex) of the driver ("sha256 <12>"), gate0217p3t_rules.py ("rules <12>"), make_configs0217p3t.py ("mkcfg
#   <12>"), serve_client.py ("sclient <12>"), pic_client.py ("pclient <12>"), work/r22/toolrecovery/toolrecovery_live.py
#   ("tclient <12>"), work/r23/confirm-0213/confirm0213_rules.py ("cr <12>"), confirm_client.py ("dclient <12>"),
#   work/r23/switch-gap/switch_rules.py ("switch <12>"), work/r23/port0211_rules.py ("ru <12>"), work/r22/g17_rules.py ("g17
#   <12>"), work/r23/sampled-qwen/sq.py ("sq <12>": the test form's builder), work/r26/gate-0217id/make_configs0217id.py
#   ("mkid <12>": P2's recipe check), work/r22/pic_budget.py ("pb <12>"), results/r25/port0216/r25-port0216-s2.json ("s2a <12>": 2A's P2,
#   the recipe's source), results/r26/port0217/r26-port0217-s2.json ("s2 <12>"), results/r26/port0217/r26-port0217-p3.json ("p3
#   <12>": P3, Karl 11-21), work/r26/p3/make_p3.py ("mkp3 <12>": P3's recipe) and this starter itself ("starter <12>"), and
#   bash -n passes;
# 2 waits (every 60 s, up to 24 h, then an alert) until the build units build-r26p0217, build-r26p0217t, build-v0217stock,
#   build-vision0217, build-r25p0216s2, build-r25p0216s2t, build-r25p0216rr, build-r25p0216rr-tests, shape-prep0216 and
#   build-vision0216 are inactive and no gap is open (tmp/port-gap.lockpid); then 30 s;
# 3 runs a snapshot copy of the driver (results/r26/run-copies/, cp -p; the snapshot's own sha256 must be the reviewed one)
#   with 8>&- 9>&- and stdin from /dev/null, checking the .ready again before each try. Exit 1 with a fresh "not started"
#   result (busy: a lock, a gap, another model server, a build unit, a held queue, OUTSIDE THE WORKING WINDOW) -> again 15
#   min later, for up to 6 h from the first try, then an alert (a window that closes for the day ends the retries: the
#   starter is started again on a later weekday morning). Exit 8 (the priority rule) is FINAL (the driver alerted). Exit 5
#   (engines still running after 8080 stopped) -> an alert, no retry. Exit 9 (another driver instance) -> an alert, no
#   retry. A try that writes no result line (a crash) -> an alert, exit 3, no retry. Any other exit is final (the driver
#   alerts itself).
# Holds no lock; children get no fd 8 / 9. Log: results/r26/gate-0217p3t-starter.log (the gap's own:
# results/r26/gate-0217p3t/summary.txt). Exit: the driver's last exit, 6 not reviewed / changed, 1 gave up waiting / busy,
# 3 no result.
# Test overrides (work/r26/gate-0217p3t/gap-mock-test.sh only; unset in the real run): GTS_DRIVER, GTS_RULES, GTS_MKCFG,
# GTS_SCLIENT, GTS_PCLIENT, GTS_TCLIENT, GTS_CR, GTS_DCLIENT, GTS_SWITCH, GTS_RU, GTS_G17, GTS_SQ, GTS_MKID, GTS_PB, GTS_S2A,
# GTS_S2, GTS_P3, GTS_MKP3, GTS_STARTER, GTS_BUILD_UNITS, GTS_LOCKPID, GTS_LOG, GTS_COPIES, GTS_RESULT, GTS_POLL_S, GTS_RETRY_S, GTS_RETRY_FOR_S,
# GTS_WAIT_S, GTS_SETTLE_S, GTS_NOTIFY, GTS_TEST_CORRUPT_SNAPSHOT.
set -u
exec 8>&- 9>&-
WS=/home/USER/ai-speed-testing/strata-compare; GD=$WS/work/r26/gate-0217p3t
DRV=${GTS_DRIVER:-$GD/gap-gate0217p3t.sh}; RULES=${GTS_RULES:-$GD/gate0217p3t_rules.py}; MKCFG=${GTS_MKCFG:-$GD/make_configs0217p3t.py}
SCLI=${GTS_SCLIENT:-$GD/serve_client.py}; PCLI=${GTS_PCLIENT:-$GD/pic_client.py}; TCLI=${GTS_TCLIENT:-$WS/work/r22/toolrecovery/toolrecovery_live.py}
MKID=${GTS_MKID:-$WS/work/r26/gate-0217id/make_configs0217id.py}; PBF=${GTS_PB:-$WS/work/r22/pic_budget.py}
CRF=${GTS_CR:-$WS/work/r23/confirm-0213/confirm0213_rules.py}; DCLIF=${GTS_DCLIENT:-$WS/work/r23/confirm-0213/confirm_client.py}
SWITCH=${GTS_SWITCH:-$WS/work/r23/switch-gap/switch_rules.py}; RUF=${GTS_RU:-$WS/work/r23/port0211_rules.py}
G17F=${GTS_G17:-$WS/work/r22/g17_rules.py}; SQF=${GTS_SQ:-$WS/work/r23/sampled-qwen/sq.py}
S2AF=${GTS_S2A:-$WS/results/r25/port0216/r25-port0216-s2.json}; S2F=${GTS_S2:-$WS/results/r26/port0217/r26-port0217-s2.json}
P3F=${GTS_P3:-$WS/results/r26/port0217/r26-port0217-p3.json}; MKP3F=${GTS_MKP3:-$WS/work/r26/p3/make_p3.py}
SELF=${GTS_STARTER:-$(readlink -f "$0")}   # the starter checks its own sha too
BUILD_UNITS=${GTS_BUILD_UNITS:-build-r26p0217 build-r26p0217t build-v0217stock build-vision0217 build-r25p0216s2 build-r25p0216s2t build-r25p0216rr build-r25p0216rr-tests shape-prep0216 build-vision0216 gate0217p3c}; LOCKPID=${GTS_LOCKPID:-$WS/tmp/port-gap.lockpid}
LOG=${GTS_LOG:-$WS/results/r26/gate-0217p3t-starter.log}; COPIES=${GTS_COPIES:-$WS/results/r26/run-copies}
RESULT=${GTS_RESULT:-$WS/results/r26/gate-0217p3t/result.txt}
POLL=${GTS_POLL_S:-60}; RETRY_S=${GTS_RETRY_S:-900}; RETRY_FOR_S=${GTS_RETRY_FOR_S:-21600}; WAIT_S=${GTS_WAIT_S:-86400}
SETTLE=${GTS_SETTLE_S:-30}; NOTIFY=${GTS_NOTIFY:-notify-send}
mkdir -p $(dirname $LOG) $COPIES
say() { echo "$(date '+%F %T') gate-start: $*" >> $LOG; }
alert() { say "ALERT: $1 - $2"; $NOTIFY -a "Strata gaps" -u critical "$1" "$2" 2> /dev/null || say "(notify-send failed)"; }
sha12() { sha256sum "$1" | cut -c1-12; }
named() { [ -f "$2" ] && grep -qE "(^|[ ,(:])$1 $(sha12 $2)([^0-9a-f]|$)" "$DRV.ready"; }   # named KEY FILE: the .ready names FILE's current sha under KEY
ready_ok() { [ -f "$DRV.ready" ] && bash -n "$DRV" 2> /dev/null && named sha256 $DRV && named rules $RULES && named mkcfg $MKCFG \
             && named sclient $SCLI && named pclient $PCLI && named tclient $TCLI && named cr $CRF && named dclient $DCLIF && named switch $SWITCH \
             && named ru $RUF && named g17 $G17F && named sq $SQF && named mkid $MKID && named pb $PBF && named s2a $S2AF && named s2 $S2F && named p3 $P3F && named mkp3 $MKP3F \
             && named starter $SELF; }
build_active() { local u; for u in $BUILD_UNITS; do systemctl --user is-active -q $u 2> /dev/null && return 0; done; return 1; }
gap_open() { [ -s $LOCKPID ] && kill -0 "$(cat $LOCKPID)" 2> /dev/null; }

say "start (pid $$): driver $DRV; waiting for the build units ($BUILD_UNITS) to be inactive and for no gap being open"
ready_ok || { alert "v0.2.17 P3 tool-call gate not started" "the review file does not name the current sha256 of the driver, the rules, the config maker, the three clients, confirm0213_rules.py, confirm_client.py, switch_rules.py, port0211_rules.py, g17_rules.py, sq.py, the identity gate's config maker, pic_budget.py, 2A's / r26's P2 configs, P3, make_p3.py and this starter (or bash -n fails); nothing started"; exit 6; }
t0=$(date +%s); n=0
while :; do
  ! build_active && ! gap_open && break
  if [ $(( $(date +%s) - t0 )) -ge $WAIT_S ]; then
    alert "v0.2.17 P3 tool-call gate not started" "a build unit stayed active or a gap stayed open after $(( WAIT_S / 3600 )) h of waiting; nothing started"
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
  ready_ok || { alert "v0.2.17 P3 tool-call gate not started" "the driver, the rules, the config maker, a client, a shared rules file, 2A's / r26's P2 configs, P3, make_p3.py or this starter changed after the review (try $try); nothing started"; exit 6; }
  snap=$COPIES/gap-gate0217p3t-$(date +%m%d-%H%M%S).sh; cp -p "$DRV" "$snap"
  [ "${GTS_TEST_CORRUPT_SNAPSHOT:-0}" = 1 ] && echo "# (test: the snapshot changed)" >> "$snap"
  grep -qE "sha256 $(sha12 "$snap")([^0-9a-f]|$)" "$DRV.ready" || { alert "v0.2.17 P3 tool-call gate not started" "the driver's snapshot is not the reviewed file (try $try); nothing started"; exit 6; }
  say "try $try: running the snapshot $snap (reviewed: $(head -c 200 "$DRV.ready" | tr '\n' ' '))"
  tt=$(date +%s)
  bash "$snap" 8>&- 9>&- < /dev/null >> $LOG 2>&1; rc=$?
  if [ $rc = 9 ]; then
    alert "v0.2.17 P3 tool-call gate not started" "another gate-2C-serve driver is running (its pid file is in tmp/); this one touched nothing - check what started it"
    exit 9
  fi
  fresh=0; [ -f $RESULT ] && [ $(stat -c %Y $RESULT) -ge $tt ] && fresh=1
  say "try $try: exit $rc ($([ $fresh = 1 ] && head -1 $RESULT | cut -c1-240 || echo 'NO result line from this try'))"
  if [ $fresh = 0 ]; then
    alert "v0.2.17 P3 tool-call gate: no result" "the driver ended (exit $rc) without a result line - it may have crashed; check the gap's summary and tmp/port-gap.lockpid before anything else"
    exit 3
  fi
  case $rc in
    1) if head -1 $RESULT | grep -q '^not started'; then
         if [ $(( $(date +%s) - first + RETRY_S )) -gt $RETRY_FOR_S ]; then
           alert "v0.2.17 P3 tool-call gate not started" "the PC stayed busy (or outside the working window) for $(( RETRY_FOR_S / 3600 )) h of retries; nothing changed"
           exit 1
         fi
         say "busy: the next try in $(( RETRY_S / 60 )) min"; sleep $RETRY_S; continue
       fi
       alert "v0.2.17 P3 tool-call gate: not run" "the driver ended with exit 1 after the gap had opened ($(head -1 $RESULT | cut -c1-100)); no retry"
       exit 1;;
    5) alert "v0.2.17 P3 tool-call gate not run" "engine processes were still running after 8080 stopped: nothing was measured, the daily is back; no retry"
       exit 5;;
    8) say "the priority rule (final; the driver alerted): no retry - the day-one work goes first"; exit 8;;
    *) say "done (exit $rc): no retry"; exit $rc;;
  esac
done

#!/bin/bash
# gate-start.sh - r26 (written 2026-11-20 at the desk; the identity gate's / 2D-v17's reviewed starter, its logic kept): the starter of
# THE LONG-TEXT NLL GATE, one part a unit (work/r26/gate-nll/gap-gatenll.sh PART). Started by Claude as a user unit, with the part:
#   systemd-run --user --unit=gatenll-PART --description="the NLL gate PART" /bin/bash <this file> PART
# 0 PART must be cal, cand or mt (else exit 2, nothing started; mt added 11-23, the only change: gate-start.sh.before-kl);
# 1 refuses (exit 6, an alert) unless work/r26/gate-nll/gap-gatenll-PART.ready (Claude's review) says "part PART" and names the
#   current sha256 (first 12 hex) of the driver ("sha256 <12>"), gatenll_rules.py ("rules <12>"), make_corpus.py ("corpus <12>"),
#   the corpus's SHA256SUMS ("sums <12>"), gate 2B's rules ("rules2b <12>": its window_ok), afetch_rules.py ("afr <12>": the
#   priority rule), configs/r21n1.json ("ref <12>"), configs/P028x.json ("daily <12>"), results/r26/port0217/r26-port0217-s2.json
#   ("s2 <12>") and this starter ("starter <12>"), and bash -n passes;
# 2 waits (every 60 s, up to 24 h, then an alert) until the build units are inactive and no gap is open; then 30 s;
# 3 runs a snapshot copy of the driver (results/r26/run-copies/, cp -p; the snapshot's sha256 must be the reviewed one) with the
#   part, 8>&- 9>&- and stdin from /dev/null, checking the .ready again before each try. Exit 1 with a fresh "not started" result
#   (busy, OUTSIDE THE WORKING WINDOW) -> again 15 min later, for up to 6 h from the first try, then an alert (so never start it
#   late in a day). Exit 8 (the priority rule) is FINAL. Exit 5 -> an alert, no retry. Exit 9 (another driver) -> an alert, no
#   retry. A try with no result line (a crash) -> an alert, exit 3. Any other exit is final (the driver alerts itself).
# Holds no lock; children get no fd 8 / 9. Log: results/r26/gate-nll-PART-starter.log.
# Test overrides (work/r26/gate-nll/gap-mock-test.sh only; unset in the real run): GTS_DRIVER, GTS_READY, GTS_RULES, GTS_MKC,
# GTS_SUMS, GTS_RULES2B, GTS_AFR, GTS_REF, GTS_DAILY, GTS_S2, GTS_STARTER, GTS_BUILD_UNITS, GTS_LOCKPID, GTS_LOG, GTS_COPIES,
# GTS_RESULT, GTS_POLL_S, GTS_RETRY_S, GTS_RETRY_FOR_S, GTS_WAIT_S, GTS_SETTLE_S, GTS_NOTIFY, GTS_TEST_CORRUPT_SNAPSHOT.
set -u
exec 8>&- 9>&-
case "$#:${1:-}" in 1:cal|1:cand|1:mt) ;; *) echo "usage: gate-start.sh cal|cand|mt (got '$*'): nothing started"; exit 2;; esac
PART=$1; GN="NLL gate $PART"
WS=/home/USER/ai-speed-testing/strata-compare; GD=$WS/work/r26/gate-nll
DRV=${GTS_DRIVER:-$GD/gap-gatenll.sh}; READY=${GTS_READY:-$GD/gap-gatenll-$PART.ready}
RULES=${GTS_RULES:-$GD/gatenll_rules.py}; MKC=${GTS_MKC:-$GD/make_corpus.py}; SUMS=${GTS_SUMS:-$GD/corpus/SHA256SUMS}
R2BF=${GTS_RULES2B:-$WS/work/r25/gate-0216s2b/gate0216s2b_rules.py}; AFRF=${GTS_AFR:-$WS/work/r23/afetch-gap/afetch_rules.py}
REFF=${GTS_REF:-$WS/configs/r21n1.json}; DAILYF=${GTS_DAILY:-$WS/configs/P028x.json}; S2F=${GTS_S2:-$WS/results/r26/port0217/r26-port0217-s2.json}
SELF=${GTS_STARTER:-$(readlink -f "$0")}   # the starter checks its own sha too
BUILD_UNITS=${GTS_BUILD_UNITS:-build-r26p0217 build-r26p0217t build-v0217stock}; LOCKPID=${GTS_LOCKPID:-$WS/tmp/port-gap.lockpid}
LOG=${GTS_LOG:-$WS/results/r26/gate-nll-$PART-starter.log}; COPIES=${GTS_COPIES:-$WS/results/r26/run-copies}
RESULT=${GTS_RESULT:-$WS/results/r26/gate-nll-$PART/result.txt}
POLL=${GTS_POLL_S:-60}; RETRY_S=${GTS_RETRY_S:-900}; RETRY_FOR_S=${GTS_RETRY_FOR_S:-21600}; WAIT_S=${GTS_WAIT_S:-86400}
SETTLE=${GTS_SETTLE_S:-30}; NOTIFY=${GTS_NOTIFY:-notify-send}
mkdir -p $(dirname $LOG) $COPIES
say() { echo "$(date '+%F %T') gate-start: $*" >> $LOG; }
alert() { say "ALERT: $1 - $2"; $NOTIFY -a "Strata gaps" -u critical "$1" "$2" 2> /dev/null || say "(notify-send failed)"; }
sha12() { sha256sum "$1" | cut -c1-12; }
named() { [ -f "$2" ] && grep -qE "(^|[ ,(:])$1 $(sha12 $2)([^0-9a-f]|$)" "$READY"; }   # named KEY FILE: the .ready names FILE's current sha under KEY
ready_ok() { [ -f "$READY" ] && grep -qE "(^|[ ,(:])part $PART([^0-9a-z]|$)" "$READY" && bash -n "$DRV" 2> /dev/null && named sha256 $DRV \
             && named rules $RULES && named corpus $MKC && named sums $SUMS && named rules2b $R2BF && named afr $AFRF \
             && named ref $REFF && named daily $DAILYF && named s2 $S2F && named starter $SELF; }
build_active() { local u; for u in $BUILD_UNITS; do systemctl --user is-active -q $u 2> /dev/null && return 0; done; return 1; }
gap_open() { [ -s $LOCKPID ] && kill -0 "$(cat $LOCKPID)" 2> /dev/null; }

say "start (pid $$): part $PART, driver $DRV; waiting for the build units ($BUILD_UNITS) to be inactive and for no gap being open"
ready_ok || { alert "$GN not started" "the review file $(basename $READY) does not name part $PART and the current sha256 of the driver, the rules, the corpus builder, the corpus sums, 2B's rules, the priority rules, the three source configs and this starter (or bash -n fails); nothing started"; exit 6; }
t0=$(date +%s); n=0
while :; do
  ! build_active && ! gap_open && break
  if [ $(( $(date +%s) - t0 )) -ge $WAIT_S ]; then
    alert "$GN not started" "a build unit stayed active or a gap stayed open after $(( WAIT_S / 3600 )) h of waiting; nothing started"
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
  ready_ok || { alert "$GN not started" "the driver, the rules, the corpus, a shared file, a source config or this starter changed after the review (try $try); nothing started"; exit 6; }
  snap=$COPIES/gap-gatenll-$PART-$(date +%m%d-%H%M%S).sh; cp -p "$DRV" "$snap"
  [ "${GTS_TEST_CORRUPT_SNAPSHOT:-0}" = 1 ] && echo "# (test: the snapshot changed)" >> "$snap"
  grep -qE "sha256 $(sha12 "$snap")([^0-9a-f]|$)" "$READY" || { alert "$GN not started" "the driver's snapshot is not the reviewed file (try $try); nothing started"; exit 6; }
  say "try $try: running the snapshot $snap $PART (reviewed: $(head -c 200 "$READY" | tr '\n' ' '))"
  tt=$(date +%s)
  bash "$snap" $PART 8>&- 9>&- < /dev/null >> $LOG 2>&1; rc=$?
  if [ $rc = 9 ]; then
    alert "$GN not started" "another NLL-gate driver (either part) is running (its pid file is in tmp/); this one touched nothing - check what started it"
    exit 9
  fi
  fresh=0; [ -f $RESULT ] && [ $(stat -c %Y $RESULT) -ge $tt ] && fresh=1
  say "try $try: exit $rc ($([ $fresh = 1 ] && head -1 $RESULT | cut -c1-240 || echo 'NO result line from this try'))"
  if [ $fresh = 0 ]; then
    alert "$GN: no result" "the driver ended (exit $rc) without a result line - it may have crashed; check the gap's summary and tmp/port-gap.lockpid before anything else"
    exit 3
  fi
  case $rc in
    1) if head -1 $RESULT | grep -q '^not started'; then
         if [ $(( $(date +%s) - first + RETRY_S )) -gt $RETRY_FOR_S ]; then
           alert "$GN not started" "the PC stayed busy (or outside the working window) for $(( RETRY_FOR_S / 3600 )) h of retries; nothing changed"
           exit 1
         fi
         say "busy: the next try in $(( RETRY_S / 60 )) min"; sleep $RETRY_S; continue
       fi
       alert "$GN: not run" "the driver ended with exit 1 after the gap had opened ($(head -1 $RESULT | cut -c1-100)); no retry"
       exit 1;;
    5) alert "$GN not run" "engine processes were still running after 8080 stopped: nothing was measured, the daily is back; no retry"
       exit 5;;
    8) say "the priority rule (final; the driver alerted): no retry - the day-one work goes first"; exit 8;;
    *) say "done (exit $rc): no retry"; exit $rc;;
  esac
done

#!/bin/bash
# gate-start.sh - the starter of THE P3 SOAK (work/r26/gate-p3soak/gap-soak.sh), r26 2026-11-23 evening: the P3 speed gate's
# starter (work/r26/gate-0217p3f/gate-start.sh 27946b39e283), its loop kept as it is, changed: the files it names (below), no
# part argument, and A LATEST START (the coordinator 11-23: the soak must end by 06:30; the starter refuses after 00:45 -
# GTS_LATEST, default "2026-11-24 00:45"; a try is never started after it, and a busy retry that would start after it ends
# the starter: exit 1, an alert). Started by Claude / the coordinator as a user unit, no argument:
#   systemd-run --user --unit=gate-p3soak --description="v0.2.17 P3 soak" /bin/bash <this file>
# 1 refuses (exit 6, an alert) unless work/r26/gate-p3soak/gap-soak.sh.ready names the current sha256 (first 12 hex) of the
#   driver ("sha256 <12>"), soak_rules.py ("rules <12>"), make_configs_soak.py ("mkcfg <12>"), soak_client.py ("soak <12>"),
#   work/r24/gaps/corpus_client.py ("corpus <12>"), work/r23/confirm-0213/confirm_client.py ("dclient <12>"),
#   work/r23/confirm-0213/confirm0213_rules.py ("cr <12>"), work/r24/gaps/r24_rules.py ("r24 <12>"),
#   work/r26/gate-0217p3f/prompt_client.py ("client <12>"), work/r22/toolrecovery/toolrecovery_live.py ("tools <12>"),
#   work/r26/gate-0217p3c/pic_client.py ("pic <12>"), configs/P028x.json.p3-1123 ("p3 <12>") and this starter ("starter <12>"),
#   and bash -n passes;
# 2 waits (every 60 s) until the build units are inactive and no gap is open; then 30 s;
# 3 runs a snapshot copy of the driver; exit 1 with a fresh "not started" (busy, outside the window) -> again 15 min later
#   while that is before the latest start; 8 final; 5 / 9 / no result line: an alert, no retry. Log:
#   results/r26/gate-p3soak-starter.log.
# Test overrides (gap-mock-test.sh only): GTS_DRIVER, GTS_RULES, GTS_MKCFG, GTS_SOAK, GTS_CORPUS, GTS_DCLIENT, GTS_CR, GTS_R24,
# GTS_CLIENT, GTS_TOOLS, GTS_PIC, GTS_P3, GTS_STARTER, GTS_BUILD_UNITS, GTS_LOCKPID, GTS_LOG, GTS_COPIES, GTS_RESULT, GTS_POLL_S,
# GTS_RETRY_S, GTS_RETRY_FOR_S, GTS_WAIT_S, GTS_SETTLE_S, GTS_NOTIFY, GTS_TEST_CORRUPT_SNAPSHOT, GTS_LATEST, GTS_NOW.
set -u
exec 8>&- 9>&-
case "$#" in 0) ;; *) echo "usage: gate-start.sh (no argument; got '$*'): nothing run"; exit 2;; esac
PARG=""; SUF=""; PNAME=""
WS=/home/USER/ai-speed-testing/strata-compare; GD=$WS/work/r26/gate-p3soak
DRV=${GTS_DRIVER:-$GD/gap-soak.sh}; RULES=${GTS_RULES:-$GD/soak_rules.py}; MKCFG=${GTS_MKCFG:-$GD/make_configs_soak.py}
SOAKF=${GTS_SOAK:-$GD/soak_client.py}; CORPUSF=${GTS_CORPUS:-$WS/work/r24/gaps/corpus_client.py}
DCLIF=${GTS_DCLIENT:-$WS/work/r23/confirm-0213/confirm_client.py}; CRF=${GTS_CR:-$WS/work/r23/confirm-0213/confirm0213_rules.py}
R24F=${GTS_R24:-$WS/work/r24/gaps/r24_rules.py}; CLI=${GTS_CLIENT:-$WS/work/r26/gate-0217p3f/prompt_client.py}
TOOLSF=${GTS_TOOLS:-$WS/work/r22/toolrecovery/toolrecovery_live.py}; PICF=${GTS_PIC:-$WS/work/r26/gate-0217p3c/pic_client.py}
P3F=${GTS_P3:-$WS/configs/P028x.json.p3-1123}
SELF=${GTS_STARTER:-$(readlink -f "$0")}   # the starter checks its own sha too
BUILD_UNITS=${GTS_BUILD_UNITS:-build-r26p0217 build-r26p0217t build-v0217stock build-vision0217 sh0217-prep1 sh0217-b-flash_next sh0217-b-q4_mid sh0217-b-q4_big sh0217-b-q4_deep sh0217-b-q4_mid-4l sh0217-b-q4_big-4l sh0217-b-q4_deep-4l sh0217-s-q4_mid sh0217-s-q4_big sh0217-s-q4_deep sh0217-prep2}; LOCKPID=${GTS_LOCKPID:-$WS/tmp/port-gap.lockpid}
LOG=${GTS_LOG:-$WS/results/r26/gate-p3soak-starter.log}; COPIES=${GTS_COPIES:-$WS/results/r26/run-copies}
RESULT=${GTS_RESULT:-$WS/results/r26/gate-p3soak/result.txt}
POLL=${GTS_POLL_S:-60}; RETRY_S=${GTS_RETRY_S:-900}; RETRY_FOR_S=${GTS_RETRY_FOR_S:-21600}; WAIT_S=${GTS_WAIT_S:-86400}
SETTLE=${GTS_SETTLE_S:-30}; NOTIFY=${GTS_NOTIFY:-notify-send}
LATEST=$(date -d "${GTS_LATEST:-2026-11-24 00:45}" +%s)
nowts() { if [ -n "${GTS_NOW:-}" ]; then date -d "$GTS_NOW" +%s; else date +%s; fi; }
mkdir -p $(dirname $LOG) $COPIES
say() { echo "$(date '+%F %T') gate-start: $*" >> $LOG; }
alert() { say "ALERT: $1 - $2"; $NOTIFY -a "Strata gaps" -u critical "$1" "$2" 2> /dev/null || say "(notify-send failed)"; }
sha12() { sha256sum "$1" | cut -c1-12; }
named() { [ -f "$2" ] && grep -qE "(^|[ ,(:])$1 $(sha12 $2)([^0-9a-f]|$)" "$DRV.ready"; }   # named KEY FILE: the .ready names FILE's current sha under KEY
ready_ok() { [ -f "$DRV.ready" ] && bash -n "$DRV" 2> /dev/null && named sha256 $DRV && named rules $RULES && named mkcfg $MKCFG \
             && named soak $SOAKF && named corpus $CORPUSF && named dclient $DCLIF && named cr $CRF && named r24 $R24F && named client $CLI \
             && named tools $TOOLSF && named pic $PICF && named p3 $P3F && named starter $SELF; }
late() { [ $(nowts) -gt $LATEST ]; }   # (past the latest start: the soak could not end by 06:30)
build_active() { local u; for u in $BUILD_UNITS; do systemctl --user is-active -q $u 2> /dev/null && return 0; done; return 1; }
gap_open() { [ -s $LOCKPID ] && kill -0 "$(cat $LOCKPID)" 2> /dev/null; }

say "start (pid $$): driver $DRV ${PARG:-(the whole gate)}; waiting for the build units ($BUILD_UNITS) to be inactive and for no gap being open"
ready_ok || { alert "v0.2.17 P3 soak not started" "the review file does not name the current sha256 of the driver, the rules, the config maker, the soak client, the corpus replayer and its clients, the plans' makers, P3 or this starter (or bash -n fails); nothing started"; exit 6; }
late && { alert "v0.2.17 P3 soak not started" "past the latest start $(date -d @$LATEST '+%F %H:%M') (it could not end by 06:30); nothing started"; exit 1; }
t0=$(date +%s); n=0
while :; do
  ! build_active && ! gap_open && break
  if [ $(( $(date +%s) - t0 )) -ge $WAIT_S ]; then
    alert "v0.2.17 P3 soak$PNAME not started" "a build unit stayed active or a gap stayed open after $(( WAIT_S / 3600 )) h of waiting; nothing started"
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
  late && { alert "v0.2.17 P3 soak not started" "past the latest start $(date -d @$LATEST '+%F %H:%M') (try $try; it could not end by 06:30); nothing started"; exit 1; }
  ready_ok || { alert "v0.2.17 P3 soak not started" "a reviewed file changed after the review (try $try); nothing started"; exit 6; }
  snap=$COPIES/gap-soak-$(date +%m%d-%H%M%S).sh; cp -p "$DRV" "$snap"
  [ "${GTS_TEST_CORRUPT_SNAPSHOT:-0}" = 1 ] && echo "# (test: the snapshot changed)" >> "$snap"
  grep -qE "sha256 $(sha12 "$snap")([^0-9a-f]|$)" "$DRV.ready" || { alert "v0.2.17 P3 soak$PNAME not started" "the driver's snapshot is not the reviewed file (try $try); nothing started"; exit 6; }
  say "try $try: running the snapshot $snap (reviewed: $(head -c 200 "$DRV.ready" | tr '\n' ' '))"
  tt=$(date +%s)
  bash "$snap" $PARG 8>&- 9>&- < /dev/null >> $LOG 2>&1; rc=$?
  if [ $rc = 9 ]; then
    alert "v0.2.17 P3 soak$PNAME not started" "another P3 soak driver is running (its pid file is in tmp/); this one touched nothing - check what started it"
    exit 9
  fi
  fresh=0; [ -f $RESULT ] && [ $(stat -c %Y $RESULT) -ge $tt ] && fresh=1
  say "try $try: exit $rc ($([ $fresh = 1 ] && head -1 $RESULT | cut -c1-240 || echo 'NO result line from this try'))"
  if [ $fresh = 0 ]; then
    alert "v0.2.17 P3 soak$PNAME: no result" "the driver ended (exit $rc) without a result line - it may have crashed; check the gap's summary and tmp/port-gap.lockpid before anything else"
    exit 3
  fi
  case $rc in
    1) if head -1 $RESULT | grep -q '^not started'; then
         if [ $(( $(date +%s) - first + RETRY_S )) -gt $RETRY_FOR_S ]; then
           alert "v0.2.17 P3 soak$PNAME not started" "the PC stayed busy (or outside the working window) for $(( RETRY_FOR_S / 3600 )) h of retries; nothing changed"
           exit 1
         fi
         [ $(( $(nowts) + RETRY_S )) -gt $LATEST ] && { alert "v0.2.17 P3 soak not started" "busy ($(head -1 $RESULT | cut -c1-80)) and the next try would be past the latest start $(date -d @$LATEST '+%H:%M'); nothing changed"; exit 1; }
         say "busy: the next try in $(( RETRY_S / 60 )) min"; sleep $RETRY_S; continue
       fi
       alert "v0.2.17 P3 soak$PNAME: not run" "the driver ended with exit 1 after the gap had opened ($(head -1 $RESULT | cut -c1-100)); no retry"
       exit 1;;
    5) alert "v0.2.17 P3 soak$PNAME not run" "engine processes were still running after 8080 stopped: nothing was measured, the daily is back; no retry"
       exit 5;;
    8) say "the priority rule (final; the driver alerted): no retry - the day-one work goes first"; exit 8;;
    *) say "done (exit $rc): no retry"; exit $rc;;
  esac
done

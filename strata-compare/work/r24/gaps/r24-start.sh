#!/bin/bash
# r24-start.sh GAP - the starter of one r24 gap (work/r24/gaps/gap-r24.sh with arms/GAP.json; the form of
# work/r23/repro-gap/repro-start.sh, reviewed 11-11). Started by Claude as a user unit, one gap at a time:
#   systemd-run --user --unit=r24-GAP --description="r24 gap GAP" /bin/bash <this file> GAP
# 1 refuses (exit 6, an alert) unless work/r24/gaps/ready/GAP.ready (Claude's review) names the current sha256 (first 12
#   hex) of r24_rules.py ("rules <12>") and then of every file `r24_rules.py readykeys arms/GAP.json` lists for this gap
#   (the driver "sha256", fw_harness.py "fw", the arm file "arm", this starter "starter", afetch_rules.py "afr", and as the
#   gap needs them the client "client", confirm0213_rules.py "crules", c2_client.py "c2", basalt_fix_rules.py "fr",
#   basalt_rules.py "br", sq.py "sq", sq_client.py "sqc", sq_stat.py "sqs", the sampled test's spec "spec"), and bash -n
#   passes on the driver;
# 2 waits (every 60 s, up to 24 h, then an alert) until no gap is open (tmp/port-gap.lockpid), none of the arm file's build
#   units nor post-p5-chain / gate0213 / confirm0213 / repro1111 / prafetch-gap is active, and no other r24-* gap unit is
#   active; then 30 s;
# 3 runs a SNAPSHOT copy of the driver and of the arm file (results/r24/run-copies/, cp -p; each snapshot's sha256 must be
#   the reviewed one) with 8>&- 9>&- and stdin from /dev/null, checking the .ready again before each try. Exit 1 with a fresh
#   "not started" result (busy) -> again 15 min later, for up to 6 h from the first try, then an alert. Exit 8 (the priority
#   rule) is FINAL. Exit 5 (engines left after 8080 stopped) -> an alert, no retry. Exit 9 (another driver) -> an alert, no
#   retry. A try that writes no result line (a crash) -> an alert, exit 3. Any other exit is final (the driver alerts).
# 4 (Karl 11-13, working hours) before EACH try: work/r24/schedule/workwin.py may-start WORST (WORST = `r24_rules.py worst
#   arms/GAP.json` = the deadline + the overrun); exit 2 = outside the window -> no try, exit 1 ("outside the working window:
#   <reason>", logged, no alert): a busy retry goes on only while may-start still passes (the driver checks it again right
#   before port_gap4.sh begin).
# Holds no lock; children get no fd 8 / 9. Log: results/r24/gaps/GAP-starter.log (the gap's own: results/r24/gaps/GAP/
# summary.txt). Exit: the driver's last exit, 6 not reviewed / changed, 1 gave up waiting / busy, 3 no result, 2 no such gap.
# Test overrides (work/r24/gaps/gap-mock-test.sh only; unset in the real run): R24S_DRIVER, R24S_ARM, R24S_READY, R24S_KEYS
# (a file of "key path" lines instead of readykeys), R24S_RULES, R24S_UNITS, R24S_LOCKPID, R24S_LOG, R24S_COPIES, R24S_RESULT,
# R24S_POLL_S, R24S_RETRY_S, R24S_RETRY_FOR_S, R24S_WAIT_S, R24S_SETTLE_S, R24S_NOTIFY, R24S_TEST_CORRUPT_SNAPSHOT, R24S_WORST
# (workwin.py's own WORKWIN_NOW / WORKWIN_STATE set the clock and the state file).
set -u
exec 8>&- 9>&-
WS=/home/USER/ai-speed-testing/strata-compare; GD=$WS/work/r24/gaps
GAP=${1:-}
[[ $GAP =~ ^[A-Z][A-Za-z0-9]{1,9}$ ]] || { echo "usage: r24-start.sh GAP (e.g. A1): got '${GAP}'"; exit 2; }
DRV=${R24S_DRIVER:-$GD/gap-r24.sh}; ARM=${R24S_ARM:-$GD/arms/$GAP.json}; READY=${R24S_READY:-$GD/ready/$GAP.ready}
RULES=${R24S_RULES:-$GD/r24_rules.py}; P=$WS/.venv/bin/python
[ -f "$ARM" ] || { echo "no arm file $ARM"; exit 2; }
SELF=${R24S_STARTER:-$(readlink -f "$0")}
LOCKPID=${R24S_LOCKPID:-$WS/tmp/port-gap.lockpid}
LOG=${R24S_LOG:-$WS/results/r24/gaps/$GAP-starter.log}; COPIES=${R24S_COPIES:-$WS/results/r24/run-copies}
RESULT=${R24S_RESULT:-$WS/results/r24/gaps/$GAP/result.txt}
POLL=${R24S_POLL_S:-60}; RETRY_S=${R24S_RETRY_S:-900}; RETRY_FOR_S=${R24S_RETRY_FOR_S:-21600}; WAIT_S=${R24S_WAIT_S:-86400}
SETTLE=${R24S_SETTLE_S:-30}; NOTIFY=${R24S_NOTIFY:-notify-send}
WORKWIN=$WS/work/r24/schedule/workwin.py
# (the verify pass LOW: workwin.py's / the driver's test overrides never reach a real run - kept only under the mock's R24S_DRIVER)
[ -z "${R24S_DRIVER:-}" ] && unset WORKWIN_NOW WORKWIN_STATE GAP_DEADLINE_MIN
mkdir -p $(dirname $LOG) $COPIES
say() { echo "$(date '+%F %T') r24-start $GAP: $*" >> $LOG; }
alert() { say "ALERT: $1 - $2"; $NOTIFY -a "Strata gaps" -u critical "$1" "$2" 2> /dev/null || say "(notify-send failed)"; }
sha12() { sha256sum "$1" | cut -c1-12; }
named() { [ -f "$2" ] && grep -qE "(^|[ ,(:])$1 $(sha12 $2)([^0-9a-f]|$)" "$READY"; }   # named KEY FILE: the .ready names FILE's sha under KEY
keys() { if [ -n "${R24S_KEYS:-}" ]; then cat "$R24S_KEYS"; else $P -I -B $RULES readykeys $ARM 8>&- 9>&- < /dev/null 2> /dev/null; fi; }
ready_ok() {   # the rules file first (it lists the other keys), then every key it lists, then the driver's syntax
  local k f n=0
  [ -f "$READY" ] && named rules $RULES || return 1
  while read -r k f; do
    [ -n "$k" ] || continue
    [ "$k" = starter ] && f=$SELF
    [ "$k" = sha256 ] && f=$DRV
    [ "$k" = arm ] && f=$ARM
    named $k $f || { say "the review file does not name the current sha256 of $k ($f)"; return 1; }
    n=$((n + 1))
  done < <(keys)
  [ $n -ge 5 ] && bash -n "$DRV" 2> /dev/null
}
UNITS=${R24S_UNITS:-"$($P -I -B $RULES armcheck $ARM 2> /dev/null | sed -n 's/^UNITS //p' | sed 's/^-$//') post-p5-chain gate0213 confirm0213 repro1111 prafetch-gap"}
unit_active() {
  local u
  for u in $UNITS; do systemctl --user is-active -q $u 2> /dev/null && { echo $u; return 0; }; done
  [ -n "${R24S_UNITS:-}" ] && return 1
  u=$(systemctl --user list-units 'r24-*' --state=active --no-legend --plain 2> /dev/null | awk '{print $1}' | grep -v "^r24-$GAP\.service$" | head -1)
  [ -n "$u" ] && { echo $u; return 0; }
  return 1
}
gap_open() { [ -s $LOCKPID ] && kill -0 "$(cat $LOCKPID)" 2> /dev/null; }

say "start (pid $$): driver $DRV, arm file $ARM; waiting for no gap being open and none of the units ($UNITS, other r24-* gaps) active"
ready_ok || { alert "r24 gap $GAP not started" "the review file $READY does not name the current sha256 of every file the gap runs (or bash -n fails); nothing started"; exit 6; }
WORST=${R24S_WORST:-$($P -I -B $RULES worst $ARM 8>&- 9>&- < /dev/null 2> /dev/null | tail -1)}
[[ $WORST =~ ^[0-9]+$ ]] || { alert "r24 gap $GAP not started" "the gap's worst-case minutes could not be read ('$WORST'); nothing started"; exit 6; }
in_window() {   # workwin.py may-start WORST: 0 = may start; else the reason in WWHY
  local rc
  WWHY=$(/usr/bin/python3 -I -B $WORKWIN may-start $WORST 8>&- 9>&- < /dev/null 2>&1); rc=$?
  WWHY=$(echo "$WWHY" | tail -1 | cut -c1-200)
  return $rc
}
t0=$(date +%s); n=0
while :; do
  ua=$(unit_active); ! [ -n "$ua" ] && ! gap_open && break
  if [ $(( $(date +%s) - t0 )) -ge $WAIT_S ]; then
    alert "r24 gap $GAP not started" "a gap stayed open or a unit ($ua) stayed active after $(( WAIT_S / 3600 )) h of waiting; nothing started"
    exit 1
  fi
  n=$((n + 1)); [ $((n % 30)) = 1 ] && say "waiting ($(( ($(date +%s) - t0) / 60 )) min): an active unit: ${ua:-none}; a gap open: $(gap_open && echo yes || echo no)"
  sleep $POLL
done
say "no gap is open and no unit in the way - starting in $SETTLE s"
sleep $SETTLE
first=$(date +%s); try=0
while :; do
  try=$((try + 1))
  ready_ok || { alert "r24 gap $GAP not started" "a file changed after the review (try $try); nothing started"; exit 6; }
  in_window || { say "outside the working window: ${WWHY:-no answer from workwin.py} (worst case $WORST min; try $try not run): exit 1"; exit 1; }
  stamp=$(date +%m%d-%H%M%S)
  snap=$COPIES/gap-r24-$GAP-$stamp.sh; asnap=$COPIES/arm-$GAP-$stamp.json
  cp -p "$DRV" "$snap"; cp -p "$ARM" "$asnap"
  [ "${R24S_TEST_CORRUPT_SNAPSHOT:-0}" = 1 ] && echo "# (test: the snapshot changed)" >> "$snap"
  grep -qE "sha256 $(sha12 "$snap")([^0-9a-f]|$)" "$READY" && grep -qE "arm $(sha12 "$asnap")([^0-9a-f]|$)" "$READY" \
    || { alert "r24 gap $GAP not started" "the driver's or the arm file's snapshot is not the reviewed file (try $try); nothing started"; exit 6; }
  say "try $try: running the snapshot $snap $asnap (reviewed: $(head -c 200 "$READY" | tr '\n' ' '))"
  tt=$(date +%s)
  bash "$snap" "$asnap" 8>&- 9>&- < /dev/null >> $LOG 2>&1; rc=$?
  if [ $rc = 9 ]; then
    alert "r24 gap $GAP not started" "another r24 gap driver is running (its pid file is tmp/r24gap.driver.pid); this one touched nothing"
    exit 9
  fi
  fresh=0; [ -f $RESULT ] && [ $(stat -c %Y $RESULT) -ge $tt ] && fresh=1
  say "try $try: exit $rc ($([ $fresh = 1 ] && head -1 $RESULT | cut -c1-240 || echo 'NO result line from this try'))"
  if [ $fresh = 0 ]; then
    alert "r24 gap $GAP: no result" "the driver ended (exit $rc) without a result line - it may have crashed; check the gap's summary and tmp/port-gap.lockpid before anything else"
    exit 3
  fi
  case $rc in
    1) if head -1 $RESULT | grep -q '^not started'; then
         if [ $(( $(date +%s) - first + RETRY_S )) -gt $RETRY_FOR_S ]; then
           alert "r24 gap $GAP not started" "the PC stayed busy for $(( RETRY_FOR_S / 3600 )) h of retries (a test lock, a gap, another model server, a held queue); nothing changed"
           exit 1
         fi
         say "busy: the next try in $(( RETRY_S / 60 )) min"; sleep $RETRY_S; continue
       fi
       alert "r24 gap $GAP: not run" "the driver ended with exit 1 after the gap had opened ($(head -1 $RESULT | cut -c1-100)); no retry"
       exit 1;;
    5) alert "r24 gap $GAP not run" "engine processes were still running after 8080 stopped: nothing was measured, the daily is back; no retry"
       exit 5;;
    8) say "the priority rule (final; the driver alerted): no retry - the day-one work goes first"; exit 8;;
    *) say "done (exit $rc): no retry"; exit $rc;;
  esac
done

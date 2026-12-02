#!/bin/bash
# served-p3.sh p3 | p028x [--dry-run | --force] - put one of 8080's two ready configs in place and restart 8080 on it
# (r26, written 2026-11-23 at the desk in the form of work/r23/afetch-adopt/served-afetch.sh; NOT RUN except --dry-run;
# Karl approved the switch of the daily from P028x to P3: results/r26/SWITCH-PROPOSAL-P3-1123.md, "The switch itself").
#   p3     configs/P028x.json.p3-1123: P3 (a frozen copy of results/r26/port0217/r26-port0217-p3.json, sha 70b7a1133538):
#          engine-r26p0217s2 (f078f2684360 = v0.2.17 + our 39 commits), the fork ON, STRATA_POOL_DEP=1, v2, the v0.2.9-v0.2.17
#          defaults pinned off, --short-read 64, the own picture reader at 2,000
#   p028x  configs/P028x.json.p028x-1123: THE ONE-COMMAND ROLLBACK, today's P028x (a fixed copy made 11-23, sha
#          88e6f86797e2: the fetch build engine-r23afetch 153ce47d3ef0, ADAPT_FETCH=2, U, 262K). Karl: keep P028x on disk with
#          its rollback until the v0.2.20 catch-up has landed.
# It waits like every gap (work/r22/port_gap4.sh begin: Steam, a DeepSeek session, a quiet window, the research queue held,
# a running research run, a Jan job and a chat being answered - the LAN gateway's session included - finish first, 8080
# stops), keeps the current file as configs/P028x.json.before-p3-<date> (cp -p), copies the chosen file over
# configs/P028x.json (a new file, mode 664, renamed into place), then port_gap4.sh end starts 8080 on it (strata-ensure ->
# phase_end -> switch-model.sh strata -> run-strata.sh) and checks its engine is the one the config names and a known served
# build; this script checks that sha once more. Refuses (nothing changed): the file is not the reviewed sha or not what the
# name says; its engine is missing or not the expected sha; port_gap4.sh's SERVED_KNOWN or the deep-research boot-resume
# check does not know that engine (port_gap4.sh end would refuse to resume the queue after the copy); another gap is open;
# a test holds tmp/gpu-test.lock; the research queue is held (--force takes over only a stale gap hold, as served-afetch.sh).
# Does nothing when the file is already in place (--force restarts anyway). Ctrl-C while it waits lifts its own hold.
# --dry-run checks and prints only. 127.0.0.1 only; no sudo; DeepSeek's files are never touched (only configs/P028x.json and
# its backup are written). Log: stdout + results/r26/switch-p3/served-p3.log.
set -u -o pipefail
WS=/home/USER/ai-speed-testing/strata-compare
CFG=$WS/configs/P028x.json; KR=$WS/work/r22
HOLD=/home/USER/ai/deep-research/tmp/bench2.hold; LOCKPID=$WS/tmp/port-gap.lockpid
BOOTRES=/home/USER/ai/deep-research/staging/post7d/boot-resume.sh
KNOWN="f4c4f654fb24 153ce47d3ef0 f078f2684360"   # P028x's engine-r22p028x, the fetch build engine-r23afetch, P3's engine-r26p0217s2
SWITCH_GAP_MIN=20                                # the gap's length for port_gap4.sh's quiet-window rule (a switch takes ~5 min)
LOGF=$WS/results/r26/switch-p3/served-p3.log
case "${1:-}" in
  p3)    SRC=$WS/configs/P028x.json.p3-1123;    SRC_SHA=70b7a1133538; WANT_EXE=$WS/engine-r26p0217s2/strata; WANT_ESHA=f078f2684360; WANT_POOL=1;;
  p028x) SRC=$WS/configs/P028x.json.p028x-1123; SRC_SHA=88e6f86797e2; WANT_EXE=$WS/engine-r23afetch/strata;   WANT_ESHA=153ce47d3ef0; WANT_POOL="";;
  *) sed -n 2,23p "$0"; exit 2;;
esac
DRY=0; FORCE=0
case "${2:-}" in --dry-run) DRY=1;; --force) FORCE=1;; "") ;; *) echo "unknown option '${2}' (--dry-run or --force)"; exit 2;; esac
NAME=$1; WHAT="8080 switch to '$1'"
mkdir -p "$(dirname $LOGF)"
say() { echo "$(date '+%F %T') served-p3: $*" | tee -a $LOGF; }
ours_hold() { grep -qF "$WHAT" $HOLD 2> /dev/null; }
lock_alive() { [ -s $LOCKPID ] && kill -0 "$(cat $LOCKPID)" 2> /dev/null; }
sha12() { sha256sum "$1" | cut -c1-12; }
[ -s "$SRC" ] || { say "missing: $SRC - nothing changed"; exit 1; }
[ "$(sha12 "$SRC")" = $SRC_SHA ] || { say "$(basename $SRC) has sha $(sha12 "$SRC"), not the reviewed $SRC_SHA - nothing changed"; exit 1; }
CHK=$(python3 -I - "$SRC" "$WANT_EXE" "$WANT_POOL" <<'EOF'
import json, os, sys
d = json.load(open(sys.argv[1]))
env, bad = d.get("env", {}), []
if d.get("exe") != sys.argv[2]:
    bad.append(f"exe {d.get('exe')} (want {sys.argv[2]})")
for k, v in (("STRATA_ADAPT_FETCH", "2"), ("STRATA_HC_UPMIX", "1"), ("STRATA_GR_FORK", "1"), ("STRATA_PREFILL_V2", "1")):
    if env.get(k) != v:
        bad.append(f"{k}={env.get(k)!r} (want {v!r})")
if (env.get("STRATA_POOL_DEP") or "") != sys.argv[3]:
    bad.append(f"STRATA_POOL_DEP={env.get('STRATA_POOL_DEP')!r} (want {sys.argv[3] or 'unset'!r})")
if "deepseek-v4.1-flash" not in (d.get("model_not_running") or {}):
    bad.append("no model guard key for deepseek-v4.1-flash")
if d.get("model_name") != "strata-qwen3.8-flash-next-iq3s":
    bad.append(f"model_name {d.get('model_name')!r}")
if d.get("undeclared_tool_calls") != "call":
    bad.append(f"undeclared_tool_calls {d.get('undeclared_tool_calls')!r} (want 'call')")
args = [str(x) for x in d.get("args", [])]
if "--max-context" not in args or args[args.index("--max-context") + 1] != "262144":
    bad.append("--max-context is not 262144")
for what, p in (("server", d.get("server")), ("tokenizer", d.get("tokenizer")), ("cwd", d.get("cwd")), ("fallback", d.get("fallback")),
                ("vision.mmproj", (d.get("vision") or {}).get("mmproj")), ("vision.model", (d.get("vision") or {}).get("model"))):
    if not p or not os.path.exists(p):
        bad.append(f"{what} {p} missing")
vx = (d.get("vision") or {}).get("exe")
if not vx or not os.access(vx, os.X_OK):
    bad.append(f"the picture reader {vx} is not executable")
if not os.path.isdir(os.path.dirname(d.get("log") or "/nonexistent/x")):
    bad.append(f"the log folder of {d.get('log')} is missing")
print("OK" if not bad else "BAD: " + "; ".join(bad))
EOF
)
[ "$CHK" = OK ] || { say "$(basename $SRC) is not what '$1' should be: $CHK - nothing changed"; exit 1; }
[ -x "$WANT_EXE" ] || { say "the engine $WANT_EXE is missing - nothing changed"; exit 1; }
ESHA=$(sha12 "$WANT_EXE")
[ "$ESHA" = $WANT_ESHA ] || { say "$WANT_EXE has sha $ESHA, not $WANT_ESHA - nothing changed"; exit 1; }
case " $KNOWN " in *" $ESHA "*) ;; *) say "$WANT_EXE has sha $ESHA, not a known served build ($KNOWN) - nothing changed"; exit 1;; esac
# the identity checks must know the engine BEFORE the copy: port_gap4.sh end refuses to resume the queue otherwise, and the
# next boot's resume would keep the queue held
grep -qE "^SERVED_KNOWN=\"[^\"]*$ESHA" $KR/port_gap4.sh || { say "work/r22/port_gap4.sh's SERVED_KNOWN does not know $ESHA (run work/r26/switch-p3/apply_identity_edits.py apply first) - nothing changed"; exit 1; }
grep -q "case \" [0-9a-f ]*$ESHA[0-9a-f ]* \" in" $BOOTRES || { say "the deep-research boot-resume check does not know $ESHA (apply_identity_edits.py) - nothing changed"; exit 1; }
lock_alive && { say "a gap is open (tmp/port-gap.lockpid $(cat $LOCKPID)) - nothing changed; try again after it"; exit 1; }
flock -n -x $WS/tmp/gpu-test.lock true 2> /dev/null || { say "a test holds tmp/gpu-test.lock - nothing changed; try again after it"; exit 1; }
if [ -e $HOLD ]; then   # (served-afetch.sh's rule) a stale gap hold (a failed end: no gap open, no opener waiting) - --force takes it over
  if [ $FORCE = 1 ] && grep -q '^phase 4 gap:' $HOLD && ! lock_alive && ! pgrep -f 'port_gap[4][.]sh begin' > /dev/null; then
    say "a stale gap hold ($(head -c 120 $HOLD | tr '\n' ' ')): no gap open and no gap opener running - --force takes it over"
  else
    say "the research queue is held ($(head -c 120 $HOLD | tr '\n' ' ')) - another gap opener or a pause; nothing changed, try again after it$(grep -q '^phase 4 gap:' $HOLD && ! lock_alive && echo ' (if no gap opener is running, it is a stale gap hold: --force takes it over)')"; exit 1
  fi
fi
if cmp -s "$SRC" "$CFG" && [ $FORCE = 0 ]; then
  say "configs/P028x.json is already '$1' ($(basename $SRC)) - nothing to do (--force restarts 8080 on it anyway)"; exit 0
fi
say "'$1': $(basename $SRC) $SRC_SHA checked (engine $(basename $(dirname $WANT_EXE)) $ESHA, STRATA_POOL_DEP=${WANT_POOL:-unset}; port_gap4.sh and boot-resume know $ESHA); configs/P028x.json now $(sha12 $CFG)"
[ $DRY = 1 ] && { say "dry run: would wait for a quiet boundary (GAP_MAX_MIN=$SWITCH_GAP_MIN $KR/port_gap4.sh begin \"$WHAT ...\"), keep configs/P028x.json as configs/P028x.json.before-p3-<date>, copy $(basename $SRC) in, restart 8080 ($KR/port_gap4.sh end) and check its engine is $ESHA"; exit 0; }
COPIED=0
on_signal() {
  trap - INT TERM HUP
  if [ $COPIED = 0 ]; then
    if lock_alive; then say "stopped: the gap may be open (8080 down), configs/P028x.json NOT changed - close it with $KR/port_gap4.sh end"
    else ours_hold && rm -f $HOLD; say "stopped before the gap opened: nothing changed (this switch's research-queue hold lifted)"; fi
  else
    say "stopped after the copy: configs/P028x.json is $(cmp -s "$SRC" "$CFG" && echo "'$NAME'" || echo 'unknown - check it'); if 8080 is down, close the gap with $KR/port_gap4.sh end"
  fi
  exit 130
}
trap on_signal INT TERM HUP
say "waiting for a quiet boundary (a running research run, Jan job or chat finishes first) - Ctrl-C lifts this switch's hold"
if ! GAP_MAX_MIN=$SWITCH_GAP_MIN $KR/port_gap4.sh begin "$WHAT (work/r26/switch-p3/served-p3.sh, Karl's command)" 8>&- 9>&- < /dev/null 2>&1 | tee -a $LOGF; then
  lock_alive || { ours_hold && rm -f $HOLD; }
  say "the gap did not open - nothing changed$(lock_alive && echo '; BUT a lock holder is alive: check tmp/port-gap.lockpid')"; exit 1
fi
B=$WS/configs/P028x.json.before-p3-$(date +%m%d-%H%M%S)
if cp -p "$CFG" "$B" && install -m 664 "$SRC" "$CFG.new" && mv "$CFG.new" "$CFG" && cmp -s "$SRC" "$CFG"; then
  COPIED=1; say "configs/P028x.json = $(basename $SRC) (the previous file kept as $(basename $B)); restarting 8080"
else
  COPIED=2; say "THE COPY FAILED - configs/P028x.json is $(cmp -s "$B" "$CFG" 2> /dev/null && echo 'unchanged' || echo 'unknown: check it'); 8080 restarts on it to close the gap"
fi
if $KR/port_gap4.sh end 8>&- 9>&- < /dev/null 2>&1 | tee -a $LOGF; then
  lp=$(ss -ltnpH 'sport = :8080' 2> /dev/null | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2)
  ep=$( { [ -n "$lp" ] && pgrep -P "$lp" -x "strata|strata-host"; } | head -1)
  now=$([ -n "$ep" ] && sha256sum "/proc/$ep/exe" 2> /dev/null | cut -c1-12)
  if [ $COPIED = 1 ] && [ "$now" = $ESHA ]; then
    say "done: 8080 runs '$1' (engine $now, the one configs/P028x.json names); the research queue resumed. Next: work/r26/switch-p3/post-switch-check.sh"; exit 0
  fi
  [ $COPIED = 1 ] && { say "8080 is back but its engine is '${now:-none}', not $ESHA - check it (port_gap4.sh end passed)"; exit 1; }
  say "8080 is back and the queue resumed, but the switch to '$1' did NOT happen (the copy failed)"; exit 1
fi
say "port_gap4.sh end did not finish: 8080 and the research queue need a look (the log above says why)"; exit 1

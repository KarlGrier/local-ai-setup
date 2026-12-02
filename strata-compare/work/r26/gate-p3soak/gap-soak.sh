#!/bin/bash
# gap-soak.sh - r26 (written 2026-11-23 evening at the desk by work/r26/gate-p3soak/scratch/make_soak.py; NOT RUN - only --dry-run
# and the --mock test ran): THE P3 SOAK (Karl 11-23 20:00, verbatim: "P3 soak ... ~5-6 h of replayed real traffic, with P3
# exactly as it will be served. Mix agent/OpenCode-shaped requests with tool calls and pictures, prompts up to 200K,
# follow-ups, and research-shaped requests. Watch for errors, non-finite logits, crashes, RAM/VRAM growth, cache aging (decode
# early vs late in the run), and the kernel check. Stop at the first failure and report it; it would hold the switch.").
# The coordinator 11-23: option B (a shorter soak tonight: ~4.5 h of traffic, worst <= 5.5 h, ending by 06:30) with (a):
# STRATA_DEBUG=1 the ONE named deviation from the served file (read by the server only; r24's reviewed corpus replayer needs
# its raw-ids line). THE MACHINERY is the P3 speed gate's (work/r26/gate-0217p3f/gap-gate0217p3f.sh 79ec92423c11, reviewed
# 11-23), COPIED VERBATIM by line range (renames only): the pid file, the refusals, port_gap4.sh begin / end with PG_MAY_START
# = the window (gate 2B's window_ok with KARL_NIGHT_1123: Karl's open night until 06:30), the test lock, the kernel-error
# stop and kernel checks, the lock-fd rule, the priority rule, the watchdog past the worst case, the deadline, the run's
# limit, the standing swap rule, the MemAvailable watch (12 GB), the foreign-GPU-user check, the lock sweep, the signal trap,
# armenv, critical "Strata gaps" alerts, --dry-run, --mock. Its own: the pre-gap section, ONE long watched P3 test server on
# 8081 running soak_client.py (the traffic and the minute watcher: its header), the decision (soak_rules.py decide).
# PRIVATE (Karl 11-13, the B1 corpus): every raw output - the engine log, the server log, the with_server output, every client's
# records - under tmp/r24-b1-private/soak-1123/ (umask 077); results/r26/gate-p3soak/ holds the gates, the summary, the
# aggregates (samples / steps numbers) and the decision only.
#   0 BEFORE THE GAP: the window for the whole run (PRE_MIN + MAXM + WORST_OVER: it must end inside Karl's night, i.e. start
#     by ~00:55 for a 06:30 end), the build units, the research queue, the priority rule, the post-Phase-5 chain, preflight
#     (no other gap / test lock / model server but the daily / 8081 listener), the files, engine-r26p0217s2 = f078f2684360,
#     engine-r23afetch = the daily (port_gap4.sh knows it), >= 100 GB free, MemAvailable >= 12 GB; soak_rules.py selftest;
#     the arm (make_configs_soak.py: P3's served file + STRATA_DEBUG=1 + a private log; cfgcheck); the request plan (the
#     seeded six, confirm0213_rules.py plan) and the corpus plan (r24_rules.py corpusplan on r24's B1 arm, "full": numbers and
#     sha256 only); the rules frozen.
#   1 port_gap4.sh begin ... (the P3 speed gate's opening, verbatim)
#   2 THE SOAK: one srvrun of P3 (envcheck --pins, armenv, the fetch start line, the fatal lines, the watch, the swap rule,
#     test_cleanup, a kernel check) running soak_client.py for SOAK_MIN minutes of traffic; its limit SOAK_LIM.
#   3 the end (verbatim): the lock sweep, port_gap4.sh end, the kernel check after; soak_rules.py decide -> SOAK PASS / FAIL /
#     NOT DECIDED; a FAIL -> a critical alert. NOTHING SWITCHES.
# TIME: open ~2; the soak SOAK_MIN (270: a step still running then is cut); the end ~2 -> ~4.7 h with 8080 down; deadline MAXM
# 285 (the one step starts at once); WORST CASE 330 min (MAXM + WORST_OVER 45: the soak's limit SOAK_LIM 290 + the kill and
# cleanup + the end); the window wants PRE_MIN 5 + 330 = 335 min at the first check (latest start 00:55 for 06:30), 330 right
# before begin.
# Exit as the P3 speed gate's: 0 done (any verdict), 1 busy, 2 bad argument, 3 kernel error, 4 end failed, 5 engines left, 6
# hard refusal, 7 signal, 8 priority, 9 another instance.
set -u -o pipefail
exec 8>&- 9>&-     # no inherited lock descriptor reaches a child (this script holds none itself)
umask 077          # (the private outputs)
WS=/home/USER/ai-speed-testing/strata-compare
case "$#:${1:-}" in "0:"|"1:--dry-run"|"1:--mock") ;; *) echo "usage: gap-soak.sh [--dry-run | --mock] (got '$*'): nothing run"; exit 2;; esac
GD=$WS/work/r26/gate-p3soak
DRY=0; [ "${1:-}" = --dry-run ] && DRY=1
MOCK=0; [ "${1:-}" = --mock ] && MOCK=1
M=$GD/scratch/mock
PART=all
[ $MOCK = 1 ] && { [ -x $M/lib/with_server.sh ] || { echo "--mock needs work/r26/gate-p3soak/gap-mock-test.sh's stubs"; exit 2; }; }
# ---- one instance at a time: before anything touches the output folder; the pid file is not inside it
PIDF=$WS/tmp/gate-p3soak.driver.pid; [ $MOCK = 1 ] && PIDF=$M/driver.pid
alive_driver() { [ -n "$1" ] && kill -0 "$1" 2> /dev/null && tr '\0' ' ' < /proc/$1/cmdline 2> /dev/null | grep -q 'gap-gatep3soak'; }
if [ $DRY = 0 ]; then
  for try in 1 2; do
    ( set -o noclobber; echo $$ > $PIDF ) 2> /dev/null && break
    op=$(cat $PIDF 2> /dev/null)
    if alive_driver "$op"; then echo "another gap-soak.sh (pid $op) is running: not started, nothing touched"; exit 9; fi
    [ $try = 1 ] && rm -f $PIDF || { echo "the pid file $PIDF could not be taken: not started, nothing touched"; exit 9; }
  done
  [ "$(cat $PIDF 2> /dev/null)" = "$$" ] || { echo "the pid file $PIDF is not this driver's: not started, nothing touched"; exit 9; }
  trap '[ "$(cat $PIDF 2> /dev/null)" = "$$" ] && rm -f $PIDF' EXIT
fi
export RB_CACHE=$WS/tmp/r26                       # (before env.sh: its tool caches and TMPDIR go there)
[ $DRY = 1 ] && export RB_CACHE=$GD/scratch/rb-cache
[ $MOCK = 1 ] && export RB_CACHE=$M/rb-cache
source $WS/bringup/lib/env.sh
unset GUARD_MEM_GIB GUARD_VRAM_MIB GUARD_SWAP_GROW_GIB GUARD_VRAM_MODE GUARD_FOLLOW_PORT LR_MAX SPEED_FILE PROF_SAMPLING EXE ENVX NSYS COLD REF PIN_CACHE
for v in $(compgen -e | grep '^STRATA_'); do [ "$v" = STRATA_MON_GPU ] || unset "$v"; done   # no stray switch reaches an engine
for v in $(compgen -e | grep '^PAID_SEARCH'); do unset "$v"; done   # nor a paid-search run id or cap from outside
for v in $(compgen -e | grep '^SQ_'); do unset "$v"; done
unset COLD_MODEL
[ $MOCK = 0 ] && unset WORKWIN_NOW WORKWIN_STATE G2B_NOW   # (the window's test overrides never reach a real run)
export PROMPT_DIR=$WS/bringup/out/r20a/prompts EVICT_GLOB="$WS/models/ISTA-GSQ-RCO/IQ3_S/*.gguf"
P=$WS/.venv/bin/python; PY="$P -I -B"
GR=$GD/soak_rules.py; MK=$GD/make_configs_soak.py; SOAK=$GD/soak_client.py; SWR=$WS/work/r23/switch-gap/switch_rules.py
AFR=$WS/work/r23/afetch-gap/afetch_rules.py; RU=$WS/work/r23/port0211_rules.py; RUE=$RU
CRF=$WS/work/r23/confirm-0213/confirm0213_rules.py; R24R=$WS/work/r24/gaps/r24_rules.py; B1ARM=$WS/work/r24/gaps/arms/B1.json
KR=$WS/work/r22; LIB=$WS/bringup/lib; PATCHTEST=$WS/bringup/patchtest.sh
O=$WS/results/r26/gate-p3soak; LOGD=$WS/logs/r26/gatep3soak; PRIV=$WS/tmp/r24-b1-private/soak-1123
[ $DRY = 1 ] && { O=$GD/scratch/gate-dry; LOGD=$GD/scratch/gate-dry-logs; PRIV=$GD/scratch/gate-dry-private; }
W28=$WS/strata-r22p028x; W17=$WS/strata-r26p0217
EAF=$WS/engine-r23afetch; E2=$WS/engine-r26p0217s2
OLDR=$WS/engine-r22p021/strata-vision; NEWR=$WS/engine-r25p0216vision/strata-vision
BRANCH=r26-port0217; NCOMMITS=39; BASE=v0.2.17
C=$WS/configs; P3=$WS/configs/P028x.json.p3-1123; P3SHA=70b7a1133538
SLOGDIR=$PRIV/slogs
LOCKPID=$WS/tmp/port-gap.lockpid; HOLD=/home/USER/ai/deep-research/tmp/bench2.hold
NOTE=$WS/configs/usability/bin/ntfy-note.py
STATE=$WS/work/qwen4-kit/hfwatch/state.json; PRIO_DONE=$WS/tmp/gate-p3soak-priority-done
SRVSH=$LIB/srv.sh; STOPMON=$WS/scripts/stopmon.sh
BUILD_UNITS="build-r26p0217 build-r26p0217t build-v0217stock build-vision0217 sh0217-prep1 sh0217-b-flash_next sh0217-b-q4_mid sh0217-b-q4_big sh0217-b-q4_deep sh0217-b-q4_mid-4l sh0217-b-q4_big-4l sh0217-b-q4_deep-4l sh0217-s-q4_mid sh0217-s-q4_big sh0217-s-q4_deep sh0217-prep2"
GGUF=$WS/models/ISTA-GSQ-RCO/IQ3_S/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_S-00001-of-00002.gguf; MTPRT=$WS/strata-v0115/mtp/rt
B_SHA=153ce47d3ef0; P_WANT=f078f2684360; P_SHA=""
GPUS="GPU-UUID-RTX5080,GPU-UUID-RTX4060TI"
declare -A CARD=([5080]=GPU-UUID-RTX5080 [4060ti]=GPU-UUID-RTX4060TI)
HOLDTAG="v0.2.17 P3 soak"
SOAK_MIN=${GSK_SOAK_MIN:-270}; SOAK_LIM=$(( SOAK_MIN + 20 ))   # minutes of traffic; the run's limit (the last step's tail + slack)
MAXM=${GSK_MAX_MIN:-285}; WORST_OVER=45
PRE_MIN=5; RW_S=2
NVSMI_T=20; GPUCLEAR_N=12; GPUCLEAR_S=5; GW_S=5; KL_S=2; KGRACE_N=10; KGRACE_S=2; KTERM_S=10; MEM_FLOOR_GB=12; FREE_GB=100
ENGNAMES="strata strata-host"; LOCKF=$WS/tmp/gpu-test.lock
KERR=$WS/tmp/r19/KERNEL_ERROR   # kwatch's marker of a kernel error (never taken from the environment, never cleared here)
LP=gsk$(date +%m%d%H%M)
MOCKENV=""; NOSHA=""; SOAKX=""
if [ $MOCK = 1 ]; then   # every tool, folder and lock file under scratch/mock; the real configs are only read
  O=$M/out; LIB=$M/lib; KR=$M/kr; RUE=$M/ru/port0211_rules.py; PATCHTEST=$M/lib/patchtest.sh; LOGD=$M/logs; PRIV=$M/priv
  SLOGDIR=$M/priv/slogs; LOCKPID=$M/lockpid
  HOLD=$M/hold; NOTE=$M/lib/ntfy-note.py; STATE=$M/state.json; PRIO_DONE=$M/gate-p3soak-priority-done; SRVSH=$M/lib/srv.sh
  STOPMON=$M/lib/stopmon.sh; BUILD_UNITS="gsk-mock-no-such-unit"; KERR=$M/kernel_error; LOCKF=$M/gpu-test.lock
  EAF=$M/engines/engine-r23afetch; E2=$M/engines/engine-r26p0217s2
  ENGNAMES=gskmock-eng; MOCKENV=" --mock-env $M/engine-env.json"; NOSHA=--no-sha; RW_S=0.3
  NVSMI_T=1; GPUCLEAR_N=2; GPUCLEAR_S=1; GW_S=0.3; KL_S=0.3; KGRACE_N=3; KGRACE_S=0.2; KTERM_S=1
  SOAK_MIN=${MOCK_SOAK_MIN:-0.08}; SOAK_LIM=1; MAXM=${GSK_MAX_MIN:-3}; WORST_OVER=2
  SOAKX=" --clients $M/clients --piclib $M/clients/pic_lib.py --engine-pid-file $M/soak-engine.pid --nvsmi $M/bin/nvidia-smi --memav-file $M/memav.GB --poll-s 0.3"
  export PATH=$M/bin:$PATH        # (nvidia-smi is a stub there)
  export WORKWIN_STATE=$M/ww.json WORKWIN_NOW="${MOCK_NOW:-2026-11-18 09:00}" G2B_NOW="${MOCK_NOW:-2026-11-18 09:00}"
fi
CF=$O/configs; S=$O/summary.txt; G=$O/gates.txt; EL=$PRIV/englog; FG=$O/foreign; SK=$O/soak
WSO=$PRIV/with_server; PLAN=$O/reqplan.json; CPLAN=$O/corpusplan.json
PREV=""
if [ $DRY = 0 ] && [ $MOCK = 0 ] && [ -n "$(find $SK $FG -mindepth 1 -print -quit 2> /dev/null; ls $O/t0.txt 2> /dev/null)" ]; then
  PREV=$O-prev-$(date +%m%d-%H%M%S); mv $O $PREV                                 # the rules judge only this attempt's files
  [ -d $PRIV ] && mv $PRIV $PRIV-prev-$(date +%m%d-%H%M%S)
fi
[ $DRY = 1 ] && rm -rf $O $LOGD $PRIV
[ $MOCK = 1 ] && rm -rf $O $PRIV
mkdir -p $O $CF $FG $SK $LOGD $PRIV $EL $WSO $SLOGDIR
chmod 700 $PRIV
say() { echo "=== $(date '+%F %T') $*" | tee -a $S; }
gate() { echo "$1 $2 ${*:3} [gsk $(date '+%m-%d %H:%M')]" >> $G; say "  gate $*"; }
gst() { grep "^$1 " $G 2> /dev/null | tail -1 | cut -d' ' -f2; }   # a gate's last status ("" = not written)
swr() { nice -n 19 $PY $SWR "$@" 8>&- 9>&- < /dev/null; }        # switch_rules.py (CPU only)
gr() { nice -n 19 $PY $GR "$@" 8>&- 9>&- < /dev/null; }          # soak_rules.py (CPU only)
afr() { nice -n 19 $PY $AFR "$@" 8>&- 9>&- < /dev/null; }        # afetch_rules.py (its priority rule)
ru() { nice -n 19 $PY $RU "$@" 8>&- 9>&- < /dev/null; }          # port0211_rules.py (CPU subcommands)
mocked() { [ $DRY = 1 ] || [ $MOCK = 1 ]; }
alert() { mocked && { say "(dry run / mock: would alert: $1 - $2)"; return 0; }; notify-send -a "Strata gaps" -u critical "$1" "$2" 2> /dev/null || true; }
note() { mocked && { say "(dry run / mock: would send the ntfy note: $1 - $2)"; return 0; }; $NOTE "$1" "$2" >> $S 2>&1 8>&- 9>&- < /dev/null || say "(the ntfy note did not go out)"; }
notes_line() { mocked && { say "(dry run / mock: would add to NOTES.md: $1)"; return 0; }; printf -- '- %s v0.2.17 P3 SOAK (work/r26/gate-p3soak/gap-soak.sh, results/r26/gate-p3soak/): %s\n' "$(date '+%m-%d %H:%M')" "$1" >> $WS/NOTES.md; }
KFAIL=0; PRIO=0; GAPOPEN=0; ENDING=0; T0=$(date +%s); DEADLINE=$(( T0 + MAXM * 60 )); WDG=""; KILLED=0; JP=""
PRE=""; T0T=0; CLK=$(getconf CLK_TCK)   # T0T = the gap's open in clock ticks since boot (the processes' start ticks: the same clock)
kc() { $LIB/kcheck.sh "gsk-$1" > /dev/null 8>&- 9>&- < /dev/null || { say "KERNEL CHECK FAILED after $1"; KFAIL=1; gate kfail FAIL "after $1"; return 1; }; }
left() { echo $(( DEADLINE - $(date +%s) )); }
kerr_check() {   # (Karl 11-09) a kernel error recorded by kwatch: no further step (end_gap then stops at once, the daily back)
  [ -e $KERR ] && [ $KFAIL = 0 ] && { KFAIL=1; say "a kernel error is recorded ($(head -c 160 $KERR 2> /dev/null | tr '\n' ' ')): no further step"; gate kfail FAIL "a kernel error is recorded (kwatch not cleared)"; }
  return 0
}
ok_to_go() { kerr_check; [ $KFAIL = 0 ] && [ $PRIO = 0 ] && [ $(left) -gt 0 ]; }
fits() { ok_to_go && [ $(left) -ge $(( $1 * 60 )) ]; }   # a step starts only if its minimum ends before the deadline
fitsr() { fits $(( $1 + DEC_REST )); }                   # ... and, before the decode, if the decode's 8 starts still fit after it
sha12() { sha256sum "$1" | cut -c1-12; }
jget() { nice -n 19 $P -I -B -c "import json, sys; print(json.load(open(sys.argv[1]))$2)" "$1"; }
elog() { jget "$1" "['log']"; }
exe_of() { jget "$1" "['exe']"; }
cfg_of() { [ "$1" = B ] && echo $CF/B.json || echo $CF/P3.json; }   # an arm's config (the tags keep stage 1's letters: P = P3)
slog() { ls -t $SLOGDIR/server_$1_*.log 2> /dev/null | head -1; }   # (the private server logs)   # the newest server log of a with_server label
nrecs() { local f n=0; for f in "$@"; do [ -f "$f" ] && n=$(( n + $(grep -c . "$f") )); done; echo $n; }
ppid_of() { local s; s=$(cat /proc/$1/stat 2> /dev/null) || return 0; s=${s##*) }; set -- $s; echo "${2:-}"; }
memav() { if [ $MOCK = 1 ] && [ -s $M/memav.GB ]; then cat $M/memav.GB; return 0; fi; awk '/^MemAvailable/ {printf "%d", $2 / 1048576}' /proc/meminfo; }
engines_left() {
  local x out=""
  if [ $MOCK = 1 ]; then for x in $ENGNAMES; do pgrep -x $x > /dev/null && out="$out $x"; done; [ "${MOCK_ENGINES_LEFT:-0}" = 1 ] && out="$out strata-host"; echo $out; return 0; fi
  for x in strata strata-host strata-vision strata-dsv41 llama-server ollama; do pgrep -x $x > /dev/null && out="$out $x"; done; echo $out
}
listener8080() { ss -H -ltnp "( sport = :8080 )" 2> /dev/null | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2; }
ours() { case "$1" in $EAF/*|$E2/*|$OLDR|$NEWR) return 0;; esac; return 1; }   # this gap's binaries: the engines and the two picture readers (review S3; the 2C-serve gate on P3's form)
uptk() { awk -v c=$CLK '{printf "%d", $1 * c}' /proc/uptime; }
ptick() { local s; s=$(cat /proc/$1/stat 2> /dev/null) || { echo 0; return 0; }; s=${s##*) }; set -- $s; echo ${20}; }
our_exe_pids() { find /proc/[0-9]*/exe -maxdepth 0 \( -lname "$EAF/*" -o -lname "$E2/*" -o -lname "$OLDR" -o -lname "$NEWR" \) 2> /dev/null | cut -d/ -f3 | sort -un; }
under8080() {   # under8080 PID: the process descends from the 8080 listener (the served daily: never this gap's to stop)
  local l q; l=$(listener8080); [ -n "$l" ] || return 1
  q=$1; while [ -n "$q" ] && [ "$q" -gt 1 ] && [ "$q" != "$l" ]; do q=$(ppid_of $q); done; [ "$q" = "$l" ]
}
ours_new() {   # ours_new PID EXE: this gap's binary AND started after the gap opened AND not one of PRE AND not under 8080
  ours "$2" && [ $GAPOPEN = 1 ] && [ $T0T -gt 0 ] || return 1
  case " $PRE " in *" $1 "*) return 1;; esac
  [ "$(ptick $1)" -ge $T0T ] || return 1
  under8080 $1 && return 1
  return 0
}
pre_alive() { local p; for p in $PRE; do [ -e /proc/$p ] && echo "$p($(cat /proc/$p/comm 2> /dev/null), $(readlink /proc/$p/exe 2> /dev/null))"; done | tr '\n' ' '; }
ours_running() { local p ex x; for p in $( { for x in $ENGNAMES; do pgrep -x $x; done; } | sort -un); do ex=$(readlink /proc/$p/exe 2> /dev/null) || continue; ours_new $p "$ex" && echo $p; done; }
kill_ours() {   # this gap's engines still running after a run: 20 s to exit, then TERM, 10 s, KILL; KILLED = how many
  local p i n=0
  KILLED=0
  [ $GAPOPEN = 1 ] && [ $ENDING = 0 ] || return 0
  for i in $(seq $KGRACE_N); do [ -z "$(ours_running)" ] && return 0; sleep $KGRACE_S; done
  for p in $(ours_running); do kill -TERM $p 2> /dev/null && n=$((n + 1)); done
  sleep $KTERM_S
  for p in $(ours_running); do kill -KILL $p 2> /dev/null; done
  KILLED=$n
  [ $n = 0 ] || say "  stopped $n engine process(es) of this gap left after its run"
}
CLEANED=""
test_cleanup() {   # after every test-server run, however it ended: the guard and server.py (their own sessions), a server
  # still on 8081, the monitor, this gap's engines. 0 = nothing was left; 1 = CLEANED names it (the caller voids the start)
  local lab=$1 gp c pg me sig
  CLEANED=""
  if [ $MOCK = 1 ]; then   # (the mock: a stub server; this gap's fake engines are found and stopped for real)
    PORT=8081 $SRVSH stop > /dev/null 2>&1; $STOPMON $lab > /dev/null 2>&1
    if [ -e $M/leftover ]; then rm -f $M/leftover; CLEANED="the test server's guard and its server (mock)"; say "  stopped $CLEANED, left after the run"; fi
    kill_ours
    [ $KILLED -gt 0 ] && CLEANED="${CLEANED:+$CLEANED, }$KILLED engine process(es)"
    [ -z "$CLEANED" ]; return
  fi
  me=$(ps -o pgid= -p $$ 2> /dev/null | tr -d ' ')
  gp=$(cat $WS/bringup/out/logs/srv.pid 2> /dev/null)
  if [ -n "$gp" ] && kill -0 "$gp" 2> /dev/null && tr '\0' ' ' < /proc/$gp/cmdline 2> /dev/null | grep -qF "srv-$lab"; then
    for sig in TERM KILL; do
      for c in $(pgrep -P $gp); do
        pg=$(ps -o pgid= -p $c 2> /dev/null | tr -d ' ')
        [ -n "$pg" ] && [ "$pg" != "$me" ] && kill -$sig -- -$pg 2> /dev/null; kill -$sig $c 2> /dev/null
      done
      [ $sig = TERM ] && sleep 5
    done
    kill -TERM $gp 2> /dev/null; sleep 2; kill -0 $gp 2> /dev/null && kill -KILL $gp 2> /dev/null
    CLEANED="the test server's guard ($gp) and its server"
    say "  stopped $CLEANED, left after the run"
  fi
  if ss -H -ltn "( sport = :8081 )" 2> /dev/null | grep -q .; then
    PORT=8081 $SRVSH stop 8>&- 9>&- < /dev/null > /dev/null 2>&1
    CLEANED="${CLEANED:+$CLEANED, }a server still on 8081"; say "  stopped a server still on 8081 after the run"
  fi
  $STOPMON $lab 8>&- 9>&- < /dev/null > /dev/null 2>&1
  kill_ours
  [ $KILLED -gt 0 ] && CLEANED="${CLEANED:+$CLEANED, }$KILLED engine process(es)"
  [ -z "$CLEANED" ]
}
lock_sweep() {   # before port_gap4 end and in on_signal: nothing of this gap may still run or hold the test lock (strata-ensure
  # refuses while anyone holds it): this gap's programs are killed (never one under the 8080 listener or from before the gap),
  # its leftovers (monitor / guard of this gap's labels, a job naming this gap's folder) stopped, anything else is named
  local p ex cmd lp pp bad=""
  [ $GAPOPEN = 1 ] && [ $ENDING = 0 ] || return 0
  say "  lock sweep before the end"
  lp=$(cat $LOCKPID 2> /dev/null); pp=$(ppid_of ${lp:-0})
  for p in $(our_exe_pids); do
    [ "$p" = $$ ] && continue
    ex=$(readlink /proc/$p/exe 2> /dev/null) || continue
    if ours_new $p "$ex"; then kill -KILL $p 2> /dev/null; bad="$bad $p(${ex##*/}: this gap's, killed)"
    else case " $PRE " in *" $p "*) bad="$bad $p(${ex##*/}: running since before the gap - left alone)";; esac; fi
  done
  for p in $(find /proc/[0-9]*/fd -maxdepth 1 -lname "$LOCKF" 2> /dev/null | cut -d/ -f3 | sort -un); do   # the test lock's holders
    { [ "$p" = $$ ] || [ "$p" = "$lp" ] || [ "$p" = "$pp" ]; } && continue   # (the gap's own lock holder)
    cmd=$(tr '\0' ' ' < /proc/$p/cmdline 2> /dev/null | cut -c1-400)
    case $cmd in *monitor-$LP-*|*srv-$LP-*|*$O/*) kill -TERM $p 2> /dev/null; bad="$bad $p(this gap's leftover, stopped)";;
      *) bad="$bad $p($(cat /proc/$p/comm 2> /dev/null) holds the test lock)";; esac
  done
  [ -n "$bad" ] && { say "  lock sweep before the end:$bad"; gate lock_sweep INFO "$bad"; sleep 3; }
  return 0
}
wdg_stop() { local c; [ -n "$WDG" ] || return 0; for c in $(pgrep -P $WDG 2> /dev/null); do kill $c 2> /dev/null; done; kill $WDG 2> /dev/null; WDG=""; }
preflight() {   # the reviewed rule (gap-gate0213.sh): no measurement on the GPU lock, no other gap, no model server but the daily
  local l p q apps bad="" x
  if [ -s $LOCKPID ] && kill -0 "$(cat $LOCKPID)" 2> /dev/null; then
    refuse busy "another gap holds the test lock (tmp/port-gap.lockpid $(cat $LOCKPID))"; return 1
  fi
  [ $MOCK = 1 ] && return 0
  x=$(timeout -k 5 $NVSMI_T nvidia-smi --query-gpu=uuid,name --format=csv,noheader 2> /dev/null)   # (gate 2A's review LOW 4, 11-19)
  if ! grep -q "^${CARD[5080]}, .*5080" <<< "$x" || ! grep -q "^${CARD[4060ti]}, .*4060 Ti" <<< "$x"; then
    refuse hard "the card map (CARD) does not match nvidia-smi's uuid / name list"; return 1
  fi
  if ! flock -n -x $WS/tmp/gpu-test.lock true 2> /dev/null; then
    refuse busy "tmp/gpu-test.lock is held (a measurement or a test server)"; return 1
  fi
  l=$(listener8080)
  apps=$(timeout -k 5 $NVSMI_T nvidia-smi --query-compute-apps=pid --format=csv,noheader 2> /dev/null) || { refuse busy "nvidia-smi did not answer within $NVSMI_T s"; return 1; }
  for p in $( { for x in strata strata-host strata-vision strata-dsv41 llama-server ollama; do pgrep -x "$x"; done; echo "$apps"; } \
              | tr -d ' ' | grep -E '^[0-9]+$' | sort -un); do
    q=$p; while [ -n "$q" ] && [ "$q" -gt 1 ] && [ "$q" != "${l:-none}" ]; do q=$(ppid_of $q); done
    if [ -n "$l" ] && [ "$q" = "$l" ]; then
      case $(cat /proc/$p/comm 2> /dev/null) in
        strata|strata-host) [ "$(sha12 /proc/$p/exe 2> /dev/null)" = $B_SHA ] || bad="$bad 8080-engine:$p($(readlink /proc/$p/exe))";;
        strata-vision) ;;
        *) bad="$bad 8080:$p($(cat /proc/$p/comm 2> /dev/null))";;
      esac
    else bad="$bad $p($(cat /proc/$p/comm 2> /dev/null))"; fi
  done
  ss -H -ltn "( sport = :8081 )" 2> /dev/null | grep -q . && bad="$bad listener-on-8081(a-test-server)"
  [ -z "$bad" ] || { refuse busy "a model server other than the 8080 queue's daily ($B_SHA) is running:$bad"; return 1; }
}
fatalchk() {   # fatalchk GATE ENGINE_LOG OFFSET LABEL: a fatal GPU error / stall / engine restart / non-finite in the slice
  local L=$2 off=$3 sl hits
  sl=$(slog $4)
  hits=$(gr logscan --kinds fatal $L:$off ${sl:+$sl:0} 2> /dev/null | head -1)   # (review 11-23, MUST: anchored status lines, no text)
  case "$hits" in "LOGSCAN 0") ;; "") gate $1 FAIL "the status-line scan did not run ($L from byte $off)";;
    *) gate $1 FAIL "$hits (the private files; no line copied)";; esac
}
foreign() {   # GPU users that are not this gap's: an engine process (exact names) or an NVIDIA compute process holding >= 512
  # MiB (or an unknown amount) that is not one of this gap's own programs (ours_new: a restarted 8080 engine with B's
  # binary counts as foreign); nvidia-smi not answering within NVSMI_T s = "not clear". (--mock: nvidia-smi is the stub)
  local p m x ex c
  { [ $MOCK = 1 ] || for x in strata strata-host strata-vision strata-dsv41 llama-server ollama; do pgrep -x $x | sed 's/$/,engine/'; done
    timeout -k 5 $NVSMI_T nvidia-smi --query-compute-apps=pid,used_memory --format=csv,noheader,nounits 2> /dev/null || echo 'NVSMIFAIL,0'; } | tr -d ' ' \
  | while IFS=, read -r p m; do
      [ "$p" = NVSMIFAIL ] && { echo "nvidia-smi did not answer within $NVSMI_T s (taken as: not clear)"; continue; }
      [[ $p =~ ^[0-9]+$ ]] && [ -e /proc/$p ] || continue
      [[ $m =~ ^[0-9]+$ ]] && [ $m -lt 512 ] && continue
      ex=$(readlink /proc/$p/exe 2> /dev/null) || ex=""; c=$(cat /proc/$p/comm 2> /dev/null)
      case $c in strata-dsv41|llama-server|ollama) ;; *) [ -n "$ex" ] || continue; ours_new $p "$ex" && continue;; esac
      echo "pid $p ($c, ${ex:-?}, $m$([[ $m =~ ^[0-9]+$ ]] && echo ' MiB'))"
    done | sort -u
}
desc() { local c; for c in $(pgrep -P $1 2> /dev/null); do echo $c; desc $c; done; }
kill_tree() { local p; [ -n "${1:-}" ] && kill -0 $1 2> /dev/null || return 0; for p in $(desc $1) $1; do kill -KILL $p 2> /dev/null; done; }
kerr_poll() {   # kerr_poll [TAG] (Karl 11-09) a kernel error -> this gap's programs are killed at once, and again at EVERY poll
  # while the marker exists, the running job's tree too; $O/kerr.seen marks it. The first poll that sees it writes "kstop
  # INFO ... during TAG" into gates.txt BEFORE anything is killed: every gate written from that line on is "seen at the stop"
  local p ex
  [ -e $KERR ] || return 0
  [ -e $O/kerr.seen ] || touch $O/kerr.seen
  mkdir $O/kerr.seen.d 2> /dev/null && echo "kstop INFO a kernel-error marker seen during ${1:-a step} [gsk $(date '+%m-%d %H:%M:%S')]" >> $G
  [ $ENDING = 0 ] || return 0   # (never during port_gap4.sh end: the daily starting there has B's binary)
  for p in $(our_exe_pids); do ex=$(readlink /proc/$p/exe 2> /dev/null) || continue; ours_new $p "$ex" && kill -KILL $p 2> /dev/null; done
  kill_tree "$JP"
  return 0
}
vmswap() {   # vmswap PID: its VmSwap in kB ("" when unreadable); (--mock: scratch/mock/vmswap.kB while that file exists)
  if [ $MOCK = 1 ] && [ -s $M/vmswap.kB ]; then cat $M/vmswap.kB; return 0; fi
  awk '/^VmSwap:/ {print $2}' /proc/$1/status 2> /dev/null
}
swapchk() {   # swapchk OUT: (the standing swap rule) every engine of this gap running now with VmSwap > 0 -> one line in OUT
  local p ex kb
  for p in $(our_exe_pids); do
    ex=$(readlink /proc/$p/exe 2> /dev/null) || continue; ours_new $p "$ex" || continue
    kb=$(vmswap $p); [[ $kb =~ ^[0-9]+$ ]] && [ $kb -gt 0 ] && echo "$(date +%T) pid $p (${ex##*/}) VmSwap $kb kB" >> $1
  done
  return 0
}
memchk() {   # memchk OUT LOWFILE: (the 12 GB floor) MemAvailable < 12 GB on 2 polls in a row -> one line in OUT
  local a; a=$(memav)
  if [ "${a:-99}" -lt $MEM_FLOOR_GB ]; then
    [ -e $2 ] && echo "$(date +%T) MemAvailable $a GB (< $MEM_FLOOR_GB GB, 2 polls in a row)" >> $1; touch $2
  else rm -f $2; fi
  return 0
}
gwatch() {   # gwatch FLAG OUT: every GW_S s while FLAG exists: the kernel poll, foreign GPU users >> OUT, VmSwap, MemAvailable
  local tg=$(basename ${2%.foreign}) sw=${2%.foreign}.swap mm=${2%.foreign}.mem
  while [ -e $1 ] && kill -0 $$ 2> /dev/null; do kerr_poll $tg; foreign | sed "s/^/$(date +%T) /" >> $2; swapchk $sw; memchk $mm $mm.low; kerr_poll $tg; sleep $GW_S; done
}
swp() {   # the system's swap-in / swap-out page counts (/proc/vmstat; --mock: scratch/mock/vmstat, else 0 0)
  if [ $MOCK = 1 ]; then [ -s $M/vmstat ] && awk '/^pswpin /{i=$2} /^pswpout /{o=$2} END{print i + 0, o + 0}' $M/vmstat || echo "0 0"; return 0; fi
  awk '/^pswpin /{i=$2} /^pswpout /{o=$2} END{print i, o}' /proc/vmstat
}
swused() { if [ $MOCK = 1 ]; then cat $M/swapused.MB 2> /dev/null || echo 0; return 0; fi; awk '/^SwapTotal/{t=$2} /^SwapFree/{f=$2} END{print int((t - f) / 1024)}' /proc/meminfo; }
kloop() {   # kloop FLAG: every KL_S s the kernel poll (apart from nvidia-smi) AND THE STANDING SWAP STREAKS (Karl 10-26 / 10-27,
  # work/ds41/tune/tunearm.sh swapcheck, the same counts at its ~2 s samples): swap-ins in 5 samples in a row while swap use is
  # not falling, >= 4 MB (1024 pages) in the streak -> FAIL; swap-outs in 5 samples in a row, >= 4 MB, after the step's first
  # swap-out episode (a new one after >= 15 quiet samples, ~30 s) -> FAIL; the first episode (a one-off push-out of other
  # programs' idle pages) is logged only ($FG/TAG.swapnote). A FAIL is one line in $FG/TAG.swap (wstop: swap_TAG FAIL)
  local tg=$(basename ${1%.watching}) f=${1%.watching} i0 o0 i1 o1 si so sw sp=0 busy=0 busyp=0 qo=99 nb=0 ob=0 obp=0 why
  read i0 o0 <<< "$(swp)"; sp=$(swused)   # ("not falling" against the swap use at the step's start, as tunearm.sh)
  while [ -e $1 ] && kill -0 $$ 2> /dev/null; do
    kerr_poll $tg
    read i1 o1 <<< "$(swp)"; si=$(( i1 - i0 )); so=$(( o1 - o0 )); i0=$i1; o0=$o1; sw=$(swused)
    if [ $si -gt 0 ] && [ $sw -ge $sp ]; then busy=$((busy + 1)); busyp=$((busyp + si)); else busy=0; busyp=0; fi
    sp=$sw
    if [ $so -gt 0 ]; then
      if [ $qo -ge 15 ]; then nb=$((nb + 1)); ob=0; obp=0; [ $nb = 1 ] && echo "$(date +%T) the step's first swap-out episode (a one-off push-out: logged only)" >> $f.swapnote; fi
      ob=$((ob + 1)); obp=$((obp + so)); qo=0
    else qo=$((qo + 1)); ob=0; obp=0; fi
    why=""
    if [ $busy -ge 5 ] && [ $busyp -ge 1024 ]; then why="swap-ins in $busy samples in a row, $((busyp * 4 / 1024)) MB (the standing streak rule)"
    elif [ $nb -ge 2 ] && [ $ob -ge 5 ] && [ $obp -ge 1024 ]; then why="swap-outs in $ob samples in a row after the first push-out (episode $nb), $((obp * 4 / 1024)) MB (the standing streak rule)"; fi
    [ -n "$why" ] && ! grep -qF "$why" $f.swap 2> /dev/null && echo "$(date +%T) $why" >> $f.swap
    sleep $KL_S
  done
}
gpu_clear() {   # gpu_clear NAME: no foreign GPU user and no leftover engine of this gap before the start (up to 60 s)
  local i f
  for i in $(seq $GPUCLEAR_N); do
    f=$(foreign; o_=$(ours_running | tr '\n' ' '); [ -n "$o_" ] && echo "this gap's own engine(s) still running: $o_")
    [ -z "$f" ] && return 0; sleep $GPUCLEAR_S
  done
  gate foreign_$1 FAIL "not started: $(echo "$f" | head -1) still after $(( GPUCLEAR_N * GPUCLEAR_S )) s"
  return 1
}
WGP=""; KGP=""
lim_s() { if [ $MOCK = 1 ] && [ -n "${MOCK_LIMIT_S:-}" ]; then echo $MOCK_LIMIT_S; else echo $(( $1 * 60 )); fi; }   # a limit in s
runwatch() {   # runwatch JOB SECONDS TAG: past SECONDS the job's whole tree is stopped by PID (kill_tree) and $FG/TAG.timeout marks it
  local j=$1 lim=$2 tg=$3 t0=$(date +%s)
  while kill -0 $j 2> /dev/null; do
    if [ $(( $(date +%s) - t0 )) -ge $lim ]; then
      echo "$(date +%T) $tg ran past its limit of $lim s: its tree (job $j) was stopped" > $FG/$tg.timeout; kill_tree $j; return 0
    fi
    sleep $RW_S
  done
}
RWP=""
rwstart() { runwatch $1 $(lim_s $2) $3 8>&- 9>&- < /dev/null & RWP=$!; }   # rwstart JOB LIMIT_MIN TAG
rwstop() { [ -n "$RWP" ] && { kill $RWP 2> /dev/null; wait $RWP 2> /dev/null; }; RWP=""; }
wstart() { rm -f $FG/$1.foreign $FG/$1.swap $FG/$1.swapnote $FG/$1.timeout $FG/$1.mem $FG/$1.mem.low; touch $FG/$1.watching; gwatch $FG/$1.watching $FG/$1.foreign 8>&- 9>&- < /dev/null & WGP=$!
  kloop $FG/$1.watching 8>&- 9>&- < /dev/null & KGP=$!; }
wreap() { local i; [ -n "${1:-}" ] || return 0; for i in $(seq 40); do kill -0 $1 2> /dev/null || { wait $1 2> /dev/null; return 0; }; sleep 1; done; kill $1 2> /dev/null; }   # (never blocks on a stuck nvidia-smi)
wstop() {    # a foreign GPU user = foreign_NAME FAIL; VmSwap > 0 = swap_NAME FAIL; MemAvailable < 12 GB twice = mem_NAME FAIL; the
  # time limit = timeout_NAME FAIL - each leaves the step out (INCOMPLETE, named)
  rm -f $FG/$1.watching; wreap "$WGP"; wreap "$KGP"; WGP=""; KGP=""
  [ -s $FG/$1.foreign ] && gate foreign_$1 FAIL "seen during $1 ($(wc -l < $FG/$1.foreign) sample(s)): $(head -1 $FG/$1.foreign | cut -c1-160) - left out"
  [ -s $FG/$1.timeout ] && gate timeout_$1 FAIL "$(head -1 $FG/$1.timeout | cut -c1-200) - left out"
  if [ -s $FG/$1.swap ]; then
    if grep -q 'VmSwap' $FG/$1.swap; then gate swap_$1 FAIL "VmSwap > 0 during $1: peak $(grep -o 'VmSwap [0-9]*' $FG/$1.swap | awk '$2 > m {m = $2} END {print m + 0}') kB ($(wc -l < $FG/$1.swap) line(s); $(head -1 $FG/$1.swap | cut -c1-120)) - left out (the standing swap rule)"
    else gate swap_$1 FAIL "during $1: $(head -1 $FG/$1.swap | cut -c1-160) - left out (the standing swap rule)"; fi
  fi
  [ -s $FG/$1.swapnote ] && gate info_swap_$1 INFO "$(head -1 $FG/$1.swapnote | cut -c1-160)"
  [ -s $FG/$1.mem ] && gate mem_$1 FAIL "$(head -1 $FG/$1.mem | cut -c1-160) during $1 - left out (the 12 GB floor)"
  return 0
}

# ---------------------------------------------------------------- the priority rule (Karl 11-09), its override
PRIOWHY=""
prio_note() { case $1 in *"PRIORITY OVERRIDDEN"*)
  [ -n "$(gst priority_override)" ] || { gate priority_override INFO "$(echo "$1" | tail -1 | cut -c1-300)"; say "  THE PRIORITY HOLD IS OVERRIDDEN (tmp/gate-p3soak-priority-done): the gap goes on"; };; esac; }
prio() {   # prio WHERE: 0 = go on; 1 = a find (PRIO=1: no new step, the gap ends cleanly) or one already made
  local out rc
  [ $PRIO = 1 ] && return 1
  out=$(afr priority --state $STATE --override $PRIO_DONE 2>&1); rc=$?
  case $rc in
    0) prio_note "$out"; return 0;;
    10) PRIO=1; PRIOWHY=$(echo "$out" | tail -1 | cut -c1-300)
        say "PRIORITY RULE before $1: $PRIOWHY - no new step; the gap ends (the daily back)"
        gate priority FAIL "before $1: $PRIOWHY"; return 1;;
    *) gate priority_$(echo "$1" | tr -c 'A-Za-z0-9\n' '_' | cut -c1-40) INFO "$(echo "$out" | tail -1 | cut -c1-200)"
       say "(the priority check before $1 could not read the watch state - going on; it reads it again before the next part)"
       return 0;;
  esac
}

# ---------------------------------------------------------------- one test server
left_out() { local k; for k in env fenv line fatal nf foreign void swap rc timeout mem; do [ "$(gst ${k}_$1)" = FAIL ] && return 0; done; return 1; }
srvrun() {   # srvrun ARM TAG CONFIG RECS CMD LIMIT_MIN: a fresh test server (with_server.sh: cold page cache, the memory guard, the
  # shared test lock; PAID_SEARCH_KIND=test, no run id: 0 paid calls), its engine's env checked (port0211_rules.py envcheck
  # --pins: the engine AND its parent server.py; soak_rules.py armenv: the binary's sha, the fetch / INSTR / fork / v2 /
  # v0.2.17-pin keys, the parent's --config, the engine's environment dumped to englog/TAG.env.json), then CMD; test_cleanup (a leftover
  # voids the start); the engine-log slice -> englog/TAG.englog; the fetch start line, the fatal lines, the client chain's rc,
  # the VmSwap / MemAvailable watch, a kernel check. 1 = not started
  local arm=$1 tag=$2 cfg=$3 recs=$4 cmd=$5 lim=$6 lab=$LP-$2 L off exe eo=$EL/$2.englog rcl rcn ash
  ok_to_go || { say "skipped $tag (the deadline, a kernel check or the priority rule)"; gate skip_$tag INFO "skipped (deadline / kernel / priority)"; return 1; }
  prio "the start $tag" || return 1
  gpu_clear $tag || { say "$tag NOT started (a foreign GPU user, or nvidia-smi not answering)"; return 1; }
  exe=$(exe_of $cfg); L=$(elog $cfg); mkdir -p $(dirname $L); touch $L; off=$(stat -c %s $L)
  case $arm in B) ash=$B_SHA;; P) ash=$P_SHA;; esac
  say "server $lab ($(basename $cfg))"
  # (the job in the background, JP set before the watch starts: a kernel error stops its whole tree at once)
  ( env PAID_SEARCH_KIND=test SRV_LOG_DIR=$SLOGDIR $LIB/with_server.sh $lab $cfg -- "$PY $RUE envcheck $exe $cfg --ngpu 2 --pins --gate env_$tag --gates $G && $PY $GR armenv $exe $cfg --sha $ash --dump $EL/$tag.env.json --gate fenv_$tag --gates $G$MOCKENV && ${cmd//@OFF@/$off}; echo \"$tag chain rc \$?\"" 8>&- 9>&- < /dev/null > $WSO/$tag.txt 2>&1 ) &
  JP=$!
  wstart $tag
  rwstart $JP $lim $tag
  wait $JP; JP=""
  rwstop
  kerr_check   # (a kernel error during the run: kfail is written before this start's own gates - they are "seen at the stop")
  grep -E "engine pid [0-9]+:|ENV CHECK|ARM ENV|ready|exited|refus|Error|GUARD|Traceback|chain rc|WARNING|seed [0-9]+|cold-|warm-|short|cold client|done:" $WSO/$tag.txt | cut -c1-300 >> $PRIV/summary-private.txt   # (the with_server lines stay private)
  wstop $tag
  test_cleanup $lab || gate void_$tag FAIL "the run left $CLEANED behind (stopped) - the start is left out"
  tail -c +$((off + 1)) $L > $eo
  fatalchk fatal_$tag $L $off $lab
  # (stage 1's rule) the fetch start line only when the start served: env_TAG is written by the chain, which with_server.sh
  # runs only after srv.sh said ready; a start that never served is left out by its rc_ / timeout_ / void_ gate
  [ -n "$(gst env_$tag)" ] && swr startline $eo --gate line_$tag --gates $G | tee -a $S
  rcl=$(grep -o "$tag chain rc [0-9]*" $WSO/$tag.txt | tail -1); rcn=${rcl##* }
  gate start_$tag INFO "${rcl:-no rc line}; $(nrecs $recs) client record(s)"
  [ -n "$rcl" ] && [ "$rcn" = 0 ] || gate rc_$tag FAIL "the client chain $([ -n "$rcl" ] && echo "ended rc $rcn" || echo 'wrote no rc line (the server did not start, or the run was stopped)') - the start is left out"
  gate pcie_$tag INFO "$(ru pcie $eo 2> /dev/null | cut -c1-160)"
  kc $tag
  return 0
}
nfchk() {   # nfchk TAG: the engine's #879 line ("non-finite logits (#879) ... DONE nonfinite"), the server's "became non-finite
  # (#879)" or any other non-finite line in the start's engine-log slice and its server log -> nf_TAG (none in 2B's 32 server logs)
  local sl n f
  sl=$(slog $LP-$1)
  n=$(gr logscan --kinds nonfinite $EL/$1.englog ${sl:+$sl:0} 2> /dev/null | head -1)   # (review 11-23, MUST: anchored, no text)
  case "$n" in "LOGSCAN 0") gate nf_$1 PASS "no #879 / non-finite status line in the engine-log slice and the server log";;
    "") gate nf_$1 FAIL "the status-line scan did not run";;
    *) gate nf_$1 FAIL "$n (the private files; no line copied)";; esac
}
# ---------------------------------------------------------------- refusals, the signal trap, the end
DRYREF=0
refuse() {   # refuse busy|hard WHY - before the gap, nothing changed. busy: exit 1 (the starter retries); hard: an alert, exit 6
  if [ $DRY = 1 ]; then DRYREF=$((DRYREF + 1)); say "DRY RUN: the real run would REFUSE ($1) here: $2"; return 1; fi
  echo "not started ($1): $2 - nothing changed" > $O/result.txt
  say "NOT STARTED ($1): $2 - nothing changed"
  if [ "$1" = hard ]; then
    notes_line "not started: $2 - nothing changed"
    alert "v0.2.17 P3 soak not started" "$(echo "$2" | cut -c1-120); nothing changed"; exit 6
  fi
  exit 1
}
hold() {   # the priority rule before the gap: final (exit 8), an alert, nothing changed
  if [ $DRY = 1 ]; then DRYREF=$((DRYREF + 1)); say "DRY RUN: the real run would be HELD by the priority rule here: $1"; return 1; fi
  echo "HELD by the priority rule (Karl 11-09), before the gap: $1 - nothing changed; the day-one work goes first (override: tmp/gate-p3soak-priority-done with a dated reason line, only on Karl's word)" > $O/result.txt
  say "HELD (priority rule): $1 - nothing changed"
  notes_line "HELD by the priority rule before the gap: $1 - nothing changed; day-one work first"
  alert "v0.2.17 P3 soak held" "open Qwen4 Flash weights were found: the day-one work goes first; the gap did not start"
  exit 8
}
on_signal() {   # stopped from outside: result.txt, the NOTES line and the alert FIRST (a 90-s systemd stop timeout must not lose
  # them), then the test server and this gap's leftovers (never during port_gap4.sh end; never an engine from before the gap)
  trap - TERM INT HUP
  say "SIGNAL: the driver was stopped"
  wdg_stop
  kill_tree "$JP"
  local st
  if [ $ENDING = 1 ]; then
    st="the driver was stopped while port_gap4.sh end was running: do NOT run end a second time blindly - check first whether 8080 serves the daily, whether tmp/port-gap.lockpid and the research-queue hold are gone"
  elif [ $GAPOPEN = 1 ]; then
    st="the gap may still be open (tmp/port-gap.lockpid): close it with work/r22/port_gap4.sh end"
  elif grep -q '^gapend ' $G 2> /dev/null; then
    st="the gap had already closed (port_gap4.sh end had run; the stop came during the CPU checks after it - rerun soak_rules.py decide)"
  else
    st="the gap was not open"
    if grep -qF "$HOLDTAG" $HOLD 2> /dev/null; then
      if [ -s $LOCKPID ] && kill -0 "$(cat $LOCKPID)" 2> /dev/null; then st="the gap may have opened as it was stopped (lock held): close it with work/r22/port_gap4.sh end"; GAPOPEN=1
      else rm -f $HOLD; st="the gap was not open (this gap's research-queue hold lifted)"; fi
    fi
  fi
  local l80="8080 is NOT listening"; ss -H -ltn "( sport = :8080 )" 2> /dev/null | grep -q . && l80="8080 is listening"
  st="$st; $l80"
  echo "INTERRUPTED: $st; nothing switched" > $O/result.txt
  say "INTERRUPTED: $st"
  notes_line "INTERRUPTED: $st; nothing switched"
  alert "v0.2.17 P3 soak interrupted" "the driver was stopped; $( [ $ENDING = 1 ] && echo 'during the end: check 8080 before anything else' || { [ $GAPOPEN = 1 ] && echo 'the gap may still be open' || { grep -q '^gapend ' $G 2> /dev/null && echo 'the gap had already closed' || echo 'the gap was not open'; }; }); $l80"
  if [ $GAPOPEN = 1 ] && [ $ENDING = 0 ] && [ $T0T -gt 0 ]; then test_cleanup "$LP-" || true; lock_sweep; fi
  exit 7
}
finish() { wdg_stop; echo "$1" > $O/result.txt; say "RESULT: $1"; notes_line "$1"; exit $2; }
answers8080() {   # 8080 listens AND its /health answers within 5 s with "loaded": true (strata-ensure's own readiness test)
  if [ $MOCK = 1 ]; then [ "${MOCK_8080_DOWN:-0}" = 0 ]; return; fi
  ss -H -ltn "( sport = :8080 )" 2> /dev/null | grep -q . && curl -s -m 5 http://127.0.0.1:8080/health 8>&- 9>&- < /dev/null 2> /dev/null | grep -q '"loaded": *true'
}
wait_kwatch() {   # after a kernel error: wait until kwatch has exited (its one stop done), at most 25 s, before probing 8080
  [ $MOCK = 1 ] && return 0
  local i kp; kp=$(cat $WS/tmp/r19/kwatch.pid 2> /dev/null)
  for i in $(seq 1 25); do { [ -n "$kp" ] && kill -0 "$kp" 2> /dev/null; } || return 0; sleep 1; done
}
d8080() { [ -e $KERR ] && wait_kwatch; answers8080 && echo "the daily back on 8080 (it answers now)" || echo "8080 may be down (kwatch stops every engine on a kernel error): check 8080"; }
end_gap() {   # the lock sweep, then port_gap4.sh end, once (the daily back on 8080: nothing of it changed)
  [ $GAPOPEN = 1 ] || return 0
  gate gapend INFO "the gap's steps ended $(( ($(date +%s) - T0) / 60 )) min after the open (the gates after this line are the end's and the CPU checks')"
  if [ $KFAIL = 1 ]; then   # (Karl 11-09: any new Xid or kernel error -> stop at once, the daily back, an alert; kwatch NOT cleared)
    say "KERNEL ERROR during the gap: stopping and bringing the daily back; kwatch is not cleared"
    [ -e $KERR ] && head -c 300 $KERR | sed 's/^/  /' | tee -a $S > /dev/null
    lock_sweep
    ENDING=1
    if $KR/port_gap4.sh end 8>&- 9>&- < /dev/null 2>&1 | tee -a $S; then
      ENDING=0; GAPOPEN=0
      alert "v0.2.17 P3 soak stopped: kernel error" "a kernel error during the P3 soak; it stopped at once; $(d8080); kwatch not cleared"
    else   # (ENDING stays 1: end has run and failed; no second end, no cleanup)
      alert "v0.2.17 P3 soak: kernel error, 8080 not back" "a kernel error during the P3 soak and port_gap4 end failed: 8080 and the research queue need a look"
    fi
    after_gap
    finish "KERNEL ERROR during the gap - stopped at once, $([ $GAPOPEN = 0 ] && d8080 || echo '8080 NOT back (port_gap4.sh end failed)'); kwatch not cleared; partial results in decision.txt: $(cat $O/result-line.txt 2> /dev/null)" 3
  fi
  lock_sweep
  say "port_gap4.sh end: the daily back on 8080 - nothing switched"
  ENDING=1
  if ! $KR/port_gap4.sh end 8>&- 9>&- < /dev/null 2>&1 | tee -a $S; then
    say "port_gap4.sh end FAILED: 8080 and the research queue need a look"
    alert "v0.2.17 P3 soak: 8080 not back" "port_gap4 end failed after the P3 soak; 8080 and the research queue need a look"
    after_gap
    finish "port_gap4.sh end FAILED - 8080 and the research queue need a look; the results are in decision.txt: $(cat $O/result-line.txt 2> /dev/null)" 4
  fi
  ENDING=0; GAPOPEN=0
}
ww_check() {   # ww_check MINUTES: Karl's working window AND weekday 07:00-18:00 (or Karl's 11-19 22:30 open night: KARL_NIGHT_1119) for MINUTES from now; no = busy (the starter retries)
  local out rc
  out=$(gr window $1 2>&1); rc=$?
  say "  $(echo "$out" | tail -1 | cut -c1-300)"
  [ $rc = 0 ] && return 0
  refuse busy "$(echo "$out" | tail -1 | cut -c1-200)"
}

# ---------------------------------------------------------------- the soak's own end checks (CPU, after the end)
after_gap() {   # CPU only, nice 19, after the end: the decision (soak_rules.py decide: aggregates only into OUTDIR)
  [ $MOCK = 1 ] && [ -n "${MOCK_AFTER_SLEEP:-}" ] && { say "(mock) after_gap sleeps $MOCK_AFTER_SLEEP s"; sleep $MOCK_AFTER_SLEEP; }
  [ -e $EL/SOAK.englog ] && nfchk SOAK
  gr decide $O --priv $PRIV --quiet > $O/decide.out 2>&1 || say "soak_rules.py decide failed - rerun it by hand ($PY $GR decide $O --priv $PRIV): $(tail -1 $O/decide.out)"
  [ -f $O/decision.txt ] && tee -a $S < $O/decision.txt > /dev/null
  return 0
}

# ================================================================ 0 before the gap (no GPU; 8080 untouched)
: > $G
[ -n "$PREV" ] && say "an earlier attempt's outputs moved to $PREV"
say "v0.2.17 P3 SOAK (work/r26/gate-p3soak/gap-soak.sh; Karl 11-23 20:00): P3 as served + STRATA_DEBUG=1 (the one named deviation) under $SOAK_MIN min of replayed real traffic on 8081 (the B1 corpus + the seeded six + R2, pictures, cold prompts to 200K + follow-ups, tool calls), the minute watcher stopping at the first failure; private outputs under $PRIV; measurements only, nothing switches"
ww_check $(( PRE_MIN + MAXM + WORST_OVER ))
build_active() { local u; if [ $MOCK = 1 ]; then [ "${MOCK_BUILD_ACTIVE:-0}" = 1 ]; return; fi; for u in $BUILD_UNITS; do systemctl --user is-active -q $u 2> /dev/null && return 0; done; return 1; }
build_active && refuse busy "a build unit ($BUILD_UNITS) is still active"
hold_foreign() {   # the research queue held by someone else (the dry run only tests the file's existence: it never reads it)
  [ $DRY = 1 ] && { [ -e $HOLD ] && say "  (dry run) the research-queue hold file exists - not read in the dry run; the real run checks whose it is"; return 1; }
  [ -e $HOLD ] && ! grep -qF "$HOLDTAG" $HOLD 2> /dev/null; }
hold_foreign && refuse busy "the research queue is held by someone else (bench2.hold: $(head -c 120 $HOLD 2> /dev/null | tr '\n' ' '))"
PR=$(afr priority --state $STATE --override $PRIO_DONE); PRC=$?; say "  $PR"
case $PRC in 0) prio_note "$PR";; 10) hold "$(echo "$PR" | cut -c1-300)";; *) refuse busy "the priority rule cannot be checked: $PR";; esac
if [ $MOCK = 0 ] && [ $DRY = 0 ]; then
  systemctl --user is-active -q post-p5-chain 2> /dev/null && refuse busy "the post-Phase-5 chain is still running"
  preflight
fi
if [ $MOCK = 0 ]; then
  for f in $GR $MK $SOAK $SWR $AFR $RU $CRF $R24R $B1ARM $WS/work/r24/gaps/corpus_client.py $WS/work/r23/confirm-0213/confirm_client.py \
           $WS/work/r26/gate-0217p3f/prompt_client.py $WS/work/r22/toolrecovery/toolrecovery_live.py $WS/work/r26/gate-0217p3c/pic_client.py \
           $KR/port_gap4.sh $LIB/with_server.sh $LIB/kcheck.sh $SRVSH $STOPMON $NOTE $W17/terminal/serve/server.py $P3 $GGUF \
           $WS/tmp/r24-b1-private/corpus/b1-corpus-1113.jsonl $WS/work/r24/schedule/workwin.py; do
    [ -f $f ] || refuse hard "missing: $f"
  done
  [ -d $MTPRT ] || refuse hard "missing the MTP folder $MTPRT"
  [ -x $EAF/strata ] && [ "$(sha12 $EAF/strata)" = $B_SHA ] || refuse hard "engine-r23afetch is not the daily's binary ($B_SHA)"
  [ -x $NEWR ] || refuse hard "P3's own picture reader $NEWR is missing"
  if [ ! -x $E2/strata ]; then refuse hard "engine-r26p0217s2/strata is missing"
  else
    P_SHA=$(sha12 $E2/strata)
    [ "$P_SHA" = "$P_WANT" ] && [ "$(cut -c1-12 $E2/SHA256 2> /dev/null)" = "$P_SHA" ] || refuse hard "engine-r26p0217s2 is not the build P3 names ($P_WANT; now $P_SHA)"
  fi
  [ "$(sha12 $P3)" = $P3SHA ] || refuse hard "configs/P028x.json.p3-1123 is not P3 ($P3SHA)"
  grep -qE "^SERVED_KNOWN=\"[^\"]*$B_SHA" $KR/port_gap4.sh || refuse hard "work/r22/port_gap4.sh does not know the daily's engine $B_SHA"
  free=$(df --output=avail -B1G $WS/results | tail -1 | tr -d ' ')
  [ "${free:-0}" -ge $FREE_GB ] || refuse hard "only ${free} GB free on results/ (the floor is $FREE_GB GB)"
  [ "$(memav)" -ge $MEM_FLOOR_GB ] || refuse busy "MemAvailable $(memav) GB is under the $MEM_FLOOR_GB GB floor"
  say "  files, engines (the daily $B_SHA, P3's $P_SHA), P3's file and port_gap4.sh checked"
else
  [ "${MOCK_P_MISSING:-0}" = 1 ] && refuse hard "engine-r26p0217s2/strata is missing (mock)"
  P_SHA=${MOCK_P_SHA:-abcdefabcdef}
fi
[ $DRY = 1 ] && [ -z "$P_SHA" ] && P_SHA=000000000000
ST_=$O/selftest-rules; [ $DRY = 1 ] && ST_=$GD/scratch/selftest-dry
if [ $MOCK = 0 ] || [ "${MOCK_SELFTEST:-0}" = 1 ]; then
  gr selftest $ST_ > $O/selftest-rules.out 2>&1 || refuse hard "soak_rules.py selftest failed ($(tail -1 $O/selftest-rules.out | cut -c1-160))"
  say "  $(tail -1 $O/selftest-rules.out)"; rm -rf $ST_
fi
# -- the arm, the plans, the frozen rules
MC=$(nice -n 19 $PY $MK make $CF --log $PRIV/engine-soak.log ${MOCK_P3:+--src $MOCK_P3} $NOSHA 8>&- 9>&- < /dev/null 2>&1 | tail -1); say "  $MC"
gr cfgcheck $CF/P3.json --served ${MOCK_P3:-$P3} --priv $PRIV $NOSHA --gate cfg --gates $G | tee -a $S
[ "$(gst cfg)" = PASS ] || refuse hard "the arm does not check out: $(grep '^cfg ' $G | tail -1 | cut -d' ' -f3- | cut -c1-200)"
if [ $MOCK = 1 ]; then cp $M/reqplan.json $PLAN; cp $M/corpusplan.json $CPLAN; gate reqplan PASS "(mock) the seeded six"; gate cplan PASS "(mock) the corpus plan"
else
  RP=$(nice -n 19 $PY $CRF plan $PLAN --gate reqplan --gates $G 8>&- 9>&- < /dev/null 2>&1 | tail -1); say "  request plan: $(echo "$RP" | cut -c1-300)"
  CP=$(nice -n 19 $PY $R24R corpusplan $B1ARM full $CPLAN --gate cplan --gates $G 8>&- 9>&- < /dev/null 2>&1 | tail -1); say "  corpus plan: $(echo "$CP" | cut -c1-300)"
fi
[ "$(gst reqplan)" = PASS ] || refuse hard "the request plan (the seeded six) could not be made: $(grep '^reqplan ' $G | tail -1 | cut -c1-200)"
[ "$(gst cplan)" = PASS ] || refuse hard "the corpus plan could not be made: $(grep '^cplan ' $G | tail -1 | cut -c1-200)"
gr rules $O/rules.txt | sed 's/^/  /' | tee -a $S
say "  estimate: ~4.7 h with 8080 down (open ~2, the soak $SOAK_MIN min - a step still running at its end is cut -, the end ~2); deadline $MAXM min; 8080 down $((MAXM + WORST_OVER)) min at most"
if [ $DRY = 1 ]; then
  say "DRY RUN: would check that no other gap / test lock / model server but the daily ($B_SHA) / 8081 listener is there, the card map against nvidia-smi, that the kernel-log watcher runs, a kernel check, and the window for $((MAXM + WORST_OVER)) min"
  say "DRY RUN: the gap would now run:"
  say "  GAP_MAX_MIN=$((MAXM + WORST_OVER)) PG_MAY_START='soak_rules.py window $((MAXM + WORST_OVER))' $KR/port_gap4.sh begin \"$HOLDTAG: ...\"; the watchdog (open past the deadline + $((WORST_OVER + 5)) min -> an alert); the priority rule; deadline $MAXM min"
  say "  2 THE SOAK: SRV_LOG_DIR=$SLOGDIR with_server.sh $LP-SOAK $CF/P3.json -- \"envcheck --ngpu 2 --pins && armenv --sha $P_SHA --dump $EL/SOAK.env.json && soak_client.py run http://127.0.0.1:8081 $SK --priv $PRIV --cfg $CF/P3.json --minutes $SOAK_MIN --label $LP-SOAK --plan $PLAN --corpus-plan $CPLAN --slog-dir $SLOGDIR --flags $FG --tag SOAK\" (limit $SOAK_LIM min; the watch: foreign GPU users, the swap rule, the 12 GB floor, the kernel poll)"
  say "  3 the lock sweep; port_gap4.sh end; the kernel check after; soak_rules.py decide $O --priv $PRIV (SOAK PASS / FAIL / NOT DECIDED); NOTES line; ntfy note; a critical alert on SOAK FAIL"
  say "DRY RUN done: $DRYREF refusal(s) would stop the real run now"
  exit 0
fi
# -- right before the gap: the busy checks again, the kernel, the window
preflight
if [ $MOCK = 0 ]; then
  [ -f $WS/tmp/r19/kwatch.pid ] && kill -0 "$(cat $WS/tmp/r19/kwatch.pid)" 2> /dev/null || refuse hard "the kernel-log watcher is not running"
  [ -e $KERR ] && refuse hard "a kernel-error marker is present (tmp/r19/KERNEL_ERROR): Karl clears kwatch"
  $LIB/kcheck.sh gsk-pre > /dev/null 8>&- 9>&- < /dev/null || refuse hard "a kernel check fails before the gap"
else
  [ -e $KERR ] && refuse hard "a kernel-error marker is present (mock)"
fi
build_active && refuse busy "a build unit ($BUILD_UNITS) is active again"
hold_foreign && refuse busy "the research queue is held by someone else (bench2.hold: $(head -c 120 $HOLD 2> /dev/null | tr '\n' ' '))"
PR=$(afr priority --state $STATE --override $PRIO_DONE); PRC=$?
case $PRC in 0) prio_note "$PR";; 10) hold "$(echo "$PR" | cut -c1-300)";; *) refuse busy "the priority rule cannot be checked: $PR";; esac
ww_check $((MAXM + WORST_OVER))   # (the gap's worst case must end inside the window - right before port_gap4.sh begin)
trap on_signal TERM INT HUP
# ================================================================ 1 the gap
# (begin can wait without limit - a research run, the quiet window, Steam - so the window is asked again INSIDE begin, right
# before it takes the lock and stops 8080: PG_MAY_START; its "no" = begin's exit 75, its own hold lifted, 8080 untouched)
GAP_MAX_MIN=$((MAXM + WORST_OVER)) PG_MAY_START="$PY $GR window $((MAXM + WORST_OVER))" \
  $KR/port_gap4.sh begin "$HOLDTAG: P3 as served (+ STRATA_DEBUG=1) under ~4.5 h of replayed real traffic on 8081 (measurements only, nothing switches)" 8>&- 9>&- < /dev/null 2>&1 | tee -a $S; BRC=${PIPESTATUS[0]}
if ! { [ -s $LOCKPID ] && kill -0 "$(cat $LOCKPID)" 2> /dev/null; }; then
  grep -qF "$HOLDTAG" $HOLD 2> /dev/null && rm -f $HOLD
  [ "$BRC" = 75 ] && refuse busy "outside the working window: it closed while port_gap4.sh begin waited (checked right before the lock; 8080 untouched, nothing measured)"
  refuse busy "the gap did not open (our hold removed)"
fi
GAPOPEN=1; T0=$(date +%s); T0T=$(uptk); DEADLINE=$(( T0 + MAXM * 60 ))
PRE=$( { for x in $ENGNAMES; do pgrep -x $x; done; } | sort -un | tr '\n' ' ')   # (never this gap's to stop)
echo "$T0 $(date -Is)" > $O/t0.txt
[ -n "$PRE" ] && say "engine processes running as the gap opened (8080's, stopping; never stopped by this gap): $(pre_alive)"
if [ $MOCK = 0 ]; then   # the watchdog: still open past the deadline + WORST_OVER + 5 min -> one critical alert (a hang the deadline cannot cut)
  ( exec 8>&- 9>&- < /dev/null > /dev/null 2>&1; sleep $(( (MAXM + WORST_OVER + 5) * 60 )); kill -0 $$ 2> /dev/null && [ -s $LOCKPID ] && kill -0 "$(cat $LOCKPID)" 2> /dev/null \
      && notify-send -a "Strata gaps" -u critical "v0.2.17 P3 soak overrun" "the P3 soak is still open $((WORST_OVER + 5)) min past its deadline (past its worst case): 8080 may be down" ) &   # (gate 2A's review LOW 3)
  WDG=$!
elif [ -n "${MOCK_WDG_S:-}" ]; then
  ( exec 8>&- 9>&- < /dev/null > /dev/null 2>&1; sleep $MOCK_WDG_S; kill -0 $$ 2> /dev/null && [ -s $LOCKPID ] && kill -0 "$(cat $LOCKPID)" 2> /dev/null \
      && echo "mock watchdog: the gap is still open past its deadline" >> $M/wdg.log ) &
  WDG=$!
fi
if [ $MOCK = 0 ]; then for i in $(seq 60); do [ -z "$(engines_left)" ] && [ "$(memav)" -ge 40 ] && break; sleep 2; done; fi
say "8080 down: engines left:$(engines_left | sed 's/^/ /;s/^ $/ none/') MemAvailable $(memav) GB; deadline $(date -d @$DEADLINE '+%H:%M') ($MAXM min)"
kc open || { end_gap; }
if [ -n "$(engines_left)" ]; then
  EL5="$(engines_left)"; PA=$(pre_alive)
  say "engine processes still running 120 s after 8080 stopped: $EL5 - nothing run; from before the gap (left alone, never killed): ${PA:-none}"
  gate skip_all INFO "engines left after 8080 stopped"
  end_gap
  finish "not run: engines still running after 8080 stopped ($EL5; from before the gap, left alone: ${PA:-none}); nothing measured, the daily back" 5
fi
prio "the first step (the gap had waited in port_gap4.sh begin)"

# ---- 2 THE SOAK: one long P3 test server on 8081; soak_client.py drives the traffic and stops at the first failure
if [ $KFAIL = 0 ] && prio "the soak"; then
  say "2 THE SOAK: P3 (+ STRATA_DEBUG=1) for $SOAK_MIN min of traffic (limit $SOAK_LIM min), the minute watcher on"
  srvrun P SOAK $CF/P3.json "$SK/steps.jsonl" "$PY $SOAK run http://127.0.0.1:8081 $SK --priv $PRIV --cfg $CF/P3.json --minutes $SOAK_MIN --label $LP-SOAK --plan $PLAN --corpus-plan $CPLAN --slog-dir $SLOGDIR --flags $FG --tag SOAK$SOAKX" $SOAK_LIM || true
  [ -s $SK/failure.json ] && gate soak_failure FAIL "$($P -I -c "import json, sys; f = json.load(open(sys.argv[1])); print(f'minute {f[\"minute\"]}: {f[\"check\"]} - {f[\"detail\"]}')" $SK/failure.json | cut -c1-300)"
  [ -s $SK/soak.json ] && gate soak_end INFO "$($P -I -c "import json, sys; s = json.load(open(sys.argv[1])); print(f'{s[\"cycles\"]} cycle(s), {s[\"minutes\"]} of {s[\"planned_minutes\"]} min, {s[\"polls\"]} polls')" $SK/soak.json)"
fi
# ---- 6 the lock sweep, the daily back, the decision
DOWN_WORK=$(( ($(date +%s) - T0) / 60 ))
say "the gap's work took $DOWN_WORK min (deadline $MAXM)"
kerr_check   # (a kernel error after the last step: kfail, and end_gap takes the kernel-error path - exit 3)
end_gap
DOWN=$(( ($(date +%s) - T0) / 60 ))
KA=ok; KWHY=""
[ -e $KERR ] && { KA=FAILED; KWHY="kwatch's marker appeared during port_gap4.sh end: $(head -c 120 $KERR | tr '\n' ' ')"; }
$LIB/kcheck.sh gsk-after > /dev/null 8>&- 9>&- < /dev/null || { KA=FAILED; KWHY="${KWHY:+$KWHY; }the kernel check after the daily came back failed (see kwatch.log)"; }
[ $KA = ok ] && gate kcheck_after PASS "the kernel check after the daily came back" || gate kcheck_after FAIL "$KWHY"
say "8080 was down for about $DOWN min; kernel check after the gap: $KA"
[ $KA = ok ] || alert "v0.2.17 P3 soak: kernel error after the steps" "$KWHY; $(d8080); kwatch not cleared"
after_gap
RL=$(cat $O/result-line.txt 2> /dev/null || echo "decision missing - rerun soak_rules.py decide")
case "$RL" in "SOAK FAIL"*) alert "v0.2.17 P3 soak FAILED" "$(echo "$RL" | cut -c1-200) - it holds the switch; the daily is back";; esac
if [ $KA != ok ]; then
  finish "KERNEL ERROR after the gap's steps ($KWHY) - $(d8080) ($DOWN min after the open), kwatch not cleared, nothing switched; the results: $RL" 3
fi
if [ $PRIO = 1 ]; then
  alert "v0.2.17 P3 soak stopped" "open Qwen4 Flash weights were found during the gap: it ended early, the daily is back; the day-one work goes first"
  finish "STOPPED by the priority rule (Karl 11-09: day-one work first; $PRIOWHY); the daily back after $DOWN min, nothing switched; what ran: $RL" 8
fi
NT=$(printf '%s | %s' "$(sed -n 1p $O/verdict.txt 2> /dev/null)" "$(sed -n 2p $O/verdict.txt 2> /dev/null)")
note "v0.2.17 P3 soak done" "$(echo "$NT" | cut -c1-160) (8080 back after $DOWN min; nothing switched)"   # (ntfy cuts at 160)
finish "DONE (measurements only, nothing switched; 8080 down $DOWN min; kernel check after: $KA): $RL" 0

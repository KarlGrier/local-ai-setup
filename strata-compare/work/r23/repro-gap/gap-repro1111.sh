#!/bin/bash
# gap-repro1111.sh - r23 (written 2026-11-11 at the desk, NOT RUN; only --dry-run and the --mock test ran): THE REPRO GAP,
# DESIGN B (results/r23/port-0213/REPRO-1111.txt section 7). Karl 11-11: "Gap: design B, low priority, when convenient (it
# confirms the explanation, including the lookup-drafter suspect). Not A." and "Don't pin anything on the daily; keep it
# adaptive." His rule: the test form must repeat exactly (exact7, long40); "Identical outputs on the live 8080 are NOT
# required." So this gap only CONFIRMS (or not) the desk explanation; it changes nothing. The rules, frozen into the gap's
# rules.txt before the gap opens: work/r23/repro-gap/repro_rules.py's docstring (THE STEPS, THE READINGS, THE STEP VERDICT,
# THE PREDICTIONS, THE EXPLANATION); the configs: make_configs_repro.py (written at run time into the gap's configs/ from the
# baseline gate's B.json = the daily's test form); the client: work/r23/confirm-0213/confirm_client.py, run unchanged. The
# machinery is the confirmation gap's (work/r23/confirm-0213/gap-confirm0213.sh, a fresh review 11-10): the starts with
# their env / arm / start-line checks, the kernel-error stop, the Qwen4 priority rule, port_gap4.sh begin / end, the lock
# sweep, the per-run time limits, the VmSwap watch, the foreign-GPU-user check, the pid file, the signal trap, the watchdog,
# --dry-run, --mock. MEASUREMENTS ONLY: 8080 stays the daily, nothing switches, nothing is built or pinned, no config of the
# served setup changes. Started by work/r23/repro-gap/repro-start.sh (a user unit) as a snapshot copy; every path absolute.
# Usage: gap-repro1111.sh [--dry-run | --mock]; any other argument: nothing runs (exit 2). One instance at a time
# (tmp/repro1111.driver.pid: a second one exits 9 before it touches anything).
#   0 BEFORE THE GAP (no GPU; 8080 untouched). It REFUSES (nothing changed) - exit 1 = busy (the starter retries), exit 6 =
#     a hard refusal (an alert), exit 8 = HELD by the priority rule (final, an alert) - unless:
#     - the research queue is not held by anyone else; THE PRIORITY RULE (Karl 11-09; afetch_rules.py priority): no open
#       Qwen4 Flash weights, or tmp/repro1111-priority-done has a dated reason line (Karl's word only); the post-Phase-5
#       chain, the gate unit gate0213 and the confirmation unit confirm0213 are not running; no other gap, no held test
#       lock, no model server but 8080's daily (153ce47d3ef0), nothing on 8081; nvidia-smi answers within 20 s;
#     - the files are there; engine-r23afetch = 153ce47d3ef0 = its SHA256 file, its SOURCE names r23-adaptfetch f381bfdf5;
#       port_gap4.sh knows 153ce47d3ef0; >= 10 GB free;
#     - repro_rules.py's selftest passes; make_configs_repro.py make + check (D DP DPS DPX: B.json = the daily's test form
#       now, D = C2's arm, each step's args / env, the names and their effects in the engine source at its build commit);
#       the request plan (repro_rules.py plan: the confirmation's 4 bodies rebuilt, their sha256); the rules frozen into
#       rules.txt - all BEFORE the gap opens;
#     - right before the gap: the busy checks again, the kernel-log watcher runs, no kernel-error marker, a kernel check.
#   1 port_gap4.sh begin (the research queue held after its running question, the test lock, 8080 down); the engines gone
#     and MemAvailable >= 40 GB (120 s at most; engines still there: the gap ends, exit 5 - named, never killed); PRE = the
#     engine processes running as the gap opened (never stopped by this gap); a kernel check; the watchdog; the priority rule
#   2 THE STEPS (Design B, REPRO-1111 section 7: "D -> DP -> DPS -> (only if DPS does not repeat) DPX"): B1 D (as served),
#     B2 DP (--pcie-frac 0.40) and B3 DPS (+ --suffix-draft 0) run whatever B1 / B2 read (a B1 that repeats "repeated on this
#     draw": still run DP); B4 DPX (+ --adapt-swaps 0 + STRATA_IQ_MT_MIN=1) only when a B3 like pair differed. Each step = 3
#     fresh test servers (with_server.sh + confirm_client.py --set main: think-s1, code-s1, R1-s1, R4-s1, seeded), then (CPU,
#     seconds) repro_rules.py step: exit 12 (B1 only: its 3 clean starts drew 3 schedules) -> ONE 4th start D4, then read
#     again; 13 (2+ evidence FAILs in the step) -> no further step; after B3 only exit 14 (a like pair differed) runs B4;
#     every other exit goes on to the next step (B2, B3). Every start: port0211_rules.py
#     envcheck --ngpu 2 --pins, the arm check (switch_rules.py armenv --arm B), the argv (repro_rules.py argcheck), the start
#     lines (repro_rules.py startline), the fatal-line check, no foreign GPU user before / during it, THE SWAP RULE (VmSwap
#     of this gap's engines every GW_S s; > 0 = swap_TAG FAIL), the client chain's rc (rc_TAG), its time limit (timeout_TAG),
#     test_cleanup (void_TAG), the share schedule (INFO), a kernel check
#   EVERY START has a time limit (RP_LIM 4 min, ~2x its expected 1.9): past it, its tree is stopped by PID, timeout_TAG FAIL
#     (left out), the gap goes on. A start begins only if its minimum (RP_MIN 3 min) fits before the deadline.
#   3 kerr_check; the gapend line; the lock sweep, port_gap4.sh end (the daily back), a kernel check (failing, or kwatch's
#     marker during the end: kcheck_after FAIL, exit 3 after the decision); then (CPU, nice 19) repro_rules.py decide ->
#     verdict.txt (one line per step B1..B4 + the EXPLANATION line) / decision.txt / .json; result.txt, a NOTES.md line, a
#     non-urgent ntfy note. NOTHING SWITCHES.
# The priority rule is checked again before each start: a find stops new starts, the decision is written on what ran and
# the gap ends cleanly (8080 back): exit 8 and an alert.
# TIME with 8080 down (the confirmation's 11-10 timings: ~57 s a start of load / page-cache eviction / monitor / stop /
# checks; the requests think-s1 ~9.5 s, code-s1 ~3.1, R1-s1 ~30, R4-s1 ~10, the client's body build and waits ~4): a start
# ~1.9 min; open ~1, the end ~1-2 -> B1 + B2 + B3 (the usual run) ~19-21 min; with B4 ~25-27; + ~2 when B1 adds its 4th
# start; ~7-9 / ~13-15 when the gap stops after B1 / B2 (the exit-13 stop, a stop, the deadline). Deadline RP_MAX_MIN (default 32) minutes after the gap opens for any new start. WORST CASE ~45 min with 8080
# down (GAP_MAX_MIN): the deadline + the longest overrun of a start begun inside its minimum (4 - 3 = 1) + the lock sweep and
# port_gap4.sh end ~8 + the open's wait ~2 + slack.
# THE KERNEL-ERROR POLICY (Karl 11-09): any new Xid or kernel error (kwatch's tmp/r19/KERNEL_ERROR, polled every 2 s while a
# test engine runs: this gap's engines - and the running job's tree - are killed at once, and again at every poll while the
# marker exists; checked before every step; or a kernel check failing) stops the gap at once: the lock sweep, port_gap4.sh end
# (the daily back), a critical alert, the result "KERNEL ERROR during the gap - stopped at once, ...", exit 3. kwatch is NOT
# cleared. The first poll that sees the marker writes a "kstop" line into gates.txt before it kills anything; every step
# that ran is then NOT DECIDED (stopped).
# Exit 0 done (verdict.txt / decision.txt), 1 busy (refused, nothing changed), 2 a bad argument, 3 a kernel error / kernel
# check failure, 4 port_gap4.sh end failed, 5 not run: engines still running after 8080 stopped (only when port_gap4.sh end
# can still bring 8080 back), 6 hard refusal (alert), 7 stopped by a signal (alert), 8 the priority rule, 9 another instance.
# --dry-run: the pre-gap checks that read only (a refusal is printed and the plan goes on), the rules' selftest, the configs,
# the plan and the frozen rules (all under work/r23/repro-gap/scratch/), then the plan of every command, printed; no lock, no
# GPU query, no kernel check, no port_gap4, no request to any port.
# --mock: (work/r23/repro-gap/gap-mock-test.sh only) every tool a stub under work/r23/repro-gap/scratch/mock; the rules run
# for real on the stubs' outputs and the stored data; never kills a real process, never queries the GPU (nvidia-smi is a
# stub), writes no NOTES.md / alert / ntfy. MOCK_* variables steer the stubs.
set -u -o pipefail
exec 8>&- 9>&-     # no inherited lock descriptor reaches a child (this script holds none itself)
WS=/home/USER/ai-speed-testing/strata-compare
case ${1:-} in ""|--dry-run|--mock) ;; *) echo "usage: gap-repro1111.sh [--dry-run | --mock] (got '${1:-}'): nothing run"; exit 2;; esac
RD=$WS/work/r23/repro-gap
DRY=0; [ "${1:-}" = --dry-run ] && DRY=1
MOCK=0; [ "${1:-}" = --mock ] && MOCK=1
M=$RD/scratch/mock
[ $MOCK = 1 ] && { [ -x $M/lib/with_server.sh ] || { echo "--mock needs work/r23/repro-gap/gap-mock-test.sh's stubs"; exit 2; }; }
# ---- one instance at a time: before anything touches the output folder; the pid file is not inside it
PIDF=$WS/tmp/repro1111.driver.pid; [ $MOCK = 1 ] && PIDF=$M/driver.pid
alive_driver() { [ -n "$1" ] && kill -0 "$1" 2> /dev/null && tr '\0' ' ' < /proc/$1/cmdline 2> /dev/null | grep -q 'gap-repro1111'; }
if [ $DRY = 0 ]; then
  for try in 1 2; do
    ( set -o noclobber; echo $$ > $PIDF ) 2> /dev/null && break
    op=$(cat $PIDF 2> /dev/null)
    if alive_driver "$op"; then echo "another gap-repro1111.sh (pid $op) is running: not started, nothing touched"; exit 9; fi
    [ $try = 1 ] && rm -f $PIDF || { echo "the pid file $PIDF could not be taken: not started, nothing touched"; exit 9; }
  done
  [ "$(cat $PIDF 2> /dev/null)" = "$$" ] || { echo "the pid file $PIDF is not this driver's: not started, nothing touched"; exit 9; }
  trap '[ "$(cat $PIDF 2> /dev/null)" = "$$" ] && rm -f $PIDF' EXIT
fi
export RB_CACHE=$WS/tmp/r23                       # (before env.sh: its tool caches and TMPDIR go there)
[ $DRY = 1 ] && export RB_CACHE=$RD/scratch/rb-cache
[ $MOCK = 1 ] && export RB_CACHE=$M/rb-cache
source $WS/bringup/lib/env.sh
unset GUARD_MEM_GIB GUARD_VRAM_MIB GUARD_SWAP_GROW_GIB GUARD_VRAM_MODE GUARD_FOLLOW_PORT LR_MAX SPEED_FILE PROF_SAMPLING EXE ENVX NSYS COLD REF PIN_CACHE
for v in $(compgen -e | grep '^STRATA_'); do [ "$v" = STRATA_MON_GPU ] || unset "$v"; done   # no stray switch reaches an engine
for v in $(compgen -e | grep '^PAID_SEARCH'); do unset "$v"; done   # nor a paid-search run id or cap from outside
for v in $(compgen -e | grep '^SQ_'); do unset "$v"; done
export EVICT_GLOB="$WS/models/ISTA-GSQ-RCO/IQ3_S/*.gguf"
P=$WS/.venv/bin/python; PY="$P -I -B"
RR=$RD/repro_rules.py; MK=$RD/make_configs_repro.py; CLIENT=$WS/work/r23/confirm-0213/confirm_client.py
CRP=$WS/work/r23/confirm-0213/confirm0213_rules.py; SWR=$WS/work/r23/switch-gap/switch_rules.py
AFR=$WS/work/r23/afetch-gap/afetch_rules.py; RU=$WS/work/r23/port0211_rules.py; RUE=$RU
KR=$WS/work/r22; LIB=$WS/bringup/lib
O=$WS/results/r23/port-0213/repro; GATECFG=$WS/results/r23/port-0213/gate/configs
LOGD=$WS/logs/r23/repro1111
[ $DRY = 1 ] && { O=$RD/scratch/repro-dry; LOGD=$RD/scratch/repro-dry-logs; }
EAF=$WS/engine-r23afetch
LOCKPID=$WS/tmp/port-gap.lockpid; HOLD=/home/USER/ai/deep-research/tmp/bench2.hold
NOTE=$WS/configs/usability/bin/ntfy-note.py
STATE=$WS/work/qwen4-kit/hfwatch/state.json; PRIO_DONE=$WS/tmp/repro1111-priority-done
SRVSH=$LIB/srv.sh; STOPMON=$WS/scripts/stopmon.sh
B_SHA=153ce47d3ef0; B_SRC="r23-adaptfetch f381bfdf55098dba601fab70e0d6c756a1da586f"
HOLDTAG="repro gap (Design B)"
MAXM=${RP_MAX_MIN:-32}
RP_MIN=3; RP_LIM=4; RW_S=2   # a start's minimum to begin / its limit, in min (~2x its expected 1.9 min)
WORST_OVER=13
NVSMI_T=20; GPUCLEAR_N=12; GPUCLEAR_S=5; GW_S=5; KL_S=2; KGRACE_N=10; KGRACE_S=2; KTERM_S=10
ENGNAMES="strata strata-host"; LOCKF=$WS/tmp/gpu-test.lock
KERR=$WS/tmp/r19/KERNEL_ERROR   # kwatch's marker of a kernel error (never taken from the environment, never cleared here)
LP=rp$(date +%m%d%H%M)
MOCKENV=""; NOSHA=""
if [ $MOCK = 1 ]; then   # every tool, folder and lock file under scratch/mock; the stored data and configs are only read
  O=$M/out; LIB=$M/lib; KR=$M/kr; RUE=$M/ru/port0211_rules.py; CLIENT=$M/clients/confirm_client.py; LOGD=$M/logs
  LOCKPID=$M/lockpid; HOLD=$M/hold; NOTE=$M/lib/ntfy-note.py; STATE=$M/state.json; PRIO_DONE=$M/repro1111-priority-done
  SRVSH=$M/lib/srv.sh; STOPMON=$M/lib/stopmon.sh; KERR=$M/kernel_error; LOCKF=$M/gpu-test.lock
  GATECFG=$M/gatecfg; EAF=$M/engines/engine-r23afetch
  ENGNAMES=rpmock-eng; MOCKENV=" --mock-env $M/engine-env.json"; NOSHA=--no-sha; RW_S=0.3
  NVSMI_T=1; GPUCLEAR_N=2; GPUCLEAR_S=1; GW_S=0.3; KL_S=0.3; KGRACE_N=3; KGRACE_S=0.2; KTERM_S=1
  export PATH=$M/bin:$PATH        # (nvidia-smi is a stub there)
fi
CF=$O/configs; S=$O/summary.txt; G=$O/gates.txt; EL=$O/englog; FG=$O/foreign; RQ=$O/req; WSO=$O/with_server; PLAN=$O/plan.json
PREV=""
if [ $DRY = 0 ] && [ $MOCK = 0 ] && [ -n "$(find $EL $RQ $FG -mindepth 1 -print -quit 2> /dev/null; ls $O/t0.txt 2> /dev/null)" ]; then
  # (only what a gap writes counts: a refused attempt leaves configs/, the plan and empty folders, which are rewritten)
  PREV=$O-prev-$(date +%m%d-%H%M%S); mv $O $PREV                                 # the rules judge only this attempt's files
fi
[ $DRY = 1 ] && rm -rf $O $LOGD
[ $MOCK = 1 ] && rm -rf $O
mkdir -p $O $CF $EL $FG $RQ $WSO $LOGD
[ $DRY = 0 ] && [ $MOCK = 0 ] && mkdir -p $WS/tmp/r23 $WS/logs
say() { echo "=== $(date '+%F %T') $*" | tee -a $S; }
gate() { echo "$1 $2 ${*:3} [rp $(date '+%m-%d %H:%M')]" >> $G; say "  gate $*"; }
gst() { grep "^$1 " $G 2> /dev/null | tail -1 | cut -d' ' -f2; }   # a gate's last status ("" = not written)
swr() { nice -n 19 $PY $SWR "$@" 8>&- 9>&- < /dev/null; }        # switch_rules.py (CPU only)
rr() { nice -n 19 $PY $RR "$@" 8>&- 9>&- < /dev/null; }          # repro_rules.py (CPU only)
afr() { nice -n 19 $PY $AFR "$@" 8>&- 9>&- < /dev/null; }        # afetch_rules.py (its priority rule)
mocked() { [ $DRY = 1 ] || [ $MOCK = 1 ]; }
alert() { mocked && { say "(dry run / mock: would alert: $1 - $2)"; return 0; }; notify-send -a "Strata gaps" -u critical "$1" "$2" 2> /dev/null || true; }
note() { mocked && { say "(dry run / mock: would send the ntfy note: $1 - $2)"; return 0; }; $NOTE "$1" "$2" >> $S 2>&1 8>&- 9>&- < /dev/null || say "(the ntfy note did not go out)"; }
notes_line() { mocked && { say "(dry run / mock: would add to NOTES.md: $1)"; return 0; }; printf -- '- %s REPRO GAP, DESIGN B (Karl 11-11; work/r23/repro-gap/gap-repro1111.sh, results/r23/port-0213/repro/): %s\n' "$(date '+%m-%d %H:%M')" "$1" >> $WS/NOTES.md; }
KFAIL=0; PRIO=0; GAPOPEN=0; ENDING=0; T0=$(date +%s); DEADLINE=$(( T0 + MAXM * 60 )); WDG=""; KILLED=0; JP=""
PRE=""; T0T=0; CLK=$(getconf CLK_TCK)   # T0T = the gap's open in clock ticks since boot (the processes' start ticks: the same clock)
kc() { $LIB/kcheck.sh "rp-$1" > /dev/null 8>&- 9>&- < /dev/null || { say "KERNEL CHECK FAILED after $1"; KFAIL=1; gate kfail FAIL "after $1"; return 1; }; }
left() { echo $(( DEADLINE - $(date +%s) )); }
kerr_check() {   # (Karl 11-09) a kernel error recorded by kwatch: no further step (end_gap then stops at once, the daily back)
  [ -e $KERR ] && [ $KFAIL = 0 ] && { KFAIL=1; say "a kernel error is recorded ($(head -c 160 $KERR 2> /dev/null | tr '\n' ' ')): no further step"; gate kfail FAIL "a kernel error is recorded (kwatch not cleared)"; }
  return 0
}
ok_to_go() { kerr_check; [ $KFAIL = 0 ] && [ $PRIO = 0 ] && [ $(left) -gt 0 ]; }
fits() { ok_to_go && [ $(left) -ge $(( $1 * 60 )) ]; }   # a start begins only if its minimum ends before the deadline
sha12() { sha256sum "$1" | cut -c1-12; }
jget() { nice -n 19 $P -I -B -c "import json, sys; print(json.load(open(sys.argv[1]))$2)" "$1"; }
elog() { jget "$1" "['log']"; }
exe_of() { jget "$1" "['exe']"; }
slog() { ls -t $WS/bringup/out/logs/server_$1_*.log 2> /dev/null | head -1; }   # the newest server log of a with_server label
[ $MOCK = 1 ] && slog() { ls -t $M/slogs/server_$1_*.log 2> /dev/null | head -1; }
nrecs() { local f n=0; for f in "$@"; do [ -f "$f" ] && n=$(( n + $(grep -c . "$f") )); done; echo $n; }
ppid_of() { local s; s=$(cat /proc/$1/stat 2> /dev/null) || return 0; s=${s##*) }; set -- $s; echo "${2:-}"; }
memav() { awk '/^MemAvailable/ {printf "%d", $2 / 1048576}' /proc/meminfo; }
engines_left() {
  local x out=""
  if [ $MOCK = 1 ]; then for x in $ENGNAMES; do pgrep -x $x > /dev/null && out="$out $x"; done; [ "${MOCK_ENGINES_LEFT:-0}" = 1 ] && out="$out strata-host"; echo $out; return 0; fi
  for x in strata strata-host strata-vision strata-dsv41 llama-server ollama; do pgrep -x $x > /dev/null && out="$out $x"; done; echo $out
}
listener8080() { ss -H -ltnp "( sport = :8080 )" 2> /dev/null | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2; }
ours() { case "$1" in $EAF/*) return 0;; esac; return 1; }   # this gap's binary (also the daily's)
uptk() { awk -v c=$CLK '{printf "%d", $1 * c}' /proc/uptime; }
ptick() { local s; s=$(cat /proc/$1/stat 2> /dev/null) || { echo 0; return 0; }; s=${s##*) }; set -- $s; echo ${20}; }
our_exe_pids() { find /proc/[0-9]*/exe -maxdepth 0 -lname "$EAF/*" 2> /dev/null | cut -d/ -f3 | sort -un; }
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
preflight() {   # the reviewed rule (gap-confirm0213.sh): no measurement on the GPU lock, no other gap, no model server but the daily
  local l p q apps bad="" x
  if [ -s $LOCKPID ] && kill -0 "$(cat $LOCKPID)" 2> /dev/null; then
    refuse busy "another gap holds the test lock (tmp/port-gap.lockpid $(cat $LOCKPID))"; return 1
  fi
  [ $MOCK = 1 ] && return 0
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
  hits=$( { tail -c +$((off + 1)) $L 2> /dev/null; [ -n "$sl" ] && cat $sl; } | grep -c -E "fatal GPU error|no progress for [0-9]+ s during a request|the engine had stopped \(exit code|became non-finite")
  [ "$hits" = 0 ] || gate $1 FAIL "$hits line(s): fatal GPU error / stall / engine restart / non-finite ($L from byte $off; $sl)"
}
foreign() {   # GPU users that are not this gap's: an engine process (exact names) or an NVIDIA compute process holding >= 512
  # MiB (or an unknown amount) that is not one of this gap's own programs (ours_new: a restarted 8080 engine with the
  # daily's binary counts as foreign); nvidia-smi not answering within NVSMI_T s = "not clear". (--mock: the stub)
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
  # INFO ... during TAG" into gates.txt BEFORE anything is killed
  local p ex
  [ -e $KERR ] || return 0
  [ -e $O/kerr.seen ] || touch $O/kerr.seen
  mkdir $O/kerr.seen.d 2> /dev/null && echo "kstop INFO a kernel-error marker seen during ${1:-a step} [rp $(date '+%m-%d %H:%M:%S')]" >> $G
  [ $ENDING = 0 ] || return 0   # (never during port_gap4.sh end: the daily starting there has this gap's binary)
  for p in $(our_exe_pids); do ex=$(readlink /proc/$p/exe 2> /dev/null) || continue; ours_new $p "$ex" && kill -KILL $p 2> /dev/null; done
  kill_tree "$JP"
  return 0
}
vmswap() {   # vmswap PID: its VmSwap in kB ("" when unreadable); (--mock: scratch/mock/vmswap.kB while that file exists)
  if [ $MOCK = 1 ] && [ -s $M/vmswap.kB ]; then cat $M/vmswap.kB; return 0; fi
  awk '/^VmSwap:/ {print $2}' /proc/$1/status 2> /dev/null
}
swapchk() {   # swapchk OUT: (the standing swap rule: an engine with VmSwap > 0 fails its run) every engine of this gap running
  # now (ours_new) with VmSwap > 0 -> one line in OUT
  local p ex kb
  for p in $(our_exe_pids); do
    ex=$(readlink /proc/$p/exe 2> /dev/null) || continue; ours_new $p "$ex" || continue
    kb=$(vmswap $p); [[ $kb =~ ^[0-9]+$ ]] && [ $kb -gt 0 ] && echo "$(date +%T) pid $p (${ex##*/}) VmSwap $kb kB" >> $1
  done
  return 0
}
gwatch() {   # gwatch FLAG OUT: every GW_S s while FLAG exists: the kernel poll, foreign GPU users >> OUT, this gap's engines' VmSwap
  local tg=$(basename ${2%.foreign}) sw=${2%.foreign}.swap
  while [ -e $1 ] && kill -0 $$ 2> /dev/null; do kerr_poll $tg; foreign | sed "s/^/$(date +%T) /" >> $2; swapchk $sw; kerr_poll $tg; sleep $GW_S; done
}
kloop() { local tg=$(basename ${1%.watching}); while [ -e $1 ] && kill -0 $$ 2> /dev/null; do kerr_poll $tg; sleep $KL_S; done; }   # (the kernel poll apart from nvidia-smi)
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
runwatch() {   # runwatch JOB SECONDS TAG: past SECONDS the job's whole tree is stopped by PID (kill_tree) and $FG/TAG.timeout marks
  # it; wstop then writes timeout_TAG FAIL (the start is left out) and the driver goes on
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
wstart() { rm -f $FG/$1.foreign $FG/$1.swap $FG/$1.timeout; touch $FG/$1.watching; gwatch $FG/$1.watching $FG/$1.foreign 8>&- 9>&- < /dev/null & WGP=$!
  kloop $FG/$1.watching 8>&- 9>&- < /dev/null & KGP=$!; }
wreap() { local i; [ -n "${1:-}" ] || return 0; for i in $(seq 40); do kill -0 $1 2> /dev/null || { wait $1 2> /dev/null; return 0; }; sleep 1; done; kill $1 2> /dev/null; }   # (never blocks on a stuck nvidia-smi)
wstop() {    # one foreign GPU user seen during the start = foreign_NAME FAIL; one of this gap's engines with VmSwap > 0 =
  # swap_NAME FAIL (the standing swap rule) - either way the start is left out (named)
  rm -f $FG/$1.watching; wreap "$WGP"; wreap "$KGP"; WGP=""; KGP=""
  [ -s $FG/$1.foreign ] && gate foreign_$1 FAIL "seen during $1 ($(wc -l < $FG/$1.foreign) sample(s)): $(head -1 $FG/$1.foreign | cut -c1-160) - left out"
  [ -s $FG/$1.timeout ] && gate timeout_$1 FAIL "$(head -1 $FG/$1.timeout | cut -c1-200) - left out"
  [ -s $FG/$1.swap ] && gate swap_$1 FAIL "VmSwap > 0 during $1: peak $(grep -o 'VmSwap [0-9]*' $FG/$1.swap | awk '$2 > m {m = $2} END {print m + 0}') kB ($(wc -l < $FG/$1.swap) sample(s); $(head -1 $FG/$1.swap | cut -c1-120)) - left out (an engine with VmSwap > 0 fails its run)"
  return 0
}

# ---------------------------------------------------------------- the priority rule (Karl 11-09), its override
PRIOWHY=""
prio_note() { case $1 in *"PRIORITY OVERRIDDEN"*)
  [ -n "$(gst priority_override)" ] || { gate priority_override INFO "$(echo "$1" | tail -1 | cut -c1-300)"; say "  THE PRIORITY HOLD IS OVERRIDDEN (tmp/repro1111-priority-done): the gap goes on"; };; esac; }
prio() {   # prio WHERE: 0 = go on; 1 = a find (PRIO=1: no new start, the gap ends cleanly) or one already made
  local out rc
  [ $PRIO = 1 ] && return 1
  out=$(afr priority --state $STATE --override $PRIO_DONE 2>&1); rc=$?
  case $rc in
    0) prio_note "$out"; return 0;;
    10) PRIO=1; PRIOWHY=$(echo "$out" | tail -1 | cut -c1-300)
        say "PRIORITY RULE before $1: $PRIOWHY - no new start; the gap ends (the daily back)"
        gate priority FAIL "before $1: $PRIOWHY"; return 1;;
    *) gate priority_$(echo "$1" | tr -c 'A-Za-z0-9\n' '_' | cut -c1-40) INFO "$(echo "$out" | tail -1 | cut -c1-200)"
       say "(the priority check before $1 could not read the watch state - going on; it reads it again before the next start)"
       return 0;;
  esac
}

# ---------------------------------------------------------------- one test server
srvrun() {   # srvrun ARM TAG CONFIG RECS CMD LIMIT_MIN: a fresh test server (with_server.sh: cold page cache, the memory guard,
  # the shared test lock; PAID_SEARCH_KIND=test, no run id: 0 paid calls), its engine checked (port0211_rules.py envcheck
  # --pins: the engine AND its parent server.py; switch_rules.py armenv --arm B; repro_rules.py argcheck: its argv = the
  # config's, the step's flags), then CMD; test_cleanup (a leftover voids the start); the engine-log slice ->
  # englog/TAG.englog; the step's start lines (repro_rules.py startline), the fatal lines, the client chain's rc (not 0 or
  # none: rc_TAG FAIL), the VmSwap watch (swap_TAG), the share schedule (INFO), a kernel check. 1 = not started
  local arm=$1 tag=$2 cfg=$3 recs=$4 cmd=$5 lim=$6 lab=$LP-$2 L off exe eo=$EL/$2.englog rcl rcn
  ok_to_go || { say "skipped $tag (the deadline, a kernel check or the priority rule)"; gate skip_$tag INFO "skipped (deadline / kernel / priority)"; return 1; }
  prio "the start $tag" || { gate skip_$tag INFO "skipped (the priority rule)"; return 1; }
  gpu_clear $tag || { say "$tag NOT started (a foreign GPU user, or nvidia-smi not answering)"; return 1; }
  exe=$(exe_of $cfg); L=$(elog $cfg); mkdir -p $(dirname $L); touch $L; off=$(stat -c %s $L)
  say "server $lab ($(basename $cfg))"
  # (the job in the background, JP set before the watch starts: a kernel error stops its whole tree at once)
  ( env PAID_SEARCH_KIND=test $LIB/with_server.sh $lab $cfg -- "$PY $RUE envcheck $exe $cfg --ngpu 2 --pins --gate env_$tag --gates $G && $PY $SWR armenv $exe $cfg --arm B --gate fenv_$tag --gates $G$MOCKENV && $PY $RR argcheck $exe $cfg --arm $arm --gate args_$tag --gates $G$MOCKENV && ${cmd//@OFF@/$off}; echo \"$tag chain rc \$?\"" 8>&- 9>&- < /dev/null > $WSO/$tag.txt 2>&1 ) &
  JP=$!
  wstart $tag
  rwstart $JP $lim $tag
  wait $JP; JP=""
  rwstop
  kerr_check   # (a kernel error during the run: kfail is written before this start's own gates)
  grep -E "engine pid [0-9]+:|ENV CHECK|ARM ENV|ARGS |ready|exited|refus|Error|GUARD|Traceback|chain rc|WARNING|seed [0-9]+|done:" $WSO/$tag.txt | cut -c1-300 | tee -a $S
  wstop $tag
  test_cleanup $lab || gate void_$tag FAIL "the run left $CLEANED behind (stopped) - the start is left out"
  tail -c +$((off + 1)) $L > $eo
  fatalchk fatal_$tag $L $off $lab
  # (the start lines only when the start served: env_TAG is written by the chain, which with_server.sh runs only after
  # srv.sh said ready; a start that never served is left out by its rc_ / timeout_ / void_ gate instead)
  [ -n "$(gst env_$tag)" ] && rr startline $eo --arm $arm --config $cfg --engine-out $RQ/$tag/engine.out --gate line_$tag --gates $G | tee -a $S
  rcl=$(grep -o "$tag chain rc [0-9]*" $WSO/$tag.txt | tail -1); rcn=${rcl##* }
  gate start_$tag INFO "${rcl:-no rc line}; $(nrecs $recs) client record(s)"
  [ -n "$rcl" ] && [ "$rcn" = 0 ] || gate rc_$tag FAIL "the client chain $([ -n "$rcl" ] && echo "ended rc $rcn" || echo 'wrote no rc line (the server did not start, or the run was stopped)') - the start is left out"
  [ -d $RQ/$tag ] && gate pcie_$tag INFO "$(rr sched $RQ/$tag 2> /dev/null | cut -c1-240)"
  kc $tag
  return 0
}
cstart() {   # cstart TAG: one start (its arm's config, its own client folder)
  local t=$1 arm
  arm=${t%[0-9]}
  fits $RP_MIN || { say "skipped $t (under $RP_MIN min to the deadline, a kernel check or the priority rule)"; gate skip_$t INFO "the deadline: $(( $(left) / 60 )) min left, $RP_MIN needed (or a stop)"; return 0; }
  srvrun $arm $t $CF/$arm.json "$RQ/$t/rec.jsonl" "$PY $CLIENT http://127.0.0.1:8081 $RQ/$t --plan $PLAN --set main --label $LP-$t --elog-base @OFF@" $RP_LIM || true
}

# ---------------------------------------------------------------- refusals, the signal trap, the end
DRYREF=0
refuse() {   # refuse busy|hard WHY - before the gap, nothing changed. busy: exit 1 (the starter retries); hard: an alert, exit 6
  if [ $DRY = 1 ]; then DRYREF=$((DRYREF + 1)); say "DRY RUN: the real run would REFUSE ($1) here: $2"; return 1; fi
  echo "not started ($1): $2 - nothing changed" > $O/result.txt
  say "NOT STARTED ($1): $2 - nothing changed"
  if [ "$1" = hard ]; then
    notes_line "not started: $2 - nothing changed"
    alert "repro gap not started" "$(echo "$2" | cut -c1-120); nothing changed"; exit 6
  fi
  exit 1
}
hold() {   # the priority rule before the gap: final (exit 8), an alert, nothing changed
  if [ $DRY = 1 ]; then DRYREF=$((DRYREF + 1)); say "DRY RUN: the real run would be HELD by the priority rule here: $1"; return 1; fi
  echo "HELD by the priority rule (Karl 11-09), before the gap: $1 - nothing changed; the day-one work goes first (override: tmp/repro1111-priority-done with a dated reason line, only on Karl's word)" > $O/result.txt
  say "HELD (priority rule): $1 - nothing changed"
  notes_line "HELD by the priority rule before the gap: $1 - nothing changed; day-one work first"
  alert "repro gap held" "open Qwen4 Flash weights were found: the day-one work goes first; the gap did not start"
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
  elif grep -q '^gapend ' $G 2> /dev/null; then   # (stopped during the CPU checks after port_gap4.sh end)
    st="the gap had already closed (port_gap4.sh end had run; the stop came during the CPU checks after it - rerun repro_rules.py decide)"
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
  alert "repro gap interrupted" "the driver was stopped; $( [ $ENDING = 1 ] && echo 'during the end: check 8080 before anything else' || { [ $GAPOPEN = 1 ] && echo 'the gap may still be open' || { grep -q '^gapend ' $G 2> /dev/null && echo 'the gap had already closed' || echo 'the gap was not open'; }; }); $l80"
  if [ $GAPOPEN = 1 ] && [ $ENDING = 0 ] && [ $T0T -gt 0 ]; then test_cleanup "$LP-" || true; lock_sweep; fi
  exit 7
}
finish() { wdg_stop; echo "$1" > $O/result.txt; say "RESULT: $1"; notes_line "$1"; exit $2; }
answers8080() {   # 8080 listens AND its /health answers within 5 s and says "loaded": true (strata-ensure's own readiness
  # test: server.py answers /health even when its engine is dead); 127.0.0.1; --mock: MOCK_8080_DOWN=1 = it does not
  if [ $MOCK = 1 ]; then [ "${MOCK_8080_DOWN:-0}" = 0 ]; return; fi
  ss -H -ltn "( sport = :8080 )" 2> /dev/null | grep -q . && curl -s -m 5 http://127.0.0.1:8080/health 8>&- 9>&- < /dev/null 2> /dev/null | grep -q '"loaded": *true'
}
wait_kwatch() {   # after a kernel error: kwatch writes its marker first and kills engines and server wrappers after (up to ~15
  # s for the wrappers); wait until it has exited (its one stop done), at most 25 s, before probing 8080
  [ $MOCK = 1 ] && return 0
  local i kp; kp=$(cat $WS/tmp/r19/kwatch.pid 2> /dev/null)
  for i in $(seq 1 25); do { [ -n "$kp" ] && kill -0 "$kp" 2> /dev/null; } || return 0; sleep 1; done
}
d8080() { [ -e $KERR ] && wait_kwatch; answers8080 && echo "the daily back on 8080 (it answers now)" || echo "8080 may be down (kwatch stops every engine on a kernel error): check 8080"; }
after_gap() {   # CPU only, nice 19, after the end: the decision
  [ $MOCK = 1 ] && [ -n "${MOCK_AFTER_SLEEP:-}" ] && { say "(mock) after_gap sleeps $MOCK_AFTER_SLEEP s"; sleep $MOCK_AFTER_SLEEP; }
  rr decide $O --quiet > $O/decide.out 2>&1 || say "repro_rules.py decide failed - rerun it by hand ($PY $RR decide $O): $(tail -1 $O/decide.out)"
  [ -f $O/decision.txt ] && tee -a $S < $O/decision.txt > /dev/null
  return 0
}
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
      alert "repro gap stopped: kernel error" "a kernel error during the repro gap; it stopped at once; $(d8080); kwatch not cleared"
    else   # (ENDING stays 1: end has run and failed; no second end, no cleanup)
      alert "repro gap: kernel error, 8080 not back" "a kernel error during the repro gap and port_gap4 end failed: 8080 and the research queue need a look"
    fi
    after_gap
    finish "KERNEL ERROR during the gap - stopped at once, $([ $GAPOPEN = 0 ] && d8080 || echo '8080 NOT back (port_gap4.sh end failed)'); kwatch not cleared; partial results in decision.txt: $(cat $O/result-line.txt 2> /dev/null)" 3
  fi
  lock_sweep
  say "port_gap4.sh end: the daily back on 8080 - nothing switched"
  ENDING=1
  if ! $KR/port_gap4.sh end 8>&- 9>&- < /dev/null 2>&1 | tee -a $S; then
    say "port_gap4.sh end FAILED: 8080 and the research queue need a look"
    alert "repro gap: 8080 not back" "port_gap4 end failed after the repro gap; 8080 and the research queue need a look"
    after_gap
    finish "port_gap4.sh end FAILED - 8080 and the research queue need a look; the results are in decision.txt: $(cat $O/result-line.txt 2> /dev/null)" 4
  fi
  ENDING=0; GAPOPEN=0
}

# ================================================================ 0 before the gap (no GPU; 8080 untouched)
: > $G
[ -n "$PREV" ] && say "an earlier attempt's outputs moved to $PREV"
say "REPRO GAP, DESIGN B (work/r23/repro-gap/gap-repro1111.sh, Karl 11-11): seeded think-s1, code-s1, R1-s1, R4-s1 on fresh starts of the daily's engine ($B_SHA): B1 D (as served) -> B2 DP (--pcie-frac 0.40) -> B3 DPS (+ --suffix-draft 0) -> B4 DPX (+ --adapt-swaps 0 + STRATA_IQ_MT_MIN=1, only when a B3 like pair differed), 3 starts a step - measurements only, nothing switches or is pinned$([ $DRY = 1 ] && echo ' [DRY RUN]')$([ $MOCK = 1 ] && echo ' [MOCK RUN: every tool a stub under scratch/mock]')"
# -- the order of the queue and the priority rule first (cheap; a hold is final)
hold_foreign() { [ -e $HOLD ] && ! grep -qF "$HOLDTAG" $HOLD 2> /dev/null; }   # the research queue held by someone else
hold_foreign && refuse busy "the research queue is held by someone else (bench2.hold: $(head -c 120 $HOLD 2> /dev/null | tr '\n' ' '))"
PR=$(afr priority --state $STATE --override $PRIO_DONE); PRC=$?; say "  $PR"
case $PRC in 0) prio_note "$PR";; 10) hold "$(echo "$PR" | cut -c1-300)";; *) refuse busy "the priority rule cannot be checked: $PR";; esac
if [ $MOCK = 0 ] && [ $DRY = 0 ]; then
  for u in post-p5-chain gate0213 confirm0213; do systemctl --user is-active -q $u 2> /dev/null && refuse busy "the unit $u is still running"; done
  preflight   # (the cheap busy checks before the long pre-gap work; again right before the gap opens)
fi
# -- the engine, the files
if [ $MOCK = 0 ]; then
  for f in $RR $MK $CLIENT $CRP $SWR $AFR $RU $WS/work/r23/switch-gap/c2_client.py $KR/g17_rules.py $WS/work/r23/sampled-qwen/sq.py \
           $KR/port_gap4.sh $LIB/with_server.sh $LIB/srv.sh $LIB/kcheck.sh $LIB/guard.py $SRVSH $STOPMON $NOTE \
           /home/USER/ai-speed-testing/basalt-ab/scripts/abrun.py /home/USER/ai-speed-testing/basalt-ab/scripts/workloads.json \
           $WS/results/r23/port-0213/switch-gap/c2/plan.json $WS/results/r23/port-0213/confirm/plan.json $GATECFG/B.json \
           $WS/configs/P028x.json $WS/results/r23/port-0213/switch-gap/configs/B-dbg.json $WS/results/r23/port-0213/confirm/configs/B.json \
           $WS/strata-r22p028x/serve/server.py; do
    [ -f $f ] || refuse hard "missing: $f"
  done
  [ -x $EAF/strata ] && [ "$(sha12 $EAF/strata)" = $B_SHA ] && [ "$(cut -c1-12 $EAF/SHA256 2> /dev/null)" = $B_SHA ] || refuse hard "engine-r23afetch is not the daily's binary ($B_SHA, its SHA256 file)"
  grep -qF "(branch $B_SRC)" $EAF/SOURCE 2> /dev/null || refuse hard "engine-r23afetch/SOURCE does not name $B_SRC"
  grep -qE "^SERVED_KNOWN=\"[^\"]*$B_SHA" $KR/port_gap4.sh || refuse hard "work/r22/port_gap4.sh does not know the daily's engine $B_SHA"
  free=$(df --output=avail -B1G $WS/results | tail -1 | tr -d ' ')
  [ "${free:-0}" -ge 10 ] || refuse hard "only ${free} GB free on results/"
  say "  files, the engine ($B_SHA, $B_SRC) and port_gap4.sh checked"
fi
# -- the rules: selftest (stored and synthetic data, under the work folder's scratch/)
ST_=$RD/scratch/selftest-gap; [ $DRY = 1 ] && ST_=$RD/scratch/selftest-dry; [ $MOCK = 1 ] && ST_=$RD/scratch/selftest-mock
if [ $MOCK = 0 ] || [ "${MOCK_SELFTEST:-0}" = 1 ]; then
  rr selftest $ST_ > $O/selftest-rules.out 2>&1 || refuse hard "repro_rules.py selftest failed ($(tail -1 $O/selftest-rules.out | cut -c1-160))"
  say "  $(tail -1 $O/selftest-rules.out)"; rm -rf $ST_
fi
# -- the configs, the plan, the frozen rules
MC=$(nice -n 19 $PY $MK make $CF --log-dir $LOGD --gate-dir $GATECFG $NOSHA --gate cfg --gates $G 8>&- 9>&- < /dev/null 2>&1 | tail -1); say "  $(echo "$MC" | cut -c1-400)"
[ "$(gst cfg)" = PASS ] || refuse hard "the repro configs do not check out: $(echo "$MC" | cut -c1-200)"
PL=$(rr plan $PLAN --gate plan --gates $G 2>&1 | tail -1); say "  $(echo "$PL" | cut -c1-400)"
[ "$(gst plan)" = PASS ] || refuse hard "the request plan could not be made: $(echo "$PL" | cut -c1-200)"
rr rules $O/rules.txt | sed 's/^/  /' | tee -a $S
say "  estimate: with 8080 down ~19-21 min for B1 + B2 + B3 (open ~1, 9 starts at ~1.9 min, the end ~1-2), ~25-27 with B4, + ~2 if B1 adds its 4th start, ~7-9 / ~13-15 if the gap stops after B1 / B2; deadline $MAXM min for new starts after the gap opens; 8080 down ~$((MAXM + WORST_OVER)) min at most"
if [ $DRY = 1 ]; then
  say "DRY RUN: would check that no other gap / test lock / model server but the daily ($B_SHA) / 8081 listener is there, that the kernel-log watcher runs, and a kernel check"
  say "DRY RUN: the gap would now run:"
  say "  GAP_MAX_MIN=$((MAXM + WORST_OVER)) $KR/port_gap4.sh begin \"$HOLDTAG: ...\"; the watchdog (open at deadline + 20 min: one critical alert); the priority rule; deadline $MAXM min after it opens"
  for st in B1:D B2:DP B3:DPS B4:DPX; do s=${st%%:*}; a=${st#*:}
    for i in 1 2 3; do say "  2 $s $a$i: with_server.sh $LP-$a$i $CF/$a.json -- \"envcheck --ngpu 2 --pins && armenv --arm B && argcheck --arm $a && confirm_client.py http://127.0.0.1:8081 $RQ/$a$i --plan $PLAN --set main --label $LP-$a$i --elog-base OFF\"; startline --arm $a; fatal; sched; kcheck (limit $RP_LIM min)"; done
    say "  2 $s: $PY $RR step $O --step $s -> 13 stop (2+ evidence FAILs) | $([ $s = B1 ] && echo '12 one 4th start D4, then step again | ')$([ $s = B3 ] && echo '14 run B4 (a B3 like pair differed), any other: B4 NOT RUN' || { [ $s = B4 ] && echo 'the decision' || echo 'any other: the next step'; })"
  done
  say "  3 the lock sweep; $KR/port_gap4.sh end; kcheck; then (CPU) $PY $RR decide $O; result.txt, NOTES.md, ntfy"
  say "DRY RUN done: $DRYREF refusal(s) would stop the real run now"
  exit 0
fi
# -- right before the gap: the busy checks again, the kernel
preflight
if [ $MOCK = 0 ]; then
  [ -f $WS/tmp/r19/kwatch.pid ] && kill -0 "$(cat $WS/tmp/r19/kwatch.pid)" 2> /dev/null || refuse hard "the kernel-log watcher is not running"
  [ -e $KERR ] && refuse hard "a kernel-error marker is present (tmp/r19/KERNEL_ERROR): Karl clears kwatch"
  $LIB/kcheck.sh rp-pre > /dev/null 8>&- 9>&- < /dev/null || refuse hard "a kernel check fails before the gap"
else
  [ -e $KERR ] && refuse hard "a kernel-error marker is present (mock)"
fi
hold_foreign && refuse busy "the research queue is held by someone else (bench2.hold: $(head -c 120 $HOLD 2> /dev/null | tr '\n' ' '))"
PR=$(afr priority --state $STATE --override $PRIO_DONE); PRC=$?
case $PRC in 0) prio_note "$PR";; 10) hold "$(echo "$PR" | cut -c1-300)";; *) refuse busy "the priority rule cannot be checked: $PR";; esac
trap on_signal TERM INT HUP

# ================================================================ 1 the gap
GAP_MAX_MIN=$((MAXM + WORST_OVER)) $KR/port_gap4.sh begin "$HOLDTAG: seeded fresh starts of the daily's engine, stepwise (Karl 11-11; measurements only, nothing switches)" 8>&- 9>&- < /dev/null 2>&1 | tee -a $S
[ -s $LOCKPID ] && kill -0 "$(cat $LOCKPID)" 2> /dev/null || { grep -qF "$HOLDTAG" $HOLD 2> /dev/null && rm -f $HOLD; refuse busy "the gap did not open (our hold removed)"; }
GAPOPEN=1; T0=$(date +%s); T0T=$(uptk); DEADLINE=$(( T0 + MAXM * 60 ))
PRE=$( { for x in $ENGNAMES; do pgrep -x $x; done; } | sort -un | tr '\n' ' ')   # (never this gap's to stop)
echo "$T0 $(date -Is)" > $O/t0.txt
[ -n "$PRE" ] && say "engine processes running as the gap opened (8080's, stopping; never stopped by this gap): $(pre_alive)"
if [ $MOCK = 0 ]; then   # the watchdog: still open 20 min past the deadline -> one critical alert (a hang the deadline cannot cut)
  ( exec 8>&- 9>&- < /dev/null > /dev/null 2>&1; sleep $(( MAXM * 60 + 1200 )); kill -0 $$ 2> /dev/null && [ -s $LOCKPID ] && kill -0 "$(cat $LOCKPID)" 2> /dev/null \
      && notify-send -a Strata -u critical "repro gap overrun" "the repro gap is still open 20 min past its deadline: 8080 may be down" ) &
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
prio "the first start (the gap had waited in port_gap4.sh begin)"

# ---- 2 the steps (Design B): B1, B2, B3 whatever they read; B4 only when a B3 like pair differed
NEXT=1; WHY_STOP=""; B3RC=""
b3why() { case ${B3RC:-} in 0) echo "B3 REPEATS";; 10) echo "B3 does not repeat, but no B3 like pair differed";; 11) echo "B3 not decided";; *) echo "B3 did not run";; esac; }
for sa in B1:D B2:DP B3:DPS B4:DPX; do
  st=${sa%%:*}; a=${sa#*:}
  if [ $NEXT = 0 ]; then gate notrun_$st INFO "$WHY_STOP"; continue; fi
  kerr_check
  if [ $KFAIL = 1 ]; then gate notrun_$st INFO "a kernel error stopped the gap"; continue; fi
  if [ $PRIO = 1 ]; then gate notrun_$st INFO "the priority rule stopped the gap"; continue; fi
  if ! fits $RP_MIN; then gate notrun_$st INFO "the deadline ($(( $(left) / 60 )) min left of $MAXM, a start needs $RP_MIN)"; continue; fi
  if [ $st = B4 ] && [ "$B3RC" != 14 ]; then gate notrun_B4 INFO "B4 runs only when a B3 like pair differed ($(b3why))"; continue; fi
  say "2 step $st $a: ${a}1 ${a}2 ${a}3 (a fresh server each; think-s1, code-s1, R1-s1, R4-s1, seeded)"
  for i in 1 2 3; do { [ $KFAIL = 1 ] || [ $PRIO = 1 ]; } && break; cstart $a$i; done
  { [ $KFAIL = 1 ] || [ $PRIO = 1 ]; } && continue
  SV=$(rr step $O --step $st 2>&1); SRC=$?; say "  $st (exit $SRC): $(echo "$SV" | tail -1 | cut -c1-400)"
  if [ $SRC = 12 ]; then
    say "  $st: its 3 clean starts drew 3 different schedules - one 4th start ${a}4"
    cstart ${a}4
    { [ $KFAIL = 1 ] || [ $PRIO = 1 ]; } && continue
    SV=$(rr step $O --step $st 2>&1); SRC=$?; say "  $st after ${a}4 (exit $SRC): $(echo "$SV" | tail -1 | cut -c1-400)"
  fi
  [ $st = B3 ] && B3RC=$SRC
  case $SRC in
    0|10|11|12|14) ;;
    13) NEXT=0; WHY_STOP="the gap stopped after $st: 2 or more of its starts failed their evidence checks (the next steps' would too)"; gate stop_steps INFO "$WHY_STOP";;
    *) NEXT=0; WHY_STOP="the step reading of $st failed (exit $SRC)"; gate stop_steps INFO "$WHY_STOP: $(echo "$SV" | tail -1 | cut -c1-200)";;
  esac
done

# ---- 3 the lock sweep, the daily back, the decision
DOWN_WORK=$(( ($(date +%s) - T0) / 60 ))
say "the gap's work took $DOWN_WORK min (deadline $MAXM)"
kerr_check   # (a kernel error after the last step: kfail, and end_gap takes the kernel-error path - exit 3)
end_gap
DOWN=$(( ($(date +%s) - T0) / 60 ))
KA=ok; KWHY=""
[ -e $KERR ] && { KA=FAILED; KWHY="kwatch's marker appeared during port_gap4.sh end: $(head -c 120 $KERR | tr '\n' ' ')"; }
$LIB/kcheck.sh rp-after > /dev/null 8>&- 9>&- < /dev/null || { KA=FAILED; KWHY="${KWHY:+$KWHY; }the kernel check after the daily came back failed (see kwatch.log)"; }
[ $KA = ok ] && gate kcheck_after PASS "the kernel check after the daily came back" || gate kcheck_after FAIL "$KWHY"
say "8080 was down for about $DOWN min; kernel check after the gap: $KA"
[ $KA = ok ] || alert "repro gap: kernel error after the steps" "$KWHY; $(d8080); kwatch not cleared"
after_gap
RL=$(cat $O/result-line.txt 2> /dev/null || echo "decision missing - rerun repro_rules.py decide")
if [ $KA != ok ]; then
  finish "KERNEL ERROR after the gap's steps ($KWHY) - $(d8080) ($DOWN min after the open), kwatch not cleared, nothing switched; the results: $RL" 3
fi
if [ $PRIO = 1 ]; then
  alert "repro gap stopped" "open Qwen4 Flash weights were found during the gap: it ended early, the daily is back; the day-one work goes first"
  finish "STOPPED by the priority rule (Karl 11-09: day-one work first; $PRIOWHY); the daily back after $DOWN min, nothing switched; what ran: $RL" 8
fi
note "repro gap done" "Measurements only, nothing switched; 8080 back after $DOWN min. $(echo "$RL" | cut -c1-160)"
finish "DONE (measurements only, nothing switched; 8080 down $DOWN min; kernel check after: $KA): $RL" 0

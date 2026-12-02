#!/bin/bash
# gap-r24.sh ARMFILE [--dry-run | --mock] - r24 (written 2026-11-13 at the desk, NOT RUN; only --dry-run and the --mock test
# ran): THE REUSABLE GAP DRIVER of the engine-speed round 1111 (P3, results/r24/GAP-SCHEDULE-1113.md). One driver for every
# gap; the gap is its ARM FILE (work/r24/gaps/arms/<GAP>.json: its arms, steps, minutes and decision text), the rules and
# tools are work/r24/gaps/r24_rules.py (its docstring, frozen into the gap's rules.txt with the arm file and the sha256 of
# every file the gap runs or reads), the fixed-work harness work/r24/gaps/fw_harness.py. The machinery is the decode
# confirmation gap's (work/r23/confirm-0213/gap-confirm0213.sh, reviewed 11-10) with the PR gap's 12 GB floor
# (work/r23/pr-afetch-gap/gap-pr-afetch.sh, review 11-11): port_gap4.sh begin / end (the research hold, never over a Jan job,
# the DeepSeek-session and quiet-window waits), the kernel-error stop, the Qwen4 priority rule, the deadline and per-step
# limits, the MemAvailable floor during every step (killed by PID, the job tree too), the VmSwap rule, the foreign-GPU-user
# check, the lock sweep, the pid file, the signal trap, the watchdog, --dry-run, --mock. MEASUREMENTS ONLY: 8080 stays the
# daily (configs/P028x.json through its launcher, back at the end and checked), nothing switches, nothing is built, no
# config of the served setup changes. Started by work/r24/gaps/r24-start.sh GAP (a user unit) as a snapshot copy.
# Review 11-13: every gap first runs work/r24/pregap-nvrm-check.sh (0 PASS, 2 not yet = busy, else refused); STEAM (Karl
# 11-13: Steam beside the GPU work triggered the NVRM DMA-mapping failures) = busy before the gap, and if it appears during
# the gap no further GPU step starts and the daily comes back only once Steam is gone; PRIVATE gaps (B1, X9) keep every
# raw output under tmp/r24-b1-private/ (umask 077) and copy only the decision / summary / gates / rules / result text to
# results/r24/gaps/GAP/; CPU steps run under the same watch (the memory floor, the time limit) as the others.
# Usage: gap-r24.sh ARMFILE [--dry-run | --mock]; anything else: nothing runs (exit 2). One instance at a time
# (tmp/r24gap.driver.pid: a second one exits 9 before it touches anything).
#   0 BEFORE THE GAP (no GPU; 8080 untouched). It REFUSES (nothing changed) - exit 1 busy (the starter retries), 6 hard (an
#     alert), 8 HELD by the priority rule (final) - unless: the arm file checks out (r24_rules.py armcheck: shape + every
#     HARD need: the engine built and pinned, FORMATS.md adapted for any record / replay step, every P1 group named, the
#     X14 command pinned, the sampled test's spec); the research queue is not held by anyone else; THE PRIORITY RULE (Karl
#     11-09: no open Qwen4 Flash weights, or tmp/r24-GAP-priority-done with a dated reason line); no build unit of the arm
#     file and none of post-p5-chain / gate0213 / confirm0213 / repro1111 / prafetch-gap running; no other gap, no held
#     test lock, no model server but 8080's daily (153ce47d3ef0), nothing on 8081; nvidia-smi answers within 20 s; the
#     files there; port_gap4.sh knows the daily; >= 10 GB free; both selftests pass; the step configs written and checked;
#     the step plan; the request plan (confirm0213_rules.py plan: the 6 seeded bodies); the sampled test derived (A5); the
#     rules frozen - all BEFORE the gap opens; right before it: the busy checks again, kwatch running, no kernel-error
#     marker, a kernel check.
#   1 port_gap4.sh begin; the engines gone and MemAvailable >= 40 GB (120 s at most; else exit 5, named, never killed); PRE =
#     the engine processes running as it opened (never this gap's to stop); a kernel check; the watchdog; the priority rule
#   2 THE STEPS of the plan in order (r24_rules.py plan): each only if its `when` holds and its minimum fits before the
#     deadline (GAP_DEADLINE_MIN, default the arm file's max_min), each with its time limit (past it: the job's tree stopped
#     by PID, timeout_TAG FAIL, the gap goes on). Kinds: serve (a fresh test server, with_server.sh 127.0.0.1:8081,
#     PAID_SEARCH_KIND=test, the confirmation client's seeded requests: envchk, lines, the record / replay checks), exact7
#     (bringup/lib/exact7.sh, pin 2500, envcli e7), long40 (pf_yardstick.py, envcli pfy), cpu (the harness / KL / sampled
#     test's CPU parts, nice 19), testbin (X8, pinned), x14 (the X14 command, nice 19, the layout recorded), sqserve /
#     sqscore (the sampled test's starts and its scorer). EVERY GPU-or-RAM STEP: no foreign GPU user before / during it, THE
#     SWAP RULE (VmSwap > 0 of this gap's programs), THE 12 GB FLOOR (MemAvailable polled every 2 s: under it on 2 polls in a
#     row the step's programs are killed by PID and its job tree with them, mem_TAG FAIL; no step starts under it), its exit,
#     test_cleanup, a kernel check. A FAIL leaves THE START out (named in the decision); the priority rule before each step.
#   3 kerr_check; the gapend line; the lock sweep, port_gap4.sh end (the daily back), the daily checked (8080 answers, its
#     engine = configs/P028x.json's, configs/P028x.json unchanged), a kernel check; then (CPU, nice 19) r24_rules.py decide
#     -> decision.txt / .json / result-line.txt; result.txt, a NOTES.md line, a non-urgent ntfy note. NOTHING SWITCHES.
# THE KERNEL-ERROR POLICY (Karl 11-09): a new Xid / kernel error (kwatch's tmp/r19/KERNEL_ERROR, polled every 2 s while a
# step runs: this gap's programs and the running job's tree killed at once, again at every poll while the marker exists; or a
# kernel check failing) stops the gap at once: the lock sweep, port_gap4.sh end (the daily back), a critical alert, the
# result "KERNEL ERROR during the gap - stopped at once, ...", exit 3. kwatch is NOT cleared. The first poll that sees it
# writes "kstop" into gates.txt before it kills anything; every line of the decision is then NOT DECIDED (stopped).
# Exit 0 done, 1 busy, 2 a bad argument / arm file, 3 a kernel error, 4 port_gap4.sh end failed, 5 engines left after 8080
# stopped, 6 hard refusal, 7 a signal, 8 the priority rule, 9 another instance.
# --dry-run: the read-only pre-gap checks (a refusal is printed and the plan goes on), the selftests, the configs, the plans
# and the frozen rules (under work/r24/gaps/scratch/dry/GAP), then every command, printed; no lock, no GPU query, no kernel
# check, no port_gap4, no request, no engine. --mock: (gap-mock-test.sh only) every tool a stub under scratch/mock; the
# rules run for real on the stubs' outputs; never kills a real process, never queries the GPU, writes no NOTES.md / alert.
set -u -o pipefail
exec 8>&- 9>&-     # no inherited lock descriptor reaches a child (this script holds none itself)
WS=/home/USER/ai-speed-testing/strata-compare
case ${2:-} in ""|--dry-run|--mock) ;; *) echo "usage: gap-r24.sh ARMFILE [--dry-run | --mock] (got '${2:-}'): nothing run"; exit 2;; esac
[ $# -le 2 ] && [ -n "${1:-}" ] && [ -f "${1:-}" ] || { echo "usage: gap-r24.sh ARMFILE [--dry-run | --mock]: no arm file '${1:-}': nothing run"; exit 2; }
GD=$WS/work/r24/gaps
ARMF=$(readlink -f "$1")
DRY=0; [ "${2:-}" = --dry-run ] && DRY=1
MOCK=0; [ "${2:-}" = --mock ] && MOCK=1
[ $MOCK = 0 ] && unset WORKWIN_NOW WORKWIN_STATE GAP_DEADLINE_MIN   # (the verify pass: test overrides never reach a real run)
M=$GD/scratch/mock
[ $MOCK = 1 ] && { [ -x $M/lib/with_server.sh ] || { echo "--mock needs work/r24/gaps/gap-mock-test.sh's stubs"; exit 2; }; }
# ---- one instance at a time: before anything touches an output folder; the pid file is not inside one
PIDF=$WS/tmp/r24gap.driver.pid; [ $MOCK = 1 ] && PIDF=$M/driver.pid
alive_driver() { [ -n "$1" ] && kill -0 "$1" 2> /dev/null && tr '\0' ' ' < /proc/$1/cmdline 2> /dev/null | grep -q 'gap-r24'; }
if [ $DRY = 0 ]; then
  for try in 1 2; do
    ( set -o noclobber; echo $$ > $PIDF ) 2> /dev/null && break
    op=$(cat $PIDF 2> /dev/null)
    if alive_driver "$op"; then echo "another gap-r24.sh (pid $op) is running: not started, nothing touched"; exit 9; fi
    [ $try = 1 ] && rm -f $PIDF || { echo "the pid file $PIDF could not be taken: not started, nothing touched"; exit 9; }
  done
  [ "$(cat $PIDF 2> /dev/null)" = "$$" ] || { echo "the pid file $PIDF is not this driver's: not started, nothing touched"; exit 9; }
  trap '[ "$(cat $PIDF 2> /dev/null)" = "$$" ] && rm -f $PIDF' EXIT
fi
export RB_CACHE=$WS/tmp/r24                       # (before env.sh: its tool caches and TMPDIR go there)
[ $DRY = 1 ] && export RB_CACHE=$GD/scratch/rb-cache
[ $MOCK = 1 ] && export RB_CACHE=$M/rb-cache
source $WS/bringup/lib/env.sh
unset GUARD_MEM_GIB GUARD_VRAM_MIB GUARD_SWAP_GROW_GIB GUARD_VRAM_MODE GUARD_FOLLOW_PORT LR_MAX SPEED_FILE PROF_SAMPLING EXE ENVX NSYS COLD REF PIN_CACHE
for v in $(compgen -e | grep '^STRATA_'); do [ "$v" = STRATA_MON_GPU ] || unset "$v"; done   # no stray switch reaches an engine
for v in $(compgen -e | grep -E '^(PAID_SEARCH|SQ_|R24_)'); do unset "$v"; done   # nor a paid-search run id, a sampled-test or mock knob
export EVICT_GLOB="$WS/models/ISTA-GSQ-RCO/IQ3_S/*.gguf"
P=$WS/.venv/bin/python; PY="$P -I -B"
RR=$GD/r24_rules.py; FWH=$GD/fw_harness.py
CLIENT=$WS/work/r23/confirm-0213/confirm_client.py; CRULES=$WS/work/r23/confirm-0213/confirm0213_rules.py
AFR=$WS/work/r23/afetch-gap/afetch_rules.py; FR=$WS/work/r23/basalt_fix_rules.py
SQ=$WS/work/r23/sampled-qwen/sq.py; SQC=$WS/work/r23/sampled-qwen/sq_client.py; PFY=$WS/work/r22/pf_yardstick.py
KR=$WS/work/r22; LIB=$WS/bringup/lib; GAP8=$WS/results/r22/gap8/pfy; RESD=$WS/results/r24/gaps
LOCKPID=$WS/tmp/port-gap.lockpid; HOLD=/home/USER/ai/deep-research/tmp/bench2.hold
NOTE=$WS/configs/usability/bin/ntfy-note.py; STATE=$WS/work/qwen4-kit/hfwatch/state.json
SRVSH=$LIB/srv.sh; STOPMON=$WS/scripts/stopmon.sh; SERVEDCFG=$WS/configs/P028x.json
B_SHA=153ce47d3ef0          # the daily on 8080 (engine-r23afetch): never this gap's
GPU5080=GPU-UUID-RTX5080   # the RTX 5080 (hard-coded, review 11-13: X8 runs on it alone)
NVRMCHK=$WS/work/r24/pregap-nvrm-check.sh; CORPUSCLIENT=$GD/corpus_client.py; C256CLIENT=$GD/c256_client.py   # (C256: Karl 11-14)
WORKWIN=$WS/work/r24/schedule/workwin.py   # Karl 11-13: the working window (the mock sets WORKWIN_NOW / WORKWIN_STATE)
STEAM_NAMES="steam steamwebhelper"   # exact comm names (pgrep -x), never a -f pattern
NVSMI_T=20; GPUCLEAR_N=12; GPUCLEAR_S=5; GW_S=5; KL_S=2; KGRACE_N=10; KGRACE_S=2; KTERM_S=10; RW_S=2
MEMFLOOR_MB=12288   # the standing MemAvailable floor (12 GB): under it on 2 polls in a row (KL_S apart) a step's programs are stopped
ENGNAMES="strata strata-host"; LOCKF=$WS/tmp/gpu-test.lock
KERR=$WS/tmp/r19/KERNEL_ERROR   # kwatch's marker of a kernel error (never taken from the environment, never cleared here)
OTHER_UNITS="post-p5-chain gate0213 confirm0213 repro1111 prafetch-gap"
if [ $MOCK = 1 ]; then   # every tool, folder and lock file under scratch/mock; the real configs and stored data are only read
  export R24_MOCK_DIR=$M R24_FORMATS=$M/FORMATS.md
  LIB=$M/lib; KR=$M/kr; CLIENT=$M/clients/client.py; SQ=$M/sq/sq.py; SQC=$M/sq/sq_client.py; PFY=$M/lib/pf_yardstick.py
  LOCKPID=$M/lockpid; HOLD=$M/hold; NOTE=$M/lib/ntfy-note.py; STATE=$M/state.json; SRVSH=$M/lib/srv.sh; STOPMON=$M/lib/stopmon.sh
  KERR=$M/kernel_error; LOCKF=$M/gpu-test.lock; ENGNAMES=r24mock-eng; OTHER_UNITS=""; RESD=$M/res
  NVRMCHK=$M/lib/pregap-nvrm-check.sh; CORPUSCLIENT=$M/clients/client.py; C256CLIENT=$M/clients/client.py
  NVSMI_T=1; GPUCLEAR_N=2; GPUCLEAR_S=1; GW_S=0.3; KL_S=0.3; KGRACE_N=3; KGRACE_S=0.2; KTERM_S=1; RW_S=0.3
  export PATH=$M/bin:$PATH        # (nvidia-smi is a stub there)
fi
rr() { nice -n 19 $PY $RR "$@" 8>&- 9>&- < /dev/null; }          # r24_rules.py (CPU only)
fwh() { nice -n 19 $PY $FWH "$@" 8>&- 9>&- < /dev/null; }        # fw_harness.py (CPU only)
afr() { nice -n 19 $PY $AFR "$@" 8>&- 9>&- < /dev/null; }        # afetch_rules.py (its priority rule)
br() { nice -n 19 $PY $FR br "$@" 8>&- 9>&- < /dev/null; }       # basalt_rules.py's subcommands (envcli, envcheck, kl)
# ---- the arm file (before any output folder: a broken arm file touches nothing)
AC=$(rr armcheck $ARMF 2>&1) || { echo "the arm file $ARMF does not check out: $(echo "$AC" | tail -1 | cut -c1-300): nothing run"; exit 2; }
acv() { echo "$AC" | sed -n "s/^$1 //p" | head -1; }
GAP=$(acv GAP); OURS=$(acv OURS); ESHA=$(acv ESHA); EXE=$(acv EXE); UNITS=$(acv UNITS); [ "$UNITS" = - ] && UNITS=""
MAXM=${GAP_DEADLINE_MIN:-$(acv MAXMIN)}; WORST_OVER=$(acv WORSTOVER); TITLE=$(acv TITLE); EST=$(acv ESTIMATE)
SQSPEC=$(acv SQ | cut -d' ' -f1); SQARMS=$(acv SQ | cut -d' ' -f2-); SQCAND=$(acv SQCAND); SQMAX=$(acv SQMAX)
[ "$OURS" = - ] && OURS=""
PRIV=$(acv PRIV); [ "$PRIV" = - ] && PRIV=""
# PUB = results/r24/gaps/GAP (what may be read: decision / summary / gates / rules / result); O = every output (PUB itself,
# or for a private gap the private folder)
PUB=$WS/results/r24/gaps/$GAP; LOGD=$WS/logs/r24/gaps/$GAP; PRIO_DONE=$WS/tmp/r24-$GAP-priority-done
[ $DRY = 1 ] && { PUB=$GD/scratch/dry/$GAP; LOGD=$GD/scratch/dry/$GAP-logs; [ -n "$PRIV" ] && PRIV=$GD/scratch/dry/$GAP-private; }
[ $MOCK = 1 ] && { PUB=$M/out; LOGD=$M/logs; PRIO_DONE=$M/r24-$GAP-priority-done; }
O=$PUB
[ -n "$PRIV" ] && { umask 077; O=$PRIV/gaps/$GAP; LOGD=$PRIV/logs/$GAP; }
HOLDTAG="r24 gap $GAP"
LP=r24$(echo $GAP | tr 'A-Z' 'a-z')$(date +%m%d%H%M)
CF=$O/configs; S=$O/summary.txt; G=$O/gates.txt; EL=$O/englog; FG=$O/foreign; RQ=$O/req; WSO=$O/with_server; TSV=$O/plan.tsv; PLAN=$O/reqplan.json
PREV=""
if [ $DRY = 0 ] && [ $MOCK = 0 ] && [ -n "$(find $EL $RQ $FG -mindepth 1 -print -quit 2> /dev/null; ls $O/t0.txt 2> /dev/null)" ]; then
  PREV=$O-prev-$(date +%m%d-%H%M%S); mv $O $PREV        # (only what a gap writes counts; the rules judge only this attempt's files)
  [ "$PUB" != "$O" ] && [ -d $PUB ] && mv $PUB $PUB-prev-$(date +%m%d-%H%M%S)
fi
[ $DRY = 1 ] && rm -rf $O $LOGD $PUB
[ $MOCK = 1 ] && rm -rf $O $PUB
mkdir -p $O $CF $EL $FG $RQ $WSO $LOGD $O/rec $O/fw $O/lines $O/trace $O/slogs $PUB
# a private gap: the driver's stderr (a tool's traceback could quote a record) goes to its private logs, not to the
# starter's log under results/ (stdout = the summary's lines only)
[ -n "$PRIV" ] && exec 2>> $LOGD/driver-stderr.log
[ $DRY = 0 ] && [ $MOCK = 0 ] && mkdir -p $WS/tmp/r24 $WS/logs
say() { echo "=== $(date '+%F %T') $*" | tee -a $S; }
gate() { echo "$1 $2 ${*:3} [r24 $(date '+%m-%d %H:%M')]" >> $G; say "  gate $*"; }
gst() { grep "^$1 " $G 2> /dev/null | tail -1 | cut -d' ' -f2; }   # a gate's last status ("" = not written)
mocked() { [ $DRY = 1 ] || [ $MOCK = 1 ]; }
alert() { mocked && { say "(dry run / mock: would alert: $1 - $2)"; return 0; }; notify-send -a "Strata gaps" -u critical "$1" "$2" 2> /dev/null || true; }
note() { mocked && { say "(dry run / mock: would send the ntfy note: $1 - $2)"; return 0; }; $NOTE "$1" "$2" >> $S 2>&1 8>&- 9>&- < /dev/null || say "(the ntfy note did not go out)"; }
notes_line() { mocked && { say "(dry run / mock: would add to NOTES.md: $1)"; return 0; }; printf -- '- %s r24 GAP %s (%s; work/r24/gaps/gap-r24.sh arms/%s.json, results/r24/gaps/%s/): %s\n' "$(date '+%m-%d %H:%M')" "$GAP" "$TITLE" "$GAP" "$GAP" "$1" >> $WS/NOTES.md; }
KFAIL=0; PRIO=0; GAPOPEN=0; ENDING=0; T0=$(date +%s); DEADLINE=$(( T0 + MAXM * 60 )); WDG=""; KILLED=0; JP=""; EP=""; NVP=""
PRE=""; T0T=0; CLK=$(getconf CLK_TCK)   # T0T = the gap's open in clock ticks since boot (the processes' start ticks: the same clock)
kc() { $LIB/kcheck.sh "r24-$GAP-$1" > /dev/null 8>&- 9>&- < /dev/null || { say "KERNEL CHECK FAILED after $1"; KFAIL=1; gate kfail FAIL "after $1"; return 1; }; }
left() { echo $(( DEADLINE - $(date +%s) )); }
kerr_check() {   # (Karl 11-09) a kernel error recorded by kwatch: no further step (end_gap then stops at once, the daily back)
  [ -e $KERR ] && [ $KFAIL = 0 ] && { KFAIL=1; say "a kernel error is recorded ($(head -c 160 $KERR 2> /dev/null | tr '\n' ' ')): no further step"; gate kfail FAIL "a kernel error is recorded (kwatch not cleared)"; }
  return 0
}
ok_to_go() { kerr_check; [ $KFAIL = 0 ] && [ $PRIO = 0 ] && [ $(left) -gt 0 ]; }
fits() { ok_to_go && [ $(left) -ge $(awk -v m="$1" 'BEGIN {printf "%d", m * 60}') ]; }   # a step starts only if its minimum ends before the deadline
sha12() { sha256sum "$1" | cut -c1-12; }
jget() { nice -n 19 $P -I -B -c "import json, sys; print(json.load(open(sys.argv[1]))$2)" "$1"; }
elog() { jget "$1" "['log']"; }
exe_of() { jget "$1" "['exe']"; }
slog() { ls -t $WS/bringup/out/logs/server_$1_*.log 2> /dev/null | head -1; }
[ $MOCK = 1 ] && slog() { ls -t $M/slogs/server_$1_*.log 2> /dev/null | head -1; }
privslog() { ls -t $O/slogs/server_$1_*.log 2> /dev/null | head -1; }   # (a private gap: SRV_LOG_DIR = $O/slogs)
nrecs() { local f n=0; for f in "$@"; do [ -f "$f" ] && n=$(( n + $(grep -c . "$f") )); done; echo $n; }
ppid_of() { local s; s=$(cat /proc/$1/stat 2> /dev/null) || return 0; s=${s##*) }; set -- $s; echo "${2:-}"; }
memav() { awk '/^MemAvailable/ {printf "%d", $2 / 1048576}' /proc/meminfo; }
memav_mb() {   # MemAvailable in MB (--mock: scratch/mock/memav.mb "MB [PID]" while it is not empty and PID, if given, lives)
  local v u
  if [ $MOCK = 1 ] && [ -s $M/memav.mb ]; then
    read -r v u < $M/memav.mb
    if [ -z "${u:-}" ] || kill -0 "$u" 2> /dev/null; then echo $v; return 0; fi
  fi
  awk '/^MemAvailable/ {printf "%d", $2 / 1024}' /proc/meminfo
}
engines_left() {
  local x out=""
  if [ $MOCK = 1 ]; then for x in $ENGNAMES; do pgrep -x $x > /dev/null && out="$out $x"; done; [ "${MOCK_ENGINES_LEFT:-0}" = 1 ] && out="$out strata-host"; echo $out; return 0; fi
  for x in strata strata-host strata-vision strata-dsv41 llama-server ollama; do pgrep -x $x > /dev/null && out="$out $x"; done; echo $out
}
listener8080() { ss -H -ltnp "( sport = :8080 )" 2> /dev/null | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2; }
ours() { local d; for d in $OURS; do case "$1" in "$d"/*) return 0;; esac; done; return 1; }   # this gap's binaries (arm file's dirs)
uptk() { awk -v c=$CLK '{printf "%d", $1 * c}' /proc/uptime; }
ptick() { local s; s=$(cat /proc/$1/stat 2> /dev/null) || { echo 0; return 0; }; s=${s##*) }; set -- $s; echo ${20}; }
our_exe_pids() {
  local d a=()
  for d in $OURS; do a+=(-o -lname "$d/*"); done
  [ ${#a[@]} -gt 0 ] || return 0
  find /proc/[0-9]*/exe -maxdepth 0 \( "${a[@]:1}" \) 2> /dev/null | cut -d/ -f3 | sort -un
}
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
ours_running() { local p ex; for p in $(our_exe_pids); do ex=$(readlink /proc/$p/exe 2> /dev/null) || continue; ours_new $p "$ex" && echo $p; done; }
kill_ours() {   # this gap's programs still running after a step: 20 s to exit, then TERM, 10 s, KILL; KILLED = how many
  local p i n=0
  KILLED=0
  [ $GAPOPEN = 1 ] && [ $ENDING = 0 ] || return 0
  for i in $(seq $KGRACE_N); do [ -z "$(ours_running)" ] && return 0; sleep $KGRACE_S; done
  for p in $(ours_running); do kill -TERM $p 2> /dev/null && n=$((n + 1)); done
  sleep $KTERM_S
  for p in $(ours_running); do kill -KILL $p 2> /dev/null; done
  KILLED=$n
  [ $n = 0 ] || say "  stopped $n program(s) of this gap left after its step"
}
CLEANED=""
test_cleanup() {   # after every test-server step, however it ended: the guard and server.py, a server still on 8081, the
  # monitor, this gap's programs. 0 = nothing was left; 1 = CLEANED names it (the caller voids the start)
  local lab=$1 gp c pg me sig
  CLEANED=""
  if [ $MOCK = 1 ]; then   # (the mock: a stub server; this gap's fake engines are found and stopped for real)
    if [ -e $M/leftover ]; then rm -f $M/leftover; PORT=8081 $SRVSH stop > /dev/null 2>&1; CLEANED="the test server's guard and its server (mock)"; say "  stopped $CLEANED, left after the run"; fi
    $STOPMON $lab > /dev/null 2>&1
    kill_ours
    [ $KILLED -gt 0 ] && CLEANED="${CLEANED:+$CLEANED, }$KILLED program(s)"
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
  [ $KILLED -gt 0 ] && CLEANED="${CLEANED:+$CLEANED, }$KILLED program(s)"
  [ -z "$CLEANED" ]
}
lock_sweep() {   # before port_gap4 end and in on_signal: nothing of this gap may still run or hold the test lock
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
    case $cmd in *monitor-$LP-*|*srv-$LP-*|*$LP-*|*$O/*) kill -TERM $p 2> /dev/null; bad="$bad $p(this gap's leftover, stopped)";;
      *) bad="$bad $p($(cat /proc/$p/comm 2> /dev/null) holds the test lock)";; esac
  done
  [ -n "$bad" ] && { say "  lock sweep before the end:$bad"; gate lock_sweep INFO "$bad"; sleep 3; }
  return 0
}
wdg_stop() { local c; [ -n "$WDG" ] || return 0; for c in $(pgrep -P $WDG 2> /dev/null); do kill $c 2> /dev/null; done; kill $WDG 2> /dev/null; WDG=""; }
STEAM=0
steam_running() {   # Karl 11-13: Steam beside the GPU work triggered the NVRM DMA-mapping failures (exact comm names, read-only)
  local x
  if [ $MOCK = 1 ]; then [ -e $M/steam-on ] || { [ -n "${MOCK_STEAM_PRE_AT:-}" ] && [ "${STEAM_ASK:-}" = "$MOCK_STEAM_PRE_AT" ]; }; return; fi
  for x in $STEAM_NAMES; do pgrep -x $x > /dev/null && return 0; done
  return 1
}
ww_check() {   # Karl 11-13 (working hours): workwin.py may-start WORST (the deadline + the overrun); 2 = outside the window
  local out rc
  out=$(/usr/bin/python3 -I -B $WORKWIN may-start $((MAXM + WORST_OVER)) 8>&- 9>&- < /dev/null 2>&1); rc=$?
  say "  the working window ($((MAXM + WORST_OVER)) min worst case): $(echo "$out" | tail -1 | cut -c1-200)"
  [ $rc = 0 ] && return 0
  refuse busy "outside the working window: $(echo "$out" | tail -1 | cut -c1-200)"
}
nvrm_check() {   # Karl 11-13: work/r24/pregap-nvrm-check.sh - 0 PASS; 2 not yet (busy: retry later); anything else refused (an alert)
  local out rc
  out=$(bash $NVRMCHK 8>&- 9>&- < /dev/null 2>&1); rc=$?
  say "  $(echo "$out" | tail -1 | cut -c1-300)"
  case $rc in
    0) return 0;;
    2) refuse busy "the pre-gap NVRM check: not yet ($(echo "$out" | tail -1 | cut -c1-160))";;
    *) refuse hard "the pre-gap NVRM check FAILED ($(echo "$out" | tail -1 | cut -c1-160))";;
  esac
}
preflight() {   # the reviewed rule: no measurement on the GPU lock, no other gap, no model server but the daily; no Steam
  local l p q apps bad="" x
  steam_running && { refuse busy "Steam is running (Karl 11-13: no gap beside Steam; the starter retries)"; return 1; }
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
foreign() {   # GPU users that are not this gap's: an engine process (exact names) or an NVIDIA compute process holding >= 512
  # MiB (or an unknown amount) that is not one of this gap's own programs (ours_new); nvidia-smi not answering = "not clear"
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
kerr_poll() {   # kerr_poll [TAG]: a kernel error -> this gap's programs killed at once, again at EVERY poll while the marker
  # exists, the running job's tree too; the first poll writes "kstop INFO ... during TAG" into gates.txt BEFORE anything is killed
  local p ex
  [ -e $KERR ] || return 0
  [ -e $O/kerr.seen ] || touch $O/kerr.seen
  mkdir $O/kerr.seen.d 2> /dev/null && echo "kstop INFO a kernel-error marker seen during ${1:-a step} [r24 $(date '+%m-%d %H:%M:%S')]" >> $G
  [ $ENDING = 0 ] || return 0   # (never during port_gap4.sh end: the daily starting there is not this gap's)
  for p in $(our_exe_pids); do ex=$(readlink /proc/$p/exe 2> /dev/null) || continue; ours_new $p "$ex" && kill -KILL $p 2> /dev/null; done
  kill_tree "$JP"
  return 0
}
vmswap() {   # vmswap PID: its VmSwap in kB ("" when unreadable); (--mock: scratch/mock/vmswap.kB while that file exists)
  if [ $MOCK = 1 ] && [ -s $M/vmswap.kB ]; then cat $M/vmswap.kB; return 0; fi
  awk '/^VmSwap:/ {print $2}' /proc/$1/status 2> /dev/null
}
swapchk() {   # swapchk OUT RSS: (the standing swap rule: a program with VmSwap > 0 fails its step) every program of this gap
  # running now with VmSwap > 0 -> one line in OUT; the largest VmHWM seen -> RSS (one number, kB)
  local p ex kb hw old
  for p in $(our_exe_pids); do
    ex=$(readlink /proc/$p/exe 2> /dev/null) || continue; ours_new $p "$ex" || continue
    kb=$(vmswap $p); [[ $kb =~ ^[0-9]+$ ]] && [ $kb -gt 0 ] && echo "$(date +%T) pid $p (${ex##*/}) VmSwap $kb kB" >> $1
    hw=$(awk '/^VmHWM:/ {print $2}' /proc/$p/status 2> /dev/null); old=$(cat $2 2> /dev/null || echo 0)
    [[ $hw =~ ^[0-9]+$ ]] && [ $hw -gt ${old:-0} ] && echo $hw > $2
  done
  return 0
}
steam_kill() {   # steam_kill TAG: (Karl 11-13: Steam beside GPU work is the trigger) Steam appeared during a GPU step: its
  # programs killed by PID and the job's tree; $FG/TAG.steam marks it (wstop: steam_TAG FAIL, the step NOT DECIDED)
  local p ex
  [ -s $FG/$1.steam ] || echo "$(date +%T) Steam appeared during $1: the step's programs were stopped" > $FG/$1.steam
  for p in $(our_exe_pids); do ex=$(readlink /proc/$p/exe 2> /dev/null) || continue; ours_new $p "$ex" && kill -KILL $p 2> /dev/null; done
  kill_tree "$JP"
}
gwatch() {   # gwatch FLAG OUT [cpu]: every GW_S s while FLAG exists: the kernel poll, foreign GPU users >> OUT, VmSwap / VmHWM,
  # and (a GPU step) Steam: it appearing kills the step (steam_kill)
  local tg=$(basename ${2%.foreign}) sw=${2%.foreign}.swap rs=${2%.foreign}.rss kind=${3:-gpu}
  while [ -e $1 ] && kill -0 $$ 2> /dev/null; do
    kerr_poll $tg; foreign | sed "s/^/$(date +%T) /" >> $2; swapchk $sw $rs; kerr_poll $tg
    [ "$kind" = cpu ] || ! steam_running || steam_kill $tg
    sleep $GW_S
  done
}
memchk() {   # memchk TAG LOWCOUNT: (the 12 GB floor) MemAvailable under MEMFLOOR_MB on 2 polls in a row while the step is on ->
  # $FG/TAG.mem (wstop writes mem_TAG FAIL), this gap's new programs killed by PID and the job's tree; echoes the new LOWCOUNT
  local a p ex
  a=$(memav_mb)
  if [[ $a =~ ^[0-9]+$ ]] && [ $a -lt $MEMFLOOR_MB ]; then
    if [ $(( $2 + 1 )) -ge 2 ]; then
      [ -s $FG/$1.mem ] || echo "$(date +%T) MemAvailable $a MB < $MEMFLOOR_MB MB on 2 polls in a row: the step's programs were stopped" > $FG/$1.mem
      for p in $(our_exe_pids); do ex=$(readlink /proc/$p/exe 2> /dev/null) || continue; ours_new $p "$ex" && kill -KILL $p 2> /dev/null; done
      kill_tree "$JP"
    fi
    echo $(( $2 + 1 ))
  else
    echo 0
  fi
}
kloop() { local tg=$(basename ${1%.watching}) lo=0; while [ -e $1 ] && kill -0 $$ 2> /dev/null; do kerr_poll $tg; lo=$(memchk $tg $lo); sleep $KL_S; done; }
mem_start() {   # mem_start TAG: no step starts under the floor (mem_TAG FAIL "not started")
  local a; a=$(memav_mb)
  [[ $a =~ ^[0-9]+$ ]] && [ $a -lt $MEMFLOOR_MB ] || return 0
  gate mem_$1 FAIL "not started: MemAvailable $a MB < $MEMFLOOR_MB MB"; return 1
}
gpu_clear() {   # gpu_clear NAME: no foreign GPU user and no leftover program of this gap before the step (up to 60 s)
  local i f
  for i in $(seq $GPUCLEAR_N); do
    f=$(foreign; o_=$(ours_running | tr '\n' ' '); [ -n "$o_" ] && echo "this gap's own program(s) still running: $o_")
    [ -z "$f" ] && return 0; sleep $GPUCLEAR_S
  done
  gate foreign_$1 FAIL "not started: $(echo "$f" | head -1) still after $(( GPUCLEAR_N * GPUCLEAR_S )) s"
  return 1
}
WGP=""; KGP=""
lim_s() { if [ $MOCK = 1 ] && [ -n "${MOCK_LIMIT_S:-}" ]; then echo $MOCK_LIMIT_S; else awk -v m="$1" 'BEGIN {printf "%d", m * 60}'; fi; }
runwatch() {   # runwatch JOB SECONDS TAG: past SECONDS the job's whole tree is stopped by PID and $FG/TAG.timeout marks it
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
wstart() { rm -f $FG/$1.foreign $FG/$1.swap $FG/$1.timeout $FG/$1.mem $FG/$1.rss $FG/$1.steam; touch $FG/$1.watching; gwatch $FG/$1.watching $FG/$1.foreign ${2:-gpu} 8>&- 9>&- < /dev/null & WGP=$!
  kloop $FG/$1.watching 8>&- 9>&- < /dev/null & KGP=$!; }
wreap() { local i; [ -n "${1:-}" ] || return 0; for i in $(seq 40); do kill -0 $1 2> /dev/null || { wait $1 2> /dev/null; return 0; }; sleep 1; done; kill $1 2> /dev/null; }
wstop() {    # one foreign GPU user seen = foreign_NAME FAIL; VmSwap > 0 = swap_NAME FAIL; past its limit = timeout_NAME FAIL;
  # under the 12 GB floor = mem_NAME FAIL - either way the start is left out (named)
  rm -f $FG/$1.watching; wreap "$WGP"; wreap "$KGP"; WGP=""; KGP=""
  [ -s $FG/$1.mem ] && gate mem_$1 FAIL "$(head -1 $FG/$1.mem | cut -c1-200) - left out"
  if [ -s $FG/$1.steam ]; then   # (Steam appeared during the step: it was stopped - NOT DECIDED; no further GPU step)
    gate steam_$1 FAIL "$(head -1 $FG/$1.steam | cut -c1-200) - NOT DECIDED (left out)"
    [ $STEAM = 1 ] || gate steam FAIL "Steam started during the gap (during $1, the step stopped): no further GPU step; the daily comes back once Steam is gone"
    STEAM=1
  fi
  [ -s $FG/$1.foreign ] && gate foreign_$1 FAIL "seen during $1 ($(wc -l < $FG/$1.foreign) sample(s)): $(head -1 $FG/$1.foreign | cut -c1-160) - left out"
  [ -s $FG/$1.timeout ] && gate timeout_$1 FAIL "$(head -1 $FG/$1.timeout | cut -c1-200) - left out"
  [ -s $FG/$1.swap ] && gate swap_$1 FAIL "VmSwap > 0 during $1: peak $(grep -o 'VmSwap [0-9]*' $FG/$1.swap | awk '$2 > m {m = $2} END {print m + 0}') kB ($(wc -l < $FG/$1.swap) sample(s); $(head -1 $FG/$1.swap | cut -c1-120)) - left out (a program with VmSwap > 0 fails its step)"
  return 0
}
nvstart() {   # nvstart TAG LIMIT_MIN: SM / memory clocks, power, temperature, utilization every 500 ms during the step (X5: recorded)
  mkdir -p $O/nvsmi
  ( exec timeout -k 5 $(( $(lim_s $2) + 120 )) nvidia-smi --query-gpu=index,clocks.sm,clocks.mem,power.draw,temperature.gpu,utilization.gpu \
      --format=csv,noheader -lms 500 > $O/nvsmi/$1.csv 2> /dev/null < /dev/null 8>&- 9>&- ) & NVP=$!
}
nvstop() { [ -n "$NVP" ] && { kill_tree $NVP; wait $NVP 2> /dev/null; }; NVP=""; }

# ---------------------------------------------------------------- the priority rule (Karl 11-09), its override
PRIOWHY=""
prio_note() { case $1 in *"PRIORITY OVERRIDDEN"*)
  [ -n "$(gst priority_override)" ] || { gate priority_override INFO "$(echo "$1" | tail -1 | cut -c1-300)"; say "  THE PRIORITY HOLD IS OVERRIDDEN ($PRIO_DONE): the gap goes on"; };; esac; }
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
       say "(the priority check before $1 could not read the watch state - going on; it reads it again before the next step)"
       return 0;;
  esac
}

# ---------------------------------------------------------------- the step kinds
watch_job() {   # watch_job TAG LIMIT_MIN [cpu]: JP set; the watch (a GPU step: Steam too), the limit, the wait, the reaping
  wstart $1 ${3:-gpu}; rwstart $JP $2 $1
  wait $JP; JP=""
  rwstop
  [ -n "$EP" ] && { wait $EP; EP=""; }
  kerr_check
  wstop $1
}
pre_step() {   # pre_step TAG WHAT: Steam, the priority rule, no foreign GPU user / leftover, the memory floor; 1 = not started
  STEAM_ASK=$1
  if steam_running; then
    STEAM_ASK=""
    [ $STEAM = 1 ] || gate steam FAIL "Steam started during the gap (seen before $1): no further GPU step; the daily comes back once Steam is gone"
    STEAM=1; say "STEAM is running: $1 not started (no further GPU step)"; gate skip_$1 INFO "Steam is running"; return 1
  fi
  STEAM_ASK=""
  prio "$2" || return 1
  gpu_clear $1 || { say "$1 NOT started (a foreign GPU user, a leftover, or nvidia-smi not answering)"; return 1; }
  mem_start $1 || { say "$1 NOT started (MemAvailable under the 12 GB floor)"; return 1; }
}
rcgate() {   # rcgate TAG FILE: the chain's "TAG chain rc N" line -> start_TAG INFO, rc_TAG FAIL unless 0
  local rcl rcn
  rcl=$(grep -o "$1 chain rc [0-9]*" $2 2> /dev/null | tail -1); rcn=${rcl##* }
  gate start_$1 INFO "${rcl:-no rc line}; $(nrecs $RQ/$1/rec.jsonl) client record(s)"
  [ -n "$rcl" ] && [ "$rcn" = 0 ] || gate rc_$1 FAIL "the client chain $([ -n "$rcl" ] && echo "ended rc $rcn" || echo 'wrote no rc line (the server did not start, or the run was stopped)') - the start is left out"
}
srvstep() {   # srvstep TAG CONFIG SET LIMIT NVSMI REC REPLAY SAME CLIENT: one fresh test server + the client's requests
  local t=$1 cfg=$2 set_=$3 lim=$4 nv=$5 rec=$6 rpl=$7 same=$8 client=${9:-confirm} lab=$LP-$1 L off eo=$EL/$1.englog cl sl
  if [ "$rpl" != - ] && [ ! -s "$rpl" ]; then gate skip_$t INFO "the replay source $rpl is missing (its record or fixture step did not pass)"; return 1; fi
  pre_step $t "the start $t" || return 1
  L=$(elog $cfg); mkdir -p $(dirname $L); touch $L; off=$(stat -c %s $L)
  [ "$rec" != - ] && rm -f "$rec"
  case $client in
    corpus:*) cl="$PY $CORPUSCLIENT http://127.0.0.1:8081 $RQ/$t --plan $PLAN --corpus-plan $O/corpus-${client#corpus:}.json --label $lab --elog-base $off";;
    c256:*) cl="$PY $C256CLIENT http://127.0.0.1:8081 $RQ/$t --kind ${client#c256:} --label $lab --elog-base $off";;
    *) cl="$PY $CLIENT http://127.0.0.1:8081 $RQ/$t --plan $PLAN --set $set_ --label $lab --elog-base $off";;
  esac
  # (a private gap: srv.sh writes the server log under $O/slogs - SRV_LOG_DIR - and the client is told where it is)
  [ -n "$PRIV" ] && cl="$cl --server-log \$(ls -t $O/slogs/server_${lab}_*.log 2> /dev/null | head -1)"
  say "start $t: $lab ($(basename $cfg), $(case $client in confirm) echo "set $set_";; c256:*) echo "the C256 client, ${client#c256:}";; *) echo "the corpus client, ${client#corpus:}";; esac))"
  ( env PAID_SEARCH_KIND=test ${PRIV:+SRV_LOG_DIR=$O/slogs} $LIB/with_server.sh $lab $cfg -- "$PY $RR envchk $cfg --sha $ESHA --gate env_$t --gates $G && $cl; echo \"$t chain rc \$?\"" 8>&- 9>&- < /dev/null > $WSO/$t.txt 2>&1 ) &
  JP=$!
  [ "$nv" = 1 ] && nvstart $t $lim
  watch_job $t $lim
  nvstop
  if [ -n "$PRIV" ]; then   # (a private gap: only the lines that hold no request / response text reach the summary)
    grep -E "engine pid [0-9]+:|ENGINE |ready|exited|GUARD|chain rc|corpus client:|refused \(nothing sent\)" $WSO/$t.txt | cut -c1-300 | tee -a $S
  else grep -E "engine pid [0-9]+:|ENGINE |ready|exited|refus|Error|GUARD|Traceback|chain rc|WARNING|done:|vram after load|c256 client|^  [a-z0-9]+: " $WSO/$t.txt | cut -c1-300 | tee -a $S; fi
  test_cleanup $lab || gate void_$t FAIL "the run left $CLEANED behind (stopped) - the start is left out"
  tail -c +$((off + 1)) $L > $eo
  sl=$(slog $lab)
  if [ -n "$PRIV" ]; then   # (private: the server log is in $O/slogs already; one left elsewhere is moved in)
    if [ -n "$sl" ] && [ -f "$sl" ]; then mv "$sl" $O/slogs/ && sl=$O/slogs/$(basename "$sl"); else sl=$(privslog $lab); fi
  fi
  [ -n "$(gst env_$t)" ] && rr lines $ARMF $t $cfg $eo --engine-out $RQ/$t/engine.out --server-log $RQ/$t/server.out ${sl:+--server-log $sl} \
    --facts $O/lines/$t.json --gate line_$t --gates $G | tee -a $S
  rcgate $t $WSO/$t.txt
  if [ "$rec" != - ]; then   # the start's own window record: it must validate (record steps: the work; replays: what they did)
    if [ -s "$rec" ]; then fwh validate $rec --json $O/rec/$t.json ${PRIV:+--redact} --gate rec_$t --gates $G | tail -1 | tee -a $S
    else gate rec_$t FAIL "the engine wrote no window record ($rec)"; fi
  fi
  if [ "$rpl" != - ] && [ -s "$rec" ]; then
    case $same in */*) fwh fidelity $rpl $rec --prefix ${PRIV:+--redact} --gate fid_$t --gates $G | tail -1 | tee -a $S;;
      *) fwh fidelity $rpl $rec ${PRIV:+--redact} --gate fid_$t --gates $G | tail -1 | tee -a $S;; esac
  fi
  case $same in
    -) ;;
    info:*) rr samework $O ${same#info:} $t --gate sameinfo_$t --gates $G | tee -a $S;;
    */*) rr samework $O ${same#*/} $t --ref-out $(rr gapdir ${same%%/*}) --subset --gate same_$t --gates $G | tee -a $S;;
    *) rr samework $O $same $t --gate same_$t --gates $G | tee -a $S;;
  esac
  [ -s $FG/$t.rss ] && cp $FG/$t.rss $FG/$t.rss.kb
  kc $t
  return 0
}
e7step() {   # e7step TAG CONFIG REF LIMIT: exact7 at pin 2500 (its 7 engine starts checked as they start: envcli --mode e7)
  local t=$1 cfg=$2 ref=$3 lim=$4 lab=$LP-$1 rl=c13
  case $ref in -) ;; label:*) rl=${ref#label:};; *) rl=$LP-$ref;; esac
  pre_step $t "exact7 $t" || return 1
  mkdir -p $O/e7
  say "exact7 $t: $lab ($(basename $cfg)) against $(case $ref in -) echo 'C*13 (INFO only: the base run)';; label:*) echo "the stored run $rl";; *) echo "$rl (this gap's $ref)";; esac)"
  ( PIN_CACHE=2500 REF=$rl $LIB/exact7.sh $lab $cfg 2>&1 | tail -9 > $O/e7/$t.out ) 8>&- 9>&- < /dev/null &
  JP=$!
  ( br envcli $EXE $cfg --job $JP --mode e7 --kill --gate env_$t --gates $G 2>&1 | tail -2 | tee -a $S ) 8>&- 9>&- < /dev/null &
  EP=$!
  watch_job $t $lim
  kill_ours
  tee -a $S < $O/e7/$t.out > /dev/null
  if [ -s $FG/$t.steam ]; then gate e7_$t NOTDECIDED "exact7 $t was stopped by Steam appearing - NOT DECIDED (never a difference)"
  elif [ "$ref" != - ]; then rr e7gate $O/e7/$t.out --gate e7_$t --gates $G | tee -a $S
  else gate e7_$t INFO "the base run: $(grep -E '^exact7 ' $O/e7/$t.out | head -2 | tr '\n' ' ' | cut -c1-200)"; fi
  kc $t
}
l40step() {   # l40step TAG CONFIG OUTDIR LIMIT: pf_yardstick long40 (its engine checked as it starts: envcli --mode pfy)
  local t=$1 cfg=$2 od=$3 lim=$4
  pre_step $t "long40 $t" || return 1
  mkdir -p $O/pfy40
  say "long40 $t: pf_yardstick run $(basename $cfg) -> $od"
  ( $P $LIB/guard.py $LP-$t -- $P -I $PFY run $cfg $od --set long40 2>&1 | grep -v "^engine:" | tail -3 > $O/pfy40/$t.out ) 8>&- 9>&- < /dev/null &
  JP=$!
  ( br envcli $EXE $cfg --job $JP --mode pfy --kill --gate env_$t --gates $G 2>&1 | tail -2 | tee -a $S ) 8>&- 9>&- < /dev/null &
  EP=$!
  watch_job $t $lim
  kill_ours
  if [ -s $FG/$t.steam ]; then gate l40_$t NOTDECIDED "long40 $t was stopped by Steam appearing - NOT DECIDED"
  elif grep -q "^40 prompts, 40 logit rows" $O/pfy40/$t.out 2> /dev/null; then gate l40_$t PASS "$(head -1 $O/pfy40/$t.out)"
  else gate l40_$t FAIL "pf_yardstick: $(tail -1 $O/pfy40/$t.out 2> /dev/null | cut -c1-200)"; fi
  kc $t
}
cpustep() {   # cpustep TAG TOOL ARGS LIMIT: the CPU parts (nice 19) under the same watch as every step (review 11-13): the
  # memory floor before and during it, its time limit, the kernel poll; the tool runs as JP (a stop kills its tree)
  local t=$1 tool=$2 args=$3 lim=$4 a1 a2 a3 a4 rc cmd=()
  IFS=, read -r a1 a2 a3 a4 <<< "$args"
  mem_start $t || { say "$t NOT started (MemAvailable under the 12 GB floor)"; return 0; }
  case $tool in
    fixtures) [ "$(gst rec_$a1)" = PASS ] || { gate fix_$t FAIL "the record $a1 does not validate (rec_$a1 $(gst rec_$a1))"; return 0; }
              cmd=($PY $FWH fixtures $O/rec/$a1.wrec $O/fw --gate fix_$t --gates $G);;
    resplit) [ "$(gst rec_$a1)" = PASS ] || { gate rsp_$t FAIL "the record $a1 does not validate (rec_$a1 $(gst rec_$a1))"; return 0; }
             cmd=($PY $FWH resplit $O/rec/$a1.wrec $O/fw/N$a2.wrec --width $a2 --gate rsp_$t --gates $G);;
    fwcompare) cmd=($PY $FWH compare $O/rec/$a1.wrec $O/rec/$a2.wrec $O/rec/$a3.wrec $O/fw/fixtures.json --gate fwc_$t --gates $G);;
    tracecheck) [ -s $O/trace/$a1.bin ] || { gate trc_$t FAIL "no trace file $O/trace/$a1.bin (the step $a1 wrote none)"; return 0; }
                cmd=($PY $FWH tracecheck $O/trace/$a1.bin --gate trc_$t --gates $G);;
    widthcmp) cmd=($PY $FWH widthcmp $O/rec/$a1.wrec $O/rec/$a2.wrec --json $O/fw/$t.json --gate fww_$t --gates $G); [ "$a3" = same ] && cmd+=(--same);;
    kernelcmp) cmd=($PY $FWH kernelcmp $O/rec/$a1.wrec $O/rec/$a2.wrec $O/rec/$a3.wrec --wref $(rr gapdir ${a4:-A1})/fw/WCMP.json --gate hcd_$t --gates $G);;
    kl) mkdir -p $O/pfy40; for x in ref unfused cpushare; do ln -sfn $GAP8/$x $O/pfy40/$x; done
        cmd=($PY $FR br kl $O/pfy40 --ref ref --refs unfused,cpushare --cands "$args" --set long40 --mode old --gates $G);;
    speedcheck) cmd=($PY $RR speedcheck $ARMF $O $a1 --gate $a2 --gates $G);;
    sqids) rm -f $O/sq/ids.rc; cmd=(bash -c "$PY $SQ ids $O/sq $SQARMS > $O/sq/ids.out 2>&1; echo \$? > $O/sq/ids.rc");;
    sqdecide) rm -f $O/sq/decide.rc; cmd=(bash -c "$PY $SQ decide $O/sq > $O/sq/decide.out 2>&1; echo \$? > $O/sq/decide.rc");;
  esac
  say "cpu $t: $tool $args"
  ( nice -n 19 "${cmd[@]}" 8>&- 9>&- < /dev/null > $O/cpu-$t.out 2>&1 ) &
  JP=$!
  watch_job $t $lim cpu
  tee -a $S < $O/cpu-$t.out > /dev/null
  case $tool in
    sqids) rc=$(cat $O/sq/ids.rc 2> /dev/null)
           [ "$rc" = 0 ] && gate sqids_$t PASS "sq.py ids: $(tail -1 $O/sq/ids.out | cut -c1-200)" || gate sqids_$t FAIL "sq.py ids rc ${rc:-none}: $(tail -1 $O/sq/ids.out 2> /dev/null | cut -c1-200)";;
    sqdecide) rc=$(cat $O/sq/decide.rc 2> /dev/null); rr sqgate $O/sq/decision.txt --rc ${rc:-2} --gate sq_$SQCAND --gates $G | tee -a $S;;
  esac
  return 0
}
tbstep() {   # tbstep TAG PIN LIMIT: a pinned standalone GPU test binary (X8: P4's), once, alone, on the 5080
  local t=$1 pin=$2 lim=$3 bin args
  bin=$(rr pininfo $pin | sed -n 's/^BIN //p'); args=$(rr pininfo $pin | sed -n 's/^ARGS //p')
  pre_step $t "the test binary $t" || return 1
  mkdir -p $O/$t
  args=${args//\{out\}/$O/$t}
  say "test binary $t: $bin $args (CUDA_VISIBLE_DEVICES the 5080)"
  ( env CUDA_VISIBLE_DEVICES=$GPU5080 $bin $args > $O/$t/out.txt 2>&1 8>&- 9>&- < /dev/null; echo "rc $?" >> $O/$t/out.txt ) &
  JP=$!
  watch_job $t $lim
  kill_ours
  rr pingate $pin $O/$t/out.txt --step $t --gate x8_$t --gates $G | tee -a $S
  kc $t
}
x14step() {   # x14step TAG PIN LIMIT: the X14 command once (nice 19, CPU only; 8080 is down), the worker layout sampled
  local t=$1 pin=$2 lim=$3 cmd fold out_ rc i p
  cmd=$(rr pininfo $pin | sed -n 's/^CMD //p'); fold=$(rr pininfo $pin | sed -n 's/^FOLDER //p'); out_=$(rr pininfo $pin | sed -n 's/^OUT //p')
  pre_step $t "the X14 run" || return 1
  mkdir -p $O/x14
  say "X14 $t: in $fold: $cmd (nice 19; output $out_)"
  ( env --chdir=$fold nice -n 19 bash -c "$cmd" > $O/x14/run.out 2>&1 8>&- 9>&- < /dev/null; echo "rc $?" >> $O/x14/run.out ) &
  JP=$!
  ( jp=$JP; sleep 2; while kill -0 $jp 2> /dev/null; do for p in $(our_exe_pids); do   # (review 11-13: every ~5 s until it ends)
        echo "$(date +%T) pid $p $(readlink /proc/$p/exe 2> /dev/null): $(grep -h Cpus_allowed_list /proc/$p/task/*/status 2> /dev/null | sort | uniq -c | tr -s ' \n' ' ')"
        ps -L -o tid=,psr=,comm= -p $p 2> /dev/null | sort -k2 -n | tr '\n' ';'; echo
      done; sleep ${X14_SAMPLE_S:-5}; done > $O/x14/layout.txt 2>&1 8>&- 9>&- < /dev/null ) &
  EP=$!
  watch_job $t $lim cpu   # (X14: CPU only, 8080 down - Steam does not stop it; pre_step refused it if Steam ran before)
  kill_ours
  rc=$(grep -o '^rc [0-9]*$' $O/x14/run.out | tail -1 | cut -d' ' -f2)
  [ -f "$fold/$out_" ] && cp "$fold/$out_" $O/x14/
  if [ "$rc" = 0 ] && [ -f "$fold/$out_" ]; then gate x14_$t PASS "exit 0, $out_ copied, $(grep -c . $O/x14/layout.txt 2> /dev/null) layout line(s)"
  else gate x14_$t FAIL "exit ${rc:-none}; output ${out_} $([ -f "$fold/$out_" ] && echo present || echo missing)"; fi
  kc $t
}
sqsrv() {   # sqsrv TAG ARM LIMIT: one served arm of the sampled test (work/r23/sampled-qwen STEPS form)
  local t=$1 arm=$2 lim=$3 cfg=$O/sq/cfg/$2.json lab=$LP-$1 L off exe
  pre_step $t "the sampled start $t" || return 1
  exe=$(exe_of $cfg); L=$(elog $cfg); mkdir -p $(dirname $L); touch $L; off=$(stat -c %s $L)
  say "sampled start $t: arm $arm ($lab)"
  ( env PAID_SEARCH_KIND=test $LIB/with_server.sh $lab $cfg -- "$PY $FR br envcheck $exe $cfg --gate env_$t --gates $G && $PY $SQ envcheck $O/sq $arm && SQ_SPEC=$O/sq/spec.json SQ_ARM=$arm SQ_LABEL=$lab SQ_ELOG_BASE=$off SQ_BUDGET_S=$(( $(lim_s $lim) - 60 )) $PY $SQC http://127.0.0.1:8081 $O/sq/$arm; echo \"$t chain rc \$?\"" 8>&- 9>&- < /dev/null > $WSO/$t.txt 2>&1 ) &
  JP=$!
  watch_job $t $lim
  grep -E "ENV CHECK|refus|Error|Traceback|chain rc|done" $WSO/$t.txt | cut -c1-300 | tee -a $S
  test_cleanup $lab || gate void_$t FAIL "the run left $CLEANED behind (stopped) - the start is left out"
  tail -c +$((off + 1)) $L > $EL/$t.englog
  rcgate $t $WSO/$t.txt
  kc $t
}
sqscore() {   # sqscore TAG LIMIT: the sampled test's scorer (one CLI engine; checked as it starts: sq.py envwatch --kill)
  local t=$1 lim=$2 rc erc
  pre_step $t "the scorer" || return 1
  say "the sampled test's scorer $t: $SQARMS (max $SQMAX min)"
  ( $P $LIB/guard.py $LP-$t -- $P $SQ score $O/sq $SQARMS --max-min $SQMAX > $O/sq/score-run.txt 2>&1; echo $? > $O/sq/score.rc ) 8>&- 9>&- < /dev/null &
  JP=$!
  ( $PY $SQ envwatch $JP $O/sq --kill > $O/sq/envwatch.out 2>&1; echo $? > $O/sq/envwatch.rc ) 8>&- 9>&- < /dev/null &
  EP=$!
  watch_job $t $lim
  kill_ours
  rc=$(cat $O/sq/score.rc 2> /dev/null); erc=$(cat $O/sq/envwatch.rc 2> /dev/null)
  [ "$rc" = 0 ] && [ "$erc" = 0 ] && gate sqsc_$t PASS "sq.py score rc 0, envwatch rc 0" || gate sqsc_$t FAIL "sq.py score rc ${rc:-none}, envwatch rc ${erc:-none}: $(tail -1 $O/sq/score-run.txt 2> /dev/null | cut -c1-160)"
  kc $t
}

# ---------------------------------------------------------------- refusals, the signal trap, the end
DRYREF=0
refuse() {   # refuse busy|hard WHY - before the gap, nothing changed. busy: exit 1 (the starter retries); hard: an alert, exit 6
  if [ $DRY = 1 ]; then DRYREF=$((DRYREF + 1)); say "DRY RUN: the real run would REFUSE ($1) here: $2"; return 1; fi
  echo "not started ($1): $2 - nothing changed" > $O/result.txt
  say "NOT STARTED ($1): $2 - nothing changed"
  if [ "$1" = hard ]; then
    notes_line "not started: $2 - nothing changed"
    alert "r24 gap $GAP not started" "$(echo "$2" | cut -c1-120); nothing changed"; publish; exit 6
  fi
  publish; exit 1
}
hold() {   # the priority rule before the gap: final (exit 8), an alert, nothing changed
  if [ $DRY = 1 ]; then DRYREF=$((DRYREF + 1)); say "DRY RUN: the real run would be HELD by the priority rule here: $1"; return 1; fi
  echo "HELD by the priority rule (Karl 11-09), before the gap: $1 - nothing changed; the day-one work goes first (override: $PRIO_DONE with a dated reason line, only on Karl's word)" > $O/result.txt
  say "HELD (priority rule): $1 - nothing changed"
  notes_line "HELD by the priority rule before the gap: $1 - nothing changed; day-one work first"
  alert "r24 gap $GAP held" "open Qwen4 Flash weights were found: the day-one work goes first; the gap did not start"
  publish; exit 8
}
on_signal() {   # stopped from outside: result.txt, the NOTES line and the alert FIRST, then this gap's leftovers
  trap - TERM INT HUP
  say "SIGNAL: the driver was stopped"
  wdg_stop; nvstop
  kill_tree "$JP"
  local st
  if [ $ENDING = 1 ]; then
    st="the driver was stopped while port_gap4.sh end was running: do NOT run end a second time blindly - check first whether 8080 serves the daily, whether tmp/port-gap.lockpid and the research-queue hold are gone"
  elif [ $GAPOPEN = 1 ]; then
    st="the gap may still be open (tmp/port-gap.lockpid): close it with work/r22/port_gap4.sh end"
  elif grep -q '^gapend ' $G 2> /dev/null; then
    st="the gap had already closed (port_gap4.sh end had run; the stop came during the CPU checks after it - rerun r24_rules.py decide)"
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
  alert "r24 gap $GAP interrupted" "the driver was stopped; $( [ $ENDING = 1 ] && echo 'during the end: check 8080 before anything else' || { [ $GAPOPEN = 1 ] && echo 'the gap may still be open' || { grep -q '^gapend ' $G 2> /dev/null && echo 'the gap had already closed' || echo 'the gap was not open'; }; }); $l80"
  if [ $GAPOPEN = 1 ] && [ $ENDING = 0 ] && [ $T0T -gt 0 ]; then test_cleanup "$LP-" || true; lock_sweep; fi
  publish; exit 7
}
publish() {   # a private gap: only the text that holds no corpus goes to results/r24/gaps/GAP (decision, summary, gates, rules, result)
  local f
  [ "$PUB" = "$O" ] && return 0
  for f in $([ $MOCK = 1 ] && echo $M/slogs || echo $WS/bringup/out/logs)/server_$LP-*_*.log; do   # (a stopped start's server log too)
    [ -f "$f" ] && mv "$f" $O/slogs/ 2> /dev/null
  done
  for f in result.txt result-line.txt decision.txt decision.json summary.txt gates.txt rules.txt; do [ -f $O/$f ] && cp $O/$f $PUB/$f; done
  return 0
}
finish() { wdg_stop; echo "$1" > $O/result.txt; say "RESULT: $1"; notes_line "$1"; publish; exit $2; }
answers8080() {   # 8080 listens AND its /health answers within 5 s and says "loaded": true; 127.0.0.1; --mock: MOCK_8080_DOWN=1 = not
  if [ $MOCK = 1 ]; then [ "${MOCK_8080_DOWN:-0}" = 0 ]; return; fi
  ss -H -ltn "( sport = :8080 )" 2> /dev/null | grep -q . && curl -s -m 5 http://127.0.0.1:8080/health 8>&- 9>&- < /dev/null 2> /dev/null | grep -q '"loaded": *true'
}
daily_check() {   # after port_gap4.sh end: 8080 answers, its engine is the binary configs/P028x.json names, the config unchanged
  local l e s want
  if [ $MOCK = 1 ]; then
    answers8080 && gate daily_back PASS "(mock) 8080 answers" || gate daily_back FAIL "(mock) 8080 does not answer"
  else
    l=$(listener8080); e=$( [ -n "$l" ] && pgrep -P "$l" -x "strata|strata-host" | head -1)
    s=$( [ -n "$e" ] && sha12 /proc/$e/exe 2> /dev/null); want=$(sha12 "$(exe_of $SERVEDCFG)" 2> /dev/null)
    if answers8080 && [ -n "$s" ] && [ "$s" = "$want" ]; then gate daily_back PASS "8080 answers (/health loaded), its engine $s = configs/P028x.json's"
    else gate daily_back FAIL "8080 $(answers8080 && echo answers || echo 'does NOT answer'), its engine '${s:-none}' (want $want)"; fi
  fi
  [ "$(sha256sum $SERVEDCFG | cut -c1-64)" = "$SCFG0" ] && gate served_cfg PASS "configs/P028x.json unchanged since the start (nothing switched)" \
    || gate served_cfg FAIL "configs/P028x.json CHANGED during the gap (not by this driver: it never writes it) - check it"
  [ "$(gst daily_back)" = PASS ] || alert "r24 gap $GAP: the daily is not back as configured" "after port_gap4.sh end: $(grep '^daily_back ' $G | tail -1 | cut -d' ' -f3- | cut -c1-120)"
}
wait_kwatch() {   # after a kernel error: kwatch writes its marker first and kills engines after; wait until it exited (25 s at most)
  [ $MOCK = 1 ] && return 0
  local i kp; kp=$(cat $WS/tmp/r19/kwatch.pid 2> /dev/null)
  for i in $(seq 1 25); do { [ -n "$kp" ] && kill -0 "$kp" 2> /dev/null; } || return 0; sleep 1; done
}
d8080() { [ -e $KERR ] && wait_kwatch; answers8080 && echo "the daily back on 8080 (it answers now)" || echo "8080 may be down (kwatch stops every engine on a kernel error): check 8080"; }
after_gap() {   # CPU only, nice 19, after the end: the decision
  [ $MOCK = 1 ] && [ -n "${MOCK_AFTER_SLEEP:-}" ] && { say "(mock) after_gap sleeps $MOCK_AFTER_SLEEP s"; sleep $MOCK_AFTER_SLEEP; }
  rr decide $ARMF $O --quiet > $O/decide.out 2>&1 || say "r24_rules.py decide failed - rerun it by hand ($PY $RR decide $ARMF $O): $(tail -1 $O/decide.out)"
  [ -f $O/decision.txt ] && tee -a $S < $O/decision.txt > /dev/null
  return 0
}
steam_wait() {   # Karl 11-13: the daily comes back only once Steam is gone (an alert every 30 min while it waits)
  local n=0
  while steam_running; do
    [ $((n % 60)) = 0 ] && { say "Steam is running: the daily waits for it to exit"; alert "r24 gap $GAP: waiting for Steam" "the gap's steps stopped; the daily comes back once Steam has exited"; }
    n=$((n + 1)); sleep $([ $MOCK = 1 ] && echo 0.3 || echo 30)
  done
  return 0
}
end_gap() {   # the lock sweep, then port_gap4.sh end, once (the daily back on 8080: nothing of it changed)
  [ $GAPOPEN = 1 ] || return 0
  steam_wait
  gate gapend INFO "the gap's steps ended $(( ($(date +%s) - T0) / 60 )) min after the open (the gates after this line are the end's and the CPU checks')"
  if [ $KFAIL = 1 ]; then   # (Karl 11-09: any new Xid or kernel error -> stop at once, the daily back, an alert; kwatch NOT cleared)
    say "KERNEL ERROR during the gap: stopping and bringing the daily back; kwatch is not cleared"
    [ -e $KERR ] && head -c 300 $KERR | sed 's/^/  /' | tee -a $S > /dev/null
    lock_sweep
    ENDING=1
    if $KR/port_gap4.sh end 8>&- 9>&- < /dev/null 2>&1 | tee -a $S; then
      ENDING=0; GAPOPEN=0
      alert "r24 gap $GAP stopped: kernel error" "a kernel error during the gap; it stopped at once; $(d8080); kwatch not cleared"
    else
      alert "r24 gap $GAP: kernel error, 8080 not back" "a kernel error during the gap and port_gap4 end failed: 8080 and the research queue need a look"
    fi
    after_gap
    finish "KERNEL ERROR during the gap - stopped at once, $([ $GAPOPEN = 0 ] && d8080 || echo '8080 NOT back (port_gap4.sh end failed)'); kwatch not cleared; partial results in decision.txt: $(cat $O/result-line.txt 2> /dev/null)" 3
  fi
  lock_sweep
  say "port_gap4.sh end: the daily back on 8080 - nothing switched"
  ENDING=1
  if ! $KR/port_gap4.sh end 8>&- 9>&- < /dev/null 2>&1 | tee -a $S; then
    say "port_gap4.sh end FAILED: 8080 and the research queue need a look"
    alert "r24 gap $GAP: 8080 not back" "port_gap4 end failed after the gap; 8080 and the research queue need a look"
    after_gap
    finish "port_gap4.sh end FAILED - 8080 and the research queue need a look; the results are in decision.txt: $(cat $O/result-line.txt 2> /dev/null)" 4
  fi
  ENDING=0; GAPOPEN=0
  daily_check
}

# ================================================================ 0 before the gap (no GPU; 8080 untouched)
: > $G
[ -n "$PREV" ] && say "an earlier attempt's outputs moved to $PREV"
SCFG0=$(sha256sum $SERVEDCFG | cut -c1-64)
say "r24 GAP $GAP: $TITLE (work/r24/gaps/gap-r24.sh, arm file $(basename $ARMF) $(sha12 $ARMF)) - measurements only, nothing switches$([ $DRY = 1 ] && echo ' [DRY RUN]')$([ $MOCK = 1 ] && echo ' [MOCK RUN: every tool a stub under scratch/mock]')"
echo "$AC" | grep -E '^(HARD|SOFT) ' | sed 's/^/  arm file: /' | tee -a $S
nvrm_check   # (Karl 11-13: before anything else)
hold_foreign() { [ -e $HOLD ] && ! grep -qF "$HOLDTAG" $HOLD 2> /dev/null; }   # the research queue held by someone else
hold_foreign && refuse busy "the research queue is held by someone else (bench2.hold: $(head -c 120 $HOLD 2> /dev/null | tr '\n' ' '))"
PR=$(afr priority --state $STATE --override $PRIO_DONE); PRC=$?; say "  $PR"
case $PRC in 0) prio_note "$PR";; 10) hold "$(echo "$PR" | cut -c1-300)";; *) refuse busy "the priority rule cannot be checked: $PR";; esac
if [ $MOCK = 0 ] && [ $DRY = 0 ]; then
  for u in $UNITS $OTHER_UNITS; do systemctl --user is-active -q $u 2> /dev/null && refuse busy "the unit $u is running"; done
  preflight   # (the cheap busy checks before the long pre-gap work; again right before the gap opens)
fi
# -- the arm file's HARD needs (the engine pinned and built, FORMATS.md adapted, the P1 switch names, the X14 command, ...)
HN=$(echo "$AC" | grep -c '^HARD ')
[ "$HN" = 0 ] || refuse hard "the arm file's needs are not met ($HN): $(echo "$AC" | sed -n 's/^HARD //p' | head -3 | tr '\n' ';' | cut -c1-400)"
# -- the files
if [ $MOCK = 0 ]; then
  for f in $RR $FWH $CLIENT $CRULES $AFR $FR $WS/work/r23/basalt_rules.py $WS/work/r23/switch-gap/c2_client.py $KR/port_gap4.sh \
           $LIB/with_server.sh $LIB/srv.sh $LIB/kcheck.sh $LIB/guard.py $LIB/exact7.sh $LIB/run.sh $SRVSH $STOPMON $NOTE $PFY $SERVEDCFG; do
    [ -f $f ] || refuse hard "missing: $f"
  done
  grep -qE "^SERVED_KNOWN=\"[^\"]*$B_SHA" $KR/port_gap4.sh || refuse hard "work/r22/port_gap4.sh does not know the daily's engine $B_SHA"
  [ "$(sha12 "$(exe_of $SERVEDCFG)")" = $B_SHA ] || refuse hard "configs/P028x.json does not name the daily's engine $B_SHA"
  free=$(df --output=avail -B1G $WS/results | tail -1 | tr -d ' ')
  [ "${free:-0}" -ge 10 ] || refuse hard "only ${free} GB free on results/"
fi
# -- the selftests (synthetic data, under scratch/)
if [ $MOCK = 0 ] || [ "${MOCK_SELFTEST:-0}" = 1 ]; then
  ST_=$GD/scratch/selftest-gap; [ $DRY = 1 ] && ST_=$GD/scratch/selftest-dry; [ $MOCK = 1 ] && ST_=$GD/scratch/selftest-mock
  rr selftest $ST_/rules > $O/selftest-rules.out 2>&1 || refuse hard "r24_rules.py selftest failed ($(tail -1 $O/selftest-rules.out | cut -c1-160))"
  fwh selftest $ST_/fw > $O/selftest-fw.out 2>&1 || refuse hard "fw_harness.py selftest failed ($(tail -1 $O/selftest-fw.out | cut -c1-160))"
  say "  $(tail -1 $O/selftest-rules.out); $(tail -1 $O/selftest-fw.out)"; rm -rf $ST_
fi
# -- the step configs, the step plan, the request plan, the sampled test, the frozen rules
MC=$(rr configs $ARMF $CF --out $O --log-dir $LOGD --gate cfg --gates $G 2>&1 | tail -1); say "  $(echo "$MC" | cut -c1-400)"
[ "$(gst cfg)" = PASS ] || refuse hard "the step configs do not check out: $(echo "$MC" | cut -c1-200)"
PLN=$(rr plan $ARMF $TSV --out $O --cf $CF --gate plan --gates $G 2>&1 | tail -1); say "  $(echo "$PLN" | cut -c1-400)"
[ "$(gst plan)" = PASS ] || refuse hard "the step plan could not be made: $(echo "$PLN" | cut -c1-200)"
mapfile -t STEPS < $TSV
if grep -qP '^\S+\t(serve)\t' $TSV; then
  RP=$(nice -n 19 $PY $CRULES plan $PLAN --gate reqplan --gates $G 8>&- 9>&- < /dev/null 2>&1 | tail -1); say "  request plan: $(echo "$RP" | cut -c1-300)"
  [ "$(gst reqplan)" = PASS ] || refuse hard "the request plan could not be made: $(echo "$RP" | cut -c1-200)"
fi
for w_ in $(cut -f12 $TSV | grep '^corpus:' | sort -u | cut -d: -f2); do   # B1: the corpus client's plans (numbers and sha256 only)
  CP=$(rr corpusplan $ARMF $w_ $O/corpus-$w_.json --gate cplan_$w_ --gates $G 2>&1 | tail -1); say "  $(echo "$CP" | cut -c1-300)"
  [ "$(gst cplan_$w_)" = PASS ] || refuse hard "the corpus plan ($w_) could not be made: $(echo "$CP" | cut -c1-160)"
done
if [ -n "$SQSPEC" ]; then
  mkdir -p $O/sq
  DV=$(nice -n 19 $PY $SQ derive $SQSPEC $O/sq 8>&- 9>&- < /dev/null 2>&1 | tail -3 | tr '\n' ' '); case $DV in *"derive OK"*) gate sqderive PASS "$(echo "$DV" | cut -c1-300)";; *) gate sqderive FAIL "$(echo "$DV" | cut -c1-300)";; esac
  [ "$(gst sqderive)" = PASS ] || refuse hard "the sampled test could not be derived: $(echo "$DV" | cut -c1-200)"
  nice -n 19 $PY $SQ rule $O/sq/spec.json > $O/sq/rule.txt 2>&1 8>&- 9>&- < /dev/null || refuse hard "the sampled test's rule could not be frozen"
fi
rr rules $ARMF $O/rules.txt | sed 's/^/  /' | tee -a $S
say "  estimate: $EST min with 8080 down (the arm file); deadline $MAXM min for new steps after the open; 8080 down ~$((MAXM + WORST_OVER)) min at most"
if [ $DRY = 1 ]; then
  say "DRY RUN: would check that no other gap / test lock / model server but the daily ($B_SHA) / 8081 listener is there, that the kernel-log watcher runs, and a kernel check"
  say "DRY RUN: the gap would now run:"
  say "  GAP_MAX_MIN=$((MAXM + WORST_OVER)) $KR/port_gap4.sh begin \"$HOLDTAG: ...\"; the watchdog (open at deadline + 20 min: one critical alert); the priority rule; deadline $MAXM min after it opens"
  for line in "${STEPS[@]}"; do
    IFS=$'\t' read -r t k c set_ mn lim wh c8 c9 c10 c11 c12 <<< "$line"
    case $k in
      serve) say "  $t serve (min $mn / limit $lim min, when $wh): with_server.sh $LP-$t $c -- \"envchk --sha $ESHA && $(case $c12 in confirm) echo "confirm_client.py --plan $PLAN --set $set_";; c256:*) echo "c256_client.py --kind ${c12#c256:}";; *) echo "corpus_client.py --corpus-plan $O/corpus-${c12#corpus:}.json";; esac)\"; lines; $([ "$c9" != - ] && echo "record $c9 -> validate; ")$([ "$c10" != - ] && echo "replays $c10 -> fidelity; ")$([ "$c11" != - ] && echo "samework vs $c11; ")$([ "$c8" = 1 ] && echo 'nvidia-smi clocks; ')kcheck";;
      exact7) say "  $t exact7 (min $mn / limit $lim): PIN_CACHE=2500 REF=$([ "$c8" != - ] && echo "$LP-$c8" || echo c13) $LIB/exact7.sh $LP-$t $c; envcli e7 --kill; e7gate";;
      long40) say "  $t long40 (min $mn / limit $lim): guard.py -- pf_yardstick.py run $c $c8 --set long40; envcli pfy --kill";;
      cpu) say "  $t cpu (limit $lim, when $wh): $c8 $c9";;
      testbin) say "  $t test binary (min $mn / limit $lim, when $wh): pin $c8 ($(rr pininfo $c8 | tr '\n' ' ' | cut -c1-160))";;
      x14) say "  $t X14 (min $mn / limit $lim): pin $c8 ($(rr pininfo $c8 | tr '\n' ' ' | cut -c1-200)); the layout sampled";;
      sqserve) say "  $t sampled start (min $mn / limit $lim, when $wh): arm $c8: with_server.sh $LP-$t $c -- \"br envcheck && sq.py envcheck && sq_client.py\"";;
      sqscore) say "  $t the scorer (min $mn / limit $lim, when $wh): guard.py -- sq.py score $O/sq $SQARMS --max-min $SQMAX; sq.py envwatch --kill";;
    esac
  done
  say "  the lock sweep; $KR/port_gap4.sh end; the daily checked; kcheck; then (CPU) $PY $RR decide $ARMF $O; result.txt, NOTES.md, ntfy"
  steam_running && say "DRY RUN: Steam is running now - the real run would refuse (busy) until it is gone"
  ww_check
  say "DRY RUN done: $DRYREF refusal(s) would stop the real run now"
  publish; exit 0
fi
# -- right before the gap: the busy checks again, the kernel
preflight
nvrm_check
if [ $MOCK = 0 ]; then
  [ -f $WS/tmp/r19/kwatch.pid ] && kill -0 "$(cat $WS/tmp/r19/kwatch.pid)" 2> /dev/null || refuse hard "the kernel-log watcher is not running"
  [ -e $KERR ] && refuse hard "a kernel-error marker is present (tmp/r19/KERNEL_ERROR): Karl clears kwatch"
  $LIB/kcheck.sh r24-$GAP-pre > /dev/null 8>&- 9>&- < /dev/null || refuse hard "a kernel check fails before the gap"
else
  [ -e $KERR ] && refuse hard "a kernel-error marker is present (mock)"
fi
hold_foreign && refuse busy "the research queue is held by someone else (bench2.hold: $(head -c 120 $HOLD 2> /dev/null | tr '\n' ' '))"
PR=$(afr priority --state $STATE --override $PRIO_DONE); PRC=$?
case $PRC in 0) prio_note "$PR";; 10) hold "$(echo "$PR" | cut -c1-300)";; *) refuse busy "the priority rule cannot be checked: $PR";; esac
ww_check   # (Karl 11-13: the gap's worst case must end inside the working window - right before port_gap4.sh begin)
trap on_signal TERM INT HUP

# ================================================================ 1 the gap
# (the verify pass MUST: begin can wait without limit - a Jan job, a research run, the quiet window, Steam, a DeepSeek
# session - so the window is asked again INSIDE begin, right before it takes the lock and stops 8080: PG_MAY_START; its
# "no" = begin's exit 75, its own hold lifted, 8080 untouched - busy here, nothing measured)
GAP_MAX_MIN=$((MAXM + WORST_OVER)) PG_MAY_START="/usr/bin/python3 -I -B $WORKWIN may-start $((MAXM + WORST_OVER))" \
  $KR/port_gap4.sh begin "$HOLDTAG: $TITLE (r24, measurements only, nothing switches)" 8>&- 9>&- < /dev/null 2>&1 | tee -a $S; BRC=${PIPESTATUS[0]}
if ! { [ -s $LOCKPID ] && kill -0 "$(cat $LOCKPID)" 2> /dev/null; }; then
  grep -qF "$HOLDTAG" $HOLD 2> /dev/null && rm -f $HOLD
  [ "$BRC" = 75 ] && refuse busy "outside the working window: it closed while port_gap4.sh begin waited (checked right before the lock; 8080 untouched, nothing measured)"
  refuse busy "the gap did not open (our hold removed)"
fi
GAPOPEN=1; T0=$(date +%s); T0T=$(uptk); DEADLINE=$(( T0 + MAXM * 60 ))
PRE=$( { for x in $ENGNAMES; do pgrep -x $x; done; } | sort -un | tr '\n' ' ')   # (never this gap's to stop)
echo "$T0 $(date -Is)" > $O/t0.txt
[ -n "$PRE" ] && say "engine processes running as the gap opened (8080's, stopping; never stopped by this gap): $(pre_alive)"
if [ $MOCK = 0 ]; then   # the watchdog: still open 20 min past the deadline -> one critical alert (a hang the deadline cannot cut)
  ( exec 8>&- 9>&- < /dev/null > /dev/null 2>&1; sleep $(( MAXM * 60 + 1200 )); kill -0 $$ 2> /dev/null && [ -s $LOCKPID ] && kill -0 "$(cat $LOCKPID)" 2> /dev/null \
      && notify-send -a "Strata gaps" -u critical "r24 gap $GAP overrun" "the gap is still open 20 min past its deadline: 8080 may be down" ) &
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

# ---- 2 the steps
say "2 the steps of $GAP: $(cut -f1 $TSV | tr '\n' ' ')"
for line in "${STEPS[@]}"; do
  { [ $KFAIL = 1 ] || [ $PRIO = 1 ]; } && break
  IFS=$'\t' read -r t k c set_ mn lim wh c8 c9 c10 c11 c12 <<< "$line"
  [ $STEAM = 1 ] && [ "$k" != cpu ] && { gate skip_$t INFO "Steam is running: no further GPU step"; continue; }
  wy=$(rr when $ARMF $t --gates $G) || { say "skipped $t ($wy)"; gate skip_$t INFO "when: $wy"; continue; }
  fits $mn || { say "skipped $t (under $mn min to the deadline, a kernel check or the priority rule)"; gate skip_$t INFO "the deadline: $(( $(left) / 60 )) min left, $mn needed"; continue; }
  case $k in
    serve) srvstep $t $c $set_ $lim $c8 $c9 $c10 $c11 $c12 || true;;
    exact7) e7step $t $c $c8 $lim || true;;
    long40) l40step $t $c $c8 $lim || true;;
    cpu) cpustep $t $c8 $c9 $lim || true;;
    testbin) tbstep $t $c8 $lim || true;;
    x14) x14step $t $c8 $lim || true;;
    sqserve) sqsrv $t $c8 $lim || true;;
    sqscore) sqscore $t $lim || true;;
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
$LIB/kcheck.sh r24-$GAP-after > /dev/null 8>&- 9>&- < /dev/null || { KA=FAILED; KWHY="${KWHY:+$KWHY; }the kernel check after the daily came back failed (see kwatch.log)"; }
[ $KA = ok ] && gate kcheck_after PASS "the kernel check after the daily came back" || gate kcheck_after FAIL "$KWHY"
say "8080 was down for about $DOWN min; kernel check after the gap: $KA"
[ $KA = ok ] || alert "r24 gap $GAP: kernel error after the steps" "$KWHY; $(d8080); kwatch not cleared"
after_gap
RL=$(cat $O/result-line.txt 2> /dev/null || echo "decision missing - rerun r24_rules.py decide")
if [ $KA != ok ]; then
  finish "KERNEL ERROR after the gap's steps ($KWHY) - $(d8080) ($DOWN min after the open), kwatch not cleared, nothing switched; the results: $RL" 3
fi
if [ $PRIO = 1 ]; then
  alert "r24 gap $GAP stopped" "open Qwen4 Flash weights were found during the gap: it ended early, the daily is back; the day-one work goes first"
  finish "STOPPED by the priority rule (Karl 11-09: day-one work first; $PRIOWHY); the daily back after $DOWN min, nothing switched; what ran: $RL" 8
fi
note "r24 gap $GAP done" "Measurements only, nothing switched; 8080 back after $DOWN min ($(gst daily_back)). $(echo "$RL" | cut -c1-160)"
finish "DONE (measurements only, nothing switched; 8080 down $DOWN min; the daily back: $(gst daily_back); kernel check after: $KA): $RL" 0

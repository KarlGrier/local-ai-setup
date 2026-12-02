#!/bin/bash
# gap-pr-afetch.sh - r23 (written 2026-11-11 at the desk, NOT RUN; only --dry-run and the --mock test ran): THE PR GAP for the
# upstream pull request "STRATA_ADAPT_FETCH beside helper GPUs" (branch adapt-fetch-beside-helper, worktree strata-pr-afetch =
# current upstream main + our patch + its docs row; engine-pr-afetch). Karl 11-11: "Run upstream's tests, plus force_check.py
# (token forcing) on the patched engine with STRATA_ADAPT_FETCH=1 and =2 and the helper cache on, alongside unset, in a short
# gap I'll OK." The rules, frozen into the gap's rules.txt before the gap opens: work/r23/pr-afetch-gap/pr_rules.py's
# docstring; the arm: configs/FC.json (pr_rules.py cfg: the v0.2.13 gate's ST.json on engine-pr-afetch). The machinery is the
# decode confirmation gap's (work/r23/confirm-0213/gap-confirm0213.sh, from the baseline gate's, reviewed 11-10): the
# kernel-error stop, the Qwen4 priority rule, port_gap4.sh begin / end, the lock sweep, the per-run time limits, the VmSwap
# watch, the foreign-GPU-user check, the engine environment checks, the pid file, the signal trap, the watchdog, --dry-run,
# --mock; its server starts replaced by force_check.py jobs (one engine start each, no server), plus upstream's GPU ctest
# entries and one exact7 set. MEASUREMENTS ONLY: 8080 stays the daily, nothing switches, nothing is built or served, no config
# of the served setup changes. Started by work/r23/pr-afetch-gap/pr-start.sh (a user unit) as a snapshot copy.
# Usage: gap-pr-afetch.sh [--dry-run | --mock]; any other argument: nothing runs (exit 2). One instance at a time
# (tmp/prafetch.driver.pid: a second one exits 9 before it touches anything).
#   0 BEFORE THE GAP (no GPU; 8080 untouched). It REFUSES (nothing changed) - exit 1 = busy (the starter retries), exit 6 =
#     a hard refusal (an alert), exit 8 = HELD by the priority rule (final, an alert) - unless:
#     - the research queue is not held by anyone else; THE PRIORITY RULE (Karl 11-09; afetch_rules.py priority): no open
#       Qwen4 Flash weights, or tmp/prafetch-priority-done has a dated reason line (Karl's word only); the post-Phase-5 chain
#       and the build unit build-pr-afetch are not running; no other gap, no held test lock, no model server but 8080's daily
#       (153ce47d3ef0), nothing on 8081; nvidia-smi answers within 20 s;
#     - the files are there; engine-pr-afetch = PR_SHA = its SHA256 file, its SOURCE names the branch at PR_HEAD, the tree at
#       PR_HEAD and clean; build-tests up to date with the tree (ninja -n: no work); the stored exact7 reference E7_REF has
#       its 7 outputs; port_gap4.sh knows the daily; no ninja in the tree; >= 10 GB free;
#     - pr_rules.py's selftest passes; the corpus checks out; FC.json made and checked (cfg); the GPU ctest list (ctestsplit);
#       the rules frozen into rules.txt - all BEFORE the gap opens;
#     - right before the gap: the busy checks again, the kernel-log watcher runs, no kernel-error marker, a kernel check.
#   1 port_gap4.sh begin (the research queue held after its running question, the test lock, 8080 down); the engines gone and
#     MemAvailable >= 40 GB (120 s at most; engines still there: the gap ends, exit 5 - named, never killed); PRE = the engine
#     processes running as the gap opened (never stopped by this gap); a kernel check; the watchdog; the priority rule
#   2 FORCE_CHECK (tools/force_check.py of the PR tree, on FC.json): gen (the forced continuations, unset), VF (the read-back:
#     STRATA_ADAPT_FETCH=2 + STRATA_ADAPT_FETCH_VERIFY=1 + STRATA_ADAPT_CHECKRES=1 on the first 10 items), U1 F1 F2 U2 (score
#     --path decode: unset, =1, =2, unset), FAULT (unset + STRATA_FORCE_FAULT=7:0.3: the harness must reject it). Every run:
#     the engine's environment checked as it starts (pr_rules.py envfc --kill), the start lines and the exercise (lines), the
#     fatal lines, no foreign GPU user before / during it, THE SWAP RULE (VmSwap of this gap's engines every GW_S s; > 0 =
#     swap_TAG FAIL), THE 12 GB FLOOR (MemAvailable every KL_S s; under it on 2 polls in a row: the run's programs and job
#     tree stopped, mem_TAG FAIL; no run starts under it), force_check's exit (rc_TAG), its time limit (timeout_TAG), a
#     kernel check; a FAIL leaves the run out. The six score runs start only when gen counts (pr_rules.py counts)
#   3 upstream's GPU ctest entries of build-tests (both GPUs, cut at a cap; the same watch and floor): pr_rules.py parity
#     (junit.xml, or ctest.log's status lines when the cap cut ctest before it wrote junit.xml)
#   4 exact7 at pin 2500 of FC (unset) against the v0.2.13 gate's stored stock v0.2.13 run (INFO), basalt_rules envcli --mode e7
#   EVERY RUN has a time limit (~2x its expected minutes): a force_check run 7, exact7 8, the GPU tests GPU_CAP; a step starts
#     only if its minimum fits before the deadline
#   5 kerr_check; the gapend line; the lock sweep, port_gap4.sh end (the daily back), a kernel check (failing, or kwatch's
#     marker during the end: kcheck_after FAIL, exit 3 after the decision); then (CPU, nice 19) pr_rules.py decide ->
#     decision.txt / .json / result-line.txt; result.txt, a NOTES.md line, a non-urgent ntfy note. NOTHING SWITCHES.
# The priority rule is checked again before each run: a find stops new runs, the decision is written on what ran and the gap
# ends cleanly (8080 back): exit 8 and an alert.
# TIME with 8080 down (the 11-09 / 11-10 gaps: an engine start ~15-20 s; the served decode ~150 tok/s; prompts ~3,500 tok/s):
# a force_check run = 14 prompts (110K prompt tokens) + 11.2K forced tokens ~2.5 min (VF: 10 items, ~2 min); open ~2, the
# seven force_check runs ~20, the GPU tests ~GPU_EXP, exact7 ~3.5, the end ~2 -> see the estimate line. Deadline PRG_MAX_MIN
# (default 50) minutes after the gap opens for any new run. WORST CASE: the deadline + the longest overrun of a run begun
# inside its minimum + the lock sweep and port_gap4.sh end ~8 + the open's wait ~2 (GAP_MAX_MIN = PRG_MAX_MIN + WORST_OVER).
# THE KERNEL-ERROR POLICY (Karl 11-09): any new Xid or kernel error (kwatch's tmp/r19/KERNEL_ERROR, polled every 2 s while a
# test engine runs: this gap's engines and test programs - and the running job's tree - are killed at once, and again at every
# poll while the marker exists; checked before every step; or a kernel check failing) stops the gap at once: the lock sweep,
# port_gap4.sh end (the daily back), a critical alert, the result "KERNEL ERROR during the gap - stopped at once, ...", exit 3.
# kwatch is NOT cleared. The first poll that sees the marker writes a "kstop" line into gates.txt before it kills anything.
# Exit 0 done, 1 busy (refused, nothing changed), 2 a bad argument, 3 a kernel error / kernel check failure, 4 port_gap4.sh end
# failed, 5 not run: engines still running after 8080 stopped, 6 hard refusal (alert), 7 stopped by a signal (alert), 8 the
# priority rule, 9 another instance runs.
# --dry-run: the pre-gap checks that read only (a refusal is printed and the plan goes on), the rules' selftest, the config,
# the GPU list and the frozen rules (under work/r23/pr-afetch-gap/scratch/), then the plan of every command, printed; no lock,
# no GPU query, no kernel check, no port_gap4, no engine.
# --mock: (work/r23/pr-afetch-gap/gap-mock-test.sh only) every tool a stub under work/r23/pr-afetch-gap/scratch/mock; the
# rules run for real on the stubs' outputs; never kills a real process, never queries the GPU (nvidia-smi is a stub), writes
# no NOTES.md / alert / ntfy. MOCK_* variables steer the stubs.
set -u -o pipefail
exec 8>&- 9>&-     # no inherited lock descriptor reaches a child (this script holds none itself)
WS=/home/USER/ai-speed-testing/strata-compare
case ${1:-} in ""|--dry-run|--mock) ;; *) echo "usage: gap-pr-afetch.sh [--dry-run | --mock] (got '${1:-}'): nothing run"; exit 2;; esac
PD=$WS/work/r23/pr-afetch-gap
DRY=0; [ "${1:-}" = --dry-run ] && DRY=1
MOCK=0; [ "${1:-}" = --mock ] && MOCK=1
M=$PD/scratch/mock
[ $MOCK = 1 ] && { [ -x $M/lib/exact7.sh ] || { echo "--mock needs work/r23/pr-afetch-gap/gap-mock-test.sh's stubs"; exit 2; }; }
# ---- one instance at a time: before anything touches the output folder; the pid file is not inside it
PIDF=$WS/tmp/prafetch.driver.pid; [ $MOCK = 1 ] && PIDF=$M/driver.pid
alive_driver() { [ -n "$1" ] && kill -0 "$1" 2> /dev/null && tr '\0' ' ' < /proc/$1/cmdline 2> /dev/null | grep -q 'gap-pr-afetch'; }
if [ $DRY = 0 ]; then
  for try in 1 2; do
    ( set -o noclobber; echo $$ > $PIDF ) 2> /dev/null && break
    op=$(cat $PIDF 2> /dev/null)
    if alive_driver "$op"; then echo "another gap-pr-afetch.sh (pid $op) is running: not started, nothing touched"; exit 9; fi
    [ $try = 1 ] && rm -f $PIDF || { echo "the pid file $PIDF could not be taken: not started, nothing touched"; exit 9; }
  done
  [ "$(cat $PIDF 2> /dev/null)" = "$$" ] || { echo "the pid file $PIDF is not this driver's: not started, nothing touched"; exit 9; }
  trap '[ "$(cat $PIDF 2> /dev/null)" = "$$" ] && rm -f $PIDF' EXIT
fi
export RB_CACHE=$WS/tmp/r23                       # (before env.sh: its tool caches and TMPDIR go there)
[ $DRY = 1 ] && export RB_CACHE=$PD/scratch/rb-cache
[ $MOCK = 1 ] && export RB_CACHE=$M/rb-cache
source $WS/bringup/lib/env.sh
unset GUARD_MEM_GIB GUARD_VRAM_MIB GUARD_SWAP_GROW_GIB GUARD_VRAM_MODE GUARD_FOLLOW_PORT LR_MAX SPEED_FILE PROF_SAMPLING EXE ENVX NSYS COLD REF PIN_CACHE
for v in $(compgen -e | grep '^STRATA_'); do [ "$v" = STRATA_MON_GPU ] || unset "$v"; done   # no stray switch reaches an engine
for v in $(compgen -e | grep '^PAID_SEARCH'); do unset "$v"; done
for v in $(compgen -e | grep '^SQ_'); do unset "$v"; done
export PROMPT_DIR=$WS/bringup/out/r20a/prompts EVICT_GLOB="$WS/models/ISTA-GSQ-RCO/IQ3_S/*.gguf"
P=$WS/.venv/bin/python; PY="$P -I -B"
PRR=$PD/pr_rules.py; CORPUS=$PD/corpus.jsonl
TREE=$WS/strata-pr-afetch; FCT=$TREE/tools/force_check.py; FCREAL=$FCT
AFR=$WS/work/r23/afetch-gap/afetch_rules.py; RU=$WS/work/r23/port0211_rules.py; FR=$WS/work/r23/basalt_fix_rules.py
GR=$WS/work/r23/gate-0213/gate0213_rules.py
KR=$WS/work/r22; LIB=$WS/bringup/lib; PROF=$WS/bringup/out/logs/prof
O=$WS/results/r23/pr-afetch/gap; LOGD=$WS/logs/r23/prafetch
[ $DRY = 1 ] && { O=$PD/scratch/gap-dry; LOGD=$PD/scratch/gap-dry-logs; }
BT=$TREE/build-tests; EPR=$WS/engine-pr-afetch
BASECFG=$WS/results/r23/port-0213/gate/configs/ST.json
LOCKPID=$WS/tmp/port-gap.lockpid; HOLD=/home/USER/ai/deep-research/tmp/bench2.hold
NOTE=$WS/configs/usability/bin/ntfy-note.py
STATE=$WS/work/qwen4-kit/hfwatch/state.json; PRIO_DONE=$WS/tmp/prafetch-priority-done
B_SHA=153ce47d3ef0          # the daily on 8080 (engine-r23afetch): never this gap's
PR_SHA=4e4bd70e6821; PR_HEAD=c6b3f3971f9f3a4c8b33249ccba3a8001ce15771   # engine-pr-afetch/strata and the branch head it was built from
E7_REF=g1311101804-s213     # the v0.2.13 gate's exact7 of stock v0.2.13 (ST.json), stored in bringup/out/logs/prof
GEN_ARGS="--kinds chat,long --per-kind 11 --offset 0 --new 800"
HOLDTAG="PR gap (ADAPT_FETCH beside helper)"
MAXM=${PRG_MAX_MIN:-50}
FC_MIN=4; FC_LIM=7; E7_MIN=5; E7_LIM=8; GPU_MIN=6; GPU_CAP=${PRG_GPU_CAP:-20}; RW_S=2
WORST_OVER=15
NVSMI_T=20; GPUCLEAR_N=12; GPUCLEAR_S=5; GW_S=5; KL_S=2; KGRACE_N=10; KGRACE_S=2; KTERM_S=10
MEMFLOOR_MB=12288   # the standing MemAvailable floor (12 GB): under it on 2 polls in a row (KL_S apart) a run's programs are stopped
ENGNAMES="strata strata-host"; LOCKF=$WS/tmp/gpu-test.lock
KERR=$WS/tmp/r19/KERNEL_ERROR   # kwatch's marker of a kernel error (never taken from the environment, never cleared here)
LP=pra$(date +%m%d%H%M)
NOSHA=""
if [ $MOCK = 1 ]; then   # every tool, folder and lock file under scratch/mock; the real trees, configs and stored runs are only read
  O=$M/out; LIB=$M/lib; KR=$M/kr; LOGD=$M/logs; PROF=$M/prof; FCT=$M/fc/force_check.py
  LOCKPID=$M/lockpid; HOLD=$M/hold; NOTE=$M/lib/ntfy-note.py; STATE=$M/state.json; PRIO_DONE=$M/prafetch-priority-done
  KERR=$M/kernel_error; LOCKF=$M/gpu-test.lock; BT=$M/tree/build-tests; EPR=$M/engines/engine-pr-afetch
  ENGNAMES=prmock-eng; NOSHA=--no-sha; RW_S=0.3; E7_REF=mockref; PR_SHA=${MOCK_PR_SHA:-$(sha256sum $M/engines/engine-pr-afetch/prmock-eng 2> /dev/null | cut -c1-12)}
  NVSMI_T=1; GPUCLEAR_N=2; GPUCLEAR_S=1; GW_S=0.3; KL_S=0.3; KGRACE_N=3; KGRACE_S=0.2; KTERM_S=1
  export PATH=$M/bin:$PATH        # (nvidia-smi and ctest are stubs there)
fi
EXE=$EPR/strata; [ $MOCK = 1 ] && EXE=$EPR/prmock-eng
CF=$O/configs; S=$O/summary.txt; G=$O/gates.txt; FG=$O/foreign; FCO=$O/fc; GO=$O/gpu
PREV=""
if [ $DRY = 0 ] && [ $MOCK = 0 ] && [ -n "$(find $FCO $GO $FG -mindepth 1 -print -quit 2> /dev/null; ls $O/t0.txt 2> /dev/null)" ]; then
  # (only what a gap writes counts: a refused attempt leaves configs/ and empty folders, which are rewritten)
  PREV=$O-prev-$(date +%m%d-%H%M%S); mv $O $PREV                                 # the rules judge only this attempt's files
fi
[ $DRY = 1 ] && rm -rf $O $LOGD
[ $MOCK = 1 ] && rm -rf $O
mkdir -p $O $CF $FG $FCO $GO $LOGD
[ $DRY = 0 ] && [ $MOCK = 0 ] && mkdir -p $WS/tmp/r23 $WS/logs
say() { echo "=== $(date '+%F %T') $*" | tee -a $S; }
gate() { echo "$1 $2 ${*:3} [pra $(date '+%m-%d %H:%M')]" >> $G; say "  gate $*"; }
gst() { grep "^$1 " $G 2> /dev/null | tail -1 | cut -d' ' -f2; }   # a gate's last status ("" = not written)
pr() { nice -n 19 $PY $PRR "$@" 8>&- 9>&- < /dev/null; }         # pr_rules.py (CPU only)
afr() { nice -n 19 $PY $AFR "$@" 8>&- 9>&- < /dev/null; }        # afetch_rules.py (its priority rule)
ru() { nice -n 19 $PY $RU "$@" 8>&- 9>&- < /dev/null; }          # port0211_rules.py (e7gate)
gr() { nice -n 19 $PY $GR "$@" 8>&- 9>&- < /dev/null; }          # gate0213_rules.py (e7outs)
br() { $PY $FR br "$@" 8>&- 9>&- < /dev/null; }                   # basalt_rules.py's subcommands (envcli)
mocked() { [ $DRY = 1 ] || [ $MOCK = 1 ]; }
alert() { mocked && { say "(dry run / mock: would alert: $1 - $2)"; return 0; }; notify-send -a "Strata gaps" -u critical "$1" "$2" 2> /dev/null || true; }
note() { mocked && { say "(dry run / mock: would send the ntfy note: $1 - $2)"; return 0; }; $NOTE "$1" "$2" >> $S 2>&1 8>&- 9>&- < /dev/null || say "(the ntfy note did not go out)"; }
notes_line() { mocked && { say "(dry run / mock: would add to NOTES.md: $1)"; return 0; }; printf -- '- %s PR GAP (ADAPT_FETCH beside the helper cache; Karl 11-11; work/r23/pr-afetch-gap/gap-pr-afetch.sh, results/r23/pr-afetch/gap/): %s\n' "$(date '+%m-%d %H:%M')" "$1" >> $WS/NOTES.md; }
KFAIL=0; PRIO=0; GAPOPEN=0; ENDING=0; T0=$(date +%s); DEADLINE=$(( T0 + MAXM * 60 )); WDG=""; KILLED=0; JP=""; EP=""
PRE=""; T0T=0; CLK=$(getconf CLK_TCK)   # T0T = the gap's open in clock ticks since boot (the processes' start ticks: the same clock)
kc() { $LIB/kcheck.sh "pra-$1" > /dev/null 8>&- 9>&- < /dev/null || { say "KERNEL CHECK FAILED after $1"; KFAIL=1; gate kfail FAIL "after $1"; return 1; }; }
left() { echo $(( DEADLINE - $(date +%s) )); }
kerr_check() {   # (Karl 11-09) a kernel error recorded by kwatch: no further step (end_gap then stops at once, the daily back)
  [ -e $KERR ] && [ $KFAIL = 0 ] && { KFAIL=1; say "a kernel error is recorded ($(head -c 160 $KERR 2> /dev/null | tr '\n' ' ')): no further step"; gate kfail FAIL "a kernel error is recorded (kwatch not cleared)"; }
  return 0
}
ok_to_go() { kerr_check; [ $KFAIL = 0 ] && [ $PRIO = 0 ] && [ $(left) -gt 0 ]; }
fits() { ok_to_go && [ $(left) -ge $(( $1 * 60 )) ]; }   # a step starts only if its minimum ends before the deadline
cap() { local c=$(( $1 * 60 )) l=$(( $(left) - 30 )); [ $l -lt $c ] && c=$l; [ $c -lt 60 ] && c=60; echo $c; }   # a run's cap, cut at the deadline
sha12() { sha256sum "$1" | cut -c1-12; }
jget() { nice -n 19 $P -I -B -c "import json, sys; print(json.load(open(sys.argv[1]))$2)" "$1"; }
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
ours() { case "$1" in $EPR/*|$BT/*) return 0;; esac; return 1; }   # this gap's binaries: the PR engine and the test programs
uptk() { awk -v c=$CLK '{printf "%d", $1 * c}' /proc/uptime; }
ptick() { local s; s=$(cat /proc/$1/stat 2> /dev/null) || { echo 0; return 0; }; s=${s##*) }; set -- $s; echo ${20}; }
our_exe_pids() { find /proc/[0-9]*/exe -maxdepth 0 \( -lname "$EPR/*" -o -lname "$BT/*" \) 2> /dev/null | cut -d/ -f3 | sort -un; }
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
kill_ours() {   # this gap's engines / test programs still running after a run: 20 s to exit, then TERM, 10 s, KILL; KILLED = how many
  local p i n=0
  KILLED=0
  [ $GAPOPEN = 1 ] && [ $ENDING = 0 ] || return 0
  for i in $(seq $KGRACE_N); do [ -z "$(ours_running)" ] && return 0; sleep $KGRACE_S; done
  for p in $(ours_running); do kill -TERM $p 2> /dev/null && n=$((n + 1)); done
  sleep $KTERM_S
  for p in $(ours_running); do kill -KILL $p 2> /dev/null; done
  KILLED=$n
  [ $n = 0 ] || say "  stopped $n program(s) of this gap left after its run"
}
lock_sweep() {   # before port_gap4 end and in on_signal: nothing of this gap may still run or hold the test lock (strata-ensure
  # refuses while anyone holds it): this gap's programs are killed (never one under the 8080 listener or from before the gap),
  # a job naming this gap's folder stopped, anything else is named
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
    case $cmd in *$LP-*|*$O/*) kill -TERM $p 2> /dev/null; bad="$bad $p(this gap's leftover, stopped)";;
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
  # MiB (or an unknown amount) that is not one of this gap's own programs (ours_new); nvidia-smi not answering within NVSMI_T s
  # = "not clear". (--mock: nvidia-smi is the stub)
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
  mkdir $O/kerr.seen.d 2> /dev/null && echo "kstop INFO a kernel-error marker seen during ${1:-a step} [pra $(date '+%m-%d %H:%M:%S')]" >> $G
  [ $ENDING = 0 ] || return 0   # (never during port_gap4.sh end: the daily starting there is not this gap's)
  for p in $(our_exe_pids); do ex=$(readlink /proc/$p/exe 2> /dev/null) || continue; ours_new $p "$ex" && kill -KILL $p 2> /dev/null; done
  kill_tree "$JP"
  return 0
}
vmswap() {   # vmswap PID: its VmSwap in kB ("" when unreadable); (--mock: scratch/mock/vmswap.kB while that file exists)
  if [ $MOCK = 1 ] && [ -s $M/vmswap.kB ]; then cat $M/vmswap.kB; return 0; fi
  awk '/^VmSwap:/ {print $2}' /proc/$1/status 2> /dev/null
}
swapchk() {   # swapchk OUT: (the standing swap rule: an engine with VmSwap > 0 fails its run) every program of this gap running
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
memchk() {   # memchk TAG LOWCOUNT: (the 12 GB floor, review 11-11) MemAvailable under MEMFLOOR_MB on 2 polls in a row while the run is
  # on -> $FG/TAG.mem (wstop writes mem_TAG FAIL: the run is left out), this gap's new programs killed by PID and the job's
  # tree (kill_tree $JP: force_check starts its engine in a session of its own, which a process-group kill would miss);
  # again at every poll while it stays low. Echoes the new LOWCOUNT
  local a p ex
  a=$(memav_mb)
  if [[ $a =~ ^[0-9]+$ ]] && [ $a -lt $MEMFLOOR_MB ]; then
    if [ $(( $2 + 1 )) -ge 2 ]; then
      [ -s $FG/$1.mem ] || echo "$(date +%T) MemAvailable $a MB < $MEMFLOOR_MB MB on 2 polls in a row: the run's programs were stopped" > $FG/$1.mem
      for p in $(our_exe_pids); do ex=$(readlink /proc/$p/exe 2> /dev/null) || continue; ours_new $p "$ex" && kill -KILL $p 2> /dev/null; done
      kill_tree "$JP"
    fi
    echo $(( $2 + 1 ))
  else
    echo 0
  fi
}
kloop() { local tg=$(basename ${1%.watching}) lo=0; while [ -e $1 ] && kill -0 $$ 2> /dev/null; do kerr_poll $tg; lo=$(memchk $tg $lo); sleep $KL_S; done; }   # (the kernel poll and the memory floor, apart from nvidia-smi)
mem_start() {   # mem_start TAG: no run starts under the floor (mem_TAG FAIL "not started")
  local a; a=$(memav_mb)
  [[ $a =~ ^[0-9]+$ ]] && [ $a -lt $MEMFLOOR_MB ] || return 0
  gate mem_$1 FAIL "not started: MemAvailable $a MB < $MEMFLOOR_MB MB"; return 1
}
gpu_clear() {   # gpu_clear NAME: no foreign GPU user and no leftover program of this gap before the start (up to 60 s)
  local i f
  for i in $(seq $GPUCLEAR_N); do
    f=$(foreign; o_=$(ours_running | tr '\n' ' '); [ -n "$o_" ] && echo "this gap's own program(s) still running: $o_")
    [ -z "$f" ] && return 0; sleep $GPUCLEAR_S
  done
  gate foreign_$1 FAIL "not started: $(echo "$f" | head -1) still after $(( GPUCLEAR_N * GPUCLEAR_S )) s"
  return 1
}
WGP=""; KGP=""
lim_s() { if [ $MOCK = 1 ] && [ -n "${MOCK_LIMIT_S:-}" ]; then echo $MOCK_LIMIT_S; else echo $(( $1 * 60 )); fi; }   # a limit in s
runwatch() {   # runwatch JOB SECONDS TAG: past SECONDS the job's whole tree is stopped by PID (kill_tree) and $FG/TAG.timeout marks
  # it; wstop then writes timeout_TAG FAIL (the run is left out) and the driver goes on with the next step or the end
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
wstart() { rm -f $FG/$1.foreign $FG/$1.swap $FG/$1.timeout $FG/$1.mem; touch $FG/$1.watching; gwatch $FG/$1.watching $FG/$1.foreign 8>&- 9>&- < /dev/null & WGP=$!
  kloop $FG/$1.watching 8>&- 9>&- < /dev/null & KGP=$!; }
wreap() { local i; [ -n "${1:-}" ] || return 0; for i in $(seq 40); do kill -0 $1 2> /dev/null || { wait $1 2> /dev/null; return 0; }; sleep 1; done; kill $1 2> /dev/null; }   # (never blocks on a stuck nvidia-smi)
wstop() {    # one foreign GPU user seen during the step = foreign_NAME FAIL; one of this gap's programs with VmSwap > 0 =
  # swap_NAME FAIL (the standing swap rule); past its limit = timeout_NAME FAIL; under the 12 GB floor = mem_NAME FAIL -
  # either way the run is left out (named)
  rm -f $FG/$1.watching; wreap "$WGP"; wreap "$KGP"; WGP=""; KGP=""
  [ -s $FG/$1.mem ] && gate mem_$1 FAIL "$(head -1 $FG/$1.mem | cut -c1-200) - left out"""
  [ -s $FG/$1.foreign ] && gate foreign_$1 FAIL "seen during $1 ($(wc -l < $FG/$1.foreign) sample(s)): $(head -1 $FG/$1.foreign | cut -c1-160) - left out"
  [ -s $FG/$1.timeout ] && gate timeout_$1 FAIL "$(head -1 $FG/$1.timeout | cut -c1-200) - left out"
  [ -s $FG/$1.swap ] && gate swap_$1 FAIL "VmSwap > 0 during $1: peak $(grep -o 'VmSwap [0-9]*' $FG/$1.swap | awk '$2 > m {m = $2} END {print m + 0}') kB ($(wc -l < $FG/$1.swap) sample(s); $(head -1 $FG/$1.swap | cut -c1-120)) - left out (an engine with VmSwap > 0 fails its run)"
  return 0
}

# ---------------------------------------------------------------- the priority rule (Karl 11-09), its override
PRIOWHY=""
prio_note() { case $1 in *"PRIORITY OVERRIDDEN"*)
  [ -n "$(gst priority_override)" ] || { gate priority_override INFO "$(echo "$1" | tail -1 | cut -c1-300)"; say "  THE PRIORITY HOLD IS OVERRIDDEN (tmp/prafetch-priority-done): the gap goes on"; };; esac; }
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
       say "(the priority check before $1 could not read the watch state - going on; it reads it again before the next run)"
       return 0;;
  esac
}

# ---------------------------------------------------------------- one force_check job (its own engine start)
fcrun() {   # fcrun TAG gen|score SETFILE [K=V ...]: tools/force_check.py on FC.json (no server; the engine's stdin protocol); the
  # engine's environment checked as it starts (pr_rules.py envfc --kill: env_TAG); the GPU, kernel and VmSwap watch; its
  # limit; its exit (rc_TAG); the start lines and the exercise in its engine log (line_TAG); a kernel check. 1 = not started
  local t=$1 mode=$2 set_=$3 out kv rcv sets="" envs=""; shift 3
  fits $FC_MIN || { say "skipped $t (under $FC_MIN min to the deadline, a kernel check or the priority rule)"; gate skip_$t INFO "the deadline: $(( $(left) / 60 )) min left, $FC_MIN needed"; return 1; }
  prio "force_check $t" || return 1
  gpu_clear $t || { say "$t NOT started (a foreign GPU user, or nvidia-smi not answering)"; return 1; }
  mem_start $t || { say "$t NOT started (MemAvailable under the 12 GB floor)"; return 1; }
  for kv in "$@"; do envs="$envs --env $kv"; sets="$sets --set $kv"; done
  if [ $mode = gen ]; then out=$FCO/SET.json; else out=$FCO/$t.tsv; fi
  say "force_check $t: $mode${*:+ with $*} (FC.json, engine $PR_SHA)"
  if [ $mode = gen ]; then
    ( $PY $FCT gen $CF/FC.json $out --corpus $CORPUS $GEN_ARGS > $FCO/$t.out 2>&1; echo "rc $?" >> $FCO/$t.out ) 8>&- 9>&- < /dev/null &
  else
    ( $PY $FCT score $CF/FC.json $set_ $out --path decode $envs > $FCO/$t.out 2>&1; echo "rc $?" >> $FCO/$t.out ) 8>&- 9>&- < /dev/null &
  fi
  JP=$!
  wstart $t
  rwstart $JP $FC_LIM $t
  # (the check in the background, the job's wait in the foreground: a signal reaches the trap at once, not after the run)
  ( pr envfc $CF/FC.json --job $JP --mode $mode --out $out $sets --sha $PR_SHA --kill --gate env_$t --gates $G 2>&1 | tail -2 | tee -a $S ) 8>&- 9>&- < /dev/null &
  EP=$!
  wait $JP; JP=""
  wait $EP; EP=""
  rwstop
  kerr_check
  wstop $t
  kill_ours
  rcv=$(grep -o '^rc [0-9]*$' $FCO/$t.out 2> /dev/null | tail -1 | cut -d' ' -f2)
  if [ "$rcv" = 0 ]; then gate rc_$t PASS "force_check exit 0: $(grep -v '^rc ' $FCO/$t.out | tail -1 | cut -c1-160)"
  else gate rc_$t FAIL "force_check $([ -n "$rcv" ] && echo "exit $rcv: $(grep -v '^rc ' $FCO/$t.out | tail -1 | cut -c1-160)" || echo 'wrote no rc line (the run was stopped)') - left out"; fi
  pr lines $out.engine.log --arm $t --gate line_$t --gates $G | tee -a $S
  kc $t
  return 0
}
gpu_tests() {   # upstream's GPU ctest entries of build-tests (their args, env, timeout and skip code apply), both GPUs, cut at a cap
  local t rc re
  fits $GPU_MIN || { say "the GPU tests do not fit ($(( $(left) / 60 )) min left, $GPU_MIN needed)"; gate skip_gpu INFO "the deadline"; return 0; }
  prio "the GPU tests" || return 0
  gpu_clear gpu || { say "the GPU tests NOT started (a foreign GPU user)"; return 0; }
  mem_start gpu || { say "the GPU tests NOT started (MemAvailable under the 12 GB floor)"; return 0; }
  t=$(cap $GPU_CAP); [ $MOCK = 1 ] && [ -n "${MOCK_GPU_CAP_S:-}" ] && t=$MOCK_GPU_CAP_S
  re=$(paste -sd'|' $GO/names.txt)
  say "3 upstream's GPU ctest entries: $(wc -l < $GO/names.txt) of build-tests (both GPUs, cut at ${t} s)"
  ( env CUDA_VISIBLE_DEVICES=$GPUS timeout --kill-after=30 $t ctest --test-dir $BT -R "^($re)\$" --timeout 600 --no-tests=error --output-junit $GO/junit.xml \
      8>&- 9>&- < /dev/null > $GO/ctest.log 2>&1 ) & JP=$!
  wstart gpu
  wait $JP; rc=$?; JP=""
  kerr_check
  wstop gpu
  kill_ours
  say "  ctest gpu rc $rc: $(grep -E 'tests passed|tests failed' $GO/ctest.log | tail -1)"
  pr parity $GO --names $GO/names.txt --label gpu --gate gpu_tests --gates $G | tee -a $S
  kc gpu
}
e7pr() {   # exact7 at pin 2500 of FC (unset) against E7_REF (INFO); every item's engine checked as it starts (envcli --mode e7 --kill)
  local L=$LP-pr jp e7o e7orc
  fits $E7_MIN || { say "skipped exact7 (under $E7_MIN min to the deadline, a kernel check or the priority rule)"; gate skip_e7pr INFO "the deadline"; return 0; }
  prio "exact7" || return 0
  gpu_clear e7pr || { say "exact7 NOT started (a foreign GPU user)"; return 0; }
  mem_start e7pr || { say "exact7 NOT started (MemAvailable under the 12 GB floor)"; return 0; }
  say "4 exact7 $L (FC.json, STRATA_ADAPT_FETCH unset, pin 2500) against the stored stock v0.2.13 run $E7_REF (INFO)"
  ( PIN_CACHE=2500 REF=$E7_REF $LIB/exact7.sh $L $CF/FC.json 2>&1 | tail -9 | tee -a $S ) 8>&- 9>&- < /dev/null &
  jp=$!; JP=$jp
  wstart e7pr
  rwstart $jp $E7_LIM e7pr
  ( br envcli $EXE $CF/FC.json --job $jp --mode e7 --kill --gate env_pr_e7 --gates $G 2>&1 | tail -2 | tee -a $S ) 8>&- 9>&- < /dev/null &
  EP=$!
  wait $jp; JP=""
  wait $EP; EP=""
  rwstop
  kerr_check
  wstop e7pr
  kill_ours
  kc e7pr || return 0
  e7o=$(gr e7outs $PROF $L --gate rc_e7pr --gates $G); e7orc=$?; say "  $e7o"; [ $e7orc = 0 ] || return 0
  ru e7gate $S $L --gate e7_pr --gates $G | tee -a $S
}

# ---------------------------------------------------------------- refusals, the signal trap, the end
DRYREF=0
refuse() {   # refuse busy|hard WHY - before the gap, nothing changed. busy: exit 1 (the starter retries); hard: an alert, exit 6
  if [ $DRY = 1 ]; then DRYREF=$((DRYREF + 1)); say "DRY RUN: the real run would REFUSE ($1) here: $2"; return 1; fi
  echo "not started ($1): $2 - nothing changed" > $O/result.txt
  say "NOT STARTED ($1): $2 - nothing changed"
  if [ "$1" = hard ]; then
    notes_line "not started: $2 - nothing changed"
    alert "PR gap not started" "$(echo "$2" | cut -c1-120); nothing changed"; exit 6
  fi
  exit 1
}
hold() {   # the priority rule before the gap: final (exit 8), an alert, nothing changed
  if [ $DRY = 1 ]; then DRYREF=$((DRYREF + 1)); say "DRY RUN: the real run would be HELD by the priority rule here: $1"; return 1; fi
  echo "HELD by the priority rule (Karl 11-09), before the gap: $1 - nothing changed; the day-one work goes first (override: tmp/prafetch-priority-done with a dated reason line, only on Karl's word)" > $O/result.txt
  say "HELD (priority rule): $1 - nothing changed"
  notes_line "HELD by the priority rule before the gap: $1 - nothing changed; day-one work first"
  alert "PR gap held" "open Qwen4 Flash weights were found: the day-one work goes first; the gap did not start"
  exit 8
}
on_signal() {   # stopped from outside: result.txt, the NOTES line and the alert FIRST (a 90-s systemd stop timeout must not lose
  # them), then this gap's leftovers (never during port_gap4.sh end; never an engine from before the gap)
  trap - TERM INT HUP
  say "SIGNAL: the driver was stopped"
  wdg_stop
  kill_tree "$JP"; kill_tree "$EP"
  local st
  if [ $ENDING = 1 ]; then
    st="the driver was stopped while port_gap4.sh end was running: do NOT run end a second time blindly - check first whether 8080 serves the daily, whether tmp/port-gap.lockpid and the research-queue hold are gone"
  elif [ $GAPOPEN = 1 ]; then
    st="the gap may still be open (tmp/port-gap.lockpid): close it with work/r22/port_gap4.sh end"
  elif grep -q '^gapend ' $G 2> /dev/null; then   # (stopped during the CPU checks after port_gap4.sh end)
    st="the gap had already closed (port_gap4.sh end had run; the stop came during the CPU checks after it - rerun pr_rules.py decide)"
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
  alert "PR gap interrupted" "the driver was stopped; $( [ $ENDING = 1 ] && echo 'during the end: check 8080 before anything else' || { [ $GAPOPEN = 1 ] && echo 'the gap may still be open' || { grep -q '^gapend ' $G 2> /dev/null && echo 'the gap had already closed' || echo 'the gap was not open'; }; }); $l80"
  if [ $GAPOPEN = 1 ] && [ $ENDING = 0 ] && [ $T0T -gt 0 ]; then kill_ours; lock_sweep; fi
  exit 7
}
finish() { wdg_stop; echo "$1" > $O/result.txt; say "RESULT: $1"; notes_line "$1"; exit $2; }
answers8080() {   # 8080 listens AND its /health answers within 5 s and says "loaded": true; --mock: MOCK_8080_DOWN=1 = it does not
  if [ $MOCK = 1 ]; then [ "${MOCK_8080_DOWN:-0}" = 0 ]; return; fi
  ss -H -ltn "( sport = :8080 )" 2> /dev/null | grep -q . && curl -s -m 5 http://127.0.0.1:8080/health 8>&- 9>&- < /dev/null 2> /dev/null | grep -q '"loaded": *true'
}
wait_kwatch() {   # after a kernel error: kwatch writes its marker first and kills engines and server wrappers after; wait until it
  # has exited (its one stop done), at most 25 s, before probing 8080
  [ $MOCK = 1 ] && return 0
  local i kp; kp=$(cat $WS/tmp/r19/kwatch.pid 2> /dev/null)
  for i in $(seq 1 25); do { [ -n "$kp" ] && kill -0 "$kp" 2> /dev/null; } || return 0; sleep 1; done
}
d8080() { [ -e $KERR ] && wait_kwatch; answers8080 && echo "the daily back on 8080 (it answers now)" || echo "8080 may be down (kwatch stops every engine on a kernel error): check 8080"; }
after_gap() {   # CPU only, nice 19, after the end: the decision (force_check.py's own check, on the PR tree's file)
  [ $MOCK = 1 ] && [ -n "${MOCK_AFTER_SLEEP:-}" ] && { say "(mock) after_gap sleeps $MOCK_AFTER_SLEEP s"; sleep $MOCK_AFTER_SLEEP; }
  pr decide $O --quiet --fc $FCREAL > $O/decide.out 2>&1 || say "pr_rules.py decide failed - rerun it by hand ($PY $PRR decide $O): $(tail -1 $O/decide.out)"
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
      alert "PR gap stopped: kernel error" "a kernel error during the PR gap; it stopped at once; $(d8080); kwatch not cleared"
    else   # (ENDING stays 1: end has run and failed; no second end, no cleanup)
      alert "PR gap: kernel error, 8080 not back" "a kernel error during the PR gap and port_gap4 end failed: 8080 and the research queue need a look"
    fi
    after_gap
    finish "KERNEL ERROR during the gap - stopped at once, $([ $GAPOPEN = 0 ] && d8080 || echo '8080 NOT back (port_gap4.sh end failed)'); kwatch not cleared; partial results in decision.txt: $(cat $O/result-line.txt 2> /dev/null)" 3
  fi
  lock_sweep
  say "port_gap4.sh end: the daily back on 8080 - nothing switched"
  ENDING=1
  if ! $KR/port_gap4.sh end 8>&- 9>&- < /dev/null 2>&1 | tee -a $S; then
    say "port_gap4.sh end FAILED: 8080 and the research queue need a look"
    alert "PR gap: 8080 not back" "port_gap4 end failed after the PR gap; 8080 and the research queue need a look"
    after_gap
    finish "port_gap4.sh end FAILED - 8080 and the research queue need a look; the results are in decision.txt: $(cat $O/result-line.txt 2> /dev/null)" 4
  fi
  ENDING=0; GAPOPEN=0
}

# ================================================================ 0 before the gap (no GPU; 8080 untouched)
: > $G
[ -n "$PREV" ] && say "an earlier attempt's outputs moved to $PREV"
say "PR GAP (work/r23/pr-afetch-gap/gap-pr-afetch.sh, Karl 11-11): upstream main + the PR's patch (engine-pr-afetch $PR_SHA) with the helper cache on - force_check.py gen, VF, U1 F1 F2 U2, FAULT; upstream's GPU ctest entries; exact7 unset vs stock v0.2.13 (INFO) - measurements only, nothing switches$([ $DRY = 1 ] && echo ' [DRY RUN]')$([ $MOCK = 1 ] && echo ' [MOCK RUN: every tool a stub under scratch/mock]')"
case $PR_SHA$PR_HEAD in *__*) [ $MOCK = 1 ] || refuse hard "PR_SHA / PR_HEAD are not filled in (the review writes them)";; esac
# -- the order of the queue and the priority rule first (cheap; a hold is final)
hold_foreign() { [ -e $HOLD ] && ! grep -qF "$HOLDTAG" $HOLD 2> /dev/null; }   # the research queue held by someone else
hold_foreign && refuse busy "the research queue is held by someone else (bench2.hold: $(head -c 120 $HOLD 2> /dev/null | tr '\n' ' '))"
PR=$(afr priority --state $STATE --override $PRIO_DONE); PRC=$?; say "  $PR"
case $PRC in 0) prio_note "$PR";; 10) hold "$(echo "$PR" | cut -c1-300)";; *) refuse busy "the priority rule cannot be checked: $PR";; esac
if [ $MOCK = 0 ] && [ $DRY = 0 ]; then
  systemctl --user is-active -q post-p5-chain 2> /dev/null && refuse busy "the post-Phase-5 chain is still running"
  systemctl --user is-active -q build-pr-afetch 2> /dev/null && refuse busy "the build unit build-pr-afetch is still running"
  preflight   # (the cheap busy checks before the long pre-gap work; again right before the gap opens)
fi
# -- the engine, the tree, the files
if [ $MOCK = 0 ]; then
  for f in $PRR $CORPUS $FCT $AFR $RU $FR $GR $WS/work/r23/basalt_rules.py $KR/g17_rules.py $KR/port_gap4.sh $LIB/exact7.sh $LIB/run.sh \
           $LIB/kcheck.sh $LIB/guard.py $LIB/p0_table.py $NOTE $BASECFG $BT/CTestTestfile.cmake; do
    [ -f $f ] || refuse hard "missing: $f"
  done
  for k in x-math s-math x-code s-code x-p2000 x-32k x-112k; do grep -q '^output *:' $PROF/$E7_REF-$k.out 2> /dev/null || refuse hard "the stored exact7 reference $E7_REF-$k has no output"; done
  HNOW=$(git -C $TREE rev-parse HEAD 2> /dev/null)
  [ "$HNOW" = "$PR_HEAD" ] || refuse hard "strata-pr-afetch is at ${HNOW:0:12}, not the reviewed head ${PR_HEAD:0:12}"
  [ "$(git -C $TREE rev-parse --abbrev-ref HEAD 2> /dev/null)" = adapt-fetch-beside-helper ] || refuse hard "strata-pr-afetch is not on adapt-fetch-beside-helper"
  [ -z "$(GIT_OPTIONAL_LOCKS=0 git -C $TREE status --porcelain --untracked-files=no 2> /dev/null)" ] || refuse hard "strata-pr-afetch is dirty"
  if [ ! -x $EPR/strata ] || [ "$(sha12 $EPR/strata)" != $PR_SHA ] || [ "$(cut -c1-12 $EPR/SHA256 2> /dev/null)" != $PR_SHA ] \
     || ! grep -q "(branch adapt-fetch-beside-helper $PR_HEAD)" $EPR/SOURCE 2> /dev/null; then
    refuse hard "engine-pr-afetch is not the recorded build of adapt-fetch-beside-helper ${PR_HEAD:0:12} ($PR_SHA, its SHA256 file, its SOURCE)"
  fi
  NJ=$(nice -n 19 ninja -C $BT -n 2>&1 | tail -1)
  [ "$NJ" = "ninja: no work to do." ] || refuse hard "build-tests is not up to date with the tree (ninja -n: $(echo "$NJ" | cut -c1-120))"
  grep -qE "^SERVED_KNOWN=\"[^\"]*$B_SHA" $KR/port_gap4.sh || refuse hard "work/r22/port_gap4.sh does not know the daily's engine $B_SHA"
  for p in $(pgrep -x ninja); do case $(readlink /proc/$p/cwd 2> /dev/null) in $TREE|$TREE/*) refuse busy "a ninja build runs in $(readlink /proc/$p/cwd) (pid $p)";; esac; done
  free=$(df --output=avail -B1G $WS/results | tail -1 | tr -d ' ')
  [ "${free:-0}" -ge 10 ] || refuse hard "only ${free} GB free on results/"
  say "  files, the engine ($PR_SHA at ${PR_HEAD:0:12}), the tree, build-tests, the stored exact7 reference and port_gap4.sh checked"
fi
# -- the rules: selftest (stored and synthetic data, under scratch/)
ST_=$PD/scratch/selftest-gap; [ $DRY = 1 ] && ST_=$PD/scratch/selftest-dry; [ $MOCK = 1 ] && ST_=$PD/scratch/selftest-mock
if [ $MOCK = 0 ] || [ "${MOCK_SELFTEST:-0}" = 1 ]; then
  pr selftest $ST_ > $O/selftest-rules.out 2>&1 || refuse hard "pr_rules.py selftest failed ($(tail -1 $O/selftest-rules.out | cut -c1-160))"
  say "  $(tail -1 $O/selftest-rules.out)"
fi
# -- the config, the GPU list, the frozen rules
[ "$(pr genargs)" = "$GEN_ARGS" ] || refuse hard "the driver's GEN_ARGS ($GEN_ARGS) are not pr_rules.py's ($(pr genargs))"
MC=$(pr cfg $CF --exe $EXE --log-dir $LOGD $NOSHA --gate cfg --gates $G 2>&1 | tail -1); say "  $(echo "$MC" | cut -c1-400)"
[ "$(gst cfg)" = PASS ] || refuse hard "the arm's config does not check out: $(echo "$MC" | cut -c1-200)"
GPUS=$(jget $CF/FC.json "['env']['CUDA_VISIBLE_DEVICES']" 2> /dev/null)
[ -n "$GPUS" ] || refuse hard "no CUDA_VISIBLE_DEVICES in FC.json"
CL=$(pr ctestsplit $BT --out-cpu $GO/cpu-names.txt --out-gpu $GO/names.txt --json-out $GO/entries.json --gate ctestsplit --gates $G 2>&1 | tail -1); say "  $(echo "$CL" | cut -c1-300)"
[ "$(gst ctestsplit)" = PASS ] && [ -s $GO/names.txt ] || refuse hard "the GPU test list could not be made: $(echo "$CL" | cut -c1-200)"
pr rules $O/rules.txt | sed 's/^/  /' | tee -a $S
NG=$(wc -l < $GO/names.txt)
say "  estimate: ~$(( 2 + 20 + (NG + 9) / 10 + 4 + 2 )) min with 8080 down (open 2, the seven force_check runs ~20 at ~3 min a run (VF ~2), the $NG GPU ctest entries ~$(( (NG + 9) / 10 )) (cap $GPU_CAP), exact7 ~4, the end 2); deadline $MAXM min for new runs after the gap opens; 8080 down ~$((MAXM + WORST_OVER)) min at most"
if [ $DRY = 1 ]; then
  say "DRY RUN: would check that no other gap / test lock / model server but the daily ($B_SHA) / 8081 listener is there, that the kernel-log watcher runs, and a kernel check"
  say "DRY RUN: the gap would now run:"
  say "  GAP_MAX_MIN=$((MAXM + WORST_OVER)) $KR/port_gap4.sh begin \"$HOLDTAG: ...\"; the watchdog (open at deadline + 20 min: one critical alert); the priority rule; deadline $MAXM min after it opens"
  say "  2 gen: $PY $FCT gen $CF/FC.json $FCO/SET.json --corpus $CORPUS $GEN_ARGS (+ pr_rules.py envfc --mode gen --kill; setcheck; subset -> SET-VF.json) (limit $FC_LIM min)"
  for t in VF U1 F1 F2 U2 FAULT; do
    case $t in VF) e="STRATA_ADAPT_FETCH=2 STRATA_ADAPT_FETCH_VERIFY=1 STRATA_ADAPT_CHECKRES=1"; s=SET-VF.json;; U1|U2) e=""; s=SET.json;; F1) e="STRATA_ADAPT_FETCH=1"; s=SET.json;; F2) e="STRATA_ADAPT_FETCH=2"; s=SET.json;; FAULT) e="STRATA_FORCE_FAULT=7:0.3"; s=SET.json;; esac
    say "  2 $t: $PY $FCT score $CF/FC.json $FCO/$s $FCO/$t.tsv --path decode$(for kv in $e; do printf ' --env %s' $kv; done) (+ envfc --mode score --kill; lines --arm $t$([ $t = VF ] && echo '; verify'); kcheck) (limit $FC_LIM min)"
  done
  say "  3 env CUDA_VISIBLE_DEVICES=<FC's two GPUs> ctest --test-dir $BT -R '^(<$NG GPU names>)\$' --timeout 600 --output-junit $GO/junit.xml (cut at <= $GPU_CAP min); pr_rules.py parity"
  say "  4 PIN_CACHE=2500 REF=$E7_REF $LIB/exact7.sh $LP-pr $CF/FC.json (+ br envcli --mode e7 --kill); e7outs; e7gate"
  say "  5 the lock sweep; $KR/port_gap4.sh end; kcheck; then (CPU) $PY $PRR decide $O --fc $FCREAL; result.txt, NOTES.md, ntfy"
  say "DRY RUN done: $DRYREF refusal(s) would stop the real run now"
  exit 0
fi
# -- right before the gap: the busy checks again, the kernel
preflight
if [ $MOCK = 0 ]; then
  [ -f $WS/tmp/r19/kwatch.pid ] && kill -0 "$(cat $WS/tmp/r19/kwatch.pid)" 2> /dev/null || refuse hard "the kernel-log watcher is not running"
  [ -e $KERR ] && refuse hard "a kernel-error marker is present (tmp/r19/KERNEL_ERROR): Karl clears kwatch"
  $LIB/kcheck.sh pra-pre > /dev/null 8>&- 9>&- < /dev/null || refuse hard "a kernel check fails before the gap"
else
  [ -e $KERR ] && refuse hard "a kernel-error marker is present (mock)"
fi
hold_foreign && refuse busy "the research queue is held by someone else (bench2.hold: $(head -c 120 $HOLD 2> /dev/null | tr '\n' ' '))"
PR=$(afr priority --state $STATE --override $PRIO_DONE); PRC=$?
case $PRC in 0) prio_note "$PR";; 10) hold "$(echo "$PR" | cut -c1-300)";; *) refuse busy "the priority rule cannot be checked: $PR";; esac
trap on_signal TERM INT HUP

# ================================================================ 1 the gap
GAP_MAX_MIN=$((MAXM + WORST_OVER)) $KR/port_gap4.sh begin "$HOLDTAG: force_check, GPU tests and exact7 on the PR build (Karl 11-11; measurements only, nothing switches)" 8>&- 9>&- < /dev/null 2>&1 | tee -a $S
[ -s $LOCKPID ] && kill -0 "$(cat $LOCKPID)" 2> /dev/null || { grep -qF "$HOLDTAG" $HOLD 2> /dev/null && rm -f $HOLD; refuse busy "the gap did not open (our hold removed)"; }
GAPOPEN=1; T0=$(date +%s); T0T=$(uptk); DEADLINE=$(( T0 + MAXM * 60 ))
PRE=$( { for x in $ENGNAMES; do pgrep -x $x; done; } | sort -un | tr '\n' ' ')   # (never this gap's to stop)
echo "$T0 $(date -Is)" > $O/t0.txt
[ -n "$PRE" ] && say "engine processes running as the gap opened (8080's, stopping; never stopped by this gap): $(pre_alive)"
if [ $MOCK = 0 ]; then   # the watchdog: still open 20 min past the deadline -> one critical alert (a hang the deadline cannot cut)
  ( exec 8>&- 9>&- < /dev/null > /dev/null 2>&1; sleep $(( MAXM * 60 + 1200 )); kill -0 $$ 2> /dev/null && [ -s $LOCKPID ] && kill -0 "$(cat $LOCKPID)" 2> /dev/null \
      && notify-send -a Strata -u critical "PR gap overrun" "the PR gap is still open 20 min past its deadline: 8080 may be down" ) &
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
prio "the first run (the gap had waited in port_gap4.sh begin)"

# ---- 2 force_check: gen, the read-back, U1 F1 F2 U2, the planted fault
if [ $KFAIL = 0 ] && [ $PRIO = 0 ]; then
  say "2 force_check.py on FC.json: gen, VF (the read-back), U1 F1 F2 U2 (score --path decode), FAULT (the harness check)"
  fcrun gen gen - || true
  if [ -s $FCO/SET.json ] && [ "$(gst rc_gen)" = PASS ]; then
    pr setcheck $FCO/SET.json --gate set_gen --gates $G | tee -a $S
    pr subset $FCO/SET.json $FCO/SET-VF.json | tee -a $S
  fi
  GC=$(pr counts $G gen); GCRC=$?; say "  $GC"   # (review 11-11: the six score runs only when gen counts - every gate of it clean)
  if [ $GCRC = 0 ] && [ -s $FCO/SET-VF.json ]; then
    { [ $KFAIL = 1 ] || [ $PRIO = 1 ]; } || { fcrun VF score $FCO/SET-VF.json STRATA_ADAPT_FETCH=2 STRATA_ADAPT_FETCH_VERIFY=1 STRATA_ADAPT_CHECKRES=1 \
      && pr verify $FCO/VF.tsv.engine.log --meta $FCO/VF.tsv.meta.json --json $FCO/verify-VF.json --gate readback_VF --gates $G | tee -a $S; }
    for t in U1 F1 F2 U2 FAULT; do
      { [ $KFAIL = 1 ] || [ $PRIO = 1 ]; } && break
      case $t in U1|U2) fcrun $t score $FCO/SET.json || true;; F1) fcrun F1 score $FCO/SET.json STRATA_ADAPT_FETCH=1 || true;;
        F2) fcrun F2 score $FCO/SET.json STRATA_ADAPT_FETCH=2 || true;; FAULT) fcrun FAULT score $FCO/SET.json STRATA_FORCE_FAULT=7:0.3 || true;; esac
    done
  else
    gate skip_scores INFO "gen does not count ($(echo "$GC" | cut -c1-200)): no score runs"
  fi
fi
# ---- 3 upstream's GPU ctest entries
if [ $KFAIL = 0 ] && [ $PRIO = 0 ]; then gpu_tests; fi
# ---- 4 exact7 (INFO)
if [ $KFAIL = 0 ] && [ $PRIO = 0 ]; then e7pr; fi

# ---- 5 the lock sweep, the daily back, the decision
DOWN_WORK=$(( ($(date +%s) - T0) / 60 ))
say "the gap's work took $DOWN_WORK min (deadline $MAXM)"
kerr_check   # (a kernel error after the last step: kfail, and end_gap takes the kernel-error path - exit 3)
end_gap
DOWN=$(( ($(date +%s) - T0) / 60 ))
KA=ok; KWHY=""
[ -e $KERR ] && { KA=FAILED; KWHY="kwatch's marker appeared during port_gap4.sh end: $(head -c 120 $KERR | tr '\n' ' ')"; }
$LIB/kcheck.sh pra-after > /dev/null 8>&- 9>&- < /dev/null || { KA=FAILED; KWHY="${KWHY:+$KWHY; }the kernel check after the daily came back failed (see kwatch.log)"; }
[ $KA = ok ] && gate kcheck_after PASS "the kernel check after the daily came back" || gate kcheck_after FAIL "$KWHY"
say "8080 was down for about $DOWN min; kernel check after the gap: $KA"
[ $KA = ok ] || alert "PR gap: kernel error after the steps" "$KWHY; $(d8080); kwatch not cleared"
after_gap
RL=$(cat $O/result-line.txt 2> /dev/null || echo "decision missing - rerun pr_rules.py decide")
if [ $KA != ok ]; then
  finish "KERNEL ERROR after the gap's steps ($KWHY) - $(d8080) ($DOWN min after the open), kwatch not cleared, nothing switched; the results: $RL" 3
fi
if [ $PRIO = 1 ]; then
  alert "PR gap stopped" "open Qwen4 Flash weights were found during the gap: it ended early, the daily is back; the day-one work goes first"
  finish "STOPPED by the priority rule (Karl 11-09: day-one work first; $PRIOWHY); the daily back after $DOWN min, nothing switched; what ran: $RL" 8
fi
note "PR gap done" "Measurements only, nothing switched; 8080 back after $DOWN min. $(echo "$RL" | cut -c1-160)"
finish "DONE (measurements only, nothing switched; 8080 down $DOWN min; kernel check after: $KA): $RL" 0

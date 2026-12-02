#!/bin/bash
# gap-gate0217p3s.sh - r26 (written 2026-11-23 at the desk, NOT RUN; only --dry-run and the --mock test ran): THE SAMPLED-
# DISTRIBUTION TEST ON P3, THE PORT'S SERVED CONFIG (Karl 11-21: results/r26/port0217/r26-port0217-p3.json = P2 + STRATA_GR_FORK=1
# + STRATA_POOL_DEP=1 + its own picture reader at 2,000, on engine-r26p0217s2 f078f2684360 = v0.2.17 + 39 commits). gate 2A's
# sampled part (work/r25/gate-0216s2a/; results/r25/GATE-2A-RESULT-1119.md: "SAMPLED PASS" on P2) with its machinery and rule exactly;
# only the candidate arm X is P3 (as served for tests: sq.py's strip takes the picture reader out, as it did for 2A's P2).
# Built from 2A's reviewed driver by work/r26/gate-0217p3s/scratch/make_gate0217p3s.py (every change counted there). 2A's
# other parts - the GPU unit tests, v2's bits, exact7, long40, the fixtures' state, the CPU ctest - are NOT here: the identity
# gate covered exactness (results/r26/IDENTITY-0217-RESULT-1120.md). THE BASELINE, as 2A: the daily's arms R1 / R2 run LIVE in
# the same gap (sq.py has no stored-baseline mode; one scorer over every arm). Kept verbatim from 2A: the refusals before the
# gap, port_gap4.sh begin / end with PG_MAY_START = the working-window rule (here gate 2B's window_ok: weekday 07:00-18:00 and
# Karl's workwin.py), the test lock, the kernel-error stop and kernel checks, the lock-fd rule (every child with 8>&- 9>&-), the
# priority rule, the watchdog past the worst case, the deadline, the per-run limits, the standing swap rule, the MemAvailable
# watch, the foreign-GPU-user check, the card map against nvidia-smi, the lock sweep, the pid file, the signal trap, critical
# "Strata gaps" alerts, --dry-run, --mock. The rules, frozen into the gate's rules.txt before the gap opens:
# work/r26/gate-0217p3s/gate0217p3s_rules.py's docstring. MEASUREMENTS ONLY: 8080 stays the daily, nothing switches, nothing is
# built, no config of the served setup changes. Started by work/r26/gate-0217p3s/gate-start.sh (a user unit) as a snapshot
# copy; every path is absolute; no cd anywhere.
# Usage: gap-gate0217p3s.sh [--dry-run | --mock]; any other argument: nothing runs (exit 2). One instance at a time
# (tmp/gate0217p3s.driver.pid: a second one exits 9 before it touches anything).
#   0 BEFORE THE GAP (no GPU; 8080 untouched). It REFUSES (nothing changed) - exit 1 = busy (the starter retries), exit 6 =
#     a hard refusal (an alert), exit 8 = HELD by the priority rule (final, an alert) - unless:
#     - the working window holds for the whole run (gate0217p3s_rules.py window: Karl's workwin.py may-start AND weekday
#       07:00-18:00; the pre-gap estimate + the gap's worst case now, the worst case again right before begin and inside
#       begin as PG_MAY_START); the build units (BUILD_UNITS, as the 2C-serve gate on P3) are inactive; the research queue is
#       not held by anyone else; THE PRIORITY RULE (afetch_rules.py priority; override tmp/gate0217p3s-priority-done, Karl's
#       word only); the post-Phase-5 chain is not running; no other gap, no held test lock, no model server but 8080's daily
#       (153ce47d3ef0), nothing on 8081; nvidia-smi answers within 20 s and its uuid / name list matches the card map;
#     - the files are there; engine-r26p0217s2 = f078f2684360 (the spec's X) = its SHA256 file = strata-r26p0217/build-r26/
#       strata, SOURCE names "v0.2.17 + 39 commits (branch r26-port0217 HEAD)" at the worktree's HEAD now, 39 commits on
#       v0.2.17, the tree clean; its configure log says 8-row windows; its CMakeCache.txt has no STRATA_MMQ line and
#       STRATA_OWN_CPU_QUANT:BOOL=OFF and its SOURCE says so; engine-r23afetch = 153ce47d3ef0; engine-r22p028x (the sampled
#       test's scorer) = f4c4f654fb24; port_gap4.sh knows the daily; no ninja in the port's tree; >= 100 GB free;
#       MemAvailable >= 12 GB;
#     - gate0217p3s_rules.py's selftest; make_configs0217p3s.py make + check (P3 = work/r26/p3/make_p3.py's output from P2 -
#       its own check and its build -, P2 = its recipe from 2A's P2: the identity gate's check); PINS3 with P3's values (the
#       fork ON, STRATA_POOL_DEP=1) and the 4 keys on r26-port0217-p3.json and on the sampled arm X; the sampled harness
#       (sq.py selftest, sq_client.py selftest, sq.py selftest-real --spec the run's copy - real run only: they write under
#       work/r23/sampled-qwen/scratch, sq.py's own fixed scratch -; sq.py derive of the spec copy; make_configs0217p3s.py
#       sampled; the render on both server trees; sq.py rule -> sampled/rule.txt); the rules frozen into rules.txt;
#     - right before the gap: the busy checks again, the kernel-log watcher runs, no kernel-error marker, a kernel check,
#       the window again.
#   1 port_gap4.sh begin (GAP_MAX_MIN = the worst case, PG_MAY_START = the window); the engines gone and MemAvailable >= 40
#     GB (120 s at most; engines still there: the gap ends, exit 5); PRE = the engine processes running as the gap opened
#     (never stopped by this gap); a kernel check; the watchdog; the priority rule again
#   2 THE SAMPLED TEST (spec-p3s.json = 2A's spec-p3s.json with X = P3 and fresh seed bases): R1 (the daily, K 8), X (P3, K 8),
#     R2 (the daily, K 4) - each a fresh test server with the start gates, sq.py envcheck and sq_client.py -; sq.py ids; the
#     scorer (guard.py + sq.py score --max-min <= 25, sq.py envwatch --kill, a watchdog); sq.py decide (all or nothing: its
#     33-min minimum)
#   EVERY server start: port0211_rules.py envcheck --ngpu 2 --pins, gate0217p3s_rules.py armenv (the binary's sha, the fetch /
#     instrumentation / fork / v2 / v0.2.17-pin keys, the parent's --config; --dump: the engine's environment), the fetch=2
#     start line, the fatal lines, no foreign GPU user, THE SWAP RULE (standing, Karl 10-26 / 10-27: engine VmSwap > 0, or
#     swap-ins / swap-outs in 5 samples in a row adding up to >= 4 MB, swap-outs only after the step's first episode - that one
#     is logged only), the MemAvailable watch, the client chain's rc, test_cleanup, a kernel check. EVERY RUN has a time limit
#     (~2x its expected minutes; the scorer's: its --max-min + 12): past it its tree is stopped by PID (timeout_TAG, left out)
#     and the gap goes on.
#   3 kerr_check; the gapend line; the lock sweep, port_gap4.sh end (the daily back), a kernel check; then (CPU, nice 19): on
#     P3's served start sqX - lossless, #3961's line, the start lines (all five wanted lines, v2's among them, and THE FORK ON
#     in the engine's and the server's environment); gate0217p3s_rules.py decide -> verdict.txt / decision.txt / .json;
#     result.txt, a NOTES.md line, a non-urgent ntfy note. NOTHING SWITCHES.
# The priority rule is checked again before each part and each start: a find stops new steps, the decision is written on
# what ran and the gap ends cleanly (8080 back): exit 8 and an alert.
# TIME with 8080 down (2A's sampled part 11-19, 14:24-14:42: 18 min - R1 ~3, X ~2, R2 ~2, ids, the scorer ~11): open ~1, the
# sampled part ~18, the end ~1 -> ~20 min. Deadline G3S_MAX_MIN (default 40) minutes after the gap opens for any new step;
# the sampled part starts only if its 33 min fit (all or nothing, 2A's rule); WORST CASE 65 min with 8080 down (GAP_MAX_MIN):
# the deadline 40 + the scorer's overrun past it (its watchdog at --max-min + 10, its run limit +12) + the lock sweep and
# port_gap4.sh end ~8 + the open's wait ~2 + slack (2A's WORST_OVER 25). The whole gap fits inside 07:00-18:00 of a weekday:
# begin no later than 16:55 (the window check refuses otherwise); the first check wants the pre-gap 8 min too (start the
# unit by ~16:45).
# THE KERNEL-ERROR POLICY (Karl 11-09): any new Xid or kernel error (kwatch's tmp/r19/KERNEL_ERROR, polled every 2 s while
# a test engine or the scorer's CLI job runs: this gap's programs - and the running job's tree - are killed at once, and
# again at every poll while the marker exists; checked before every step; or a kernel check failing) stops the gap at once:
# the lock sweep, port_gap4.sh end (the daily back), a critical alert, the result "KERNEL ERROR during the gap - stopped at
# once, ...", exit 3. kwatch is NOT cleared.
# Exit 0 done, 1 busy (refused, nothing changed), 2 a bad argument, 3 a kernel error / kernel check failure, 4 port_gap4.sh
# end failed, 5 not run: engines still running after 8080 stopped, 6 hard refusal (alert), 7 stopped by a signal (alert), 8
# the priority rule, 9 another instance runs.
# --dry-run: the pre-gap checks that read only (a refusal is printed and the plan goes on; the research-queue hold file is
# only tested for existence, never read), the rules' selftest, the configs, the pins, sq.py derive / the sampled arms / the
# render / sq.py rule and the frozen rules (all under work/r26/gate-0217p3s/scratch/), then the plan of every command, printed;
# no sampled-harness selftest (they write under sq.py's own scratch), no lock, no GPU query, no kernel check, no port_gap4, no
# request to any port.
# --mock: (work/r26/gate-0217p3s/gap-mock-test.sh only) every tool a stub under work/r26/gate-0217p3s/scratch/mock (sq.py
# derive / rule and the render run for real: CPU, read only); the rules run for real on the stubs' outputs and stored data;
# never kills a real process, never queries the GPU (nvidia-smi is a stub), writes no NOTES.md / alert / ntfy. MOCK_*
# variables steer the stubs.
set -u -o pipefail
exec 8>&- 9>&-     # no inherited lock descriptor reaches a child (this script holds none itself)
WS=/home/USER/ai-speed-testing/strata-compare
case ${1:-} in ""|--dry-run|--mock) ;; *) echo "usage: gap-gate0217p3s.sh [--dry-run | --mock] (got '${1:-}'): nothing run"; exit 2;; esac
GD=$WS/work/r26/gate-0217p3s
DRY=0; [ "${1:-}" = --dry-run ] && DRY=1
MOCK=0; [ "${1:-}" = --mock ] && MOCK=1
M=$GD/scratch/mock
[ $MOCK = 1 ] && { [ -x $M/lib/with_server.sh ] || { echo "--mock needs work/r26/gate-0217p3s/gap-mock-test.sh's stubs"; exit 2; }; }
# ---- one instance at a time: before anything touches the output folder; the pid file is not inside it
PIDF=$WS/tmp/gate0217p3s.driver.pid; [ $MOCK = 1 ] && PIDF=$M/driver.pid
alive_driver() { [ -n "$1" ] && kill -0 "$1" 2> /dev/null && tr '\0' ' ' < /proc/$1/cmdline 2> /dev/null | grep -q 'gap-gate0217p3s'; }
if [ $DRY = 0 ]; then
  for try in 1 2; do
    ( set -o noclobber; echo $$ > $PIDF ) 2> /dev/null && break
    op=$(cat $PIDF 2> /dev/null)
    if alive_driver "$op"; then echo "another gap-gate0217p3s.sh (pid $op) is running: not started, nothing touched"; exit 9; fi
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
for v in $(compgen -e | grep '^SQ_'); do unset "$v"; done           # nor a stray sampled-client setting
[ $MOCK = 0 ] && unset WORKWIN_NOW WORKWIN_STATE G3S_NOW   # (the window's test overrides never reach a real run)
export PROMPT_DIR=$WS/bringup/out/r20a/prompts EVICT_GLOB="$WS/models/ISTA-GSQ-RCO/IQ3_S/*.gguf"
P=$WS/.venv/bin/python; PY="$P -I -B"
GR=$GD/gate0217p3s_rules.py; MK=$GD/make_configs0217p3s.py; SPEC=$GD/spec-p3s.json; SWR=$WS/work/r23/switch-gap/switch_rules.py
AFR=$WS/work/r23/afetch-gap/afetch_rules.py; RU=$WS/work/r23/port0211_rules.py; RUE=$RU
Q=$WS/work/r23/sampled-qwen; QE=$Q     # Q: sq.py's CPU parts that run for real everywhere (derive, rule); QE: the harness the gap runs
KR=$WS/work/r22; LIB=$WS/bringup/lib; PATCHTEST=$WS/bringup/patchtest.sh
O=$WS/results/r26/gate-0217p3s; LOGD=$WS/logs/r26/gate0217p3s
[ $DRY = 1 ] && { O=$GD/scratch/gate-dry; LOGD=$GD/scratch/gate-dry-logs; }
W28=$WS/strata-r22p028x; W17=$WS/strata-r26p0217
EAF=$WS/engine-r23afetch; E2=$WS/engine-r26p0217s2; E28=$WS/engine-r22p028x
BRANCH=r26-port0217; NCOMMITS=39; BASE=v0.2.17
C=$WS/configs; S2A=$WS/results/r25/port0216/r25-port0216-s2.json; S2=$WS/results/r26/port0217/r26-port0217-s2.json
P3=$WS/results/r26/port0217/r26-port0217-p3.json; MKP3=$WS/work/r26/p3/make_p3.py; MKID=$WS/work/r26/gate-0217id/make_configs0217id.py
SRC_S2A=""; SRC_S2=""; SRC_P3=""   # (the mock's bad copies only)
SLOGDIR=$WS/bringup/out/logs
LOCKPID=$WS/tmp/port-gap.lockpid; HOLD=/home/USER/ai/deep-research/tmp/bench2.hold
NOTE=$WS/configs/usability/bin/ntfy-note.py
STATE=$WS/work/qwen4-kit/hfwatch/state.json; PRIO_DONE=$WS/tmp/gate0217p3s-priority-done
SRVSH=$LIB/srv.sh; STOPMON=$WS/scripts/stopmon.sh
BUILD_UNITS="build-r26p0217 build-r26p0217t build-v0217stock build-vision0217 build-r25p0216s2 build-r25p0216s2t build-r25p0216rr build-r25p0216rr-tests shape-prep0216 build-vision0216"
CFGLOG_P=$WS/results/r26/port0217/logs/build-r26-configure.log
WL=/home/USER/ai-speed-testing/basalt-ab/scripts/workloads.json; QQ=$WS/strata-r22p022n/tools/quant_quality.py
B_SHA=153ce47d3ef0; E28_SHA=f4c4f654fb24; P_WANT=f078f2684360; P_SHA=""   # (P_WANT: the spec's X exe_sha12 = the build P3 names)
GPUS="GPU-UUID-RTX5080,GPU-UUID-RTX4060TI"
declare -A CARD=([5080]=GPU-UUID-RTX5080 [4060ti]=GPU-UUID-RTX4060TI)
HOLDTAG="v0.2.17 P3 sampled gate"
MAXM=${G3S_MAX_MIN:-40}; WORST_OVER=25; PRE_MIN=8   # (the pre-gap estimate: the selftests, derive, the render ~3 min + slack)
SQ8_MIN=5; SQ4_MIN=3; IDS_MIN=1; SCORE_MIN=18; SQD_MIN=1
SQ8_LIM=8; SQ4_LIM=5; RW_S=2   # each run's limit in min, ~2x its expected time (gate 2A's)
SQ_REST=$(( 2 * SQ8_MIN + SQ4_MIN + IDS_MIN + SCORE_MIN + SQD_MIN ))   # 33: the sampled part (all or nothing)
NVSMI_T=20; GPUCLEAR_N=12; GPUCLEAR_S=5; GW_S=5; KL_S=2; KGRACE_N=10; KGRACE_S=2; KTERM_S=10; MEM_FLOOR_GB=12; FREE_GB=100
ENGNAMES="strata strata-host"; LOCKF=$WS/tmp/gpu-test.lock
KERR=$WS/tmp/r19/KERNEL_ERROR   # kwatch's marker of a kernel error (never taken from the environment, never cleared here)
LP=g3s$(date +%m%d%H%M)
MOCKENV=""; NOSHA=""
if [ $MOCK = 1 ]; then   # every tool, folder and lock file under scratch/mock; the real configs and stored results are only read
  O=$M/out; LIB=$M/lib; KR=$M/kr; RUE=$M/ru/port0211_rules.py; QE=$M/sq
  PATCHTEST=$M/lib/patchtest.sh; LOGD=$M/logs; SLOGDIR=$M/slogs; LOCKPID=$M/lockpid
  HOLD=$M/hold; NOTE=$M/lib/ntfy-note.py; STATE=$M/state.json; PRIO_DONE=$M/gate0217p3s-priority-done; SRVSH=$M/lib/srv.sh
  STOPMON=$M/lib/stopmon.sh; BUILD_UNITS="g3s-mock-no-such-unit"; KERR=$M/kernel_error; LOCKF=$M/gpu-test.lock
  EAF=$M/engines/engine-r23afetch; E2=$M/engines/engine-r26p0217s2; E28=$M/engines/engine-r22p028x
  SRC_S2A=${MOCK_S2A:-}; SRC_S2=${MOCK_S2:-}; SRC_P3=${MOCK_P3:-}   # (the real configs, read only; MOCK_P3: a bad copy)
  ENGNAMES=g3smock-eng; MOCKENV=" --mock-env $M/engine-env.json"; NOSHA=--no-sha; RW_S=0.3
  NVSMI_T=1; GPUCLEAR_N=2; GPUCLEAR_S=1; GW_S=0.3; KL_S=0.3; KGRACE_N=3; KGRACE_S=0.2; KTERM_S=1
  export PATH=$M/bin:$PATH        # (nvidia-smi is a stub there)
  export WORKWIN_STATE=$M/ww.json WORKWIN_NOW="${MOCK_NOW:-2026-11-18 09:00}" G3S_NOW="${MOCK_NOW:-2026-11-18 09:00}"
fi
CF=$O/configs; S=$O/summary.txt; G=$O/gates.txt; EL=$O/englog; FG=$O/foreign
WSO=$O/with_server; SQO=$O/sampled
PREV=""
if [ $DRY = 0 ] && [ $MOCK = 0 ] && [ -n "$(find $EL $FG -mindepth 1 -print -quit 2> /dev/null; ls -d $SQO/R1 $SQO/X $SQO/R2 $O/t0.txt 2> /dev/null)" ]; then
  # (only what a gap writes counts: a refused attempt leaves configs/, sampled/cfg and empty folders, which are rewritten)
  PREV=$O-prev-$(date +%m%d-%H%M%S); mv $O $PREV                                 # the rules judge only this attempt's files
fi
[ $DRY = 1 ] && rm -rf $O $LOGD
[ $MOCK = 1 ] && rm -rf $O
mkdir -p $O $CF $EL $FG $WSO $LOGD
[ $DRY = 0 ] && [ $MOCK = 0 ] && mkdir -p $WS/tmp/r26 $WS/logs/r26
say() { echo "=== $(date '+%F %T') $*" | tee -a $S; }
gate() { echo "$1 $2 ${*:3} [g3s $(date '+%m-%d %H:%M')]" >> $G; say "  gate $*"; }
gst() { grep "^$1 " $G 2> /dev/null | tail -1 | cut -d' ' -f2; }   # a gate's last status ("" = not written)
swr() { nice -n 19 $PY $SWR "$@" 8>&- 9>&- < /dev/null; }        # switch_rules.py (CPU only)
gr() { nice -n 19 $PY $GR "$@" 8>&- 9>&- < /dev/null; }          # gate0217p3s_rules.py (CPU only)
afr() { nice -n 19 $PY $AFR "$@" 8>&- 9>&- < /dev/null; }        # afetch_rules.py (its priority rule)
br() { $PY $FR br "$@" 8>&- 9>&- < /dev/null; }                   # basalt_rules.py's subcommands (envcli)
ru() { nice -n 19 $PY $RU "$@" 8>&- 9>&- < /dev/null; }          # port0211_rules.py (CPU subcommands)
sqr() { nice -n 19 $PY $Q/sq.py "$@" 8>&- 9>&- < /dev/null; }    # sq.py derive / rule (CPU, writes only into its OUTDIR)
sqe() { nice -n 19 $PY $QE/sq.py "$@" 8>&- 9>&- < /dev/null; }   # the harness the gap runs (envcheck / ids / decide / selftests)
mocked() { [ $DRY = 1 ] || [ $MOCK = 1 ]; }
alert() { mocked && { say "(dry run / mock: would alert: $1 - $2)"; return 0; }; notify-send -a "Strata gaps" -u critical "$1" "$2" 2> /dev/null || true; }
note() { mocked && { say "(dry run / mock: would send the ntfy note: $1 - $2)"; return 0; }; $NOTE "$1" "$2" >> $S 2>&1 8>&- 9>&- < /dev/null || say "(the ntfy note did not go out)"; }
notes_line() { mocked && { say "(dry run / mock: would add to NOTES.md: $1)"; return 0; }; printf -- '- %s v0.2.17 P3 SAMPLED GATE (the sampled-distribution test on P3; work/r26/gate-0217p3s/gap-gate0217p3s.sh, results/r26/gate-0217p3s/): %s\n' "$(date '+%m-%d %H:%M')" "$1" >> $WS/NOTES.md; }
KFAIL=0; PRIO=0; GAPOPEN=0; ENDING=0; T0=$(date +%s); DEADLINE=$(( T0 + MAXM * 60 )); WDG=""; KILLED=0; JP=""
PRE=""; T0T=0; CLK=$(getconf CLK_TCK)   # T0T = the gap's open in clock ticks since boot (the processes' start ticks: the same clock)
kc() { $LIB/kcheck.sh "g3s-$1" > /dev/null 8>&- 9>&- < /dev/null || { say "KERNEL CHECK FAILED after $1"; KFAIL=1; gate kfail FAIL "after $1"; return 1; }; }
left() { echo $(( DEADLINE - $(date +%s) )); }
kerr_check() {   # (Karl 11-09) a kernel error recorded by kwatch: no further step (end_gap then stops at once, the daily back)
  [ -e $KERR ] && [ $KFAIL = 0 ] && { KFAIL=1; say "a kernel error is recorded ($(head -c 160 $KERR 2> /dev/null | tr '\n' ' ')): no further step"; gate kfail FAIL "a kernel error is recorded (kwatch not cleared)"; }
  return 0
}
ok_to_go() { kerr_check; [ $KFAIL = 0 ] && [ $PRIO = 0 ] && [ $(left) -gt 0 ]; }
fits() { ok_to_go && [ $(left) -ge $(( $1 * 60 )) ]; }   # a step starts only if its minimum ends before the deadline
sha12() { sha256sum "$1" | cut -c1-12; }
jget() { nice -n 19 $P -I -B -c "import json, sys; print(json.load(open(sys.argv[1]))$2)" "$1"; }
elog() { jget "$1" "['log']"; }
exe_of() { jget "$1" "['exe']"; }
slog() { ls -t $SLOGDIR/server_$1_*.log 2> /dev/null | head -1; }   # the newest server log of a with_server label
nrecs() { local f n=0; for f in "$@"; do [ -f "$f" ] && n=$(( n + $(grep -c . "$f") )); done; echo $n; }
ppid_of() { local s; s=$(cat /proc/$1/stat 2> /dev/null) || return 0; s=${s##*) }; set -- $s; echo "${2:-}"; }
memav() { if [ $MOCK = 1 ] && [ -s $M/memav.GB ]; then cat $M/memav.GB; return 0; fi; awk '/^MemAvailable/ {printf "%d", $2 / 1048576}' /proc/meminfo; }
engines_left() {
  local x out=""
  if [ $MOCK = 1 ]; then for x in $ENGNAMES; do pgrep -x $x > /dev/null && out="$out $x"; done; [ "${MOCK_ENGINES_LEFT:-0}" = 1 ] && out="$out strata-host"; echo $out; return 0; fi
  for x in strata strata-host strata-vision strata-dsv41 llama-server ollama; do pgrep -x $x > /dev/null && out="$out $x"; done; echo $out
}
listener8080() { ss -H -ltnp "( sport = :8080 )" 2> /dev/null | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2; }
ours() { case "$1" in $EAF/*|$E2/*|$E28/*) return 0;; esac; return 1; }   # this gap's binaries (B's is also the daily's; E28 = the scorer)
uptk() { awk -v c=$CLK '{printf "%d", $1 * c}' /proc/uptime; }
ptick() { local s; s=$(cat /proc/$1/stat 2> /dev/null) || { echo 0; return 0; }; s=${s##*) }; set -- $s; echo ${20}; }
our_exe_pids() { find /proc/[0-9]*/exe -maxdepth 0 \( -lname "$EAF/*" -o -lname "$E2/*" -o -lname "$E28/*" \) 2> /dev/null | cut -d/ -f3 | sort -un; }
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
  x=$(timeout -k 5 $NVSMI_T nvidia-smi --query-gpu=uuid,name --format=csv,noheader 2> /dev/null)   # (review LOW 4, 11-19)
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
  hits=$( { tail -c +$((off + 1)) $L 2> /dev/null; [ -n "$sl" ] && cat $sl; } | grep -c -E "fatal GPU error|no progress for [0-9]+ s during a request|the engine had stopped \(exit code|became non-finite")
  [ "$hits" = 0 ] || gate $1 FAIL "$hits line(s): fatal GPU error / stall / engine restart / non-finite ($L from byte $off; $sl)"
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
  mkdir $O/kerr.seen.d 2> /dev/null && echo "kstop INFO a kernel-error marker seen during ${1:-a step} [g3s $(date '+%m-%d %H:%M:%S')]" >> $G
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
watchdog() {   # watchdog JOB MINUTES NAME: past MINUTES the engine in the job's own tree is stopped by PID (the switch gap's scorer watchdog)
  local j=$1 m=$2 n=$3 t p q x
  t=$(( $(date +%s) + m * 60 ))
  while kill -0 $j 2> /dev/null; do
    if [ $(date +%s) -ge $t ]; then
      for p in $( { for x in $ENGNAMES; do pgrep -x $x; done; } | sort -un); do
        q=$p; while [ -n "$q" ] && [ "$q" -gt 1 ] && [ "$q" != $j ]; do q=$(ppid_of $q); done
        [ "$q" = $j ] && kill -TERM $p 2> /dev/null && echo "watchdog: $n ran past $m min - its engine (pid $p) was stopped" >> $SQO/$n.watchdog
      done
      return 0
    fi
    sleep 5
  done
}

# ---------------------------------------------------------------- the priority rule (Karl 11-09), its override
PRIOWHY=""
prio_note() { case $1 in *"PRIORITY OVERRIDDEN"*)
  [ -n "$(gst priority_override)" ] || { gate priority_override INFO "$(echo "$1" | tail -1 | cut -c1-300)"; say "  THE PRIORITY HOLD IS OVERRIDDEN (tmp/gate0217p3s-priority-done): the gap goes on"; };; esac; }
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
left_out() { local k; for k in env fenv envsq line fatal foreign void swap rc timeout mem; do [ "$(gst ${k}_$1)" = FAIL ] && return 0; done; return 1; }
srvrun() {   # srvrun ARM TAG CONFIG RECS CMD LIMIT_MIN: a fresh test server (with_server.sh: cold page cache, the memory guard, the
  # shared test lock; PAID_SEARCH_KIND=test, no run id: 0 paid calls), its engine's env checked (port0211_rules.py envcheck
  # --pins: the engine AND its parent server.py; gate0217p3s_rules.py armenv: the binary's sha, the fetch / INSTR / fork / v2 /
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
  ( env PAID_SEARCH_KIND=test $LIB/with_server.sh $lab $cfg -- "$PY $RUE envcheck $exe $cfg --ngpu 2 --pins --gate env_$tag --gates $G && $PY $GR armenv $exe $cfg --sha $ash --dump $EL/$tag.env.json --gate fenv_$tag --gates $G$MOCKENV && ${cmd//@OFF@/$off}; echo \"$tag chain rc \$?\"" 8>&- 9>&- < /dev/null > $WSO/$tag.txt 2>&1 ) &
  JP=$!
  wstart $tag
  rwstart $JP $lim $tag
  wait $JP; JP=""
  rwstop
  kerr_check   # (a kernel error during the run: kfail is written before this start's own gates - they are "seen at the stop")
  grep -E "engine pid [0-9]+:|ENV CHECK|ARM ENV|ready|exited|refus|Error|GUARD|Traceback|chain rc|WARNING|done:" $WSO/$tag.txt | cut -c1-300 | tee -a $S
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
sqarm() {   # sqarm ARM: one sampled arm (sq.py derive's cfg/ARM.json; the switch gap's form): the start gates + sq.py envcheck,
  # sq_client.py; a leftover voids the start (its folder moves to void-ARM-*, so the harness cannot use it)
  local arm=$1 kind=B lim=$SQ8_LIM
  [ $arm = X ] && kind=P
  [ $arm = R2 ] && lim=$SQ4_LIM
  srvrun $kind sq$arm $SQO/cfg/$arm.json "$SQO/$arm/sampled.jsonl" "$PY $QE/sq.py envcheck $SQO $arm && SQ_SPEC=$SQO/spec.json SQ_ARM=$arm SQ_LABEL=$LP-sq$arm SQ_ELOG_BASE=@OFF@ $PY $QE/sq_client.py http://127.0.0.1:8081 $SQO/$arm" $lim || return 1
  if [ "$(gst void_sq$arm)" = FAIL ] && [ -d $SQO/$arm ]; then mv $SQO/$arm $SQO/void-$arm-$(date +%H%M%S); fi
  if [ -s $SQO/envcheck-$arm.txt ]; then
    tail -1 $SQO/envcheck-$arm.txt | grep -q '^ENV CHECK OK' && gate envsq_sq$arm PASS "$(tail -1 $SQO/envcheck-$arm.txt | cut -c1-200)" \
      || gate envsq_sq$arm FAIL "$(tail -1 $SQO/envcheck-$arm.txt | cut -c1-200)"
  fi
  return 0
}
sampled_part() {   # 2 the sampled test (the switch gap's C3 form): R1 X R2, ids, the scorer, sq.py decide - all or nothing
  local arm rest mm jp wd EW DONE_ARMS="" sd sdc
  if ! fits $SQ_REST; then
    say "2 the sampled part does not fit: $(( $(left) / 60 )) min left, $SQ_REST needed"
    gate skip_sampled INFO "the deadline: $(( $(left) / 60 )) min left, $SQ_REST needed"; return 0
  fi
  say "2 THE SAMPLED TEST (spec-p3s.json, its served form): R1 (= the daily, K 8), X (= P3, K 8), R2 (= the daily, K 4); ids; one scorer; sq.py decide"
  rest=$SQ_REST
  for arm in R1 X R2; do
    prio "sampled $arm" || break
    fits $rest || { say "  skipped sampled $arm and later (under $rest min to the deadline, or a kernel check failed)"; gate skip_sq_$arm INFO "the deadline: $(( $(left) / 60 )) min left, $rest needed"; break; }
    sqarm $arm || true
    [ -s $SQO/$arm/sampled.jsonl ] && DONE_ARMS="$DONE_ARMS $arm"
    rest=$(( rest - $([ $arm = R2 ] && echo $SQ4_MIN || echo $SQ8_MIN) ))
  done
  if [ $KFAIL = 0 ] && prio "the scorer"; then
    case " $DONE_ARMS " in
      *" R1 "*)
        sqe ids $SQO $DONE_ARMS > $SQO/ids.txt 2>&1; gate ids INFO "rc $?: $(tail -1 $SQO/ids.txt | cut -c1-160)"
        sed 's/^/  /' $SQO/ids.txt | tee -a $S > /dev/null
        if fits $SCORE_MIN && gpu_clear score; then
          mm=$(( $(left) / 60 - 1 )); [ $mm -gt 25 ] && mm=25   # (STEPS' 25, cut to the minutes left: the deadline holds)
          say "  the scorer: one CLI engine (x28h, the decode-path reference) over$DONE_ARMS, --max-min $mm"
          rm -f $SQO/score.rc $SQO/sq-score.watchdog
          ( $P $LIB/guard.py sq-score$LP -- $PY $QE/sq.py score $SQO $DONE_ARMS --max-min $mm > $SQO/score-run.txt 2>&1; echo $? > $SQO/score.rc ) 8>&- 9>&- < /dev/null &
          jp=$!; JP=$jp
          wstart score
          rwstart $jp $(( mm + 12 )) score
          watchdog $jp $(( mm + 10 )) sq-score 8>&- 9>&- < /dev/null &
          wd=$!
          $PY $QE/sq.py envwatch $jp $SQO --kill 8>&- 9>&- < /dev/null 2>&1 | tee $SQO/envwatch.txt | tee -a $S
          EW=$(tail -1 $SQO/envwatch.txt)
          wait $jp; JP=""
          rwstop
          kill $wd 2> /dev/null; wait $wd 2> /dev/null
          kerr_check
          wstop score
          [ -f $SQO/sq-score.watchdog ] && say "  $(cat $SQO/sq-score.watchdog)"
          case $EW in "ENV CHECK OK"*) gate envwatch_score PASS "$EW";; *) gate envwatch_score FAIL "${EW:-no envwatch line}";; esac
          gate score INFO "rc $(cat $SQO/score.rc 2> /dev/null || echo none): $(grep -E '^scored|^PROBLEM' $SQO/score-run.txt 2> /dev/null | head -2 | tr '\n' ' ' | cut -c1-200)"
          kill_ours
          kc score
        else
          say "  the scorer skipped (under $SCORE_MIN min to the deadline, or a foreign GPU user)"; gate skip_score INFO "the deadline or a foreign GPU user"
        fi;;
      *) say "  no R1 samples (arms with samples:${DONE_ARMS:- none}): no ids, no scorer"; gate skip_score INFO "no R1 samples (${DONE_ARMS:-none})";;
    esac
  fi
  sd=$(sqe decide $SQO 2>&1); sdc=$?; say "  sq.py decide (exit $sdc): $(echo "$sd" | tail -1 | cut -c1-300)"
  gate sampled_decide INFO "exit $sdc: $(echo "$sd" | tail -1 | cut -c1-200)"
  gr sampled $O | tee -a $S
}

# ---------------------------------------------------------------- refusals, the signal trap, the end
DRYREF=0
refuse() {   # refuse busy|hard WHY - before the gap, nothing changed. busy: exit 1 (the starter retries); hard: an alert, exit 6
  if [ $DRY = 1 ]; then DRYREF=$((DRYREF + 1)); say "DRY RUN: the real run would REFUSE ($1) here: $2"; return 1; fi
  echo "not started ($1): $2 - nothing changed" > $O/result.txt
  say "NOT STARTED ($1): $2 - nothing changed"
  if [ "$1" = hard ]; then
    notes_line "not started: $2 - nothing changed"
    alert "v0.2.17 P3 sampled gate not started" "$(echo "$2" | cut -c1-120); nothing changed"; exit 6
  fi
  exit 1
}
hold() {   # the priority rule before the gap: final (exit 8), an alert, nothing changed
  if [ $DRY = 1 ]; then DRYREF=$((DRYREF + 1)); say "DRY RUN: the real run would be HELD by the priority rule here: $1"; return 1; fi
  echo "HELD by the priority rule (Karl 11-09), before the gap: $1 - nothing changed; the day-one work goes first (override: tmp/gate0217p3s-priority-done with a dated reason line, only on Karl's word)" > $O/result.txt
  say "HELD (priority rule): $1 - nothing changed"
  notes_line "HELD by the priority rule before the gap: $1 - nothing changed; day-one work first"
  alert "v0.2.17 P3 sampled gate held" "open Qwen4 Flash weights were found: the day-one work goes first; the gap did not start"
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
    st="the gap had already closed (port_gap4.sh end had run; the stop came during the CPU checks after it - rerun gate0217p3s_rules.py decide)"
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
  alert "v0.2.17 P3 sampled gate interrupted" "the driver was stopped; $( [ $ENDING = 1 ] && echo 'during the end: check 8080 before anything else' || { [ $GAPOPEN = 1 ] && echo 'the gap may still be open' || { grep -q '^gapend ' $G 2> /dev/null && echo 'the gap had already closed' || echo 'the gap was not open'; }; }); $l80"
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
counted_x() {   # P3's served start sqX, when it was not left out and not cut by a kernel stop
  local stg
  stg=$(grep -E '^(kstop|kfail) ' $G 2> /dev/null | grep -oE '(during|after) [^ ]+' | awk '{print $2}' | tr '\n' ' ')
  [ -e $EL/sqX.englog ] || return 1; left_out sqX && return 1; case " $stg " in *" sqX "*) return 1;; esac; return 0
}
after_checks() {   # CPU only (after port_gap4.sh end), on P3's served start sqX: lossless, #3961's line, the start lines
  local sl
  counted_x || { say "  P3's served start sqX did not count: no start-line / lossless / lost-answer check (NOT DECIDED)"; return 0; }
  CFG=$SQO/cfg/X.json TREE=strata-r26p0217 ELOG=$EL/sqX.englog nice -n 19 $PATCHTEST lossless 8>&- 9>&- < /dev/null 2>&1 | grep -E "PASS|FAIL" | tail -6 > $O/lossless.txt
  grep -q 'cfg: PASS' $O/lossless.txt && ! grep -q FAIL $O/lossless.txt && gate lossless PASS "cfg + sqX's engine-log slice clean" || gate lossless FAIL "$(tail -1 $O/lossless.txt | cut -c1-140)"
  sl=$(slog $LP-sqX)
  [ -n "$sl" ] && ru lost $sl --gate lost_answers --gates $G | tee -a $S
  gr startlines $EL/sqX.englog $sl --env $EL/sqX.env.json --gate startlines_P3 --gates $G | tee -a $S
}
after_gap() {   # CPU only, nice 19, after the end: the checks, the decision
  [ $MOCK = 1 ] && [ -n "${MOCK_AFTER_SLEEP:-}" ] && { say "(mock) after_gap sleeps $MOCK_AFTER_SLEEP s"; sleep $MOCK_AFTER_SLEEP; }
  after_checks
  gr decide $O --quiet > $O/decide.out 2>&1 || say "gate0217p3s_rules.py decide failed - rerun it by hand ($PY $GR decide $O): $(tail -1 $O/decide.out)"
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
      alert "v0.2.17 P3 sampled gate stopped: kernel error" "a kernel error during the P3 sampled gate; it stopped at once; $(d8080); kwatch not cleared"
    else   # (ENDING stays 1: end has run and failed; no second end, no cleanup)
      alert "v0.2.17 P3 sampled gate: kernel error, 8080 not back" "a kernel error during the P3 sampled gate and port_gap4 end failed: 8080 and the research queue need a look"
    fi
    after_gap
    finish "KERNEL ERROR during the gap - stopped at once, $([ $GAPOPEN = 0 ] && d8080 || echo '8080 NOT back (port_gap4.sh end failed)'); kwatch not cleared; partial results in decision.txt: $(cat $O/result-line.txt 2> /dev/null)" 3
  fi
  lock_sweep
  say "port_gap4.sh end: the daily back on 8080 - nothing switched"
  ENDING=1
  if ! $KR/port_gap4.sh end 8>&- 9>&- < /dev/null 2>&1 | tee -a $S; then
    say "port_gap4.sh end FAILED: 8080 and the research queue need a look"
    alert "v0.2.17 P3 sampled gate: 8080 not back" "port_gap4 end failed after the P3 sampled gate; 8080 and the research queue need a look"
    after_gap
    finish "port_gap4.sh end FAILED - 8080 and the research queue need a look; the results are in decision.txt: $(cat $O/result-line.txt 2> /dev/null)" 4
  fi
  ENDING=0; GAPOPEN=0
}
ww_check() {   # ww_check MINUTES: Karl's working window AND weekday 07:00-18:00 for MINUTES from now; no = busy (the starter retries)
  local out rc
  out=$(gr window $1 2>&1); rc=$?
  say "  $(echo "$out" | tail -1 | cut -c1-300)"
  [ $rc = 0 ] && return 0
  refuse busy "$(echo "$out" | tail -1 | cut -c1-200)"
}

# ================================================================ 0 before the gap (no GPU; 8080 untouched)
: > $G
[ -n "$PREV" ] && say "an earlier attempt's outputs moved to $PREV"
say "v0.2.17 P3 SAMPLED GATE (work/r26/gate-0217p3s/gap-gate0217p3s.sh; Karl 11-19 / 11-21: the final checks on exactly the config that would be served): the sampled-distribution test in its served form (gate 2A's sampled part), X = P3 (r26-port0217-p3.json on engine-r26p0217s2: GR_FORK=1, POOL_DEP=1, PREFILL_V2=1) against the daily ($B_SHA, P028x) as R1 / R2, live in this gap - measurements only, nothing switches$([ $DRY = 1 ] && echo ' [DRY RUN]')$([ $MOCK = 1 ] && echo ' [MOCK RUN: every tool a stub under scratch/mock]')"
# -- the working window first (the whole run: the pre-gap work + the gap's worst case), the queue, the priority rule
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
  preflight   # (the cheap busy checks before the long pre-gap work; again right before the gap opens)
fi
# -- the build, the engines, the tree, the files (a missing engine is a refusal, never a crash)
HNOW=$(git -C $W17 rev-parse HEAD 2> /dev/null)
if [ $MOCK = 0 ]; then
  for f in $GR $MK $SPEC $SWR $AFR $RU $KR/g17_rules.py $Q/sq.py $Q/sq_stat.py $Q/sq_client.py $KR/port_gap4.sh $LIB/with_server.sh \
           $LIB/guard.py $LIB/kcheck.sh $SRVSH $STOPMON $NOTE $PATCHTEST $W28/serve/server.py $W17/terminal/serve/server.py \
           $C/P028x.json $C/x28h.json $S2A $S2 $P3 $MKP3 $MKID $WL $QQ $WS/work/r24/schedule/workwin.py; do
    [ -f $f ] || refuse hard "missing: $f"
  done
  [ -d $PROMPT_DIR ] || refuse hard "missing the prompt folder $PROMPT_DIR"
  [ -x $EAF/strata ] && [ "$(sha12 $EAF/strata)" = $B_SHA ] || refuse hard "engine-r23afetch is not the daily's binary ($B_SHA)"
  [ -x $E28/strata ] && [ "$(sha12 $E28/strata)" = $E28_SHA ] || refuse hard "engine-r22p028x (the sampled test's scorer, configs/x28h.json's exe) is not $E28_SHA"
  BP_OK=1   # (a refusal in the dry run goes on: the build gate then says FAIL)
  if [ ! -x $E2/strata ]; then BP_OK=0; refuse hard "engine-r26p0217s2/strata is missing (results/r26/port/build-r26p0217.sh engine)"
  else
    P_SHA=$(sha12 $E2/strata)
    if [ "$P_SHA" != "$P_WANT" ] || [ "$(cut -c1-12 $E2/SHA256 2> /dev/null)" != "$P_SHA" ] || [ "$(sha12 $W17/build-r26/strata 2> /dev/null)" != "$P_SHA" ] \
       || [ -z "$HNOW" ] || ! grep -q "^$BASE + $NCOMMITS commits (branch $BRANCH $HNOW)" $E2/SOURCE 2> /dev/null \
       || [ "$(git -C $W17 rev-list --count $BASE..HEAD 2> /dev/null)" != "$NCOMMITS" ]; then
      BP_OK=0; refuse hard "engine-r26p0217s2 is not the build P3 names ($P_WANT; now $P_SHA: its SHA256 file, strata-r26p0217/build-r26/strata, SOURCE '$BASE + $NCOMMITS commits (branch $BRANCH HEAD)' at ${HNOW:0:12})"
    fi
  fi
  [ -z "$(GIT_OPTIONAL_LOCKS=0 git -C $W17 status --porcelain --untracked-files=no 2> /dev/null)" ] || { BP_OK=0; refuse hard "strata-r26p0217 is dirty"; }
  grep -qE "^SERVED_KNOWN=\"[^\"]*$B_SHA" $KR/port_gap4.sh || refuse hard "work/r22/port_gap4.sh does not know the daily's engine $B_SHA"
  for p in $(pgrep -x ninja); do case $(readlink /proc/$p/cwd 2> /dev/null) in $W17|$W17/*) refuse busy "a ninja build runs in $(readlink /proc/$p/cwd) (pid $p)";; esac; done
  free=$(df --output=avail -B1G $WS/results | tail -1 | tr -d ' ')
  [ "${free:-0}" -ge $FREE_GB ] || refuse hard "only ${free} GB free on results/ (the floor is $FREE_GB GB)"
  [ "$(memav)" -ge $MEM_FLOOR_GB ] || refuse busy "MemAvailable $(memav) GB is under the $MEM_FLOOR_GB GB floor"
  [ $BP_OK = 1 ] && gate build_p3 PASS "engine-r26p0217s2 $P_SHA = $(head -1 $E2/SOURCE 2> /dev/null | cut -c1-140)" || gate build_p3 FAIL "engine-r26p0217s2 missing or not the recorded build (refused above)"
  n8=$(grep -c 'windows hold up to 8 rows' $CFGLOG_P 2> /dev/null)
  [ "${n8:-0}" -ge 1 ] && gate build8 PASS "the port: verify windows hold up to 8 rows" || gate build8 FAIL "the port's configure log does not say 8 rows ($CFGLOG_P)"
  bo=""; cc=$W17/build-r26/CMakeCache.txt   # (gate 2B's, the port's tree only: no MMQ option since v0.2.16, OWN_CPU_QUANT off)
  [ -f $cc ] || bo="$bo $cc missing;"
  ! grep -q '^STRATA_MMQ:' $cc 2> /dev/null || bo="$bo $cc: names STRATA_MMQ (not v0.2.17's default build);"
  grep -q '^STRATA_OWN_CPU_QUANT:BOOL=OFF$' $cc 2> /dev/null || bo="$bo $cc: not STRATA_OWN_CPU_QUANT:BOOL=OFF;"
  grep -q 'STRATA_OWN_CPU_QUANT=OFF' $E2/SOURCE 2> /dev/null || bo="$bo $E2/SOURCE does not name STRATA_OWN_CPU_QUANT=OFF;"
  [ -z "$bo" ] && gate buildopts PASS "the port's build: no STRATA_MMQ line and STRATA_OWN_CPU_QUANT:BOOL=OFF (the ggml-cpu pool), its SOURCE says so" || gate buildopts FAIL "${bo:1:400}"
  say "  files, engines (B $B_SHA, P3's $P_SHA, the scorer $E28_SHA), the tree and port_gap4.sh checked"
else
  [ "${MOCK_P_MISSING:-0}" = 1 ] && refuse hard "engine-r26p0217s2/strata is missing (mock)"
  P_SHA=${MOCK_P_SHA:-abcdefabcdef}
  gate build_p3 PASS "(mock) engine-r26p0217s2 $P_SHA"
  [ "${MOCK_BUILD8_FAIL:-0}" = 1 ] && gate build8 FAIL "(mock) the port's configure log does not say 8 rows" || gate build8 PASS "(mock) 8-row windows"
  [ "${MOCK_OWNQ_ON:-0}" = 1 ] && gate buildopts FAIL "(mock) strata-r26p0217/build-r26/CMakeCache.txt: not STRATA_OWN_CPU_QUANT:BOOL=OFF" || gate buildopts PASS "(mock) no MMQ, OWN_CPU_QUANT off"
fi
[ $DRY = 1 ] && [ -z "$P_SHA" ] && P_SHA=000000000000   # (the dry run's plan prints go on without the engine)
[ "$(gst build8)" = PASS ] || refuse hard "the port's configure log does not say 8-row windows"
[ "$(gst buildopts)" = PASS ] || refuse hard "the port's build is not v0.2.17's default no-MMQ build with STRATA_OWN_CPU_QUANT=OFF: $(grep '^buildopts ' $G | tail -1 | cut -d' ' -f3- | cut -c1-200)"
# -- the rules: selftest (stored and synthetic data, under OUTDIR or the dry run's scratch)
ST_=$O/selftest-rules; [ $DRY = 1 ] && ST_=$GD/scratch/selftest-dry
if [ $MOCK = 0 ] || [ "${MOCK_SELFTEST:-0}" = 1 ]; then
  gr selftest $ST_ > $O/selftest-rules.out 2>&1 || refuse hard "gate0217p3s_rules.py selftest failed ($(tail -1 $O/selftest-rules.out | cut -c1-160))"
  say "  $(tail -1 $O/selftest-rules.out)"; rm -rf $ST_
fi
# -- the configs (P3 = make_p3.py's output from P2; P2 = its recipe from 2A's P2), the pins on P3
MC=$(nice -n 19 $PY $MK make $CF --log-dir $LOGD ${SRC_S2A:+--src-s2a $SRC_S2A} ${SRC_S2:+--src-s2 $SRC_S2} ${SRC_P3:+--src-p3 $SRC_P3} $NOSHA --gate cfg --gates $G 8>&- 9>&- < /dev/null 2>&1 | tail -1); say "  $(echo "$MC" | cut -c1-400)"
gr pins ${SRC_P3:-$P3} --gate pins --gates $G | tee -a $S          # (the pins first: a cfg refusal still names them)
[ "$(gst cfg)" = PASS ] || refuse hard "the gate's configs do not check out: $(echo "$MC" | cut -c1-200)"
[ "$(gst pins)" = PASS ] || refuse hard "the port's pins are not in P3 (PINS3 with P3's values: the fork ON, STRATA_POOL_DEP=1 - and the 4 keys): $(grep '^pins ' $G | tail -1 | cut -d' ' -f3- | cut -c1-200)"
# -- the sampled harness: the selftests (real run only), derive of the spec copy, the arms, the render, the rule BEFORE any engine
mkdir -p $SQO; cp $SPEC $SQO/spec-in.json
if [ $DRY = 1 ]; then
  say "  (dry run: would run: $Q/sq.py selftest -> SELFTEST OK; sq_client.py selftest -> CLIENT SELFTEST OK; sq.py selftest-real --spec $SQO/spec-in.json -> SELFTEST-REAL OK - they write under work/r23/sampled-qwen/scratch, sq.py's own scratch)"
else
  for t in "$QE/sq.py selftest:SELFTEST OK" "$QE/sq_client.py selftest:CLIENT SELFTEST OK" "$QE/sq.py selftest-real --spec $SQO/spec-in.json:SELFTEST-REAL OK"; do
    cmd=${t%%:*}; want=${t#*:}; f=$O/selftest-$(basename ${cmd%% *})-$(echo "$cmd" | awk '{print $2}').out
    nice -n 19 $PY $cmd 8>&- 9>&- < /dev/null > $f 2>&1; rc=$?
    [ $rc = 0 ] && tail -1 $f | grep -qx "$want" || refuse hard "$(basename ${cmd%% *}) $(echo "$cmd" | awk '{print $2}') failed (rc $rc: $(tail -1 $f | cut -c1-120))"
    say "  $(basename ${cmd%% *}) $(echo "$cmd" | awk '{print $2}'): $(tail -1 $f)"
  done
fi
DV=$(sqr derive $SQO/spec-in.json $SQO 2>&1); DRC=$?
say "  sq.py derive: $(echo "$DV" | head -3 | tr '\n' ' ' | cut -c1-300)"
[ $DRC = 0 ] || refuse hard "sq.py derive refused the spec: $(echo "$DV" | sed -n 2p | cut -c1-200)"
for a in R1 X R2; do [ -s $SQO/cfg/$a.json ] || refuse hard "sq.py derive wrote no cfg/$a.json"; done
SC=$(nice -n 19 $PY $MK sampled $SQO ${SRC_P3:+--src-p3 $SRC_P3} --gate cfg_sampled --gates $G 8>&- 9>&- < /dev/null 2>&1 | tail -1); say "  $(echo "$SC" | cut -c1-300)"
[ "$(gst cfg_sampled)" = PASS ] || refuse hard "the sampled arms are not the daily's / P3's test forms: $(echo "$SC" | cut -c1-200)"
gr pins $SQO/cfg/X.json --gate pins_x --gates $G | tee -a $S          # (P3's test form as the gap serves it)
[ "$(gst pins_x)" = PASS ] || refuse hard "the sampled arm X (P3's test form + STRATA_DEBUG=1) lacks a pin: $(grep '^pins_x ' $G | tail -1 | cut -d' ' -f3- | cut -c1-200)"
if [ $MOCK = 1 ] && [ "${MOCK_RENDER_DIFF:-0}" = 1 ]; then gate render FAIL "(mock) RENDER FAILED: DIFFER: ['conv']"
else RD=$(gr render $SQO/spec-in.json --gate render --gates $G 2>&1 | tail -1); say "  $(echo "$RD" | cut -c1-300)"; fi
[ "$(gst render)" = PASS ] || refuse hard "the sampled prompts do not render to the same ids on the daily's and the port's server trees: $(grep '^render ' $G | tail -1 | cut -d' ' -f3- | cut -c1-200)"
sqr rule $SQO/spec.json > $SQO/rule.txt || refuse hard "sq.py rule failed"
[ -s $SQO/rule.txt ] || refuse hard "sq.py rule wrote nothing"
say "  the sampled rule frozen: sampled/rule.txt sha $(sha12 $SQO/rule.txt) (before any engine start)"
gr rules $O/rules.txt | sed 's/^/  /' | tee -a $S
say "  estimate: ~20 min with 8080 down (open 1, the sampled part 18 - 2A's measured - , the end 1); deadline $MAXM min for new steps after the gap opens; 8080 down $((MAXM + WORST_OVER)) min at most; the pre-gap selftests and checks ~3-5 min before it (8080 serving)"
if [ $DRY = 1 ]; then
  say "DRY RUN: would check that no other gap / test lock / model server but the daily ($B_SHA) / 8081 listener is there, the card map against nvidia-smi, that the kernel-log watcher runs, a kernel check, and the window for $((MAXM + WORST_OVER)) min"
  say "DRY RUN: the gap would now run:"
  say "  GAP_MAX_MIN=$((MAXM + WORST_OVER)) PG_MAY_START='gate0217p3s_rules.py window $((MAXM + WORST_OVER))' $KR/port_gap4.sh begin \"$HOLDTAG: ...\"; the watchdog (open past the deadline + $((WORST_OVER + 5)) min: one critical alert); the priority rule; deadline $MAXM min after it opens"
  for a in R1 X R2; do say "  2 sampled $a: with_server.sh $LP-sq$a $SQO/cfg/$a.json -- \"envcheck --ngpu 2 --pins && armenv --sha $([ $a = X ] && echo $P_SHA || echo $B_SHA) --dump && sq.py envcheck $SQO $a && sq_client.py http://127.0.0.1:8081 $SQO/$a\" (limit $([ $a = R2 ] && echo $SQ4_LIM || echo $SQ8_LIM) min); startline; fatal"; done
  say "    sq.py ids $SQO R1 X R2; ( $P $LIB/guard.py sq-score$LP -- sq.py score $SQO R1 X R2 --max-min <=25 ) & + sq.py envwatch JOB $SQO --kill + watchdog (+10) + run limit (+12); sq.py decide $SQO; gate0217p3s_rules.py sampled $O"
  say "  3 the lock sweep; $KR/port_gap4.sh end; kcheck; then (CPU, on sqX) patchtest.sh lossless, port0211_rules.py lost, gate0217p3s_rules.py startlines --env englog/sqX.env.json, gate0217p3s_rules.py decide $O; result.txt, NOTES.md, ntfy"
  say "DRY RUN done: $DRYREF refusal(s) would stop the real run now"
  exit 0
fi
# -- right before the gap: the busy checks again, the kernel, the window
preflight
if [ $MOCK = 0 ]; then
  [ -f $WS/tmp/r19/kwatch.pid ] && kill -0 "$(cat $WS/tmp/r19/kwatch.pid)" 2> /dev/null || refuse hard "the kernel-log watcher is not running"
  [ -e $KERR ] && refuse hard "a kernel-error marker is present (tmp/r19/KERNEL_ERROR): Karl clears kwatch"
  $LIB/kcheck.sh g3s-pre > /dev/null 8>&- 9>&- < /dev/null || refuse hard "a kernel check fails before the gap"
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
  $KR/port_gap4.sh begin "$HOLDTAG: the port's served config P3 - the sampled-distribution test against the daily (measurements only, nothing switches)" 8>&- 9>&- < /dev/null 2>&1 | tee -a $S; BRC=${PIPESTATUS[0]}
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
      && notify-send -a "Strata gaps" -u critical "v0.2.17 P3 sampled gate overrun" "the P3 sampled gate is still open $((WORST_OVER + 5)) min past its deadline (past its worst case): 8080 may be down" ) &   # (review LOW 3, 11-19)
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

# ---- 2 the sampled-distribution test (its served form; gate 2A's step 5)
if [ $KFAIL = 0 ] && prio "the sampled part"; then sampled_part; fi

# ---- 3 the lock sweep, the daily back, the decision
DOWN_WORK=$(( ($(date +%s) - T0) / 60 ))
say "the gap's work took $DOWN_WORK min (deadline $MAXM)"
kerr_check   # (a kernel error after the last step: kfail, and end_gap takes the kernel-error path - exit 3)
end_gap
DOWN=$(( ($(date +%s) - T0) / 60 ))
KA=ok; KWHY=""
[ -e $KERR ] && { KA=FAILED; KWHY="kwatch's marker appeared during port_gap4.sh end: $(head -c 120 $KERR | tr '\n' ' ')"; }
$LIB/kcheck.sh g3s-after > /dev/null 8>&- 9>&- < /dev/null || { KA=FAILED; KWHY="${KWHY:+$KWHY; }the kernel check after the daily came back failed (see kwatch.log)"; }
[ $KA = ok ] && gate kcheck_after PASS "the kernel check after the daily came back" || gate kcheck_after FAIL "$KWHY"
say "8080 was down for about $DOWN min; kernel check after the gap: $KA"
[ $KA = ok ] || alert "v0.2.17 P3 sampled gate: kernel error after the steps" "$KWHY; $(d8080); kwatch not cleared"
after_gap
RL=$(cat $O/result-line.txt 2> /dev/null || echo "decision missing - rerun gate0217p3s_rules.py decide")
if [ $KA != ok ]; then
  finish "KERNEL ERROR after the gap's steps ($KWHY) - $(d8080) ($DOWN min after the open), kwatch not cleared, nothing switched; the results: $RL" 3
fi
if [ $PRIO = 1 ]; then
  alert "v0.2.17 P3 sampled gate stopped" "open Qwen4 Flash weights were found during the gap: it ended early, the daily is back; the day-one work goes first"
  finish "STOPPED by the priority rule (Karl 11-09: day-one work first; $PRIOWHY); the daily back after $DOWN min, nothing switched; what ran: $RL" 8
fi
NT=$(printf '%s | %s | %s' "$(sed -n 1p $O/verdict.txt 2> /dev/null)" "$(sed -n 2p $O/verdict.txt 2> /dev/null)" "$(sed -n 3p $O/verdict.txt 2> /dev/null)")
note "v0.2.17 P3 sampled gate done" "$(echo "$NT" | cut -c1-160) (8080 back after $DOWN min; nothing switched)"   # (ntfy cuts at 160)
finish "DONE (measurements only, nothing switched; 8080 down $DOWN min; kernel check after: $KA): $RL" 0

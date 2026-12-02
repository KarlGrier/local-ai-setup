#!/bin/bash
# gap-gateocq.sh - 2026-11-30 (Karl 11-30 item 2; written at the desk by work/r26/gate-ocq/scratch/make_gateocq.py from the
# reviewed fixtures gate's driver, every change counted there; NOT RUN - only --dry-run and the --mock test): THE OWN_CPU_QUANT=ON
# EXACTNESS GATE ON P3's BASE. Karl 11-23: "It must be bit-exact against the current pool (fixtures + twin replay) ... If it isn't
# exact, it goes under the NLL + KL rule." The plan: results/r26/OCQ-PLAN-1130.md; the rule text: gateocq_rules.py's docstring.
# What changed from the fixtures gate's driver (below, its header as it was, renamed):
#   - two engines: OFF = engine-r26p0217rr (as before), ON = engine-r26p0217rr-ocq (results/r26/port/build-r26p0217rrocq.sh: the
#     same branch, head and tree, build-rr-ocq, OWN_CPU_QUANT ON in configure and cache) - each checked before the gap
#     (gates build_rr / buildopts_rr, build_rron / buildopts_rron); each arm's engine check pins ITS engine's sha (arm_sha: the
#     rules' `arms on` names the ON arms);
#   - the arms and the verdict are the rules': RECL -> FIX -> OFF OFFrep ON ONrep CTLmt FXoff FXon (required) -> ONmt (optional);
#     no fault arm; STRATA_IQ_MT_MIN=1 only on CTLmt / ONmt (the negative control), P3's STRATA_POOL_DEP=1 on every arm;
#   - the daily is P3 since 11-24 (engine-r26p0217s2 f078f2684360): B_SHA; the build unit build-r26p0217ocq is waited for.
# --- the original's header (the fixtures gate's driver):
# gap-gateocq.sh - r26 (written 2026-11-20 at the desk, NOT RUN; only --dry-run and the --mock test ran): THE FIXTURES GATE
# (rule (c), exact) ON THE PORT REBASED ONTO v0.2.17, IN THE TEST-ONLY mt MODE. Karl 11-20 ~13:05: "Fixtures: (c) exact, with the
# CPU pool forced onto the multi-row kernels (STRATA_IQ_MT_MIN=1) for the test only; the served config keeps upstream's rule.
# Rebase the record/replay branch onto v0.2.17 first and run it once there. All three must hold: the changed-rejected-rows twin
# byte-identical, the natural-rejection twin byte-identical, and the broken variant FAILS." Written from the reviewed
# work/r25/gate-0216fx/gap-gate0216fx.sh (run 2's form) by work/r26/gate-ocq/scratch/make_gateocq.py - every change counted
# there: the diagnostic engine engine-r26p0217rr (branch r26-port0217-rr = r26-port0217's head 351f41343 + the 5 rr commits, 44
# on v0.2.17); P2 = r26-port0217-s2.json (its recipe of 2A's P2) and PINS3 (the identity gate's lists); STRATA_IQ_MT_MIN=1 on
# EVERY arm (gateocq_rules.py envchk names it in each engine and its server; P2 itself keeps upstream's rule); fresh records
# on v0.2.17 (RECL and the fixtures made in this gap); the verdict = Karl's three conditions, each its own line. The r25 text
# below, renamed:
# THE PORT'S FIXTURES GATE (gate 2A's "speculative-path state fixtures", results/r25/STAGE2-PLAN-1119.md) UNDER KARL'S RULE (c) (11-19) with
# the coordinator's 11-20 decisions and the rr review's SHOULD 1 / SHOULD 2 / LOW 1. A CORRECTNESS GATE OF THE PORT'S ROLLBACK on
# the DIAGNOSTIC engine engine-r26p0217rr (branch r26-port0217-rr, 44 commits: the port + the window record / replay + the
# STRATA_WINDOW_FAULT injection built with -DSTRATA_DIAG_FAULTS=ON + the %.9g L lines + the X lines); never served. Gate 2B's
# driver (work/r25/gate-0216s2b/gap-gate0216s2b.sh, reviewed) copied, then changed: its machinery kept - the refusals before the
# gap, port_gap4.sh begin / end with PG_MAY_START = the working-window rule (KARL_NIGHT_1119-or-weekday, gate 2B's verbatim), the
# test lock, the kernel-error stop and kernel checks, the lock-fd rule (every child with 8>&- 9>&-), the priority rule, the
# watchdog past the worst case, the deadline, the per-run limits, the standing swap rule, the MemAvailable watch, the foreign-GPU
# check, the card map against nvidia-smi, the lock sweep, test_cleanup, the pid file, the signal trap, critical "Strata gaps"
# alerts, --dry-run, --mock - and its speed steps replaced by the fixtures' arms (gateocq_rules.py's docstring: the frozen
# rule text; fwfx.py: the record harness). MEASUREMENTS ONLY: 8080 stays the daily, nothing switches, nothing is built, no
# config of the served setup changes. Started by work/r26/gate-ocq/gate-start.sh (a user unit) as a snapshot copy; every
# path is absolute; no cd anywhere.
# Usage: gap-gateocq.sh [--dry-run | --mock]; any other argument: nothing runs (exit 2). One instance at a time
# (tmp/gateocq.driver.pid: a second one exits 9 before it touches anything).
#   0 BEFORE THE GAP (no GPU; 8080 untouched). It REFUSES (nothing changed) - exit 1 = busy (the starter retries), exit 6 =
#     a hard refusal (an alert), exit 8 = HELD by the priority rule (final, an alert) - unless:
#     - the working window holds for the whole run (gateocq_rules.py window = gate 2B's window_ok verbatim: Karl's
#       workwin.py may-start AND weekday 07:00-18:00, or Karl's 11-19 22:30 open night; the pre-gap estimate + the gap's worst
#       case now, the worst case again right before begin and inside begin as PG_MAY_START); the build units are inactive; the
#       research queue is not held by anyone else; THE PRIORITY RULE (afetch_rules.py priority; override
#       tmp/gateocq-priority-done, Karl's word only); the post-Phase-5 chain is not running; no other gap, no held test lock,
#       no model server but 8080's daily (153ce47d3ef0), nothing on 8081; nvidia-smi answers within 20 s and matches the card map;
#     - the files are there; engine-r26p0217rr = its SHA256 file = strata-r26p0217rr/build-rr/strata, SOURCE names "v0.2.17 + 44
#       commits (branch r26-port0217-rr HEAD)" at the worktree's HEAD now, 44 commits (HEAD = r26-port0217's head 351f41343 + the
#       5 rr commits), the tree clean; build-rr's configure log
#       says 8-row windows and STRATA_DIAG_FAULTS=ON, its CMakeCache.txt STRATA_DIAG_FAULTS:BOOL=ON / STRATA_OWN_CPU_QUANT:BOOL=OFF
#       and no STRATA_MMQ; the binary holds the fault line and the X line's format; port_gap4.sh knows the daily; no ninja in
#       the rr tree; >= 100 GB free; MemAvailable >= 12 GB;
#     - gateocq_rules.py's selftest (fwfx.py's inside it); `configs make` + check (every arm = P2's test form in the frozen
#       form + STRATA_IQ_MT_MIN=1 + its keys); the pins on r26-port0217-s2.json (PINS3, the identity gate's); the request plan
#       (confirm0213_rules.py plan: the
#       fallback set); the rules frozen into rules.txt;
#     - right before the gap: the busy checks again, the kernel-log watcher runs, no kernel-error marker, a kernel check, the
#       window again.
#   1 port_gap4.sh begin (GAP_MAX_MIN = the worst case, PG_MAY_START = the window); the engines gone and MemAvailable >= 40 GB
#     (120 s at most; engines still there: the gap ends, exit 5); PRE = the engine processes running as the gap opened (never
#     stopped by this gap); a kernel check; the watchdog; the priority rule again
#   2 RECL (the record, live) -> FIX (CPU: fwfx.py fixtures: FX, FXalt, CTLalt; all 7 forced rejections required - otherwise no
#     further GPU step) -> the replays FO CTL FX FXalt FXf FXbroken FXrep (required, in this order: the repeat at the end) ->
#     FXdf FXdb (optional INFO, only if their minimum fits after the required ones). A required step starts only if its minimum
#     AND every later required step's minimum fit before the deadline.
#   EVERY START (a fresh test server, with_server.sh): gateocq_rules.py envchk (the engine as configured, exactly - and
#     STRATA_IQ_MT_MIN=1 named in the engine and its server: the test-only mt mode), then
#     confirm_client.py --set fallback; test_cleanup; the engine-log slice; lines (the frozen form's and the arm's start lines,
#     the slot counts); the fatal lines; the watch (foreign GPU users, THE SWAP RULE - standing, Karl 10-26 / 10-27 -, the 12 GB
#     floor, the time limit), the client's rc, a kernel check. Then (CPU, nice 19) the record: rec_ (fwfx validate), fault_ (the
#     H line's fault key); a replay also fid_ (its own record = its source's windows), rows_ (review SHOULD 2: one L line of 8
#     ids and one X line for every row) and same_ (the client's ids = RECL's).
#   3 kerr_check; the gapend line; the lock sweep, port_gap4.sh end (the daily back), a kernel check; then (CPU, nice 19):
#     gateocq_rules.py twins (fwfx.py twin over det / ctl / fx / blind + the INFO pairs) and decide -> verdict.txt /
#     decision.txt / .json; result.txt, a NOTES.md line, a non-urgent ntfy note. NOTHING SWITCHES.
# The priority rule is checked again before each start: a find stops new steps, the decision is written on what ran and the gap
# ends cleanly (8080 back): exit 8 and an alert.
# TIME with 8080 down (MEASURED: the r25 run 2, 11-20 02:06-02:26, the same ten arms in the frozen form - every start 1:50, the
# ten in 18.5 min, 8080 down 19 min; the coupling gap 11-20, its mt starts FXmt / FXaltmt 1:55 each, +4 s for STRATA_IQ_MT_MIN=1):
# open ~1, 8 required starts ~2 each = ~16, the 2 optional ~4, the end ~1 -> ~18 min required, ~22 with the optional pair
# (the limits are r25's, budgeted at ~2.5 a start). Deadline
# GOCQ_MAX_MIN (default 32) minutes after the gap opens for any new step; WORST CASE 49 min with 8080 down (GAP_MAX_MIN): the
# deadline 32 + the longest overrun of a step started inside its minimum (6 - 3 = 3) + the lock sweep and port_gap4.sh end ~8 +
# the open's wait ~2 + ~4 slack (review 11-20 LOW 4: WORST_OVER 17, was 13 with none). The whole gap fits inside 07:00-18:00 of
# a weekday: begin no later than 17:11 (the window check refuses otherwise); the first check wants the pre-gap 5 min too (start
# by 17:06). Karl's 11-19 open night (KARL_NIGHT_1119 in gate 2B's rule, kept verbatim) is over: a weekday only.
# (review 11-20 LOW 3) A required arm that does not start - skipped at the deadline, or kept off by a foreign GPU user - ends the
# GPU steps at once: the result is already NOT AVAILABLE, so 8080 comes back without waiting for the rest.
# THE KERNEL-ERROR POLICY (Karl 11-09): any new Xid or kernel error (kwatch's tmp/r19/KERNEL_ERROR, polled every 2 s while a
# test engine runs: this gap's programs - and the running job's tree - are killed at once, and again at every poll while the
# marker exists; checked before every step; or a kernel check failing) stops the gap at once: the lock sweep, port_gap4.sh end
# (the daily back), a critical alert, the result "KERNEL ERROR during the gap - stopped at once, ...", exit 3. kwatch is NOT
# cleared.
# Exit 0 done, 1 busy (refused, nothing changed), 2 a bad argument, 3 a kernel error / kernel check failure, 4 port_gap4.sh end
# failed, 5 not run: engines still running after 8080 stopped, 6 hard refusal (alert), 7 stopped by a signal (alert), 8 the
# priority rule, 9 another instance runs.
# --dry-run: the pre-gap checks that read only (a refusal is printed and the plan goes on; the research-queue hold file is only
# tested for existence, never read), the rules' selftest, the configs, the pins, the request plan and the frozen rules (all
# under work/r26/gate-ocq/scratch/), then the plan of every command, printed; no lock, no GPU query, no kernel check, no
# port_gap4, no request to any port.
# --mock: (work/r26/gate-ocq/gap-mock-test.sh only) every tool a stub under work/r26/gate-ocq/scratch/mock (the engine's
# records come from fwfx.py's toy engine, steered by MOCK_*); the rules and fwfx.py run for real on them; never kills a real
# process, never queries the GPU (nvidia-smi is a stub), writes no NOTES.md / alert / ntfy.
set -u -o pipefail
exec 8>&- 9>&-     # no inherited lock descriptor reaches a child (this script holds none itself)
WS=/home/USER/ai-speed-testing/strata-compare
case ${1:-} in ""|--dry-run|--mock) ;; *) echo "usage: gap-gateocq.sh [--dry-run | --mock] (got '${1:-}'): nothing run"; exit 2;; esac
GD=$WS/work/r26/gate-ocq
DRY=0; [ "${1:-}" = --dry-run ] && DRY=1
MOCK=0; [ "${1:-}" = --mock ] && MOCK=1
M=$GD/scratch/mock
[ $MOCK = 1 ] && { [ -x $M/lib/with_server.sh ] || { echo "--mock needs work/r26/gate-ocq/gap-mock-test.sh's stubs"; exit 2; }; }
# ---- one instance at a time: before anything touches the output folder; the pid file is not inside it
PIDF=$WS/tmp/gateocq.driver.pid; [ $MOCK = 1 ] && PIDF=$M/driver.pid
alive_driver() { [ -n "$1" ] && kill -0 "$1" 2> /dev/null && tr '\0' ' ' < /proc/$1/cmdline 2> /dev/null | grep -q 'gap-gateocq'; }
if [ $DRY = 0 ]; then
  for try in 1 2; do
    ( set -o noclobber; echo $$ > $PIDF ) 2> /dev/null && break
    op=$(cat $PIDF 2> /dev/null)
    if alive_driver "$op"; then echo "another gap-gateocq.sh (pid $op) is running: not started, nothing touched"; exit 9; fi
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
[ $MOCK = 0 ] && unset WORKWIN_NOW WORKWIN_STATE GOCQ_NOW   # (the window's test overrides never reach a real run)
export PROMPT_DIR=$WS/bringup/out/r20a/prompts EVICT_GLOB="$WS/models/ISTA-GSQ-RCO/IQ3_S/*.gguf"
P=$WS/.venv/bin/python; PY="$P -I -B"
GR=$GD/gateocq_rules.py; FWFX=$GD/fwfx.py
AFR=$WS/work/r23/afetch-gap/afetch_rules.py
CRF=$WS/work/r23/confirm-0213/confirm0213_rules.py; CLIENT=$WS/work/r23/confirm-0213/confirm_client.py
KR=$WS/work/r22; LIB=$WS/bringup/lib
O=$WS/results/r26/gate-ocq; LOGD=$WS/logs/r26/gateocq
[ $DRY = 1 ] && { O=$GD/scratch/gate-dry; LOGD=$GD/scratch/gate-dry-logs; }
WRR=$WS/strata-r26p0217rr; ERR=$WS/engine-r26p0217rr; ERR_ON=$WS/engine-r26p0217rr-ocq   # (ocq) OFF and ON
BRANCH=r26-port0217-rr; NCOMMITS=44; P2HEAD=351f413439367c833b654a3f31d1b1a2fc8811ad; NRR=5   # (r26: the rr branch = r26-port0217's head + the 5 rr commits)
S2=$WS/results/r26/port0217/r26-port0217-s2.json; SRC_S2=""
CFGLOG_RR=$WS/results/r26/port0217rr/logs/build-rr-configure.log
CFGLOG_RRON=$WS/results/r26/port0217rrocq/logs/build-rr-ocq-configure.log   # (ocq) the ON build's configure log
SLOGDIR=$WS/bringup/out/logs
LOCKPID=$WS/tmp/port-gap.lockpid; HOLD=/home/USER/ai/deep-research/tmp/bench2.hold
NOTE=$WS/configs/usability/bin/ntfy-note.py
STATE=$WS/work/qwen4-kit/hfwatch/state.json; PRIO_DONE=$WS/tmp/gateocq-priority-done
SRVSH=$LIB/srv.sh; STOPMON=$WS/scripts/stopmon.sh
BUILD_UNITS="build-r26p0217ocq build-r26p0217rr build-r26p0217rr-tests build-r26p0217 build-r26p0217t build-v0217stock build-vision0217 build-r25p0216s2 build-r25p0216s2t build-r25p0216rr build-r25p0216rr-tests"
GGUF=$WS/models/ISTA-GSQ-RCO/IQ3_S/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_S-00001-of-00002.gguf; MTPRT=$WS/strata-v0115/mtp/rt
B_SHA=f078f2684360; R_SHA=""; R_SHA_ON=""   # (ocq) the daily is P3 since 11-24 (engine-r26p0217s2)
declare -A CARD=([5080]=GPU-UUID-RTX5080 [4060ti]=GPU-UUID-RTX4060TI)
HOLDTAG="OCQ exactness gate"
MAXM=${GOCQ_MAX_MIN:-32}; WORST_OVER=17; PRE_MIN=5   # (the pre-gap estimate: the selftest, the configs, the plan < 1 min + slack)
STEP_MIN=3; STEP_LIM=6; RW_S=2   # each start: its minimum to begin and its limit in min (~2-3x its expected ~2.5 min)
NVSMI_T=20; GPUCLEAR_N=12; GPUCLEAR_S=5; GW_S=5; KL_S=2; KGRACE_N=10; KGRACE_S=2; KTERM_S=10; MEM_FLOOR_GB=12; FREE_GB=100
ENGNAMES="strata strata-host"; LOCKF=$WS/tmp/gpu-test.lock
KERR=$WS/tmp/r19/KERNEL_ERROR   # kwatch's marker of a kernel error (never taken from the environment, never cleared here)
LP=gocq$(date +%m%d%H%M)
MOCKENV=""; NOSHA=""
if [ $MOCK = 1 ]; then   # every tool, folder and lock file under scratch/mock; the real s2 config and stored files are only read
  O=$M/out; LIB=$M/lib; KR=$M/kr; LOGD=$M/logs
  CLIENT=$M/clients/confirm_client.py; SLOGDIR=$M/slogs; LOCKPID=$M/lockpid
  HOLD=$M/hold; NOTE=$M/lib/ntfy-note.py; STATE=$M/state.json; PRIO_DONE=$M/gateocq-priority-done; SRVSH=$M/lib/srv.sh
  STOPMON=$M/lib/stopmon.sh; BUILD_UNITS="gocq-mock-no-such-unit"; KERR=$M/kernel_error; LOCKF=$M/gpu-test.lock
  ERR=$M/engines/engine-r26p0217rr; ERR_ON=$M/engines/engine-r26p0217rr-ocq
  SRC_S2=${MOCK_S2:-}   # (the real s2 config, read only; MOCK_S2: a bad copy)
  ENGNAMES=gocqmock-eng; MOCKENV=" --mock-env $M/engine-env.json"; NOSHA=--no-sha; RW_S=0.3
  NVSMI_T=1; GPUCLEAR_N=2; GPUCLEAR_S=1; GW_S=0.3; KL_S=0.3; KGRACE_N=3; KGRACE_S=0.2; KTERM_S=1
  export PATH=$M/bin:$PATH        # (nvidia-smi is a stub there)
  export WORKWIN_STATE=$M/ww.json WORKWIN_NOW="${MOCK_NOW:-2026-11-18 09:00}" GOCQ_NOW="${MOCK_NOW:-2026-11-18 09:00}"
fi
CF=$O/configs; S=$O/summary.txt; G=$O/gates.txt; EL=$O/englog; FG=$O/foreign; RQ=$O/req; RC=$O/rec; FW=$O/fw; LN=$O/lines
WSO=$O/with_server; PLAN=$O/reqplan.json
PREV=""
if [ $DRY = 0 ] && [ $MOCK = 0 ] && [ -n "$(find $EL $RQ $RC $FG -mindepth 1 -print -quit 2> /dev/null; ls $O/t0.txt 2> /dev/null)" ]; then
  # (only what a gap writes counts: a refused attempt leaves configs/, the plan and empty folders, which are rewritten)
  PREV=$O-prev-$(date +%m%d-%H%M%S); mv $O $PREV                                 # the rules judge only this attempt's files
fi
[ $DRY = 1 ] && rm -rf $O $LOGD
[ $MOCK = 1 ] && rm -rf $O
mkdir -p $O $CF $EL $FG $RQ $RC $FW $LN $WSO $LOGD
[ $DRY = 0 ] && [ $MOCK = 0 ] && mkdir -p $WS/tmp/r26 $WS/logs/r26
say() { echo "=== $(date '+%F %T') $*" | tee -a $S; }
gate() { echo "$1 $2 ${*:3} [gocq $(date '+%m-%d %H:%M')]" >> $G; say "  gate $*"; }
gst() { grep "^$1 " $G 2> /dev/null | tail -1 | cut -d' ' -f2; }   # a gate's last status ("" = not written)
gr() { nice -n 19 $PY $GR "$@" 8>&- 9>&- < /dev/null; }          # gateocq_rules.py (CPU only)
fx() { nice -n 19 $PY $FWFX "$@" 8>&- 9>&- < /dev/null; }        # fwfx.py (CPU only)
afr() { nice -n 19 $PY $AFR "$@" 8>&- 9>&- < /dev/null; }        # afetch_rules.py (its priority rule)
mocked() { [ $DRY = 1 ] || [ $MOCK = 1 ]; }
alert() { mocked && { say "(dry run / mock: would alert: $1 - $2)"; return 0; }; notify-send -a "Strata gaps" -u critical "$1" "$2" 2> /dev/null || true; }
note() { mocked && { say "(dry run / mock: would send the ntfy note: $1 - $2)"; return 0; }; $NOTE "$1" "$2" >> $S 2>&1 8>&- 9>&- < /dev/null || say "(the ntfy note did not go out)"; }
notes_line() { mocked && { say "(dry run / mock: would add to NOTES.md: $1)"; return 0; }; printf -- '- %s OCQ EXACTNESS GATE (OWN_CPU_QUANT=ON vs OFF; work/r26/gate-ocq/gap-gateocq.sh, results/r26/gate-ocq/): %s\n' "$(date '+%m-%d %H:%M')" "$1" >> $WS/NOTES.md; }
KFAIL=0; PRIO=0; GAPOPEN=0; ENDING=0; T0=$(date +%s); DEADLINE=$(( T0 + MAXM * 60 )); WDG=""; KILLED=0; JP=""
PRE=""; T0T=0; CLK=$(getconf CLK_TCK)   # T0T = the gap's open in clock ticks since boot (the processes' start ticks: the same clock)
kc() { $LIB/kcheck.sh "gocq-$1" > /dev/null 8>&- 9>&- < /dev/null || { say "KERNEL CHECK FAILED after $1"; KFAIL=1; gate kfail FAIL "after $1"; return 1; }; }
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
ours() { case "$1" in $ERR/*|$ERR_ON/*) return 0;; esac; return 1; }   # (ocq, run-1 fix 11-30: the ON engine is this gap's too)   # this gap's binary (the diagnostic engine; never the daily's)
uptk() { awk -v c=$CLK '{printf "%d", $1 * c}' /proc/uptime; }
ptick() { local s; s=$(cat /proc/$1/stat 2> /dev/null) || { echo 0; return 0; }; s=${s##*) }; set -- $s; echo ${20}; }
our_exe_pids() { find /proc/[0-9]*/exe -maxdepth 0 \( -lname "$ERR/*" -o -lname "$ERR_ON/*" \) 2> /dev/null | cut -d/ -f3 | sort -un; }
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
  hits=$( { tail -c +$((off + 1)) $L 2> /dev/null; [ -n "$sl" ] && cat $sl; } | grep -c -E "fatal GPU error|no progress for [0-9]+ s during a request|the engine had stopped \(exit code|became non-finite")
  [ "$hits" = 0 ] || gate $1 FAIL "$hits line(s): fatal GPU error / stall / engine restart / non-finite ($L from byte $off; $sl)"
}
foreign() {   # GPU users that are not this gap's: an engine process (exact names) or an NVIDIA compute process holding >= 512
  # MiB (or an unknown amount) that is not one of this gap's own programs (ours_new); nvidia-smi not answering within NVSMI_T s =
  # "not clear". (--mock: nvidia-smi is the stub)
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
  mkdir $O/kerr.seen.d 2> /dev/null && echo "kstop INFO a kernel-error marker seen during ${1:-a step} [gocq $(date '+%m-%d %H:%M:%S')]" >> $G
  [ $ENDING = 0 ] || return 0   # (never during port_gap4.sh end)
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
kloop() {   # kloop FLAG: every KL_S s the kernel poll AND THE STANDING SWAP STREAKS (Karl 10-26 / 10-27, work/ds41/tune/tunearm.sh
  # swapcheck): swap-ins in 5 samples in a row while swap use is not falling, >= 4 MB in the streak -> FAIL; swap-outs in 5
  # samples in a row, >= 4 MB, after the step's first swap-out episode -> FAIL; the first episode is logged only
  local tg=$(basename ${1%.watching}) f=${1%.watching} i0 o0 i1 o1 si so sw sp=0 busy=0 busyp=0 qo=99 nb=0 ob=0 obp=0 why
  read i0 o0 <<< "$(swp)"; sp=$(swused)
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
  # time limit = timeout_NAME FAIL - each leaves the start out (named)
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
  [ -n "$(gst priority_override)" ] || { gate priority_override INFO "$(echo "$1" | tail -1 | cut -c1-300)"; say "  THE PRIORITY HOLD IS OVERRIDDEN (tmp/gateocq-priority-done): the gap goes on"; };; esac; }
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
       say "(the priority check before $1 could not read the watch state - going on; it reads it again before the next start)"
       return 0;;
  esac
}

# ---------------------------------------------------------------- one test server, one arm
src_of() { nice -n 19 $P -I -B -c "import importlib.util as u; s = u.spec_from_file_location('r', '$GR'); m = u.module_from_spec(s); s.loader.exec_module(m); src, f, r = m.ARM['$1']; print(m.source_path('$O', src) if src else '', f or '')" 8>&- 9>&- < /dev/null; }
srvrun() {   # srvrun TAG LIMIT_MIN: a fresh test server of the arm's config (with_server.sh: cold page cache, the memory guard, the
  # shared test lock; PAID_SEARCH_KIND=test, no run id: 0 paid calls), its engine checked as it serves (envchk: exactly the
  # config), then confirm_client.py --set fallback; test_cleanup (a leftover voids the start); the engine-log slice ->
  # englog/TAG.englog; lines (the frozen form's and the arm's start lines, the slot counts), the fatal lines, the client chain's
  # rc, the VmSwap / MemAvailable watch, a kernel check; then the record's own checks (CPU). 1 = not started
  local tag=$1 lim=$2 cfg=$CF/$1.json lab=$LP-$1 L off exe eo=$EL/$1.englog rcl rcn src flt
  ok_to_go || { say "skipped $tag (the deadline, a kernel check or the priority rule)"; gate skip_$tag INFO "skipped (deadline / kernel / priority)"; return 1; }
  prio "the start $tag" || { gate skip_$tag INFO "skipped (the priority rule)"; return 1; }
  gpu_clear $tag || { say "$tag NOT started (a foreign GPU user, or nvidia-smi not answering)"; return 1; }
  exe=$(exe_of $cfg); L=$(elog $cfg); mkdir -p $(dirname $L); touch $L; off=$(stat -c %s $L)
  rm -f $RC/$tag.wrec; rm -rf $RQ/$tag
  say "server $lab ($(basename $cfg))"
  # (the job in the background, JP set before the watch starts: a kernel error stops its whole tree at once)
  ( env PAID_SEARCH_KIND=test $LIB/with_server.sh $lab $cfg -- "$PY $GR envchk $exe $cfg --sha $(arm_sha $tag) --gate env_$tag --gates $G$MOCKENV && $PY $CLIENT http://127.0.0.1:8081 $RQ/$tag --plan $PLAN --set fallback --label $lab --elog-base $off; echo \"$tag chain rc \$?\"" 8>&- 9>&- < /dev/null > $WSO/$tag.txt 2>&1 ) &
  JP=$!
  wstart $tag
  rwstart $JP $lim $tag
  wait $JP; JP=""
  rwstop
  kerr_check   # (a kernel error during the run: kfail is written before this start's own gates - they are "seen at the stop")
  grep -E "engine pid [0-9]+:|ENGINE OK|ENGINE CHECK|ready|exited|refus|Error|GUARD|Traceback|chain rc|WARNING|done:" $WSO/$tag.txt | cut -c1-300 | tee -a $S
  wstop $tag
  test_cleanup $lab || gate void_$tag FAIL "the run left $CLEANED behind (stopped) - the start is left out"
  tail -c +$((off + 1)) $L > $eo
  fatalchk fatal_$tag $L $off $lab
  # (the start lines only when the start served: env_TAG is written by the chain, which with_server.sh runs after srv.sh said ready)
  [ -n "$(gst env_$tag)" ] && gr lines $tag $cfg $eo $(slog $lab) --facts $LN/$tag.json --gate line_$tag --gates $G | tee -a $S
  rcl=$(grep -o "$tag chain rc [0-9]*" $WSO/$tag.txt | tail -1); rcn=${rcl##* }
  gate start_$tag INFO "${rcl:-no rc line}; $(nrecs $RQ/$tag/rec.jsonl) client record(s)"
  [ -n "$rcl" ] && [ "$rcn" = 0 ] || gate rc_$tag FAIL "the client chain $([ -n "$rcl" ] && echo "ended rc $rcn" || echo 'wrote no rc line (the server did not start, or the run was stopped)') - the start is left out"
  kc $tag
  # the record (CPU): its form, its H line's fault key; a replay's fidelity, its rows (SHOULD 2: K=8 L + X for every row), its ids
  read src flt <<< "$(src_of $tag)"
  if [ -s $RC/$tag.wrec ]; then
    fx validate $RC/$tag.wrec --json $RC/$tag.counts.json --gate rec_$tag --gates $G | sed 's/^/  /' | tee -a $S
    fx fault $RC/$tag.wrec ${flt:+--want $flt} --gate fault_$tag --gates $G | sed 's/^/  /' | tee -a $S
    if [ -n "$src" ]; then
      fx fidelity $src $RC/$tag.wrec --gate fid_$tag --gates $G | sed 's/^/  /' | tee -a $S
      fx rows $RC/$tag.wrec --k 8 --gate rows_$tag --gates $G | sed 's/^/  /' | tee -a $S
      gr samework $O $tag --gate same_$tag --gates $G | sed 's/^/  /' | tee -a $S
    fi
  else
    gate rec_$tag FAIL "no record written ($RC/$tag.wrec missing or empty)"
  fi
  return 0
}
astep() {   # astep TAG REST_MIN: one arm, if its minimum and REST_MIN more (the later required steps' minimums) fit before the deadline
  local t=$1 rest=$2
  fits $(( STEP_MIN + rest )) || { say "skipped $t (under $STEP_MIN + $rest min to the deadline, a kernel check or the priority rule)"; gate skip_$t INFO "the deadline: $(( $(left) / 60 )) min left, $STEP_MIN + $rest needed"; return 0; }
  srvrun $t $STEP_LIM || true
}

# ---------------------------------------------------------------- refusals, the signal trap, the end
DRYREF=0
refuse() {   # refuse busy|hard WHY - before the gap, nothing changed. busy: exit 1 (the starter retries); hard: an alert, exit 6
  if [ $DRY = 1 ]; then DRYREF=$((DRYREF + 1)); say "DRY RUN: the real run would REFUSE ($1) here: $2"; return 1; fi
  echo "not started ($1): $2 - nothing changed" > $O/result.txt
  say "NOT STARTED ($1): $2 - nothing changed"
  if [ "$1" = hard ]; then
    notes_line "not started: $2 - nothing changed"
    alert "OCQ exactness gate not started" "$(echo "$2" | cut -c1-120); nothing changed"; exit 6
  fi
  exit 1
}
hold() {   # the priority rule before the gap: final (exit 8), an alert, nothing changed
  if [ $DRY = 1 ]; then DRYREF=$((DRYREF + 1)); say "DRY RUN: the real run would be HELD by the priority rule here: $1"; return 1; fi
  echo "HELD by the priority rule (Karl 11-09), before the gap: $1 - nothing changed; the day-one work goes first (override: tmp/gateocq-priority-done with a dated reason line, only on Karl's word)" > $O/result.txt
  say "HELD (priority rule): $1 - nothing changed"
  notes_line "HELD by the priority rule before the gap: $1 - nothing changed; day-one work first"
  alert "OCQ exactness gate held" "open Qwen4 Flash weights were found: the day-one work goes first; the gap did not start"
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
    st="the gap had already closed (port_gap4.sh end had run; the stop came during the CPU checks after it - rerun gateocq_rules.py twins and decide)"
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
  alert "OCQ exactness gate interrupted" "the driver was stopped; $( [ $ENDING = 1 ] && echo 'during the end: check 8080 before anything else' || { [ $GAPOPEN = 1 ] && echo 'the gap may still be open' || { grep -q '^gapend ' $G 2> /dev/null && echo 'the gap had already closed' || echo 'the gap was not open'; }; }); $l80"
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
after_gap() {   # CPU only, nice 19, after the end: the twin pairs, the decision
  [ $MOCK = 1 ] && [ -n "${MOCK_AFTER_SLEEP:-}" ] && { say "(mock) after_gap sleeps $MOCK_AFTER_SLEEP s"; sleep $MOCK_AFTER_SLEEP; }
  gr twins $O | sed 's/^/  twins: /' | tee -a $S > /dev/null
  grep '^twin_' $G | cut -c1-300 | sed 's/^/  /' | tee -a $S > /dev/null
  gr decide $O --quiet > $O/decide.out 2>&1 || say "gateocq_rules.py decide failed - rerun it by hand ($PY $GR decide $O): $(tail -1 $O/decide.out)"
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
      alert "OCQ exactness gate stopped: kernel error" "a kernel error during the fixtures gate; it stopped at once; $(d8080); kwatch not cleared"
    else   # (ENDING stays 1: end has run and failed; no second end, no cleanup)
      alert "OCQ exactness gate: kernel error, 8080 not back" "a kernel error during the fixtures gate and port_gap4 end failed: 8080 and the research queue need a look"
    fi
    after_gap
    finish "KERNEL ERROR during the gap - stopped at once, $([ $GAPOPEN = 0 ] && d8080 || echo '8080 NOT back (port_gap4.sh end failed)'); kwatch not cleared; partial results in decision.txt: $(cat $O/result-line.txt 2> /dev/null)" 3
  fi
  lock_sweep
  say "port_gap4.sh end: the daily back on 8080 - nothing switched"
  ENDING=1
  if ! $KR/port_gap4.sh end 8>&- 9>&- < /dev/null 2>&1 | tee -a $S; then
    say "port_gap4.sh end FAILED: 8080 and the research queue need a look"
    alert "OCQ exactness gate: 8080 not back" "port_gap4 end failed after the fixtures gate; 8080 and the research queue need a look"
    after_gap
    finish "port_gap4.sh end FAILED - 8080 and the research queue need a look; the results are in decision.txt: $(cat $O/result-line.txt 2> /dev/null)" 4
  fi
  ENDING=0; GAPOPEN=0
}
ww_check() {   # ww_check MINUTES: Karl's working window AND weekday 07:00-18:00 (or Karl's 11-19 22:30 open night) for MINUTES from now; no = busy
  local out rc
  out=$(gr window $1 2>&1); rc=$?
  say "  $(echo "$out" | tail -1 | cut -c1-300)"
  [ $rc = 0 ] && return 0
  refuse busy "$(echo "$out" | tail -1 | cut -c1-200)"
}

# ================================================================ 0 before the gap (no GPU; 8080 untouched)
: > $G
[ -n "$PREV" ] && say "an earlier attempt's outputs moved to $PREV"
say "OCQ EXACTNESS GATE (work/r26/gate-ocq/gap-gateocq.sh; Karl 11-23 / 11-30): the CPU pool built OWN_CPU_QUANT=OFF (engine-r26p0217rr) and ON (engine-r26p0217rr-ocq) on the record / replay diag engines in the fixtures' frozen form with P3's STRATA_POOL_DEP=1; the served rule except the control arms (STRATA_IQ_MT_MIN=1 on CTLmt / ONmt); nothing switches"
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
  preflight   # (the cheap busy checks before the pre-gap work; again right before the gap opens)
fi
# -- the build, the engine, the tree, the files (a missing engine is a refusal, never a crash)
HNOW=$(git -C $WRR rev-parse HEAD 2> /dev/null)
if [ $MOCK = 0 ]; then
  for f in $GR $FWFX $GD/gate-start.sh $AFR $CRF $CLIENT $WS/work/r24/gaps/fw_harness.py $WS/work/r24/gaps/r24_rules.py \
           $WS/work/r25/gate-0216s2b/gate0216s2b_rules.py $WS/work/r26/gate-0217id/gate0217id_rules.py $WS/work/r26/gate-0217id/make_configs0217id.py \
           $WS/work/r23/switch-gap/switch_rules.py $WS/work/r23/sampled-qwen/sq.py \
           $WS/work/r23/switch-gap/c2_client.py $KR/port_gap4.sh $LIB/with_server.sh $LIB/kcheck.sh $SRVSH $STOPMON $NOTE \
           $WS/strata-r26p0217/terminal/serve/server.py $S2 $WS/results/r25/port0216/r25-port0216-s2.json $GGUF $WS/work/r24/schedule/workwin.py; do
    [ -f $f ] || refuse hard "missing: $f"
  done
  [ -d $MTPRT ] || refuse hard "missing the MTP folder $MTPRT"
  BR_OK=1   # (a refusal in the dry run goes on: the build gate then says FAIL)
  if [ ! -x $ERR/strata ]; then BR_OK=0; refuse hard "engine-r26p0217rr/strata is missing (not built yet: results/r26/port/build-r26p0217rr.sh engine)"
  else
    R_SHA=$(sha12 $ERR/strata)
    if [ "$(cut -c1-12 $ERR/SHA256 2> /dev/null)" != "$R_SHA" ] || [ "$(sha12 $WRR/build-rr/strata 2> /dev/null)" != "$R_SHA" ] \
       || [ -z "$HNOW" ] || ! grep -q "^v0.2.17 + $NCOMMITS commits (branch $BRANCH $HNOW" $ERR/SOURCE 2> /dev/null \
       || [ "$(git -C $WRR rev-list --count v0.2.17..HEAD 2> /dev/null)" != "$NCOMMITS" ] \
       || ! git -C $WRR merge-base --is-ancestor $P2HEAD HEAD 2> /dev/null || [ "$(git -C $WRR rev-list --count $P2HEAD..HEAD 2> /dev/null)" != "$NRR" ]; then
      BR_OK=0; refuse hard "engine-r26p0217rr is not the recorded build of $BRANCH ${HNOW:0:12} ($R_SHA: its SHA256 file, strata-r26p0217rr/build-rr/strata, SOURCE 'v0.2.17 + $NCOMMITS commits (branch $BRANCH HEAD', HEAD = r26-port0217 ${P2HEAD:0:9} + $NRR rr commits)"
    fi
  fi
  [ -z "$(GIT_OPTIONAL_LOCKS=0 git -C $WRR status --porcelain --untracked-files=no 2> /dev/null)" ] || { BR_OK=0; refuse hard "strata-r26p0217rr is dirty"; }
  grep -qE "^SERVED_KNOWN=\"[^\"]*$B_SHA" $KR/port_gap4.sh || refuse hard "work/r22/port_gap4.sh does not know the daily's engine $B_SHA"
  for p in $(pgrep -x ninja); do case $(readlink /proc/$p/cwd 2> /dev/null) in $WRR|$WRR/*) refuse busy "a ninja build runs in $(readlink /proc/$p/cwd) (pid $p)";; esac; done
  free=$(df --output=avail -B1G $WS/results | tail -1 | tr -d ' ')
  [ "${free:-0}" -ge $FREE_GB ] || refuse hard "only ${free} GB free on results/ (the floor is $FREE_GB GB)"
  [ "$(memav)" -ge $MEM_FLOOR_GB ] || refuse busy "MemAvailable $(memav) GB is under the $MEM_FLOOR_GB GB floor"
  [ $BR_OK = 1 ] && gate build_rr PASS "engine-r26p0217rr $R_SHA = r26-port0217 ${P2HEAD:0:9} + $NRR rr commits: $(head -1 $ERR/SOURCE 2> /dev/null | cut -c1-160)" || gate build_rr FAIL "engine-r26p0217rr missing or not the recorded build (refused above)"
  bo=""; cc=$WRR/build-rr/CMakeCache.txt
  grep -q 'windows hold up to 8 rows' $CFGLOG_RR 2> /dev/null || bo="$bo $CFGLOG_RR does not say 8-row windows;"
  grep -q 'STRATA_DIAG_FAULTS=ON' $CFGLOG_RR 2> /dev/null || bo="$bo $CFGLOG_RR does not say STRATA_DIAG_FAULTS=ON;"
  [ -f $cc ] || bo="$bo $cc missing;"
  grep -q '^STRATA_DIAG_FAULTS:BOOL=ON$' $cc 2> /dev/null || bo="$bo $cc: not STRATA_DIAG_FAULTS:BOOL=ON;"
  grep -q '^STRATA_OWN_CPU_QUANT:BOOL=OFF$' $cc 2> /dev/null || bo="$bo $cc: not STRATA_OWN_CPU_QUANT:BOOL=OFF;"
  grep -a -q -F 'native experts: ggml-cpu has no dot' $ERR/strata 2> /dev/null && ! grep -a -q -F 'native experts: the quant layer has no dot' $ERR/strata 2> /dev/null || bo="$bo the OFF binary does not hold ggml-cpu's pool (or holds the quant layer's);"   # (ocq, review 11-30 LOW 2)
  ! grep -q '^STRATA_MMQ:' $cc 2> /dev/null || bo="$bo $cc: names STRATA_MMQ;"
  grep -a -q -F 'STRATA_WINDOW_FAULT=%s: DIAGNOSTIC FAULT INJECTION' $ERR/strata 2> /dev/null || bo="$bo the binary holds no fault start line;"
  grep -a -q -F 'X %' $ERR/strata 2> /dev/null && grep -a -q -F ' %d:%.9g' $ERR/strata 2> /dev/null || bo="$bo the binary holds no X / %.9g L line format;"
  [ -z "$bo" ] && gate buildopts_rr PASS "build-rr: 8-row windows, STRATA_DIAG_FAULTS=ON (configure + cache), OWN_CPU_QUANT off, no MMQ; the binary holds the fault line and the X / %.9g formats" || gate buildopts_rr FAIL "${bo:1:400}"
  # (ocq) the ON build: the same branch, head and tree; its own build tree build-rr-ocq; OWN_CPU_QUANT ON (configure + cache)
  BRON_OK=1
  if [ ! -x $ERR_ON/strata ]; then BRON_OK=0; refuse hard "engine-r26p0217rr-ocq/strata is missing (not built yet: results/r26/port/build-r26p0217rrocq.sh engine)"
  else
    R_SHA_ON=$(sha12 $ERR_ON/strata)
    if [ "$(cut -c1-12 $ERR_ON/SHA256 2> /dev/null)" != "$R_SHA_ON" ] || [ "$(sha12 $WRR/build-rr-ocq/strata 2> /dev/null)" != "$R_SHA_ON" ] \
       || [ -z "$HNOW" ] || ! grep -q "^v0.2.17 + $NCOMMITS commits (branch $BRANCH $HNOW" $ERR_ON/SOURCE 2> /dev/null \
       || ! grep -q 'STRATA_OWN_CPU_QUANT=ON' $ERR_ON/SOURCE 2> /dev/null || [ "$R_SHA_ON" = "$R_SHA" ]; then
      BRON_OK=0; refuse hard "engine-r26p0217rr-ocq is not the recorded ON build of $BRANCH ${HNOW:0:12} ($R_SHA_ON: its SHA256 file, strata-r26p0217rr/build-rr-ocq/strata, SOURCE 'v0.2.17 + $NCOMMITS commits (branch $BRANCH HEAD' and STRATA_OWN_CPU_QUANT=ON, a binary other than OFF's $R_SHA)"
    fi
  fi
  [ $BRON_OK = 1 ] && gate build_rron PASS "engine-r26p0217rr-ocq $R_SHA_ON (OWN_CPU_QUANT=ON) = the same tree as OFF's $R_SHA: $(head -1 $ERR_ON/SOURCE 2> /dev/null | cut -c1-160)" || gate build_rron FAIL "engine-r26p0217rr-ocq missing or not the recorded ON build"
  bo=""; cc=$WRR/build-rr-ocq/CMakeCache.txt
  grep -q 'windows hold up to 8 rows' $CFGLOG_RRON 2> /dev/null || bo="$bo $CFGLOG_RRON does not say 8-row windows;"
  grep -q 'STRATA_DIAG_FAULTS=ON' $CFGLOG_RRON 2> /dev/null || bo="$bo $CFGLOG_RRON does not say STRATA_DIAG_FAULTS=ON;"
  [ -f $cc ] || bo="$bo $cc missing;"
  grep -q '^STRATA_DIAG_FAULTS:BOOL=ON$' $cc 2> /dev/null || bo="$bo $cc: not STRATA_DIAG_FAULTS:BOOL=ON;"
  grep -q '^STRATA_OWN_CPU_QUANT:BOOL=ON$' $cc 2> /dev/null || bo="$bo $cc: not STRATA_OWN_CPU_QUANT:BOOL=ON;"
  ! grep -q '^STRATA_MMQ:' $cc 2> /dev/null || bo="$bo $cc: names STRATA_MMQ;"
  grep -a -q -F 'native experts: the quant layer has no dot' $ERR_ON/strata 2> /dev/null && ! grep -a -q -F 'native experts: ggml-cpu has no dot' $ERR_ON/strata 2> /dev/null || bo="$bo the ON binary does not hold the quant layer's pool (or holds ggml-cpu's);"   # (review 11-30 LOW 2)
  grep -q '^100% tests passed, 0 tests failed out of 3$' $WS/results/r26/port0217rrocq/wrtest.log 2> /dev/null || bo="$bo the ON engine's window tests have not passed (results/r26/port0217rrocq/wrtest.log);"   # (review 11-30 LOW 4)
  grep -a -q -F 'X %' $ERR_ON/strata 2> /dev/null && grep -a -q -F ' %d:%.9g' $ERR_ON/strata 2> /dev/null || bo="$bo the ON binary holds no X / %.9g L line format;"
  [ -z "$bo" ] && gate buildopts_rron PASS "build-rr-ocq: 8-row windows, STRATA_DIAG_FAULTS=ON, OWN_CPU_QUANT ON (configure + cache), no MMQ; the X / %.9g formats" || gate buildopts_rron FAIL "${bo:1:400}"
  say "  files, the engine ($R_SHA), the tree and port_gap4.sh checked"
else
  [ "${MOCK_R_MISSING:-0}" = 1 ] && refuse hard "engine-r26p0217rr/strata is missing (mock)"
  R_SHA=${MOCK_R_SHA:-abcdefabcdef}
  gate build_rr PASS "(mock) engine-r26p0217rr $R_SHA"
  R_SHA_ON=${MOCK_R_SHA_ON:-fedcbafedcba}
  [ "${MOCK_RON_MISSING:-0}" = 1 ] && refuse hard "engine-r26p0217rr-ocq/strata is missing (mock)"
  gate build_rron PASS "(mock) engine-r26p0217rr-ocq $R_SHA_ON"
  [ "${MOCK_RON_OFF:-0}" = 1 ] && gate buildopts_rron FAIL "(mock) build-rr-ocq: not STRATA_OWN_CPU_QUANT:BOOL=ON" || gate buildopts_rron PASS "(mock) OWN_CPU_QUANT ON"
  [ "${MOCK_NOFAULTS:-0}" = 1 ] && gate buildopts_rr FAIL "(mock) build-rr-configure.log does not say STRATA_DIAG_FAULTS=ON" || gate buildopts_rr PASS "(mock) 8-row windows, STRATA_DIAG_FAULTS=ON"
fi
[ $DRY = 1 ] && [ -z "$R_SHA" ] && R_SHA=000000000000   # (the dry run's plan prints go on without the engine)
[ $DRY = 1 ] && [ -z "$R_SHA_ON" ] && R_SHA_ON=111111111111
[ "$(gst buildopts_rr)" = PASS ] || refuse hard "build-rr is not the diagnostic build (STRATA_DIAG_FAULTS=ON, 8 rows, OWN_CPU_QUANT off, the fault / X formats in the binary): $(grep '^buildopts_rr ' $G | tail -1 | cut -d' ' -f3- | cut -c1-200)"
{ [ "$(gst build_rron)" = PASS ] && [ "$(gst buildopts_rron)" = PASS ]; } || refuse hard "the ON build is not the recorded OWN_CPU_QUANT=ON diag build (build_rron $(gst build_rron), buildopts_rron $(gst buildopts_rron)): $(grep '^buildopts_rron ' $G | tail -1 | cut -d' ' -f3- | cut -c1-200)"
# -- the rules: selftest (stored and synthetic data, under OUTDIR or the dry run's scratch)
ST_=$GD/scratch/selftest-run; [ $DRY = 1 ] && ST_=$GD/scratch/selftest-dry
if [ $MOCK = 0 ] || [ "${MOCK_SELFTEST:-0}" = 1 ]; then
  rm -rf $ST_; gr selftest $ST_ > $O/selftest-rules.out 2>&1 || refuse hard "gateocq_rules.py selftest failed ($(tail -1 $O/selftest-rules.out | cut -c1-160))"
  say "  $(tail -1 $O/selftest-rules.out)"; rm -rf $ST_
fi
# -- the configs (every arm = P2's test form in the frozen form + its keys), the pins on the s2 file, the plan, the frozen rules
MC=$(gr configs make $CF --out $O --log-dir $LOGD ${SRC_S2:+--src-s2 $SRC_S2} $NOSHA --gate cfg --gates $G 2>&1 | tail -1); say "  $(echo "$MC" | cut -c1-400)"
gr pins ${SRC_S2:-$S2} --gate pins --gates $G | tee -a $S
[ "$(gst cfg)" = PASS ] || refuse hard "the gate's configs do not check out: $(echo "$MC" | cut -c1-200)"
[ "$(gst pins)" = PASS ] || refuse hard "the port's pins are not in P2 (PINS3, the identity gate's): $(grep '^pins ' $G | tail -1 | cut -d' ' -f3- | cut -c1-200)"
if [ $MOCK = 1 ]; then cp $M/reqplan.json $PLAN; gate reqplan PASS "(mock) the fallback set"
else RP=$(nice -n 19 $PY $CRF plan $PLAN --gate reqplan --gates $G 8>&- 9>&- < /dev/null 2>&1 | tail -1); say "  request plan: $(echo "$RP" | cut -c1-300)"; fi
[ "$(gst reqplan)" = PASS ] || refuse hard "the request plan (the fallback set) could not be made: $(grep '^reqplan ' $G | tail -1 | cut -c1-200)"
gr rules $O/rules.txt | sed 's/^/  /' | tee -a $S
say "  estimate: ~18 min with 8080 down (open 1, 8 required starts ~2 each: RECL, then OFF OFFrep ON ONrep CTLmt FXoff FXon - the fixtures gate measured 1:50 a start -, the end 1; the optional ONmt ~2 more); deadline $MAXM min for new steps after the gap opens; 8080 down $((MAXM + WORST_OVER)) min at most; the pre-gap work ~1 min before it (8080 serving)"
REQ_ARMS=$(gr arms required); OPT_ARMS=$(gr arms optional)
ON_ARMS=$(gr arms on); MT_ARMS=$(gr arms mt)   # (ocq) the arms on the ON engine / with the control's mt mode
arm_sha() { case " $ON_ARMS " in *" $1 "*) echo $R_SHA_ON;; *) echo $R_SHA;; esac; }   # (ocq) each arm's engine pin
if [ $DRY = 1 ]; then
  say "DRY RUN: would check that no other gap / test lock / model server but the daily ($B_SHA) / 8081 listener is there, the card map against nvidia-smi, that the kernel-log watcher runs, a kernel check, and the window for $((MAXM + WORST_OVER)) min"
  say "DRY RUN: the gap would now run:"
  say "  GAP_MAX_MIN=$((MAXM + WORST_OVER)) PG_MAY_START='gateocq_rules.py window $((MAXM + WORST_OVER))' $KR/port_gap4.sh begin \"$HOLDTAG: ...\"; the watchdog (open past the deadline + $((WORST_OVER + 5)) min: one critical alert); the priority rule; deadline $MAXM min after it opens"
  for t in $REQ_ARMS $OPT_ARMS; do
    read src flt <<< "$(src_of $t)"
    say "  2 $t: with_server.sh $LP-$t $CF/$t.json -- \"gateocq_rules.py envchk --sha $(arm_sha $t) && confirm_client.py http://127.0.0.1:8081 $RQ/$t --plan $PLAN --set fallback --label $LP-$t\" (limit $STEP_LIM min, $(case " $ON_ARMS " in *" $t "*) echo ON;; *) echo OFF;; esac) engine, $(case " $MT_ARMS " in *" $t "*) echo STRATA_IQ_MT_MIN=1;; *) echo the served rule;; esac)$([ -n "$flt" ] && echo ", STRATA_WINDOW_FAULT=$flt")); lines; fatal; fwfx validate / fault$([ -n "$src" ] && echo " / fidelity $src / rows --k 8 / samework")"
    [ $t = RECL ] && say "  2 FIX: fwfx.py fixtures $RC/RECL.wrec $FW (FX, FXalt, CTLalt + changes; all 7 forced rejections, else no further step)"
  done
  say "  3 the lock sweep; $KR/port_gap4.sh end; kcheck; then (CPU) gateocq_rules.py twins $O (det_off OFF/OFFrep, det_on ON/ONrep, exact OFF/ON, exact_fx FXoff/FXon, control OFF/CTLmt, INFO CTLmt/ONmt) and decide $O (the three conditions, each its own line; PASS only when all three hold); result.txt, NOTES.md, ntfy"
  say "DRY RUN done: $DRYREF refusal(s) would stop the real run now"
  exit 0
fi
# -- right before the gap: the busy checks again, the kernel, the window
preflight
if [ $MOCK = 0 ]; then
  [ -f $WS/tmp/r19/kwatch.pid ] && kill -0 "$(cat $WS/tmp/r19/kwatch.pid)" 2> /dev/null || refuse hard "the kernel-log watcher is not running"
  [ -e $KERR ] && refuse hard "a kernel-error marker is present (tmp/r19/KERNEL_ERROR): Karl clears kwatch"
  $LIB/kcheck.sh gocq-pre > /dev/null 8>&- 9>&- < /dev/null || refuse hard "a kernel check fails before the gap"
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
  $KR/port_gap4.sh begin "$HOLDTAG: the CPU pool built OWN_CPU_QUANT=OFF and ON on the record / replay diag engines (exactness; nothing switches)" 8>&- 9>&- < /dev/null 2>&1 | tee -a $S; BRC=${PIPESTATUS[0]}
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
      && notify-send -a "Strata gaps" -u critical "OCQ exactness gate overrun" "the fixtures gate is still open $((WORST_OVER + 5)) min past its deadline (past its worst case): 8080 may be down" ) &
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

# ---- 2 the arms: RECL, the fixtures (CPU), the required replays (each only if it and every later required one fit), the optional pair
NREQ=$(echo $REQ_ARMS | wc -w); k=0; FIXOK=1; REQOFF=""
for t in $REQ_ARMS; do
  { [ $KFAIL = 1 ] || [ $PRIO = 1 ]; } && break
  k=$((k + 1))
  if [ $FIXOK = 0 ] || [ -n "$REQOFF" ]; then
    gate skip_$t INFO "not run: $([ -n "$REQOFF" ] && echo "the required arm $REQOFF did not start" || echo 'the fixtures could not be built (fix_FIX)')"; continue
  fi
  [ $MOCK = 1 ] && [ "${MOCK_DEADLINE_AT:-}" = $t ] && DEADLINE=$(date +%s)   # (the mock only: the deadline reached before this arm)
  astep $t $(( (NREQ - k) * STEP_MIN ))
  # (review 11-20 LOW 3) a required arm that did not start (skipped, or a foreign GPU user before it): the result is NOT
  # AVAILABLE already - no further GPU step, the daily back now (the later arms get their skip lines)
  if [ "$(gst skip_$t)" = INFO ] || { [ "$(gst foreign_$t)" = FAIL ] && [ -z "$(gst env_$t)" ]; }; then
    REQOFF=$t; say "the required arm $t did not start: no further GPU step (the result is NOT AVAILABLE); the daily comes back now"
    continue
  fi
  if [ $t = RECL ]; then
    if [ "$(gst rec_RECL)" = PASS ] && [ "$(gst env_RECL)" = PASS ] && [ "$(gst line_RECL)" = PASS ]; then
      fx fixtures $RC/RECL.wrec $FW --gate fix_FIX --gates $G | sed 's/^/  /' | tee -a $S
    else gate fix_FIX FAIL "not built: RECL did not run clean (env $(gst env_RECL), line $(gst line_RECL), rec $(gst rec_RECL))"; fi
    [ "$(gst fix_FIX)" = PASS ] || { FIXOK=0; say "the fixtures could not be built: no further GPU step (NOT AVAILABLE)"; }
  fi
done
if [ $KFAIL = 0 ] && [ $PRIO = 0 ] && [ $FIXOK = 1 ] && [ -z "$REQOFF" ]; then
  for t in $OPT_ARMS; do { [ $KFAIL = 1 ] || [ $PRIO = 1 ]; } && break; astep $t 0; done
fi

# ---- 3 the lock sweep, the daily back, the decision
DOWN_WORK=$(( ($(date +%s) - T0) / 60 ))
say "the gap's work took $DOWN_WORK min (deadline $MAXM)"
kerr_check   # (a kernel error after the last step: kfail, and end_gap takes the kernel-error path - exit 3)
end_gap
DOWN=$(( ($(date +%s) - T0) / 60 ))
KA=ok; KWHY=""
[ -e $KERR ] && { KA=FAILED; KWHY="kwatch's marker appeared during port_gap4.sh end: $(head -c 120 $KERR | tr '\n' ' ')"; }
$LIB/kcheck.sh gocq-after > /dev/null 8>&- 9>&- < /dev/null || { KA=FAILED; KWHY="${KWHY:+$KWHY; }the kernel check after the daily came back failed (see kwatch.log)"; }
[ $KA = ok ] && gate kcheck_after PASS "the kernel check after the daily came back" || gate kcheck_after FAIL "$KWHY"
say "8080 was down for about $DOWN min; kernel check after the gap: $KA"
[ $KA = ok ] || alert "OCQ exactness gate: kernel error after the steps" "$KWHY; $(d8080); kwatch not cleared"
after_gap
RL=$(cat $O/result-line.txt 2> /dev/null || echo "decision missing - rerun gateocq_rules.py twins and decide")
if [ $KA != ok ]; then
  finish "KERNEL ERROR after the gap's steps ($KWHY) - $(d8080) ($DOWN min after the open), kwatch not cleared, nothing switched; the results: $RL" 3
fi
if [ $PRIO = 1 ]; then
  alert "OCQ exactness gate stopped" "open Qwen4 Flash weights were found during the gap: it ended early, the daily is back; the day-one work goes first"
  finish "STOPPED by the priority rule (Karl 11-09: day-one work first; $PRIOWHY); the daily back after $DOWN min, nothing switched; what ran: $RL" 8
fi
NT=$(sed -n 1p $O/verdict.txt 2> /dev/null)
note "OCQ exactness gate done" "$(echo "$NT" | cut -c1-160) (8080 back after $DOWN min; nothing switched)"   # (ntfy cuts at 160)
finish "DONE (OWN_CPU_QUANT exactness; nothing switched; 8080 down $DOWN min; kernel check after: $KA): $RL" 0

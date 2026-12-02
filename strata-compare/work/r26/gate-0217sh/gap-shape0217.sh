#!/bin/bash
# gap-shape0217.sh - r26 (written 2026-11-23 at the desk by work/r26/gate-0217sh/scratch/make_gate0217sh.py from the reviewed
# work/r25/gate-0216s2s/gap-shape0216.sh, every change counted there; NOT RUN, only --dry-run and the --mock test ran): GATE
# 2C-SHAPES ON v0.2.17 - THE QWEN4 SHAPE CHECKS, the last correctness item before the switch (the port replaces r23-port0213 as
# the Qwen4 base). Changed from v0.2.16's: the tree r26-port0217 and P3's settings; THE q2n CONFIRMATION (Karl 11-20): after each
# q4 row's parity programs, prefill_fused_iq_test_q2n again on the port's build and on stock v0.2.17's (strata-v0217stock/
# build-<shape>), in the same watched job - a port q2n FAIL counts as upstream's only if stock fails it identically; each parity
# row starts only with ITS OWN minimum (sized from its v0.2.16 run: the deadline cut fixed) under an 80-min deadline; every ctest
# call with -E qsa_rows_bench (never run). The r25 text, renamed:
# THE v0.2.17 PORT'S GATE 2C-SHAPES (results/r25/GATE-2C-PLAN-1120.md part 7: "the Qwen4 shape parity - the port becomes the Qwen4
# base"; results/r25/GATE-2C-1120.md). A MEASUREMENT GATE: per row PASS / FAIL / NOT DECIDED; nothing switches, no config or engine of
# 8080 changes, the daily stays P028x. THE STEPS are work/r23/shape-gap/gap-shape0213.sh's (the v0.2.13 shape gap, 11-09,
# reviewed; its rows, its order, its parity and smoke steps), retargeted to r26-port0217 / v0.2.17's layout and to P3's settings;
# THE MACHINERY is gate 2B's (work/r25/gate-0216s2b/gap-gate0216s2b.sh, reviewed, copied: the refusals before the gap,
# port_gap4.sh begin / end with PG_MAY_START = the working-window rule (gate 2B's, VERBATIM, in shape_rules0217.py), the test
# lock, the kernel-error stop and kernel checks, the lock-fd rule (every child with 8>&- 9>&-), the priority rule, the watchdog
# past the worst case, the deadline, the per-run limits, the standing swap rule, the MemAvailable watch, the foreign-GPU-user
# check, the card map against nvidia-smi, the lock sweep, the pid file, the signal trap, critical "Strata gaps" alerts,
# --dry-run, --mock). Changed: this gap's programs are the shape engines (engine-r26p0217-q4_*) and every program of the shape
# build trees (strata-r26p0217/build-flash_next, build-q4_*), so a parity program is never a foreign GPU user.
# Desk prep first: work/r26/gate-0217sh/shape_prep0217.sh all (under nogap-run) -> results/r26/gate-0217sh-prep/READY.json.
# Usage: gap-shape0217.sh [--dry-run | --mock]; any other argument: nothing runs (exit 2). SG_STEPS (r23's): the rows to run, in
# this order (a subset of the default list); one instance at a time (tmp/gate0217sh.driver.pid: a second one exits 9).
#   0 BEFORE THE GAP (no GPU; 8080 untouched). It REFUSES (nothing changed) - exit 1 = busy (the starter retries), exit 6 =
#     a hard refusal (an alert), exit 8 = HELD by the priority rule (final, an alert) - unless: the working window holds for the
#     whole run (the pre-gap minutes + the gap's worst case now, the worst case again right before begin and inside begin);
#     the build units (the r26 builds build-r26p0217 / build-r26p0217t / build-v0217stock / build-vision0217 and this gate's prep
#     and build units sh0217-*, RUN-ORDER.txt) are inactive; the research queue is not held by anyone else; THE PRIORITY RULE (override
#     tmp/gate0217sh-priority-done, Karl's word only); the post-Phase-5 chain is not running; no other gap, no held test lock,
#     no model server but 8080's daily (153ce47d3ef0), nothing on 8081; nvidia-smi answers and matches the card map; the prep's
#     READY.json verifies (shape_rules0217.py verify: the tree on r26-port0217 at the prep's HEAD and clean; every synthetic
#     file, pack file, profile, header and engine with its size and sha256; each engine's SOURCE naming HEAD); HEAD = the
#     gate's engine engine-r26p0217s2's; the seven build records say "build rc 0" at HEAD and `ninja -n` has nothing to do in
#     each build; each 4-layer engine copy = its build's strata; the ctest lists exist; shape_rules0217.py's selftest; the rules
#     frozen; right before the gap: the busy checks again, the kernel-log watcher runs, no kernel-error marker, a kernel check.
#   1 port_gap4.sh begin (GAP_MAX_MIN = the worst case, PG_MAY_START = the window); the engines gone and MemAvailable >= 40 GB;
#     PRE; a kernel check; the watchdog; the priority rule again
#   2 per row (r23's order: parity flash_next, parity + smoke q4_mid, parity + smoke q4_big, smoke q4_deep, parity q4_deep):
#     a. THE PARITY PROGRAMS (r23's): every registered ctest entry whose program is one of GEO_TESTS, `ctest --test-dir B -R
#        '^(...)$' -E qsa_rows_bench --timeout 300` (an entry's own TIMEOUT stays), both GPUs visible; then directly:
#        prefill_fused_iq_test --edge --no-timing, qsa_prompt_attn_parity, patch_guard_test (GPUs hidden) on the row's model
#        header (flash_next: ISTA shard 1 + the MTP layer; a q4 shape: its 4-layer synthetic file). PASS / SKIP (77) / FAIL per
#        test. (v0.2.17, q4 rows) THE q2n PAIR in the same job: `ctest -R '^prefill_fused_iq_test_q2n$' --output-on-failure` on
#        the port's build and on stock's -> shape_rules0217.py q2n (the q2n rule). A row starts only with its own minimum.
#     b. THE SMOKE (q4 rows, r23's): a config derived from P3 (shape_rules0217.py cfg); a CLI probe (bringup/lib/run.sh, the
#        p2000 prompt, 16 new tokens, STRATA_GUARD_LIST=1) -> the patch guard lines judged for the shape; ONE served start
#        (bringup/lib/with_server.sh on 8081): the engine's env, ONE chat; STRATA_MANIFEST's gdn_tc / gdn_convl2 = 0 / 0; no fatal
#        line; only if that start fails: once more with --no-ple (INFO).
#     EVERY STEP runs as one watched job (gate 2B's): the kernel poll (a kernel error kills its tree at once), the foreign-GPU
#     watch, THE STANDING SWAP RULE, the MemAvailable watch, a time limit (past it the tree is stopped by PID: timeout_STEP, the
#     step left out); a kernel check after each part; a step starts only on a clear GPU and only if its minimum fits.
#   3 kerr_check; the gapend line; the lock sweep, port_gap4.sh end (the daily back), a kernel check; then (CPU, nice 19)
#     shape_rules0217.py decide -> verdict.txt / decision.txt / .json; result.txt, a NOTES.md line, a non-urgent ntfy note.
# TIME with 8080 down (v0.2.16's run 11-20, 8080 down 04:32: flash_next's parity 10.2 min (ctest 8.4, the direct programs 1.8),
# q4_mid's 15.6, q4_big's 22.2, q4_deep's ctest 8.4 + its direct prefill_fused_iq_test --edge (cut at 60 s there: 1.6 at
# q4_mid, 5.1 at q4_big); a smoke ~1; begin ~1.5, end + decide ~2; NEW the q2n pair ~0.3 a q4 row): ~67 min, the whole run ~70.
# THE DEADLINE CUT FIXED: deadline G2S_MAX_MIN (default 80, was 60) minutes after 8080 stops for any new step, and A PARITY ROW
# STARTS ONLY WITH ITS OWN MINIMUM (PAR_MIN: flash_next 12, q4_mid 19, q4_big 26 = its v0.2.16 run + the q2n pair, + 15 %;
# q4_deep 19 = its ctest 8.4 + the --edge program's FULL 10-min cap (never measured at q4_deep) + the rest), so the deadline
# never shortens a row's caps in a run that goes as planned (v0.2.16's cut: q4_deep's parity began at 50.6 min with 9.4 left
# and a 5-min minimum). At the plan q4_deep's parity begins at ~51 min (it may begin up to 61) and ends at ~64. WORST CASE 115
# min with 8080 down (GAP_MAX_MIN = the deadline 80 + WORST_OVER 35, r25's margin kept). The whole run fits inside 07:00-18:00
# of a weekday: the first window check wants PRE_MIN + 115 = 120 min (start by 16:00), right before begin 115 (by 16:05).
# THE KERNEL-ERROR POLICY (Karl 11-09; r23's shape gap met an Xid 31 from upstream's gr_parity at q4_big - fixed on the port by
# af25236da, test only): any new Xid or kernel error stops the gap at once: the lock sweep, port_gap4.sh end (the daily back), a
# critical alert, exit 3; kwatch is NOT cleared.
# Exit 0 done, 1 busy, 2 a bad argument, 3 a kernel error / kernel check failure, 4 port_gap4.sh end failed, 5 not run: engines
# still running after 8080 stopped, 6 hard refusal (alert), 7 stopped by a signal (alert), 8 the priority rule, 9 another instance.
# --dry-run: the pre-gap checks that read only (a refusal is printed and the plan goes on), the rules' selftest, the frozen rules
# (under work/r26/gate-0217sh/scratch/), then the plan of every command, printed; no lock, no GPU query, no kernel check, no
# ninja, no port_gap4, no request to any port.
# --mock: (work/r26/gate-0217sh/gap-mock-test.sh only) every tool a stub under work/r26/gate-0217sh/scratch/mock; the rules run
# for real on the stubs' outputs; never kills a real process, never queries the GPU, writes no NOTES.md / alert / ntfy.
set -u -o pipefail
exec 8>&- 9>&-     # no inherited lock descriptor reaches a child (this script holds none itself)
WS=/home/USER/ai-speed-testing/strata-compare
case ${1:-} in ""|--dry-run|--mock) ;; *) echo "usage: gap-shape0217.sh [--dry-run | --mock] (got '${1:-}'): nothing run"; exit 2;; esac
GD=$WS/work/r26/gate-0217sh
DRY=0; [ "${1:-}" = --dry-run ] && DRY=1
MOCK=0; [ "${1:-}" = --mock ] && MOCK=1
M=$GD/scratch/mock
[ $MOCK = 1 ] && { [ -x $M/lib/with_server.sh ] || { echo "--mock needs work/r26/gate-0217sh/gap-mock-test.sh's stubs"; exit 2; }; }
# ---- one instance at a time: before anything touches the output folder; the pid file is not inside it
PIDF=$WS/tmp/gate0217sh.driver.pid; [ $MOCK = 1 ] && PIDF=$M/driver.pid
alive_driver() { [ -n "$1" ] && kill -0 "$1" 2> /dev/null && tr '\0' ' ' < /proc/$1/cmdline 2> /dev/null | grep -q 'gap-shape0217'; }
if [ $DRY = 0 ]; then
  for try in 1 2; do
    ( set -o noclobber; echo $$ > $PIDF ) 2> /dev/null && break
    op=$(cat $PIDF 2> /dev/null)
    if alive_driver "$op"; then echo "another gap-shape0217.sh (pid $op) is running: not started, nothing touched"; exit 9; fi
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
unset COLD_MODEL                                   # (the prompt client's model name: its default, never one from outside)
[ $MOCK = 0 ] && unset WORKWIN_NOW WORKWIN_STATE G2B_NOW   # (the window's test overrides never reach a real run)
export PROMPT_DIR=$WS/bringup/out/r20a/prompts EVICT_GLOB="$WS/models/ISTA-GSQ-RCO/IQ3_S/*.gguf"
P=$WS/.venv/bin/python; PY="$P -I -B"
GR=$GD/shape_rules0217.py; RULES=$GR; SWR=$WS/work/r23/switch-gap/switch_rules.py
AFR=$WS/work/r23/afetch-gap/afetch_rules.py; RU=$WS/work/r23/port0211_rules.py; RUE=$RU
CRF=$WS/work/r23/confirm-0213/confirm0213_rules.py; CLIENT=$WS/work/r23/confirm-0213/confirm_client.py
KR=$WS/work/r22; LIB=$WS/bringup/lib; PATCHTEST=$WS/bringup/patchtest.sh
O=$WS/results/r26/gate-0217sh; LOGD=$WS/logs/r26/gate0217sh
[ $DRY = 1 ] && { O=$GD/scratch/gate-dry; LOGD=$GD/scratch/gate-dry-logs; }
W28=$WS/strata-r22p028x; W17=$WS/strata-r26p0217
EAF=$WS/engine-r23afetch; E2=$WS/engine-r26p0217s2
BRANCH=r26-port0217; NCOMMITS=39
C=$WS/configs; P3=$WS/results/r26/port0217/r26-port0217-p3.json   # (Karl 11-21: the served config, the smoke configs' base)
SW=$WS/strata-v0217stock   # (the q2n confirmation: stock v0.2.17)
SLOGDIR=$WS/bringup/out/logs
LOCKPID=$WS/tmp/port-gap.lockpid; HOLD=/home/USER/ai/deep-research/tmp/bench2.hold
NOTE=$WS/configs/usability/bin/ntfy-note.py
STATE=$WS/work/qwen4-kit/hfwatch/state.json; PRIO_DONE=$WS/tmp/gate0217sh-priority-done
SRVSH=$LIB/srv.sh; STOPMON=$WS/scripts/stopmon.sh
BUILD_UNITS="build-r26p0217 build-r26p0217t build-v0217stock build-vision0217 build-r25p0216s2 build-r25p0216s2t build-r25p0216rr build-r25p0216rr-tests shape-prep0216 build-vision0216 sh0217-prep1 sh0217-b-flash_next sh0217-b-q4_mid sh0217-b-q4_big sh0217-b-q4_deep sh0217-b-q4_mid-4l sh0217-b-q4_big-4l sh0217-b-q4_deep-4l sh0217-s-q4_mid sh0217-s-q4_big sh0217-s-q4_deep sh0217-prep2"
CFGLOG_P=$WS/results/r26/port0217/logs/build-r26-configure.log
GGUF=$WS/models/ISTA-GSQ-RCO/IQ3_S/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_S-00001-of-00002.gguf; MTPRT=$WS/strata-v0115/mtp/rt
B_SHA=153ce47d3ef0; P_SHA=""
W=$W17; PREP=$WS/results/r26/gate-0217sh-prep; READY=$PREP/READY.json; MOD=$WS/models/q4geo; ISTA1=$GGUF; BASE=$P3; LAYERS=4
SHAPES="q4_mid q4_big q4_deep"; ROWS="flash_next $SHAPES"; CTEST=ctest; ENGBASE=$WS; PROF=$WS/bringup/out/logs/prof
GEO_TESTS="gguf_geometry_test patch_guard_test prefill_fused_iq_test prefill_fused_moe_test native_dense_parity native_expert_parity
  native_grouped_parity gdn_parity gr_parity gr_multi_parity qsa_parity qsa_prompt_attn_parity router_top10_parity shared_expert_parity
  verify_parity spec_verify_parity"   # (r23's build-port0213.sh list)
STEPS_ALL="parity:flash_next parity:q4_mid smoke:q4_mid parity:q4_big smoke:q4_big smoke:q4_deep parity:q4_deep"
for st in ${SG_STEPS:-}; do case " $STEPS_ALL " in *" $st "*) ;; *) echo "SG_STEPS: unknown step '$st' (known: $STEPS_ALL): nothing run"; exit 2;; esac; done
STEPLIST=${SG_STEPS:-$STEPS_ALL}
SMOKE_MIN=4; NOPLE_MIN=3; CTEST_CAP=25; PROBE_CAP=5; SERVE_CAP=15; Q2N_CAP=3   # minutes: a step's minimum to start / its cap (r23's)
declare -A PAR_MIN=([flash_next]=12 [q4_mid]=19 [q4_big]=26 [q4_deep]=19)   # (v0.2.17) each parity row's own minimum: its v0.2.16 run + the q2n pair + 15 % (q4_deep: + --edge's full cap)
GPUS="GPU-UUID-RTX5080,GPU-UUID-RTX4060TI"
declare -A CARD=([5080]=GPU-UUID-RTX5080 [4060ti]=GPU-UUID-RTX4060TI)
HOLDTAG="v0.2.17 gate 2C-shapes"
MAXM=${G2S_MAX_MIN:-80}; WORST_OVER=35; PRE_MIN=5   # (the pre-gap estimate: the selftest, the prep's verify (sha256 of ~30 GB) ~3 min + slack)
RW_S=2
NVSMI_T=20; GPUCLEAR_N=12; GPUCLEAR_S=5; GW_S=5; KL_S=2; KGRACE_N=10; KGRACE_S=2; KTERM_S=10; MEM_FLOOR_GB=12; FREE_GB=100
ENGNAMES="strata strata-host"; LOCKF=$WS/tmp/gpu-test.lock
KERR=$WS/tmp/r19/KERNEL_ERROR   # kwatch's marker of a kernel error (never taken from the environment, never cleared here)
LP=g7s$(date +%m%d%H%M)
MOCKENV=""; NOSHA=""
if [ $MOCK = 1 ]; then   # every tool, folder and lock file under scratch/mock; the real configs and stored results are only read
  O=$M/out; LIB=$M/lib; KR=$M/kr; RUE=$M/ru/port0211_rules.py; PATCHTEST=$M/lib/patchtest.sh; LOGD=$M/logs
  W=$M/tree; PREP=$M/prep; READY=$PREP/READY.json; MOD=$M/models; ENGBASE=$M/engines; PROF=$M/prof; CTEST=$M/bin/ctest
  SLOGDIR=$M/slogs; LOCKPID=$M/lockpid
  HOLD=$M/hold; NOTE=$M/lib/ntfy-note.py; STATE=$M/state.json; PRIO_DONE=$M/gate0217sh-priority-done; SRVSH=$M/lib/srv.sh
  STOPMON=$M/lib/stopmon.sh; BUILD_UNITS="g7s-mock-no-such-unit"; KERR=$M/kernel_error; LOCKF=$M/gpu-test.lock
  EAF=$M/engines/engine-r23afetch; E2=$M/engines/engine-r26p0217s2
  SW=$M/stock   # (the stock tree: stubs)
  ENGNAMES=g7smock-eng; MOCKENV=" --mock-env $M/engine-env.json"; NOSHA=--no-sha; RW_S=0.3
  NVSMI_T=1; GPUCLEAR_N=2; GPUCLEAR_S=1; GW_S=0.3; KL_S=0.3; KGRACE_N=3; KGRACE_S=0.2; KTERM_S=1
  export PATH=$M/bin:$PATH        # (nvidia-smi is a stub there)
  export WORKWIN_STATE=$M/ww.json WORKWIN_NOW="${MOCK_NOW:-2026-11-18 09:00}" G2B_NOW="${MOCK_NOW:-2026-11-18 09:00}"
fi
S=$O/summary.txt; G=$O/gates.txt; FG=$O/foreign
PREV=""
if [ $DRY = 0 ] && [ $MOCK = 0 ] && [ -n "$(find $O/parity $O/smoke $FG -mindepth 1 -print -quit 2> /dev/null; ls $O/t0.txt 2> /dev/null)" ]; then
  # (only what a gap writes counts: a refused attempt leaves configs/, the plans and empty folders, which are rewritten)
  PREV=$O-prev-$(date +%m%d-%H%M%S); mv $O $PREV                                 # the rules judge only this attempt's files
fi
[ $DRY = 1 ] && rm -rf $O $LOGD
[ $MOCK = 1 ] && rm -rf $O
mkdir -p $O $O/parity $O/smoke $FG $LOGD
[ $DRY = 0 ] && [ $MOCK = 0 ] && mkdir -p $WS/tmp/r26 $WS/logs/r26
say() { echo "=== $(date '+%F %T') $*" | tee -a $S; }
gate() { echo "$1 $2 ${*:3} [g7s $(date '+%m-%d %H:%M')]" >> $G; say "  gate $*"; }
gst() { grep "^$1 " $G 2> /dev/null | tail -1 | cut -d' ' -f2; }   # a gate's last status ("" = not written)
swr() { nice -n 19 $PY $SWR "$@" 8>&- 9>&- < /dev/null; }        # switch_rules.py (CPU only)
gr() { nice -n 19 $PY $GR "$@" 8>&- 9>&- < /dev/null; }          # shape_rules0217.py (CPU only)
rules() { gr "$@"; }                                               # (r23's name for it)
afr() { nice -n 19 $PY $AFR "$@" 8>&- 9>&- < /dev/null; }        # afetch_rules.py (its priority rule)
ru() { nice -n 19 $PY $RU "$@" 8>&- 9>&- < /dev/null; }          # port0211_rules.py (CPU subcommands)
mocked() { [ $DRY = 1 ] || [ $MOCK = 1 ]; }
alert() { mocked && { say "(dry run / mock: would alert: $1 - $2)"; return 0; }; notify-send -a "Strata gaps" -u critical "$1" "$2" 2> /dev/null || true; }
note() { mocked && { say "(dry run / mock: would send the ntfy note: $1 - $2)"; return 0; }; $NOTE "$1" "$2" >> $S 2>&1 8>&- 9>&- < /dev/null || say "(the ntfy note did not go out)"; }
notes_line() { mocked && { say "(dry run / mock: would add to NOTES.md: $1)"; return 0; }; printf -- '- %s v0.2.17 GATE 2C-SHAPES (the q4 shapes; work/r26/gate-0217sh/gap-shape0217.sh, results/r26/gate-0217sh/): %s\n' "$(date '+%m-%d %H:%M')" "$1" >> $WS/NOTES.md; }
KFAIL=0; PRIO=0; GAPOPEN=0; ENDING=0; T0=$(date +%s); DEADLINE=$(( T0 + MAXM * 60 )); WDG=""; KILLED=0; JP=""
PRE=""; T0T=0; CLK=$(getconf CLK_TCK)   # T0T = the gap's open in clock ticks since boot (the processes' start ticks: the same clock)
kc() { $LIB/kcheck.sh "g7s-$1" > /dev/null 8>&- 9>&- < /dev/null || { say "KERNEL CHECK FAILED after $1"; KFAIL=1; gate kfail FAIL "after $1"; return 1; }; }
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
ours() { case "$1" in $EAF/*|$E2/*|$ENGBASE/engine-r26p0217-q4_*/*|$W/build-flash_next/*|$W/build-q4_*/*|$SW/build-q4_*/*) return 0;; esac; return 1; }   # this gap's binaries: the shape engines and every program of the shape builds (B's is also the daily's: ours_new decides)
uptk() { awk -v c=$CLK '{printf "%d", $1 * c}' /proc/uptime; }
ptick() { local s; s=$(cat /proc/$1/stat 2> /dev/null) || { echo 0; return 0; }; s=${s##*) }; set -- $s; echo ${20}; }
our_exe_pids() { find /proc/[0-9]*/exe -maxdepth 0 \( -lname "$EAF/*" -o -lname "$E2/*" -o -lname "$ENGBASE/engine-r26p0217-q4_*/*" -o -lname "$W/build-flash_next/*" -o -lname "$W/build-q4_*/*" -o -lname "$SW/build-q4_*/*" \) 2> /dev/null | cut -d/ -f3 | sort -un; }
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
  mkdir $O/kerr.seen.d 2> /dev/null && echo "kstop INFO a kernel-error marker seen during ${1:-a step} [g7s $(date '+%m-%d %H:%M:%S')]" >> $G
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
  [ -n "$(gst priority_override)" ] || { gate priority_override INFO "$(echo "$1" | tail -1 | cut -c1-300)"; say "  THE PRIORITY HOLD IS OVERRIDDEN (tmp/gate0217sh-priority-done): the gap goes on"; };; esac; }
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
left_out() { local k; for k in env fenv line fatal foreign void swap rc timeout mem; do [ "$(gst ${k}_$1)" = FAIL ] && return 0; done; return 1; }
cap() { local c=$(( $1 * 60 )) l=$(( $(left) - 30 )); [ $l -lt $c ] && c=$l; [ $c -lt 60 ] && c=60; [ $MOCK = 1 ] && [ -n "${MOCK_CAP_S:-}" ] && c=$MOCK_CAP_S; echo $c; }   # (r23's) seconds for a run: its cap, cut at the deadline (MOCK_CAP_S: the mock's shortened cap)
capcut() {   # capcut STEP NOMINAL_MIN SECONDS RC WHAT (review 11-20, SHOULD 1): a run whose cap the deadline shortened and that ended
  # rc 124 / 137 was cut by the deadline, not judged: cut_STEP FAIL leaves the step out (NOT DECIDED, never FAIL)
  case $4 in 124|137) [ $3 -lt $(( $2 * 60 )) ] && gate cut_$1 FAIL "$5 cut at ${3} s (its ${2}-min cap shortened by the deadline; rc $4) - left out, not judged";; esac
  return 0
}
build_of() { [ $1 = flash_next ] && echo $W/build-flash_next || echo $W/build-$1; }
model_of() { [ $1 = flash_next ] && echo "$ISTA1 $MTPRT" || echo "$MOD/$1-${LAYERS}l.gguf"; }
GJRC=0
gjob() {   # gjob TAG LIMIT_MIN OUT CMD...: one GPU job in the background (JP set before the watch starts: a kernel error stops its
  # whole tree at once), gate 2B's watch around it (foreign / swap / mem / the kernel poll) and its time limit; GJRC = its rc
  local tg=$1 lim=$2 out=$3; shift 3
  ( "$@" 8>&- 9>&- < /dev/null > $out 2>&1 ) &
  JP=$!
  wstart $tg
  rwstart $JP $lim $tg
  wait $JP; GJRC=$?; JP=""
  rwstop
  kerr_check
  wstop $tg
}
# ---------------------------------------------------------------- 2a the parity programs of one build (r23's, in gate 2B's watch)
direct() {   # direct ROW NAME NOMINAL_S SECONDS ENVSPEC CMD...: one program run directly (no ctest entry); a line in direct.txt.
  # (review 11-20, SHOULD 1; re-review) cut at a cap the deadline shortened (SECONDS < NOMINAL_S, rc 124 / 137): NOTRUN and a
  # line "NAME cut at ..." in cut.txt (the rules excuse that program and the NOT RUN entries, and judge the rest); at its full
  # cap a timeout stays a FAIL (r23's)
  local row=$1 n=$2 t0=$3 t=$4 ev=$5 d=$O/parity/$1 rc t1 st; shift 5
  t1=$(date +%s)
  env $ev timeout --kill-after=20 $t "$@" 8>&- 9>&- < /dev/null > $d/direct-$n.log 2>&1; rc=$?
  case $rc in
    0) st=PASS;; 77) st=SKIP;;
    124|137) if [ $t -lt $t0 ]; then st=NOTRUN; echo "$n cut at $t s (its $t0-s cap shortened by the deadline; rc $rc)" >> $d/cut.txt; else st=FAIL; fi; rc="$rc(timeout ${t} s)";;
    *) st=FAIL;;
  esac
  echo "$n $st rc=$rc $(( $(date +%s) - t1 )) s ($*)" >> $d/direct.txt
}
parity_job() {   # parity_job ROW B T: the ctest entries, then the three direct programs (runs inside gjob)
  local row=$1 B=$2 t=$3 d=$O/parity/$1 re
  re=$(paste -sd'|' $d/names.txt)
  env CUDA_VISIBLE_DEVICES=$GPUS timeout --kill-after=30 $t $CTEST --test-dir $B -R "^($re)\$" -E qsa_rows_bench --timeout 300 --no-tests=error \
    --output-junit $d/junit.xml 8>&- 9>&- < /dev/null > $d/ctest.log 2>&1
  local rc=$?
  echo "ctest rc $rc"
  case $rc in 124|137) [ $t -lt $(( CTEST_CAP * 60 )) ] && echo "ctest cut at $t s (its ${CTEST_CAP}-min cap shortened by the deadline; rc $rc): the entries after it NOT RUN" >> $d/cut.txt;; esac
  : > $d/direct.txt
  direct $row prefill_fused_iq_test_edge 600 $(cap 10) "CUDA_VISIBLE_DEVICES=$GPUS" $B/prefill_fused_iq_test --edge --no-timing
  direct $row qsa_prompt_attn_parity 300 $(cap 5) "CUDA_VISIBLE_DEVICES=$GPUS" $B/qsa_prompt_attn_parity
  direct $row patch_guard_test 120 120 "CUDA_VISIBLE_DEVICES=" $B/patch_guard_test $(model_of $row)   # (r23 review 11-09 #6)
  [ $row = flash_next ] && return 0
  # (v0.2.17) THE q2n PAIR: the entry again on the port's build and on stock v0.2.17's, the full output kept (the q2n rule)
  local x q c
  for x in port stock; do
    q=$B; [ $x = stock ] && q=$SW/build-$row
    c=$(cap $Q2N_CAP)
    env CUDA_VISIBLE_DEVICES=$GPUS timeout --kill-after=20 $c $CTEST --test-dir $q -R '^prefill_fused_iq_test_q2n$' -E qsa_rows_bench \
      --timeout 120 --no-tests=error --output-on-failure 8>&- 9>&- < /dev/null > $d/q2n-$x.log 2>&1; rc=$?
    echo "q2n $x rc $rc ($c s)" >> $d/q2n.txt
    case $rc in 124|137) [ $c -lt $(( Q2N_CAP * 60 )) ] && echo "q2n $x cut at $c s (its $(( Q2N_CAP * 60 ))-s cap shortened by the deadline; rc $rc)" >> $d/q2n-cut.txt;; esac
  done
}
parity() {   # parity ROW
  local row=$1 B d n t
  B=$(build_of $row); d=$O/parity/$row; mkdir -p $d
  fits ${PAR_MIN[$row]} && prio "the parity programs of $row" || { say "skipped the parity programs of $row (under its ${PAR_MIN[$row]} min to the deadline, a kernel check or the priority rule)"; gate skip_parity_$row INFO "the deadline (its ${PAR_MIN[$row]}-min minimum) / kernel / priority"; return 0; }
  gpu_clear parity_$row || { say "parity $row NOT started (a foreign GPU user)"; return 0; }
  cp $PREP/names-$row.txt $d/names.txt; rm -f $d/cut.txt $d/q2n.txt $d/q2n-cut.txt $d/q2n-port.log $d/q2n-stock.log $d/q2n.json
  rules ctestlist $B --out $d/names-now.txt > $d/ctestlist.txt 2>&1
  cmp -s $d/names.txt $d/names-now.txt || gate list_$row INFO "the registered entries differ from the prep's list (the prep's is run): $(diff $d/names.txt $d/names-now.txt | grep -c '^[<>]') line(s)"
  n=$(wc -l < $d/names.txt); t=$(cap $CTEST_CAP)
  say "2a $row: $n ctest entries (build $(basename $B), timeout ${t} s for all) + 3 direct programs$([ $row = flash_next ] || echo ' + the q2n pair (the port, stock v0.2.17)')"
  gjob parity_$row $(( CTEST_CAP + 24 )) $d/job.txt parity_job $row $B $t   # (v0.2.17: + the q2n pair, 2 x 3 min + its kills)
  # (re-review 11-20) a cut does not drop the step: every entry that finished is still judged; only the NOT RUN entries and
  # the cut program are excused (shape_rules0217.py row_parity reads cut.txt) - so this gate is INFO, not a left-out FAIL
  [ -s $d/cut.txt ] && gate cut_parity_$row INFO "$(head -1 $d/cut.txt | cut -c1-200)$([ $(wc -l < $d/cut.txt) -gt 1 ] && echo " (+$(( $(wc -l < $d/cut.txt) - 1 )) more)") - the finished entries judged, the NOT RUN ones and the cut program excused"
  say "  $(head -1 $d/job.txt 2> /dev/null): $(grep -E 'tests passed|tests failed' $d/ctest.log 2> /dev/null | tail -1)"
  rules parity $d --names $d/names.txt --label $row | tee -a $S
  [ $row = flash_next ] || { rules q2n $d --label $row | tee -a $S; gate q2n_$row INFO "$(tail -1 $d/q2n.txt 2> /dev/null): $(jget $d/q2n.json "['verdict']" 2> /dev/null) - $(jget $d/q2n.json "['why']" 2> /dev/null | cut -c1-200)"; }
  gate parity_$row INFO "$(tail -1 $d/results.txt 2> /dev/null | sed 's/^# //')"
  kc parity-$row
  return 0
}
# ---------------------------------------------------------------- 2b the smoke of one shape (r23's, in gate 2B's watch)
SMK=""
smoke_set() { echo "$1=$2" >> $SMK; }
serve_once() {   # serve_once SHAPE CFG TAG: one served start + envcheck + one chat; sets STARTED / CHATOK / ENVOK
  local s=$1 cfg=$2 tag=$3 d=$O/smoke/$1 lab=$LP-$1$3 L off exe t
  exe=$(jget $cfg "['exe']"); L=$(jget $cfg "['log']"); mkdir -p $(dirname $L); touch $L; off=$(stat -c %s $L)
  t=$(cap $SERVE_CAP)
  say "  served start $lab ($(basename $cfg); cut at ${t} s)"
  gjob serve_$s$tag $(( SERVE_CAP + 2 )) $d/with_server$tag.txt env EVICT_GLOB=$MOD/$s-${LAYERS}l.gguf timeout --kill-after=60 $t $LIB/with_server.sh $lab $cfg -- \
    "nice -n 19 $P -I -B $RULES envcheck $exe $cfg --out $d/env$tag.txt; nice -n 19 $P -I -B $RULES chat http://127.0.0.1:8081 --out $d/chat$tag.json --max-tokens 32"
  WSRC=$GJRC
  capcut serve_$s$tag $SERVE_CAP $t $WSRC "the served start $lab"
  test_cleanup $lab || gate void_serve_$s$tag FAIL "the run left $CLEANED behind (stopped) - left out"
  tail -c +$((off + 1)) $L > $d/engine$tag.log 2> /dev/null
  grep -E "server ready|engine pid|ENV CHECK|chat:|server exited|Traceback|=== " $d/with_server$tag.txt | cut -c1-240 | sed 's/^/    /' | tee -a $S
  STARTED=0; CHATOK=0; ENVOK=0
  grep -q '^server ready' $d/with_server$tag.txt && STARTED=1
  grep -q 'CHAT OK' $d/with_server$tag.txt && CHATOK=1
  grep -q '^ENV CHECK OK' $d/with_server$tag.txt && ENVOK=1
  fatalchk2 fatal_serve_$s$tag "$lab" $d/engine$tag.log $(slog $lab)
}
fatalchk2() {   # (r23's fatalchk) fatalchk2 GATE LABEL FILE...: a fatal GPU error / stall / engine restart / non-finite line in the files
  local g=$1 lab=$2 hits; shift 2
  hits=$(cat "$@" 2> /dev/null | grep -c -E "fatal GPU error|no progress for [0-9]+ s during a request|the engine had stopped \(exit code|became non-finite")
  if [ "$hits" = 0 ]; then gate $g PASS "no fatal / stall / restart / non-finite line ($lab)"
  else gate $g FAIL "$hits line(s): fatal GPU error / stall / engine restart / non-finite ($lab: $*)"; fi
}
smoke() {   # smoke SHAPE
  local s=$1 d=$O/smoke/$1 exe gg pk prf lab t rc why=""
  mkdir -p $d/run; SMK=$d/smoke.txt; : > $SMK
  fits $SMOKE_MIN && prio "the smoke of $s" || { say "skipped the smoke of $s (under $SMOKE_MIN min to the deadline, a kernel check or the priority rule)"; smoke_set answers "not run (deadline)"; return 0; }
  gpu_clear smoke_$s || { smoke_set answers "not run (a foreign GPU user)"; return 0; }
  exe=$ENGBASE/engine-r26p0217-$s-${LAYERS}l/strata; gg=$MOD/$s-${LAYERS}l.gguf; pk=$MOD/pack0217-$s-${LAYERS}l
  prf=$(ls $pk/expert-profile-*.bin 2> /dev/null | head -1)
  rules cfg $s --exe $exe --gguf $gg --pack $pk --profile ${prf:-$pk/expert-profile-missing.bin} --log $LOGD/engine-g0217sh-$s.log --cwd $d/run \
    --manifest $d/manifest.json --out $d/cfg.json | tee -a $S
  [ ${PIPESTATUS[0]} = 0 ] || { gate cfg_$s FAIL "the derived config did not pass its check"; smoke_set answers "no"; smoke_set why "config check failed"; return 0; }
  # -- the CLI probe: the guard lines (STRATA_GUARD_LIST=1 also prints the guards that pass)
  lab=$LP-$s-probe; t=$(cap $PROBE_CAP)
  say "2b $s: CLI probe $lab (p2000, 16 new tokens; cut at ${t} s)"
  gjob probe_$s $(( PROBE_CAP + 2 )) $d/probe-run.txt env EVICT_GLOB=$gg "ENVX=STRATA_GUARD_LIST=1 STRATA_MANIFEST=$d/manifest-probe.json" \
    timeout --kill-after=30 $t $LIB/run.sh $lab $d/cfg.json p2000 16
  rc=$GJRC
  capcut probe_$s $PROBE_CAP $t $rc "the CLI probe $lab"
  kill_ours
  cp $PROF/$lab.out $d/probe.out 2> /dev/null; cp $PROF/$lab.err $d/probe.err 2> /dev/null
  say "  probe: rc $rc, $(grep -E '^exit ' $d/probe-run.txt | tail -1)"
  rules guards $d/probe.out --shape $s --out $d/guards.txt | tee -a $S
  smoke_set guards "$(tail -1 $d/guards.txt 2> /dev/null)"
  smoke_set probe "$(grep -E '^exit ' $d/probe-run.txt | tail -1 || echo "rc $rc")"
  fatalchk2 fatal_probe_$s "$lab" $d/probe.out $d/probe.err
  kc probe-$s || { smoke_set answers "not run (kernel check)"; return 0; }
  # -- the served start + one chat
  fits 6 || { smoke_set answers "not run (deadline after the probe)"; return 0; }   # (r23 review 11-09 #4: a cold load needs minutes)
  gpu_clear serve_$s || { smoke_set answers "not run (a foreign GPU user)"; return 0; }
  serve_once $s $d/cfg.json ""
  rules manifest $d/manifest.json --out $d/manifest.txt | tee -a $S
  smoke_set manifest "$(tail -1 $d/manifest.txt 2> /dev/null)"
  if [ $STARTED = 1 ]; then
    smoke_set env "$([ $ENVOK = 1 ] && echo 'ENV CHECK OK' || echo "ENV CHECK FAILED ($(grep -o 'MISMATCH.*\|no running engine.*' $d/env.txt 2> /dev/null | cut -c1-160))")"
  else smoke_set env "not checked (the server did not start)"; fi
  if left_out_step probe_$s > /dev/null || left_out_step serve_$s > /dev/null; then
    smoke_set answers "not run (left out: $(left_out_step probe_$s) $(left_out_step serve_$s))"
  elif [ $STARTED = 1 ] && [ $CHATOK = 1 ] && [ "$(gst fatal_serve_$s)" = PASS ]; then
    smoke_set answers yes
    gate smoke_$s PASS "started, one chat answered ($(grep -o 'chat: .*' $d/with_server.txt | head -1 | cut -c1-140))"
  else
    [ $STARTED = 1 ] || why="the server did not start ($(grep -E 'server exited|error|Error' $d/with_server.txt | head -1 | cut -c1-120))"
    [ $STARTED = 0 ] && { [ "${WSRC:-0}" = 124 ] || [ "${WSRC:-0}" = 137 ]; } && why="cut at its time cap before it was ready (rc $WSRC)"
    [ $STARTED = 1 ] && [ $CHATOK = 0 ] && why="the chat failed ($(grep -o 'CHAT FAIL.*' $d/with_server.txt | head -1 | cut -c1-140))"
    [ "$(gst fatal_serve_$s)" = FAIL ] && why="${why:+$why; }a fatal / stall / non-finite line"
    smoke_set answers no; smoke_set why "$why"
    gate smoke_$s FAIL "$why"
    # -- only when the PLE-on start did not come up: once more with --no-ple, to tell a PLE-path problem from the rest (INFO)
    if [ $STARTED = 0 ] && fits $NOPLE_MIN && gpu_clear serve_${s}_nople; then
      rules cfg $s --exe $exe --gguf $gg --pack $pk --profile ${prf:-$pk/expert-profile-missing.bin} --log $LOGD/engine-g0217sh-$s.log --cwd $d/run \
        --manifest $d/manifest-nople.json --out $d/cfg-nople.json --no-ple | tee -a $S
      serve_once $s $d/cfg-nople.json -nople
      smoke_set nople "with --no-ple: started $([ $STARTED = 1 ] && echo yes || echo no), env $([ $ENVOK = 1 ] && echo OK || echo 'not OK'), chat $([ $CHATOK = 1 ] && echo OK || echo FAIL), fatal lines $([ "$(gst fatal_serve_$s-nople)" = PASS ] && echo none || echo SOME)"
      gate smoke_${s}_nople INFO "$(grep '^nople=' $SMK | cut -d= -f2-)"
    fi
  fi
  kc serve-$s
  return 0
}
left_out_step() {   # left_out_step STEP: a start gate of the step (foreign / swap / mem / timeout / void) FAILed -> echoes it
  local k; for k in foreign swap mem timeout void cut; do [ "$(gst ${k}_$1)" = FAIL ] && { echo ${k}_$1; return 0; }; done; return 1
}

# ---------------------------------------------------------------- refusals, the signal trap, the end
DRYREF=0
refuse() {   # refuse busy|hard WHY - before the gap, nothing changed. busy: exit 1 (the starter retries); hard: an alert, exit 6
  if [ $DRY = 1 ]; then DRYREF=$((DRYREF + 1)); say "DRY RUN: the real run would REFUSE ($1) here: $2"; return 1; fi
  echo "not started ($1): $2 - nothing changed" > $O/result.txt
  say "NOT STARTED ($1): $2 - nothing changed"
  if [ "$1" = hard ]; then
    notes_line "not started: $2 - nothing changed"
    alert "v0.2.17 gate 2C-shapes not started" "$(echo "$2" | cut -c1-120); nothing changed"; exit 6
  fi
  exit 1
}
hold() {   # the priority rule before the gap: final (exit 8), an alert, nothing changed
  if [ $DRY = 1 ]; then DRYREF=$((DRYREF + 1)); say "DRY RUN: the real run would be HELD by the priority rule here: $1"; return 1; fi
  echo "HELD by the priority rule (Karl 11-09), before the gap: $1 - nothing changed; the day-one work goes first (override: tmp/gate0217sh-priority-done with a dated reason line, only on Karl's word)" > $O/result.txt
  say "HELD (priority rule): $1 - nothing changed"
  notes_line "HELD by the priority rule before the gap: $1 - nothing changed; day-one work first"
  alert "v0.2.17 gate 2C-shapes held" "open Qwen4 Flash weights were found: the day-one work goes first; the gap did not start"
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
    st="the gap had already closed (port_gap4.sh end had run; the stop came during the CPU checks after it - rerun shape_rules0217.py decide)"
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
  alert "v0.2.17 gate 2C-shapes interrupted" "the driver was stopped; $( [ $ENDING = 1 ] && echo 'during the end: check 8080 before anything else' || { [ $GAPOPEN = 1 ] && echo 'the gap may still be open' || { grep -q '^gapend ' $G 2> /dev/null && echo 'the gap had already closed' || echo 'the gap was not open'; }; }); $l80"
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
      alert "v0.2.17 gate 2C-shapes stopped: kernel error" "a kernel error during gate 2C-shapes; it stopped at once; $(d8080); kwatch not cleared"
    else   # (ENDING stays 1: end has run and failed; no second end, no cleanup)
      alert "v0.2.17 gate 2C-shapes: kernel error, 8080 not back" "a kernel error during gate 2C-shapes and port_gap4 end failed: 8080 and the research queue need a look"
    fi
    after_gap
    finish "KERNEL ERROR during the gap - stopped at once, $([ $GAPOPEN = 0 ] && d8080 || echo '8080 NOT back (port_gap4.sh end failed)'); kwatch not cleared; partial results in decision.txt: $(cat $O/result-line.txt 2> /dev/null)" 3
  fi
  lock_sweep
  say "port_gap4.sh end: the daily back on 8080 - nothing switched"
  ENDING=1
  if ! $KR/port_gap4.sh end 8>&- 9>&- < /dev/null 2>&1 | tee -a $S; then
    say "port_gap4.sh end FAILED: 8080 and the research queue need a look"
    alert "v0.2.17 gate 2C-shapes: 8080 not back" "port_gap4 end failed after gate 2C-shapes; 8080 and the research queue need a look"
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


after_gap() {   # CPU only, nice 19, after the end: the decision (shape_rules0217.py decide on this gap's records)
  [ $MOCK = 1 ] && [ -n "${MOCK_AFTER_SLEEP:-}" ] && { say "(mock) after_gap sleeps $MOCK_AFTER_SLEEP s"; sleep $MOCK_AFTER_SLEEP; }
  rules decide $O --quiet > $O/decide.out 2>&1 || say "shape_rules0217.py decide failed - rerun it by hand ($PY $RULES decide $O): $(tail -1 $O/decide.out)"
  [ -f $O/decision.txt ] && tee -a $S < $O/decision.txt > /dev/null
  return 0
}

# ================================================================ 0 before the gap (no GPU; 8080 untouched)
: > $G
[ -n "$PREV" ] && say "an earlier attempt's outputs moved to $PREV"
say "v0.2.17 GATE 2C-SHAPES (work/r26/gate-0217sh/gap-shape0217.sh, the Qwen4 shape checks): upstream's geometry parity programs at flash_next / q4_mid / q4_big / q4_deep, the q2n pair on the port and stock v0.2.17, and a load + answer smoke per q4 shape, on r26-port0217 with P3's settings - measurements only, nothing switches$([ $DRY = 1 ] && echo ' [DRY RUN]')$([ $MOCK = 1 ] && echo ' [MOCK RUN: every tool a stub under scratch/mock]')"
say "steps: $STEPLIST"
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
# -- the files, the prep record, the builds (a missing piece is a refusal, never a crash)
if [ $MOCK = 0 ]; then
  for f in $RULES $LIB/with_server.sh $LIB/srv.sh $LIB/run.sh $LIB/kcheck.sh $LIB/guard.py $KR/port_gap4.sh $NOTE $BASE $AFR \
           $PROMPT_DIR/p2000.tokens $W/terminal/serve/server.py $STOPMON $ISTA1 $WS/work/r24/schedule/workwin.py; do
    [ -e $f ] || refuse hard "missing: $f"
  done
  [ -d $MTPRT ] || refuse hard "missing the MTP folder $MTPRT"
  grep -qE "^SERVED_KNOWN=\"[^\"]*$B_SHA" $KR/port_gap4.sh || refuse hard "work/r22/port_gap4.sh does not know the daily's engine $B_SHA"
  for p in $(pgrep -x ninja); do case $(readlink /proc/$p/cwd 2> /dev/null) in $W|$W/*) refuse busy "a ninja build runs in $(readlink /proc/$p/cwd) (pid $p)";; esac; done
  [ "$(memav)" -ge $MEM_FLOOR_GB ] || refuse busy "MemAvailable $(memav) GB is under the $MEM_FLOOR_GB GB floor"
fi
GPUS=$(jget $BASE "['env']['CUDA_VISIBLE_DEVICES']" 2> /dev/null)
[ -n "$GPUS" ] || refuse hard "no CUDA_VISIBLE_DEVICES in P3 ($BASE)"
ST_=$O/selftest-rules; [ $DRY = 1 ] && ST_=$GD/scratch/selftest-dry
if [ $MOCK = 0 ] || [ "${MOCK_SELFTEST:-0}" = 1 ]; then
  rules selftest $ST_ > $O/selftest-rules.out 2>&1 || refuse hard "shape_rules0217.py selftest failed ($(tail -1 $O/selftest-rules.out | cut -c1-160))"
  say "  $(tail -1 $O/selftest-rules.out)"; rm -rf $ST_
fi
if [ $MOCK = 1 ]; then   # (r23's mock form: the prep record, the build records and ninja are stubs; MOCK_VERIFY_FAIL steers the refusal)
  [ "${MOCK_VERIFY_FAIL:-0}" = 1 ] && refuse hard "the prep record does not match the disk: (mock) q4_big: pack file changed"
  HEAD=mockhead; say "  (mock) the prep record, the seven build records, ninja and the engine copies taken as checked"
else
  if [ -s $READY ]; then
    export SG_RECIPE=$(jget $READY "['recipe']")
    VF=$(rules verify $READY 2>&1); echo "$VF" | sed 's/^/  /' >> $S
    echo "$VF" | tail -1 | grep -q '^VERIFY OK' || refuse hard "the prep record does not match the disk: $(echo "$VF" | grep 'VERIFY:' | head -2 | tr '\n' ' ' | cut -c1-200)"
    say "  $(echo "$VF" | tail -1)"
  else refuse hard "no prep record $READY (run work/r26/gate-0217sh/shape_prep0217.sh all under nogap-run first)"; fi
  HEAD=$(git -C $W rev-parse HEAD 2> /dev/null)
  grep -q "(branch r26-port0217 $HEAD)" $E2/SOURCE 2> /dev/null || refuse hard "the port tree's HEAD ${HEAD:0:12} is not engine-r26p0217s2's (the gate's engine)"
  for r in geo-flash_next geo-q4_mid geo-q4_big geo-q4_deep geofile-q4_mid-${LAYERS}l geofile-q4_big-${LAYERS}l geofile-q4_deep-${LAYERS}l; do
    head -1 $PREP/$r.txt 2> /dev/null | grep -q 'build rc 0' && head -1 $PREP/$r.txt | grep -q "$HEAD" || refuse hard "results/r26/gate-0217sh-prep/$r.txt is not a clean build at HEAD ${HEAD:0:12}"
  done
  for r in $ROWS; do
    [ -s $PREP/names-$r.txt ] || refuse hard "no ctest list $PREP/names-$r.txt"
    B=$(build_of $r)
    for x in prefill_fused_iq_test qsa_prompt_attn_parity patch_guard_test; do [ -x $B/$x ] || refuse hard "missing $B/$x"; done
    if [ $DRY = 1 ]; then say "  (dry run: would check: ninja -C $B -n strata <GEO_TESTS> says 'no work to do')"; continue; fi
    NJ=$(ninja -C $B -n strata $GEO_TESTS 2>&1 | tail -1)
    [ "$NJ" = "ninja: no work to do." ] || refuse hard "$(basename $B) is not up to date with the tree (ninja -n: $(echo "$NJ" | cut -c1-120))"
  done
  for s in $SHAPES; do
    B=$W/build-$s-${LAYERS}l
    if [ $DRY = 0 ]; then
      NJ=$(ninja -C $B -n strata patch_guard_test 2>&1 | tail -1)
      [ "$NJ" = "ninja: no work to do." ] || refuse hard "$(basename $B) is not up to date with the tree (ninja -n: $(echo "$NJ" | cut -c1-120))"
    fi
    [ -x $B/strata ] && [ "$(sha12 $B/strata)" = "$(sha12 $ENGBASE/engine-r26p0217-$s-${LAYERS}l/strata 2> /dev/null)" ] \
      || refuse hard "engine-r26p0217-$s-${LAYERS}l is not build-$s-${LAYERS}l's strata (or one is missing)"
  done
  SH=$(git -C $W rev-parse 'v0.2.17^{commit}' 2> /dev/null)   # (the q2n confirmation) the stock builds at v0.2.17 exactly
  [ "$(git -C $SW rev-parse HEAD 2> /dev/null)" = "$SH" ] && [ -z "$(git -C $SW status --porcelain --untracked-files=no)" ] || refuse hard "the stock tree $SW is not v0.2.17 clean"
  for s in $SHAPES; do
    head -1 $PREP/stock-$s.txt 2> /dev/null | grep -q 'build rc 0' && head -1 $PREP/stock-$s.txt | grep -q "$SH" || refuse hard "results/r26/gate-0217sh-prep/stock-$s.txt is not a clean stock build at v0.2.17"
    [ -x $SW/build-$s/prefill_fused_iq_test ] && grep -qx prefill_fused_iq_test_q2n $PREP/names-stock-$s.txt 2> /dev/null || refuse hard "the stock build-$s has no prefill_fused_iq_test or no q2n entry"
    if [ $DRY = 0 ]; then
      NJ=$(ninja -C $SW/build-$s -n prefill_fused_iq_test 2>&1 | tail -1)
      [ "$NJ" = "ninja: no work to do." ] || refuse hard "the stock build-$s is not up to date (ninja -n: $(echo "$NJ" | cut -c1-120))"
    fi
  done
  say "  build records, ninja and engine copies checked (HEAD ${HEAD:0:12}; stock v0.2.17 ${SH:0:12} at q4_mid / q4_big / q4_deep)"
fi
cp $PREP/builds.txt $O/builds.txt 2> /dev/null || refuse hard "no $PREP/builds.txt"
free=$(df --output=avail -B1G $WS/results | tail -1 | tr -d ' ')
[ "${free:-0}" -ge $FREE_GB ] || refuse hard "only ${free} GB free on results/ (the floor is $FREE_GB GB, as 2C-serve's)"   # (review 11-20, SHOULD 2)
rules rules $O/rules.txt | sed 's/^/  /' | tee -a $S
say "  estimate: ~67 min with 8080 down (v0.2.16's run: the parity rows 10.2 / 15.6 / 22.2 / ~13, the smokes ~1 each, the q2n pairs ~0.3 each, begin + end ~3.5); each parity row starts only with its own minimum (${PAR_MIN[flash_next]} / ${PAR_MIN[q4_mid]} / ${PAR_MIN[q4_big]} / ${PAR_MIN[q4_deep]} min); deadline $MAXM min for new steps after the gap opens; 8080 down $((MAXM + WORST_OVER)) min at most"
if [ $DRY = 1 ]; then
  say "DRY RUN: would check that no other gap / test lock / model server but the daily ($B_SHA) / 8081 listener is there, the card map against nvidia-smi, that the kernel-log watcher runs, a kernel check, and the window for $((MAXM + WORST_OVER)) min"
  say "DRY RUN: the gap would now run:"
  say "  GAP_MAX_MIN=$((MAXM + WORST_OVER)) PG_MAY_START='shape_rules0217.py window $((MAXM + WORST_OVER))' $KR/port_gap4.sh begin \"$HOLDTAG: ...\"; the watchdog; the priority rule; deadline $MAXM min after it opens; then:"
  for st in $STEPLIST; do
    r=${st#*:}; B=$(build_of $r)
    case $st in
      parity:*) say "  parity $r (starts only with ${PAR_MIN[$r]} min left): env CUDA_VISIBLE_DEVICES=$GPUS timeout <<= $CTEST_CAP min> ctest --test-dir $B -R '^(<$(cat $PREP/names-$r.txt 2> /dev/null | wc -l) names of names-$r.txt>)\$' -E qsa_rows_bench --timeout 300 --no-tests=error --output-junit $O/parity/$r/junit.xml"
                [ $r = flash_next ] || say "    + the q2n pair: ctest --test-dir $B -R '^prefill_fused_iq_test_q2n\$' -E qsa_rows_bench --output-on-failure; the same on $SW/build-$r (stock v0.2.17); shape_rules0217.py q2n"
                say "    + $B/prefill_fused_iq_test --edge --no-timing; $B/qsa_prompt_attn_parity; env CUDA_VISIBLE_DEVICES= $B/patch_guard_test $(model_of $r); shape_rules0217.py parity; kcheck (one watched job, limit $(( CTEST_CAP + 24 )) min)";;
      smoke:*) d=$O/smoke/$r; mkdir -p $d/run
               prf=$(ls $MOD/pack0217-$r-${LAYERS}l/expert-profile-*.bin 2> /dev/null | head -1)
               rules cfg $r --exe $ENGBASE/engine-r26p0217-$r-${LAYERS}l/strata --gguf $MOD/$r-${LAYERS}l.gguf --pack $MOD/pack0217-$r-${LAYERS}l \
                 --profile ${prf:-$MOD/pack0217-$r-${LAYERS}l/expert-profile-4xN.bin} --log $LOGD/engine-g0217sh-$r.log --cwd $d/run --manifest $d/manifest.json --out $d/cfg.json | sed 's/^/    /' | tee -a $S
               say "  smoke $r: ENVX=\"STRATA_GUARD_LIST=1 STRATA_MANIFEST=...\" $LIB/run.sh $LP-$r-probe $d/cfg.json p2000 16 -> shape_rules0217.py guards; $LIB/with_server.sh $LP-$r $d/cfg.json -- \"shape_rules0217.py envcheck ...; shape_rules0217.py chat http://127.0.0.1:8081 --max-tokens 32\" -> manifest, fatal lines; --no-ple once if it did not start";;
    esac
  done
  say "  the lock sweep; $KR/port_gap4.sh end; kcheck; shape_rules0217.py decide $O; NOTES.md line; ntfy note"
  say "DRY RUN done: $DRYREF refusal(s) would stop the real run now (expected before the prep: no READY.json, no builds)"
  exit 0
fi
preflight
if [ $MOCK = 0 ]; then
  [ -f $WS/tmp/r19/kwatch.pid ] && kill -0 "$(cat $WS/tmp/r19/kwatch.pid)" 2> /dev/null || refuse hard "the kernel-log watcher is not running"
  [ -e $KERR ] && refuse hard "a kernel-error marker is present (tmp/r19/KERNEL_ERROR): Karl clears kwatch"
  $LIB/kcheck.sh g7s-pre > /dev/null 8>&- 9>&- < /dev/null || refuse hard "a kernel check fails before the gap"
else
  [ -e $KERR ] && refuse hard "a kernel-error marker is present (mock)"
fi
build_active && refuse busy "a build unit ($BUILD_UNITS) is active again"
hold_foreign && refuse busy "the research queue is held by someone else (bench2.hold: $(head -c 120 $HOLD 2> /dev/null | tr '\n' ' '))"
PR=$(afr priority --state $STATE --override $PRIO_DONE); PRC=$?
case $PRC in 0) prio_note "$PR";; 10) hold "$(echo "$PR" | cut -c1-300)";; *) refuse busy "the priority rule cannot be checked: $PR";; esac
ww_check $((MAXM + WORST_OVER))
trap on_signal TERM INT HUP

# ================================================================ 1 the gap
GAP_MAX_MIN=$((MAXM + WORST_OVER)) PG_MAY_START="$PY $RULES window $((MAXM + WORST_OVER))" \
  $KR/port_gap4.sh begin "$HOLDTAG: our port's parity programs, the q2n pair on stock v0.2.17 and a smoke start at q4_mid / q4_big / q4_deep with P3's settings (measurements only, nothing switches)" 8>&- 9>&- < /dev/null 2>&1 | tee -a $S; BRC=${PIPESTATUS[0]}
if ! { [ -s $LOCKPID ] && kill -0 "$(cat $LOCKPID)" 2> /dev/null; }; then
  grep -qF "$HOLDTAG" $HOLD 2> /dev/null && rm -f $HOLD
  [ "$BRC" = 75 ] && refuse busy "outside the working window: it closed while port_gap4.sh begin waited (checked right before the lock; 8080 untouched, nothing measured)"
  refuse busy "the gap did not open (our hold removed)"
fi
GAPOPEN=1; T0=$(date +%s); T0T=$(uptk); DEADLINE=$(( T0 + MAXM * 60 ))
PRE=$( { for x in $ENGNAMES; do pgrep -x $x; done; } | sort -un | tr '\n' ' ')   # (never this gap's to stop)
echo "$T0 $(date -Is)" > $O/t0.txt
[ -n "$PRE" ] && say "engine processes running as the gap opened (8080's, stopping; never stopped by this gap): $(pre_alive)"
if [ $MOCK = 0 ]; then
  ( exec 8>&- 9>&- < /dev/null > /dev/null 2>&1; sleep $(( (MAXM + WORST_OVER + 5) * 60 )); kill -0 $$ 2> /dev/null && [ -s $LOCKPID ] && kill -0 "$(cat $LOCKPID)" 2> /dev/null \
      && notify-send -a "Strata gaps" -u critical "v0.2.17 gate 2C-shapes overrun" "gate 2C-shapes is still open $((WORST_OVER + 5)) min past its deadline (past its worst case): 8080 may be down" ) &
  WDG=$!
elif [ -n "${MOCK_WDG_S:-}" ]; then
  ( exec 8>&- 9>&- < /dev/null > /dev/null 2>&1; sleep $MOCK_WDG_S; kill -0 $$ 2> /dev/null && [ -s $LOCKPID ] && kill -0 "$(cat $LOCKPID)" 2> /dev/null \
      && echo "mock watchdog: the gap is still open past its deadline" >> $M/wdg.log ) &
  WDG=$!
fi
# (r23 review 11-09 #10) begin may have waited hours: the tree once more
HEADMOVED=0; [ $MOCK = 1 ] || [ "$(git -C $W rev-parse HEAD)" = "$HEAD" ] || { say "the tree moved while begin waited"; HEADMOVED=1; }
if [ $MOCK = 0 ]; then for i in $(seq 60); do [ -z "$(engines_left)" ] && [ "$(memav)" -ge 40 ] && break; sleep 2; done; fi
say "8080 down: engines left:$(engines_left | sed 's/^/ /;s/^ $/ none/') MemAvailable $(memav) GB; deadline $(date -d @$DEADLINE '+%H:%M') ($MAXM min)"
kc open || { end_gap; }
[ $HEADMOVED = 1 ] && { gate skip_all INFO "the tree moved while begin waited"; end_gap; finish "not run: the tree moved while the gap waited (nothing run, the daily back)" 2; }
if [ -n "$(engines_left)" ]; then
  EL5="$(engines_left)"; PA=$(pre_alive)
  say "engine processes still running 120 s after 8080 stopped: $EL5 - nothing run; from before the gap (left alone, never killed): ${PA:-none}"
  gate skip_all INFO "engines left after 8080 stopped"
  end_gap
  finish "not run: engines still running after 8080 stopped ($EL5; from before the gap, left alone: ${PA:-none}); nothing measured, the daily back" 5
fi
prio "the first step (the gap had waited in port_gap4.sh begin)"

# ---- 2 the rows (r23's order: q4_deep's smoke before its parity programs - its kernels have Flash-Next's shape constants, so
# its parity row should repeat the reference row; if the deadline cuts something, it cuts the least informative step)
for st in $STEPLIST; do
  kerr_check
  { [ $KFAIL = 1 ] || [ $PRIO = 1 ]; } && break
  ${st%%:*} ${st#*:}
done

# ---- 3 the lock sweep, the daily back, the decision
DOWN_WORK=$(( ($(date +%s) - T0) / 60 ))
say "the gap's work took $DOWN_WORK min (deadline $MAXM)"
kerr_check
end_gap
DOWN=$(( ($(date +%s) - T0) / 60 ))
KA=ok; KWHY=""
[ -e $KERR ] && { KA=FAILED; KWHY="kwatch's marker appeared during port_gap4.sh end: $(head -c 120 $KERR | tr '\n' ' ')"; }
$LIB/kcheck.sh g7s-after > /dev/null 8>&- 9>&- < /dev/null || { KA=FAILED; KWHY="${KWHY:+$KWHY; }the kernel check after the daily came back failed (see kwatch.log)"; }
[ $KA = ok ] && gate kcheck_after PASS "the kernel check after the daily came back" || gate kcheck_after FAIL "$KWHY"
say "8080 was down for about $DOWN min; kernel check after the gap: $KA"
[ $KA = ok ] || alert "v0.2.17 gate 2C-shapes: kernel error after the steps" "$KWHY; $(d8080); kwatch not cleared"
after_gap
RL=$(cat $O/result-line.txt 2> /dev/null || echo "decision missing - rerun shape_rules0217.py decide")
if [ $KA != ok ]; then
  finish "KERNEL ERROR after the gap's steps ($KWHY) - $(d8080) ($DOWN min after the open), kwatch not cleared, nothing switched; the results: $RL" 3
fi
if [ $PRIO = 1 ]; then
  alert "v0.2.17 gate 2C-shapes stopped" "open Qwen4 Flash weights were found during the gap: it ended early, the daily is back; the day-one work goes first"
  finish "STOPPED by the priority rule (Karl 11-09: day-one work first; $PRIOWHY); the daily back after $DOWN min, nothing switched; what ran: $RL" 8
fi
NT=$(sed -n 1p $O/verdict.txt 2> /dev/null)
note "v0.2.17 gate 2C-shapes done" "$(echo "$NT" | cut -c1-160) (8080 back after $DOWN min; nothing switched)"
finish "DONE (measurements only, nothing switched; 8080 down $DOWN min; kernel check after: $KA): $RL" 0

#!/bin/bash
# gap-gateocqs.sh - the OCQ SPEED GATE (2026-11-30, Karl 11-30 item 2: OWN_CPU_QUANT=ON, exactness then speed; the exactness: OCQ EXACT,
# results/r26/GATE-OCQ-RESULT-1130.md), written by work/r26/gate-ocqs/scratch/make_gateocqs.py from the reviewed final speed
# comparison (work/r26/gate-0217p3f, run 11-23). THE ARMS NOW: B = the daily as served = P3 (results/r26/port0217/r26-port0217-p3.json
# on engine-r26p0217s2 f078f2684360, its own reader at 2,000); P3 = THE CANDIDATE, the same served file with one difference - the engine
# engine-r26p0217s2-ocq 02bb6c6da19f (-DSTRATA_OWN_CPU_QUANT=ON; the arm keeps its letter P). Every verdict word says ON. The rest is the
# reviewed gate's: decode 4 v 4 on the seeded six (the adjusted metric at 2.3 / 3.03 / 4.2), cold 16K / 128K / 200K with the warm
# follow-ups, the mid-size 24K / 32K / 45K (finite), the short prompts, the needles; INSTR the one deviation on both arms.
# The original's text follows, renamed (old daily -> P3, P3's engine -> the ON engine):

# gap-gateocqs.sh - r26 (written 2026-11-23 at the desk, NOT RUN; only --dry-run and the --mock test ran): THE FINAL SPEED
# COMPARISON P3 V THE DAILY (Karl 11-19: "Before any switch, the final port-vs-daily speed comparison uses exactly the config that
# would be served"; Karl 11-21: P3 = results/r26/port0217/r26-port0217-p3.json, on engine-r26p0217s2 f078f2684360 = v0.2.17 + 39
# commits: STRATA_GR_FORK=1, STRATA_POOL_DEP=1, STRATA_PREFILL_V2=1). A MEASUREMENT GATE: per part "P3 at least as fast" or "P3
# slower" (gate 2B's words) and the plain words beside them; nothing switches - the switch proposal is Karl's. B = the daily as
# served (results/r26/port0217/r26-port0217-p3.json on engine-r26p0217s2 f078f2684360); P3 = P3 as served. gate 2B's driver (work/r25/gate-0216s2b/
# gap-gateocqs.sh, reviewed 11-19; results/r25/GATE-2B-RESULT-1120.md) by work/r26/gate-ocqs/scratch/make_gateocqs.py
# (every change counted there), its machinery kept verbatim - the refusals before the gap, port_gap4.sh begin / end with
# PG_MAY_START = the working-window rule (2B's window_ok: weekday 07:00-18:00 + Karl's workwin.py), the test lock, the
# kernel-error stop and kernel checks, the lock-fd rule (every child with 8>&- 9>&-), the priority rule, the watchdog past the
# worst case, the deadline, the per-run limits, the standing swap rule, the MemAvailable watch, the foreign-GPU-user check, the
# card map against nvidia-smi, the lock sweep, the pid file, the signal trap, critical "Strata gaps" alerts, --dry-run, --mock -
# and its parts unchanged in method (the cold prompts 16K / 128K / 200K with the warm follow-ups and the needles, the short
# prompts, the decode 4 v 4 on the seeded six on the acceptance-adjusted metric at slopes 2.3 / 3.03 / 4.2). ADDED: THE
# MID-SIZE COLD PROMPTS 24K / 32K / 45K on each arm with the finite-logits check (Karl's insurance after the v0.2.20 desk check:
# the first token's logprobs - top 20 - finite, no #879 line, the needle; at the configs' own --prefill auto:16384), the plain
# words, and THE TWO PARTS: --part-a (cold + warm + mid-size) and --part-b (short + decode), each its own gap that begins by ~17:00
# (the whole gate in one gap begins by 16:15). The rules, frozen into the gate's rules.txt before the gap opens:
# work/r26/gate-ocqs/gateocqs_rules.py's docstring. MEASUREMENTS ONLY: 8080 stays the daily, nothing switches, nothing is
# built, no config of the served setup changes. Started by work/r26/gate-ocqs/gate-start.sh (a user unit) as a snapshot copy;
# every path is absolute; no cd anywhere.
# Usage: gap-gateocqs.sh [--dry-run | --mock] [--part-a | --part-b]; any other argument: nothing runs (exit 2). One instance at
# a time, whichever part (tmp/gateocqs.driver.pid: a second one exits 9 before it touches anything). Outputs: the whole gate
# results/r26/gate-ocqs, part A results/r26/gate-ocqs-a, part B results/r26/gate-ocqs-b.
#   0 BEFORE THE GAP (no GPU; 8080 untouched). It REFUSES (nothing changed) - exit 1 = busy (the starter retries), exit 6 =
#     a hard refusal (an alert), exit 8 = HELD by the priority rule (final, an alert) - unless:
#     - the working window holds for the whole run (gateocqs_rules.py window: Karl's workwin.py may-start AND weekday
#       07:00-18:00; the pre-gap estimate + the gap's worst case now, the worst case again right before begin and inside begin
#       as PG_MAY_START); the build units (BUILD_UNITS, the 2C-serve gate on P3's list) are inactive (a build beside a speed
#       measurement would load the CPU); the research queue is not held by anyone else; THE PRIORITY RULE (afetch_rules.py
#       priority; override tmp/gateocqs-priority-done, Karl's word only); the post-Phase-5 chain is not running; no other
#       gap, no held test lock, no model server but 8080's daily (f078f2684360), nothing on 8081; nvidia-smi answers within 20 s
#       and its uuid / name list matches the card map;
#     - the files are there; engine-r26p0217s2-ocq = 02bb6c6da19f = its SHA256 file = strata-r26p0217/build-r26-ocq/strata, SOURCE names
#       "v0.2.17 + 39 commits (branch r26-port0217 HEAD)" at the worktree's HEAD now, 39 commits, the tree clean;
#       engine-r26p0217s2 = f078f2684360; port_gap4.sh knows it; the port's configure log says 8-row windows; its CMakeCache.txt
#       has no STRATA_MMQ line and STRATA_OWN_CPU_QUANT:BOOL=ON and its SOURCE names STRATA_OWN_CPU_QUANT=ON; no ninja in the
#       port's tree; >= 100 GB free; MemAvailable >= 12 GB;
#     - gateocqs_rules.py's selftest; make_configsocqs.py make + check (P3 = make_p3.py's output from P2, P2 = its recipe
#       from 2A's P2; B, P3); PINS3 at P3's values on r26-port0217-p3.json and on the gate's P3.json; the decode plan
#       (confirm0213_rules.py plan: the seeded six); the prompt plan (the cold texts = stage 1's stored plan; the mid-size set);
#       the warm conversation rendered to the same ids on both server trees (a mismatch is a hard refusal); the rules frozen
#       into rules.txt;
#     - right before the gap: the busy checks again, the kernel-log watcher runs, no kernel-error marker, a kernel check, the
#       window again.
#   1 port_gap4.sh begin (GAP_MAX_MIN = the worst case, PG_MAY_START = the window); the engines gone and MemAvailable >= 40
#     GB (120 s at most; engines still there: the gap ends, exit 5); PRE = the engine processes running as the gap opened
#     (never stopped by this gap); a kernel check; the watchdog; the priority rule again
#   2 (part A) COLD PROMPTS + WARM FOLLOW-UPS: 18 fresh test servers (16K / 128K / 200K x B / P3 x 3 passes in turned order:
#     stage 1's order), prompt_client.py --size S: stage 1's cold prompt, then 4 follow-up turns on that cached conversation (1
#     uncounted; each judged by the read-count rule)
#   3 (part A) THE MID-SIZE COLD PROMPTS: 6 fresh test servers (24K / 32K / 45K x B then P3), prompt_client.py --mid S: one cold
#     prompt with "logprobs": true, "top_logprobs": 20; then nf_TAG (no #879 / non-finite line in its engine-log slice and
#     server log)
#   4 (part B) SHORT PROMPTS: 6 fresh test servers (B P3 / P3 B / B P3), prompt_client.py --short: 12 cold prompts of ~300-900
#     tokens (4 uncounted warm-up, 8 counted)
#   5 (part B) DECODE: B1 P2 P3 B4 B5 P6 P7 B8 (the letter the arm - P = P3 -, the digit the place), each a fresh test server,
#     confirm_client.py --set main (the seeded six) - stage 1's / 2B's
#   EVERY server start: port0211_rules.py envcheck --ngpu 2 --pins, gateocqs_rules.py armenv (the binary's sha, the fetch /
#     instrumentation / fork / v2 / v0.2.17-pin keys, the parent's --config; --dump: the engine's environment), the fetch=2 start
#     line, the fatal lines, no foreign GPU user, THE SWAP RULE (standing, Karl 10-26 / 10-27: engine VmSwap > 0, or swap-ins /
#     swap-outs in 5 samples in a row adding up to >= 4 MB, swap-outs only after the step's first episode - that one is logged
#     only), the MemAvailable watch, the client chain's rc, test_cleanup, a kernel check. EVERY RUN has a time limit (~2-4x its
#     expected minutes): past it its tree is stopped by PID (timeout_TAG, left out) and the gap goes on.
#   6 kerr_check; the gapend line; the lock sweep, port_gap4.sh end (the daily back), a kernel check; then (CPU, nice 19): on
#     every counted P3 start - the start lines (all five wanted lines, v2's among them, and THE FORK ON in the engine's
#     environment: sl_TAG), lossless, #3961's line; the continuations in P3's decode starts (part B); gateocqs_rules.py
#     decide -> verdict.txt / decision.txt / .json; result.txt, a NOTES.md line, a non-urgent ntfy note. NOTHING SWITCHES.
# The priority rule is checked again before each part and each start: a find stops new steps, the decision is written on
# what ran and the gap ends cleanly (8080 back): exit 8 and an alert.
# TIME with 8080 down (2B's measured gap 11-19/20: 48 min for its 32 starts and the end; stage 1's starts: 16K cold 57 s, 128K
# 83 s, 200K 98 s, a decode start 2.1 min, port_gap4.sh end 20 s; a mid-size start ~65-75 s = a server start ~53 s + a 24K-45K
# read at ~4,400 tok/s + 32 tokens):
#   the whole gate: open ~1, cold + warm ~25.5, mid ~7.5, short ~6.5, decode ~17, the end ~1 -> ~59 min; deadline GOS_MAX_MIN
#     (default 85); WORST CASE 105 (85 + the longest overrun of a step started inside its minimum, a 200K start 6 - 3 = 3, + the
#     lock sweep and port_gap4.sh end ~8 + the open's wait ~2 + slack: WORST_OVER 20); begin by 16:15 (start the unit by 16:05);
#   part A: open ~1, cold + warm ~25.5, mid ~7.5, the end ~1 -> ~35 min; deadline 45; WORST CASE 60 (WORST_OVER 15); begin by
#     17:00 (start the unit by 16:50);
#   part B: open ~1, short ~6.5, decode ~17, the end ~1 -> ~26 min; deadline 40; WORST CASE 55 (WORST_OVER 15); begin by 17:05
#     (start the unit by 16:55).
#   A step before the decode starts only if its minimum AND the decode's 8 x 3 min fit (the fitsr reserve: the decode is never
#   cut by an overrun before it; 0 in part A, which has no decode).
# THE KERNEL-ERROR POLICY (Karl 11-09): any new Xid or kernel error (kwatch's tmp/r19/KERNEL_ERROR, polled every 2 s while
# a test engine runs: this gap's programs - and the running job's tree - are killed at once, and again at every poll while
# the marker exists; checked before every step; or a kernel check failing) stops the gap at once: the lock sweep,
# port_gap4.sh end (the daily back), a critical alert, the result "KERNEL ERROR during the gap - stopped at once, ...", exit 3.
# kwatch is NOT cleared.
# Exit 0 done, 1 busy (refused, nothing changed), 2 a bad argument, 3 a kernel error / kernel check failure, 4 port_gap4.sh
# end failed, 5 not run: engines still running after 8080 stopped, 6 hard refusal (alert), 7 stopped by a signal (alert), 8
# the priority rule, 9 another instance runs.
# --dry-run: the pre-gap checks that read only (a refusal is printed and the plan goes on; the research-queue hold file is
# only tested for existence, never read), the rules' selftest, the configs, the pins, the plans and the frozen rules (all
# under work/r26/gate-ocqs/scratch/), then the plan of every command, printed; no lock, no GPU query, no kernel check, no
# port_gap4, no request to any port.
# --mock: (work/r26/gate-ocqs/gap-mock-test.sh only) every tool a stub under work/r26/gate-ocqs/scratch/mock (the prompt
# client's stub runs the REAL prompt_client.py against its fake server); the rules run for real on the stubs' outputs and
# stored data; never kills a real process, never queries the GPU (nvidia-smi is a stub), writes no NOTES.md / alert / ntfy.
# MOCK_* variables steer the stubs.
set -u -o pipefail
exec 8>&- 9>&-     # no inherited lock descriptor reaches a child (this script holds none itself)
WS=/home/USER/ai-speed-testing/strata-compare
case "$#:${1:-}|${2:-}" in "0:|"|"1:--dry-run|"|"1:--mock|"|"1:--part-a|"|"1:--part-b|"|"2:--dry-run|--part-a"|"2:--dry-run|--part-b"|"2:--mock|--part-a"|"2:--mock|--part-b") ;; *) echo "usage: gap-gateocqs.sh [--dry-run | --mock] [--part-a | --part-b] (got '$*'): nothing run"; exit 2;; esac
GD=$WS/work/r26/gate-ocqs
DRY=0; [ "${1:-}" = --dry-run ] && DRY=1
MOCK=0; [ "${1:-}" = --mock ] && MOCK=1
M=$GD/scratch/mock
PART=all; case " $* " in *" --part-a "*) PART=A;; *" --part-b "*) PART=B;; esac
SUF=""; [ $PART = A ] && SUF=-a; [ $PART = B ] && SUF=-b
[ $MOCK = 1 ] && { [ -x $M/lib/with_server.sh ] || { echo "--mock needs work/r26/gate-ocqs/gap-mock-test.sh's stubs"; exit 2; }; }
# ---- one instance at a time: before anything touches the output folder; the pid file is not inside it
PIDF=$WS/tmp/gateocqs.driver.pid; [ $MOCK = 1 ] && PIDF=$M/driver.pid
alive_driver() { [ -n "$1" ] && kill -0 "$1" 2> /dev/null && tr '\0' ' ' < /proc/$1/cmdline 2> /dev/null | grep -q 'gap-gateocqs'; }
if [ $DRY = 0 ]; then
  for try in 1 2; do
    ( set -o noclobber; echo $$ > $PIDF ) 2> /dev/null && break
    op=$(cat $PIDF 2> /dev/null)
    if alive_driver "$op"; then echo "another gap-gateocqs.sh (pid $op) is running: not started, nothing touched"; exit 9; fi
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
[ $MOCK = 0 ] && unset WORKWIN_NOW WORKWIN_STATE GOS_NOW   # (the window's test overrides never reach a real run)
export PROMPT_DIR=$WS/bringup/out/r20a/prompts EVICT_GLOB="$WS/models/ISTA-GSQ-RCO/IQ3_S/*.gguf"
P=$WS/.venv/bin/python; PY="$P -I -B"
GR=$GD/gateocqs_rules.py; MK=$GD/make_configsocqs.py; PCL=$GD/prompt_client.py; SWR=$WS/work/r23/switch-gap/switch_rules.py
AFR=$WS/work/r23/afetch-gap/afetch_rules.py; RU=$WS/work/r23/port0211_rules.py; RUE=$RU
CRF=$WS/work/r23/confirm-0213/confirm0213_rules.py; CLIENT=$WS/work/r23/confirm-0213/confirm_client.py
KR=$WS/work/r22; LIB=$WS/bringup/lib; PATCHTEST=$WS/bringup/patchtest.sh
O=$WS/results/r26/gate-ocqs$SUF; LOGD=$WS/logs/r26/gateocqs$SUF
[ $DRY = 1 ] && { O=$GD/scratch/gate-dry$SUF; LOGD=$GD/scratch/gate-dry-logs$SUF; }
W28=$WS/strata-r26p0217/terminal; W17=$WS/strata-r26p0217
EAF=$WS/engine-r26p0217s2; E2=$WS/engine-r26p0217s2-ocq
OLDR=$WS/engine-r25p0216vision/strata-vision; OLDR_SHA=5f99ff778671; NEWR=$WS/engine-r25p0216vision/strata-vision   # (review S3: the arms keep their readers)
BRANCH=r26-port0217; NCOMMITS=39; BASE=v0.2.17
C=$WS/configs; S2A=$WS/results/r25/port0216/r25-port0216-s2.json; S2=$WS/results/r26/port0217/r26-port0217-s2.json
P3=$WS/results/r26/port0217/r26-port0217-p3.json; MKP3=$WS/work/r26/p3/make_p3.py; MKID=$WS/work/r26/gate-0217id/make_configs0217id.py
SRC_S2A=""; SRC_S2=""; SRC_P3=""   # (the mock's bad copies only)
S1PLAN=$WS/results/r25/gate-0216s1/coldplan.json
SLOGDIR=$WS/bringup/out/logs
LOCKPID=$WS/tmp/port-gap.lockpid; HOLD=/home/USER/ai/deep-research/tmp/bench2.hold
NOTE=$WS/configs/usability/bin/ntfy-note.py
STATE=$WS/work/qwen4-kit/hfwatch/state.json; PRIO_DONE=$WS/tmp/gateocqs-priority-done
SRVSH=$LIB/srv.sh; STOPMON=$WS/scripts/stopmon.sh
BUILD_UNITS="build-r26p0217ocq build-r26p0217 build-r26p0217t build-v0217stock build-vision0217 build-r25p0216s2 build-r25p0216s2t build-r25p0216rr build-r25p0216rr-tests shape-prep0216 build-vision0216 sh0217-prep1 sh0217-b-flash_next sh0217-b-q4_mid sh0217-b-q4_big sh0217-b-q4_deep sh0217-b-q4_mid-4l sh0217-b-q4_big-4l sh0217-b-q4_deep-4l sh0217-s-q4_mid sh0217-s-q4_big sh0217-s-q4_deep sh0217-prep2"
CFGLOG_P=$WS/results/r26/port0217ocq/logs/build-r26-ocq-configure.log
GGUF=$WS/models/ISTA-GSQ-RCO/IQ3_S/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_S-00001-of-00002.gguf; MTPRT=$WS/strata-v0115/mtp/rt
B_SHA=f078f2684360; P_WANT=02bb6c6da19f; P_SHA=""   # (P_WANT: the build P3 names)
GPUS="GPU-UUID-RTX5080,GPU-UUID-RTX4060TI"
declare -A CARD=([5080]=GPU-UUID-RTX5080 [4060ti]=GPU-UUID-RTX4060TI)
HOLDTAG="OCQ speed gate$([ $PART != all ] && echo " part $PART")"
in_part() { case "$PART:$1" in all:*|A:cold|A:mid|B:short|B:decode) return 0;; esac; return 1; }   # (the rules' PARTS)
case $PART in   # (the deadline for new steps and the worst case past it, per part: see the header)
  all) MAXM=${GOS_MAX_MIN:-85}; WORST_OVER=20;;
  A) MAXM=${GOS_MAX_MIN:-45}; WORST_OVER=15;;
  B) MAXM=${GOS_MAX_MIN:-40}; WORST_OVER=15;;
esac
PRE_MIN=10   # (the pre-gap estimate: the selftest, the configs, the plans ~1 min + slack)
DEC_MIN=3; SH_MIN=2; MP_MIN=2
DEC_LIM=5; SH_LIM=4; MP_LIM=4; RW_S=2   # each run's limit in min, ~2-4x its expected time
DEC_REST=$(( 8 * DEC_MIN )); in_part decode || DEC_REST=0   # 24: what every step before the decode leaves free for it
declare -A CP_MIN=([16k]=2 [128k]=2 [200k]=3) CP_LIM=([16k]=4 [128k]=5 [200k]=6)
NVSMI_T=20; GPUCLEAR_N=12; GPUCLEAR_S=5; GW_S=5; KL_S=2; KGRACE_N=10; KGRACE_S=2; KTERM_S=10; MEM_FLOOR_GB=12; FREE_GB=100
ENGNAMES="strata strata-host"; LOCKF=$WS/tmp/gpu-test.lock
KERR=$WS/tmp/r19/KERNEL_ERROR   # kwatch's marker of a kernel error (never taken from the environment, never cleared here)
LP=gos$(date +%m%d%H%M)
MOCKENV=""; NOSHA=""
if [ $MOCK = 1 ]; then   # every tool, folder and lock file under scratch/mock; the real configs and stored results are only read
  O=$M/out; LIB=$M/lib; KR=$M/kr; RUE=$M/ru/port0211_rules.py; PATCHTEST=$M/lib/patchtest.sh; LOGD=$M/logs
  CLIENT=$M/clients/confirm_client.py; PCL=$M/clients/prompt_client.py; SLOGDIR=$M/slogs; LOCKPID=$M/lockpid
  HOLD=$M/hold; NOTE=$M/lib/ntfy-note.py; STATE=$M/state.json; PRIO_DONE=$M/gateocqs-priority-done; SRVSH=$M/lib/srv.sh
  STOPMON=$M/lib/stopmon.sh; BUILD_UNITS="gos-mock-no-such-unit"; KERR=$M/kernel_error; LOCKF=$M/gpu-test.lock
  EAF=$M/engines/engine-r26p0217s2; E2=$M/engines/engine-r26p0217s2-ocq; OLDR=$M/readers/old-reader; NEWR=$M/readers/new-reader
  SRC_S2A=${MOCK_S2A:-}; SRC_S2=${MOCK_S2:-}; SRC_P3=${MOCK_P3:-}   # (the real configs, read only; MOCK_P3: a bad copy)
  ENGNAMES=gosmock-eng; MOCKENV=" --mock-env $M/engine-env.json"; NOSHA=--no-sha; RW_S=0.3
  NVSMI_T=1; GPUCLEAR_N=2; GPUCLEAR_S=1; GW_S=0.3; KL_S=0.3; KGRACE_N=3; KGRACE_S=0.2; KTERM_S=1
  export PATH=$M/bin:$PATH        # (nvidia-smi is a stub there)
  export WORKWIN_STATE=$M/ww.json WORKWIN_NOW="${MOCK_NOW:-2026-11-18 09:00}" GOS_NOW="${MOCK_NOW:-2026-11-18 09:00}"
fi
CF=$O/configs; S=$O/summary.txt; G=$O/gates.txt; EL=$O/englog; FG=$O/foreign; RQ=$O/req; CO=$O/cold; SHO=$O/short; MO=$O/mid
WSO=$O/with_server; PLAN=$O/reqplan.json; PPLAN=$O/promptplan.json
PREV=""
if [ $DRY = 0 ] && [ $MOCK = 0 ] && [ -n "$(find $EL $RQ $CO $SHO $MO $FG -mindepth 1 -print -quit 2> /dev/null; ls $O/t0.txt 2> /dev/null)" ]; then
  # (only what a gap writes counts: a refused attempt leaves configs/, the plans and empty folders, which are rewritten)
  PREV=$O-prev-$(date +%m%d-%H%M%S); mv $O $PREV                                 # the rules judge only this attempt's files
fi
[ $DRY = 1 ] && rm -rf $O $LOGD
[ $MOCK = 1 ] && rm -rf $O
mkdir -p $O $CF $EL $FG $RQ $CO $SHO $MO $WSO $LOGD
echo $PART > $O/part.txt   # (the rules judge this run's parts only)
[ $DRY = 0 ] && [ $MOCK = 0 ] && mkdir -p $WS/tmp/r26 $WS/logs/r26
say() { echo "=== $(date '+%F %T') $*" | tee -a $S; }
gate() { echo "$1 $2 ${*:3} [gos $(date '+%m-%d %H:%M')]" >> $G; say "  gate $*"; }
gst() { grep "^$1 " $G 2> /dev/null | tail -1 | cut -d' ' -f2; }   # a gate's last status ("" = not written)
swr() { nice -n 19 $PY $SWR "$@" 8>&- 9>&- < /dev/null; }        # switch_rules.py (CPU only)
gr() { nice -n 19 $PY $GR "$@" 8>&- 9>&- < /dev/null; }          # gateocqs_rules.py (CPU only)
afr() { nice -n 19 $PY $AFR "$@" 8>&- 9>&- < /dev/null; }        # afetch_rules.py (its priority rule)
ru() { nice -n 19 $PY $RU "$@" 8>&- 9>&- < /dev/null; }          # port0211_rules.py (CPU subcommands)
mocked() { [ $DRY = 1 ] || [ $MOCK = 1 ]; }
alert() { mocked && { say "(dry run / mock: would alert: $1 - $2)"; return 0; }; notify-send -a "Strata gaps" -u critical "$1" "$2" 2> /dev/null || true; }
note() { mocked && { say "(dry run / mock: would send the ntfy note: $1 - $2)"; return 0; }; $NOTE "$1" "$2" >> $S 2>&1 8>&- 9>&- < /dev/null || say "(the ntfy note did not go out)"; }
notes_line() { mocked && { say "(dry run / mock: would add to NOTES.md: $1)"; return 0; }; printf -- '- %s OCQ SPEED GATE%s (the final comparison P3 v the daily; work/r26/gate-ocqs/gap-gateocqs.sh, results/r26/gate-ocqs%s/): %s\n' "$(date '+%m-%d %H:%M')" "$([ $PART != all ] && echo " PART $PART")" "$SUF" "$1" >> $WS/NOTES.md; }
KFAIL=0; PRIO=0; GAPOPEN=0; ENDING=0; T0=$(date +%s); DEADLINE=$(( T0 + MAXM * 60 )); WDG=""; KILLED=0; JP=""
PRE=""; T0T=0; CLK=$(getconf CLK_TCK)   # T0T = the gap's open in clock ticks since boot (the processes' start ticks: the same clock)
kc() { $LIB/kcheck.sh "gos-$1" > /dev/null 8>&- 9>&- < /dev/null || { say "KERNEL CHECK FAILED after $1"; KFAIL=1; gate kfail FAIL "after $1"; return 1; }; }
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
  mkdir $O/kerr.seen.d 2> /dev/null && echo "kstop INFO a kernel-error marker seen during ${1:-a step} [gos $(date '+%m-%d %H:%M:%S')]" >> $G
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
  [ -n "$(gst priority_override)" ] || { gate priority_override INFO "$(echo "$1" | tail -1 | cut -c1-300)"; say "  THE PRIORITY HOLD IS OVERRIDDEN (tmp/gateocqs-priority-done): the gap goes on"; };; esac; }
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
  # --pins: the engine AND its parent server.py; gateocqs_rules.py armenv: the binary's sha, the fetch / INSTR / fork / v2 /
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
  ( env PAID_SEARCH_KIND=test $LIB/with_server.sh $lab $cfg -- "$PY $RUE envcheck $exe $cfg --ngpu 2 --pins --gate env_$tag --gates $G && $PY $GR armenv $exe $cfg --sha $ash --dump $EL/$tag.env.json --gate fenv_$tag --gates $G$MOCKENV && $PY $GR readers $OLDR $NEWR --gate rdr_$tag --gates $G && ${cmd//@OFF@/$off}; echo \"$tag chain rc \$?\"" 8>&- 9>&- < /dev/null > $WSO/$tag.txt 2>&1 ) &
  JP=$!
  wstart $tag
  rwstart $JP $lim $tag
  wait $JP; JP=""
  rwstop
  kerr_check   # (a kernel error during the run: kfail is written before this start's own gates - they are "seen at the stop")
  grep -E "engine pid [0-9]+:|ENV CHECK|ARM ENV|ready|exited|refus|Error|GUARD|Traceback|chain rc|WARNING|seed [0-9]+|cold-|warm-|short|cold client|done:" $WSO/$tag.txt | cut -c1-300 | tee -a $S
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
cstart() {   # cstart TAG SIZE ARM: one cold start: a fresh server of the arm, stage 1's cold prompt of SIZE, then its warm follow-ups
  local t=$1 s=$2 arm=$3
  fitsr ${CP_MIN[$s]} || { say "skipped cold $t (under ${CP_MIN[$s]} + $DEC_REST min to the deadline, a kernel check or the priority rule)"; gate skip_$t INFO "the deadline: $(( $(left) / 60 )) min left, ${CP_MIN[$s]} + the decode's $DEC_REST needed"; return 0; }
  srvrun $arm $t $(cfg_of $arm) "$CO/$t/rec.jsonl" "$PY $PCL http://127.0.0.1:8081 $CO/$t --size $s --label $LP-$t --elog-base @OFF@" ${CP_LIM[$s]} || true
}
sstart() {   # sstart TAG ARM: one short-prompt start: a fresh server of the arm, the 12 short prompts (4 uncounted, 8 counted)
  local t=$1 arm=$2
  fitsr $SH_MIN || { say "skipped short $t (under $SH_MIN + $DEC_REST min to the deadline, a kernel check or the priority rule)"; gate skip_$t INFO "the deadline: $(( $(left) / 60 )) min left, $SH_MIN + the decode's $DEC_REST needed"; return 0; }
  srvrun $arm $t $(cfg_of $arm) "$SHO/$t/rec.jsonl" "$PY $PCL http://127.0.0.1:8081 $SHO/$t --short --label $LP-$t --elog-base @OFF@" $SH_LIM || true
}
dstart() {   # dstart TAG: one decode start (B1 P2 P3 B4 B5 P6 P7 B8): a fresh server of the arm, the seeded six (stage 1's)
  local t=$1 arm=${1:0:1}
  fits $DEC_MIN || { say "skipped decode $t (under $DEC_MIN min to the deadline, a kernel check or the priority rule)"; gate skip_$t INFO "the deadline: $(( $(left) / 60 )) min left, $DEC_MIN needed"; return 0; }
  srvrun $arm $t $(cfg_of $arm) "$RQ/$t/rec.jsonl" "$PY $CLIENT http://127.0.0.1:8081 $RQ/$t --plan $PLAN --set main --label $LP-$t --elog-base @OFF@" $DEC_LIM || true
}
mstart() {   # mstart TAG SIZE ARM: (11-23) one mid-size cold start: a fresh server of the arm, ONE cold prompt of SIZE with the
  # first token's logprobs (top 20); then nf_TAG (Karl's insurance: no #879 / non-finite line in the start's slice and server log)
  local t=$1 s=$2 arm=$3
  fitsr $MP_MIN || { say "skipped mid $t (under $MP_MIN + $DEC_REST min to the deadline, a kernel check or the priority rule)"; gate skip_$t INFO "the deadline: $(( $(left) / 60 )) min left, $MP_MIN + the decode's $DEC_REST needed"; return 0; }
  srvrun $arm $t $(cfg_of $arm) "$MO/$t/rec.jsonl" "$PY $PCL http://127.0.0.1:8081 $MO/$t --mid $s --label $LP-$t --elog-base @OFF@" $MP_LIM || return 0
  nfchk $t
}
nfchk() {   # nfchk TAG: the engine's #879 line ("non-finite logits (#879) ... DONE nonfinite"), the server's "became non-finite
  # (#879)" or any other non-finite line in the start's engine-log slice and its server log -> nf_TAG (none in 2B's 32 server logs)
  local sl n f
  sl=$(slog $LP-$1)
  n=$( { cat $EL/$1.englog 2> /dev/null; [ -n "$sl" ] && cat $sl 2> /dev/null; } | grep -c -E '#879|non-finite|nonfinite')
  f=$( { cat $EL/$1.englog 2> /dev/null; [ -n "$sl" ] && cat $sl 2> /dev/null; } | grep -m1 -E '#879|non-finite|nonfinite' | cut -c1-160)
  if [ "${n:-0}" = 0 ]; then gate nf_$1 PASS "no #879 / non-finite line in the engine-log slice and the server log"
  else gate nf_$1 FAIL "$n #879 / non-finite line(s): $f"; fi
}
order() { nice -n 19 $P -I -B -c "import importlib.util as u; s = u.spec_from_file_location('r', '$GR'); m = u.module_from_spec(s); s.loader.exec_module(m); k = '$1'; print(' '.join(f'{t}:{z}:{a}' for t, z, a in (m.cold_order() if k == 'cold' else m.mid_order())) if k in ('cold', 'mid') else ' '.join(f'{t}:{a}' for t, a in m.short_order()))" 8>&- 9>&- < /dev/null; }

# ---------------------------------------------------------------- refusals, the signal trap, the end
DRYREF=0
refuse() {   # refuse busy|hard WHY - before the gap, nothing changed. busy: exit 1 (the starter retries); hard: an alert, exit 6
  if [ $DRY = 1 ]; then DRYREF=$((DRYREF + 1)); say "DRY RUN: the real run would REFUSE ($1) here: $2"; return 1; fi
  echo "not started ($1): $2 - nothing changed" > $O/result.txt
  say "NOT STARTED ($1): $2 - nothing changed"
  if [ "$1" = hard ]; then
    notes_line "not started: $2 - nothing changed"
    alert "OCQ speed gate not started" "$(echo "$2" | cut -c1-120); nothing changed"; exit 6
  fi
  exit 1
}
hold() {   # the priority rule before the gap: final (exit 8), an alert, nothing changed
  if [ $DRY = 1 ]; then DRYREF=$((DRYREF + 1)); say "DRY RUN: the real run would be HELD by the priority rule here: $1"; return 1; fi
  echo "HELD by the priority rule (Karl 11-09), before the gap: $1 - nothing changed; the day-one work goes first (override: tmp/gateocqs-priority-done with a dated reason line, only on Karl's word)" > $O/result.txt
  say "HELD (priority rule): $1 - nothing changed"
  notes_line "HELD by the priority rule before the gap: $1 - nothing changed; day-one work first"
  alert "OCQ speed gate held" "open Qwen4 Flash weights were found: the day-one work goes first; the gap did not start"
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
    st="the gap had already closed (port_gap4.sh end had run; the stop came during the CPU checks after it - rerun gateocqs_rules.py decide)"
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
  alert "OCQ speed gate interrupted" "the driver was stopped; $( [ $ENDING = 1 ] && echo 'during the end: check 8080 before anything else' || { [ $GAPOPEN = 1 ] && echo 'the gap may still be open' || { grep -q '^gapend ' $G 2> /dev/null && echo 'the gap had already closed' || echo 'the gap was not open'; }; }); $l80"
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
counted_p() {   # the P3 starts (decode, cold, short, mid-size) that were not left out and not cut by a kernel stop
  local t stg
  stg=$(grep -E '^(kstop|kfail) ' $G 2> /dev/null | grep -oE '(during|after) [^ ]+' | awk '{print $2}' | tr '\n' ' ')
  for t in P2 P3 P6 P7 $(ls $CO 2> /dev/null | grep -E '^c[0-9]+P[0-9]$') $(ls $SHO 2> /dev/null | grep -E '^sP[0-9]$') $(ls $MO 2> /dev/null | grep -E '^m[0-9]+P1$'); do
    [ -e $EL/$t.englog ] || continue; left_out $t && continue; case " $stg " in *" $t "*) continue;; esac; echo $t
  done
}
after_checks() {   # CPU only (after port_gap4.sh end), on every counted P3 start: the start lines with the environment (sl_TAG),
  # lossless, #3961's line; the continuations in P3's decode starts (stage 1's)
  local sl t r h m cp dp
  cp=$(counted_p | tr '\n' ' ')
  [ -n "${cp// /}" ] || { say "  no counted P3 start: no start-line / lossless / lost-answer / continuation check (NOT DECIDED)"; return 0; }
  for t in $cp; do cat $EL/$t.englog; done > $O/P3-slices.log 2> /dev/null
  CFG=$CF/P3.json TREE=strata-r26p0217 ELOG=$O/P3-slices.log nice -n 19 $PATCHTEST lossless 8>&- 9>&- < /dev/null 2>&1 | grep -E "PASS|FAIL" | tail -6 > $O/lossless.txt
  grep -q 'cfg: PASS' $O/lossless.txt && ! grep -q FAIL $O/lossless.txt && gate lossless PASS "cfg + this gate's counted P3 engine-log slices clean" || gate lossless FAIL "$(tail -1 $O/lossless.txt | cut -c1-140)"
  sl=$(for t in $cp; do slog $LP-$t; done | tr '\n' ' ')
  [ -n "${sl// /}" ] && ru lost $sl --gate lost_answers --gates $G | tee -a $S
  for t in $cp; do gr startlines $EL/$t.englog $(slog $LP-$t) --env $EL/$t.env.json --gate sl_$t --gates $G | sed "s/^/  start lines $t: /" | tee -a $S > /dev/null; done
  say "  start lines on the $(echo $cp | wc -w) counted P3 start(s): $(grep -c '^sl_[A-Za-z0-9]* PASS' $G) PASS, $(grep -c '^sl_[A-Za-z0-9]* FAIL' $G) FAIL"
  dp=$(for t in P2 P3 P6 P7; do case " $cp " in *" $t "*) echo $EL/$t.englog;; esac; done)
  if [ -n "$dp" ]; then
    nice -n 19 $P $KR/gap9_verdicts.py cont $dp 8>&- 9>&- < /dev/null > $O/cont-P.txt 2>&1
    r=$(grep -oE '[0-9]+ hits, [0-9]+ misses' $O/cont-P.txt | tail -1); h=$(echo "$r" | grep -oE '^[0-9]+'); m=$(echo "$r" | grep -oE '[0-9]+ misses' | grep -oE '[0-9]+')
    if [ -n "$h" ] && [ "$h" -ge 1 ] && [ "${m:-1}" = 0 ]; then gate cont_P PASS "continuations: $r"; else gate cont_P FAIL "continuations: ${r:-none found}"; fi
  fi
}
after_gap() {   # CPU only, nice 19, after the end: the checks, the decision
  [ $MOCK = 1 ] && [ -n "${MOCK_AFTER_SLEEP:-}" ] && { say "(mock) after_gap sleeps $MOCK_AFTER_SLEEP s"; sleep $MOCK_AFTER_SLEEP; }
  after_checks
  gr decide $O --quiet > $O/decide.out 2>&1 || say "gateocqs_rules.py decide failed - rerun it by hand ($PY $GR decide $O): $(tail -1 $O/decide.out)"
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
      alert "OCQ speed gate stopped: kernel error" "a kernel error during the P3 speed gate; it stopped at once; $(d8080); kwatch not cleared"
    else   # (ENDING stays 1: end has run and failed; no second end, no cleanup)
      alert "OCQ speed gate: kernel error, 8080 not back" "a kernel error during the P3 speed gate and port_gap4 end failed: 8080 and the research queue need a look"
    fi
    after_gap
    finish "KERNEL ERROR during the gap - stopped at once, $([ $GAPOPEN = 0 ] && d8080 || echo '8080 NOT back (port_gap4.sh end failed)'); kwatch not cleared; partial results in decision.txt: $(cat $O/result-line.txt 2> /dev/null)" 3
  fi
  lock_sweep
  say "port_gap4.sh end: the daily back on 8080 - nothing switched"
  ENDING=1
  if ! $KR/port_gap4.sh end 8>&- 9>&- < /dev/null 2>&1 | tee -a $S; then
    say "port_gap4.sh end FAILED: 8080 and the research queue need a look"
    alert "OCQ speed gate: 8080 not back" "port_gap4 end failed after the P3 speed gate; 8080 and the research queue need a look"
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

# ================================================================ 0 before the gap (no GPU; 8080 untouched)
: > $G
[ -n "$PREV" ] && say "an earlier attempt's outputs moved to $PREV"
say "OCQ SPEED GATE, OWN_CPU_QUANT=ON V P3 (work/r26/gate-ocqs/gap-gateocqs.sh; Karl 11-19 / 11-21; this run: $([ $PART = all ] && echo 'the whole gate' || echo "part $PART")): B = the daily ($B_SHA, P3) vs P3 (r26-port0217-p3.json on engine-r26p0217s2-ocq: GR_FORK=1, POOL_DEP=1, PREFILL_V2=1), both as served on the test port - $(in_part cold && echo 'cold prompts 16K / 128K / 200K with warm follow-ups, the 24K / 32K / 45K finite check, ')$(in_part short && echo 'short prompts, decode 4 v 4 (adjusted, slopes 2.3 / 3.03 / 4.2), ')measurements only, nothing switches$([ $DRY = 1 ] && echo ' [DRY RUN]')$([ $MOCK = 1 ] && echo ' [MOCK RUN: every tool a stub under scratch/mock]')"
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
# -- the build, the engines, the tree, the files (a missing engine is a refusal, never a crash)
HNOW=$(git -C $W17 rev-parse HEAD 2> /dev/null)
if [ $MOCK = 0 ]; then
  for f in $GR $MK $PCL $SWR $AFR $RU $CRF $CLIENT $WS/work/r23/switch-gap/c2_client.py $KR/g17_rules.py $WS/work/r24/gaps/r24_rules.py \
           $WS/work/r23/sampled-qwen/sq.py $KR/port_gap4.sh $KR/gap9_verdicts.py $LIB/with_server.sh $LIB/kcheck.sh $SRVSH $STOPMON $NOTE \
           $PATCHTEST $W28/serve/server.py $W17/terminal/serve/server.py $WS/results/r26/port0217/r26-port0217-p3.json $S2A $S2 $P3 $MKP3 $MKID $S1PLAN $GGUF \
           $WS/work/r24/schedule/workwin.py; do
    [ -f $f ] || refuse hard "missing: $f"
  done
  [ -d $MTPRT ] || refuse hard "missing the MTP folder $MTPRT"
  cmp -s $WS/configs/P028x.json $P3 || refuse hard "configs/P028x.json (what 8080 serves) is not P3's file $P3: B would not be the daily as served"   # (ocq, review L2)
  [ -x $EAF/strata ] && [ "$(sha12 $EAF/strata)" = $B_SHA ] || refuse hard "engine-r26p0217s2 is not the daily's binary ($B_SHA)"
  [ -x $OLDR ] && [ "$(sha12 $OLDR)" = $OLDR_SHA ] || refuse hard "engine-r25p0216vision/strata-vision is not the daily's reader ($OLDR_SHA)"
  [ -x $NEWR ] && [ "$(sha12 $NEWR)" = "$(cut -c1-12 $(dirname $NEWR)/strata-vision.SHA256 2> /dev/null)" ] || refuse hard "engine-r25p0216vision/strata-vision (P3's own reader) is missing or not its strata-vision.SHA256 file's"
  BP_OK=1   # (a refusal in the dry run goes on: the build gate then says FAIL)
  if [ ! -x $E2/strata ]; then BP_OK=0; refuse hard "engine-r26p0217s2-ocq/strata is missing (results/r26/port/build-r26p0217ocq.sh engine)"
  else
    P_SHA=$(sha12 $E2/strata)
    if [ "$P_SHA" != "$P_WANT" ] || [ "$(cut -c1-12 $E2/SHA256 2> /dev/null)" != "$P_SHA" ] || [ "$(sha12 $W17/build-r26-ocq/strata 2> /dev/null)" != "$P_SHA" ] \
       || [ -z "$HNOW" ] || ! grep -q "^$BASE + $NCOMMITS commits (branch $BRANCH $HNOW)" $E2/SOURCE 2> /dev/null \
       || [ "$(git -C $W17 rev-list --count $BASE..HEAD 2> /dev/null)" != "$NCOMMITS" ]; then
      BP_OK=0; refuse hard "engine-r26p0217s2-ocq is not the build P3 names ($P_WANT; now $P_SHA: its SHA256 file, strata-r26p0217/build-r26-ocq/strata, SOURCE '$BASE + $NCOMMITS commits (branch $BRANCH HEAD)' at ${HNOW:0:12})"
    fi
  fi
  [ -z "$(GIT_OPTIONAL_LOCKS=0 git -C $W17 status --porcelain --untracked-files=no 2> /dev/null)" ] || { BP_OK=0; refuse hard "strata-r26p0217 is dirty"; }
  grep -qE "^SERVED_KNOWN=\"[^\"]*$B_SHA" $KR/port_gap4.sh || refuse hard "work/r22/port_gap4.sh does not know the daily's engine $B_SHA"
  for p in $(pgrep -x ninja); do case $(readlink /proc/$p/cwd 2> /dev/null) in $W17|$W17/*) refuse busy "a ninja build runs in $(readlink /proc/$p/cwd) (pid $p)";; esac; done
  free=$(df --output=avail -B1G $WS/results | tail -1 | tr -d ' ')
  [ "${free:-0}" -ge $FREE_GB ] || refuse hard "only ${free} GB free on results/ (the floor is $FREE_GB GB)"
  [ "$(memav)" -ge $MEM_FLOOR_GB ] || refuse busy "MemAvailable $(memav) GB is under the $MEM_FLOOR_GB GB floor"
  [ $BP_OK = 1 ] && gate build_p3 PASS "engine-r26p0217s2-ocq $P_SHA = $(head -1 $E2/SOURCE 2> /dev/null | cut -c1-140)" || gate build_p3 FAIL "engine-r26p0217s2-ocq missing or not the recorded build (refused above)"
  n8=$(grep -c 'windows hold up to 8 rows' $CFGLOG_P 2> /dev/null)
  [ "${n8:-0}" -ge 1 ] && gate build8 PASS "the port: verify windows hold up to 8 rows" || gate build8 FAIL "the port's configure log does not say 8 rows ($CFGLOG_P)"
  bo=""; cc=$W17/build-r26-ocq/CMakeCache.txt   # (gate 2B's, the port's tree only: no MMQ option since v0.2.16, OWN_CPU_QUANT on)
  [ -f $cc ] || bo="$bo $cc missing;"
  ! grep -q '^STRATA_MMQ:' $cc 2> /dev/null || bo="$bo $cc: names STRATA_MMQ (not v0.2.17's default build);"
  grep -q '^STRATA_OWN_CPU_QUANT:BOOL=ON$' $cc 2> /dev/null || bo="$bo $cc: not STRATA_OWN_CPU_QUANT:BOOL=ON;"
  grep -q 'STRATA_OWN_CPU_QUANT=ON' $E2/SOURCE 2> /dev/null || bo="$bo $E2/SOURCE does not name STRATA_OWN_CPU_QUANT=ON;"
  [ -z "$bo" ] && gate buildopts PASS "the port's build: no STRATA_MMQ line and STRATA_OWN_CPU_QUANT:BOOL=ON (the Strata quant layer pool), its SOURCE says so" || gate buildopts FAIL "${bo:1:400}"
  say "  files, engines (B $B_SHA, P3's $P_SHA), the tree and port_gap4.sh checked"
else
  [ "${MOCK_P_MISSING:-0}" = 1 ] && refuse hard "engine-r26p0217s2-ocq/strata is missing (mock)"
  P_SHA=${MOCK_P_SHA:-abcdefabcdef}
  gate build_p3 PASS "(mock) engine-r26p0217s2-ocq $P_SHA"
  [ "${MOCK_BUILD8_FAIL:-0}" = 1 ] && gate build8 FAIL "(mock) the port's configure log does not say 8 rows" || gate build8 PASS "(mock) 8-row windows"
  if [ "${MOCK_MMQ_ON:-0}" = 1 ]; then gate buildopts FAIL "(mock) strata-r26p0217/build-r26-ocq/CMakeCache.txt: names STRATA_MMQ (not v0.2.17's default build)"
  elif [ "${MOCK_OWNQ_ON:-0}" = 1 ]; then gate buildopts FAIL "(mock) strata-r26p0217/build-r26-ocq/CMakeCache.txt: not STRATA_OWN_CPU_QUANT:BOOL=ON"
  else gate buildopts PASS "(mock) no MMQ, OWN_CPU_QUANT on"; fi
fi
[ $DRY = 1 ] && [ -z "$P_SHA" ] && P_SHA=000000000000   # (the dry run's plan prints go on without the engine)
[ "$(gst build8)" = PASS ] || refuse hard "the port's configure log does not say 8-row windows"
[ "$(gst buildopts)" = PASS ] || refuse hard "the port's build is not v0.2.17's default no-MMQ build with STRATA_OWN_CPU_QUANT=ON: $(grep '^buildopts ' $G | tail -1 | cut -d' ' -f3- | cut -c1-200)"
# -- the rules: selftest (stored and synthetic data, under OUTDIR or the dry run's scratch)
ST_=$O/selftest-rules; [ $DRY = 1 ] && ST_=$GD/scratch/selftest-dry
if [ $MOCK = 0 ] || [ "${MOCK_SELFTEST:-0}" = 1 ]; then
  gr selftest $ST_ > $O/selftest-rules.out 2>&1 || refuse hard "gateocqs_rules.py selftest failed ($(tail -1 $O/selftest-rules.out | cut -c1-160))"
  say "  $(tail -1 $O/selftest-rules.out)"; rm -rf $ST_
fi
# -- the configs (P3 = make_p3.py's output from P2; P2 = its recipe from 2A's P2), the pins on P3 and on P3.json, the plans, the frozen rules
MC=$(nice -n 19 $PY $MK make $CF --log-dir $LOGD ${SRC_S2A:+--src-s2a $SRC_S2A} ${SRC_S2:+--src-s2 $SRC_S2} ${SRC_P3:+--src-p3 $SRC_P3} $NOSHA --gate cfg --gates $G 8>&- 9>&- < /dev/null 2>&1 | tail -1); say "  $(echo "$MC" | cut -c1-400)"
gr pins ${SRC_P3:-$P3} --gate pins --gates $G | tee -a $S          # (the pins first: a cfg refusal still names them)
gr pins $CF/P3.json --gate pins_p3 --gates $G | tee -a $S
[ "$(gst cfg)" = PASS ] || refuse hard "the gate's configs do not check out: $(echo "$MC" | cut -c1-200)"
[ "$(gst pins)" = PASS ] && [ "$(gst pins_p3)" = PASS ] || refuse hard "the port's pins are not in P3 / the gate's P3.json (PINS3 at P3's values: the fork ON, STRATA_POOL_DEP=1 - and the 4 keys): $(grep '^pins ' $G | tail -1 | cut -d' ' -f3- | cut -c1-200)"
if [ $MOCK = 1 ]; then cp $M/reqplan.json $PLAN; gate reqplan PASS "(mock) the seeded six"
else RP=$(nice -n 19 $PY $CRF plan $PLAN --gate reqplan --gates $G 8>&- 9>&- < /dev/null 2>&1 | tail -1); say "  request plan: $(echo "$RP" | cut -c1-300)"; fi
[ "$(gst reqplan)" = PASS ] || refuse hard "the request plan (the seeded six) could not be made: $(grep '^reqplan ' $G | tail -1 | cut -c1-200)"
gr promptplan $PPLAN --gate promptplan --gates $G | tee -a $S
[ "$(gst promptplan)" = PASS ] || refuse hard "the prompt plan does not check out (the cold texts must be stage 1's; the mid-size set): $(grep '^promptplan ' $G | tail -1 | cut -d' ' -f3- | cut -c1-200)"
# (review 11-19, LOW 2) the warm conversation (cold prompt + answer + follow-up; also with a system message) to the same ids on
# the daily's and the port's server trees (sq.py's Renderer, CPU, read only); a mismatch is a hard refusal
if [ $MOCK = 1 ] && [ "${MOCK_RENDER_DIFF:-0}" = 1 ]; then gate warm_render FAIL "(mock) WARM RENDER FAILED: DIFFER: ['the client's form']"
else WR=$(gr warmrender $CF/B.json $CF/P3.json --gate warm_render --gates $G 2>&1 | tail -1); say "  $(echo "$WR" | cut -c1-400)"; fi
[ "$(gst warm_render)" = PASS ] || refuse hard "the warm conversation does not render to the same ids on the daily's and the port's server trees: $(grep '^warm_render ' $G | tail -1 | cut -d' ' -f3- | cut -c1-200)"
gr rules $O/rules.txt | sed 's/^/  /' | tee -a $S
say "  estimate ($([ $PART = all ] && echo 'the whole gate' || echo "part $PART")): $(case $PART in all) echo '~59 min with 8080 down (open 1, cold + warm 18 starts 25.5, mid-size 6 starts 7.5, short 6 starts 6.5, decode 8 starts 17, the end 1)';; A) echo '~35 min with 8080 down (open 1, cold + warm 18 starts 25.5, mid-size 6 starts 7.5, the end 1)';; B) echo '~26 min with 8080 down (open 1, short 6 starts 6.5, decode 8 starts 17, the end 1)';; esac); deadline $MAXM min for new steps after the gap opens; 8080 down $((MAXM + WORST_OVER)) min at most; the pre-gap work ~1 min before it (8080 serving)"
if [ $DRY = 1 ]; then
  say "DRY RUN: would check that no other gap / test lock / model server but the daily ($B_SHA) / 8081 listener is there, the card map against nvidia-smi, that the kernel-log watcher runs, a kernel check, and the window for $((MAXM + WORST_OVER)) min"
  say "DRY RUN: the gap would now run:"
  say "  GAP_MAX_MIN=$((MAXM + WORST_OVER)) PG_MAY_START='gateocqs_rules.py window $((MAXM + WORST_OVER))' $KR/port_gap4.sh begin \"$HOLDTAG: ...\"; the watchdog (open past the deadline + $((WORST_OVER + 5)) min: one critical alert); the priority rule; deadline $MAXM min after it opens"
  if in_part cold; then for x in $(order cold); do
    IFS=: read t z a <<< "$x"; say "  2 cold + warm $t: with_server.sh $LP-$t $(cfg_of $a) -- \"envcheck --ngpu 2 --pins && armenv --sha $([ $a = B ] && echo $B_SHA || echo $P_SHA) --dump $EL/$t.env.json && prompt_client.py http://127.0.0.1:8081 $CO/$t --size $z\" (limit ${CP_LIM[$z]} min); startline; fatal"
  done; fi
  if in_part mid; then for x in $(order mid); do
    IFS=: read t z a <<< "$x"; say "  3 mid-size $t: with_server.sh $LP-$t $(cfg_of $a) -- \"envcheck --ngpu 2 --pins && armenv --sha $([ $a = B ] && echo $B_SHA || echo $P_SHA) --dump $EL/$t.env.json && prompt_client.py http://127.0.0.1:8081 $MO/$t --mid $z\" (limit $MP_LIM min); startline; fatal; nf_$t (#879 lines)"
  done; fi
  if in_part short; then for x in $(order short); do
    IFS=: read t a <<< "$x"; say "  4 short $t: with_server.sh $LP-$t $(cfg_of $a) -- \"envcheck --ngpu 2 --pins && armenv --sha $([ $a = B ] && echo $B_SHA || echo $P_SHA) --dump $EL/$t.env.json && prompt_client.py http://127.0.0.1:8081 $SHO/$t --short\" (limit $SH_LIM min); startline; fatal"
  done; fi
  if in_part decode; then for t in B1 P2 P3 B4 B5 P6 P7 B8; do a=${t:0:1}; say "  5 decode $t: with_server.sh $LP-$t $(cfg_of $a) -- \"envcheck --ngpu 2 --pins && armenv --sha $([ $a = B ] && echo $B_SHA || echo $P_SHA) --dump $EL/$t.env.json && confirm_client.py http://127.0.0.1:8081 $RQ/$t --plan $PLAN --set main --label $LP-$t\" (limit $DEC_LIM min); startline; fatal; pcie"; done; fi
  say "  6 the lock sweep; $KR/port_gap4.sh end; kcheck; then (CPU, on every counted P3 start) gateocqs_rules.py startlines --env englog/TAG.env.json -> sl_TAG, patchtest.sh lossless, port0211_rules.py lost, gap9_verdicts.py cont (P3's decode starts), gateocqs_rules.py decide $O; result.txt, NOTES.md, ntfy"
  say "DRY RUN done: $DRYREF refusal(s) would stop the real run now"
  exit 0
fi
# -- right before the gap: the busy checks again, the kernel, the window
preflight
if [ $MOCK = 0 ]; then
  [ -f $WS/tmp/r19/kwatch.pid ] && kill -0 "$(cat $WS/tmp/r19/kwatch.pid)" 2> /dev/null || refuse hard "the kernel-log watcher is not running"
  [ -e $KERR ] && refuse hard "a kernel-error marker is present (tmp/r19/KERNEL_ERROR): Karl clears kwatch"
  $LIB/kcheck.sh gos-pre > /dev/null 8>&- 9>&- < /dev/null || refuse hard "a kernel check fails before the gap"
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
  $KR/port_gap4.sh begin "$HOLDTAG: the port's served config P3 - the final speed comparison against the daily (measurements only, nothing switches)" 8>&- 9>&- < /dev/null 2>&1 | tee -a $S; BRC=${PIPESTATUS[0]}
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
      && notify-send -a "Strata gaps" -u critical "OCQ speed gate overrun" "the P3 speed gate is still open $((WORST_OVER + 5)) min past its deadline (past its worst case): 8080 may be down" ) &   # (gate 2A's review LOW 3)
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

# ---- 2 (part A) cold prompts + their warm follow-ups: 16K / 128K / 200K x B / P3 x 3 passes in turned order (stage 1's order)
if in_part cold && [ $KFAIL = 0 ] && prio "the cold prompts"; then
  say "2 cold prompts B vs P3 at 16K / 128K / 200K, each followed by 4 warm follow-up turns on its cached conversation (a fresh test server each; 3 passes, B P3 / P3 B / B P3)"
  for x in $(order cold); do
    { [ $KFAIL = 1 ] || [ $PRIO = 1 ]; } && break
    IFS=: read t z a <<< "$x"; cstart $t $z $a
  done
fi
# ---- 3 (part A) the mid-size cold prompts 24K / 32K / 45K on each arm: the first token's logprobs finite, no #879 line, the needle
if in_part mid && [ $KFAIL = 0 ] && prio "the mid-size prompts"; then
  say "3 the mid-size cold prompts B vs P3 at 24K / 32K / 45K (a fresh test server each, the configs' own --prefill auto:16384): the first token's logprobs (top 20) finite, no #879 line, the needle (Karl's insurance after the v0.2.20 desk check)"
  for x in $(order mid); do
    { [ $KFAIL = 1 ] || [ $PRIO = 1 ]; } && break
    IFS=: read t z a <<< "$x"; mstart $t $z $a
  done
fi
# ---- 4 (part B) short prompts: 6 starts (B P3 / P3 B / B P3), 12 cold prompts of ~300-900 tokens each
if in_part short && [ $KFAIL = 0 ] && prio "the short prompts"; then
  say "4 short prompts B vs P3: 12 cold prompts of ~300-900 tokens a start (4 uncounted warm-up, 8 counted; chunks under 1,024: v2's staged path on P3)"
  for x in $(order short); do
    { [ $KFAIL = 1 ] || [ $PRIO = 1 ]; } && break
    IFS=: read t a <<< "$x"; sstart $t $a
  done
fi
# ---- 5 (part B) decode: 4 v 4 free-running starts on the seeded six (stage 1's)
if in_part decode && [ $KFAIL = 0 ] && prio "the decode starts"; then
  say "5 decode B vs P3: B1 P2 P3 B4 B5 P6 P7 B8 (a fresh test server each, the seeded six; the letter the arm - P = P3 with the fork ON -, the digit the place)"
  for t in B1 P2 P3 B4 B5 P6 P7 B8; do { [ $KFAIL = 1 ] || [ $PRIO = 1 ]; } && break; dstart $t; done
fi

# ---- 6 the lock sweep, the daily back, the decision
DOWN_WORK=$(( ($(date +%s) - T0) / 60 ))
say "the gap's work took $DOWN_WORK min (deadline $MAXM)"
kerr_check   # (a kernel error after the last step: kfail, and end_gap takes the kernel-error path - exit 3)
end_gap
DOWN=$(( ($(date +%s) - T0) / 60 ))
KA=ok; KWHY=""
[ -e $KERR ] && { KA=FAILED; KWHY="kwatch's marker appeared during port_gap4.sh end: $(head -c 120 $KERR | tr '\n' ' ')"; }
$LIB/kcheck.sh gos-after > /dev/null 8>&- 9>&- < /dev/null || { KA=FAILED; KWHY="${KWHY:+$KWHY; }the kernel check after the daily came back failed (see kwatch.log)"; }
[ $KA = ok ] && gate kcheck_after PASS "the kernel check after the daily came back" || gate kcheck_after FAIL "$KWHY"
say "8080 was down for about $DOWN min; kernel check after the gap: $KA"
[ $KA = ok ] || alert "OCQ speed gate: kernel error after the steps" "$KWHY; $(d8080); kwatch not cleared"
after_gap
RL=$(cat $O/result-line.txt 2> /dev/null || echo "decision missing - rerun gateocqs_rules.py decide")
if [ $KA != ok ]; then
  finish "KERNEL ERROR after the gap's steps ($KWHY) - $(d8080) ($DOWN min after the open), kwatch not cleared, nothing switched; the results: $RL" 3
fi
if [ $PRIO = 1 ]; then
  alert "OCQ speed gate stopped" "open Qwen4 Flash weights were found during the gap: it ended early, the daily is back; the day-one work goes first"
  finish "STOPPED by the priority rule (Karl 11-09: day-one work first; $PRIOWHY); the daily back after $DOWN min, nothing switched; what ran: $RL" 8
fi
NT=$(printf '%s | %s' "$(sed -n 1p $O/verdict.txt 2> /dev/null)" "$(sed -n 2p $O/verdict.txt 2> /dev/null)")
note "OCQ speed gate done" "$(echo "$NT" | cut -c1-160) (8080 back after $DOWN min; nothing switched)"   # (ntfy cuts at 160)
finish "DONE (measurements only, nothing switched; 8080 down $DOWN min; kernel check after: $KA): $RL" 0

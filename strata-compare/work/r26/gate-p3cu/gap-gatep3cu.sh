#!/bin/bash
# gap-gatep3cu.sh - r26 (written 2026-11-23 evening at the desk, NOT RUN; only --dry-run and the --mock test ran): THE CATCH-UP
# STEP 1 GATE ON P3, ONE SWITCH AT A TIME UNDER THE 2D RULE (Karl 11-23: "Catch-up step 1 on P3, one switch at a time under the
# 2D rule: the v0.2.17 defaults still pinned off (Q80_ROWS1, EXP_MODE=8, CPU prompt share/VNNI, ...), plus any v0.2.19/v0.2.20
# sm_120 switch that already exists in P3's code. Exact ones get a served A/B; others go through NLL + KL first. Results only;
# adopt nothing."). NINE GAPS, each one arm judged on its own against P3 (results/r26/port0217/r26-port0217-p3.json on
# engine-r26p0217s2 f078f2684360), each later part refused (hard) until the part before it wrote its verdict:
#   c1 = CU-c1: PF = P3 with STRATA_LFUSE=1 (decode)             c2 = CU-c2: PC = P3 with STRATA_PLE_COMPACT=1 +
#   c3 = CU-c3: PS = P3 with STRATA_DEQUANT_SIDE=1 (prompt)           STRATA_PLE_COPY_STREAM=1 (prompt)
#   c4 = CU-c4: PQ = P3 with STRATA_Q80_ROWS1=1 (decode)         c5 = CU-c5: PU = P3 with STRATA_QFUSE=1 (decode)
#   c6 = CU-c6: PK = P3 without STRATA_NO_KQ512 (prompt)         c7 = CU-c7: PT = P3 without STRATA_SPLIT_CPU_SHARE (prompt)
#   c8 = CU-c8: PJ = P3 with STRATA_PF_FUSED_KQ=1 (prompt)       c9 = CU-c9: PL = P3 with STRATA_L2_PF=1 (decode)
# Written by work/r26/gate-p3cu/scratch/make_gatep3cu.py from gate 2D-v17's reviewed driver (work/r26/gate-0217s2d/
# gap-gate0217s2d.sh, every edit counted): its machinery kept - the refusals before the gap, port_gap4.sh begin / end with
# PG_MAY_START = the working-window rule (gate 2B's window_ok, verbatim in the rules: weekday 07:00-18:00, or a window Karl
# opened by name - tonight KARL_NIGHT_1123, until 06:30 Tue 11-24), the test lock, the kernel-error stop and kernel checks, the
# lock-fd rule (every child with 8>&- 9>&-), the priority rule, the watchdog past the worst case, the deadline, the per-run
# limits, the standing swap rule, the MemAvailable watch, the foreign-GPU-user check, the card map against nvidia-smi, the lock
# sweep, the pid file, the signal trap, critical "Strata gaps" alerts, --dry-run, --mock; its exact7 with the control after a
# difference; its decode steps (2B's dstart: 4 v 4 fresh servers on the seeded six) and prompt steps (2D's cstart at 16k, 4 v 4,
# and 2B's sstart, 3 v 3). CHANGED: the base is P3; THE EXACT7 REFERENCE IS P3H'S EXACT7 IN THE SAME GAP (no stored exact7 of P3
# exists); THE SPEED PART RUNS ONLY AFTER EXACT (Karl: "Exact ones get a served A/B; others go through NLL + KL first");
# RESULTS ONLY (no verdict says adoptable). 2D's v6 code (the follow-ups, the frozen set) stays in the file, unused: no part of
# this gate has KIND sread. The rules, frozen into the gate's rules.txt before the gap opens: work/r26/gate-p3cu/gatep3cu_rules.py's
# docstring. MEASUREMENTS ONLY: 8080 stays the daily, nothing switches, nothing is built, no config of the served setup changes.
# Started by work/r26/gate-p3cu/gate-start.sh PART [--chain] (a user unit) as a snapshot copy; every path is absolute; no cd.
# Usage: gap-gatep3cu.sh c1..c9 [--dry-run | --mock]; anything else: nothing runs (exit 2). One instance at a time, of any part
# (tmp/gatep3cu.driver.pid: a second one exits 9 before it touches anything).
#   0 BEFORE THE GAP (no GPU; 8080 untouched). It REFUSES (nothing changed) - exit 1 = busy (the starter retries, or in a chain
#     stops), exit 6 = a hard refusal (an alert), exit 8 = HELD by the priority rule (final, an alert) - unless:
#     - the working window holds for the whole run (the pre-gap estimate + the gap's worst case now, the worst case again right
#       before begin and inside begin as PG_MAY_START); the build units are inactive; the research queue is not held by anyone
#       else; THE PRIORITY RULE (afetch_rules.py priority; override tmp/gatep3cu-PART-priority-done, Karl's word only); the
#       post-Phase-5 chain is not running; no other gap, no held test lock, no model server but 8080's daily (153ce47d3ef0),
#       nothing on 8081; nvidia-smi answers within 20 s and its uuid / name list matches the card map;
#     - c2-c9: the part before wrote its verdict (results/r26/gate-p3cu-c{N-1}/verdict.txt: one at a time, in order);
#     - the files are there; engine-r26p0217s2 = its SHA256 file = strata-r26p0217/build-r26/strata = f078f2684360 (P3's
#       engine), SOURCE names "v0.2.17 + 39 commits (branch r26-port0217 HEAD)" at the worktree's HEAD now, 39 commits on
#       v0.2.17, the tree clean; port_gap4.sh knows the daily; 8-row windows; no STRATA_MMQ, STRATA_OWN_CPU_QUANT=OFF; no ninja in
#       the port's tree; >= 100 GB free; MemAvailable >= 12 GB;
#     - gatep3cu_rules.py's selftest; make_configsp3cu.py make + check (P3's file = make_p3.py's output from its source; P3 =
#       2B's served recipe on it, P3H = the identity gate's CLI recipe on it, the arm = its base + the part's change); PINS3 at
#       P3's values on P3's file, P3.json, P3H.json, the arm's with its exception; the prompt client = 2B's reviewed one; the
#       decode parts' request plan (the seeded six), the prompt parts' prompt plan (2B's 16k text and short set); the rules frozen;
#     - right before the gap: the busy checks again, the kernel-log watcher runs, no kernel-error marker, a kernel check, the
#       window again.
#   1 port_gap4.sh begin (GAP_MAX_MIN = the worst case, PG_MAY_START = the window); the engines gone and MemAvailable >= 40 GB
#     (120 s at most; engines still there: the gap ends, exit 5); PRE = the engine processes running as the gap opened (never
#     stopped by this gap); a kernel check; the watchdog; the priority rule again
#   2 EXACT7 at pin 2500: FIRST P3H (P3's CLI form, the fork on: the reference, label LP-p3r; e7_ref), THEN the arm's CLI form XH
#     against it (REF=LP-p3r; envcli --mode e7 --kill on every item); e7_arm; the patch guards; acted_e7 (c9: the L2_PF line; the
#     others INFO). ONLY IF e7_arm FAILED at matched slots after a clean run: P3H again against the same reference (e7_ctl: does
#     P3 repeat itself?). speed_part INFO: "ran" only when e7_ref and e7_arm PASSED (EXACT), else "skipped: ..." and no speed step.
#   3 (EXACT only) DECODE parts: P1 X2 X3 P4 P5 X6 X7 P8, each a fresh test server, confirm_client.py --set main (the seeded six)
#     - gate 2B's; PROMPT parts: COLD 16K: 8 fresh test servers (4 passes, P3 then the arm / the arm then P3), prompt_client.py
#     --size 16k (the cold prompt + 4 follow-ups); then SHORT: 6 fresh test servers (P X / X P / P X), prompt_client.py --short
#   EVERY server start: port0211_rules.py envcheck --ngpu 2 --pins, gatep3cu_rules.py armenv (the binary's sha, the fetch /
#     instrumentation / fork / v2 / v0.2.17 / share keys and every part's keys, the parent's --config; --dump: the engine's
#     environment), the fetch=2 start line, the fatal lines, no foreign GPU user, THE SWAP RULE (standing, Karl 10-26 / 10-27:
#     engine VmSwap > 0, or swap-ins / swap-outs in 5 samples in a row adding up to >= 4 MB, swap-outs only after the step's
#     first episode - that one is logged only), the MemAvailable watch, the client chain's rc, test_cleanup, a kernel check.
#     EVERY RUN has a time limit (~2-3x its expected minutes): past it its tree is stopped by PID (timeout_TAG, left out).
#   4 kerr_check; the gapend line; the lock sweep, port_gap4.sh end (the daily back), a kernel check; then (CPU, nice 19): on
#     every counted start - the start lines with the part's keys (sl_TAG), lossless per arm, #3961's line, the decode parts'
#     continuations per arm; gatep3cu_rules.py decide -> verdict.txt / decision.txt / .json; result.txt, a NOTES.md line, a
#     non-urgent ntfy note. NOTHING SWITCHES, NOTHING IS ADOPTED.
# The priority rule is checked again before each part and each start: a find stops new steps, the decision is written on what
# ran and the gap ends cleanly (8080 back): exit 8 and an alert.
# TIME with 8080 down (2A's measured exact7 3.4 min a set; 2B's decode start 2.1 min, 16K cold start 57 s + ~5 s of follow-ups,
# short start ~66 s; port_gap4.sh end 20 s): DECODE parts open ~1, exact7 P3H ~3.5, exact7 the arm ~3.5, 8 decode starts ~17,
# the end ~1 -> EXPECTED ~26 MIN when EXACT; NOT EXACT: + the control 3.5, no speed part -> ~12.5 MIN; deadline GCU_MAX_MIN
# (default 44) minutes after the gap opens for any new step; the reference starts only if its 5 min + the arm's 5 + the decode's
# 8 x 3 fit, the arm's exact7 only if 5 + 24 fit; WORST CASE 59 min with 8080 down (GAP_MAX_MIN = the deadline 44 + 15: the
# longest overrun of a step started inside its minimum, the lock sweep and port_gap4.sh end, the open's wait, slack). PROMPT
# parts open ~1, exact7 3.5 + 3.5, 8 cold 16k starts ~8.3, 6 short starts ~6.6, the end ~1 -> EXPECTED ~24 MIN when EXACT
# (~12.5 not exact); deadline 49; the speed part's reserve 8 x 2 + 6 x 2 = 28; WORST CASE 64 min. The first window check wants
# the pre-gap 10 min too: a decode part starts only if 69 min fit before the window's end, a prompt part 74 (tonight: by 05:21 /
# 05:16 for 06:30).
# THE KERNEL-ERROR POLICY (Karl 11-09): any new Xid or kernel error (kwatch's tmp/r19/KERNEL_ERROR, polled every 2 s while a
# test engine or a CLI job runs: this gap's programs - and the running job's tree - are killed at once, and again at every
# poll while the marker exists; checked before every step; or a kernel check failing) stops the gap at once: the lock sweep,
# port_gap4.sh end (the daily back), a critical alert, the result "KERNEL ERROR during the gap - stopped at once, ...", exit 3.
# kwatch is NOT cleared.
# Exit 0 done, 1 busy (refused, nothing changed), 2 a bad argument, 3 a kernel error / kernel check failure, 4 port_gap4.sh
# end failed, 5 not run: engines still running after 8080 stopped, 6 hard refusal (alert), 7 stopped by a signal (alert), 8
# the priority rule, 9 another instance runs.
# --dry-run: the pre-gap checks that read only (a refusal is printed and the plan goes on; the research-queue hold file is only
# tested for existence, never read), the rules' selftest, the configs, the pins, the references, the plans and the frozen rules
# (all under work/r26/gate-p3cu/scratch/), then the plan of every command, printed; no lock, no GPU query, no kernel check,
# no port_gap4, no request to any port.
# --mock: (work/r26/gate-p3cu/gap-mock-test.sh only) every tool a stub under work/r26/gate-p3cu/scratch/mock (the prompt
# client's stub runs the REAL prompt_client.py against its fake server; the decode client's stub writes engine stats lines in
# the real form); the rules run for real on the stubs' outputs and stored data; never kills a real process, never queries the
# GPU (nvidia-smi is a stub), writes no NOTES.md / alert / ntfy. MOCK_* variables steer the stubs.
set -u -o pipefail
exec 8>&- 9>&-     # no inherited lock descriptor reaches a child (this script holds none itself)
WS=/home/USER/ai-speed-testing/strata-compare
case "$#:${1:-}:${2:-}" in 1:c[1-9]:|2:c[1-9]:--dry-run|2:c[1-9]:--mock) ;; *) echo "usage: gap-gatep3cu.sh c1|c2|c3|c4|c5|c6|c7|c8|c9 [--dry-run | --mock] (got '$*'): nothing run"; exit 2;; esac
PART=$1; GD=$WS/work/r26/gate-p3cu
DRY=0; [ "${2:-}" = --dry-run ] && DRY=1
MOCK=0; [ "${2:-}" = --mock ] && MOCK=1
M=$GD/scratch/mock
[ $MOCK = 1 ] && { [ -x $M/lib/with_server.sh ] || { echo "--mock needs work/r26/gate-p3cu/gap-mock-test.sh's stubs"; exit 2; }; }
case $PART in   # (the arm, its tag letter, its exact7 label suffix, its change; dec = a decode switch, prompt = a prompt-path one)
  c1) GN=CU-c1; ARM=PF; X=F; XL=f3cu; SWK="STRATA_LFUSE=1"; KIND=dec; PREVP="";;
  c2) GN=CU-c2; ARM=PC; X=C; XL=c3cu; SWK="STRATA_PLE_COMPACT=1 + STRATA_PLE_COPY_STREAM=1"; KIND=prompt; PREVP=c1;;
  c3) GN=CU-c3; ARM=PS; X=S; XL=s3cu; SWK="STRATA_DEQUANT_SIDE=1"; KIND=prompt; PREVP=c2;;
  c4) GN=CU-c4; ARM=PQ; X=Q; XL=q3cu; SWK="STRATA_Q80_ROWS1=1"; KIND=dec; PREVP=c3;;
  c5) GN=CU-c5; ARM=PU; X=U; XL=u3cu; SWK="STRATA_QFUSE=1"; KIND=dec; PREVP=c4;;
  c6) GN=CU-c6; ARM=PK; X=K; XL=k3cu; SWK="no STRATA_NO_KQ512 (the AVX-512 VNNI rows)"; KIND=prompt; PREVP=c5;;
  c7) GN=CU-c7; ARM=PT; X=T; XL=t3cu; SWK="no STRATA_SPLIT_CPU_SHARE"; KIND=prompt; PREVP=c6;;
  c8) GN=CU-c8; ARM=PJ; X=J; XL=j3cu; SWK="STRATA_PF_FUSED_KQ=1"; KIND=prompt; PREVP=c7;;
  c9) GN=CU-c9; ARM=PL; X=L; XL=l3cu; SWK="STRATA_L2_PF=1"; KIND=dec; PREVP=c8;;
esac
CTL=p3c; REFL=p3r   # (P3H's exact7: the control after a difference / the reference in this gap)
# ---- one instance at a time (any part): before anything touches the output folder; the pid file is not inside it
PIDF=$WS/tmp/gatep3cu.driver.pid; [ $MOCK = 1 ] && PIDF=$M/driver.pid
alive_driver() { [ -n "$1" ] && kill -0 "$1" 2> /dev/null && tr '\0' ' ' < /proc/$1/cmdline 2> /dev/null | grep -q 'gap-gatep3cu'; }
if [ $DRY = 0 ]; then
  for try in 1 2; do
    ( set -o noclobber; echo $$ > $PIDF ) 2> /dev/null && break
    op=$(cat $PIDF 2> /dev/null)
    if alive_driver "$op"; then echo "another gap-gatep3cu.sh (pid $op) is running: not started, nothing touched"; exit 9; fi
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
GR=$GD/gatep3cu_rules.py; MK=$GD/make_configsp3cu.py; PCL=$GD/prompt_client.py; SWR=$WS/work/r23/switch-gap/switch_rules.py
AFR=$WS/work/r23/afetch-gap/afetch_rules.py; RU=$WS/work/r23/port0211_rules.py; RUE=$RU; FR=$WS/work/r23/basalt_fix_rules.py
MKID=$WS/work/r26/gate-0217id/make_configs0217id.py; MK2B=$WS/work/r25/gate-0216s2b/make_configs0216s2b.py
PC2B=$WS/work/r25/gate-0216s2b/prompt_client.py; RULES2B=$WS/work/r25/gate-0216s2b/gate0216s2b_rules.py; RULES2D=$WS/work/r25/gate-0216s2d/gate0216s2d_rules.py
CRF=$WS/work/r23/confirm-0213/confirm0213_rules.py; CLIENT=$WS/work/r23/confirm-0213/confirm_client.py
KR=$WS/work/r22; LIB=$WS/bringup/lib; PATCHTEST=$WS/bringup/patchtest.sh
O=$WS/results/r26/gate-p3cu-$PART; LOGD=$WS/logs/r26/gatep3cu-$PART
[ $DRY = 1 ] && { O=$GD/scratch/gate-dry-$PART; LOGD=$GD/scratch/gate-dry-logs-$PART; }
W17=$WS/strata-r26p0217; E2=$WS/engine-r26p0217s2
BRANCH=r26-port0217; NCOMMITS=39
S2A=$WS/results/r25/port0216/r25-port0216-s2.json; S2=$WS/results/r26/port0217/r26-port0217-s2.json; SRC_P3=""
P3CFG=$WS/results/r26/port0217/r26-port0217-p3.json; MKP3F=$WS/work/r26/gate-0217p3f/make_configs0217p3f.py; MKP3=$WS/work/r26/p3/make_p3.py
S1PLAN=$WS/results/r25/gate-0216s1/coldplan.json
PROF=$WS/bringup/out/logs/prof; PREVV=$WS/results/r26/gate-p3cu-${PREVP:-none}/verdict.txt
SLOGDIR=$WS/bringup/out/logs
SLOGDIR=$WS/bringup/out/logs
LOCKPID=$WS/tmp/port-gap.lockpid; HOLD=/home/USER/ai/deep-research/tmp/bench2.hold
NOTE=$WS/configs/usability/bin/ntfy-note.py
STATE=$WS/work/qwen4-kit/hfwatch/state.json; PRIO_DONE=$WS/tmp/gatep3cu-$PART-priority-done
SRVSH=$LIB/srv.sh; STOPMON=$WS/scripts/stopmon.sh
BUILD_UNITS="build-r26p0217 build-r26p0217t build-v0217stock build-vision0217 build-r25p0216s2 build-r25p0216s2t build-r25p0216rr build-r25p0216rr-tests"
CFGLOG_P=$WS/results/r26/port0217/logs/build-r26-configure.log
GGUF=$WS/models/ISTA-GSQ-RCO/IQ3_S/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_S-00001-of-00002.gguf; MTPRT=$WS/strata-v0115/mtp/rt
B_SHA=153ce47d3ef0; REF_SHA=f078f2684360; P_SHA=""; E7LAB=""
GPUS="GPU-UUID-RTX5080,GPU-UUID-RTX4060TI"
declare -A CARD=([5080]=GPU-UUID-RTX5080 [4060ti]=GPU-UUID-RTX4060TI)
HOLDTAG="catch-up gate $GN"
if [ $KIND = dec ]; then MAXM=${GCU_MAX_MIN:-44}; elif [ $KIND = sread ]; then MAXM=${GCU_MAX_MIN:-54}; else MAXM=${GCU_MAX_MIN:-49}; fi; WORST_OVER=15; PRE_MIN=10   # (the pre-gap estimate: the selftest, the configs, the reference ~1 min + slack)
E7_MIN=5; E7_LIM=8; DEC_MIN=3; DEC_LIM=5; CP_MIN=2; CP_LIM=4; SH_MIN=2; SH_LIM=4; SR_MIN=2; SR_LIM=5; RW_S=2   # each run's minimum to start / limit in min (2A's / 2B's)
if [ $KIND = dec ]; then REST=$(( 8 * DEC_MIN )); elif [ $KIND = sread ]; then REST=$(( 21 * SR_MIN )); else REST=$(( 8 * CP_MIN + 6 * SH_MIN )); fi   # what every step before the speed part leaves free for it (24 / 28)
NVSMI_T=20; GPUCLEAR_N=12; GPUCLEAR_S=5; GW_S=5; KL_S=2; KGRACE_N=10; KGRACE_S=2; KTERM_S=10; MEM_FLOOR_GB=12; FREE_GB=100
ENGNAMES="strata strata-host"; LOCKF=$WS/tmp/gpu-test.lock
KERR=$WS/tmp/r19/KERNEL_ERROR   # kwatch's marker of a kernel error (never taken from the environment, never cleared here)
LP=gcu${PART#c}$(date +%m%d%H%M)
MOCKENV=""; NOSHA=""; CLIENT_FILE=$GD/prompt_client.py; SRCL=$GD/sr_client.py
if [ $MOCK = 1 ]; then   # every tool, folder and lock file under scratch/mock; the real configs and stored results are only read
  O=$M/out; LIB=$M/lib; KR=$M/kr; RUE=$M/ru/port0211_rules.py; FR=$M/fr/basalt_fix_rules.py; PATCHTEST=$M/lib/patchtest.sh; LOGD=$M/logs
  PCL=$M/clients/prompt_client.py; CLIENT=$M/clients/confirm_client.py; SLOGDIR=$M/slogs; LOCKPID=$M/lockpid; PROF=$M/prof
  SRCL=$M/clients/sr_client.py
  PREVV=$M/prev-verdict.txt
  HOLD=$M/hold; NOTE=$M/lib/ntfy-note.py; STATE=$M/state.json; PRIO_DONE=$M/gatep3cu-priority-done; SRVSH=$M/lib/srv.sh
  STOPMON=$M/lib/stopmon.sh; BUILD_UNITS="gcu-mock-no-such-unit"; KERR=$M/kernel_error; LOCKF=$M/gpu-test.lock
  E2=$M/engines/engine-r26p0217s2; REF_SHA=abcdefabcdef
  SRC_P3=${MOCK_P3:-}   # (P3's real file, read only; MOCK_P3: a bad copy)
  ENGNAMES=gcumock-eng; MOCKENV=" --mock-env $M/engine-env.json"; NOSHA=--no-sha; RW_S=0.3
  CLIENT_FILE=${MOCK_CLIENT_FILE:-$GD/prompt_client.py}
  NVSMI_T=1; GPUCLEAR_N=2; GPUCLEAR_S=1; GW_S=0.3; KL_S=0.3; KGRACE_N=3; KGRACE_S=0.2; KTERM_S=1
  export PATH=$M/bin:$PATH        # (nvidia-smi is a stub there)
  export WORKWIN_STATE=$M/ww.json WORKWIN_NOW="${MOCK_NOW:-2026-11-18 09:00}" G2B_NOW="${MOCK_NOW:-2026-11-18 09:00}"
fi
CF=$O/configs; S=$O/summary.txt; G=$O/gates.txt; EL=$O/englog; FG=$O/foreign; CO=$O/cold; SHO=$O/short; RQ=$O/req; SRO=$O/sr
WSO=$O/with_server; PPLAN=$O/promptplan.json; PLAN=$O/reqplan.json; SRPLAN=$O/srplan.json
PREV=""
if [ $DRY = 0 ] && [ $MOCK = 0 ] && [ -n "$(find $EL $CO $SHO $RQ $SRO $FG -mindepth 1 -print -quit 2> /dev/null; ls $O/t0.txt 2> /dev/null)" ]; then
  # (only what a gap writes counts: a refused attempt leaves configs/, the plan and empty folders, which are rewritten)
  PREV=$O-prev-$(date +%m%d-%H%M%S); mv $O $PREV                                 # the rules judge only this attempt's files
fi
[ $DRY = 1 ] && rm -rf $O $LOGD
[ $MOCK = 1 ] && rm -rf $O
mkdir -p $O $CF $EL $FG $CO $SHO $RQ $SRO $WSO $LOGD
[ $DRY = 0 ] && [ $MOCK = 0 ] && mkdir -p $WS/tmp/r26 $WS/logs/r26
echo $PART > $O/part.txt
say() { echo "=== $(date '+%F %T') $*" | tee -a $S; }
gate() { echo "$1 $2 ${*:3} [gcu${PART#c} $(date '+%m-%d %H:%M')]" >> $G; say "  gate $*"; }
gst() { grep "^$1 " $G 2> /dev/null | tail -1 | cut -d' ' -f2; }   # a gate's last status ("" = not written)
gdet() { grep "^$1 " $G 2> /dev/null | tail -1 | cut -d' ' -f3-; }  # its detail
swr() { nice -n 19 $PY $SWR "$@" 8>&- 9>&- < /dev/null; }        # switch_rules.py (CPU only)
gr() { nice -n 19 $PY $GR "$@" 8>&- 9>&- < /dev/null; }          # gatep3cu_rules.py (CPU only)
afr() { nice -n 19 $PY $AFR "$@" 8>&- 9>&- < /dev/null; }        # afetch_rules.py (its priority rule)
br() { $PY $FR br "$@" 8>&- 9>&- < /dev/null; }                   # basalt_rules.py's subcommands (envcli)
ru() { nice -n 19 $PY $RU "$@" 8>&- 9>&- < /dev/null; }          # port0211_rules.py (CPU subcommands)
mocked() { [ $DRY = 1 ] || [ $MOCK = 1 ]; }
alert() { mocked && { say "(dry run / mock: would alert: $1 - $2)"; return 0; }; notify-send -a "Strata gaps" -u critical "$1" "$2" 2> /dev/null || true; }
note() { mocked && { say "(dry run / mock: would send the ntfy note: $1 - $2)"; return 0; }; $NOTE "$1" "$2" >> $S 2>&1 8>&- 9>&- < /dev/null || say "(the ntfy note did not go out)"; }
notes_line() { mocked && { say "(dry run / mock: would add to NOTES.md: $1)"; return 0; }; printf -- '- %s CATCH-UP STEP 1 GATE %s (%s alone vs P3; work/r26/gate-p3cu/gap-gatep3cu.sh %s, results/r26/gate-p3cu-%s/; results only): %s\n' "$(date '+%m-%d %H:%M')" "$GN" "$ARM" "$PART" "$PART" "$1" >> $WS/NOTES.md; }
KFAIL=0; PRIO=0; GAPOPEN=0; ENDING=0; T0=$(date +%s); DEADLINE=$(( T0 + MAXM * 60 )); WDG=""; KILLED=0; JP=""
PRE=""; T0T=0; CLK=$(getconf CLK_TCK)   # T0T = the gap's open in clock ticks since boot (the processes' start ticks: the same clock)
kc() { $LIB/kcheck.sh "gcu-$1" > /dev/null 8>&- 9>&- < /dev/null || { say "KERNEL CHECK FAILED after $1"; KFAIL=1; gate kfail FAIL "after $1"; return 1; }; }
left() { echo $(( DEADLINE - $(date +%s) )); }
kerr_check() {   # (Karl 11-09) a kernel error recorded by kwatch: no further step (end_gap then stops at once, the daily back)
  [ -e $KERR ] && [ $KFAIL = 0 ] && { KFAIL=1; say "a kernel error is recorded ($(head -c 160 $KERR 2> /dev/null | tr '\n' ' ')): no further step"; gate kfail FAIL "a kernel error is recorded (kwatch not cleared)"; }
  return 0
}
ok_to_go() { kerr_check; [ $KFAIL = 0 ] && [ $PRIO = 0 ] && [ $(left) -gt 0 ]; }
fits() { ok_to_go && [ $(left) -ge $(( $1 * 60 )) ]; }   # a step starts only if its minimum ends before the deadline
fitsr() { fits $(( $1 + REST )); }                       # ... and, before the speed part, if all its starts still fit after it
sha12() { sha256sum "$1" | cut -c1-12; }
jget() { nice -n 19 $P -I -B -c "import json, sys; print(json.load(open(sys.argv[1]))$2)" "$1"; }
elog() { jget "$1" "['log']"; }
exe_of() { jget "$1" "['exe']"; }
cfg_of() { case $1 in P) echo $CF/P3.json;; *) echo $CF/$ARM.json;; esac; }   # a served start's config by its tag letter
fzcfg() { case $1 in P) echo $CF/P2F.json;; R) echo $CF/PRF.json;; N) echo $CF/PNF.json;; esac; }   # (v6, S1) a frozen start's config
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
ours() { case "$1" in $E2/*) return 0;; esac; return 1; }   # this gap's binary (every arm runs engine-r26p0217s2)
uptk() { awk -v c=$CLK '{printf "%d", $1 * c}' /proc/uptime; }
ptick() { local s; s=$(cat /proc/$1/stat 2> /dev/null) || { echo 0; return 0; }; s=${s##*) }; set -- $s; echo ${20}; }
our_exe_pids() { find /proc/[0-9]*/exe -maxdepth 0 -lname "$E2/*" 2> /dev/null | cut -d/ -f3 | sort -un; }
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
  # INFO ... during TAG" into gates.txt BEFORE anything is killed: every gate written from that line on is "seen at the stop"
  local p ex
  [ -e $KERR ] || return 0
  [ -e $O/kerr.seen ] || touch $O/kerr.seen
  mkdir $O/kerr.seen.d 2> /dev/null && echo "kstop INFO a kernel-error marker seen during ${1:-a step} [gcu${PART#c} $(date '+%m-%d %H:%M:%S')]" >> $G
  [ $ENDING = 0 ] || return 0   # (never during port_gap4.sh end: the daily starting there is not this gap's)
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
  # time limit = timeout_NAME FAIL - each leaves the step out (NOT DECIDED, named)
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
  [ -n "$(gst priority_override)" ] || { gate priority_override INFO "$(echo "$1" | tail -1 | cut -c1-300)"; say "  THE PRIORITY HOLD IS OVERRIDDEN (tmp/gatep3cu-$PART-priority-done): the gap goes on"; };; esac; }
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

# ---------------------------------------------------------------- one test server (2B's), one exact7 run (2A's)
left_out() { local k; for k in env fenv line fatal foreign void swap rc timeout mem; do [ "$(gst ${k}_$1)" = FAIL ] && return 0; done; return 1; }
srvrun() {   # srvrun ARM TAG CONFIG RECS CMD LIMIT_MIN: a fresh test server (with_server.sh: cold page cache, the memory guard, the
  # shared test lock; PAID_SEARCH_KIND=test, no run id: 0 paid calls), its engine's env checked (port0211_rules.py envcheck
  # --pins: the engine AND its parent server.py; gatep3cu_rules.py armenv: the binary's sha, the fetch / INSTR / fork / v2
  # / v0.2.17 / share keys, the parent's --config, the engine's environment dumped to englog/TAG.env.json), then CMD;
  # test_cleanup (a leftover voids the start); the engine-log slice -> englog/TAG.englog; the fetch start line, the fatal lines,
  # the client chain's rc, the VmSwap / MemAvailable watch, a kernel check. 1 = not started
  local arm=$1 tag=$2 cfg=$3 recs=$4 cmd=$5 lim=$6 lab=$LP-$2 L off exe eo=$EL/$2.englog rcl rcn
  ok_to_go || { say "skipped $tag (the deadline, a kernel check or the priority rule)"; gate skip_$tag INFO "skipped (deadline / kernel / priority)"; return 1; }
  prio "the start $tag" || return 1
  gpu_clear $tag || { say "$tag NOT started (a foreign GPU user, or nvidia-smi not answering)"; return 1; }
  exe=$(exe_of $cfg); L=$(elog $cfg); mkdir -p $(dirname $L); touch $L; off=$(stat -c %s $L)
  say "server $lab ($(basename $cfg))"
  # (the job in the background, JP set before the watch starts: a kernel error stops its whole tree at once)
  ( env PAID_SEARCH_KIND=test $LIB/with_server.sh $lab $cfg -- "$PY $RUE envcheck $exe $cfg --ngpu 2 --pins --gate env_$tag --gates $G && $PY $GR armenv $exe $cfg --sha $P_SHA --dump $EL/$tag.env.json --gate fenv_$tag --gates $G$MOCKENV && ${cmd//@OFF@/$off}; echo \"$tag chain rc \$?\"" 8>&- 9>&- < /dev/null > $WSO/$tag.txt 2>&1 ) &
  JP=$!
  wstart $tag
  rwstart $JP $lim $tag
  wait $JP; JP=""
  rwstop
  kerr_check   # (a kernel error during the run: kfail is written before this start's own gates - they are "seen at the stop")
  grep -E "engine pid [0-9]+:|ENV CHECK|ARM ENV|ready|exited|refus|Error|GUARD|Traceback|chain rc|WARNING|seed [0-9]+|cold-|warm-|short|cold client|sr client|OFF PLAN|done:" $WSO/$tag.txt | cut -c1-300 | tee -a $S
  wstop $tag
  test_cleanup $lab || gate void_$tag FAIL "the run left $CLEANED behind (stopped) - the start is left out"
  tail -c +$((off + 1)) $L > $eo
  fatalchk fatal_$tag $L $off $lab
  # (stage 1's rule) the fetch start line only when the start served: env_TAG is written by the chain, which with_server.sh
  # runs only after srv.sh said ready; a start that never served is left out by its rc_ / timeout_ / void_ gate
  if [ -n "$(gst env_$tag)" ]; then   # (v6's frozen starts, S1: no fetch=2 start line - the freeze turns the fetch tier off)
    case $tag in x16*) gr fzline $eo --gate line_$tag --gates $G | tee -a $S;; *) swr startline $eo --gate line_$tag --gates $G | tee -a $S;; esac
  fi
  rcl=$(grep -o "$tag chain rc [0-9]*" $WSO/$tag.txt | tail -1); rcn=${rcl##* }
  gate start_$tag INFO "${rcl:-no rc line}; $(nrecs $recs) client record(s)"
  [ -n "$rcl" ] && [ "$rcn" = 0 ] || gate rc_$tag FAIL "the client chain $([ -n "$rcl" ] && echo "ended rc $rcn" || echo 'wrote no rc line (the server did not start, or the run was stopped)') - the start is left out"
  gate pcie_$tag INFO "$(ru pcie $eo 2> /dev/null | cut -c1-160)"
  kc $tag
  return 0
}
cstart() {   # cstart TAG SIZE ARM: one cold start (2D's / 2B's): a fresh server of the arm, stage 1's 16k cold prompt, its follow-ups
  local t=$1 s=$2 arm=$3
  fits $CP_MIN || { say "skipped cold $t (under $CP_MIN min to the deadline, a kernel check or the priority rule)"; gate skip_$t INFO "the deadline: $(( $(left) / 60 )) min left, $CP_MIN needed"; return 0; }
  srvrun $arm $t $(cfg_of $arm) "$CO/$t/rec.jsonl" "$PY $PCL http://127.0.0.1:8081 $CO/$t --size $s --label $LP-$t --elog-base @OFF@" $CP_LIM || true
}
sstart() {   # sstart TAG ARM: one short-prompt start (2B's): a fresh server of the arm, the 12 short prompts (4 uncounted, 8 counted)
  local t=$1 arm=$2
  fits $SH_MIN || { say "skipped short $t (under $SH_MIN min to the deadline, a kernel check or the priority rule)"; gate skip_$t INFO "the deadline: $(( $(left) / 60 )) min left, $SH_MIN needed"; return 0; }
  srvrun $arm $t $(cfg_of $arm) "$SHO/$t/rec.jsonl" "$PY $PCL http://127.0.0.1:8081 $SHO/$t --short --label $LP-$t --elog-base @OFF@" $SH_LIM || true
}
dstart() {   # dstart TAG: one decode start (2B's: P1 X2 X3 P4 P5 X6 X7 P8): a fresh server of the arm, the seeded six
  local t=$1 arm=${1:0:1}
  fits $DEC_MIN || { say "skipped decode $t (under $DEC_MIN min to the deadline, a kernel check or the priority rule)"; gate skip_$t INFO "the deadline: $(( $(left) / 60 )) min left, $DEC_MIN needed"; return 0; }
  srvrun $arm $t $(cfg_of $arm) "$RQ/$t/rec.jsonl" "$PY $CLIENT http://127.0.0.1:8081 $RQ/$t --plan $PLAN --set main --label $LP-$t --elog-base @OFF@" $DEC_LIM || true
}
srstart() {   # srstart TAG SIZE ARM: one follow-up start (v6): a fresh server of the arm, stage 1's cold prompt at SIZE, then its 24
  # follow-ups branching from that cached context (sr_client.py: a user turn of L = 8 .. 512 tokens each, logprobs on)
  local t=$1 s=$2 arm=$3
  fits $SR_MIN || { say "skipped follow-ups $t (under $SR_MIN min to the deadline, a kernel check or the priority rule)"; gate skip_$t INFO "the deadline: $(( $(left) / 60 )) min left, $SR_MIN needed"; return 0; }
  srvrun $arm $t $(cfg_of $arm) "$SRO/$t/rec.jsonl" "$PY $SRCL http://127.0.0.1:8081 $SRO/$t --size $s --label $LP-$t --elog-base @OFF@" $SR_LIM || true
}
fzstart() {   # fzstart TAG LETTER: one start of v6's frozen set (S1): a fresh server of P2F / PRF / PNF, stage 1's 16k cold prompt,
  # the same 24 follow-ups (exactness only: its fingerprints, never its times)
  local t=$1 a=$2
  fits $SR_MIN || { say "skipped frozen $t (under $SR_MIN min to the deadline, a kernel check or the priority rule)"; gate skip_$t INFO "the deadline: $(( $(left) / 60 )) min left, $SR_MIN needed"; return 0; }
  srvrun $a $t $(fzcfg $a) "$SRO/$t/rec.jsonl" "$PY $SRCL http://127.0.0.1:8081 $SRO/$t --size 16k --label $LP-$t --elog-base @OFF@" $SR_LIM || true
}
E7OK=" "      # the exact7 runs of this gap that ran clean (their env checked, no foreign GPU user, no swap)
eok() { case "$E7OK" in *" $1 "*) return 0;; esac; return 1; }
e7() {   # e7 NAME CONFIG REFLABEL: exact7 at pin 2500 against a stored exact7 run's outputs (2A's); every item's engine checked as
  # it starts (envcli --mode e7 --kill: env_NAME_e7); the GPU, kernel, VmSwap and memory watch around it. 1 = not run, or not clean
  local n=$1 cfg=$2 rl=$3 L=$LP-$1 xm=${4:-0} jp eg tg e7o e7orc
  eg=env_${n}_e7; tg=e7$n
  fitsr $(( E7_MIN + xm )) || { say "skipped exact7 $L (under $(( E7_MIN + xm )) + $REST min to the deadline, a kernel check or the priority rule)"; gate skip_e7$n INFO "the deadline"; return 1; }
  prio "exact7 $n" || return 1
  gpu_clear $tg || { say "exact7 $L NOT started (a foreign GPU user)"; return 1; }
  say "exact7 $L ($(basename $cfg) against $rl, pin 2500)"
  ( PIN_CACHE=2500 REF=$rl $LIB/exact7.sh $L $cfg 2>&1 | tail -9 | tee -a $S ) 8>&- 9>&- < /dev/null &
  jp=$!; JP=$jp
  wstart $tg
  rwstart $jp $E7_LIM $tg
  br envcli $(exe_of $cfg) $cfg --job $jp --mode e7 --kill --gate $eg --gates $G 2>&1 | tail -2 | tee -a $S
  wait $jp; JP=""
  rwstop
  kerr_check
  wstop $tg
  kill_ours
  kc $tg || return 1
  e7o=$(gr e7outs $PROF $L --gate rc_$tg --gates $G); e7orc=$?; say "  $e7o"; [ $e7orc = 0 ] || return 1
  [ "$(gst $eg)" = PASS ] && ! left_out $tg || return 1
  E7OK="$E7OK$n "
}
e7g() { ru e7gate $S $LP-$1 --gate $2 --gates $G ${3:-} | tee -a $S; }
e7_part() {   # 2: P3H's exact7 (the reference, in this gap), then the arm's against it; the guards and acted_e7; P3H's control only after a difference
  local l
  say "2 exact7 at pin 2500: first P3H (P3's CLI form: the fork on, no STRATA_ADAPT_FETCH, --max-context 131072) - THE REFERENCE, taken in this gap (exact7.sh's own built-in comparison of that run, REF=c13, is not judged); then $ARM's CLI form (${ARM}H.json: $SWK) against it"
  if e7 $REFL $CF/P3H.json c13 $E7_MIN; then   # (its 5 min + the arm's 5 + the speed part's reserve must fit)
    E7LAB=$LP-$REFL
    gate e7_ref PASS "P3H's exact7 $E7LAB ran clean (its env checked, no foreign GPU user, no swap, 7 outputs): the reference"
  else
    gate e7_ref NOT-DECIDED "P3H's exact7 $LP-$REFL did not run clean or did not run ($(gdet rc_e7$REFL | cut -c1-80)$(gdet skip_e7$REFL | cut -c1-40)): no reference - the arm's exact7 not run"
    return 0
  fi
  e7 $XL $CF/${ARM}H.json $E7LAB && e7g $XL e7_arm
  if [ $KFAIL = 0 ] && [ "$(gst timeout_e7$XL)" != FAIL ] && grep -q '^output *:' $PROF/$LP-$XL-x-math.out 2> /dev/null; then   # (the item finished)
    if grep -q 'strata patch guards: 7 checked, 0 off' $PROF/$LP-$XL-x-math.out; then
      gate guards PASS "$(grep -m1 -o 'strata patch guards: 7 checked, 0 off[^;]*' $PROF/$LP-$XL-x-math.out)"
    else gate guards FAIL "$(grep -m1 -o 'strata patch guards: [^;]*' $PROF/$LP-$XL-x-math.out || echo 'no patch-guard line')"; fi
    gr acted $PROF $LP-$XL --part $PART --gate $(case $PART in c9) echo acted_e7;; *) echo acted_e7_info;; esac) --gates $G | tee -a $S
  fi
  l=$(gdet e7_arm)
  if [ $KFAIL = 0 ] && eok $XL && [ "$(gst e7_arm)" = FAIL ] && [[ $l == *"slots MATCHED"* ]]; then
    REST=0   # (after a difference no speed part runs: the control needs only its own minimum)
    say "  $ARM differs from the reference at matched slots ($l): the P3 control - P3H again against the same reference in this gap"
    e7 $CTL $CF/P3H.json $E7LAB && e7g $CTL e7_ctl
  fi
}

fzorder() { nice -n 19 $P -I -B -c "import importlib.util as u; s = u.spec_from_file_location('r', '$GR'); m = u.module_from_spec(s); s.loader.exec_module(m); print(' '.join(f'{t}:{a}' for t, a in m.FZ_ORDER))" 8>&- 9>&- < /dev/null; }   # (S1) the frozen set's starts
order() { nice -n 19 $P -I -B -c "import importlib.util as u; s = u.spec_from_file_location('r', '$GR'); m = u.module_from_spec(s); s.loader.exec_module(m); k = '$1'; print(' '.join(m.dec_order('$PART')) if k == 'dec' else ' '.join(f'{t}:{z}:{a}' for t, z, a in m.cold_order('$PART')) if k == 'cold' else ' '.join(f'{t}:{z}:{a}' for t, z, a in m.sr_order('$PART')) if k == 'sr' else ' '.join(f'{t}:{a}' for t, a in m.short_order('$PART')) if k == 'short' else ' '.join(m.all_tags('$PART')))" 8>&- 9>&- < /dev/null; }

# ---------------------------------------------------------------- refusals, the signal trap, the end
DRYREF=0
refuse() {   # refuse busy|hard WHY - before the gap, nothing changed. busy: exit 1 (the starter retries); hard: an alert, exit 6
  if [ $DRY = 1 ]; then DRYREF=$((DRYREF + 1)); say "DRY RUN: the real run would REFUSE ($1) here: $2"; return 1; fi
  echo "not started ($1): $2 - nothing changed" > $O/result.txt
  say "NOT STARTED ($1): $2 - nothing changed"
  if [ "$1" = hard ]; then
    notes_line "not started: $2 - nothing changed"
    alert "catch-up gate $GN not started" "$(echo "$2" | cut -c1-120); nothing changed"; exit 6
  fi
  exit 1
}
hold() {   # the priority rule before the gap: final (exit 8), an alert, nothing changed
  if [ $DRY = 1 ]; then DRYREF=$((DRYREF + 1)); say "DRY RUN: the real run would be HELD by the priority rule here: $1"; return 1; fi
  echo "HELD by the priority rule (Karl 11-09), before the gap: $1 - nothing changed; the day-one work goes first (override: tmp/gatep3cu-$PART-priority-done with a dated reason line, only on Karl's word)" > $O/result.txt
  say "HELD (priority rule): $1 - nothing changed"
  notes_line "HELD by the priority rule before the gap: $1 - nothing changed; day-one work first"
  alert "catch-up gate $GN held" "open Qwen4 Flash weights were found: the day-one work goes first; the gap did not start"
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
    st="the gap had already closed (port_gap4.sh end had run; the stop came during the CPU checks after it - rerun gatep3cu_rules.py decide)"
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
  alert "catch-up gate $GN interrupted" "the driver was stopped; $( [ $ENDING = 1 ] && echo 'during the end: check 8080 before anything else' || { [ $GAPOPEN = 1 ] && echo 'the gap may still be open' || { grep -q '^gapend ' $G 2> /dev/null && echo 'the gap had already closed' || echo 'the gap was not open'; }; }); $l80"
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
counted_all() {   # the starts of the part (both arms) that served and were not left out and not cut by a kernel stop
  local t stg
  stg=$(grep -E '^(kstop|kfail) ' $G 2> /dev/null | grep -oE '(during|after) [^ ]+' | awk '{print $2}' | tr '\n' ' ')
  for t in $(order all); do
    [ -e $EL/$t.englog ] || continue; left_out $t && continue; case " $stg " in *" $t "*) continue;; esac; echo $t
  done
}
letter() { case $1 in c16*) echo ${1:3:1};; s[A-Z]*) echo ${1:1:1};; f16*) echo ${1:3:1};; f128*) echo ${1:4:1};; x16*) echo ${1:3:1};; *) echo ${1:0:1};; esac; }   # a start's arm letter
after_checks() {   # CPU only (after port_gap4.sh end), on every counted start: the start lines with the part's keys (sl_TAG),
  # lossless per arm (lossless_P with P3.json, lossless_X with the arm's config), #3961's line, the decode parts' continuations per arm
  local sl t cp L nm dp r h m
  cp=$(counted_all | tr '\n' ' ')
  [ -n "${cp// /}" ] || { say "  no counted start: no start-line / lossless / lost-answer / continuation check (NOT DECIDED)"; return 0; }
  for L in P $X; do
    nm=$([ $L = P ] && echo P || echo X)
    for t in $cp; do case $t in x16*) continue;; esac; [ "$(letter $t)" = $L ] && cat $EL/$t.englog; done > $O/$L-slices.log 2> /dev/null
    if [ -s $O/$L-slices.log ]; then
      CFG=$(cfg_of $L) TREE=strata-r26p0217 ELOG=$O/$L-slices.log nice -n 19 $PATCHTEST lossless 8>&- 9>&- < /dev/null 2>&1 | grep -E "PASS|FAIL" | tail -6 > $O/lossless-$L.txt
      grep -q 'cfg: PASS' $O/lossless-$L.txt && ! grep -q FAIL $O/lossless-$L.txt && gate lossless_$nm PASS "$(basename $(cfg_of $L)) + its counted starts' engine-log slices clean" || gate lossless_$nm FAIL "$(tail -1 $O/lossless-$L.txt | cut -c1-140)"
    else gate lossless_$nm NOT-DECIDED "no counted start of $L"; fi
    if [ $KIND = dec ]; then   # (2B's cont_P, on each arm's counted decode starts)
      dp=$(for t in $cp; do [ "$(letter $t)" = $L ] && echo $EL/$t.englog; done)
      if [ -n "$dp" ]; then
        nice -n 19 $P $KR/gap9_verdicts.py cont $dp 8>&- 9>&- < /dev/null > $O/cont-$L.txt 2>&1
        r=$(grep -oE '[0-9]+ hits, [0-9]+ misses' $O/cont-$L.txt | tail -1); h=$(echo "$r" | grep -oE '^[0-9]+'); m=$(echo "$r" | grep -oE '[0-9]+ misses' | grep -oE '[0-9]+')
        if [ -n "$h" ] && [ "$h" -ge 1 ] && [ "${m:-1}" = 0 ]; then gate cont_$nm PASS "continuations ($L): $r"; else gate cont_$nm FAIL "continuations ($L): ${r:-none found}"; fi
      fi
    fi
  done
  if [ $KIND = sread ]; then   # (S1) the frozen set's lossless check, each frozen config on its own counted starts
    for L in P R N; do
      for t in $cp; do case $t in x16*) [ "$(letter $t)" = $L ] && cat $EL/$t.englog;; esac; done > $O/F$L-slices.log 2> /dev/null
      [ -s $O/F$L-slices.log ] || continue
      CFG=$(fzcfg $L) TREE=strata-r26p0217 ELOG=$O/F$L-slices.log nice -n 19 $PATCHTEST lossless 8>&- 9>&- < /dev/null 2>&1 | grep -E "PASS|FAIL" | tail -6 > $O/lossless-F$L.txt
      grep -q 'cfg: PASS' $O/lossless-F$L.txt && ! grep -q FAIL $O/lossless-F$L.txt && gate lossless_F$L PASS "$(basename $(fzcfg $L)) + its counted starts' engine-log slices clean" || gate lossless_F$L FAIL "$(tail -1 $O/lossless-F$L.txt | cut -c1-140)"
    done
  fi
  sl=$(for t in $cp; do slog $LP-$t; done | tr '\n' ' ')
  [ -n "${sl// /}" ] && ru lost $sl --gate lost_answers --gates $G | tee -a $S
  for t in $cp; do gr startlines $EL/$t.englog $(slog $LP-$t) --env $EL/$t.env.json --letter $(letter $t) --part $PART --gate sl_$t --gates $G | sed "s/^/  start lines $t: /" | tee -a $S > /dev/null; done
  say "  start lines on the $(echo $cp | wc -w) counted start(s): $(grep -c '^sl_[A-Za-z0-9]* PASS' $G) PASS, $(grep -c '^sl_[A-Za-z0-9]* FAIL' $G) FAIL"
}
after_gap() {   # CPU only, nice 19, after the end: the checks, the decision
  [ $MOCK = 1 ] && [ -n "${MOCK_AFTER_SLEEP:-}" ] && { say "(mock) after_gap sleeps $MOCK_AFTER_SLEEP s"; sleep $MOCK_AFTER_SLEEP; }
  after_checks
  gr decide $O --part $PART --quiet > $O/decide.out 2>&1 || say "gatep3cu_rules.py decide failed - rerun it by hand ($PY $GR decide $O --part $PART): $(tail -1 $O/decide.out)"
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
      alert "catch-up gate $GN stopped: kernel error" "a kernel error during gate $GN; it stopped at once; $(d8080); kwatch not cleared"
    else   # (ENDING stays 1: end has run and failed; no second end, no cleanup)
      alert "catch-up gate $GN: kernel error, 8080 not back" "a kernel error during gate $GN and port_gap4 end failed: 8080 and the research queue need a look"
    fi
    after_gap
    finish "KERNEL ERROR during the gap - stopped at once, $([ $GAPOPEN = 0 ] && d8080 || echo '8080 NOT back (port_gap4.sh end failed)'); kwatch not cleared; partial results in decision.txt: $(cat $O/result-line.txt 2> /dev/null)" 3
  fi
  lock_sweep
  say "port_gap4.sh end: the daily back on 8080 - nothing switched"
  ENDING=1
  if ! $KR/port_gap4.sh end 8>&- 9>&- < /dev/null 2>&1 | tee -a $S; then
    say "port_gap4.sh end FAILED: 8080 and the research queue need a look"
    alert "catch-up gate $GN: 8080 not back" "port_gap4 end failed after gate $GN; 8080 and the research queue need a look"
    after_gap
    finish "port_gap4.sh end FAILED - 8080 and the research queue need a look; the results are in decision.txt: $(cat $O/result-line.txt 2> /dev/null)" 4
  fi
  ENDING=0; GAPOPEN=0
}
ww_check() {   # ww_check MINUTES: Karl's working window AND weekday 07:00-18:00, or a window Karl opened by name (gate 2B's rule: tonight KARL_NIGHT_1123, until 06:30) for MINUTES from now; no = busy
  local out rc
  out=$(gr window $1 2>&1); rc=$?
  say "  $(echo "$out" | tail -1 | cut -c1-300)"
  [ $rc = 0 ] && return 0
  refuse busy "$(echo "$out" | tail -1 | cut -c1-200)"
}

# ================================================================ 0 before the gap (no GPU; 8080 untouched)
: > $G
[ -n "$PREV" ] && say "an earlier attempt's outputs moved to $PREV"
say "CATCH-UP STEP 1 GATE $GN (work/r26/gate-p3cu/gap-gatep3cu.sh $PART, Karl 11-23: one switch at a time under the 2D rule): $ARM = P3 with $SWK (the only change) vs P3 (r26-port0217-p3.json on engine-r26p0217s2) - exact7 against P3H's exact7 in this gap (bit-exact required), then ONLY IF EXACT $([ $KIND = dec ] && echo "decode 4 v 4 on the seeded six (2B's method: the adjusted metric at slopes 2.3 / 3.03 / 4.2; FASTER = beyond noise at every slope)" || echo "cold 16k 4 v 4 and the short prompts 3 v 3 (FASTER = a row's TTFT and prompt tok/s beyond noise, the other not slower)") - results only, nothing adopted, nothing switches$([ $DRY = 1 ] && echo ' [DRY RUN]')$([ $MOCK = 1 ] && echo ' [MOCK RUN: every tool a stub under scratch/mock]')"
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
# -- one at a time, in order (Karl 11-20: split into gaps, each later part after the earlier part's verdict)
if [ -n "$PREVP" ]; then
  if [ -s $PREVV ]; then gate prev_first PASS "gate CU-$PREVP wrote its verdict ($(head -1 $PREVV | cut -c1-160))"
  else gate prev_first FAIL "gate CU-$PREVP's verdict ($PREVV) is missing"; refuse hard "$GN runs after CU-$PREVP (one at a time, in order): $PREVV is missing"; fi
fi
# -- the build, the engine, the tree, the files (a missing engine is a refusal, never a crash)
HNOW=$(git -C $W17 rev-parse HEAD 2> /dev/null)
if [ $MOCK = 0 ]; then
  for f in $GR $MK $PCL $PC2B $RULES2B $RULES2D $MKID $MK2B $SWR $AFR $RU $FR $CRF $CLIENT $WS/work/r23/basalt_rules.py $KR/g17_rules.py \
           $WS/work/r24/gaps/r24_rules.py $WS/work/r23/sampled-qwen/sq.py $KR/port_gap4.sh $KR/gap9_verdicts.py $LIB/with_server.sh \
           $LIB/exact7.sh $LIB/run.sh $LIB/guard.py $LIB/kcheck.sh $LIB/p0_table.py $SRVSH $STOPMON $NOTE $PATCHTEST $W17/terminal/serve/server.py \
           $S2A $S2 $P3CFG $MKP3F $MKP3 $S1PLAN $GGUF $WS/work/r24/schedule/workwin.py $SRCL $W17/terminal/tools/strata_tokenizer.py; do
    [ -f $f ] || refuse hard "missing: $f"
  done
  [ -d $PROMPT_DIR ] || refuse hard "missing the prompt folder $PROMPT_DIR"
  [ -d $MTPRT ] || refuse hard "missing the MTP folder $MTPRT"
  BP_OK=1   # (a refusal in the dry run goes on: the build gate then says FAIL)
  if [ ! -x $E2/strata ]; then BP_OK=0; refuse hard "engine-r26p0217s2/strata is missing (results/r26/port/build-r26p0217.sh engine)"
  else
    P_SHA=$(sha12 $E2/strata)
    if [ "$(cut -c1-12 $E2/SHA256 2> /dev/null)" != "$P_SHA" ] || [ "$(sha12 $W17/build-r26/strata 2> /dev/null)" != "$P_SHA" ] \
       || [ -z "$HNOW" ] || ! grep -q "^v0.2.17 + $NCOMMITS commits (branch $BRANCH $HNOW)" $E2/SOURCE 2> /dev/null \
       || [ "$(git -C $W17 rev-list --count v0.2.17..HEAD 2> /dev/null)" != "$NCOMMITS" ]; then
      BP_OK=0; refuse hard "engine-r26p0217s2 is not the recorded build of $BRANCH ${HNOW:0:12} ($P_SHA: its SHA256 file, strata-r26p0217/build-r26/strata, SOURCE 'v0.2.17 + $NCOMMITS commits (branch $BRANCH HEAD)')"
    fi
    [ "$P_SHA" = $REF_SHA ] || { BP_OK=0; refuse hard "engine-r26p0217s2 is $P_SHA, not $REF_SHA: P3 names engine-r26p0217s2 $REF_SHA"; }
  fi
  [ -z "$(GIT_OPTIONAL_LOCKS=0 git -C $W17 status --porcelain --untracked-files=no 2> /dev/null)" ] || { BP_OK=0; refuse hard "strata-r26p0217 is dirty"; }
  grep -qE "^SERVED_KNOWN=\"[^\"]*$B_SHA" $KR/port_gap4.sh || refuse hard "work/r22/port_gap4.sh does not know the daily's engine $B_SHA"
  for p in $(pgrep -x ninja); do case $(readlink /proc/$p/cwd 2> /dev/null) in $W17|$W17/*) refuse busy "a ninja build runs in $(readlink /proc/$p/cwd) (pid $p)";; esac; done
  free=$(df --output=avail -B1G $WS/results | tail -1 | tr -d ' ')
  [ "${free:-0}" -ge $FREE_GB ] || refuse hard "only ${free} GB free on results/ (the floor is $FREE_GB GB)"
  [ "$(memav)" -ge $MEM_FLOOR_GB ] || refuse busy "MemAvailable $(memav) GB is under the $MEM_FLOOR_GB GB floor"
  [ $BP_OK = 1 ] && gate build_p3 PASS "engine-r26p0217s2 $P_SHA = $(head -1 $E2/SOURCE 2> /dev/null | cut -c1-140)" || gate build_p3 FAIL "engine-r26p0217s2 missing or not the recorded build of $REF_SHA (refused above)"
  n8=$(grep -c 'windows hold up to 8 rows' $CFGLOG_P 2> /dev/null)
  [ "${n8:-0}" -ge 1 ] && gate build8 PASS "the rebased port: verify windows hold up to 8 rows" || gate build8 FAIL "the r26 configure log does not say 8 rows ($CFGLOG_P)"
  bo=""; cc=$W17/build-r26/CMakeCache.txt   # (the identity gate's, the port's tree: no MMQ option since v0.2.16, OWN_CPU_QUANT off)
  [ -f $cc ] || bo="$bo $cc missing;"
  ! grep -q '^STRATA_MMQ:' $cc 2> /dev/null || bo="$bo $cc: names STRATA_MMQ (not v0.2.17's build);"
  grep -q '^STRATA_OWN_CPU_QUANT:BOOL=OFF$' $cc 2> /dev/null || bo="$bo $cc: not STRATA_OWN_CPU_QUANT:BOOL=OFF;"
  grep -q 'STRATA_OWN_CPU_QUANT=OFF' $E2/SOURCE 2> /dev/null || bo="$bo $E2/SOURCE does not name STRATA_OWN_CPU_QUANT=OFF;"
  [ -z "$bo" ] && gate buildopts PASS "the port's build: no STRATA_MMQ line and STRATA_OWN_CPU_QUANT:BOOL=OFF (the ggml-cpu pool), its SOURCE says so" || gate buildopts FAIL "${bo:1:400}"
  say "  files, the engine ($P_SHA), the tree and port_gap4.sh checked"
else
  [ "${MOCK_P_MISSING:-0}" = 1 ] && refuse hard "engine-r26p0217s2/strata is missing (mock)"
  P_SHA=${MOCK_P_SHA:-abcdefabcdef}
  [ "$P_SHA" = $REF_SHA ] || refuse hard "engine-r26p0217s2 is $P_SHA, not $REF_SHA: P3 names engine-r26p0217s2 $REF_SHA (mock)"
  gate build_p3 PASS "(mock) engine-r26p0217s2 $P_SHA"
  [ "${MOCK_BUILD8_FAIL:-0}" = 1 ] && gate build8 FAIL "(mock) the r26 configure log does not say 8 rows" || gate build8 PASS "(mock) 8-row windows"
  if [ "${MOCK_MMQ_ON:-0}" = 1 ]; then gate buildopts FAIL "(mock) strata-r26p0217/build-r26/CMakeCache.txt: names STRATA_MMQ (not v0.2.17's build)"
  else gate buildopts PASS "(mock) no MMQ, OWN_CPU_QUANT off"; fi
fi
[ $DRY = 1 ] && [ -z "$P_SHA" ] && P_SHA=000000000000   # (the dry run's plan prints go on without the engine)
[ "$(gst build8)" = PASS ] || refuse hard "the r26 configure log does not say 8-row windows"
[ "$(gst buildopts)" = PASS ] || refuse hard "the port's build is not v0.2.17's default no-MMQ build with STRATA_OWN_CPU_QUANT=OFF: $(grep '^buildopts ' $G | tail -1 | cut -d' ' -f3- | cut -c1-200)"
# -- the rules: selftest (stored and synthetic data, under OUTDIR or the dry run's scratch)
ST_=$O/selftest-rules; [ $DRY = 1 ] && ST_=$GD/scratch/selftest-dry-$PART
if [ $MOCK = 0 ] || [ "${MOCK_SELFTEST:-0}" = 1 ]; then
  gr selftest $ST_ > $O/selftest-rules.out 2>&1 || refuse hard "gatep3cu_rules.py selftest failed ($(tail -1 $O/selftest-rules.out | cut -c1-160))"
  say "  $(tail -1 $O/selftest-rules.out)"; rm -rf $ST_
fi
# -- the configs (P3 = 2B's served recipe on P3's file, P3H = the identity gate's CLI recipe on it, the arm = its base + the part's change), the pins,
# the client, the reference, the plan
MC=$(nice -n 19 $PY $MK make $CF --part $PART --log-dir $LOGD ${SRC_P3:+--src-p3 $SRC_P3} $NOSHA --gate cfg --gates $G 8>&- 9>&- < /dev/null 2>&1 | tail -1); say "  $(echo "$MC" | cut -c1-400)"
gr pins ${SRC_P3:-$P3CFG} --gate pins --gates $G | tee -a $S          # (the pins first: a cfg refusal still names them)
gr pins $CF/P3.json --gate pins_p3 --gates $G | tee -a $S
gr pins $CF/P3H.json --gate pins_p3h --gates $G | tee -a $S
gr pins $CF/$ARM.json --part $PART --gate pins_arm --gates $G | tee -a $S
gr pins $CF/${ARM}H.json --part $PART --gate pins_armh --gates $G | tee -a $S
FZPINS=""
if [ $KIND = sread ]; then   # (S1) the frozen set's configs: PINS3 with their --short-read + THE NAMED EXCEPTION (the FX freeze)
  gr pins $CF/P2F.json --frozen P --gate pins_p2f --gates $G | tee -a $S
  gr pins $CF/PRF.json --frozen R --gate pins_prf --gates $G | tee -a $S
  gr pins $CF/PNF.json --frozen N --gate pins_pnf --gates $G | tee -a $S
  FZPINS="pins_p2f pins_prf pins_pnf"
fi
[ "$(gst cfg)" = PASS ] || refuse hard "the gate's configs do not check out: $(echo "$MC" | cut -c1-200)"
for k in pins pins_p3 pins_p3h pins_arm pins_armh $FZPINS; do
  [ "$(gst $k)" = PASS ] || refuse hard "the port's pins are not in the gate's configs ($k: PINS3 at P3's values: 2A's 27 + v0.2.17's eight with the fork ON and POOL_DEP 1, and the 4 keys; the arm's one exception: $SWK): $(gdet $k | cut -c1-200)"
done
gr client $CLIENT_FILE --gate client_ok --gates $G | tee -a $S   # (the gate's own copy; the mock's stub client runs that same file)
[ "$(gst client_ok)" = PASS ] || refuse hard "the prompt client is not gate 2B's reviewed client: $(gdet client_ok | cut -c1-200)"
# (the exact7 reference is P3H's exact7 taken in the gap - step 2 -, not a stored one: no stored exact7 of P3 exists)
if [ $KIND = dec ]; then
  if [ $MOCK = 1 ]; then cp $M/reqplan.json $PLAN; gate reqplan PASS "(mock) the seeded six"
  else RP=$(nice -n 19 $PY $CRF plan $PLAN --gate reqplan --gates $G 8>&- 9>&- < /dev/null 2>&1 | tail -1); say "  request plan: $(echo "$RP" | cut -c1-300)"; fi
  [ "$(gst reqplan)" = PASS ] || refuse hard "the request plan (the seeded six) could not be made: $(gdet reqplan | cut -c1-200)"
elif [ $KIND = sread ]; then
  gr srplan $SRPLAN --gate srplan --gates $G | tee -a $S   # (the reference tokenizer counts every planned user turn: a few seconds of CPU)
  [ "$(gst srplan)" = PASS ] || refuse hard "the follow-up plan does not check out (stage 1's 16k / 128k texts, every user turn exactly L tokens): $(gdet srplan | cut -c1-200)"
else
  gr promptplan $PPLAN --gate promptplan --gates $G | tee -a $S
  [ "$(gst promptplan)" = PASS ] || refuse hard "the prompt plan does not check out (the 16k text must be stage 1's, the short set 2B's): $(gdet promptplan | cut -c1-200)"
fi
gr rules $O/rules.txt | sed 's/^/  /' | tee -a $S
if [ $KIND = sread ]; then
  say "  estimate: ~40 min with 8080 down (open 1, exact7 3.5, 8 16k follow-up starts 12.5, 8 128k starts 15, the frozen set's 4 16k starts 6.2, the end 1; the exact7 control only after a difference: +3.5; the frozen negative control only when PRF = P2F at 24-64: +1.6); deadline $MAXM min for new steps after the gap opens; 8080 down $((MAXM + WORST_OVER)) min at most; the pre-gap work ~2 min before it (8080 serving)"
elif [ $KIND = dec ]; then
  say "  estimate: ~26 min with 8080 down when EXACT (open 1, exact7 P3H 3.5 + the arm 3.5, 8 decode starts 17, the end 1); not exact: the control +3.5 and no speed part, ~12.5 min; deadline $MAXM min for new steps after the gap opens; 8080 down $((MAXM + WORST_OVER)) min at most; the pre-gap work ~1 min before it (8080 serving)"
else
  say "  estimate: ~24 min with 8080 down when EXACT (open 1, exact7 P3H 3.5 + the arm 3.5, 8 cold 16k starts 8.3, 6 short starts 6.6, the end 1); not exact: the control +3.5 and no speed part, ~12.5 min; deadline $MAXM min for new steps after the gap opens; 8080 down $((MAXM + WORST_OVER)) min at most; the pre-gap work ~1 min before it (8080 serving)"
fi
if [ $DRY = 1 ]; then
  say "DRY RUN: would check that no other gap / test lock / model server but the daily ($B_SHA) / 8081 listener is there, the card map against nvidia-smi, that the kernel-log watcher runs, a kernel check, and the window for $((MAXM + WORST_OVER)) min"
  say "DRY RUN: the gap would now run:"
  say "  GAP_MAX_MIN=$((MAXM + WORST_OVER)) PG_MAY_START='gatep3cu_rules.py window $((MAXM + WORST_OVER))' $KR/port_gap4.sh begin \"$HOLDTAG: ...\"; the watchdog (open past the deadline + $((WORST_OVER + 5)) min: one critical alert); the priority rule; deadline $MAXM min after it opens"
  say "  2 exact7: PIN_CACHE=2500 REF=c13 $LIB/exact7.sh $LP-$REFL $CF/P3H.json (the reference: e7_ref), then PIN_CACHE=2500 REF=$LP-$REFL $LIB/exact7.sh $LP-$XL $CF/${ARM}H.json (+ br envcli --mode e7 --kill on each) -> e7gate e7_arm; guards; gatep3cu_rules.py acted --part $PART; only if e7_arm FAILS at MATCHED slots: exact7.sh $LP-$CTL $CF/P3H.json REF=$LP-$REFL -> e7_ctl; then speed_part: the speed part below runs ONLY if e7_ref and e7_arm PASS"
  if [ $KIND = sread ]; then
    for x in $(order sr); do
      IFS=: read t z a <<< "$x"; say "  3 follow-ups $t: with_server.sh $LP-$t $(cfg_of $a) -- \"envcheck --ngpu 2 --pins && armenv --sha $P_SHA --dump $EL/$t.env.json && sr_client.py http://127.0.0.1:8081 $SRO/$t --size $z\" (limit $SR_LIM min); startline; fatal"
    done
    for x in $(fzorder); do
      IFS=: read t a <<< "$x"; say "  3b frozen $t: with_server.sh $LP-$t $(fzcfg $a) -- \"envcheck --ngpu 2 --pins && armenv --sha $P_SHA --dump $EL/$t.env.json && sr_client.py http://127.0.0.1:8081 $SRO/$t --size 16k\" (limit $SR_LIM min); fzline (no fetch=2 line); fatal"
    done
    say "  3c only if gatep3cu_rules.py fzneed $O says yes (PRF = P2F at 24-64): the negative control x16N1 the same way on $(fzcfg N) (--short-read 0)"
  elif [ $KIND = dec ]; then
    for t in $(order dec); do a=${t:0:1}; say "  3 decode $t: with_server.sh $LP-$t $(cfg_of $a) -- \"envcheck --ngpu 2 --pins && armenv --sha $P_SHA --dump $EL/$t.env.json && confirm_client.py http://127.0.0.1:8081 $RQ/$t --plan $PLAN --set main --label $LP-$t\" (limit $DEC_LIM min); startline; fatal; pcie"; done
  else
    for x in $(order cold); do
      IFS=: read t z a <<< "$x"; say "  3 cold $t: with_server.sh $LP-$t $(cfg_of $a) -- \"envcheck --ngpu 2 --pins && armenv --sha $P_SHA --dump $EL/$t.env.json && prompt_client.py http://127.0.0.1:8081 $CO/$t --size $z\" (limit $CP_LIM min); startline; fatal"
    done
    for x in $(order short); do
      IFS=: read t a <<< "$x"; say "  3 short $t: with_server.sh $LP-$t $(cfg_of $a) -- \"envcheck --ngpu 2 --pins && armenv --sha $P_SHA --dump $EL/$t.env.json && prompt_client.py http://127.0.0.1:8081 $SHO/$t --short\" (limit $SH_LIM min); startline; fatal"
    done
  fi
  say "  4 the lock sweep; $KR/port_gap4.sh end; kcheck; then (CPU, on every counted start) gatep3cu_rules.py startlines --letter L --part $PART -> sl_TAG, patchtest.sh lossless per arm, port0211_rules.py lost$([ $KIND = dec ] && echo ', gap9_verdicts.py cont per arm'), gatep3cu_rules.py decide $O --part $PART; result.txt, NOTES.md, ntfy"
  say "DRY RUN done: $DRYREF refusal(s) would stop the real run now"
  exit 0
fi
# -- right before the gap: the busy checks again, the kernel, the window
preflight
if [ $MOCK = 0 ]; then
  [ -f $WS/tmp/r19/kwatch.pid ] && kill -0 "$(cat $WS/tmp/r19/kwatch.pid)" 2> /dev/null || refuse hard "the kernel-log watcher is not running"
  [ -e $KERR ] && refuse hard "a kernel-error marker is present (tmp/r19/KERNEL_ERROR): Karl clears kwatch"
  $LIB/kcheck.sh gcu-pre > /dev/null 8>&- 9>&- < /dev/null || refuse hard "a kernel check fails before the gap"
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
  $KR/port_gap4.sh begin "$HOLDTAG: P3's $ARM ($SWK) against P3 - exactness and $([ $KIND = dec ] && echo decode || { [ $KIND = sread ] && echo 'follow-up'; } || echo 'prompt') speed (measurements only, nothing switches)" 8>&- 9>&- < /dev/null 2>&1 | tee -a $S; BRC=${PIPESTATUS[0]}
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
      && notify-send -a "Strata gaps" -u critical "catch-up gate $GN overrun" "gate $GN is still open $((WORST_OVER + 5)) min past its deadline (past its worst case): 8080 may be down" ) &   # (gate 2A's review LOW 3)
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

# ---- 2 exact7: P3H's in this gap (the reference), the arm's against it (the control only after a difference)
if [ $KFAIL = 0 ] && prio "exact7"; then e7_part; fi
SPEED=0   # (Karl 11-23: exact ones get a served A/B; others go through NLL + KL first)
if [ "$(gst e7_ref)" = PASS ] && [ "$(gst e7_arm)" = PASS ]; then
  SPEED=1; gate speed_part INFO "ran: e7_ref and e7_arm PASS (EXACT) - the served A/B follows"
else
  gate speed_part INFO "skipped: e7_ref $(gst e7_ref) / e7_arm $(gst e7_arm)$([ -n "$(gst e7_ctl)" ] && echo " / e7_ctl $(gst e7_ctl)") - not EXACT or not decided: no speed part (Karl 11-23: exact ones get a served A/B; others go through NLL + KL first)"
  say "3 no speed part: the exactness is not EXACT ($(gst e7_arm)) - the gap ends"
fi
# ---- 3 the speed part (ONLY AFTER EXACT): decode parts 4 v 4 (2B's); prompt parts cold 16k 4 v 4 (2D's) then short 3 v 3 (2B's); (2D's v6 branch: unused)
if [ $KIND = sread ]; then
  if [ $KFAIL = 0 ] && prio "the follow-up starts"; then
    say "3 follow-ups P3 vs $ARM: $(order sr | sed 's/:[^ ]*//g') (a fresh test server each: stage 1's cold prompt at 16k / 128k, then 24 follow-ups of 8 .. 512 tokens branching from it, logprobs on)"
    for x in $(order sr); do
      { [ $KFAIL = 1 ] || [ $PRIO = 1 ]; } && break
      IFS=: read t z a <<< "$x"; srstart $t $z $a
    done
  fi
  if [ $KFAIL = 0 ] && [ $PRIO = 0 ] && prio "the frozen set"; then   # (S1) exactness only: P2F / PRF in the FX freeze at 16k
    say "3b the frozen set (exactness only, 16k): $(fzorder | sed 's/:[^ ]*//g') (P2F / PRF = P3 + --expert-cache 2500 --pcie-frac 0 --adapt-swaps 0, STRATA_ADAPT_FETCH=0; --short-read 64 / 16; the same 24 follow-ups)"
    for x in $(fzorder); do
      { [ $KFAIL = 1 ] || [ $PRIO = 1 ]; } && break
      IFS=: read t a <<< "$x"; fzstart $t $a
    done
    if [ $KFAIL = 0 ] && [ $PRIO = 0 ]; then
      FZN=$(gr fzneed $O 2> /dev/null | tail -1)
      if [ "$FZN" = yes ]; then
        say "3c PRF = P2F at 24-64: the negative control x16N1 (PNF, --short-read 0 - every part batched) must differ from P2F at 8 / 16"
        fzstart x16N1 N
      else
        say "3c the negative control not run (fzneed: ${FZN:-no answer}: the frozen verdict does not wait on it)"
      fi
    fi
  fi
elif [ $KIND = dec ]; then
  if [ $SPEED = 1 ] && [ $KFAIL = 0 ] && prio "the decode starts"; then
    say "3 decode P3 vs $ARM: $(order dec | tr ' ' ' ') (a fresh test server each, the seeded six; gate 2B's method)"
    for t in $(order dec); do { [ $KFAIL = 1 ] || [ $PRIO = 1 ]; } && break; dstart $t; done
  fi
else
  if [ $SPEED = 1 ] && [ $KFAIL = 0 ] && prio "the cold prompts"; then
    say "3 cold prompts P3 vs $ARM at 16k, each followed by 2B's 4 follow-up turns (a fresh test server each; 4 passes, P3 $ARM / $ARM P3 / P3 $ARM / $ARM P3)"
    for x in $(order cold); do
      { [ $KFAIL = 1 ] || [ $PRIO = 1 ]; } && break
      IFS=: read t z a <<< "$x"; cstart $t $z $a
    done
  fi
  if [ $SPEED = 1 ] && [ $KFAIL = 0 ] && prio "the short prompts"; then
    say "3 short prompts P3 vs $ARM: 12 cold prompts of ~300-900 tokens a start (4 uncounted warm-up, 8 counted; 3 passes, P3 $ARM / $ARM P3 / P3 $ARM)"
    for x in $(order short); do
      { [ $KFAIL = 1 ] || [ $PRIO = 1 ]; } && break
      IFS=: read t a <<< "$x"; sstart $t $a
    done
  fi
fi

# ---- 4 the lock sweep, the daily back, the decision
DOWN_WORK=$(( ($(date +%s) - T0) / 60 ))
say "the gap's work took $DOWN_WORK min (deadline $MAXM)"
kerr_check   # (a kernel error after the last step: kfail, and end_gap takes the kernel-error path - exit 3)
end_gap
DOWN=$(( ($(date +%s) - T0) / 60 ))
KA=ok; KWHY=""
[ -e $KERR ] && { KA=FAILED; KWHY="kwatch's marker appeared during port_gap4.sh end: $(head -c 120 $KERR | tr '\n' ' ')"; }
$LIB/kcheck.sh gcu-after > /dev/null 8>&- 9>&- < /dev/null || { KA=FAILED; KWHY="${KWHY:+$KWHY; }the kernel check after the daily came back failed (see kwatch.log)"; }
[ $KA = ok ] && gate kcheck_after PASS "the kernel check after the daily came back" || gate kcheck_after FAIL "$KWHY"
say "8080 was down for about $DOWN min; kernel check after the gap: $KA"
[ $KA = ok ] || alert "catch-up gate $GN: kernel error after the steps" "$KWHY; $(d8080); kwatch not cleared"
after_gap
RL=$(cat $O/result-line.txt 2> /dev/null || echo "decision missing - rerun gatep3cu_rules.py decide")
if [ $KA != ok ]; then
  finish "KERNEL ERROR after the gap's steps ($KWHY) - $(d8080) ($DOWN min after the open), kwatch not cleared, nothing switched; the results: $RL" 3
fi
if [ $PRIO = 1 ]; then
  alert "catch-up gate $GN stopped" "open Qwen4 Flash weights were found during the gap: it ended early, the daily is back; the day-one work goes first"
  finish "STOPPED by the priority rule (Karl 11-09: day-one work first; $PRIOWHY); the daily back after $DOWN min, nothing switched; what ran: $RL" 8
fi
NT=$(printf '%s | %s' "$(sed -n 1p $O/verdict.txt 2> /dev/null)" "$(sed -n 3p $O/verdict.txt 2> /dev/null)")
note "catch-up gate $GN done" "$(echo "$NT" | cut -c1-160) (8080 back after $DOWN min; nothing switched)"   # (ntfy cuts at 160)
finish "DONE (measurements only, nothing switched; 8080 down $DOWN min; kernel check after: $KA): $RL" 0

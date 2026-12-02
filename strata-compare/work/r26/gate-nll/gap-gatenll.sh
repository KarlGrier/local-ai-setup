#!/bin/bash
# gap-gatenll.sh - r26 (written 2026-11-20 at the desk; cal and cand ran 11-20; extended 11-23 at the desk by
# work/r26/gate-nll/scratch/make_gatenll_kl.py from gap-gatenll.sh.before-kl - Karl 11-21: the KL condition and STRATA_IQ_MT_MIN=1
# as a second calibration point - the part mt and MT in cal NOT RUN; only the --mock test and the --dry-run ran):
# THE LONG-TEXT NLL GATE (Karl 11-20: "Fork text rule: (b). Add the long-text NLL check ... Calibrate it first: stock v0.2.17
# and today's daily must pass the same check against the same reference ... Make it the rule for every future change";
# results/r26/NLL-GATE-DESIGN.md). THREE PARTS, one gap each: `cal` (REF ST B MT POS NEG: the reference, the three
# calibration points - stock, the daily, the daily + STRATA_IQ_MT_MIN=1 -, the positive and the negative control), `cand`
# (ANCHOR CAND P2: the reference again on 4 documents, the port with the fork on, the port as configured), only after cal's
# decision says CALIBRATED, and `mt` (ANCHOR MT: completes the 11-20 calibration, which ran before MT; only after cal's stored
# decision says CALIBRATED; then gatenll_rules.py redecide at the desk). Every arm reads the frozen corpus (work/r26/gate-nll/
# corpus: 24 documents, 98,354 tokens) through the verify windows (STRATA_LOGPOS) on the RTX 5080 alone, every expert on the
# CPU pool, no adaptation (gatenll_rules.py's docstring = the rule text, frozen into rules.txt before the gap opens). Built from
# the identity gate's reviewed driver (work/r26/gate-0217id/gap-gate0217id.sh) by work/r26/gate-nll/scratch/make_gatenll.py,
# with its machinery kept verbatim (names mapped) - the refusals before the gap, port_gap4.sh begin / end with PG_MAY_START =
# the working-window rule (gate 2B's window_ok, imported by gatenll_rules.py window), the test lock, the kernel-error stop and
# kernel checks, the lock-fd rule (every child with 8>&- 9>&-), the priority rule, the watchdog, the deadline, the per-run
# limits, the standing swap rule, the MemAvailable watch, the foreign-GPU-user check, the card map, the lock sweep,
# test_cleanup, the pid file, the signal trap, critical "Strata gaps" alerts, --dry-run, --mock - and its steps replaced by the
# arms. MEASUREMENTS ONLY: 8080 stays the daily, nothing switches, nothing is built, no config of the served setup changes.
# Started by work/r26/gate-nll/gate-start.sh PART (a user unit) as a snapshot copy; every path is absolute; no cd anywhere.
# Usage: gap-gatenll.sh cal|cand|mt [--dry-run | --mock]; anything else: nothing runs (exit 2). One instance of any part at a
# time (tmp/gatenll.driver.pid: a second one exits 9 before it touches anything).
#   0 BEFORE THE GAP (no GPU; 8080 untouched). It REFUSES (nothing changed) - exit 1 busy (the starter retries), exit 6 hard (an
#     alert), exit 8 HELD by the priority rule - unless: the working window holds for the whole run (the pre-gap estimate + the
#     part's worst case; again right before begin and inside begin as PG_MAY_START); no build unit; the research queue not held
#     by anyone else; the priority rule; the post-Phase-5 chain not running; no other gap, no held test lock, no model server but
#     8080's daily, nothing on 8081; nvidia-smi answers and the card map matches; the files are there; the four engines are the
#     recorded builds (engine-r22p021n 68befe4e03bf, engine-r23afetch 153ce47d3ef0, engine-v0217stock and engine-r26p0217s2 =
#     their SHA256 files and SOURCE lines); port_gap4.sh knows the daily; >= 100 GB free; MemAvailable >= 12 GB; the rules'
#     selftest; the corpus check; the arm configs = their recipes (mkcfg); the rules frozen; cand: cal's decision CALIBRATED under
#     the same frozen rules; mt: cal's stored decision CALIBRATED and its REF and B rows there (its rules.txt may differ: by
#     design, the KL condition came after it); right before the gap: the busy checks again, kwatch runs, no kernel-error marker, a kernel check.
#   1 port_gap4.sh begin; the engines gone and MemAvailable >= 40 GB; a kernel check; the watchdog; the priority rule again
#   2 THE ARMS, in order (cal: REF ST B MT POS NEG; cand: ANCHOR CAND P2; mt: ANCHOR MT), each: an arm starts only if its minimum fits before the
#     deadline; no foreign GPU user; guard.py + gatenll_rules.py run (the engine, every document) under the GPU / kernel / VmSwap /
#     memory watch and its time limit; envwatch --kill (the engine's env and args as it starts, by /proc/PID/exe); the fatal
#     lines; a kernel check; armcheck (every row, 0 reused, the tail-skip line only in NEG)
#   3 kerr_check; the lock sweep, port_gap4.sh end (the daily back), a kernel check; then (CPU, nice 19) gatenll_rules.py decide
#     -> verdict.txt / decision.txt / .json; result.txt, a NOTES.md line, a non-urgent ntfy note. NOTHING SWITCHES.
# TIME with 8080 down (11-20 measured: a full arm 17.6-18.7 min at 89-94 tok/s, NEG 11.3, the anchor 2.8; cand's work 39 min):
# cal ~110 min (deadline 140 for a new arm, worst case 180), cand ~45 (deadline 60, worst 100), mt ~25 (deadline 35, worst 75).
# The weekday window: cal's begin by ~15:00, cand's by ~16:20, mt's by ~16:45 (the window check refuses otherwise; the first
# check wants the pre-gap 10 min too).
# THE KERNEL-ERROR POLICY (Karl 11-09): any new Xid or kernel error stops the gap at once: the lock sweep, port_gap4.sh end (the
# daily back), a critical alert, exit 3; kwatch is NOT cleared; the part is NOT DECIDED (stopped).
# Exit 0 done, 1 busy, 2 a bad argument, 3 a kernel error / kernel check failure, 4 port_gap4.sh end failed, 5 not run: engines
# still running after 8080 stopped, 6 hard refusal (alert), 7 stopped by a signal (alert), 8 the priority rule, 9 another
# instance runs.
# --dry-run: the read-only pre-gap checks (a refusal is printed and the plan goes on), the selftest, the corpus, the configs and
# the frozen rules under work/r26/gate-nll/scratch/, then the plan, printed; no lock, no GPU query, no kernel check, no
# port_gap4, no request to any port. --mock: (work/r26/gate-nll/gap-mock-test.sh only) every tool a stub under
# work/r26/gate-nll/scratch/mock, the engine the rules' mock engine; never kills a real process, never queries the GPU, writes
# no NOTES.md / alert / ntfy.
set -u -o pipefail
exec 8>&- 9>&-     # no inherited lock descriptor reaches a child (this script holds none itself)
WS=/home/USER/ai-speed-testing/strata-compare
case "${1:-}:${2:-}" in cal:|cand:|mt:|cal:--dry-run|cand:--dry-run|mt:--dry-run|cal:--mock|cand:--mock|mt:--mock) ;; *) echo "usage: gap-gatenll.sh cal|cand|mt [--dry-run | --mock] (got '$*'): nothing run"; exit 2;; esac
[ $# -le 2 ] || { echo "usage: gap-gatenll.sh cal|cand|mt [--dry-run | --mock] (got '$*'): nothing run"; exit 2; }
PART=$1; GD=$WS/work/r26/gate-nll
DRY=0; [ "${2:-}" = --dry-run ] && DRY=1
MOCK=0; [ "${2:-}" = --mock ] && MOCK=1
M=$GD/scratch/mock
[ $MOCK = 1 ] && { [ -x $M/lib/kcheck.sh ] || { echo "--mock needs work/r26/gate-nll/gap-mock-test.sh's stubs"; exit 2; }; }
# ---- one instance at a time: before anything touches the output folder; the pid file is not inside it
PIDF=$WS/tmp/gatenll.driver.pid; [ $MOCK = 1 ] && PIDF=$M/driver.pid
alive_driver() { [ -n "$1" ] && kill -0 "$1" 2> /dev/null && tr '\0' ' ' < /proc/$1/cmdline 2> /dev/null | grep -q 'gap-gatenll'; }
if [ $DRY = 0 ]; then
  for try in 1 2; do
    ( set -o noclobber; echo $$ > $PIDF ) 2> /dev/null && break
    op=$(cat $PIDF 2> /dev/null)
    if alive_driver "$op"; then echo "another gap-gatenll.sh (pid $op) is running: not started, nothing touched"; exit 9; fi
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
[ $MOCK = 0 ] && unset WORKWIN_NOW WORKWIN_STATE GNLL_NOW   # (the window's test overrides never reach a real run)
[ $MOCK = 0 ] && for v in $(compgen -e | grep '^MOCK_'); do unset "$v"; done   # (nor the mock engine's switches)
P=$WS/.venv/bin/python; PY="$P -I -B"
GR=$GD/gatenll_rules.py; MKC=$GD/make_corpus.py; SWR=$WS/work/r23/switch-gap/switch_rules.py
AFR=$WS/work/r23/afetch-gap/afetch_rules.py; RU=$WS/work/r23/port0211_rules.py; RUE=$RU; FR=$WS/work/r23/basalt_fix_rules.py
R2B=$WS/work/r25/gate-0216s2b/gate0216s2b_rules.py; CORP=$GD/corpus
KR=$WS/work/r22; LIB=$WS/bringup/lib
O=$WS/results/r26/gate-nll-$PART; CALO=$WS/results/r26/gate-nll-cal; LOGD=$WS/logs/r26/gatenll
[ $DRY = 1 ] && { O=$GD/scratch/gate-dry-$PART; LOGD=$GD/scratch/gate-dry-logs; }
W17=$WS/strata-r26p0217; WST=$WS/strata-v0217stock
EAF=$WS/engine-r23afetch; E2=$WS/engine-r26p0217s2; EST=$WS/engine-v0217stock; EREF=$WS/engine-r22p021n
BRANCH=r26-port0217; NCOMMITS=39; BASE=v0.2.17
C=$WS/configs; S2=$WS/results/r26/port0217/r26-port0217-s2.json
PROF=$WS/bringup/out/logs/prof; SLOGDIR=$WS/bringup/out/logs
LOCKPID=$WS/tmp/port-gap.lockpid; HOLD=/home/USER/ai/deep-research/tmp/bench2.hold
NOTE=$WS/configs/usability/bin/ntfy-note.py
STATE=$WS/work/qwen4-kit/hfwatch/state.json; PRIO_DONE=$WS/tmp/gatenll-priority-done
SRVSH=$LIB/srv.sh; STOPMON=$WS/scripts/stopmon.sh
BUILD_UNITS="build-r26p0217 build-r26p0217t build-v0217stock"
B_SHA=153ce47d3ef0; REF_SHA=68befe4e03bf; P_SHA=""; ST_SHA=""
GPUS="GPU-UUID-RTX5080,GPU-UUID-RTX4060TI"
declare -A CARD=([5080]=GPU-UUID-RTX5080 [4060ti]=GPU-UUID-RTX4060TI)
HOLDTAG="the NLL gate ($PART)"
case $PART in
  cal)  ARMS="REF ST B MT POS NEG"; MAXM=${GNLL_MAX_MIN:-140};;
  cand) ARMS="ANCHOR CAND P2"; MAXM=${GNLL_MAX_MIN:-60};;
  mt)   ARMS="ANCHOR MT"; MAXM=${GNLL_MAX_MIN:-35};;
esac
WORST_OVER=40; PRE_MIN=10   # (the pre-gap estimate: the rules' selftest, the corpus check, the configs ~5 min + slack)
ARM_MIN=24; ARM_LIM=35; ANC_MIN=5; ANC_LIM=10   # an arm starts only if its minimum fits before the deadline; its limit ~1.6x
case $PART in cal) EXP_MIN=110;; cand) EXP_MIN=45;; mt) EXP_MIN=25;; esac
SV_REST=0; RW_S=2   # (no served start in this gate: fitsr = fits)
NVSMI_T=20; GPUCLEAR_N=12; GPUCLEAR_S=5; GW_S=5; KL_S=2; KGRACE_N=10; KGRACE_S=2; KTERM_S=10; MEM_FLOOR_GB=12; FREE_GB=100
ENGNAMES="strata strata-host"; LOCKF=$WS/tmp/gpu-test.lock
KERR=$WS/tmp/r19/KERNEL_ERROR   # kwatch's marker of a kernel error (never taken from the environment, never cleared here)
LP=gnll$(date +%m%d%H%M)
MOCKENV=""; NOSHA=""; MOCKW=""; MOCKEXE=""
if [ $MOCK = 1 ]; then   # every tool, folder and lock file under scratch/mock; the real configs and the corpus are only read
  O=$M/out-$PART; CALO=$M/out-cal; LIB=$M/lib; KR=$M/kr; LOGD=$M/logs; PROF=$M/prof; SLOGDIR=$M/slogs; LOCKPID=$M/lockpid
  HOLD=$M/hold; NOTE=$M/lib/ntfy-note.py; STATE=$M/state.json; PRIO_DONE=$M/gatenll-priority-done; SRVSH=$M/lib/srv.sh
  STOPMON=$M/lib/stopmon.sh; BUILD_UNITS="gnll-mock-no-such-unit"; KERR=$M/kernel_error; LOCKF=$M/gpu-test.lock
  EAF=$M/engines/engine-r23afetch; E2=$M/engines/engine-r26p0217s2; EST=$M/engines/engine-v0217stock; EREF=$M/engines/engine-r22p021n
  ENGNAMES=gnllmock-eng; NOSHA=--no-sha; MOCKW=" --mock"; MOCKEXE=" --mock-exe $M/mock_engine.py"; RW_S=0.3
  ARM_MIN=${MOCK_ARM_MIN:-1}; ARM_LIM=${MOCK_ARM_LIM:-3}; ANC_MIN=1; ANC_LIM=3; PRE_MIN=1; WORST_OVER=${MOCK_WORST_OVER:-5}
  case $PART in cal) MAXM=${MOCK_MAXM:-20};; cand) MAXM=${MOCK_MAXM:-12};; mt) MAXM=${MOCK_MAXM:-8};; esac
  NVSMI_T=1; GPUCLEAR_N=2; GPUCLEAR_S=1; GW_S=0.3; KL_S=0.3; KGRACE_N=3; KGRACE_S=0.2; KTERM_S=1
  export PATH=$M/bin:$PATH        # (nvidia-smi is a stub there)
  export WORKWIN_STATE=$M/ww.json WORKWIN_NOW="${MOCK_NOW:-2026-11-18 09:00}" GNLL_NOW="${MOCK_NOW:-2026-11-18 09:00}"
fi
CF=$O/configs; S=$O/summary.txt; G=$O/gates.txt; EL=$O/englog; FG=$O/foreign; A=$O/arms
WSO=$O/with_server
PREV=""
if [ $DRY = 0 ] && [ $MOCK = 0 ] && [ -n "$(find $EL $A $FG -mindepth 1 -print -quit 2> /dev/null; ls -d $O/t0.txt 2> /dev/null)" ]; then
  # (only what a gap writes counts: a refused attempt leaves configs/ and empty folders, which are rewritten)
  PREV=$O-prev-$(date +%m%d-%H%M%S); mv $O $PREV                                 # the rules judge only this attempt's files
fi
[ $DRY = 1 ] && rm -rf $O $LOGD
[ $MOCK = 1 ] && rm -rf $O
mkdir -p $O $CF $EL $FG $A $WSO $LOGD
[ $DRY = 0 ] && [ $MOCK = 0 ] && mkdir -p $WS/tmp/r26 $WS/logs/r26
say() { echo "=== $(date '+%F %T') $*" | tee -a $S; }
gate() { echo "$1 $2 ${*:3} [gnll $(date '+%m-%d %H:%M')]" >> $G; say "  gate $*"; }
gst() { grep "^$1 " $G 2> /dev/null | tail -1 | cut -d' ' -f2; }   # a gate's last status ("" = not written)
swr() { nice -n 19 $PY $SWR "$@" 8>&- 9>&- < /dev/null; }        # switch_rules.py (CPU only)
gr() { nice -n 19 $PY $GR "$@" 8>&- 9>&- < /dev/null; }          # gatenll_rules.py (CPU only)
afr() { nice -n 19 $PY $AFR "$@" 8>&- 9>&- < /dev/null; }        # afetch_rules.py (its priority rule)
br() { $PY $FR br "$@" 8>&- 9>&- < /dev/null; }                   # basalt_rules.py's subcommands (envcli)
ru() { nice -n 19 $PY $RU "$@" 8>&- 9>&- < /dev/null; }          # port0211_rules.py (CPU subcommands)
mocked() { [ $DRY = 1 ] || [ $MOCK = 1 ]; }
alert() { mocked && { say "(dry run / mock: would alert: $1 - $2)"; return 0; }; notify-send -a "Strata gaps" -u critical "$1" "$2" 2> /dev/null || true; }
note() { mocked && { say "(dry run / mock: would send the ntfy note: $1 - $2)"; return 0; }; $NOTE "$1" "$2" >> $S 2>&1 8>&- 9>&- < /dev/null || say "(the ntfy note did not go out)"; }
notes_line() { mocked && { say "(dry run / mock: would add to NOTES.md: $1)"; return 0; }; printf -- '- %s THE LONG-TEXT NLL GATE part %s (work/r26/gate-nll/gap-gatenll.sh, results/r26/gate-nll-%s/): %s\n' "$(date '+%m-%d %H:%M')" "$PART" "$PART" "$1" >> $WS/NOTES.md; }
KFAIL=0; PRIO=0; GAPOPEN=0; ENDING=0; T0=$(date +%s); DEADLINE=$(( T0 + MAXM * 60 )); WDG=""; KILLED=0; JP=""
PRE=""; T0T=0; CLK=$(getconf CLK_TCK)   # T0T = the gap's open in clock ticks since boot (the processes' start ticks: the same clock)
kc() { $LIB/kcheck.sh "gnll-$1" > /dev/null 8>&- 9>&- < /dev/null || { say "KERNEL CHECK FAILED after $1"; KFAIL=1; gate kfail FAIL "after $1"; return 1; }; }
left() { echo $(( DEADLINE - $(date +%s) )); }
kerr_check() {   # (Karl 11-09) a kernel error recorded by kwatch: no further step (end_gap then stops at once, the daily back)
  [ -e $KERR ] && [ $KFAIL = 0 ] && { KFAIL=1; say "a kernel error is recorded ($(head -c 160 $KERR 2> /dev/null | tr '\n' ' ')): no further step"; gate kfail FAIL "a kernel error is recorded (kwatch not cleared)"; }
  return 0
}
ok_to_go() { kerr_check; [ $KFAIL = 0 ] && [ $PRIO = 0 ] && [ $(left) -gt 0 ]; }
fits() { ok_to_go && [ $(left) -ge $(( $1 * 60 )) ]; }   # a step starts only if its minimum ends before the deadline
fitsr() { fits $(( $1 + SV_REST )); }                    # ... and, before the served start, if its 4 min still fit after it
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
ours() { case "$1" in $EAF/*|$E2/*|$EST/*|$EREF/*) return 0;; esac; return 1; }   # this gap's binaries (B's is also the daily's)
uptk() { awk -v c=$CLK '{printf "%d", $1 * c}' /proc/uptime; }
ptick() { local s; s=$(cat /proc/$1/stat 2> /dev/null) || { echo 0; return 0; }; s=${s##*) }; set -- $s; echo ${20}; }
our_exe_pids() { find /proc/[0-9]*/exe -maxdepth 0 \( -lname "$EAF/*" -o -lname "$E2/*" -o -lname "$EST/*" -o -lname "$EREF/*" \) 2> /dev/null | cut -d/ -f3 | sort -un; }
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
  mkdir $O/kerr.seen.d 2> /dev/null && echo "kstop INFO a kernel-error marker seen during ${1:-a step} [gnll $(date '+%m-%d %H:%M:%S')]" >> $G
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
  [ -n "$(gst priority_override)" ] || { gate priority_override INFO "$(echo "$1" | tail -1 | cut -c1-300)"; say "  THE PRIORITY HOLD IS OVERRIDDEN (tmp/gatenll-priority-done): the gap goes on"; };; esac; }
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
# ---------------------------------------------------------------- one arm: the runner on its config (every document, or the anchor's)
arm_run() {   # arm_run TAG: guard.py + gatenll_rules.py run under the GPU / kernel / VmSwap / memory watch and its limit; envwatch
  # --kill (the engine's env and args as it starts); the fatal lines; a kernel check; armcheck. 1 = not run (or a kernel check failed)
  local tg=$1 cfg=$CF/$1.json jp docs=all lim=$ARM_LIM mn=$ARM_MIN
  [ $tg = ANCHOR ] && { docs=anchor; lim=$ANC_LIM; mn=$ANC_MIN; }
  fits $mn || { say "skipped $tg (under $mn min to the deadline, a kernel check or the priority rule)"; gate skip_$tg INFO "the deadline: $(( $(left) / 60 )) min left, $mn needed"; return 1; }
  prio "the arm $tg" || return 1
  gpu_clear $tg || { say "$tg NOT started (a foreign GPU user, or nvidia-smi not answering)"; return 1; }
  say "arm $tg ($(basename $cfg): $(exe_of $cfg | sed "s|$WS/||"), documents: $docs, limit $lim min)"
  ( $P $LIB/guard.py nll$LP-$tg -- $PY $GR run $cfg $A/$tg --docs $docs 2>&1 | grep -v "^engine:" | tail -3 | sed "s/^/  $tg: /" | tee -a $S ) 8>&- 9>&- < /dev/null &
  jp=$!; JP=$jp
  wstart $tg
  rwstart $jp $lim $tg
  gr envwatch --job $jp --config $cfg --arm $tg --kill$MOCKW --gate env_$tg --gates $G 2>&1 | tail -2 | tee -a $S
  wait $jp; JP=""
  rwstop
  kerr_check   # (a kernel error during the run: kfail is written before this arm's own gates - they are "seen at the stop")
  wstop $tg
  kill_ours
  fatalchk fatal_$tg $A/$tg/stderr.txt 0 $LP-$tg
  kc $tg || return 1
  gr armcheck $A/$tg --config $cfg --arm $tg --docs $docs --gate arm_$tg --gates $G | tee -a $S
  return 0
}
# ---------------------------------------------------------------- refusals, the signal trap, the end
DRYREF=0
refuse() {   # refuse busy|hard WHY - before the gap, nothing changed. busy: exit 1 (the starter retries); hard: an alert, exit 6
  if [ $DRY = 1 ]; then DRYREF=$((DRYREF + 1)); say "DRY RUN: the real run would REFUSE ($1) here: $2"; return 1; fi
  echo "not started ($1): $2 - nothing changed" > $O/result.txt
  say "NOT STARTED ($1): $2 - nothing changed"
  if [ "$1" = hard ]; then
    notes_line "not started: $2 - nothing changed"
    alert "the NLL gate not started" "$(echo "$2" | cut -c1-120); nothing changed"; exit 6
  fi
  exit 1
}
hold() {   # the priority rule before the gap: final (exit 8), an alert, nothing changed
  if [ $DRY = 1 ]; then DRYREF=$((DRYREF + 1)); say "DRY RUN: the real run would be HELD by the priority rule here: $1"; return 1; fi
  echo "HELD by the priority rule (Karl 11-09), before the gap: $1 - nothing changed; the day-one work goes first (override: tmp/gatenll-priority-done with a dated reason line, only on Karl's word)" > $O/result.txt
  say "HELD (priority rule): $1 - nothing changed"
  notes_line "HELD by the priority rule before the gap: $1 - nothing changed; day-one work first"
  alert "the NLL gate held" "open Qwen4 Flash weights were found: the day-one work goes first; the gap did not start"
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
    st="the gap had already closed (port_gap4.sh end had run; the stop came during the CPU checks after it - rerun gatenll_rules.py decide)"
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
  alert "the NLL gate interrupted" "the driver was stopped; $( [ $ENDING = 1 ] && echo 'during the end: check 8080 before anything else' || { [ $GAPOPEN = 1 ] && echo 'the gap may still be open' || { grep -q '^gapend ' $G 2> /dev/null && echo 'the gap had already closed' || echo 'the gap was not open'; }; }); $l80"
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
after_gap() {   # CPU only, nice 19, after the end: the decision
  [ $MOCK = 1 ] && [ -n "${MOCK_AFTER_SLEEP:-}" ] && { say "(mock) after_gap sleeps $MOCK_AFTER_SLEEP s"; sleep $MOCK_AFTER_SLEEP; }
  gr decide $O --part $PART $([ $PART != cal ] && echo "--cal $CALO") --quiet > $O/decide.out 2>&1 || say "gatenll_rules.py decide failed - rerun it by hand ($PY $GR decide $O --part $PART): $(tail -1 $O/decide.out)"
  [ -f $O/decision.txt ] && tee -a $S < $O/decision.txt > /dev/null
  return 0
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
      alert "the NLL gate stopped: kernel error" "a kernel error during the NLL gate; it stopped at once; $(d8080); kwatch not cleared"
    else   # (ENDING stays 1: end has run and failed; no second end, no cleanup)
      alert "the NLL gate: kernel error, 8080 not back" "a kernel error during the NLL gate and port_gap4 end failed: 8080 and the research queue need a look"
    fi
    after_gap
    finish "KERNEL ERROR during the gap - stopped at once, $([ $GAPOPEN = 0 ] && d8080 || echo '8080 NOT back (port_gap4.sh end failed)'); kwatch not cleared; partial results in decision.txt: $(cat $O/result-line.txt 2> /dev/null)" 3
  fi
  lock_sweep
  say "port_gap4.sh end: the daily back on 8080 - nothing switched"
  ENDING=1
  if ! $KR/port_gap4.sh end 8>&- 9>&- < /dev/null 2>&1 | tee -a $S; then
    say "port_gap4.sh end FAILED: 8080 and the research queue need a look"
    alert "the NLL gate: 8080 not back" "port_gap4 end failed after the NLL gate; 8080 and the research queue need a look"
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
say "THE LONG-TEXT NLL GATE, part $PART (work/r26/gate-nll/gap-gatenll.sh, Karl 11-20): arms $ARMS - the frozen corpus (24 documents, 98,354 tokens) through the verify windows on the RTX 5080 alone, every expert on the CPU pool; measurements only, nothing switches$([ $DRY = 1 ] && echo ' [DRY RUN]')$([ $MOCK = 1 ] && echo ' [MOCK RUN: every tool a stub under scratch/mock]')"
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
# -- the files, the four engines (a missing engine is a refusal, never a crash)
if [ $MOCK = 0 ]; then
  for f in $GR $MKC $R2B $SWR $AFR $RU $FR $KR/port_gap4.sh $LIB/guard.py $LIB/kcheck.sh $SRVSH $STOPMON $NOTE $C/P028x.json \
           $C/r21n1.json $S2 $CORP/ids.json $CORP/SHA256SUMS $CORP/manifest.json $WS/work/r24/schedule/workwin.py; do
    [ -f $f ] || refuse hard "missing: $f"
  done
  [ -x $EREF/strata ] && [ "$(sha12 $EREF/strata)" = $REF_SHA ] || refuse hard "engine-r22p021n is not P021n's binary ($REF_SHA, the reference)"
  [ -x $EAF/strata ] && [ "$(sha12 $EAF/strata)" = $B_SHA ] || refuse hard "engine-r23afetch is not the daily's binary ($B_SHA)"
  if [ -x $E2/strata ]; then P_SHA=$(sha12 $E2/strata); fi
  [ -n "$P_SHA" ] && [ "$(cut -c1-12 $E2/SHA256 2> /dev/null)" = "$P_SHA" ] && grep -q "^$BASE + $NCOMMITS commits (branch $BRANCH " $E2/SOURCE 2> /dev/null \
    || refuse hard "engine-r26p0217s2 is missing or not the recorded build ($P_SHA: its SHA256 file, SOURCE '$BASE + $NCOMMITS commits (branch $BRANCH ...')"
  if [ -x $EST/strata ]; then ST_SHA=$(sha12 $EST/strata); fi
  [ -n "$ST_SHA" ] && [ "$(cut -c1-12 $EST/SHA256 2> /dev/null)" = "$ST_SHA" ] && grep -q "^stock $BASE (" $EST/SOURCE 2> /dev/null \
    || refuse hard "engine-v0217stock is missing or not the recorded stock v0.2.17 build ($ST_SHA: its SHA256 file, SOURCE 'stock $BASE (...')"
  grep -qE "^SERVED_KNOWN=\"[^\"]*$B_SHA" $KR/port_gap4.sh || refuse hard "work/r22/port_gap4.sh does not know the daily's engine $B_SHA"
  free=$(df --output=avail -B1G $WS/results | tail -1 | tr -d ' ')
  [ "${free:-0}" -ge $FREE_GB ] || refuse hard "only ${free} GB free on results/ (the floor is $FREE_GB GB)"
  [ "$(memav)" -ge $MEM_FLOOR_GB ] || refuse busy "MemAvailable $(memav) GB is under the $MEM_FLOOR_GB GB floor"
  gate engines PASS "REF $REF_SHA, B $B_SHA, P2 $P_SHA, ST $ST_SHA (their SHA256 files and SOURCE lines)"
  say "  files and the four engines checked (REF $REF_SHA, B $B_SHA, P2 $P_SHA, stock $ST_SHA)"
else
  [ "${MOCK_P_MISSING:-0}" = 1 ] && refuse hard "engine-r26p0217s2/strata is missing (mock)"
  P_SHA=abcdefabcdef; ST_SHA=fedcbafedcba; gate engines PASS "(mock) the four engines"
fi
# -- the part before: cand needs cal's CALIBRATED decision
if [ $PART = cand ]; then
  CV=$(nice -n 19 $P -I -B -c "import json, sys; print(json.load(open(sys.argv[1]))['verdict'])" $CALO/decision.json 2> /dev/null)
  [ "$CV" = CALIBRATED ] || refuse hard "the calibration part has not said CALIBRATED ($CALO/decision.json: ${CV:-missing}): cand does not run before it"
fi
if [ $PART = mt ]; then   # (the part that completes the 11-20 calibration with its second calibration point, Karl 11-21)
  CV=$(nice -n 19 $P -I -B -c "import json, sys; print(json.load(open(sys.argv[1]))['verdict'])" $CALO/decision.json 2> /dev/null)
  [ "$CV" = CALIBRATED ] || refuse hard "the calibration part has not said CALIBRATED ($CALO/decision.json: ${CV:-missing}): mt does not run before it"
  for a_ in REF B; do [ -s $CALO/arms/$a_/score.tsv ] && [ -s $CALO/arms/$a_/index.json ] || refuse hard "the calibration's $a_ rows are missing ($CALO/arms/$a_): mt has nothing to anchor to"; done
  say "  mt: cal's stored decision CALIBRATED (rules.txt $(sha12 $CALO/rules.txt 2> /dev/null)); its REF and B rows there; these rules may differ from cal's (Karl 11-21: the KL condition and MT) - gatenll_rules.py redecide judges the stored arms under them"
fi
# -- the rules' selftest, the corpus, the configs, the frozen rules
ST_=$O/selftest-rules; [ $DRY = 1 ] && ST_=$GD/scratch/selftest-dry
if [ $MOCK = 0 ] || [ "${MOCK_SELFTEST:-0}" = 1 ]; then
  gr selftest $ST_ > $O/selftest-rules.out 2>&1 || refuse hard "gatenll_rules.py selftest failed ($(tail -1 $O/selftest-rules.out | cut -c1-160))"
  say "  $(tail -1 $O/selftest-rules.out)"; rm -rf $ST_
fi
gr corpus --gate corpus --gates $G | sed 's/^/  /' | tee -a $S
[ "$(gst corpus)" = PASS ] || refuse hard "the frozen corpus does not check out: $(grep '^corpus ' $G | tail -1 | cut -d' ' -f3- | cut -c1-200)"
MC=$(gr mkcfg $CF --log-dir $LOGD $NOSHA$MOCKEXE --gate cfg --gates $G 2>&1 | tail -1); say "  $(echo "$MC" | cut -c1-300)"
[ "$(gst cfg)" = PASS ] || refuse hard "the gate's configs do not check out: $(echo "$MC" | cut -c1-200)"
gr rules $O/rules.txt | sed 's/^/  /' | tee -a $S
if [ $PART = cand ] && [ "$(sha12 $O/rules.txt)" != "$(sha12 $CALO/rules.txt 2> /dev/null)" ]; then
  refuse hard "the frozen rules differ from the calibration's ($(sha12 $O/rules.txt) vs $(sha12 $CALO/rules.txt 2> /dev/null)): a file changed since cal ran - re-run cal"
fi
say "  estimate: ~$EXP_MIN min with 8080 down; deadline $MAXM min for a new arm after the gap opens; 8080 down $((MAXM + WORST_OVER)) min at most; the pre-gap checks ~5 min before it (8080 serving)"
if [ $DRY = 1 ]; then
  say "DRY RUN: would check that no other gap / test lock / model server but the daily ($B_SHA) / 8081 listener is there, that the kernel-log watcher runs, a kernel check, and the window for $((MAXM + WORST_OVER)) min"
  say "DRY RUN: the gap would now run:"
  say "  GAP_MAX_MIN=$((MAXM + WORST_OVER)) PG_MAY_START='gatenll_rules.py window $((MAXM + WORST_OVER))' $KR/port_gap4.sh begin \"$HOLDTAG: ...\"; the watchdog (open at deadline + $((WORST_OVER + 5)) min: one critical alert); the priority rule; deadline $MAXM min after it opens"
  for a_ in $ARMS; do
    d_=all; l_=$ARM_LIM; [ $a_ = ANCHOR ] && { d_=anchor; l_=$ANC_LIM; }
    say "  arm $a_: $P $LIB/guard.py nll$LP-$a_ -- $PY $GR run $CF/$a_.json $A/$a_ --docs $d_ (limit $l_ min; + gr envwatch --kill; fatalchk; kcheck; gr armcheck)"
  done
  say "  the lock sweep; $KR/port_gap4.sh end; kcheck; then (CPU) gatenll_rules.py decide $O --part $PART$([ $PART != cal ] && echo " --cal $CALO"); result.txt, NOTES.md, ntfy"
  say "DRY RUN done: $DRYREF refusal(s) would stop the real run now"
  exit 0
fi
# -- right before the gap: the busy checks again, the kernel, the window
preflight
if [ $MOCK = 0 ]; then
  [ -f $WS/tmp/r19/kwatch.pid ] && kill -0 "$(cat $WS/tmp/r19/kwatch.pid)" 2> /dev/null || refuse hard "the kernel-log watcher is not running"
  [ -e $KERR ] && refuse hard "a kernel-error marker is present (tmp/r19/KERNEL_ERROR): Karl clears kwatch"
  $LIB/kcheck.sh gnll-pre > /dev/null 8>&- 9>&- < /dev/null || refuse hard "a kernel check fails before the gap"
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
  $KR/port_gap4.sh begin "$HOLDTAG: the long-text NLL gate, arms $ARMS (measurements only, nothing switches)" 8>&- 9>&- < /dev/null 2>&1 | tee -a $S; BRC=${PIPESTATUS[0]}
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
      && notify-send -a "Strata gaps" -u critical "the NLL gate overrun" "the NLL gate is still open $((WORST_OVER + 5)) min past its deadline (past its worst case): 8080 may be down" ) &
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

# ---- 2 the arms, in order
say "2 THE ARMS ($ARMS): the frozen corpus through the verify windows, one fresh engine each"
for a_ in $ARMS; do
  [ $KFAIL = 0 ] && prio "the arm $a_" || break
  arm_run $a_ || true
done
# ---- 6 the lock sweep, the daily back, the decision
DOWN_WORK=$(( ($(date +%s) - T0) / 60 ))
say "the gap's work took $DOWN_WORK min (deadline $MAXM)"
kerr_check   # (a kernel error after the last step: kfail, and end_gap takes the kernel-error path - exit 3)
end_gap
DOWN=$(( ($(date +%s) - T0) / 60 ))
KA=ok; KWHY=""
[ -e $KERR ] && { KA=FAILED; KWHY="kwatch's marker appeared during port_gap4.sh end: $(head -c 120 $KERR | tr '\n' ' ')"; }
$LIB/kcheck.sh gnll-after > /dev/null 8>&- 9>&- < /dev/null || { KA=FAILED; KWHY="${KWHY:+$KWHY; }the kernel check after the daily came back failed (see kwatch.log)"; }
[ $KA = ok ] && gate kcheck_after PASS "the kernel check after the daily came back" || gate kcheck_after FAIL "$KWHY"
say "8080 was down for about $DOWN min; kernel check after the gap: $KA"
[ $KA = ok ] || alert "the NLL gate: kernel error after the steps" "$KWHY; $(d8080); kwatch not cleared"
after_gap
RL=$(cat $O/result-line.txt 2> /dev/null || echo "decision missing - rerun gatenll_rules.py decide")
if [ $KA != ok ]; then
  finish "KERNEL ERROR after the gap's steps ($KWHY) - $(d8080) ($DOWN min after the open), kwatch not cleared, nothing switched; the results: $RL" 3
fi
if [ $PRIO = 1 ]; then
  alert "the NLL gate stopped" "open Qwen4 Flash weights were found during the gap: it ended early, the daily is back; the day-one work goes first"
  finish "STOPPED by the priority rule (Karl 11-09: day-one work first; $PRIOWHY); the daily back after $DOWN min, nothing switched; what ran: $RL" 8
fi
NT=$(printf '%s | %s' "$(sed -n 1p $O/verdict.txt 2> /dev/null)" "$(sed -n 2p $O/verdict.txt 2> /dev/null | cut -c1-60)")
note "the NLL gate done" "$(echo "$NT" | cut -c1-160) (8080 back after $DOWN min; nothing switched)"   # (ntfy cuts at 160)
finish "DONE (measurements only, nothing switched; 8080 down $DOWN min; kernel check after: $KA): $RL" 0

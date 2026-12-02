#!/bin/bash
# build-stock0217.sh SHAPE - r26 (written 2026-11-23 at the desk by work/r26/gate-0217sh/scratch/make_gate0217sh.py from the
# reviewed results/r25/port/build-v0216stock-q4mid.sh (r25's stock q4_mid build for the q2n check, run 11-20), every change
# counted there: v0.2.17 for v0.2.17, the worktree strata-v0217stock, the shape an argument (q4_mid, q4_big or q4_deep), the
# records in results/r26/gate-0217sh-prep/): ONE stock-v0.2.17 TEST build at a synthetic q4 shape, for THE q2n CONFIRMATION of
# gate 2C-shapes on v0.2.17 (work/r26/gate-0217sh/gap-shape0217.sh; Karl 11-20: "confirm it on stock v0.2.16 (and on v0.2.17
# once rebased)"; the rule: a port q2n FAIL is upstream's only if stock fails it identically in the same gap).
# The same geometry and options as the port's build of that shape (work/r26/gate-0217sh/build-shapes0217.sh `geo SHAPE`): cmake -S
# engine, Release, CUDA 13.3 nvcc, "-DCMAKE_CUDA_ARCHITECTURES=89;120", -DSTRATA_GGML_DIR = the pinned llama.cpp ggml 3cf03257f,
# -DSTRATA_OWN_CPU_QUANT=OFF, tests ON, -DSTRATA_GEOMETRY=SHAPE (stock's own engine/include/strata/core/geometries/SHAPE.hpp,
# byte-identical to the port's); TESTS ONLY: the one target prefill_fused_iq_test (no strata, no other test - never
# qsa_rows_bench), ninja -k 0, BUILD_JOBS 2, nice 19, the port build's inline memory guard. Tree: the detached stock worktree
# strata-v0217stock at v0.2.17 (its tracked files are never changed), its own build dir build-SHAPE. Logs and records:
# results/r26/gate-0217sh-prep/.
# ONE BUILD AT A TIME: before it configures it waits (60 s polls, up to 12 h) while any ninja outside this worktree runs or
# another build-* user unit is active (OWN_UNIT, default sh0217-s-SHAPE, is this one).
# Run it ONLY under work/r23/nogap-run.sh as a user unit, AFTER the port's build of the same shape (the entry check below reads
# it). No cd, no /tmp. Nothing is run here (the test program runs only in the gap), nothing served, installed or started; the
# port, its worktree and every engine are not touched.
# Records: stock-SHAPE.txt (first line "stock SHAPE: build rc N (...)", then the error lines), stock-SHAPE.sha256 (the test
# program), q2n-entry-SHAPE.txt (the registered ctest entry of prefill_fused_iq_test_q2n in this tree and in the port's
# strata-r26p0217/build-SHAPE, paths aside: they must match). Exit: the build's rc, 1 a refusal, 2 usage.
set -euo pipefail
exec 8>&- 9>&-
WS=/home/USER/ai-speed-testing/strata-compare
NVCC=/usr/local/cuda-13.3/bin/nvcc; LL=$(readlink -f $WS/strata/third_party/llama.cpp)
GEO=${1:-}; case $GEO in q4_mid|q4_big|q4_deep) ;; *) echo "usage: build-stock0217.sh q4_mid|q4_big|q4_deep"; exit 2;; esac
REPO=$WS/strata; W=$WS/strata-v0217stock; TAG=v0.2.17; BD=build-$GEO
PORTB=$WS/strata-r26p0217/build-$GEO
PR=$WS/results/r26/gate-0217sh-prep; mkdir -p $PR
OWN_UNIT=${OWN_UNIT:-sh0217-s-$GEO}
J=${BUILD_JOBS:-2}
V=$(git -C $REPO rev-parse "$TAG^{commit}")
say() { echo "$(date '+%F %T') build-stock0217 $GEO: $*"; }
[ "$(git -C $W rev-parse HEAD)" = "$V" ] || { say "$W is not at $TAG ($V)"; exit 1; }
[ -z "$(git -C $W status --porcelain --untracked-files=no)" ] || { say "$W is dirty"; exit 1; }
PIN=$(cut -d' ' -f1 $W/engine/third_party/ggml/VERSION.txt)
[ "$(git -C $LL rev-parse HEAD)" = "$PIN" ] || { say "llama.cpp checkout is not the pinned ggml $PIN"; exit 1; }
cmp -s $W/engine/include/strata/core/geometries/$GEO.hpp $WS/strata-r26p0217/engine/include/strata/core/geometries/$GEO.hpp \
  || { say "stock's $GEO.hpp differs from the port's: not the same synthetic shape"; exit 1; }
other_build() {
  local p d u
  for p in $(pgrep -x ninja); do d=$(readlink /proc/$p/cwd 2> /dev/null); case $d in $W|$W/*) ;; *) echo "ninja pid $p in $d"; return 0;; esac; done
  for u in $(systemctl --user list-units --plain --no-legend --state=active 'build-*' 2> /dev/null | awk '{print $1}'); do
    [ "$u" = "$OWN_UNIT.service" ] || { echo "user unit $u"; return 0; }
  done
  return 1
}
t0=$(date +%s); n=0
while why=$(other_build); do
  [ $(( $(date +%s) - t0 )) -ge ${Q4_WAIT_MAX_S:-43200} ] && { say "another build stayed active for 12 h ($why): not started"; exit 1; }
  [ $((n % 10)) = 0 ] && say "waiting: another build is running ($why) - one build at a time (the 12 GB floor)"
  n=$((n + 1)); sleep 60
done
LG=$PR/stock-$GEO-memguard.log
desc() { local c; for c in $(pgrep -P $1); do echo $c; desc $c; done; }
guard() {   # build-r25p0216.sh's memory guard (MB): < 23 GB pauses ninja, > 23.5 GB resumes; < 22 GB freezes its compilers,
  # thawed > 22.75 GB; < 21 GB stops the build. Re-applied every second (nogap-run.sh's SIGCONT cannot undo it).
  set +e; local low=999999 st=run n a p k
  trap 'for p in $(pgrep -x ninja); do case $(readlink /proc/$p/cwd 2> /dev/null) in $W|$W/*) kill -CONT $p $(desc $p) 2> /dev/null;; esac; done; echo "$(date "+%F %T") stock $GEO end: lowest MemAvailable $low MB" >> $LG; exit 0' TERM
  echo "$(date '+%F %T') stock $GEO start, $J jobs (pause < 23 GB / resume > 23.5 GB, freeze < 22 GB / thaw > 22.75 GB, stop the build < 21 GB)" >> $LG
  while :; do
    n=""; for p in $(pgrep -x ninja); do case $(readlink /proc/$p/cwd 2> /dev/null) in $W|$W/*) n="$n $p";; esac; done
    a=$(awk '/^MemAvailable/ {print int($2 / 1024)}' /proc/meminfo)
    if [ -n "$n" ]; then
      [ $a -lt $low ] && low=$a
      k=""; for p in $n; do k="$k $(desc $p | tr '\n' ' ')"; done
      if [ $a -lt 21504 ]; then
        for p in $n $k; do kill -CONT $p 2> /dev/null; kill -TERM $p 2> /dev/null; done
        echo "$(date '+%F %T') MemAvailable $a MB < 21 GB: build STOPPED (ninja$n)" >> $LG; st=run
      elif [ $a -lt 22528 ] || { [ $st = frozen ] && [ $a -le 23296 ]; }; then
        for p in $n $k; do kill -STOP $p 2> /dev/null; done
        [ $st = frozen ] || echo "$(date '+%F %T') MemAvailable $a MB: ninja$n and its compilers frozen" >> $LG; st=frozen
      elif [ $a -lt 23552 ] || { [ $st != run ] && [ $a -le 24064 ]; }; then
        for p in $n; do kill -STOP $p 2> /dev/null; done; for p in $k; do kill -CONT $p 2> /dev/null; done
        [ $st = paused ] || echo "$(date '+%F %T') MemAvailable $a MB: ninja$n paused (its compilers run)" >> $LG; st=paused
      elif [ $st != run ]; then
        for p in $n $k; do kill -CONT $p 2> /dev/null; done; echo "$(date '+%F %T') MemAvailable $a MB: resumed" >> $LG; st=run
      fi
    fi
    sleep 1
  done
}
guard 8>&- 9>&- & GP=$!
trap 'kill -TERM $GP 2> /dev/null' EXIT
SRC="stock $TAG ($V, detached worktree strata-v0217stock), none of our commits, tree $(git -C $W rev-parse 'HEAD^{tree}'); geometry $GEO (stock's own header); nvcc: $($NVCC --version | tail -1); jobs $J; tests ON, target prefill_fused_iq_test only; STRATA_OWN_CPU_QUANT=OFF, ggml from STRATA_GGML_DIR (pinned $PIN)"
say "build start ($SRC)"
rc=0
rm -rf $W/$BD
nice -n 19 cmake -G Ninja -S $W/engine -B $W/$BD -DCMAKE_BUILD_TYPE=Release -DSTRATA_ENABLE_CUDA=ON -DSTRATA_BUILD_TESTS=ON \
  "-DCMAKE_CUDA_ARCHITECTURES=89;120" -DCMAKE_CUDA_COMPILER=$NVCC -DSTRATA_GGML_DIR="$LL" -DSTRATA_OWN_CPU_QUANT=OFF -DSTRATA_GEOMETRY=$GEO \
  > $PR/stock-$BD-configure.log 2>&1 < /dev/null || rc=$?
if [ $rc = 0 ]; then
  grep -q 'windows hold up to 8 rows' $PR/stock-$BD-configure.log || { say "the configure log does not say 8-row windows"; rc=1; }
  grep -q "compiled geometry $GEO (" $PR/stock-$BD-configure.log || { say "configure did not select $GEO"; rc=1; }
  grep -q '^STRATA_OWN_CPU_QUANT:BOOL=OFF$' $W/$BD/CMakeCache.txt || { say "CMakeCache.txt is not STRATA_OWN_CPU_QUANT:BOOL=OFF"; rc=1; }
fi
[ -d $PORTB ] || { say "the port's $PORTB is missing: build it first (geo $GEO), the entry check reads it"; rc=1; }
[ $rc = 0 ] && { nice -n 19 cmake --build $W/$BD --target prefill_fused_iq_test -j $J -- -k 0 > $PR/stock-$BD.log 2>&1 < /dev/null || rc=$?; }
{ echo "stock $GEO: build rc $rc ($SRC)"; grep -nE 'error|FAILED:' $PR/stock-$BD.log 2> /dev/null | grep -vE '^[0-9]+:\s*$' | head -200 || true; } > $PR/stock-$GEO.txt
if [ $rc = 0 ]; then
  sha256sum $W/$BD/prefill_fused_iq_test > $PR/stock-$GEO.sha256
  # the registered entry of prefill_fused_iq_test_q2n here and in the port's tree of this shape (paths aside, they must match)
  ent() { { grep -A1 -F 'add_test([=[prefill_fused_iq_test_q2n]=]' $1/CTestTestfile.cmake 2> /dev/null || true; } | sed -e "s#$1#<B>#g" -e 's#_BACKTRACE_TRIPLES.*##'; }
  { echo "stock ($W/$BD):"; ent $W/$BD; echo "port ($PORTB):"; ent $PORTB; } > $PR/q2n-entry-$GEO.txt
  if [ "$(ent $W/$BD)" = "$(ent $PORTB)" ] && [ -n "$(ent $W/$BD)" ]; then echo "SAME entry (args and environment)" >> $PR/q2n-entry-$GEO.txt
  else echo "DIFFERENT entries (or one missing)" >> $PR/q2n-entry-$GEO.txt; fi
fi
say "stock $GEO: rc $rc -> $PR/stock-$GEO.txt; $(tail -1 $PR/q2n-entry-$GEO.txt 2> /dev/null)"
exit $rc

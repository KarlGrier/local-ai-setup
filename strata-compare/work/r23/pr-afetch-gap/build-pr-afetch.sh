#!/bin/bash
# build-pr-afetch.sh MODE - the upstream PR branch adapt-fetch-beside-helper (worktree strata-pr-afetch = current upstream
# main + our STRATA_ADAPT_FETCH-beside-helper patch + its docs row; Karl 11-11: "prepare (don't post) a PR to upstream").
# Flags as work/r23/build-port0213.sh: Release, CUDA 13.3, "-DCMAKE_CUDA_ARCHITECTURES=89;120", upstream main vendors its ggml
# (third_party/strata-ggml), so no -DSTRATA_GGML_DIR; BUILD_JOBS 2 beside a serving 8080 with the inline memory guard (log
# logs/r23/build-pr-afetch-memguard.log). Run it ONLY under work/r23/nogap-run.sh (nice 19, frozen while a gap is open).
# Nothing served, installed or switched; no other tree is touched.
#   engine   strata, tests OFF, into strata-pr-afetch/build -> engine-pr-afetch/{strata,SOURCE,SHA256}
#   tests    upstream's own test suite, tests ON, into strata-pr-afetch/build-tests: every target (ninja -k 0: every error)
set -euo pipefail
WS=/home/USER/ai-speed-testing/strata-compare
NVCC=/usr/local/cuda-13.3/bin/nvcc
MODE=${1:-engine}
W=$WS/strata-pr-afetch; BR=adapt-fetch-beside-helper; NC=${PR_COMMITS:-2}
case $MODE in engine|tests) ;; *) sed -n 2,9p "$0"; exit 2;; esac
[ "$(git -C $W rev-parse --abbrev-ref HEAD)" = $BR ] || { echo "$W is not on $BR"; exit 1; }
[ -z "$(git -C $W status --porcelain --untracked-files=no)" ] || { echo "$W is dirty"; exit 1; }
BASE=$(git -C $W merge-base HEAD origin/main)
[ "$(git -C $W rev-list --count $BASE..HEAD)" = "$NC" ] || { echo "not $NC commits on upstream main ($BASE)"; exit 1; }
J=${BUILD_JOBS:-2}
LG=$WS/logs/r23/build-pr-afetch-memguard.log; mkdir -p $WS/logs/r23
desc() { local c; for c in $(pgrep -P $1); do echo $c; desc $c; done; }
guard() {   # the memory guard beside a serving 8080 (MB), as build-port0213.sh: < 23 GB pauses ninja (no new jobs; its compilers
  # finish), > 23.5 GB resumes it; < 22 GB also freezes the running compilers, thawed > 22.75 GB; < 21 GB stops the build (one GB
  # above the research queue's 20 GB relief restart of 8080). Re-applied every second, so nogap-run.sh's SIGCONT after a gap
  # cannot undo a pause or a freeze.
  set +e; local low=999999 st=run n a p k
  trap 'for p in $(pgrep -x ninja); do case $(readlink /proc/$p/cwd 2> /dev/null) in $W|$W/*) kill -CONT $p $(desc $p) 2> /dev/null;; esac; done; echo "$(date "+%F %T") $MODE end: lowest MemAvailable $low MB" >> $LG; exit 0' TERM
  echo "$(date '+%F %T') $MODE start, $J jobs (pause < 23 GB / resume > 23.5 GB, freeze < 22 GB / thaw > 22.75 GB, stop the build < 21 GB)" >> $LG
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
build() {   # build DIR TESTS(ON|OFF) TARGET...   (RESUME=1: an existing, configured DIR is continued)
  local d=$1 t=$2; shift 2
  if [ "${RESUME:-0}" = 1 ] && [ -f $W/$d/build.ninja ] && grep -q "STRATA_BUILD_TESTS:BOOL=$t" $W/$d/CMakeCache.txt 2> /dev/null; then
    echo "$(date '+%F %T') resume $W/$d" >> $W/$d.log
  else
    rm -rf $W/$d
    nice -n 5 cmake -G Ninja -S $W -B $W/$d -DCMAKE_BUILD_TYPE=Release -DSTRATA_ENABLE_CUDA=ON -DSTRATA_BUILD_TESTS=$t \
      "-DCMAKE_CUDA_ARCHITECTURES=89;120" -DCMAKE_CUDA_COMPILER=$NVCC > $W/$d-configure.log 2>&1
    : > $W/$d.log
  fi
  grep -q 'windows hold up to 8 rows' $W/$d-configure.log || { echo "$W/$d-configure.log does not say 8-row windows"; exit 1; }
  if grep -q 'STRATA_GGML_DIR:PATH=.\+' $W/$d/CMakeCache.txt 2> /dev/null; then echo "$W/$d uses an outside ggml checkout"; exit 1; fi
  nice -n 5 cmake --build $W/$d ${1:+--target "$@"} -j $J -- ${KEEPGOING:-} >> $W/$d.log 2>&1
}
NV=$($NVCC --version | tail -1)
SRC="upstream main $BASE + $NC commits (branch $BR $(git -C $W rev-parse HEAD)), tree $(git -C $W rev-parse 'HEAD^{tree}'); nvcc: $NV; jobs $J"
case $MODE in
  engine)
    build build OFF strata
    E=$WS/engine-pr-afetch; mkdir -p $E && cp $W/build/strata $E/strata
    echo "$SRC; geometry flash_next (default)" > $E/SOURCE; sha256sum $E/strata > $E/SHA256; cat $E/SOURCE $E/SHA256;;
  tests)   # every target of the tests-ON tree (the engine, the tools and every registered test program), -k 0
    set +e; KEEPGOING="-k 0" build build-tests ON; rc=$?; set -e
    n=$(grep -c '^add_test' $W/build-tests/CTestTestfile.cmake 2> /dev/null || true)
    echo "tests: build rc $rc in $W/build-tests at $(git -C $W rev-parse HEAD), $n registered ctest entries; nvcc: $NV"; exit $rc;;
esac

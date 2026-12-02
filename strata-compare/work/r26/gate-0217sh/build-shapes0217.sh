#!/bin/bash
# build-shapes0217.sh MODE NAME [HEADER] - r26 (written 2026-11-23 at the desk by work/r26/gate-0217sh/scratch/make_gate0217sh.py
# from the reviewed work/r25/gate-0216s2s/build-shapes0216.sh, every change counted there): THE PORT'S SHAPE BUILDS of gate
# 2C-shapes on v0.2.17 (the Qwen4 shape checks), r25's modes retargeted to r26-port0217 (strata-r26p0217, 39 commits on v0.2.17,
# engine-r26p0217s2's HEAD): cmake -S engine with the port's own build flags (Release, CUDA 13.3 nvcc,
# "-DCMAKE_CUDA_ARCHITECTURES=89;120", -DSTRATA_GGML_DIR = the pinned llama.cpp ggml 3cf03257f, -DSTRATA_OWN_CPU_QUANT=OFF), tests
# ON, ninja -k 0, BUILD_JOBS 2, nice 19, the port build's inline memory guard. (The stock v0.2.17 builds of the q2n confirmation
# are build-stock0217.sh's.) qsa_rows_bench is never a target here (Karl 11-18: no run without a bounds fix): a GEO list or a
# target list naming it is refused. Run it ONLY under work/r23/nogap-run.sh, as its own user unit (RUN-ORDER.txt lists them, one
# at a time; never a unit named build-*: the wait below would wait for itself). No cd, no /tmp. Nothing served, installed or
# started: no engine is run here.
#   geo NAME        -DSTRATA_GEOMETRY=NAME (q4_mid, q4_big, q4_deep; flash_next = the default shape, no flag), into
#                   strata-r26p0217/build-NAME: strata + GEO_TESTS; record geo-NAME.txt; a clean q4 build is copied to
#                   engine-r26p0217-NAME/ (for the shape gate only, never served)
#   geofile NAME HEADER   (NAME like q4_mid-4l) -DSTRATA_GEOMETRY_FILE=HEADER, into build-NAME: strata + patch_guard_test; record
#                   geofile-NAME.txt; a clean build -> engine-r26p0217-NAME/
# ONE BUILD AT A TIME (r25's): before it configures, it waits (60 s polls, up to 12 h) while any ninja runs on the PC or a build-*
# user unit is active (the 12 GB MemAvailable floor); the wait is logged. Exit: the build's rc (0 = clean), 2 usage, 1 a refusal.
set -euo pipefail
exec 8>&- 9>&-                      # no inherited lock descriptor reaches a child (this script holds none)
WS=/home/USER/ai-speed-testing/strata-compare
NVCC=/usr/local/cuda-13.3/bin/nvcc; LL=$(readlink -f $WS/strata/third_party/llama.cpp)
W=$WS/strata-r26p0217; BR=r26-port0217; NC=39; E2=$WS/engine-r26p0217s2
PR=${SHAPE_PREP_DIR:-$WS/results/r26/gate-0217sh-prep}; mkdir -p $PR
MODE=${1:-}; GEO=${2:-}; HDR=${3:-}
GEO_TESTS="gguf_geometry_test patch_guard_test prefill_fused_iq_test prefill_fused_moe_test native_dense_parity native_expert_parity
  native_grouped_parity gdn_parity gr_parity gr_multi_parity qsa_parity qsa_prompt_attn_parity router_top10_parity shared_expert_parity
  verify_parity spec_verify_parity"
case " $(echo $GEO_TESTS) " in *" qsa_rows_bench "*) echo "qsa_rows_bench is never built here (Karl 11-18: no run without a bounds fix)"; exit 2;; esac
case $MODE in
  geo) case $GEO in flash_next|q4_mid|q4_big|q4_deep) ;; *) echo "geo needs flash_next, q4_mid, q4_big or q4_deep"; exit 2;; esac;;
  geofile)   # NAME = <shape>-<layers>l; HEADER = an existing geometry header (a file outside the tree)
    [[ $GEO =~ ^q4_(mid|big|deep)-[0-9]+l$ ]] || { echo "geofile needs NAME like q4_mid-4l (got '$GEO')"; exit 2; }
    [ -f "$HDR" ] || { echo "geofile needs an existing HEADER (got '$HDR')"; exit 2; }
    HDR=$(realpath "$HDR")
    case $HDR in $W/*) echo "geofile: the header must not be inside $W"; exit 2;; esac
    grep -q 'inline constexpr ModelGeometry kCompiledGeometry' "$HDR" && grep -q 'kGeometryName' "$HDR" \
      || { echo "geofile: $HDR is not a geometry header (no kCompiledGeometry / kGeometryName)"; exit 2; }
    HLABEL=$(basename "$HDR" .hpp);;
  *) sed -n 2,21p "$0"; exit 2;;
esac
[ "$(git -C $W rev-parse --abbrev-ref HEAD)" = $BR ] || { echo "$W is not on $BR"; exit 1; }
[ -z "$(git -C $W status --porcelain --untracked-files=no)" ] || { echo "$W is dirty"; exit 1; }
git -C $W merge-base --is-ancestor v0.2.17 HEAD || { echo "HEAD does not contain v0.2.17"; exit 1; }
[ "$(git -C $W rev-list --count v0.2.17..HEAD)" = "$NC" ] || { echo "not $NC commits on v0.2.17"; exit 1; }
HEADC=$(git -C $W rev-parse HEAD)
grep -q "(branch $BR $HEADC)" $E2/SOURCE || { echo "the tree's HEAD ${HEADC:0:12} is not engine-r26p0217s2's (its SOURCE): the shapes would not be the gate's engine"; exit 1; }
PIN=$(cut -d' ' -f1 $W/engine/third_party/ggml/VERSION.txt)
[ "$(git -C $LL rev-parse HEAD)" = "$PIN" ] || { echo "llama.cpp checkout is not the pinned ggml $PIN"; exit 1; }
J=${BUILD_JOBS:-2}
LG=$PR/build-shapes0217-memguard.log
say() { echo "$(date '+%F %T') build-shapes0217 $MODE $GEO: $*"; }
# ---- one build at a time (11-20): no other ninja on the PC, no active build-* user unit
other_build() {
  local p u
  for p in $(pgrep -x ninja); do echo "ninja pid $p in $(readlink /proc/$p/cwd 2> /dev/null)"; return 0; done
  for u in $(systemctl --user list-units --plain --no-legend --state=active 'build-*' 2> /dev/null | awk '{print $1}'); do echo "user unit $u"; return 0; done
  return 1
}
WAIT_MAX_S=${SHAPE_WAIT_MAX_S:-43200}; t0=$(date +%s); n=0
while why=$(other_build); do
  [ $(( $(date +%s) - t0 )) -ge $WAIT_MAX_S ] && { say "another build stayed active for $(( WAIT_MAX_S / 3600 )) h ($why): not started"; exit 1; }
  [ $((n % 10)) = 0 ] && say "waiting: another build is running ($why) - one build at a time (the 12 GB floor)"
  n=$((n + 1)); sleep 60
done
desc() { local c; for c in $(pgrep -P $1); do echo $c; desc $c; done; }
guard() {   # build-r25p0216.sh's memory guard (MB): < 23 GB pauses ninja, > 23.5 GB resumes; < 22 GB freezes its compilers,
  # thawed > 22.75 GB; < 21 GB stops the build. Re-applied every second (nogap-run.sh's SIGCONT cannot undo it).
  set +e; local low=999999 st=run n a p k
  trap 'for p in $(pgrep -x ninja); do case $(readlink /proc/$p/cwd 2> /dev/null) in $W|$W/*) kill -CONT $p $(desc $p) 2> /dev/null;; esac; done; echo "$(date "+%F %T") $MODE $GEO end: lowest MemAvailable $low MB" >> $LG; exit 0' TERM
  echo "$(date '+%F %T') $MODE $GEO start, $J jobs (pause < 23 GB / resume > 23.5 GB, freeze < 22 GB / thaw > 22.75 GB, stop the build < 21 GB)" >> $LG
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
build() {   # build DIR EXTRA_CMAKE TARGET...: the port's cmake line (tests ON) with absolute paths instead of a cd
  local d=$1 x=$2; shift 2
  case " $* " in *" qsa_rows_bench "*) echo "refused: qsa_rows_bench among the targets (Karl 11-18)"; return 2;; esac
  rm -rf $W/$d
  nice -n 19 cmake -G Ninja -S $W/engine -B $W/$d -DCMAKE_BUILD_TYPE=Release -DSTRATA_ENABLE_CUDA=ON -DSTRATA_BUILD_TESTS=ON \
    "-DCMAKE_CUDA_ARCHITECTURES=89;120" -DCMAKE_CUDA_COMPILER=$NVCC -DSTRATA_GGML_DIR="$LL" -DSTRATA_OWN_CPU_QUANT=OFF $x \
    > $PR/$d-configure.log 2>&1 < /dev/null
  grep -q 'windows hold up to 8 rows' $PR/$d-configure.log || { echo "$PR/$d-configure.log does not say 8-row windows"; return 1; }
  nice -n 19 cmake --build $W/$d --target "$@" -j $J -- -k 0 > $PR/$d.log 2>&1 < /dev/null
}
NV=$($NVCC --version | tail -1)
SRC="v0.2.17 + $(git -C $W rev-list --count v0.2.17..HEAD) commits (branch $BR $HEADC), tree $(git -C $W rev-parse 'HEAD^{tree}'); nvcc: $NV; jobs $J; STRATA_OWN_CPU_QUANT=OFF, ggml from STRATA_GGML_DIR (pinned $PIN)"
say "build start ($SRC)"
case $MODE in
  geo)
    X=""; [ $GEO = flash_next ] || X="-DSTRATA_GEOMETRY=$GEO"
    set +e; build build-$GEO "$X" strata $GEO_TESTS; rc=$?; set -e
    if [ $GEO = flash_next ]; then grep -q "compiled geometry flash_next (default)" $PR/build-$GEO-configure.log || { echo "configure did not select flash_next"; rc=1; }
    else grep -q "compiled geometry $GEO (" $PR/build-$GEO-configure.log || { echo "configure did not select $GEO"; rc=1; }; fi
    { echo "geometry $GEO: build rc $rc ($SRC)"; grep -nE 'error|FAILED:' $PR/build-$GEO.log 2> /dev/null | grep -vE '^[0-9]+:\s*$' | head -400 || true; } > $PR/geo-$GEO.txt
    if [ $rc = 0 ] && [ $GEO = flash_next ]; then
      a=$(sha256sum $W/build-$GEO/strata | cut -c1-12); b=$(cut -c1-12 $E2/SHA256)
      echo "INFO build-flash_next/strata $a, engine-r26p0217s2/strata $b ($([ "$a" = "$b" ] && echo same || echo 'differ: tests ON vs OFF build'))" >> $PR/geo-$GEO.txt
    elif [ $rc = 0 ]; then
      E=$WS/engine-r26p0217-$GEO; mkdir -p $E && cp $W/build-$GEO/strata $E/strata
      echo "$SRC; geometry $GEO (test shape; for the shape gate only, never served)" > $E/SOURCE; sha256sum $E/strata > $E/SHA256
    fi
    say "geo $GEO: rc $rc, $(grep -c 'error' $PR/geo-$GEO.txt || true) error lines -> $PR/geo-$GEO.txt"; exit $rc;;
  geofile)
    set +e; build build-$GEO "-DSTRATA_GEOMETRY_FILE=$HDR" strata patch_guard_test; rc=$?; set -e
    grep -qF "compiled geometry $HLABEL ($HDR)" $PR/build-$GEO-configure.log || { echo "configure did not select $HDR"; rc=1; }
    HSHA=$(sha256sum $HDR | cut -c1-12)
    { echo "geometry file $HDR (label $HLABEL, sha256 $HSHA): build rc $rc ($SRC)"; grep -nE 'error|FAILED:' $PR/build-$GEO.log 2> /dev/null | grep -vE '^[0-9]+:\s*$' | head -400 || true; } > $PR/geofile-$GEO.txt
    if [ $rc = 0 ]; then
      E=$WS/engine-r26p0217-$GEO; mkdir -p $E && cp $W/build-$GEO/strata $E/strata
      echo "$SRC; geometry file $HDR (label $HLABEL, header sha256 $HSHA; test shape for the shape gate only, never served)" > $E/SOURCE
      sha256sum $E/strata > $E/SHA256
    fi
    say "geofile $GEO: rc $rc, $(grep -c 'error' $PR/geofile-$GEO.txt || true) error lines -> $PR/geofile-$GEO.txt"; exit $rc;;
esac

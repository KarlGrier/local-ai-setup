#!/bin/bash
# build-vision0216.sh - r25 (written 2026-11-20 at the desk; started 03:26 11-20 on the coordinator's word, rc 0, reader
# 5f99ff778671; nogap-run's own log is build-vision-run.log - the build writes build-vision.log itself):
# v0.2.16's OWN PICTURE READER for gate 2C-serve's part 6 (results/r25/GATE-2C-PLAN-1120.md: "the only reader in
# v0.2.16's strata-vision"). The form of work/r22/gap2_pictures.sh step 1 (the CPU reader as setup builds it for --vision cpu on
# this PC: STRATA_VISION_CUDA=OFF, STRATA_PORTABLE=OFF), on the port's tree: cmake -S strata-r25p0216/terminal/tools/vision
# -B strata-r25p0216/build-vision (since 0.2.16 no llama.cpp / mtmd / ggml is compiled into it: no LLAMA_DIR), target
# strata-vision -> engine-r25p0216vision/{strata-vision, strata-vision.SHA256, SOURCE}. Nice 19, BUILD_JOBS 2, ONE BUILD AT A
# TIME (it waits while any ninja runs or a build-* user unit is active - the 12 GB MemAvailable floor), stopped below 21 GB
# MemAvailable. Run it ONLY under work/r23/nogap-run.sh, e.g.
#   systemd-run --user --unit=build-vision0216 /bin/bash /home/USER/ai-speed-testing/strata-compare/work/r23/nogap-run.sh \
#     /home/USER/ai-speed-testing/strata-compare/results/r25/gate-0216s2c-prep/build-vision-run.log \
#     /bin/bash /home/USER/ai-speed-testing/strata-compare/work/r25/gate-0216s2c/build-vision0216.sh
# No cd, no /tmp; nothing served, installed or started (the reader is never run here). Exit: the build's rc; 1 a refusal;
# 3 the build said rc 0 but bin/strata-vision is missing (review 11-20, LOW).
set -euo pipefail
exec 8>&- 9>&-
WS=/home/USER/ai-speed-testing/strata-compare
W=$WS/strata-r25p0216; BR=r25-port0216; NC=39; E2=$WS/engine-r25p0216s2; E=$WS/engine-r25p0216vision
PR=$WS/results/r25/gate-0216s2c-prep; mkdir -p $PR
say() { echo "$(date '+%F %T') build-vision0216: $*"; }
[ "$(git -C $W rev-parse --abbrev-ref HEAD)" = $BR ] || { say "$W is not on $BR"; exit 1; }
[ -z "$(git -C $W status --porcelain --untracked-files=no)" ] || { say "$W is dirty"; exit 1; }
[ "$(git -C $W rev-list --count v0.2.16..HEAD)" = "$NC" ] || { say "not $NC commits on v0.2.16"; exit 1; }
HEADC=$(git -C $W rev-parse HEAD)
grep -q "(branch $BR $HEADC)" $E2/SOURCE || { say "HEAD ${HEADC:0:12} is not engine-r25p0216s2's (its SOURCE)"; exit 1; }
other_build() {
  local p u
  for p in $(pgrep -x ninja); do echo "ninja pid $p in $(readlink /proc/$p/cwd 2> /dev/null)"; return 0; done
  for u in $(systemctl --user list-units --plain --no-legend --state=active 'build-*' 2> /dev/null | awk '{print $1}'); do
    [ "$u" = build-vision0216.service ] && continue; echo "user unit $u"; return 0; done
  return 1
}
t0=$(date +%s); n=0
while why=$(other_build); do
  [ $(( $(date +%s) - t0 )) -ge 43200 ] && { say "another build stayed active for 12 h ($why): not started"; exit 1; }
  [ $((n % 10)) = 0 ] && say "waiting: another build is running ($why) - one build at a time (the 12 GB floor)"
  n=$((n + 1)); sleep 60
done
memwatch() {   # < 21 GB MemAvailable stops this build (the reader is a small CPU build; no pause tiers needed)
  set +e; local p a
  while :; do
    a=$(awk '/^MemAvailable/ {print int($2 / 1024)}' /proc/meminfo)
    if [ $a -lt 21504 ]; then
      for p in $(pgrep -x ninja); do case $(readlink /proc/$p/cwd 2> /dev/null) in $W|$W/*) kill -TERM $p 2> /dev/null;; esac; done
      say "MemAvailable $a MB < 21 GB: build STOPPED"
    fi
    sleep 1
  done
}
memwatch 8>&- 9>&- & MW=$!
trap 'kill $MW 2> /dev/null' EXIT
rm -rf $W/build-vision
say "configure (HEAD $HEADC)"
nice -n 19 cmake -G Ninja -S $W/terminal/tools/vision -B $W/build-vision -DCMAKE_BUILD_TYPE=Release -DSTRATA_VISION_CUDA=OFF \
  -DSTRATA_PORTABLE=OFF > $PR/build-vision-configure.log 2>&1 < /dev/null
set +e; nice -n 19 cmake --build $W/build-vision --target strata-vision -j ${BUILD_JOBS:-2} > $PR/build-vision.log 2>&1 < /dev/null; rc=$?; set -e
if [ $rc = 0 ] && [ ! -x $W/build-vision/bin/strata-vision ]; then   # (review 11-20, LOW: rc 0 without the program is a failure)
  say "build rc 0 but $W/build-vision/bin/strata-vision is missing: no reader copied"; rc=3
fi
if [ $rc = 0 ]; then
  mkdir -p $E && cp $W/build-vision/bin/strata-vision $E/strata-vision
  echo "v0.2.16 + $NC commits (branch $BR $HEADC): terminal/tools/vision, STRATA_VISION_CUDA=OFF, STRATA_PORTABLE=OFF (native, as setup builds the CPU reader on this PC); the own Qwen vision tower only (no mtmd); for gate 2C-serve's pictures, never served" > $E/SOURCE
  sha256sum $E/strata-vision > $E/strata-vision.SHA256; cat $E/SOURCE $E/strata-vision.SHA256
fi
say "build rc $rc (log $PR/build-vision.log)"
exit $rc

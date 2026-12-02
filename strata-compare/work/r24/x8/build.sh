#!/bin/bash
# build.sh - r24 X8 (2026-11-13): builds the standalone GPU test bin/x8_gputest. No GPU use (nvcc, cuobjdump and
# Python only; nothing here creates a CUDA context). Run it ONLY through nogap-run (nice 19, frozen while a gap is open):
#   bash /home/USER/ai-speed-testing/strata-compare/work/r23/nogap-run.sh \
#        /home/USER/ai-speed-testing/strata-compare/work/r24/x8/build/build.log \
#        bash /home/USER/ai-speed-testing/strata-compare/work/r24/x8/build.sh
# The reference read is the engine build's own object of fused_gr.cu, ref/fused_gr.cu.o (copied 11-13 from the A0 build
# strata-r24diag/build, sha256 f3990dd36a2c = the libstrata_kernels.a member linked into engine-r24diag/strata), LINKED
# UNCHANGED; the test calls its fused_gr_read_multi with STRATA_GR_FORK=1. A probe (build/solo/) showed that the same
# source compiled with these flags alone reproduces that object's fork SASS byte for byte, but compiled in one TU together
# with other kernels it does not (register allocation shifts) - hence the link, not an include.
# Sources come from git's object store (`git archive` of branch r24-diag fb31f7447 into ref-src/: src/kernels/cuda, include,
# third_party/ggml); the strata-r24diag WORKING TREE is in use by another session and is never read. The two new TUs
# (x8_packed_gr.cu: the X8 kernels; x8_gputest.cu: the harness) get the engine's flags for fused_gr.cu (recorded in
# ref/fused_gr.cu.o.flags: -O3 -DNDEBUG -std=c++20, its four defines, include paths; CUDA 13.3), sm_120 only, -Xptxas -v.
# Also: the verbatim check of the fork helpers copied into x8_format.cuh, the ptxas table, cuobjdump -res-usage, the SASS
# identity check of the 12 fork kernels in the binary against ref/fused_gr.cu.o, SHA256SUMS.
# No cd, no /tmp (TMPDIR = build/tmp). Writes only inside work/r24/x8/.
set -euo pipefail
WS=/home/USER/ai-speed-testing/strata-compare
X=$WS/work/r24/x8; R=$WS/strata-r24diag; B=$X/build; RS=$X/ref-src
CU=/usr/local/cuda-13.3; NVCC=$CU/bin/nvcc; PY=$WS/.venv/bin/python
REF=fb31f74472ec67a89b0201000bc598e77e5ad1a6; SERVED=f381bfdf55098dba601fab70e0d6c756a1da586f
FGR=$RS/src/kernels/cuda/fused_gr.cu
OBJ=$X/ref/fused_gr.cu.o
mkdir -p $B/tmp $X/bin
export TMPDIR=$B/tmp
echo "$(date '+%F %T') build.sh: start"
[ "$(git -C $R rev-parse r24-diag)" = $REF ] || { echo "branch r24-diag is not at fb31f7447"; exit 1; }
git -C $R diff --quiet $SERVED $REF -- src/kernels include || { echo "kernels / headers of r24-diag differ from the served f381bfdf5"; exit 1; }
[ "$(sha256sum $OBJ | cut -c1-64)" = f3990dd36a2cc16aaa521c7420164cf38bf23bd467128e48ea27712f0612cebb ] || { echo "ref/fused_gr.cu.o is not the A0 object"; exit 1; }
[ "$($NVCC --version | grep -o 'release 13.3')" = "release 13.3" ] || { echo "nvcc is not CUDA 13.3"; exit 1; }
ma=$(awk '/^MemAvailable/ {print int($2 / 1024)}' /proc/meminfo)
[ "$ma" -ge 16384 ] || { echo "MemAvailable $ma MiB < 16 GiB - not building"; exit 1; }
echo "MemAvailable $ma MiB"
grep -q -- '-O3 -DNDEBUG -std=c++20' $X/ref/fused_gr.cu.o.flags \
  || { echo "the engine build's flags for fused_gr.cu are not the ones this script copies"; exit 1; }
rm -rf $RS && mkdir -p $RS
git -C $R archive --format=tar $REF -- src/kernels/cuda include third_party/ggml | tar -x -C $RS
[ "$(git -C $R rev-parse $REF:src/kernels/cuda/fused_gr.cu)" = "$(git hash-object --no-filters $FGR)" ] || { echo "ref-src fused_gr.cu is not the branch's blob"; exit 1; }
echo "ref-src: git archive of r24-diag $REF (src/kernels/cuda, include, third_party/ggml): $(find $RS -type f | wc -l) files; fused_gr.cu blob $(git hash-object --no-filters $FGR)"
s12() { sha256sum "$1" | cut -c1-12; }
$PY -I $X/tools/verbatim_check.py $X/src/x8_format.cuh $FGR
$PY -I -B $X/x8_pack_selftest.py | tail -1                   # the packer's codec on synthetic edge cases
$PY -I -B $X/tools/decoder_mirror_selftest.py | tail -2      # the device decoder's numpy mirror on dense escapes + controls
BUILD_ID="x8 $(date +%F) r24-diag ${REF:0:12}: fused_gr.cu.o $(s12 $OBJ) (linked unchanged), x8_packed_gr.cu $(s12 $X/src/x8_packed_gr.cu), x8_format.cuh $(s12 $X/src/x8_format.cuh), x8_gputest.cu $(s12 $X/src/x8_gputest.cu); CUDA 13.3 sm_120"
echo "build id: $BUILD_ID"
# the engine's DEFINES / INCLUDES / FLAGS for fused_gr.cu and the sm_120 half of its --generate-code, for both new TUs
CFLAGS=(-forward-unknown-to-host-compiler -DSTRATA_HAVE_DFLASH2=1 -DSTRATA_Q6K_EXPERTS=1 -DSTRATA_VERIFY_MAX_T=8 '-DSTRATA_VERSION="0.1.54"'
        -I$RS/third_party/ggml -I$RS/include -isystem $CU/targets/x86_64-linux/include
        -O3 -DNDEBUG -std=c++20 "--generate-code=arch=compute_120,code=[compute_120,sm_120]"
        -I$X/src -I$RS/src/kernels/cuda -Xptxas -v)
t0=$(date +%s)
$NVCC "${CFLAGS[@]}" -x cu -c $X/src/x8_packed_gr.cu -o $B/x8_packed_gr.o > $B/ptxas-x8.log 2>&1 \
  || { tail -40 $B/ptxas-x8.log; echo "x8_packed_gr.cu: compile failed"; exit 1; }
$NVCC "${CFLAGS[@]}" "-DX8_BUILD_ID=\"$BUILD_ID\"" -x cu -c $X/src/x8_gputest.cu -o $B/x8_gputest.o > $B/ptxas-test.log 2>&1 \
  || { tail -40 $B/ptxas-test.log; echo "x8_gputest.cu: compile failed"; exit 1; }
echo "compiled in $(( $(date +%s) - t0 )) s"
# nvcc's temporaries go to TMPDIR = build/tmp (it removes them after each compile): a dry run shows the paths it uses
tp=$($NVCC --dryrun "${CFLAGS[@]}" -x cu -c $X/src/x8_packed_gr.cu -o $B/dryrun.o 2>&1 | grep -o '[^ "]*tmpxft[^ "]*' | head -1)
case "$tp" in $B/tmp/*) echo "nvcc temporaries: in $B/tmp (dry run: $(basename "$tp"))";; *) echo "nvcc temporaries NOT in $B/tmp: $tp"; exit 1;; esac
# the served read: the engine build's object, linked unchanged (its only outside symbol, gpu_stamp, is the test's stub)
$NVCC -o $X/bin/x8_gputest $B/x8_gputest.o $B/x8_packed_gr.o $OBJ -lz -lcrypto -ldl > $B/link.log 2>&1 || { cat $B/link.log; echo "link failed"; exit 1; }
for f in $B/ptxas-x8.log $B/ptxas-test.log; do grep -i 'warning' $f | grep -v 'ptxas info' | sed "s|^|$(basename $f): |" | head -20 || true; done
$PY -I $X/tools/ptxas_table.py $B/ptxas-x8.log $CU/bin/cu++filt $B/ptxas-kernels.txt
$PY -I $X/tools/res_table.py $CU/bin/cuobjdump $CU/bin/cu++filt $X/bin/x8_gputest $B/res-usage.txt
$PY -I $X/tools/sass_compare.py $CU/bin/cuobjdump $OBJ $X/bin/x8_gputest $B/sass-compare.txt
ldd $X/bin/x8_gputest > $B/ldd.txt
# the X8 kernels against the fork kernels, as text (only the weight loads and the per-chunk decode may differ)
ext() { awk -v s="$2" -v e="$3" 'index($0,s){f=1} f{print} f&&index($0,e)&&!index($0,s){exit}' "$1"; }
ext $FGR "__global__ void __launch_bounds__(DTH) gr_down_split_kernel" "if (t == 0) ctr[g] = 0u;" > $B/fork_down.txt
ext $X/src/x8_packed_gr.cu "__global__ void __launch_bounds__(fk::DTH) down_kernel" "if (t == 0) ctr[g] = 0u;" > $B/x8_down.txt
ext $FGR "__global__ void __launch_bounds__(THREADS) gr_up_fork_kernel" "m.a[k].mixed[d0 + col] = sm / (float) HC;" > $B/fork_up.txt
ext $X/src/x8_packed_gr.cu "__global__ void __launch_bounds__(THREADS) up_kernel" "m.a[k].mixed[d0 + col] = sm / (float) HC;" > $B/x8_up.txt
{ echo "# diff -u: fork kernel (fused_gr.cu, r24-diag) -> X8 kernel (x8_packed_gr.cu)"; diff -u $B/fork_down.txt $B/x8_down.txt || true
  diff -u $B/fork_up.txt $B/x8_up.txt || true; } > $B/kernel-diff.txt
echo "kernel diff: $(grep -c '^[-+][^-+]' $B/kernel-diff.txt) changed lines -> build/kernel-diff.txt"
( sha256sum $X/bin/x8_gputest $X/src/x8_gputest.cu $X/src/x8_packed_gr.cu $X/src/x8_packed_gr.hpp $X/src/x8_format.cuh $OBJ \
    $FGR $X/x8_pack.py $X/x8_pack_selftest.py $X/tools/gguf_reader.py $X/tools/ptxas_table.py $X/tools/sass_compare.py \
    $X/tools/verbatim_check.py $X/tools/res_table.py \
    $X/tools/decoder_mirror.py $X/tools/decoder_mirror_selftest.py $X/build.sh $X/pack/x8_manifest.tsv ) > $B/SHA256SUMS   # the pack's own sha256 is in the manifest
echo "$(date '+%F %T') build.sh: done; bin/x8_gputest $(s12 $X/bin/x8_gputest)"

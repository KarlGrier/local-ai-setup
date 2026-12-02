#!/bin/bash
# X14: build x14bench (static, AVX2-only). Inputs read only: the engine worktree (branch r23-adaptfetch f381bfdf5) and the
# served engine's llama.cpp checkout (3cf03257, ggml). Everything is written under work/r24/x14-build; the binary is then
# copied into the benchmark folder by the caller. Run through nogap-run (nice 19).
set -eu
W=/home/USER/ai-speed-testing/strata-compare
S=$W/strata-r23afetch
L=$W/strata/third_party/llama.cpp
B=$W/work/r24/x14-build
O=$B/obj
SRC=$B/src
mkdir -p $O
GG=$B/ggml/ggml/src
COMMON="-O3 -DNDEBUG -std=gnu++20 -I$S/include -I$S/third_party/ggml -I$L/ggml/include \
 -DSTRATA_NATIVE_EXPERTS=1 -DSTRATA_VERIFY_MAX_T=8 -DSTRATA_Q6K_EXPERTS=1 -DSTRATA_VERSION=\"0.1.54\""
AVX2="-mavx2 -mfma -mf16c"
AVX1="-msse4.2 -mavx -mno-avx2 -mno-fma -mno-f16c"
# 1. the engine's CPU expert TUs, the engine's own per-file flags (no AVX-512 TU)
cc() { g++ $COMMON $2 -c $S/src/kernels/cpu/$1 -o $O/${1%.cpp}.o; }
cc pool.cpp ""
cc expert_layout.cpp ""
cc hadamard.cpp ""
cc native_expert.cpp ""
cc tq_cpu.cpp ""
cc q2_avx2.cpp "$AVX2 -DSTRATA_AVXVNNI=1"
cc iq_avx2.cpp "$AVX2 -DSTRATA_AVXVNNI=1"
cc kq_avx2.cpp "$AVX2"
cc nvfp4_avx2.cpp "$AVX2"
cc tq_avx2.cpp "$AVX2"
cc kq_avx1.cpp "-mavx"
cc q2_avx1.cpp "$AVX1"
cc iq_avx1.cpp "$AVX1"
# 2. build info (what went in)
ENG_COMMIT=$(git -C $S rev-parse HEAD); ENG_TREE=$(git -C $S rev-parse HEAD^{tree}); ENG_DIRTY=$(git -C $S status --porcelain -- src include third_party | wc -l)
LL_COMMIT=$(git -C $L rev-parse HEAD); LL_DIRTY=$(git -C $L status --porcelain -- ggml | wc -l)
GCCV=$(g++ --version | head -1); LIBC=$(ldd --version | head -1)
SRCSHA=""
for f in x14bench.cpp avx512_stubs.cpp glibc_evex_shim.S build.sh extract_fixture.py; do
  [ -f $SRC/$f ] && SRCSHA="$SRCSHA $f=$(sha256sum $SRC/$f | cut -c1-16)"
done
cat > $O/build_info.h <<H
#define X14_BUILD_INFO \\
"built $(date '+%F %T %z') on the build host with $GCCV, static ($LIBC, libstdc++ static)\n" \\
"engine CPU path: Strata branch r23-adaptfetch $ENG_COMMIT (tree $ENG_TREE; $ENG_DIRTY local changes in src/include/third_party)\n" \\
"  TUs: pool expert_layout hadamard native_expert tq_cpu (x86-64 baseline); q2_avx2 iq_avx2 (-mavx2 -mfma -mf16c, AVX-VNNI copies\n" \\
"  under target attributes); kq_avx2 nvfp4_avx2 tq_avx2 (-mavx2 -mfma -mf16c); kq_avx1 q2_avx1 iq_avx1 (AVX1); -O3 -DNDEBUG gnu++20\n" \\
"  NOT compiled: expert.cpp iq_avx512.cpp nvfp4_avx512.cpp tq_avx512.cpp (AVX-512): stubs that abort, never reached\n" \\
"ggml: llama.cpp $LL_COMMIT ($LL_DIRTY local changes in ggml), ggml-base + ggml-cpu static, GGML_NATIVE=OFF,\n" \\
"  -msse4.2 -mf16c -mfma -mbmi2 -mavx -mavx2 (the engine's STRATA_PORTABLE set), AVX-512/AMX/AVX-VNNI off, no OpenMP/repack/llamafile\n" \\
"glibc string functions: the EVEX/AVX-512 variants are replaced by jumps to their AVX2 siblings (glibc_evex_shim.S)\n" \\
"sources:$SRCSHA"
H
# 3. the benchmark, the stubs, the glibc shim
g++ $COMMON -I$O -c $SRC/x14bench.cpp -o $O/x14bench.o
g++ $COMMON -c $SRC/avx512_stubs.cpp -o $O/avx512_stubs.o
SHIM=""
if [ -f $SRC/glibc_evex_shim.S ]; then gcc -c $SRC/glibc_evex_shim.S -o $O/glibc_evex_shim.o; SHIM=$O/glibc_evex_shim.o; fi
# 4. static link
g++ -static -O3 -o $B/x14bench $O/x14bench.o $O/avx512_stubs.o $SHIM \
  $O/pool.o $O/expert_layout.o $O/hadamard.o $O/native_expert.o $O/tq_cpu.o $O/q2_avx2.o $O/iq_avx2.o $O/kq_avx2.o \
  $O/nvfp4_avx2.o $O/tq_avx2.o $O/kq_avx1.o $O/q2_avx1.o $O/iq_avx1.o \
  $GG/libggml-cpu.a $GG/libggml-base.a -pthread -Wl,-Map=$B/x14bench.map
strip -o $B/x14bench.stripped $B/x14bench
ls -la $B/x14bench $B/x14bench.stripped

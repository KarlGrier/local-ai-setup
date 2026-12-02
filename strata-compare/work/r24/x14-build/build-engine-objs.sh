#!/bin/bash
# X14: the engine's CPU expert path (branch r23-adaptfetch f381bfdf5, read only), its non-AVX-512 TUs with the engine's
# own per-file flags (CMakeLists.txt: Release -O3 -DNDEBUG, C++20 gnu extensions, GCC). The four AVX-512 TUs
# (expert.cpp, iq_avx512.cpp, nvfp4_avx512.cpp, tq_avx512.cpp) are NOT compiled; avx512_stubs.cpp stands in for them.
set -eu
W=/home/USER/ai-speed-testing/strata-compare
S=$W/strata-r23afetch
L=$W/strata/third_party/llama.cpp
O=$W/work/r24/x14-build/obj
mkdir -p $O
COMMON="-O3 -DNDEBUG -std=gnu++20 -fno-plt -I$S/include -I$S/third_party/ggml -I$L/ggml/include \
 -DSTRATA_NATIVE_EXPERTS=1 -DSTRATA_VERIFY_MAX_T=8 -DSTRATA_Q6K_EXPERTS=1 -DSTRATA_VERSION=\"0.1.54\""
AVX2="-mavx2 -mfma -mf16c"
AVX1="-msse4.2 -mavx -mno-avx2 -mno-fma -mno-f16c"
cc() { echo "g++ $2 $1"; g++ $COMMON $2 -c $S/src/kernels/cpu/$1 -o $O/${1%.cpp}.o; }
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
echo done

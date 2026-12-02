#!/bin/bash
set -eu
W=/home/USER/ai-speed-testing/strata-compare; S=$W/strata-r23afetch; L=$W/strata/third_party/llama.cpp; B=$W/work/r24/x14-build; O=$B/obj; GG=$B/ggml/ggml/src
g++ -static -O1 -std=gnu++20 -I$S/include -I$S/third_party/ggml -I$L/ggml/include -I$O -I$B/src -DSTRATA_NATIVE_EXPERTS=1 -DSTRATA_VERIFY_MAX_T=8 \
  -o $B/report_test $B/src/report_test.cpp $O/avx512_stubs.o $O/glibc_evex_shim.o $O/pool.o $O/expert_layout.o $O/hadamard.o $O/native_expert.o \
  $O/tq_cpu.o $O/q2_avx2.o $O/iq_avx2.o $O/kq_avx2.o $O/nvfp4_avx2.o $O/tq_avx2.o $O/kq_avx1.o $O/q2_avx1.o $O/iq_avx1.o $GG/libggml-cpu.a $GG/libggml-base.a -pthread
$B/report_test

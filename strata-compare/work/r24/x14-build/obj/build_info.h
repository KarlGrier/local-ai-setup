#define X14_BUILD_INFO \
"built 2026-11-13 11:09:08 -0600 on the build host with g++ (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, static (ldd (Ubuntu GLIBC 2.39-0ubuntu8.12) 2.39, libstdc++ static)\n" \
"engine CPU path: Strata branch r23-adaptfetch f381bfdf55098dba601fab70e0d6c756a1da586f (tree 2260660993d533e03e71353191197d1697531082; 0 local changes in src/include/third_party)\n" \
"  TUs: pool expert_layout hadamard native_expert tq_cpu (x86-64 baseline); q2_avx2 iq_avx2 (-mavx2 -mfma -mf16c, AVX-VNNI copies\n" \
"  under target attributes); kq_avx2 nvfp4_avx2 tq_avx2 (-mavx2 -mfma -mf16c); kq_avx1 q2_avx1 iq_avx1 (AVX1); -O3 -DNDEBUG gnu++20\n" \
"  NOT compiled: expert.cpp iq_avx512.cpp nvfp4_avx512.cpp tq_avx512.cpp (AVX-512): stubs that abort, never reached\n" \
"ggml: llama.cpp 3cf03257f219afbe7334045ff7c6a06ac68c627d (0 local changes in ggml), ggml-base + ggml-cpu static, GGML_NATIVE=OFF,\n" \
"  -msse4.2 -mf16c -mfma -mbmi2 -mavx -mavx2 (the engine's STRATA_PORTABLE set), AVX-512/AMX/AVX-VNNI off, no OpenMP/repack/llamafile\n" \
"glibc string functions: the EVEX/AVX-512 variants are replaced by jumps to their AVX2 siblings (glibc_evex_shim.S)\n" \
"sources: x14bench.cpp=1acc13f5414f023d avx512_stubs.cpp=9f5241ae53ec32d2 glibc_evex_shim.S=34650d70a462f602 build.sh=8081fa4896cb9366 extract_fixture.py=a71a30e47fd735f7"

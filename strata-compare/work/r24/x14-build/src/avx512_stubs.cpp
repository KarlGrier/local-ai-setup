// X14 (i7 expert-kernel benchmark): stand-ins for the engine's four AVX-512 translation units (expert.cpp,
// iq_avx512.cpp, nvfp4_avx512.cpp, tq_avx512.cpp), which this AVX2-only build does not compile.
//
// The engine reaches these only behind cpu_avx512_ok() (or, for act_quant_q8_1 / q2_0_gguf_rows_multi / the S2
// kernels, through dispatchers that test it first). x14bench sets STRATA_FORCE_AVX2=1 before the first probe, so
// cpu_avx512_ok() is false on every CPU and none of these runs; if one ever did, it stops the program loudly instead
// of computing anything. The three predicates answer "no", so the dispatch falls through to the AVX2 paths.
// Compiled for the x86-64 baseline: no AVX-512 instruction can come from this file.
#include "strata/kernels/cpu/expert.hpp"
#include "strata/kernels/cpu/iq_avx512.hpp"
#include "strata/kernels/cpu/nvfp4_avx512.hpp"
#include "strata/kernels/cpu/tq_cpu.hpp"

#include <cstdio>
#include <cstdlib>

namespace {
[[noreturn]] void no512(const char* what) {
    std::fprintf(stderr, "x14bench: FATAL: the AVX-512 kernel %s was called, but this build has no AVX-512 code\n", what);
    std::fflush(stderr);
    std::abort();
}
}  // namespace

namespace strata::kernels::cpu {

// iq_avx512.cpp
bool iq512_gather_on() noexcept { return false; }
bool iq512x_supported(int) noexcept { return false; }
void iq512_gu_rows(int, const uint8_t*, size_t, size_t, int, const void* const*, int, float* const*, int, int) {
    no512("iq512_gu_rows");
}
void iq512x_rows(int, const uint8_t*, size_t, int, const void* const*, int, float* const*, int, int) { no512("iq512x_rows"); }
void iq512_reference_gu_rows(int, const uint8_t*, size_t, size_t, int, const void* const*, int, float* const*, int, int) {
    no512("iq512_reference_gu_rows");
}

// nvfp4_avx512.cpp
bool nvfp4_512_fits(int) { return false; }
void nvfp4_512_gu_rows(const uint8_t*, size_t, size_t, int, const void* const*, int, float* const*, int, int, float, float) {
    no512("nvfp4_512_gu_rows");
}
void nvfp4_512_rows(const uint8_t*, size_t, int, const void* const*, int, float* const*, int, int, float) {
    no512("nvfp4_512_rows");
}

// expert.cpp (the AVX-512 Q2_0 pack kernels and quantizer)
void act_quant_q8_1(const float*, int, ActQ&) { no512("act_quant_q8_1"); }
void q2_0_gguf_rows_multi(const uint8_t*, size_t, int, const ActQ* const*, int, float* const*, int, int) {
    no512("q2_0_gguf_rows_multi");
}
void s2_expert_vnni_q(const uint8_t*, const ActQ&, float*, ExpertScratch&) { no512("s2_expert_vnni_q"); }
void s2_expert_gu_rows(const uint8_t*, const ActQ&, float*, int, int) { no512("s2_expert_gu_rows"); }
void s2_expert_down_rows(const uint8_t*, const ActQ&, float*, int, int) { no512("s2_expert_down_rows"); }
void s2_expert_gu_rows_multi(const uint8_t*, const ActQ* const*, int, float* const*, int, int) {
    no512("s2_expert_gu_rows_multi");
}
void s2_expert_down_rows_multi(const uint8_t*, const ActQ* const*, int, float* const*, int, int) {
    no512("s2_expert_down_rows_multi");
}

// tq_avx512.cpp
namespace tq_detail {
void tq_rows_avx512(int, const int16_t*, const uint8_t*, size_t, int, const TqAct* const*, int, float* const*, int, int) {
    no512("tq_rows_avx512");
}
}  // namespace tq_detail

}  // namespace strata::kernels::cpu

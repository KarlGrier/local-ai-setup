// x8_format.cuh - r24 X8 (2026-11-13): the device side of the packed form - the served fork read's geometry and helpers
// (copied VERBATIM from fused_gr.cu at f381bfdf5 / r24-diag fb31f7447; tools/verbatim_check.py checks at build time that
// every chunk below is in that file as is), and the decoder (load, unpack, escapes) the packed read and the round trip use.
//
// A lane's 8 values (one uint4 of BF16 in the fork) = 8 sign/mantissa bytes (one uint2 load) + 8 offset nibbles (one u32)
// + its 32-value block's base (one byte, shared by 4 lanes). The rebuild is SWAR on two BF16 halves at a time; an escaped
// value (offset code 15) takes its exponent from the patch plane at its tile's index + its rank among the tile's escapes
// (warp ballots), in a warp-uniform branch that ~3 % of warp steps take on the real tensors.
#pragma once

#include "x8_packed_gr.hpp"
#include "xor_scatter.cuh"   // strata-r24diag src/kernels/cuda/xor_scatter.cuh, unchanged (ref-src/)

#include <cuda_runtime.h>

#include <cstdint>

namespace strata::kernels {
namespace x8 {

// ==== VERBATIM BEGIN ====
// ---- chunk: fused_gr.cu 33-36
constexpr int N = 2560;         // n_embd
constexpr int HC = 4;           // streams
constexpr int D = N * HC;       // 10240
constexpr int LR = 320;         // hc_lr
// ---- chunk: fused_gr.cu 44-45
constexpr int THREADS = 256;
constexpr int WARPS = THREADS / 32;
// ---- chunk: fused_gr.cu 50-55
__device__ __forceinline__ float warp_sum(float v) {
#pragma unroll
    for (int o = 16; o > 0; o >>= 1) v += __shfl_xor_sync(0xffffffffu, v, o);
    return v;
}
__device__ __forceinline__ float sigmoidf_(float x) { return 1.0f / (1.0f + __expf(-x)); }
// ---- chunk: fused_gr.cu 216-220
struct GrMulti {
    FusedGrArgs a[kFusedGrMaxT];
    float* xn;
    int T;
};
// ---- chunk: fused_gr.cu 365-366
constexpr int UPM_COLS = 16;                      // columns per block (x 4 streams = 64 rows, 8 per warp)
constexpr int UPM_BLOCKS = N / UPM_COLS;          // 160
// ---- glue
namespace fk {
// ---- chunk: fused_gr.cu 2352-2386
constexpr int NR = LR + HC;     // the down projection's rows: w_down's 320, then w_inject's 4
constexpr int DG = 4, DS = 20, DW = 9, DR = 9, DT = 4;
constexpr int DTH = DW * 32, DRB = DW * DR, DCS = D / DS, DSPC = DS / HC, DSTEPS = DCS / 256, DNF = DCS / 4;
static_assert(DRB * DG == NR && DCS % 256 == 0 && DS % HC == 0 && DNF <= DTH, "down geometry");
constexpr int UPM_ROWS = HC * UPM_COLS / WARPS;   // 8
constexpr int SC_CTR = 0, SC_SSP = 64, SC_PART = SC_SSP + DG * DS * DT, SC_FLOATS = SC_PART + DS * DT * NR;
static_assert(SC_FLOATS <= kGrForkScratchFloats, "fork scratch");

__device__ __forceinline__ float dot8h(const uint4 w, const float4 x0, const float4 x1) {
    float acc = 0.0f;
    acc = fmaf(__uint_as_float(w.x << 16), x0.x, acc);
    acc = fmaf(__uint_as_float(w.x & 0xffff0000u), x0.y, acc);
    acc = fmaf(__uint_as_float(w.y << 16), x0.z, acc);
    acc = fmaf(__uint_as_float(w.y & 0xffff0000u), x0.w, acc);
    acc = fmaf(__uint_as_float(w.z << 16), x1.x, acc);
    acc = fmaf(__uint_as_float(w.z & 0xffff0000u), x1.y, acc);
    acc = fmaf(__uint_as_float(w.w << 16), x1.z, acc);
    acc = fmaf(__uint_as_float(w.w & 0xffff0000u), x1.w, acc);
    return acc;
}

__host__ __device__ constexpr int pow2_floor(int n) { return n < 2 ? 1 : 2 * pow2_floor(n / 2); }

template <int V, int B, int VT, typename F>
__device__ __forceinline__ void reduce_chunks(const float (&v)[VT], int lane, F& emit) {
    if constexpr (B < V) {
        constexpr int P = pow2_floor(V - B > 32 ? 32 : V - B);
        float cv[P];
#pragma unroll
        for (int e = 0; e < P; ++e) cv[e] = v[B + e];
        xor_scatter<P>(cv, lane);
        if ((lane & (32 / P - 1)) == 0) emit(B + xor_scatter_index<P>(lane), cv[0]);
        reduce_chunks<V, B + P, VT>(v, lane, emit);
    }
}
// ---- glue
}  // namespace fk
// ==== VERBATIM END ====

static_assert(sizeof(GrMulti) == 1360, "GrMulti as the served object passes it (2256 B of kernel constants - 0x380)");

constexpr int kBlk = 32;          // values a base exponent
constexpr int kTileLong = 512;    // the tile of a 10240-long row (= one fork down slice of one row)
constexpr unsigned kFull = 0xffffffffu;

// the raw chunk of the 8 values at v (a multiple of 8): {sm bytes 0-3, sm bytes 4-7, the 8 offset nibbles, base}
__device__ __forceinline__ uint4 load(const Mat& P, size_t v) {
    const uint2 s = __ldg(reinterpret_cast<const uint2*>(P.sm + v));
    return make_uint4(s.x, s.y, __ldg(P.off + v / 8), (uint32_t) __ldg(P.hdr + v / kBlk));
}

// bit 4m set iff nibble m is the escape code 15
__device__ __forceinline__ uint32_t esc_bits(uint32_t o) {
    uint32_t t = o & (o >> 1);
    t &= t >> 2;
    return t & 0x11111111u;
}

// values 2p, 2p+1 as one BF16 pair word (2p in the low half, as a BF16 uint4 holds them). H = base in both 16-bit
// halves; H - d never borrows: a direct d is <= base (exponent >= 0), and an escape (d = 15) only occurs where base >= 15
// (x8_pack.py checks both on every tensor). An escaped value's exponent is base - 15 here; patch() replaces it.
__device__ __forceinline__ uint32_t pair_bf16(uint32_t sbytes, uint32_t ssel, uint32_t o, uint32_t osel, uint32_t H) {
    const uint32_t sb = __byte_perm(sbytes, 0u, ssel);                 // (s[2p+1] << 16) | s[2p]
    const uint32_t ob = __byte_perm(o, 0u, osel);                      // (byte p << 16) | byte p of the nibble word
    const uint32_t d = (ob & 0x0000000Fu) | ((ob >> 4) & 0x000F0000u); // (d[2p+1] << 16) | d[2p]
    const uint32_t e = H - d;                                          // (e[2p+1] << 16) | e[2p]
    return (sb & 0x007F007Fu) | ((sb << 8) & 0x80008000u) | (e << 7);
}

__device__ __forceinline__ uint4 unpack(const uint4 r) {
    const uint32_t H = r.w * 0x00010001u;
    return make_uint4(pair_bf16(r.x, 0x4140u, r.z, 0x4040u, H), pair_bf16(r.x, 0x4342u, r.z, 0x4141u, H),
                      pair_bf16(r.y, 0x4140u, r.z, 0x4242u, H), pair_bf16(r.y, 0x4342u, r.z, 0x4343u, H));
}

// the exclusive prefix over the warp's lanes of c (0..8): four ballots, one per bit of c
__device__ __forceinline__ uint32_t excl_prefix(uint32_t c, int lane) {
    const uint32_t lt = (1u << lane) - 1u;
    uint32_t p = 0;
#pragma unroll
    for (int b = 0; b < 4; ++b) p += (uint32_t) __popc(__ballot_sync(kFull, (c >> b) & 1u) & lt) << b;
    return p;
}

__device__ __forceinline__ uint32_t set_exp(uint32_t wv, int half, uint32_t e) {
    const int sh = 7 + 16 * half;
    return (wv & ~(0xFFu << sh)) | (e << sh);
}

// the escaped values of a lane's chunk (bits t from esc_bits), in value order, from patch[r], patch[r + 1], ...
__device__ __forceinline__ void patch(uint4& w, uint32_t t, uint32_t r, const uint8_t* __restrict__ pp) {
#pragma unroll
    for (int m = 0; m < 8; ++m) {
        if (t & (1u << (4 * m))) {
            const uint32_t e = __ldg(pp + r);
            ++r;
            switch (m >> 1) {
                case 0: w.x = set_exp(w.x, m & 1, e); break;
                case 1: w.y = set_exp(w.y, m & 1, e); break;
                case 2: w.z = set_exp(w.z, m & 1, e); break;
                default: w.w = set_exp(w.w, m & 1, e); break;
            }
        }
    }
}

// The BF16 of a lane's 8 values at step j (0/1) of tile (row rb, slice s) of a 10240-long-row matrix, from its raw chunk
// r = load(P, rb * D + s * 512 + j * 256 + 8 lane). Every lane of the warp calls it together (the fork down's lane map).
__device__ __forceinline__ uint4 down_chunk(const Mat& P, const uint4 r, int rb, int s, int j, int lane) {
    uint4 w = unpack(r);
    const uint32_t t = esc_bits(r.z);
    if (__any_sync(kFull, t != 0u)) {   // warp-uniform: the warp's 256 values hold an escape
        uint32_t before = 0;            // the tile's escapes in its earlier steps (re-read: this branch is rare)
        for (int jj = 0; jj < j; ++jj) {
            const uint32_t o = __ldg(P.off + ((size_t) rb * D + (size_t) s * kTileLong + jj * 256 + 8 * lane) / 8);
            before += __reduce_add_sync(kFull, (uint32_t) __popc(esc_bits(o)));
        }
        const uint32_t r0 = __ldg(P.idx + (size_t) rb * (D / kTileLong) + s) + before + excl_prefix(__popc(t), lane);
        if (t != 0u) patch(w, t, r0, P.patch);
    }
    return w;
}

// The BF16 of row i of a 320-long-row matrix as the fork up reads it: a = values 8 lane .. 8 lane + 7, b = values
// 256 + 8 lane .. (lanes < 8; zeros elsewhere, as the fork's). Tile = the row. Every lane calls it together.
__device__ __forceinline__ void up_row(const Mat& P, uint4& a, uint4& b, size_t i, int lane) {
    const uint32_t ta = esc_bits(a.z), tb = esc_bits(b.z);
    uint4 wa = unpack(a), wb = unpack(b);
    if (__any_sync(kFull, (ta | tb) != 0u)) {
        const uint32_t ca = __popc(ta), cb = __popc(tb);
        const uint32_t base = __ldg(P.idx + i);
        const uint32_t ra = base + excl_prefix(ca, lane);
        const uint32_t rbb = base + __reduce_add_sync(kFull, ca) + excl_prefix(cb, lane);
        if (ta != 0u) patch(wa, ta, ra, P.patch);
        if (tb != 0u) patch(wb, tb, rbb, P.patch);
    }
    a = wa;
    b = wb;
}

}  // namespace x8
}  // namespace strata::kernels

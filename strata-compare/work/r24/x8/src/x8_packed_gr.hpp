// x8_packed_gr.hpp - r24 X8 (Karl's engine-speed round, 2026-11-13): host API of the packed hyper-connection read.
// The served GR_FORK read (fused_gr.cu, STRATA_GR_FORK=1) with w_down / w_up read from X1's lossless k=4 exponent-offset
// form and every BF16 value rebuilt in registers inside the read. See x8_packed_gr.cu.
#pragma once

#include "strata/kernels/fused_gr.hpp"

#include <cuda_runtime.h>

#include <cstdint>

namespace strata::kernels::x8 {

// One packed matrix on the device: pointers into the one pooled allocation that holds the pack file (x8_pack.py).
// Planes in value order (row-major, ne0 contiguous):
//   sm    1 B a value: sign in bit 7, the 7 mantissa bits in bits 0-6
//   off   4 bits a value, little-endian nibbles (u32 word w = values 8w..8w+7, value 8w+m in bits 4m..4m+3):
//         d = base - exponent, 0..14 direct, 15 = escape
//   hdr   1 B a 32-value block: base = the block's largest exponent
//   patch 1 B an escaped value: its exponent byte, in value order
//   idx   u32 a tile (512 values on a 10240-long row, the row on a 320-long row): the escapes before the tile
struct Mat {
    const uint8_t* sm = nullptr;
    const uint32_t* off = nullptr;
    const uint8_t* hdr = nullptr;
    const uint8_t* patch = nullptr;
    const uint32_t* idx = nullptr;
};

// The window's HC read (1..8 tokens) from the pack, in the served dispatch's shape: down in launches of <= 4 tokens on the
// fork's 20 x 4 grid of 288 threads, then up at the window's width on 160 blocks of 256. `a` as the served callers fill
// it (verify.cpp gr_read_group: w_inject BF16, or null for the final mixer; w_down / w_up are not read). `scratch` = the
// fork's own scratch (kGrForkScratchFloats floats, zeroed once at allocation). No other scratch, no BF16 matrix.
void read_multi(const FusedGrArgs* a, int n_tok, const Mat& down, const Mat& up, float* scratch, cudaStream_t st);

// kernel handles (attributes / occupancy): down<tt> (tt 1..4), up<t> (t 1..8)
const void* down_fn(int tt);
const void* up_fn(int t);

// (a) the weight round trip of one packed matrix: every value rebuilt with the read's own decoder and lane map (ne0 =
// 10240: the down read's, one warp a 512-value tile; ne0 = 320: the up read's, one warp a row) and compared bitwise with
// the BF16 original; counts added into *out (zero it first, first = ~0)
struct RtOut { unsigned long long bad, esc, first; };
void roundtrip(const Mat& P, const uint16_t* orig, int ne0, int ne1, RtOut* out, cudaStream_t st);

}  // namespace strata::kernels::x8

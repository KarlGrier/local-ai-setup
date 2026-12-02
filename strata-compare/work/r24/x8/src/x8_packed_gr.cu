// x8_packed_gr.cu - r24 X8 (Karl's engine-speed round, 2026-11-13): the served GR_FORK hyper-connection read
// (fused_gr.cu fk::gr_down_split_kernel / fk::gr_up_fork_kernel, STRATA_GR_FORK=1) reading w_down / w_up from X1's
// lossless k=4 exponent-offset pack and rebuilding every BF16 value in registers inside the read: no BF16 matrix is
// written anywhere, no scratch beyond the fork's own. Each kernel is the fork's kernel line for line except the weight
// loads (raw packed chunks) and one decode per chunk before its FMAs; the arithmetic after the rebuild (dot8h's FMA order,
// the xor trees, the slice-partial order, the epilogues) is the fork's, so every output is bitwise the fork's whenever
// the rebuilt weights are bitwise the originals. The inject rows stay BF16 (X1: inject + output_hc stay BF16 in the
// engine) and load exactly as the fork loads them. Also here: the round-trip check kernels, with the same decoder.
#include "x8_format.cuh"

#include <algorithm>
#include <cstdio>
#include <cstdlib>

namespace strata::kernels {
namespace x8 {

// ---- the fork's down kernel, w_down's rows from the pack (parameter order: t0 second, as the fork's)
template <int TT>
__global__ void __launch_bounds__(fk::DTH) down_kernel(GrMulti m, int t0, float* __restrict__ scratch, Mat P) {
    using namespace fk;
    static_assert(TT >= 1 && TT <= DT, "tokens a launch");
    static_assert(DCS == kTileLong && DSTEPS == 2 && D / kTileLong == DS, "a block's slice of a row is one tile of two warp steps");
    __shared__ __align__(16) float4 xs[TT][DNF];
    __shared__ float ssw[TT][DW];
    __shared__ float s_rs[TT][HC];
    __shared__ bool s_last;
    unsigned* ctr = reinterpret_cast<unsigned*>(scratch + SC_CTR);
    float* ssp = scratch + SC_SSP;
    float* part = scratch + SC_PART;
    const int t = threadIdx.x, lane = t & 31, warp = t >> 5;
    const int s = blockIdx.x, g = blockIdx.y;
    const int c = s / DSPC, col0 = s * DCS;
    const bool has_inj = m.a[t0].w_inject != nullptr;
    const int rb0 = g * DRB + warp * DR;
    float4 pr[TT], pb[TT], pw = make_float4(0.0f, 0.0f, 0.0f, 0.0f);
    if (t < DNF) {
        pw = *reinterpret_cast<const float4*>(m.a[t0].w_norm + col0 + 4 * t);
#pragma unroll
        for (int k = 0; k < TT; ++k) {
            const FusedGrArgs& a = m.a[t0 + k];
            pr[k] = *reinterpret_cast<const float4*>(a.R + col0 + 4 * t);
            if (a.apply) pb[k] = *reinterpret_cast<const float4*>(a.bo_prev + col0 - c * N + 4 * t);
        }
    }
    // X8: a w_down row's chunks load raw (decoded in the FMA loop below); an inject row loads as the fork loads it
    uint4 w[DR][DSTEPS];
#pragma unroll
    for (int i = 0; i < DR; ++i) {
        const int rb = rb0 + i;
        if (rb < LR) {
#pragma unroll
            for (int j = 0; j < DSTEPS; ++j) w[i][j] = load(P, (size_t) rb * D + col0 + j * 256 + 8 * lane);
        } else {
            const bool ok = has_inj;
            const uint16_t* base = m.a[t0].w_inject + (size_t) (ok ? rb - LR : 0) * D;
            const uint4* w4 = reinterpret_cast<const uint4*>(base + col0) + lane;
#pragma unroll
            for (int j = 0; j < DSTEPS; ++j) w[i][j] = ok ? __ldg(w4 + j * 32) : make_uint4(0, 0, 0, 0);
        }
    }
#pragma unroll
    for (int k = 0; k < TT; ++k) {
        const FusedGrArgs& a = m.a[t0 + k];
        const float gw = a.apply ? 2.0f * sigmoidf_(a.inj_prev[c] / (float) HC) : 0.0f;
        float sq = 0.0f;
        if (t < DNF) {
            float4 r = pr[k];
            if (a.apply) {
                r.x = fmaf(pb[k].x, gw, r.x); r.y = fmaf(pb[k].y, gw, r.y);
                r.z = fmaf(pb[k].z, gw, r.z); r.w = fmaf(pb[k].w, gw, r.w);
            }
            sq = fmaf(r.x, r.x, sq); sq = fmaf(r.y, r.y, sq); sq = fmaf(r.z, r.z, sq); sq = fmaf(r.w, r.w, sq);
            xs[k][(t & 1) * (DNF / 2) + (t >> 1)] = make_float4(r.x * pw.x, r.y * pw.y, r.z * pw.z, r.w * pw.w);
        }
        sq = warp_sum(sq);
        if (lane == 0) ssw[k][warp] = sq;
    }
    __syncthreads();
    if (t < TT) {
        float sq = 0.0f;
#pragma unroll
        for (int q = 0; q < DW; ++q) sq += ssw[t][q];
        ssp[(g * DS + s) * DT + t] = sq;
    }
    float acc[DR * TT];
#pragma unroll
    for (int e = 0; e < DR * TT; ++e) acc[e] = 0.0f;
#pragma unroll
    for (int j = 0; j < DSTEPS; ++j) {
        float4 x0[TT], x1[TT];
#pragma unroll
        for (int k = 0; k < TT; ++k) { x0[k] = xs[k][j * 32 + lane]; x1[k] = xs[k][DNF / 2 + j * 32 + lane]; }
#pragma unroll
        for (int i = 0; i < DR; ++i) {
            uint4 wd = w[i][j];
            if (rb0 + i < LR) wd = down_chunk(P, wd, rb0 + i, s, j, lane);   // warp-uniform
#pragma unroll
            for (int k = 0; k < TT; ++k) acc[i * TT + k] += dot8h(wd, x0[k], x1[k]);
        }
    }
    auto emit = [=](int vi, float sum) {
        const int i = vi / TT, k = vi - i * TT, rb = rb0 + i;
        if (rb < LR || has_inj) part[(s * DT + k) * NR + rb] = sum;
    };
    reduce_chunks<DR * TT, 0, DR * TT>(acc, lane, emit);
    __threadfence();
    __syncthreads();
    if (t == 0) s_last = atomicAdd(ctr + g, 1u) == (unsigned) (DS - 1);
    __syncthreads();
    if (!s_last) return;
    __threadfence();
    if (t < TT * HC) {
        const int k = t / HC, cc = t - k * HC;
        float sq = 0.0f;
#pragma unroll
        for (int q = 0; q < DSPC; ++q) sq += __ldcg(ssp + (g * DS + cc * DSPC + q) * DT + k);
        s_rs[k][cc] = rsqrtf(sq / (float) N + m.a[t0].eps);
    }
    __syncthreads();
    for (int e = t; e < TT * DRB; e += DTH) {
        const int k = e / DRB, r = e - k * DRB, rb = g * DRB + r;
        if (rb >= LR && !has_inj) continue;
        float y = 0.0f;
#pragma unroll
        for (int cc = 0; cc < HC; ++cc) {
            float p = 0.0f;
#pragma unroll
            for (int q = 0; q < DSPC; ++q) p += __ldcg(part + ((cc * DSPC + q) * DT + k) * NR + rb);
            y = fmaf(s_rs[k][cc], p, y);
        }
        if (rb >= LR) {
            m.a[t0 + k].inject_out[rb - LR] = y;
        } else {
            const float x = y / (float) HC;
            m.a[t0 + k].lo[rb] = x / (1.0f + __expf(-x));
        }
    }
    if (g == 0 && t < TT * HC) m.a[t0 + t / HC].rs[t % HC] = s_rs[t / HC][t % HC];
    if (t == 0) ctr[g] = 0u;
}

// ---- the fork's up kernel, w_up's rows from the pack
template <int TT>
__global__ void __launch_bounds__(THREADS) up_kernel(GrMulti m, Mat P) {
    using namespace fk;
    constexpr int RW = TT <= 4 ? 4 : 2;
    constexpr int NV = pow2_at_least(TT * RW);
    constexpr int LPV = 32 / NV;
    static_assert(LR / 8 - 32 == 8, "a 320-value row: 32 lanes x 8 values, then 8 lanes x 8");
    __shared__ __align__(16) float4 lo4[TT][2][LR / 8];
    __shared__ float gsh[TT][HC][UPM_COLS];
    const int t = threadIdx.x, lane = t & 31, warp = t >> 5;
    const int d0 = blockIdx.x * UPM_COLS;
    for (int i = t; i < TT * LR / 4; i += THREADS) {
        const int k = i / (LR / 4), f = i - k * (LR / 4);
        lo4[k][f & 1][f >> 1] = reinterpret_cast<const float4*>(m.a[k].lo)[f];
    }
    __syncthreads();
    const int vi = xor_scatter_index<NV>(lane);
    const int vq = vi / TT, vk = vi - vq * TT;
    const bool epi = (lane & (LPV - 1)) == 0 && vi < TT * RW;
    for (int r0 = warp * UPM_ROWS; r0 < (warp + 1) * UPM_ROWS; r0 += RW) {
        uint4 wa[RW], wb[RW];
#pragma unroll
        for (int q = 0; q < RW; ++q) {
            const int r = r0 + q, cc = r / UPM_COLS, dd = r - cc * UPM_COLS, i = cc * N + d0 + dd;
            const size_t v = (size_t) i * LR + 8 * lane;   // X8: raw chunks of row i, decoded below
            wa[q] = load(P, v);
            wb[q] = lane < LR / 8 - 32 ? load(P, v + 256) : make_uint4(0, 0, 0, 0);
        }
        const int er = r0 + vq, ec = er / UPM_COLS, edd = er - ec * UPM_COLS, ei = ec * N + d0 + edd;
        float rv = 0.0f, wn = 0.0f, rsc = 0.0f, bo = 0.0f, ip = 0.0f;
        bool apply = false;
        if (epi) {
            const FusedGrArgs& a = m.a[vk];
            rv = a.R[ei];
            wn = a.w_norm[ei];
            rsc = a.rs[ec];
            apply = a.apply;
            if (apply) { bo = a.bo_prev[d0 + edd]; ip = a.inj_prev[ec]; }
        }
#pragma unroll
        for (int q = 0; q < RW; ++q) {
            const int r = r0 + q, cc = r / UPM_COLS, dd = r - cc * UPM_COLS, i = cc * N + d0 + dd;
            up_row(P, wa[q], wb[q], (size_t) i, lane);
        }
        float v[NV];
#pragma unroll
        for (int q = 0; q < RW; ++q)
#pragma unroll
            for (int k = 0; k < TT; ++k) {
                float acc = dot8h(wa[q], lo4[k][0][lane], lo4[k][1][lane]);
                if (lane < LR / 8 - 32) acc += dot8h(wb[q], lo4[k][0][32 + lane], lo4[k][1][32 + lane]);
                v[q * TT + k] = acc;
            }
#pragma unroll
        for (int e = TT * RW; e < NV; ++e) v[e] = 0.0f;
        xor_scatter<NV>(v, lane);
        if (epi) {
            float x = rv;
            if (apply) {
                x = fmaf(bo, 2.0f * sigmoidf_(ip / (float) HC), x);
                m.a[vk].R_out[ei] = x;
            }
            gsh[vk][ec][edd] = x * wn * rsc * sigmoidf_(v[0]);
        }
    }
    __syncthreads();
    for (int i = t; i < TT * UPM_COLS; i += THREADS) {
        const int k = i / UPM_COLS, col = i - k * UPM_COLS;
        float sm = 0.0f;
#pragma unroll
        for (int cc = 0; cc < HC; ++cc) sm += gsh[k][cc][col];
        m.a[k].mixed[d0 + col] = sm / (float) HC;
    }
}

namespace {
// fused_gr_read_multi_slice's argument rules (minus the BF16 w_down / w_up the pack replaces)
GrMulti make_multi(const FusedGrArgs* a, int n_tok, float* scratch) {
    GrMulti m;
    for (int t = 0; t < n_tok; ++t) {
        m.a[t] = a[t];
        const FusedGrArgs& x = a[t];
        if (!x.R || !x.w_norm || !x.lo || !x.rs || !x.mixed || (x.w_inject && !x.inject_out) ||
            (x.apply && (!x.bo_prev || !x.inj_prev || !x.R_out)) || x.w_inject != a[0].w_inject ||
            x.w_norm != a[0].w_norm || x.q8_down || x.q8_up || x.q8_inject) {
            std::fprintf(stderr, "x8::read_multi: invalid arguments for token %d\n", t);
            std::exit(2);
        }
        m.a[t].q8_mixed = nullptr;
    }
    m.xn = scratch;
    m.T = n_tok;
    return m;
}
}  // namespace

void read_multi(const FusedGrArgs* a, int n_tok, const Mat& down, const Mat& up, float* scratch, cudaStream_t st) {
    if (n_tok < 1 || n_tok > kFusedGrMaxT || scratch == nullptr || down.sm == nullptr || up.sm == nullptr) {
        std::fprintf(stderr, "x8::read_multi: invalid arguments (%d tokens)\n", n_tok);
        std::exit(2);
    }
    const GrMulti m = make_multi(a, n_tok, scratch);
    const dim3 grid(fk::DS, fk::DG);
    for (int t0 = 0; t0 < m.T; t0 += fk::DT) {   // fk::launch_fork's loop: <= 4 tokens a down launch
        switch (std::min(fk::DT, m.T - t0)) {
            case 1: down_kernel<1><<<grid, fk::DTH, 0, st>>>(m, t0, scratch, down); break;
            case 2: down_kernel<2><<<grid, fk::DTH, 0, st>>>(m, t0, scratch, down); break;
            case 3: down_kernel<3><<<grid, fk::DTH, 0, st>>>(m, t0, scratch, down); break;
            default: down_kernel<4><<<grid, fk::DTH, 0, st>>>(m, t0, scratch, down); break;
        }
    }
    switch (m.T) {
        case 1: up_kernel<1><<<UPM_BLOCKS, THREADS, 0, st>>>(m, up); break;
        case 2: up_kernel<2><<<UPM_BLOCKS, THREADS, 0, st>>>(m, up); break;
        case 3: up_kernel<3><<<UPM_BLOCKS, THREADS, 0, st>>>(m, up); break;
        case 4: up_kernel<4><<<UPM_BLOCKS, THREADS, 0, st>>>(m, up); break;
        case 5: up_kernel<5><<<UPM_BLOCKS, THREADS, 0, st>>>(m, up); break;
        case 6: up_kernel<6><<<UPM_BLOCKS, THREADS, 0, st>>>(m, up); break;
        case 7: up_kernel<7><<<UPM_BLOCKS, THREADS, 0, st>>>(m, up); break;
        default: up_kernel<8><<<UPM_BLOCKS, THREADS, 0, st>>>(m, up); break;
    }
}

const void* down_fn(int tt) {
    switch (tt) {
        case 1: return (const void*) down_kernel<1>;
        case 2: return (const void*) down_kernel<2>;
        case 3: return (const void*) down_kernel<3>;
        default: return (const void*) down_kernel<4>;
    }
}
const void* up_fn(int t) {
    switch (t) {
        case 1: return (const void*) up_kernel<1>;
        case 2: return (const void*) up_kernel<2>;
        case 3: return (const void*) up_kernel<3>;
        case 4: return (const void*) up_kernel<4>;
        case 5: return (const void*) up_kernel<5>;
        case 6: return (const void*) up_kernel<6>;
        case 7: return (const void*) up_kernel<7>;
        default: return (const void*) up_kernel<8>;
    }
}

// ---- (a) the round trip: the reads' decoder and lane maps over every value of one matrix
namespace {
__device__ __forceinline__ unsigned diff16(const uint4 a, const uint4 b, unsigned& first_m) {
    const uint32_t x[4] = {a.x ^ b.x, a.y ^ b.y, a.z ^ b.z, a.w ^ b.w};
    unsigned n = 0;
    first_m = 8;
#pragma unroll
    for (int p = 0; p < 4; ++p) {
        if ((x[p] & 0xFFFFu) != 0u) { ++n; if (first_m == 8) first_m = 2 * p; }
        if ((x[p] >> 16) != 0u) { ++n; if (first_m == 8) first_m = 2 * p + 1; }
    }
    return n;
}

__device__ void rt_flush(RtOut* out, unsigned bad, unsigned esc, unsigned long long first) {
    const unsigned b = __reduce_add_sync(kFull, bad), e = __reduce_add_sync(kFull, esc);
    if (first != ~0ull) atomicMin(&out->first, first);
    if ((threadIdx.x & 31) == 0) { atomicAdd(&out->bad, (unsigned long long) b); atomicAdd(&out->esc, (unsigned long long) e); }
}

// one warp a 512-value tile (row rb, slice s) of a 10240-long-row matrix: the down read's lane map and decoder
__global__ void __launch_bounds__(256) rt_long_kernel(Mat P, const uint16_t* __restrict__ orig, int rows, RtOut* out) {
    constexpr int kSlices = D / kTileLong;
    const int lane = threadIdx.x & 31;
    const long long tile = (long long) blockIdx.x * (blockDim.x >> 5) + (threadIdx.x >> 5);
    if (tile >= (long long) rows * kSlices) return;   // a whole warp
    const int rb = (int) (tile / kSlices), s = (int) (tile % kSlices);
    unsigned bad = 0, esc = 0;
    unsigned long long first = ~0ull;
#pragma unroll
    for (int j = 0; j < 2; ++j) {
        const size_t v = (size_t) rb * D + (size_t) s * kTileLong + j * 256 + 8 * lane;
        const uint4 r = load(P, v);
        esc += __popc(esc_bits(r.z));
        const uint4 w = down_chunk(P, r, rb, s, j, lane);
        unsigned fm;
        const unsigned nb = diff16(w, __ldg(reinterpret_cast<const uint4*>(orig + v)), fm);
        if (nb != 0u && first == ~0ull) first = v + fm;
        bad += nb;
    }
    rt_flush(out, bad, esc, first);
}

// one warp a 320-long row: the up read's lane map and decoder
__global__ void __launch_bounds__(256) rt_short_kernel(Mat P, const uint16_t* __restrict__ orig, int rows, RtOut* out) {
    const int lane = threadIdx.x & 31;
    const long long row = (long long) blockIdx.x * (blockDim.x >> 5) + (threadIdx.x >> 5);
    if (row >= rows) return;
    const size_t v = (size_t) row * LR + 8 * lane;
    uint4 a = load(P, v), b = lane < 8 ? load(P, v + 256) : make_uint4(0, 0, 0, 0);
    const unsigned esc = __popc(esc_bits(a.z)) + __popc(esc_bits(b.z));
    up_row(P, a, b, (size_t) row, lane);
    unsigned fm, bad = 0;
    unsigned long long first = ~0ull;
    unsigned nb = diff16(a, __ldg(reinterpret_cast<const uint4*>(orig + v)), fm);
    if (nb != 0u) first = v + fm;
    bad += nb;
    if (lane < 8) {
        nb = diff16(b, __ldg(reinterpret_cast<const uint4*>(orig + v + 256)), fm);
        if (nb != 0u && first == ~0ull) first = v + 256 + fm;
        bad += nb;
    }
    rt_flush(out, bad, esc, first);
}
}  // namespace

void roundtrip(const Mat& P, const uint16_t* orig, int ne0, int ne1, RtOut* out, cudaStream_t st) {
    if (ne0 == D) {
        const long long tiles = (long long) ne1 * (D / kTileLong);
        rt_long_kernel<<<(unsigned) ((tiles + 7) / 8), 256, 0, st>>>(P, orig, ne1, out);
    } else if (ne0 == LR) {
        rt_short_kernel<<<(unsigned) ((ne1 + 7) / 8), 256, 0, st>>>(P, orig, ne1, out);
    } else {
        std::fprintf(stderr, "x8::roundtrip: row length %d not handled\n", ne0);
        std::exit(2);
    }
}

}  // namespace x8
}  // namespace strata::kernels

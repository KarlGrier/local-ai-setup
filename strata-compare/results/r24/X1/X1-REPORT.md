# X1 - BF16 hyper-connection packing feasibility (desk, 2026-11-13)

**Grade: SCREEN PASS.** The net saving is 19.7 % of the 1.19 GiB at 4 offset bits (24.4 % at 3), above the ~15 % kill line.
The BF16 originals do not have to stay in VRAM during decode: upstream's own single-GPU `STRATA_HC_Q8` path already runs
without them. The one-page proposal is at the end. X8 may now run in the first suitable gap (the plan's exception).

## What was read

- The tensor table came from the GGUF header, read with the repo's own reader (`strata-r23afetch/tools/gguf_reader.py`,
  imported read-only). Each BF16 HC tensor's bytes were read once, in file order, with `os.pread` through
  `work/r23/nogap-run.sh` (nice 19; MemAvailable was 91.7 GB at the start). Each range was dropped from the page cache
  right after its read (`posix_fadvise DONTNEED` on exactly that range). The scan took 108 s.
- **One extra read:** the pack's `dense.bin` copy of each tensor was read the same way (and dropped the same way), so its
  bytes could be compared with the GGUF's. That is 1.28 GB more than "read once", spent to prove the layout claim below.
- Files:
  - `x1_scan.py`: the scan and the codec, with an encode -> bit-pack -> decode round trip on every tensor.
  - `scan.json`: the per-tensor results.
  - `x1_summary.py` / `summary.txt`: the aggregates.
  - `x1_net.py` / `net.txt`: the net-saving scenarios.
  - `scan.log`: the nogap-run log.
- Housekeeping: the import left `strata-r23afetch/tools/__pycache__/gguf_reader.cpython-312.pyc` (untracked and
  gitignored; the directory was new). I removed it. `git status` is clean.

## The tensors and their physical layout

| role | tensors | shape [ne0, ne1] | bytes |
|---|---|---|---|
| `blk.*.hc_{attn,ffn}_down` | 96 | [10240, 320] | 629,145,600 |
| `blk.*.hc_{attn,ffn}_up` | 96 | [320, 10240] | 629,145,600 |
| `blk.*.hc_{attn,ffn}_inject` | 96 | [10240, 4] | 7,864,320 |
| `output_hc_down` / `output_hc_up` | 2 | as above | 13,107,200 |
| **total BF16** | **290** | | **1,279,262,720 B = 1.1914 GiB** (639.6 M values, 19,988,480 blocks of 32) |
| (F32 norms, not packable here) | 97 | [10240] | 3,973,120 |

- **The layout the kernels read is the GGUF's.** `dense.bin` holds all 290 tensors byte-identical to the GGUF (290 of
  290 compared). `iq_pack.py` writes BF16 as-is (index kind 4), and `WeightTable::load` copies kind-4 rows verbatim into
  the arena (`weights.cpp:213-216`, `Conv::Copy`).
- `gr.cu:13-23` reads both matrices "exactly as the manifest stores them" (ne0 contiguous). GR_FORK's down kernel loads
  `uint4` (8 values) per lane in 512-column slices (`fused_gr.cu:2389-2420`), and its up kernel reads each 320-value row
  once.
- So the scan's blocks are 32 consecutive values along ne0. That is the order X8 would read.

## Exponent statistics (all 290 tensors)

- **No special values:** 0 zeros, 0 subnormals, 0 inf/nan.
- **The exponent byte:** 41 distinct values (89..130). Its global Shannon entropy is 2.84 bits (DFloat11-style i.i.d.
  bound), and the most common exponents are 122 (25.5 %), 121 (21.4 %) and 123 (17.9 %).
- **Per-block spread** (max - min exponent):
  - mean 7.25;
  - <= 6 in 39.3 % of blocks;
  - <= 14 in 99.59 %;
  - maximum 35.
- **Distinct exponents per block:** 7 in 35 % of blocks, 8 in 26 %, 6 in 21 %.

## Packed size

The codec is planar per tensor:

| plane | size |
|---|---|
| sign + 7 mantissa bits | 1 B / value, verbatim |
| exponent offset d = base - e | k bits / value; codes 0..2^k-2 direct, code 2^k-1 = escape |
| base exponent | 1 B / block |
| patch | 1 B per escaped value (its exponent byte, located by a prefix count of escape codes) |
| patch-offset index | one u32 per tile (512 values on 10240 rows, the row on 320 rows) |

Every plane is padded to 256 B. The round trip (encode, bit-pack, decode, compare) was **bit-exact on all 290 tensors**
for every variant.

| variant | escapes (values / blocks with one / max per block) | packed bytes | % of BF16 | bits/value | gross saving |
|---|---|---|---|---|---|
| k=3, best window | 2.92 % / 60.7 % / 16 | 924,715,520 | 72.29 % | 11.57 | 0.330 GiB (27.7 %) |
| k=3, max-anchored | 3.25 % / 60.7 % / 31 | 926,838,528 | 72.45 % | 11.59 | 0.328 GiB (27.6 %) |
| **k=4** (best = max) | **0.013 % / 0.41 % / 3** (max 4 per tile) | **986,071,808** | **77.08 %** | **12.33** | **0.273 GiB (22.9 %)** |

The plane bytes for k=4 are:

| plane | bytes |
|---|---|
| sign/mantissa | 639,631,360 |
| offsets | 319,815,680 |
| headers | 19,988,480 |
| patches | 81,614 |
| index | 6,487,040 |
| padding | 67,634 |

The worst tensor is `blk.0.hc_ffn_down`: 5.6 % escapes at k=3, 0.026 % at k=4.

## Resident copies today (served daily: P028x on the fetch build, f381bfdf5)

| copy | where | bytes | read by |
|---|---|---|---|
| the 290 BF16 rows | CUDA0 VRAM, inside the pack arena (one `cudaMalloc` of the compacted pool, 64 B alignment; log: "1466 MiB of weights loaded") | 1,279,262,720 | **Decode:** `Verifier` `gr_read_group` -> `fused_gr_read_multi` -> GR_FORK (`verify.cpp:1475-1499`): down + inject once per <= 4-token launch, up once per window. The final mixer reads `output_hc_*` once per window (`verify.cpp:2415-2465`). The single-token `block_layer` / `lm_head_mix` (`layer.cpp:1380-1395`, `1520-1570`) read them too. **Prefill:** the BF16 GEMMs and HC_UPMIX's up+mix kernel (`prefill.cpp:3741-3820`, `6796-6825`) |
| F32 norms | CUDA0 arena | 3,973,120 | decode + prefill |
| Q8_0 copy (`hc_q8`, STRATA_HC_Q8) | none: off on CUDA (`native_dense.cpp:46-84`), and the GGUF has no Q8 HC tensors | 0 | - |
| int8 copy (`q8_scale`, STRATA_HC_REQ8) | none (unset) | 0 | - |
| `hc_bf16_view` scratches | not allocated (only with HC_Q8) | 0 | - |
| CUDA1 (4060 Ti) | none: it holds the 3,300 expert blobs only. There is no `--layer-split`, so `multi_gpu` is false (`generate.cpp:3600`) | 0 | - |
| the MTP draft layer's own HC (`mtp/rt/dense.bin`: three down/up pairs and two injects) | CUDA0, inside the MTP's 111 MiB of dense weights | 39.5 MB | drafting only. These are separate weights, not the GGUF's 290, and outside X1 |
| host staging | pinned 8 + 16 MiB during load, freed after | 0 persistent | load |
| host page cache of `dense.bin` | clean, reclaimable file pages (`advise_willneed` at load) | not held by the engine | load |
| the GGUF's HC ranges | never read by the served engine (it loads `dense.bin`) | 0 | - |

**Must the originals stay in VRAM during decode? No.** Upstream already removes them on one GPU under `STRATA_HC_Q8`:

- `NativeDense::add_hc_skip` takes the 192 down/up rows out of the arena (`generate.cpp:4435-4436`, `!multi_gpu`), and
  `native_dense.cpp:431-466` builds the compressed copy from the pack on the host.
- Prefill rebuilds each matrix into a scratch through `NativeDense::hc_bf16_view` (`native_dense.cpp:540-552`, called at
  `prefill.cpp:3749-3753` and `6807-6808`, released at `3819-3820`).
- The verify read takes the compressed copy directly (`a.q8_down` / `q8_up`, `verify.cpp:1483`;
  `fused_gr.cu:2626` `launch_q8`).

A lossless codec can reuse this plumbing as it stands. Prefill then gets bit-identical BF16, and decode needs X8's fused
read in place of `launch_q8`. The inject rows and the final mixer stay BF16, as upstream keeps them. `lm_head_mix`
reads `wd->data` directly, so `output_hc` must stay BF16 unless that reader changes.

**Temporary BF16 for prefill:**

- **Scratch (persistent, not a peak):** `hc_bf16_view` uses 2 classes x 2 slots x one matrix. Each is its own
  `cudaMalloc` of 6,553,600 B, granule-rounded to 8 MiB, so 32 MiB in all, allocated at load (never at first use, for
  graph capture). There is no further peak: the rebuild runs per layer half into 2 slots.
- **Rebuild time (an estimate, not measured):** 192 matrices x (read ~5.05 MB packed + write 6.55 MB) = 2.2 GB of
  traffic plus 192 launches, about 3-4 ms per batched prompt call. That is about 1 % of the batched path's ~300 ms floor
  per call (`generate.cpp:15094-15098`) and about 0.1 % of a 16K chunk. Short prompt parts (<= 64 tokens, `--short-read`)
  go through the verify windows, i.e. X8's read, and need no rebuild.

## Net persistent decode VRAM freed

The case is a pooled allocation: one buffer for every packed plane, rounded once to 2 MiB.

| set packed (BF16 bytes) | k | net, 32 MiB of view scratch | % of the 1.1914 GiB | main-GPU slots (2.05 MB each) | net, prompt-class scratch only (16 MiB) |
|---|---|---|---|---|---|
| 192 down/up (1,258,291,200) | 4 | **0.2344 GiB** | **19.7 %** | ~123 (+2.7 % of 4,585) | 0.2500 GiB (21.0 %) |
| 192 down/up | 3 | 0.2910 GiB | 24.4 % | ~152 (+3.3 %) | 0.3066 GiB (25.7 %) |
| all 290 | 4 / 3 | 0.2383 / 0.2969 GiB | 20.0 / 24.9 % | 125 / 156 | 21.3 / 26.2 % |

**Allocation trap:** with one `cudaMalloc` per matrix, as upstream's HC_Q8 does (`native_dense.cpp:445`), each 5.04 MB
packed matrix is backed by 6 MiB of 2 MiB granules (`native_dense.cpp:28-38`). The net then falls to **1.3 %**. The
packed planes must share one allocation, or live inside the arena.

The freed VRAM reaches the expert cache by itself: `--expert-cache auto` sizes from the free VRAM after the arena.

---

## One-page proposal (SCREEN PASS -> X8)

**Measured:**
- The sizes are exact counts, with no sampling error: k=4 packs to 77.08 % of BF16 (net 19.7 % = 0.234 GiB, ~123
  slots); k=3 to 72.29 % (net 24.4 % = 0.291 GiB, ~152 slots).
- The round trip is bit-exact on all 290 tensors.

**Recommendation: k=4.**
- Escapes are rare: 0.41 % of blocks, at most 3 per block. The patch path stays cold.
- A lane's 8 offsets fill one 32-bit word, which matches GR_FORK's 8-values-per-lane `uint4` loads.
- k=3 frees ~29 more slots, but 61 % of its blocks need a patch lookup, and its 24-bit-per-lane offsets are not aligned.

**Expected gain (assumptions, not measurements):**
- **Bandwidth:** HC bytes per decode window are about 1.26-1.52 GB. The lower end assumes no down re-read; the upper
  assumes 40 % of windows over 4 tokens, and part of it may hit the 64 MB L2. At ~0.8-0.9 TB/s that is 1.4-1.9 ms of the
  21.71 ms window. k=4 removes 22.9 % of those bytes, so at most ~0.3-0.43 ms per window (1.4-2.0 %), and only if the
  read is bandwidth-bound and unpacking is free.
- **Slots:** +123 slots (+2.7 %). The one measured slot A/B (C*18, 10-16: +108 slots, decode hit 73.9 -> 75.3 %, decode
  screen +1.6 %, full screen +1.1 %) suggests about +1-1.5 %.
- **Together:** about +1-3 % decode, plausibly less. The unpack cost could take all of the bandwidth part.
- X5's memory-clock read-out would say whether GPU memory traffic matters at all.

**Implementation and exactness risks:**
1. X8's read must keep GR_FORK's arithmetic exactly: the same `dot8h` fmaf order, the same xor-tree and slice-partial
   order. Reconstructing identical BF16 bits in registers and then running the same sequence gives identical outputs;
   anything else is a rounding change.
2. Register pressure: the down kernel already holds `w[9][2]` `uint4` per thread. Offset words, block headers and a
   patch prefix add more, so occupancy can drop.
3. Every decode reader of the down/up rows has to move to the packed read: the `gr_read_group` (which reads
   `wd->data`), the T > 4 launches of 4, and, if used, the 12-wide lookup windows. The single-token `block_layer` path
   would otherwise rebuild every matrix every token through `hc_bf16_view` class 1. It is not on the serve hot path
   (decode runs through the Verifier windows), but X8 should confirm that with a counter.
4. Keep `output_hc_*` and the inject rows BF16. Keep `STRATA_HC_PERSIST` and HC_Q8 off.
5. One pooled allocation (see the trap above). The scratches are allocated at load, as upstream does.

**Smallest next step:** X8 as the plan defines it (pre-approved if X1 passes). It needs a standalone fused k=4 down/up read
compared with the served GR_FORK read at widths 1-8:
- weight round-trip equality and output equality at every width and shape;
- timing that includes indexing, patches, scratch, registers and occupancy.

Wiring the codec into the engine (the loader, the skip set, the verify read) is past that and needs Karl's OK.

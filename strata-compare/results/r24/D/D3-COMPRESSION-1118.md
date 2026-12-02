# D3: lossless compression of the expert bytes, on real samples (desk, 2026-11-18)

**Question (Astra #9, Pro audit section 6):** can the quantized expert bytes be compressed offline, losslessly, and
rebuilt exactly before use? Does that help Qwen4 fit, and does it make today's daily faster?

**Answer:**
- **The bytes barely compress.** On 400 real blobs, zstd -19 saves 1.2 %. A field-aware zstd saves 2.7 %. The
  order-0 entropy bound (what a perfect GPU ANS coder could reach) saves 4.2 %.
- **Qwen4 fit:** at most 2.1 GB on today's 50.3 GB expert set, and only if every expert were kept compressed. Today's
  design must keep nearly all of them raw, so the realistic RAM saving today is about 0 GB.
- **Faster today: KILL.** On the CPU path, decoding costs 1.45 times the pool's whole current work. On the PCIe path,
  the saving is at most 0.22 ms of link time per window, and that copy is already off the critical path. With an ideal
  share controller (none exists) the ceiling is +0.07 %. The Phase C bar is +3 %.

Nothing ran on the GPU. No engine, server or gap script ran, and no request went to 8080. Every CPU job was single
threaded under `work/r23/nogap-run.sh` (nice 19). Total CPU time was about 20 minutes. MemAvailable stayed above 89 GB.

Labels used below:
- **measured:** measured here on the 400 sampled blobs, on this PC's CPU.
- **from logs:** read from gap FE's englogs (FB1-4) or earlier r24 notes.
- **derived:** arithmetic on the numbers above.
- **literature:** published by others, not measured here, with the source.

## 1. What the engine moves

**Where the expert bytes are (read from the code and the pack files):**
- The bytes live in GGUF shard 1, in the tensors `blk.N.ffn_{gate,up,down}_exps.weight`. The engine reads them in
  place. The r20a pack has no `experts.bin`: its `native_experts.txt` gives each layer's types and absolute offsets.
  `FileExpertSource` in `include/strata/core/expert_source.hpp` assembles a blob from the three role slices.
- The pack's `dense.bin` (1.54 GB) holds the non-expert weights. Shard 2 holds the PLE. Neither holds experts.
- **A blob** is one expert's `[gate rows | up rows | down rows]`. It is 1.51-2.66 MB, mean 2.046 MB. The whole set is
  48 x 512 = 24,576 blobs, 50.29 GB.
- I checked every tensor's offset, type and slice size against `native_experts.txt`. All matched.

**Formats in the served model (from the GGUF header; block layouts from `third_party/ggml/ggml-common.h`):**

| role | type | layers | GB (all 512 experts) | block | fields per block |
|---|---|---|---|---|---|
| down | IQ4_NL | 39 | 18.40 | 32 w, 18 B | fp16 d + 16 B of 4-bit codes |
| down | Q2_0 (type 42) | 9 | 2.12 | 64 w, 18 B | fp16 d + 16 B of 2-bit codes |
| gate, up | IQ3_XXS | 17 | 2 x 5.46 | 256 w, 98 B | fp16 d, 64 B grid indices, 32 B signs + 4-bit scales |
| gate, up | IQ2_S | 20 | 2 x 5.37 | 256 w, 82 B | fp16 d, 32 B grid, 32 B signs, 8 B qh, 8 B 4-bit scales |
| gate, up | IQ3_S | 10 | 2 x 3.60 | 256 w, 110 B | fp16 d, 64 B qs, 8 B qh, 32 B signs, 4 B 4-bit scales |
| gate, up | IQ4_XS | 1 (layer 47) | 2 x 0.45 | 256 w, 136 B | fp16 d, 2+4 B scales, 128 B 4-bit codes |

**Where blobs sit when serving (from FB1's start lines):**
- All 24,576 blobs sit in the host arena (registered pinned memory, read through the file cache).
- 7,767 also sit in VRAM slots: 4,467 on CUDA0 and 3,300 on CUDA1.

**One decode window (from logs; FB1-4, 9,832 windows; `fe-window-arith.txt`):**
- The window is 20.79 ms. It carries 3.42 tokens.
- **CPU pool:** 194.3 missed blobs, 395.9 MB per window, read at 54.80 GB/s. The pool is busy 7.22 ms per window
  (34.7 % of decode), on 16 threads (15 workers and the host).
- **PCIe share:** 87.7 blobs, 178.5 MB per window, 31.1 % of the misses. A copy kernel moves them at about 34 GB/s.
  The link's copy-engine probe is 57.8 GB/s. 94-98 % of them land directly in VRAM slots (STRATA_ADAPT_FETCH=2).

## 2. The sample

- **400 blobs, 828 MB (measured).** 8 random experts per layer (seed 1118) in all 48 layers. Layer 47, the only
  IQ4_XS layer, got 24.
- All three roles and all six formats are covered.
- 131 of the blobs sit in VRAM at start (by the profile's order) and 269 do not.
- Each slice was read with `os.pread` at its offset. No model file was loaded whole.
- The index (layer, expert, profile rank, types, absolute offsets, sizes) is in `sample-index.tsv`.

## 3. Compressibility (measured)

**Each blob compressed on its own (the ~2 MB unit), ratio = original / compressed:**

| layer combo (gate-up / down) | blobs | zstd -1 | zstd -3 | zstd -9 | zstd -19 | xz -6 / -9e | zlib -9 | bz2 -9 | lzma 9e | field-split, zstd -19 | per field, zstd -19 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| IQ3_XXS / IQ4_NL | 112 | 1.0080 | 1.0080 | 1.0080 | 1.0110 | 1.0047 | 1.0093 | 0.9971 | 1.0047 | 1.0193 | 1.0228 |
| IQ2_S / IQ4_NL | 120 | 1.0092 | 1.0092 | 1.0092 | 1.0090 | 1.0050 | 1.0078 | 0.9966 | 1.0050 | 1.0197 | 1.0270 |
| IQ3_S / IQ4_NL | 72 | 1.0076 | 1.0076 | 1.0076 | 1.0075 | 1.0044 | 1.0067 | 0.9962 | 1.0044 | 1.0171 | 1.0235 |
| IQ4_XS / IQ4_NL | 24 | 1.0102 | 1.0102 | 1.0102 | 1.0128 | 1.0094 | 1.0149 | 0.9999 | 1.0094 | 1.0243 | 1.0260 |
| IQ2_S / Q2_0 | 40 | 1.0262 | 1.0262 | 1.0262 | 1.0261 | 1.0232 | 1.0241 | 1.0038 | 1.0232 | 1.0432 | 1.0530 |
| IQ3_XXS / Q2_0 | 24 | 1.0217 | 1.0217 | 1.0217 | 1.0255 | 1.0202 | 1.0234 | 1.0015 | 1.0202 | 1.0396 | 1.0423 |
| IQ3_S / Q2_0 | 8 | 1.0195 | 1.0195 | 1.0195 | 1.0202 | 1.0186 | 1.0193 | 0.9999 | 1.0186 | 1.0348 | 1.0423 |
| **all 400** | 400 | 1.0106 | 1.0106 | 1.0106 | **1.0118** | 1.0074 | 1.0107 | 0.9977 | 1.0074 | 1.0223 | **1.0279** |
| in VRAM at start | 131 | 1.0108 | | | 1.0119 | 1.0075 | | | | | 1.0287 |
| not in VRAM | 269 | 1.0105 | | | 1.0118 | 1.0074 | | | | | 1.0275 |

- **Field-split** gathers each block field into its own stream inside the blob (all fp16 d of the gate slice, then all
  grid bytes, and so on) before compressing. **Per field** compresses each of those streams on its own.
- Every compressed form was decompressed again and matched the original byte for byte.
- Hot and cold experts compress the same.
- Layer bands differ by about 0.4 points (zstd -19: 1.0130 / 1.0138 / 1.0097 / 1.0112 for layers 0-11 / 12-23 /
  24-35 / 36-47). The order-0 bounds per band match the per-type bounds within 0.004 (`summary.txt`).
- **At rest, one stream with no random access** (the 244 MB IQ3_XXS/IQ4_NL group): zstd -19 --long=27 gives 1.0110,
  the same as per blob, and xz -9e gives 1.0047. There is no redundancy across experts to find.

**The order-0 entropy bound per field (measured symbol counts, one static table per role and type):**

| role / type | code bytes: bits per byte (raw 8) | code ratio | scale bytes: share | scale ratio | slice ratio, entropy | slice ratio, byte Huffman |
|---|---|---|---|---|---|---|
| down / IQ4_NL | 7.82 (nibbles: 7.82) | 1.023 | 11.1 % (d: 11.4 of 16 bits) | 1.40 | **1.0548** | 1.0506 |
| down / Q2_0 | 7.22 (2-bit codes 28/41/24/7 %) | 1.109 | 11.1 % (d: 11.1 of 16 bits) | 1.44 | **1.1381** | 1.1323 |
| gate / IQ3_XXS | grid 7.79; signs 7.00 of 7 bits | 1.018 | 6.1 % (d 10.1 bits; scales 3.33 of 4) | 1.31 | 1.0322 | 1.0218 |
| gate / IQ2_S | grid 7.87; signs 8.00; qh 7.72 | 1.011 | 12.2 % (d 10.1 bits; scales 6.8 of 8 per byte) | 1.24 | 1.0343 | 1.0319 |
| gate / IQ3_S | qs 7.88; signs 8.00; qh 7.63 | 1.013 | 5.5 % (d 9.9 bits; scales 6.4 of 8) | 1.36 | 1.0271 | 1.0241 |
| gate / IQ4_XS | 7.82 | 1.024 | 5.9 % (d 8.0 bits) | 1.29 | 1.0364 | 1.0320 |

Up matches gate within 0.001. The full field table is in `entropy.json`. Per-layer tables instead of one table per
type gain less than 0.0004.

**Whole expert set (derived: sample ratios applied per layer to all 512 experts):**

| method | ratio | compressed | saved | MB saved per GB of expert bytes |
|---|---|---|---|---|
| zstd -19, per blob (measured coder) | 1.0117 | 49.71 GB | 0.58 GB | 11.6 |
| zstd -19, per field stream (measured coder) | 1.0280 | 48.92 GB | 1.37 GB | 27.2 |
| byte-Huffman bound per field | 1.0392 | 48.39 GB | 1.90 GB | 37.7 |
| **order-0 entropy bound per field (GPU ANS ideal)** | **1.0443** | 48.16 GB | **2.13 GB** | 42.4 |

**Why so little:**
- The IQ codes already use nearly their full code space. Grid indices carry 7.8-7.9 bits per byte. Sign bytes carry
  exactly 8.0. The IQ4_NL nibbles carry 3.91 of 4 bits.
- Only the block scales compress well. The fp16 d values carry 8-11.4 of 16 bits, and the 4-bit sub-scales 3.2-3.4
  of 4 (IQ4_XS's 3.9). But the scales are only 9.4 % of the bytes (4.71 GB). They give 56 % of the bound's saving.
- The one real exception is Q2_0 (x1.14 at the bound): its 2-bit codes are skewed. It is only 4 % of the expert bytes.
- This agrees with Colibri #594 (literature, below). There, an E8/IQ3 container stayed at 99.1 % under zlib, while
  plain int4 saved 22-26 %.

## 4. Decompression throughput on the CPU (measured, single thread, `zstd -b`, in memory, chunk = one blob or slice)

| data | ratio | decompression, GB/s of output |
|---|---|---|
| down slices, IQ4_NL / Q2_0: zstd really entropy-codes these (Huffman literals) | 1.020 / 1.091 | **2.31-2.42** |
| gate slices, IQ3_XXS / IQ2_S / IQ3_S: zstd stores them raw (ratio 1.000) | 1.000 | 25-31 (a memcpy) |
| whole blobs, levels 1-9 (groups of 41-244 MB; the 15 MB group, which fits in L3: 9.6) | 1.008-1.026 | 4.3-6.6 |
| whole blobs, level 19 | 1.007-1.026 | 2.3-5.3 |
| field-split blobs (IQ3_XXS/IQ4_NL group) | 1.017-1.019 | 3.5-3.6 |
| Python zlib / lzma / bz2 (per blob) | 1.011 / 1.007 / 0.998 | 0.55 / 0.060 / 0.032 |

- Compression runs at 0.8-1.7 GB/s at zstd -1 and 31-45 MB/s at -19.
- **The useful number is 2.36 GB/s per core.** Fast rates only occur where nothing is saved. The rate is the same on
  a 302 MB and a 33 MB input, so the decoder's compute sets it, not memory.
- **Against the pool:** the pool consumes 54.8 GB/s, which is 3.4 GB/s per thread. Decoding at 2.36 GB/s per core
  would take 23 cores to keep up; the box has 16.
- **Against the link:** keeping up with the 34 GB/s SM copy would take 14 cores. CPU decoding before the copy also
  defeats the purpose, because the link would then carry raw bytes.
- Colibri's CPU rANS (literature) was slower still: 63-69 MB/s per core in a microbenchmark, and 8.73 GB/s on 32
  threads batched.

## 5. GPU decompression (literature only; nothing ran on the GPU here)

- **DietGPU README** (github.com/facebookresearch/dietgpu): its byte rANS codec runs at "around 250-410 GB/s for
  reasonable data sizes on an A100". It is "not worth using ... unless one has at least 512 KiB of data or so".
- **Colibri issue #594** (github.com/JustVugg/colibri/issues/594), RTX 5090, DietGPU ANS:
  - about 700 GiB/s GPU-only on an 18 MiB archive, and 0.018-0.023 ms per 18 MiB expert in pointer batches;
  - plain int4 experts saved 22.6-26.2 %, which gave +4.5 % median decode after earlier +8-15 % claims were
    withdrawn;
  - an E8/IQ3 container was 99.1 % of its size under zlib;
  - a fused decode-plus-matvec ran at 0.047-0.049 ms against 0.013-0.014 ms raw.
- **NVIDIA blog, 2026-04-09** ("Cut Checkpoint Costs with About 30 Lines of Python and NVIDIA nvCOMP"):
  - ANS on SMs at about 265 GB/s on BF16 data;
  - the hardware Decompression Engine up to 280 GB/s for LZ4 / Snappy / Deflate.
  - Both are datacenter Blackwell numbers. I do not assume either for the 5080.
- **Scaling to the 5080 (derived, rough):** I scaled the 5090 figure by vendor-spec memory bandwidth (960 vs 1,792
  GB/s). That gives about 400 GB/s, about 5 µs per 2.04 MB expert, and 0.44 ms per window for the PCIe share's 178.5
  MB. At the A100 / Blackwell-SM rates (250-265 GB/s) it is 0.67-0.71 ms per window.

## 6. (a) Does it help Qwen4 fit? (keep apart from speed)

**At the measured ratios, on today's 50.29 GB expert set:**
- zstd per blob would save 0.58 GB (11.6 MB per GB);
- zstd per field stream would save 1.37 GB (27 MB per GB);
- the ANS bound would save 2.13 GB (42 MB per GB).

**These savings only count for experts kept compressed at rest. What has to stay raw:**
- **The VRAM slots** (7,767 experts, 14.7 GiB): the kernels read raw blocks.
- **Every host blob the CPU pool might compute from.** Which misses the pool takes and which go to PCIe changes every
  window. So every non-resident expert must stay raw in the arena, or be decoded on the CPU at 2.36 GB/s per core
  (section 7).
- **The pinned blobs the PCIe share copies from**, unless the GPU decodes them. Even then, a blob that can also be a
  CPU miss needs a raw copy too. That costs RAM instead of saving it.
- dense.bin, the PLE and the MTP head were not measured. They stay as they are.

**So in today's design the RAM saving is about 0 GB.** It only becomes non-zero for:
- **Disk / an SSD tier:** at most 2.1 GB, and 1-4 % fewer bytes read per spilled expert.
- **A static set of cold experts that only the GPU ever computes:** about 0.04 GB saved per GB of such experts. Freeing
  1 GB of RAM would take about 24 GB kept compressed at the bound, or 87 GB with zstd.

**For scale:** Astra's #10 (exclusive residency) frees 6.21 GiB with the helper's static set alone. That is about three
times this item's best case for the whole expert set.

**If Qwen4 uses the same IQ mix, scale by its expert bytes at 12-42 MB per GB.** If it uses a plain-int4-style format
instead, Colibri's 22-26 % suggests a different answer. Then re-run these scripts on its real files (about 30 minutes
of single-thread CPU).

## 7. (b) Does it make today's model faster?

**CPU-executed experts (derived from the measured ratio and decode speed; numbers per window):**
- **Saved:** at the best ratio (the 1.0443 bound), the pool would read 16.8 MB less DRAM. At 54.8 GB/s that is 0.31
  ms, but only if the pool were purely DRAM bound. It runs at 70-79 % of its measured DRAM limit (PHASE-C-GO-NOGO-1117),
  so the real saving is smaller.
- **Cost:** decoding the pool's 395.9 MB at 2.36 GB/s per core takes 167.6 core-ms. The pool's whole current work is
  115.6 thread-ms, so decoding alone is 1.45 times that. Spread over the same 16 threads, it adds 10.5 ms per window,
  on the side that already bounds the window.
- **Net:** the window grows from 20.8 to about 31 ms, about 32 % less throughput.
- **Scratch:** decoding whole blobs into a DRAM buffer and reading it back adds 792 MB of DRAM traffic per window
  (14.5 ms at the pool's rate), on top of the decode. Avoiding that needs L2-sized independently decodable chunks. It
  does not fix the decode cost.
- Astra already said to keep CPU experts on the normal path. The numbers confirm it.

**PCIe transport tier (derived; the GPU decode cost is literature):**

| | zstd per blob 1.0117 | zstd per field 1.0280 | ANS bound 1.0443 |
|---|---|---|---|
| link bytes saved per window | 2.1 MB | 4.9 MB | 7.6 MB |
| link time saved at the 33.8 GB/s SM copy | 0.061 ms | 0.144 ms | **0.224 ms (1.1 % of the window)** |
| the same at the 57.8 GB/s probe rate | 0.036 ms | 0.084 ms | 0.131 ms |
| GPU decode of 178.5 MB (literature rates scaled to the 5080) | 0.44-0.71 ms | 0.44-0.71 ms | 0.44-0.71 ms |

- **The saved link time does not shorten the window.** In FE's base arm the GPU already waits 15.4 µs per layer-step
  for the CPU rows. With the copy hidden (FE) it waits 22.9-28.0 µs (COPY-ENGINE-DESK-1118). A shorter copy only
  lengthens that wait. The direct gain is 0.
- **The upper bound, if the copy were fully exposed and decoding were free,** is 0.224 ms, 1.1 % of the window. That
  is under the +3 % bar before any decode cost.
- **Decode and scratch:**
  - The compressed bytes would land in staging, and a decode kernel would write the slot. That adds about 171 MB of
    VRAM reads and 178.5 MB of writes per window.
  - On the 5080 that takes about 0.44-0.71 ms of SM time and bandwidth, taken from the VRAM-hit groups. That is more
    than the 0.224 ms the link would save.
  - Fusing the decode into the copy kernel removes the scratch. Colibri's fused decode paths (decode inside the
    matvec) ran 1.9-3.8 times slower than raw (literature).
- **DRAM contention:**
  - FE's copy costs the pool 3.2-4.4 %, and X11S measured 12 % for extra copies. Cutting link bytes by 4.2 % lowers
    that by about 4 % of itself, about 0.15 % of the pool rate.
  - That is about 0.01 ms per window.
- **With an ideal share controller that sees exposed time** (it does not exist; COPY-ENGINE-DESK-1118 section 4):
  - Shorter copies let it move a few more misses from the CPU (45 µs each) to the link (74 µs, divided by the ratio).
  - With free decoding, the ceiling rises from 10.59 to 10.88 µs per layer-step: **+14 µs per window, +0.07 %** at
    the bound, +0.02 % with zstd.
  - It breaks even only if decoding one 2.04 MB expert takes under 3.1 µs, a rate of about 650 GB/s. That is above
    the roughly 400 GB/s scaled from the 5090, so the net is about zero or negative.

**Verdict by Astra's criteria:**
- He asked for the ratio and for transfer plus decompression at the ~2 MB granularity. The ratio at 2 MB is 1.012
  with zstd and at most 1.044 for any order-0 coder.
- Transfer plus decompression is not faster than the raw transfer. The CPU path is ruled out by its cost.

**Against the Phase C bar (+3 % end-to-end predicted):**
- The best case is +0.07 % with a controller that does not exist. It is 0 % with today's controller.
- Even the impossible case (link exposed, decode free) is +1.1 %.
- **KILL for today's speed.** The killing number is the measured ratio: at most 7.6 MB of the 178.5 MB per window
  leave the link, worth 0.22 ms of copy time that is already hidden.

## 8. Effort

- **Minimal validation (Astra: 1-2 days):**
  - The ratio half is this study, about half a day.
  - The other half would be a GPU decode microbenchmark at 2 MB granularity on the 5080 (DietGPU or nvCOMP ANS):
    about 1-2 days, plus a GPU window.
  - **Not worth it:** even free decoding gives a +0.07 % ceiling.
- **Integration (Astra: weeks):**
  - The work: an offline packer with per-field ANS tables; a compressed arena format and index; staging plus a decode
    kernel in the copy path (pcie_mode 2) and in the admit-into-slot path; a raw arena kept for the CPU pool, so no RAM
    saved; and the correctness gates.
  - About 2-4 weeks, for 0 % today.
- **At-rest only (disk, for a later SSD tier):** a packer plus a start-up decode into the arena. About 2-4 days. It
  saves at most 2.1 GB of disk and nothing in RAM.

## 9. For Karl to decide

1. **Close D3 for today's speed** and keep it out of Phase C.
2. **Qwen4:** re-run `sample.py` / `entropy.py` / `comp.py` on Qwen4's real expert files when they exist. This matters
   mostly if Qwen4 ships a non-codebook format, where the literature shows 20-26 %. On the same IQ mix, expect 1-4 %.
3. **The 1.6 GB of sample copies** in `work/day-1118/phaseD/D3/samples/` are under the 2 GB delete line, so I kept
   them so the numbers can be reproduced. Delete the folder when done. The scripts can rebuild it in about 10 s.

## Files (all in /home/USER/ai-speed-testing/strata-compare/work/day-1118/phaseD/D3/)

- `sample.py`: the sampler. Header-only GGUF read, pread per slice, offsets checked. Writes `sample-index.tsv`,
  `expert-bytes-by-type.tsv` and `samples/` (bulk, 1.6 GB).
- `entropy.py`: the field-wise order-0 entropy and Huffman bounds. Writes `entropy.json` and `entropy.log`.
- `comp.py`: the per-blob compressors with byte-exact round trips. Writes `comp-per-blob.tsv` and `comp.log`.
- `bench.sh`: `zstd -b` speeds. Writes `bench.log`.
- `summarize.py`: builds `summary.txt`.
- `fe-window-arith.txt`: FB1-4 per-window bytes.
- `derived-arith.txt`: the section 6-7 arithmetic.

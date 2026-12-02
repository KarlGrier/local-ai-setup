# X4 - the file tier, for the Qwen4 kit only (desk, 2026-11-13; no benchmarks)

**Grade: usable read-out.** Source: the v0.2.13 port, worktree `strata-r23p0213` (6dd81ecd1), and its test config
`configs/P0213x.json`.

**Short answer:** with the port's actual pins, a Qwen4 whose experts don't fit RAM takes **no file tier at all**.
`STRATA_ARENA_RAM_FALLBACK=0` makes the arena warn, wait 20 s and then load anyway into RAM it doesn't have. That is a
swap or reclaim-stall start that Karl's guards would stop. A real file tier happens only with an explicit
`--resident-budget-gib` (the kit does this for the KL reference R only), or with the fallback pin removed.

## 1. Which branch the port takes when the experts don't fit

The expert tier is chosen at `src/program/generate.cpp:7520-7600, 7766-7820`. The verdicts are in
`src/core/expert_source.cpp:5972-6121` and `include/strata/core/ple_residency.hpp:60-75, 157-191`.

**The default** is the resident `ArenaExpertSource`: every expert in RAM, page-locked as far as `cudaHostRegister` allows.
Its RAM check:
- `need` = the expert bytes + one spare blob (+ `--ram-keep-gib`, 0 here), against MemAvailable;
- a hard cgroup limit is checked too, but there is none here: the guard reports "source: meminfo".

`arena_ram_verdict(need, available, limit, fallback_allowed)` returns one of:

| case | verdict |
|---|---|
| need <= available | **Load** |
| need > available, fallback allowed (the v0.2.13 default) | **FallBack** |
| need > available, fallback not allowed | **Warn** |

**P0213x pins** `STRATA_ARENA_RAM_FALLBACK=0`, `STRATA_ARENA_FILE_CACHE=0`, `STRATA_PLE_AUTO_RAM=0` and
`STRATA_IO_THREADS=64`. (`STRATA_SPILL_OFF=1` is also pinned, but it governs VRAM spill for layer splits, not RAM.) With
these pins a short-of-RAM start goes:

1. **Warn:** wait up to 20 s for RAM (`STRATA_ARENA_RAM_WAIT_S`).
2. The PLE-lock give-back has nothing to return (no residency lock with `PLE_AUTO_RAM=0`; the n-gram table stays on the
   SSD, `--ple-io direct`).
3. **Load anyway**, with the engine's own warning: "the load may swap or be stopped by the OS ... the whole machine can
   stall in memory reclaim until it is restarted (#4051)".
4. By the code's own R2.1 note (`generate.cpp:7439-7442`), a `cudaHostRegister` that fails leaves the arena on unpinned
   4 KB anonymous pages. I did not trace this branch further.

The owner's rules (MemAvailable >= 12 GB, the swap rule) would fail that run. **This is the branch to avoid.**

**Without the pin** (the v0.2.13 default, #4846 / R5070): FallBack. On Linux with no cgroup limit, the #5327 page-cache
credit is refused by `STRATA_ARENA_FILE_CACHE=0`. The engine then restarts the tier choice as `--mmap-experts` in the
**resident-budget form**:
- `o.resident_budget = fallback_budget(available, headroom)` = available - max(`--ram-keep-gib`, 4 GiB) (or
  `STRATA_RESIDENT_HEADROOM_GIB`);
- the hottest experts by `--expert-profile` go into a pinned RAM copy; the rest are read from the files.
- With no expert profile (Qwen4 needs one of its own shape, kit item 12) it is the plain file source: the page cache is
  the only RAM tier. That measured 9-10 tok/s against 27-28 with a RAM copy on the owner's 5070 PC (`generate.cpp:7794-7800`).

**Explicit `--resident-budget-gib N`** (the kit's R config) gives the same resident-budget form, at once.

**The kit's planned path** (`work/qwen4-kit/dayone.py`, `RELEASE-DAY-ONLY.md` items 13-17):
- **Served candidates:** only quants whose experts fit the expert budget (5080 + 4060 Ti + RAM tier, the kit's ~72 GiB).
  A quant that would need an SSD tier is "below IQ1_M: an SSD expert tier - DeepSeek only so far, Karl decides"
  (`dayone.py:3113`).
- **The KL reference R only** (`dayone.py:650-685`): `--resident-budget-gib` = RAM tier - 5 (52 GiB on the Flash-Next
  figures), `STRATA_UNBUFFERED_LOAD=1`, the 5080 alone, chat cache 2 GiB. "The rest streams from the SSD - slow,
  quality only".
- The 11-05 dry-run configs (`results/qwen4-kit/dayone-dryrun/*/configs`) still use `engine-r22p028x` with `P028x.json`
  as the template. They predate the port. On the day the port's pins decide the branch, so whether
  `STRATA_ARENA_RAM_FALLBACK` stays 0 matters if a candidate turns out bigger than its estimate.

## 2. What FileExpertSource does (v0.2.13 port)

**Source.** The pack's `experts.bin`. A native pack without one (ours: `r20a/pack` has none) maps the GGUF shards in
place: the gate/up/down role slices per layer, checked against `native_experts.txt` (`generate.cpp:7551-7557`,
`open_gguf` at `expert_source.cpp:1716`).

**Buffered or unbuffered** (`set_unbuffered` at `expert_source.cpp:2533`, `file_tier_unbuffered` at `:913-990`):
- With a RAM budget, the room rule asks whether the file cache can keep the experts outside the RAM copy:
  `file_cache_keeps(avail, copy still to take, read set, 1 GiB, 5 %, 1.5 GiB)`, with available RAM taken as the honest
  sample (`STRATA_FILE_TIER_HONEST`).
- If the cache holds under half of the read set, a startup drive probe times O_DIRECT against cached-path reads and
  picks the faster (#3237, `STRATA_FILE_TIER_PROBE`).
- `STRATA_UNBUFFERED_LOAD=1/0` forces the choice (`:919-922`). After the RAM copy is built, `recheck_unbuffered` keeps
  the forced choice.
- Without a budget the file cache **is** the expert tier, and `STRATA_UNBUFFERED_LOAD` is ignored (`generate.cpp:7577-7592`).

**O_DIRECT + io_submit** (`read_direct`, Linux branch, `expert_source.cpp:2866-3000`):
- O_DIRECT descriptors (`open_direct`), raw `io_setup` / `io_submit` / `io_getevents` syscalls (no libaio).
- A per-thread AIO context of depth 256 and an aligned bounce buffer.
- Windows are merged only where they touch: 4 KiB sector rounding, adjacent experts of a role, up to 32 MiB.
- Each batch of up to 16 blobs goes out with one `io_submit` before the first wait; a larger batch goes in waves of 256.
- The data is `memcpy`'d from the bounce buffer into the stage buffer.
- Without AIO (seccomp, aio-max-nr) it falls back to the mapped copy.
- `fill_many` runs a big batch (the profile fill) on up to 4 threads and a decode layer's few misses on the calling
  thread (`:2393-2410`).
- At startup, an unbuffered tier reads the GPU-cache fill and RAM-copy pairs in batches of 64, reading the next batch
  while this one is copied (`generate.cpp:8495`).

**Staging** (`claim_stage` at `expert_source.cpp:1862-1905`):
- One buffer per blob (largest-blob size), recycled after 3 layer changes (`kStageAge`) or 256 assemblies (`kStageSeq`).
  The pool grows to ~257 buffers (0.4-0.6 GiB).
- Stage buffers are pageable by default (`STAGE_PIN_DEFAULT 0`; a pinned one needs 3 GiB spare).
- `xstage_` is a separate pinned exchange buffer, with a device pointer, for the GPU's complement reads (`:4250-4350`).

**Cold-read overlap** (149-cold, `STRATA_COLD_OVERLAP`, `expert_source.cpp:2186-2300`, dispatch `:4924-4930, 5211-5260`):

| mode | behaviour |
|---|---|
| 0 | off |
| 1 | the misses are claimed and read on background threads (direct: up to 4, batches of 16) while the decode thread computes the ready experts first, then each blob as it lands. Same bits in any order: each expert keeps its rows, and the weighted sum stays on the GPU |
| 2 | measure only |
| 3 | 1 + zero-copy |
| 4 | zero-copy only |

- **The default for the GGUF in place on Linux is 4** (`linux_file_defaults()`). Page-cached experts are computed straight
  from the mapping, and the rest are read synchronously by `fill_many`.
- **With unbuffered reads, zero-copy is impossible** (it needs the page cache: `claim_todo` requires `direct_.empty()`).
  So mode 4 becomes plain synchronous O_DIRECT batches on the decode thread's critical path. **The overlap exists but is
  off by default in exactly the mode Qwen4 overflow would use.** `STRATA_COLD_OVERLAP=1` turns it on.

**Read-ahead:**
- io prefetch (whole-blob preads plus the predicted experts of the next layers on 8 I/O threads, behind the decode gate
  that opens above 65 % and closes below 55 % page-cache room) and the routing-aware look-ahead (the next layer's router
  on this layer's MoE input, `generate.cpp:9016-9055`) both work only for the **mapped** tier.
- `warms()` is false when unbuffered (`expert_source.hpp:977`). The engine says "STRATA_IO_PREFETCH=1 is not available
  here (... not with unbuffered reads)" (`generate.cpp:7640-7642`).
- So an unbuffered tier has **no read-ahead**: cold experts are demand reads.

## 3. Consequences for the Qwen4 kit (no benchmark run)

1. Keep the kit's rule that served candidates fit RAM. If one doesn't fit, P0213x's `STRATA_ARENA_RAM_FALLBACK=0` must not
   be left to decide. Either set an explicit `--resident-budget-gib` (as R does) or remove that pin for Qwen4 configs. Karl's
   call: the pin was set to keep the port equal to P028x, but its only effect here is this short-RAM case.
2. If Qwen4 does overflow, the existing tier already has O_DIRECT + io_submit and an overlap path. **Before any new reader
   (backlog Max #5):** measure the resident-budget form with `STRATA_COLD_OVERLAP=1` against the default 4, plus
   `STRATA_UNBUFFERED_LOAD` 1 against the probe's own pick, since the overlap is off by default when unbuffered. A new
   reader is only worth it if that shows the tier is the bottleneck.
3. The R config's `STRATA_UNBUFFERED_LOAD=1` forces O_DIRECT (it is honoured with a budget). Its experts beyond 52 GiB are
   then synchronous demand reads with no read-ahead. That is fine for KL scoring, which is not timed, but its speed says
   nothing about a tuned file tier.

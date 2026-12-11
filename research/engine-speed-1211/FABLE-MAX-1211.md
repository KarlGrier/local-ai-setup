<!-- Outside report (Fable Max, 2026-12-11); byline removed, text otherwise unchanged. -->
# Bold lossless speed ideas for Strata on your PC

Round of 2026-12-11. Qwen3.8-Flash-Next (IQ3_S GSQ-RCO) on R28 (port-0228): RTX 5080 + RTX 4060 Ti helper, Ryzen 9 9950X3D, 96 GB DDR5-6000, Samsung 9100 PRO, second PC (i7-14700, 32 GB).

**The short version.** Decode has no double-digit software lever left that I can find; the list below is honest about that. The larger prizes are (1) keeping PCIe-share admissions alive when Qwen4 Flash leaves arena mode (C1), (2) reading prompts layer-major once experts sit on the SSD (C2), (3) the second PC as a second memory channel (A2), (4) a conversation-tuned helper set (A3) and (5) hiding conversation switches for several agents (B4). The cheapest new test is the coin-aware draft rule (A1): an afternoon at the desk on data you already captured.

## 0. What this rests on

- **Your three documents all opened and were read in full**: PROFILE-PACK.md (sections 1-10; Appendix A is its source index), IDEAS-COVERED.md (all 455 lines) and ROUND-FINAL.md. Where the profile and the list disagree I used the list (R28 numbers).
- **Your public fork, branch `r28-port0228`**, cloned and read (nothing built or run). Code facts below carry `file:line` under `engine/`. Your launch environment beyond the profile's table is not visible in the code, so switch states are flagged where they matter.
- **Outside sources** are listed at the end. Several 2026 papers were read as abstracts or summaries, so their numbers are second-hand. Measured data for your exact RAM kit and for GDDR7 error behaviour was not found; A4 and A5 say so.
- Every upside is a guess unless it is arithmetic on your numbers, and is labelled.

## 1. Where the time goes, per column

From the R28 decode-window table in IDEAS-COVERED (ms per window divided by window width):

| workload | ms / column | of it: wait for the 5080 | of it: CPU pool | columns that commit nothing |
|---|---|---|---|---|
| short answers | 4.95 | 2.53 | 1.42 | 1.06 of 3.02 (35 %) |
| after ~128K | 5.41 | 2.96 | 1.34 | 1.07 of 2.96 (36 %) |
| tool-calling replay | 4.87 | 1.95 | 2.09 | 1.17 of 4.90 (24 %) |
| coding replay | 4.95 | 2.13 | 1.87 | 0.87 of 4.16 (21 %) |

Three things follow.

1. **A column costs about 4.9 ms in every workload.** Roughly 2.0-3.0 ms of it is the 5080, 1.3-2.1 ms the CPU pool.
2. **The cold path sits on the bytes-over-bandwidth floor.** One expert is 1.95 MiB; at 55 GB/s that is 37 µs, and the pool measures 41-53 µs per missed expert. Faster kernels cannot help much (you found that); only more bandwidth or fewer cold bytes can.
3. **Wasted columns are 13-21 % of a window** at your X10 figure of about 3 ms per wrong row.

Bounds for any idea that adds cold-path bandwidth (A2, A4): if only the 0.74 ms exposed wait scales (X9), +10 % host bandwidth is worth +0.4 %; if the whole pool time scales, +2.7 % (short answers) to +4.1 % (tool calling). One replay decides which bound is closer (day 2 of the plan).

## 2. Area A: decode speed (8 ideas)

### A1. Coin-aware draft length

- **What it is.** Exact speculative sampling accepts draft *x* at position *j* when *u_j ≤ p_j(x) / q_j(x)*. In your build *u_j* is a counter-based Philox draw keyed by seed, position and stream (`src/kernels/cuda/sampler.cu:1131-1148`). It is computed inside the verify kernel (`:1319-1325`), but it is a pure function of seed and position, and the draft side already uses the matching counter (`include/strata/core/coupled_draft.hpp:89`). So before the verify pass runs, each drafted token's accept test is already a fixed threshold: does the target give *x* at least *u·q(x)*? Feed that threshold, and the drawn token's own *q*, into the rule that decides whether to draft and verify one more column. A draft that drew a coin near 1 on a token the drafter rates at 0.6 will almost surely fail, and every column after it is wasted. A run of small coins can go deeper than today's rule allows.
- **Why it could work here.** COST_GATE and DRAFT_CUM read only the raw top probability of each draft distribution (`include/strata/spec/cost_gate.hpp`, `include/strata/spec/draft_cum.hpp`); nothing reads the drawn token's *q* or the coin. 21-36 % of columns commit nothing at about 3 ms each. The change costs no extra column and no extra draft step.
- **Why it might fail.** The coin only matters for drafts where 0 < *p/q* < 1. If most rejections are *p* ≈ 0 (the drafter is simply wrong), the coin carries nothing. A toy model with assumed ratio distributions gave +1.3 to +2.6 %, which is under your +3 % build bar unless your real ratios are kinder. No effect at temperature 0.
- **Why it's lossless.** Two rules keep it exact. They extend the invariant your code already states (`include/strata/core/spec_exact.hpp:17-19`: whether to draft position *j* is decided before *x_j* is drawn, from raw top probabilities).
  1. *Every drawn draft is tested.* The chain's last draft is tested against the row the previous column already produces, in place of the bonus draw from that row. Same columns, same token count. No draft is ever dropped because of its own value or coin.
  2. *Look back only.* Whether to draft position *j*+1 (and run column *j*) may use tokens and coins up to *j*, never the coin of *j*+1. Coins are keyed by position, so a peeked coin would later be used with a proposal chosen because of it. (Testing only when the coin is below *k* turns the accept probability into min(1, *R/k*), which is biased.)

  A weaker variant needs no change to the bonus row: keep today's order and only replace the table value of each *earlier* draft with its coin-aware estimate. It knows less, so expect about half the gain.

  Under both rules every emitted token comes from the standard accept / residual step with a proposal and a coin that are independent given the past, so the target distribution is preserved. DSpark (2026) states the matching condition from the other side: admission must not depend on future candidates. A literature search found no paper that uses the coin itself, so treat the argument as mine until your sampled-distribution test passes it.
- **Cheapest disproving test.** Offline, on the BV capture (the drafter's exact *q* and the target's top-64 rows): compute *p/q* per drafted token by depth, generate coins, replay today's rule against the coin-aware rule at equal cost per column. Kill under +1.5 % adjusted.
- **Upside (guess).** +1 to +3 % decode at temperature 1.0.
- **Closest covered line.** "Cost-aware draft length fitted on this PC (STRATA_COST_GATE)" (adopted: "+3.4 % decode; -2.0 % after 120K prompts") and "Expected-miss feature in the cost gate (X12); pricing every draft depth" (dropped: "feature -0.03 %, re-tuned per-depth stop +0.17 % on held-out requests"). **New:** the acceptance coin and the drawn token's own *q* as gate inputs, and the two rules that make them legal.

### A2. The second PC as a second memory channel

- **What it is.** A worker on the i7 keeps the cold experts in its own RAM (32 GB holds about 28 GiB, the coldest 60 % of the 46.84 GiB) and computes part of each layer's missed experts. The main PC sends the quantized activation rows the pool already receives (a few KB per row) and gets output rows back. Split the work with one shared list per layer: the local pool takes misses from one end, the remote worker from the other. Apto (Nov 2026) uses this deque between CPU and GPU on an RTX 5080 / 96 GB machine.
- **Why it could work here.** The cold path is bandwidth-bound and the i7 has its own memory controller. One published table puts an i7-14700K at about 93 GB/s AIDA64 read (memory configuration unstated; yours is a non-K with DIMMs I don't know, so measure). Published RDMA round trips are 2.5-5 µs, about a tenth of kernel networking, and you own two ConnectX-4 cards. Ceiling from your own table: half the pool's experts served elsewhere at equal speed is at most +14-17 % on ordinary answers and +23-27 % on the replays. Floor: the exposed-wait bound, about +4 %.
- **Why it might fail.** Lesson 2: the 5080's own expert branch may bind first, which puts the result near the floor. The i7 has AVX2 only. Network jitter lands on the critical path. Nothing in the tree computes experts over a network (a grep of `src/core`, `src/tp`, `src/split`, `src/mgpu` finds only same-host GPU tiers and an MPI path for another model), so this is a from-scratch build. Two machines running means more heat.
- **Why it's lossless.** The integer block products are identical on any instruction set; the float scale-and-sum order must match the local kernel. Check with the record / replay twins you used for OWN_CPU_QUANT. If it is not bit-identical it is still a placement-level rounding change, and the split must then follow logical counters, not arrival times, to keep seeded runs repeatable.
- **Cheapest disproving test.** No network code needed: a fixed-work replay in which the CPU pool's rows are served from a recorded memo (no host-RAM traffic) gives the window time with a free cold path. Then X14's pending run gives the i7's µs per expert. Kill if the replay ceiling is under +8 % on the coding replay.
- **Upside (guess).** +4 to +20 % decode on agent workloads.
- **Closest covered line.** "Second PC as a remote CPU expert worker (send activations, return outputs)" (backlog: "step 1 (X14, a CPU-only AVX2 kernel benchmark) is built and harness-checked here; the second-PC run is pending"). **New:** treat it as bandwidth (size its share by memory rate, not core count), RDMA on cards you own, the two-ended list as the split rule, and a ceiling test that needs no network.

### A3. Prompt-census helper re-seeding

- **What it is.** The helper's 3,300 experts are picked once at start from the shipped profile and never change (`src/core/remote_experts.cpp:136-215`). A prompt read sees every token's routing in every layer, and a hook already exports it (`on_routes`, `src/prefill/prefill.cpp:6253`, wired today only to STRATA_RAM_ADAPT2). Count the conversation's routes there. While the helper is idle (during the read, or between requests), overwrite part of its set with this conversation's most-routed experts that the 5080 does not hold, under a cap on the helper's routed share.
- **Why it could work here.** The helper serves 15-18 % of routed experts from a global ranking while the CPU pool and PCIe share still take 8-19 %. Your 11-20 gate priced helper cache at about 0.16 % of decode per 100 MiB, so a better-chosen set acts like more cache. An idle PCIe 4.0 x4 link moves about 7.9 GB/s: 500 experts in roughly 0.13 s. The earlier adaptive-helper variants paid for uploads inside windows; this pays none.
- **Why it might fail.** Round 12 found a better starting cache worth about 0 % on the 5080, because its tier catches up; conversation routing may sit too close to the global profile to matter. Overload is real (the learned profile lost 4.2 %; in the Qwen4-35B rehearsal the helper took 29.6 % of routed experts and the 5080 waited), so the cap matters. In code, a rewrite must update the helper's slot map, the DISJOINT_ADAPT filters and the PCIe pick lists (`src/program/generate.cpp:15984`; `src/core/expert_source.cpp:5640`, `5727`). The only existing rewrite path (`src/core/remote_expert_opt.cu:141-195`) turns ADAPT_FETCH off.
- **Why it's lossless.** Placement only, in the same class as today's helper. Verify rewritten slots with the admission read-back.
- **Cheapest disproving test.** Replay B1's routing trace: per request, an oracle helper set (the top 3,300 by that request's own counts, minus 5080 residents, capped) against the static set. Kill if the CPU + PCIe share moves by fewer than 3 points.
- **Upside (guess).** +2 to +6 % decode on agent workloads.
- **Closest covered line.** "Adaptive helper cache (victim cache for main-cache evictions and hot CPU misses)" (backlog: "must charge uploads over the x4 link"), "helper set following the conversation" (dropped: "-6 to -18 %, or noise") and "Re-seed borrowed slots from the prompt's own routing; save residency per conversation" (backlog: "round 12 put a better starting cache near 0 %"). **New:** the target is the helper, which never adapts; the signal is the prompt's exact census; uploads happen only while the helper is idle.

### A4. A DDR5 profile tuned for streaming reads

- **What it is.** Tune for bandwidth, not latency: (a) at 6000 1:1, raise tREFI and tighten tRFC; (b) try 7200-8000 MT/s in 1:2 mode.
- **Why it could work here.** The pool and the PCIe copies read the same DDR, about 77 GB/s in total. Zen 5 switches to 1:2 above 6000 by default and runs the controller at half the DIMM clock (TechPowerUp, TechSpot). Reviews see little gain because their loads are latency-bound (Phoronix found compilation and memcached faster at 6000). Yours streams 2 MiB blobs. One AM5 tuning guide reports +37 % AIDA64 read from tREFI alone, from a loose starting point.
- **Why it might fail.** I found no measured multi-thread read figure for Zen 5 in 1:2 mode, so the gain may be near zero if the controller sets the wall. Your kit failed memtest at 6200 1:1, and 2x48 GB at 7200+ on a four-slot board is not a given. Bit errors are the one way this stops being lossless, and the same guide warns that Infinity Fabric error handling can hide instability.
- **Why it's lossless.** No arithmetic changes. It is only as lossless as the RAM is stable: memtest86+ and exact7 before any speed number counts.
- **Cheapest disproving test.** Your own bandwidth test per BIOS profile, about an hour. Kill a profile under +8 % read bandwidth.
- **Upside (guess).** 0 to +5 % decode (capped by the upper bound in section 1), less on prompts.
- **Closest covered line.** "RAM at 6200 MT/s" (dropped: "unstable (memtest errors); 6000 MT/s since") and "Bandwidth-wall probes: fewer workers, DDR / GPU memory clock steps, link cap, memory-controller counters (X5)" (dropped: "the clock and counter arms need root or BIOS, recorded as limits"). **New:** sub-timings and 1:2 mode as an optimisation for a streaming load, not a frequency step at 1:1 and not a probe.

### A5. A GDDR7 clock offset on the 5080

- **What it is.** Raise the 5080's memory clock, and a small core offset, from Linux with no display attached. NVML exposes `nvmlDeviceSetClockOffsets` (root), and the nvoc command-line tool drives RTX 50 cards.
- **Why it could work here.** 51-55 % of an ordinary window is the wait for the 5080, whose small-batch kernels re-read the dense weights and resident experts every window. Stock is 30 GT/s; current tools allow up to 36 GT/s; one overclocking guide reached +2000 MHz or more on every 50-series card it tried.
- **Why it might fail.** That guide saw hardly any gain in games, and your kernels may be bound by launches and compute more than by VRAM bandwidth. I found nothing on how GDDR7 behaves past its limit (retry and slow down, or corrupt silently), so treat errors as possible. It adds heat to a room that already has too much.
- **Why it's lossless.** Same code and same bits, provided the memory is error-free. Soak each step with the live admission read-back over all slots and exact7, and back off two steps from the first fault or slowdown.
- **Cheapest disproving test.** A fixed-work replay at +0 / +500 / +1000 / +1500 MHz, about 30 minutes. Kill under +1.5 % ms per window.
- **Upside (guess).** +1 to +4 % decode, 0 to +3 % prompt read.
- **Closest covered line.** "Bandwidth-wall probes: fewer workers, DDR / GPU memory clock steps, link cap, memory-controller counters (X5)" (dropped: "the clock and counter arms need root or BIOS, recorded as limits"). **New:** a served setting with a read-back soak, not a probe.

### A6. A model-free PCIe / CPU split

- **What it is.** Per layer, put the misses in one list ordered by routing count. The GPU's copy path takes from the hot end whenever its copy is free; the pool takes from the cold end whenever a worker is free. The split settles per layer and window from real timing, where today's share freezes after three updates (`src/program/generate.cpp:3191-3235`).
- **Why it could work here.** Lesson 3: the share rule never sees exposed time, and you price a timing-aware rule at +2.5 % at most. Apto reports this queue discipline on the same class of hardware.
- **Why it might fail.** PCIE_BALANCE, a fitted timing model, was flat at equal acceptance, so the optimum is broad. Which tier computes an expert changes last bits, and a timing-driven split does not repeat run to run.
- **Why it's lossless.** A rounding-level placement change like today's share. To keep seeded runs repeatable it needs either bit-identical CPU and GPU expert arithmetic (your line "Bit-identical expert arithmetic across tiers (fixed reductions, 16-bit-activation integer math)") or logical counters in place of the wall clock.
- **Cheapest disproving test.** The X9 deadline map already holds each side's per-layer wait. Compute what a per-layer ideal split would save. Kill under 0.4 ms a window.
- **Upside (guess).** +1 to +2.5 %.
- **Closest covered line.** "A PCIe share rule that sees exposed time (the GPU's wait for CPU rows)" (backlog: "about +2.5 % at most with today's copy") and "Timing-fed per-layer CPU/GPU split (STRATA_PCIE_BALANCE) and richer miss-cost models" (dropped: "-0.1 to +0.5 % at equal acceptance, within noise"). **New:** no model at all; the queue does the balancing; and its price (repeatability) is named.

### A7. Staging in anti-phase

- **What it is.** X11's predictor (router L+1 on layer L's input) is available at the start of layer L. Issue its predicted copies only while the pool is idle: inside the 5080's dense phase of that layer (160-200 µs, room for about 5 experts at the link rate) and during drafting (1.6-2.4 ms a window). Use the copy engine, and time the gate from X9's GPU-clock stamps.
- **Why it could work here.** X11 died on one number: its copies overlapped the pool and cut its DRAM rate 12 %. Host RAM is idle for half to two thirds of a window (dense phases plus drafting).
- **Why it might fail.** Recall is 26-31 % and the router pass costs 0.74 %. If the 11.95 % was a cost on the pool's time (my reading), removing it moves X11 from -3.1 % to about +1 to +2 %, still under your bar; if it was end-to-end, the move is larger, and your X11S logs settle which. Copies in the dense phase take a little VRAM bandwidth from the busiest phase.
- **Why it's lossless.** The staged bytes are the same blobs; a wrong prediction wastes a copy and never changes a result. Same byte contract and read-back as FE.
- **Cheapest disproving test.** Rerun X11S's shadow-copy cost probe with copies gated to the dense-phase stamps. Kill if the pool's rate still drops more than 2 %.
- **Upside (guess).** +1 to +2 %.
- **Closest covered line.** "One-layer-ahead staging: router L+1 on layer L's input names non-resident experts, copied ahead into staging slots (X11)" (dropped: "shadow copies +11.95 % (the CPU pool's DRAM rate 54.8 -> 47.8 GB/s, ~12 %)") and "Admit CPU-served misses too, uploaded in idle link time" (backlog: "the replay must charge the new uploads"). **New:** gate copies on the pool's idle phases, not on link idleness.

### A8. Fence the pool off from the agent's own tools

- **What it is.** Put the harness, language servers, builds and tests in a cgroup confined to 2-4 cores taken out of the pool's list, steer NVMe, USB and network interrupts there, and, if the CPU exposes them, use resctrl to cap that group's memory bandwidth and L3 share. While there, check ASPM state and read-request size on both GPU links.
- **Why it could work here.** Agent turns run tools on the same machine. A pinned, spinning worker that loses its core stalls a whole expert, and a memory-heavy neighbour takes bandwidth from the wall. You measured about 17 % lost to desktop redraws on the helper; this is the CPU-side version. Twelve workers measured level with sixteen, so the cores are affordable.
- **Why it might fail.** On a quiet machine the gain is zero. Harnesses on the Windows PC already keep tools off this box. resctrl on a 9950X3D is unconfirmed (the kernel documentation makes AMD support depend on CPU flags). ASPM and read-request size may already be fine.
- **Why it's lossless.** Operating-system policy only.
- **Cheapest disproving test.** The coding replay with and without a synthetic neighbour (a build loop, or a memory-stream load on two cores), then again inside the cgroup. Also `grep -E 'cat_l3|mba' /proc/cpuinfo` and `lspci -vv` (LnkCtl) on both cards.
- **Upside (guess).** 0 on benchmarks; +5 to +15 % in real agent runs with busy tools.
- **Closest covered line.** "Governor, C-state caps, cpu_dma_latency, spin-policy changes" (dropped: "already the performance governor and EPP; no in-request sleeps"), "IOMMU passthrough, larger PCIe payload / read-request sizes" (backlog: "boot-flag changes excluded this round") and "Display on the iGPU, not the helper card" (adopted: "desktop redraws on the helper cost up to ~17 % on research traffic"). **New:** interference from the agent's own processes, handled with cgroups and resctrl, plus the ASPM check.

## 3. Area B: prompt reading and time to first token (5 ideas)

### B1. Layer-major super-chunks, unblocked and priced

- **What it is.** Upstream's layer-major path reads a super-chunk layer by layer and runs each layer's experts once for all its tokens, so each expert is staged once per super-chunk instead of once per chunk (`src/prefill/prefill.cpp:8488-8504`). By that comment only two things differ from the default path: the experts' sum is added in id order, not the router's k order (FP32 rounding), and the MMQ products run on other row groupings. GDN, attention and PLE state advance in the same order.
- **Why it could work here.** It was never priced on this box, and it cannot run on the served config: the guard at `prefill.cpp:8611` refuses whenever a helper is attached (`helper_ != nullptr`, reason text *a peer GPU*). A second guard refuses *the fused expert layout* (`m.fused_bufs`); I did not trace whether STRATA_PF_FUSED=1 sets it. Your chunk A/Bs price one avoided full expert stream at 0.17-0.31 s. The default super-chunk at a 16,384 chunk is 32,768 tokens, which halves the streams: 0.34-0.62 s at 64K and 0.68-1.24 s at 128K, or 2.5-4.6 %. A 65,536-token super-chunk (STRATA_PREFILL_LM_TOKENS, if VRAM allows) reaches about 7 %.
- **Why it might fail.** No checkpoint can be taken inside a super-chunk, which is the tail-split problem at a coarser grain. Residual rows compete for VRAM. The walk may fall back from your fused and v2 kernels to MMQ groups and lose more than the streams save. Prompts under 32,768 tokens decline. It is rounding-level, so it needs the long40 KL band; the NLL scorer cannot see prompt-only paths.
- **Why it's lossless.** The same terms in another FP32 summation order: rounding-level by your rule, if long40 KL passes. A bit-identical variant looks reachable: make the default path also add experts in id order (one re-baseline), which leaves only the row-grouping difference to chase with exact7.
- **Cheapest disproving test.** On the 5080 alone, STRATA_PREFILL_LAYER_MAJOR=1 against 0 at 64K and 128K with STRATA_PREFILL_TIMING on. The engine prints the refusal reason if a guard fires. Kill under +3 %.
- **Upside (guess).** +2.5 to +7 % prompt read at 64K-128K, nothing below 32K. Its real value is C2.
- **Closest covered line.** "Layer-major / layered prefill" (dropped: "another summation order; upstream's switch targets layer splits; pinned off"). **New:** the exact list of what differs (two rounding-level items), the helper guard that blocks it here, a price from your own chunk data, and a route to bit-identity.

### B2. v2 prompt kernels for the uncovered quant types, as a generator

- **What it is.** STRATA_PREFILL_V2 covers IQ3_XXS gate/up and IQ4_NL down only (`src/prefill/moe_fused_iq.cu:3952-3956`): 17 of 48 gate/up layers and 39 of 48 down layers in this file. IQ2_S (20 layers), IQ3_S (10) and IQ4_XS (1) gate/up and Q2_0 down (9) run the older fused kernel, or MMQ where a mixed pair is unsupported. Write the v2 form for those, generated from one template per type family, so Qwen4 Flash's mix is covered on day one.
- **Why it could work here.** v2 with wide dequant was worth 4-9 % of time to first token at about half coverage (73 of 144 projection-layers).
- **Why it might fail.** The uncovered types may already run near v2 speed. Part of the bundle's gain was DEQUANT_WIDE, which does not depend on type. Each type is real kernel work, and Qwen4's mix may make some of it moot, hence the generator.
- **Why it's lossless.** v2 is bit-identical to the fused kernel because it keeps its term order (int8 `mma.sync`, `moe_fused_iq.cu:1774-1830`). Same contract for new types: exact7 and long40 bitwise.
- **Cheapest disproving test.** STRATA_PREFILL_TIMING per layer: *dequant*, *gemm gate/up* and *gemm down* per token, covered layers against uncovered ones. Kill if uncovered layers are within 5 %.
- **Upside (guess).** +2 to +5 % prompt read.
- **Closest covered line.** "v2 prompt-expert kernels + wide dequant (PREFILL_V2, DEQUANT_WIDE)" (adopted: "TTFT -4 to -9 %"). **New:** the coverage gap (31 gate/up layers and 9 down layers) and a generator in place of hand ports.

### B3. Checkpoints at every turn and at the divergence point, without cutting chunks

- **What it is.** The prompt recurrence is token-sequential (the `gdn_rec` kernels on the main stream, `src/prefill/kernels.cu:3255-3320`), so it passes through the exact state after every token. Let it write that state out at marked positions: each message boundary, and the token where an incoming prompt stops matching a parked one. No chunk is cut, so the read does not slow down.
- **Why it could work here.** In upstream's conversation cache, reuse needs a stored checkpoint that is a strict prefix (`include/strata/core/conversation_cache.hpp:402-428`). Checkpoints sit at the first turn boundary (system prompt of 2,048 tokens or more), the last turn boundary and every 16,384 fresh tokens; denser ones are opt-in and cut chunks. A divergence between checkpoints re-reads from the earlier one, up to 16,384 tokens or 3.4 s. FrontierReplay (Nov 2026) reaches the same end by logging up to 1,024 tokens of recurrent inputs and replaying state only, bit for bit, and reports median time to first token 16-89 % lower. I did not trace how your `--chat-cache` path (`generate.cpp:19148`, `21079`) shares this matching.
- **Why it might fail.** A checkpoint holds recurrent state for 36 layers plus drafter state, so dozens per conversation need an SSD tier (HiState, 2026, keeps recurrent checkpoints on SSD). Emitting from inside the scan kernel has a cost. If your harnesses rarely edit mid-prompt it buys nothing: TraceLab's 2026 traces show a 95.7 % token-weighted cache hit rate in real agent sessions, with misses at compaction and user steps.
- **Why it's lossless.** Resuming from an interior checkpoint equals a read with a chunk boundary there, the same class as every warm continuation today.
- **Cheapest disproving test.** Log per request the matched checkpoint length and the longest common token prefix with any parked conversation. The gap divided by 4,834 tok/s is the waste. One day of real agent use. Kill if the median gap is under 1,000 tokens.
- **Upside (guess).** Up to 3.4 s per affected request; zero for clean append-only sessions.
- **Closest covered line.** "A restart checkpoint inside the fast prompt chunk (keeps the tail split's gain)" (backlog: "count usable prefix boundaries on real edits first") and "Message-boundary / prompt-cache-tail checkpoints (upstream opt-ins) for an edited last message" (backlog: "low; warm turns only"). **New:** emit from the sequential scan at any marked token (many checkpoints, no cut), place one at the measured divergence point, and the log line that sizes it.

### B4. Restore the next conversation while idle

- **What it is.** The serve loop blocks between requests; one conversation is live on the GPU; park and resume copy K/V, drafter K/V, recurrent state and checkpoints, synchronously by default. While idle, restore the conversation most likely to come next (the least recently served of the active agents), and keep the last two conversations' resident K/V in VRAM so a switch is a pointer swap.
- **Why it could work here.** You want 3-4 agents on a one-at-a-time queue. Every switch pays a park (100-139 ms at 54K in your profile) and a return (0.36-0.75 s). KVFlow (NeurIPS 2025) predicts the next agent and prefetches its cache in the background, for up to 1.83x on single workflows. The source has two switches I did not find in your list: STRATA_PARK_ASYNC (`generate.cpp:522`) and STRATA_PARK_VRAM_MIB (`generate.cpp:12091`).
- **Why it might fail.** The 0.36-0.75 s may be mostly re-reading tail tokens, not copies. A second resident K/V set costs expert slots unless both run at 16,384 resident cells. A wrong guess costs only idle time, but a single agent gains nothing.
- **Why it's lossless.** Byte copies of exact state.
- **Cheapest disproving test.** Time the phases of a return (copies against reading) with three interleaved conversations. Kill if copies are under 100 ms.
- **Upside (guess).** 0.3-0.8 s less per switch; +5 to +20 % throughput for 3-4 interleaved agents with short turns.
- **Closest covered line.** "Custom chat cache patch (park conversations in RAM, 16 slots / 12 GiB)" (adopted: "back to a parked chat in 0.36-0.75 s") and "--kv-resident 16384" (dropped: "+1.2 %, within spread"). **New:** idle time and a guess at who is next; two resident sets.

### B5. Prewarm reads from the agent side

- **What it is.** When your deep-research agent has a fetched page, or any prompt whose prefix is known before it is needed, send it at once as a one-token request. The engine reads and parks it while the agent is still fetching or planning, and the real request then matches the parked state.
- **Why it could work here.** Local deep research reads 5-50K-token pages cold, 1-10 s each, while the engine sits idle during fetches. No engine change is needed; the chat cache does the rest.
- **Why it might fail.** The real prompt must extend the prewarmed one token for token (template, ordering). Sixteen slots and 12 GiB fill fast: a 54K conversation parks at 1.24 GiB. The queue is serial, so prewarms must yield to real requests. Coding agents with fast local tools gain nothing.
- **Why it's lossless.** An ordinary read, done earlier.
- **Cheapest disproving test.** Wall time per summarised page with and without early reads, over 20 pages. Kill under 10 % of run time.
- **Upside (guess).** Hides most of the read time of fetched pages: seconds per page.
- **Closest covered line.** "Custom chat cache patch (park conversations in RAM, 16 slots / 12 GiB)" (adopted). **New:** issuing reads before their result is needed; nothing in the list does that.

## 4. Area C: a model that overflows RAM (5 ideas)

Four code facts change the starting point.

- **The arena limit is not a constant.** At open the engine measures free RAM, gives back the PLE table's lock, keeps a headroom (4 GiB on Linux) and takes a verdict (`src/core/expert_source.cpp:6640-6760`, `generate.cpp:9019-9026`). Your ~58 GiB is that sum, so the 12 GiB chat cache and everything else resident counts against it.
- **Resident-RAM mode is already exclusive.** Its RAM copy holds only the experts the GPU cache does not hold, through an offset table (`expert_source.cpp:4016`, `5312-5333`). I did not trace whether the helper's set is left out too.
- **The PCIe share still works in resident mode.** Only admissions are switched off, by an explicit guard (`generate.cpp:15685-15694`, repeated at `25843`).
- **The file tier's buffers are short-lived.** Unbuffered reads use O_DIRECT with Linux AIO and 8 fetch threads (`expert_source.cpp:3351-3470`), and a stage buffer is recycled after 3 layer changes (`kStageAge = 3`, `include/strata/core/expert_source.hpp:1195`).

### C1. Admissions in resident mode, through a churn-set overlap

- **What it is.** Lift the resident-mode guard for one case: admit a PCIe-fetched expert when the victim it evicts still has a valid RAM copy. Keep RAM copies for the experts that actually cycle in and out of the 5080 (the churn set) and stay exclusive for the stable core.
- **Why it could work here.** Lesson 5 names this loss, and the guard is one line. The likely reason for it, inferred and not stated in the code: an evicted victim would have no host copy, and the fetch path does not use the exchange buffers that the tier's own swaps use. About 82 admissions a window cannot be paid for with swaps (160 MiB a window of write-back or SSD reads), but a victim that still has its copy costs nothing.
- **Why it might fail.** If the churn set runs to thousands of experts, the overlap eats the RAM that exclusivity saved. A bookkeeping bug here corrupts silently (a slot holding the wrong blob). The guard may exist for a reason I could not see.
- **Why it's lossless.** Bytes only move. Contract: exact7, a live read-back of every admitted slot as in FE, and a negative control.
- **Cheapest disproving test.** Desk: replay B1's trace through the admission rule and count distinct victims per request; that is the overlap in GiB. GPU: serve Flash-Next itself in resident mode against arena mode, 4 v 4; the gap is what is at stake on today's build.
- **Upside.** Keeps most of the +12.7 % decode for a model that leaves arena mode. The 12.7 % is your number; the share kept is a guess.
- **Closest covered line.** "Admit PCIe-fetched misses into the main cache with a helper-aware pick list (STRATA_ADAPT_FETCH=2)" (adopted: "+12.7 % screen decode; main-cache share 62.6 -> 67.3 %") and "Exclusive GPU residency: drop host copies of permanently GPU-held experts" (backlog: "6.2 GiB freeable with a compacted arena"). In ROUND-FINAL: "The resident-RAM mode for larger models turns off the PCIe-share admissions, which were worth +12.7 % decode." **New:** the two can coexist through copy-holding victims, and where the guard sits.

### C2. One sequential SSD pass per super-chunk

- **What it is.** For a model with X GiB of experts on the SSD only, read prompts layer-major (B1) and sort the cold file by layer. Each super-chunk then makes one sequential pass over the cold experts, where today every 16,384-token chunk streams them again.
- **Why it could work here.** Arithmetic at 14 GB/s: 16 GiB on the SSD costs 1.23 s per stream. A 128K prompt pays 9.8 s extra read per chunk, 4.9 s with 32,768-token super-chunks and 2.5 s with 65,536. At 32 GiB: 19.6, 9.8 and 4.9 s. This is the regime the layer-major comment names (*what bounds a prompt on a small card (PCIe / NVMe)*), and your DeepSeek run read prompts at 180-330 tok/s. Direct reads already merge adjacent windows up to 32 MiB, so a layer-sorted file becomes long sequential reads; STRATA_PROMPT_DIRECT=1 makes prompt reads unbuffered.
- **Why it might fail.** All of B1's blockers apply. Sustained 14 GB/s reads heat a Gen5 drive (one review measured a bare 9100 PRO at 71 °C and 47 °C with its heatsink). A layer-sorted file does nothing for decode.
- **Why it's lossless.** As B1; file order changes no bytes.
- **Cheapest disproving test.** Today, on Flash-Next forced onto the file source with a small RAM copy, at 64K on the 5080 alone: chunk-major against layer-major read time. Kill if layer-major is not at least 1.5x faster there.
- **Upside.** With 16-32 GiB on the SSD: 5-15 s less per 128K prompt (arithmetic).
- **Closest covered line.** "Lay cold SSD experts out in co-request order" (backlog: "only if Qwen4 spills experts to the SSD") and "Layer-major / layered prefill" (dropped). **New:** layer order with once-per-super-chunk reading as the prompt-path answer, and its price per GiB.

### C3. The second PC as far memory that computes

- **What it is.** The worker from A2, holding the experts that do not fit locally. A miss there costs a network round trip plus the i7's own memory read, where an SSD read would otherwise be needed.
- **Why it could work here.** An SSD expert costs about 196-246 µs (146 µs of transfer at 14 GB/s plus an assumed 50-100 µs of latency), 4-6 times the pool's 42-52 µs. Remote compute at DDR speed is about 25-35 µs of memory time plus a 2.5-5 µs RDMA round trip, uses no local DDR, and adds about 28 GiB of RAM-speed capacity.
- **Why it might fail.** Everything in A2, and 32 GB caps it. Fetching the blob over 25GbE (about 3 GB/s) would be slower than the SSD, so only compute-there makes sense.
- **Why it's lossless.** As A2.
- **Cheapest disproving test.** X14's pending run (µs per expert on the i7) and an RDMA echo of a 10 KB row. Kill if the total exceeds 120 µs per expert.
- **Upside (guess).** Cold misses 3-5x cheaper than the SSD for up to about 28 GiB of experts.
- **Closest covered line.** "Second PC as a remote CPU expert worker (send activations, return outputs)" (backlog) and "Experts beyond RAM: file tier with direct reads (used for DeepSeek; Qwen4 fallback)" (planned: "direct reads +15-48 % over the page cache; stand-ins ran 14-51 tok/s"). **New:** the same worker as a capacity tier, ranked against the SSD.

### C4. Give SSD-read experts a window of life, then let the prompt pick the RAM set

- **What it is.** Three steps. (a) An expert read from the SSD lives in a stage buffer that is recycled after 3 layer changes or 256 assemblies, so in unbuffered mode the next window, 48 layers later, reads it again. Add a small pinned victim cache that holds SSD-read experts for at least one full window. (b) Price upstream's opt-in STRATA_RAM_ADAPT=n with STRATA_RAM_ADAPT2=1 (`generate.cpp:24038`, `16675`): it promotes experts into the RAM copy and seeds the policy from the prompt's routing at a limited weight. I did not find it in your list. (c) Stronger: rebuild the RAM set from the prompt read's full census before the first decode token, with the SSD reads staged during the read.
- **Why it could work here.** One 2026 measurement (Lan) puts expert reuse between consecutive tokens at 36-49 %, so re-reads are common. The prompt covers a conversation's domain before decode starts.
- **Why it might fail.** RAM_ADAPT may already capture most of it. Reuse on your model may be lower. A census rebuild thrashes if 3-4 agents alternate. Page-cache mode already keeps re-reads in RAM, though you measured direct reads 15-48 % faster.
- **Why it's lossless.** Placement only.
- **Cheapest disproving test.** One file-tier run with a counter: the share of direct reads whose expert was read within the previous two windows; kill (a) under 20 %. From B1's trace: the share of decode routes to experts the prompt never routed; kill (c) above 2 %.
- **Upside (guess).** 30-50 % fewer SSD reads in decode.
- **Closest covered line.** "New io_uring SSD expert reader / buffer manager; chat-cache spill to NVMe" (backlog: "only if the existing O_DIRECT tier proves the bottleneck") and "Re-seed borrowed slots from the prompt's own routing; save residency per conversation" (backlog). **New:** the 3-layer buffer lifetime found in the code, RAM_ADAPT2 priced, and a census rebuild at the RAM / SSD boundary.

### C5. Switch requests on an SSD stall

- **What it is.** With two or more agent requests active, when one window blocks on an SSD read, run a window of another request.
- **Why it could work here.** You care about total throughput for 3-4 agents. In arena mode the 5080 is about 95 % busy, so interleaving buys little, but SSD stalls open gaps of 200 µs and more each.
- **Why it might fail.** One live session is a design assumption. Two resident sessions cost VRAM (B4's problem again), and switching mid-window means two fixed-width graphs in flight. If C1-C4 work, stalls are too rare to matter. It raises throughput, never single-stream speed.
- **Why it's lossless.** Scheduling only.
- **Cheapest disproving test.** From a file-tier run, sum stall time per window. Kill under 10 % of window time.
- **Upside (guess).** Up to the stalled share of time, as total tokens per second.
- **Closest covered line.** "Concurrency for Flash-Next: two requests at once (anti-phase interleave or batch slots)" (parked: "filling every gap is worth ~1.05x"). **New:** only where stalls exist; your own re-check per model with the GPU-busy test is the trigger.

## 5. Already on your list, worth moving up

- **Long-context decode.** "Certified two-pass sparse-attention index selector (STRATA_SELECT_TWO_PASS, upstream v0.2.12)" is planned for "its check mode first (identical ordered ids), then cold 128K / 256K reads". Measure decode after ~128K in the same gap: the extra 1.1 ms of GPU wait there is your 10 % long-context cost, and agents live at long context.
- **Restarts.** "Prefix cache with RAM + file tiers that survives restarts (engine I)" is backlog ("not reviewed"). The served log in the profile shows 10 engine starts in 36 hours; each one drops every parked agent context (13-27 s to re-read 64K-128K). HiState reports recovering 85-87 % of reusable tokens with recurrent checkpoints on SSD. Upstream's conversation cache has an SSD spill tier (`generate.cpp:14606-14640`) with persistence across restarts off.
- **Switches in the r28 source that I did not find in IDEAS-COVERED.** Price these before building anything: STRATA_RAM_ADAPT and STRATA_RAM_ADAPT2; STRATA_IO_PREFETCH and STRATA_IO_PF_SCHED (read-ahead for the file tier); STRATA_PROMPT_DIRECT; STRATA_PARK_ASYNC and STRATA_PARK_VRAM_MIB; STRATA_CKPT_ASYNC; STRATA_PREFILL_LM_TOKENS.
- **The un-itemised 79 % of a prompt read.** STRATA_PREFILL_TIMING reports far more phases than the four in the 11-05 profile, including *wait copy*, *dequant*, *gemm gate/up*, *gemm down*, *combine*, host staging and host sync (`prefill.cpp:4113-4121`, `8411-8415`). One run on R28 sizes B1 and B2.

## 6. Looked at and dropped

- **Dropping late draft columns mid-window.** Windows are fixed-width graphs with no row-drop mechanism, and a 0.2-0.3 ms stall is cheaper than a column.
- **Truncating the draft distribution like the target's.** Already done: *q* is the processed distribution, held as integer counts out of 2^24 (`sampler.cu:1149-1273`).
- **Tensor cores for prompt experts.** Already int8 `mma.sync`.
- **Skipping last-layer expert work on prompt rows.** No skippable case found; the draft layer's prompt pass runs per chunk on those rows.
- **Releasing pool work while the plan is computed.** The plan is published before the pool starts (`expert_source.cpp:5768`), and the whole plan is 0.6-0.8 ms a window.
- **Overlapping the GDN scan with expert work.** They share the main stream, and it needs two chunks in flight. Layer-major gets the useful part free: experts can be staged under the layer's mixer pass.
- **Exclusive RAM / VRAM residency as a new tier.** Resident mode already works that way.
- **Runahead on an SSD stall.** One stall buys about one layer of lookahead.
- **NVMe straight to VRAM.** NVIDIA's peer-to-peer storage path lists data-center cards only; no GeForce path found.
- **The integrated GPU.** It shares the DDR bus; no documented benefit.
- **PGO, LTO and BOLT for host code.** Host-side serial work is about 1.4-1.6 ms of a 15-24 ms window, so the gain is under 1 %.

## 7. Ranking, first picks and the week

### Ranking by expected upside x chance (both guesses)

| # | idea | if it works | chance | first test |
|---|---|---|---|---|
| 1 | C1 admissions in resident mode | keeps most of +12.7 % decode on an overflowing model | 50 % | desk replay + one GPU gap |
| 2 | C2 one SSD pass per super-chunk (B1 is its rehearsal) | 5-15 s per 128K prompt at 16-32 GiB on SSD | 55 % | one GPU gap |
| 3 | A2 second PC as a memory channel (and C3) | +4 to +20 % agent decode | 25 % | one replay, then X14 |
| 4 | A3 prompt-census helper | +2 to +6 % agent decode | 35 % | desk replay |
| 5 | B4 restore the next conversation while idle | 0.3-0.8 s per agent switch | 50 % | one timing run |
| 6 | A1 coin-aware draft length | +1 to +3 % decode | 55 % | desk replay |
| 7 | A5 GDDR7 offset | +1 to +4 % decode | 40 % | 30 minutes |
| 8 | B2 v2 kernel generator | +2 to +5 % prompt | 45 % | one timing run |
| 9 | B3 interior checkpoints | up to 3.4 s per affected request | 40 % | one day of logging |
| 10 | C4 window of life + RAM_ADAPT2 | 30-50 % fewer SSD reads | 50 % | one counter |
| 11 | A4 DDR5 streaming profile | 0 to +5 % decode | 30 % | one hour + memtest |
| 12 | B5 prewarm reads | seconds per fetched page | 70 % | agent-side only |
| 13 | A8 fence off the tools | +5 to +15 % under load, 0 otherwise | 50 % | one replay pair |
| 14 | A6 model-free split | +1 to +2.5 % | 30 % | desk, from X9 |
| 15 | A7 staging in anti-phase | +1 to +2 % | 25 % | rerun X11S gated |
| 16 | C5 switch on stall | throughput only | 15 % | after C1-C4 |

The units differ (decode, prompt seconds, overflow), so read the order as where I would spend the next hours, not as a single scale.

### The three craziest-but-plausible I'd try first

1. **A1, the coin.** It sounds like cheating and is provably not, the code already has the coin at draft time, and the test is an afternoon on a capture you own.
2. **A2, the second PC as memory, not as a CPU.** The ceiling replay needs no network code and settles whether any cold-path bandwidth idea (A2, A4, C3) deserves a build.
3. **A3, the prompt census for the helper.** The data is one existing hook away, and the helper is the one cache that has never adapted.

### One week for the top five (C1, C2 with B1, A2, A3, B4)

GPU steps sit in weekday 6 AM-6 PM gaps; everything else is desk work.

- **Day 1 (desk).** Three replays from data you have: C1's churn-set count and A3's oracle helper set on B1's routing trace, and A1's coin replay on the BV capture as a free rider. Add two log lines for B3 and B4: matched checkpoint length against longest common prefix, and the phase times of a park and a return.
- **Day 2 (GPU gap).** The free-cold-path replay (ceiling for A2, A4, C3). The full STRATA_PREFILL_TIMING table on R28 at 8K, 64K and 128K. Layer-major on the 5080 alone at 64K and 128K, with long40 KL (B1).
- **Day 3 (GPU gap).** Flash-Next in resident mode against arena mode, 4 v 4, to size the admission loss on the served build (C1). The B4 timing run with three interleaved conversations, including STRATA_PARK_ASYNC and STRATA_PARK_VRAM_MIB if your chat-cache path honours them.
- **Day 4 (GPU gap).** Flash-Next forced onto the file source at 64K: chunk-major against layer-major read time (C2), plus the repeat-read counter for C4. X14's pending run on the i7 (A2).
- **Day 5 (desk, then one gap).** Decide at your +3 % bar. If the churn set is small, patch the guard for copy-holding victims and run exact7 with the admission read-back and a negative control. If the helper replay moved 3 points or more, prototype the between-requests rewrite. A1 gets its gate table only if the replay lands at the top of its range.
- **Days 6-7 (desk).** Write up; start the network worker only if day 2's ceiling was +8 % or more on the coding replay.

## Sources

Your documents and code:
- PROFILE-PACK.md (engine-speed-1111), IDEAS-COVERED.md (engine-speed-1209), ROUND-FINAL.md (engine-speed-1117) in KarlGrier/local-ai-setup.
- KarlGrier/Strata, branch `r28-port0228`, commit 72fc38d (read, not run).

Papers (2026 items read as abstracts or summaries):
- [DSpark](https://arxiv.org/pdf/2607.05147) · [SpecDec++](https://arxiv.org/abs/2405.19715) · [Cascade: utility-driven speculative decoding for MoE](https://arxiv.org/abs/2506.20675)
- [Apto](https://arxiv.org/pdf/2611.01859) · [Lan: MoE verification cost model](https://arxiv.org/pdf/2610.34440) · [MoE-Infinity](https://arxiv.org/abs/2401.14361)
- [FrontierReplay](https://arxiv.org/pdf/2611.26020) · [HiState](https://arxiv.org/pdf/2610.41508) · [Marconi](https://arxiv.org/abs/2411.19379)
- [KVFlow](https://arxiv.org/abs/2507.07400) · [TraceLab agent traces](https://arxiv.org/pdf/2606.30560)

Hardware and operating system:
- [TechPowerUp: DDR5 scaling with Zen 5](https://techpowerup.com/review/ddr5-memory-performance-scaling-with-amd-zen-5/single-page.html) · [TechSpot: is DDR5-8000 worth it](https://www.techspot.com/review/2972-ddr5-8000-worth-it/) · [Phoronix: Ryzen 7 9700X with DDR5-8000](https://www.phoronix.com/review/ryzen-7-9700x-ddr5-8000/4) · [OCinside AM5 DDR5 guide](https://www.ocinside.de/workshop_en/amd_ryzen_7000_9000_ddr5_oc_guide/4/)
- [NVML device commands](https://docs.nvidia.com/deploy/nvml-api/group__nvmlDeviceCommands.html) · [nvoc for RTX 50 on Linux](https://dev.to/martinstark/nvoc-linux-ocuv-cli-utility-for-rtx-50-series-3fgd) · [Tom's Hardware: Afterburner and GDDR7 to 36 GT/s](https://www.tomshardware.com/pc-components/gpus/msi-afterburner-update-enables-rtx-50-series-owners-to-push-their-gddr7-vram-up-to-36-gt-s) · [Igor's Lab: Blackwell overclocking guide](https://www.igorslab.de/en/geforce-rtx-5090-rtx-5080-rtx-5070-ti-and-rtx-5070-significantly-faster-a-blackwell-overclocking-guide-not-just-for-dummies/1/) · [TechPowerUp: RTX 5080 specs](https://techpowerup.com/gpu-specs/geforce-rtx-5080.c4217)
- [Linux resctrl documentation](https://www.kernel.org/doc/html/v7.0-rc4/filesystems/resctrl.html) · [hwcooling: memory read table](https://www.hwcooling.net/wp-content/uploads/2023/11/intel-core-i9-14900k-g302.html)
- [TUM thesis: RDMA round trips](https://db.in.tum.de/~fent/papers/Thesis%20Optimizing%20Network%20Latency%20for%20Transactions.pdf) · [HERD (SIGCOMM 2014)](https://www.pdl.cmu.edu/ftp/Storage/herd-sigcomm2014.pdf)
- [StorageReview: Samsung 9100 PRO](https://www.storagereview.com/review/samsung-9100-pro-ssd-review) · [Tom's Hardware: 9100 PRO temperatures](https://www.tomshardware.com/pc-components/ssds/samsung-9100-pro-ssd-review/3) · [NVIDIA GPUDirect Storage P2PDMA guide](https://docs.nvidia.com/gpudirect-storage/troubleshooting-guide/nvme-p2pdma-troubleshooting.html)

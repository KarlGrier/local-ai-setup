<!-- Outside report (Fable xhigh, 2026-12-10); byline removed, text otherwise unchanged. -->
# Bold lossless speed ideas for Strata: decode, prompt read and Qwen4 overflow


## What this is built on

All three files were read in full: the 11-11 profile pack, the 12-09 covered list and the r24 final report. Where they disagree, the covered list's Setup and "Current profile" numbers for R28 are used: decode is 118-160 tok/s by workload and cold reads are 4,456-4,834 tok/s.

- Every "upside" below is a guess and is labelled so. None of it is measured.
- Each idea quotes its closest line in IDEAS-COVERED and says what differs.
- Three ideas (A3, A6, A7) re-open lines already on the list with a changed mechanism. They are flagged, not passed off as new.
- "Lossless" follows the list's rule: bit-exact, rounding-level with the NLL + KL check, or distribution-preserving by construction.
- The list says R28 (v0.2.28) is served and port-0229 is still in its gates. Nothing below depends on which of the two is running.

## What your own numbers say the walls are

Four readings of the R28 tables drive most of the ideas. Each is arithmetic on your numbers, not a measurement, so each deserves a ten-minute check before anything is built on it.

**1. The 5080's part of a window barely depends on window width.**

| Workload (R28) | Window width | Wait for the 5080 (ms) | CPU pool (ms) | CPU pool per column (ms) |
| --- | --- | --- | --- | --- |
| Short answers | 3.02 | 7.65 | 4.29 | 1.4 |
| Coding replay | 4.16 | 8.88 | 7.77 | 1.9 |
| Tool-calling replay | 4.90 | 9.54 | 10.26 | 2.1 |

The three rows fit 4.6 ms + 1.0 ms per column. A column is cheap on the 5080 and expensive on the CPU side. The fixed 4.6 ms matches one pass over about 3.4 GiB of dense weights (attention 1.46, hyper-connections 1.20, GDN 0.44, shared expert 0.14, router 0.12 GiB) at roughly 780 GB/s. That match is an inference from header sizes.

**2. The DRAM bus is idle for more than half of every window.** The per-layer host phase is 4.93 of 14.94 ms on short answers (33 %), 8.58 of 20.58 ms on coding (42 %) and 11.14 of 23.84 ms on tool calls (47 %). During the wait for the 5080, about 160-200 µs per layer, the pool spins and nothing streams. X11's shadow copies cut the pool's DRAM rate from 54.8 to 47.8 GB/s, and the earlier warming "competes with the pool for DRAM". As far as the list tells, both overlapped the pool phase, and no listed idea confines speculative reads to the idle phase.

**3. A cold prompt read pays a fixed cost per chunk.** Chunk times fit roughly 0.3-0.6 s plus 0.15-0.19 ms per token: 0.83 s for 1,370 tokens and 0.99 s for 2,677 on the 11-11 build, 1.82 s for 8K and about 3.3 s per 16K chunk on R28. The stock comparison agrees: streaming the non-resident experts 8 times instead of 4 cost 7-8.5 %. A 64K read pays the fixed part 4 times and a 128K read 8 times.

**4. On NVMe, each 1 % of routed experts costs about 15-20 % of decode.** A 4-column window routes about 1,900 expert entries. One percent of them is 19 reads of about 2 MB, which is 2.7 ms at 14 GB/s before per-read latency, on a 15-21 ms window. "Without collapsing" therefore means an SSD share well under 1 %, or reads that are hidden.

## A. Decode speed

Nine ideas. A1, A2 and A4 are new mechanisms. A3, A6 and A7 re-open listed lines. A5, A8 and A9 are smaller.

### A1. Retrain the MTP draft layer to survive its own states (loop-aware fine-tune)

- **What:** Fine-tune only the MTP draft layer and draft head so they stay accurate when fed their own hidden states at depths 2-7. Train on hidden states and target rows captured from your own traffic, then requantize the layer to today's format. The verifier is untouched.
- **Why here:** A deeper column costs the 5080 about 1 ms, so depth is cheap if drafts are accepted. Coding windows offer about 3.2 drafts and commit 2.3; short answers offer 2.0 and commit about 1.0. A write-up of the DLoop preprint (NAVER AI Lab, October 2026) reports that loop-aware training took the Qwen3.5-9B MTP module's acceptance length from 3.32 to 6.70.
- **Why it might fail:** Flash-Next's head may already be trained this way, and then there is no gap to close. Engine B's tuned layer was a wash. It needs the full-precision MTP tensors and a training loop. Every extra column still brings 1.4-2.1 ms of CPU pool. DLoop reports its smallest gains on chat, and its code is not released.
- **Why lossless:** Under STRATA\_SPEC\_EXACT the output distribution does not depend on the drafter. The sampled-distribution test re-checks it.
- **Cheapest disproof:** Desk, one hour: conditional acceptance by depth from the per-depth acceptance logs. If acceptance given "reached depth k" is flat from depth 1 to 4, the head is already loop-robust: drop. If it falls 8 or more points by depth 3, run a matched replay that compares depth-k drafts with fresh depth-1 drafts at the same positions.
- **Upside (guess):** +5-20 % decode on coding and tool traffic, 0-5 % on prose.
- **Closest line:** "Retrain the MTP head for acceptance length - dropped - outside this round's lossless brief; low expectation after the tuned-layer wash". New: it is inside the brief, because a drafter cannot change the sampled distribution; the objective is robustness at depth, not depth-1 accuracy; and there is now a published result on a Qwen MTP module against the low expectation.

### A2. Phase-gated pre-read: spend the idle bus on next-layer guesses

- **What:** While the host waits for the 5080, each pool worker pre-reads its own slices of the experts a predictor names for the layer about to be routed. Reads stop dead at the router doorbell. The plan then sends warmed experts to the CPU and leaves the rest to the PCIe share.
- **Why here:** One 5080 wait of about 160 µs is 9-12 MB of bus time at 55-77 GB/s. The predictor's own router read takes about 2.5 MB of it, which leaves room for three to five experts. A worker's slice of one expert is about 130 KB, so those slices fit its 1 MB L2. The predictor runs on a spare core, which avoids X11's +0.74 % router pass on the 5080. Madan et al. (March 2026) add each selected expert's mean output before the next router and report about 90 % recall of routed experts on Qwen3-30B-A3B.
- **Why it might fail:** Recall on misses, which are cold experts, will be far below recall on all routed experts; X11 saw 26-31 %. Workers must stop within a few microseconds. The predictor needs every column's quantized row, not only the rows CPU experts use today. X9 found the 5080 waits only 0.74 ms a window for CPU rows, so the gain arrives only if the share controller moves PCIe work onto the faster CPU. If the r6-r12 warming was already confined to the 5080 wait, this is dead.
- **Why lossless:** The kernels are bit-exact; only cache contents change. Any share shift is the same rounding-level class as today's live PCIe share.
- **Cheapest disproof:** A dummy gated streamer, 2-3 hours: workers stream 4, 8 and 12 MB of random arena bytes only during the 5080 wait. If ms per window rises more than 0.5 % at 8 MB, the bus is not free: drop. Then score miss recall offline on the B1 trace and kill below about 35 %.
- **Upside (guess):** +2-7 %.
- **Closest lines:** "Next-layer CPU-cache warming of expert weights - dropped - exact but -6.5 % served: its reads compete with the pool for DRAM" and "Second CCD for a predictor or polling thread - dropped - the pool already spans both CCDs". New: reads are confined to the phase when the pool is idle, the target is each worker's private L2, and the predictor costs the 5080 nothing.

### A3. A second DRAM bus: the second PC as an exact remote pool

- **What:** Keep copies of the cold-tail experts in the second PC's RAM. At each router doorbell, send it the layer's quantized rows and the list of experts assigned to it; it returns their outputs. The main arena stays whole as the fallback.
- **Why here:** On stock, 12 or 16 workers were "inside noise" because the pool is bus-bound, so a second bus is the only CPU-side resource that still scales. The traffic is a few KB out and a few tens of KB back per layer, nothing next to 2 MB per expert. Short warm follow-ups, which stream hundreds of experts for a few hundred tokens, are bound by the same bus and gain too.
- **Why it might fail:** One round trip per layer must hold a p99 near 25 µs. That means the ConnectX-4 pair with RDMA or busy-polled raw frames, not TCP on the X550s. The i7 has AVX2 only and probably slower memory. The share controller needs a third leg. It is the largest build in this report.
- **Why lossless:** Integer block sums are identical on AVX2 and AVX-512. Experts are assigned by a rule in the plan, not by a race, so runs repeat. The float tail must match the pool's order or pass as rounding-level.
- **Cheapest disproof:** Two hours, no GPU: an echo of the real payload sizes between the PCs with both machines loaded, plus the pending X14 run on the i7. Kill if the p99 round trip exceeds 25 µs or the i7 streams under about 35 GB/s.
- **Upside (guess):** +8-20 % on coding and tool traffic, +5-10 % on short answers.
- **Closest line:** "Second PC as a remote CPU expert worker (send activations, return outputs) - backlog - step 1 (X14, a CPU-only AVX2 kernel benchmark) is built and harness-checked here; the second-PC run is pending". This is that line. New: the bus argument for why it scales when local cores do not, copies rather than moves, rule-based assignment for repeatability, and a latency kill number. It also carries C1.

### A4. Shared-window decode for 2-4 agents

- **What:** Put two to four live requests in one verify window. Each keeps its own MTP chain, and the window's columns go to whichever request's next draft is most likely to be accepted. Dense weights are read once for all of them.
- **Why here:** The 5080's fixed 4.6 ms is paid once per window whatever the columns hold. A second request's depth-1 column is accepted far more often than the first request's depth-5 column. Estimated from your table: two short-answer requests take 29.9 ms as separate windows and about 24.4 ms shared, which is +22 % total tok/s. Two coding requests gain about 16 %, four short-answer requests about 35 %.
- **Why it might fail:** The 4.6 ms may be a cross-workload artifact. D1 found "a second group adds a 101-112 us dense pass per layer"; if a second sequence needs its own pass over the weights, the gain is zero. Each extra request needs resident KV and GDN state in VRAM. Windows wider than 8 columns need new buffers. Window shape changes rounding, as your IQ\_MT\_MIN line records. It does nothing for a single request.
- **Why lossless:** Each column's arithmetic is unchanged, and shape effects are the rounding-level kind you already gate. Each request's distribution is preserved by its own exact chain.
- **Cheapest disproof:** Desk, two hours: regress the wait for the 5080 on width inside one workload, from the stored decode-timing lines. Drop if the intercept is under 3 ms. Then read whether D1's second dense pass re-reads weights or only repeats per-sequence work.
- **Upside (guess):** +15-35 % total tok/s with 2-4 live requests; nothing for one.
- **Closest lines:** "Two requests in one verify window; --batch 4 - dropped - pairs finish 20 % later; batch slots cut the cache from 4,585 to 2,781 slots" and the parked concurrency line, "filling every gap is worth \~1.05x". New: the gain is not gap-filling but amortizing the width-independent 5080 cost; both requests draft, which r7's slots did not; and the window's existing column buffers are shared, so the cache keeps its slots.

### A5. DDR5 at 7000+ in 1:2 mode

- **What:** Run the memory at 7000-7600 MT/s with the memory controller at half the memory clock, judged only by your bandwidth test.
- **Why here:** The pool, the PCIe copies and short prompt chunks are bound by DRAM bandwidth, 77 GB/s measured. Streaming does not care about the latency penalty of 1:2 mode. In 1:2 the controller clock, which is the usual limit near 6200-6400 in 1:1, is out of the picture.
- **Why it might fail:** A 2x48 GB kit may not train much past 6800. Published Zen 5 scaling tests found little gain from 8000 in ordinary applications. Any memtest error makes it not lossless, as 6200 showed.
- **Why lossless:** Only if error-free: a full memtest pass first, then exact7.
- **Cheapest disproof:** One BIOS session: 7200 in 1:2 with loose timings, then the bandwidth test. Drop below 85 GB/s or on the first memtest error.
- **Upside (guess):** +2-6 % decode, more on short warm follow-ups.
- **Closest line:** "RAM at 6200 MT/s - dropped - unstable (memtest errors); 6000 MT/s since". New: 1:2 mode, and bandwidth as the only score.

### A6. GDDR7 clock offset on the 5080, and a sleep-state audit of the helper link

- **What:** Raise the 5080's memory clock in steps and serve at the highest error-free step. Separately, check that the chipset x4 link to the 4060 Ti never enters ASPM L1 between its 46.6 launches a window.
- **Why here:** If the fixed 4.6 ms is a bandwidth-bound pass over dense weights, memory clock is the only lever on it found here. The helper costs 0.72 ms of waiting a window (11-11 profile), and a link that naps between launches would explain part of that.
- **Why it might fail:** The fixed part may be compute or launch overhead, not bandwidth. The driver may not expose clock offsets on a card with no display attached. ASPM is probably already off under load.
- **Why lossless:** Only if error-free. Graphics memory links carry error detection and retry, which tends to turn a marginal clock into a slowdown rather than wrong bytes, but that is not a guarantee. Gate it with the slot read-back and repeated exact7 at the chosen step.
- **Cheapest disproof:** One hour with sudo: step the offset and run the fixed-work replay at each step. No change in the 5080 wait means the fixed part is not bandwidth: drop. For ASPM, read LnkCtl in `lspci -vv` for the helper and its bridge; five minutes.
- **Upside (guess):** +2-6 % from the clock, 0-2 % from the link.
- **Closest line:** "Bandwidth-wall probes: fewer workers, DDR / GPU memory clock steps, link cap, memory-controller counters (X5) - dropped - the worker sweep ran (A4); the clock and counter arms need root or BIOS, recorded as limits". New: a served setting with an integrity gate rather than a probe, and it doubles as the test of reading 1.

### A7. Neuron-major expert records: zero-skip that skips bytes, and striping one expert across paths

- **What:** Store each expert's down projection by hidden unit, next to that unit's gate and up rows. A zero in the int8 hidden row then skips 1,280 contiguous bytes instead of scattered multiplies. Because each hidden unit's record is self-contained, one missed expert can also be split between the CPU pool and the PCIe share by hidden-unit range.
- **Why here:** The miss path is priced in DRAM bytes, and down is 40-47 % of an expert's bytes. Striping removes whole-expert granularity from the share controller: a layer with one miss finishes when both paths finish, not when the slower one does.
- **Why it might fail:** The census may find few zeros. Int8 rows scale to their own block maximum, and SiLU outputs are not sparse the way ReLU outputs are; then only striping is left. Column-wise accumulation costs more instructions per byte and could turn the pool core-bound. It needs new kernels on every tier.
- **Why lossless:** Skipped terms are exact zeros. Per-block integer sums equal the row-major sums, since integer addition is order-free. Keeping the float tail in today's order makes zero-skip bit-exact. Striping changes quantization blocks and would need the NLL + KL check.
- **Cheapest disproof:** The X7 census, binned by layer and quant block, on hidden rows exactly as the kernels quantize them; 2-3 hours with a logging switch. Kill below about 30 % zeros.
- **Upside (guess):** +2-8 % if zeros reach 40 %; 0-3 % otherwise.
- **Closest lines:** "Exact-zero census and zero-skipping in expert kernels (X7) - backlog - needs its own logging switch and a gap; 5 % of CPU down bytes is worth \~0.8 % of a window" and "Split one missed expert: gate/up on the CPU, the down projection on the GPU - backlog". New: the transposed layout that turns zeros into skipped DRAM bytes, the split by hidden unit rather than by projection, and two-step NVMe reads for section C (gate and up first, then only the live down columns).

### A8. A cross-session datastore drafter on the second PC

- **What:** Index everything this box has generated or read (past agent sessions, repository files, tool-call JSON) in a suffix array on the second PC. Offer a copied span as the draft only where the match is long and MTP's own first draft agrees.
- **Why here:** Agent traffic repeats across sessions, not only inside one context: tool-call scaffolding, paths, boilerplate. The index uses no main-PC DRAM. Drafting from an external datastore is the REST line of work, and SSSD (ACL 2026) pairs n-gram matching with hardware-aware speculation.
- **Why it might fail:** X10's hindsight ceiling of about 5 % for in-context copies suggests coverage is thin. Cross-session matches may be exactly the boilerplate MTP already gets right. The lookup must return over the LAN inside the roughly 2 ms draft phase.
- **Why lossless:** A draft is only a proposal, and exact speculative sampling accepts or corrects it. It is the same contract as the prompt-lookup drafter.
- **Cheapest disproof:** Offline, on the coding replay and stored session logs: the share of generated tokens inside matches of 8 or more tokens from earlier sessions that the in-context lookup does not already cover. Kill below about 5 %.
- **Upside (guess):** 0-5 % on agent traffic.
- **Closest line:** "Suffix-tree drafting, wider or slow-start copy windows, long copies verified as a prompt chunk (X10) - dropped - best causal policy +0.3 %, hindsight ceiling \~5 %; each wrong copy row costs \~3 ms". New: the source is every earlier session rather than the current context, it lives off the main DRAM bus, and it reuses the backlog R agreement rule to keep wrong rows rare.

### A9. Mid-stack column abort with draft carry-over

- **What:** If a deep draft column runs into a burst of CPU misses part-way up the stack, drop that column and all deeper ones from the window. Keep their draft tokens and offer the same tokens again next window.
- **Why here:** 27 % of draft columns on coding and 52 % on short answers end up rejected, and each column costs 1.4-2.1 ms of CPU pool. The decision uses misses actually observed, not predicted.
- **Why it might fail:** X12 found an expected-miss feature worth nothing in the cost gate, which suggests miss-awareness buys little at 45 µs a miss. The aborted column's work so far is wasted.
- **Why lossless:** The carried token is still the draft that was sampled from q, so the accept test sees the same proposal. Re-sampling the draft after an abort would bias the output and is not allowed.
- **Cheapest disproof:** Replay on the B1 trace: CPU-pool milliseconds per window spent on columns that were later rejected, counted from the layer where a miss-count rule would have fired. Drop below 0.5 ms a window.
- **Upside (guess):** 0-3 % in RAM. Its real use is C4, where a miss costs about five times more.
- **Closest line:** "Expected-miss feature in the cost gate (X12); pricing every draft depth - dropped - feature -0.03 %, re-tuned per-depth stop +0.17 % on held-out requests". New: the rule acts inside the window on real misses, and the carry-over is what keeps it exact.

## B. Prompt reading and time to first token (32K-128K agent prompts)

Five ideas. B1 and B2 attack cold reads. B3, B4 and B5 attack how often and how long agents wait on warm turns.

### B1. One-pass prompt read: layer-major order with a one-layer expert window

- **What:** Read the whole prompt through layer 1, then layer 2, and so on, keeping today's chunk boundaries as sub-batches inside each layer. Only one layer's experts are resident at a time. Each layer's outputs stay in VRAM for the next layer.
- **Why here:** Each expert is streamed once per prompt instead of once per chunk: 1 pass instead of 4 at 64K and 8 at 128K. One layer's 512 experts are about 0.95 GiB, so the read borrows roughly 500 cache slots instead of the 3,231 of the 11-11 build. In overflow mode it is the difference between reading the SSD tier once and once per chunk (C5).
- **Why it might fail:** Layer outputs for the whole prompt must be held: about 41 KB per token if all four streams stay in f32, so 2.7 GB at 64K and 5.4 GB at 128K, which only just fits in the freed slots. 256K needs two super-chunks. The fused prompt kernels may assume chunk-local scratch. Upstream's own switch was built for layer splits and changes summation order.
- **Why lossless:** Each (layer, chunk) cell gets the same inputs and runs the same kernel; only the visiting order changes. Built that way it should be bit-exact, with mid-prompt checkpoints still available per layer. The long40 logit files verify it.
- **Cheapest disproof:** Desk first: from PREFILL\_TIMING, the time per chunk that does not scale with tokens. Under 0.15 s per chunk: drop. Then one speed-only run of upstream's STRATA\_PREFILL\_LAYER\_MAJOR on cold 64K and 128K prompts.
- **Upside (guess):** +6-13 % on cold 64K-128K reads. It may also return the 1.5-2.3 % of decode that borrowed slots cost after long prompts.
- **Closest line:** "Layer-major / layered prefill - dropped - another summation order; upstream's switch targets layer splits; pinned off". New: a cell-preserving variant that keeps chunk boundaries, priced by expert passes saved rather than by layer splits, with a one-layer window that ends most of the slot borrowing.

### B2. Block-aligned integer tensor-core GEMMs for prompt experts

- **What:** Compute the prompt-expert matrix products with int8 tensor-core MMA whose K dimension equals the quant sub-block: 32 for IQ4\_NL and the types that scale per 32 weights, 16 for the types that scale per 16. Each MMA tile then yields exactly one block's integer sum. The block scales are applied in float afterwards, in today's order.
- **Why here:** Routed experts are 2.36 of about 5.4 billion multiply-adds per prompt token. At 4,834 tok/s the whole read runs near 26 trillion multiply-adds a second, a small fraction of what this card's integer tensor cores can do. The 11-05 phase profile attributes only about 21 % of a read to the GDN, attention and PLE phases.
- **Why it might fail:** The fused int8 prompt kernels may already run on tensor cores; the three files do not say. Unpacking codebook weights to int8 may dominate, not the dot products. Small per-expert batches may not fill tensor-core tiles.
- **Why lossless:** Integer sums are exact and independent of order, so each block sum is bit-identical to today's. The inputs are the same Q8 rows. This is unlike PROMPT\_ATTN\_IMMA, which quantized something that had been float.
- **Cheapest disproof:** Ten minutes: grep the prompt-expert kernels for mma. If they are already tensor-core, drop. If not, one afternoon: a standalone kernel for a single IQ4\_NL down matrix, checked bit-for-bit against the served kernel and timed.
- **Upside (guess):** +15-40 % on cold reads if the kernels use dp4a today; 0 if not.
- **Closest line:** "Int8 tensor-core prompt attention (PROMPT\_ATTN\_IMMA) - dropped - TTFT -2.7 % but changed top-1 picks below the floor". New: weights times already-quantized rows rather than attention, with tiles aligned to quant blocks so the integers match exactly.

### B3. NVMe prefix store with longest-prefix match across every past session

- **What:** Write a checkpoint (GDN states plus the K/V pages so far) to the Gen5 SSD at message boundaries and at the end of the tools block. Index all checkpoints in a trie keyed by token prefix. A new request starts from the longest prefix any earlier session has read. At boot, pre-read each harness's static head.
- **Why here:** A parked conversation is about 24 KB per token, so 128K tokens is about 2.9 GiB: 0.2 s from this SSD against about 26 s to read cold. The chat cache holds 16 conversations in 12 GiB, and the SSD can hold hundreds. New sessions and sub-agents of the same harness share a system prompt and a tool block.
- **Why it might fail:** If a harness puts volatile text (time, working directory) early in the prompt, shared prefixes are short. Steady warm turns already hit the chat cache, so the gain is confined to session starts, restarts and evicted chats.
- **Why lossless:** Restored bytes are the bytes that were computed. A prefix first read inside a prompt of another length had other chunk boundaries, which is the rounding-level case the chat cache already has.
- **Cheapest disproof:** Over a week of real traffic, log per request: prompt tokens, tokens the chat cache reused, and the longest prefix shared with any earlier request (an offline trie). The gap between the last two is the whole value. Drop below 5 % of tokens read.
- **Upside (guess):** seconds off each new session or sub-agent start; about 0 on steady warm turns.
- **Closest line:** "Prefix cache with RAM + file tiers that survives restarts (engine I) - backlog - not reviewed". New: longest-prefix match over all sessions rather than per-conversation slots, checkpoints at prompt-structure boundaries, a boot-time warm, and the measurement that prices it.

### B4. Use the tool wait: pre-read the turn as it will come back

- **What:** When a reply ends in a tool call, re-render the assistant turn the way the harness will send it back (thinking stripped, tool call re-serialized) and read it from the right checkpoint while the tool runs. The next request then reads only the tool result.
- **Why here:** The engine is idle for the seconds a tool runs. On agent loops the warm-turn first token (143 new tokens in 381 ms in the 11-10 example) is a large part of each short turn.
- **Why it might fail:** The saving is only the marginal 0.15-0.19 ms per token of the assistant turn; the tool result's chunk still pays its fixed cost. If the server already continues from decoded state when a turn returns unchanged, only thinking-stripped turns gain. A wrong guess of the harness's rendering wastes the pre-read.
- **Why lossless:** It is the same read, done earlier. If the returned turn differs by one token, the engine falls back to the checkpoint and reads normally.
- **Cheapest disproof:** From the served log: on warm agent turns, the share of prompt time spent re-reading tokens of the previous assistant turn. Drop below 20 %.
- **Upside (guess):** 0.05-0.5 s per agent turn, largest after long code-writing turns.
- **Closest line:** "Message-boundary / prompt-cache-tail checkpoints (upstream opt-ins) for an edited last message - backlog - low; warm turns only". New: doing the predictable part of the next read during the tool's run time.

### B5. Switch conversations by remapping, and park in idle time

- **What:** Leave every parked conversation's host K/V where it is, since it is append-only. On a switch, move only the VRAM-resident cells and the GDN states. Park incrementally (new pages only) when a response ends, not inside the next request.
- **Why here:** With several agents on the queue, every request is a conversation switch. A return takes 0.36-0.75 s today, and the 11-11 profile shows the park of a 54K conversation (106-128 ms) charged to the next request's prompt time.
- **Why it might fail:** The 0.36-0.75 s may be mostly re-reading tokens rather than copying. Mapped conversations keep their RAM, so 16 long ones may not fit in 12 GiB without the chat-cache spill that is on the backlog.
- **Why lossless:** No arithmetic changes; the same state is reached with fewer copies.
- **Cheapest disproof:** Sum park plus restore time per request over a recorded three-agent session. Drop below 5 % of wall time.
- **Upside (guess):** 0.1-0.6 s per switch; nothing for a single conversation.
- **Closest line:** "Custom chat cache patch (park conversations in RAM, 16 slots / 12 GiB) - adopted - back to a parked chat in 0.36-0.75 s". New: no copy on a switch, and parking made incremental and moved to idle time.

## C. Qwen4 Flash beyond RAM

Five ideas. By reading 4, the target is an SSD share of routed experts well under 1 %, so the first step is always one desk curve: SSD share against overflow size, from the B1 routing trace. The capacity levers already listed come before any of these: D2 frees 6.2 GiB and the chat-cache spill up to 12 GiB.

### C1. The second PC as the overflow tier: compute cold experts where they sit

- **What:** Put the coldest experts only in the second PC's RAM and compute them there, as in A3. The main PC never holds their bytes. The NVMe file remains the slow fallback if the link drops.
- **Why here:** Its 32 GB holds about 24 GiB of experts, some 12,500 at today's size. By estimate, a remote miss costs a 25 µs round trip plus about 50 µs of compute. An NVMe miss costs about 60 µs of latency, 143 µs of transfer, a DRAM write and then the same compute. If that board takes DDR4, four of your 16 GB sticks would double the tier.
- **Why it might fail:** Everything in A3, plus availability: the second PC must be up whenever the model is. Overflow beyond about 24 GiB still reaches the SSD.
- **Why lossless:** As A3.
- **Cheapest disproof:** A3's echo test, plus the desk curve. If the overflow at Qwen4's size is under D2's 6.2 GiB, this is not needed.
- **Upside (guess):** decode stays within 5-15 % of in-RAM speed for overflows up to about 24 GiB, where NVMe alone would lose 30 % or more.
- **Closest lines:** "Experts beyond RAM: file tier with direct reads (used for DeepSeek; Qwen4 fallback) - planned" and the second-PC line quoted in A3. New: the second PC as capacity rather than speed, with cold bytes that never cross a wire or the main DRAM bus.

### C2. A prompt-seeded RAM tier with free demotion

- **What:** Treat the RAM arena as a cache over the complete file on NVMe. Count routing during the prompt pass, and use that census to choose which experts sit in RAM for this conversation. Demotion is just dropping the copy. Admit an expert on its SSD read only if a frequency sketch ranks it above the coldest resident.
- **Why here:** The prompt pass routes every prompt token through all 48 layers, so a 64K prompt gives about 30 million routing samples before the first decoded token, and it reads every expert anyway. A wrong placement costs about five times more at this boundary than at the VRAM boundary. FlashMoE (January 2026) reports up to 51 % better hit rates than LRU or LFU from a learned recency-frequency policy on SSD-offloaded experts.
- **Why it might fail:** Round 12 put a better starting cache near 0 % at the VRAM boundary, and prompt routing may predict decode routing no better here. Reseeding per conversation means extra SSD reads at every switch.
- **Why lossless:** Placement only, the rounding-level class you already gate.
- **Cheapest disproof:** On the trace, the SSD share at 10, 20 and 30 GiB of overflow under a global frequency ranking, a per-request prompt-seeded ranking and a hindsight oracle. Drop if seeding does not cut the share by 30 %.
- **Upside (guess):** cuts the SSD share by 30-50 %; at a 1 % share that is 5-10 % of decode.
- **Closest line:** "Re-seed borrowed slots from the prompt's own routing; save residency per conversation - backlog - trace replay not run this round; round 12 put a better starting cache near 0 %". New: the same signal applied at the RAM-SSD boundary, where misses cost more and demotion is free.

### C3. Token-keyed cold-expert prefetch, issued a window ahead

- **What:** Learn a table from (token or 3-gram, layer) to the SSD-tier experts it tends to route to. When the drafts for the next window are known, read the predicted experts into a staging buffer.
- **Why here:** Drafts exist 15-20 ms before their columns reach deep layers, which hides the whole NVMe latency when the guess is right. The SSD is otherwise idle: 14 GB/s is about 140 experts of prefetch budget per window. Cold experts are plausibly cold because their trigger tokens are rare, and the PLE n-gram input makes early-layer routing close to a function of the last three tokens. That second point is a hypothesis.
- **Why it might fail:** The miss-follows-miss table reached only 10-13 % recall. Deep-layer routing depends on context, not tokens. Every prefetched expert is a 2 MB DRAM write, so the volume must stay inside the idle phase of reading 2.
- **Why lossless:** Prefetch moves bytes; the kernels and routes are untouched.
- **Cheapest disproof:** On the trace, split in half: recall of SSD-tier routes by layer at a budget of two wasted reads per hit. Drop below 40 % overall.
- **Upside (guess):** hides 30-60 % of SSD reads in early and middle layers.
- **Closest line:** "Other staging predictors: near-miss readahead from router ranks 11-32, miss-follows-miss table - dropped - 10-13 % recall vs the router predictor's 26-31 %". New: the key is the token, the lead is a whole window, and the target is the SSD tier, where a hit saves about 200 µs instead of 45.

### C4. Scout columns: runahead for the SSD tier

- **What:** When a draft column needs an expert that is still on the SSD, do not stall the window. Let that column and the deeper ones continue with a stand-in for the missing expert (its mean output, or a low-rank surrogate), mark them scouts, issue reads for everything they route to, and throw their results away. Their draft tokens carry over unchanged and are verified exactly next window, with the experts staged. Column 0 always waits for its own reads.
- **Why here:** It is runahead execution from CPU design: a miss becomes a prefetch generator instead of a stall. Stalls are then paid on one column instead of on every column.
- **Why it might fail:** It doubles the work of draft columns. By this report's arithmetic it only pays once the SSD share passes about 3 %, where decode is already near half speed; below that, plain stalls are cheaper. Scouts drift as stand-ins accumulate, so late-layer prefetches go wrong.
- **Why lossless:** Nothing a scout computes is committed or used in an accept test. The carried token keeps the proposal distribution, as in A9. SPICE (August 2026) puts surrogate outputs into the result and reports 2-4 point accuracy drops; here the surrogate never leaves a discarded column.
- **Cheapest disproof:** The desk curve. If Qwen4's SSD share after C1 and C2 is under 3 %, do not build it.
- **Upside (guess):** +5-15 % over stalling at a 5 % share; nothing below about 3 %.
- **Closest line:** "Full runahead (the GPU runs layer L+1 on the partial residual to learn routes early) - backlog - X11's stage 1 stopped on the copies' DRAM cost, which runahead's copies would pay too". New: the runahead is a whole draft column across all remaining layers, its lead is a window rather than a layer, and the carry-over makes dropping the column exact.

### C5. One SSD pass per prompt

- **What:** In overflow mode, read prompts in B1's layer-major order so each SSD-tier expert is read once per prompt.
- **Why here:** A 16K chunk touches every expert, so chunk order re-reads the entire SSD tier for each chunk. With 30 GiB on the SSD that is about 2.1 s per chunk at 14 GB/s: about 8.6 s added to a 13.3 s read at 64K, and twice that at 128K. Layer-major order pays the 2.1 s once.
- **Why it might fail:** As B1. Inside a layer the SSD still has to deliver that layer's cold experts ahead of the GPU, which needs readahead in layer order.
- **Why lossless:** As B1.
- **Cheapest disproof:** B1's test, run with the file tier forced on for a slice of experts.
- **Upside (guess):** at 30 GiB of overflow, cold 64K reads about 40 % faster than chunk order and 128K reads about 50 % faster.
- **Closest line:** "Lay cold SSD experts out in co-request order - backlog - only if Qwen4 spills experts to the SSD". New: change the read order so layout matters less; in layer order the SSD tier is one sequential pass per layer.

## Looked at and not proposing

- **The integrated GPU.** Nothing found survives the line "iGPU as a compute tier - dropped - it shares the saturated DDR bus". Any real work it could take needs weight bytes from that same bus.
- **Hierarchical speculative decoding** (Zhou et al., January 2026). A lossless verification rule from the Qwen team. Your capture priced block verification at +0.175 % committed tokens, so the same order is likely here. It can be re-scored on that capture in an hour.
- **SPICE** (August 2026). Its surrogate outputs replace real experts and cost 2-4 accuracy points, which breaks the rule. Only the surrogate idea is borrowed, inside C4's discarded columns.
- **Speculating experts** (Madan et al., March 2026). Its speculative-execution mode runs predicted experts in place of routed ones, which is approximate. Only its predictor is borrowed, in A2.
- **DLoop's gate on its own.** "Draft until unsure, then verify once" is what DRAFT\_CUM and the cost gate already do. The part the setup lacks is the loop-aware training in A1.

## Ranking

A4 ranks first if two or more requests are usually live; for a single request the top three are B2, A3 and B1. Score is the midpoint of the upside guess times the chance it works on this setup. Both inputs are guesses, so the order means more than the numbers.

| Rank | Idea | Upside midpoint (guess) | Chance (guess) | Score | Applies to |
| --- | --- | --- | --- | --- | --- |
| 1 | A4 Shared-window decode | +25 % total tok/s | 30 % | 7.5 | 2-4 live requests only |
| 2 | B2 Block-aligned tensor-core prompt GEMMs | +27 % cold read | 20 % | 5.4 | cold reads |
| 3 | A3 Second DRAM bus | +12 % decode | 35 % | 4.2 | decode, warm follow-ups, and C1 |
| 4 | B1 One-pass prompt read | +9 % cold read | 45 % | 4.1 | 64K+ reads, and C5 |
| 5 | A1 Loop-aware MTP fine-tune | +11 % decode | 30 % | 3.3 | coding and tool traffic |
| 6 | A6 GDDR7 clock offset | +4 % decode | 50 % | 2.0 | all decode |
| 7 | A2 Phase-gated pre-read | +4.5 % decode | 30 % | 1.4 | all decode |
| 8 | A5 DDR5 in 1:2 mode | +4 % decode | 25 % | 1.0 | decode, short prompt chunks |
| 9 | A7 Neuron-major records | +5 % decode | 20 % | 1.0 | decode, and NVMe reads |
| 10 | A8 Cross-session datastore drafter | +2.5 % decode | 20 % | 0.5 | agent traffic |
| 11 | A9 Mid-stack column abort | +1.5 % decode | 25 % | 0.4 | decode, and C4 |

The warm-turn ideas save seconds per event, not percent, so they sit outside the table: B3 (seconds per session start, chance about 50 %), B5 (0.1-0.6 s per conversation switch, about 50 %), then B4 (0.05-0.5 s per agent turn, about 60 %).

Section C ranks only if Qwen4 overflows RAM, and then in this order: C1, C2, C5, C3, C4. C1 and C5 ride on A3 and B1, which is one more reason those two rank high.

## The three to try first, and a one-week test plan

The craziest ideas that still look plausible, in the order to try them:

1. **A1, retraining the drafter.** It is the only idea here that raises tokens per window, and it sits inside the lossless rule even though the list filed it outside.
2. **A2, the idle half of the bus.** The DRAM bus does nothing for more than half of every window, and nothing on the list has used that half.
3. **A3 with C1, the second PC.** One build that speeds decode now and becomes the overflow tier if Qwen4 does not fit.

If two or more agents are usually live, A4 replaces A2 in that list.

The week tests the top five of the ranking (A4, B2, A3, B1, A1), with A6 riding along because it takes an hour. Day 1 needs no GPU and decides most of the rest.

| Day | Step | Needs | Decides |
| --- | --- | --- | --- |
| 1 | Five desk kills from stored logs: width regression of the 5080 wait (A4); acceptance by depth (A1); grep the prompt-expert kernels for mma (B2); fixed time per chunk from PREFILL\_TIMING (B1); SSD share against overflow from the B1 trace (all of C) | desk only | which of A4, A1, B2 and B1 are still alive |
| 2 | A6 clock steps on the fixed-work replay (1 hour, sudo). B2 standalone kernel: one IQ4\_NL down matrix, bit-compared and timed | GPU | whether the fixed 5080 cost is bandwidth; whether B2 is worth a port |
| 3 | A3 echo test between the PCs on the ConnectX-4 pair, and the pending X14 run on the i7 | second PC, no GPU | go or drop for A3 and C1: p99 round trip at or under 25 µs, i7 stream rate above 35 GB/s |
| 4 | B1 speed-only run of upstream's layer-major switch on cold 64K and 128K. A1 capture: hidden states and target rows for about 2 million tokens of coding and tool traffic | GPU | the size of B1; the data for A1's matched depth replay |
| 5 | A4: read D1's second dense pass in the code and, if weights are re-read, cost a shared-pass kernel. Write up the week and pick one build | desk only | the single build to start |

Each idea's own kill number applies. Anything that survives still has to pass exact7, long40 and the NLL + KL check before a speed number counts, and speed is judged on the acceptance-adjusted metric.

## Sources

Your files, read in full:

- [PROFILE-PACK.md](https://raw.githubusercontent.com/KarlGrier/local-ai-setup/main/research/engine-speed-1111/PROFILE-PACK.md) (11-11; Appendix A, the source paths, skimmed only)
- [IDEAS-COVERED.md](https://raw.githubusercontent.com/KarlGrier/local-ai-setup/main/research/engine-speed-1209/IDEAS-COVERED.md) (12-09)
- [ROUND-FINAL.md](https://raw.githubusercontent.com/KarlGrier/local-ai-setup/main/research/engine-speed-1117/ROUND-FINAL.md) (r24)

Outside work, opened and read:

- [DLoop: looped speculative decoding, a write-up of the NAVER AI Lab preprint](https://rits.shanghai.nyu.edu/ai/dloop-looped-speculative-decoding-cuts-target-model-passes/) (the preprint itself was not opened)
- [Madan et al., Speculating Experts Accelerates Inference for Mixture-of-Experts](https://arxiv.org/abs/2603.19289)
- [SPICE: Speculative Prefetching with Low-Rank Expert Surrogates](https://arxiv.org/abs/2608.21240)
- [FlashMoE: ML-based cache replacement for SSD-offloaded experts](https://arxiv.org/abs/2601.17063) (abstract only)

Seen in search excerpts only, not opened; no numbers are taken from them:

- [Zhou et al., Lossless Hierarchical Speculative Decoding](https://arxiv.org/abs/2601.05724)
- [REST: Retrieval-Based Speculative Decoding](https://arxiv.org/abs/2311.08252)
- [SSSD: Simply-Scalable Speculative Decoding](https://aclanthology.org/2026.acl-long.1530.pdf)
- [TechPowerUp, DDR5 memory performance scaling with AMD Zen 5](https://techpowerup.com/review/ddr5-memory-performance-scaling-with-amd-zen-5/2.html) (the 1:2 mode description)
- [TechSpot, DDR5-8000 on the 2:1 controller ratio](https://www.techspot.com/review/2972-amd-radeon-9070-xt/)

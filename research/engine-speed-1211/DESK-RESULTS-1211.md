# Desk results of the 2026-12-11 round (two outside reports checked against the served code and stored data)

Two outside reports (`FABLE-XHIGH-1210.md`, `FABLE-MAX-1211.md` in this folder) proposed lossless speed ideas. Their ideas were
checked at the desk on 2026-12-11: against the served source (Strata fork branch `r29-port0229-fix1`, see README.md) and by
replays on stored data. No GPU work was done for this file. Idea ids are the reports' own ("Max A1" = Fable Max idea A1).

Rules used: every replay first reproduced a number already recorded in an earlier round (named below as its control) before
its result counted; each idea was judged by its own report's kill number; upsides are labelled measured or guess. The r24
B1 routing trace (275 real coding / tool-calling requests, 102,190 decode windows, r24 diagnostic engine) is private; only
aggregates are given. Code references are to the fork's branch `r29-port0229-fix1` unless r28 is named.

## 1. Killed

| idea | its kill line | result | verdict |
|---|---|---|---|
| Max A1, coin-aware draft length | under +1.5 % adjusted | +0.93 % (95 %: +0.51 to +1.55) at the r24 per-row cost fit, +1.24 % (+0.62 to +2.20) at X10's measured window costs; re-tuning today's rule without the coin: +0.01 %; an oracle that stops at the first rejection: +13 % | killed |
| Max A3, a helper set from the request's own routing | under 3 points of CPU + PCIe share | hindsight oracle (top 3,300 per request): 2.0 points (16.53 % -> 14.54 %); capped at 25/22/20 % helper share: 1.96/1.90/1.71; the previous request's set as a causal stand-in: -2.52 | killed |
| Max C1 as written, admissions in resident-RAM mode through a churn-set overlap | a small, stable churn set | no stable core: a median request evicts 3,928 of the 4,467 experts resident at its start (88 %; p90 98 %); all starting residents are gone by request 10; 21,137 distinct victims (40.3 GiB) over the trace | killed as written; the narrow variant also fails with the helper attached (section 2) |
| xhigh A1, loop-aware retraining of the MTP draft layer | acceptance falling 8+ points by depth 3 | acceptance given "reached depth k" rises: 78.5 -> 82.2 -> 88.6 -> 91.2 % (coding); deeper drafts lose only 3-4.5 points against depth-1 drafts of the same confidence | dropped |
| xhigh B2, block-aligned int8 tensor-core prompt GEMMs | the prompt-expert kernels already use mma | they do: both the older fused kernel and the v2 kernels use int8 `mma.sync` m16n8k32 (m16n8k16 for formats scaled per 16) (`engine/src/prefill/moe_fused_iq.cu`) | dead |

Controls: Max A1's replay is a Python port of the engine's generator that reproduces the r24 BV capture exactly (8,371 of
8,371 drafts, 7,314 of 7,315 accept/reject decisions, all residual and bonus tokens, and BV's 2.4859 observed / 2.4973
predicted accepted drafts per window). The trace replays reproduce the trace's recorded counts exactly (windows, CPU entries,
PCIe picks, the engine's own per-request admission counts for 275 of 275 requests, the static helper set 3,300 of 3,300).

Why each died, in one line:
- Max A1: the coin is informative only at draft depths 0-1, and 42-78 % of rejections are drafts the target gives no
  probability, where the coin carries nothing. Its exactness argument also needs a third rule in an engine whose draws are
  keyed by position: no state that a later window reads may use rows past the first rejection until those positions are
  committed (or the draws must be keyed by window).
- Max A3: at 3,300 slots the helper cannot hold enough of a request's misses; the 5080's misses spread over a median 16,756
  distinct experts per request. At about 1.1-1.2 % decode per point, the hindsight oracle is worth at most ~+2.2 %, before
  re-seed uploads (median ~1,462 experts, ~2.8 GiB per request).
- Max C1: with PCIe-share admissions on, the main cache turns over almost completely within a request.
- xhigh A1: the per-depth acceptance it assumes falls is not in the logs.
- xhigh B2: already in the code.

## 2. Survivors

**xhigh A4, several live requests sharing one verify window (desk design only; no build planned).** Its premise passes: within
one workload the 5080's wait per window fits 5.2-5.5 ms + 0.8 ms per column (kill line: intercept under 3 ms); upstream's
`--batch` windows with rows from 2-4 different requests fit 5.83 ms + 1.06 ms per row, so there is no second dense pass per
request. What decides the gain is the expert cache: each extra live request needs its own resident state (0.73 GiB at 131K
context, ~375-490 expert slots), and two requests' windows share only ~5 % of their distinct experts, so the CPU pool's part
does not amortise. Modelled total decode throughput against today's one-at-a-time queue (all requests in decode; guesses with
the model's assumptions in the design): 2 agents coding +10 % (-4..+19), tool calling +23 % (+7..+31), short answers +16 %
(-1..+25); 4 agents +15 / +30 / +38 % with wide ranges. Per request it roughly halves while sharing; a lone request gains
nothing. The preferred direction is upstream's `--batch-mtp` path, not a large patch of our own. Checks before anything else:
how often two or more requests are really live at once (being counted now), and one gap with the served build's own
`--batch 2 --batch-mtp` to measure the cache-sharing penalty (kill at 7+ points, go at 4 or less).

**Max A8, fence the expert pool off from the agent's own tools.** True here: the engine pins its host thread to CPU 0 and 15
pool workers to CPUs 1-15 (`engine/src/core/pool.cpp`, `pool_affinity_linux.hpp`, `session.cpp`), and nothing keeps a
coding agent's builds and tests off those CPUs; benchmarks never see it because the gates wait while the agent is busy.
Proposed for a later gap test: the pool on 12 workers (CPUs 1-6, 8-13; 12 workers measured level with 15 on an older
engine) and the agent's service confined to CPUs 14, 15, 30, 31 at nice 10. Note for anyone repeating Max's recipe: a
systemd drop-in may be refused by the service's own launcher, `AllowedCPUs=` is ignored in user units unless cpuset is
delegated (root), and `CPUWeight=` would hurt the engine (it enables the cpu controller and splits the engine's weight over
its 16 busy CPUs).

**Max C1, narrow variant: withdrawn (corrected 12-11); a loan-tail snapshot (Astra 6.3) takes its place, Flash day only.**
The first version of this file said resident-RAM mode already keeps RAM copies of the cache slots lent to the prompt path
(3,295 of 4,464 on the served chunk), so only ~1,169 slots (~2.3 GiB) would lack one. That holds only without the helper.
With the 4060 Ti's 3,300 experts attached (`--expert-cache-device1`, no layer split) the helper's ids reach the RAM-copy
planner as "additional GPU" experts (`engine/src/program/generate.cpp:12797-12804`, passed at 12934), and both of the
planner's lend paths require that list to be empty (`engine/src/core/expert_source.cpp:4215`, `4242`); the per-part lend
regions that back lent slots in spite of it are built only for a layer split (`generate.cpp:12821`,
`expert_source.cpp:4302-4337`; all upstream code, the same in r28). The planner's own code, compiled from the pinned source with synthetic ids at 4,464 /
3,295 / 3,300 slots, backs 3,295 lent slots with the main card alone, **0 with the helper**, and 3,295 again when the main
card's tail is handed over as an explicit region, with and without a RAM budget; with the two "empty list" guards cut, the
helper case gives 3,295 (negative control). So in our configuration all 4,464 main-cache experts (8.5 GiB) start without a
RAM copy, "pin the copy-less core" pins the whole cache, and the variant would need ~6.3 GiB of extra RAM (the explicit
region), the RAM that a model leaving arena mode lacks. The earlier open question also has a code answer: the resident
tier's adaptive exchanges hand the RAM place of the expert they move onto the GPU to the expert they evict, and refuse a
victim that already has a copy (`expert_source.cpp:375-381`, `4935-4946`, `4992-4996`), so experts the adaptive tier places
lose their copy too. Status: dropped for this configuration (it stands only for one card without the helper or for a
layer split). What replaces it is Astra 6.3's C1: before the prompt path borrows the tail slots, copy their current experts
from the GPU into a temporary host buffer, serve the prompt chunks and the final refill from it, then free it. Zero in
today's arena mode (the arena holds every expert); it matters only if a model runs in resident mode with the helper. Kill
test: bucket every prompt and refill blob by main-lent, helper-only or real overflow and by its actual source, and time the
final refill; stop if cached reads or overlap leave under ~383 ms exposed at a cold 64K prompt (the +3 % mark). Upside
(Astra's guess): 0.3-2 s less cold time to first token when exposed. This is a startup-plan result: a live check reads the
slot owners before and after swaps.

**Upstream's CKPT_ASYNC** acts on our path and is exact (byte copies), but moves only the ~118 MB device-to-host copy of
each checkpoint: a guess of ~0.2-0.8 % of a cold 64K read, under the +3 % bar (see section 3).

## 3. The nine switches Max found in the source

None is set in the served config. Details and IDEAS-COVERED lines: `../engine-speed-1209/IDEAS-COVERED.md` (marked "new 12-11").

| switch | acts on the served path? | exact? | status |
|---|---|---|---|
| STRATA_RAM_ADAPT | no: resident-RAM mode only | placement (rounding-level at worst) | backlog (a Qwen4 resident arm) |
| STRATA_RAM_ADAPT2 | no: resident mode only; its prompt seed comes from a hook our fused prompt kernels never call for chunks of 1,792+ tokens | placement | backlog |
| STRATA_IO_PREFETCH | no: mapped (page-cache) file tier only; a no-op with direct reads | exact (reads) | dropped (priced in an earlier round on the mapped tier) |
| STRATA_IO_PF_SCHED | no: inside IO_PREFETCH only | exact | dropped |
| STRATA_PROMPT_DIRECT | no: only when the file tier is buffered; direct-tier prompt reads are already unbuffered | exact | dropped |
| STRATA_PARK_ASYNC | no: upstream's conversation cache only (off here); our chat cache parks host-to-host synchronously | exact | dropped |
| STRATA_PARK_VRAM_MIB | no: same path, off here | exact | dropped |
| STRATA_CKPT_ASYNC | yes | exact | dropped (~0.2-0.8 % guess, a permanent ~118 MB VRAM stage) |
| STRATA_PREFILL_LM_TOKENS | no: a knob of the layer-major walk (section 4) | as the walk | dropped |

## 4. Layer-major prompt reading

- It is blocked on the served path by the fused prompt layout: `STRATA_PF_FUSED=1` sets `fused_bufs` at the served 16K chunk
  and the walk declines with "the fused expert layout" (`engine/src/prefill/prefill.cpp`, the guard near line 9100). The
  "a peer GPU" guard (near line 9054) is about a layer split's stage helper and `--peer-device`; it does NOT fire for the
  4060 Ti expert helper (`--expert-cache-device1`). So Max's 5080-alone A/B would measure nothing with the served kernels;
  the walk runs only with `STRATA_PF_FUSED=0` (slower kernels) or a code change.
- What differs from the default path: the expert sum is added in expert-id order instead of router-k order (FP32 rounding),
  and the row groupings differ. Rounding-level, not bit-exact; xhigh's "bit-exact, with checkpoints per layer" is wrong for
  upstream's walk.
- Checkpoints: root and turn checkpoints survive (they are part cuts), but the periodic 16K checkpoints are skipped inside a
  super-chunk (default 32,768 at the 16K chunk) and land only at super-chunk ends, losing one in two (64K keeps ~1-2 instead
  of 3; 128K ~3 instead of 6). Keeping them needs new per-layer state capture; `STRATA_PREFILL_LM_TOKENS=16384` keeps them
  but saves no expert reads. The owner's condition (adoptable only if it keeps the mid-prompt checkpoints) is not met as is.

## 5. What the reports got wrong about this setup

- Max: the coin argument misses position-keyed draws reused across windows (section 1); C1 assumes a stable core; "12 workers level with 16" was 12 vs 15; "harnesses on the Windows PC keep
  tools off this box" holds only for one harness (the coding agent's mobile client runs its tools on this PC); the cgroup
  recipe (section 2); the 5080-alone layer-major test (section 4); "or MMQ" in B2 (every layer runs the fused kernels at
  chunks of 1,792+ tokens). Max's code citations are otherwise right (line numbers moved between r28 and r29).
- xhigh: "4.6 ms + 1.0 ms per column" is a fit across workloads (within one: 5.2-5.5 + 0.8); D1's "101-112 us second dense
  pass" was an assumed, never-measured re-read for a separately launched group, not a per-sequence cost; A4's "the window's
  column buffers are shared, so the cache keeps its slots" is wrong (each extra request needs its own resident state); "r7's
  slots did not draft" is outdated (upstream has `--batch-mtp`); B1's "bit-exact with per-layer checkpoints"; B2 already exists.
- Both: no X550 NICs in our records; "~58 GiB arena" is a Qwen4 kit's RAM-tier limit (the served arena is 46.84 GiB);
  "10 engine starts in 36 hours" is mostly the 45-minute idle stop and test gaps, not crashes; the second PC's exact model
  and RAM appear only in the reports. True: two ConnectX-4 25GbE cards are owned (not yet linking the PCs); the 4060 Ti sits
  on a chipset x4 link; the chat cache is 12 GiB / 16 slots.
- Our own record: the r24 block-verification sizing counted each request three times (the capture's three starts were
  copies); on one start +0.175 % reproduces exactly with 95 %: +0.035 to +0.249 % (not +0.11 to +0.22 %). Still dropped. The first version of this file (12-11) also said resident-RAM mode keeps RAM copies of the 3,295 lent slots; with the helper attached it keeps none (an outside report's planner probe, re-run here, and the code; section 2).

## 6. Next (GPU, one reviewed gap at a time; not done yet)

1. The full `STRATA_PREFILL_TIMING` table at 8K / 64K / 128K on the served build, plus a short probe confirming which
   layer-major guard fires.
2. Resident-RAM vs arena mode, 4 v 4, on short decode and the tool / coding replays (sizes the stake for a model that
   overflows RAM), with an arm that turns admissions off as a positive control. With the helper attached, the resident arm also reads the lent slots' experts (~3,295) and the helper's 3,300 from the model files during prompts (expert_source.cpp:4839-4841; the helper as a prompt source is opt-in, generate.cpp:13208-13223), and its startup log says so: no "N of the prompt path's M lendable slots keep their experts in RAM" line, "3300 verified additional-GPU experts remain on the mmap fallback", and the #669 warning that only 0 of the lent slots' experts fit in RAM (generate.cpp:12987-12999), although RAM is not the cause.
3. Layer-major A/B only if the probe shows a path that engages.
4. Max's free-cold-path replay (the CPU pool's rows served from a recorded memo; needs a diagnostic build) - the ceiling for
   the second-PC and memory-bandwidth ideas. The desk bound from an earlier stamped trace: between +4.1 % (the 5080 waits
   0.74 ms of an 18.67 ms window for CPU rows) and ~+54 % (every miss free).
5. The pool fence test (Max A8) and the `--batch 2 --batch-mtp` cache-penalty gap (xhigh A4).
Skipped for now by the owner: RAM and GPU memory overclocking, a network worker on the second PC, and xhigh A7-A9.

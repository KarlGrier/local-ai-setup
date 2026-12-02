# EXPERIMENTAL TRACK - engine-speed round 1111, v2 after Pro's audit (Karl, 2026-11-13; beside the main plan)

Attachments (in KarlGrier/local-ai-setup research/engine-speed-1111/): Fable_Max_Run, Pro_s_audit_of_the_Max_run,
Fable_xhigh_moonshot_run, Pro_s_audit_of_the_xhigh_run, Pros_Audit_of_the_run_Plan.

## GROUND RULES
- Main-plan items get gap time first; these fill what's left. Desk items run anytime, except as below.
- Nothing heavy on CPU or RAM (builds, sample extraction, big desk scans) may overlap any scored measurement, this
  track's or the main plan's. nice 19 doesn't protect RAM bandwidth.
- Lossless rule as always. Anything that survives goes through exact7, long40 and the sampled-distribution test before
  it's called a win (X13 has its own gate below). Time fixed work separately from free-running generation. Fixed work
  means fixed token histories, window widths, expert groups and placement, not just the same prompt and seed.
- Never touch the served daily. GPU work only in gaps; builds via nogap-run at nice 19; helpers use no cd and no /tmp.
- No BIOS, boot-flag or driver changes, and nothing that needs a GPU reset or driver reload.
- Three result grades: SCREEN PASS (enough for the next step), KILL THIS ROUND (with the reason: below threshold,
  measurement resolution too poor, or correctness unresolved), VALIDATED WIN (built, timed, through the gates).
  Thresholds are effort budgets, not proof an idea can't work. Diagnostic items (X3, X4, X9) are done when they give a
  usable read-out or a documented limit.
- A screen pass -> a one-page proposal: measured numbers with uncertainty, expected decode or whole-request gain with
  assumptions, implementation and exactness risks, and the smallest next change needing Karl's OK. Don't build past
  that without his OK. Exception: X8 may run if X1 passes.
- Don't run anything twice: X5 folds into the main plan's matching profiling items (Pro suggests A2/A4); X6 extends the
  main plan's Phase B capture rather than being a second harness; X7 rides along in that capture. Accepted-only
  admission, prompt reseeding and reserved hugepages stay in the main plan.

## DESK (no GPU)
- X1. BF16 hyper-connection packing feasibility. Scan all BF16 HC tensors in the GGUF (~1.20 GiB) in the physical
  layout X8 would read: exponent spread per 32-value block and packed size at 3 and 4 exponent-offset bits. Net saving
  = persistent decode VRAM actually freed after block headers, outlier patches, indexes, alignment, allocation rounding
  and required scratch. Inventory every resident copy (VRAM and host) and which phases read it; separate originals
  that must stay resident during decode from temporary BF16 rebuilt for prefill (price that one's peak memory and
  rebuild time separately). Kill if the net saving is under ~15% or the originals must stay in VRAM during decode.
- X2. The old 12-wide lookup failure. From the old logs and code, find which invariant broke: proposal law vs draft
  selection, acceptance/residual sampling, stopping that depended on the sampled token, rejected work leaking into
  recurrent or other state, the wider numeric path drifting past tolerance, or a wrong test/reference. Report
  explained, repaired or unresolved. Unresolved blocks building any wider verifier, not X10's desk analysis.
- X3. Host mapping read-out, read-only: IOMMU mode (dmesg "Default domain type"), PCIe MaxPayload/MaxReadReq for both
  GPUs (lspci -vv), hugepage setup, and whether amd_umc perf counters exist (perf list). Distinguish "not readable
  here" from "unsupported"; the default IOMMU domain line doesn't prove every GPU's DMA mapping.
- X4. File tier, for the Qwen4 kit only: what the v0.2.13 port's FileExpertSource does (O_DIRECT, io_submit, staging,
  cold-read overlap), plus the port's actual config pins and memory-budget logic: which short-of-RAM branch would it
  take? No benchmarks unless Qwen4 Flash turns out not to fit in RAM.

## GAP SCREENS (short, served engine untouched)
- X5. Where's the wall. Fixed decode work, interleaved repeats: CPU pool at the current worker count, ~12 and ~8,
  recording the worker-to-core/CCD mapping; UMC read bandwidth if X3 found counters (report their sampling interval);
  5080 memory clock one step lower only if it can be changed at runtime with no GPU reset or driver reload. Record
  actual memory and SM clocks, power and temperature during the scored windows; restore the old clock policy and
  verify it before the gap ends. Report ms per window by phase. A clue, not proof: little change with fewer workers
  suggests the RAM bus is the wall; a memory-clock effect says GPU memory traffic matters (not specifically HC).
- X6. Route/residency capture (extends the main plan's Phase B capture). On the real coding-session replay corpus plus
  one long-research request, log:
  - Everything: build/config id; request, window, layer and column ids; window width; draft source; token position;
    accepted-prefix length. Label separately the input row whose experts ran and the draft position its acceptance
    decides (avoid an off-by-one).
  - Residency: starting main/helper residency, every admission and eviction, enough policy state to replay decisions,
    and which tier served each expert (main / helper / PCIe / CPU).
  - Routing: the true router's candidates beyond the top-10 with ranks and scores; router L+1 applied to layer L's MoE
    input (top-14 ids, plus the top few non-resident predictions under that moment's residency).
  - For X10: tokenized prompt and history, when each piece of source text became available, lookup config and
    tie-breaking.
  - For X12: token ids, gate state, and enough proposal info to compute expectations under q.
  - Cost: each expert's byte size and format, unique expert groups and rows per group.
  The extra router pass can shift timing-dependent PCIe sharing and placement: keep cache sizing unchanged and log
  those decisions. Include a short slice of the same fixed decode work X9 uses, with matching window ids, so routes
  and timings can be joined.
- X7. Exact-zero census (xhigh #7), in the X6 capture where practical. For the activation rows each expert kernel reads
  (gate/up input and down input, after the engine's own quantization), report: individual zero codes; whole
  zero-contribution blocks under the real dot-product formula including scales; zero runs inside blocks; zeros shared
  by every row grouped into the same expert call; and the weight bytes or memory transactions that could actually be
  skipped. Kill the current-layout block-skipping variant if byte-weighted skippable work is under ~5%; report any
  repacking opportunity separately instead of killing it on that. For scale: skipping 5% of CPU down bytes is worth
  ~0.8% of a window.
- X8. Only if X1 passes, in the first suitable gap: one fused HC kernel that rebuilds identical BF16 values, compared
  against the served HC path (including GR_FORK's arithmetic where the daily uses it) at real window widths 1-8.
  Require weight round-trip equality and output equality at every claimed width and shape. Time it with indexing,
  outlier handling, scratch, register pressure and occupancy included. If it rebuilds a full BF16 matrix before
  multiplying, report that as a different implementation with its extra writes and reads.
- X9. Deadline map: a separate lightweight timing pass on the same fixed work as X6's common slice. First identify the
  build's actual PCIe mode. Then timestamp every operation that reads expert bytes from host memory (fetch kernels,
  mapped-host expert kernels if used, DMA copies), plus helper transfers, cache-admission traffic, streamed KV
  traffic, CPU pool start/end and GPU MoE start/end. Put CPU and GPU times on one correlated timeline with its
  alignment uncertainty stated, without adding per-layer syncs. Report the UMC sampling interval; unless it resolves
  ~190 us layer intervals, call them "candidate low-traffic intervals", not idle RAM. Check the trace's distortion:
  overall window time (flag >3%), plus window widths, placement decisions, slot counts and phase distributions.

## OFFLINE ANALYSIS (desk, once the data it needs is qualified)
- X10. Copy-window replay (xhigh #3), regardless of X2. Causal suffix replay: using only text available at the time,
  would the lookup drafter have found the long repeats in time? Count tokens a wide window could have committed. Price
  widths 1-8 with measured costs; wider widths are unmeasured, so give them as sensitivity ranges.
- X11. One-layer-ahead staging bound (Max #1, xhigh #1/#8/#9). Kill this branch only if a deliberately optimistic,
  uncertainty-qualified upper bound is under ~3% of window time, given release times (prediction available during
  layer L), deadlines (before layer L+1 needs the expert), and the bandwidth and slot budget from X9. A greedy schedule
  with perfect hindsight isn't an upper bound: use optimistic relaxations or solve the schedule well enough to bound
  it. Don't double-count: changed residency changes later misses, and shorter CPU phases move later gaps. If it
  passes, score cheap predictors (miss-follows-miss table; router L+1 on layer-L input; near-miss readahead from the
  true router's ranks) on net time saved, counting wrong uploads, extra GPU work, staging slots and missed deadlines.
  Accepted-only admission and longer-horizon cache policy are judged in the main plan's replay, not behind this gate.
  Effort rule: propose full runahead only if a cheap predictor reaches at least half the bound, and estimate its gain
  over the best cheap predictor, not just over today.
- X12. Cost-gate miss feature (Max #8, low priority). Add an expected-marginal-miss feature to the current gate,
  trained and tested on chronologically held-out requests, scored as time per committed token. Stop decisions are made
  before the next token is drawn unless a new proposal law is derived. Offline this only shows usefulness on decisions
  actually observed; a free-running speedup needs a later implementation test.

## DRAFT-ONLY
- X13. Cheaper drafter (xhigh #5). Approved as draft-only: the target model and its weights are never touched, and a
  draft copy of any shared embedding or head must never replace or modify the target's copy. Try MTP draft variants
  with fewer experts or lower-precision draft weights. Verification must use the actual normalized proposal of the
  drafter that produced each draft, including its sampling transforms and vocabulary mapping.
  Gate, instead of a transcript match: target parity on identical supplied token histories with matched placement;
  correct target state after every accepted prefix; sampled-distribution agreement with the unchanged target sampler;
  exact7/long40 for the invariants they cover, without requiring identical free-running sampled text between different
  drafters; repeatability within each configuration from the same starting state in the test form.
  Branch coverage with deterministic fixtures, separate from the statistical runs: first-draft rejection; rejection at
  every supported depth (all seven, not just the five the depth counters show); full acceptance with the bonus token;
  adaptive stopping at each prefix; continuation after rejection; the single-column path; adaptation/admissions on in
  the integration tests.
  Judge on time per committed token across depths; label every variant "draft-only"; drop it if the acceptance loss
  eats the saving. Lowest priority in this track.

## SECOND PC (free kill test, no network link)
- X14. i7-only expert kernel benchmark, as a self-contained folder built here:
  - Binary: static and AVX2-only (no host-native flags, no dependency that can dispatch to AVX-512), running the CPU
    expert path as a remote worker would: input arrives already quantized as the engine sends it, then gate/up,
    activation, hidden quantization and down.
  - Job: a bundle of 1, 2 or 3 distinct experts, each with 1-2 token rows, run by one shared worker pool; timed from
    submission until all outputs are ready.
  - Data: at least 2,000 real experts sampled whole (real gate/up-down pairings and format mix), preloaded and
    prefaulted before timing, rotated without immediate reuse. No USB reads, page-ins or filesystem warm-up inside the
    timed region; report any timed faults or swapping.
  - CPU configs with explicit worker counts and affinity masks: 8 P-core workers and 20 physical-core workers (16
    P-core SMT threads and 28 logical threads optional). Under WSL, if P/E topology can't be verified, report the
    P-only arm as unavailable.
  - Preflight: per-format correctness against a reference, and the selected ISA path.
  - Output: one text file with build and fixture hashes, format coverage, ISA path, correctness results, sample counts,
    and p50/p99 latency per job type and config, per format and weighted by the CPU-served workload.
  - Effective expert bandwidth = unique expert weight bytes in the job / job latency (not a memory-controller number).
  - Pass: median single-expert job at <= ~102 us (about 20 GB/s); report p99 separately for any later network
    proposal.
  - Run the same binary here once (CPU-only gap, nice 19, actual worker layout recorded). It's a harness check, not
    the AVX-512 daily baseline, so don't predict decode gains from the ratio.
  - Don't assume network access to the i7. Karl copies the folder over (USB stick or home network) and runs it under
    Linux or WSL. Tell him the measured folder size (estimate ~3.8 GiB of weights) and the exact command to run.
  - A pass means "worth a separate network experiment", nothing more. Stop and report; connecting the PCs with his
    ConnectX-4 25GbE cards is a separate decision.

## BACKLOG (don't start)
- Deep research+ hybrid (Opus 5.5 for lead + report, local Qwen for reading): parked; resume from
  staging/plus/PARK-NOTES.md after this round.
- Two streams in anti-phase (Max #3): only helps with two requests at once; revisit if that becomes common.
- Tier-matching arithmetic (Max #10): not a speed item. CPU (Q8_K) and GPU (Q8_1) quantize activations differently, so
  fixing float order can't make tiers agree. Placement from logical counters stays a possible small repeatability
  item.
- Online draft calibration (Max #9): the earlier adapter was worth ~0.4%.
- New SSD reader (Max #5): only if X4 shows the existing tier is the Qwen4 bottleneck.

## ORDER
X1-X4 and building the X14 folder at the desk -> X5 and X6/X7 inside the main plan's matching gaps -> X9 as its own
short pass -> X8 in the first gap after X1 passes -> X10-X12 once their data is qualified -> the X14 reference run in a
CPU-only gap -> X13 last.

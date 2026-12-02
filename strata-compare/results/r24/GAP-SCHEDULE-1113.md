# Gap schedule, engine-speed round 1111 (draft for Karl's OK, 2026-11-13)

Inputs: PLAN-MAIN-1113.md, PLAN-EXPERIMENTAL-1113.md, A0/DESK-A0.md, X1/X2/X4 reports, X3/HOST-READOUT.md.
Nothing runs before Karl's OK. Durations are estimates of 8080-down time (an engine start is ~2-2.5 min here).

## Desk first (no GPU; must be finished before the gap that needs it; never during a gap)
| # | Work | Needed by |
|---|---|---|
| P1 | Instrumentation on r24-diag (A0 section 4): A widths/acceptance per width and source (MTP depths 1-6, lookup depths 1-7), B bytes (CPU / PCIe / admission / swap), C interval split + per-layer p50/p90/p99, D pool wake/imbalance, E exposed-PLE bound + reader stats in serve, H engagement lines (BALANCE model, MIN1 counter); then F (PCIe copy stamps every Nth window), G --dump-routing v2 (ids, accepted labels, draft source, tier per entry, admissions, swaps, host stamps), I clock pairing. All behind switches, unset = no change. Build + CPU tests + one review. | A1 (A-E, H); B1/X9 (F, G, I) |
| P2 | Fixed-work harness: replayed token histories with recorded window widths (forced-follow decode), --pcie-frac pinned 0.40, fresh start, fixed request order, lookup window choice fixed or --suffix-draft 0, starting cache state fixed; kernel arms also hold placement (--adapt-swaps 0, pinned slots); cache-policy arms replay demand and decide themselves. Plus the forced-path state fixtures (rejection at every depth, full acceptance + bonus, admission/eviction/in-flight copies). | A1 onward |
| P3 | One reusable gap driver (the confirm-0213 skeleton: port_gap4, kernel stop, priority rule, memory floor, swap rule, lock fd rule) with a per-gap arm file. One full fresh review of the driver + a short check of each gap's arm file, then .ready per gap. | every gap |
| P4 | X8 prototype: one fused HC kernel reading the 4-bit packed form and rebuilding identical BF16 in registers, plus a standalone GPU test binary (round-trip equality, output equality vs the served path incl. GR_FORK at widths 1-8, timing with occupancy). Built only, run in a gap. | X8 |
| P5 | X14 folder (building now). | X14 reference run |

## Gaps, in order
| Gap | What runs | Kind | Decides | ~8080 down |
|---|---|---|---|---|
| **A1** baseline diagnostic | fixed slice x2 logging off, x2 with A-E+H (overhead check), x1 with F+G+I (distortion check: window ms > 3 %, widths, placement, slots); free-running screen x3 with A-E+H | fixed + free | where the time goes; logging overhead; the width histogram for QIL; whether the CPU phase is above its bandwidth floor (gates CPU kernel work); wake tails (gates spin changes) | 30-35 min |
| **A2** QIL + HC_PERSIST (+ X8) | interleaved fixed work B / QIL / B / HC_PERSIST / B, 3 rounds; QIL: byte equality (exact7 identical) at widths 2-4; HC_PERSIST: rounding-level (yardstick) + long40 + read its start line; X8's test binary if P4 is ready | fixed (kernel) | keep / drop each; X8 SCREEN PASS or KILL | 40-50 min |
| **A3** MIN1, BALANCE, PLE cache | MIN1 fixed + free; BALANCE free-running only (engagement line from H); PLE row cache 1M -> 4M -> 8M with exposed-wait bound and RSS | fixed + free | keep / drop each; PLE size | 35-40 min |
| **A4** pool screen (+ X5) | workers 15 (today) / 12 / 8 with the core and CCD mapping recorded, a CCD-placement arm, an --aux-cpus auto arm; interleaved fixed work x2 each; SM/memory clocks, power, temperature recorded | fixed | X5 read-out ("where's the wall"); keep / drop worker changes | 30-35 min |
| **A5** draft policy | SPEC_COST=1 with COST_GATE and DRAFT_CUM unset vs the served policy, free-running x3 each; sampled-distribution check only if it would be adopted | free | keep / drop | 20-25 min |
| **B1** trace capture (+ X6, X7) | --dump-routing v2 on the coding-session replay corpus + one long-research request, known initial state, cache sizing unchanged; one off-run to measure overhead; includes the fixed slice X9 reuses; X7's zero census where practical | capture | the data for causal replay (C1, cache policy, X10-X12) | 35-45 min |
| **X9** deadline map | the same fixed slice with F + I + the VERIFY_TRACE host ring, PCIe mode identified first | fixed | candidate low-traffic intervals, alignment uncertainty | 15 min |
| **X14 ref** | CPU-only gap: 8080 stopped, the AVX2 binary once here (nice 19, worker layout recorded) | CPU | harness check only (not a daily baseline) | 10-15 min |

Total about 3.5-4.5 h of 8080 down over 8 gaps; each gap is separate and runs when convenient (nights allowed;
never over a Jan job; main-plan gaps first).

## Re-scoped or dropped after A0 (no gap time)
- Governor / C-states: dropped this round (already performance / amd-pstate-epp, no mid-request sleeps). Spin policy:
  only if A1 shows wake tails. Hugetlbfs: last and conditional; reserving pages needs root.
- PCIE_START and GR_R2: not in the served build -> Qwen4 day-one list (with HC_PERSIST re-test at new shapes).
- SPEC_COST: only with COST_GATE + DRAFT_CUM unset (on top of them it reads stale q: a possible distribution error).
- "Acceptance through depth 7": MTP windows carry at most 6 drafts (--spec 7 incl. the certain row); depth 7 exists only
  in lookup windows, so P1 counts lookup depths separately.
- C1: the fetch-on selector already ranks by routing count; what remains is ranking by this window's saved time at a
  fixed count, judged in B1's replay.
- Block verification: open for sampled MTP windows only (drafts are sampled from q under SPEC_EXACT; lookup drafts are
  one-hot, greedy uses argmax).
- X5's memory-clock arm and UMC bandwidth: unavailable without root (nvidia-smi clock locks; amd_umc module load,
  perf_event_paranoid 4); recorded as limits.

## Karl's decisions before or during the schedule
1. OK this schedule (or change it).
2. X2: is a speculative arm judged against a reference scored in its own windows, or must the verify path give
   identical results at every window width?
3. X4: Qwen4 configs keep STRATA_ARENA_RAM_FALLBACK=0, or allow the real file tier (and measure STRATA_COLD_OVERLAP=1
   if Qwen4 overflows RAM)?

## Karl's answers (2026-11-13)
- Schedule OK as written, main-plan gaps first; go ahead with P1-P4 (one review), then run the gaps whenever they fit.
- The two root-only X5 arms (5080 memory clock, memory-controller counters): recorded as limits; don't ask for root.
- SPEC_COST's stale-probability read when stacked on COST_GATE/DRAFT_CUM -> upstream-issue list, low priority
  (results/UPSTREAM-ISSUE-LIST.md U1). A5's SPEC_COST-alone arm still needs the sampled-distribution test before any
  speed result counts.
- X13's all-depth coverage = depths 1-6 for MTP windows; depth 7 only for lookup windows.
- X2: judge each speculative arm against a reference scored in its own windows. Separately show that the wider verify
  path stays within rounding level of the narrow path: per-token differences no larger than today's width-to-width
  differences, and long40 passes. Identical results at every width is not required (today's adaptive widths don't
  meet that either).
- X4: keep STRATA_ARENA_RAM_FALLBACK=0 as the Qwen4 default (a model that doesn't fit fails loudly). If the chosen
  Qwen4 Flash quant doesn't fit in RAM, test the real file tier on day one as its own measured arm before deciding.

## Karl's answers, part 2 (2026-11-13)
- B1 corpus: real local-Qwen coding sessions only from DS Harness + Jan (3 qualify: 1 DS Harness agent session of 263
  steps + 2 one-shot Jan runs; 15.8 M prompt tokens; private under tmp/r24-b1-private/, aggregates in
  results/r24/B1-CORPUS-SUMMARY.md). B1 = one capture run over the full corpus + the 6 seeded requests + the
  long-research request, and the logging-overhead check (off vs on) on a ~10-min slice only: one gap of ~80 min with
  8080 down (was 35-45). X10's result is marked low-confidence. OpenCode / Codex stores not searched (Karl: no).
- Every r24 gap first runs work/r24/pregap-nvrm-check.sh (no NVRM/Xid lines since 11-13 13:00, >= 3 h of the daily
  serving).

## Karl 2026-11-14: a 256K context check BEFORE A1 (so the round's baseline is the config he'll actually use)
1. Desk: every context / output cap (Strata --max-context, any server-side output cap, DS Harness, Jan settings,
   compaction thresholds, output reserves) with its current value.
2. One gap, under an hour: the daily with --max-context 262144, everything else unchanged (kv-resident 32768, kv
   int8): memory (pinned KV, MemAvailable, VRAM free vs the 131K daily, usual floors); normal lengths (short-prompt
   decode + a 4K prompt vs the 131K daily, interleaved); long context (one ~200K prompt read once, then several
   needle questions at different depths against the cached context; prompt time + decode speed at that depth); no
   NVRM / Xid lines.
3. Costs nothing at normal lengths -> 262,144 becomes the daily (no button); else a "Qwen long (256K)" icon, Back to Qwen
   returning to 131K.
4. DS Harness max output 131,072 (coding tools only; Jan as is); every tool's compaction point must leave room for a full
   131K answer inside 262K and none may compact earlier than before; raise a server-side output cap to match.
5. Ask Karl before switching the daily if any r24 gap was already scored on the 131K daily (none had run on 11-14).
- The r24 .ready files are held in work/r24/gaps/ready-held-256k/ until this is done (so the night icon can't run A1
  on 131K first). YaRN -> backlog (only past 262K; static YaRN changes attention at every length).

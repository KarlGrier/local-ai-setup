# Phase C go / no-go from the A-gap read-outs (desk, 2026-11-17)

The plan's bar for building anything in Phase C is about +3 % predicted end-to-end throughput
(PLAN-MAIN-1113.md, "Phase C build threshold"). Inputs:
- A0 (DESK-A0.md);
- A1 and B1 (results/r24/gaps/*/decision.txt);
- today's drift read-out (BASE-DRIFT-1117.md), which changes what any C build can be measured against: raw 4 v 4
  detects about 3.7 %, the acceptance-adjusted metric about 0.7 %.

| item | its gate in the plan | what the read-outs show | status |
|---|---|---|---|
| C1 PCIe miss selection | the replay picks different experts AND saves time at a fixed count | A0 Q10: the daily already ranks misses by accumulated routing count, helper-held excluded. The remaining idea is ranking by this window's saved time. B1's capture has what the causal replay needs (CAND / NEXT / ADAPT / APPLY records, 102,190 windows). BALANCE (re-balancing CPU vs PCIe work) moved time per window by only about 0.3 % at equal acceptance: a weak hint that little is left in the CPU / PCIe split. | **NOT DECIDED**: needs the causal replay on B1's trace (desk, CPU only, script-only aggregates) |
| Block verification | drafts must be sampled, else close it | A0 Q9: MTP drafts are sampled for T > 0, so it is not closed. It applies only to the MTP windows of sampled requests. A1's per-depth acceptance: 0.80 / 0.83 / 0.88 / 0.90 / 0.91 / 0.87 (depths 1-6). Sizing needs p / q at the verify rows, which no switch logs. | **NOT DECIDED**: needs a p / q logging patch (print-only) and one short gap, or a published-bound estimate. I'd size it before anything else is built. |
| Suffix-tree drafting (exact single-path rule) | about +3 % predicted | Lookup windows are rare today: 384 of 21,940 windows (1.8 %) in B1's slice. The upside is the long repeats the current lookup misses, which is what X10's copy-window replay prices. | **NOT DECIDED**: needs X10 on B1's capture (LOW-CONFIDENCE by your 11-13 rule: 3 sessions) |
| CPU kernel work (IQ3_XXS singleton, AVX-512 IQ4_NL down) | A1 shows the CPU phase above its bandwidth floor | A1: the CPU pool streams expert bytes at 50.5-57.1 GB/s over its run time. Round 11 measured the pool's DRAM-limited read rate at about 74 GB/s (RAM then at 6200 MT/s; about 72 expected at 6000). So the pool runs at 70-79 % of a measured limit, above the floor. But the pool runs beside the GPU: a mean 87-182 us per layer-step against a GPU-reach wait of 167-182 us. Only its exposed part counts, and A1 doesn't log the per-step overlap. Upper bound if all of it were exposed: pool time is about 25 % of decode, times about 25 % headroom = about 6 %. The real figure is lower and unknown. | **GATE MET on bandwidth; gain NOT SIZED**: needs the per-step critical-path split (max(pool, GPU) per layer-step), from A1's stamps or a print-only patch |

## Recommendation

Nothing in Phase C is a GO today, and nothing is a clear NO-GO. Every item is waiting on its sizing step. In order of
cost:

1. **Desk only, no gap:** the causal replay for C1 and X10's copy-window replay, both on B1's private capture
   (script-only aggregates; hindsight results labelled as upper bounds).
2. **One short gap, print-only patches:** p / q at the verify rows (block verification) and the per-layer-step
   max(pool, GPU) split (CPU kernels). Both are logging only, and both read out in a single free-running pass.
3. **Build only** what then predicts about +3 % or more. Measure it with the acceptance-adjusted metric, if you OK
   that rule change; otherwise it needs about 6 v 6 starts to be seen at 3 %.

Phase D stays desk-only as planned:
- the two-group overlap cost model;
- exclusive residency for the helper's fixed experts;
- lossless compression on real expert samples.

Its exclusive-residency and compression items feed the Qwen4 fit rather than today's speed.

## Update 11-17 (after the C1 and X10 desk replays, C1-X10-REPLAY-1117.md)

- **C1: NO-GO.** The picks differ (4.5 % of picks), but the CPU pool's cost is per expert (39.9 us) and not per row,
  so no time is saved at a fixed count.
- **Suffix-tree drafting: NO-GO** as a match-length drafter. The best causal policy is +0.3 % at an unmeasured width;
  the hindsight ceiling is about 5 %. A better trigger (MTP agreement) goes to the backlog.
- **Block verification and CPU kernels:** still waiting on the one print-only logging gap (not scheduled). A1's
  stamps: the GPU waits for CPU rows about 42 us per layer-step, about 2 ms per window, which is the CPU-side ceiling.

## Update 11-17 late morning (results/r24/X11-CPUK-1117.md)

- **CPU kernels: NO-GO** by the +3 % bar, sized from the stamped traces with no gap needed.
  - The GPU waits on the CPU rows 0.68 ms a window in the served form (X9), a 3.6 % ceiling.
  - A pool 25-30 % faster (the most its bandwidth headroom allows) gives 2.7-2.9 %.
  - Revisit if X11 is built.
- **Block verification: gap BV prepared** (engine-r24diag3: a logging-only q-list switch; 3 record starts with top-64
  logits). Its sizing is a desk item after the gap (work/day-1117/bv/bv_size.py, lossless check included).
- **X11 one-layer-ahead staging (experimental track, judged by the same +3 % end-to-end bar): GO for a build proposal**
  (results/r24/X11-GONOGO-1117.md).
  - The router-L+1 predictor gives about +5 % decode, +4.4 % end-to-end at the central costs (2.6-5.9 % end-to-end over
    the cost range).
  - Building needs Karl's OK: about 6 desk days and 2 gaps.
  - Faster CPU kernels on top add +1.2 to +2.1 points at low DRAM contention: decide them after X11's speed gap.

## 11-17 night update

- **X11: STOPPED** after stage 1. The measured costs give -3.08 % end-to-end (results/r24/X11/X11S-RESULT-1117.md).
- **CPU kernels:** stay NO-GO (2.7-2.9 % ceiling).
- **Block verification (BV):** +0.175 % committed tokens, NO-GO (results/r24/BV/BV-SIZING-1117.md).
- **Token recycling (Astra #03):** KILL (oracle +0.062 commits/window against the 0.12 hurdle).
- **#01 copy timing:** the FE screen gap runs tonight, variant 1 only (DRAM contention about 12 % > ~10 %).
- **#01 copy timing, 11-18 00:45:** FE NOT DECIDED. A kernel error (Xid 31) in the qsa_rows_bench test binary stopped
  the gap after every engine step had passed. The read-out is +1.3 % adjusted at the default grid and +2.6 % at grid 84
  (guard tripped), under the +3 % bar, and PcieAuto did not re-balance (results/r24/FE/FE-RESULT-1117.md). Karl decides
  the re-run.
- **#01, Karl 11-18:** FE PARKED (no re-run, no rule exception; +2.6 % at best, under +3 % for new code). QSA_ROWS
  dropped (backlog U). The copy-engine variant gets a desk check first (results/r24/FE/COPY-ENGINE-DESK-1118.md).
- **#01 variant 2, Karl 11-18 desk check:** PARKED. PcieAuto reads only the link probe and the CPU pool's speed, so a
  hidden copy cannot move the share (FE's one move, 0.45, was the pool slowing 45 -> 50 µs). After hiding, the CPU side
  bounds the window (results/r24/FE/COPY-ENGINE-DESK-1118.md; backlog V).
- **Phase D, 11-18 (desk):** D1 two-group overlap NO-GO (+0.1 % central); D2 exclusive residency = capacity only
  (6.2 GiB with a compacted arena, decode ~0, Qwen4 headroom 58 -> ~64 GiB; Karl decides now vs park); D3 compression
  KILL for speed (1.01-1.04x). results/r24/D/PHASE-D-SUMMARY-1118.md.
- **X13 cheaper drafter, 11-18 desk:** NO-GO by ceiling (central 2.1 % gross with no acceptance loss; 3.1 % only in the
  most optimistic corner; realistic net 0-1.5 %). results/r24/X13-DESK-1118.md.

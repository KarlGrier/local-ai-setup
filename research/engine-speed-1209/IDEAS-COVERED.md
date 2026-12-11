# Engine-speed ideas already tried, measured, planned or backlogged (2026-12-09: the 2026-11-17 list merged with everything since 11-18)

This list takes over from `research/engine-speed-1117/IDEAS-COVERED.md` (final statuses 2026-11-18) as the list to check. It
keeps every line of that list and adds what was tried, measured or decided from 2026-11-18 to 2026-12-09. The round reports
behind the 11-17 lines are `ROUND-RESULTS.md` and `ROUND-FINAL.md` in that folder. Before suggesting a speed idea for this
setup, check it is not here; if it is, say what is new about your version.

**Marking.** A line that starts with "(new 12-09)" is an idea first listed here. A line that starts with "(updated 12-09)" is a
line of the 11-17 list whose status, numbers or sources changed since 11-18: its old text comes first, and the new facts follow
"Since 11-18" (the updated concurrency line also adds its older history, before 11-18, after "The history:"). Every other
line is copied from the 11-17 list unchanged; in those lines "this round" means r24 (11-13..18).
This version has 33 new lines and 25 updated lines. (12-11) Nine lines marked "(new 12-11)" price switches found in the source by an outside report of 12-11, one line marked "(updated 12-11)" corrects an interval, and one more "(new 12-11)" line records a corrected resident-mode finding; port-0229 has been the served build since 2026-12-10.

## Setup (2026-12-09)

The Strata MoE engine serving Qwen3.8-Flash-Next (IQ3_S GSQ-RCO) on one desktop PC. An RTX 5080 16 GB holds the main expert
cache and runs the verifier. An RTX 4060 Ti 8 GB on a chipset PCIe x4 link holds a static helper expert cache (3,300 experts).
The CPU expert pool runs on a Ryzen 9 9950X3D with 96 GB DDR5-6000, alongside a PCIe share of missed experts copied from a
pinned RAM arena. Drafting uses MTP speculative decoding (7 drafts, cumulative draft length, a cost gate, exact speculative
sampling) plus a prompt-lookup drafter, and the PLE n-gram table is read from the SSD.

Served builds since 11-18 (a port is named by the upstream version it carries):
- **R28 = port-0228**: upstream Strata v0.2.28 + our 41-commit series, served since 2026-12-08.
- Before it: R27 = port-0224 (v0.2.24 + 41 commits), 12-07 to 12-08; P3 = port-0217 (v0.2.17 + 39 commits), 11-24 to 12-07;
  before 11-24, a port on v0.2.8.
- The three compute the same (R28 is bit-identical to R27 in every comparison of the identity gate; R27 matched P3 at NLL
  d 0 / KL 0) and are level within noise on all 13 measures of the final speed comparison.
- port-0229 (v0.2.29 + 41 commits) is in its gates. Qwen4-35B-A3B ran only as a rehearsal of the Qwen4 day-one kit; nothing on
  it is adopted.

Rule: outputs stay exact, or rounding-level and distribution-preserving where placement or sampling changes. Since 11-20 every
change also passes a long-text NLL + KL check, and every correctness check carries a negative control (both listed under
"Measurement and harness").

## Since 11-18 in short

- Three switches of the served build (P3, R27, R28), each at least as fast as the build before within noise and computing the
  same; the upstream base moved from v0.2.8 to v0.2.28.
- Of the speed switches priced since, one was adopted for its speed (STRATA_POOL_DEP=1, +0.6 %); the RTX 50 kernel set is pinned
  on as gated but measured nothing on our build. The others were within noise, slower, inert here or not exact.
  OWN_CPU_QUANT=ON is exact and as fast, and waits for a later switch.
- Stock Strata tuned for this PC decodes 9-18 % slower than our build. Its faster prompt read on the 5080 alone (+3.5-4.2 %)
  comes from three non-exact prompt defaults. Upstream's mixed-card rule costs stock 7-12 % of decode on this card pair.
- DFlash2, measured on stock in a short screen against stock's MTP at 4 drafts, decoded 8.3-8.5 % slower. Looping gave no
  gain. On Qwen4-35B-A3B the 5080 alone beat a helper cache (which decoded 23.8 % slower) and a layer split (37.8 % slower).

## Current profile of the served build (existing measurements only, no new runs)

Every number is R28's own unless the line says otherwise. Sources are named by file. The two tables were averaged at the desk
from the engine's own per-request lines in stored logs.

**Speed as served** (the 12-08 final comparison, 4 interleaved starts per build (short decode: 3 counted);
SWITCH-PROPOSAL-R28-1208.md):
- decode: short answers 132.4 tok/s; after a ~32K prompt 119.9 tok/s; after a ~128K prompt 118.0 tok/s; tool-calling replay
  156.8 tok/s; coding replay 159.7 tok/s;
- cold prompt read: 8K 4,456 tok/s (1.82 s to the first token); 64K 4,834 tok/s (13.3 s).

**Decode-window breakdown** (ms per verify window). Source: the engine's `decode timing` lines (STRATA_DECODE_TIMING=1),
weighted by windows, from R28's 12 starts in that comparison (engine logs a1R-a4R, b1R-b4R and c1R-c4R of gate-0228fin parts
A, B and C, 12-08). "Rest" is the verify time the engine does not itemise, plus commit and adaptation waits.

| workload | windows | decode tok/s | ms / window | tokens / window | window width | wait for the 5080 | per-layer host (of it: CPU pool / plan) | drafting | rest |
|---|---|---|---|---|---|---|---|---|---|
| short answers (13 requests) | 3,366 | 131.6 | 14.94 | 1.96 | 3.02 | 7.65 | 4.93 (4.29 / 0.58) | 1.56 | 0.80 |
| after a ~32K prompt (8) | 1,638 | 119.7 | 15.62 | 1.87 | 2.93 | 8.18 | 4.76 (4.10 / 0.60) | 1.84 | 0.84 |
| after a ~128K prompt (8) | 1,620 | 117.8 | 16.02 | 1.89 | 2.96 | 8.75 | 4.62 (3.98 / 0.58) | 1.87 | 0.78 |
| tool-calling replay (63) | 4,355 | 156.6 | 23.84 | 3.73 | 4.90 | 9.54 | 11.14 (10.26 / 0.78) | 2.35 | 0.81 |
| coding replay (109) | 20,967 | 159.7 | 20.58 | 3.29 | 4.16 | 8.88 | 8.58 (7.77 / 0.73) | 2.31 | 0.81 |

**Where the routed experts are served** (% of all routed experts in decode). Source: the engine's `decode expert cache hit
rate`, `CUDA1` and `KV streaming` lines in the same logs.

| workload | 5080 cache | 4060 Ti helper (upper bound) | PCIe share (lower bound) | CPU pool | 5080 hits of its own lookups | K/V block reads from VRAM |
|---|---|---|---|---|---|---|
| short answers | 75.7 % | 14.6 % | 2.8 % | 7.0 % | 91.6 % | 99.81 % |
| after a ~32K prompt | 76.2 % | 15.9 % | 1.2 % | 6.6 % | 92.0 % | 98.81 % |
| after a ~128K prompt | 76.9 % | 16.0 % | 0.9 % | 6.3 % | 92.5 % | 95.66 % |
| tool-calling replay | 62.6 % | 18.1 % | 8.3 % | 11.1 % | 84.9 % | 99.81 % |
| coding replay | 65.8 % | 18.2 % | 6.3 % | 9.8 % | 87.0 % | 99.85 % |

- The helper / PCIe split is a bound: the helper's counter counts every expert entry of a request, not decode only.
- The 5080 holds 4,464 expert slots (8.52 GiB). 32,768 K/V cells per sparse-attention layer stay in VRAM; the rest stream from
  pinned RAM.
- The PCIe share settles at 0.40-0.45: the start-up link probe reads 57.8 GB/s, and the CPU pool takes 42-52 us per missed
  expert (the engine's `PCIe share` lines).
- The adaptive tier swaps 2.6-3.1 experts a window on short answers and long follow-ups, 0.3-0.9 on the replays.
- For comparison, the earlier v0.2.8-based daily on 11-20 (seeded requests): 5080 66.3 %, helper 17.1 %, PCIe 6.6 %, CPU
  10.0 % (GATE-HELPER-RESULT-1120.md).

**The helper card's value** (not re-measured on the served build):
- On the earlier daily (11-20): the 4060 Ti at 3,300 slots is worth ~9.7 % of decode, at 1,650 slots ~5 %; about 0.16 % of
  decode per 100 MiB of helper cache. Without it the 5080's share rises (66 -> 75 %), but CPU and PCIe reads rise too (10 ->
  15 %, 6.6 -> 9.9 %) (GATE-HELPER-RESULT-1120.md).
- On stock v0.2.17 tuned: the helper cache decodes 8.0 % faster than the 5080 alone (119.2 against 110.4 tok/s), while the
  5080 alone reads prompts 4.6-4.8 % faster (FINAL-ABC-1207.md).
- On stock v0.2.24: upstream's mixed-card rule turns the 5080's RTX 50 kernel set off whenever a card of another architecture
  is present (here the helper). Forced back on, decode is +7.9 % on short answers and +13.1 % after ~32K (probe P-L2:
  decision.txt; UPSTREAM-NOTE-MIXED-CARD-1209.md).
- On Qwen4-35B-A3B (another model, rehearsal only): a 4060 Ti helper cache cost 23.8 % of decode, because the 5080 alone already
  served 94.3 % of routed experts (REHEARSAL-Q35B-1208.md).

**Where the time goes now:**
- Ordinary answers (short, or after a long prompt): about half the window (51-55 %) is the wait for the 5080, 7.7-8.8 ms of
  14.9-16.0 ms. Per-layer host work is 29-33 %, nearly all of it the CPU pool (4.0-4.3 ms). Drafting takes 1.6-1.9 ms, and
  about 0.8 ms is not itemised. A window commits ~1.9-2.0 tokens.
- Tool-calling and coding replays: windows are wider (3.3-3.7 tokens committed, width 4.2-4.9). Per layer and window the CPU
  pool computes 3.8-5.2 experts against 1.7-1.9 on ordinary answers; 10-11 % of routed experts land on the CPU, and the CPU
  pool's time (7.8-10.3 ms) is as large as the wait for the 5080 (8.9-9.5 ms).
- Long context costs decode about 10 % (131.6 -> 117.8 tok/s): from short answers to ~128K the wait for the 5080 grows ~1.1 ms
  and drafting ~0.3 ms.
- The shape matches the 11-17 profile of the earlier daily (seeded requests, ~21 ms: 8.8 ms GPU wait, 9.1 ms per-layer host of
  which the CPU pool 8.3 ms, 2.3 ms drafting; ROUND-RESULTS.md section 2), and is close to R28's coding replay (20.6 ms: 8.9 /
  8.6 (7.8) / 2.3).
- GPU busy share: X9's deadline map (11-17, the earlier daily) found the 5080 ~95 % busy in a window (0.74 ms waiting for CPU
  rows and 0.14 ms for the plan, in 18.7 ms). Not measured on the served build.
- Prompt reads: by an 11-05 phase profile of an earlier build (STRATA_PREFILL_TIMING, 16K / 64K), the GDN recurrence takes
  8.3-8.6 % of a read, prompt attention 8.8-9.6 %, the GDN conv + gates 2.3-2.4 % and the PLE reads 0.8-1.2 %. Not measured on
  the served build (PROMPT-READ-LEAD-1209.md).
- For comparison, stock v0.2.24 tuned on the same pair (probe P-L2, 12-09): 16.6 ms per short-answer window, 8.6 ms of it waiting
  for the 5080; 15.2 ms with the RTX 50 set forced on (UPSTREAM-NOTE-MIXED-CARD-1209.md).

## Line format, statuses and sources

Line format: `- **idea** - status - why (sources)`. Status is one of adopted / dropped / in progress / planned / backlog /
parked.

Source labels from the 11-17 list:
- **tried** = the already-tried table of the 11-11 profile pack.
- **rN** = tuning round N (Sept-Oct 2026).
- **11-11** = the 11-11 deep-research report on untried lossless ideas.
- **Astra / Fable High / Fable xhigh / Fable Max / Fable moonshot / Pro plan #n** = the outside model reports, by
  idea number. "Fable moonshot" is the run the round plan cites as "xhigh #n".
- **Pro audits** = the audits of the plan and of the outside runs.
- **Astra 6.2 #n** = the outside report on the r24 results (`research/engine-speed-1117/Astra62_Ideas.pdf`), by experiment
  number.
- **r24** = the engine-speed round of 2026-11-13..18. It covers A0 (desk), the gaps (A1-A5, A3c/A3p, GBAL, B1, X9, C256, BV,
  X11S, FE), the experimental items X1-X14, and phases C and D.
- **backlog X** = item X of the standing backlog.
- **upstream** = upstream Strata releases and notes.
- **engine B / I / M** = three other local inference engines whose ideas were reviewed.

Source labels new on 12-09:
- **port-0217** = the port onto upstream v0.2.17 (P3; 11-18..23, retargeted from v0.2.15 and v0.2.16): stage 1, gates 2A-2D
  (2D-1/2D-2 on the v0.2.16 port, 2D-v1..v6 on v0.2.17), the KL-stock gap, the fixtures and coupling gaps, the helper gate, the
  long-text NLL gate, the picture A/B, the final comparison; and catch-up step 1 on P3 (11-24, parts c1-c9) and the OCQ gates
  (11-30). Results folders r25 and r26.
- **port-0224** = the rebase onto v0.2.24 (R27; 12-02..07) and its gates, incl. the final comparison (parts A, B, C) and the
  OCQ gates. Results folder r27.
- **stock tuned** = the 12-02..07 comparison against stock Strata v0.2.17 and v0.2.24 tuned for this PC: a one-switch sweep
  from stock's own setup (parts S17a-d and S24a-f; the base is stock's layer split across both cards), the combination, a KL
  part, then the final comparison of port-0224. Results folder r27.
- **port-0228** = v0.2.28 + the same series (R28), its reduced gate set and final comparison (12-08). Results folder r28.
- **speed lead 1 / 2** = the 12-08 desk study of two leads from the stock comparison: stock's faster prompt read, and tuned
  v0.2.24's slower decode on the card pair. **doc 20 desk** = the 12-04..08 study of one document's NLL failure.
- **probe P-L2** = the 12-09 probe of the mixed-card rule on stock v0.2.24. Results folder r28.
- **prompt-read lead** = the 12-09 desk study that splits lead 1 by switch. Results folder r29.
- **port-0229** = v0.2.29 + the same series (12-08..09; in its gates), with the OCQ and NV8211 gate plans. Results folder r29.
- **Qwen4-35B rehearsal** = the 12-08..09 rehearsal of the Qwen4 day-one kit on Qwen4-35B-A3B (UD-Q4_K_XL) with port-0228's
  base, incl. the placement screen. Not adopted.
- **looping desk** = the 12-03 desk study of a loop adapter, and the setup owner's own test on 12-06.
- **Fable xhigh 12-10 / Fable Max 12-11** = the two outside reports of the 12-10 / 12-11 round, by idea id.
- **code r29** = read in the port-0229 source (12-11); the file:line evidence is kept in the local notes.
- **engine S** = a fourth local engine (a Strata fork under a non-commercial license: ideas only), reviewed 11-19.

## Expert placement and caching

- (updated 12-09) **Helper GPU as a static expert cache (4060 Ti, 3,300 experts, whole arena pinned)** - adopted - +15 % screen decode; an earlier loss came from an 8 GiB pin cap. Since 11-18: measured on the earlier daily (11-20) at ~9.7 % of decode, half the slots ~5 %, about 0.16 % of decode per 100 MiB of helper cache; not re-measured on the served build (r5, r6; tried; port-0217 helper gate)
- (updated 12-09) **Helper slot count** - adopted - 3,300 best; 2,400 -3.9 %, 1,500 -7.3 %, 3,500 within noise. Since 11-18, on stock Strata: 3,300 against stock's auto size was +5.9 % decode on v0.2.24 (auto 3,563) and +1.7 %, inside noise, on v0.2.17 (auto 3,661); a 75 % helper was -6.1 % on v0.2.17 (r11; tried; stock tuned S24d, S17d)
- (updated 12-09) **Helper variants: per-layer cap, upstream remote-expert-opt, peer tier, selective use by layer or window size, helper set following the conversation** - dropped - -6 to -18 %, or noise. Since 11-18, on stock v0.2.24 against its own layer-split defaults: helper cache +19.0 % decode, the 4060 Ti as a peer tier +13.1 %, helper cache + remote-expert-opt +0.95 % (inside noise; not bitwise) (r6, r10, r11; tried; stock tuned S24a)
- (new 12-09) **The 5080 alone, the 4060 Ti idle (stock's one-card form)** - dropped - on stock v0.2.17 tuned it reads prompts 3.5-4.2 % faster than P3 (non-exact prompt defaults: see the prompt path) but decodes 7.4 % slower than stock's own helper cache (110.4 against 119.2 tok/s); on stock v0.2.24 it screened +30 % over stock's layer-split defaults (the helper cache had lost the RTX 50 set there) but failed the NLL rule on one document (an end-of-turn tipping point; no bug found; closed 12-08) (stock tuned; speed lead 1; doc 20 desk)
- (new 12-09) **Qwen4-35B-A3B placement screen (the rehearsal model): A the 5080 alone; B + a 4060 Ti helper cache (2,894 slots); C a layer split at 34 with the head and the MTP drafter on the 4060 Ti** - dropped (B and C; A kept as the Flash-day start) - B and C lose: A decodes 285.8 tok/s (geometric mean of 9 tasks), B 217.8 (76.2 %), C 177.7 (62.2 %); prompt read 3,945 / 3,902 / 2,491 tok/s; MTP acceptance 0.77-0.80 in all. Alone the 5080 serves 94.3 % of routed experts from its cache. B's helper took hot experts (a neutral-profile ranking, and DISJOINT_ADAPT keeps them off the 5080), so 29.6 % of routed experts ran on the 4060 Ti and the 5080 waited 7.5 ms a window (13.1 against 18.1 ms). The engine cannot move the drafter alone (it lives with the head). Flash-day rule: start with the 5080 alone; screen a helper only if the 5080 alone misses a lot, rank it by a measured profile, keep it only above ~4 % (Qwen4-35B rehearsal)
- **Layer split across both GPUs, or a fork's per-layer second-GPU mode, instead of a helper cache** - dropped - would not fit / 35-40 ms of x4 round trips per window, 3x slower (r5, r10)
- **Adaptive helper cache (victim cache for main-cache evictions and hot CPU misses)** - backlog - the trace-replay policy set was not run this round (B1's trace holds the inputs); must charge uploads over the x4 link (Fable High #1; Fable xhigh #4; Pro audit of plan; r24 B1)
- **Main cache never pulls experts the helper already holds (disjoint, helper-aware adaptive tier)** - adopted - +5.3-5.4 % (r10, r14; tried: ADAPT_LAG=2 + DISJOINT_ADAPT)
- **Adaptive-tier tuning (decay 0.8/0.9, adapt-every 2/8, 48 swaps) and no adaptation at all** - dropped - noise; no adaptation -18 % (r1, r2, r10; tried)
- **Deterministic swap landing** - adopted - repeatability at no measurable cost; upstream's equivalent used since (r9, r14)
- **Asynchronous / overlapped adaptive tier (upstream adaptive overlap, STRATA_ADAPT_ASYNC)** - dropped - the overlap cost -11.4 % on the research screen; the async tier is pinned off (not bit-exact run to run, never priced on two cards) (r19; tried; 11-11)
- **Admit PCIe-fetched misses into the main cache with a helper-aware pick list (STRATA_ADAPT_FETCH=2)** - adopted - +12.7 % screen decode; main-cache share 62.6 -> 67.3 % (backlog I; tried)
- **ADAPT_FETCH=1 (tier's own swaps kept in every layer)** - dropped - +10.2 %, =2 a further +2.3 %; =1 kept as fallback (tried)
- (new 12-09) **Upstream's mid-coverage adaptation curve (#4870, v0.2.21; STRATA_ADAPT_MID)** - backlog - pinned off (=0) in our ports beside the helper-aware ADAPT_FETCH; not priced on our build; on stock v0.2.24's defaults, turning it off was +4.47 % decode (stock tuned S24c; port-0224)
- (new 12-09) **Upstream tiny-cache mode (STRATA_TINY_CACHE)** - dropped - it acts only when under 15 % of the experts fit in VRAM; this PC holds ~18 % (stock tuned)
- **Admit CPU-served misses too, uploaded in idle link time** - backlog - not replayed this round; the replay must charge the new uploads, and extra link copies cut the CPU pool's DRAM rate ~12 % in X11S (Fable xhigh #2; Pro audit of plan; r24 B1, X11S)
- **Exact-size (per-expert) cache slots** - adopted - already in the engine: 0 bytes of padding; max-size slots would hold 1,053 fewer experts (r12; 11-11; Astra, Fable xhigh and Pro plan audits)
- **Per-quant-type frame pools (engine I)** - dropped - desk check: no extra experts on this file (backlog F1; tried)
- **Score-based eviction (HybriMoE-style) instead of recency** - dropped - covered: the tier already ranks by routing frequency (11-11; Fable xhigh and Pro plan audits)
- **Inter-layer expert affinity as a retention prior (ExFlow-style)** - dropped - an affinity A/B showed no measurable effect (11-11; Fable xhigh audit)
- **Alternative expert profiles (learned profile, make_profile)** - dropped - learned -4.2 % (helper overloaded); make_profile noise (r10; tried)
- **Cache budgets across layers and devices priced by exposed time saved per byte (cross-layer slot lending, joint helper assignment)** - backlog - not replayed this round; a round-6 per-layer budget replay was noise (+1.1 / +1.4 / -0.6 % held-out) (Astra #2; Pro plan #1; engine I; r6)
- **Future-aware eviction with a learned demand forecaster, bounded by a Belady-style oracle** - backlog - not replayed this round; oracle bound first (Fable moonshot #1; Pro audit of moonshot)
- **Commit-time admission: separate committed and speculative-only demand** - backlog - trace replay, not run this round (Pro plan #7; Fable moonshot #6)
- **Re-seed borrowed slots from the prompt's own routing; save residency per conversation** - backlog - trace replay not run this round; round 12 put a better starting cache near 0 % (Fable High #2; Fable Max #4; r2; r12)
- **Runtime split of VRAM between KV cells and expert slots** - dropped - round 12 found experts-vs-KV dead; a static --kv-resident 16384 was +1.2 %, within spread (Fable xhigh #8; r12; tried)
- **One-layer-ahead staging: router L+1 on layer L's input names non-resident experts, copied ahead into staging slots (X11)** - dropped - stage 1 measured the costs: router pass +0.74 %, shadow copies +11.95 % (the CPU pool's DRAM rate 54.8 -> 47.8 GB/s, ~12 %); realistic -3.1 % end-to-end against a 13.6-15.6 % bound; a round-7 oracle on the adaptive tier of that time found 0-3 % (Fable Max #1; Fable moonshot #1/#8/#9; Fable High #3; 11-11; r6, r7; r24 X11, X11S)
- **Other staging predictors: near-miss readahead from router ranks 11-32, miss-follows-miss table** - dropped - 10-13 % recall vs the router predictor's 26-31 % (Fable moonshot #9; Fable Max #1; r24 X11)
- **Full runahead (the GPU runs layer L+1 on the partial residual to learn routes early)** - backlog - X11's stage 1 stopped on the copies' DRAM cost, which runahead's copies would pay too (Fable Max #1; Fable moonshot #8; r24 X11S)
- **Whole-model shadow copy running ahead to predict routes (OD-MoE-style)** - dropped - no spare hardware can run a copy ahead of the target (Fable Max; Pro audit of Max)
- **Next-layer CPU-cache warming of expert weights** - dropped - exact but -6.5 % served: its reads compete with the pool for DRAM (r6, r7, r12; tried)
- **Draft-round warming; L3 hot set for CPU experts** - dropped - oracle <= 1.5 %; 0.9 % (r12; tried)
- **Router bias toward cached experts (STRATA_ROUTE_PRIOR)** - dropped - lossy: changes which experts run (tried; 11-11)
- **Tail skip of low-weight missed experts (STRATA_ROUTE_TAIL_SKIP)** - dropped - lossy; kept off on every config (r18; tried)
- **Lossy miss handling: expert deferral, low-precision or low-rank stand-ins, capped target expert sets (MoE-Spec, AcceptMoE)** - dropped - they change the output (11-11; Astra and Pro audits)
- **Pin experts by need (STRATA_PIN_BY_NEED)** - dropped - single-GPU only; refused with a helper cache (11-11; Fable High audit)
- **Partial-expert residency / expert splitting** - dropped - same value per VRAM byte as whole experts (Fable moonshot; r12)
- **Exclusive GPU residency: drop host copies of permanently GPU-held experts** - backlog - Phase D: the helper's 3,300 experts are fixed for a session; 6.2 GiB freeable with a compacted arena (1.0 GiB in place, one CUDA-registered range); decode ~0 %; parked until Qwen4 Flash's size is known, revisit if its experts miss the ~58 GiB arena limit by less than ~6 GiB (Astra #10; Pro plan #8; r24 D2)
- (new 12-11) **Lent prompt-path slots backed in RAM in the resident RAM mode: Max C1's narrow form (admit only over victims with a RAM copy, pin the copy-less core) and Astra 6.3's snapshot of the live loan tail (copy the lent slots' current experts to a temporary host buffer before the prompt borrows them, serve the chunks and the refill from it)** - backlog (Flash day, resident mode with the helper only); the narrow form dropped - correction of 12-11: with the helper attached the resident RAM copy backs 0 of the main card's ~3,295 lent slots (and none of the helper's 3,300), not 3,295: the planner's single lend region needs an empty helper list and the per-part regions exist only for a layer split (planner re-run on the pinned r29 code: main card alone 3,295, with the helper 0, with an explicit main-tail region 3,295, budget or not; guards cut 3,295), so all 4,464 main slots start copy-less and the narrow form costs ~6.3 GiB of RAM; zero in today's arena mode; kill: bucket prompt and refill blobs by main-lent / helper-only / overflow and by source, time the final refill, stop under ~383 ms exposed at a cold 64K (the +3 % mark); guess 0.3-2 s less cold first-token time when exposed (Fable Max 12-11; Astra 6.3 12-11; code r29)
- **Smaller VRAM reserve for more slots (512 MiB)** - dropped - +108 slots but decode -5.0 %, free VRAM under the floor (r21; tried)
- **Upstream ForesightSwap (per-layer swap slots, STRATA_FS_SLOTS)** - dropped - dropped upstream: the smaller cache cost more than it returned on every box measured (upstream)

## PCIe share and transfers

- **Engine-priced PCIe share of missed experts (--pcie-frac auto)** - adopted - +2.6-3.1 % (10-23); settles at 0.40-0.45 (tried)
- (updated 12-09) **Fixed PCIe shares (0, 0.05-0.2, a calibrated 0.2)** - dropped - 0 was best on early builds; superseded by the auto share. Since 11-18: on stock v0.2.24 / v0.2.17 a fixed 0.55 share (no probe, no refinement) cost 20.7 % / 22.5 % of decode (r1, r2, r5; stock tuned S24c, S17c)
- **Start share from the CPU pool's size (STRATA_PCIE_START)** - planned - startup-only and not in the served build; Qwen4 day-one list (A0; Fable High #10; Pro audit of plan)
- **Timing-fed per-layer CPU/GPU split (STRATA_PCIE_BALANCE) and richer miss-cost models** - dropped - its +2.5-2.6 % screens were acceptance luck; -0.1 to +0.5 % at equal acceptance, within noise (11-11; Pro plan #2; r24 A3, A3c, GBAL)
- **At least one PCIe expert in layers with 2+ misses (STRATA_PCIE_MIN1)** - dropped - slower at equal acceptance (11-11; Fable xhigh #9; r24 A3, A3p)
- **Pinned PCIe share (0.40)** - dropped - no gain (r24 A3p)
- **PCIe picks = the layer's most-routed misses, helper-held excluded** - adopted - part of the fetch patch (A0; backlog I)
- **Rank PCIe picks by this window's saved CPU time (C1)** - dropped - the CPU pool's cost is per expert (~40 us), not per row (Astra #1; Fable xhigh #6; Fable High #10; r24 C1)
- **Gate/up/down transfers on three streams (PreScope-style)** - dropped - the streams share PCIe and DRAM; the gain estimate used GPU memory bandwidth (11-11; Astra, Fable xhigh and Pro audits)
- **PCIe expert groups computed beside the VRAM hits (P1)** - backlog - not measured; 0.44 ms of PCIe groups per window (tried)
- **DMA copy-engine mode instead of the copy kernel** - dropped - no measurable difference, measured at share 0 (r4)
- **Start the PCIe share's copy right after the plan, on a branch stream beside the VRAM groups (FE)** - backlog - parked: byte-identical; +1.3 % adjusted (+2.6 % at an 84-block grid, where a guard tripped), under +3 %; the copy takes SMs from the VRAM groups and costs the CPU pool 3-4 % (Astra 6.2 #01; r24 FE)
- **The same early copy on the copy engine at publish** - backlog - the PCIe share controller reads only the start-up link probe and the CPU pool's speed, so a hidden copy cannot move the share (Astra 6.2 #01; r24 FE desk)
- **A PCIe share rule that sees exposed time (the GPU's wait for CPU rows)** - backlog - about +2.5 % at most with today's copy (r24 FE desk)
- **GPU writes the CPU pool's quantized input rows (only what the CPU experts need)** - adopted - mapped copy 6.3 -> 3.4 us per layer; verify rounds 1.3 % shorter (r3, r11, r14)
- **Whole expert arena pinned for DMA** - adopted - needed for the helper and for DMA prompt streaming; upstream pins on Linux since (r6, r8; 11-11)
- **Upstream pinned stage buffers; upstream batched uploads** - dropped - stage buffers corrupted IQ3_S decode upstream; batched uploads cannot act with a helper (r14, r16)
- **Lossless compression of transferred or RAM-tier experts (GPU-side or in-cache decode)** - dropped - for today's speed: 400 real blobs in 6 formats, zstd 1.01x, entropy bound 1.04x (the codes are ~8 bits a byte); CPU decode 2.3 GB/s a core; even free GPU decoding +0.07 %; a re-check on Qwen4's files is on the day-one list (Astra #9; Fable High #8; r24 D3)
- **IOMMU passthrough, larger PCIe payload / read-request sizes** - backlog - boot-flag changes excluded this round; the IOMMU reads as translated (Fable Max #7; r24 X3)
- **Reserved hugetlbfs pages for the arena** - backlog - needs root; no evidence of page-walk cost yet (Fable Max #7; Fable xhigh #7; A0)
- **Transparent huge pages for the arena** - dropped - +0.01 %; CPU-pool time bimodal run to run (r1, r11; tried)
- **Direct NVMe-to-VRAM (GPUDirect Storage / P2PDMA)** - dropped - not supported on GeForce cards (Fable Max; Fable moonshot #10; Pro audits)
- (updated 12-09) **KV host copies by DMA (upstream STRATA_KV_HOST_DMA, v0.2.14)** - dropped - a candidate cherry-pick onto the Qwen4 base, to be priced on cold prompts. Since 11-18: priced on the v0.2.16 port: exact (exact7 7/7, every needle right), cold 128K / 200K prompts within the 1 % noise (upstream notes; port-0217 2D-1)
- (new 12-09) **KV prefetch for streamed K/V (upstream STRATA_KV_PREFETCH, opt-in; engine S reported +1.4 % at 128K)** - dropped - exact; cold 128K / 200K within the 1 % noise on the v0.2.16 port; it acts only past the 32,768 resident cells (engine S; port-0217 2D-2)

## CPU expert pool and kernels

- **One pinned worker per physical core, spin then sleep after 20 ms, host thread computes too** - adopted - already the default; workers never sleep inside a request (A0; r1, r4; Fable High #5; Fable xhigh #7)
- (updated 12-09) **Worker count 12 / 8, one CCD only, 4+4 across CCDs, --aux-cpus auto / host-thread affinity** - dropped - no gain, or slower. Since 11-18, on stock: 12 or 16 workers inside noise; one CCD -0.6 % / -1.3 % decode on v0.2.17 (r24 A4; r2, r8; stock tuned S24b, S17b)
- **Governor, C-state caps, cpu_dma_latency, spin-policy changes** - dropped - already the performance governor and EPP; no in-request sleeps (Fable High #5; Fable xhigh #7; A0)
- **Faster CPU expert kernels (IQ3_XXS singleton repack, AVX-512 IQ4_NL down for small groups)** - dropped - the exposed CPU wait caps them at 3.6 %, 2.7-2.9 % at most; X11, which would have raised that, stopped (Pro plan #5; Astra #4; r24 Phase C, X11S)
- (new 12-09) **Upstream's own CPU quant layer for the pool (OWN_CPU_QUANT=ON; on port-0224 with its AVX-512 dots, SIMD quantize_q8_K and the 4-row DOT_X4 dots)** - in progress - bit-exact against the current pool by record / replay twins (P3: 5,689 replay + 5,700 fixture rows; port-0224: 5,737 + 5,748 rows; a deliberately different control caught at row 0) and at least as fast in every part (decode +0.05 to +0.73 % raw, +0.10 to +0.55 % adjusted; prompts within noise); not in the served build. Exactness was measured with DOT_X4 on and speed with it off, so each form still lacks the other check; a port-0229 build and its exactness, twin and speed gates are prepared (port-0217 OCQ gates; port-0224 OCQ gates; port-0229)
- **Cost-weighted row partitioning, workload-dependent active worker count** - backlog - not scheduled; 95 % of CPU jobs are single-row and cost is per expert (Pro plan #9; r24 C1)
- **One pool batch per layer; helper launched after the pool starts** - dropped - exact; -0.33 % and -1.03 % (tried)
- (new 12-09) **STRATA_POOL_DEP=1 (the CPU-pool default upstream v0.2.17 turns on for this PC)** - adopted - exact (exact7 7/7); decode +0.55 / +0.60 / +0.67 % at the three acceptance slopes, narrowly inside noise at one; in every port since P3 (port-0217 2D-v4)
- (new 12-09) **Row-independent CPU expert groups (STRATA_IQ_MT_MIN=1)** - backlog - the pool's group-size rule (#152) sends a lone row to the one-token kernel and two or more rows to the multi-token kernels, so a row's last bits depend on how many window rows share a CPU expert (a placement-level effect, found while isolating the fixtures' coupling); =1 made all 5,606 replay rows independent; used in test gates only; not priced for serving (upstream notes -1 to -3 % decode) (port-0217 coupling gap; backlog Y)
- (new 12-09) **Switches inert on this pack or layout: the VNNI K-quant CPU rows (NO_KQ512 unset), STRATA_PF_FUSED_KQ=1, SPLIT_CPU_SHARE unset** - dropped - exact and within noise on P3; by the code they never act here (no K-quant expert in the pack, no layer split) (port-0217 catch-up c6-c8)
- **IQ gather / IQ prefetch switches** - dropped - no gain (r11; tried)
- **Q2_0 down path; hidden-activation quantization step** - dropped - 0.28 and 0.04 ms per window, under the bar (r11)
- **Revert the fused madd+add (vpdpwssd) in AVX-512 i-quant rows** - backlog - suspected +0.1-0.3 % per-window cost; needs a revert build (tried; 11-11)
- **512-bit IQ4_XS / Q5_0 CPU rows on or off** - planned - Qwen4 day-one list; acts on one layer of this file (tried)
- **Pre-expanded, decode-free CPU expert layout** - dropped - ~25 % more bytes on a bandwidth-bound path (Fable High #8; Fable Max)
- **Exact-zero census and zero-skipping in expert kernels (X7)** - backlog - needs its own logging switch and a gap; 5 % of CPU down bytes is worth ~0.8 % of a window (Fable moonshot #7; Pro audit of moonshot; backlog S)
- **Second PC as a remote CPU expert worker (send activations, return outputs)** - backlog - step 1 (X14, a CPU-only AVX2 kernel benchmark) is built and harness-checked here; the second-PC run is pending (Fable Max #2; Fable moonshot #2; backlog M)
- **Bit-identical expert arithmetic across tiers (fixed reductions, 16-bit-activation integer math)** - backlog - not a speed item; CPU and GPU quantize activations differently (Fable Max #10; Fable moonshot; engine I; backlog F1)
- **Give an outstanding GPU copy a short head start on DDR (stagger the CPU tile release)** - backlog - a 0-32 us delay sweep with a reverse-order control first; kill below 0.687 ms a window (Astra 6.2 #07)
- **Split one missed expert: gate/up on the CPU, the down projection on the GPU** - backlog - fit per-projection CPU and copy costs first; never expose a partly filled slot (Astra 6.2 #11)
- **AMX and dual-socket NUMA techniques** - dropped - no AMX; one NUMA node (Astra)
- **iGPU as a compute tier** - dropped - it shares the saturated DDR bus (Fable Max; Fable moonshot)
- **Second CCD for a predictor or polling thread** - dropped - the pool already spans both CCDs (Fable moonshot; Pro audit of moonshot)
- **RAM at 6200 MT/s** - dropped - unstable (memtest errors); 6000 MT/s since (r19; tried)

## GPU kernels (decode)

- (updated 12-09) **Fork hyper-connection read (STRATA_GR_FORK)** - adopted - +6.1 % over upstream's newer read; fork off costs +3.5-3.9 % step time. Since 11-18: on v0.2.16 the 40-prompt check's +0.186 NLL shift was traced to the fork (fork off = stock byte for byte); a shadow diagnostic found no divergence in 3,880 reads, and the new long-text NLL + KL check passed it (fork on = the earlier daily's arithmetic exactly; the fork's own effect inside the band); without it decode was ~3 % slower (r11, r14; tried; port-0217 KL-stock gap, 2B, NLL gate)
- **Other HC read variants: hand-tuned v2 / v4 kernels, staged read (HC_SPLIT)** - dropped - register pressure / L2 loads on the critical path; staged read bitwise identical but -1.4 % (r3, r4, r9; tried)
- (updated 12-09) **Upstream v3 HC read (STRATA_GR_V3)** - adopted - +1.6-2.7 %. Since 11-18: on stock v0.2.24 with a helper cache it adds ~4 % of decode after a ~32K prompt, nothing measurable on short answers (r9; tried; probe P-L2)
- (new 12-09) **The RTX 50 kernel set on the mixed card pair (STRATA_SM120_PERF=1, against upstream's mixed-card rule #6423, which sets it to 0 for the whole process)** - adopted - pinned on since port-0224, as gated. On our build it measured nothing (R27 against R27 with the set off: all 13 measures inside noise), because our own pins (QSA_SPLIT_ATTN, GR_V3, DEFAULTS=026) already replace most of the set. On stock v0.2.24 with a helper cache the rule costs 7-12 %: forcing the set back on gave +7.9 % on short answers and +13.1 % after ~32K (the bitwise part alone +7.2 / +8.5 %), 1.4-1.8 ms less per window, the largest part in the wait for the 5080 (-0.9 to -1.0 ms); it explains most of tuned v0.2.24's ~10 % decode deficit to tuned v0.2.17. Every switch in the set is already chosen per device; an upstream note is drafted (port-0224 final comparison; speed lead 2; probe P-L2)
- **GR_V3_PF=133** - backlog - identity 7/7, +2.06 % within 5.6 % noise; parked (tried)
- **Exact-T 5-8-token HC kernels (STRATA_GR_R2)** - planned - masked by GR_FORK here; Qwen4 day-one list (A0; tried; 11-11)
- **Certified two-pass sparse-attention index selector (STRATA_SELECT_TWO_PASS, upstream v0.2.12)** - planned - Qwen4 day-one list: its check mode first (identical ordered ids), then cold 128K / 256K reads (Astra 6.2 #02; upstream)
- **Row-wise QSA block scores (STRATA_QSA_ROWS) on the 5080** - backlog - expected <= ~1 %; its bench faults below 32,768 cells of context (Niko1221/Strata#6209) and is not run again without a fix (Astra 6.2 #05; r24 FE)
- **GR_FORK generalised to other model shapes** - backlog - compiled out at new shapes until a gain warrants it (tried)
- **Persistent one-kernel HC read (STRATA_HC_PERSIST)** - dropped - fails the long-context KL check and is +2.9 % slower; a re-test at Qwen4 shapes is listed (Pro plan #3; r24 A2)
- **Fused Q8_1 quantize + interleave (STRATA_QIL)** - dropped - not faster at byte-identical output (Pro plan #6; r24 A2)
- (new 12-09) **v0.2.17's sm_120 table picks: STRATA_Q80_ROWS1=1, STRATA_EXP_MODE=8** - dropped - exact; Q80_ROWS1 within noise twice (it acts on one tensor); EXP_MODE=8 -41 % decode (161.9 -> 95.4 tok/s; mode 8 also covers the sm_89 helper). Stock applies the table only when every card is sm_120 (port-0217 2D-v2, 2D-v3, catch-up c4)
- (new 12-09) **STRATA_LFUSE=1** - backlog - exact (7/7) and within noise on P3 (-0.28 to +0.21 %); no engine line proves it acted, so a trace comes first (port-0217 catch-up c1; backlog AC)
- (new 12-09) **STRATA_DEQUANT_SIDE=1** - backlog - not exact (exact7 3/7 on P3, while P3 repeated itself 7/7); speed first, then the NLL + KL rule (port-0217 catch-up c3; backlog AC)
- (updated 12-09) **Producers emit their consumers' Q8_1 blocks (QFUSE-style fusion)** - backlog - not tested; conflicts with the one-token fast path and HC_PERSIST. Since 11-18: upstream's STRATA_QFUSE=1 priced on P3: exact (7/7), +0.27 to +0.52 %, within noise; no engine line proves it acted, so a trace comes first (Pro plan #6; port-0217 catch-up c5; backlog AC)
- **BF16 HC exponent packing + fused rebuild kernel (X1 -> X8)** - dropped - 19.7 % net bytes saved on paper, kernel 8.5 % slower (Fable Max #6; Fable moonshot #4; r24 X1, X8)
- **Int8 HC copies for decode (STRATA_HC_Q8 / HC_REQ8)** - dropped - prompt and decode would read different values (tried; 11-11)
- **Dense tensors kept in native quantized form** - adopted - already the native dense path (Fable moonshot #4; Pro audit of moonshot)
- **Interleaved mat-vec (MMVQ_IL) with a row table measured on this card** - adopted - +2.0 %; card table +0.2 %; an sm_89 table gained nothing (r11, r14, r18; tried)
- **Split decode attention (QSA_SPLIT_ATTN)** - adopted - +3.0-4.3 % (r11, r14; tried)
- **Side mixer on its own branch (SIDE_MIXER=2)** - adopted - +2.5 % (r14, r18; tried)
- **Q8_K router rows (ROUTER_Q8K); one-read multi-token BF16 router mat-vec** - adopted - +1.4 %; weights read once per window (r3, r14; tried)
- **Shared expert and mixer work on graph branches / a side stream** - adopted - default on CUDA; a fork's mixer branches -1.5-1.7 % per round (r10; A0; Fable xhigh #9)
- **Upstream decode gains carried: GPU expert kernels (PR245), batched verify window, async commit, cluster kernels, commit batching** - adopted - measured +1 to +4.5 % each where priced (r5, r8, r9, r10, r14, r20)
- **Programmatic dependent launch (DF_PDL), graph priority, fused wait** - dropped - ~0.14 us per boundary; all within noise (r8, r9; tried)
- **DF_PLE** - dropped - -2.2 %; main GPU free VRAM fell to 25 MiB (tried)
- **CUDA-graph capture of the whole window to remove CPU flag waits** - dropped - verify is already graphed; launch gaps 1.5-3 us per layer; the waits are real CPU work (11-11; Astra, Fable xhigh and Pro audits)
- **GPU-side MoE planning; one-graph draft chain; one fewer in-window sync** - dropped - bounds 0.6 %, 0.1-0.17 ms, ~0.6 % (r8; tried)
- (updated 12-09) **L2 prefetch of the next layer's weights (G5a)** - dropped - needs a probe. Since 11-18: upstream's STRATA_L2_PF priced: exact, but -4.1 to -4.5 % decode on the v0.2.17 port, -2.8 to -3.1 % on P3 and -4.9 / -5.0 % in the stock sweeps; v0.2.20 made it opt-in (tried; port-0217 2D-v1, catch-up c9; stock tuned S24b, S17b)
- **Helper rows written in place (H2)** - dropped - 0.108 ms per window, under the 0.15 ms bar (tried)
- **Draft-only persisting L2 window for MTP weights** - backlog - not scheduled; estimated <= 0.75 % (Astra #8)
- **Fuse the accepted GDN-state replay into the next verify pass** - backlog - not scheduled; commit is already batched and async, estimated 0-3 % (Astra #7)
- **Two-window pipelined decode with GDN snapshots (--pipeline-windows)** - dropped - needs a model layer split and refuses helper caches; verify already avoids state commits (11-11; Astra and Pro audits)
- **Small-unroll and IL-pad kernel defaults (SMALL_UNR, IL_PAD)** - backlog - bit-identical by upstream's hashes; never priced (tried)
- **Tiled dense layout (engine I, ~3 % claimed)** - backlog - not reviewed (backlog F1)

## Speculative decoding and drafting

- (updated 12-09) **MTP at --spec 7 with cumulative draft length (DRAFT_CUM)** - adopted - +3.2 % vs spec 4. Since 11-18: on stock, without DRAFT_CUM and the cost gate, 7 drafts were 12.9 % (v0.2.24) and 9.6 % (v0.2.17) slower than stock's 4 (tried; stock tuned S24c, S17c)
- **Other draft depths and floors (spec 3-8, min-p 0.3-0.7)** - dropped - flat optimum; --spec-min-p 0.5 kept (r2, r8, r9; tried)
- **Cost-aware draft length fitted on this PC (STRATA_COST_GATE)** - adopted - +3.4 % decode; -2.0 % after 120K prompts (r12, r14, r19; tried)
- **Exact speculative sampling with sampled drafts (STRATA_SPEC_EXACT)** - adopted - +2-3.5 % decode, higher acceptance; distribution checks pass (r9, r14; tried)
- **Upstream SPEC_PROB (also with GATE=top); upstream coupled drafting** - dropped - biased by min-p gating on the drawn token's q; slower (r8, r19; tried)
- **Upstream cost-aware window (STRATA_SPEC_COST), live miss-aware gate** - dropped - within noise (-0.48 %); incoherent stacked on COST_GATE + DRAFT_CUM (Fable High #6; 11-11; r24 A5)
- **Expected-miss feature in the cost gate (X12); pricing every draft depth** - dropped - feature -0.03 %, re-tuned per-depth stop +0.17 % on held-out requests (Fable Max #8; Fable xhigh #10; r24 X12)
- (updated 12-11) **Block verification of the single MTP chain** - dropped - +0.175 % committed tokens per window (95 %: +0.11 to +0.22 %), from a capture of the drafter's exact q and the target's top-64 rows; the prediction matched observed acceptance within 0.5 points at every depth. Since 11-18: the capture's three starts were byte-identical copies, so the interval counted each request three times; on one start +0.175 % reproduces exactly with 95 %: +0.035 to +0.249 %; still dropped (Astra #3; Fable xhigh #3; Fable High #4; Pro plan #4; 11-11; r24 BV; code r29)
- **Token recycling: the target's past distributions at the same recent ids as the first draft** - dropped - an oracle replay gains +0.062 commits a window, under the 0.12 hurdle; MTP's first draft already overlaps the target 80 % (Astra 6.2 #03; r24 BV capture)
- **Multi-draft / tree verification (GBV with K>1, traversal, OT multi-draft)** - dropped - tree drafting measured -10 %; wider expert unions per window (r12; 11-11; audits)
- **Relaxed verifiers that accept near-misses** - dropped - not distribution-preserving (Astra)
- **Prompt-lookup drafter (--suffix-draft 3)** - adopted - served default; longer matches (8, 16) gained nothing (r1, r10; tried)
- **Lookup windows up to 12 rows (--lookup-max-t)** - dropped - +0.96 % within noise and failed distribution checks; later traced to window numerics, wide lookup draws untested (tried; r24 X2)
- **Suffix-tree drafting, wider or slow-start copy windows, long copies verified as a prompt chunk (X10)** - dropped - best causal policy +0.3 %, hindsight ceiling ~5 %; each wrong copy row costs ~3 ms (Fable xhigh #5; Fable moonshot #3; r24 X10)
- **Copy drafts only where MTP's own first drafts agree** - backlog - offline test first; build only at ~+3 % (backlog R)
- **Cheaper draft-only drafter (fewer or lower-precision draft experts, smaller draft top-k, profiled draft step) (X13)** - dropped - ceiling 2.1 % central (3.1 % in the most optimistic corner) before any acceptance loss: drafting 2.33 of 21.7 ms, 205 MiB read a draft step, 3.31 drafts a window; fewer experts alone ~0.2 % (Fable High #7; Fable moonshot #5; r24 X13)
- **Engine B's tuned MTP draft layer** - dropped - a wash (tried)
- **Retrain the MTP head for acceptance length** - dropped - outside this round's lossless brief; low expectation after the tuned-layer wash (Fable High #9; Pro audit of Max)
- **Drafter adapter** - dropped - ~0.4 % (r12; tried)
- **Online draft calibration (per-depth temperature, token bias)** - backlog - the adapter's ~0.4 % lowers expectations (Fable Max #9; r24 backlog)
- (updated 12-09) **DFlash / DFlash2 drafters** - dropped - +7 % upstream at matched slots, a tie on two cards; model-specific. Since 11-18, measured on stock only: stock's DFlash2 drafter in place of MTP, as stock's setup writes it for this pair (window 6, confidence 0.35, a layer split), decoded 8.5 % (v0.2.24) and 8.3 % (v0.2.17) slower, with prompts 4.0 / 3.0 % faster and 0.466 / 0.464 of drafts accepted; the one-card form (window 8, confidence 0.7) did not fit in the 5080's memory. Skipped on our build unless something changes; the drafter is specific to Flash-Next (backlog P; tried; stock tuned S24c, S17c)
- **Drafter on the helper GPU, trunk on the main GPU and CPU (DeepSeek config)** - adopted - about +10 % decode on that model (DeepSeek round)
- **Drafter on separate hardware or a second stream in the Qwen setup (fork two-GPU mode, MTP_ASYNC)** - dropped - 40 ms cross-GPU waits; second stream exact but +2.2 % slower (11-11; r9)
- (new 12-09) **Defer the CPU experts out of the verify window (engine S's VERIFY_DEFER_CPU) and its KVA mode** - dropped - lossy by that engine's own notes (engine S; backlog X)
- **Drafting during verification** - dropped - MTP needs the verifier's final state; <= 2 % (Fable Max; Fable moonshot)
- **Lossy model twin as a self-drafter** - dropped - at most 1.7x over exact decode given the GPU floor (Fable moonshot)
- **Two-stage output head (Q6_K candidate head, sketch-certified bound)** - dropped - 2.2 % wrong top-20 where capped, +0.7 % within noise; the bound is too loose (tried; Fable Max)
- **Draft-head vocabulary list (English/code vs CJK)** - adopted - English/code list kept; the CJK list cost 1-2 % on English decode (r7, r9)
- **Smaller drafter attention window (16K)** - dropped - prompts <= 3 % faster, long-context decode risk (r8)
- **Faster sampler (upstream split top-k)** - adopted - 2.4-2.6 ms saved per round at top-k 20 (r8)
- **Faster draft sampler** - dropped - 0.8 % (r12)
- **Two token groups in one window (--spec-split)** - dropped - the GPU does the dense and HC work twice; spec 8 + split -3.6 % (r3, r4, r7; tried)
- **Gumbel-coupled drafter-invariant verification as a test mode** - backlog - not scheduled (Fable moonshot; Pro audit of moonshot)
- **A schema / edit-syntax drafter for tool calls** - backlog - needs ~30 % coverage on held-out agent sessions, scored against both lookup and MTP (Astra 6.2 #12)

## Prompt path (prefill)

- **HC up-projection + mix in one kernel (STRATA_HC_UPMIX)** - adopted - exact; pp16k +3.3 %, pp64k +4.5 % (tried; backlog H)
- **Prompt tail split (STRATA_PF_TAIL_SPLIT)** - backlog - +6.1 / +2.6 % but drops the 16K mid-prompt checkpoint; after Qwen4 day one (tried; backlog H)
- **Next chunk's expert fetch ahead (STRATA_PF_AHEAD)** - dropped - exact, +0.2 / +0.6 %, within noise (tried; 11-11)
- **Larger first chunk + 22,528-token cap stack** - backlog - prompt +15.9 / +8.9 % but decode -3 to -4 %; retry without the checkpoint pool (tried; backlog H)
- **Checkpoint pool (STRATA_CKPT_POOL)** - dropped - no gain; it excludes the chat cache (tried)
- (new 12-11) **Background copy of a checkpoint's GDN state (STRATA_CKPT_ASYNC=1)** - dropped - it would act on our prompt checkpoints and is exact (byte copies), but it moves only the ~118 MB device-to-host copy (the vector's page faults stay): ~5-20 ms per checkpoint, ~0.2-0.8 % of a cold 64K read (guess), under the +3 % bar, for a permanent ~118 MB VRAM stage; the checkpoint pool priced the larger part at noise (Fable Max 12-11; code r29)
- **Larger prompt chunks (4K -> 8K -> 16K)** - adopted - 16K: TTFT -2.9 / -3.7 %; 12K and 32K rejected (r1, r2, r10, r11; tried)
- **Equal-size prompt chunks (#693)** - adopted - up to -12.4 % TTFT, never slower; dropped once in r11 for a lost checkpoint (r11; tried)
- (updated 12-09) **CPU share for short prompt chunks (0.4 below 1,792 tokens)** - adopted - first token -15 / -21 %; it costs above ~2K tokens. Since 11-18, on stock (a share up to 3,072 tokens): capping it at 1,792 read 8K prompts 1.6-1.7 % faster, turning it off 2.2-2.4 % faster (rounding-level; prompt-read-only settings cannot be checked by the NLL scorer, so they stayed out of stock tuned) (r16, r19; tried; stock tuned S24c, S17b, S17c)
- (new 12-09) **v0.2.17's link-aware CPU prompt share (the explicit share removed)** - dropped - not exact (exact7 3/7); short-prompt first token -1.86 % (noise 2.0 %), cold 16K +0.68 %: nothing measurable (port-0217 2D-v5)
- **Fused int8 prompt experts (STRATA_PF_FUSED)** - adopted - TTFT -3.3 to -3.7 % (r10; tried)
- **v2 prompt-expert kernels + wide dequant (PREFILL_V2, DEQUANT_WIDE)** - adopted - TTFT -4 to -9 % (tried)
- **Prompt experts read in place (no copy into the MMQ group buffer)** - adopted - -3 % prompt time (r8)
- **Prompt MMQ tile sizes** - dropped - the best fixed tile saves 0.3 % of a 32K prompt (r9)
- (updated 12-09) **Int8 tensor-core prompt attention (PROMPT_ATTN_IMMA)** - dropped - TTFT -2.7 % but changed top-1 picks below the floor; retest against a higher-precision reference backlogged. Since 11-18: worth about +1.6 % at 8K (upstream's figure on another sm_120 card) and +2.8 % from 32K (our own TTFT measurement); alone it fails only the top-1 count (16 of 120 changed against a bound of 12.1) while its KL is the lowest of any variant; one of the three stock prompt defaults behind stock's faster prompt read (tried; backlog D3; speed lead 1; prompt-read lead)
- **Layer-major / layered prefill** - dropped - another summation order; upstream's switch targets layer splits; pinned off (11-11; Fable xhigh audit)
- (new 12-11) **Super-chunk size of the layer-major prompt walk (STRATA_PREFILL_LM_TOKENS)** - dropped - a knob of the layer-major walk (pinned off, and it refuses our fused prompt layout); default 32,768 at our 16,384 chunk; a super-chunk takes no checkpoint before its end, so the periodic 16K checkpoints thin out (one in two at 32,768); rounding-level as the walk (Fable Max 12-11; code r29)
- **GDN chunked prefill (FlashQLA-style)** - dropped - BF16 ~1,600x less accurate; the recurrence is 7.6 % of prompt GPU time (r8; tried)
- (updated 12-09) **Upstream GDN prompt paths (GDN_TC, GDN_CONVL2)** - dropped - failed the 40-prompt KL band; pinned off. Since 11-18, split by switch: GDN_TC (a chunked tensor-core scan: another algorithm) is worth about +2-3 % (desk estimate: the remainder of the measured stock gap) and fails clearly (KL mean 0.86 on the port, 0.67 on stock, against a bound of 0.401; not from one prompt); GDN_CONVL2=2 (one-pass conv + q/k norm, a last-bit change) is worth ~+0.6 % (estimated from bytes moved) and fails only the KL mean, all of it from one prompt (0.486 against 0.401); v0.2.29's register kernel CONVL2=1, called bit-for-bit upstream, is not bit-exact in our nvcc 13.3 build (its compiled code fuses a square into an FMA where our path rounds it); the long-text NLL scorer reads through the decode windows and cannot see these prompt-only paths (tried; backlog G2; speed lead 1; prompt-read lead)
- **PF_HC_REGION with PREFILL_V2** - dropped - not exact (tried)
- (updated 12-09) **Fused QSA rms-norm + rope in the prompt (STRATA_QSA_FUSE_NR)** - dropped - never priced; its parity test was HIP-only. Since 11-18: the phase it shortens took 2 ms of a 3,799 ms 16K read (under 0.05 %): not worth a gap (tried; 11-11; speed lead 1)
- **Stream prompt experts from the helper's VRAM (PREFILL_HELPER_SOURCE)** - dropped - +0.2-2.2 % TTFT: the x4 link is the wrong pipe (r19; 11-11)
- **Draft-layer prompt pass on a second stream (MTP_ASYNC)** - dropped - exact but +2.2 % slower (r9; 11-11)
- **Residency- and multiplicity-aware short-prefill placement; no hot-set eviction between chunks (Ostinato-style)** - backlog - not scheduled (Astra #5; 11-11)
- **A restart checkpoint inside the fast prompt chunk (keeps the tail split's gain)** - backlog - count usable prefix boundaries on real edits first (Astra 6.2 #06)
- **Cancel unissued prompt uploads once the exact router runs** - backlog - count the bytes still cancellable at that point first (Astra 6.2 #09)
- (updated 12-09) **Strata's own prompt kernels without MMQ + equal-chunk cut (v0.2.14)** - dropped - not ported; would re-gate the passed baseline. Since 11-18, measured on the v0.2.16 port: cold 16K / 128K / 200K 2.1-2.6 % slower than our v2 prompt kernels (the 40-prompt NLL failure first seen in that gate was later traced to our hyper-connection fork, not to these kernels); our PREFILL_V2 chain was ported instead, and cold prompts were at least as fast again (upstream notes; port-0217 stage 1, KL-stock gap, 2B)
- (new 12-09) **Stock's faster prompt read (stock v0.2.17 on the 5080 alone: +3.5-4.2 % at 8K-128K against P3)** - dropped - the cause is stock's three non-exact prompt defaults that our ports pin off (GDN_TC ~+2-3 %, IMMA ~+1.6-2.8 %, CONVL2 ~+0.6 %; desk estimates), net of our v2 kernels' ~-2.35 %; "the 5080 alone" adds only HC_UPMIX, which we already run; nothing exact is left to port (stock tuned; speed lead 1; prompt-read lead)
- (new 12-09) **--short-read 16 (v0.2.17's default) against our pinned 64** - backlog - not exact (it also changes how a cold prompt's last piece is read); follow-ups of 24-32 new tokens 5-24 % slower, of 48-64 tokens 5-25 % faster; a threshold near 40 would keep only the gains, judged by the NLL + KL rule (port-0217 2D-v6; backlog AB)
- (new 12-09) **Stock's prompt-chunk rule for cards of 16.5 GiB or less (#5199: a bare --prefill auto stays at 8,192-token chunks)** - dropped - it explains stock v0.2.24's -7 to -8.5 % prompt read at 32K-128K (a 64K prompt streams the non-resident experts 8 times instead of 4); not exact; our ports set auto:16384 (speed lead 2)
- (new 12-09) **Routed-expert streaming in the prompt (upstream STRATA_PREFILL_ROUTED_STREAM, #4283)** - backlog - a one-flag test; it gained only on packs that stream a lot, ~0 expected on IQ3_S (engine S; backlog X)

## PLE n-gram table

- **Larger PLE row cache (4M / 8M rows; 32M proposed)** - dropped - within noise / slower (11-11; Astra #6; Pro plan #10; r24 A3)
- (updated 12-09) **PLE table in RAM or fully in the page cache** - dropped - over the lock limit; a whole-table page cache gave <= 1.6 % prompt. Since 11-18: stock keeps the PLE rows in RAM; worth about +0.5 % on cold prompts (the PLE phase is 0.8-1.2 % of a read) for ~26.8 GiB more RAM beside the 46.8 GiB arena and the 12 GiB chat cache, against a 12 GB free-memory floor (r2; tried; 11-11; speed lead 1; prompt-read lead)
- **mmap PLE reads with MADV hints** - dropped - cold mmap faults serially; direct reads used (r1; 11-11; audits)
- **Parallel PLE reads on a thread pool** - adopted - prompt reads +40 % then; upstream since (r1, r2, r5)
- **More PLE reads in flight (256)** - dropped - no gain (tried)
- **Batched layer-1 PLE and next-chunk PLE prefetch in the prompt** - adopted - prompt -7 % / -2 %; upstream since (r3)
- **Unblock gather_batch during an in-flight per-token read** - dropped - code misread: prefetch tickets are separate (11-11; Astra and Pro audits)
- (updated 12-09) **Stack fast path for small PLE batches (v0.2.13)** - adopted - comes with the v0.2.13 port base. Since 11-18: in every served build since P3 (upstream code from v0.2.13 on); not priced separately (11-11; Pro audit; port-0217)
- **Per-layer PLE cache split** - dropped - no-op with one table (11-11; Fable High audit)
- **PLE reads beside layer 0 on a thread; next window's first-token rows prefetched at commit** - dropped - the wait moved to the GPU; the commit prefetch gained 1-3.7 % once, nothing on later bases (r6, r14)
- **Prefetch-key matching fix (#2622)** - adopted - in the engine since v0.2.6 (11-11)
- **SSD keepalive (upstream default)** - adopted - first token ~10 ms sooner after idle, no cost (r9)
- (new 12-09) **PLE compact rows + a PLE copy stream (PLE_COMPACT=1, PLE_COPY_STREAM=1)** - backlog - exact (7/7) and within noise on P3 (short +0.15 %, cold 16K +0.27 %); no engine line proves they acted, so a trace comes first (port-0217 catch-up c2; backlog AC)

## Memory, KV and conversation caches

- **256K context (--max-context 262144)** - adopted - -0.63 % short decode accepted (r24 C256)
- **KV streaming with int8 KV (32,768 resident cells)** - adopted - streaming off -4 / -7 % (r1; tried)
- **--kv-resident 16384** - dropped - +1.2 %, within spread (tried)
- **Other KV formats (q4_0 and others)** - backlog - q4_0 gave nothing at <= 32K early on; no A/B on current builds (r1; tried)
- **Custom chat cache patch (park conversations in RAM, 16 slots / 12 GiB)** - adopted - back to a parked chat in 0.36-0.75 s (r3, r8, r9; tried)
- **Upstream conversation cache** - dropped - prompt -6.8 %; synchronous parks; ~3.5 GB more RAM (r8; tried)
- (new 12-11) **Asynchronous park of upstream's conversation cache (STRATA_PARK_ASYNC=1: device K/V staged in VRAM, copied to the host on a background thread)** - dropped - acts only in upstream's conversation cache, which runs off here (--conversation-cache-mib 0); our --chat-cache parks host-to-host and never calls it, so an async park for us would be a new patch (park 100-139 ms at 54K); exact (byte copies) (Fable Max 12-11; code r29)
- (new 12-11) **Parked K/V kept in VRAM for device-to-device returns (STRATA_PARK_VRAM_MIB=N, with PARK_ASYNC)** - dropped - the same upstream conversation-cache path, off here; on the 5080 that VRAM would come out of the expert slots; exact (byte copies) (Fable Max 12-11; code r29)
- **Cached-turn re-encoding fix (#567)** - adopted - TTFT -31 / -61 % on cached 31K / 98K turns (r11, r18)
- **Prefix cache with RAM + file tiers that survives restarts (engine I)** - backlog - not reviewed (backlog F1)
- **Reuse chat-cache save buffers** - dropped - theory not supported by the page-fault data (tried)
- **Lazy CUDA module loading** - adopted - ~250 MiB more free VRAM after load (r4)
- **Experts beyond RAM: file tier with direct reads (used for DeepSeek; Qwen4 fallback)** - planned - Qwen4 day-one arm only if the quant doesn't fit RAM; direct reads +15-48 % over the page cache; stand-ins ran 14-51 tok/s (r15, r19; r24 X4; Fable Max #5)
- **New io_uring SSD expert reader / buffer manager; chat-cache spill to NVMe** - backlog - only if the existing O_DIRECT tier proves the bottleneck (Fable Max #5; Fable moonshot #10; r24 X4)
- (new 12-11) **Upstream's RAM-copy adaptation in the resident RAM mode (STRATA_RAM_ADAPT=n: between windows, up to n experts the windows keep routing to take the RAM-copy places of unused ones, <= 4 pairs a layer)** - backlog - acts only in the resident RAM mode (needs the file tier's RAM copy), so not in today's arena mode; placement only, rounding-level at worst (a promoted expert becomes pinned, so the PCIe share may take it); price only on a Qwen4 that runs in resident mode (Fable Max 12-11; code r29)
- (new 12-11) **Staged RAM-copy promotions seeded by the prompt's routing (STRATA_RAM_ADAPT2=1, with RAM_ADAPT=n)** - backlog - resident RAM mode only, as RAM_ADAPT; its prompt seed comes from the prompt path's routing hook, which our fused prompt kernels never call for chunks of 1,792+ tokens, so with our prompt path it reduces to staged RAM_ADAPT; Qwen4 resident arm only (Fable Max 12-11; code r29)
- (new 12-11) **File-tier read-ahead (STRATA_IO_PREFETCH: whole-blob preads and the next layers' predicted experts on 8 I/O threads, behind a page-cache gate; on by default on the Linux mapped tier)** - dropped - mapped (page-cache) tier only, a no-op with the direct reads we chose for overflow; r15 priced it on the mapped tier: +4.2 % in a 4.5 % spread, +12.5 % in a 38.7 % spread, -8.7 %; exact (reads only) (Fable Max 12-11; code r29; r15 s4; r24 X4)
- (new 12-11) **Scheduled read-ahead (STRATA_IO_PF_SCHED=1: a deadline per read, confidence admission, a per-window byte budget)** - dropped - works only inside STRATA_IO_PREFETCH, so mapped tier only and inactive with direct reads; exact (reads only) (Fable Max 12-11; code r29)
- (new 12-11) **Prompt reads unbuffered while decode keeps the page cache (STRATA_PROMPT_DIRECT=1)** - dropped - acts only when the file tier is buffered; on the direct tier prompt reads are already unbuffered (direct reads +15-48 % over the page cache); same bytes; revisit only if a Qwen4 arm reads decode through the page cache (Fable Max 12-11; code r29)
- **Lower swappiness for long-prompt swap-outs (DeepSeek)** - backlog - needs root (backlog D8)
- **Vision tower kept in RAM between pictures (DeepSeek, upstream v0.2.10)** - backlog - ~320 MiB more VRAM for experts; next DeepSeek round (backlog F2)
- **Share VRAM between scratch buffers with disjoint lifetimes** - backlog - a lifetime simulation over the worst legal schedule first; kill below 0.687 ms a window (Astra 6.2 #04)
- **Gather only the old KV pages a short warm suffix selects** - planned - Qwen4 day-one list; size it first by the warm-continuation staging cost at 128K / 200K (Astra 6.2 #08)
- **S3-FIFO-style protection of revisited sparse-attention KV pages** - backlog - matters only if sparse pages spill to host; log page sets and replay first (Astra 6.2 #10)
- **Lay cold SSD experts out in co-request order** - backlog - only if Qwen4 spills experts to the SSD (Astra 6.2 #13)
- (new 12-09) **Elastic buffers for a ~1M context (a per-request K/V staging pool, a VMM-backed indexer, MAP_NORESERVE host K/V, host RoPE tables; engine S's 1M chunk grew from 512 to 4,608 tokens and a 300K cold prompt ran 3.3x faster)** - planned - Qwen4 day-one kit, only if the model goes to ~1M and a small-chunk failure shows; first read every buffer sized by --max-context; bit-exact by design (engine S; backlog X)
- (new 12-09) **Message-boundary / prompt-cache-tail checkpoints (upstream opt-ins) for an edited last message** - backlog - low; warm turns only (engine S; backlog X)

## Measurement and harness

- **Acceptance-adjusted speed metric** - adopted - detects ~0.7 % at 4 v 4 starts vs ~3.7 % for raw tok/s (r24 base-drift)
- **Fixed-work vs free-running tests (replayed histories, held placement, pinned share)** - adopted - separates kernel speed from acceptance and adaptation (Pro audit of plan; r24 plan)
- **Baseline diagnostics (widths, per-depth acceptance to depth 6/7, bytes, intervals, pool wake, exposed PLE wait, engagement lines)** - adopted - overhead within noise (A0; r24 A1; Fable xhigh #10)
- **Routing trace v2 + causal replay, with hindsight labelled as bounds** - adopted - 102,190 windows captured; dump-routing fixed to accepted rows earlier (r6; r24 B1)
- **GPU-clock phase stamps per layer-step (deadline map)** - adopted - distortion within noise (r24 X9)
- **Correctness gates: exact7, long40, sampled-distribution test, KL bands** - adopted - every speed change passes its contract first (tried; r24 plan)
- **Live admission read-back as part of a byte contract** - adopted - exact7 runs with the adaptive tier off, so a change that writes admitted slots also needs the live read-back (241 M slots read back in FE, 0 differ) (r24 FE)
- **Forced-path state fixtures (rejection at every depth, bonus token, admissions)** - adopted - built and run in A1; the state check against today's width-to-width differences failed narrowly, so no wider verifier is built (Pro audit of plan; r24 A1)
- (new 12-09) **A negative control in every correctness check** - adopted - since 11-19 a deliberately broken variant must fail, or the check is NOT DECIDED; fault switches exist only in diagnostic builds (port-0217 fixtures gate)
- (new 12-09) **Bit-identity between consecutive ports, then a reduced gate set** - adopted - port-0228 matched port-0224, and port-0229 matched port-0228, in every comparison of the identity gate (exact7 token streams, 40 of 40 long40 logit files), so the stored NLL calibration was reused (port-0228; port-0229)
- (new 12-09) **The final comparison exactly as served: 13 measures in three gaps** - adopted - prompt read 8K / 64K, decode short / ~32K / ~128K, a tool-calling replay and a recorded coding-agent replay; 4 interleaved forward / backward passes; each gap's own noise floor; a difference inside it is NOT DECIDED (port-0224; port-0228)
- **About +3 % predicted end-to-end gain before any build** - adopted - this round's build threshold (Pro audit of plan; r24 plan)
- **Bandwidth-wall probes: fewer workers, DDR / GPU memory clock steps, link cap, memory-controller counters (X5)** - dropped - the worker sweep ran (A4); the clock and counter arms need root or BIOS, recorded as limits (Fable Max; Fable moonshot; r24 X5)
- **In-run A/B (flip a switch every ~16 windows)** - backlog - not adopted; interleaved starts used instead (Fable moonshot; Pro audit of moonshot)
- **Served repeatability: fixed draft-cost table, placement from logical counters, upstream's share in the draft-cost table** - backlog - the daily stays adaptive (backlog K; Fable Max #10; upstream notes)
- (updated 12-09) **Many-position NLL gate on ~200 long texts** - adopted - parked (11-17). Since 11-18: a smaller form became the rule for every change on 11-20: 24 mixed documents, 98,330 tokens forced through the decode windows, a bootstrap interval by document, the band from two references (stock and the daily). A KL condition at 1.10x the larger reference was added because mean NLL alone caught the deliberately lossy control (tail skip 4: KL 11x stock's, 13 % of top-1 picks changed) only through one document (backlog G1; port-0217 NLL gate)
- **Strata's own tuner (strata tune auto)** - backlog - never run (tried; Fable High #10)

## Other (concurrency, models, ports, serving)

- **Two requests in one verify window; --batch 4** - dropped - pairs finish 20 % later; batch slots cut the cache from 4,585 to 2,781 slots (r7, r12; tried)
- **Two column groups offset half a layer so GPU and CPU phases overlap (drafting hidden too)** - dropped - Phase D cost model: central +0.1 %; the GPU is ~95 % busy in a window and a second group adds a 101-112 us dense pass per layer; +3.0-4.2 % only with a PCIe copy that costs the GPU ~no compute; the earlier --spec-split lost (Fable xhigh #1; r24 D1)
- (updated 12-09) **Concurrency for Flash-Next: two requests at once (anti-phase interleave or batch slots)** - parked (the setup owner, 11-20) - X9 shows the GPU ~95 % busy in a decode window (it waits 0.74 ms for CPU rows and 0.14 ms for the plan in 18.7 ms), so filling every gap is worth ~1.05x; an outside review estimated 0.9-1.1x total for 2 agents. Agents keep using the queue (tool-wait overlap +5 % / +46 %, r7). Re-check per model with the GPU-busy test in the Qwen4 day-one kit. The history: two requests in one verify window finished 20 % later (r7); batch slots cut the main cache from 4,585 to 2,781 slots (r12); the served queue gave 156 / 143 / 142 / 137 tok/s in total at 1 / 2 / 4 / 8 requests at once (r20); --batch 4 gave 110 / 97 / 116 tok/s in total at 1 / 2 / 4 chat requests against the queue's 124 / 119 / 126 (r22); a two-group overlap model came to +0.1 % (r24 D1). Not re-measured on the served build (r7; r12; r20; r22; X9; Fable Max #3)
- **Display on the iGPU, not the helper card** - adopted - desktop redraws on the helper cost up to ~17 % on research traffic (r11)
- **Reasoning effort medium by default** - adopted - suite 94.5 vs 90.7 for xhigh, in about 1/3 the time (r21; tried)
- (updated 12-09) **Picture reader on the CPU** - adopted - a GPU reader on the helper cost 1-2 % decode. Since 11-18: the port's own CPU reader at ~2,000 image tokens (from P3): small-text character errors 0.1 % against the earlier reader's 1.2 %, about the same time to the first word (6.0 against 6.5 s), half its memory; a GPU reader arm was dropped (the helper's VRAM is worth ~0.16 % of decode per 100 MiB) (tried; port-0217 picture A/B, helper gate)
- **IQ3_S GSQ-RCO quant** - adopted - top-1 87.4 % vs Q8_0 (tried)
- **NVFP4 / FP4 packs** - dropped - decode ~30 % slower (r20, r21; tried)
- **UD-Q4_K_XL, UD-IQ3_XXS and expert splices** - dropped - Q4 decode -51 %; the IQ3_XXS variants had worse KL for +2-3 % decode (r16; tried)
- **Engine-aware mixed quantization by placement tier** - backlog - desk study first (backlog L)
- **Engine B at its defaults, or made lossless** - dropped - not lossless at defaults; the lossless estimate was not built (tried)
- **DeepSeek prompt-path port ("BORROW") and engine M's prompt-compute ideas (helper read share, MMA attention, lean tiles, store huge pages, exact-size store slots)** - backlog - estimates only (backlog D5)
- **Long-context decode change (engine I, +25 % claimed at 250K)** - backlog - not reviewed (backlog F1)
- (updated 12-09) **Pin upstream 0.2.7 per-card defaults off (STRATA_DEFAULTS=026)** - adopted - the new defaults were never priced one by one. Since 11-18 the same rule holds for every release: new defaults that act on our path stay pinned off until priced (v0.2.17's set, priced in 2D; v0.2.24's ADAPT_MID=0; v0.2.29's NV8211=0) (tried; port-0217, port-0224, port-0229)
- **v0.2.10 port** - dropped - screen decode -0.87 %, fixture blend -2.5 % (tried)
- (updated 12-09) **v0.2.13 port as the next base** - dropped - baseline pass vs the daily; the Qwen4 day-one base. Since 11-18: superseded by a port onto v0.2.15, retargeted to v0.2.16 and then v0.2.17 (port-0217, below) (tried; upstream notes; port-0217)
- (updated 12-09) **Move to v0.2.14 / v0.2.15** - adopted - no capability we lack; would re-gate everything. Since 11-18: done by the v0.2.17 port, P3 (below), re-gated in full and served from 11-24 (upstream notes; port-0217)
- (new 12-09) **port-0217 (P3): upstream v0.2.17 + our 39 commits** - adopted - served 2026-11-24 to 12-07. Its final comparison, exactly as served, found it at least as fast as the earlier v0.2.8-based daily in every part (decode -0.65 % raw, noise 1.61 %; cold 16K / 128K / 200K -0.4 / +0.5 / +0.5 %); the identity, rollback-fixture, NLL + KL (fork on = the earlier daily's arithmetic), sampled-distribution, tool-call and Qwen4-shape gates passed; v0.2.17's new defaults pinned off, POOL_DEP adopted (port-0217)
- (new 12-09) **port-0224 (R27): v0.2.24 + 41 commits** - adopted - served 12-07 to 12-08; at least as fast as P3 on all 13 measures (all inside noise), NLL d 0 / KL 0 against P3 (the same arithmetic), every gate passed; the RTX 50 set pinned on, ADAPT_MID=0 (port-0224)
- (new 12-09) **port-0228 (R28): v0.2.28 + 41 commits** - adopted - served since 2026-12-08; bit-identical to R27, level with R27 and P3 on all 13 measures. Nothing in v0.2.25-v0.2.28 changes the Flash-Next path: the new one-token HC down rows act only on Q8_0 HC weights (ours are BF16) and are exact; the new fused prompt KQD kernel is compiled out at our expert width 640 (port-0228)
- (new 12-09) **port-0229: v0.2.29 + 41 commits, STRATA_NV8211=0 pinned** - in progress - the identity gate passed and found it bit-identical to port-0228 (v0.2.29's PDL / restrict code generation changed nothing the gate compares); the NLL + KL candidate passed; the serve gate found a parser regression (our think-fence commit overrode upstream's fix for a code fence glued to the closing think tag, giving an empty reply), fixed in a follow-up commit; the remaining gates resume on it (port-0229)
- (new 12-09) **v0.2.29's #8211 bundle, on for a "measured desktop RTX 5080" through SM120_PERF=1 (suffix drafter v2 + JSON / diff shadow proposers, a QSA prompt block scorer TC v2 + top-k, a fused prompt combine write, the HC region, a GDN norm warp; most decode parts stay off under DEFAULTS=026)** - planned - pinned off on port-0229 so the port stays bit-identical; upstream calls each part bit-exact, unproven here; pricing gates prepared: byte checks plus two short profiler runs that prove the parts ran, the sampled-distribution test for the new drafter (its drafts change acceptance, not the distribution), then speed as served (port-0229)
- (new 12-09) **Our build against stock Strata tuned for this PC** - dropped - our build kept. Stock v0.2.17 and v0.2.24, each tuned by a one-switch sweep from stock's own setup (a layer split across both cards), combined and KL-checked (lossless settings only), then compared with P3 / R27 exactly as served: stock decodes 9-18 % slower at every length, generates 17-26 % slower in both replays and takes 18-24 % longer on the coding replay; stock's best setup is the helper cache on both cards; v0.2.24's 5080-alone setup failed the NLL rule on one document (stock tuned; speed lead 1, 2; doc 20 desk)
- (new 12-09) **Looped Qwen3.8-Flash-Next (a community loop adapter that re-runs layers 16-31 two or three times; upstream draft PR #7673)** - dropped - not lossless by design, so only an opt-in mode judged on task scores. Desk 12-03: it needs the draft PR, ports onto port-0224 but not P3, is bit-identical at one pass by the code, and its published numbers are FP8 only. The setup owner's own test (12-06): no gain - about 3x the tokens on one test and +33 % on another, the same quality; no loop watch for Qwen4 (looping desk)
- (new 12-09) **Qwen4-35B-A3B Flash-day rehearsal on port-0228's base (UD-Q4_K_XL, the 5080 alone, the MTP drafter from a Q8_0 sidecar)** - planned - a rehearsal of the Qwen4 day-one kit only, nothing adopted: decode 232-363 tok/s over the 9 tasks, prompt read 779-7,825 tok/s (one pass); the NLL check against Flash-Next was NOT DECIDED on the mixed corpus (+0.0356 bit/byte) and passed on its 18 template-free documents (-0.0188), so Flash day uses template-free documents; placement: see the placement screen under "Expert placement and caching" (Qwen4-35B rehearsal)

Measured and drafted with Claude Code.

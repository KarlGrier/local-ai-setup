# X11 go / no-go: one-layer-ahead expert staging (desk, 2026-11-17)

Karl 11-17: "after scoring near-miss readahead, give me a go/no-go with a build estimate and the realistic gain after
costs. Say whether faster CPU kernels would clear the bar on top of it."

Inputs (scripts and logs in work/day-1117/x11/):
- **X9's stamped trace:** every layer-step's GPU timeline; the seeded six; served-form placement; share 0.40.
- **B1's slice and capture:** router-ahead (NEXT) and true-router (CAND) records, and the cache replayed from them.
  The replay agrees with the recorded tiers on 99.99 % of routed entries.
- Everything was read by script as aggregates.

## Verdict: GO for a build proposal (your OK needed to build)

**Realistic decode gain about 5 % (range 2.9-6.6 %), about 4.4 % end-to-end (2.6-5.9 %; decode is 89 % of model time
over B1's corpus).** That clears the Phase C bar of +3 % end-to-end at the central estimate. The pessimistic corner does not.

## The predictors (B1's slice: 23,672 windows, 1.14 M layer-steps, 5.2 misses per step)

| predictor | recall / precision at 3 blobs a step | at 4 |
|---|---|---|
| **router L+1 on layer L's MoE input**, its top non-resident picks | **26 % / 45 %** | 31 % / 41 % |
| near-miss readahead: last window's true-router top-32, non-resident now | 10.5 % / 18 % | 13 % / 17 % |
| miss-follows-miss table, learned online | 9 % / 17 % | 11 % / 16 % |
| router + near-miss, half the budget each | 22 % / 39 % | 25 % / 33 % |

- Near-miss readahead adds nothing: the union is worse than the router alone at every budget.
- The router predictor is the one to build. It catches PCIe-served misses a little more often than CPU-served ones (41 %
  vs 35 % at 4 on the seeded six), which favours it, since a PCIe catch saves more.

## The realistic gain (X9's stamps, per layer-step)

**The design priced:**
- Router L+1, fused into layer L's router, names b experts of layer L+1 that are not resident.
- They are copied by DMA from the pinned arena during step L, into a few staging slots.
- Every miss it did not name is served as today: the step's own PCIe-share copies and the CPU pool, in today's
  proportions.
- The ahead copies get only the link time the previous step's own copies leave.

**Per step:**
- new span = the longest of three parts:
  - the VRAM span + 2.8 us per staged expert;
  - today's PCIe span - 59.5 us per blob no longer copied in the step;
  - today's CPU arrival - 38.8 us per job no longer on the pool.
- With nothing changed the model gives back today's span exactly (checked).
- CPU kernels alone reproduce the stamp sizing (2.3 % vs 2.7 %).

**Decode gain, % of window time** (b = 3 blobs a step; the link 10 % tighter than today's step spacing, since the
staged world's steps are shorter):

| router pass cost | DRAM contention on the CPU pool | X11 | X11 + CPU kernels 25 % faster |
|---|---|---|---|
| 0.5 % (fused into layer L's router GEMV) | none | 6.6 | 7.8 |
| 0.5 % | 5 % | 5.5 | 7.6 |
| 1.0 % (central) | 5 % | **5.0** | 7.1 |
| 1.4 % (a separate pass, B1's measured upper bound) | 10 % | 2.9 | 6.5 |

- The X11 column takes the run's b = 3 figures and subtracts the 10 %-tighter link's -0.95 points.
- The router pass cost is bounded by B1's trace measurement: -1.37 % with the router-ahead pass, the candidates and
  the trace all on, where the trace alone costs ~0 (A1).
- **DRAM contention:** wrong uploads (about 55 % of staged blobs) add about 1.6 blobs a step of host-memory reads while
  the CPU pool streams experts. 5-10 % is a guess at what that costs the pool, and the first gap must measure it.
- **Budget:** 3-4 blobs a step is the sweet spot (b = 4: +0.6-0.9 points over b = 3; b = 2: -1.3).
- **Model limits:**
  - the predictor's recall is applied as an expected value per step, from the whole slice (lower than the seeded six);
  - one slice of stamps;
  - linear per-blob and per-job costs fitted on the same trace.

## Faster CPU kernels on top: not on their own

- With X11 built, a pool 25 % faster adds **+1.2 points with no DRAM contention** and +2.1 at 5 %. The +3.6 at 10 %
  comes mostly from offsetting the contention.
- So the kernels clear +3 % on top of X11 only if X11's contention turns out large, and then mainly as a repair for it.
- Recommendation: decide the kernel work after X11's speed gap has measured the real contention.

## Full runahead: not now

- Perfect prediction at the same link budget would reach 12.8 % (b = 3) to 15 % (b = 4) before costs.
- The router predictor gets about 60 % of that, so the plan's rule (propose full runahead only past half the bound)
  asks for its increment: +4.7-6.2 points before its own costs.
- Its costs are large: computing layer L+1's true routing early means a speculative pass ahead of every layer.
- Build the cheap predictor first and measure. Revisit runahead only if the staging mechanism works and the gap shows
  the predictor is the limit.

## Build estimate (needs your OK)

| part | what | days |
|---|---|---|
| 1. prediction | router L+1's BF16 weights fused into layer L's router GEMV, plus a top-b non-resident pick, to mapped memory (r24-diag2's NEXT instrumentation already does the GEMV and the pick) | 1 |
| 2. staging | 2 x b staging buffers (about 15 MB, ~6-8 expert-cache slots), a copy-engine stream, copies issued by a helper thread when layer L's routing lands, a completion flag the GPU waits on | 1.5 |
| 3. dispatch | layer L+1's plan uses the staged experts; the PCIe share and CPU pool take the rest; a late copy falls back to today's path; PcieAuto / BALANCE accounting adjusted. **The risky part** (window graphs, per-layer flags) | 2 |
| 4. tests | unit tests (selection, buffer rotation, late-copy fallback), the P1 stamps (copies land before their deadline), and a fixed-work replay check that the staged path's arithmetic equals today's PCIe tier | 1 |
| review | one fresh review of the patch | 0.5 |

**About 6 working days of desk work, plus two gaps:**
- **Correctness:** about 60-90 min, the spread contract as for GBAL: E7DIV, long40 KL, the sampled test. Experts moved
  from the CPU to the GPU change rounding, as the PCIe share does.
- **Speed:** about 40 min; acceptance-adjusted, 4 v 4. It also measures the router-pass cost and the DRAM contention
  directly.

**Base branch, your call:**
- The served daily's r23-adaptfetch (P028x) is where it can be measured now. A later port to the v0.2.13 Qwen4 base
  costs about a day.
- Or build directly on r23-port0213 if Qwen4 is close.

## Outcome (2026-11-17 night, gap X11S): STOP AND REPORT

Stage 1 measured the costs: router pass 0.74 %, shadow copies +11.95 % per window (9.85 points scaled to the link share).
The realistic gain is -3.08 % end-to-end against the +3 % bar, so X11 stops here per Karl's rule. The copies cut the CPU
pool's rate by about 12 % (54.3 -> 47.8 GB/s). Details: results/r24/X11/X11S-RESULT-1117.md.

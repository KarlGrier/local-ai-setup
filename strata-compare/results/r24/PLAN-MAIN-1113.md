# Engine-speed round 1111: the main plan, as amended (Karl, 2026-11-13)

Sources: the ten reports and audits in KarlGrier/local-ai-setup research/engine-speed-1111/ (profile pack, local
report, Fable high/xhigh, GPT Pro, GPT Astra, Pro's audit of the plan). Nothing gets adopted without the usual gates;
Karl sees the gap schedule before any gap runs.

## Testing rules for this round
- Fixed-work tests hold the token sequence, positions, window widths and starting cache state constant. Because the
  served daily isn't repeatable by design, pin --pcie-frac, start fresh with a fixed request order, and fix or disable
  the lookup drafter's window choice. Kernel tests also hold placement fixed; cache-policy tests replay the same
  demand but let each policy decide.
- Free-running tests measure whole-system speed (acceptance and adaptation included) under the usual rules.
- Correctness: forced-path state tests (rejection at every depth, full acceptance, the bonus token,
  admission/eviction/in-flight copies) compared against the same committed sequence, plus distribution tests with real
  acceptance and random draws (reuse our Qwen sampled-test driver).

## Desk A0 (before any gap)
- Confirm presence and actual dispatch of QIL, HC_PERSIST, PCIE_MIN1, PCIE_BALANCE, SPEC_COST (and its precedence vs
  our COST_GATE + DRAFT_CUM).
- The current pool defaults (workers per physical core, spin-then-sleep policy, host thread placement) and the
  power/idle state.
- Whether MTP drafts are sampled or argmax.
- Whether today's PCIe selector (with the fetch patch) already orders by routing count.
- Extend STRATA_SPEC_DEPTH logging to depths 6-7.
- Drop or re-scope anything inactive or duplicate.

## Gaps, in order
- A1. A baseline diagnostic: window widths, acceptance through depth 7, CPU expert bytes and transfer bytes logged
  separately with their real time intervals, pool phase tails, exposed PLE wait. Validate the logging overhead.
- A2. QIL (byte equality, widths 2-4) and HC_PERSIST (vs GR_FORK, rounding-level, long-context checks), each alone
  against baseline.
- A3. PCIE_MIN1 and PCIE_BALANCE separately; the PLE row cache 1M -> 4M -> 8M (exposed wait and memory).
- A4. A small worker-count (8/12/15) and CCD screen. Governor / C-state / spin changes only if A1 shows wakeup tails,
  one at a time. Hugetlbfs last, only with evidence of page-walk cost.
- A5. SPEC_COST vs our draft policy; PCIE_START only in a cold-start test. Don't time GR_R2 on the current build
  (GR_FORK masks it); put GR_R2 and HC_PERSIST on the Qwen4 day-one list instead, since GR_FORK is compiled out at
  new shapes.
- B1. One routing-trace capture with a known initial state and measured logging overhead (fields as in Pro's audit:
  request/window IDs, context, width, accepted prefix, draft origin, expert size/format, residency and budgets,
  admission/eviction events, timings, prompt boundaries, KV access). Replay causally; label hindsight results as upper
  bounds. Charge new uploads for any policy that keeps CPU-computed misses or moves helper contents.

## Phase C build threshold
About +3% predicted end-to-end throughput after movement and scheduling costs (hit share only as supporting evidence).
- C1 (PCIe miss selection) only if the replay shows it picks different experts AND that this saves time at a fixed
  count.
- Block verification only if drafts are actually sampled. If they're argmax, close it.
- Suffix-tree drafting with the exact single-path rule (sample from the target, follow the matching child, else emit
  and stop).
- CPU kernel work (IQ3_XXS singleton, AVX-512 IQ4_NL down; upstream dropped 512-bit IQ4_NL down rows as 5-11% slower
  on Zen 4, so measure on our Zen 5) only if A1 shows the CPU phase above its bandwidth floor.

## Phase D (desk only)
- The two-group GPU/CPU overlap: a full cost model (duplicated weight reads, lost reuse, extra launches, state
  handling, fill/drain).
- Exclusive residency for the helper's fixed experts: RAM freed, for the Qwen4 fit.
- Lossless compression on real expert samples, including decompression throughput and scratch traffic, separating
  "fits Qwen4" from "faster today".

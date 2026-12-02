# v0.2.17 rebase: IDENTITY PASS, the stage-2 correctness results carry over byte for byte (2026-11-20)

**The gate:** work/r26/gate-0217id/ (review: branch / builds / CPU checks CLEAN; pins CLEAN WITH LOWS; the gate's three-state
fix CLEAN; rules frozen e573920a45d4).
- It ran 10:25-10:51. 8080 was down 24 min; the kernel check after is ok. Nothing switched.
- **P2:** r26-port0217-s2.json on engine-r26p0217s2 f078f2684360: v0.2.17 + the same 39 commits, every new v0.2.17
  default pinned off (L2_PF, Q80_ROWS1, EXP_MODE, POOL_DEP, the link-aware prompt share, SPLIT_CPU_SHARE, NO_KQ512,
  --short-read 64), the fork off, v2 on.

| check | result |
|---|---|
| exact7 at pin 2500: our switches off = stock v0.2.17 | PASS 7/7 |
| exact7: P2 repeats itself | PASS 7/7: the rebased port's new reference (results/r26/gate-0217id/e7ref.json) |
| exact7 vs 2A's v0.2.16 reference (the carry-over) | **7/7**, slots matched |
| long40 first-token logits vs 2A's p216 (the carry-over) | **0 of 40 differ** |
| long40 kl2 / kl3 | PASS / PASS |
| v2 bits, each card alone | PASS / PASS; patch_guard_test PASS |
| start lines (a served start) | PASS: the v2 line, the fork off |

**The CPU checks at the desk** (results/r26/port0217/cpu/):
- patch_guard_test: 7 checked, 0 off;
- ctest 169 / 7 / 2: cuda_spill_guard with the identical 7 violations recorded in stage 1;
- check_cuda_spills_unit now passes (fixed upstream; off the known list, per Karl);
- no_mmq_symbols passed on its re-run (the first run timed out while frozen during a gap).

**What carries over:** 2A's correctness results, byte for byte. **What does not, and is re-run on v0.2.17:**
- 2C-serve: v0.2.17 changed the tool-call parser, our strict rule was re-fitted, and #6120 is in;
- the sampled-distribution test;
- speed: the final served-config comparison;
- the q4 shapes;
- the fixtures: the rr branch is not rebased;
- 2D's new v0.2.17 defaults.

Measured and drafted with Claude Code.

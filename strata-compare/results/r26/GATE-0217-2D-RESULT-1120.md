# v0.2.17's new defaults priced one at a time against the port (2D-v17, parts 1-5): none adoptable under the strict rules (2026-11-20)

**The gate:** work/r26/gate-0217s2d/ (review CLEAN WITH LOWS; rules frozen c64e90947aa2).
- Each part: one switch against P2 (r26-port0217-s2.json on engine-r26p0217s2), measurement only.
  - Exactness: exact7 at pin 2500 against the identity gate's reference; bit-exact required (Karl 11-20).
  - Decode: 4 v 4 on the seeded six, gate 2B's adjusted metric.
  - FASTER: beyond noise at all three slopes.
- Every part's kernel check after is ok. Nothing switched.

| part | switch (v0.2.17's default value) | exact7 | speed | verdict |
|---|---|---|---|---|
| v1 13:41-14:03 | STRATA_L2_PF=1 | 7/7 | decode -4.09 / -4.23 / -4.47 % (noise 1.77 / 1.38 / 1.07 %) | NOT ADOPTABLE - SLOWER |
| v2 14:34-14:57 | STRATA_Q80_ROWS1=1 | 7/7 | decode -0.08 / -0.11 / -0.16 % (noise 0.71 / 0.54 / 0.41 %) | NOT ADOPTABLE - WITHIN NOISE |
| v3 14:58-15:24 | STRATA_EXP_MODE=8 | 7/7 | decode **-41.1 / -41.1 / -41.0 %** (161.9 -> 95.4 tok/s) | NOT ADOPTABLE - SLOWER |
| v4 15:25-15:48 | STRATA_POOL_DEP=1 | 7/7 | decode **+0.55 / +0.60 / +0.67 %** (noise 0.59 / 0.42 / 0.52 %: within / better / better); raw +0.80 % | NOT ADOPTABLE under the strict rule (the looser form holds) |
| v5 16:29-16:52 | the link-aware CPU prompt share (explicit share removed) | **3/7** (P2 7/7 in the same gap) | short TTFT -1.86 % (noise 2.00 %), cold 16K +0.68 % (noise 1.00 %) | NOT EXACT; the project's lossless-config check also FAILs it (the release's default share is classed not lossless) |

**What it shows:**
- **v1-v3 are upstream's sm_120 table picks** (L2_PF, Q80_ROWS1, EXP_MODE=8). That table never switches on here, because it needs every card at
  compute capability 12.0. Priced anyway:
  - L2_PF costs ~4 %.
  - EXP_MODE=8 costs 41 %. Mode 8 also covers the 4060 Ti helper (sm_89), likely the cause.
  - Q80_ROWS1 acts on one tensor and is within noise.
  - Stock v0.2.17 does not run these on this PC.
- **v4 POOL_DEP is the one default stock enables on this PC:** exact, +0.6 %.
  - Under 2D's strict rule (beyond noise at every slope) it narrowly misses at slope 2.3 (+0.55 v noise 0.59).
  - The looser form holds: not slower anywhere, better at 3.03.
  - **Karl decides whether to adopt it.**
- **v5, the prompt share:** not exact, as its own code says (it moves prompt rows between the CPU and the GPU), and no faster here.
  - Under the bit-exact rule it is not adoptable.
  - Once the long-text NLL rule exists, it could be judged as rounding-level, but it brings nothing measurable.
  - LOW (the gate design): v5 necessarily trips the lossless-config check. The verdict reads FAIL (lossless_X) where NOT ADOPTABLE - NOT
    EXACT would be the plain word.

**Still to come:** v6 (`--short-read` 16 v 64; Karl 11-20), built in staging with the frozen exactness pair. It runs Monday.

Measured and drafted with Claude Code.

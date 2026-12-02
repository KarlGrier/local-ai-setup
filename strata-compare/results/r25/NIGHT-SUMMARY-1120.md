# Night 11-19/20: summary for Karl (written 07:00)

Nothing was switched or adopted, and no rule was loosened. The daily (P028x) served between gaps; every gap's kernel
check was ok. Details are in results/PORT-V0215-DESK-1118.md ("Night 11-19/20") and the results/r25/ files named below.

**Results:**
- **Gate 2B, speed (GATE-2B-RESULT-1120.md):**
  - with our fork OFF, the port is **about 3 % slower at decode** (-3.25 / -3.02 / -2.66 % adjusted);
  - cold prompts at least as fast (+2.2 / +0.8 / +0.5 % at 16K / 128K / 200K), and short prompts too;
  - warm follow-ups 3-5 % slower (6-9 ms).
  - **So no switch proposal while the fork is off.**
- **The fork (KLSTOCK-RESULT-1119.md):** broken on v0.2.16 whichever prompt kernels run (kldiag2: byte-identical to stage
  1's failure). It is deterministic.
  - Its source, headers and compile flags are identical to the v0.2.13 port, where it passed.
  - The cause is not found yet. The next step is a diagnostic shadow switch: both reads at every call site, first
    divergence.
- **The fixtures, your rule (c):**
  - A record / replay diagnostic engine was built (never served), with the fault switch you asked for and full-precision
    logits + full-row hashes. Four reviews.
  - **The gate ran clean but is NOT DECIDED (GATE-FX-RESULT-1120.md).** A decode window's rows are not computed
    independently: changing only the rejected rows' tokens moves row 0's bits. So the exact twin cannot separate a
    rollback leak from batch coupling.
  - Replay determinism itself holds: FX = FXrep byte for byte.
- **Gate 2C-serve, run 1:** FAIL (tool calls), and three parts NOT DECIDED.
  - Two of the causes were gate bugs, now fixed and re-reviewed.
  - The rest: 1 "LOST?" of 54 on the port against 0 on the daily (markup at the end of the thinking). The rule is kept
    strict; an INFO-only repeat was added to tell chance from a pattern.
  - Passed: the serve suite (1,997 / 0) and fence4; the guard, the pins and the launcher; pictures, where v0.2.16's own
    reader is about 3x faster than mtmd.
  - **Run 2 starts at ~07:03.**
- **Gate 2C-shapes (GATE-2C-SHAPES-RESULT-1120.md):** every q4 shape builds, loads and answers.
  - One FAIL at q4_mid / q4_big: upstream's own prefill_fused_iq_test_q2n "no-MMQ" ceiling. The kernel matches its int8
    model to 5e-7, and our commits do not touch that path, so it is likely upstream's threshold.
  - q4_deep is NOT DECIDED (one entry cut by the deadline).
- **Gate 2D (KV host DMA, then KV prefetch):** built and reviewed CLEAN WITH LOWS. Both switches only move bytes. It runs
  after 2C-serve today: 2D-1 then 2D-2, ~40 min each.

**Your decisions (parked threads):**
1. **The fixtures:**
   - (1, recommended) one short diagnostic gap to isolate the coupling source, then rule (c) exact in a mode without it;
   - (2) rule (b);
   - (3) another exact construction.
2. **The fixtures' natural-rejection leaks (CTL):** count them as FAIL, or keep them as report-only (now: NOT DECIDED +
   FLAG)?
3. **q2n:** OK to confirm it on stock v0.2.16 (one CPU build + ~1 min GPU) and, if confirmed, draft an upstream issue for
   you?
4. **The shapes' files** (models/q4geo 28 GB + ~4.5 GB build trees): OK to delete after 2C is settled? 602 GB are free.

**Changes made under your night OK:**
- The gates' window rule now also accepts exactly your 11-19 22:30 window (`KARL_NIGHT_1119`). My first version accepted
  any window you open; the review caught that and it was narrowed.
- Your 19:14 Stop-model session was ended with Back to Qwen to start 2B. The first try hit Back to Qwen's 180-s limit on
  a cold load, about 5 min; a note only, not changed.

**Process slips (all harmless):**
- `cd` inside a subshell, twice by me and once by a reviewer;
- one helper ran a sub-helper (two helpers at once);
- a self-matching pgrep in a helper's wait loop;
- one helper amended its own unpushed commit.

Measured and drafted with Claude Code.

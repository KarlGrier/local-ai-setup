# 2D-v17 part 6, `--short-read` 16 (v0.2.17's default here) v our pinned 64: NOT DECIDED, but not exact and mixed on speed (2026-11-20 evening)

**The gate:** work/r26/gate-0217s2d/ part v6 (built in staging; review NOT CLEAN → frozen exactness set → re-review CLEAN WITH LOWS;
merged byte for byte; rules frozen 0dd71b717363).
- It ran 20:31-21:05 in Karl's evening window. The kernel check is ok. Nothing switched.
- **The arms:** PR = P2 with --short-read 16; P2 at 64.
- **The follow-ups:** a user turn of L new tokens branching from a cached 16K / 128K context. 4 v 4 starts, 2 counted rows a start and
  length.

| L new tokens | 16K: P2 -> PR TTFT | 128K: P2 -> PR TTFT | path |
|---|---|---|---|
| 16 | 119 -> 122 ms (within noise) | 136 -> 140 (within) | same on both |
| **24** | 150 -> 171 (**+13.9 %, slower**) | 168 -> 209 (**+24.4 %**) | windows (P2) v batched (PR) |
| **32** | 173 -> 182 (**+5.0 %**) | 192 -> 220 (+14.6 %) | windows v batched |
| **48** | 220 -> 191 (**-13.5 %, faster**) | 241 -> 229 (-5.0 %) | windows v batched |
| **64** | 264 -> 197 (**-25.2 %**) | 288 -> 234 (-18.8 %) | windows v batched |
| 128 | 206 -> 223 (+8.5 %: the same-path noise control tripped) | 247 -> 263 | same |
| 512 | 310 -> 320 (+3.3 %) | 372 -> 382 | same |

Needles 188/192 on both arms. exact7 7/7, which says nothing here (the CLI never reads --short-read).

**Exactness:**
- **The frozen set (P2F v PRF) is NOT DECIDED because of a gate bug.** The 8-token follow-up was never "on plan" in any start (0
  counted rows at L 8, served and frozen alike), so every frozen start had 15 of 16 rows and was left out.
- **The served set (INFO) says NOT EXACT anyway.** P2's 4 starts gave the same first-token logprobs at every length, so served P2
  repeated itself here. PR differed from them at every length, including 16, 128 and 512, where both arms read the follow-up the same
  way.
- **So --short-read 16 also changes something before the follow-up.** Most likely the cold prompt's last piece is read batched instead
  of through the windows. That makes the context itself differ by rounding.

**Reading:**
- **Not adoptable** under 2D's bit-exact rule.
- **On speed,** upstream's 16 trades a 5-24 % loss at 24-32 new tokens for a 5-25 % gain at 48-64.
- **A threshold between 32 and 48** (e.g., 40) would take the gains without the losses on this PC. It would be a new arm, also not
  bit-exact, so it would need the long-text NLL rule.
- **The gate bug (L 8 off plan)** must be fixed before any rerun.

Measured and drafted with Claude Code.

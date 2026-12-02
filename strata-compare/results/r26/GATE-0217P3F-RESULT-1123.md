# The final speed comparison, P3 v the daily, both exactly as served: P3 AT LEAST AS FAST IN EVERY PART (2026-11-23)

**The gate:** work/r26/gate-0217p3f/ (review CLEAN WITH SHOULDS → fixed → re-review CLEAN WITH LOWS; rules frozen 2ba476ac106e).
- It ran as one gap, 14:19-15:15. 8080 was down 54 min; the kernel check after is ok. Nothing switched.
- **The arms:** B = the daily (P028x on engine-r23afetch); P3 = r26-port0217-p3.json on engine-r26p0217s2 (the fork ON, POOL_DEP=1,
  v2).
  - Both are as served, with --vision and their picture readers kept (no picture sent; a reader running in all 19 + 19 starts).
  - The one deviation: the INSTR stats keys the decode metric needs, on both arms.

| part | B (the daily) -> P3 | verdict |
|---|---|---|
| decode, adjusted (slope 2.3 / 3.03 / 4.2) | 169.60 -> 169.53 / 169.33 / 169.00 tok/s (-0.04 / -0.16 / -0.35 %; noise 1.03 / 0.76 / 0.83 %) | within noise |
| decode, raw (the judged form: the window-width guard tripped, +0.91 % v 0.59 %) | 169.60 -> 168.49 tok/s (-0.65 %, noise 1.61 %) | within noise: P3 at least as fast |
| cold 16K / 128K / 200K | prompt tok/s -0.43 / +0.50 / +0.45 % (noise 1.47 / 1.00 / 1.00 %); TTFT 3.68 -> 3.70 s, 27.97 -> 27.83 s, 45.84 -> 45.64 s | within noise |
| warm follow-ups (29 new tokens) at 16K / 128K / 200K | TTFT 0.144 -> 0.144, 0.164 -> 0.165, 0.175 -> 0.174 s | within noise |
| short prompts (300-900 tokens) | TTFT 434.6 -> 432.2 ms (-0.57 %, noise 2.00 %) | within noise |
| **mid 24K / 32K / 45K at 16K chunks** (Karl's v0.2.20 insurance) | **FINITE PASS:** the engine's #879 check silent on all 6 starts; the logprob entries present and finite | PASS |
| needles | cold 9/9, warm 36/36, short 36/36, mid 3/3 on both arms | all right |
| start lines | 19 of 19 P3 starts: the fork ON, v2 on, as served | PASS |

**What it shows:**
- **Speed-neutral:** P3 serves at the daily's speed in every part, within noise.
- **What the fork gives back:** the v0.2.16 port without the fork was 3 % slower at decode (2B, 11-20). With the fork back on, that
  gap is gone.
- **The coarser decode reading:** the window-width guard tripped, so decode is judged on raw tok/s (-0.65 %, within its 1.61 % noise;
  the raw method resolves ~3.7 %). The adjusted reading is within noise at every slope too.

Measured and drafted with Claude Code.

# v0.2.16 port, stage 2 gate 2B (speed): prompts at least as fast, decode and warm follow-ups slower without the fork (2026-11-20)

**The gate:** work/r25/gate-0216s2b/. The first review was NOT CLEAN; the fixes, two re-reviews (the warm rules, then
Karl's open-night window) and a narrowing re-review came back CLEAN. Rules frozen 7f4ab88f34c0.
- It ran 11-19 23:19 to 11-20 00:10, inside Karl's 22:30 open night.
- 8080 was down 48 min; the kernel check after is ok, and the daily is back. Nothing switched.
- **The arms:** B = the daily as served (P028x, engine-r23afetch). P2 = the port's stage-2 config as served
  (r25-port0216-s2.json on engine-r25p0216s2: STRATA_PREFILL_V2=1, **STRATA_GR_FORK=0**).

Result line: `2B: P2 SLOWER AT DECODE, WARM 16K, WARM 128K, WARM 200K | COLD 16K / 128K / 200K P2 AT LEAST AS FAST | SHORT
P2 AT LEAST AS FAST | NEEDLES all right`.

| part | B (the daily) -> P2 (the port, fork off) | verdict |
|---|---|---|
| decode, adjusted, slope 2.3 / 3.03 / 4.2 | 166.89 -> 161.46 / 161.84 / 162.45 (-3.25 / -3.02 / -2.66 %; noise 0.88 / 0.70 / 0.51 %) | **P2 SLOWER at every slope** |
| decode, raw | 166.89 -> 163.46 tok/s (-2.05 %, noise 1.60 %) | both guards ok (tokens / window +2.00 %, width at equal acceptance -0.79 %) |
| cold 16K | 4,326 -> 4,423 tok/s (+2.23 %); TTFT 3.74 -> 3.66 s | at least as fast |
| cold 128K | 4,578 -> 4,614 tok/s (+0.79 %); TTFT 28.07 -> 27.85 s | at least as fast |
| cold 200K | 4,375 -> 4,397 tok/s (+0.50 %); TTFT 45.89 -> 45.66 s | at least as fast |
| warm 16K (29 new tokens) | TTFT 0.145 -> 0.151 s (+4.6 %, noise 3 %) | **P2 SLOWER** |
| warm 128K | TTFT 0.166 -> 0.171 s (+3.3 %) | **P2 SLOWER** |
| warm 200K | TTFT 0.174 -> 0.183 s (+5.4 %) | **P2 SLOWER** |
| short prompts (300-900 tokens; v2 on P2, MMQ on the daily) | TTFT 434.2 -> 431.6 ms (-0.6 %) | at least as fast |
| needles | cold 9/9 v 9/9, warm 36/36 v 36/36, short 36/36 v 36/36 | all right |
| start lines / env (16 of 16 P2 starts) | v2 on, fork off, as configured | PASS |

**What it shows:**
- **Our v2 prompt kernels won back stage 1's prompt loss.** Cold prompts are now at least as fast at every size, and
  short prompts too.
- **Without the fork, decode is about 3 % slower** on the adjusted metric. The fork was worth +2.3 / +2.7 % at adoption,
  and stage 1 with the fork on was within noise or better (+0.28 / +0.49 / +0.81 %).
- **The warm follow-ups' 6-9 ms** most likely come from the same place. 29 new tokens are a short read through the
  decode-window path, where the fork acts.
- No follow-up re-read on either arm, and no reuse FLAG.

**So the port cannot be proposed for a switch while the fork is off: it is slower at decode.**
- The fork's fix is now the main item. It must pass kernel_rule3 again, and then the final port-vs-daily comparison
  runs on exactly the config that would be served (Karl 11-19).
- The fork hunt's next step is a two-arm long40 KL gap (work/r25/kldiag2-1119/: the fork on with v2 on, and the control
  with v2 off). It is under review.

Measured and drafted with Claude Code.

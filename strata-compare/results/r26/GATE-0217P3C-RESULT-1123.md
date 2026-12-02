# 2C-serve on P3 (the port's served config): PASS in every part (2026-11-23)

**The gate:** work/r26/gate-0217p3c/ (review CLEAN WITH LOWS; rules frozen 7399c22b9c33).
- It ran 09:15-10:08. 8080 was down 34 min; the kernel check after is ok. Nothing switched.
- **The arms:** P3 = r26-port0217-p3.json (the fork ON, STRATA_POOL_DEP=1, its own picture reader at 2,000) on engine-r26p0217s2, beside
  the daily (P028x).

| part | result |
|---|---|
| serve suite + fence4 | PASS: 2,144 tests, 0 failed (26 skipped); keep_live 6, thinking_hold 18 |
| **tool calls** (Karl 11-20 LOST + 11-21 spurious: this run only, paired per request) | **PASS.** LOST: none on the port (the daily's one o-write-template-test r1 replays to NO CALL). Spurious, 150 pairs by (prompt, rep, seed): port only 7, daily only 5, both 6, neither 132. One-sided exact sign test p = P(X >= 7 \| n = 12) = 0.387: not worse. Of the discordant pairs on the unfenced-markup prompts: port 1, daily 4 |
| undeclared calls / #6120 repeat | PASS: 5 of 6 out as calls (1 no call); 6 of 6 repeats out as calls, counted as undeclared |
| mismatch guard, server pins, keep=1, continuations | PASS |
| **pictures** | PASS. P3's own reader at 2,000: 13/13 rows, 65/65 fields, 5/6 log lines on both transcriptions; served first word cold 7.82 s (repeat 1.51 s); 1,983 prompt tokens. The budget check holds: SP 1,974-2,031, SV (mtmd at 1,000) 996-1,050 |
| build / config / start checks | PASS: the fork ON and v2 in every P3 start; PINS3 + POOL_DEP=1 |

**Power:** the spurious test's design power is 51-66 % for a doubled port rate, under 80 %. Per Karl's rule, a tool-call-only gap with
more paired requests on the same build follows (work/r26/gate-0217p3t/), judged together with this run's pairs.

Measured and drafted with Claude Code.

## The tool-call power gate (work/r26/gate-0217p3t/, 10:32-11:09; review CLEAN WITH LOWS; rules frozen 385dc6e4b292): PASS
More paired requests on the same build (Karl 11-21: "If it lacks power, add requests"):
- 16 must-not prompts x 10 more reps;
- 11 must-call prompts x 4;
- 204 per arm.
The combine checked the same build, configs and sources in both runs: TP engine f078f2684360, TB 153ce47d3ef0. The server tree
(clean at 351f41343) and the client (5605c490bba0) were also checked by hand.

| | pairs | port only | daily only | both | one-sided exact sign test | power (doubled rate) |
|---|---|---|---|---|---|---|
| p3c (09:15) | 150 | 7 | 5 | 6 | p 0.387 | 51-66 % |
| p3t (10:32) | 204 | 9 | 8 | 5 | p 0.500 (INFO) | 76 % |
| **combined, the judged build** | **354** | **16** | **13** | **11** | **p 0.356: not worse** | **94 %** (per kind), 86 % (uniform) |

- On the unfenced-markup prompts, which produce spurious calls on both builds by design: port only 6, daily only 8.
- **LOST:** no confirmed lost call. p3t's one LOST? (o-write-template-test r4) replays to NO CALL on the port's parser, and the daily
  had the same case.
- **Verdict:** P3's tool calls are not worse than the daily's, at the power Karl's rule asks for.

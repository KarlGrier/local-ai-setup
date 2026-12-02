# Gate 2C (serve gates, pictures, Qwen4 shapes): the desk plan for its builder (2026-11-20 night)

This builds on stage 2's plan (results/r25/STAGE2-PLAN-1119.md, section 2C).
- **What runs:** P2 = results/r25/port0216/r25-port0216-s2.json on engine-r25p0216s2: the fork OFF, v2 on,
  "undeclared_tool_calls": "call", "tool_markup_retry": false.
- **The comparison base:** the daily (configs/P028x.json) where a step compares.
- **The machinery:** gate 2B's (work/r25/gate-0216s2b/, reviewed), with its window rule exactly: KARL_NIGHT_1119 or
  weekday 07:00-18:00, never wider.
- Nothing switches.

## The parts (each with the tool to copy, and its pass rule)

1. **The serve suite and fence4 (CPU, before the gap).**
   - The serve suite: the form in work/r25/gate-0216s1/gap-gate0216s1.sh (1,950 / 0 in stage 1; 1,997 / 0 at the desk
     with the undeclared rule). PASS = 0 failed.
   - fence4: its stage-1 run on $W15/terminal (the stage-1 gate's fence4 step; fixed 11-19 after the layout move).
     PASS = as in stage 1.
2. **The live tool-call test (GPU, a served start of P2).** The form is work/r22/gap16-toolcalls.sh, with
   "undeclared_tool_calls": "call".
   - The strict rule must show live: a well-formed undeclared call goes out as a call, and a declared call as usual.
   - Not live (the tool-markup retry is pinned off): stock v0.2.16's "call" means #4622's looser reading. A stock-vs-port
     difference there is by design (the undeclared review's LOW).
3. **The mismatch guard (GPU).** The form is work/r23/gap-port0211.sh's mismatch-guard step: the DeepSeek / Qwen model
   guard on a served start. PASS = as on the daily.
4. **The server-process pins.** STRATA_STREAM_WRITE_TIMEOUT_S and STRATA_BLOCKING_CONSOLE must reach the 8080
   launcher's process at a switch. This is a desk check of strata-ensure / run-strata.sh with P2's config, plus the
   /proc environment of P2's served start.
5. **keep=1's engine half (GPU, live).** A kept session that is not continued is dropped. Use the stage-1 continuation
   check (8 hits / 0 misses), plus a one-shot budget call whose wrap-up is not sent: the engine must drop the kept
   session (its own log line).
6. **Pictures (CPU readers).**
   - The arms: v0.2.16's own picture reader (the only reader in v0.2.16's strata-vision) against the daily's mtmd
     reader (engine-r22p021/strata-vision).
   - Measured: the answers (the same pictures and prompts) and the time per picture.
   - A switch removes the mtmd option for good; the daily's exe stays as the rollback.
   - The rule (a proposal): the answers right on both, and time per picture reported (INFO). Karl decides on any answer
     difference.
7. **The Qwen4 shape parity (the port becomes the Qwen4 base).**
   - The form is work/r23/shape-gap/gap-shape0213.sh + shape_prep.sh, retargeted to r25-port0216: upstream's geometry
     parity programs (GEO_TESTS, the q4 builds' registered ctest entries) and load + answer smokes at upstream's synthetic
     shapes q4_mid / q4_big / q4_deep, with flash_next as the reference row.
   - Its prep needs **seven builds** (CPU, under nogap-run, one at a time: none beside another build, because of the
     12 GB MemAvailable floor) before the gap.

## Order and size
- The CPU parts (1, 4, the shape builds) go first, under nogap-run.
- Then one gap: 2, 3, 5 (served starts) and 7's parity + smokes. Pictures (6) are CPU and can run outside the gap.
- The size is the builder's estimate. The shape part alone was ~40-60 min of GPU in r23.
- 2C can split in two (2C-serve, 2C-shapes) if one gap would run past the window.

## Not in 2C
- the pinned defaults (2D: KV host DMA, then KV prefetch, ...);
- the fixtures (their own gate);
- the fork's shadow diagnostic.

Measured and drafted with Claude Code.

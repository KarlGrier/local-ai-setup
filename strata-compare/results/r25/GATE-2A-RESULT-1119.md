# v0.2.16 port, stage 2 gate 2A: every correctness check passes; the fixtures wait for a record / replay build (2026-11-19)

**The gate:** work/r25/gate-0216s2a/ (review CLEAN WITH LOWS, LOWs fixed; rules frozen 125df8df3090), 13:53-14:43.
- 8080 was down 43 min; the kernel check after is ok, and the daily (153ce47d3ef0) is back. Nothing switched.
- **The engine:** engine-r25p0216s2 f2a94d8c83a9 = v0.2.16 + our 39 commits (PREFILL_V2 and the strict undeclared-call
  rule included).
- **The config:** P2 = results/r25/port0216/r25-port0216-s2.json: the stage-1 config + STRATA_PREFILL_V2=1 +
  **STRATA_GR_FORK=0** + "undeclared_tool_calls": "call", every v0.2.16 default still pinned off.

Result line: `2A NOT DECIDED (fixtures) | SAMPLED PASS | LONG40 kl2 PASS, kl3 PASS, 0 of 40 logit files differ from stock
S16E | V2 5080 PASS, 4060ti PASS | EXACT7 release PASS, repeat PASS | FIXTURES NOT RUNNABLE ON P2`.

| check | result |
|---|---|
| our v2 prompt kernels, bit for bit (prefill_fused_iq_test --v2, each card alone) | **PASS on the 5080 and the 4060 Ti:** 7 pairs + mode 3 each, H and the down rows bit for bit |
| exact7 at pin 2500: our switches off = stock v0.2.16 (with v2 on) | **PASS** 7/7, slots matched |
| exact7: P2 repeats itself | **PASS** 7/7: the port's stage-2 reference (e7ref.json) |
| long40 KL (kernel_rule2 + kernel_rule3) | **PASS / PASS** |
| long40 first-token logits vs stock v0.2.16 (S16E) | **0 of 40 differ: byte-identical** |
| the sampled-distribution test (P2 vs the daily as served, live) | **PASS:** D2 2.515 <= the noise bound 11.345 |
| the patch guards | **PASS:** 7 checked, 0 off |
| P2's served start lines | **PASS:** 5/5 wanted (the v2 line required); fork off and v2 on in the engine's and the server's environment |
| GPU unit tests (spec_verify / spec_proposal parity, patch_guard_test, gr_parity, prefill_fused_iq_test, kv_host_dma_parity) | **PASS** |
| CPU ctest (Karl's known-failures rule) | **PASS:** 150 / 7 skip / 2 fail, the two known upstream failures exactly as recorded |
| the speculative-path state fixtures | **NOT DECIDED:** they replay window records, which the port's engine does not carry |

**What it shows:**
- **On the prompt path, the port is stock v0.2.16 to the byte.** Our v2 kernels are bit-identical to upstream's on both
  cards, and with the fork off the port's logits match stock exactly.
- **The text-loss failure of stage 1 is gone** (kl3 PASS); it was the fork.
- **Served sampling matches the daily's distribution** within the noise bound.
- exact7 against stage 1's reference is 2/7, as expected, because stage 1 ran with the fork on.

**What is left of 2A:** the fixtures. A record / replay diagnostic build is being ported to a separate branch
(r25-port0216-rr: r24's c23e7884b + 8dc402a3b, never served). Then a short fixtures gate on it. They stay required
before any switch.

**Next in stage 2** (results/r25/STAGE2-PLAN-1119.md):
- 2B, speed: decode on the adjusted metric without the fork, and cold / warm prompts at 16K / 128K / 200K;
- 2C: the serve gates, pictures, the Qwen4 shapes;
- 2D: the pinned defaults one at a time, KV host DMA then KV prefetch.

Measured and drafted with Claude Code.

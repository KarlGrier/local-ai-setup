# Night 11-23/24: status for Karl (written 05:22)

**SOAK: PASS.** P3, exactly as served (+ STRATA_DEBUG=1, server-only), ran 270 min of mixed replayed real traffic, 20:41-01:12:
- the B1 sessions 6 times, pictures, 200K / 128K / 16K prompts with follow-ups, tool calls in three shapes;
- no error, crash, non-finite logit or kernel error;
- no swap; MemAvailable >= 21.1 GB; VRAM flat; no RSS growth;
- cache aging 1.002 (decode) and 1.002 (acceptance) over 262 paired requests.

Nothing holds the switch (results/r26/GATE-P3SOAK-RESULT-1124.md).
- **One wrong alert:** the soak gate's unit exited 1 after writing its PASS, so your phone got a "not run" alert. That is a gate bug in
  the exit path, to be traced by day; the result is complete and valid.

**Catch-up step 1 on P3** (01:34-05:19, results/r26/GATE-P3CU-RESULT-1124.md): no exact switch is faster.
- **Exact, within noise:** LFUSE, the PLE compact pair, Q80_ROWS1 and QFUSE. NO_KQ512 / SPLIT_CPU_SHARE / PF_FUSED_KQ are also within
  noise but inert by the code.
- **Exact but slower:** L2_PF, -3 %.
- **Not exact:** DEQUANT_SIDE (3/7) goes to the NLL + KL rule.

**OWN_CPU_QUANT=ON:** not reached tonight (no time left); it comes later with its exactness checks.

**At 05:22:**
- GPU work is stopped at a clean point.
- The daily (P028x, engine 153ce47d3ef0) serves on 8080 and answered a short request.
- Nothing else is on the GPUs; the kernel check is clean.
- **The switch to P3 stays for Tuesday morning at a quiet moment, as planned;** then the post-switch check results to you.

Measured and drafted with Claude Code.

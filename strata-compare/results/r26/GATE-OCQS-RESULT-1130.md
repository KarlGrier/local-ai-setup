# OWN_CPU_QUANT=ON on P3: speed gate result, ON AT LEAST AS FAST IN EVERY PART (2026-11-30)

**Karl 11-30, item 2:** "OWN_CPU_QUANT=ON (exactness, then speed) ... Report OWN_CPU_QUANT before starting the rest."
Exactness: results/r26/GATE-OCQ-RESULT-1130.md (OCQ EXACT, bit-exact against the current pool). This note is the speed half.

**Run:** unit gateocqs-speed, 10:42-11:37, 8080 down 54 min, kernel check after: ok. 8080 back on P3 (engine-r26p0217s2).
**Nothing switched.** Adopting the ON engine is Karl's call.

**Gate:** work/r26/gate-ocqs/ (generated from the reviewed 2D-rule speed gate, stage 1's method).
- Selftest 85/0, dry run 0 refusals, mock 92/92, `--check` same. Rules frozen 0dd47d97dfa3.
- Arms, both exactly as served plus INSTR (the decode stats lines, the one deviation):
  - **B** = the daily = P3 as served: r26-port0217-p3.json on engine-r26p0217s2 f078f2684360 (OFF, the ggml-cpu pool).
  - **P3** = the same file, only the exe swapped to engine-r26p0217s2-ocq 02bb6c6da19f (ON, the Strata quant layer).
- Same reader (P3's at 2,000), fork ON, STRATA_POOL_DEP=1, PREFILL_V2=1 on both. Every counted P3 start had its start lines and env right (19/19).

| part | B (daily) | P3 on ON | change | noise | verdict |
|---|---|---|---|---|---|
| decode, adjusted, slope 2.30 | 164.77 tok/s | 165.36 | +0.36 % | 0.75 % | within noise |
| decode, adjusted, slope 3.03 | 164.77 | 165.49 | +0.43 % | 0.43 % | better |
| decode, adjusted, slope 4.20 | 164.77 | 165.68 | +0.55 % | 0.52 % | better |
| decode, raw | 164.77 | 165.96 | +0.73 % | 1.60 % | within noise |
| cold 16K prompt tok/s | 4,418 | 4,404 | -0.31 % | 1.00 % | at least as fast |
| cold 128K | 4,623 | 4,624 | +0.03 % | 1.00 % | at least as fast |
| cold 200K | 4,406 | 4,406 | +0.01 % | 1.00 % | at least as fast |
| warm 16K / 128K / 200K TTFT | 0.145 / 0.166 / 0.174 s | 0.145 / 0.165 / 0.174 | +0.23 / -0.54 / +0.06 % | 3.00 % | at least as fast |
| short (300-900 tokens) TTFT | 431.5 ms | 431.8 | +0.07 % | 2.00 % | at least as fast |
| mid 24K / 32K / 45K | - | - | - | - | FINITE PASS, needles 3/3 both |

- Decode guards ok: tokens/window 3.457 v 3.478 (+0.61 %, limit 4.45 %); width at equal acceptance -0.37 % (limit 0.47 %).
  Fetch admissions per window B 83.1 v P3 83.6.
- Needles: cold 9/9 both, warm 36/36 both, short 36/36 both, mid 3/3 both.
- Plain words: everything is within noise. Decode reads +0.4-0.7 %, which is "better" at two slopes by the rule but is not a
  real gain to plan on. Prompt paths are unchanged: on v0.2.17, ON swaps only the CPU expert dots, and prompts run on the GPU.

**What ON brings on P3's base and what it does not.** On v0.2.17, ON brings only the old quant layer. The ZMM dots, dot_x4,
the SIMD quantize_q8_K (v0.2.19 / v0.2.20) and #7075's 4-row CPU expert kernels (v0.2.23) all sit inside ON builds and arrive
with the rebase. So the result here is: ON is exact and costs nothing on P3, which clears the way for those kernels at the
catch-up. It is not itself a speed win today.

**Next (waits for Karl):** whether to adopt the ON engine on 8080 (exact + no slower; no gain today), and the go for the
switch-acted traces (LFUSE / PLE pair / Q80_ROWS1 / QFUSE), then DEQUANT_SIDE (speed first).
Outputs: results/r26/gate-ocqs/ (result.txt, verdict.txt, decision.txt).

Note (11-30 evening): the monitor was on the 5080 all of 11-30 (Xorg: connected on GPU-0 from ~00:04), not on the iGPU. The served P3 got 4,368 expert slots (8.33 GiB) instead of its usual 4,466 (8.52 GiB). The exactness gate is unaffected (every arm pinned at 3,238 slots). The speed gate's two arms both ran at 4,368, so the ON-vs-OFF comparison holds, but its absolute numbers are from ~2 % fewer slots. A rebase comparison should re-measure B in the same session rather than reuse these absolutes.

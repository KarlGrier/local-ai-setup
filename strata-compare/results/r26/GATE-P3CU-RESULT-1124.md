# Catch-up step 1 on P3: one switch at a time (2026-11-24 night)

**The gate:** work/r26/gate-p3cu/ (review CLEAN WITH ONE SHOULD; mock 101/101). It ran as a night chain, 01:34-05:19.
- **Each part:** P3H's exact7 in the same gap as the reference (pin 2500), then the arm (one change against P3); EXACT parts got a
  served A/B.
- Every kernel check ok. Results only; nothing adopted.

| part | the change | exact7 v P3H | speed (adjusted slopes 2.3 / 3.03 / 4.2, or short / cold 16K) | verdict |
|---|---|---|---|---|
| c1 | STRATA_LFUSE=1 | 7/7 | -0.28 / -0.09 / +0.21 % (noise ~1 %) | EXACT, within noise |
| c2 | PLE_COMPACT=1 + PLE_COPY_STREAM=1 | 7/7 | short +0.15 %, cold 16K +0.27 % | EXACT, within noise |
| c3 | STRATA_DEQUANT_SIDE=1 | **3/7** (P3H repeated itself 7/7) | - | **NOT EXACT** -> the NLL + KL rule first |
| c4 | STRATA_Q80_ROWS1=1 | 7/7 | -0.35 / -0.29 / -0.20 % | EXACT, within noise |
| c5 | STRATA_QFUSE=1 | 7/7 | +0.52 / +0.42 / +0.27 % (noise ~1.1 %) | EXACT, within noise |
| c6 | NO_KQ512 unset (the VNNI rows) | 7/7 | short +0.14 %, cold 16K +0.47 % | EXACT, within noise; **inert by the code** (no K-quant expert in the pack) |
| c7 | SPLIT_CPU_SHARE unset | 7/7 | short +0.29 %, cold 16K +0.56 % | EXACT, within noise; **inert by the code** (no layer split) |
| c8 | STRATA_PF_FUSED_KQ=1 | 7/7 | short +0.13 %, cold 16K -0.80 % | EXACT, within noise; **inert by the code** (no K-quant expert) |
| c9 | STRATA_L2_PF=1 | 7/7 | **-3.14 / -3.02 / -2.84 %** | EXACT, **SLOWER** (as on P2; v0.2.20 made it opt-in) |

**Reading** (the review's SHOULD: for c1-c5 only the engine's environment shows the switch was set; no line shows it acted):
- **No exact switch is faster on P3.** None is a candidate under the strict rule.
- **DEQUANT_SIDE is not exact** and waits for the NLL + KL rule.
- **Not run:** the link-aware CPU prompt share, PREFILL_CPU_SHARE_NT and --short-read go to the NLL + KL rule (not exact by their
  code); EXP_MODE=8 was skipped (-41 % on P2).
- **Cosmetic:** the decision lines call the base "P2" (naming copied from 2D); the configs are P3's (checked by the review).

Measured and drafted with Claude Code.

# The Qwen4 shape checks on v0.2.17: PASS at every shape (2026-11-23)

**The gate:** work/r26/gate-0217sh/ (review CLEAN WITH LOWS in both steps; rules frozen e79708e6420a).
- It ran 12:54-13:57. 8080 was down 61 min; the kernel check after is ok. Nothing switched.
- **The builds:** 12 build / prep steps, one at a time, 11:22-12:10, all rc 0 (the synthetic q4 models reused, their sha = r25's record).
- **What ran:** on r26-port0217 with P3's settings, upstream's geometry parity programs and a load + answer smoke per q4 shape, with
  stock v0.2.17 beside it for the q2n rule (Karl 11-20).

| shape | builds | parity programs | load + answer |
|---|---|---|---|
| flash_next (the reference) | rc 0 | 94 pass / 2 skip / 0 fail | - |
| q4_mid | full, 4-layer, stock: rc 0 | 92 / 2 / 2 fail, both known | yes |
| q4_big | full, 4-layer, stock: rc 0 | 92 / 2 / 2 fail, both known | yes |
| q4_deep | full, 4-layer, stock: rc 0 | 93 / 2 / 1 fail, known | yes |

**The known failures:**
- **gguf_geometry_test,** at every q4 shape: its fixture is Flash-Next's own geometry, so it fails at any other compiled shape. Expected.
- **prefill_fused_iq_test_q2n** at q4_mid and q4_big: **upstream's.**
  - Stock v0.2.17 fails it IDENTICALLY in the same gap (11 output lines equal, timings masked): "Q2_0 / Q2_0: the int8-rounded model
    is further from FP32 than the ceiling of its class".
  - This confirms Karl's 11-20 q2n question on v0.2.17, as stock v0.2.16 did before.
  - q4_deep passes q2n.
- **v0.2.16's open point is closed:** q4_deep's edge program, cut by the deadline on v0.2.16 (NOT DECIDED), ran in full within its
  cap.

**What it shows:** the port on v0.2.17 can serve as the Qwen4 day-one base. Karl decides that.

Measured and drafted with Claude Code.

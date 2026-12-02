# Gate 2C-shapes (the Qwen4 shape parity): FAIL on one upstream test at the q4 shapes; every shape loads and answers (2026-11-20)

**The gate:** work/r25/gate-0216s2s/. Two reviews plus a third pass, CLEAN; rules frozen 1921bc4e14dd.
- It ran 04:30-05:32. 8080 was down 60 min; the kernel check after is ok, and the daily is back. Nothing switched.
- The prep: 7 builds at 981f2ab47 (flash_next, q4_mid / big / deep, and their 4-layer builds), READY.json 8b0fb54e513b.

Result: `2C-SHAPES FAIL (q4_mid, q4_big); also not decided: q4_deep`.

| row | builds | parity programs | loads and answers |
|---|---|---|---|
| flash_next (the reference) | rc 0 | 94 pass / 2 skip / 0 fail | (reference) |
| q4_mid | rc 0 / rc 0 | 92 pass / 2 skip / 2 fail (1 known): **prefill_fused_iq_test_q2n** | yes (guards, manifest pins, env as expected) |
| q4_big | rc 0 / rc 0 | 92 / 2 / 2 (1 known): **prefill_fused_iq_test_q2n** | yes |
| q4_deep | rc 0 / rc 0 | 92 / 2 / 2 (1 known); 1 entry cut by the deadline, none of the finished ones failed: NOT DECIDED | yes |

The known failure is gguf_geometry_test: its fixture is Flash-Next's, so at another compiled shape it is excused, as in r23.

**The one real failure, prefill_fused_iq_test_q2n (Q2_0) at q4_mid and q4_big:**
- It fails upstream's own "no-MMQ rule" in timing_part: "the int8-rounded model is further from FP32 than the ceiling of its
  class". The same check is in stock v0.2.16's test (engine/tests/cuda/prefill_fused_iq_test.cpp:485).
- **The fused kernel is right:** fused vs the int8-rounded model gives rel RMS 5.3e-07, worst 3.9e-06. What exceeds the ceiling
  is the int8-rounded model itself against FP32 (rel RMS 1.9e-02, worst 0.58) on the synthetic q4 weights.
- **Our commits do not touch that path.** Our only change in timing_part is a v2-only block, and Q2_0 is not a v2 pair.
- **So this is most likely upstream's test threshold at upstream's synthetic q4 shapes, not a port defect.**
- To confirm: run stock v0.2.16's prefill_fused_iq_test_q2n at q4_mid. That needs one stock q4_mid build (CPU, ~6 min) and
  ~1 min of GPU. If stock fails the same way, it is an upstream item: an issue draft for Karl, posted only with his OK.

**What it shows for the Qwen4 base:** the port builds at every q4 shape, every shape loads and answers, and every other
geometry parity program passes. The one open item is the upstream test above, plus q4_deep's cut entry (a re-run with more
time).

The cleanup of the shapes' files (models/q4geo 28 GB + ~4.5 GB of build trees) waits for Karl's OK; there is 602 GB free.

Measured and drafted with Claude Code.

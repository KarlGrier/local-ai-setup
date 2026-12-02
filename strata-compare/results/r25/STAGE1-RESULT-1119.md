# v0.2.16 port, stage 1: decode at least as fast, so no kill. Upstream's prompt kernels fail KL and are slower (2026-11-19)

**The gate:** work/r25/gate-0216s1/ (rules frozen 365bd7cae9ba), 08:23-10:02. 8080 was down 67 min, the kernel check
after is ok, and the daily is back. Nothing switched.
- **The port:** engine-r25p0216 9e4ace6cd6d3 = v0.2.16 + our 34 stage-1 commits, v0.2.16's default build (no MMQ),
  OWN_CPU_QUANT off, KV host DMA / MTP batch F16 / window warm / the tool-markup retry / the oomd pacer / the SSD tier all
  pinned off.
- **The release reference:** stock v0.2.16 (engine-v0216stock 4c7bc18337ae, built alike).
- **The base:** the daily (P028x).

Result line: `STAGE 1 FAIL (cpu_tests, kl3_p215) | DECODE P AT LEAST AS FAST | PREFILL_V2 PORT IT IN STAGE 2`.

## Decode (the kill question): P at least as fast

4 v 4 free-running starts on the seeded six, acceptance-adjusted, with the verdict required at every slope (Karl 11-18):

| slope | B -> P (adjusted tok/s) | change | noise | verdict |
|---|---|---|---|---|
| 2.30 | 165.29 -> 165.75 | +0.28 % | 0.80 % | within noise |
| 3.03 | 165.29 -> 166.09 | +0.49 % | 0.60 % | within noise |
| 4.20 | 165.29 -> 166.63 | +0.81 % | 0.43 % | better |

- Raw tok/s: 165.28 -> 167.46 (+1.32 %, noise 1.60 %).
- Both guards are ok: tokens / window +1.67 % (limit 4.45 %); width at equal acceptance -0.08 % (limit 0.76 %).
- So decode is NOT slower at any slope, and stage 1's kill rule does not fire.
- P2 and P3 gave byte-identical outputs (the same accepted drafts and windows per request; times within 1-3 ms a request),
  so the port's served outputs repeated across those two starts. It was checked: two separate runs, not a data error.

## The prompt path: upstream's own kernels fail, so PREFILL_V2 is PORTED in stage 2 (Karl 11-18 item 4)

| cold prompt | prompt tok/s B -> P | TTFT B -> P | verdict |
|---|---|---|---|
| 16K | 4,485 -> 4,369 (-2.59 %) | 3.61 -> 3.71 s | P slower (noise 1 %) |
| 128K | 4,598 -> 4,497 (-2.21 %) | 27.94 -> 28.58 s | P slower |
| 200K | 4,382 -> 4,289 (-2.12 %) | 45.81 -> 46.79 s | P slower |

- **KL on long40 (upstream's prompt kernels):**
  - kl2 PASS;
  - **kl3 (with NLL) FAIL:** KL mean 0.100, p90 0.188, 1 row > 1, 3 of 40 top-1 picks changed, NLL 4.3132 (+0.186) over
    the rule's limit.
- Every needle answer was right at all three sizes.
- **So upstream's prompt kernels are neither as fast nor within the KL rule.** By Karl's rule our v2 prompt kernels
  (PREFILL_V2, 4 commits) are ported in stage 2, not dropped. The ~2 % prompt gap is probably what PREFILL_V2 bought on
  the daily.

## The other stage-1 checks

| check | result |
|---|---|
| exact7 at pin 2500: off = the release (stock v0.2.16) | PASS |
| exact7: the port repeats itself | PASS (the port's new reference: e7ref.json) |
| exact7 vs the daily's stored x28h | 2/7 (INFO: the prompt path differs, as expected) |
| ADAPT_FETCH beside the helper (the read-back start PV) | HOLDS: 205,912 admissions checked, 0 differ, 0 residency mismatches; every P start admitted (P / B 0.99) |
| keep=1 continuations on a served start | 8 hits, 0 misses |
| the serve suite | PASS: 1,950 tests, 0 failed (stock v0.2.16: 1,936, 0 failed) |
| keep_live, thinking_hold | PASS |
| GPU unit tests (spec_verify / spec_proposal parity, patch_guard_test, gr_parity, prefill_fused_iq_test, kv_host_dma_parity) | PASS |
| the patch guards | PASS (6 checked, 0 off) |
| **CPU ctest** | **FAIL: 150 pass / 7 skip / 2 fail** |

The two CPU failures are upstream's or the toolchain's; our 34 commits touch none of their files:
- **cuda_spill_guard:** stack use in upstream kernels (the QSA top-k, DF2's gemm4, expdec_down, the Qwen3.6 fused prompt
  kernels) over upstream's spill baseline when built with our CUDA 13.3;
- **check_cuda_spills_unit:** after the layout move it imports `tools.` from engine/ and cannot find it.

The gate's cpu_tests rule (any FAIL) was not loosened.

**This is NOT a correctness pass.** The sampled-distribution test and the speculative-path fixtures are stage 2, before
any switch.

## For Karl
1. **Stage 2 needs your OK** (decode passed the kill point). In order:
   - PREFILL_V2 onto v0.2.16 (the heaviest port: moe_fused_iq.cu / prefill.cpp moved and changed);
   - the strict undeclared-call rule (re-fitted to v0.2.16's parser and #4686's compaction);
   - then the full gates: the KL rule on our prompt kernels, warm prompts at 16K / 128K / 200K, the sampled-distribution
     test, the speculative-path fixtures, the serve gates (the live tool-call test, the mismatch guard), the own-reader
     A/B against mtmd, and the q4 shape parity;
   - then KV host DMA and the other pinned defaults, one at a time.
2. **The two upstream CPU-test failures:** accept them as known failures (a named list, like the serve suite's), or keep
   cpu_tests strict and expect "STAGE 1 FAIL (cpu_tests)" until upstream fixes them? Loosening is your call.

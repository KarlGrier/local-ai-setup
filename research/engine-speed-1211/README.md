# Engine-speed round 2026-12-11: outside reports and desk results

What is here:
- `FABLE-XHIGH-1210.md`, `FABLE-MAX-1211.md` - two outside reports of bold lossless speed ideas (byline removed, text
  otherwise unchanged). The Max report read the port-0228 (R28) source; the served build is now port-0229 (below).
- `DESK-RESULTS-1211.md` - those ideas checked at the desk against the served source and by replays on stored data: what was
  killed and why, the survivors, the nine switches Max found, the layer-major findings, what the reports got wrong, and the
  planned GPU steps.
- The list of ideas already tried, measured, planned or backlogged stays `../engine-speed-1209/IDEAS-COVERED.md` (updated
  2026-12-11 with the nine switches). Check an idea against it before proposing it, and say what is new.

## What is served now (2026-12-11)

- **port-0229 (R29)**: upstream Strata v0.2.29 + our series, 42 commits, served since 2026-12-10. Source: the Strata fork,
  branch `r29-port0229-fix1` (the served server code; the engine was built from the commit before it, which the branch
  contains - the last commit changes only the server's reasoning-parser code). Branch `r29-port0229` is the same series
  without that last commit.
- Before it: R28 = port-0228 (v0.2.28 + 41 commits, 12-08 to 12-10), R27 = port-0224, P3 = port-0217. port-0229 is
  bit-identical to R28 in every comparison of the identity gate.
- Model: Qwen3.8-Flash-Next, IQ3_S GSQ-RCO. Hardware: RTX 5080 16 GB (main expert cache, 4,464 slots, and the verifier),
  RTX 4060 Ti 8 GB on a chipset PCIe x4 link (a static helper expert cache of 3,300 experts), Ryzen 9 9950X3D (the CPU
  expert pool: 15 workers on CPUs 1-15, the host thread on CPU 0), 96 GB DDR5-6000 (a pinned arena of 46.84 GiB of experts),
  a Samsung 9100 PRO SSD. A second PC (an i7) is not part of the serving path.
- Main switches as served: exact speculative sampling (`STRATA_SPEC_EXACT=1`) with MTP drafts, cumulative draft length
  (`STRATA_DRAFT_CUM=1`), a cost gate and a prompt-lookup drafter; PCIe-share admissions (`STRATA_ADAPT_FETCH=2`);
  `STRATA_GR_FORK=1`, `STRATA_PREFILL_V2=1`, `STRATA_PF_FUSED=1`, `STRATA_POOL_DEP=1`, `STRATA_HC_UPMIX=1`,
  `STRATA_SM120_PERF=1`, `STRATA_ADAPT_MID=0`, `STRATA_NV8211=0`; a chat cache that parks conversations in RAM (12 GiB,
  16 slots). Sampling everywhere: temperature 1.0, top-p 0.95, top-k 20, min-p 0.05; reasoning effort medium by default.
- Rule: outputs stay exact, or rounding-level and distribution-preserving where placement or sampling changes; every change
  passes exactness gates with negative controls, a long-text NLL + KL check, and an interleaved speed comparison.

Speed of the served build in its final comparison (2026-12-10; 4 interleaved starts each; P3 = port-0217 as the reference
row; "noise" = inside the run's own noise floor):

| measure | P3 (reference) | port-0229 (served) |
|---|---|---|
| time to first token, 8K | 1.837 s | 1.806 s (-1.7 %, faster) |
| prompt read, 8K | 4,420.1 tok/s | 4,497.9 tok/s (+1.8 %, faster) |
| time to first token, 64K | 13.300 s | 13.140 s (-1.2 %, faster) |
| prompt read, 64K | 4,837.4 tok/s | 4,896.5 tok/s (+1.2 %, faster) |
| decode at ~32K | 120.6 tok/s | 120.1 tok/s (-0.4 %, noise) |
| decode at ~128K | 116.9 tok/s | 118.6 tok/s (+1.5 %, noise) |
| decode, short answers | 130.3 tok/s | 132.1 tok/s (+1.4 %, noise) |
| tool-call replay, generated | 154.7 tok/s | 156.3 tok/s (+1.0 %, noise) |
| coding replay, generated | 161.1 tok/s | 163.1 tok/s (+1.2 %, noise) |

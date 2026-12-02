# Phase D (desk only): summary, 2026-11-18

Three desk studies, all against the round's +3 % end-to-end bar. Nothing ran on a GPU, nothing touched 8080, and the
CPU work was single-threaded under nogap-run.

| study | verdict | the number that decides it | report |
|---|---|---|---|
| D1 two-group overlap (Fable xhigh #1) | **NO-GO** | central +0.1 %. Today's GPU is already ~95 % busy in a window (idle ~19 µs per layer-step); a second group adds a second dense pass of 101-112 µs per layer. Splitting every window of width >= 2 is -11 %. It pays (+3.0-4.2 %) only with a PCIe copy that costs the SMs ~nothing; FE's copy costs 40 % of its time in SM work | D1-TWO-GROUP-OVERLAP-1118.md |
| D2 exclusive residency for the helper's fixed experts | **capacity only** (decode ~0 %) | the helper's 3,300 experts are fixed for a session: 6.2 GiB freeable only with a compacted arena (1.0 GiB in place, since the arena is one CUDA-registered range). The prompt path still reads them from RAM (opt-in helper-source prompt path: +0.2-2.2 % TTFT in round 19). For Qwen4 it moves the arena-mode limit from ~58 to ~64 GiB of experts. 1-1.5 weeks | D2-EXCLUSIVE-RESIDENCY-1118.md |
| D3 lossless compression of expert bytes (Astra #9) | **KILL for today's speed** | 400 real blobs, all 6 formats: zstd 1.01x, per-field 1.03x, entropy bound 1.04x (the codes are ~8 bits a byte; only the 9 % of scale bytes compress). CPU decode 2.3 GB/s a core against the pool's 54.8 GB/s. Even free GPU decoding gives +0.07 %. Qwen4 fit: at most 2.1 GB at rest, ~0 GB RAM in today's design | D3-COMPRESSION-1118.md |

Things I checked in the code myself:
- `--spec-split` (the existing split-window schedule) is opt-in, its own comment says "~7 % slower", and it turns
  ADAPT_FETCH off (`generate.cpp:11319`).
- The resident-RAM mode also turns ADAPT_FETCH off (`generate.cpp:11334`).
- D3's ratio holds: one 237 MB sample at zstd -3 gives 1.0081x.

## For Karl

1. **D1:** accept the NO-GO? It would go to the backlog, linked to the parked copy-engine variant (section V): one more
   desk pass, wide windows only, if a near-zero-SM-cost copy is ever measured.
2. **D2:** build now or park until Qwen4's real size is known? Before building:
   - the helper-source prompt path needs an exception to the per-workload prompt no-loss rule, or a better prompt path;
   - exact7 needs a new reference for the mode;
   - an optional first step is one short gap with P028x + `STRATA_PREFILL_HELPER_SOURCE=1` (env only) to price today's
     prompt cost.
3. **D3:** close it for speed. The proposal is to re-run its scripts (about 30 min of single-thread CPU) on Qwen4's real
   expert files when they exist; that matters mainly if Qwen4 ships a plain int4-style format.

Housekeeping: D3's 1.6 GB of sample copies were removed after the read-out. `work/day-1118/phaseD/D3/sample.py` rebuilds
them from `sample-index.tsv` in about 10 s.

One process note: the three studies ran as parallel helpers, against today's "no parallel helpers unless they save a
gap". They saved no gap. I won't do that again without a reason that fits the rule.

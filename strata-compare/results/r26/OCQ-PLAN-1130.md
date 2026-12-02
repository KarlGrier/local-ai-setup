# OWN_CPU_QUANT=ON on P3: exactness, then speed (plan, 2026-11-30)

**Karl 11-30, item 2:** "Backlog AC on P3, GPU work in gaps, in this order: OWN_CPU_QUANT=ON (exactness, then speed) ... Report
OWN_CPU_QUANT before starting the rest."

**His rule, 11-23:** "It must be bit-exact against the current pool (fixtures + twin replay), and our CPU-pool patches must carry
over. If it isn't exact, it goes under the NLL + KL rule."

## What the switch is

- **A build option, not an env key:** `-DSTRATA_OWN_CPU_QUANT=ON` (upstream's default since v0.2.14). Our builds use OFF.
  - OFF: the CPU expert pool's dots and activation quantizers are ggml-cpu's type traits (the pinned ggml 3cf03257f).
  - ON: the pool uses Strata's own quant layer (engine/src/quant).
- **On P3's base (v0.2.17)** ON brings only v0.2.17's quant layer. The faster v0.2.19 / v0.2.20 kernels (ZMM dots, dot_x4, SIMD
  quantize_q8_K) and #7075's DOT_X4 default come only with the rebase. So this round answers the exactness question and gives a
  first speed number; the full price of ON comes at the catch-up rebase.
- **Upstream's claim:** the quant layer gives the bits of ggml's **AVX2** dots (dot_avx512.cpp:3; quant_parity checks it). This PC
  has AVX-512, so where ggml-cpu takes an AVX-512 dot in the OFF build, the order of the float sums can differ. That is the open
  question the gate answers.

## Do our CPU-pool patches carry over? (desk, 11-30): yes, at the code level

- Of our 39 commits on v0.2.17, two touch files with `STRATA_OWN_CPU_QUANT` conditionals, and neither is in an OFF-only block:
  - generate.cpp: our change is an arm64 start-log line;
  - mtp.cpp: our hunks sit outside the --mtp-q4 dequant block at :54-80.
- **The pool switches read the same way in both builds:**
  - STRATA_IQ_MT_MIN: native_expert.cpp:544, native_gu_mt_min;
  - STRATA_POOL_DEP: pool.cpp:854.
  - STRATA_ROUTER_Q8K: verify.cpp:1035, on the GPU side.

## Builds (CPU only, nice 19, under work/r23/nogap-run.sh, one at a time)

- **The scripts:** results/r26/port/build-r26p0217ocq.sh and build-r26p0217rrocq.sh, written by work/r26/ocq/make_build_ocq.py from
  the reviewed OFF scripts. They differ by counted edits only:
  - the ON switch;
  - new build trees, engine and log folders;
  - a CMakeCache check that the option is ON.
- **The order:**
  1. `build-r26p0217ocq.sh all`: engine-r26p0217s2-ocq (the served form, for speed), then the tests and the CPU-only ctest entries.
     The ctest is the first, free screen: quant_parity and the pool tests on this CPU.
  2. `build-r26p0217rrocq.sh engine`, then `wrtest`: engine-r26p0217rr-ocq (record / replay, diag faults, never served) and its
     window tests.

## Gap 1: the exactness gate (work/r26/gate-ocq/, generated from the reviewed fixtures gate work/r26/gate-0217fx/)

**The form:** every arm is P2's test form on a record / replay engine, in the fixtures' frozen form (--expert-cache 2500
--pcie-frac 0 --adapt-swaps 0, STRATA_ADAPT_FETCH=0, STRATA_DEBUG=1).
- **P3's pool setting:** STRATA_POOL_DEP=1 on every arm.
- **The served rule:** STRATA_IQ_MT_MIN unset, except on the two mt arms.
- **The fork stays off:** a drafting switch outside the CPU pool; the replay fixes the windows; record / replay has never run with
  it.

**The arms:** OFF = engine-r26p0217rr (dc9a58817ebb); ON = engine-r26p0217rr-ocq.

| arm | engine | replays | role |
|---|---|---|---|
| RECL | OFF | (live record) | the record, 6 seeded requests (the fixtures gate's plan) |
| FIX | CPU | - | fwfx.py fixtures from RECL (FX = forced rejections) |
| OFF / OFFrep | OFF | RECL | the current pool, twice (determinism) |
| ON / ONrep | ON | RECL | the ON pool, twice (determinism) |
| FXoff / FXon | OFF / ON | FX | the twin: the changed-rejected-rows fixture through both pools |
| CTLmt | OFF + STRATA_IQ_MT_MIN=1 | RECL | **the negative control** |
| ONmt (optional) | ON + STRATA_IQ_MT_MIN=1 | RECL | INFO: ON vs OFF with every group on the multi-row kernels |

**The negative control:** STRATA_IQ_MT_MIN=1 moves a lone token's expert rows from the one-token dot onto the multi-row kernels.
That is a known rounding-level change inside exactly the component under test (native_expert.cpp:539-543: "a token's expert rows
then round differently alone than in a group"). The comparison must see it (OFF vs CTLmt differ), or the gate is blind.

**The verdict** (each pair compared row by row: g, L at %.9g, X = the full row's FNV-1a):
- **OCQ EXACT:** OFF = ON and FXoff = FXon byte-identical over the whole replay; OFF = OFFrep and ON = ONrep; the control differs.
- **OCQ NOT EXACT:** the determinism premises hold, and OFF vs ON or FXoff vs FXon differ. The first differing row is named,
  and a replay stop on an ON-side arm alone counts too. A difference that was seen needs no negative control. Then ON goes
  under the NLL + KL rule (Karl 11-23) before any speed decision.
- **NOT DECIDED:** a determinism premise fails, or the control is blind (OFF = CTLmt).
- **NOT AVAILABLE:** a required arm or the fixtures did not run clean.

**The minutes:** about 9 starts at about 2 min plus the open and end, so about 25 min with 8080 down (the fixtures gate measured
1:50 a start).

## Gap 2: speed (only after the verdict; if NOT EXACT, after NLL + KL)

- engine-r26p0217s2-ocq in P3's served form against P3 (engine-r26p0217s2), under the 2D rule. Arms 4 v 4 on the adjusted metric:
  - decode;
  - short follow-ups (8-512 tokens at a long cached context);
  - 16K / 64K TTFT.
- The served form changes only the engine binary.
- **Report to Karl** before the switch-acted traces and DEQUANT_SIDE.

Nothing is adopted without Karl's OK; 8080 stays P3.

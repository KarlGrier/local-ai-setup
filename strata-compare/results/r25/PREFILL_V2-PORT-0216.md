# STRATA_PREFILL_V2 ported to v0.2.16 (r25-port0216, stage 2, 2026-11-19)

This is code only, plus a compile check under nice 19. Nothing ran on a GPU, and nothing was served or switched.

- **Branch:** r25-port0216 (worktree strata-r25p0216). It was v0.2.16 + 34 stage-1 commits (0e7b1dcd1), and is now
  **38 commits** (head **004f98aaf**).
- **Next engine build:** `build-r25p0216.sh` checks `PORT_COMMITS` (default 34), so it needs `PORT_COMMITS=38`.

| new commit | ported from | what |
|---|---|---|
| 6e9a93245 | 8331f04f7 | the v2 kernels, the switch, the start-up line, the prefill_v2 guard, the test parts 1-3, ctest prefill_fused_v2_test |
| e34c18c79 | d470d6c9c | v2 takes the current kernels' term (bit for bit) |
| 66f116ab7 | b9518356c | v2 follows the compiled geometry (kV2Shape) |
| 004f98aaf | 622df2ff6 (PREFILL_V2 parts only) | the test's v2 cut min(20, E - 1) and ZERO -1; the guard test's F9 offset |

## What changed in each commit, against the v0.2.13 version (r23-port0213)

### 6e9a93245 (8331f04f7)

- **The v2 kernel section is byte-identical to r23's.** Only the guard around it changed (see the new guard below). Every
  device helper it uses (cp16, ldsm4, mma32, table16, half_at, pf_l2, cp_commit / cp_wait, Tables, NativeGeom) is
  unchanged in v0.2.16, and none of its names clash with upstream's.
- **The draft_cum guard is NOT added again.** The 3-way merge re-inserted it a second time after gr_fork. This is the
  "clean merge" trap: the merge result had two draft_cum guards. I removed the copy. 0e7b1dcd1 already holds it.
- **The guard test** counts 7 guards with prefill_v2. The MMVQ_IL case was already gone (22bc0aff9). I kept
  22bc0aff9's F9 offsets for the other cases. The prefill_v2 cases are as on r23 before its F9 change ("expert n_ff 768");
  004f98aaf changes that one.
- **The conflicts in moe_fused_iq.cu**, kept both sides:
  - DevInfo: v2's two fields after upstream's new per-format block.
  - v2's helpers (v2_env, v2_occ, v2_counters, launch_v2): after upstream's new launch_ww, inside upstream's new
    `STRATA_FUSED_DECODE_ONLY` block.
- **experts_native(Batch):**
  - v2's dispatch comes after upstream's new NVFP4 and K-quant launches. Those return early, and they never have IQ3_XXS
    or IQ4_NL.
  - The gate/up is `if (!v2_gu) switch` over upstream's longer switch, which adds Q8_0, Q6_K and the trellis gate/ups.
  - Upstream's down chain (Q2_0, Q5_0, Q8_0, trellis, IQ4_NL) is unchanged, behind `if (v2_d) {} else`. Only one
    upstream line changed.
  - The half that v2 does not take keeps launch_ww's tile choice, as it has without v2.
- **prefill.cpp:**
  - The stubs sit beside upstream's new ones.
  - The start-up line in mmq_plan() auto-merged. Its inputs (`on`, `p.layer`, `p.fo`, `lay.fmt`, `native_supported`)
    mean the same in v0.2.16.
  - Its comment now names the new experts_native callers (next section).
- **New for v0.2.16: the `STRATA_PREFILL_V2_BUILT` guard.**
  - Since v0.2.14, `moe_fused_iq_q36.cu` compiles moe_fused_iq.cu a second time for Qwen3.6's 2048 / 512 shape, with
    `STRATA_FUSED_GEO_N_EMBD` set.
  - The v2 kernels are now built only in the CUDA copy for the compiled geometry. In the Qwen3.6 copy,
    `native_v2_built()` is false, and nothing v2 is compiled.
  - Why it is needed:
    - 8331's literal 2560 / 640 asserts would fail in that copy.
    - More important: the Qwen3.6 engine starts at generate.cpp's family switch, before the patch guards. So
      `STRATA_PREFILL_V2=1` would have reached an untested 2048 / 512 v2, with no guard to turn it off.
- **prefill_fused_iq_test:**
  - **Part 1's v2 checks moved.** v0.2.16's reference_part returns early under its no-MMQ rule, and v0.2.16 has no MMQ
    build. So at r23's place the v2 checks would never run, and they compared against MMQ's error, which is empty here.
    They now come before that return. In a build without MMQ they use the same rule (`own_only_check`: the int8 model
    with kOwnRel) instead of MMQ's error.
  - Part 2's v2 timing is skipped with upstream's new `--host-blobs` (see the open risks).
  - Part 3 (`v2_part`) is byte-identical to r23's.
  - The ctest entry `prefill_fused_v2_test` (`--v2 --no-timing`) is now in engine/cmake/backends/cuda.cmake.
  - The merge also left the old-layout cmake/backends/cuda.cmake in the tree (a modify/delete conflict). I removed it.

### e34c18c79 (d470d6c9c)

- **Applied cleanly**, with the same hunks.
- **Checked against v0.2.16's native_kernel:**
  - The i-quant term is still `p = w * d_x; acc = fmaf(p, dotf(d), acc)`.
  - IQ3_XXS's d_w is still `d * (2s + 1) * 0.25`, and IQ4_NL's is `d`.
  - The SwiGLU, H's max, its int8 rounding and its scale are the same formulas.
- So part 3's bit-for-bit rule should still hold.

### 66f116ab7 (b9518356c)

- **One conflict:** the public functions. kV2Shape's `native_v2_built()` / `native_v2_ready()` now sit under
  `STRATA_PREFILL_V2_BUILT` instead of `!__HIPCC__`.
- The other hunks are as on r23. `GU_ROWS_N`, `D_ROWS_N` and `H_ROW_BYTES` are upstream's own names in v0.2.16.
  Upstream's native_kernel also stores the down rows at stride `kMoeEmbd` and H at stride `H_ROW_BYTES`, as v2 now does.

### 004f98aaf (622df2ff6, PREFILL_V2 parts only)

- The test's v2 block takes the fused part's cut `min(20, E - 1)` and skips the all-zero-token check with `ZERO -1`. The
  block now runs in a build without MMQ, so `--edge` reaches it.
- The guard test's prefill_v2 case is "expert n_ff 128 above the compiled" (F9), instead of 768.
- The v2 header include in patch_guard.cpp came with 6e9a93245, next to F12's sampler.hpp. In 622df2ff6 it is context
  only.

## How v2 hooks into v0.2.16's prompt path

- **v0.2.16 has only its own prompt kernels.** Every CUDA build is "own-only" (`STRATA_PF_OWN_ONLY`; STRATA_MMQ was
  removed in 3e26b4e15).
  - mmq_plan() marks each native layer that the fused kernels cover as `fo` (fused-only).
  - `STRATA_PF_FUSED` is set to 1 before main(). The daily and the stage-1 configs set it anyway.
- **For an IQ3_XXS gate/up or an IQ4_NL down, v0.2.16 calls Strata's own fused native kernels,
  `fused::experts_native(const Batch&)` → `native_kernel<T_IQ3_XXS, true>` / `native_kernel<T_IQ4_NL, false>`.** It does
  not call MMQ.
- **v2's dispatch is inside that function.** So v2 replaces exactly those two launches, wherever experts_native runs:
  1. **Long chunks** (at or above stream_all_min(), 1,024 tokens by default): the streamed fused path (prefill.cpp
     `fused_nat`). This is the only place v2 ran on v0.2.8 / v0.2.13.
  2. **New: short chunks below the floor.** These run the staged walk's group entry (`fz_staged`, up to 16 experts a
     launch). On the daily (v0.2.8, an MMQ build) these chunks ran MMQ, so v2 never ran there.
  3. **New: the layer-major walk's fused groups** (`lm_fused_layer`). This is off in every config of ours
     (`STRATA_PREFILL_LAYER_MAJOR=0`).
- **Where v2 does not run:**
  - the int8 kernels (OWN-I8) and the FP16 path, which take what the fused kernels do not;
  - the WideBatch kernels (the STRATA_PF_FUSED_NT=256 / F16 / WS opt-ins);
  - Turing; HIP; the Qwen3.6 copy.
- **The v2 item counters** go past the grouping tables in `m.GU`.
  - In the fused layout, `fused::group_bytes(T*K, n_expert)` sizes `m.GU`, and it adds 64 bytes when v2 is asked for.
  - The other layouts give `m.GU` T*K*2 n_ff floats, far more.
  - For every caller above, `(n, n_expert)` puts the counters inside that buffer and past the tables that `group()` /
    `group_bounds()` wrote.
- **What v2 buys:** with e34c18c79, v2 gives native_kernel's bits. On v0.2.16 it should change only the speed, not the
  outputs.

## Compile check and test (this session)

- **The build:** `work/day-1119/v2port/build-v2check.sh` under `work/r23/nogap-run.sh`, at nice 19, `-j 2`, with a
  memory guard (pause below 23 GB). Tree `strata-r25p0216/build-v2check`, with build-r25p0216.sh's flags (Release,
  CUDA 13.3, sm_89 / sm_120, the pinned ggml, OWN_CPU_QUANT=OFF) and tests ON.
- **Targets:** strata, prefill_fused_iq_test, patch_guard_test.
- **Compile: PASS, rc 0, all 162 steps, at 004f98aaf.**
  - A gap opened during the build: nogap-run froze it from 10:35 to 11:02, then it finished at 11:06.
  - Lowest MemAvailable was 31.4 GB, so the guard never paused it.
  - The warnings in moe_fused_iq.cu, prefill.cpp, the patch guards and the test are the same 7 as stage 1's tests build.
    None is new, and none is in v2's code.
  - Logs: `work/day-1119/v2port/build-v2check-{configure,build,memguard}.log` and `nogap-build-v2check.log`.
- **Static checks of the built engine** (`nm`, `cuobjdump -res-usage`; CPU only):
  - v2_kernel<true/false> are in `fused::`, and there are none in `fused_q36::`.
  - sm_89: 251 registers for gate/up and 225 for down. sm_120: 255 for both. Both have 0 local / stack bytes (no
    spills).
  - These are exactly the numbers of the daily's engine-r23afetch.
- **patch_guard_test: PASS (0 failures).** Run with `CUDA_VISIBLE_DEVICES=` (no GPU visible), on the stage-1 gate's GGUF
  (ISTA GSQ-RCO IQ3_S) + strata-v0115/mtp/rt. Log `work/day-1119/v2port/patch_guard_test.log`.
  - real header: 7 checked, 0 off (prefill_v2 passes: IQ3_XXS/IQ4_NL layers, 2560 / 640);
  - the 3 prefill_v2 cases each turn STRATA_PREFILL_V2 off;
  - `n_embd 512 above` and `n_embd 2600` turn it off as well;
  - STRATA_GUARD_FORCE=all: 7 off.
- **Not run:** prefill_fused_iq_test / prefill_fused_v2_test (GPU), and the engine.

## Unverified until a GPU test runs

- **That v2 is still bit for bit native_kernel's** on v0.2.16 with CUDA 13.3, on both cards:
  `prefill_fused_v2_test` (part 3: H and the down rows bitwise in modes 1, 2 and 3), and parts 1 / 2 of
  `prefill_fused_iq_test --v2`.
- **That v2 runs on both cards:** the start-up lines `prompt experts, v2 ... kernel: N registers ...` and
  `prompt experts: v2 kernels for IQ3_XXS gate/up (N of 48 layers), IQ4_NL down (M of 48 layers)`.
- **The prefill_v2 guard on the real model:** STRATA_PREFILL_V2=1 with the GPUs probed. patch_guard_test checks only the
  synthetic GPU case.
- **Speed:**
  - long cold prompts 16K / 128K / 200K against the daily and against v0.2.16 without v2 (stage 1: −2.1 % to −2.6 %);
  - **short prompts below the 1,024-token floor**, where v2 now also runs through the staged group entry and was never
    measured (see the open risks).
- **The KL rule (long40 kl2 / kl3):**
  - If v2 is bit-identical to native_kernel, v2 does not change v0.2.16's prompt outputs.
  - **So it is not expected to fix stage 1's kl3 FAIL.** That difference comes from somewhere else in v0.2.16's prompt
    path, which v2 does not touch.
  - If kl3 still fails with v2, the cause needs its own look.
- **The other runs that now include v2.** Part 3 runs for every v2 pair in every entry, `--v2` or not:
  - the stage gates' unit test `prefill_fused_iq_test --edge --no-timing` (v2 parts 1 and 3);
  - `_q8d` (IQ3_XXS / Q8_0: v2 gate/up with upstream's Q8_0 down);
  - `_sm75`, which skips here (77) unless STRATA_EMULATE_CC=75; then v2 stays off, as on Turing (v2_occ's device check).

## Open risks

- **Short chunks (new):**
  - v2 now also takes the staged group entry's 16-expert launches.
  - Its 128-row items are sized for long chunks, and Basalt's measurements were also on long chunks.
  - If short prompts get slower, v2 could be limited to the streamed path with a flag from prefill.cpp. Not done: it
    would change the semantics r23 had.
- **Host blobs:**
  - v2's weight copies are cp.async, like upstream's weight-staging kernels. Upstream (98e21c171) does not use those
    kernels on host-mapped blobs; it switches to its unstaged kernel instead.
  - v2 has no such check and no unstaged form (as on r23). The engine passes device blobs only (upstream: "No default
    configuration reaches it").
  - The test skips v2's timing with `--host-blobs`.
- **An old edge case:** with STRATA_EXPERT_NIBBLE asked, nibble_prompt_check builds mmq_plan() before the patch guards.
  STRATA_PREFILL_V2 is then read once before the prefill_v2 guard could set it to 0.
- **Not compiled here:** HIP, gfx906, Windows / MSVC, prefill_decode_golden (the `STRATA_FUSED_DECODE_ONLY` build of
  this file), and the rest of the test targets.

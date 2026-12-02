# The port rebased onto Strata v0.2.17 (r26-port0217): desk note, 2026-11-20

**Karl 11-20:** "Rebase the port onto v0.2.17 at the next clean checkpoint, with every new upstream default pinned off, and re-run
the cheap identity checks (exact7 vs stock v0.2.17, self-repeat) so the stage-2 results carry over. Tell me if anything doesn't
carry over."

**Where it stands:**
- The branch is done.
- The pinned config is written.
- The build recipes are written but NOT built: Karl 11-20 ~07:05 said no build unit until today's v0.2.16 gates (2C-serve,
  2D-1, 2D-2) are done.
- The identity gate is written: selftest, client selftest, mock. No dry run yet (a gap was open), no `.ready`.
- Nothing ran on a GPU, nothing was served, nothing switched.

## 1. The branch
**r26-port0217** (worktree strata-r26p0217) = v0.2.17 (12d491da4, tag v0.2.17: app / Terminal 0.2.17, Control / engines
0.1.63) + the 39 commits of r25-port0216, in order. The head is 351f41343.
- All 39 commits are KarlGrier noreply, with no trailers, and the tree is clean.
- r25-port0216 and every other branch are untouched.
- The worktree's own config is the same as r25's: merge.directoryRenames, renameLimit 50000.
- Its rerere is OFF. The shared repo has `rerere.enabled` + `rerere.autoupdate`, which could silently replay an old port's
  resolution: the trap.

**The method, for every commit:**
1. `cherry-pick -n`.
2. The pick's changed lines against the r25 commit's (work/r26/scratch/cmp_pick.py).
3. Every hunk placed against v0.2.16..v0.2.17's own hunks in the new tree's coordinates (near_up.py), and upstream's change read
   for each function or rule the hunk depends on.
4. The parser tests where the parser changed.

**The cumulative check:** our changed lines on v0.2.17 (v0.2.17..r26-port0217) against r25's on v0.2.16 (v0.2.16..r25-port0216).
- They are identical in 48 of 51 files.
- The 3 that differ (generate.cpp, frontend.py, test_undeclared_calls.py) differ by exactly the re-fits below.
- So no conflict resolution changed our code, and nothing of v0.2.16's code came back.

| # | r25 | r26 | port |
|---|---|---|---|
| 1-5 | 5f4dfa60a 5e94cb2af ef81a8b10 eeb2142aa 250634e45 | 87d2aafbe bf52f35aa a0e23857c 0b5ecaf33 ba16fda33 | clean. The side stash, chat cache and checkpoint keep read the same QSA / session host-copy structures (unchanged upstream). The web-search hooks sit beside upstream's new imports / Monitor helper-card code. |
| 6 | fae2d79cd ROUTER_Q8K | 16c148df2 | **conflict, both kept:** GpuPlanSink got upstream's new `hit_out_dev` (#6023 P2P decode scatter, opt-in) where we add `xk` / `xk_stride`. Read against v0.2.17's set_plan_slot (it now also sets hit_out_dev; our sink_.xk follows it) and the new route_window_on() router branch (before our doorbell). |
| 7-11 | 9f791e742 4986b197d a6f924f1c 560880698 37115a06e | 78d963719 0b9580d45 dd8c19e34 6a57acc06 812602daf | clean |
| 12 | 3a5ee537a chat-cache non-finite guard | 93999ab86 | **re-fitted** (see 3.1) |
| 13 | 78866bfda think fence | 969e1c8dd | clean. Read against v0.2.17's new reasoning rules (#5605 / #6218 quoted `</think>`, #4923 backtick parity, #5804 bare calls in the reasoning): the hold uses only `_snap` / `_restore` / `_reset_track` / `_track`, whose 5 fields are unchanged. test_reasoning_tools 28 / 0 (upstream's new cases among them), test_tool_corpus 4 / 0. |
| 14-16 | 508356365 17a9e12ff 0302b25ee | 92408b4a2 eaf000303 e0b7e401c | clean |
| 17 | 4cdd95d73 keep=1 | 41d16808f | clean. v0.2.17's 7ffd66628 reads the thinking budget from two more request fields; keep=1 reads `budget` from `reasoning_budget()` after stripping its own field, so it takes the new names too. |
| 18-22 | a79076cf0 2adf76d02 41f5536e4 0e50659ec f369450db | b9ad8abac 71a0a3f4e c303ccf43 3369a59be d74ae7340 | clean. fused_gr.cu's upstream change is sm120_default -> sm12x_default, the same answer on a 12.0 card. |
| 23 | 69a402df6 SPEC_EXACT | 8b9f0ab51 | **conflict, both kept:** upstream's new #4333 `--mtp-q4` warning, then our setup_coupled condition. Read against the #5841 draft-head buffer and Verifier::run's new layer-split tap write. |
| 24-31 | c8ff79aea 7b1d06cc9 1a63698f0 abc7948c8 dc4cbb5d3 fec862ff6 09a335c2e af25236da | f9fc065a2 7a60d1ca8 ad12e2174 b4b83b329 5600c0623 911a9d369 04e74accc 9aa7c79aa | clean |
| 32 | befba6a6d ADAPT_FETCH beside the helper | e9fa6d5f2 | **re-fitted** (see 3.2); the CLI chain's conflict was upstream's new comment |
| 33-34 | 22bc0aff9 0e7b1dcd1 | 753278f91 53feed3a3 | clean |
| 35 | 6e9a93245 PREFILL_V2 | f80ea370c | **conflict, both kept:** upstream's new STRATA_MMQ_TIER_SORT start block (#6023, opt-in) next to our v2 start line. setup_v2 stays outside the new STRATA_PF_WIDE_PARAMS guard (it only matters below nvcc 12.1). native_kernel's arithmetic is unchanged, so v2's bit-identity argument stands (the gate re-runs part 3 on both cards). |
| 36-38 | e34c18c79 66f116ab7 004f98aaf | a44a5f566 06ffa5533 e0cb99079 | clean |
| 39 | 981f2ab47 strict undeclared-call rule | 351f41343 | **re-fitted** (see 3.3) |

## 2. v0.2.17's new and changed defaults, and the pins
**Found from:**
- the settings register (terminal/data/settings-register.json, v0.2.16 against v0.2.17: 32 new names);
- every `getenv` / environment default added in engine/ and terminal/;
- nv_defaults.cpp / arch_defaults / bw_dense_defaults / tail_skip_default;
- the 278 commits' messages;
- the server's start path (child_env, engine_args).

**The P2 config:** results/r26/port0217/r26-port0217-s2.json (sha256 47886f3a099f). It is 2A's P2 with:
- exe engine-r26p0217s2, server strata-r26p0217, log logs/engine-r26p0217-s2.log;
- the 8 pins below.

It was written by `make_configs0217id.py s2 --write`; the gate checks it against that recipe, the whole dict and key by key.
STRATA_ADAPT_FETCH=2 stays as P2 has it.

| v0.2.17 default | source (v0.2.17 lines) | pin in P2 |
|---|---|---|
| STRATA_L2_PF=1 (sm_120 table) | engine/src/core/nv_defaults.cpp:68; read at engine/src/core/verify.cpp:1514 (atoi, 0 = off) | env STRATA_L2_PF=0 |
| STRATA_Q80_ROWS1=1 (sm_120 table) | nv_defaults.cpp:70; engine/src/kernels/cuda/native_mmvq.cu:1384 | env STRATA_Q80_ROWS1=0 |
| STRATA_EXP_MODE=8 (sm_120 table) | nv_defaults.cpp:72; engine/src/kernels/cuda/iq_kernels.cu:6190 (a value >= 0 is used on every card; 0 = kExpModeDefault on CUDA = v0.2.16's layout on both cards) | env STRATA_EXP_MODE=0 |
| STRATA_ADAPT_FETCH=2 on 12.x cards of 16 GiB or less, one-card runs only | nv_defaults.cpp:78 (12.0), :128 (12.1) | ours stays STRATA_ADAPT_FETCH=2 (the user's value wins) |
| STRATA_HC_UPMIX=1 (sm_120 table) | nv_defaults.cpp:64 | already ours since 11-09 (=1): unchanged |
| STRATA_POOL_DEP on (CPU pool's per-expert dependency queue) | engine/src/kernels/cpu/pool.cpp:854 (on unless "0"; =0 takes v0.2.16's two-phase path, pool.cpp:1458) | env STRATA_POOL_DEP=0 |
| the link-aware CPU prompt share (limit and expert width from the PCIe link, cc 12.0) | engine/src/prefill/prefill.cpp:489 (link_rule_env), :3769 (arm_cpu_share) | env STRATA_PREFILL_CPU_SHARE_AUTO=0 (inert beside our explicit STRATA_PREFILL_CPU_SHARE=0.4: the rule only arms an unset share) |
| a two-card LAYER SPLIT arms the CPU prompt share | engine/src/program/generate.cpp:11801, engine/include/strata/prefill/share_rules.hpp:112 | env STRATA_SPLIT_CPU_SHARE=0 (our helper card is no layer split: identical either way) |
| AVX-512 VNNI rows for Q4_K gate/up and Q5_1 / Q8_0 down experts (8+ tokens) | engine/src/kernels/cpu/native_expert.cpp:661, :781 | env STRATA_NO_KQ512=1 (the pack has no such expert: IQ3_XXS / IQ3_S / IQ2_S / IQ4_XS gate/up, IQ4_NL / Q2_0 down) |
| --short-read 16 on a CUDA 12.0 card when every layer is fused-only and the staged entry is on | engine/include/strata/prefill/staged_fo_rule.hpp:47 (kSm120ShortRead), engine/src/prefill/prefill.cpp:3520, generate.cpp:13266 | engine argument --short-read 64 (the base, generate.cpp:1124 = what v0.2.16 resolved on this class) |

**The sm_120 table** (L2_PF, Q80_ROWS1, EXP_MODE, HC_UPMIX, ADAPT_FETCH) is not applied on our PC anyway, for two reasons:
- it applies only when every visible card has the same compute capability (generate.cpp:4333), and the 5080 + 4060 Ti do not;
- STRATA_DEFAULTS=026 leaves it out (nv_defaults.cpp:59).

The pins make it explicit and also cover one-card arms. STRATA_SM120_PERF=0 was NOT used as a pin: it would also turn off
v0.2.16's own sm_120 defaults (GR_UP_WIDE, the QSA decode, DF_PDL, GU_SWIGLU, the 12.0 fused tiles), which P2 relies on.

**Defaults that need no pin here (each checked):**
- **#5800, the multi-threaded load-time conversion of the dense / small tensors:**
  - it lives in the strata-split engine only (engine/src/split/src/gguf.cpp:106), built only with STRATA_BUILD_SPLIT=ON
    (engine/CMakeLists.txt:828, OFF by default; our recipes do not set it). So it is not in `strata` at all.
  - Its off switch STRATA_CONVERT_THREADS=1 has no reader in our engine.
  - Bytes: none can change in our engine. Upstream also states the bytes do not depend on the thread count, with a test.
  - So 2D's planned item "time a cold daily start before / after #5800" does not apply to our engine (see 4).
- **STRATA_ROUTE_TAIL_SKIP:** now off when unset (tail_skip_default.hpp:12), and the server writes 0 when unset
  (speed_switches.py:174). P2 pins 0 already.
- **STRATA_WINDOW_WARM:** now also off while STRATA_ROUTE_PRIOR is on (generate.cpp:15681). P2 pins WINDOW_WARM=0
  (window_warm_on("0") is false).
- **STRATA_ROUTE_WIN:** on by default on gfx906 builds only (verify.cpp:307).
- **Platform-only defaults:** STRATA_NUMA_BALANCING (HIP Linux only), STRATA_Q36_KEEP_STAGING (the Qwen3.6 engine),
  STRATA_WDDM_SHARED_RESERVE_MIB (Windows), the GB10 / sm_121 defaults.
- **sm12x_default:** the same as sm120_default on a 12.0 card.
- **Opt-in switches, default off:** the 20+ new ones (STRATA_ROW_PF, DIAG_POOL, L2_PF_MIB / BLOCKS, KQ512_MIN,
  PREFILL_CPU_SHARE_NT, PREFILL_PIPE_FLOOR, SPLIT_LINK_MIN, SLOT_READ_WIDE / AHEAD, P2P_HANDOFF / DECODE_SCATTER,
  MMQ_TIER_SORT, EXPERTS_SEQ_READAHEAD, BLOB_VERIFY, TQP_AVX2_FAST, ADAPT_ALL_ON_GPUS, WIN_HIP_RISKY).
- **Changes that move bits but not on our path:**
  - 301a45265, the gated shared-expert combine's rounding: STRATA_LFUSE only, which P2 does not set;
  - fda204b5c: only for NaN inputs;
  - c983ecc64, the chunk cap: we use auto:16384;
  - 30156e243, the top-k stride: past 524,288 cells.
- **The server's start path:** child_env / engine_args add nothing to the engine's environment but STRATA_ROUTE_TAIL_SKIP=0
  when unset. #6203's user_args.capture returns our user_args unchanged (no "args_written" key), so the served argv is the same.
- **v0.2.17's RAM-budget move** (ram_budget_move.py) runs only from the `strata` CLI, on install folders. Our server.py
  launches never call it.

## 3. The re-fits (where upstream changed the code under a commit)
### 3.1 3a5ee537a, the chat cache's non-finite guard
v0.2.17's server now matches the engine's two #879 recovery lines IN FULL, to zero its cache figures (a73ef2419,
ConvCacheLog.CLEARED). Our commit had reworded the second line (it inserted ", N chat-cache conversation(s)"), so upstream's
reset would never have fired on it.
- **The re-fit:** that line is upstream's again to the byte, and our count is its own line: "--chat-cache too, N chat-cache
  conversation(s) dropped".
- It is in the form work/r19/nan_chat_test.py still reads.
- The first recovery line keeps its text; its count includes ours, and the regex takes any number.

### 3.2 befba6a6d, STRATA_ADAPT_FETCH beside the helper cache
v0.2.17 makes STRATA_ADAPT_FETCH=2 a default (12.x cards of 16 GiB or less) for ONE-CARD runs: "helper cards turn it off".
Our commit lifted the helper exclusion for any ADAPT_FETCH, so on another PC (two equal 12.x cards with STRATA_DISJOINT_ADAPT=1)
upstream's DEFAULT would have run beside helpers.
- **The re-fit:** both fetch_off chains (serve and CLI) first keep upstream's rule for the default: helper GPUs and
  `adapt_fetch_is_default()` give "helper GPUs", upstream's own reason and line.
- Our helper-aware rule applies to a STRATA_ADAPT_FETCH the user set, exactly as before.
- On our PC nothing changes: we set it by hand, and the sm_120 table is not applied at all.
- **My call, for Karl:** see the open questions.

### 3.3 981f2ab47, the strict undeclared-call rule
It applied clean, but two of v0.2.17's value rules changed under `strict_walk`:
- **#5756:** param_end can end a value after a nested `<parameter=X>..</parameter>` pair whose own closer the model left out.
  No closer stands there.
  - strict_walk stepped past every value by `len(PARAM_END)`: call_end's OLD line, which v0.2.17 replaced with `close_len()`.
  - Such a call was text, where the same text with a declared name is a call.
  - Now it uses `close_len()`, as v0.2.17's call_end and parse_tool_call do.
- **#5883:** `</parameter>` + `</function>` + a file's next element is now held, then ends the value at CLOSE_LOOKAHEAD_CHARS or
  goes on to a later closing tag. Streamed, the strict rule decided at the lookahead and then the whole text read differently.
  - Now `_close_unsettled` also holds that case until a `<tool_call>` or `<function=` starts the text, or the output ends.
- **Test:** test_undeclared_calls.py gets test_values_end_where_v0217_reads_a_declared_string_value (both rules against the
  declared reading, whole and streamed). It passes 49 / 0; without the two changes, 20 subtests fail.
- **Read against v0.2.17's other parser changes:**
  - #5648, #6022, #5804: these recoveries take declared names only, so they never take an undeclared block;
  - #6120: calls the client refused are not declared again from the history (see 4);
  - #6203: the same argv for our configs.

## 4. What does NOT carry over from stage 2 (as of the desk; the gate settles the byte questions)
1. **2C-serve (the serve suite, the live tool-call test, fence4, the undeclared-call probes) must be re-run on the rebased tree.**
   - v0.2.17's frontend.py changed by +281 / -37: about 20 tool-call / reasoning recoveries (#5648, #6022, #5804, #5756, #5883,
     #4754, #4923, #5605, #6218, #4035 "stop" not "length", #5249 `""` not null, #6120 ...).
   - Our strict rule was re-fitted (3.3).
   - 2C-serve's run-1 tool-call FAIL (1 LOST on the port) was measured on v0.2.16's parser.
   - **#6120 changes our rule's case directly.** After the client refuses an undeclared call ("unknown tool"), v0.2.16 declared
     that name again from the history (#4663), so the model's retry was a declared call. v0.2.17 leaves refused names out, so the
     retry stays undeclared and goes out again as a strict call.
2. **The chat-cache recovery line's text** (3.1): a log consumer that read the combined line sees a separate line now.
3. **ADAPT_FETCH beside helpers** (3.2): unchanged for our setting; differs from the r25 code only for upstream's default.
4. **The CPU known failures** (stage 1's KNOWN_CPU_FAILS) may not fit as recorded:
   - v0.2.17's c9ac62833 fixes check_cuda_spills_unit (it now runs from the repository root), so that entry should no longer fail;
   - fc00ff5e5 changes the spill allowances, and qsa_select.cu / iq_kernels.cu / verify_kernels.cu changed, so cuda_spill_guard's
     VIOLATION list may differ ("fails differently" is a FAIL under Karl's rule). To be read after the build.
5. **2B's speed numbers** are not identity results. With the pins the default paths should be v0.2.16's (each pin checked), but
   v0.2.17 also changed code on the path that is not switch-gated (e.g. the verify capture's pending-error check, the per-device
   flags, kProfPer). Karl's rule already re-runs the final port-vs-daily comparison on the served config before any switch.
6. **2D's planned "cold daily start before / after #5800"** does not apply: #5800 is in the strata-split engine only (2).
7. **Not rebased:**
   - the record / replay diagnostic branch r25-port0216-rr (the fixtures gate, parked on Karl's premise question) stays on
     v0.2.16;
   - the q4 shape-parity programs (2C-shapes) were built on the r25 tree; they re-build on r26 if the rebased port becomes the
     Qwen4 base. The upstream changes there are the Qwen3.6 engine's (q36) and the WIDE_PARAMS guard, not the shape code.
8. **Carries over unchanged:**
   - the picture reader: v0.2.17 changes no reader code; 2C's pictures used v0.2.16's own reader binary;
   - HC_UPMIX: v0.2.17's sm_120 default names our value;
   - the 2A identity results: carried by the gate, if it says so (5).
9. **New start lines are possible:** v0.2.17 adds a WARNING when --max-context is past the model's trained context (252e6ea0c;
   the start lines will show whether 262144 is past it) and rewords the tail-skip / VRAM-note lines. None of them is in the gate's
   wanted / unwanted lists.

## 5. The builds and the CPU tests (NOT RUN: waiting for the coordinator)
Written, bash -n OK, not run:
- **results/r26/port/build-r26p0217.sh** (PORT_COMMITS=39 on v0.2.17; the same CMake options; OWN_CPU_QUANT=OFF):
  - modes engine / tests / ctest;
  - engine output engine-r26p0217s2;
  - build trees strata-r26p0217/build-r26 and build-r26-tests;
  - logs and ctest in results/r26/port0217/.
- **results/r26/port/build-v0217stock.sh:** a detached worktree strata-v0217stock -> engine-v0217stock, built alike.
- **The units, one at a time, each under nogap-run** (the commands are in work/r26/gate-0217id/RUN-ORDER.txt step 0):
  - build-r26p0217 (engine);
  - build-v0217stock (all);
  - build-r26p0217t (tests).
- **Then the CPU checks** (CUDA_VISIBLE_DEVICES empty):
  - patch_guard_test on the gate's GGUF + MTP;
  - the CPU ctest, compared with stage 1's KNOWN_CPU_FAILS (4.4).

## 6. The identity gate (prepared, NOT run; no .ready)
work/r26/gate-0217id/ is built from gate 2A's reviewed machinery: the driver is generated from gap-gate0216s2a.sh by
work/r26/scratch/make_driver_0217id.py, and the starter likewise. The window rule is gate 2B's, verbatim: KARL_NIGHT_1119 or
weekday 07:00-18:00.

**Files:**

| file | what | sha256 (12) |
|---|---|---|
| gap-gate0217id.sh | the driver | 71dc549c409c |
| gate0217id_rules.py | the rules and the decision; selftest 37 / 0 | 4985a422e249 |
| make_configs0217id.py | P2 + the arms P2H / P2OFF / ST / SV | 1b54c7ecce5c |
| sv_client.py | the served start's one request; selftest 8 / 0 | aa84d466cd4e |
| gate-start.sh | the starter (the .ready names 10 files) | a7f92f6a5a3e |
| gap-mock-test.sh | the mock: 71 checks, ALL PASSED (58 on the driver's scenarios + the starter's 13) | 7a8bbb8ca6fb |
| RUN-ORDER.txt | the steps, the .ready line, the starter command | 56c57fa45fcb |

**The steps:**
1. patch_guard_test and v2's bits on each card alone (2A's rule).
2. exact7 at pin 2500:
   - e7_release: P2OFF = stock v0.2.17;
   - e7_repeat: P2 repeats itself, giving a new reference e7ref.json;
   - e7_vs_2a (INFO): P2 against 2A's v0.2.16 reference g2a11191353-p216a.
3. The patch guards (7 checked).
4. long40: kl2 / kl3 (REQUIRED), and the 40 logit files against 2A's p216 (INFO).
5. One served start (SV) for the start lines and the fork / v2 environment.

**Verdict line 2** is the carry-over answer: "CARRY-OVER AS MEASURED" (7/7 and 0 of 40), or "NOT BYTE FOR BYTE" with the
differences named.

**Expected:** ~31 min with 8080 down, worst case 70 min (deadline 50). Begin by 16:50 on a weekday.

## Open questions for Karl
1. **ADAPT_FETCH beside helpers** (3.2): keep upstream's "helper cards turn the DEFAULT off", with our rule only for an explicit
   STRATA_ADAPT_FETCH (my re-fit)? Or let our patch widen upstream's default too (the r25 code's effect)? It changes nothing on
   our PC.
2. **#6120 and our strict undeclared-call rule** (4.1): a refused undeclared name is now never re-declared, so a repeated
   strict call keeps going out as a call. Is that the wanted behaviour? 2C-serve's re-run measures it.
3. **The CPU known failures:** update KNOWN_CPU_FAILS for v0.2.17 if the spill list changes. That is a rule change, Karl's.

## Checkpoints
- 07:25 REBASE DONE (desk): r26-port0217 = v0.2.17 12d491da4 + 39 commits, head 351f41343.
  - The tree is clean, KarlGrier noreply on all 39, no trailers.
  - 3 conflicts were adjacency, kept both sides (fae2d79cd, 69a402df6, 6e9a93245); 3 commits were re-fitted by hand (3a5ee537a,
    befba6a6d, 981f2ab47).
  - The worktree has rerere off.
  - Not built (Karl ~07:05: no build unit until today's gates are done).
- 08:0x PINS + RECIPES + GATE written (desk):
  - r26-port0217-s2.json 47886f3a099f;
  - build-r26p0217.sh and build-v0217stock.sh;
  - the gate: selftest 37 / 0, client 8 / 0.
  - No dry run (a gap was open), no .ready, no build unit started.
- 08:15 GATE MOCK 71 / 71 ALL PASSED (scratch/mock2.log).
  - An earlier mock run was spoiled by my edit of the mock script while bash was still reading it (a syntax error at its end, in
    scratch/mock only); the clean re-run is the record.
  - From now on every mock / selftest batch / dry run goes through nogap-run (coordinator 08:1x: 2D-1 / 2D-2's gaps time cold
    prompts until ~10:00).
  - Builds held until the coordinator's word.

- 11-20 10:40 (review LOW, noted): work/r22/pf_yardstick.py deletes --short-read, so the identity gate's long40 runs v0.2.17's own default (16 on a 12.0 card), not the pinned 64. Harmless here: every long40 prompt is >= 128 tokens and takes the batched path either way; inside long40 the 'every new default pinned' premise does not hold for --short-read.

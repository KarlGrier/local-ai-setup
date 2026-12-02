# Upstream v0.2.18 / v0.2.19 / v0.2.20 against the port and the daily: desk check, 2026-11-23

**Scope:** reading code and diffs only (Karl 11-23, items 1-7).
- No build, gap, server, GPU program or rebase; nothing sent to 8080.
- No branch or worktree touched.
- The tags were already in the repo (no fetch needed): v0.2.18 fcf5bbe86, v0.2.19, v0.2.20 2e87c08db / a34979fc9.
- v0.2.17..v0.2.20 is 363 commits: 227 / 55 / 81. v0.2.18 changes nothing on our engine path; on our side it only touches frontend.py
  (+64) and server.py (Hy4 dialect). So the engine work is v0.2.19 + v0.2.20.

**The trees read:**
- **Port:** r26-port0217 (v0.2.17 + 39, head 351f41343), served form P3 (results/r26/port0217/r26-port0217-p3.json).
- **Daily:** r23-adaptfetch (v0.2.8 port, f381bfdf5) with configs/P028x.json. Its tree has no `engine/` prefix.

## B1 (correctness): NOT A BLOCKER - neither the port nor the daily is exposed

**What the release fixed.**
- The release note: "Fixed 24K-45K long-prompt #879 non-finite (NaN) outputs (#6431) by eliminating 65,535 CUDA/HIP/SYCL/Metal
  grid-dimension overflow and 0/0 zero-amax quantization".
- The "#6431" tag is wrong: #6431 is the L2_PF speed issue. The CUDA overflow is PR/issue #6576, shipped as **26123922c**.
- **The #6576 report** (issue text): an RTX 5090 user with the NVFP4-GPTQ pack and the W4A4 prompt path, `--prefill auto:32768`.
  - A 31,992-token prompt gave "non-finite logits (#879)" and 0 tokens.
  - `fp4_tc::quantize_act` launched `quant_act_fp4_kernel` through `blocks_for(nblk, 8)`, which clamped grid.x to 65535 CTAs
    (524,280 blocks of 64 values), and the kernel had no stride loop.
  - So at n_embd 2560, rows from 13,107 on were never quantized, and stale scratch was read ("activation block mismatch at row
    13107").
  - moe_fp8_mxf_tc.cu had the same clamp.
- **The other hardening of the same release (3d69a1d3b):** isfinite / zero-amax guards and grid-stride loops in dense_i8_tc.cu,
  dense_fp4_tc.cu, moe_fp4_tc.cu, moe_fp8_mxf_tc.cu, and in moe_fused_iq.cu (quant_act_nat_kernel, rot_quant_h_kernel, native_kernel's
  h-quant). The 0/0 guards with a real effect are in the HIP / SYCL / Metal ports, e.g. hip_q8_1_quant's new `if (amax == 0)`.

**Why we are not exposed:**

| faulty / hardened code | port (v0.2.17 + 39) | daily (v0.2.8 port) |
|---|---|---|
| moe_fp4_tc.cu / moe_fp8_mxf_tc.cu: the 65535 clamp (the bug) | **absent**: both added in v0.2.19 (a14c910fe, ce2a51b2e); `git ls-tree` of r26-port0217 has neither | absent |
| dense_i8_tc.cu, dense_fp4_tc.cu (zero-amax / non-finite hardening) | **absent**: added in v0.2.19 (e78cd033c, ce2a51b2e) | absent |
| NVFP4 s_down tail scale, `had_block == 0` guards, 2-byte mixed-blob loads (#6575/#6577/#6584/#6616/#6634: "garbled output & 0 % speculative acceptance") | the code is type-40 (NVFP4) only: `TD == 40 && L.tail_off`, EXP_MODE=8's fused Hadamard path. The pack has no NVFP4 tensor. The MTP draft (strata-v0115/mtp/rt) is Q8_0 / BF16 dense + its own experts. P3 pins STRATA_EXP_MODE=0. | the same: no type 40, EXP_MODE not set (v0.2.8 default) |
| moe_fused_iq.cu quant_act_nat_kernel (the fused IQ prompt path we DO run) | engine/src/prefill/moe_fused_iq.cu:2595 `blocks()` = `(n + per - 1) / per`, **no clamp** (grid.x reaches 2^31-1), launch :3605; zero amax already guarded (:223 `a0 > 0.0f ? ... : 0`); rot_quant_h :287, h-quant :1310 / :1674 / :2063 / :2422 all `am > 0.0f ?` | src/prefill/moe_fused_iq.cu:2029 `blocks()` unclamped, launch :2464; guards :143, :834, :1162, :1542, :1856 |
| v0.2.20's isfinite() guards in that file | change the output only when an input is already non-finite (inf / NaN): for finite inputs the codes and scales are the same bits. The `max(-127, min(127, ..))` clamp cannot bind: abs(v) <= amax. | the same |
| other 65535 limits on the prompt path | all sliced or refused, none clamped silently: qsa_prompt_attn.cu:1072 / :1420 (loops by 65535), iq_kernels.cu:5452 kHadamardMaxRows, qsa_select.cu grid.y checks (:592, :2251), native_rope / native_gdn refuse > 65535. In v0.2.17..v0.2.20, the only REMOVED line containing 65535 in shared code is a HIP gfx11 rename (g1151 -> g11_wmma). | not changed upstream since |
| our own Q8_K / Q8_0 writers (ROUTER_Q8K doorbell, quantize_act_dev.cuh) | zero block guarded: elementwise.cu:416 `s_zero = !(amax > 0.0f)`, quantize_act_dev.cuh:40 / :94 `if (amax == 0.0f)` | the same code family |
| grids that grow with the prompt | the fused prompt kernels (native, v2, w11) are persistent 1-D grids: `min(tiles x ..., sms x occ)` (:3820-3823, our v2 launch :3389). With `--prefill auto:16384` no launch sees more than 16,384 tokens, so a 24K or 45K prompt is just one or two 16K chunks plus the rest: the same launch sizes as the 128K / 200K runs. | the same shape (P028x: auto:16384, PF_FUSED=1, PREFILL_V2=1) |

**The fix and the check:**
- **Fix:** none is needed, no cherry-pick. 26123922c and 3d69a1d3b patch files we do not have. The moe_fused_iq.cu hardening is a
  no-op on finite inputs.
- **Check:** already covered by stored results. Optional insurance is cheap and could be folded into the final comparison (one cold
  24K, 32K and 45K served prompt on each build, with a finite-logits and #879-line check), but it is not a blocker.
- **Stored results that already ran the path, all on code without the bug:**
  - The identity gate's long40 on P2 (results/r26/gate-0217id/pfy/p217): 40 cuts up to 32,768 tokens, ten of them 21.5K-32.8K
    (21504, 25600, 26624, 27648, 28672 x2, 32768 x4). The KL is finite: mean 0.112, p90 0.281, top-1 37/40, PASS. A NaN row would
    have made the KL non-finite.
    - Caveat: long40 runs bare `--prefill auto`, which STRATA_DEFAULTS=026 keeps at chunks of 8192 or less, not the served 16384.
  - r25 2B's served cold 16K / 128K / 200K (16K chunks, the v0.2.16 port): the same moe_fused_iq code, no #879.
  - r25's fatal-line gates read "no fatal / stall / restart / non-finite line".
  - The NLL gate's 4,400-token documents are below every limit in question.

## 2. The multi-GPU usage race (#6560, cc6294929): does not apply to main + helper cards

- **The issue** (static reading, no observed failure): `ExpertDispatch::usage` is incremented in expert_pool_dispatch_multi
  (port: engine/src/core/expert_source.cpp:5313) while the adaptive tier's decay loops in generate.cpp run on another thread.
  - The only effect: lost counts mis-rank the tier's evictions. Speed, not tokens.
  - The fix (cc6294929) has the request thread snapshot and decay the counts itself "under --pipeline-windows 2".
- **Not reachable here.** The two cases where the decay can run beside a window in flight are `--pipeline-windows 2` and
  `--adapt-async 1`.
  - Port generate.cpp:6362-6402: the pipeline-windows auto rule is forced off on CUDA (`#else on = false`).
  - An explicit `--pipeline-windows` is refused with "not with the helper caches (--expert-cache-device1..3)" and needs a layer
    split. P3 and P028x run `--expert-cache-device1 3300` and no split.
  - Async adapt: STRATA_ADAPT_ASYNC=0 in both configs.
  - The daily's v0.2.8 tree has the same refusal (src/program/generate.cpp:4984).
- **The rest of cc6294929:** layer-split residency trim, --peer-device PHB fault, a STRATA_SELECT_TWO_PASS_CHECK buffer and SYCL.
  None of it is on our path.

## 3. sm_120 defaults

**None acts automatically on this PC, for two reasons:**
- **Mixed cards.** v0.2.20 still applies nv_default_env only when every visible card has one compute capability (v0.2.20
  generate.cpp:4421-4443).
- **STRATA_DEFAULTS=026.** The sm_120 and sm_89 tables return empty under it (nv_defaults.cpp: `if (off("STRATA_SM120_PERF") ||
  defaults026) return t;`).
- So P3 keeps v0.2.17's paths. Most of the v0.2.19 additions are switches that already exist on the port (since v0.2.16 / v0.2.17):
  v0.2.19 only switched them on in the table.

**A new trap for the catch-up (#6423, 534802c8d, v0.2.20 generate.cpp:4446-4468):** on mixed-arch multi-GPU with an sm_120 card,
v0.2.20 now sets STRATA_SM120_PERF=0 unless the user set it.
- That turns off every `sm120_default()` gate (16 call sites): v0.2.16's GR_UP_WIDE, the QSA decode, DF_PDL, GU_SWIGLU, the 12.0
  fused tiles. REBASE-0217 recorded that P2 / P3 rely on them.
- **A v0.2.20 port must pin STRATA_SM120_PERF=1.** That is the same as unset on v0.2.17: sm120_series() reads "unset or anything but
  0 = on". The table still stays out (mixed cards, 026).

| switch (v0.2.19 sm_120 table) | on the port? | what it is | exact by its own code / tests | expected value here |
|---|---|---|---|---|
| SIDE_MIXER=2 | yes | mixer input work on a side stream | exact (scheduling) | **already ours**: P3 sets 2 |
| DEQUANT_SIDE=1 | yes (gemm.hpp:71) | prompt dense-weight dequant on a side stream, a second scratch | exact by design (the same dequant and GEMM, overlapped) | small prompt gain; worth one 2D part |
| QFUSE=1 | yes (verify.hpp:614) | the HC read also writes mixed's q8_1 image | `fused_gr_check` bit for bit | likely **negative**: v0.2.20 took it OUT of the sm_86 / sm_89 tables (#6583: overrides GR_UP75, disables 1-token self_commit, about -5 % on partial-VRAM decode). We are partial-VRAM. Price it only if cheap. |
| LFUSE=1 | yes (S26) | gate and up in one launch; KV q8 append fused | "bitwise the two calls" (shared_expert.cu); 0.000 pts force_check | small decode gain; one 2D part |
| PLE_COMPACT=1 | yes (prefill.cpp:285) | the prompt's PLE rows go up raw (IQ4_NL) and are dequantized on the GPU, 7x fewer PCIe bytes | "the same floats as the host dequant" | prompt only; worth a part (PLE is a large prompt input here) |
| PLE_COPY_STREAM=1 | yes (prefill.cpp:291) | with PLE_COMPACT: the upload on its own stream | "the same bytes and kernels" | price together with PLE_COMPACT |
| PF_FUSED_KQ=1 | yes | the fused prompt kernels for K-quant experts | - | **inert**: no Q4_K / Q5_K / Q5_1 / Q8_0 experts in the pack |
| PREFILL_CPU_SHARE_NT=32 | yes (prefill.cpp:708) | experts of up to 32 tokens may join the CPU prompt share (default 8) | **not exact** (rows move between CPU and GPU; upstream KL ratio 1.054) | acts beside our explicit share 0.4 / 1792; judge under the NLL rule, prompt speed only |
| PREFILL_NVFP4=w4a4 | n/a | NVFP4 W4A4 prompt path | - | **inert** (the #6576 path) |

**L2_PF opt-in on sm_120 (v0.2.20, #6431):**
- Upstream's reason: IQ3_S 8-12 % slower on 5080 / 5090, and a 4 x 5080 IQ3_S layer split -8 %. That matches our 2D-v1 (-4.1 %).
- Our pin STRATA_L2_PF=0 becomes redundant but stays harmless.
- **Note from the issue thread:** after v0.2.20 the same 4 x 5080 IQ3_S user still measures v0.2.20 ~9 % slower than v0.2.17
  (145.0 v 159.3-160.9 tok/s), with no switch explaining it. The likely suspects for them are the v0.2.20 default changes in 7 below
  (#4870 and the profile pin), which our pins neutralize. Still, it is the main reason the catch-up needs its own speed gate.

**The 8192 cap (#5199, 53f59c064, nv_chunk.hpp:31):**
- It touches only a BARE `--prefill auto` (`prefill_auto_bare`). STRATA_DEFAULTS=026 keeps bare auto at 8192 anyway.
- "An explicit --prefill N, auto:N or STRATA_PREFILL_AUTO_MAX is never touched" (v0.2.20 generate.cpp:4536). Our `auto:16384` is
  unchanged.
- **Upstream's reason** (16 GB cards lending ~3.5 GB of hot expert slots to the prompt path, decode -12-18 % on 64 GB PCs) does apply
  to us in kind: the P2 start lines say "the prompt path borrows 3294 CUDA0 cache slots (6.26 GiB)".
- We chose 16K on measured prompt speed. What upstream measured is the decode right after a long prompt.
- **Worth one measurement** (not exact: the chunk size changes the prompt's batching): auto:8192 v auto:16384 on the port, cold 16K
  and 64K TTFT plus the decode of the first 256 tokens after it.
- v0.2.19's "skip the loan when free VRAM > need + 4 GiB" (a2ca43e53) cannot fire here: 521 MiB free.

## 4. CPU kernels: none reaches our pool as built

- Our builds use **-DSTRATA_OWN_CPU_QUANT=OFF** (results/r26/port/build-r26p0217.sh:66): the pool's dots and activation
  quantizers are **ggml-cpu's type traits** (pinned ggml 3cf03257f), pool_quant.hpp:12-30.
- **Every kernel in the question lives in the Strata quant layer** (engine/src/quant/x86/), used only with OWN_CPU_QUANT=ON:
  - v0.2.19's AVX512BW + VNNI ZMM dots, 34b82b540 dot_avx512.cpp: Q4_K, IQ4_XS, IQ3_S, IQ3_XXS; "0 ULP diff against Arith::Avx2".
  - v0.2.20's cold-expert dot / dot_x4 speed-ups, 4414c2988 dot_avx2.cpp / dot_avx512.cpp: Q4_K, Q5_K, Q6_K, Q8_0, IQ4_XS, IQ3_XXS,
    IQ3_S.
  - v0.2.20's SIMD quantize_q8_K, 5.6-6.0x (act_avx512.cpp, q8k_avx2.inc).
  - The new 4-row dot_x4 loop in native_expert.cpp is also inside `#if defined(STRATA_OWN_CPU_QUANT)` (v0.2.20 :735, :860).

| our pool format | covered by the new kernels (only with OWN_CPU_QUANT=ON) |
|---|---|
| IQ3_S gate/up (most layers) | yes: the ZMM dot (v0.2.19) and dot_x4 (v0.2.20) |
| IQ3_XXS / IQ4_XS gate/up (the pack's other layers) | yes, both |
| IQ2_S gate/up | no |
| IQ4_NL down, Q2_0 down | no new kernel |
| Q8_K input | gate/up: our STRATA_ROUTER_Q8K already has the GPU write the Q8_K rows (the doorbell), so the CPU quantizer is not on that path. Elsewhere ggml's quantize_row_q8_K runs (OFF build). |
| Q8_0 (blk.47.ffn_down_shexp) | a dense GPU tensor, not a pool expert: the cold-expert Q8_0 dot does not apply. STRATA_NO_KQ512=1 stays inert (no Q4_K / Q5_1 / Q8_0 experts). |

- **To get them we would have to switch the build to OWN_CPU_QUANT=ON:** a build switch to price on its own.
  - Upstream's own number before these kernels: 0.992x ggml on the Spark (CMakeLists.txt:183).
  - Its bits against our ggml-cpu pool are NOT established at the desk. The layer's contract is ggml's AVX2 float order (quant_parity
    checks it against ggml's AVX2 dots), while our ggml-cpu build on Zen 5 may take other ggml paths. So exact7 decides.
- **Risk to note:** upstream says the OFF build is "selectable for two releases". When it goes, this becomes a forced switch.

## 5. native_mmvq chunking (431a26db1): unrelated to our 7 cuda_spill_guard violations

- **What 431a26db1 does:** it stops instantiating `launch_multi_n` for NCOLS 9-16 (they spilled in b6_mmvq_rows / native_mmvq_multi
  when STRATA_VERIFY_MAX_T > 8). Wider column counts go in chunks of 8 or less.
- **Our CUDA build already has STRATA_VERIFY_MAX_T = 8** (STRATA_WINDOW_MAX_T auto = 8 on CUDA, CMakeLists.txt:127-136), so those
  cases were never compiled here and the change is inert for us.
- **Our 7 violations** (results/r26/port0217/ctest) are none of them native_mmvq:
  - block_topk_reg_kernel<33> (qsa_select.cu, STACK 96 over 88);
  - expdec_down_kernel<20,4> (iq_kernels.cu, 152 over 136);
  - gemm4_rows_kernel<8,1,4> and <8,1,8> (dflash2.cu, not in ALLOWED);
  - fused_q36 native_kernel<17 / 22 / 40, ..., 512> (the Qwen3.6 engine, 24-32 over 16).
- **Upstream did not touch them in v0.2.17..v0.2.20:** block_topk_reg_kernel and gemm4_rows_kernel are unchanged; expdec_down_kernel's
  template is unchanged (v0.2.20 only adds a `<42,2>` caller); moe_fused_iq_q36.cu has +2 lines; tools/cuda_spill_baseline.json is
  unchanged.
- So the 7 should carry into a v0.2.20 build as they are. The likely cause is our nvcc 13.3 against upstream's toolchain (inference,
  not checked).
- **Watch:** v0.2.19 / v0.2.20 add new CUDA kernels (dense_i8_tc, nvfp4_decode_sm120 and others) that our compiler may spill. A
  changed list is "fails differently", a FAIL under Karl's rule, so the catch-up needs his ruling on KNOWN_CPU_FAILS before the gate.

## 6. Our 39 commits against upstream v0.2.17..v0.2.20

**The method:** both diffs against v0.2.17 with -U0, hunks placed by line range, our hunks attributed by blame of the port tree
(work/r26/upstream-0220/overlap.py; output overlap.out / overlap-detail.out).

**Totals:**
- 51 files carry our changes; upstream changed 20 of them and left 31 untouched.
- Only 7 of our hunks overlap an upstream hunk and 10 sit within 3 lines; 54 more are within 30 lines.
- That is less than the v0.2.16 -> v0.2.17 rebase (3 conflicts, 3 re-fits).

| # | our commit | upstream beside it | expected |
|---|---|---|---|
| 6 | 16c148df2 ROUTER_Q8K | expert_source.hpp:417 gains `device_hits_only` (STRATA_VERIFY_DEVICE_HITS) at our field; verify.cpp:1032-1034 gains the megakernel stall / counters mapping beside our Q8_K rows | **textual conflict, keep both**; read VERIFY_DEVICE_HITS (default only in same-cc tables >16 GiB: off here) |
| 18, 29 | b9ad8abac / 911a9d369 GR_FORK | fused_gr.cu:17 bf16 include; :2866 the new `rdna_gr_read_multi` branch (HIP) at our fork's dispatch; 1,596 upstream lines in the file (the Q8 HC fast / TC paths, STRATA_HC_Q8 only; our pack's HC weights are BF16) | **conflict, keep both**; the fork guard (shape) re-read |
| 32 | e9fa6d5f2 ADAPT_FETCH beside helpers | both fetch_off chains (generate.cpp v0.2.17:14403 / :23579) gain "0-slot expert cache"; a new VERIFY_DEVICE_HITS block follows | **conflict in both chains**; the re-fit of REBASE-0217 3.2 carries over |
| 35 | f80ea370c PREFILL_V2 | prefill.cpp:206-208 new fp4_tc / h11p stubs at our stub block; prefill_fused_iq_test.cpp's Dev struct gains x16 / ha_bytes; moe_fused_iq.cu (645 upstream lines: isfinite guards, stride loops, gfx12 barrier) all clear of our hunks | **small conflicts**; v2's bit-identity argument stands: native_kernel's arithmetic is unchanged for finite inputs. prefill_fused_v2_test part 3 re-runs on both cards |
| 16, 17 | e0b7e401c chat owner / 41d16808f keep=1 | server.py:1323 Hy4 image keys at our hunk | conflict, keep both |
| 4, 28, 39 | web search / model_not_running / the strict undeclared-call rule | server.py adjacency: Hy4 / Inkling family flags, #6536 greedy-under-MTP, the hy4 effort clamp | adjacency; semantics below |
| 13, 39 | think fence / the strict rule (frontend.py) | no textual clash (3 near). **Semantic:** f1f91d97b adds **MCP alias names** (`mcp__web_fetch`, `server__tool`, `mcp__tool` = a declared tool) and #6461 `param_name(opener, declared)` | the strict rule's case set changes (an alias of a declared tool is now declared), as #6120 did on v0.2.17: re-fit read, test_undeclared_calls, 2C-serve re-run |
| others (31 commits) | clear or "near" only | - | clean picks expected |

**What upstream already covers:** none of our 39 is superseded.
- No upstream fix for #2794 (the think fence) in frontend.py.
- No exact sampled speculation for the Qwen engine: STRATA_Q36_MTP_SAMPLED is Qwen3.6-only.
- The draft-length rules are untouched.
- Upstream's SIMD quantize_q8_K and our ROUTER_Q8K attack the same cost from opposite ends (ours removes the CPU quantize from
  gate/up; theirs makes it faster, OWN_CPU_QUANT builds only).

**Behaviour changes that need no pin for our configs:**
- **#6536 / d35353903**, default API requests greedy under MTP: request_asks_sampling() counts the config's `sampling` block, so P3 /
  P028x (T 1.0 / 0.95 / 20 / 0.05) keep sampling.
- **#6489:** the sm_86 tile pick, 80+ SM cards only (the 4060 Ti has 34).
- **The verify timeout's republish grace** (#5718): timing only.

## 7. Catch-up plan to v0.2.20 (after the switch)

**Rebase, not cherry-pick.**
- No upstream fix is needed for correctness (B1, 2), so cherry-picking buys nothing.
- What the catch-up buys is a current base (the Qwen4 base, the fixes we do not run today) and the measured candidates below.
- The conflict estimate is low.
- Branch r27-port0220 = v0.2.20 + the 39 commits, REBASE-0217's method verbatim: `cherry-pick -n`, cmp_pick, near_up, rerere OFF in
  the worktree, the cumulative 51-file check.

**Pins (v0.2.18-v0.2.20 defaults that DO act on this PC; found so far):**

| v0.2.20 default | source | pin |
|---|---|---|
| STRATA_SM120_PERF=0 on mixed-arch with sm_120 (#6423) | generate.cpp:4446 | env STRATA_SM120_PERF=1 (= v0.2.17's unset) |
| #4870 mid-coverage adaptive defaults: every 4 -> 2, swaps 96 -> 192, decay 0.7 -> 0.92 when not given (coverage = main cache slots / pairs = 4467 / 24576 = 18 %, in the 15-65 % band; the helper cache is not counted: `stages` holds layer-split stages only, generate.cpp:6593 / :6639; not gated by 026) | generate.cpp:14849-14880 (serve), :12064 (CLI) | args `--adapt-every 4 --adapt-swaps 96 --adapt-decay 0.7` (v0.2.20 records each as given) |
| profile pin: the top 25 % of the main cache's profile experts held against eviction when the cache is under 25 % of all pairs (4467 x 4 < 24576: ~1,116 slots) | low_vram_rules.hpp low_vram_pin_slots; generate.cpp:14883 | env STRATA_CACHE_PIN_FRAC=0 |
| dense_i8_tc decode (on whenever unset, cc >= 7.5, now IQ3_S / IQ3_XXS / IQ4_NL / IQ4_XS too) | native_mmvq.cu:3781 | inert: it needs 9-16 rows (MIN_T 9) and our windows hold 8. Optional STRATA_DENSE_I8_TC=0 for the record. dense_i8_tc_prefill has no caller. |

**Unchanged pins and inert items:**
- The pins of v0.2.9-v0.2.17 stay as they are (STRATA_L2_PF=0 becomes redundant).
- The 8192 cap, #6536 and the HC Q8 paths are inert (3, 6).
- The pin search itself repeats REBASE-0217 section 2's sweep (the register diff: 106 new names, 9 "default" + 15 "rollback", the
  rest platform / engine-specific; every new getenv; nv_defaults / arch_defaults; the messages; the server start path) before the
  config is frozen.

**Code changes on our path that no switch turns off** (the identity gate must catch them):
- the shared expert's interleaved native_mmvq_il under STRATA_MMVQ_IL=1 (a2ca43e53, "bit-exact");
- moe_fused_iq's isfinite guards and stride loops;
- iq_kernels' `e0 >= e1` group skip;
- #6560's request-thread snapshot (the same values in our synchronous adapt);
- the native_mmvq chunking (inert at 8).

**Gates, in order:**
1. **Desk** (0.5-1 day): the rebase and the re-fits (ROUTER_Q8K, GR_FORK dispatch, ADAPT_FETCH chains, PREFILL_V2 stubs / test, the
   strict rule against the MCP aliases), the pins, the configs, the build recipes, the gate from 0217id's machinery (selftest + mock).
2. **Builds + CPU checks** (0.5 day): engine, tests and stock v0.2.20. patch_guard_test; the CPU ctest against KNOWN_CPU_FAILS (Karl
   rules first on new spill entries, 5).
3. **Identity gate** (one gap, ~30-70 min):
   - v2 bits on each card alone;
   - exact7 at pin 2500: our switches off = stock v0.2.20; self-repeat; against r26's e7ref (INFO, the carry-over);
   - long40 kl2 / kl3;
   - the served start lines (SM120_PERF=1 kept the sm_120 lines; no #4870 / pin line);
   - plus the B1 insurance: cold 24K / 32K / 45K served prompts, finite logits.
4. **2C-serve re-run** (0.5 day): the parser changed (MCP aliases, #6461, f1f91d97b's tool / MCP parsing and compaction).
5. **The long-text NLL check** (the rule for every change since 11-20), the port on v0.2.20 against the port on v0.2.17.
6. **Each new switch priced one at a time**, 2D-style: one switch against the frozen config; exact7 bit-exact for an exact one, 4 v 4
   decode beyond noise at all three slopes; the NLL rule + KL for a non-exact one. About 25 min a part:
   - exact: DEQUANT_SIDE, LFUSE, PLE_COMPACT + PLE_COPY_STREAM, QFUSE (expected negative);
   - not exact: #4870's 2 / 192 / 0.92 (upstream claims +8 % hit rate, +10 % decode), STRATA_CACHE_PIN_FRAC 0.25,
     PREFILL_CPU_SHARE_NT=32, auto:8192 v 16384 (3);
   - a build switch: STRATA_OWN_CPU_QUANT=ON (the ZMM / x4 dots, SIMD quantize_q8_K): exact7 first, then speed.
   - About 9 parts: ~1.5 days of gaps with the builds.
7. **The final comparison** on the served config against the daily (Karl's rule), 0.5-1 day.

**Estimate:** about **4.5-6 working days** (weekday 07-18 windows), plus Karl's decisions between the steps.
- **Faster option, no rebase:** #4870's three values, DEQUANT_SIDE, LFUSE, PLE_COMPACT / COPY_STREAM, QFUSE, CPU_SHARE_NT and the
  chunk A/B all exist on the current port and could be priced there first (~1.5 days). Only STRATA_CACHE_PIN_FRAC and the v0.2.19 /
  v0.2.20 CPU dots need v0.2.20 code.
- Results on the v0.2.17 port would still need the identity gate's carry-over after the rebase.

## Open questions for Karl
1. **KNOWN_CPU_FAILS for the catch-up:** what to do if our nvcc spills v0.2.19 / v0.2.20's new kernels (5).
2. **The order:** rebase first, or price the switches that already exist on the current port first (7)?
3. **OWN_CPU_QUANT=ON:** price it in this round? It is the only way to the new CPU dots, and upstream will retire OFF.

## What I ran (all read-only)
- **git, through `git -C .../strata`** (no fetch: the tags were present):
  - `tag -l`, `worktree list`, `log` (v0.2.17..v0.2.20 by release, messages; `-S`, `--diff-filter=A` per file), `show` (commits:
    26123922c, 3d69a1d3b, 534802c8d, 53f59c064, 44710df59, cc6294929, 34b82b54, 431a26db1, a2ca43e53, 4414c2988, d35353903;
    files at v0.2.8 / r23-adaptfetch / v0.2.17 / r26-port0217 / v0.2.19 / v0.2.20);
  - `diff` (v0.2.19..v0.2.20 and v0.2.17..v0.2.20 core, frontend.py, the registers, cuda_spill_baseline.json);
  - `grep` on the trees, `ls-tree`, `blame --porcelain` (inside overlap.py), `rev-list`.
- **python3 -I:** reading the two settings registers, P3 / P028x and long40's index; overlap.py (hunk overlap, nice 19).
- **Files read:** REBASE-0217.md, GATE-0217-2D-RESULT-1120.md, IDENTITY-0217-RESULT-1120.md, P3 / P028x, gate-0217s2d-v4 / gate-0217id
  englogs and long40 output, port0217 ctest output, work/r22/pf_yardstick.py, the MTP draft's dense.txt, build-r26p0217.sh.
- **WebFetch (public GitHub pages, read-only):** the v0.2.20 release notes and issues #6431, #6576 and #6560.
- **Scratch:** work/r26/upstream-0220/ (logs, messages, diffs, file copies, overlap.py and its output).
- Nothing built, started, sent or changed; no branch or worktree touched.

Drafted with Claude Code (desk only).

## Karl 11-23 ~14:55: the catch-up decisions
1. **Order:** after the switch, price the existing knobs first, on the new daily (P3): DEQUANT_SIDE, LFUSE, PLE_COMPACT + COPY_STREAM,
   QFUSE, PREFILL_CPU_SHARE_NT (under the NLL + KL rule). Then rebase onto v0.2.20. Re-check any adopted knob whose kernel the rebase
   changes.
2. **OWN_CPU_QUANT=ON:** price it this round.
   - It must be bit-exact against the current pool (fixtures + the twin replay), and our CPU-pool patches must carry over.
   - If it is not exact, it goes under the NLL + KL rule.
3. **Spill-guard entries:** allowed for UPSTREAM kernels only.
   - Each entry names the kernel, its spill bytes, and whether the served decode / prompt path runs it.
   - A served-path entry needs a speed check showing no loss; otherwise fix the kernel or leave it off.
   - No new entries for our own kernels.

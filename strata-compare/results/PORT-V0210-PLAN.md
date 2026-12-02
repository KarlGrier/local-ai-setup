# Gap 17: the port to Strata v0.2.10 (Karl 11-02; replaces the v0.2.9 port, so we port once)

**Status:** plan only. v0.2.10 (ffa80d73, 2026-11-02; 708 commits after v0.2.9, mostly the new all-cards split engine,
which our mismatched cards do not use) was flagged by the tag watch 11-02 17:46 (68 files on our Qwen path since v0.2.9).
Release rule (Karl 10-31): nothing pauses; reviewed read-only in parallel (results/r22/port-0210-review.md); only
installing or switching waits for Karl. The served build stays P028x (v0.2.8 port); **nothing switches until item 7 is
done** (Karl 11-02), gap 17 runs as a test with its gates and pricing.

**When:** after 7e, after the Basalt follow-up gap and the upgrade-pricing sweep; the port code is written read-only
first, the build only with no LDR run live.

## What is gated (Karl 11-02) - everything else new stays pinned OFF unless gated

0. v0.2.9's two GDN prompt paths: GDN_TC and GDN_CONVL2 - gated and priced on the 16K / 64K cold prompts (Karl 10-31).
1. **Prompt-lookup windows up to 12** (`--lookup-max-t`, on by default for one-GPU CUDA serve; upstream: +11-14 % decode on
   file rewrites and agent edit turns, A6000 / IQ3_S, prose and code within 1 %):
   - whether it applies with our helper GPU at all;
   - how it interacts with our drafting patches: exact sampling (STRATA_SPEC_EXACT), STRATA_DRAFT_CUM, the cost gate, and
     the existing prompt-lookup / suffix drafts - the exactness and distribution checks must pass as for our own drafts;
   - priced on the 9-workload screen plus an **edit-turn workload** (a file rewrite / agent edit turn; to be added to the
     frozen workloads before the gap).
2. **STRATA_GR_V3_PF=133** (new default on sm_120: a register-blocked down kernel, said to be bitwise; upstream +1.2-1.4 %
   at spec 6-8): checked against GR_FORK and our GR_V3 setup with exact7 (+ byte-identical logits).
3. **STRATA_PF_GROUP_SCRATCH / STRATA_PF_HC_REGION** (same bits; frees 0.3-0.5 GiB of borrowed slots for bigger prompt
   chunks): bit-identical check + one quick screen.
4. Optional, only if VRAM allows: re-screen **DFlash2 with the new Q4_0 selector** (174 MiB less VRAM) against our MTP
   setup - only if that saving could change the earlier result.

The usual gates for every switch: exact7 at matched slots, byte-identical logits or the KL rule (kernel_rule2 + 3, the NLL
check), the T1 check-(2) reference, the speculative-path checks, then the speed screen (and Basalt's cold fixtures).

## Notes for later (Karl 11-02, no action now)
- DeepSeek: if our daily config has pictures on, v0.2.10 keeps the vision tower in RAM between pictures (~320 MiB more
  VRAM for experts) - check in the next DeepSeek round.
- The ISTA DeepSeek-V4.1 Coder set (pruned, IQ2_XXS, shares our Engram) is now supported.
- The all-cards split engine: worth a look only if Karl ever runs two big Blackwell cards.

## The read-only review (11-02; results/r22/port-0210-review.md, its section 0 = the pin list)

- **STRATA_DEFAULTS=026 does not cover most new 0.2.9 / 0.2.10 defaults:** the port needs ~14 more env pins
  (e.g. GDN_TC=0, GDN_CONVL2=0, LOOKUP_MAX_T=0, GR_R2=0, QSA_FUSE_NR=0, IL_PAD=0, DF_PDL=0, PCIE_START=old,
  ARENA_RAM_FALLBACK=0, MTP_KEEP=1, PENALTY_PROMPT=1, SPILL_OFF=1 - the review's section 0 has the full list) and 2
  config keys: `"drafting": "mtp"` (the app's Auto now means DFlash2 where the engine has it) and `"user_args":
  ["--kv-resident", "32768"]` (the new fit_start could lower it, priced from the first card NVML lists).
- **GDN_TC / GDN_CONVL2:** off in the engine, turned on by v0.2.10's serve/server.py (setdefault - the config env wins);
  KL-class (upstream KL mean 0.0019, max 0.0125), not bitwise -> the full KL rule, as planned.
- **Gate 1, lookup windows up to 12: it WOULD be on for P028x** (checked in v0.2.10: lookup_default.hpp needs serve, the
  8-row build, suffix drafts on, spec >= 2 and no multi-GPU - and multi_gpu comes only from --split-device, so the helper
  does not count). New 9- and 12-row windows (CUDA graphs ~20-35 MiB each); prompt tokens read through verify windows
  group up to 12 too. Review: SPEC_EXACT stays exact (lookup rows are point masses; the choice is made before the draws),
  DRAFT_CUM ignores lookup windows, the cost gate is not involved - to be confirmed by our exactness and distribution
  checks in the gap.
- **Gate 2, GR_V3_PF=133:** bitwise against the plain v3 kernels; already 0 under our 026 pin (checked:
  bw_dense_defaults.hpp), and with GR_FORK=1 never reached (the fork runs before v3); not on the sm_89 helper. So it can
  only matter in an arm with GR_FORK=0 - the gap tests GR_FORK=1 + PF=133 (expected identical) and GR_FORK=0 + PF=133
  vs GR_FORK=0 (exact7, speed). Its sibling STRATA_GR_R2 (default 2) is not covered by 026: pinned 0.
- **Gate 3:** PF_GROUP_SCRATCH never applies to our fused layout; PF_HC_REGION would, so with it PREFILL_V2 needs a
  parity run - bit-identical check + the one quick screen on HC_REGION only.
- **Gate 4 (optional), DFlash2 Q4_0:** 715 MiB vs 890 (bf16) vs our MTP drafter 1,082 MiB (~188 more 5080 slots than
  MTP); but DFlash2 drops the MTP layer and with it our exact sampling, DRAFT_CUM and the cost gate - the 174 MiB saving
  cannot fix that, so no re-screen unless Karl wants one.
- **The all-cards split engine cannot start for us** (only `strata-split-*` executables; mismatched cards, untested
  sm_89, experts not fitting).
- **Rebase forecast** (trial apply on scratch copies): of our 28 patches 15 apply as they are, 6 fail on context only
  (ROUTER_Q8K x4, GR_FORK, PREFILL_V2), 7 need hand work (SPEC_EXACT, COST_GATE x2, DRAFT_CUM, the continuation fix,
  the fork scratch, the think-fence) - mostly upstream moving the window-size logic into window_rule.hpp choose_window.
  Upstream's serve_stop_bound (#4677) is our #652 commit bound but HIP-only and without our think-cap: keep ours on CUDA.
  The think-fence patch must use the parser's five new state fields; #2794 is still open upstream.

## Karl's answers (11-02, on the review: "approved as written")
- **GR_V3_PF=133:** NO fork-off arms. Only the GR_FORK=1 + PF=133 identity check (exact7 + speed). Fork-off with and
  without PF=133 only if GR_FORK fails its gates on v0.2.10 and the fallback is needed.
- **DFlash2 Q4_0:** no re-screen.
- **The port applies** the ~14 new environment pins (review section 0) and the two config keys ("drafting": "mtp" and a
  fixed --kv-resident 32768).
- **Gap 17 gates as planned:** the lookup windows (up to 12), PF_HC_REGION, and the GDN paths (GDN_TC, GDN_CONVL2).

## Decision (Karl, 11-04)

v0.2.10: **no gain** - stay on P028x (gap 17, results/r22/gap17/decision.txt). Keep branch r22-port0210 (fdd2fffa8) as the base for the next port.
Follow-up (a later gap, ~30 min): stock v0.2.10 on the same KL check with the two GDN paths on vs off, plus the HC region
switch on vs off (upstream says same bits; ours changed greedy output). Stock fails the same way -> upstream's: draft an
issue for Karl's OK (numbers, sm_120, build, repro; post nothing). Stock fine -> our port: record which patches interact,
for the next port. No lookup-window rerun.

## Next port's list - additions (Karl 11-05, from the v0.2.11 release)

- **Serve fix c30aa647 (#4463):** a stream that ends without its end event is an error that restarts the engine. Port it
  into our serve layer at the next port (details and whether ours has the old behaviour: results/r22/port-0211-review.md).
- **From the v0.2.11 review (results/r22/port-0211-review.md, 11-05):**
  - c30aa647's stream part is upstream #3961 (#4463 is its activity-lease part); port it together with its two follow-ups
    a8767488c and 74f390538. Our served server.py and the port base both have the old behaviour (review section 2(d)).
  - Pins to add: engine `STRATA_PCIE_SHARE_MAX=0.60`, `STRATA_PCIE_K_RULE=0` (off under STRATA_DEFAULTS=026 anyway; pin for
    clarity); server process (launcher env, not the config env) `STRATA_STREAM_WRITE_TIMEOUT_S=0`,
    `STRATA_BLOCKING_CONSOLE=1` - unless Karl accepts them as serve fixes; keep `"drafting": "mtp"` (it now also blocks a new
    "out of VRAM: restart with no drafter" retry). The three new engine defaults (PCIe share rule, the 32768 chunk ceiling
    for a bare `--prefill auto`, `STRATA_MMQ_KQ=1`) stay off under 026.
  - The Q5_0 expert-dot fix (our old dot: served iq_kernels.cu:464, port base :466) - needed for any file with Q5_0 experts
    (UD-IQ2_XS layer 4, UD-IQ4_XS-v31, UD-Q3_K_XL); not for our IQ3_S or UD-IQ3_XXS.
  - The picture-format whitelist in the serve layer (pairs with the Pillow 13.0.0 update).
  - Rebase forecast: 1 textual conflict of 10 shared files - serve/web/app.js (our web-search patch vs upstream's #4221 fix
    that stops `/?q=` sending on its own).

## Next port's list - additions (Karl 11-07, from the v0.2.12 release; desk notes only, nothing installed, no pause)

v0.2.12 = 146df3c46 (98 commits after v0.2.11). The next port is the Qwen4 day-one port on base r23-port0211 (see
results/r23/port-0211/PORT.md, "Gate result").
- **Tool-call fixes + the parser fix for long calls** - serve-layer fixes, ported as they are (not pinned), gated by the live
  tool-call test (port spurious <= P028x's, lost <= P028x's) and fence4:
  - b1541ab24 (#5409, #5276): the prefixed-name and misspelt-opener checks look only at the end of the buffer (new text +
    256 characters), so a long call is no longer rescanned with every token;
  - 63fd75922 (#5276) misspelt openers (`<toolcall>`, `<tool-call>`) + a declared `<function=NAME>` open the call;
  - 68ab15ddc (#5409) `<function=tools NAME>` = tool NAME; a bare `<function=tools>` = the one tool taking those parameters;
  - 05506f953 (#5281) a namespaced MCP tool written by its last segment is that tool when exactly one declared tool matches;
  - PR #4832 (95381770f) Anthropic tool results put back in call order by tool_use_id before the template pairs them;
  - PR #4828 (d7e555bdb) tool_choice "required" with several tools writes only `<tool_call>\n`.
  - Rebase forecast: all six change `serve/frontend.py`, where we carry 54 lines (our think-fence hold next to #4701's
    `_close_verdict` hold) - expect conflicts there; keep the new upstream tests (test_tool_opener_misspelt,
    test_tool_name_prefix, test_tool_name_mcp_member, test_anthropic_tool_results) passing beside ours.
- **AVX-512 CPU rows** (55dc17697, 6368dc68a): IQ4_XS gate/up and Q5_0 down in 512-bit lanes on AVX-512 CPUs, "bit-identical
  to the code they replace" (IQ4_NL down went back to 256-bit). Our 9950X3D has AVX-512 incl. VBMI/VNNI, so they run here by
  default. **Verify the bit-identity claim on our CPU at the port**: CPU-expert parity and exact7 with the rows on vs the
  AVX-2 rows (check whether `STRATA_CPU_YMM`, src/kernels/cpu/expert.cpp:152, turns them off for the A/B), on a file that has
  these types on the CPU path (our IQ3_S: check its tensor types first; UD-IQ4_XS-v31 has Q5_0 down in 33 of 48 layers).
  Not the VNNI tier below VBMI (f000d4a45 / 7e3fae57c): opt-in `STRATA_VNNI_TIER=1`, it rounds differently - stays off.
- **STRATA_MANIFEST=<file>** (89f4fa18e, "run manifest lite"): JSON of the selected fast paths, fallback reasons, tensor
  formats, engine choice and budgets. Use it in every gate arm (one manifest per arm start) to check which paths actually
  run - the kind of check that would have caught the Basalt switch problem. First check it is output-neutral (exact7 with
  and without it).
- **Anthropic route, any model name** (c49f198c7, #5312): a test of existing behaviour - `/v1/messages` serves the loaded model
  whatever name the request carries. Our mismatch guard (work/ds-launcher/model-guard/apply_guard.py) must still win for
  the other model's exact id: it checks `/v1/messages` (with chat/completions and responses) before routing, and refuses only
  the ids under `model_not_running`, so upstream's claude-5-5-sonnet test should still pass. At the port: apply the guard,
  run test_model_mismatch.py (incl. test_anthropic_dialect) and upstream's new test together.
- **STRATA_ADAPT_FETCH (24c6c2f68): dropped for now (Karl 11-07).** It refuses beside a helper GPU cache, which P028x
  always runs. Parked as a Qwen4-day idea (results/BACKLOG-1027.md E7: revisit after Qwen4's cache hit rate is measured;
  if tested, our placement-variant KL band, no new rule).
- **force_check.py / STRATA_FOLLOW (65909b2d0, d486fbe7d, + cae562fa0 for the fault self-test): an INFO line only, never a
  gate (Karl 11-07).** If the v0.2.12 port comes first it brings it; otherwise the ~45-line backport onto the measurement
  twin for the next decode or port gap. No gap of its own (results/r23/FORCECHECK-REVIEW-1107.md).
- **The 1.4 % hunt (11-07, desk; results/r23/port-0211/HUNT-1107.md): no pin to add for the Qwen4 port.**
  - R3's loss is our own chat-cache park of R2's 54K conversation, which lands inside R3's prompt timer: B 104-106 ms, P
    125-126 ms. R3's prefill without it is equal: 1287-1289 vs 1287-1291 ms.
  - That park has two cost levels on every build (stored gaps: 44 at 100-114 ms, 75 at 120-139 ms). B drew the fast one,
    P the slow one.
  - R4's -0.3 % is a ~15 ms pause outside the engine timer that moved from R1 to R4.
  - No upstream default or switch is involved.
  - For the next port's gate: the screen's per-workload prompt numbers should not count the park, as the measurement
    rule now does. That rule change is Karl's call.

## Next port's list - additions (Karl 11-14): "undeclared_tool_calls": "call" on day one

Karl 11-14: a call in the template's exact form for a tool the request did not declare goes out as a call, its name as
the model wrote it, so the client answers "unknown tool" and the model retries (DS Harness 11-14: `pwash_placeholder`
went back as text and the turn ended). Live on P028x since 11-14 21:40 (after one review + three re-reviews, CLEAN; full serve suite 1306 tests, only the
baseline's test_hip_ordinal failing; strata-r22p028x serve/frontend.py + server.py,
serve/test_undeclared_calls.py; work/undecl-1114/). The Qwen4 base must have it on day one, with P028x's config line
`"undeclared_tool_calls": "call"` unchanged.
- **Upstream already has the key: #4622 in v0.2.13** (server.py:9870 `undeclared_tool_calls_setting`, "text" default,
  "call", env STRATA_UNDECLARED_TOOL_CALLS, the config wins). Its hook is `deferred=deferred or self.undeclared_tool_calls
  == "call"` (server.py:6218), so `_callable` says yes to every name. That is looser than Karl's scope:
  - drifted openers (`_loose_open`: `<=NAME>`, `<NAME>`, `<function:NAME>`) open a call for any name;
  - calls inside the thinking for undeclared names are rescued (frontend.py:1744, 2064);
  - a block whose `</function>` or `</tool_call>` was left out (#4427) still counts;
  - no stop-only rule (a cut or cancelled turn still sends it), and it applies in run_with_mcp and with a forced tool_choice.
- **Port item: keep upstream's key, values, env var and tests; replace the hook with ours.** In server.py `_run`: pass
  `deferred=deferred` only; after `stop_list`: `parser.undeclared_calls = svc.undeclared_tool_calls == "call" and
  bool(tools) and not force and undeclared_ok and not stop_list and type(parser) is OutputParser` (off with stop strings,
  for DSML, in run_with_mcp via undeclared_ok=False); the except paths (QueueWaitExpired, Exception) yield
  `parser.abort()` events before re-raising; the log line; the metrics row `strata:tool_calls_undeclared_total` (only
  with the switch on). In frontend.py (r23-port0213: the undeclared-name check at frontend.py:1967): our branch into
  state "ucall"; `strict_walk` / `strict_call_end` / `_strict_name`; `_ucall_take` (values read as strings; a block that
  is not one re-read in the pieces it came in via `upieces` + `_feed` -> `_feed1` loop); the snapshot `usnap` /
  `usnap_at` with `udeltas` / `mpos` / `bufend` and `_replay` (a cut, cancelled or failed turn and `abort()` give the
  text and counts of the parser without the switch); `_settle_undeclared`; the feed/finish wrappers; `clean`. Our
  Setting test changes to upstream's str return.
- **Checks at the port:** serve/test_undeclared_calls.py; upstream's test_undeclared_tool_calls_* (a well-formed call -> a
  call, prose naming the format -> text: both hold under ours); work/undecl-1114/equiv.py against v0.2.13's own parser
  with the switch off (0 differences required); the full serve suite against the port's own baseline failures.

## v0.2.14 / v0.2.15 notes (Karl 11-16, no porting now)

v0.2.14 = 09b603886 (11-15; 897 commits after v0.2.13, engine packages 0.1.60). v0.2.15 = c77572806 (11-16; 52 commits,
Control 0.1.61, **the engines are the v0.2.14 files**). Read-only: `gh` and a bare clone in work/up0214-1116/; nothing
posted, built or installed. Summary: results/r24/UPSTREAM-0214-0215-1116.md. Line numbers: strata-r22p028x (served) and
strata-r23p0213 (the Qwen4 base); upstream ones at the v0.2.14 tag.

### The five v0.2.14 items

1. **STRATA_KV_HOST_DMA on by default on CUDA** (f0356cb25; register 62d2b4dc1).
   - What: with KV streaming the prompt's append kernel stored every new K/V cell into the pinned host copy itself,
     one small store per value over the link (upstream, RTX 5090: ~17 us per prompt token on the GPU's own memory node,
     50-59 us across sockets; a fifth to a third of the prompt time at 8K-128K). Now the append writes only the VRAM
     staging pool and the resident slots, and one cudaMemcpyAsync per array copies the chunk's blocks to the host copy
     on the same stream. Upstream says the bytes are the same for every cell a reader can see (kv_host_dma_parity:
     fp16, int8, q4_0). `STRATA_KV_HOST_DMA=0` gives back the kernel's stores.
   - Us: our daily is exactly this case (`--kv int8 --kv-resident 32768`, streamed QSA layers, kv_mode 1), so today every
     prompt token pays those stores. We have one memory node, so the ~17 us figure is the relevant one: about 0.3 s on
     a 16K prompt, about 1.1 s on 64K (not measured on the 5080). Prompt path only: decode and the PcieAuto decode share
     are untouched, but the copy shares the link with the prompt's expert streaming. Release notes say "K/V streaming:
     unchanged from 0.2.13"; the code (prefill.cpp:5011, :8714) turns it on, and STRATA_DEFAULTS=026 does not cover it
     (`kv_host_dma_on` reads only its own variable).
   - Porting later: small. Both our trees already have the HIP-only switch, CUDA's `kv_unstage_to_host`
     (src/kernels/cuda/kv_stream.cu:264) and `stage.present()`. The port is the new header
     include/strata/core/kv_host_dma.hpp plus the two call sites (r22p028x prefill.cpp:3908-3912 and :6878-6882;
     r23p0213 :4359-4363 and :7719-7723), with kv_host_dma_test and kv_host_dma_parity. A v0.2.14 port gets it ON unless
     `STRATA_KV_HOST_DMA=0` is pinned. Gate it as a same-bits switch: kv_host_dma_parity on the 5080, exact7 at matched
     slots and byte-identical logits both ways, then the 16K / 64K cold prompts and R2 for the price. It could also be
     backported to P028x on its own (Karl's call).

2. **PcieAuto's settled share stored with the draft-cost table** (6e4afbbc9; table 4c999bcde; default 1b11a76e8).
   - What: v0.2.14's "repeatable output" option `--draft-costs FILE` (config `"draft_costs"`) learns this machine's
     draft-window cost table once (1,000 timed rounds) and then fixes the window costs. 6e4afbbc9 adds a `pcie` line to
     that file: the decode PCIe share PcieAuto settled on is stored, and later starts run with it fixed and PcieAuto off.
     (Upstream, RTX A6000: 2 of 18 starts settled one reading later and gave other tokens; 0 of 12 with the share fixed.)
     The rule holds on one GPU only: a layer split keeps refining. 6a56a44a2 stores a learned CPU prompt share the same
     way, opt-in. **The table is on by default on Metal only.** CUDA keeps live costs; upstream measured the table below
     them (RTX PRO 5000, IQ3_S + MTP: code -1.5 %, chat -1.5 %, JSON +1.9 %). STRATA_SPEC_FIXED=1 is the test override.
   - Us: this is upstream's form of our parked BACKLOG K (a fixed table). It also matches REPRO-1111's finding that the
     served daily does not repeat because of the per-start PCIe share and the timing-based drafter windows. Karl's 11-11
     rule (identical live-8080 outputs are not required; keep the daily adaptive) rules it out for the daily. The one
     possible use is a test-mode switch in gate arms, so that seeded served requests repeat; the 11-10 confirmation's
     identity proof failed on exactly that. Our prompt share is already fixed by config (0.4).
   - Porting later: it is off on CUDA, so a v0.2.14 port changes nothing (leave `"draft_costs"` unset or false). To use
     it, carry the draft-policy series (4079483b6, 4c999bcde, c25a71c6c, c3a861156, d71da59b2, 8b225dcb2, fc66df986,
     bcbaf72dd, 6e4afbbc9, 6a56a44a2) on top of SPEC_EXACT / COST_GATE / DRAFT_CUM. The cost gate reads live costs, so
     its inputs would change. Then re-run REPRO design B with the table on, to see whether the helper cache and
     ADAPT_FETCH timing still stop the output from repeating.

3. **Strata's own picture reader as the default** (c7ea3ac6a merge; 971bff01a; settings 92a2d99c8).
   - What: strata-vision's tower defaults to `auto`, which uses Strata's own reader (tools/vision/own, new in v0.2.14;
     v0.2.13 has none) where it was measured no slower. llama.cpp's mtmd reader stays selectable (`--tower mtmd`,
     `STRATA_VISION_TOWER=mtmd`) and takes over by itself if ours fails before READY. On x86 CPUs `auto` now picks the own
     CPU reader. READY names the reader.
   - Us: the daily reads pictures in a separate process from the config's `vision.exe` = engine-r22p021/strata-vision
     (mtmd, CPU, 16 threads, BF16 mmproj, max_tokens 1000). An engine port does not touch it while the config keeps that
     exe. A v0.2.14 strata-vision on our CPU config would switch to the own reader, which gives other picture embeddings
     (rounding level).
   - Porting later: independent of the engine port. If wanted, build v0.2.14's strata-vision and run a picture A/B:
     own vs mtmd on a fixed picture set, comparing answers and time per picture on the CPU. Until then, pin
     `STRATA_VISION_TOWER=mtmd` in any config that uses a v0.2.14 reader.

4. **The equal-chunk prompt cut** (rule 7104c8b8e; 51e5e7adc; auto-chunk sizing a17d2f910).
   - What: in a build without MMQ (v0.2.14's default build, f40f8cac), a prompt segment longer than its chunk is read
     in ceil(T / chunk) equal chunks instead of full chunks plus a short rest (32,000 at 10,240 becomes 4 x 8,000).
     Today's cut is kept when an equal piece would be short (from an 8,192 chunk: 5,400 each for two pieces, 6,144 for
     three or more) or would borrow more cache slots. The auto-chunk scan then counts no tail. It applies on one GPU only:
     no layer split, no peer card, one slot, no head alias. `STRATA_PREFILL_EQUAL=0` keeps today's cut. Upstream: RTX
     4090, IQ3_S, 11,450 tokens 3,698 ms vs 3,874; RTX 5070, Q2_0, 0.923-1.001 of the time.
   - Us: we run `--prefill auto:16384` with one slot, and the helper is an expert cache (neither a layer split nor a
     peer card), so by the commit's conditions it would apply. Confirm with STRATA_MANIFEST at the port. Example, at a 16,384
     chunk: R2's 54K prompt goes from 3 x 16,384 + ~5K to 4 x ~13.5K. Other chunk boundaries mean rounding-level changes (upstream:
     first-token KL "no worse").
   - Porting later: it exists only in a build without MMQ; `-DSTRATA_MMQ=ON` compiles the old cut. So it comes with the
     no-MMQ decision below, not on its own. Gate: the KL rule (kernel_rule2/3 + NLL), the 16K / 64K cold prompts, and R2
     / R3 in the screen.

5. **The Qwen4 shape-engine support.**
   - What v0.2.14 adds is packaging and Control only:
     - `SHAPE=<geometry>` in the Linux engine build scripts (8b92e9ac, packaging/shape_build.sh). It configures
       `-DSTRATA_GEOMETRY=<name>`, or a header given through STRATA_CMAKE_EXTRA, checks the result with
       `strata --geometry`, and packages it as its own component `strata-<shape>`;
     - the install refuses a shape engine that cannot answer `--geometry` (b2f26840);
     - Settings > Engine and `strata components` list a shape's engine as its own group (28d66957, b130a479, 75a75e1a);
     - SYCL `--geometry` / `--families` (77f7835a), and Intel Arc runs of a feed qwen4exp model (46e84e23, 3801ec40,
       which names a Qwen4 of "top-8, 256 experts" as an example);
     - model-release templates (make_model_release.py).
   - The engine side is unchanged from v0.2.13: the geometry headers (flash_next, q4_deep, q4_mid, q4_big, q4_lite),
     cmake/strata_geometry.cmake, read_geometry, tools/q4geo_synth.py `--from-gguf` and tools/qwen4_intake.py. The diff
     over these is one test file. There is no new geometry and no real Qwen4 shape.
   - Against ours: engine-r23p0213-q4_{mid,big,deep} and their -4l variants are built from that same v0.2.13 machinery
     plus our commits, and they passed the 11-09 shape gap. We use none of what v0.2.14 adds: we start serve/server.py
     with a config's `exe`, without Control, the feed or the app. On release day upstream may ship signed stock shape
     engines through its feed. At most that is a stock reference for KL and speed, and we can build the same thing from
     strata-v0213stock with the release's header. We have no q4_lite engine (upstream's ~35B-A3B guess); see
     results/qwen4-kit/DAYONE-SMALLER-MODELS-1116.md.
   - Porting later: nothing to port for our engine path.

### Other v0.2.14 changes on our path (for the record)
- **Built without MMQ by default** (f40f8cac; `-DSTRATA_MMQ=ON` builds the old path). In 0.2.13, a layer where our CPU
  share (0.4, chunks up to 1,792 tokens) took experts ran MMQ's groups for the GPU's experts. Without MMQ it takes the
  staged fused entry and the int8 kernels (9d53a1a8, STRATA_PF_SHARE_OWN). That is a rounding-level change on our short
  prompts. Also check what replaces MMQ for the 4060 Ti helper's prompt work (the fused int8 kernels are 5080-only).
- **STRATA_MTP_BATCH_F16 on by default** (5a9d6f55, both builds): the MTP drafter's prompt pass runs on FP16 GEMMs
  instead of Q8_0 MMQ (upstream: acceptance 0.7447 vs 0.7470; the same tokens in 100 of 100 greedy requests). Pin `=0` in
  a port, or gate it with the speculative-path checks.
- **IQ3_S weight staging in the fused prompt kernels** (14ef1be8; same bits claimed): it rewrites moe_fused_iq.cu,
  where our PREFILL_V2 patch lives.
- New defaults that do not reach us: STRATA_NUMA_CARD (several memory nodes), STRATA_SWITCH_POINT (sm_86),
  STRATA_HIP_PROMPT_F16 / gfx items. STRATA_PARK_SEGPOOL_MIB takes its size from --conversation-cache-mib (ours 0);
  check that it leaves our chat-cache park (HUNT-1107's cost) alone.
- **DeepSeek is gone upstream** (5d5029be..f1fce328, 11-11): no src/dsv41, no DeepSeek paths in serve/server.py.
  - Our DeepSeek daily runs strata-v026's server and its own engine (configs/DS41-daily.json), so nothing changes for it.
  - There will be no upstream DeepSeek fixes from here on.
  - A Qwen port on 0.2.14 or later must still pass our mismatch guard's DeepSeek-id test without upstream's DeepSeek code.
- **Release-note speed rows nearest our card:**
  - RTX 5070 Ti 16 GB, IQ3_S, output: chat 17.5 tok/s (0.2.13: 19.4), code 21.8 (23.8);
  - RTX 5090, IQ3_S: chat 254.2 (274.0).
  - The notes do not explain these.

### v0.2.15: two serve fixes for the Qwen4 port list
- **#5979** (1aabfb1ce, merge f5b255007).
  - What: in `coerce_value`, a parameter declared `"boolean"` (or a type list with boolean and without string) whose
    text is true / false in any case, Python's True / False included, becomes the JSON boolean. Strings, type lists
    that allow strings, other words and calls without a schema are unchanged. Test: serve/test_bool_args.py (a whole call
    and the streamed parser).
  - Ours has the pre-fix code: r22p028x serve/frontend.py:1107 (r23p0213 :1118). json.loads fails on "True", and text
    that does not start with `[`, `{` or a backquote is returned as it is. This code serves parse_tool_call (:1155) and
    the streamed parser (:1644). So today a declared boolean written `True` goes out as the string "True"; written
    `true`, it goes out as a boolean.
  - Our undeclared path (`_ucall_take`, :1456) reads every value as a string by design, and #5979 leaves schema-less
    calls alone, so the two do not interact.
  - Port: 3 lines plus the test; it applies by context to both trees. Serve only: nothing in the engine changes, only
    the JSON type of such an argument. Checks: test_bool_args, test_undeclared_calls, the tool-corpus tests and the full
    serve suite.
  - Not covered upstream: Python's `None` for a nullable parameter stays the text "None".
  - Has our daily ever received it? The logs cannot tell (see the r24 summary).
- **#6055** (3cf22f5ef, merge 5c0c80d8b).
  - What: every stop now calls `svc.begin_drain()` first. A request that arrives while the engine closes gets the
    existing 503 `server_draining` (Retry-After 1). Before, it was accepted and ended as 200 with 0 tokens and finish
    "length". The `--shutdown-timeout` path is unchanged.
  - Not fixed: requests already admitted still close as before, and the loop's default finish "length" (the issue's
    second point) is untouched.
  - Ours has the old behaviour: r22p028x serve/server.py:9420 (r23p0213 :10532) drains only under `if a.shutdown_timeout
    is not None:`, and run-strata.sh stops 8080 with SIGINT and no `--shutdown-timeout`. So every 8080 stop has that
    window: the idle stop, gap begin, the memory-guard relief restart, the research-runner restart and model switches.
    Our loop also starts at finish "length" (server.py:5344), so an admitted request cut by a stop still ends as
    "length".
  - Port: 4 lines in the stop path plus tests/terminal/test_stop_refuses_new_requests.py (it uses `--engine mock`). Serve
    only.
  - Before porting, check that our clients treat 503 + Retry-After as "retry" and not as fatal: Jan through the 8090
    gate, DS Harness through the LAN gateway, LDR.
- Both are small serve-layer items. They could go onto P028x the way undeclared_tool_calls did on 11-14 (backup, review,
  serve suite) if Karl wants that; otherwise they join the Qwen4 port list.

### Recommendation: keep the Qwen4 port on v0.2.13 (r23-port0213); cherry-pick, don't rebase
- **No Qwen4 gain.** v0.2.14's shape support is packaging, Control and app. The engine's geometry machinery is
  v0.2.13's, the same machinery our three q4 shape engines were built and shape-gapped on. Neither release knows a real
  Qwen4 shape, so on day one both trees need the same header-from-the-GGUF build.
- **Real risk to the passed baseline.**
  - The headline change is the build without MMQ. It moves our short-prompt CPU-share layers and the MTP drafter's
    prompt pass onto other kernels, and brings the equal cut: rounding-level changes on the prompt path.
  - The rebase overlap is heavy. 21 of the 49 files our r23 commits touch changed upstream, among them:

    | file | ours | upstream |
    |---|---|---|
    | src/prefill/moe_fused_iq.cu | +517 (PREFILL_V2) | 1,259 lines |
    | src/program/generate.cpp | 617 | 2,090 |
    | src/prefill/prefill.cpp | 35 | 1,150 |
    | serve/server.py | 118 | 742 |
    | tests/cuda/prefill_fused_iq_test.cpp | 236 | 521 |

  - The draft policy also changed under SPEC_EXACT / COST_GATE / DRAFT_CUM, and the undeclared_tool_calls port still
    has to go into server.py and frontend.py.
  - The release notes show lower output speed on the closest card class (16 GB, IQ3_S), with no explanation.
- **What a move would re-gate:** everything the 11-10 baseline passed.
  - Exactness and quality: exact7 twice at matched slots; the KL rule (kernel_rule2/3 + NLL) and the T1 check-(2)
    reference, because the prompt path changes; the speculative-path checks with the new drafter prompt pass.
  - Speed: the 9-workload screen plus Basalt's cold fixtures and the 16K / 64K cold prompts, under the 11-10 decode
    amendment.
  - Serve: the live tool-call test and fence4, the full serve suite against the port's own baseline failures, and the
    mismatch-guard tests.
  - The shape gap's parity programs at q4_mid / q4_big / q4_deep, because moe_fused_iq.cu and prefill.cpp changed under
    PREFILL_V2.
  - The new defaults pinned or gated: KV_HOST_DMA, MTP_BATCH_F16, PF_SHARE_OWN, PREFILL_EQUAL, the vision tower.
- **Instead, carry the few worthwhile items onto r23-port0213:**
  - KV_HOST_DMA: a few lines, same bits by upstream's claim; priced on the cold prompts.
  - #5979 and #6055: serve only.
  - Leave out the no-MMQ build, the equal cut, the draft-cost table and the own picture reader. Each needs its own KL
    or picture gate, and none is a Qwen4 need.
- **Revisit when:**
  - a release adds engine-side Qwen4 work, such as a new geometry header for the real shape or kernel coverage for it;
  - or Qwen4's real shape turns out to need something only 0.2.14 or later has;
  - or a later release explains or fixes the 16 GB decode rows.

## Next port's list - additions (Karl 11-17, from Astra 6.2: research/engine-speed-1117/Astra62_Ideas.pdf #02, #08)
- **#02 STRATA_SELECT_TWO_PASS=1** (shipped in v0.2.12, present in v0.2.13: the certified two-pass index selector, 16
  instead of 48 tensor-core operations per head and block in its first pass, ambiguous scores resolved with the original
  arithmetic; upstream: +2.2 % at 128K and +5.2 % at 256K on a 3090, zero ordered-cell differences in 2.18 M checks on a
  5090). Exact by construction if its rounding envelope holds on SM120.
  - On the Qwen4 port: run STRATA_SELECT_TWO_PASS_CHECK=1 first (equal ordered ids, ties and partial final blocks
    included; the fallback rate), then paired cold 128K / 256K reads.
  - Kill: any ordered-id difference, or no gain on cold long prompts. Recheck the Qwen4 scorer, cap, head geometry and
    CUDA dispatch.
- **#08 gather only the old KV pages a short prompt suffix selects** (warm continuation).
  - Today v0.2.8's prompt path stages the whole old KV prefix of every streamed sparse-attention layer for each chunk:
    about 1.66 GB per eligible chunk at 131K, twice that at 262K, and with a 1M context that becomes very expensive.
  - The proposal: run the exact selector first, then gather only the selected pages, with a bulk fallback for large
    unions.
  - Kill: the real page union per layer against the exposed bulk-copy wait. After a real 128K cached prefix, try
    +8 / +32 / +128 / +512 new tokens and the shortest suffix that dispatches to prefill; selector ids, ordering, int8
    bytes and attention reductions identical.
  - Needs Qwen4's sparse host-backed KV and a similar warm-suffix path.
- **Measure first, on today's daily** (Karl 11-17, "when convenient", a gap):
  - warm-continuation staging cost at 128K and 200K cached prefixes (TTFT and the exposed staging wait for short
    follow-ups);
  - with Astra's other qualification: cold TTFT and a fixed 512+ token decode at 16K / 64K / 128K / 200K, plus cached-turn
    p50 / p95.
  - This sizes #08 before the 1M-context model arrives.

## Next port's list - additions (Karl 11-18, from the engine-speed round's Phase D)
- **Re-run D3's compression check on Qwen4's real expert files** (about 30 min of single-thread CPU, under nogap-run).
  - The scripts are in work/day-1118/phaseD/D3/: sample.py, comp.py, entropy.py, bench.sh, summarize.py.
  - sample.py needs Qwen4's expert offsets: regenerate the sample index from its pack's native_experts.txt.
  - On Qwen3.8's IQ mix the bytes compress 1.01-1.04x (results/r24/D/D3-COMPRESSION-1118.md). The check matters mainly
    if Qwen4 ships a plain int4-style format.
- **Exclusive residency (D2) is parked until Qwen4 Flash's real size is known.**
  - Revisit only if its experts at the quant Karl wants don't fit the ~58 GiB arena limit, and the ~6 GiB the helper's
    fixed experts would free makes them fit (results/r24/D/D2-EXCLUSIVE-RESIDENCY-1118.md).
  - Above that limit the planned resident-RAM mode turns ADAPT_FETCH off.
- **If Qwen4's MTP layer differs, redo X13's ceiling** (results/r24/X13-DESK-1118.md). It needs four numbers: drafting ms,
  bytes a draft step, steps a window, and the 17-start slope.

## Next port's list - additions (Karl 11-19, from the Speedy desk read): the 1M-context kit
Source: results/r25/SPEEDY-DESK-1119.md section 3 and results/BACKLOG-1027.md X. Speedy (a Strata v0.2.7.1 fork) reached
1M on 2x 10 GB with 128 GB of RAM. Its own code is under a personal / non-commercial license, so these are ideas to
re-implement, never code to copy. Before any 1M preset on Qwen4:
- **The buffers sized by --max-context.** At `--max-context 1048576` on the 5080, read the start log for:
  - the streamed-K/V staging pool;
  - the QSA indexer keys (128 MiB a layer at 1M on Qwen3.8);
  - the RoPE cos / sin tables (256 MiB a card at 1M);
  - the pinned host K/V;
  - the auto prompt chunk.
- **The prompt chunk size is the failure to look for.** Upstream v0.2.7.1 at 1M fell to a 512-token chunk (a cold 302K
  prompt: 449 tok/s, ~11 min), and the larger quants did not start at all. Our 256K daily still gets the 16,384 chunk.
- **If the chunk shrinks or the start fails, re-implement the four elastic ideas.** All four are bit-exact by design;
  upstream v0.2.16 already has `--kv-grow` for the VRAM K/V, but none of these:
  - a per-request K/V staging pool (sized by the request's end, laid out again when a request needs more; Speedy's
    STRATA_KV_STAGE_REQ: the 1M chunk 512 -> 4,608, a cold 300K prompt 3.3x faster);
  - QSA indexer keys that grow with the context (a reserved VMM range, pages mapped as the context grows; the addresses
    never move, so captured graphs stay valid);
  - a lazily pinned host K/V (reserved MAP_NORESERVE for --max-context, only the prefix in use page-locked, given back
    after);
  - the RoPE tables on the host.
- **Static YaRN's short-context quality.** If Qwen4's native context is under 1M, a YaRN preset (Speedy:
  `--rope-scaling yarn --rope-scale 4 --yarn-orig-ctx 262144`) acts at every length.
  - Check the suite and the long40 KL with it on before any 1M preset.
  - Keep a native-context preset as the daily.
  - If Qwen4 is natively 1M or more, no YaRN.
- **The pinned-K/V RAM cost.** Qwen3.8 Q2_0's int8 K/V at 1M was 12.38 GiB pinned. Price Qwen4's own K/V per token
  against 96 GB of RAM, the 12 GB MemAvailable floor and the ~58 GiB expert arena before a 1M start.
- **Needle and growth recall in the gate**, beside the KL rules:
  - needles at depths up to ~1M (Speedy: 47/48);
  - a growing session's recall checks (Speedy: 9/9 at 163K-976K, 1,017,288 tokens in 26 turns with 93-96 % cached).

## Next port's list - additions (Karl 11-20, from the v0.2.17 release): the router shape on day one
- **STRATA_ROUTE_WIN (#3476):** the native router is built for 512 x 10 only (512 experts, top 10).
  - A Qwen4 with another expert shape would take the slow per-token routing loop.
  - Upstream measured on a 256-expert model: routing 3.34 -> 1.39 ms a window, decode +9 %.
- **Check Qwen4's router shape on day one:** the expert count and top-k from its GGUF. If it is not 512 x 10, find out
  whether STRATA_ROUTE_WIN covers it, and price the routing time per window before any speed comparison.

### Next port's list - additions (Karl 11-20 evening): the GPU-busy check on day one
- **What:** an X9-style per-layer GPU-timestamp replay on the new model. It reports the GPU's idle share of a decode window: the
  waits for CPU rows plus the plan.
- **Rule of thumb for concurrency (two requests at once):**
  - under ~15 % idle: skip it;
  - 15-30 %: run a two-timeline replay before building anything (build hurdle 1.10x total);
  - over ~30 %: worth a prototype.
- **Cost:** ~10-15 min of GPU, measurement only.
- **Why:** concurrency is parked for Flash-Next because its GPU is ~95 % busy (BACKLOG-1027.md Z).

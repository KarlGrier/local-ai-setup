# Moving to Strata v0.2.15: desk report, 2026-11-18

Karl 11-18: "move to the latest Strata (v0.2.15) now that the round is over". Desk only so far: git reads, one trial
cherry-pick in a throwaway worktree (removed), and nothing built. Upstream has pushed nothing since v0.2.15 (11-16
08:45 UTC); main and its next-release branch are the same commit.

## 1. Why 11-16 kept the Qwen4 port on v0.2.13, and whether that still holds

The 11-16 call (results/PORT-V0210-PLAN.md, "Recommendation") answered a narrower question: which tree should be the
**Qwen4 base**. It gave three reasons:

1. **No Qwen4 gain.** v0.2.14's shape support is packaging, Control and the app. The engine's geometry machinery is
   v0.2.13's, the same one our q4 shape engines were built and gapped on.
2. **Risk to a passed baseline.**
   - The no-MMQ default build changes our short-prompt and MTP prompt kernels.
   - The equal prompt cut comes with it.
   - 21 of our 49 patched files changed upstream.
3. **Unexplained slower decode rows** in the release notes on the nearest card class.

**Does it hold?** The facts do:
- there are no new upstream commits;
- there is still no real Qwen4 shape anywhere;
- the overlap is now 22 of 49 files (v0.2.15 adds serve/web/app.js);
- the slow rows are still unexplained.

They look less alarming on a closer read, though:
- on the RTX 5090 (IQ3_S), decode was chat -7.2 %, code +1.5 %, json +1.3 %, from single runs of sampled text. Our round
  showed such runs follow acceptance luck (r = 0.984);
- the 16 GB RTX 5070 Ti row (chat -10 %, code -8 %) is a box decoding at about 20 tok/s, so heavily CPU-bound and unlike
  ours;
- prompt reading got faster on every CUDA row (RTX 4090 IQ3_S: 20K tokens 5,656 ms vs 6,110).

**What changed is the goal.**
- Karl now wants the **daily** on the latest release, not only a Qwen4 base.
- The round is closed, so gap time is free.
- One current tree would replace the two we keep today (the daily on v0.2.8 + 31 patches, the Qwen4 base on v0.2.13 +
  36). Upstream's eventual Qwen4 day-one work will land on top of the latest release.

So the "don't rebase just for Qwen4" reasoning still stands on its own terms, but it doesn't argue against this move.
The move is worth making only if decode doesn't regress on our box, and the plan below tests that first.

## 2. What porting involves

**Our patch set:** the Qwen4 base's 36 commits (v0.2.13 + the daily's patches, including the helper-aware ADAPT_FETCH),
plus the daily's strict undeclared-tool-call commit (bdf2795c9). That is 37 commits, about 4,500 lines over 49 files.

**Trial:** each of the 37 cherry-picked onto v0.2.15 in order. **26 apply cleanly; 11 conflict, 51 hunks in all**
(work/day-1118/port/trial-result.tsv). Some of the 11 conflict only because an earlier commit in their chain did.

| chain | commits | hunks | why | estimate |
|---|---|---|---|---|
| PREFILL_V2 (our v2 fused prompt experts) | 8331f04f7, d470d6c9c, b9518356c, 622df2ff6 | 11 + 3 + 4 + 4 | upstream rewrote moe_fused_iq.cu (+1,189 lines, its own IQ3_S weight staging) and prefill.cpp (+1,089) | 1.5-2 days, with its parity test |
| draft policy (SPEC_EXACT, COST_GATE, DRAFT_CUM) | c8ca171d6, 49bc3a360, 849d6b34a, 8d36cb2e7 | 1 + 1 + 3 + 7 | upstream's draft-policy series (the draft-cost table) landed under them in mtp.cpp / generate.cpp | 1 day |
| answer_room continuation (keep=1 + the STOP race fix) | 343f4ef48 | 9 | server.py +419/-329, generate.cpp +1,826 | 0.5 day |
| helper-aware ADAPT_FETCH | 6dd81ecd1 | 1 | one hunk, but generate.cpp moved a lot around it, so its logic needs a careful re-read | 0.5 day |
| the strict undeclared-tool-call rule | bdf2795c9 | 7 | upstream's looser #4622 and the new #5979 are in the same frontend.py / server.py code | 0.5 day |

**Our P028x config:**
- every flag and STRATA_* switch it uses still exists in v0.2.15, or is one of our own patches that the port carries
  (chat cache, COST_GATE, DRAFT_CUM, GR_FORK, PREFILL_V2, ROUTER_Q8K, SPEC_EXACT);
- the engine's process name is still `strata-host`;
- the lines our gates parse are unchanged (the PCIe-share line, the PCIe probe, drafts accepted, STRATA_MANIFEST).

**New upstream defaults to pin in the port's config** until each passes its own gate:

| switch | v0.2.15 default | pin |
|---|---|---|
| STRATA_KV_HOST_DMA | on | `=0` at first |
| STRATA_MTP_BATCH_F16 | on | `=0` |
| STRATA_PREFILL_EQUAL | on, no-MMQ builds only | `=0` |
| STRATA_PF_SHARE_OWN | no-MMQ builds only | off |
| the vision tower | auto | the daily keeps its own vision exe, unchanged |

Build with `-DSTRATA_MMQ=ON` first, so the prompt path matches the daily's.

**Gap and test tooling:**
- a new ENGINES entry and arm files for the correctness gates;
- a comparison gap: decode on the adjusted metric, cold and warm prompts at 16K / 128K / 200K, a picture check;
- new request sets for the 128K / 200K cold prompts and the warm follow-ups;
- test-binary pins: kv_host_dma_parity, the two-pass selector's check mode, the fused-prompt parity test, gr_parity;
- the mismatch guard's DeepSeek-id test on a server that no longer has upstream's DeepSeek code;
- the 8080 launchers and the guard only at a daily switch, and only for the Qwen config.
- **One rule question (Karl's call):** the adjusted metric's slope (3.03 ms per token per window) was fitted on the
  daily's engine. Today a different engine may use it only through OFF = UNCHANGED, which a port cannot pass (its
  exact7 differs from P028x's).
  - My proposal: keep the base's slope, and require the verdict to hold over the slope range the 4-start fits gave
    (2.3-4.2).
  - The alternative is raw tok/s with many more starts (about 40 a side for 1 %).

**DeepSeek:**
- untouched: its daily runs strata-v026's server and its own engine (configs/DS41-daily.json);
- the port lives in a new worktree, branch and engine folder;
- nothing in strata-v026, its configs, engines or launchers changes.

## 3. What v0.2.15 brings us

| item | what it is | for us |
|---|---|---|
| KV host DMA (v0.2.14, on by default) | the prompt's K/V reach the host copy as one DMA per chunk, not as per-value stores over the link | our daily is exactly the streamed-KV case. Upstream's RTX 5090: about 17 µs per prompt token. Our cold prompts run about 220 µs per token, so roughly **5-8 % of cold-prompt time** if the 5080 pays the same (not measured). Decode untouched. Same bits by upstream's parity test. The best concrete gain |
| Prompt reading on Strata's own kernels (no-MMQ build) + IQ3_S weight staging | upstream: prompt +5-13 % (5090), -7.5 % time (4090, 20K) | partly overlaps our own fused prompt kernels (PF_FUSED, PREFILL_V2). Unknown here, perhaps 0-10 %. Rounding-level changes, so it needs the KL gate. A second step after the port |
| The stored PCIe share (with the draft-cost table) | fixes the share and the window costs from one learned run, so starts repeat; off on CUDA | no daily use: the daily stays adaptive (Karl 11-11), and our share already settles at 0.40 in every start. Possibly a test-mode switch so seeded gate arms repeat |
| Strata's own picture reader | the vision tower defaults to `auto` (Strata's own reader, CPU on x86), mtmd selectable | separate from the engine. A picture A/B (answers + time per picture) decides it. Rounding-level embeddings |
| The two-pass index selector (STRATA_SELECT_TWO_PASS; in v0.2.12+, opt-in) | the sparse-attention selector's first pass on fewer tensor-core operations, certified exact | long context only. Upstream: +2.2 % at 128K, +5.2 % at 256K (RTX 3090). Gate: its check mode (identical ordered ids on SM120), then cold 128K / 256K |
| The boolean tool-argument fix (#5979) | a declared boolean written True / False becomes a JSON boolean | small correctness fix (3 lines). Also backportable to the daily alone |
| Drain before stop (#6055) | a request that arrives while 8080 stops gets 503 + Retry-After instead of an empty 200 | small. Every idle stop, gap start and restart has this window today. Check that our clients retry on 503 |
| The Qwen4 shape engines | packaging, Control and app around the same v0.2.13 geometry machinery | no engine gain for our path. The gain is one tree for the daily and the Qwen4 base |

Decode: nothing in v0.2.14 or v0.2.15 targets decode on our setup. The comparison gap decides whether decode is level.

## 4. Effort

| part | days |
|---|---|
| port the 26 clean commits + resolve the 11 conflicts (table above), plus the pins | 4.5-5 |
| build (after Thursday night) + the CPU-side tests (serve suite, patch-guard tests) | 0.5 |
| one review + fixes | 1 |
| tooling: ENGINES, arm files for the gates and the comparison, request sets, test-binary pins, mock + dry run + review | 1.5 |
| gaps: correctness (exact7 x 2 against a new reference, the KL rule, long40, the sampled-distribution test, the speculative-path checks, test binaries); the comparison (decode, prompts, picture); the q4 shape-gap parity programs | 2 |
| write-ups and the switch decision | 0.5 |
| **total** | **about 10-11 working days (about 2 calendar weeks)** |

After the port passes, pricing the new defaults one by one adds about 1 day of gaps: KV host DMA first, then the no-MMQ
build, the two-pass selector and the picture reader.

## 5. Recommendation: worth it, in two stages with an early kill point

- **Stage 1, decode first (about 3-4 days):**
  - build the port with the 26 clean commits plus the decode chains: draft policy, ADAPT_FETCH and the decode-side
    patches;
  - leave the prompt path stock v0.2.15 (MMQ on, KV DMA off);
  - first gaps: exact7 / sampled-distribution sanity, then a decode comparison against the daily on the adjusted metric.
  - If decode is slower beyond noise, stop: bisect v0.2.8 -> v0.2.15 or wait for upstream. Most of the cost is then
    saved.
- **Stage 2 (about 6-7 days):**
  - PREFILL_V2, the continuation fix and the strict undeclared rule;
  - the full correctness gates;
  - the full comparison (decode, cold / warm 16K / 128K / 200K, pictures);
  - then KV host DMA as the first new default.
  - **The daily switches only on Karl's OK**, and only if the port is at least as fast and passes every gate.
- **Independent of the port:** #5979 and #6055 could go onto the daily now (serve only, a small review each), as
  undeclared_tool_calls did on 11-14. Karl's call.

**Started (desk, no heavy build):** branch r25-port0215 (worktree strata-r25p0215) from v0.2.15 has our patches 1-16 (the clean run before the first conflict); next come the conflicts in order and the decode-chain
conflicts. Building waits for Thursday night's usage reset.

**Decisions for Karl:**
1. The adjusted-metric slope rule for a different engine (proposal above).
2. Whether #5979 / #6055 go onto the daily now.
3. Whether the port becomes the Qwen4 base too, replacing r23-port0213 (it needs the q4 shape parity gap; included in the
   estimate).

## Karl 11-18 decisions (on this report)

1. **The adjusted metric for the port:** keep the base's slope (3.03) and require the verdict to hold across slopes
   2.3-4.2. This is approved as a rule change and goes into the gap rules with one review.
2. **#5979 / #6055 on today's daily:** only if the logs show the daily has received True / False for a declared boolean.
   They don't: the logs hold no tool arguments. The 11-16 count over 503 logs and a re-count of the 20 logs since 11-16
   both found 0 `<parameter=` lines. So both are **skipped on the daily**; the port brings them.
3. **The v0.2.15 port replaces r23-port0213 as the Qwen4 base** (the q4 shape parity gap is in stage 2).
4. **Upstream's prompt kernels first:** before porting our v2 prompt kernels (PREFILL_V2, 4 commits, the heaviest
   conflicts), measure v0.2.15's own prompt kernels against them: the KL gate plus prompt time at 16K / 128K / 200K. If
   upstream's are at least as fast and pass, our PREFILL_V2 patches are dropped instead of ported.
5. **The staging stays:** stop and report if decode is slower after the first 3-4 days.
6. **The own-reader A/B is in the port's gates:** answers and time per picture, against mtmd, both on the CPU.

Building still waits for Thursday night's usage reset.

## The plan as it stands

**Stage 1** (code now, build after Thursday night):
- **What goes in:** the port with every commit except the PREFILL_V2 chain (8331f04f7, d470d6c9c, b9518356c, and
  622df2ff6's PREFILL_V2 parts).
- **Build:** v0.2.15's default build (no MMQ: upstream's own prompt kernels, its equal cut and its CPU-share path).
- **Pins:** STRATA_KV_HOST_DMA=0 and STRATA_MTP_BATCH_F16=0, so each is priced on its own later. The picture reader is
  unchanged.
- **Gaps:**
  - correctness sanity: exact7 repeatability against the port's own reference, the sampled-distribution test, the
    speculative-path checks;
  - the KL rule on long40 for the prompt path;
  - the decode comparison against the daily (adjusted, 4 v 4, verdict across slopes 2.3-4.2);
  - cold prompt time at 16K / 128K / 200K.
- **Kill:** decode slower beyond noise -> stop and report.
- **PREFILL_V2:** upstream's prompt path as fast or faster and passing KL -> drop it; else port it in stage 2.

**Stage 2:**
- the PREFILL_V2 decision;
- warm prompts at 16K / 128K / 200K;
- the full serve gates (the serve suite, the live tool-call test, fence4, the mismatch guard);
- the own-reader A/B;
- the q4 shape parity programs (Qwen4 base);
- then KV host DMA as its own arm;
- the switch proposal to Karl.

## 11-18 10:00 status (desk)
- **The port branch r25-port0215:** 34 commits on v0.2.15, so stage 1's code is complete; it builds after Thursday night.
  The strict undeclared-call rule (bdf2795c9) moved to stage 2: upstream restructured the output parser under it.
- **The stage-1 gate:** work/r25/gate-0215s1/ (adapted from the v0.2.13 gate). Selftest 54 / 0, mock 55 / 0. The dry run
  shows 7 refusals, all because nothing is built yet. Steps with 8080 down: about 69 min expected, 130 worst case. It has
  to begin by 15:50.
- **Fixed after the gate's first dry run:** the stage-1 config lacked the v0.2.13 port's 19 pins (v0.2.9-0.2.13's new
  defaults) and its drafting / user_args keys. It now carries them (results/r25/port/r25-port0215-s1.json).
- **How the gate reads the slope rule:** at each slope (2.3, 3.03, 4.2), decode is judged SLOWER or not SLOWER. "At
  least as fast" needs not-SLOWER at all three, and SLOWER at any slope is a NOT DECIDED / stop question. A literal match
  of the three-way verdict (better / within noise / slower) would be stricter.
- **Moved to stage 2:** the sampled-distribution test. Stage 1 keeps the speculative-path GPU tests (spec_verify_parity,
  spec_proposal_parity) and the exact7 checks. Stage 1's job is the decode kill point.
- **One review** of the whole stage-1 package (code, recipes, config, gate) is running now.

## 11-18 ~10:25: the review (NOT CLEAN: 0 MUST, 5 SHOULD) and the fixes
- **The port code: no finding.**
  - keep=1 on upstream's hold, the SPEC_EXACT / DRAFT_CUM hand resolutions, the #33 split and the draft_cum guard all check
    out.
  - ADAPT_FETCH's code region is unchanged upstream since v0.2.13. GR_FORK / ROUTER_Q8K files have no upstream diff.
  - The chat cache stays on (--conversation-cache-mib 0).
  - Not carrying PREFILL_V2 / bdf2795c9 is safe for stage 1.
- **Two upstream defaults were not pinned. Both are now pinned off for stage 1**, by the port rule (new defaults off until
  gated), each priced later:
  - STRATA_WINDOW_WARM (v0.2.14, a start-up warm of every window width; it can page in or admit experts): `=0` in the
    config;
  - STRATA_OWN_CPU_QUANT (v0.2.14's x86 build default: the CPU expert pool on src/quant instead of ggml-cpu; upstream
    claims ggml's bits, speed measured on arm64 only): `-DSTRATA_OWN_CPU_QUANT=OFF` in both builds (port and stock
    alike), recorded in SOURCE.
- **Gate fixes (with the gate's author):**
  - the verdict no longer reads "PASS" (stage 1 = the decode kill point; the sampled-distribution test and the
    speculative-path fixtures are stage 2, before any switch);
  - an uncounted P start checks ADAPT_FETCH beside the helper (the admission read-back must hold, and P must admit);
  - the mock / selftest get a FAIL case again;
  - the LOWs (the 4 MB swap streak rule, the alert text order, exact test-name matching, a B-vs-P same-work INFO line).
- **Stage 2 notes:** the server-process pins (STRATA_STREAM_WRITE_TIMEOUT_S, STRATA_BLOCKING_CONSOLE) must reach the 8080
  launcher at a switch; keep=1's engine half (dropping a kept session that is not continued) is checked live.

## 11-18 ~10:55: the re-review is CLEAN WITH LOWS; both LOWs fixed
- The re-review covered only the changes: the pins (22 + 2 keys), OWN_CPU_QUANT=OFF in both recipes and the buildopts
  check, the verdict wording, the PV read-back start, the swap rule and the smaller fixes. No new MUST or SHOULD.
- **LOW 1 fixed:** the read-back's HOLDS line says "admissions checked (an upper bound on the slots compared)". The
  engine's counter also counts a slot evicted again before its check.
- **LOW 2 fixed:** the swap "not falling" baseline starts at the step's swap use, as in tunearm.sh.
- Selftest 67 / 0 and mock 60 / 60 after the fixes (the mock's check A follows the new "admissions checked" wording).
- **Left for after the build (Friday, after Thursday night's usage reset):**
  - build-v0215stock.sh (worktree + engine) and build-r25p0215.sh (all) under nogap-run;
  - then the dry run must show 0 refusals;
  - then the .ready (the sha256 of every file the gap runs) and the starter, inside 07:00-18:00, beginning by 15:50.
- **Could not be checked before a build:** that v0.2.15 + our 34 commits compiles with OWN_CPU_QUANT=OFF, the real
  CMakeCache, the real start lines, PV's run time.

## 11-18 17:20: retarget to v0.2.16 (Karl 11-18 evening)
v0.2.16 = 64524fb9f (tag acdcf162f), 11-18. 724 commits on v0.2.15; 7,745 files changed, 7,060 of them renames: the move
to app/ engine/ terminal/ docs/ tools/.

**It is not only app and serve fixes.** Its release notes lead with "Strata's own engine code": the shipped engines run with
no ggml and no llama.cpp matrix kernels, and the picture reader is Strata's own (53.9 MB -> 0.8 MB).
- The source keeps both build options our stage-1 pins use: STRATA_OWN_CPU_QUANT (default ON) and no MMQ.
- ggml is vendored in engine/third_party/strata-ggml, at the same llama.cpp commit; -DSTRATA_GGML_DIR is kept "for two
  releases".
- So stage 1's -DSTRATA_OWN_CPU_QUANT=OFF still builds the ggml-cpu pool.
- Upstream says the tokens equal 0.2.15's on its 10 test prompts on 6 machine classes. It does not list a 5080.

**Trial rebase** (throwaway worktree, removed): our 34 stage-1 commits onto v0.2.16.
- With git following directory renames (merge.directoryRenames=true, a raised renameLimit): **27 clean, 7 conflicts**.
- The real conflicts, about 6 hunks in 4 commits: 347951cc3 (the web-search switch, server.py), 556eeb2cd (model_check),
  1ba439b7e (the chat cache's non-finite guard, generate.cpp), 583cce075 (the think-in-a-code-fence rule, frontend.py).
- The other 3 are web-search commits that cascade from the first.
- The whole decode chain applies cleanly: SPEC_EXACT, COST_GATE, DRAFT_CUM, GR_FORK, the guards, ADAPT_FETCH, keep=1.
  Each still has to be read against v0.2.16's code (lesson of 11-18: a clean 3-way pick can re-insert replaced code).

**The effort:** the layout move itself is cheap (git follows the renames). The extra cost is everything else:

| part | days |
|---|---|
| the rebase + the conflicts | 0.5 |
| re-reading every pick against 724 upstream commits, the engine 0.1.62 changes first | 0.5 |
| the paths in the tooling (`cmake -S engine` in both recipes, terminal/serve/ in the gate, configs and test lists) | 0.5 |
| the new defaults' pins (below) | 0.25 |
| a re-review of the changes | 0.5 |
| **total added** | **about 1.5-2.5 days** |

The total becomes about 12-13 working days. Friday's build stays possible if the rebase and the tooling are done on
Thursday (desk, 07-18); otherwise it moves to Monday.

## Notes for the port (Karl 11-18)
- **Item 2, the 4 KB streamed-string bug (f-1117-serve-fix, 5b068304c): today's daily does NOT have it.**
  - The bug came with OutputParser._compact_scan_body (fb3c3ea69, #4686, 11-16), which v0.2.15 does not have ("v0.2.15 is
    clean at every size"), and was fixed in the same release before it shipped.
  - Neither the daily's server (strata-r22p028x, v0.2.8 + ours) nor the v0.2.15 port has _compact_scan_body.
  - No fix for the daily is needed. OpenCode / DS Harness large file writes are not exposed to it.
  - The port on v0.2.16 gets #4686's compaction and its fix together. Our stage-2 strict undeclared-call parser patch
    must then fit v0.2.16's compaction (svstart rebasing, _scan_parts).
- **The v0.2.16 tool-markup retry vs our strict undeclared-call rule (e05e6e0cc):**
  - What it does: on by default (STRATA_TOOL_MARKUP_RETRY=0 turns it off), for a request that declared tools. A reply that
    ends in tool-call markup that is no call (an undeclared name, or cut / unreadable) is held back and written again once
    inside the same request: a short user-turn note names the declared tools and the closest name.
  - Ours (Karl 11-14) does the opposite for a well-formed call of an undeclared tool: it goes out as a call, its name as
    written, so the client answers "unknown tool" and the model tries again.
  - The two conflict on exactly that case. With ours on, the retry would see a call, not markup. With ours off, the retry
    rewrites the reply inside the server.
  - Stage 1 pins STRATA_TOOL_MARKUP_RETRY=0 (the port rule: new defaults off). Stage 2 decides the combination with Karl:
    probably ours for undeclared names and upstream's retry only for cut / unreadable markup. A tool-corpus A/B before any
    switch.
- **The conversation cache's SSD tier (64dde763c, #5697):**
  - What it does: on by default. Parked conversations that upstream's conversation cache evicts are written to
    `<data>/conversation-spill` (up to min(32 GiB, a quarter of the free disk)), in the background.
  - For us: the daily runs upstream's conversation cache off (--conversation-cache-mib 0, our chat cache instead), and our
    --pack is not under `<data>/packs/<tag>`, so it is probably inactive.
  - Stage 1 pins --conversation-spill-mib 0 all the same, to be sure. Pricing it would be a separate SSD-write question
    (the slot-keep disk-write rule).
- **#5814 (ours, 11-11), the asynchronous adaptive tier vs ADAPT_FETCH (d312a945b):** upstream fixed it.
  - A serve session no longer picks the asynchronous tier by itself while STRATA_ADAPT_FETCH is on: the self-choice
    declines with the reason "STRATA_ADAPT_FETCH" and keeps the blocking tier and its admissions.
  - The daily pins STRATA_ADAPT_ASYNC off anyway.
  - Check at the rebase that ff896ffa9 (ADAPT_FETCH beside the helper) and the new default test
    (adapt_async_default_test) agree.
- **The own picture reader is now the only reader** (e2f859f0b, cd2b464ed, 2c0a77d9b): v0.2.16's strata-vision has no mtmd,
  llama or ggml, the "Picture reader" setting and the start-up fallback to mtmd are gone, and `auto` takes the own tower
  on every GPU.
  - So the stage-2 picture A/B is v0.2.16's own reader (CPU) against today's daily exe (engine-r22p021/strata-vision,
    mtmd), with answers + time per picture.
  - A switch to the port's reader removes the mtmd option for good. The daily's exe stays as the rollback.

## Karl 11-18 ~17:20: the build moves to Thursday 11-19 (in the normal work window)
- **The order:**
  1. the v0.2.16 rebase;
  2. the stock reference + port builds (background, nice 19);
  3. the tests and the dry run;
  4. if all are ready and clean, the stage-1 gate may run Thursday, as long as it can finish by 18:00. Otherwise Friday.
- **Work in checkpoints:** WIP commits on the branch, and these notes and memory kept current, so a usage stop mid-step
  loses nothing.
- **Lean:** one reviewer, no parallel helpers.
- **The branch:** a NEW branch r25-port0216 (worktree strata-r25p0216) from v0.2.16 64524fb9f. The picks follow the moved
  folders (merge.directoryRenames=true). r25-port0215 stays as it is (the rollback, and the record of the v0.2.15 port).

## CHECKPOINT 11-18 17:20: the v0.2.16 rebase is done mechanically (not built, not reviewed)
- **r25-port0216** (worktree strata-r25p0216) = v0.2.16 64524fb9f + the 34 stage-1 commits, head 0e7b1dcd1. The worktree's own
  config: merge.directoryRenames=true, merge/diff.renameLimit 50000 (this set extensions.worktreeConfig=true in the shared
  repo config; the other worktrees are unaffected).
- **Four conflicts, resolved by hand (all serve / chat cache, about 6 hunks):**
  - eeb2142aa, the web-search switch: v0.2.16 allows a structured response_format with tools, so ours now refuses it only
    with MCP or web search; upstream's load_shared_settings (#4933) + our web-search start block;
  - 37115a06e, model_check: upstream's shared settings + our model-check block;
  - 3a5ee537a, the chat cache's non-finite guard: upstream's spill_clear() (the SSD tier) + our chat_parked;
  - 78866bfda, the think fence: upstream's new "invoke" call state + our unclosed-fence fallback (after #4686's restored
    scan body).
- **Compared with the v0.2.15 picks** (paths normalised, work/day-1118/port/cmp_picks.py):
  - 27 identical;
  - 4 differ only in file order or diff headers (f5239317a, 7a2370c8d, the chat-cache owner tag, keep=1);
  - the rest are the resolutions above.
- **v0.2.16 split serve/server.py into terminal/serve/server_parts/** ("moved unchanged"). Every serve pick applied to
  server.py, so the code it touches is still there. The review must confirm that no moved copy in server_parts/ is the one
  that runs.
- **Next, Thursday 11-19 (in order; checkpoint after each):**
  1. the tooling's paths for the layout: both build recipes (`cmake -S engine`, the build dirs, the test programs), the
     stage-1 config's server = terminal/serve/server.py, the gate's serve-test paths and lists;
  2. the v0.2.16 pins: STRATA_TOOL_MARKUP_RETRY=0 (config env) and `--conversation-spill-mib 0` (an engine arg), then a
     check of v0.2.16's other new defaults ("new settings are off by default", but the engine is "own code" now);
  3. the semantic re-check against v0.2.16 (ADAPT_FETCH vs #5814's d312a945b, keep=1 vs the hold, the server_parts split,
     the chat cache vs the SSD tier);
  4. the stock reference build (it needs none of our code, so it can start early);
  5. one reviewer on the rebase + tooling changes;
  6. the port build + tests + ctest; the dry run with 0 refusals;
  7. the gate Thursday only if it can begin by 15:50, else Friday.

## CHECKPOINT 11-18 17:21: step 1 of Thursday's list, partly done
- **Written (new files; the v0.2.15 ones stay as the record), bash -n ok, not run:**
  - results/r25/port/build-r25p0216.sh (`cmake -S $W/engine`, engine/third_party/ggml/VERSION.txt, engine-r25p0216, logs
    results/r25/port0216/);
  - results/r25/port/build-v0216stock.sh (strata-v0216stock at v0.2.16 from the strata repo, which has the tag;
    engine-v0216stock);
  - results/r25/port0216/r25-port0216-s1.json (exe engine-r25p0216, server strata-r25p0216/terminal/serve/server.py, + env
    STRATA_TOOL_MARKUP_RETRY=0, + args --conversation-spill-mib 0; 51 env keys, 39 args).
- **Checked:** v0.2.16's server.py puts terminal/ on sys.path when run as a script, so the gate's script launch works.
- **Still to do for step 1:** the gate (work/r25/gate-0215s1 -> a gate-0216s1 copy). Its names and paths: the engines,
  the stock worktree, the configs, terminal/serve/ for the serve tests and lists, the v0.2.16 pins
  (TOOL_MARKUP_RETRY / conversation-spill) in its pin list, and its build-tree checks (build dirs under the worktree, the
  CMakeCache in them).

## CHECKPOINT 11-19 07:40
- **The stock build unit `build-v0216stock` started at 07:33 and is WAITING:** Karl's "Stop model" session (tmp/ds-session,
  state stopped, since 11-18 19:15) holds the test lock, so nogap-run counts it as an open gap. Not released by Claude.
  "Back to Qwen" ends it.
- **The gate for v0.2.16:** work/r25/gate-0216s1/, a converted copy (work/day-1118/port/convert_gate_0216.py) of
  gate-0215s1, which stays as it is.
  - Names 0215 -> 0216.
  - The port's and the stock tree's server = terminal/serve/server.py; the serve suite is discovered from
    terminal/serve (-t terminal); fence4 reads $W15/terminal; the daily's paths are unchanged.
  - The build logs are in results/r25/port0216/logs/.
  - New pins: STRATA_TOOL_MARKUP_RETRY=0 (env) and --conversation-spill-mib 0 (ARG_PINS, checked in rules and
    make_configs), 24 pins + 2 keys.
  - The FAIL fixture results/r25/port0216/r25-port0216-s1.json.before-pins (the old draft, its paths moved).
- **Checks:** selftest 67 / 0. Dry run: 8 refusals, all build-related (the unit active, the engines / the stock worktree /
  CMakeCache / test programs / configs not there yet). fence4 PASS on the v0.2.16 port's parser. The mock is running.
- **Next:**
  1. the mock result;
  2. one reviewer: the rebase + the v0.2.16 recipes, config and gate copy + the semantic re-check list (ADAPT_FETCH vs
     #5814, keep=1 vs the hold, the server_parts split, the chat cache vs the SSD tier);
  3. the builds once Karl's session ends;
  4. the dry run with 0 refusals;
  5. the gate if it can begin by 15:50.

## CHECKPOINT 11-19 07:55: the review of the v0.2.16 retarget (NOT CLEAN: 0 MUST, 3 SHOULD), fixed
- **The code: no finding.**
  - server_parts/ holds only constants, helpers and config readers. Every function our serve picks change lives only in
    terminal/serve/server.py, and no upstream code was re-inserted.
  - 29 picks are identical; 2 differ in order; 3 differ by the resolutions.
  - ff896ffa9 agrees with #5814's d312a945b.
  - The hook regions match the v0.2.15 port.
  - The chat cache stays on: the SSD tier needs upstream's conversation cache, which is off.
  - The decode-chain files are unchanged upstream, or changed only in opt-in paths.
  - OWN_CPU_QUANT=OFF still links the ggml-cpu pool.
- **SHOULD 1 (it would have broken the waiting stock build):** v0.2.16 REMOVED the STRATA_MMQ option (3e26b4e15).
  build-v0216stock.sh and the gate's buildopts grepped for STRATA_MMQ:BOOL=OFF. Both now require that NO STRATA_MMQ line
  is present, keeping the OWN_CPU_QUANT=OFF check. The recipe was replaced (new file + mv, mode 755) while its unit was
  still waiting.
- **SHOULD 2 (it would have made servetests NOT DECIDED):** my conversion's comment sat before the serve suite's
  redirections. Moved to the end of the line.
- **SHOULD 3:** v0.2.16's systemd-oomd pacer (page-cache drops before READY, engine pauses) is pinned off,
  STRATA_OOMD_PACER=0, in the config and the gate's pins. systemd-oomd is inactive on this PC, so it is a no-op here, but
  the rule is new defaults off.
- **LOWs:**
  - done: the config key "tool_markup_retry": false is added beside the env pin (it works under any launcher) and the
    gate requires it (3 keys now), and the stale texts are fixed;
  - noted for stage 2: STRATA_STOP_LAYERS (new, on: a STOP during a prompt read ends mid-chunk), and lastrun.py (a
    killed server's marker, plus up to 5 s of journalctl at the next start).
- **Now:** selftest 67 / 0; dry run 8 refusals, all build-related; pins 25 + 3 keys PASS on s1 and PH; fence4 PASS. The
  fresh mock is running.
- **Still blocked:** the stock build waits on Karl's Stop-model session (push note sent 07:4x).

## CHECKPOINT 11-19 08:05: the builds are running
- **Karl 11-19 ~08:00 (away): "do whatever you need ... cpu and gpu ... can go".** Claude ended his Stop-model session
  the normal way:
  - `deepseek-session.sh back-to-qwen`, after its dry run (Steam not running; DS Harness on 3081 untouched);
  - P028x is back on 8080 and checked, and the test lock, the hold and tmp/ds-session are released (08:02).
- **The builds:**
  - **Stock v0.2.16:** unit build-v0216stock started 08:01:34 (worktree strata-v0216stock made at 64524fb9f). The log is
    results/r25/port0216/logs/build-v0216stock.log.
  - **The port:** unit build-r25p0216 (`all` = engine, tests, CPU ctest) started 08:02:55 at 0e7b1dcd1. The log is
    results/r25/port0216/logs/build-r25p0216.log.
  - Both run at nice 19 with BUILD_JOBS 2 and their memory guards (MemAvailable was 33.7 GB with the daily loaded).
- **The gate:** gate-0216s1's mock passes 60 / 60 after the review fixes. The re-review of those fixes is running.
- **Next:**
  1. both builds done -> kcheck;
  2. the dry run must show 0 refusals;
  3. the .ready (the sha256 of every file the gap runs) + gate-start, if it can begin by 15:50 (worst case 130 min);
  4. the decode verdict.

## CHECKPOINT 11-19 08:15
- The re-review of the 07:5x fixes is CLEAN WITH LOWS, and the LOWs are fixed in the gate: the MMQ wording, the buildopts PASS and mock messages, the doubled comments. Selftest 67 / 0; the mock is re-running.
- Left for after its build: the stock recipe's three comment lines still say STRATA_MMQ:BOOL=OFF (comments only; bash reads a running script, so it is not edited now).
- Both builds are running (stock since 08:01, the port since 08:03).

## CHECKPOINT 11-19 08:25: the stage-1 gate is RUNNING
- Builds: engine-v0216stock 4c7bc18337ae (08:07), engine-r25p0216 9e4ace6cd6d3 (08:09; the tests built rc 0, 346 entries).
- The CPU ctest: 150 pass / 7 skip / 2 fail. cuda_spill_guard (stack use in upstream kernels on our CUDA 13.3 against upstream's spill baseline) and check_cuda_spills_unit (it imports tools/ from engine/ after the layout move) - our 34 commits touch none of those files.
- The gate's cpu_tests rule is strict (any FAIL). It is NOT loosened: that would need Karl's OK. The gap still opens, and the decision will name these two.
- kcheck rc 0; dry run 0 refusals (08:22).
- .ready written 08:23 (12 sha's verified). The unit gate0216s1 started 08:23. Its log is results/r25/gate-0216s1-starter.log; the output is results/r25/gate-0216s1/.

## CHECKPOINT 11-19 10:10: the stage-1 gate DONE (results/r25/STAGE1-RESULT-1119.md)
- DECODE P AT LEAST AS FAST: adjusted +0.28 / +0.49 / +0.81 % at slopes 2.3 / 3.03 / 4.2, raw +1.32 %, guards ok -> no kill.
- PREFILL_V2 PORT IT IN STAGE 2: upstream's prompt kernels give kl3 FAIL (NLL +0.186) and are 2.1-2.6 % slower at 16K / 128K / 200K.
- Every other check PASS (exact7 release + repeat, the ADAPT_FETCH read-back 205,912 / 0 differ, continuations 8 / 0, serve suite 1950 / 0, unit tests, guards). The CPU ctest's 2 upstream failures as expected.
- Waiting on Karl: (1) the OK for stage 2; (2) the known CPU failures accepted or cpu_tests kept strict.

## CHECKPOINT 11-19 10:25: Karl's stage-1 decisions in progress
- Item 1 (stage 2): the PREFILL_V2 port is running with one helper (branch r25-port0216, compile-only, checkpoint commits; note results/r25/PREFILL_V2-PORT-0216.md).
- Item 2 (the known CPU failures): gate0216s1_rules.py KNOWN_CPU_FAILS + cpuknown (exact names, reasons, the exact way each fails), the driver's parity -> cpu_raw, cpuknown -> cpu_tests. Selftest 73 / 0; the mock re-running.
- Item 3 (stock's text loss): build-v0216stockdef.sh (as released) running as unit build-v0216stockdef; the one-gap driver work/r25/klstock-1119/gap-klstock.sh (S16D / S16E / S13D on long40 + kernel_rule3), whose dry run is ok except the build in progress.
- One reviewer is reviewing items 2 + 3.

## CHECKPOINT 11-19 10:35
- The review of the items 2 + 3 tooling: cpuknown NOT CLEAN (1 SHOULD: known failures + an entry that never ran read PASS) -> fixed (NOT-DECIDED); the klstock driver NOT CLEAN (MUST: a timeout or signal left pf_yardstick + its engine running, so the end could start 8080 beside it -> the timeout inside the guard, background-and-wait, stop_arm kills the tree + our engines by exe; SHOULD: the end's status ignored -> end_gap + a critical alert; SHOULD: WORST 60 too small -> 75, ARM_LIM_S 1080) -> fixed; the stockdef recipe LOW reworded.
- engine-v0216stockdef built 10:23 (OWN_CPU_QUANT ON). klstock dry run: 0 refusals.
- Running: mock6, the re-review of the fixes, the PREFILL_V2 helper.

## CHECKPOINT 11-19 10:53
- mock7: 60 checks, ALL PASSED (check A's real-log clause now 'not written since the mock started': the real stage-1 run's engine logs exist since 09:59; backup gap-mock-test.sh.before-stamp).
- klstock gap: unit klstock started 10:34 (.ready sha256 fced5e12220f); S16D done 10:45 (40 rows, guard ok), S16E running.

## CHECKPOINT 11-19 11:10: item 3 answered
- klstock DONE 10:34-11:03 (8080 down 27 min, kcheck ok, daily back): stock v0.2.16 with the port's env minus our five switches PASSES kernel_rule3 (NLL +0.002); at upstream defaults NLL +0.059 (in bound; p90/top-1 fail = distance from our reference settings). No upstream issue. Write-up results/r25/KLSTOCK-RESULT-1119.md.
- The +0.186 shift is ours. Chat cache ruled out (0 prompts reused a token in ref / p215 / s16e). Suspects: STRATA_GR_FORK (hyper-connection read fork) first, then ROUTER_Q8K.
- Diagnostic gap work/r25/kldiag-1119/gap-kldiag.sh (PSW0 all five off / PF0 GR_FORK=0 / PQ0 ROUTER_Q8K=0 on engine-r25p0216), dry run ok, under review (diff only).

## CHECKPOINT 11-19 11:15: PREFILL_V2 ported (compile-only)
- r25-port0216 head 004f98aaf (38 commits on v0.2.16): 6e9a93245 / e34c18c79 / 66f116ab7 / 004f98aaf; compiles (162 steps), patch_guard_test 0 failures; noreply identity, no trailers, tree clean. Note results/r25/PREFILL_V2-PORT-0216.md.
- New behavior to measure: short chunks (< 1,024 tokens) now take v2 too (the daily ran MMQ there); STRATA_PREFILL_V2_BUILT guard (Flash-Next copy only); the test's part-1 v2 checks moved before the no-MMQ return. prefill_fused_v2_test must run on a GPU (bit-for-bit vs native_kernel). Next build: PORT_COMMITS=38.
- Queue: the kldiag review -> the kldiag gap -> one review of the PREFILL_V2 port -> the stage-2 build + gates.

## CHECKPOINT 11-19 11:25
- kldiag gap running (unit kldiag, .ready 1ed42ef18808, started 11:11).
- PREFILL_V2 port review: CLEAN WITH LOWS (bit-identity holds by reading; no re-inserted upstream code; LOWs: NIBBLE ordering, DECODE_ONLY/HIP/Q36 not compiled, stage-2 tooling: PORT_COMMITS=38, GUARDS_RE '7 checked', STRATA_PREFILL_V2=1 in the s2 config, present_s1's v2 start-line exclusion goes).
- The stage-2 engine build queued: unit build-r25p0216s2 (PORT_COMMITS=38 -> engine-r25p0216s2, logs-s2; the recipe got PORT_ENGINE / PORT_LOGS overrides, backup .before-s2); nogap-run waits for the gap.
- One helper: the strict undeclared-call refit (bdf2795c9) onto r25-port0216, server-side, tests only; note -> results/r25/UNDECL-PORT-0216.md.

## CHECKPOINT 11-19 11:45: the text-loss shift = STRATA_GR_FORK on v0.2.16
- kldiag DONE 11:11-11:39 (8080 down 27 min, kcheck ok, daily back): PF0 (GR_FORK=0 only) = PSW0 = stock S16E byte for byte (40/40 logit files identical), PASS (NLL +0.002); PQ0 (fork on) = p215 byte for byte, FAIL (+0.186).
- The fork passed kl3 on the v0.2.13 port (NLL -0.024); our four fork commits are identical in both ports; upstream's fused_gr.cu changed only for HIP since v0.2.13 -> an upstream change around the read's callers no longer suits the fork. Not found yet. The daily is not affected.
- Stage 2 runs with STRATA_GR_FORK=0 (lossless; prompt path = stock bit for bit); decode re-measured without it (the fork was +2.3/2.7 % at adoption). The fork back only after a fix passes kernel_rule3. Write-up results/r25/KLSTOCK-RESULT-1119.md.
- 11:46: the s2 build unit refused (rc 1, 'strata-r25p0216 is dirty': the undeclared-call helper's edits in progress); nothing built or changed. Re-run after the helper commits, PORT_COMMITS = the new count.

## CHECKPOINT 11-19 12:25
- Speedy desk read (Karl 11-19): results/r25/SPEEDY-DESK-1119.md, backlog section X (non-commercial license: ideas only; KV_PREFETCH one-flag test first; Qwen4 1M kit).
- Strict undeclared-call rule ported: 981f2ab47 (39 commits on v0.2.16); serve suite 1,997 / 0 failed (+47 new tests); note results/r25/UNDECL-PORT-0216.md; clean merge re-inserted the old walk (fixed). Under review (one reviewer).
- The stage-2 engine build started 12:22 (unit build-r25p0216s2, PORT_COMMITS=39 -> engine-r25p0216s2).
- Next: the stage-2 gate (gate-0216s2) from gate-0216s1: PH = PREFILL_V2=1 + GR_FORK=0, GUARDS_RE 7, present_s1's v2 start-line exclusion goes; plus the stage-2 gates.
- 12:45: the undeclared port's review CLEAN WITH LOWS (no fix needed; note for 2C: stock v0.2.16's "call" = #4622's looser reading, so stock vs port differs there by design; DETAILS.md stale). Stage-2 plan: results/r25/STAGE2-PLAN-1119.md (2A correctness -> 2B speed -> 2C serve/pictures/shapes -> 2D pinned defaults).
- 12:30: one helper builds gate 2A (work/r25/gate-0216s2a/; P2 = s1 config + PREFILL_V2=1 + GR_FORK=0 + undeclared call + retry off; v2 test on both cards, exact7, long40 KL + bytes vs S16E, sq.py, fw_harness fixtures, guards 7); it may start only the tests build (build-r25p0216s2t) after the engine build; no .ready (mine after a review).
- 13:00 Karl: (1) STRATA_KV_PREFETCH joins 2D right after KV host DMA (STAGE2-PLAN-1119.md); (2) the 1M-context kit is in the Qwen4 day-one list (PORT-V0210-PLAN.md, backup .before-1m1119; bringup/DAY-ONE.md points to it, backup .before-1m1119); (3) work/day-1119/speedy/repo removed (checked: the Speedy clone, no local changes).

## CHECKPOINT 11-19 13:15: gate 2A built (desk), under review
- engine-r25p0216s2 f2a94d8c83a9 built 12:28 (39 commits); the tests tree build-r25-tests rebuilt at 39 commits (rc 0, 697/697, prefill_fused_v2_test registered).
- Gate 2A: work/r25/gate-0216s2a/ (selftest 48/0, mock 69/69, dry run 0 refusals); P2 config results/r25/port0216/r25-port0216-s2.json; note results/r25/GATE-2A-1119.md. Expected ~47 min with 8080 down, worst 105: begin by 16:15.
- The speculative-path fixtures cannot run on P2: record/replay (STRATA_WINDOW_RECORD / _REPLAY, r24 commits c23e7884b + 8dc402a3b) is only in the r24 diag engines. Decision (mine, no rule change): fixtures stay REQUIRED; a separate gate on a record/replay diagnostic build of the port; 2A's best verdict = NOT DECIDED (fixtures) with every other step measured.
- P2OFF keeps PREFILL_V2=1 (off = release tests v2's bit identity end to end); the CPU ctest is in 2A; the sampled test's daily arms run live.

## CHECKPOINT 11-19 13:55: gate 2A started
- Review CLEAN WITH LOWS; LOWs 1-5 fixed (result line names what was not decided on a FAIL + V2 / EXACT7 states; the same v2 pairs on both cards (--other); the watchdog at deadline + WORST_OVER + 5; the card map checked against nvidia-smi (hard refusal); the recipe comment 39). Selftest 50/0, mock 69/69 (expectations updated to the new verdict text), dry run 0 refusals.
- .ready written 13:53; unit gate0216s2a started 13:53 (pid 1066198); expected ~47 min with 8080 down, worst ~105.
- 13:58: one helper ports the record / replay pair (r24 c23e7884b + 8dc402a3b) onto a SEPARATE diagnostic branch r25-port0216-rr (worktree strata-r25p0216rr; build-r25p0216rr.sh -> engine-r25p0216rr; compile via nogap-run after the gap) + a desk note on the fixtures gate (results/r25/RR-PORT-0216.md). The port branch r25-port0216 is untouched.

## CHECKPOINT 11-19 14:50: gate 2A DONE
- 13:53-14:43, 8080 down 43 min, kcheck ok, daily back. 2A NOT DECIDED (fixtures) with every other check PASS: v2 bit for bit on both cards; exact7 off = release 7/7 (v2 on), repeat 7/7 (new e7ref.json); long40 kl2/kl3 PASS, 0 of 40 logit files differ from stock S16E; sampled PASS (D2 2.515 <= 11.345); guards 7/0; start lines PASS; GPU unit tests PASS; cpu_tests PASS (known fails as recorded). Write-up results/r25/GATE-2A-RESULT-1119.md.
- Next: the record/replay diag build (helper running) -> the fixtures gate; 2B (speed) desk build after the helper (one at a time); 2B runs Friday morning.

## CHECKPOINT 11-19 15:05: the record / replay diag build is ready (fixtures prerequisite)
- Branch r25-port0216-rr (worktree strata-r25p0216rr): eb4177944 (c23e7884b) + 97406c532 (8dc402a3b), 41 commits on v0.2.16, ported by hand against v0.2.16's generate.cpp; engine-r25p0216rr 2a47420a363b (rc 0, 538 warnings = stage 2's); window_record_test PASS (73 checks). Note results/r25/RR-PORT-0216.md. Not reviewed yet (one review queued after the 2B build).
- Port deviations to review: tcap / tend from v0.2.16's hold=N:ID; emit = rows v0.2.16 commits; new start refusals (DFlash2 drafter in serve; replay + STRATA_FOLLOW); the E line's windows= counts the written W lines (r24's dec_windows refused every non-finite record).
- A1's fixture state check (11-15/16) FAILED narrowly: fwc_FCMP lt ratio 1.023 [0.976, 1.076] (half-width 0.05 <= 0.1, the point decides: > 1.0 -> FAIL); g NOT DECIDED 1.073 +- 0.33. It was in IDEAS-COVERED.md ('failed narrowly, so no wider verifier is built') but NOT in A1's result line or ROUND-RESULTS.md's A1 row. The rule is a coin flip for a clean engine. Pass rule for the v0.2.16 fixtures gate = Karl's decision: (a) r24's rule, (b) no worse than A1's interval, (c) an exact twin arm FXalt (rests on row independence of the window kernels).
- Process: the rr helper ran a read-only sub-helper for the r24 desk research (two helpers at once, against the lean rule).
- 16:04: gate 2B built by one helper (work/r25/gate-0216s2b/; selftest 51/0, client 29/0, mock 70/70, dry run 0 refusals; ~51 min with 8080 down, worst 95; note results/r25/GATE-2B-1119.md); warm follow-ups and short prompts are its own design (C256's follow-up form as the only prior). Helper slip: one wait loop used a self-matching pgrep -f (read-only). Review next; runs Friday morning.
- 16:14: gate 2B review NOT CLEAN (0 MUST, 3 SHOULD, 3 LOW; work/day-1118/review-s1/r0216/s2b/REVIEW-NOTES.txt), all in the warm follow-ups: no reuse-defect FLAG; f0's reuse unchecked; the 98 % rule passes partial re-reads and ends NOT DECIDED. Fixes sent to the 2B helper (deadline 17:40): FLAG per size; f0 judged; reuse = read <= (this prompt - previous prompt) + 64 (my call), more = P2 SLOWER + FLAG; B re-read FLAG; a 3-turn render check before the gap; start tomorrow morning. A re-review of the changes Friday morning, then the run.
- 16:45: gate 2B re-review CLEAN WITH LOWS (1 LOW: the warm same-work tolerance max(3, 5 %) tighter than the 64 read margin -> fixed: max(3, 5 %, 64); backup .before-rrlow); selftest 58/0; mock re-running. Then the .ready today; the starter Friday 07:00+.

## CHECKPOINT 11-19 17:10: end of day
- Done today: stage-1 decisions 1-3 (the known CPU fails rule; stock v0.2.16 = no text loss, the +0.186 was STRATA_GR_FORK on v0.2.16 -> no upstream issue; stage 2 runs GR_FORK=0); PREFILL_V2 + the strict undeclared rule ported and reviewed (39 commits, engine-r25p0216s2 f2a94d8c83a9); gate 2A DONE (all correctness PASS, prompt logits byte-identical to stock; fixtures NOT DECIDED); the record / replay diag build (r25-port0216-rr, engine-r25p0216rr 2a47420a363b, window_record_test PASS; review pending); gate 2B built, reviewed, re-reviewed, .ready 17:04.
- SCHEDULED: gate 2B's starter as the one-off user timer gate0216s2b.timer, Fri 2026-11-20 07:05 (unit gate0216s2b.service; ~51 min with 8080 down, worst 95). Check it in the morning: systemctl --user list-timers, results/r25/gate-0216s2b-starter.log.
- Waiting on Karl: the fixtures pass rule (a) r24's rule, (b) no worse than A1, (c) the exact twin FXalt + a row-independence control (my recommendation).
- Friday's queue: gate 2B (07:05) -> the rr pair's review -> the fixtures gate (after Karl's rule) -> gate 2C (serve gates, pictures, q4 shapes) -> 2D (KV host DMA, then KV prefetch, ...). Beside: the fork's cause (desk).

## Karl 11-19 17:20 decisions
1. **The fixtures gate: rule (c)**, the exact twin replay FXalt byte-identical to FX, plus the control arm. The control arm includes **a deliberately broken variant that must FAIL**, e.g. rejected work not rolled back or the wrong draft depth restored, so we know the fixtures can catch a bug. Design: a fault switch on the diagnostic branch r25-port0216-rr only, plus the row-independence premise check (STAGE2-PLAN-1119.md, 'The fixtures gate').
2. **The final port-vs-daily speed comparison before any switch uses exactly the config that would be served**: fork off unless its fix lands first; it runs again if the served config changes after a speed gate (STAGE2-PLAN-1119.md, 'Before any switch').

## Night 11-19/20 (Karl 22:30: open night, desk work included, through Friday's queue; never switch / adopt; park what needs him)
- 22:32 workwin.py set until 07:00 (Karl's words); status WORK until Fri 07:00.
- 22:32 gate 2B's service started by hand -> waited: a gap was open = Karl's Stop model session (19:14, ds-session-lock, no GPU user, Steam off). Ended with deepseek-session.sh back-to-qwen: the first call FAILED (not ready after 180 s: the daily's cold load took ~5 min, 8080 up 22:38); the second call (22:39) released the lock and the hold. NOTE for Karl: Back to Qwen's 180 s limit is short for a cold page cache (not changed).
- 22:34 the 2B driver refused (busy): its window rule hard-requires 07:00-18:00 of a weekday besides workwin.py. The starter stopped between tries (22:39, no lock; to avoid a false 'changed sha' alert). The rule now lets an override Karl opened (workwin may-start ok, not the 'weekday hours' default) stand in for the weekday clause (Karl's approval: 'overrides the 18:00 pause tonight'); selftest 60/0; backup .before-night; re-review + mock running.
- 23:19 the 2B window rule's re-review CLEAN (narrowed to KARL_NIGHT_1119 only); mock 74/74 on the final version (the run that straddled the change failed, not counted); new .ready (rules 12febffafb55); gate0216s2b.service started 23:19 by hand; the driver's window check 23:20 'inside a window Karl opened'; the one-off 07:05 timer CANCELLED (stopped 23:21; the service still active).
- 23:25: the rr helper resumed: ONE fault-switch commit on r25-port0216-rr (STRATA_WINDOW_FAULT=norollback [/depth], diag only, refused without a replay), rebuild engine-r25p0216rr (PORT_COMMITS=42, after 2B's gap), the fixtures-gate design under rule (c) incl. the premise check and FXbroken. No sub-helpers.
- 23:35 (desk, the fork hunt): the fork's code path and args are identical in both ports; upstream's verify.cpp changes 0213->0216 are opt-in batch-slot work; the head read's third call site (:2643, xn_ scratch) is the Q8 branch, which returns before the fork. Next: an empirical KL gap work/r25/kldiag2-1119/gap-kldiag2.sh (made by make_kldiag2.py from the reviewed gap-kldiag.sh; window = gate 2B's rules): P2F (fork on, v2 on) and P2FN (fork on, v2 off = the control). Dry run ok (refusals = 2B running). Review after the rr helper (one helper at a time), with the rr commits.

## CHECKPOINT 11-20 00:15: gate 2B DONE
- 23:19-00:10, 8080 down 48 min, kcheck ok, daily back. Decode P2 SLOWER at every slope (-3.25 / -3.02 / -2.66 % adjusted, raw -2.05 %); cold 16K/128K/200K at least as fast (+2.2 / +0.8 / +0.5 %); warm 16K/128K/200K P2 SLOWER (TTFT +4.6 / +3.3 / +5.4 %, 6-9 ms); short at least as fast; needles all right. Write-up results/r25/GATE-2B-RESULT-1120.md.
- So no switch proposal while the fork is off; the fork fix is the main item. Next: the rr build (running) -> one review of the rr commits + kldiag2 -> kldiag2 gap -> the fixtures gate.
- 00:25 fork hunt (desk), ruled out: the fork's code and its call arguments (identical in both ports); upstream's verify.cpp changes 0213->0216 (opt-in batch-slot runs); the head read's xn_ call (:2643) = the Q8 branch, returns before the fork; STRATA_HC_UPMIX (prompt path only); the scratch sizes (static_assert SC_FLOATS <= kGrForkScratchFloats, Min = 2x); the arena zeroing (cudaMemset(arena_, 0, ...) in both); the two token groups (grp 0 / 1, each its own slot). The fork relies on zeroed counters that its own last block resets: anything that writes grfk_ or aborts a launch mid-way would break it. Next: the empirical kldiag2 gap (fork on, v2 on / off).

## CHECKPOINT 11-20 00:30: the fault switch is in
- r25-port0216-rr head 635b3dcd9 (42 commits): STRATA_WINDOW_FAULT=norollback / depth at Verifier::commit's restored-row count (norollback = all T rows kept; depth = n_keep+1); refused outside serve / without a replay / unknown value; a start line + the record's H fault= key. engine-r25p0216rr 8e6c3208a4ed (rc 0; the 41-commit build kept in prev-41/); window_record_test + window_fault_test PASS. Design: results/r25/RR-PORT-0216.md sections 4-5.
- My calls (implementing rule (c), no loosening): the fixtures run at a fixed placement (ADAPT_FETCH=0, --pcie-frac 0, --adapt-swaps 0, --expert-cache 2500) so the premise is testable; the L lines go to %.9g (float round-trip: 'byte-identical' becomes exact; a 4th diag commit); the negative control = the twin comparison under the fault (FXf vs FXbroken must differ), not just FXbroken vs FX; FXdepth optional INFO. PARKED for Karl: counting CTL-vs-FO 'after' differences at natural rejections as FAIL (a rule addition) - reported as INFO / FLAG meanwhile.
- Now: the reviewer on kldiag2; then the kldiag2 gap; meanwhile the rr helper adds the %.9g commit (its build waits for the gap); then one review of the rr commits; then the fixtures gate.
- 00:24: kldiag2 review CLEAN WITH LOWS (LOWs fixed: stale text incl. the hold description; header: v2's math is bit-identical, so a P2F PASS means layout / ordering); .ready 49da25f4af96; unit kldiag2 started 00:23 (worst 57 min, inside Karl's open night). The rr helper: the %.9g commit (PORT_COMMITS=43, build after the gap) + the design with FXf REQUIRED (the twin under the fault must differ), FXbroken vs FX INFO, FXdepth INFO; CTL 'after' differences PARKED for Karl (FLAG + INFO).
- 00:45: kldiag2 DONE (00:23-00:42, 8080 down 19 min, kcheck ok): P2F (fork on, v2 on) = p215 byte for byte (FAIL +0.186); P2FN = p215 (control). The fork is broken on v0.2.16 regardless of the prompt kernels: deterministic. Desk ruled out: identical source + headers + compile flags, the Q8-image consumers, weight loading, the prompt loan (expert slots). gr_parity passes -> integration. Next for the fork: a diagnostic shadow switch (both reads, first divergence) on its own branch - after the fixtures gate (Karl's order). Write-up in results/r25/KLSTOCK-RESULT-1119.md.
- 00:52: rr head d00095dd4 (43 commits: + the %.9g L lines; engine-r25p0216rr 3fffe31e4979, both CPU tests PASS; design updated with FXf REQUIRED). One review of the four rr commits + the design running.
- 01:05: the rr review: the four commits CLEAN; the design 2 SHOULD + 3 LOW, all taken (my calls, none loosens rule (c)): a CTL later-window difference -> NOT DECIDED (Karl decides whether it becomes FAIL); NOT AVAILABLE without K=8 L lines + a full-row hash on every row; FXdepth as an FX+depth vs FXalt+depth pair (INFO); a per-row full-logit hash (5th diag commit); the fault compiled only under -DSTRATA_DIAG_FAULTS=ON set by build-r25p0216rr.sh only. Reviewer slip: a cd inside a subshell to run the CPU tests. The rr helper: the commit + rebuild, then the fixtures gate work/r25/gate-0216fx/ (machinery from 2B incl. KARL_NIGHT_1119 exactly).
- 01:35: rr commit 5 d35067a2b (X lines = full-row FNV-1a 64; the fault only under -DSTRATA_DIAG_FAULTS=ON set by build-r25p0216rr.sh; both test builds); engine-r25p0216rr e14b5649ca2b; 3/3 CPU tests. The helper amended its own unpushed commit once (a test example letter) and deleted its own orphaned build copy. The fixtures gate work/r25/gate-0216fx/ written: fwfx selftest 25/0, rules 38/0, dry run 0, mock 55/55; ~22 min with 8080 down, worst 45. Under review (incl. whether the twin comparison covers every committed token + L + X line).
- 01:55: the fixtures review NOT CLEAN (0 MUST, 1 SHOULD, 4 LOW; no false PASS; commit 5 clean). SHOULD: a leak at a natural rejection whose next window is also changed was labelled 'coupling' -> NOT DECIDED (premise) hid it -> fix: in-window only after an unchanged window, else 'ambiguous' = a leak (ctl: NOT DECIDED (CTL) + FLAG; fx: NOT DECIDED). LOWs: g required in rows_, the masked rows must differ, break after a skipped required arm, WORST_OVER 13 -> ~17. Sent to the gate's builder.
- 02:00: the fixtures fixes done by 01:49 (rules 40/0, fwfx 29/0, mock 57/57, dry run 0; driver de9245cc7165, rules e3bc1cca364f, fwfx b80a85fe3387); a changes-only re-review running. Tonight: the starter's first check by 06:06.
- 01:52: the fixtures re-review CLEAN WITH LOWS (1 optional LOW, efficiency only: not taken); .ready written; unit gate0216fx started 01:52 (expected ~22 min with 8080 down, worst 49). 8080 was idle-stopped (on-demand), normal.
- 01:55: one helper builds gate 2C (work/r25/gate-0216s2c/, maybe split 2C-serve / 2C-shapes) from GATE-2C-PLAN-1120.md; it may start only the shape prep builds (nogap-run, one at a time); the window rule verbatim from 2B.
- 02:15: the fixtures gate's first run 01:52-01:54 = NOT AVAILABLE (RECL refused, 8080 down 1 min, kcheck ok): a GATE TOOLING BUG - r24's argv check wants [exe, --serve, *args] in the config's order, but the server puts user_args (P2's --kv-resident 32768) LAST (strata_control/user_args.py merge; 2A / 2B's reviewed envcheck knows this). Fixed: served_args() = the server's merge, used by envchk_problems and the start-line check; the selftest + the mock's fake engine use the server's order; 2 new selftest checks (42/0); the real RECL start now MATCHES. Backups .before-userargs. Mock re-running; then a changes-only re-review, a new .ready, the run.
- 02:06: the argv fix's re-review CLEAN WITH LOWS (served_args = merge() on 10 configs + 7 synthetic cases); its LOW fixed (list only); selftest 42/0; new .ready (rules 916d62d5af71); unit gate0216fx run 2 started 02:06.

## CHECKPOINT 11-20 02:30: fixtures gate run 2 = NOT DECIDED (premise) - PARKED for Karl
- 02:06-02:26, 8080 down 19 min, kcheck ok, daily back. All machinery PASS (7/7 fixtures, records, fidelity, same work, slots, rows with L+X, faults, FX vs FXrep byte-identical). The premise fails: in the first changed window row 0's logits change when only the rejected rows' tokens change (coupling) -> the exact twin cannot separate a rollback leak from batch coupling. Options for Karl in results/r25/GATE-FX-RESULT-1120.md: (1, recommended) isolate the coupling source with a short diagnostic gap and run rule (c) in a mode without it; (2) rule (b); (3) another exact construction.
- Next (Karl's order): gate 2C (the builder running), then 2D; the fork's shadow diagnostic beside.
- 03:20: gate 2C built as two gates (2C-serve work/r25/gate-0216s2c/: 47/0, mock 70/70; 2C-shapes work/r25/gate-0216s2s/: 56/0, mock 39/39; dry runs 0 refusals; shape prep 7/7 builds rc 0, READY.json 8b0fb54e513b). My answers: build v0.2.16's own reader after the review (build-vision0216.sh); keep the jan tool-recovery shape (gap 16's precedent; tool definitions, not chats/research; nothing printed); the night window is Karl's (runs that cannot end by 07:00 wait for Friday's window). PARKED for Karl: the shapes' cleanup (models/q4geo 28 GB + ~4.5 GB build trees). One review of both gates + the vision build running.
- 03:35: the 2C review: 2C-serve CLEAN WITH LOWS (3), 2C-shapes NOT CLEAN (2 SHOULD: a deadline cut read as FAIL; the disk floor 5 GB, not 100), build-vision0216.sh CLEAN WITH LOWS (1). Fixes sent to the 2C builder (SHOULDs + serve LOW 1 (FAIL only for a well-formed strict call left as text) + LOW 2 (seeded pictures) + the build LOW); then it starts the vision build (one unit, nogap-run). Then a changes-only re-review, .ready, 2C-serve, then 2C-shapes.
- 03:50: the 2C fixes done (2C-serve 50/0 + clients 14/0, 8/0, mock 71; 2C-shapes 59/0, mock 42; dry runs 0); v0.2.16's own reader built: engine-r25p0216vision/strata-vision 5f99ff778671 (unit build-vision0216, rc 0). A changes-only re-review running.
- 04:00: the 2C re-review: both gates NOT CLEAN (1 SHOULD each: shapes - a cut dropped real FAILs that finished before it; serve - STRICT_RE narrower than the server's strict_walk, so MALFORMED could hide a strict call left as text), build CLEAN. Fixes with the 2C builder (judge finished entries; classify with the port tree's own frontend parser + the stop-turn condition).
- 04:15: the 2C second fixes done (shapes: finished entries judged, cut_parity INFO; serve: the arm tree's own OutputParser + finish(reason), LOST = FAIL; serve 56/0 + 17/0, mock 72; shapes 60/0, mock 43; dry runs 0). Accepted deviation: a strict call + trailing prose = FAIL (both trees' parsers make it a call on a stop finish; the port's own test says so) - my 'INFO' instruction was wrong. Third (changes-only) review running.
- 03:58: 2C third pass CLEAN (shapes) / CLEAN WITH LOWS (serve; 1 LOW: thinking-block calls not probed, coverage only, noted); 2C-serve .ready written; unit gate0216s2c started 03:58 (expected ~22 min with 8080 down, worst 60). 2C-shapes after it (its starter started once 2C-serve ends; worst 95 -> if it cannot end by 07:00 it waits for Friday's window).

## CHECKPOINT 11-20 04:50: 2C-serve run 1 DONE (FAIL tool calls; 4 parts NOT DECIDED), 2C-shapes running
- 2C-serve 03:58-04:28 (8080 down 14 min, kcheck ok): SERVE SUITE + FENCE4 PASS; guard / pins / launcher PASS on TP; pic_cpu PASS (own reader 1.86 s v mtmd 6.2 s per picture, cosine 0.9997). FAIL: toolcalls (port 1 LOST? v daily 0 of 54: opencode o-write-test, markup at the thinking's end, no answer) + undecl_TP (a PROBE BUG: /metrics is JSON on both servers, Prometheus = /metrics/prometheus; behaviour right: 6/6 undeclared out, 4/4 declared). NOT DECIDED: SP left out by a GATE BUG (confirm_client rc=1 on missing ids; SP = P2 as written, no STRATA_DEBUG) - keep / guard / pictures had answered.
- Fixes with the 2C builder (no rule loosening; an INFO-only repeat of LOST cases x4 per arm). 2C-shapes started 04:30 (unit gate0216s2s).
- 05:00: 2C-serve run-1 fixes done (rules 62/0, serve_client 22/0, mock 78/78, dry run 0): SP rc 0/1 allowed + a required main_SP check; metrics() -> /metrics/prometheus; toolcalls unchanged + an INFO-only repeat (TB / TP ends + an extra TR start). My decision: a kernel error during TR still stops the gap (the safety rule for every start). A changes-only re-review running; then 2C-serve run 2 after 2C-shapes ends.
- 05:10: the 2C-serve run-1 re-review NOT CLEAN (1 SHOULD: the INFO repeat inside TB / TP could time out TP -> NOT DECIDED; 1 LOW: its requests land in TP's log slices) -> my decision: the repeat runs only in two separate INFO starts TRB (daily) / TRP (port) after SV; TB / TP back to run 1's form. Sent to the 2C builder. (The reviewer started a dry run that waited on nogap-run during the shapes gap and stopped it before anything started.)
- 05:25: the repeat moved to INFO starts TRB / TRP (TB / TP = run 1's form; rules 63/0, mock 78/78; dry run after the shapes gap); a changes-only re-review running.
- 05:05: 2C-serve rr4 re-review CLEAN; new .ready (driver 836f1fdf0d83, rules a2fa11f03225); its starter started (unit gate0216s2c, run 2): waits for the shapes gap, then runs when its worst case fits a window (tonight's or Friday's from 07:00).
- 05:10: one helper builds gate 2D (work/r25/gate-0216s2d/: arms P2 / PD (KV host DMA) / PK (KV prefetch), each alone against P2: exactness (exact7 vs 2A's e7ref + long40 + bytes vs p216) + cold 128K / 200K (+ decode if the switch touches it); split 2D-1 / 2D-2 if > ~100 min; window rule verbatim; no .ready).

## CHECKPOINT 11-20 05:45: 2C-shapes DONE
- 04:30-05:32, 8080 down 60 min, kcheck ok: FAIL (q4_mid, q4_big) on prefill_fused_iq_test_q2n only = upstream's own no-MMQ ceiling in timing_part (stock :485); the kernel matches its int8 model to 5e-7; our commits do not touch that path -> most likely upstream's threshold at the synthetic q4 shapes (confirm on stock v0.2.16 at q4_mid: one CPU build + ~1 min GPU). q4_deep NOT DECIDED (1 entry cut). Every shape loads + answers. Write-up results/r25/GATE-2C-SHAPES-RESULT-1120.md. Slip: a 'cd /dev/null' inside a subshell (failed, harmless).
- 06:10: gate 2D built (work/r25/gate-0216s2d/, split 2D-1 PD / 2D-2 PK; rules 61/0, mock 85/85; dry runs ok apart from the window): both switches move bytes only -> pass rule byte-identical; long40 blind to both (pf_yardstick drops --kv-resident) -> exactness on exact7's x-32k / x-112k + cold needles; decode not read by either. My calls: strict 'faster' (both measures, both sizes); 4 v 4 starts (resolution for ~1.4 %); the combination + 16K / warm / short go to the final served-config comparison. Then one review.
- 06:50: 2D at 4 v 4 (16 cold starts a gap; ~40 min expected, worst 90; start by 16:20); the re-run mock caught a real driver bug (the start-line loop skipped pass 4) - fixed; rules 61/0, mock 85/85. One review running.
- 06:58: the 2D review CLEAN WITH LOWS (3 LOW as notes: exact7 outputs + needles are the exactness basis; the K8V4 hybrid branch ignores DMA (P2 int8); stale host bytes past a chunk's end never read). .ready for d1 and d2 written. Their starters: d1 after 2C-serve's gap has opened (waits for no gap); d2 after d1.

## Karl 11-20 ~07:00: v0.2.17 is out (engines 0.1.63) - the plan
1. Finish the gate in flight (2C-serve run 2, armed for 07:03), then report last night's results as usual. 2D-1 HELD (its waiter stopped 06:58): 2D runs on the rebased engine.
2. Rebase the port onto v0.2.17 at the next clean checkpoint (after 2C-serve run 2), every new upstream default pinned off; re-run the cheap identity checks (exact7 vs stock v0.2.17, self-repeat) so the stage-2 results carry over; tell Karl if anything does not carry over.
3. 2D additions after KV host DMA + KV prefetch, one at a time, each bit-exact on our setup: L2_PF, Q80_ROWS1, EXP_MODE=8, POOL_DEP, then the link-aware CPU prompt share (VNNI rows); time a cold daily start before / after the load-time conversion (#5800). ADAPT_FETCH=2 is upstream's default on sm_120 <= 16 GiB for one-card runs only: our helper-aware patch stays. (STAGE2-PLAN-1119.md 2D item 3.)
4. Qwen4 kit: STRATA_ROUTE_WIN (#3476) - the native router is 512 x 10 only; check Qwen4's router shape on day one (PORT-V0210-PLAN.md, the 11-20 additions).
- 07:00: one helper rebases the port onto v0.2.17 (branch r26-port0217, worktree strata-r26p0217; every new default pinned off in results/r26/port0217/r26-port0217-s2.json; builds via nogap-run: engine-r26p0217s2, engine-v0217stock, the tests tree; CPU checks; the identity gap work/r26/gate-0217id/ prepared, not run; note results/r26/REBASE-0217.md).

## Karl 11-20 ~07:05: answers to the parked items + the order
1. Fixtures: isolate the coupling source first, then pick the rule.
2. Natural-rejection leaks: FAIL if rejected work reaches MODEL state (recurrent / GDN state, KV, PLE history, logits or sampling); if it only changes cache or placement state (only rounding can move), it is rounding-level and judged with the divergence rule. Report which kind ours are (after the isolation: run 2's difference is in-window at row 0, coupling, not yet a leak of either kind).
3. q2n: confirm on stock v0.2.16, and on v0.2.17 once rebased.
4. The shapes: clean up only what cannot run on his cards; keep the configs and notes for the Qwen4 kit. All four q4 shapes (and their 4-layer builds) loaded and answered on his cards -> nothing qualifies; nothing removed.
- The fork's shadow diagnostic: go ahead beside the gates.
- v0.2.17: today's queued gates (2C-serve, 2D-1, 2D-2) finish on v0.2.16 first, then the rebase + the identity checks. Done: 2D-1 / 2D-2 re-armed behind 2C-serve (one waiter: d1's starter when 2C-serve's gap opens, d2's when d1's gap opens); the rebase helper told to start no build until the gates are done.
- 07:10: 2C-serve run 2 REFUSED (hard, exit 6, a critical alert to Karl at 07:02): the rules selftest failed - its new run-1 case read results/r25/gate-0216s2c/, which the driver had moved to gate-0216s2c-prev-1120-053252 at the 05:32 try. Fix: run 1's two files frozen in work/r25/gate-0216s2c/fixtures/run1/, RUN1 -> that folder (1 line; backup .before-fixture); selftest 63/0. Quick re-review, then a new .ready and restart; the 2D waiter still waits for 2C-serve's gap.
- 07:06: the fix review CLEAN; new .ready (rules 983d8c6bab95); unit gate0216s2c reset-failed and started again (run 2).

## CHECKPOINT 11-20 07:40: 2C-serve run 2 = PASS IN EVERY PART
- 07:05-07:36, 8080 down 15 min, kcheck ok. Tool calls 0 lost / 2 spurious (daily 0 / 5); undeclared live 6/6 +6; guard, pins, keep=1, pictures (own reader 1.82 s v mtmd 6.25 s, exact) PASS. Write-up results/r25/GATE-2C-SERVE-RESULT-1120.md.
- 2D-1's starter (started 07:21 by the waiter) is starting its driver now (07:36); 2D-2 follows.

## CHECKPOINT 11-20 08:10: the v0.2.17 rebase's desk part is DONE (builds held)
- r26-port0217 (worktree strata-r26p0217) = v0.2.17 12d491da4 + 39 commits, head 351f41343; 3 adjacency conflicts kept both sides; 3 re-fits (the #879 line, ADAPT_FETCH's helper rule vs upstream's one-card default, the strict undeclared rule: the clean pick carried call_end's old +len(PARAM_END), replaced by close_len() (#5756) - the clean-merge trap a 5th time; + a #5883 hold; new test 49/0). rerere off for that worktree.
- Pins (results/r26/port0217/r26-port0217-s2.json 47886f3a099f): L2_PF=0, Q80_ROWS1=0, EXP_MODE=0, POOL_DEP=0, PREFILL_CPU_SHARE_AUTO=0, SPLIT_CPU_SHARE=0, NO_KQ512=1, --short-read 64 (v0.2.17: 16 on sm_120). #5800 is NOT in our engine (strata-split only): Karl's cold-start timing does not apply.
- Not carrying over: 2C-serve needs a re-run (parser +~20 recoveries, our rule re-fitted, #6120); the known CPU failures may change (check_cuda_spills_unit fixed upstream -> removed per Karl's rule; a changed cuda_spill_guard list = a rule change for Karl); the rr branch + the q4 shapes not rebased.
- My calls: keep the ADAPT_FETCH re-fit (no change on this PC). For Karl: #6120's behaviour (a repeated undeclared call keeps going out as a call), and any KNOWN_CPU_FAILS change beyond removals. The identity gate work/r26/gate-0217id/ (rules 37/0, client 8/0, mock 71/71; ~31 min, worst 70) waits for the builds.
- Helper slips: a stray cd /dev/null; a read-only git stash list; its mock ran directly (not via nogap-run) during 2D-1's gap (load ~2.5 / 32).
- Next helper (08:10): the fork's shadow switch (branch r25-port0216-fk, -DSTRATA_DIAG_SHADOW=ON) + the q2n check on a stock v0.2.16 q4_mid test build; one diagnostic gap prepared (work/r25/gate-0216fk/).
- 08:17: 2D-1 DONE (07:39-08:16, 8080 down 37 min, kcheck ok): PD (KV host DMA) EXACT (exact7 7/7 vs 2A's ref; long40 0/40 differ; kl2/kl3 PASS) but WITHIN NOISE at 128K (+0.40 %) and 200K (+0.39 %) -> NOT ADOPTABLE. 2D-2 (KV prefetch) started.

## Karl 11-20 ~08:30: the rebase questions
- ADAPT_FETCH: keep our re-fit (upstream's one-card default stays off beside helper cards; our helper-aware rule applies when the config sets it).
- #6120: accepted (a repeated undeclared call going out as a call fits the strict rule; the clients' own step caps stop a loop).
- Known CPU failures: take check_cuda_spills_unit OFF the list for v0.2.17 (fixed upstream); if cuda_spill_guard's violation list changes, FLAG it to Karl as a rule change (do not update the list).
- #5800's faster load is not in our engine: its cold-start timing is DROPPED.
- 08:58: 2D-2 DONE (08:20-08:57, 8080 down 37 min, kcheck ok): PK (KV prefetch) EXACT (exact7 7/7; long40 bytes 0/40) but WITHIN NOISE at 128K (+0.37 %) / 200K (+0.46 %) -> NOT ADOPTABLE. Today's v0.2.16 gates (2C-serve, 2D-1, 2D-2) are finished; the rebase builds next (started by me, one at a time behind the fork helper's builds).
- 09:00: a chain of the three v0.2.17 builds started by me (build-r26p0217 engine -> build-v0217stock all -> build-r26p0217t tests), each only when no build-* unit has been active for a minute (the fork helper's build-r25p0216fk is running; its stock q4_mid test build follows). After them: the CPU checks (patch_guard_test, the CPU ctest vs KNOWN_CPU_FAILS minus check_cuda_spills_unit) and the identity dry run.
- 09:40: the fork shadow diag prepared (branch r25-port0216-fk d49d1db82, engine-r25p0216fk 5f8920b44ec2; CPU tests 62/0 x2, ctest 152/7/2 (the known two); stock v0.2.16 q4_mid test build 6c886052c7cb; gap work/r25/gate-0216fk/, ~17 min, worst 54; dry run 0 refusals). Helper hunch: grfk_ sits right after xn_ - an overrun of xn_ (batched PLE keys) would land on the fork's counters; the shadow's CTR checks would name it. Helper slips: 2 amends of its own unpushed commit; a temp file briefly inside the fk worktree (moved out, never committed). One review running.
- 10:00: the fk review CLEAN WITH LOWS; LOW 1 (NOT COVERED on 0 reads) + LOW 3 (what a LOOK means) fixed (backup .before-lows); LOW 2 (an xn_/grfk_ canary) not taken (a rebuild). .ready 64e3f336419c. A waiter starts gate0216fk after the three v0.2.17 builds end (its starter alerts on a refusal, so it must not meet a build).

## CHECKPOINT 11-20 10:15: the fork diagnostic gap DONE
- 09:59-10:09, 8080 down ~10 min, kcheck ok. The shadow: NO DIVERGENCE in 3,880 fork reads (max rel 1.25e-06; counters 0 before / after; FK = P2F byte for byte) -> the fork is ROUNDING-LEVEL on v0.2.16; kernel_rule3's NLL fails on high-NLL rows (+6.62 nats spread over ~6 rows with NLL 7-14 for every build; the fork's KL to ref is LOWER than stock's). q2n: stock v0.2.16 FAILS the same way -> upstream's threshold. For Karl: the NLL rule (a keep / b add a long-text NLL check / c other). KLSTOCK-RESULT-1119.md updated.
- 10:15: v0.2.17 CPU checks: patch_guard_test PASS (7/0); ctest 169/7/2 of 178 - cuda_spill_guard with the IDENTICAL 7 violations as recorded (no rule change), check_cuda_spills_unit now PASSES (removed per Karl), no_mmq_symbols failed by a cuobjdump timeout (nogap-run froze the run during the fork gap) -> re-run going (unit cpu-r26p0217-mmq). The identity gate's dry run 0 refusals; one review of the rebase + the gate running. Slip: a stray 'cd /dev/null' in the re-run command (failed, harmless).

## Karl 11-20 ~10:30: the fork text rule (b) + KV DMA / prefetch not adopted
- (b): add the long-text NLL check (text NLL over the base, across thousands of tokens); the fork back on if that and every other rule pass. Conditions: CALIBRATE first (stock v0.2.17 and today's daily must pass the same check against the same reference); make it the rule for EVERY future change; keep the per-row KL figures (kernel_rule2/3) in reports as INFORMATION.
- KV host DMA and KV prefetch: not adopted (exact but within noise).
- PARKED, asked Karl the scale: his 11-05 analysis (BACKLOG G1, results/r23/nll-many/recompute/REPORT.md): whole-text SE 0.051-0.065 on 8 texts; SE <= 0.01 needs ~200 distinct 32K texts. The fork acts on the DECODE path, so the check must read through the decode windows (~400 tok/s: ~4-5 h per arm at G1 scale, ~6 arms). Options put to Karl: (1, recommended) ~40 texts x 8K through the decode windows, paired per-text differences, bound = 1.10 x the larger rounding reference's distance + 1.645 x the paired SE (~0.03 nats), calibrated (stock v0.2.17 + the daily must pass), rounding refs = STRATA_GR_V3=0 + one more known rounding-level switch; (2) full G1 (~200 x 32K, days); (3) in between.
- 10:45: the rebase + identity gate review: branch / builds / CPU checks CLEAN (no new clean-merge trap; cuda_spill_guard identical; no_mmq_symbols re-run PASSED in 84 s), pins CLEAN WITH LOWS, identity gate NOT CLEAN (1 SHOULD: carry-over read NOT BYTE FOR BYTE when no comparison ran) -> three states (AS MEASURED / NOT BYTE FOR BYTE / NOT DECIDED), selftest 39/0; LOW (long40's --short-read = v0.2.17's default) noted. Mock + re-review running; then the .ready and the identity gap (~31 min, worst 70).
- 10:25: the identity gate's mock 71/71; .ready (rules 793da07b971c); unit gate0217id started.
- 10:30: one helper on the fixtures coupling isolation (Karl: isolate first): desk analysis of every row-to-row dependency in v0.2.16's verify window (class MODEL STATE vs CACHE / PLACEMENT per Karl's rule) + a diagnostic gap work/r25/gate-0216cp/ replaying FX / FXalt with one removing switch at a time (+ all at once); prepared, not run.

## CHECKPOINT 11-20 10:55: the v0.2.17 identity gate = IDENTITY PASS, CARRY-OVER AS MEASURED
- 10:25-10:51, 8080 down 24 min, kcheck ok: off = stock v0.2.17 7/7; repeat 7/7 (new e7ref.json); vs 2A's v0.2.16 ref 7/7; long40 0/40 differ from p216; kl2/kl3 PASS; v2 bits PASS both cards; start lines PASS. results/r26/IDENTITY-0217-RESULT-1120.md.
- Next on v0.2.17: 2C-serve re-run (parser changes); 2D's v0.2.17 items (L2_PF, Q80_ROWS1, EXP_MODE=8, POOL_DEP, then the prompt share) - decode defaults: exact7 + decode on the adjusted metric each; the long-text NLL check (scale with Karl); the fixtures (coupling isolation running).
- 11:15: the coupling gap prepared (work/r25/gate-0216cp/: selftest 56/0 (reproduces the KEPT finding on the stored records), mock 59/59, dry run 0; ~24 min, worst 53): suspects mt (CPU pool group-size rule #152: 1 row -> one-token dot, >= 2 -> multi-token kernels; PLACEMENT, the expected answer), old (GPU multi-entry kernels; PLACEMENT), att (QSA split attention), dec (batched dense launches) - att / dec = MODEL STATE suspected if alone. One review running. Helper slip: a stray 'cd /dev/null' (failed).
- 11:30: the coupling gap's review NOT CLEAN (1 MUST: the verdict judged only row 0 of the first changed window - a REMOVED pair that differs later (a rollback leak = FAIL, or a second source) would be hidden behind 'ISOLATED, rounding-level only'; 4 LOW) -> fixes with its builder (judge the whole replay; three-way line 1; selftest). CORRECTION: STRATA_IQ_MT_MIN=1 sends every group (a lone row included) to the multi-token kernels (row-independent per token), not to the one-token dot - I told Karl it backwards at 11:20.
- 11:50: the coupling gap's re-review NOT CLEAN (1 SHOULD: mt clean + ALL differing later still read a plain ISOLATED) -> line 1 flag + FLAG all-later + a selftest (60/0; backup .before-rr); LOW 1 (twin identical key) not taken (cannot occur within one gap's frozen rules). Quick re-check + mock running; then .ready and the gap.
- 11:47: the coupling gap's .ready (rules 08c0701ecf83); unit gate0216cp started (~24 min, worst 53).
- 12:00: one helper builds the v0.2.17 gates: 2C-serve retargeted (work/r26/gate-0217s2c/) and 2D's v0.2.17 items (work/r26/gate-0217s2d/: L2_PF / Q80_ROWS1 / EXP_MODE=8 / POOL_DEP each alone vs P2: exact7 7/7 vs the rebased e7ref + decode 4v4 adjusted; then the prompt-share rule: short rows + cold 16K), split into one gap per item.

## CHECKPOINT 11-20 12:15: the coupling gap = COUPLING ISOLATED: mt (CPU pool group-size rule #152), PLACEMENT
- 11:49-12:12, 8080 down 23 min, kcheck ok, no FLAG. mt pair + ALL identical over all 5,606 rows; old / att / dec KEPT; FX0 = stored FX bit for bit. Karl's class: PLACEMENT -> rounding-level (divergence rule). With mt the exact twin is identical over the whole replay (no rollback leak visible). INFO: 'NON-DETERMINISM' label on bits_mt is a mislabel (mt changes all CPU arithmetic). results/r25/GATE-CP-RESULT-1120.md. Proposal to Karl: rule (c) in the mt mode (fixtures re-run with IQ_MT_MIN=1 + CTL twin + broken variant must FAIL); the rr branch needs rebasing onto v0.2.17 before the switch.
- 12:25: the v0.2.17 gates built (work/r26/gate-0217s2c/: 74/0 + 28/0 + 8/0, mock 82/82, dry 0; work/r26/gate-0217s2d/ v1-v5: 55/0, mock 89/89; note results/r26/GATE-0217-2C-2D.md); reader reused (engine-r25p0216vision: input diff empty 0216 -> 0217). Review sent (2C first). Parked for Karl: v5's rule (the prompt share is likely not bit-exact -> not adoptable under the bit-exact rule; run for numbers?). Kept strict: the decode FASTER rule; Q80_ROWS1 runs (Karl listed it).
- 13:00: 2C-serve v0.2.17 review CLEAN WITH LOWS (run as built; LOW 1 undrep exact-argument count, LOW 2 shapes label); .ready (rules c30f0bb83316); unit gate0217s2c started (~30 min before + ~23 gap, worst 60).

## Karl 11-20 ~13:05: decisions
- Fixtures: (c) exact with STRATA_IQ_MT_MIN=1 for the test only (served keeps upstream's rule); rebase rr onto v0.2.17 first, run once there; all three must hold (changed-rejected-rows twin identical, natural-rejection twin identical, broken variant FAILS).
- Long-text NLL check: ~100K forced tokens across >= 20 documents of mixed kinds (code, agent transcripts, prose, research); mean NLL per token against the same reference, bootstrap interval by document. Calibrate on stock v0.2.17 and today's daily first: the port passes if its difference from the reference is no larger than the larger of those two builds' own differences (within the interval), and no single document stands out beyond them. (Earlier: the rule for every future change; per-row KL as INFO.)
- Later, off the critical path: price STRATA_IQ_MT_MIN=1 for the served daily (repeatability if free) -> backlog.
- 13:09: rr rebased onto v0.2.17: branch r26-port0217-rr (worktree strata-r26p0217rr) = 351f41343 + 5 cherry-picks (535566353, d34eeda6e, 8adbedeed (include conflict: both lines kept), 3e27ae329, 06e22fbfc), head 06e22fbfc; range-diff identical but the include context; build script results/r26/port/build-r26p0217rr.sh (from r25's: names only + the SOURCE text). Build after 2C-serve ends (engine + window tests + wrtest).
- 13:10: 2D-v17 review CLEAN WITH LOWS (all five parts; LOWs: v2-v4 print no engage line (EXACT = exact on the paths touched); v5 line 3 label; v5 share drawn per run; note caveat: the sm_120 table never applies here (mixed cc 8.9 / 12.0, and STRATA_DEFAULTS=026) - v1-v3 price upstream's sm_120 picks, v4 / v5 apply here; NOT COVERED: NO_KQ512, SPLIT_CPU_SHARE, --short-read 64 vs 16). Runs as built after the rr build. rr rebase review sent; one helper on the fixtures gate r26 retarget (work/r26/gate-0217fx/, IQ_MT_MIN=1 every arm, Karl's three conditions).
- 13:13: rr rebase review CLEAN WITH LOWS, no clean-merge trap: the serve request region differs from the v0.2.16 rr tree in one fprintf only (the chat-cache line); v0.2.17's generate.cpp changes are outside it (start-up, batch / pipelined paths the record refuses, CLI); Verifier::commit / capture_commit untouched, so the fault hits the rollback v0.2.17 runs; copy_logits unchanged; the fault only under DIAG_FAULTS=ON; no rr commit on r26-port0217; IQ_MT_MIN unchanged (native_expert.cpp: KQ512 rows (pinned off by NO_KQ512=1) + prefetch hints only). LOW 1: comments name the r25 side only.
- 13:45: 2C-serve v0.2.17 (13:00-13:33, 8080 down 17 min, kcheck ok) = FAIL (tool calls): port 1 lost / 3 spurious vs daily 0 / 2 (54 each). Everything else PASS: serve suite 2,144 / 0 (26 skipped), fence4, undecl_TP 5/6 (1 no call), undrep_TP 6/6 (#6120 live), undrep_case, guard, pins, keep=1, cont 4/0, pictures (own 1.81 s vs mtmd 6.18 s; FLAG: log lines 3/6 + 3/6 own vs 3/6 + 4/6 mtmd -> Karl). The lost case o-write-test r0 = BYTE-IDENTICAL reasoning to v0.2.16 run 1's lost (ends inside a drafted test string with literal tool-call markup '<tool_call>function / <parameter=path> ... </parameter>', then stop, calls [], content ''); INFO repeats TRB / TRP OK 4/4 both. Deterministic at that state, so not plain chance -> desk investigation (reviewer, pure parser imports): what ended the turn; would the daily's / stock v0.2.17's parser do the same.
- 13:36: 2D-v17 v1 (L2_PF) .ready + starter gate0217s2d-v1 (waits for the rr build).
- 13:37: SLIP (mine): started gate0217s2d-v1 while build-r26p0217rr ran - the starter's BUILD_UNITS list does not name it, so it went ahead; stopped at 13:37:16 during the driver's pre-gap file checks (no gap opened, no server started, 8080 untouched and healthy, no leftover process). v1 restarts after the build.
- 13:40: engine-r26p0217rr dc9a58817ebb built (13:34-13:40; wrtest 3/3). 2D-v17 v1 restarted (unit gate0217s2d-v1).
- 13:52: the fixtures gate for v0.2.17 built (work/r26/gate-0217fx/, generator 82 counted replacements + 6 blocks; rules 67/0, fwfx 32/0, mock 62/62, dry run 0 on dc9a58817ebb; ~18-22 min, worst 49; starter by 17:05). Verdict: line 1 test-only mode; lines 2-4 Karl's three conditions (FX vs FXalt; FO vs CTL (= RECL replay vs CTLalt); FXf vs FXbroken differ at lag 1). Kept: an ambiguous natural-rejection difference = FAIL; lag 1. Helper slip: pgrep -f with a self-matching pattern (read-only ps, nothing killed). Review queued after the lost investigation.
- 13:44: one helper on the long-text NLL gate (Karl's scale): phase 1 desk answers first (where the fork acts; a scoring path identical on stock v0.2.17 / the daily / the port; the reference and its cost; >= 20 docs ~100K tokens from our own or public text only, never Karl's research or chats; bootstrap by document; the per-document rule for Karl; positive + negative controls per the negative-control rule) -> results/r26/NLL-GATE-DESIGN.md; then work/r26/gate-nll/ if no blocker.
- 13:44: the lost call = a chance draw (reviewer, three parsers fed the recorded reasoning: port / daily / stock v0.2.17 identical, no call held; the model ended its turn in thinking; LOST? a client false positive -> NO CALL). Spurious = the same two unfenced prompts on both builds; pooled daily 7/108, port 5/108. 2C-serve FAIL stands under the rule; rule change proposals to Karl (results/r26/GATE-0217-2C-SERVE-RESULT-1120.md).
- 13:50: fixtures gate review CLEAN WITH LOWS (LOW 1: condition 2 could hold vacuously with 0 replaced rows) -> fixed in the generator (cond_state: identical + 0 masked = NOT JUDGED; selftest case; rules e1c76a0be148, backup .before-low1); selftest 68/0; mock re-running. Gap after 2D v1.
- 14:04: 2D-v17-1 (STRATA_L2_PF=1; 13:41-14:03, 8080 down 21 min, kcheck ok) = NOT ADOPTABLE - SLOWER AT DECODE: exact7 7/7 EXACT; adjusted -4.09 / -4.23 / -4.47 % (noise 1.77 / 1.38 / 1.07 %), raw -4.93 %, guards ok.

## Karl 11-20 ~14:10: decisions
- Tool-call rule: option 1. Confirm every LOST by replaying the reply through the arm's own parser; any confirmed lost call is a FAIL on its own. Spurious: one-sided (port not worse than the daily), pooled over runs, noting the unfenced-markup prompts produce them on both builds by design.
- --short-read: price it as 2D part v6: TTFT on short follow-ups (8-512 new tokens) at a long cached context, plus exactness.
- Pictures' log lines: wording -> fix the gate's parser; numbers -> the planned picture A/B. Answer: NUMBERS (digit misreads in the 18 px log pane on both readers: both 15:58 -> 15:08; the own reader also 01:32 -> 01:31, 98.8 -> 90.8 once, 03:08 -> 03:05, 82 -> 72 GB; the 26 px table exact on both) -> the picture A/B.
- 14:12: one helper (saves a gap today) on 2D v6 (--short-read: the arm drops P2's --short-read 64 -> v0.2.17's 16 on a 12.0 card; TTFT 8-512 new tokens at 16K / 128K cached; exactness on the changed path) then the 2C tool-call rule (parser-confirmed LOST; one-sided pooled spurious; a desk re-decide of today's run).
- 14:09: fixtures gate v0.2.17 .ready (rules e1c76a0be148) + unit gate0217fx started (~18-22 min, worst 49).

## Karl 11-20 ~14:15: the picture reader on the GPU (revisit 10-21)
- Ask: an arm in the port's picture gate: Strata's own reader on the 4060 Ti v the CPU: time to first word per screenshot (real ~1,000-token screenshots, cold), the VRAM taken from the helper's expert cache, decode on the adjusted metric; 'if still ~3-4 s per screenshot for 1-2 % decode, I'll likely take it'; propose default vs desktop-icon mode.
- Facts: v0.2.17's reader has STRATA_VISION_CUDA=ON (cuBLAS, --gpu); upstream: a CUDA context alone 0.4-0.7 GB = 150-260 expert slots. Today (2C-serve): own CPU reader 1.81 s encode / 3.45 s first word cold v mtmd 6.18 / 8.27 s (the 9-25 s = mtmd on the daily).
- Plan: arm SG (P2 + the CUDA reader pinned to the 4060 Ti) v SV (CPU): first word cold on ~8 generated GUI screenshots (~1,000 tokens; not captures of Karl's screen), helper slots / free VRAM with v without, decode 4 v 4 adjusted with the reader resident, answers. The helper cache is sized at start -> the cost is permanent if default; an icon mode = an 8080 restart. Next free helper; gap Monday unless Karl opens a window.

## Karl 11-20 ~14:20: the picture reader - decision
- DROP the GPU arm for now (no VRAM given up): the port's own CPU reader already gets a screenshot to ~3.5 s, as fast as the old GPU reader.
- Instead, in the picture A/B: the own CPU reader at ~1,000 and ~2,000 picture tokens; judge small-text accuracy (log-pane digits and other small UI text) against time to first word. Generated screenshots, not Karl's screen. Revisit the GPU reader only if the larger budget is too slow on the CPU.

## CHECKPOINT 11-20 14:32: FIXTURES PASS on v0.2.17 (rule (c) exact, test-only IQ_MT_MIN=1)
- 14:10-14:31, 8080 down 19 min, kcheck ok: (1) FX = FXalt 5,811 rows; (2) FO = CTL 4,617 rows / 644 natural rejections; (3) norollback FAILS at lag 1; determinism + row independence hold. results/r26/GATE-0217FX-RESULT-1120.md.
- 14:35: SLIP (mine): the v6 brief had the helper implement v6 IN the live 2D gate while v2-v5 must still run from it - the rules / driver / maker / starter shas changed (c78169897ee3 etc.); caught at v2's .ready (removed before any start). The helper is asked to move v6 to work/r26/gate-0217s2d-v6stage/ and restore the reviewed files from its .before-v6 copies (they match the reviewed shas); v2 starts only after the shas are verified.
- 14:34: live 2D files verified at the reviewed shas (v1 ran before the helper's edits 14:24-14:33: valid). v2 (Q80_ROWS1) .ready + unit gate0217s2d-v2 started.

## Karl 11-20 ~14:40: the helper measurement, brought forward
- One short gap on the daily (independent of the port): arms 4 v 4 adjusted: H (the daily, full helper: --expert-cache-device1 3300), HH (~half: 1650), H0 (no helper: the 5080 + CPU); decode each + the cache hit split (main / helper / PCIe / CPU). First free GPU slot after today's queue (today if it fits before 18:00, else first thing Monday), ahead of the remaining port gaps if needed.
- 14:43: one helper builds work/r26/gate-helper/ (from 2D-v17's decode machinery, copied; ready for review ~15:45; run after v5).
- 14:43: the NLL gate BUILT (helper): results/r26/NLL-GATE-DESIGN.md; work/r26/gate-nll/ (selftest 28/0, mock 19/19, dry runs right). The fork acts only in the decode windows (fused_gr_read_multi from verify.cpp / mtp.cpp); scoring = STRATA_LOGPOS with --short-read above the text (all four engines, no engine change); fixed form: the 5080 alone, every expert on the CPU pool. REF = P021n (same IQ3_S; no higher-precision copy feasible). Corpus 24 docs / 98,354 tokens (ours or public; scan clean). Bootstrap by document (10,000, within kinds); per-doc rule Bonferroni + tau (flagged). Controls POS = P2 + GR_V3=0, NEG = P2 + ROUTE_TAIL_SKIP=4. Two gaps: cal ~113 min (worst 170, start by 15:00), cand ~50 (worst 100). 10 open questions; KEY: circularity (the daily and REF both run the fork). Helper slips: two read-only cd.
- 14:47: the NLL gate's design questions to Karl (circularity rule = the fork's own paired effect CAND - P2 <= POS's GR_V3=0 effect; signed band; 95 % one-sided; per-doc Bonferroni + tau; REF P021n; NEG TAIL_SKIP=4; ST = P2 with our switches off; CPU-pool form, a pinned-GPU form later for GPU expert kernel changes). The NLL gate review sent (machinery / path / form / corpus / stats / controls; rule lines may change).
- 14:45: NLL gate review CLEAN WITH LOWS (scoring path identical on all four engines, rows never draft-dependent, the fixed form holds, the corpus off-limits-clean, stats as written, NEG acts on the CPU path, POS switches the read). LOWs: 1 POS's effect never shown in cal (P2 only in cand) -> require POS != P2 / measure P2 + POS beside CAND (fits Karl's circularity rule if taken); 2 the 35-min arm limit on an unmeasured speed; 3 bootstrap (n-1)/n spread; 4 cal must start by ~15:00 -> Monday. Fixes after Karl's rule answers (its builder).
- 14:57: 2D-v17-2 (Q80_ROWS1; 14:34-14:57, kcheck ok) = NOT ADOPTABLE - WITHIN NOISE (exact7 7/7; adjusted -0.08 / -0.11 / -0.16 %, noise 0.71 / 0.54 / 0.41 %). 14:57: v3 (EXP_MODE=8) started.
- 15:24: 2D-v17-3 (EXP_MODE=8; 14:58-15:24, kcheck ok) = NOT ADOPTABLE - SLOWER: exact7 7/7; adjusted -41.09 / -41.06 / -41.00 % (161.9 -> 95.4 tok/s), raw -40.7 %; width guard DIFFERS (+0.61 % v 0.47 %, moot). Mode 8 also covers the 4060 Ti helper (sm_89) - likely the cause; never on by default here (the sm_120 table needs all cards 12.0). 15:24: v4 (POOL_DEP) started.
- 15:32: 2D v6 (--short-read 16 v 64) built in work/r26/gate-0217s2d-v6stage/ (rules 80/0, sr_client 12/0, dry runs right, mock re-running; ~33 min, worst 61; branching follow-ups L = 8-512 at 16K / 128K; exactness = exact7 + first-token LP 6 decimals top 20). Review sent. Today after v5: the helper gap (Karl's priority); v6 -> Monday after a merge.
- 15:34: helper gate built (work/r26/gate-helper/: selftest 38/0, dry run right; mock run 1 cut by v4's gap). Mock run 2 started via nogap-run (waits for v4's gap). v5 HELD -> Monday, so the helper gap runs today (Karl: ahead of the remaining port gaps if needed); its review first in the queue (v6's review after).
- 15:46: helper gate review CLEAN WITH LOWS (H0 clean main + CPU; main / CPU exact, helper upper / PCIe lower bounds; 2B's decode method; safety verbatim; L1 line 3 wording; L2 start the helper's unit before v5's (v5 held anyway); L3 the unit name gatehelper; L4 mock first; L5 slopes from the helper arm). Reviewer SLIP: its selftest + generator compare ran under nice 19 but NOT via nogap-run during v4's gap (15:39:40-15:40:00, between P4's client end 15:39:08 and P5's server load from 15:39:44 - no measured window by the files; check v4's numbers). v6 review paused (interim: 16 confirmed; likely SHOULD: served P2 may not repeat its first-token LP -> NOT DECIDED; a frozen form would avoid it).
- 15:49: 2D-v17-4 (POOL_DEP; 15:25-15:48, kcheck ok) = NOT ADOPTABLE - WITHIN NOISE under the strict rule (exact7 7/7; adjusted +0.55 / +0.60 / +0.67 %, noise 0.59 / 0.42 / 0.52 % = within / BETTER / BETTER; the looser form holds, INFO; raw +0.80 %). The one stock enables on this PC -> Karl may adopt under the looser form. Starts normal around the reviewer's 15:39 slip (P4 161.78, P5 163.42 tok/s).
- 15:56: helper gate mock 72/72; .ready (rules 81b1f67490d0); unit gatehelper started (~33 min, worst 60).
- 15:57: the 2C tool-call rule (Karl 11-20) built in work/r26/gate-0217s2c-rulestage/ (rules 86/0, mock 85/85, dry run 0; live 2C untouched). Desk re-decide of today's v0.2.17 run (results/r26/gate-0217s2c/redecide-1120.txt 4c63876a32f5): 2C-SERVE PASS IN EVERY PART - the LOST? replays to NO CALL through TP's own parser; spurious pooled over 3 runs daily 10/162 v port 7/162, one-sided Fisher p 0.840 (per build INFO: v0.2.16 4/108 v 8/108; v0.2.17 3/54 v 2/54); every port spurious on the two unfenced prompts (daily 7, port 7). Power 54 % for a doubled rate, 95 % tripled. Open: jan-shape LOST cases not replayable (the client should record each request's tools). Review after v6's; then merge.
- 16:00: the picture A/B gate built (work/r26/gate-0217pic/: arms PM (mtmd 1000) / P1K (own 1000) / P2K (own 2000), 8 generated screenshots 12-26 px (S8 = the 26 px table control), first word cold / repeat, small-text CER, exact digits, budget_ok required; pic_ab 10/0, rules 15/0, mock 34/34, dry run 0; ~20 min, worst 55). Review queue: v6 (in progress) -> the 2C rule -> the picture A/B; all Monday. v5 today only if the helper gap ends by ~16:35.
- 16:02: v6 review NOT CLEAN (S1: per-length exactness on the served form ~always NOT DECIDED - P2 never repeats across starts (v1-v4's seeded six); fix = a frozen exactness set at 16K (FX freeze: P2 + expert-cache 2500, pcie-frac 0, adapt-swaps 0, ADAPT_FETCH=0; P2F x 2 + PRF x 2; a --short-read 0 negative control only if 24-64 equal), ~+7 min; LOWs: L1 exact7 says nothing for v6 (kept - Karl's call), L2 same-path cells, L5, L6 mock rerun) -> fix sent to its builder. Reviewer SLIP: two python3 -c JSON reads outside nogap-run during the helper gap (15:58, 15:59:45, < 0.1 s each).

## CHECKPOINT 11-20 16:28: the helper gate (on the daily)
- 15:56-16:27, 8080 down 29 min, kcheck ok: H 166.66 tok/s; HH (1,650) adjusted -5.09 / -5.14 / -5.24 %; H0 (none) -9.87 / -9.69 / -9.41 % - all SLOWER beyond noise. Split main / helper / PCIe / CPU: H 66.3 / 17.1 / 6.6 / 10.0; HH 69.8 / 9.0 / 8.2 / 13.0; H0 75.0 / 0 / 9.9 / 15.1 %. ~0.3 % decode per 100 helper slots (~0.16 % per 100 MiB). results/r26/GATE-HELPER-RESULT-1120.md.
- 16:28: v5 (the prompt share) .ready + unit gate0217s2d-v5 started (worst 70, must begin by 17:00).
- 16:30: the 2C rule review NOT CLEAN (S1 the LOST replay through the same parser is circular -> also replay through the daily's parser, a disagreement = NOT DECIDED for Karl; S2 pooling mixes builds + the runs repeat the same 54 seeded requests (not independent) -> Karl: pooled across builds or the judged build, Fisher v a paired per-item test; S3 the client change would copy jan's tool definitions from the deep-research tools folder into results -> names only; LOWs). None changes today's re-decide (PASS). Fixes queued with the builder after v6's; S2 to Karl.

## CHECKPOINT 11-20 16:55: 2D-v17 v5 + parts 1-5 summary
- v5 (the prompt share; 16:29-16:52, 8080 down 21 min, kcheck ok) = FAIL (lossless_X): exact7 3/7 (P2 7/7 ctl), the lossless-config check flags the unset share (expected for this arm; LOW: the plain word is NOT EXACT); short TTFT -1.86 % (noise 2.00 %), cold 16K +0.68 % (noise 1.00 %) - within noise. Summary results/r26/GATE-0217-2D-RESULT-1120.md: none adoptable under the strict rules; POOL_DEP (+0.6 %, exact; looser form holds) -> Karl. No more gaps today.
- 16:54: the picture A/B review CLEAN WITH LOWS (code-drawn pictures only, no capture path, 127.0.0.1 only; the budgets: 966 at 1000 / 1,947 at 2000 from the reader's code; 'cold' = first encode in a fresh server (the reader is resident); LOWs L1 insertions uncounted, L2 separators, L3 hex ids as one field, L4 the spread, L5 docstring) -> queued with the builder; runs Monday after the 2C rule merge.
- 17:11: builder done: (1) v6 S1 fix in staging (frozen set P2F / PRF / PNF at 16K; rules 101/0, mock 113/113; ~40 min, worst 69, start by ~16:41); (2) the 2C rule fixes (S1 daily-parser cross-check, S3 jan names only, L1 request_sha, L3, L6, L8; rules 92/0; re-decide still PASS IN EVERY PART, 6b767753c86d; paired per-request INFO: port-only 0 / daily-only 4 / both 3 of 54; S2 waits for Karl; 2C mock owed); (3) the picture LOWs (pic_ab 13 ok, rules 16/0, mock 34/34). v6 re-review now (until 17:55); the 2C rule and picture re-reviews Monday first.

## 11-20 18:35: Karl's evening window (until 00:45 Sat; GPU allowed; no parallel helpers; pace for usage)
- workwin.py set until 00:45 'Karl 11-20 18:35: evening window ...'; window_ok += KARL_EVENING_1120 (exact prefix) in 2B's rules, 2D live + v6stage + its merge preview, 2C live + rulestage + its merge preview (.before-eve copies); tested: 60 min ok, 400 refused; selftests 2B 61/0, 2D 101/0, 2C 92/0, NLL 28/0. Review (with v6's re-review) sent.
- 18:45: Karl's desk notes done: (a) concurrency PARKED for Flash-Next -> IDEAS-COVERED.md (backup/local-ai-setup/research/engine-speed-1117/, local only, .before-1120) + BACKLOG Z; (b) the GPU-busy check in the Qwen4 day-one kit (PORT-V0210-PLAN.md); (c) the helper value -> BACKLOG AA at normal priority (noting the 11-20 helper gap already ran: ~9.7 %).
- 18:39: the window change review CLEAN (all 7 copies the same 6-line edit, the window block hash a01eac3ad057 everywhere; accepts only this window, the run must end inside it). LOW: live 2D c64e -> 5f93b7018032, live 2C c30f -> cbd386b0a0f5, 2B 12fe -> 16b59b5eb6e4 (.ready files must name the new shas; the helper gate's base copy now differs). The NLL cal .ready (rules2b 16b59b5eb6e4) + unit gatenll-cal started 18:39 (~113 min, worst 170; a MEASUREMENT tonight, the decide re-derived after Karl's rule answers). v6 re-review resumed.
- 18:52: the NLL cal's REF arm at 60,578 of ~98,354 tokens after 11 min (~92 tok/s; the 35-min limit needs >= 47) -> ~18 min an arm; cal ends ~20:25.

## CHECKPOINT 11-20 20:10: NLL cal = CALIBRATED (by the gate's rules), with findings
- 18:40-20:07, 8080 down 85 min, kcheck ok. d vs REF: ST -0.0040, B 0.0000 (KL 0), POS -0.0080 PASS, NEG -0.0234 (KL 0.15, top-1 13 %) FAILS only via doc 13 (aggregate passes). Findings: mean NLL blind to NEG's loss (KL sees it); daily = REF here; fork-off builds score lower NLL than fork-on REF (circularity real). results/r26/NLL-CAL-RESULT-1120.md.
- v6 merge tests: selftest 101/0, sr_client OK, dry run 0 refusals; mock running. Reviews: 2C rule fixes CLEAN WITH LOWS (stale L8 shas: merged = 38bbf8fe892f after the window edit), picture LOWs CLEAN.
- 20:09: the 2C tool-call rule MERGED into live (rules 38bbf8fe892f, mock 1d771c492d4c) + the client work/r22/toolrecovery/toolrecovery_live.py 5605c490bba0 (.before-merge copies; all = the reviewed merged shas). Tests queued after v6's mock (unit mock-eve-2cpic): 2C selftest / client / dry / mock, pic selftest / dry.
- 20:31: 2C merge tests: selftest 92/0, client OK, dry 0, mock 85/85; pic selftest 16/0, dry 0. v6 .ready (rules edb436145bd5) + unit gate0217s2d-v6 started (~40 min, worst 69).
- 21:10: 2D-v17-6 (--short-read 16; 20:31-21:05, kcheck ok) = NOT DECIDED (exactness, follow-ups): TTFT 24/32 SLOWER (+13.9 / +5.0 % at 16K, +24.4 / +14.6 % at 128K), 48/64 BETTER (-13.5 / -25.2 %, -5.0 / -18.8 %), same-path 128 +8.5 % (noise control tripped); served LP NOT EXACT at every length incl. the same-path ones (P2 repeated itself) -> --short-read also changes the cold prompt's tail read; frozen set NOT DECIDED by a GATE BUG (L 8 never on plan: 15 of 16 rows). Not adoptable; a ~40 threshold would keep only the gains (new arm, not exact). results/r26/GATE-0217-2D-V6-RESULT-1120.md. Picture A/B started 21:08.
- 21:25: picture A/B (21:08-21:24, kcheck ok): own 1,000 2.48 s / CER 1.9 % / digits 936; own 2,000 5.96 s / CER 0.1 % / digits 1,028 of 1,036; mtmd 1,000 6.48 s / 1.2 % / 954. results/r26/PIC-AB-RESULT-1120.md.
- 21:25: the NLL cand .ready + unit gatenll-cand started (~50 min, worst 100; a measurement: ANCHOR, CAND, P2).

## CHECKPOINT 11-20 22:08: NLL cand = CAND PASS (measurement)
- 21:25-22:08, kcheck ok: CAND (fork on) = REF byte-identical (d 0, KL 0, 0 top-1 changes) -> the port + fork = the daily's arithmetic; P2 (fork off) = stock v0.2.17 (same KL 0.0132 / 3,750); the fork's paired effect +0.0040 (90 % -0.0016..+0.0095) = POS's size (-0.0040); ANCHOR identical. Under the proposed circularity rule the fork passes -> Karl.
- 22:15: GPU work stopped (clean): the daily serves and answered ('ready'); only the daily on the GPUs; kcheck ok. Status results/r26/EVENING-STATUS-1120.md. Weekend: paused unless Karl messages.

## Karl 11-21 (after EVENING-STATUS-1120): decisions - recorded; no GPU work this weekend, resume Monday 07:00
1. Fork: ON in the port (it equals the daily bit for bit and passes the long-text NLL rule). Add a KL CONDITION to the long-text rule: the candidate's mean per-token KL to the reference (document bootstrap) must sit inside the band of known rounding-level changes, and the lossy negative control must FAIL it. Add STRATA_IQ_MT_MIN=1 (kernel choice) as a SECOND rounding-level calibration point beside stock v0.2.17, so one comparison doesn't set the band alone. Run the fork through the KL condition once for the record (desk-only if the logits are stored); if it fails, report it, don't act on it.
2. Spurious tool calls: judge ONLY the build under test, with a paired per-request test against the daily (same requests and seeds). If it lacks power, add requests; don't pool across builds.
3. POOL_DEP: ADOPT in the port (exact, +0.6 % decode, upstream's default).
4. Picture budget: ~2,000 tokens.
5. --short-read: NOT adopted. A threshold-40 arm is parked until after the switch, judged then by the NLL + KL rule.
- The port's served config therefore becomes P3 = P2 + STRATA_GR_FORK=1 + STRATA_POOL_DEP=1 + vision max_tokens 2000 (to build Monday).

## 11-23 Monday (07:59 boot; kcheck ok; daily up)
- 08:00: step 1 DONE (desk): the fork through the KL condition for the record = PASS: REF=B=CAND and ST=P2 byte for byte; fork's own KL 0.0132 (90 % 0.0101-0.0165) = stock's distance; POS 0.0141; NEG 0.1517 fails ~10x above. results/r26/NLL-CAL-RESULT-1120.md (last section).
- 08:05: step 2: one builder on the NLL gate's KL condition (band_KL = max(ST, MT); NEG must fail it; MT = B + STRATA_IQ_MT_MIN=1 as the 2nd calibration point for the NLL and KL bands; a short part mt (ANCHOR + MT) + a desk redecide of cal + cand + mt).
- 08:12: step 4 DONE: P3 = results/r26/port0217/r26-port0217-p3.json (2fdbb4c05784), built by work/r26/p3/make_p3.py from P2: the ONLY changes env.STRATA_GR_FORK 0->1, env.STRATA_POOL_DEP 0->1, vision.exe -> engine-r25p0216vision/strata-vision (5f99ff778671), vision.max_tokens 1000->2000 (+ a comment); --short-read 64 kept. NOTE for the P3 gates: PINS3 has POOL_DEP=0 and the start-line checks want the fork off -> both flip for P3.
- 08:23: NLL KL condition built (rules a0ea87fd8433, driver 9e95811c1ab6; selftest 45/0, mock 24/24, dry mt 0; redecide dry (no MT) = NOT DECIDED, NLL numbers = 11-20 exactly). FINDING: with the KL band from ST alone, POS FAILS the KL condition (0.0141 v 0.0132, 5th pct +0.0003) -> calibration depends on MT's KL. Review sent; then part mt (~25 min).
- 08:24: step 3+5a: one builder on work/r26/gate-0217p3c/ (2C-serve on P3: PINS3 with POOL_DEP=1, the fork-on start lines, P3's own reader at 2000; spurious = this gap's paired per-request exact one-sided test v the daily, more must-not-call repeats for >= 80 % power on a doubled rate if the minutes allow; LOST rule as merged).
- 08:27: NLL KL review CLEAN WITH ONE SHOULD (cand needs a new cal under the new rules - later; reviewer SLIP: its --check run rewrote gap-gatenll.sh with the same bytes, sha unchanged). Part mt .ready + unit gatenll-mt started (~25 min, worst 75).
- 08:29: P3 review CLEAN WITH LOWS (the fork's env = the daily's apart from GR_FORK, already in P2; POOL_DEP=1 = 2D's PD; vision = the A/B's P2K). LOW fixed: P3's own log logs/engine-r26p0217-p3.log -> P3 re-made 70b7a1133538 (make_p3.py .before-log; check OK: GR_FORK, POOL_DEP, log, vision.exe, vision.max_tokens). The 2C-P3 builder told.

## Karl 11-23 ~09:00: Strata v0.2.18 / v0.2.19 / v0.2.20 out (engines 0.1.66)
- PART A = the 11-21 decisions (already recorded; being done).
- PART B: one upstream desk check today before the final speed comparison (no GPU, <= 3 h, no rebase) -> results/r26/UPSTREAM-0220-DESK-1123.md: B1 v0.2.20's long-prompt NaN fix (24K-45K: 65,535 grid overflow + 0/0 zero-amax quant) + NVFP4 + 0 %-acceptance fixes - port exposed = BLOCKER (smallest cherry-pick + a check before the final comparison; the daily exposed?); B2 #6560 multi-GPU race; B3 the v0.2.19 sm_120 additions, L2_PF opt-in (#6431), --prefill auto 8192 cap v our 16K chunks; B4 CPU kernels (VNNI ZMM IQ3_S / IQ4_XS, cold-expert dots, quantize_q8_K) v our formats; B5 431a26db v our 7 cuda_spill_guard violations; B6 overlap with our 39 commits; B7 a catch-up plan after the switch.
- PART C: then the port as planned (KL, sampled, Qwen4 shapes, final comparison on the exact served config), the switch proposal Tuesday unless B1 finds a blocker (report first).
- 08:39: one desk helper on PART B (B1 reported first, as an interim message); the 2C-P3 builder continues; part mt in its gap.
- 08:49: B1 (interim) = NOT A BLOCKER: v0.2.20's NaN fix (#6576 26123922c: fp4_tc quantize_act / moe_fp8_mxf_tc grid.x clamp 65535 + zero-amax / isfinite hardening 3d69a1d3b) touches kernels first added in v0.2.19 (NVFP4 / FP8 / dense fp4 / i8 TC paths) - absent from v0.2.17 / r26-port0217 and v0.2.8 / r23-adaptfetch; our native IQ prompt kernel uses blocks() (no clamp) and guards zero amax; 16K chunks cap launches at 16,384 rows; NVFP4 / 0 %-acceptance fixes act only on type-40 experts / EXP_MODE=8 (pinned 0) / inkling2's drafter. No cherry-pick. Insurance: cold long-prompt finite checks folded into the final comparison.
- 08:52: part mt (08:27-08:51, kcheck ok): MT measured (ANCHOR identical; acted at all 98,330 positions): KL 0.0133 (ST 0.0132), NLL d +0.0013. Under the KL condition as specified: NOT CALIBRATED - TOO TIGHT (POS 0.0141 fails v band 0.0133, 5th pct +0.0003); NEG 0.1517 fails; the fork 0.0132 inside. -> Karl: proposal 1.10 x the larger calibration point (the yardstick rule's tolerance).
- 09:02: PART B DONE (results/r26/UPSTREAM-0220-DESK-1123.md a681a720490f): B1 not a blocker; B2 #6560 n/a (needs pipeline windows / async adapt); B3 nothing self-enables here (mixed cards + DEFAULTS=026): price DEQUANT_SIDE / LFUSE / PLE_COMPACT+COPY_STREAM later (exact), QFUSE likely negative, CPU_SHARE_NT not exact (NLL rule), L2_PF opt-in = our -4.1 %, the 8192 cap only bare --prefill auto (our auto:16384 unchanged), v0.2.20 sets SM120_PERF=0 on mixed cards (#6423) -> a catch-up must pin SM120_PERF=1; B4 no CPU kernel reaches our pool (OWN_CPU_QUANT=OFF; upstream keeps OFF 'for two releases'); B5 431a26db unrelated to the 7 spill violations; B6 low overlap (7 hunks: ROUTER_Q8K, GR_FORK, ADAPT_FETCH, PREFILL_V2, server adjacency; MCP alias names re-fit for the strict rule); B7 rebase r27-port0220 after the switch ~4.5-6 days (new pins SM120_PERF=1, adapt 4/96/0.7, CACHE_PIN_FRAC=0), or price the existing knobs first ~1.5 days. Karl's questions: KNOWN_CPU_FAILS for new spill entries; rebase or knobs first; OWN_CPU_QUANT=ON this round.
- 09:02: second builder on P3's last gates (saves a day): work/r26/gate-0217p3s/ (sampled on P3) + work/r26/gate-0217p3f/ (the final comparison P3 v the daily, 2B's form + cold 24K / 32K / 45K finite-logits checks).
- 09:12: 2C-P3 gate built (work/r26/gate-0217p3c/: selftest 103/0, mock 93/93, dry 0; 150 pairs, power 51-66 % for a doubled rate; ~30 pre + ~40 gap, worst 60, start by 16:30) -> review. Karl's rule (add requests if it lacks power) -> a tool-call-only gate work/r26/gate-0217p3t/ (16 must-not x 10 more reps, a desk combine with p3c's pairs for the SAME build only) with its builder.
- 09:16: 2C-P3 review CLEAN WITH LOWS (L1 a cut start reads FAIL, conservative, accepted). .ready + unit gate0217p3c started (~30 pre + ~40 gap, worst 60).
- 09:29: the sampled gate on P3 built (work/r26/gate-0217p3s/: X = P3, fresh seeds 7400000 / 7500000 / 7600000, the daily's R1 / R2 live as 2A did; selftest 35/0, mock 57/57, dry 0; ~20 min, worst 65) -> review. Its builder continues with the final comparison gate.
- 09:31: the sampled gate review CLEAN; .ready written; it starts right after 2C-P3 ends (a waiter).
- 10:09: 2C-P3 (09:15-10:08, 8080 down 34 min, kcheck ok) = PASS IN EVERY PART: spurious 150 pairs 7 / 5 / 6 / 132, p 0.387 not worse (power 51-66 %); no LOST on the port; pictures at 2,000 in force (1,983 tokens), 13/13 rows, served first word 7.82 s; serve suite 2,144 / 0. results/r26/GATE-0217P3C-RESULT-1123.md. The sampled gate starts now (waiter).
- 10:12: the P3 tool-call power gate built (work/r26/gate-0217p3t/: 204 pairs; combined with p3c 354 pairs, power 94 %; the combine refuses any build / config / engine difference; selftest 100/0, mock 66/66, dry 0 + combine_pre PASS) -> review. Builder 1 -> the Qwen4 shape checks on v0.2.17 (work/r26/gate-0217sh/: the q4 builds + GEO_TESTS + smokes; q2n upstream's only if stock v0.2.17 fails identically; q4_deep's limit fixed; never qsa_rows_bench).
- 10:31: the sampled gate on P3 (10:08-10:30, kcheck ok) = PASS: D2(X, R1) 10.142 <= noise bound 11.345; start lines (fork ON) / lossless / lost answers PASS. results/r26/GATE-0217P3S-RESULT-1123.md.
- 10:32: p3t review CLEAN WITH LOWS (L1 checked by hand: the server tree clean at 351f41343, the client 5605c490bba0, both as in p3c); .ready + unit gate0217p3t started (~35 min, worst 60).
- 11:10: p3t (10:32-11:09, kcheck ok) = PASS IN EVERY PART: combined with p3c 354 pairs, port only 16 / daily only 13 / both 11, p 0.356 not worse, power 94 %; no confirmed LOST. Appended to results/r26/GATE-0217P3C-RESULT-1123.md.
- 11:16: the shape gate prepared (work/r26/gate-0217sh/: selftest 71/0, mock 53/53, dry runs right; q2n upstream's only if stock v0.2.17 fails identically line for line in the same gap; deadline 80 with per-row minimums; qsa_rows_bench excluded everywhere; 12 CPU build / prep steps ~60 min, ~6.2 GB; gap ~67 min, worst 115, start by 16:00) -> review (step 1 the build scripts first, then the gate).
- 11:22: shape gate step 1 review CLEAN WITH LOWS (the build / prep scripts safe; the synth models reused; one at a time covers the LOWs). The 12 build / prep steps started as a chain (unit sh0217-chain, one at a time, stops on a failure; log via journal).
- 12:52: the 12 shape build / prep steps ALL SUCCEEDED (11:22-12:10, one at a time). After the usage reset: the reviewer resumed (shape gate step 2), builder 2 resumed (the final comparison gate p3f).
- 12:55: shape gate step 2 review CLEAN WITH LOWS; .ready (sha256 5f285d20403e, rules fb39234c804c, p3 70b7a1133538, ready c5cede9932aa) + unit gate0217sh started (~70 min, worst ~98-115; q4_deep's --edge never fully timed - a cap = FAIL, watch).
- 12:57: the final comparison gate built (work/r26/gate-0217p3f/: B v P3 as served, 2B's form + cold 24K / 32K / 45K finite checks; split A (cold / warm / mid, ~35, worst 60) + B (short / decode, ~26, worst 55); client 44/0, rules 83/0, dry runs 0; mock 3 queued behind the shape gap) -> review. Plan: shapes -> A -> B today if the shape gap ends near its expected time.
- 13:58: the shape gap (12:54-13:57, 8080 down 61 min, kcheck ok) = 2C-SHAPES PASS at flash_next / q4_mid / q4_big / q4_deep: known fails only (gguf_geometry_test's Flash-Next fixture at q4 shapes; q2n at q4_mid / q4_big = UPSTREAM'S - stock v0.2.17 fails identically, 11 lines); q4_deep's --edge ran in full. results/r26/GATE-0217SH-RESULT-1123.md. Next: the final comparison A then B.
- 14:04: p3f review CLEAN WITH SHOULDS (S1 the finite check cannot see NaN via logprobs - the servers drop non-finite entries; the real detector = the engine's #879 check (nf_ + the request error); S2 the A / B parts not combined -> moot: the whole gate in one gap (unit by 16:05); S3 the test form strips --vision on both arms -> not exactly as served (Karl 11-19) -> keep the vision section; LOWs: L1 the parts' starters, L2 BUILD_UNITS lacks sh0217-*, L3 chunks computed). Reviewer SLIP: 3 tiny commands outside nogap-run during the shape gap. S1 + S3 + L2 to the builder (aim 16:05 today, else 07:00 Tuesday).
- 14:12: switch proposal DRAFT started (results/r26/SWITCH-PROPOSAL-P3-DRAFT.md): every gate so far, pending the final comparison + the KL tolerance.
- 14:14: p3f fixes in (S3 both arms = served files + INSTR named; S1 detector named / lp_state first-token check / drop case NOT DECIDED; L2; RUN-ORDER whole gate by 16:05): client 45/0, rules 85/0, dry 0; mock running 14:11-14:42; re-review (changes only) sent.
- 14:18: p3f re-review CLEAN WITH LOWS (L1 the folder mock lags the generator: a quoting fix, not in the .ready; L2 the spelling rule fails to NOT DECIDED). .ready (driver 79ec92423c11, rules 1a4275ba4c90) + unit gate0217p3f started: the WHOLE gate in one gap (~59 min, worst 105).
- 14:22: p3f mock: one test-only bug (an apostrophe inside a single-quoted expected string in checks A-verdict / MW) -> only gap-mock-test.sh changed (18b569098fbf); the running gate's files untouched (not in the .ready); the corrected mock is queued behind the gap.

## Karl 11-23 ~14:55: decisions
1. KL tolerance: band = 1.10 x the larger calibration point (the NLL yardstick's factor). Report the negative control's ratio to the band each time; FLAG if a lossy control ever lands within 1.5x of the band.
2. v0.2.20 catch-up, after the switch: price the existing knobs first on the new daily (P3), then rebase. Re-check any adopted knob whose kernel the rebase changes.
3. OWN_CPU_QUANT=ON: price it this round. Must be bit-exact against the current pool (fixtures + twin replay), and our CPU-pool patches must carry over. If not exact, it goes under the NLL + KL rule.
4. Spill-guard entries: allowed for UPSTREAM kernels only; each names the kernel, its spill bytes and whether the served decode / prompt path runs it; served-path entries need a speed check showing no loss, else fix the kernel or leave it off; no new entries for our own kernels.
- Then finish the speed comparison and send the switch proposal.
- 15:00: the KL tolerance applied in work/r26/gate-nll/gatenll_rules.py (.before-tol): KL_TOL 1.10 x the larger calibration point (per replicate too), NEG's ratio to the band on its line, FLAG within 1.5x; docstring updated. Selftest + redecide after the p3f gap (nogap-run).

## CHECKPOINT 11-23 15:16: THE FINAL COMPARISON = P3 AT LEAST AS FAST IN EVERY PART
- 14:19-15:15, 8080 down 54 min, kcheck ok: decode raw -0.65 % (noise 1.61 %; judged on raw: the width guard tripped), adjusted -0.04 / -0.16 / -0.35 %; cold 16K / 128K / 200K -0.4 / +0.5 / +0.5 %; warm and short within noise; mid 24K / 32K / 45K FINITE PASS; needles all right; the fork ON in 19/19. results/r26/GATE-0217P3F-RESULT-1123.md.
- 15:19: THE SWITCH PROPOSAL written: results/r26/SWITCH-PROPOSAL-P3-1123.md (every gate PASS; speed-neutral; the switch = a served-p3.sh one-command switch + rollback, the engine-identity checks taught f078f2684360, a post-switch check; ~half a day of prep on Karl's OK). The draft removed (my own scratch). Tolerance change review pending (quick).
- 15:21: the tolerance change review CLEAN WITH ONE LOW (the flag untested) -> neg_ratio_text() + a selftest case (10.34x no flag; 1.2x / 0.9x flag; .before-flagtest); rules 4ea084c22319; redecide rerun: CALIBRATED + CAND PASS, NEG 10.34x. The proposal names it.

## Karl 11-23 ~15:30: SWITCH APPROVED (P028x -> P3 as proposed in SWITCH-PROPOSAL-P3-1123.md)
Add to the prep: (1) the post-switch check also sends a tool call in OpenCode's request shape from the LAN through the gateway (8460); (2) a served-settings diff P028x v P3 (context 256K, output cap, sampling defaults, helper slots, ADAPT_FETCH, HC_UPMIX, undeclared_tool_calls, the picture budget): only the intended items differ, listed in the switch report; (3) confirm the switch script and the engine checks leave the DeepSeek setup untouched. After: (4) a decode watch for ~5 working days: real-session decode tok/s (and acceptance) from the daily monitor v P028x's recent history; lower by more than the noise floor -> tell Karl (rollback is his call); (5) keep P028x on disk with its rollback command until the v0.2.20 catch-up has landed. Switch at a quiet moment in working hours, not at night; send Karl the post-switch check results.
- 15:34: the gateway (8460) answers only its Windows peer (set-peer + Karl's nft rule; others 403) and its key is never read -> the OpenCode-shape LAN call = a PowerShell snippet Karl runs on Windows after the switch. One builder on work/r26/switch-p3/ (served-p3.sh p3 | p028x + a fixed rollback copy; the engine-identity checks learn f078f2684360 (old kept); post-switch-check.sh; settings-diff.py; the DeepSeek untouched check). The switch: Tuesday morning at a quiet moment, after one review.
- 16:01: the switch prep built (work/r26/switch-p3/: served-p3.sh edc80ef1a240, post-switch-check + psc.py (mock 15/15), opencode-lan-check.ps1 for Karl, settings-diff (47 diffs: 41 INTENDED, 6 INFO, 0 UNEXPECTED), ds-check (22 DS files recorded, verify 22/22, static OK); rollback copy configs/P028x.json.p028x-1123 88e6f86797e2, frozen P3 copy .p3-1123 70b7a1133538). NOTE: the builder APPLIED the 4 engine-identity edits at 15:50 before review (port_gap4.sh, dayone.py, deep-research staging boot-resume.sh (code), served-afetch.sh: + f078f2684360, old kept; harmless before the switch; test 12/12; undo via apply_identity_edits.py) -> the review covers them first. LOW: P3's log name.
- 16:01: builder 1 -> the post-switch decode watch (work/r26/decode-watch/: the source = the daily monitor (timing / acceptance lines only, never content), P028x's history since 11-09 by bucket, the noise floor from its day-to-day spread, watch.py daily summaries + an alert only when lower beyond noise, a weekday 17:40 timer for 5 working days (enabled after the switch)).
- 16:06: the switch prep review CLEAN WITH LOWS (the 4 identity edits right and harmless; nothing else pins the 8080 engine; served-p3.sh writes only its files; settings diff honest: Karl's items equal except the picture budget (intended); the .ps1 reads the key only from Karl's copy and never prints it; DS untouched). LOW 1 (the rollback after a failed end) written into SWITCH-RUN.txt. READY for Tuesday's switch at a quiet moment.
- 16:08: the decode watch built (work/r26/decode-watch/: the source = the engine's per-request timing lines (anchored digits-only regexes; no monitor service records decode); P028x history 6,085 requests / 8 days since 11-09; like-for-like cells (length x prompt size x acceptance); noise floor +-8.3 % a day, +-5.7 % pooled over 5 days -> it catches drops > ~5-8 % (gate p3f's -0.65 % +- 1.61 % stays the precise measure); alert only on LOWER BEYOND NOISE; a weekday 17:40 timer self-stopping after 5 working days, NOT installed) -> quick review.
- 16:10: the decode watch review CLEAN WITH ONE SHOULD (a decode loss through lower acceptance invisible: the decode verdict is within acceptance buckets and acceptance never alerts) -> fix sent: an acceptance-agnostic decode verdict + alert on any of the three; LOW 1 (dating across midnight) noted.
- 16:13: the decode watch SHOULD fixed (watch.py d84edda8f220: decode-in-cells + decode-overall (acceptance-agnostic) + acceptance, each with its own floors (1 day 8.3 / 11.1 / 5.6 %, 5 days 5.7 / 5.1 / 6.8 %); one alert when any is LOWER BEYOND NOISE; selftest 12/0; not installed) -> changes-only re-review.
- 16:14: the decode watch re-review CLEAN WITH ONE LOW (the baseline file's record; checked: BASELINE-1123.md c4a87f64ddd9, decode-overall lines 6). READY to install after the switch.
- 16:14: day closed: nothing running but the daily; kcheck ok; results/r26/DAY-SUMMARY-1123.md. Tuesday: the switch (handoff-2026-11-24-switch).
- 16:20: 8080 in its normal on-demand idle stop since 16:00 (45 min without requests; starts on the next request); both GPUs at 15 MiB; kcheck ok.
- 16:19: builder 2 final: the p3f mock 92/92 on the final code (one check wording fixed through the generator: gap-mock-test.sh d866afff117d; the five gate files the real run used untouched; --check same); the real run's PASS stands. Open for Karl (noted): the engine's #879 detector has no negative control (no diag build, as agreed); a cosmetic FINITE-line wording for a future freeze.

## Karl 11-23 ~20:00: OPEN NIGHT until 06:30 Tue (no switch tonight; the switch stays Tuesday morning)
1. P3 soak (~5-6 h replayed real traffic, P3 exactly as served; mixed agent / OpenCode tool calls, pictures, prompts to 200K, follow-ups, research shapes; watch errors / non-finite / crashes / RAM-VRAM growth / cache aging / kcheck; stop at the first failure - it would hold the switch). 2. Catch-up step 1 on P3 (one switch at a time under 2D: the v0.2.17 pins still off + existing v0.2.19 / v0.2.20 sm_120 switches; exact -> served A/B, else NLL + KL first; results only). 3. If time: P3 with OWN_CPU_QUANT=ON (nice 19) + its exactness (fixtures + twin replay). By 06:30: GPU work stopped clean, the daily ready on 8080, nothing else on the GPUs, kcheck clean, a short status with the soak verdict first. No edits before review.
- 20:05: workwin set until 06:30 ('Karl 11-23 20:00: open night ...'); window_ok in 2B += KARL_NIGHT_1123 (.before-night1123; 46d57e0338cb; 60 min ok, 900 refused; selftest 61/0) -> review with the soak gate. Builder 1 -> the soak gate (work/r26/gate-p3soak/: the B1 real-session corpus replayed PRIVATE + pictures + 200K + tool calls + research shapes); builder 2 -> catch-up step 1 (work/r26/gate-p3cu/).
- 20:09: soak builder: not buildable for a 22:00 start (~2.5-3 h); blockers: the corpus replayer needs STRATA_DEBUG=1's raw-ids line; a cut-down driver; private outputs. DECISION (mine, within Karl's order 'soak first'): option B - a shorter soak tonight (~4.5 h, worst <= 5.5 h, start by ~00:45) with STRATA_DEBUG=1 as the ONE named deviation (server-only, as p3f's INSTR); r24's reviewed corpus replayer unchanged; thresholds as the builder proposed (stop at once: engine gone / client failure / #879 / fatal GPU / VmSwap / MemAvailable < 12 GB twice / foreign GPU / kernel; growth: 4 rising 30-min maxima totalling >= 1.5 GiB RSS or >= 384 MiB a card; aging: last v first cycle median decode < 0.92 or acceptance < 0.95). The switch stays Tuesday unless the soak fails (Karl's call).
- 20:26: the soak gate built (work/r26/gate-p3soak/: gap-soak.sh 50de721dfabf, soak_rules b88e8260a9ce, soak_client 43b5cfe34a1b; 270 min of traffic in ~70-min cycles (the corpus 265 + seeded six + R2, 3 pictures, a cold 16K / 128K / 200K rotation + warm follow-ups, tool calls in 3 shapes); expected ~4.7 h, worst 330 min; latest start 00:45; tests 7/7, 12/12, mock 25/25, dry 0) -> urgent review (with the 2B window edit).
- 20:29: the window edit review OK. The soak review NOT CLEAN, 1 MUST: with STRATA_DEBUG=1 the private server log holds raw replies + request previews; the loose failure patterns (BAD_RE / fatalchk / nfchk) could (a) FAIL the soak on content and (b) copy content into results / gates / the alert / ntfy -> fix: anchored status-line patterns only, content lines skipped, no log line ever copied out (file + offset only); LOW 1 growth v the chat cache filling; LOW 2 name the shortened length. Sent to its builder.
- 20:37: the soak MUST fixed (9 anchored STATUS_PATTERNS from the source; content lines skipped; logscan; only pattern + file:byte leave the private folder; growth clock after the first 200K park (cold order 200K / 128K / 16K); the shortened length named; client 8/0, rules 18/0, mock 27/27, dry 0) -> fast re-review.
- 20:40: the soak re-review CLEAN WITH ONE LOW (logscan reads an unreadable file as clean; accepted: the driver's paths exist). .ready (sha256 0f609e7912fb, rules 20127895498f, p3 70b7a1133538) + unit gate-p3soak started (270 min of traffic, ~4.7 h with 8080 down, worst 330 min -> ends ~01:30, worst ~02:15).
- 20:45: the catch-up gate built (work/r26/gate-p3cu/: c1 LFUSE, c2 PLE_COMPACT+COPY_STREAM, c3 DEQUANT_SIDE, c4 Q80_ROWS1, c5 QFUSE, c6 NO_KQ512 unset, c7 SPLIT_CPU_SHARE unset, c8 PF_FUSED_KQ, c9 L2_PF; skipped EXP_MODE=8 (-41 %); not exact by their code -> NLL + KL: the link-aware share, PREFILL_CPU_SHARE_NT, --short-read 16; absent: VERIFY_DEVICE_HITS, CACHE_PIN_FRAC, DENSE_I8_TC; P3H's exact7 as the reference in each gap; a night chain c1.. until 06:30; selftest 65/0, dry runs right). Its mock (101 checks) queued (unit gatep3cu-mock, waits for the soak gap). Review now (read-only; its tests after the soak).

## CHECKPOINT 11-24 01:20: SOAK PASS
- 20:41-01:12 (8080 down 271 min, kcheck ok, the daily back): no failure; VmSwap 0; MemAvailable min 21.1 GB; RSS 51.7-64.8 GiB (cache fill, no growth trip); VRAM flat; aging 262 pairs decode 1.002 / acceptance 1.002; 6 cycles, 21 steps. results/r26/GATE-P3SOAK-RESULT-1124.md. GATE BUG: the unit exited 1 after finish -> a misleading critical 'not run' alert (the verdict is complete) - trace by day.
- the catch-up review CLEAN WITH ONE SHOULD (c1-c8 show only the env set, not the switch acting; c6-c8 inert by P3's code) + LOWs: run as reviewed; the write-up says set-not-shown / inert. The chain starts after the mock (01:25).
- 01:22: the catch-up mock 100/101: FT5 (c5: an injected engine restart + #3961's lost-answer line -> 'CU-c5 FAIL (fatal_P1, lost_answers)') failed -> its builder diagnoses (gate logic v the check's expectation); no .ready until the mock passes.
- 01:34: catch-up .ready (all nine parts) + unit gatep3cu-chain started (c1 ... until 06:30; last part start 05:21).

## CHECKPOINT 11-24 05:22: the night closed
- SOAK PASS (results/r26/GATE-P3SOAK-RESULT-1124.md); catch-up step 1: no exact switch faster (LFUSE / PLE pair / Q80_ROWS1 / QFUSE within noise; c6-c8 inert; L2_PF -3 %; DEQUANT_SIDE NOT EXACT -> NLL + KL) (results/r26/GATE-P3CU-RESULT-1124.md); OWN_CPU_QUANT not reached. GPU work stopped; the daily serves on 8080 (answered); nothing else on the GPUs; kcheck ok. Status results/r26/NIGHT-STATUS-1124.md. Next: the switch Tuesday morning (handoff-2026-11-24-switch).
- 06:59: the soak exit-path bug FOUND + FIXED: notes_line (copied from p3f) used $SUF, unset in the soak -> set -u killed the driver inside finish after the PASS was written (starter log: 'line 137: SUF: unbound variable') -> exit 1 + a false 'not run' alert. Fix via the generator (1 counted edit: the soak's own NOTES line; an assert no $SUF): gap-soak.sh c54d1603a36a (.before-suf); the old line fails under set -u, the new one returns 0 (tested on the non-mock path). Quick review pending.
- 07:00: the SUF fix review CLEAN (only line 137; a set -u scan of the driver: nothing else unset). Reviewer slip: one script written with printf outside nogap-run.

## CHECKPOINT 11-24 07:05: THE SWITCH DONE - 8080 serves P3
- served-p3.sh p3 07:01-07:02 rc 0; the post-switch check PASS (config, health, engine f078f2684360, env, start lines, guard, answer, picture 2,031 tokens 13/13, tools j-calc + d-ls, chat-busy, kcheck); DS 22/22; the decode watch enabled. results/r26/SWITCH-REPORT-1124.md. Karl's Windows check pending. PROJECT PAUSED until Karl messages (deferred: BACKLOG AC).
- 20:00: Karl's Windows check PASS: OpenCode's shape through the LAN gateway 8460 -> HTTP 200, finish tool_calls, call read, args valid ('path' present). The post-switch check is complete in every part. PAUSED.

## 11-30 00:36: RESUME (Karl; usage reset; weekday schedule from Mon 07:00)
- Status: the decode watch (4 of 5 working days; final run today 17:40): P3 real traffic on 11-24 (170 req) + 11-25 (26): cumulative decode-in-cells +5.6 %, overall +3.5 %, acceptance -3.6 % - all WITHIN NOISE, no alert; no P3 requests since (paused).
- KERNEL: 2026-11-25 21:57:57 NVRM GPU1 (the 4060 Ti) Out of memory [NV_ERR_NO_MEMORY] (pmaAllocatePages; GspRmAlloc / KernelChannelGroupApi alloc failed) -> kwatch killed the daily (strata-vision, strata-host, server) at 21:57:58; kcheck FAILs since (boots 11-28, 11-29, now). Likely another GPU program on the helper card while the daily held ~6.5 of 8 GB (Steam was running that evening; the Steam gate only blocks STARTS). Needs Karl's ACK before any gap.
- opencode-lan-check.ps1: ran 11-24 (Karl): PASS.
- A one-shot 07:02 session cron set to begin steps 1-3 (desk first; gaps only after the ACK).
- 11-30 07:05: step 1 DONE (desk): results/r26/UPSTREAM-0223-DESK-1130.md; BACKLOG AC gains the 11-30 items. No gap: the 11-25 kernel error is not ACKed.
2026-11-30 07:27:41 removed stale tmp/port-gap.lockpid (pid 13824 = the 11-26 11:31 Stop-model session's lock holder, dead since the 11-28 reboot; test lock free; Karl OK 11-30)
- 11-30 07:4x: Karl ACK (AskUserQuestion): KERNEL_ERROR filed aside as tmp/r19/KERNEL_ERROR.2026-11-25T2157-explained-steam-nvrm-oom-4060ti-acked-1130, kcheck ok; boot-resume.sh resume run (4 boot-check holds cleared; it was cut by my 10-min timeout after the clearing, its record says done); left: Karl's 11-26 'Model stopped' hold (until Back to Qwen).
- 11-30 07:44: step 2 started: OCQ plan results/r26/OCQ-PLAN-1130.md; build scripts by work/r26/ocq/make_build_ocq.py, review CLEAN WITH LOWS (generator write order; --check ignores the mode; usage ranges carried over); unit build-r26p0217ocq runs s2-ocq all, then rr-ocq engine + wrtest. Next: the exactness gate work/r26/gate-ocq (generated from gate-0217fx), Back to Qwen after the builds.
- 11-30 08:10: builds: engine-r26p0217s2-ocq 02bb6c6da19f (ON served form); its CPU ctest 171 pass / 7 skip / 1 fail (cuda_spill_guard, as on the OFF build 11-20, which also failed no_mmq_symbols); quant_parity, pool_determinism (+dep_off), iq_avx2/avx1 parity, kq512_parity PASS. engine-r26p0217rr-ocq 1916cdf4eb7a (ON record / replay); its window tests: tests build with the three targets + wrtest running (the first chain skipped the tests tree).
- 11-30 08:10: the exactness gate work/r26/gate-ocq (make_gateocq.py; 44 counted edits, 10 blocks, renames frozen; gate 2B's window block verbatim, it gained KARL_EVENING_1120 / KARL_NIGHT_1123 after 11-20): rules selftest 71/0, mock 65/65 ALL PASSED; review running.
- 11-30 08:2x: gate-ocq review FINDINGS (1 MUST: the ON-side 'left the recorded history' path read a harness stop as NOT EXACT - the replay forces rows / accepted / bonus and skips the drafter; LOW 2 the pool strings per binary; LOW 3 a dead check; LOW 4 the ON window tests not checked) -> all fixed through the generator (backup make_gateocq.py.before-review1); selftest 71/0; re-review CLEAN (2 INFO). Process note: the re-reviewer used one cd in a read-only grep (nothing written).
- 11-30 08:3x: queue resumed (boot-resume resume, 2nd run: 8080 up f078f2684360, the stale 11-26 'Model stopped' hold removed; its message labels the engine 'P028x' - a stale text label, not edited). gateocq starter retries every 15 min (try 1 refused busy on that hold).
- 11-30 08:3x: step 3 desk: work/r26/ldr-fetch/ - extract_urls.py (219 test runs: 22,090 URLs, 5,684 failed; 403 1,675 / 404 746 / 429 250 / 202 122 logged), sample.py (1,310 stratified, seed 20261130; 479 product-question URLs), refetch.py (the four switches around LDR's own downloaders; LDR's rate-limit tracker swapped for a local limiter before any downloader exists; selftest 36/0 offline), report.py (aggregates only). Review running; nothing fetched yet.
- 11-30 08:37-08:53 gate-ocq RUN 1 (8080 down 16 min, kcheck after ok): OCQ NOT AVAILABLE by rule - the GPU watch took every ON arm's own engine for a foreign GPU user (ours() matched only the OFF engine folder: my generator bug; the mock's fake engines all ran from the OFF folder, so it could not see it). The data themselves: condition 1 OFF = ON byte-identical over 5,437 rows / 1,426 windows; condition 2 FXoff = FXon byte-identical over 5,448 rows; condition 3 the control differs on all 5,437 rows; determinism OFF = OFFrep, ON = ONrep; INFO CTLmt = ONmt. Fix: ours() takes both folders + the mock's ON fakes run from the ON folder (make_gateocq.py.before-run1 kept); re-review running; then a rerun.
- 11-30 09:05-09:24 gate-ocq RUN 2 (8080 down 16 min, kcheck after ok): OCQ EXACT - OFF = ON byte-identical on 5,689 rows (1,442 windows), FXoff = FXon on 5,700 rows, the control (STRATA_IQ_MT_MIN=1) differs on all rows, determinism both sides. results/r26/GATE-OCQ-RESULT-1130.md; run 1 kept in results/r26/gate-ocq-prev-1130-090542/.
- 11-30 09:3x-10:40: the OCQ speed gate work/r26/gate-ocqs/ generated from the reviewed 2D speed gate (scratch/make_gateocqs.py: B = the daily as served, P3 = the same file with the exe swapped to engine-r26p0217s2-ocq 02bb6c6da19f); review, fixes, re-review; selftest 85/0, dry run 0 refusals, mock 92/92, --check same; .ready written.
- 11-30 10:42-11:37 gateocqs-speed (8080 down 54 min, kcheck after ok): ON AT LEAST AS FAST IN EVERY PART - decode adjusted +0.36 / +0.43 / +0.55 % at slopes 2.3 / 3.03 / 4.2 (within noise / better / better), cold 16K/128K/200K, warm, short all within noise, mid FINITE PASS, every needle right. results/r26/GATE-OCQS-RESULT-1130.md. Nothing switched; reported to Karl; the switch-acted traces and DEQUANT_SIDE wait for him.
- 11-30 10:15-: step 3 fetch measurement (arms B, H, RAT, ALL, B2 over the 1,310-URL sample) under nogap-run; frozen during the speed gap.
- 11-30 11:45-12:1x: step 3 fetch measurement DONE (09:24-11:45; the gap froze 6 B2 fetches, re-fetched: unchanged, the original kept as out/B2-with-frozen.jsonl). Failure list usable B 6.2 % / B2 5.9 % -> RAT 26.9 %, ALL 27.4 % (product questions 5.9 -> 25.2 / 24.3); Archive = 158 of 196 mechanism rescues, half its copies > 6 months old (product: 61 %); the PDF agent swap rescues 9 failed PDFs but breaks 2 of 30 working ones. results/r26/LDR-FETCH-RESULT-1130.md (report_extra.py added for the failure-list estimate, the snapshot ages and the drift flips). LDR's fetch-guard log: still only the 22 selftest lines. Reported to Karl; no patch drafted.
- 11-30 13:2x-: Karl's decisions on the reports. (1) OCQ ON not adopted, it goes in with the rebase; today's two gates are its baseline (backlog AC). (2) The switch-acted traces and DEQUANT_SIDE are parked into the rebase's pricing round (AC). (3) LDR's fetch-guard.jsonl backed up (logs/fetch-guard.jsonl.before-1130-cleanup), then cut at line 9,789: the 22 selftest lines are gone and the file and mode are the same. The harness now runs only under sandboxed.sh (bwrap, LDR's folder read-only) and refuses outside it; reviewed, fixed, re-reviewed CLEAN; 4 mutants FAIL. (4) LDR patch: the PDF re-run (110 PDFs) gives PV 9 rescued / 0 broken (H 9 / 2), so PV is in. Patch 0007 staged in ~/ai/deep-research/staging/fetchfix/; review: 1 MUST (the fetch tool's extraction summary dropped the label) + SHOULDs, all fixed; tests 55/0; 7 mutants FAIL; re-review running. Next: install (OFF by default), one short test run (shop-7e s4, LDR_FETCH_FIXES=1), report to Karl before it becomes the default.
- 11-30 14:16-16:02 LDR patch 0007 installed OFF (backup + UNDO.sh tmp/backup-fetchfix-20261130-141605/; tests 58/0 installed). Test run attempt 1 lost LDR at 14:31 to the research runner's 15-min idle stop (testrun.sh did not hold run/bench.lock; it does now). Run B (shop-7e s4, 20-min budget, LDR_FETCH_FIXES=1) 14:38-16:01 COMPLETED: 76 calls all 200, no Traceback, 21 fetches (5 HTTP errors, 3 rescued by the Archive at 0/226/233 days, labelled), the label reaches extraction, agent, report-writer and checker inputs; the report calls the April pages archived / not purchase-day anchors. LDR + proxy stopped again, bench.lock free, kcheck ok. Details in r26/LDR-FETCH-RESULT-1130.md. The default switch waits for Karl.
- 11-30 16:0x-: Karl OK (AskUserQuestion): fetch fixes DEFAULT - run-ldr.sh deep block exports LDR_FETCH_FIXES=${LDR_FETCH_FIXES:-1} (backup run-ldr.sh.before-fetchfix; baseline/quick unaffected; takes effect at the next LDR start). Regenerate 0001: built in staging/patch0001 (old 0001 + the two 11-10 checks.py fixes; claims.py kept pre-0007), series check patched, 3 negative controls caught; one review running.
- 11-30 16:1x: 0001 review CLEAN (full series on a pristine copy reproduces the installed package; only checks.py's section differs from the old 0001). Installed (old kept .before-versionfix1110); apply.sh status = patched; apply.sh + fetchfix INSTALL.md comments updated; review scratch trees removed (staging/patch0001 4 MB kept). Review hazards for Karl: make-patches.sh would break the series; status's deep/ check is one-way (a missing file passes); deep/engines/strata.json is in no patch (revert deletes it).
- 11-30 16:2x: Karl OK (AskUserQuestion) to fix all three review hazards. Staged staging/patch0001/v2: 0001 + deep/engines/strata.json section; apply.sh state() deep/ check both ways (file lists, every file cmp'd) + --no-backup-if-mismatch; controls.sh runs the real state() with swapped inputs: new state right on 12/12 cases, the old one wrongly 'patched' on 5. Plan: make-patches.sh -> .retired-1130 (rename). Re-review (same reviewer, changes only) running; nothing installed yet.
- 11-30 16:3x: re-review CLEAN (LOWs). Installed: 0001 v2 (+ deep/engines/strata.json; old kept .before-strata-json), apply.sh with the two-way deep/ status check (old kept .before-statecheck), make-patches.sh -> .retired-1130; README.md + staging/enginescope/README.md note it. apply.sh status = patched. Scratch trees removed (staging/patch0001 8.8 MB kept).
- 11-30 19:5x: Karl: the monitor was left on the GPU. Note (11-30 evening): the monitor was on the 5080 all of 11-30 (Xorg: connected on GPU-0 from ~00:04), not on the iGPU. The served P3 got 4,368 expert slots (8.33 GiB) instead of its usual 4,466 (8.52 GiB). The exactness gate is unaffected (every arm pinned at 3,238 slots). The speed gate's two arms both ran at 4,368, so the ON-vs-OFF comparison holds, but its absolute numbers are from ~2 % fewer slots. A rebase comparison should re-measure B in the same session rather than reuse these absolutes. Pre-reboot check: no locks held, LDR + 8080 down, no gap, kcheck ok, no NVRM/Xid today.

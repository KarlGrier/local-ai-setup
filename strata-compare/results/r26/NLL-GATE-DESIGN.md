# The long-text NLL gate: the design (phase 1, written at the desk 2026-11-20, before anything was built)

**Karl 11-20:** "Fork text rule: (b). Add the long-text NLL check (text NLL over the base, across thousands of tokens) and let
the fork back on if that and every other rule pass. Calibrate it first: stock v0.2.17 and today's daily must pass the same
check against the same reference ... Make it the rule for every future change ... keep the per-row KL figures in the report
as information." Scale: ~100K forced tokens, >= 20 documents of mixed kinds; mean NLL per token against the same reference;
a bootstrap interval by document; the port passes if its difference from the reference is no larger than the larger of
stock's and the daily's (within the interval), and no single document stands out beyond them. Standing rule (11-19): a
deliberately broken variant must FAIL, or the check is NOT DECIDED.

Nothing here ran on the GPU. CPU only: reading code, the corpus build (tokenizer), the secret scan, two small simulations on
stored rows (work/r26/gate-nll/scratch/power/), each under work/r23/nogap-run.sh.

**No blocker:** one forcing path exists on all four engines without an engine change (section 2), and the reference is
feasible (section 3). Open questions for Karl are in section 8.

## 1 Where the fork acts: the decode windows only

- `STRATA_GR_FORK` is read in one place that computes: `fused_gr_read_multi` (strata-r26p0217
  `engine/src/kernels/cuda/fused_gr.cu:3135`). With the fork on (and Flash-Next's 2560 / 4 / 320 shape) it launches
  `launch_fork` and returns before the v3 / v5 reads; it writes no QFUSE q8_1 image (the consumer quantizes on its own).
- `fused_gr_read_multi` is called only from `core/verify.cpp` (the verify windows: each layer's two halves through
  `gr_read_group`, with the fork's own two scratch slots by token group, line 1791; the head read, line 2798) and
  `core/mtp.cpp` (the MTP drafter's reads, lines 1151 / 1280 / 1394 / 1406). The same two files in strata-r25p0216 (v0.2.16).
- The batched prompt path never calls it: `prefill/prefill.cpp` has its own hyper-connection read (it only includes the
  header), and `layer.cpp`'s single-token `fused_gr_read` has no fork branch.
- So long40's first-token rows moved with the fork because each prompt's last rows go through the windows (the short
  read / the final window), not because the fork acts in the prompt chunks.
- **Consequence:** a scoring path through the batched prompt path would not see the fork. The forced tokens must go
  through the verify windows, the same way on every engine. The drafter's reads do not change a forced row's logits.

## 2 The forcing / scoring mechanism: STRATA_LOGPOS through the windows (no engine change)

**The mechanism.** In `--serve` mode with `--short-read` above the text's length, a request's whole prompt is read
through the verify windows (`read_windows` in `program/generate.cpp`: `ver.run` per window, every token committed). With
`STRATA_LOGPOS=<file>` each window's FP32 head logits are scored (`Verifier::window_logprobs`): one row per position =
pos, target id, log p(target), argmax, log p(argmax), hit, log p(<|im_end|>), log p(target without <|im_end|>), then the
top-K `id:logp` (`STRATA_LOGPOS_TOPK`). The serial loop is forced while STRATA_LOGPOS is set.

**Identical on all four engines** (the row format line by line, the read loop, the flags):

| build | tree, the row format | role |
|---|---|---|
| P021n, engine-r22p021n 68befe4e03bf (v0.2.1 + 29) | strata-r22p021n `src/core/verify.cpp:3194` | the reference |
| the daily, engine-r23afetch 153ce47d3ef0 (v0.2.8 + 31) | strata-r23afetch `src/core/verify.cpp:3625` | calibrator B |
| stock v0.2.17, engine-v0217stock b5efdd8b73c2 | strata-v0217stock `engine/src/core/verify.cpp:4113` | calibrator ST |
| the port, engine-r26p0217s2 f078f2684360 | strata-r26p0217 `engine/src/core/verify.cpp:4143` | P2, the controls, the candidate |

It is upstream's own teacher-forced scorer (terminal/tools/quant_quality.py `run`, force_check.py `--path prompt`), and our
decode-path gap ran it on 11-05 (results/r23/decpath: 188,960 tokens through x28h, 16,110 through stock v0.2.10).

**Not usable on all of them:** STRATA_FOLLOW_LOGPOS (force_check `--path decode`) and STRATA_FORCE_FAULT are not in the
daily's v0.2.8; the CLI's `force=N` exists only in measurement twins.

**The fixed scorer form (every arm, only the exe and the arm's env differ):**
- one `strata --serve` engine per arm on the stdin protocol, `GEN 1 <ids>` per document, a fresh request from position 0
  each time (`--prompt-cache 0`; the per-request line must say "0 reused");
- **the RTX 5080 alone** (CUDA_VISIBLE_DEVICES = its uuid; `--expert-cache-device1` dropped);
- **`--expert-cache 1`:** every routed expert on the CPU pool (the verify windows need a profile-filled tier: one slot);
- no adaptation (`--adapt-every 100000 --adapt-swaps 0`), `--pcie-frac 0`, `--suffix-draft 0` (so `--spec` stays as given:
  generate.cpp's suffix / lookup widening needs suffix drafts), `--kv fp16`, **`--spec 7`** (the served window width:
  every window is 7 rows, so the fork's two token groups and scratch slots run as in served windows), `--short-read L+64`,
  `--max-context L+512`, `--prefill 512`;
- env: STRATA_ROUTE_TAIL_SKIP=0 (except the negative control), STRATA_PREFILL_CPU_SHARE=0, STRATA_PCIE_FRAC_DEFAULT=old,
  STRATA_ADAPT_FETCH=0, STRATA_ADAPT_ASYNC=0, STRATA_LOGPOS, STRATA_LOGPOS_TOPK=64;
- dropped from each arm's config: `--vision`, `--chat-cache`, `--chat-cache-mib`, `--conversation-cache-mib`,
  `--conversation-spill-mib`, `--kv-resident`, `--expert-cache-device1`; everything else as the arm's config has it.

**State that could make repeats differ, and how it is frozen:**
- **expert placement:** none. With one slot and every expert on the CPU, there are no placement choices; and
  `--expert-cache N` is a byte budget capped by free VRAM (exact7-slot-pin), which would differ between four builds.
- **adaptation, PCIe share, adapt-fetch / async swaps:** all off (above).
- **prompt / chat cache:** off; each document is read cold.
- **The check:** the candidate gap re-reads 4 documents with the reference (ANCHOR) and requires its rows to be
  byte-identical with the calibration gap's reference rows; otherwise the rows of the two gaps are not combined (NOT
  DECIDED, named).

**Why CPU experts and not a pinned GPU tier:**
- the same arithmetic placement on four builds of three release lines;
- the negative control's tail skip acts only on missed experts and never with a peer tier (expert_source.cpp: `d.peer ==
  nullptr && d.remote_count == 0`).
- The price: speed. ~80 tok/s planned: 2-row windows ran 67-74 tok/s at 4K-32K (11-05), 4-row windows 80-85 tok/s at 1K
  (r21 yq), and 7-row windows should be at least as fast.
- The cost model: a window = ~10.6 ms fixed + ~9 ms per row, from 1-row 50.9 and 2-row ~70 tok/s, which gives ~95 tok/s
  at 7 rows.
- The other caveat: all-CPU experts amplify CPU-pool arithmetic differences between builds (section 5's band).

## 3 The reference: P021n (gap 8's `ref`), not a higher-precision model

- **kernel_rule3's reference:** gap 8's `ref` = P021n = `configs/r21n1.json` on engine-r22p021n (v0.2.1 + 29 commits). It
  is the same IQ3_S weights on one card (the 5080), with the fork and our switches on. It is a fixed build, not a
  higher-precision model (results/r23/nll-many/PLAN.md: "ref = P021n").
- **A higher-precision copy is not feasible:**
  - the Q8_0 was deleted 10-17;
  - models/r15/splice-q5 (Q5 experts, 131 GB) exceeds the 96 GB of RAM, so its experts would stream from the SSD for
    100K forced tokens, and it has no pack;
  - the NVFP4-GPTQ pack is no more precise in effect (suite-level with IQ3_S) and ~30 % slower.
- **Proposed:** REF = r21n1.json through the fixed form above. 98,354 tokens take ~21 min, the same as any arm; RAM and
  VRAM are as in any arm (decpath's arm: min MemAvailable 36 GB, the 5080 8.8 GB free).
- **Trade-off:** d measures the distance from one rounding variant of the same weights, not from the true model.
  - A lower NLL than REF is never a failure.
  - REF is "daily-like" (fork + our switches, an older base). The band then rests mostly on stock's distance (section 5).
  - The stored rows can serve every later gate, as long as each re-run reproduces them (the ANCHOR).

## 4 The corpus: 24 documents, 98,354 tokens, frozen in work/r26/gate-nll/corpus/

**How it was made:**
- `work/r26/gate-nll/make_corpus.py build` ran under nogap-run: CORPUS CHECK OK.
- The frozen texts: `corpus/docs/NN-kind-name.txt`. The ids: `corpus/ids.json` (be2b14ca9217). The sha256s:
  `corpus/SHA256SUMS` (3bf3dd18415c) and `manifest.json`.
- **The secret scan** (`backup/tools/scan.py tree corpus/docs`): SECRET-EXACT 0, SECRET-RULE 0, PRIVACY 0.

**Sources:**
- **Public:** the Strata v0.2.17 release tree (strata-v0217stock: engine / app / terminal source, docs, the paper).
- **Our own:** the model test suite's runs (suite/results: the answers to the agentic / coding / tools / research items).
- **Never read:** ~/ai/deep-research, results/deep-runs, results/quick-runs, any data/ folder, Jan / LDR stores,
  run/next-research.used-*, ~/.claude. The builder refuses those paths before opening them.

**Rendering:**
- Agent transcripts use the pack's chat-template form and are tokenized with special tokens: `<|im_start|>` turns,
  `<tool_call><function=..><parameter=..>`, tool results inside `<tool_response>`.
- The other documents are plain text.
- Each document is cut at 4,400 tokens on a whole line; the conversations are rendered in the order listed.

| # | kind | document | tokens | sha256 | source (strata-v0217stock/ or suite/results/RUN/answers/) |
|---|---|---|---|---|---|
| 1 | code | expert-cache-cpp | 4,399 | 74a83acd2072 | engine/src/core/expert_cache.cpp (C++) |
| 2 | code | native-router-cu | 4,382 | 33e50f825863 | engine/src/kernels/cuda/native_router.cu (CUDA) |
| 3 | code | serve-server-py | 4,398 | edf4c5bbe8d3 | terminal/serve/server.py (Python) |
| 4 | code | gguf-preflight-rs | 4,397 | 32542f9a93ff | terminal/crates/strata-gguf-preflight/src/lib.rs (Rust) |
| 5 | code | control-runtime-mjs | 4,374 | 294f9f6a564f | app/host/server/control-runtime.mjs (JavaScript) |
| 6 | code | force-check-py | 4,382 | 244ffb83b34a | terminal/tools/force_check.py (Python) |
| 7 | agent | agentic-a1-inventory | 2,789 | 0e4faee9b17b | g1026-qwen-p021m-medium agentic/a1_inventory (local Qwen, tool loop) |
| 8 | agent | agentic-a2-textstats | 3,457 | 1465019c920a | opus-4-5-hard-r3 agentic/a2_textstats (Claude Opus 4.5) |
| 9 | agent | agentic-a3-cronlite | 4,394 | 73ada8f1c836 | or-qwen3.8-flash-full agentic/a3_cronlite (hosted Qwen) |
| 10 | agent | chat-coding-27b | 4,396 | 6b03ae2e06fd | or-qwen3.8-27b-full coding c16 c17 c18 c20, tools t01 t02 |
| 11 | agent | chat-coding-flash | 4,394 | 720cd69aff4a | or-qwen3.8-flash-full coding c19 c24 c25 c21 c22, tools t03 t05 |
| 12 | agent | chat-coding-local | 4,399 | 9f52fe7e393c | g1026-qwen-p021m-medium coding c06 c08 c10 c12 c13 c14 c15 c23, tools t06 t08 t09 t10 |
| 13 | prose | doc-safety | 4,395 | 1cef135f0eb4 | docs/SAFETY.md |
| 14 | prose | doc-multi-gpu | 4,398 | 0ec11c40083c | docs/MULTI_GPU.md |
| 15 | prose | doc-install | 2,118 | db666c9e4f26 | docs/INSTALL.md |
| 16 | prose | doc-models | 4,399 | 97a9a086444f | docs/MODELS.md |
| 17 | prose | doc-gyro | 4,397 | 085da3dc755a | docs/GYRO.md |
| 18 | prose | doc-quants | 4,397 | 963f44cc42e5 | docs/QUANTS.md |
| 19 | research | paper-part1 | 2,967 | 5340b19e4810 | docs/paper/Strata-Paper.pdf pages 1-4 (pdftotext) |
| 20 | research | paper-part2 | 4,378 | 5392fb046d5f | docs/paper/Strata-Paper.pdf pages 5-9 |
| 21 | research | doc-kva | 4,270 | aba36a3094e5 | docs/KVA.md |
| 22 | research | doc-nvfp4 | 4,370 | 0f9ace7aaf2c | docs/NVFP4.md |
| 23 | research | research-answers-27b | 4,400 | 681142155677 | or-qwen3.8-27b-full research r01 r03 r04 r07 |
| 24 | research | research-answers-mixed | 3,704 | d6e4311d941c | opus-4-6-hard-r3 research r02; g1026-qwen-p021m-medium research r05 r06 |

Per kind: code 26,332, agent 23,829, prose 24,104, research 24,089 tokens.

**Checks** (`make_corpus.py check`, the driver re-runs it before every gap):
- >= 20 documents and all four kinds; 90K..115K tokens in all; each document 2,000..4,400 tokens;
- the ids = the tokenizer's ids of the frozen text now, and decode(ids) = the text;
- no suite item in two documents;
- no two documents share >= 64-token runs over more than 10 % of the smaller one. The item templates' shared instructions
  are 155-220 tokens: agentic 7/8/9 and research 23/24.

**Memorized text:**
- No public-domain literature, licence text or well-known library code.
- The Strata release (Sept-Nov 2026) and the suite's answers post-date the public data the model could have seen, as far
  as we know.
- After the calibration gap, each document's reference NLL is reported, and a document under 0.25 nats/token is flagged
  as possibly recalled (INFO). Recall lowers a document's sensitivity; it cannot bias a paired difference.

## 5 The statistics

**Definitions** (every arm X, on exactly the reference's positions):
- NLL_X,j,t = -log p_X(token t+1 | document j's tokens 0..t), for t = 0 .. n_j - 2. A row must name the same target as
  the reference's row.
- **d_X = sum_j sum_t (NLL_X,j,t - NLL_REF,j,t) / sum_j (n_j - 1):** token-weighted, nats per token.
- d_X,j = the same within document j.
- **The band** B = max(|d_ST|, |d_B|); per document, B_j = max(|d_ST,j|, |d_B,j|).

**The bootstrap by document:**
- 10,000 replicates, seed 20261120.
- Documents are drawn with replacement within each kind (6 of 6 per kind), the same draws for every arm.
- Each replicate recomputes every d* and B* = max(|d*_ST|, |d*_B|).

**The rule for an arm X (the candidate, and the controls):**
- **AGGREGATE:** Delta = d_X - B. X FAILS if the bootstrap's 5th percentile of Delta* > 0, i.e. X's excess over the band is
  shown at one-sided 95 %. Otherwise it passes. My reading of "no larger than ... (within the interval)": an excess inside
  the interval is not a failure. Flagged (8.2).
- **DOCUMENT** (Karl's "no single document stands out beyond them"):
  - Document j stands out if d_X,j - B_j > z * s_j, with s_j = sqrt(SE_j^2 + tau^2).
  - SE_j = the sd of (d_X,j - B_j)* over 2,000 within-document block-bootstrap replicates: blocks of 256 positions,
    the same blocks for every arm, seed 20261120 + j.
  - tau = the RMS over the documents of (d_ST,j - d_B,j): how far the two accepted builds disagree on one document. A
    document-level shift persists through a text, so blocks inside it understate its noise (11-05: ~2x). Without tau, a
    rounding-level arm would fail on some document most of the time.
  - z = 2.865 = the one-sided 1 - 0.05 / 24 normal quantile (Bonferroni over the documents, so ~5 % family-wise).
  - X fails if any document stands out. Flagged (8.3).
- **X PASSES = AGGREGATE PASS and no document stands out.**
- **INFO only (Karl: the per-row KL figures stay as information):**
  - top-64 KL(REF || X) mean / p90 / rows > 1 and changed top-1;
  - the equal-weight-per-document mean;
  - per kind;
  - the NLL without <|im_end|>'s mass;
  - each document's reference NLL (the memorization flag).
- **Sign:** as kernel_rule3, |d| for the calibrators and signed d for the candidate. A lower NLL than REF never fails.
  Flagged (8.1): with stock below REF, the absolute value widens the band.

**Expected noise and power.** The fork's long40 effect: NLL +0.184 per row over 36 first-token rows against stock
(+6.62 nats). Those single rows have a median se of ~0.15 (measured 0.05-0.39, nll-many PLAN). It is not resolved.

What the stored rows say about 100K tokens (scratch/power/power-prior.json):

| source | per position | 4K-token pieces | whole |
|---|---|---|---|
| decode path vs decode path, stock v0.2.10 vs x28h (the v0.2.8 port with the fork), ldrsyn20k, 16,109 positions | sd 0.97, mean abs 0.43, 0.2 % identical | d -0.061 / -0.063 / -0.084 / -0.203 (block se 0.013-0.05) | **d -0.101 (stock lower)** |
| prompt path, rounding refs vs P021n (unfused / cpushare / v2), 8 texts, every 8th row | - | sd of 4K-chunk d 0.24-0.26 (at 1K-32K positions) | -0.081 / -0.058 / -0.005 |

So per-document d (4K tokens) has a spread of ~0.06-0.10 nats, plus possible systematic offsets between builds.

Simulation: 24 documents (4 kinds x 6), the arms' document noise independent, the reference's shared. The FAIL rate of the
aggregate rule (scratch/power/power-offset.json):

| stock's offset below REF | sd per document | true excess 0 | 0.05 | 0.10 | 0.18 | 0.25 | 0.40 |
|---|---|---|---|---|---|---|---|
| 0 | 0.06 | 0.00 | 0.36 | 0.96 | 1.00 | 1.00 | 1.00 |
| 0 | 0.10 | 0.00 | 0.11 | 0.55 | 0.97 | 0.99 | 1.00 |
| 0.05 | 0.10 | 0.00 | 0.05 | 0.26 | 0.84 | 0.99 | 1.00 |
| 0.10 | 0.06 | 0.00 | 0.00 | 0.05 | 0.86 | 1.00 | 1.00 |
| 0.10 | 0.10 | 0.00 | 0.01 | 0.10 | 0.53 | 0.92 | 1.00 |

**Reading:**
- A rounding-level change essentially never fails the aggregate rule.
- A real excess of 0.18 nats/token (the fork's long40 size) fails 53-100 % of the time, depending on the band; 0.25 fails
  >= 92 %.
- The band's own width decides the threshold.
- The one stored decode-path comparison between a fork build and a no-fork stock build (x28h vs stock v0.2.10) is -0.10.
  If the daily-vs-stock distance is like that, the band is ~0.1 and the detectable excess ~0.15-0.25.
- **The gate prints its own minimum detectable excess:** the band + 1.645 x se(Delta). The negative control shows the
  teeth at full scale.

**The circularity (flagged, 8.4):**
- The daily runs the fork (P028x, STRATA_GR_FORK=1), and so does REF.
- If the fork costs NLL on the decode path on v0.2.8 too, the daily carries that cost, and a band built from the daily
  cannot fail the fork for it.
- The gate therefore reports, as INFO, **the fork's own effect:**
  - d(CAND) - d(P2), paired, by document, P2 = the same port with the fork off;
  - beside it, the positive control's own effect d(POS) - d(P2): GR_V3=0, another summation order of the same read.

## 6 Calibration: two controls, then the candidate

**The arms:**
- **REF:** P021n (configs/r21n1.json, engine-r22p021n). The reference.
- **ST:** stock v0.2.17, built like the port. P2 minus our five switches (SPEC_EXACT, GR_FORK, ROUTER_Q8K, COST_GATE,
  DRAFT_CUM), on engine-v0217stock: the identity gate's ST recipe, applied to P2.
- **B:** the daily as configured: configs/P028x.json on engine-r23afetch.
- **POS (must PASS):** P2 + STRATA_GR_V3=0, a known rounding-level change. Why:
  - it is the same read the fork replaces, in another summation order (fused_gr.cu: "the two-kernel read above (another
    summation order): STRATA_GR_V3=0 / 1");
  - it was the default before v3, and gr_parity holds both reads to rounding;
  - it acts in exactly the windows the fork acts in.
- **NEG (must FAIL):** P2 + STRATA_ROUTE_TAIL_SKIP=4. A missed expert that every token of the window routes at rank 4 or
  lower (0-based, of the 10 routed) is neither copied nor computed, and contributes zero without renormalization.
  - With every expert on the CPU (all missed), up to 6 of each token's 10 routed experts drop out in all 48 layers, unless
    another row of the 7-row window ranks them higher. Probably 40-50 % of the routed weight.
  - That is clearly beyond rounding: a structural change of the MoE output, in the windows the gate scores.
  - It is upstream's own switch: rank 7 was its default until 0.1.62, withdrawn 11-19 because users reported lower
    quality (generate.cpp: "KL 0.0126 against exact routing" at rank 7, mostly resident).
  - The engine logs its action ("route tail skip: N missed experts skipped"): N > 0 is required in NEG and absent from
    every other arm.
  - Rank 4 rather than 7: at rank 7 the loss may sit inside a ~0.1 band, and a passing NEG would leave the gate NOT
    DECIDED.
- **P2:** the port as configured (fork off). INFO: the fork's own effect.
- **CAND:** P2 + STRATA_GR_FORK=1. Judged by the rule.
- **ANCHOR:** REF again on documents 1, 7, 13 and 19 (one per kind, 14,550 tokens). It must be byte-identical with the
  calibration's REF rows.

**The verdicts:**
- **CALIBRATED:** all of these must hold:
  - REF, ST, B, POS and NEG read every document cleanly;
  - POS PASSES the rule;
  - NEG FAILS it, with its tail-skip line present;
  - nothing else acts as a tail skip.
- **NOT CALIBRATED - TOO TIGHT:** POS fails.
- **NOT DECIDED - BLIND:** NEG passes.
- **NOT DECIDED (named):** an arm is incomplete or void.
- **Stock and the daily** "pass" by construction: they define the band. INFO: each is judged against the other alone
  (leave-one-out). Flagged (8.6).
- **The candidate:** CAND PASS / FAIL, only on a CALIBRATED band and a reproducing ANCHOR. Otherwise NOT DECIDED.
  Nothing switches; Karl decides on the fork.

**Minutes** (98,354 tokens at ~80 tok/s = ~21 min an arm; a start ~0.5; open / end ~3):

| gap | arms | expected with 8080 down | deadline for new arms | worst case | latest weekday begin |
|---|---|---|---|---|---|
| **cal** | REF ST B POS NEG | **~113 min** | 130 | 170 | ~15:10 (the starter by ~15:00) |
| **cand** (after cal's CALIBRATED) | ANCHOR, CAND, P2 | **~50 min** | 60 | 95 | ~16:25 (the starter by ~16:15) |

- **Two gaps, not one:** cal's verdict comes first ("Calibrate it first"), and a single gap would take 8080 down ~160 min.
- Each later change needs one cand-type gap (ANCHOR + its own arm, ~27 min) while the calibration rows stand. A new daily
  re-runs B.

## 7 What is built (phase 2), and the rules for the gate

- work/r26/gate-nll/ holds:
  - the driver: identity gate's machinery kept verbatim; parts `cal` and `cand`;
  - the rules: their docstring is the frozen rule text; the window = gate 2B's window_ok, imported from its rules file;
  - the runner and the env watch;
  - the corpus and its builder;
  - the starter, the mock test and RUN-ORDER.txt.
- No .ready.

## 8 Open questions for Karl

1. **Sign.** kernel_rule3's form is |d| for stock and the daily, signed d for the port. If stock sits 0.08 below REF and
   the daily at REF, the band is 0.08 and a port 0.08 worse than the daily passes. The stricter alternative: signed band,
   the port no worse than the worse of the two. Which?
2. **"Within the interval"** = fail only when the excess over the band is shown at 95 % (proposed)? Or pass only when
   being inside it is shown (a third state, often NOT DECIDED for rounding changes)?
3. **The document rule:** Bonferroni z = 2.865 over 24 documents. The margin combines a 256-token block bootstrap inside
   each document with tau, the calibrators' own disagreement on a document. POS must also pass this rule.
4. **The circularity:** the daily and REF both run the fork. Should the fork's own paired effect, CAND - P2, also be held
   to POS's (GR_V3=0) size as a rule, not INFO?
5. The reference: P021n (gap 8's), or another fixed build?
6. **"Stock and the daily must pass":** under the rule as written they pass by construction, since they define the band.
   The calibration's information is POS / NEG; each calibrator against the other alone is INFO. Enough?
7. NEG at tail-skip rank 4. Add rank 7 as an INFO arm (+21 min) to show where the threshold lies?
8. Two gaps (~113 + ~50 min with 8080 down), or one of ~160?
9. ST = P2 minus our five switches on stock (the identity gate's recipe), or stock at upstream's own defaults?
10. CPU experts in the scorer (deterministic, the same on all builds) rather than a pinned GPU tier closer to served
    arithmetic?

Measured and drafted with Claude Code.

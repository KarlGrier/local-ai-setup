# Speedy (DevDock-AI/Speedy): desk read, prompt path and long context (2026-11-19)

**What was read:** Speedy 0.4.12 (commit 7d500de, 11-19). Its README, SPEEDY.md, NOTICE, CHANGELOG, docs/SPEEDY_DEFAULTS.md,
docs/TUNING-HISTORY.md and docs/BENCHMARKS.md, the 2x RTX 3080 presets, and the source of its own switches.
- The copy was a read-only shallow clone in work/day-1119/speedy/repo (131 MB; removed 11-19, Karl). Nothing in it was built
  or run.
- Its AGENTS.md was not followed.
- Every switch was looked up in the daily's tree (strata-r22p028x, v0.2.8 + ours), stock v0.2.16 and the port, and in
  research/engine-speed-1117/IDEAS-COVERED.md.

**The license is not plain MIT.**
- Speedy's own code is under the "Speedy Personal & Non-Commercial License v1.0" (LICENSE; GitHub shows NOASSERTION).
- Only the code it took from Strata, and the upstream PRs it carries, stay MIT.
- So we take ideas, or the upstream PRs themselves, and never copy Speedy's own code: K1, the three elastic switches in
  section 3, and STRATA_PIPELINE_PENALTIES.
- Base: Strata v0.2.7.1 (46c152a1), in the old layout.

## 1. Cold prompt speed: we are level or ahead

| | 60K | 120K / 128K | 200K | cold 200K |
|---|---|---|---|---|
| Speedy, 2x RTX 3080 10 GB, IQ3_S (unlocked) | 4,074 | 4,284 | 4,264 | 47 s |
| Speedy, 1x RTX 3080 10 GB, IQ3_S (unlocked) | 2,347 | 2,303 | 2,248 | 89 s |
| **ours, the daily (stage-1 B, IQ3_S)** | - | **4,598** | **4,382** | **45.8 s** |
| ours, the v0.2.16 port (stage-1 P) | - | 4,497 | 4,289 | 46.8 s |

Prompt rates are in tok/s. Ours come from results/r25/STAGE1-RESULT-1119.md: cold_client prompts of 16K / 128K / 200K,
where 16K gave 4,485 (B) and 4,369 (P).

- **The daily is ahead:** +7 % at 128K against their 120K, +3 % at 200K, and 1.2 s faster on a cold 200K. The port is
  level, and the stage-2 PREFILL_V2 port is expected to win back its ~2 %.
- **Where their speed comes from: the second card.** One 3080 reads 2,303 tok/s at 120K; two in a layer split read
  4,284 (+86 %). Each of their other switches is worth a few %.
- **Not a like-for-like comparison:**
  - different hardware: their two equal 10 GB cards with the FP16 tensor rate unlocked by gpu-unlock (+10-12 % prefill),
    8-channel DDR4-3200 and a 32-core Threadripper, against our 5080 reading the prompt beside a 4060 Ti helper cache,
    with dual-channel DDR5-6000;
  - a different harness: their speedbench "real prompts" against our cold_client.
- **Their decode is not lossless.** Their 163 tok/s on IQ3_S runs STRATA_VERIFY_DEFER_CPU=1 (#2689 / #2690). By their own
  defaults page it changes the decode arithmetic: light CPU rows join the residual one layer late. Our 167 is lossless.

## 2. Prompt-path techniques: what we have and what we don't

| technique | Speedy | upstream | ours | verdict |
|---|---|---|---|---|
| **KV prefetch in prefill** (STRATA_KV_PREFETCH=1: the next attention layer's streamed K/V upload overlaps the current layer) | default; Q2 +1.5 % at 32K, +1.4 % at 128K | opt-in in the daily's tree and in v0.2.16 | **never set, never priced** (not in IDEAS-COVERED) | **NEW, the cheapest candidate.** Our K/V past 32,768 resident cells streams from RAM on 128K / 200K prompts, which is exactly where it acts. It is a stream overlap, so it should be exact: a one-flag test on the port (exact7 + long40 KL + cold 128K / 200K) |
| #4283 routed prompt stream (STRATA_PREFILL_ROUTED_STREAM) | UD-IQ4_XS only: +8-10 %; no gain on IQ3_S / Q2 ("they stream little") | opt-in in v0.2.16 | never priced | **NEW, low.** A one-flag test on the port; expect ~0 on IQ3_S |
| #4039 smaller prompt scratch (PF_GROUP_SCRATCH, PF_HC_REGION) | default: a bigger auto chunk on 10 GB cards (IQ3_S 4,864 -> 7,680, +22-24 %) | opt-in in v0.2.16 | we already run the 16,384 cap ("prompt chunk auto: 16384" in the stage-1 logs); PF_HC_REGION with PREFILL_V2 was dropped (not exact) | covered: nothing to gain at our cap. Look again only if Qwen4's buffers push our auto chunk under 16K |
| INT8 IMMA prompt attention (PROMPT_ATTN_IMMA=1) | default; +2.0 % at 32K (checks: parity, suite, needle 3/3) | opt-in | dropped: changed top-1 picks below the floor; retest backlogged (D3) | covered. Their checks are weaker than our KL band, so D3 stands |
| two-pass QSA select (#4119, SELECT_TWO_PASS) | UD-IQ4_XS +0.2 / +1-2.5 / +1.6 % at 60 / 120 / 200K | in v0.2.16 | on the Qwen4 day-one list | covered |
| HC projections in Q8 (STRATA_HC_Q8=1) | every preset; IQ3_S prefill +3.7 %, decode +6.0 % | upstream switch | dropped: the prompt and decode read different values (not exact) | covered; stays dropped (lossless only) |
| split tensor-core GDN (STRATA_GDN_TC) | 0 on IQ3_S; 1 on the UD packs (+1-4 %) | default on some cards | dropped: failed the 40-prompt KL band (G2) | covered |
| KVA (approximate late-layer state for long cold prompts) | not used | opt-in | - | not for us: approximate by design |
| **a two-card layer split with a pipelined prompt** (--layer-split, --pipeline-windows 2, --trim-stage-weights, STRATA_PREFILL_HELP; carried PRs #3821, #3648, #3742, #3306, #4020; Speedy's STRATA_PIPELINE_PENALTIES) | their main prompt lever | the base flags are upstream; the carried PRs are not in v0.2.16 | dropped for the 5080 + 4060 Ti (r5, r10: would not fit, or 3x slower) | not on this hardware. Revisit only with a second card of the 5080's class |
| message-boundary checkpoint, prompt-cache-tail checkpoint | not used by default | opt-ins | our chat cache; neither priced | low. Warm turns with an edited last message only, not cold speed |
| CPU prompt share | 0 on their box | auto | 0.4 below 1,792 tokens (measured, r16 / r19) | covered; it depends on the hardware |

## 3. Long context and the 1M tier (for the Qwen4 kit)

**How Speedy reaches 1M** on 2x 10 GB with 128 GB of RAM:
- **RoPE:** static YaRN x4 over a 262,144 original context: `--rope-scaling yarn --rope-scale 4 --yarn-orig-ctx 262144
  --max-context 1048576`. The native presets stop at 229,376.
- **K/V:** int8, 20,480 cells resident in VRAM, the rest streamed from pinned host RAM, with KV prefetch on.
- **Upstream v0.2.7.1 alone at 1M** sizes several buffers for every cell of --max-context:
  - Q2_0 started with 12.38 GiB of pinned K/V and a 512-token prompt chunk (a cold 302K prompt: 449 tok/s, ~11 min);
  - IQ3_S and the UD quants failed at start, because the 512-token chunk's buffers did not fit beside the dense weights.
- **Speedy's own fixes.** All four are opt-in and described as bit-exact, and all four are Speedy-licensed (ideas only):
  - **K1 `STRATA_KV_STAGE_REQ=<cells>`:** the streamed-K/V staging pool is sized by the request (the larger of `<cells>`
    and the request's end) and laid out again when a request needs more. At 1M on Q2_0 the auto chunk went
    512 -> 4,608, and a cold 300K prompt 466 -> 1,527 tok/s (3.3x).
  - **`STRATA_IDX_ELASTIC`:** each QSA layer's indexer keys (128 MiB a layer at 1M) sit in a reserved VMM range, with
    physical pages mapped as the context grows. The addresses never move, so captured graphs stay valid.
  - **`STRATA_KV_HOST_ELASTIC`:** the host copy of the K/V is reserved MAP_NORESERVE for --max-context. Only the prefix
    in use is page-locked, and it is given back afterwards.
  - **`STRATA_ROPE_HOST`:** the RoPE cos / sin tables (256 MiB a card at 1M) live on the host.
- **Upstream v0.2.16** has its own elastic VRAM K/V (`--kv-grow`, STRATA_KV_GROW=1) but none of the four above (0 hits in
  v0.2.16's engine).
- **Their results:**
  - a growing coding session reached 1,017,288 tokens in 26 turns (18 min) with 93-96 % of each turn cached;
  - 9/9 recall checks at 163K-976K, and 47/48 needles up to ~1M;
  - their one UD-IQ4_XS preset grew from 0 to 1M with 9/9 recall.

**For the Qwen4 kit:**
1. **RoPE:** if Qwen4's native context is 1M or more, no YaRN. If not, note that static YaRN acts at every length: check
   short-context quality with it on (the suite, the long40 KL) before any 1M preset, and keep a native preset as the
   daily.
2. **Price the buffers sized by --max-context first.** At `--max-context 1048576` on the 5080, read the start log for the
   staging pool, the indexer keys, the RoPE tables, the pinned host K/V and the auto chunk. Speedy's 512-token chunk is
   the failure to look for. Our 256K daily still gets the 16,384 chunk, so none of this binds today.
3. **RAM:** Qwen3.8 Q2_0's int8 K/V at 1M was 12.38 GiB pinned. Beside our ~58 GiB expert arena, the 12 GB MemAvailable
   floor and 96 GB of RAM, a 1M K/V may not fit. Measure with Qwen4's own K/V per token.
4. **Reuse makes 1M usable:** 93-96 % of each turn came from the cache. Ours is the chat cache plus upstream's
   conversation cache and its SSD tier (pinned off in the port so far).
5. **Gate additions:** needle recall to ~1M and growth recall, beside the KL rules.

## 4. Others they carry that we have not priced (low; mostly no gain on their machine)
- **#3919** K/V ring sized from depth (KV_RING_ADAPT): no gain there; not in v0.2.16.
- **#4567** 32-cell QSA decode chunks: near-exact (decode, needs a quality gate); not in v0.2.16.
- **#3310** prefill keep and **#3309** warm-up prompt: their A/B is pending; neither is in v0.2.16.
- **#3307** drafter memory lent to long prompts (MTP_ROOM_MIN): in v0.2.16; never priced by us.
- **C4** PSI-driven shedding of parked conversations (from Basalt #113): robustness only.
- **J13** pin-by-need slot pricing: we dropped pin-by-need (single GPU only).

## 5. Backlog (no porting now; results/BACKLOG-1027.md section X)
1. **KV prefetch:** a one-flag test on the port: exact7, long40 KL, cold 128K / 200K. It fits stage 2's "pinned
   defaults one at a time" slot or comes right after it.
2. **The Qwen4 1M kit:**
   - read the --max-context-sized buffers from the start log;
   - re-implement the elastic staging pool, indexer, host K/V and RoPE ideas only if the small-chunk failure shows;
   - check YaRN quality if Qwen4 needs it.
3. **Routed prompt stream:** a one-flag test (expect ~0 on IQ3_S).
4. **The message-boundary / tail checkpoint** for edited last messages (warm turns): low.

**Not taking:**
- gpu-unlock: excluded by Karl;
- STRATA_VERIFY_DEFER_CPU and KVA: lossy;
- STRATA_HC_Q8: not exact;
- IMMA: the D3 retest stands;
- the layer split: needs other hardware.

Measured and drafted with Claude Code.

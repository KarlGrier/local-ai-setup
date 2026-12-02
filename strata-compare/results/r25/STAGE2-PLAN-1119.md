# v0.2.16 port, stage 2: the plan (2026-11-19, after Karl's stage-1 OK)

**The engine:** engine-r25p0216s2, the port's 39 commits on v0.2.16 (branch r25-port0216, head 981f2ab47). It adds to
stage 1:
- PREFILL_V2, 4 commits (review CLEAN WITH LOWS);
- the strict undeclared-call rule, 981f2ab47 (under review).

The build started 12:22 (unit build-r25p0216s2).

**The stage-2 config (P2)** = the stage-1 config plus:
- STRATA_PREFILL_V2=1;
- **STRATA_GR_FORK=0**, because the fork is not lossless on v0.2.16 (results/r25/KLSTOCK-RESULT-1119.md);
- every v0.2.16 default still pinned off;
- "undeclared_tool_calls": "call";
- "tool_markup_retry": false.

**The gate tooling changes:**
- PORT_COMMITS=39, GUARDS_RE "7 checked";
- present_s1's exclusion of the "v2 kernels" start line goes (that line must now appear);
- the fork's absence is checked in the start log.

Stage 2 runs as four short gates in this order, each with one review, a `.ready`, a starter unit and the work window,
and each reusing the stage-1 gate's machinery (work/r25/gate-0216s1/). Nothing switches. The daily switches only with
Karl's OK.

## 2A: correctness on the GPU (first; about 60-90 min with 8080 down)
- **prefill_fused_v2_test on both cards** (part 3: H and the down rows bitwise against experts_native with v2 off).
- **exact7 at pin 2500:**
  - P2 repeats itself;
  - P2 with our switches off = stock v0.2.16 (the stage-1 form).
- **long40 KL (kernel_rule2 + kernel_rule3) on P2.** Expected: the same bytes as stock S16E, because v2 is bit-identical
  and the fork is off. Any differing file is reported.
- **The sampled-distribution test** (work/r23/sampled-qwen/sq.py, its served form) on P2 against the daily's stored
  baseline.
- **The speculative-path state fixtures** (work/r24/gaps/fw_harness.py forced paths) on P2.
- The patch guards (7 checked) and the GPU unit tests as in stage 1.

## 2B: speed (about 70 min with 8080 down)
- **Decode:** 4 v 4 against the daily on the seeded six, acceptance-adjusted, the verdict required at slopes 2.3 / 3.03 /
  4.2. This is new without the fork; stage 1's "at least as fast" had it.
- **Cold prompts at 16K / 128K / 200K and warm follow-ups at 16K / 128K / 200K, with the needle answers.**
  - PREFILL_V2 is expected to win back stage 1's ~2 %.
  - Short chunks under 1,024 tokens now take v2, where the daily ran MMQ: they get their own row.

## 2C: the serve gates, pictures and Qwen4 shapes (mostly CPU, one short GPU part)
- **CPU:** the serve suite (1,997 / 0 at the desk) and fence4.
- **The live tool-call test** (the work/r22/gap16-toolcalls.sh form), with "undeclared_tool_calls": "call".
- **The mismatch guard** (the work/r23/gap-port0211.sh form).
- **The server-process pins** (STRATA_STREAM_WRITE_TIMEOUT_S, STRATA_BLOCKING_CONSOLE) reach the launcher.
- **keep=1's engine half** (a kept session that is not continued is dropped), checked live.
- **Pictures:** v0.2.16's own reader (CPU) against the daily's mtmd exe: the answers and the time per picture.
- **The q4 shape parity programs** (the work/r23/shape-gap/gap-shape0213.sh form): the port replaces r23-port0213 as the
  Qwen4 base.

## 2D: the pinned defaults, one at a time (after 2A-2C pass)
1. **KV host DMA first.**
2. **STRATA_KV_PREFETCH right after it** (Karl 11-19, from the Speedy desk read; an upstream opt-in, never priced here):
   - the exactness check (exact7 + the long40 KL; it is a stream overlap, so byte-identical is expected);
   - cold 128K / 200K, faster beyond the 1 % noise. It acts where our K/V streams, past 32,768 resident cells.
3. **v0.2.17's new defaults** (Karl 11-20: added after KV host DMA and KV prefetch, priced one at a time against P2; each
   must be bit-exact on our setup, the 2D method):
   - STRATA_L2_PF;
   - STRATA_Q80_ROWS1;
   - STRATA_EXP_MODE=8 (upstream: the three together +2.0 % decode on a 5090, BASE-05 identical);
   - STRATA_POOL_DEP (upstream: the CPU pool window -2.9 %, bit-exact);
   - then the link-aware CPU prompt-share rule with VNNI rows (short prompt chunks).
   These are decode defaults, so each needs exact7 plus decode on the adjusted metric. The prompt-share rule needs the
   short-prompt rows and exactness.
   ~~Time a cold daily start before / after #5800~~: DROPPED (Karl 11-20). #5800's multi-threaded load-time conversion is
   only in the opt-in strata-split engine, not in ours.
   STRATA_ADAPT_FETCH=2 is now upstream's default on sm_120 cards of 16 GiB or less, but for one-card runs only (helper
   cards turn it off). Our helper-aware patch stays.
4. Then MTP batch F16, window warm, the oomd pacer, the SSD tier, conversation spill and OWN_CPU_QUANT.
4. **The tool-markup retry together with our rule: Karl decides**, after a tool-corpus A/B. The helper's report-only
   observation: a strict undeclared call goes out as a call and the retry does not fire; non-strict markup is retried.

Each item is its own arm against P2: exactness (exact7 / KL) where it can change numbers, and speed on the adjusted
metric.

## The fixtures gate (Karl 11-19: rule (c))
- **The engine:** engine-r25p0216rr, branch r25-port0216-rr: the port + r24's window record / replay (c23e7884b +
  8dc402a3b), never served. Its two commits get one review first.
- **The rule is exact.**
  - An exact twin arm, FXalt, replays the same fixtures with other tokens in the rejected rows. With a clean rollback,
    its committed results must be **byte-identical** to FX's.
  - This replaces r24's ratio rule. That rule failed narrowly in A1 (lt 1.023 [0.976, 1.076]), and it is a coin flip for
    a clean engine.
- **The control arm has two parts:**
  1. **The premise check.** The window kernels must give each row the same bits whatever the other rows hold (row
     independence). Without it, FXalt could differ for reasons that are not the rollback. A difference here makes the
     gate NOT DECIDED, not PASS.
  2. **A deliberately broken variant that must FAIL** (Karl 11-19). It is a fault switch in the diagnostic engine only,
     for example rejected work not rolled back, or the wrong draft depth restored. It must make the exact twin comparison
     FAIL, which proves the fixtures can catch a real bug. If the broken variant passes, the fixtures gate is NOT DECIDED:
     the fixtures are blind.
- **The fault switch** (e.g. STRATA_WINDOW_FAULT=norollback / =depth) lives only on r25-port0216-rr. It is refused unless
  a replay is running, and it never reaches the port branch or any served engine.

## Before any switch: the final port-vs-daily speed comparison (Karl 11-19)
- It uses **exactly the config that would be served**: STRATA_GR_FORK=0 unless the fork's fix lands first and passes
  kernel_rule3, plus every adopted 2D default.
- That config is compared against the daily, not against an intermediate arm.
- If the served config changes after a speed gate (a 2D default adopted, the fork's fix), the comparison runs again on
  the new config before the switch proposal.

## Beside stage 2 (desk)
- **The fork:** find what in v0.2.13 -> v0.2.16 broke STRATA_GR_FORK. Our commits are identical; upstream's fused_gr.cu
  changed only for HIP; the suspects are the read's callers. Fix, then one long40 KL arm; back on only if kernel_rule3
  passes. It was worth decode +2.3 / +2.7 % when adopted.
- **The Speedy backlog** (results/BACKLOG-1027.md X): STRATA_KV_PREFETCH is now planned in 2D (Karl 11-19). Its 1M
  notes are in the Qwen4 day-one list (results/PORT-V0210-PLAN.md, "the 1M-context kit"). The rest stays backlog.

Measured and drafted with Claude Code.

## The picture A/B (Karl 11-20: answers and time per picture; ~14:20: the budget question)
- **Arms, all on the CPU:**
  - the daily's mtmd reader at its ~1,000-token budget, as the reference;
  - the port's own reader at ~1,000 picture tokens;
  - the port's own reader at ~2,000 picture tokens.
  The GPU reader is dropped for now (no VRAM given up); it is revisited only if the 2,000 budget is too slow on the CPU.
- **Pictures:** generated GUI screenshots with known truth, never captures of Karl's screen:
  - log panes with digits at 18 px and smaller;
  - status bars, timestamps, file sizes, IDs, menu labels;
  - the 26 px table as the control.
- **Measured:**
  - small-text accuracy: exact digits per field, and the character error rate on the small text;
  - the table rows / fields;
  - time to first word per screenshot, cold and repeated.
- **Karl judges** accuracy against time.

## Karl 11-21: the served config and the rest of the port (Monday-Tuesday)
**P3 = P2 + STRATA_GR_FORK=1 + STRATA_POOL_DEP=1 + vision max_tokens 2000.**
- `--short-read` stays 64. A threshold-40 arm is parked until after the switch, judged then by the NLL + KL rule.

Monday from 07:00, in order (one helper at a time, each gap reviewed):
1. **Desk:** the fork through the new KL condition, for the record, from the NLL gaps' stored top-64 rows (CAND and P2 v REF; the
   paired CAND v P2). If it fails: report it, do not act.
2. **The NLL gate's rule:**
   - add the KL condition (the candidate's mean per-token KL to REF, document bootstrap, inside the band of known rounding-level
     changes; NEG must fail it);
   - add STRATA_IQ_MT_MIN=1 as a second rounding-level calibration point beside stock v0.2.17;
   - review, then one short gap for the new arm (~20 min);
   - re-decide cal + cand at the desk.
3. **2C's spurious rule:** the build under test only, a paired per-request test against the daily (same requests and seeds); more
   requests if it lacks power; no pooling across builds. Then review.
4. **P3's config** and its checks (pins, the only-change check against P2).
5. **On P3:**
   - the sampled-distribution test;
   - 2C-serve (the served config changed: the fork, POOL_DEP, the picture budget);
   - q2n on stock v0.2.17 and the q4 shape programs on v0.2.17 (the Qwen4 base).
6. **The final served-config speed comparison,** P3 against the daily (gate 2B's form).
7. **The switch proposal** to Karl.

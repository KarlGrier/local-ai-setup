# Astra 6.2: the desk checks (2026-11-17)

Source: research/engine-speed-1117/Astra62_Ideas.pdf (KarlGrier/local-ai-setup). Karl 11-17: "Act on these, desk
first." Scripts: work/day-1117/x11/early_fetch*.py, work/day-1117/bv/bv_size.py, work/day-1117/astra/ (fetch_blobs
SASS).

## 1. BV's capture covers the served top-20: yes (no gap change)

**The served support** is the top_k of penalties(raw logit + per-request logit bias). Nothing else masks or changes
the logits (sampler.cu: one penalties stage, then top_k -> top_p -> min_p -> temperature).

**BV's requests** use neither:
- the confirm and c2 clients send no logit_bias;
- the R line records pen_rep = 1, pen_freq = pen_pres = 0;
- the server only passes a client's bias through and adds none.

**Tie order:** the sampler's top-k and the recorder's top_m both resolve ties to the lower token id.

**The one gap:** the record prints logits to 6 significant digits, so a printed tie at the top-20 cut can hide the true
order. bv_size.py now leaves such windows out and counts them. It also gives a 95 % interval from resampling whole
requests (item 7).

## 2. #01 copy timing: TRUE in our fork - and worth screening before X11 stage 2

**The code** (served tree; r24-diag3 only adds stamps). In the PCIe-share mode (2), a layer-step runs in a strict line
on the window stream:
1. flag-A wait;
2. the plan copy;
3. the VRAM groups;
4. the flag-B wait;
5. fetch_blobs + rebase_ptrs;
6. the PCIe groups;
7. the CPU-rows wait.

**What that means:**
- Flag B carries nothing in mode 2, since fetch_dma is called with n = 0 and raises it at once.
- The copy needs only the plan and its staging half, so it waits about 66 us for the VRAM groups for no reason.

**Today's `--pcie-mode dma` is no usable screen:**
- STRATA_ADAPT_FETCH refuses it, losing the admissions (worth +12.7 % when adopted);
- it writes no copy stamps;
- it carries upstream's empty-group flag-B race (#5093), which is fixed in v0.2.12+ and in r23-port0213, not in the
  daily's tree.

**Sizing from X9's stamps** (2,428 windows; 108,334 steps with misses; a model reproducing today's step span, 211.6 vs
209.5 us):
- **Moving the copy alone gains about 0.** In a PCIe step the CPU rows arrive about 243 us after the plan, after the
  PCIe groups (about 232 us). The step waits for the CPU anyway.
- **The gain needs re-balancing.** Once the copy hides behind the VRAM groups, more misses can go over PCIe and fewer
  to the CPU, which PcieAuto would find in free running.
- **An ideal per-step split today** (serial copy) is worth only 0.66 %: the auto share is near its best.
- **#01's own gain** (the best split with the copy started at the plan, minus the best split today):

| copy path | contention while overlapping the VRAM groups | gain (decode) |
|---|---|---|
| copy kernel on a branch stream | none | 5.3 % |
| | copy +10 %, VRAM +10 % | 3.3 % |
| | copy +25 %, VRAM +10 % | 1.1 % |
| | copy +25 %, VRAM +25 % | 0.9 % |
| | copy +50 %, VRAM +25 % | -1.4 % |
| copy engine (DMA) at the probed 57.8 GB/s (copy -43 %) | VRAM +0 % | 14.6 % |
| copy engine, a more modest rate (copy -30 %) | VRAM +5 % | 11.2 % |

**The model's optimism:**
- it charges no DRAM contention, although the faster PCIe reads run beside the CPU pool;
- it is an ideal per-step split;
- it uses one slice of stamps.

**Why it matters for X11:** #01 and X11 attack the same wait (the step's own PCIe copies), so their gains do not add.
On paper #01 captures a real part of X11's about 5 % (and more with the copy engine) without a predictor, staging
slots or wrong uploads.

**Screening needs free running** (or a higher pinned share). X11S's fixed-work replays pin the share at 0.40, which
hides the re-balancing. The existing stamps already time the serial path (plan w0, copy start ~w4, last byte w3, first
consumer ~w3). New stamps are needed only for the reordered path.

**Two variants to build:**
- **(1)** fetch_blobs + rebase_ptrs on a branch stream forked right after the plan copy, joined before the PCIe groups
  (the existing sh_cs_ / ev_fork_ / ev_join_ pattern), with an option for a smaller grid with several loads in flight
  (today's 384 x 256 grid occupies most of each SM for about 155 us). About half a day.
- **(2)** copy-engine DMA issued at plan publish, writing the admitted slots too (fetch_dma extended to dst2) and
  raising flag B in order (the #5093 fix). About 1.5-2 days.

## 3. #14 fetch_blobs: the division survives, the cost doesn't matter (no microbench)

Served engine, sm_120 SASS:
- the loop recomputes `k = i / per` for every 16-byte vector, through a 32-bit fast path (the 64-bit routine never
  runs at these sizes);
- about 54 instructions per vector, 26 of them the division: about 0.4-0.8 us of issue time against about 155 us of
  copy, under 1 %.

The real limit is one PCIe load in flight per thread (division, pointer load, PCIe load, store, in sequence). That
matters only for #01's smaller-grid variant, where a division-free loop with 4-8 loads in flight would be part of the
build.

## 4. #05 STRATA_QSA_ROWS: the bench exists; folded into the next new gap

- qsa_rows_bench is in our base: an EXCLUDE_FROM_ALL target, synthetic data at the real QSA geometry, `--rows` checks
  bit parity and times the rows kernel against today's.
- STRATA_QSA_ROWS is a per-card default only on sm_86 (removing it cost 0.5-1.2 points on a 3060 / A4000). It has not
  been measured on the 5080.
- The gap rules' test-binary step is X8-specific (its pass/fail line, its folder), so adding the bench to tonight's
  already-reviewed gaps would mean another review cycle.
- It goes into the #01 screen gap: one generalised test-binary step per context (16K / 64K / 131K / 200K), weighted
  afterwards by B1's width histogram.

## 5. #03 token recycling: after BV runs

BV records the target's top-64 per row and the committed tokens: the offline screen (a table keyed by recent committed
ids, a mixture proposal for the first draft, held-out sessions, the +0.12 commits a window hurdle) runs at the desk
on BV's records.

## 6. Qwen4 port list, 7. methods, the backlog

- #02 and #08, and the 128K / 200K warm-continuation measurement on the daily: results/PORT-V0210-PLAN.md.
- Resampling units and the held-out slope check: results/r24/METHODS-1117.md.
- #04, #06, #07, #09, #10, #11, #12 and #13 with Astra's kill tests: results/BACKLOG-1027.md section T.

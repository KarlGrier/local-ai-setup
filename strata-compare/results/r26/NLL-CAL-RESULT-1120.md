# The long-text NLL check, calibration: CALIBRATED by the gate's rules, with three findings for Karl (2026-11-20 evening)

**The gate:** work/r26/gate-nll/ (review CLEAN WITH LOWS).
- It ran 18:40-20:07, a measurement in Karl's evening window. 8080 was down 85 min; the kernel check after is ok. Nothing switched.
- **The corpus:** 24 documents, 98,330 scored tokens, through the decode windows. The form: the 5080 alone, every expert on the CPU pool.
- **REF:** P021n.

| arm | d = mean NLL minus REF (nats/token, 90 % interval) | KL to REF (top 64): mean / p90 / rows > 1 | top-1 changed | rule |
|---|---|---|---|---|
| ST (stock v0.2.17, our switches off) | **-0.0040** | 0.0132 / 0.0229 / 134 | 3,750 | sets the band |
| B (the daily) | **0.0000** | 0 / 0 / 0 | 0 | sets the band |
| POS (P2 + STRATA_GR_V3=0) | -0.0080 (-0.0136 .. -0.0023) | 0.0141 / 0.0234 / 126 | 3,636 | PASS, as it must |
| NEG (P2 + ROUTE_TAIL_SKIP=4) | **-0.0234** (-0.0414 .. -0.0054) | **0.1517 / 0.3268 / 2,352** | **12,969** | FAIL, as it must, but ONLY through the per-document rule (doc 13 +0.070 > 2.865 x 0.020); its aggregate passes |

The band is max(|d_ST|, |d_B|) = 0.0040; the minimum detectable excess is ~0.014 nats/token.

## Findings (Karl decides the rule)
1. **Mean NLL does not see the negative control's loss.**
   - The deliberately lossy arm (up to 6 of 10 experts dropped) has a LOWER mean NLL than the reference, though its KL is 11x stock's
     and 13 % of top-1 picks change.
   - The check catches it only through one document.
   - The per-row KL (kept as INFO by Karl's rule) separates it at once (0.15 v 0.013).
   - **Proposal:** add a KL condition beside the NLL rule (e.g., the candidate's mean KL to REF no larger than the larger of stock's and
     the daily's, within a bootstrap interval), or keep KL as INFO and accept a one-document negative control.
2. **The daily equals the reference in this form** (d 0, KL 0), so the band comes from stock alone.
3. **The circularity is real.**
   - REF and the daily both run the fork; stock and POS, both without it, score 0.004 / 0.008 nats/token LOWER NLL.
   - A fork-on candidate will likely sit near REF (d ~0) and pass the band trivially.
   - Karl's open question (hold the fork's own paired effect, fork on minus off, to POS's size) decides the fork. The cand gap (ANCHOR,
     CAND, P2) gives exactly that pair.

Measured and drafted with Claude Code.

## The candidate gap (21:25-22:08, a measurement; the kernel check after is ok)
Verdict by the gate's current rules: **CAND PASS**. The ANCHOR (REF again, on 4 documents) is byte-identical to the calibration gap.

| arm | d v REF (90 %) | KL to REF mean / p90 / > 1 | top-1 changed |
|---|---|---|---|
| CAND (the port + STRATA_GR_FORK=1) | **+0.0000** (+0.0000 .. +0.0000) | **0 / 0 / 0** | **0** |
| P2 (the port, fork off) | -0.0040 (-0.0095 .. +0.0016) | 0.0132 / 0.0229 / 134 | 3,750 |

**What it shows:**
- **In this form, the port with the fork on computes exactly what the daily and P021n compute** (identical to REF).
- **The port with the fork off is identical to stock v0.2.17** (the same KL and the same 3,750 changed picks as ST).
- **The fork's own paired effect,** d(CAND) - d(P2), is **+0.0040 nats/token (90 % -0.0016 .. +0.0095)**: not distinguishable from
  zero.
- **It is the same size as the positive control's** d(POS) - d(P2) = -0.0040 (a known rounding-level change of the same read: another
  summation order).
- **The KL sizes agree too:** fork on v off 0.013, POS 0.014.
- **Under the circularity rule proposed to Karl** (the fork's paired effect no larger than POS's, within the interval), the fork
  passes. Karl decides.

## For the record (Karl 11-21): the fork through the new KL condition, desk only (11-23 08:00)
From the NLL gaps' stored top-64 rows (work/r26/gate-nll/scratch/kl-record-1123/; the gate's kl_top and document bootstrap, 10,000,
within kinds).
- **The stored rows are byte-identical in two groups:**
  - REF = B (the daily) = CAND (the port + fork), all score.tsv 9d5a31c2d97f;
  - ST (stock v0.2.17) = P2 (the port, fork off), 208ad79f679e.

| pair | mean per-token KL | 90 % interval |
|---|---|---|
| REF -> ST (stock v0.2.17: calibration point 1) | 0.0132 | 0.0101 .. 0.0165 |
| REF -> POS (GR_V3=0: a known rounding-level change) | 0.0141 | 0.0109 .. 0.0175 |
| REF -> NEG (lossy: must FAIL) | **0.1517** | 0.1272 .. 0.1809 |
| REF -> CAND (the port + fork) | 0.0000 | 0 .. 0 |
| **P2 -> CAND (the fork's own effect)** | **0.0132** | 0.0101 .. 0.0165 (the other direction: the same) |

**Reading (for the record; nothing acted on):**
- The fork's own KL effect is exactly stock v0.2.17's distance from the daily, because the files are identical. That is inside the
  known rounding-level changes (stock 0.0132, POS 0.0141).
- The negative control sits ~10x above them and fails clearly.
- The second calibration point, STRATA_IQ_MT_MIN=1, is still to be measured (one short gap).
- **For the record: PASS.**

## 11-23 08:27-08:51: the second calibration point (part mt) and the KL condition: NOT CALIBRATED - TOO TIGHT
**The gate:** the KL condition built and reviewed (CLEAN WITH ONE SHOULD, about a future cand). Rules a0ea87fd8433. Part mt = ANCHOR + MT.
- **MT** = the daily + STRATA_IQ_MT_MIN=1 (kernel choice) in the gate's form.
- **The ANCHOR** is byte-identical to the 11-20 REF.
- **MT acted:** its rows differ from the daily's at all 98,330 positions.

| arm | NLL d v REF | mean KL(REF \|\| X) (90 %) | top-1 changed | KL condition (band = max(ST, MT) = 0.0133) |
|---|---|---|---|---|
| ST (stock v0.2.17) | -0.0040 | 0.0132 | 3,750 | calibration point |
| **MT (IQ_MT_MIN=1)** | **+0.0013** | **0.0133** | 3,643 | calibration point |
| POS (GR_V3=0, a known rounding-level change) | -0.0080 | 0.0141 (0.0109 .. 0.0175) | 3,636 | **FAIL** (excess +0.0007, 5th pct +0.0003) |
| NEG (lossy) | -0.0234 | 0.1517 (0.1272 .. 0.1809) | 12,969 | FAIL (5th pct +0.1154) |
| CAND (the port + fork) | 0.0000 | 0.0000 | 0 | PASS |
| the fork's own effect, P2 -> CAND | +0.0040 | 0.0132 (0.0101 .. 0.0165) | - | inside (= ST's distance exactly) |

The NLL band stays 0.0040 (ST sets it; MT's d is 0.0013). NEG is still caught by NLL only through document 13.

**What it shows:**
- **The three known rounding-level changes cluster at a mean KL of 0.013-0.014.** The paired document bootstrap is so tight that POS,
  only 6 % above the band, reads as "shown above".
- **So the KL condition as specified fails a known-good change.** The calibration is NOT CALIBRATED - TOO TIGHT.
- **The negative control is 11x above the band.** Any sensible tolerance separates the two.
- **Proposal (Karl decides):** use the yardstick rule's established tolerance (Karl 10-26: "mean ... <= 1.10 x the larger reference").
  - The KL condition becomes: the candidate's mean KL <= 1.10 x max(KL_ST, KL_MT), judged on the bootstrap's 5th percentile as now.
  - On today's data: POS 0.0141 <= 0.0146 → PASS; the fork's 0.0132 → PASS; NEG 0.152 → FAIL. CALIBRATED.

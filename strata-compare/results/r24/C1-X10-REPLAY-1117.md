# C1 and X10 desk replays on B1's capture (2026-11-17)

Karl 11-17: "the C1 and X10 desk replays on the B1 capture are fine. No gaps."

Data: B1's private capture (tmp/r24-b1-private/gaps/B1): the v2 routing trace CAP.bin and the window record CAP.wrec.
The capture covers 275 requests, 102,190 decode windows, 333,124 committed tokens and 16.0 M prompt ids. Scripts and
logs: work/day-1117/c1/ (c1_replay.py, x10_costs.py, x10_replay.py, x10_replay_lm.py, *.log). The scripts compare token
ids as integers only (never decoded) and print aggregates only. Under your 11-13 rule, X10 is LOW-CONFIDENCE: 3
sessions, 2 of them one-shot Jan runs.

## C1: PCIe miss selection by this window's saved time -> NO-GO

The plan's gate: C1 is built only if the replay picks different experts AND that saves time at a fixed count.

- **Today's rule** (A0 Q10): the m PCIe picks are the layer's top-m misses by accumulated routing usage.
- **The alternative:** rank by this step's row count, the CPU rows a pick removes. Ties keep today's pick.
- **Different picks: yes, a little.** The pick sets differ in 10.2 % of the 3.36 M layer-steps that had a choice, and
  4.5 % of the 8.86 M picks change. The change moves 3.9 CPU rows per window off the pool, out of 204.6.
- **Time saved: none.** Least squares over 4.50 M pool runs from the trace's own timestamps:
  pool time = 7.8 us + **39.9 us per CPU expert** + (-1.2 us per extra CPU row); residual sd 36 us.
  - The CPU pool's cost is the weight read per expert. 94.6 % of CPU jobs have a single row, and an extra row costs
    nothing measurable.
  - Even at a generous physical bound of about 4 us per row (the compute of one row at AVX-512 rates, hidden under
    the memory stall in practice), 3.9 rows per window comes to about 16 us of an 18.7 ms window: about 0.1 %.
- **The admission effect points the wrong way.** The picks double as admission candidates (A0: use >= 1.0 and
  >= victim + 0.5). Re-ranking by rows sends lower-usage experts as candidates, which can only lose admissions
  against today's rule. I didn't simulate it, because the static gain is already about zero.
- **What this means for the PCIe split:** at a fixed count, any m misses of a layer cost the CPU the same (same blob
  size within a layer). What matters is the count m itself, and that is PcieAuto's and BALANCE's job. BALANCE was
  worth about 0.3 % at equal acceptance (BASE-DRIFT-1117.md).

## X10: copy-window replay -> NO-GO as a match-length drafter (ceiling about 5 %)

Method:
- At every generated position, using only text already in the context (prompt + committed tokens), the replay finds
  an earlier occurrence of the last 4 tokens.
  - Most-recent variant: the newest occurrence.
  - Suffix-tree-like variant: the occurrence with the longest backward match among the last 16.
- Its continuation is a point-mass copy draft. The realized committed sequence scores it: the realized token is an
  unbiased draw for a one-hot draft.
- Pricing uses measured window costs from the trace (x10-costs.log, TRAILER host_sync - WINDOW host_ns):

  | window | rows | ms |
  |---|---|---|
  | lookup | 2 / 4 / 6 / 8 | 13.2 / 19.7 / 27.7 / 34.5 |
  | MTP | 2 / 4 / 7 | 12.8 / 17.3 / 27.1 |

- Every extra row costs about 3 ms, because each new row routes to new experts that the CPU or PCIe must serve.
  Today's MTP average is 5.74 ms per committed token. Fallback tokens are priced at each request's own MTP rate.
- Widths above 8 are unmeasured. They are priced at lookup:8 + 2.0 ms per extra row (low slope) or + 3.55 ms (high,
  the measured lookup slope).

Results (most-recent / longest-match variant):
- **Long repeats exist:** 13.8 % of generated tokens lie in a run of 16 or more tokens a causal copy could have
  predicted. **Today's lookup drafter commits 27 % of them**, and its windows add only about 0.04 % over an MTP-only
  model.
- **A causal trigger on match length can't use them.**

  | policy (copy when the backward match >= b, width W) | saving vs today |
  |---|---|
  | b >= 4, W = 8 | -44 % (most copies are wrong; each wrong row costs about 3 ms) |
  | b >= 16, W = 8 | -0.36 % / -0.4 % |
  | b >= 32, W = 8 (best at measured widths) | -0.15 % / -0.17 % |
  | b >= 32, W = 16, low slope (unmeasured) | +0.17 % / **+0.32 %** |
  | b >= 32, W = 32, low slope | -0.5 % |
  | **hindsight oracle**, W <= 8, copy only where it wins | **+4.9 % / +5.1 %** (the ceiling) |

- **Why the ceiling is only about 5 %:** a perfectly accepted 8-row copy window costs about 4.3 ms per token against
  MTP's 5.74. That saves at most about 25 % on the tokens it covers, and the coverage is 13.8 %. Wider windows raise
  the ceiling only if a row cost much less than about 3 ms.
- **"In time"?** The 4-token match finds every long repeat at its start, by construction. The problem is telling a
  good copy from a bad one, not finding it.

## Phase C status after these two replays

- **C1:** NO-GO, by the plan's own gate. The picks differ, but no time is saved at a fixed count.
- **Suffix-tree drafting (exact single-path rule):** NO-GO as a match-length drafter. Its best causal form is +0.3 %
  at an unmeasured width, far under the +3 % bar.
  - The 5 % ceiling would need a trigger that predicts copy acceptance nearly as well as hindsight. One idea is to
    copy only where the MTP drafter's own drafts agree with the copy for the first rows. It would be a new offline
    test; I'd put it on the backlog, not in Phase C.
- **Block verification and CPU kernels:** unchanged. Both still need the one short print-only logging gap (p / q at
  the verify rows; the per-step max(pool, GPU)).
  - A1's stamps add one input for the CPU-kernel question: the GPU waits for the CPU rows about 42 us per layer-step
    on average, about 2 ms of a window. That is the most any CPU-side speed-up can recover.

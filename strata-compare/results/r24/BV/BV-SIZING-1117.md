# Gap BV: block verification and token recycling, sized at the desk (2026-11-17 night)

**Gap BV** ran 22:29-22:38 (logging only, engine-r24diag3). Outcome: DONE, all 15 gates PASS, 8080 down 7 min, the daily back
PASS, kernel check ok (kcheck rc 0 after).

**Capture:**
- 3 record starts, each 8 requests (7 distinct prompts);
- 7,524 windows: 7,464 scored MTP windows, 48 non-MTP windows;
- 12 MTP windows left out for a printed tie at the top-20 cut (Astra item 1).

## 1. Block verification: NO-GO (+0.175 %)

`work/day-1117/bv/bv_size.py` (selftest 10/10). Output: `work/day-1117/bv/run-1117/size.json`.

- **Completeness PASS:** every MTP window has its T top-64 logit rows and T - 1 q lists summing to 2^24, and the q totals
  match the engine's own count lines.
- **The capture is valid:**
  - predicted accepted drafts per window 2.497 against 2.486 observed;
  - per depth, predicted and observed P(accepted >= d) agree within 0.5 points at every depth from 1 to 6.
- **The gain:** committed tokens per window +0.175 % (block vs token verification, same widths, so the same decode-time gain).
  - The 95 % interval from resampling whole requests (24 units) is +0.107 to +0.219 %.
  - This is far under the +3 % bar, so NO-GO. Block verification goes back to the backlog with this number.

## 2. Token recycling (Astra #03): KILL by Astra's own test

`work/day-1117/recycle/recycle_screen.py` (selftest 7/7, incl. a Monte Carlo check of the overlap formula and the
leave-one-prompt-out split). Output: `work/day-1117/recycle/screen-bv-1117.json`.

**The setup:**
- A table keyed by the last 1-6 committed ids stores the target's final top-20 distribution r. It is filled causally from
  committed rows only, either per request or per start, and never across starts.
- The first draft comes from q' = (1 - lam) q_MTP + lam r.
- A window's change = (sum min(p, q') - sum min(p, q_MTP)) x (1 + C), where C is the continuation after an accepted first
  draft. C is held at today's value, which is the optimistic assumption.

**The numbers:**

| | |
|---|---|
| first draft accepted today (root overlap) | 0.800 |
| continuation C (later accepts given the first draft accepted) | 2.13 |
| committed tokens per window today | 3.47 |
| table hit rate (any key length) | 75 % |
| held-out gain (policy fitted with one prompt left out) | 0.000 commits/window (no policy chosen) |
| in-sample best policy | none: no (key length, lam, gate, scope, store) beats today's drafter even in-sample |
| **oracle replay** (best key, lam and scope per window, chosen after seeing p) | **+0.062 commits/window** |
| Astra's hurdle | +0.12 commits/window |

- **Verdict:** the oracle stays under the hurdle, so KILL. This holds with a fine lam grid near 0 (0.01 / 0.02 / 0.05; the
  overlap is concave in lam).
- **Why:** the MTP drafter already puts 80 % of its first draft on the target's mass. The target's earlier distributions
  at the same recent ids are a worse guess than the drafter's own q, even when the table hits.
- **Lookup cost:** not charged, since there was nothing to charge it against.

**Next:** none for either idea this round. Astra's note to rebuild the keys for Qwen4 stands if it is revisited.

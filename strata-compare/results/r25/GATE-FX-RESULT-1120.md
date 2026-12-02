# The fixtures gate (rule (c)): NOT DECIDED, because the windows are not row-independent - parked for Karl (2026-11-20)

**The gate:** work/r25/gate-0216fx/ on the diagnostic engine engine-r25p0216rr (branch r25-port0216-rr, 44 commits,
never served).
- **Reviews:** review NOT CLEAN, fixed; re-review CLEAN WITH LOWS; argv fix CLEAN WITH LOWS.
- **Run 1** (01:52) was NOT AVAILABLE. The cause was a tooling bug: the server puts user_args last, and the copied argv
  check did not. Fixed and re-reviewed.
- **Run 2:** 02:06-02:26. 8080 was down 19 min; the kernel check after is ok, and the daily is back. Nothing switched.

Result: `FIXTURES NOT DECIDED (premise: COUPLING at request 0 window 1 row 0 (pos 24224): L/X differ)` in FO vs CTL,
FX vs FXalt and FXf vs FXbroken alike.

**What worked:**

| check | result |
|---|---|
| the fixtures | 7 of 7 forced rejections (mtp 1-6, lookup 7); FXalt = FX with the 7 fixture windows' 12 rejected rows replaced; CTLalt = RECL with 594 natural rejections replaced |
| every arm | records valid, fidelity identical, the same work (4,510 generated ids), slots equal (3238, 3300) |
| the rows | every row has its `| g` picks, an 8-id L line (%.9g) and an X line (the full-row hash): 5,607 each |
| fault lines | right in every arm |
| determinism | FX vs FXrep: **byte-identical** (1,391 windows, 5,618 rows: g, L, X) |

**What failed (the premise):**
- In the first changed window, **row 0's logits change when only the rejected rows' tokens change.** Row 0 is the
  window's first row, which is kept, and nothing about it changed.
- A window's rows are therefore not computed independently of each other on this engine. Once row 0's bits move, every
  later window differs too: 5,559 of 5,606 rows in FX vs FXalt.
- So the exact twin cannot tell a rollback leak from this batch coupling, and the gate says NOT DECIDED, as designed.
  It is not a FAIL.
- The design anticipated this: the premise "rests on one unmeasured premise" (row independence). Now it is measured,
  and it does not hold.

**What it means:**
- The verifier's logits for a kept row depend, at the bit level, on the other rows in its window, i.e. on the drafts'
  content.
- That fits the project's served-output contract: rounding-level and distribution-preserving, with identical served
  outputs not required (Karl 11-11). But it rules out a bit-exact twin on the served window path.

**The likely sources** (not yet isolated):
- the MoE half (routing of the window's rows: expert grouping, and the CPU pool's rows per expert);
- QSA's block selection over the window's rows;
- a batched reduction whose order depends on the rows.

**Options (Karl decides; the thread is parked):**
1. **Recommended: isolate the coupling, then keep rule (c) exact in a mode without it.** One short diagnostic gap would
   replay FX and FXalt with one candidate source removed at a time: e.g. every expert on the GPU or a frozen resident
   set, QSA dense, the CPU pool off. If one mode makes row 0 identical, the exact twin becomes decidable in that mode.
   The rollback code is the same in every mode, so that tests the rollback exactly. About 30-45 min of GPU plus desk.
2. Fall back to rule (b): no worse than r24 A1's interval, a statistical rule.
3. Another exact construction that does not need row independence. None is found yet.

**Meanwhile:** the rest of stage 2 goes on (2C, 2D). The fixtures stay REQUIRED before any switch.

Measured and drafted with Claude Code.

## Karl 11-20 ~07:05
- Isolate the coupling source first, then pick the rule.
- A natural-rejection leak is a FAIL if rejected work reaches model state (recurrent / GDN state, KV, PLE history, logits or sampling); if it only changes cache or placement state, it is rounding-level and judged with the divergence rule. Which kind ours are is reported after the isolation.

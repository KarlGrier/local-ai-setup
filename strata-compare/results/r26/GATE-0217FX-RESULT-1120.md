# The fixtures gate on v0.2.17, rule (c) exact: PASS, all three conditions hold (2026-11-20)

**The gate:** work/r26/gate-0217fx/ on the diagnostic engine engine-r26p0217rr (dc9a58817ebb: v0.2.17 + 44 commits,
branch r26-port0217-rr, never served).
- **Reviews:** the rebase CLEAN WITH LOWS (no clean-merge trap); the gate CLEAN WITH LOWS, with LOW 1 fixed (condition 2 cannot hold
  vacuously). Rules frozen e1c76a0be148.
- It ran 14:10-14:31. 8080 was down 19 min; the kernel check after is ok. Nothing switched.
- **The mode:** every arm runs in the frozen placement form plus **STRATA_IQ_MT_MIN=1, a test-only mode** (Karl 11-20). The served
  config keeps upstream's rule.

| Karl's condition | result |
|---|---|
| 1. the changed-rejected-rows twin (FX vs FXalt) byte-identical over the whole replay | **HOLDS:** 1,450 windows, 5,811 rows compared (g, L at %.9g, X = the full row's hash), 16 rows changed in the 7 fixture windows |
| 2. the natural-rejection twin (FO vs CTL) byte-identical over the whole replay | **HOLDS:** 1,443 windows, 4,617 rows compared, 1,199 rows changed in 644 natural rejections |
| 3. the broken variant (STRATA_WINDOW_FAULT=norollback) FAILS | **HOLDS:** FXf vs FXbroken first differ in the window right after the first changed window (request 0 window 2 row 0), as the fault predicts; 5,750 of 5,811 rows differ |

| premise | result |
|---|---|
| determinism | FX = FXrep |
| row independence with IQ_MT_MIN=1 | no in-window difference in any pair |
| the depth fault (INFO) | also leaks one window after the change |

**What it shows:**
- On v0.2.17 the port's rollback leaves no trace of rejected work. This covers the forced rejections (MTP and lookup drafts) and 644
  natural ones, bit for bit, over every later window.
- The fixtures can see a real leak: the broken rollback is caught at once.
- The coupling that blocked v0.2.16's run was the CPU pool's kernel choice, a placement effect (results/r25/GATE-CP-RESULT-1120.md).
  The test-only mode removes it without touching the rollback code.

**The fixtures requirement before a switch is met** on v0.2.17. Still open before any switch:
- the fork's text rule (the long-text NLL check, being designed);
- 2C-serve's tool-call rule (being re-judged under Karl's 11-20 rule);
- 2D;
- the final served-config speed comparison;
- Karl's OK.

Measured and drafted with Claude Code.

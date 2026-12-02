# Friday 11-20: summary for Karl (written ~17:20)

Nothing was switched or adopted, and no rule was loosened. The daily (P028x) served between gaps, and every gap's kernel check was
ok. The day's log is results/PORT-V0215-DESK-1118.md; every result file is named below.

## Results
| gate | result | file |
|---|---|---|
| the v0.2.17 rebase, identity | **PASS:** stage 2's correctness carries over byte for byte (exact7 7/7 v v0.2.16's reference, long40 0/40 differ) | results/r26/IDENTITY-0217-RESULT-1120.md |
| the coupling gap (v0.2.16) | the fixtures' coupling = the CPU pool's group-size rule (#152): **placement, rounding-level** | results/r25/GATE-CP-RESULT-1120.md |
| **the fixtures, rule (c), on v0.2.17** | **PASS, all three conditions:** both twins byte-identical (5,811 rows / 644 natural rejections); the broken rollback caught in the very next window | results/r26/GATE-0217FX-RESULT-1120.md |
| 2C-serve on v0.2.17 | FAIL under the old count rule only; **re-decided at the desk under your new rule: PASS in every part** (the rule change is in review) | results/r26/GATE-0217-2C-SERVE-RESULT-1120.md, results/r26/gate-0217s2c/redecide-1120.txt |
| 2D-v17 parts 1-5 | all bit-exact except the prompt share; **none adoptable under the strict rules** | results/r26/GATE-0217-2D-RESULT-1120.md |
| the helper card (on the daily) | **worth ~9.7 % of decode** (half its slots: ~5 %); ~0.16 % per 100 MiB of helper cache | results/r26/GATE-HELPER-RESULT-1120.md |

**2D in one line each** (decode adjusted at slopes 2.3 / 3.03 / 4.2):
- L2_PF: -4 %.
- Q80_ROWS1: within noise.
- EXP_MODE=8: -41 %.
- POOL_DEP: +0.55 / +0.60 / +0.67 %, which misses the strict rule only at slope 2.3.
- The prompt share: not exact (3/7), within noise.

## Built and reviewed, for Monday
1. **2D part 6 (`--short-read` 16 v 64):** TTFT on 8-512-token follow-ups at 16K / 128K, plus a frozen exactness pair. Re-review
   running.
2. **The tool-call rule** (a LOST confirmed by the arm's own parser and cross-checked with the daily's; one-sided spurious): fixes
   done, re-review Monday.
3. **The picture A/B** (the own CPU reader at ~1,000 v ~2,000 tokens v mtmd; 8 generated screenshots; small-text accuracy v
   first word): scoring fixes done, re-review Monday.
4. **The long-text NLL check:** built, reviewed CLEAN WITH LOWS. Calibration ~2 h, then the candidate ~1 h. It waits for your rule
   answers.

## Waiting on you
1. **The NLL rule**, the circularity question first. The reference P021n and the daily both run the fork, so I propose also holding
   the fork's own paired effect (fork on minus off) to the size of a known rounding-level change (STRATA_GR_V3=0). The other points
   follow my recommendations unless you object.
2. **The spurious tool-call test:** pooled across port builds as built, or the judged build alone with a paired per-request test?
   Today's paired counts: port-only 0, daily-only 4, both 3, of 54 requests.
3. **POOL_DEP:** adopt under the looser form (exact, +0.6 %, not slower anywhere)?

## Process slips (all harmless; logged)
- **Mine:**
  - a starter started while an unlisted build ran (stopped before its gap);
  - a helper briefed to build inside the live 2D gate while parts 2-5 still had to run from it (caught at part 2's .ready; reviewed
    files restored by sha).
- **Helpers:**
  - two read-only cd;
  - a self-matching pgrep (read-only);
  - small CPU reads outside nogap-run during two gaps (seconds, between measured starts).

Measured and drafted with Claude Code.

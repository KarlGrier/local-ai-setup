# The coupling gap: the fixtures' coupling is the CPU pool's group-size rule, a PLACEMENT effect (2026-11-20)

Karl asked (11-20) to isolate the coupling source first, then pick the rule, and to say whether a leak reaches model
state or only cache / placement.

**The gate:** work/r25/gate-0216cp/ on the diagnostic engine engine-r25p0216rr (v0.2.16, never served).
- **Reviews:** review NOT CLEAN (1 MUST: judge the whole replay, not only the first changed window); re-review NOT CLEAN
  (1 SHOULD: flag the ALL control when it differs later); re-review 2 CLEAN WITH LOWS. Rules frozen 08c0701ecf83.
- It ran 11:49-12:12. 8080 was down 23 min; the kernel check after is ok. Nothing switched. No FLAG lines.

**The method:** replay the fixtures gate's stored FX and FXalt in the frozen placement form. FXalt has only the 12
rejected rows of the 7 fixture windows changed. Each pair adds ONE switch that removes a candidate source; row 0 of the
first changed window must become byte-identical, and the whole replay is then compared.

| pair | switch | row 0 of the first changed window | whole replay |
|---|---|---|---|
| base (stored FX vs FXalt) | none | differs | 5,559 of 5,606 rows differ |
| **mt** | STRATA_IQ_MT_MIN=1 | **byte-identical** (g, L at %.9g, X) | **identical, all 5,606 rows** |
| ALL (the control) | all four | byte-identical | identical, all 5,606 rows |
| old | STRATA_OLD_IQ_MMVQ=1 | differs | 5,559 differ |
| att | STRATA_QSA_SPLIT_ATTN=0 | differs | 5,559 differ |
| dec | STRATA_DEC_BATCH=0 | differs | 5,559 differ |
| FX0 (in-gap baseline) | none | = the stored FX bit for bit (the replay is deterministic across gaps) | |

Slots are equal in every arm (3238, 3300).

**The source: mt, the CPU pool's group-size rule (#152).**
- Each CPU-held expert is computed once per window over the window's rows routed to it. A lone row takes the one-token
  dot kernel; two or more take the multi-token kernels.
- Both compute the row's own exact products. They differ only in the float addition order.
- So a rejected draft row that shares a CPU expert with row 0 changes **which kernel** computes row 0, never row 0's
  inputs. The size fits: row 0's top logit 33.137 vs 33.091.
- With STRATA_IQ_MT_MIN=1, every group, a lone row included, takes the multi-token kernels. Those give each row the same
  bits whatever the group size, and the coupling is gone.

**Karl's question: PLACEMENT, so rounding-level.**
- No rejected value reaches a kept row's model state (recurrent / GDN, KV, PLE history, logits or sampling). It only
  changes which kernel shape runs a kept row, which moves the kept rows' bits at the rounding level.
- So it is judged with the divergence rule, not as a FAIL.
- **Also shown:** with the coupling removed, the exact twin is byte-identical over the whole replay (all 5,606 rows,
  every later window included). Rejected work in the 7 fixture windows leaves no trace in what follows, so no rollback
  leak is visible.

**INFO (not a finding):** FXmt vs the stored FX differ from the first row. The switch changes every CPU expert's
arithmetic, as expected. The gate's word "NON-DETERMINISM" for this line is a mislabel. Determinism is shown by FX0 =
the stored FX.

## Next: the rule (Karl picks)
1. **Recommended: rule (c) exact, run in the mt mode.**
   - Re-run the fixtures gate with STRATA_IQ_MT_MIN=1 added to its frozen form:
     - the exact twin FX vs FXalt must be byte-identical (this gap already shows it for the fixture pair);
     - the natural rejections CTL vs CTLalt must be byte-identical too;
     - the deliberately broken variant (the fault switch) must FAIL.
   - The rollback code is the same in both modes; only the CPU kernel choice differs, so this tests the rollback exactly.
   - About 20-25 min of GPU.
   - The mt mode is for the test only. The served config keeps upstream's rule (STRATA_IQ_MT_MIN at its default).
2. Rule (b), statistical: no longer needed for the fixtures, since an exact construction now exists.

Before any switch, the fixtures must run on the v0.2.17 base too. The rr branch (record / replay + the fault switch) is
not rebased onto v0.2.17 yet.

Measured and drafted with Claude Code.

## Karl 11-20 ~13:05
- **Fixtures:** rule (c) exact, with the CPU pool forced onto the multi-row kernels (STRATA_IQ_MT_MIN=1) for the test
  only; the served config keeps upstream's rule. Rebase the record / replay branch onto v0.2.17 first and run it once
  there. All three must hold:
  - the changed-rejected-rows twin byte-identical;
  - the natural-rejection twin byte-identical;
  - the broken variant FAILS.
- **Later, off the critical path:** price STRATA_IQ_MT_MIN=1 for the served daily. If it costs nothing, served outputs
  would be more repeatable.

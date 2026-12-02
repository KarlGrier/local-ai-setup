# FE (Astra #01, "start this layer's known misses as soon as the plan is final"): build state and the screen-gap plan

Karl 11-17:
1. Build the copy kernel on a second stream now, with its tests and one short review.
2. Hold the copy-engine variant until X11S's copies arm has measured DRAM contention:
   - about 10 % or less: build it (admission writes plus upstream's race fix) and test both variants in one short gap
     with the QSA_ROWS bench (adjusted metric, 4 v 4, auto share free);
   - high: test the second-stream variant alone and tell him.
3. Either variant needs the same correctness gate as GBAL before adoption, plus a live-admission readback for the
   copy-engine one. X11 stage 2 waits for both results.

## Variant 1: built and reviewed

- **Code:** branch r24-fe (worktree strata-r24fe) = r24-x11 + 2 commits (7875304e9 and its review fix); recipe
  build-r24fe.sh, unit build-r24fe, engine engine-r24fe.
- **The switch, STRATA_FETCH_EARLY=1** (--pcie-mode 2 only):
  - right after the plan copy the window forks a branch stream, which runs the same fetch_blobs + rebase_ptrs into the
    same staging half and admission targets;
  - the window stream joins it before the PCIe groups;
  - STRATA_FETCH_EARLY_BLOCKS sets the copy's grid (default 384 x 256).
- **Stamps:** word 7 is the copy's start in both orders, and the stamp summary times the copy from it.
- **Review:** CLEAN WITH LOWS. Byte-identical by construction; fork / join sound on every path (ar_on, device_plan, G
  == 2); no races with the VRAM groups.
- **Measurement notes from the review:**
  - the branch's priority equals the default unless STRATA_GRAPH_PRIO=1, so measure FE and FE + GRAPH_PRIO as
    separate arms, and sweep the grid;
  - stamps add a launch to the serial arm only, so time speed with stamps off;
  - tests/cuda/fetch_early_test.cu checks grids and the fork pattern on plain streams. At engine level, exact7 at matched
    slots proves the early copy into staging. Correction (FE review, 11-17 night): exact7 runs the adaptive tier off
    (exact7.sh --adapt-swaps 0), so it cannot see the admission writes. Those are checked live by a read-back start per
    FE arm (STRATA_ADAPT_FETCH_VERIFY + STRATA_ADAPT_CHECKRES), and the FE comparisons need both (contract byte +
    also_policy).

## The screen gap (to propose to Karl after X11S; not built yet)

- **Correctness:**
  - exact7 FE vs base at matched slots, byte contract: 7/7 identical expected (same copy, same bytes);
  - the fixed-work replay's fidelity in every replay arm;
  - "off = unchanged": engine-r24fe with every new switch unset against P028x's stored exact7. This lets the
    acceptance-adjusted priors (r24diag2's) carry over: ADJ["engines"] gains r24fe only with that PASS and Karl's OK.
- **Timeline at fixed work** (B1's slice or the seeded six replayed, groups A B C F):
  - base vs FE vs FE + BLOCKS 168 / 84, interleaved, the share pinned;
  - per step: plan (w0), copy start (w7), last byte (w3), first consumer (max(w3, w4)), PCIe groups done (w2), CPU rows
    (w5);
  - this gives the direct overlap and the copy kernel's contention with the VRAM groups.
- **Speed:**
  - free-running, share free (PcieAuto re-balances), stamps off;
  - adj_tok_s, 4 v 4: base vs FE (best grid from the timeline); FE + STRATA_GRAPH_PRIO=1 vs base + GRAPH_PRIO=1 as its
    own pair if the timeline shows contention.
- **Test binaries** (a generalised test-binary step in the gap rules; today's is X8-specific):
  - fetch_early_test;
  - qsa_rows_bench --rows at 16K / 64K / 131K / 200K (Astra #05), weighted afterwards by B1's width histogram.
- **If X11S's contention is about 10 % or less:** also variant 2 (copy-engine DMA at publish with the admission writes
  and upstream's ordered flag B, #5093), with the live-admission read-back (STRATA_ADAPT_FETCH_VERIFY +
  STRATA_ADAPT_CHECKRES) in a check start.
- **Before adoption:** GBAL's gate - E7DIV against the rounding reference, the long40 KL rule, the sampled-distribution
  test (and the byte contract where it holds).

Review 11-17 (re-check CLEAN after d95b5532a; engine-r24fe sha256 a5a18a2e0b9f): with FE on, "copy" time runs from the
branch's start, so it includes any wait for free SMs, not only the copy itself - read it together with the VRAM groups'
span.

# FE (Astra #01 variant 1, the PCIe share's copy on a branch stream): NOT DECIDED, stopped by a kernel error (2026-11-17/18 night)

**Gap FE:** opened 23:45:36 after a short hold for a running Jan research job. It stopped at 00:45:15, and the daily was
back at 00:45:38, so 8080 was down 60 min. Engine-r24fe (a5a18a2e0b9f). 111 of 113 gates PASS. The two that did not:

- `x8_Q16` NOT DECIDED: qsa_rows_bench at 16K context ended with rc 2, "warm: an illegal memory access was encountered".
- `kfail` FAIL: the same fault, as a kernel error. `NVRM: Xid 31, name=qsa_rows_bench ... MMU Fault ... FAULT_PDE
  ACCESS_TYPE_VIRT_READ` on the 5080 at 00:45:10.

The gap's kernel-error rule then did its job:
- the gap stopped at once;
- kwatch fired, sent its critical alert and set the queue to STOP;
- the daily (P028x, 153ce47d3ef0) came back and answers;
- kwatch is NOT cleared, and every new gap refuses while its marker is there.

The taint is 4096 (the nvidia module bit only). kcheck after the gap: FAIL on this Xid, nothing else. The rule makes every
FE comparison NOT DECIDED. Nothing switched.

## The fault: a bug in the bench, not in FE or the engine

This is static analysis only and has not been re-run.

- The Xid came from the test binary itself, and no engine was running at the time.
- Every engine step had already finished with all its gates PASS.
- In `src/kernels/qsa_rows_bench.cpp` (upstream, author imanu, 10-12), the "dense" part builds a 32768-cell window per row:
  `ids_d[t][j] = ctx + t + 1 - 32768 + j`.
- At `--ctx 16384` those ids start at -16383.
- `qsa_decode_attn.cu:164` then reads `page_table[cell / page_size]` with no lower bound, before the table, and the
  wild read faults.
- At 64K, 131K and 200K every id is >= 0, so this cause does not apply to Q64 / Q131 / Q200, which did not run.
- **The fix for a re-run:** pass `--no-dense` at 16K, or clamp the dense window to the context.
- The --rows parity part (the part QSA_ROWS needs) never started at any context.
- My miss: the bench's argument assumptions should have been read before it was pinned at 16K.

## What the engine steps measured (a desk read-out, NOT a verdict)

**Correctness (all PASS):**
- OFF = UNCHANGED: E7B, engine-r24fe with every new switch off, 7/7 identical to P028x's stored exact7, slots matched.
- exact7 FE vs base: 7/7 byte-identical at the default grid (E7F) and at grid 84 (E7G).
- Admission read-back: 240,999,049 admitted slots read back with 0 differ and 0 residency mismatches, both for AVF
  (grid 384) and for AVG (grid 84).
- fetch_early_test: PASS.
- Fixed-work fidelity: 8 of 8 replays PASS.

**Speed, free running with the share free** (4 v 4, the seeded six):

| | adjusted tok/s | raw tok/s | guards |
|---|---|---|---|
| base (FB) | 164.67 | 164.66 | |
| FE, grid 384 (FF) | **+1.30 %** (noise 0.64 %) | +3.12 % (noise 1.60 %) | both ok |
| FE, grid 84 (FG) | +2.61 % (noise 0.41 %) | **+4.54 %** (noise 1.60 %) | window-width guard tripped (-0.72 % v limit 0.61 %), so it is judged on raw, which resolves about 3.7 % |

Every free start settled at share 0.40, the same as base. The FE arms went to 0.45 first and came back. So PcieAuto did
not move misses onto PCIe, which is the part of the gain the desk model counted on (+5.3 % with no contention).

**Fixed work, share pinned 0.40** (2 v 2, stamps on):

| arm | ms per window | v base | a/b spread |
|---|---|---|---|
| base (serial copy) | 20.615 | | 0.09 % |
| FE grid 384 | 20.353 | -1.27 % | 0.05 % |
| FE grid 168 | 20.291 | -1.57 % | 0.03 % |
| FE grid 84 | 20.256 | -1.74 % | 0.06 % |

Two caveats on these numbers:
- These three comparisons could not decide even without the kernel error: they want 3 starts a side and the arm file gave
  2. That was my design slip.
- The stamps add one launch to the serial arm only, which biases the result in FE's favour by an unmeasured amount.

**Where the time went** (`work/day-1117/fe/fe_timeline.py`, output `work/day-1117/fe/timeline-fe-1118.json`; µs per
layer-step, mean of 2 starts):

| arm | VRAM groups | copy | copy rate | CPU-rows wait | flag-B wait |
|---|---|---|---|---|---|
| base | 61.6 | 147.8 | 33.8 GB/s | 15.4 | 1.0 |
| FE grid 384 | 153.4 | 191.2 | 26.1 GB/s | 22.9 | 2.3 |
| FE grid 168 | 123.6 | 186.1 | 26.9 GB/s | 25.4 | 7.9 |
| FE grid 84 | 91.3 | 181.3 | 27.6 GB/s | 28.0 | 11.3 |

The copy now overlaps the VRAM groups, but it takes SMs from them:
- their span grows 1.5x to 2.5x, less with a smaller grid;
- the copy itself runs at about 80 % of its serial rate.

The net is a small direct overlap gain that grows as the grid shrinks.

## Reading it against the +3 % bar (the desk's call, per the decision text)

- The adjusted change is +1.3 % at the default grid and +2.6 % at grid 84 (but that arm's guard tripped).
- Fixed work gives -1.3 to -1.7 %.
- Both are under +3 %, and PcieAuto did not re-balance.
- If the gap had finished cleanly, the default grid reads as better beyond noise on the adjusted metric, with both
  contracts and OFF = UNCHANGED holding. That would be a SCREEN PASS by the rule's text, but at a size under the bar.
- The trend over the grid (384 → 168 → 84 better each step) and the VRAM-group contention point to a smaller grid or
  STRATA_GRAPH_PRIO=1 as the only way left to look. Neither was screened.

## For Karl

1. **kwatch:** clear it after your check. The Xid is the bench's wild read (above), and no engine was running.
   - Clear: `rm ~/ai-speed-testing/strata-compare/tmp/r19/KERNEL_ERROR; systemctl --user restart kwatch`
   - Then `bringup/lib/kcheck.sh` must exit 0.
   - Until then no gap starts.
2. **FE's verdict:** the rule says NOT DECIDED.
   - The options are a re-run, or counting the engine steps that finished before the test binary faulted. Counting them
     would be a rule exception, so it is your call.
   - A re-run would fix Q16 (`--no-dense` at 16K, a reviewed pin change) and give the fixed-work arms 3 a side.
   - It could add grid 42 and / or GRAPH_PRIO=1 arms.
3. **Variant 2 (copy engine)** stays parked. X11S's contention is about 12 %, and FE's own copy already loses about 20 %
   of its rate beside the VRAM groups.
4. **Upstream:** the bench bug (dense window below cell 0 at contexts under 32768) could be a short issue, with the finding
   marked unconfirmed static analysis. It would only go up with your typed OK.

## Karl 11-18: decided

- **FE is PARKED, not adopted.** No re-run and no rule exception. Even its best arm (+2.6 %) is under the +3 % bar for
  new code.
- QSA_ROWS is dropped from this round (results/BACKLOG-1027.md section U). qsa_rows_bench is never to be run again
  without a bounds fix.
- The kernel event was acknowledged at 06:58 (logs/r19/kwatch.log ACK line), kwatch was restarted and kcheck exits 0.
- The copy-engine variant gets a desk check first: why the share stayed at 0.40. See COPY-ENGINE-DESK-1118.md.

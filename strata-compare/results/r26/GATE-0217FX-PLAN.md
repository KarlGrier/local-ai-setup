# The fixtures gate on v0.2.17, in the test-only mt mode (plan, 2026-11-20)

**Karl 11-20 ~13:05:** "Fixtures: (c) exact, with the CPU pool forced onto the multi-row kernels (STRATA_IQ_MT_MIN=1) for the
test only; the served config keeps upstream's rule. Rebase the record/replay branch onto v0.2.17 first and run it once there.
All three must hold: the changed-rejected-rows twin byte-identical, the natural-rejection twin byte-identical, and the broken
variant FAILS."

**The gate:** work/r26/gate-0217fx/ (RUN-ORDER.txt there).
- It runs on the diagnostic engine engine-r26p0217rr: branch r26-port0217-rr = r26-port0217's head 351f41343 + the 5 rr commits,
  44 on v0.2.17. That engine is never served.
- Status: written and desk-tested, NOT RUN. No .ready yet.

## What changed from the r25 gate (work/r25/gate-0216fx/)

Every file is written by work/r26/gate-0217fx/scratch/make_gate0217fx.py from the reviewed r25 files. Every change there is a
counted replacement or a marked block; the r25 files are only read.

- **The engine and the configs:**
  - The engine is engine-r26p0217rr. Its check now also requires HEAD = 351f41343 + exactly 5 commits.
  - P2 = results/r26/port0217/r26-port0217-s2.json, checked as its recipe of 2A's P2 (the identity gate's s2_problems).
  - The pins are PINS3 (the identity gate's lists, 35 pins and 4 keys), checked on P2 and on every arm.
- **The mt mode:** STRATA_IQ_MT_MIN=1 is on every arm, RECL included. It is checked:
  - in each arm's config;
  - in each engine's environment and in its server's, on its own, whatever the config says.

  A P2 that sets it is refused before the gap, so the served config keeps upstream's rule.
- **Fresh records:** RECL and the fixtures are recorded on v0.2.17 in this gap. Nothing from v0.2.16 is read.
- **The verdict:** Karl's three conditions, each on its own line (below).
  - A natural-rejection leak is now a FAIL (condition 2). r25 parked it as "NOT DECIDED (CTL)".
  - fwfx.py's twin comparison reports a `lag`: how many windows the first difference comes after the first changed window.
- **Kept verbatim from r25:** all the safety machinery, renamed:
  - the refusals, port_gap4 begin / end, the lock-fd rule, the kernel checks and the kernel-error stop;
  - the watchdog, the deadline and the per-run limits, the swap rule, the 12 GB floor;
  - the foreign-GPU check, the card map, the pid file, the trap, the lock sweep;
  - the "Strata gaps" critical alerts, --dry-run, --mock;
  - gate 2B's window rule, verbatim: weekday 07:00-18:00 (KARL_NIGHT_1119 is over).

## The three conditions (verdict.txt lines 2-4)

| line | condition | pair | holds when |
|---|---|---|---|
| 2 | (1) the changed-rejected-rows twin | FX vs FXalt | byte-identical (g, L at %.9g, X) over the whole replay |
| 3 | (2) the natural-rejection twin | FO (replay of RECL) vs CTL (replay of CTLalt) | byte-identical over the whole replay |
| 4 | (3) the broken variant FAILS | FXf vs FXbroken (STRATA_WINDOW_FAULT=norollback) | they first differ in the window right after the first changed window (lag 1) |

Why lag 1 for condition 3: the fault keeps the rejected rows' state (GDN, conv, indexer, PLE). The fixture's filler window,
always the next window of the same request, reads that state at once.

**Line 1, the verdict:**
- PASS only when all three conditions hold and FX = FXrep (determinism).
- NOT DECIDED (premise) when a kept row of a changed window moves even with the mt mode, or FX differs from FXrep.
- NOT DECIDED (blind fixtures) when the broken variant does not fail as predicted (Karl 11-19).
- FAIL when condition 1 or 2 shows a leak; each failed condition is named with its first leaking window and row.
- Line 1 always ends by saying that STRATA_IQ_MT_MIN=1 is a test-only mode and that the served config keeps upstream's rule.

## The minutes

| | minutes |
|---|---|
| expected with 8080 down, required arms (open 1, 8 starts ~2 each, end 1) | ~18 |
| with the optional depth pair | ~22 |
| deadline for new steps after the open | 32 |
| worst case with 8080 down (GAP_MAX_MIN) | 49 |
| before the gap, 8080 serving | < 1 |

- **Basis:** the r25 run of this gate measured 1:50 a start (10 starts, 8080 down 19 min). The coupling gap's mt starts took
  1:55. v0.2.17 itself is not measured yet.
- **Latest start:** a weekday, starter by 17:05. The first window check needs 54 min before 18:00, and begin must come by 17:11.

## Desk tests (11-20, CPU only, through work/r23/nogap-run.sh)

| test | result |
|---|---|
| gate0217fx_rules.py selftest | 67 checks, 0 failures (r25: 42) |
| fwfx.py selftest | 32 checks, 0 failures (r25: 29) |
| gap-mock-test.sh | 62 checks, all passed: 36 driver and 13 starter scenarios (r25: 57) |
| --dry-run on the built engine (dc9a58817ebb) | 0 refusals |

Not done: the review and the .ready. The gate has not run.

Written with Claude Code.

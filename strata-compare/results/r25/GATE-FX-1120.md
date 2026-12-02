# The v0.2.16 fixtures gate under rule (c): work/r25/gate-0216fx/ (2026-11-20, desk; not run)

**What it is.** Gate 2A's "speculative-path state fixtures" (STAGE2-PLAN-1119.md), built as its own gate. It checks the
port's rollback: the state a verify window leaves behind after a rejected draft.

**The basis:**
- Karl's rule (c) of 11-19;
- the coordinator's decisions of 11-20;
- the rr review's findings (work/day-1118/review-s1/r0216/rr/REVIEW-NOTES.txt);
- the design in results/r25/RR-PORT-0216.md section 4.

**The engine:** the DIAGNOSTIC engine-r25p0216rr. It is never served. **Nothing switches.** No `.ready` is written.

## The engine it runs: engine-r25p0216rr, 44 commits

Branch r25-port0216-rr (worktree strata-r25p0216rr) = r25-port0216's 39 commits + 5:
- **eb4177944** STRATA_WINDOW_RECORD / STRATA_WINDOW_REPLAY (r24's c23e7884b ported);
- **97406c532** its review fixes (8dc402a3b ported);
- **635b3dcd9** STRATA_WINDOW_FAULT=norollback|depth (DIAGNOSTIC FAULT INJECTION);
- **d00095dd4** the L lines at %.9g;
- **d35067a2b** (11-20, the review's LOW 2 and LOW 3):
  - every recorded row gets an **X line**: FNV-1a 64 over its full logit row's n_vocab floats;
  - the fault is built **only with -DSTRATA_DIAG_FAULTS=ON**. Only build-r25p0216rr.sh passes it, and its configure line must
    say so. Without it no fault code is compiled and any STRATA_WINDOW_FAULT is refused as unknown.

**The build:** sha256 **e14b5649ca2b** (e14b5649ca2b8bbfba4916d0c3d84d70d4fd26ebaacf0e925e939354b3c92652).
- 11-20 01:10-01:16, via nogap-run, rc 0.
- 538 warnings, the same texts as stage 2's build.
- Configure "STRATA_DIAG_FAULTS=ON"; CMakeCache STRATA_DIAG_FAULTS:BOOL=ON.

**The CPU tests at d35067a2b:** 3 of 3 passed (350 ctest entries):
- window_record_test: 87 check sites;
- window_fault_test: built with the define;
- window_fault_off_test: the same source without it;
- the two fault tests share 30 check sites.

**One correction on the way.** The first build of commit 5 (693aa1715) failed one window_record_test check: r24's test used
`X` as its example of an unknown record letter. The example became `Q`, and commit 5 was amended locally (unpushed, still 44
commits) and rebuilt.

## The frozen form, and why

**Every arm** = P2's test form (r25-port0216-s2.json, switch_rules.py test_form) with:
- exe engine-r25p0216rr;
- **`--expert-cache 2500 --pcie-frac 0 --adapt-swaps 0` and `STRATA_ADAPT_FETCH=0`**;
- `STRATA_DEBUG=1`;
- the lookup as served (`--spec 7`);
- the arm's own record / replay / logits (8) / fault keys.

**The reason is the premise: row independence.**
- With P2's PCIe share, the rejected rows' routing would decide whether a kept row's expert runs on the GPU or on the CPU, and
  the two round differently.
- STRATA_ADAPT_FETCH=2 would let those rows change the residency of later windows.

Frozen, every expert's place is fixed. The commit graph being tested does not depend on where the experts ran.

`configs check` refuses any arm that differs from P2's test form beyond the exe, the log, the comment, the frozen form and its
own keys. It also requires P2 to be its recipe of the s1 config (gate 2B's check, imported).

## The arms (one fresh test server each, 127.0.0.1:8081; the fallback set via confirm_client.py, as r24 A1)

| order | arm | what | role |
|---|---|---|---|
| 1 | RECL | the live record | the source |
| - | FIX (CPU) | FX (all 7 forced rejections: MTP depths 1-6, lookup 7; required), FXalt (each fixture window's rejected rows replaced), CTLalt (every natural rejection's rejected rows replaced) + their changes files | |
| 2 | FO | replay of RECL | the premise control's reference |
| 3 | CTL | replay of CTLalt | the premise control |
| 4 | FX | replay of FX | the twin |
| 5 | FXalt | replay of FXalt | the twin |
| 6 | FXf | FX + `STRATA_WINDOW_FAULT=norollback` | the negative control (required) |
| 7 | FXbroken | FXalt + `norollback` | the negative control (required) |
| 8 | FXrep | FX again, at the gap's end | determinism |
| 9, 10 | FXdf, FXdb | FX / FXalt + `depth` | optional, INFO (LOW 1), only if they fit after the required arms |

**At every start:**
- envchk: the engine's env is exactly the config's; no other STRATA_* key; argv; the parent server and its keys.
- lines:
  - exactly one "engine started" line, which is the config's;
  - the EXACT-sampling line;
  - no fatal line, no PCIe probe / share line, no fetch line;
  - the slot counts;
  - the record's line;
  - a replay's start line, its "replayed recorded request" lines (one for each recorded request) and no refusal / MISMATCH
    line;
  - a fault arm's one fault line, and none anywhere else.
- the swap / memory / foreign-GPU / time-limit watch.

**At every record:**
- `rec_` (valid);
- `fault_` (the H line's fault key is the arm's, or none);
- every replay also:
  - `fid_` (its own record holds its source's windows);
  - `rows_` (**SHOULD 2**: one L line of 8 ids and one X line for every row, each count the sum of T);
  - `same_` (the client's ids are RECL's).

## The twin comparison and the verdict (exactly as coded; gate0216fx_rules.py's docstring is the frozen text)

**fwfx.py twin.** Two replays' own records are compared line by line in decode order. Masked: the H lines, and in each
changed window its rejected rows (their tokens, `| g` picks, L and X lines). Everything else must be byte-identical: g, L at
%.9g (bit-exact) and X (the whole vocabulary).

The first difference is classified:
- **before** the first changed window: non-determinism;
- **in-window** (a kept row of a changed window, computed before that window's commit, **when the window just before it is
  unchanged or it is the request's first window**): coupling;
- **ambiguous** (the same, right after another changed window: a leak from that window or coupling; review SHOULD): taken as a
  leak;
- **after:** a rollback leak;
- **structure:** not twins.

**The pairs:**
- det: FX vs FXrep;
- ctl: FO vs CTL;
- fx: FX vs FXalt;
- blind: FXf vs FXbroken;
- INFO: FX vs FXbroken, and FXdf vs FXdb.

**The verdict, read in this order (the first that applies decides):**
1. **NOT AVAILABLE**, named, run again. Any of these:
   - a pre-gap check;
   - a required arm missing, skipped or left out (any start gate, or rec / fault / fid / rows / same not PASS);
   - fix_FIX not PASS;
   - unequal slot counts;
   - a pair not compared or not twins;
   - a stop (kernel error, priority).
2. **NOT DECIDED (premise)**: det not byte-identical, or a *before* / *in-window* difference in ctl, fx or blind, or an
   *ambiguous* one in fx or blind (it cannot occur there: an unchanged filler follows every fixture window).
3. **NOT DECIDED (blind fixtures)**: blind has no *after* difference.
4. **FAIL (a rollback leak)**: fx has an *after* difference.
5. **NOT DECIDED (CTL: a rollback leak at a natural rejection - Karl decides)**: ctl has an *after* or *ambiguous* difference (**SHOULD 1**;
   never a bare PASS; parked for Karl), with a FLAG line.
6. **PASS**: fx byte-identical, the premise holds, the negative control differed, and ctl byte-identical.

## What ran (all CPU, at the desk; nothing on the GPU, no engine started)

**fwfx.py selftest:** 29 checks, 0 failures (25 before the review). On a synthetic RECL in the engine's form and a toy engine, it covers:
- the 7 fixtures; a record without lookup 7 refused;
- the alt rule: exactly the changed rows; the committed sequences kept;
- the rows check: a missing X line, and K = 7;
- every twin class.

**gate0216fx_rules.py selftest:** 40 checks, 0 failures (38 before the review):
- window_ok is gate 2B's source text verbatim;
- configs make + check on the real s2 config, and a non-frozen arm refused;
- PINS2 on the real s2;
- envchk and lines on good and bad inputs;
- fwfx's selftest;
- decide on 13 synthetic gaps, one per verdict branch, plus the stop, the slot and the optional-pair cases.

**The driver's `--dry-run`:** 0 refusals.
- Engine e14b5649ca2b checked against its SHA256 file, build-rr and SOURCE.
- buildopts_rr PASS.
- The window passed only because Karl's 11-19 open night is in effect until 07:00.

**gap-mock-test.sh:** 57 checks, ALL CHECKS PASSED (11-20 01:44-01:49 after the review, 276 s; 32 driver scenarios and 12
starter scenarios; before the review 55 checks, 30 driver scenarios).
- The driver ran end to end against stubs. One scenario for each verdict branch:
  - PASS;
  - FAIL (a leak in every arm);
  - NOT DECIDED (premise: coupling, and FXrep non-deterministic);
  - NOT DECIDED (blind);
  - NOT DECIDED (CTL);
  - NOT AVAILABLE: missing X lines, L lines of 7 ids, a MISMATCH line, a PCIe probe line, a fault behind the config, unequal
    slots, RECL without lookup 7, a client failure plus an engine restart, VmSwap, a 0-min deadline.
- The machinery: refusals (bad s2, the engine missing, no diag build, Saturday, 17:20, the window closing in begin, a build
  unit, a held lock), a second instance, the priority hold, a kernel error, engines left, end failing, a signal.
- Starter tests.

## Expected time

| run | with 8080 down | worst case |
|---|---|---|
| the 8 required starts | about 22 min | 49 min (GAP_MAX_MIN; WORST_OVER 17 after the review) |
| with the optional pair | about 27 min | 49 min |

Deadline for new steps: 32 min.

The basis is r24 A1's measured fixture starts on the same requests: the record 1:46, a replay 1:45-2:11. The frozen form
(every miss on the CPU) may add about 10-30 % per start; that is unmeasured.

## The review (11-20 01:33-01:50): NOT CLEAN, 0 MUST / 1 SHOULD / 4 LOW, all fixed

The review found no false PASS, and commit 5 was clean. Notes: work/day-1118/review-s1/r0216/fx/REVIEW-NOTES.txt. Each
changed file is backed up as `<file>.before-review`.

- **SHOULD: the twin classification.** A kept-row difference is *in-window* (coupling) only when nothing changed in the window
  just before it. Otherwise it is *ambiguous* and taken as a leak:
  - ctl: NOT DECIDED (CTL) + the FLAG;
  - fx / blind: NOT DECIDED (premise: ambiguous).

  Without this, a natural-rejection leak first seen in the next, also changed, window read as coupling. That hid it in ctl and
  would have hidden an fx FAIL.

  New tests:
  - fwfx: a leak there is ambiguous; coupling at the first changed window is still in-window;
  - rules: the same case decides NOT DECIDED (CTL);
  - mock: scenario AM.
- **LOW 1:** rows_ requires every replay W line's `| g` picks.
- **LOW 2:** twin checks the changes file against the records. Every masked row must hold different tokens in the two records,
  and every changed window must exist. Otherwise: NOT TWINS (NOT AVAILABLE).
- **LOW 3:** the arm loop ends the GPU steps at the first required arm that does not start (skipped at the deadline, or kept
  off by a foreign GPU user). The daily comes back at once. Mock scenario DM.
- **LOW 4:** WORST_OVER is 17 (was 13, with no slack), so GAP_MAX_MIN is 49 and the first window check is 54 min. Tonight,
  inside Karl's open night (until 07:00), the starter's first check must come by 06:06 and begin by 06:11. On a weekday:
  17:06 / 17:11.

## Open or unsure (for the review)

- **The window is open tonight.** The dry run passed the window at 01:44 because Karl's 11-19 22:30 open night stands until
  07:00. A reviewed `.ready` would let the starter run the gate before 07:00 (it needs 54 min from its first check: start by
  06:06). Otherwise
  it is a weekday 07:00-~17:10 run. Not my decision; no `.ready` was written.
- **All 7 fixture depths are required.** If RECL lacks a depth, the result is NOT AVAILABLE, never a partial PASS. That is
  stricter than r24, whose fix_FIX passed with missing depths named.
- **Any failed start gate on a required arm (env, line, fatal) is NOT AVAILABLE, not FAIL.** Only the twin pairs can FAIL this
  gate. A kernel stop is also NOT AVAILABLE (stopped), not gate 2B's NOT DECIDED.
- **twin compares only the R lines' structural keys** (n, hash, max_new, tcap, tend, pos0) and the P line. The engine's notes
  (resume, sampling, replay=) are not compared.
- **The mock's records come from a toy model.** It shows that the verdict logic and the driver work. It does not show how
  v0.2.16 itself behaves, which is what the real gap measures.
- **CTL's natural-rejection pair stays parked for Karl** (SHOULD 1). It is reported as a FLAG + NOT DECIDED (CTL).

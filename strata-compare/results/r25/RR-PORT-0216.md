# The window record / replay on v0.2.16 (r25-port0216-rr), 2026-11-19

**What this is.** The engine side of the speculative-path state fixtures (gate 2A, STAGE2-PLAN-1119.md) is r24 P2:
- c23e7884b, STRATA_WINDOW_RECORD / STRATA_WINDOW_REPLAY;
- 8dc402a3b, its review fixes.

Both existed only on the r24 diagnostic branches. They are now ported by hand onto a **separate diagnostic branch**:
- **r25-port0216-rr** = r25-port0216's head 981f2ab47 (39 commits on v0.2.16) + 5 = 44 commits:
  - **eb4177944** = c23e7884b ported;
  - **97406c532** = 8dc402a3b ported;
  - **635b3dcd9** (11-20 00:10) = STRATA_WINDOW_FAULT, **DIAGNOSTIC FAULT INJECTION** for Karl's rule (c): the
    fixtures' negative control (section 5). Never on the port branch or a served engine.
  - **d00095dd4** (11-20 00:42) = the L lines at %.9g, diagnostic only (section 5b).
  - **d35067a2b** (11-20 01:10, diagnostic only; the rr review's LOW 2 / LOW 3) = the X lines (each recorded row's full-logit
    FNV-1a 64) and the fault built only with -DSTRATA_DIAG_FAULTS=ON (results/r25/GATE-FX-1120.md). This is the head.
- worktree strata-r25p0216rr;
- engine **engine-r25p0216rr** (the 44-commit build, sha256 e14b5649ca2b, built with -DSTRATA_DIAG_FAULTS=ON; the 41-, 42-
  and 43-commit ones are kept in engine-r25p0216rr/prev-41/, prev-42/ and prev-43/).
- the gate that uses it: work/r25/gate-0216fx/ (results/r25/GATE-FX-1120.md).

r25-port0216, its worktree and engine-r25p0216s2 are untouched. Nothing here was run on a GPU.

**Status:** see "Build and test" at the end.

## 1. The port, hunk by hunk

**How it was done.**
- Not cherry-picked. The header and the test were taken from each original commit with `git show`, plus the port's own
  edits. Every generate.cpp hunk was written by hand against v0.2.16's code, by two scripts:
  - work/day-1119/rr/port_gen1.py (c23e7884b, 14 hunks);
  - work/day-1119/rr/port_gen2.py (8dc402a3b, 6 hunks).
- Each anchor in those scripts is v0.2.16 text that must occur exactly once.
- A dry `git apply` of 8dc402a3b's header/test diff refused a hunk whose context moved. Commit 2's header and test were
  built instead from 8dc402a3b's own files plus the same port edits. Checked:
  - the port edits are identical on both bases;
  - commit 2's change to the two files is exactly 8dc402a3b's.

**The r24 base differs from v0.2.16 in four ways that matter here:**
- r24 P1 G (--dump-routing-v2, route_trace.hpp) is **not** on this branch. The P2 hunks used three of its pieces:
  - its request number (`r24_req`) and window number (`r24_wseq` / `r24_seq`): carried here alone;
  - its `rtrace::top_m` for the L lines: replaced by `wrec::top_k` (the same order, ties by the lower id, without the
    candidate mask and logsumexp, which the L line never wrote);
  - its `fnv1a_ids` in the test: that cross-check goes; the FNV-1a known answers stay.
- Our tcap=N tend=ID is gone. v0.2.16 has upstream's GEN **hold=N:ID** (the thinking budget), with the same rule: at most
  N tokens until ID is emitted.
- r24's commit cut (`emit`, the #652 transplant) is gone. v0.2.16 cuts `a` itself (`serve_stop_bound` / the hold) and
  commits `a + 1`.
- The serial loop gained new paths:
  - DFlash2 rounds in serve (`req_df2`, `--draft auto`; r24's base had DFlash2 in the CLI only);
  - the `--draft-costs` learning stretch's forced window sizes (`win_forced`, `sfx_pad`);
  - the STOP skip (a window finishing after STOP is dropped whole);
  - STRATA_FOLLOW forcing;
  - `keep_sync`;
  - `mtp.draft_long`.

### c23e7884b -> commit 1

| # | r24 hunk | where it sits on v0.2.16 | what changed |
|---|---|---|---|
| 1 | `#include window_record.hpp` | after message_boundary.hpp | path only (engine/include) |
| 2 | start: open the record, load the replay, refuse --batch / --pipeline-windows | before `#477 --expert-profile-save` (r24: after P1 G's R24TraceOff, which is absent). `o.spec` is final there: its last change in serve is DFlash2's fallback, earlier | **+ refuses serve's DFlash2 drafter (`use_df2`)**: its rounds draft from taps, defer drafts and keep the idle drafter up, and the W line has no source for them. **+ refuses a replay beside STRATA_FOLLOW / STRATA_FOLLOW_DIR**: both replace the window's outputs. The `wr` namespace alias is block-local, because v0.2.16's loop declares a `WindowRuleIn wr` |
| 3 | `r24_next_req` / `r24_req` (P1 G's) | right after `const int64_t n = ids.size()` (as r24) | + `r24_tcap` / `r24_tend` from hold=N:ID (no hold: 0 / -1). The R line keeps its tcap= / tend= keys, so fw_harness.py reads it unchanged |
| 4 | the replay's `take` | before the prefill=1 refusal (as c23e7884b; commit 2 moves it) | passes `r24_tcap` / `r24_tend` |
| 5 | R + P lines, `r24_rp_wi` | after `hold_on` / `cap_now` (r24: after `finish` / `lim`) | + `r24_wseq` (P1 G's, carried) |
| 6 | `r24_seq = r24_wseq++` | the serial loop's first line (P1 G's place) | carried alone |
| 7 | the recorded window replaces T / chain_n / from_sfx; exhausted record ends the request; history check (pos0, row 0, merged) | before `const int T_mtp = T` | now after v0.2.16's learning-stretch block too, so the recorded window replaces every live choice (gated proposal, choose_window / DRAFT_CUM / cost gate, lookup with filler, the deferred DFlash2 lookup, the chain, the forced size). Before `if (p + T > o.max_context) break`, as r24 |
| 8 | exactly the recorded rows | after the chain rows, before v0.2.16's `keep_sync()` | none |
| 9 | no sampling: `set_spec_q(nullptr,0)`, `set_spec_window(false)`, head sampling off around `ver.run` | after v0.2.16's spec setters (`set_spec_proposal` for a gated window, `mtp_q_applies` -> `set_spec_q`, `set_spec_window`) and `decode_pool_fn`, before the `exit_if_gpu_fatal("")` test hook; the run's error path keeps v0.2.16's `exit_if_gpu_fatal` | `set_spec_q(nullptr, 0)` also clears a gated proposal: it resets `spec_measure_`, which `set_spec_proposal` sets (verify.hpp) |
| 10 | the recorded outcome (rows 1..a, the bonus) and `a = recorded a` | after v0.2.16's STOP skip and STRATA_FOLLOW block, around the acceptance loop | + `r24_acc` = the accepted count before the cut (the record's `a`) |
| 11 | the committed-row check (`emit` must be the record's) | right after v0.2.16's `serve_stop_bound` / hold cut: committed = `a + 1` | the check moved before the tier's thread starts, so there is no join on its error path. Same meaning: serve_stop_bound(a+1, hold_remaining(...)) is r24's `emit` loop (through the first end of turn, up to the cap, the hold lifted by its ID). A cut happens only in a request's last window (the loop then ends by EOS or the cap), so the history rule (next pos0 = pos0 + a + 1) still holds with the uncut `a` |
| 12 | the W line (+ L lines) | after `ver.commit(a + 1)`, before the #879 check (as r24) | `w.a = r24_acc`, `w.bonus = outv[r24_acc]`, `w.emit = a + 1`; `wrec::top_k` for the L lines |
| 13 | a replay skips the drafter | in `drafted`, before v0.2.16's `req_df2 ? (defer/draft_df2) : mtp.draft_long(...)` | the drafter call is `draft_long` now; DFlash2 cannot be on (hunk 2) |
| 14 | the replay's end line; the record written whole (E line) | after the last `wait_commit` (as r24) | none in commit 1 |

### 8dc402a3b -> commit 2

| # | r24 hunk | on v0.2.16 | what changed |
|---|---|---|---|
| 1 | the replay is read before the record is opened; the same file is refused; `load` takes the vocabulary | the start block of commit 1 | `<filesystem>` is already included |
| 2 | the `take` moves after the GEN's own refusals | after `ERR a token id is outside the vocabulary` | v0.2.16 has more refusals before it: the --draft auto choice, prefill=1, pictures without --vision, the image positions, the context. Nothing after it `continue`s a text GEN (the remaining `continue`s are --batch slot paths, refused, and inner loops) |
| 3 | an exhausted record keeps `finish=nonfinite` | hunk 7's exhaustion branch | none ("hold" is left to v0.2.16's own post-loop rule, which turns `length` into `hold`) |
| 4 | **(port fix)** the E line's `windows=` | `r24_wr_n` counts the W lines written | r24 wrote `dec_windows`, which does not count a window that met non-finite logits: its W line is written after its commit, but the loop ends before `++dec_windows`. So this commit's own rule "windows= equals the W lines" refused every engine-made non-finite record as truncated. And a request whose FIRST window was non-finite (dec_windows 0) was not written at all. Now the record is written when it has a W line, with `windows=` = its W lines. No other window is affected: a STOP-skipped window has neither a W line nor a dec_windows count |
| 5 | a record that ended non-finite ends so again (no tokens, DONE nonfinite, the session dropped) | before v0.2.16's `nonfinite_hit` | the same #879 state as the live path (`nf_hit`, `nan_flush`; `nonfinite_hit` sets them identically) |
| 6 | the end line against the E line (`MISMATCH - not a faithful replay`) | after `wait_commit` | the E line uses `r24_wr_n` (item 4) |

**Unset (both variables absent):** nothing is read, written or changed. The hooks add:
- a static GEN counter;
- per-request locals;
- `nullptr` / `false` tests;
- `if (r24_rw)` around the run;
- one `bool` in `drafted`.

The emitted tokens, the commits and the windows are the port's. This is checked by reading the code, not by a run: the
diff is in the two commits.

## 2. What the record / replay cannot cover on v0.2.16

**Refused at start, never recorded as something else** (exit 2, with a line on stderr):
- `--batch` slots: batch windows, slot drafters, the slot read;
- `--pipeline-windows`: the pipelined loop and the overlapped prompt windows;
- serve's DFlash2 drafter (`--draft dflash2`, or `auto` with it loaded);
- a replay beside STRATA_FOLLOW / STRATA_FOLLOW_DIR.

The record alone beside FOLLOW is allowed: it records the forced outcome, which is what was committed.

**Not covered, as on r24:**
- **Prompt windows are not recorded.** A merged first window (STRATA_ADMIT_MERGE_FIRST) is covered.
- **The CLI `strata generate` loop** is not covered (serve only).
- **The drafter's own state after a rollback** (the MTP's K/V) is not checked:
  - a replay skips the drafter;
  - STRATA_WINDOW_REPLAY_DRAFT=1 runs it but discards its drafts;
  - fixtures test the target model's state only.
- **Sampling.** A replay runs no sampling (greedy picks, discarded). A record of a sampled run records its outcome. The
  replay reproduces that outcome, not the draw: STRATA_SPEC_EXACT / SPEC_PROB / the gated proposal are inert in a replay.

**New on v0.2.16, worth knowing:**
- **STOP skip.** A window that finishes after the server's STOP is dropped whole (no W line, no commit). A replay that
  meets a STOP does the same and then reports MISMATCH (fewer windows, finish cancel). Fixture clients do not stop early.
- **`--draft-costs`.** In a replay the live window choice still runs and still feeds the policy (as on r24). With
  `--draft-costs`, a replay's rounds could therefore be learned into the cost file. P2 has no `--draft-costs`. A fixtures
  gate keeps it off.
- **STRATA_SERVE_STOP_BOUND=0** commits every accepted row. The record's `emit` says so (`a + 1` uncut). A replay under a
  different setting than its record is refused by the emit check (ERR replay). Keep the record's setting.

## 3. The fixtures gate: r24's form (gap A1) and a v0.2.16 design

### How r24 ran it (results/r24/gaps/A1, the night of 11-15/16)

**Engine and harness:**
- Engine engine-r24diag2 (01afd7048267).
- Harness work/r24/gaps/fw_harness.py (4322800c3fda, unchanged since), driver gap-r24.sh with r24_rules.py's form rules.
- Server: 127.0.0.1:8081. 8080 was stopped for the gap and came back after it (down 34 min for all of A1's 22 steps).

**Every arm:**
- the P028x config's test form, plus `--pcie-frac 0.40 --adapt-swaps 0 --expert-cache 2500` (held placement; 3238 slots
  matched across starts);
- `STRATA_DEBUG=1`;
- the lookup as served (`--spec 7`);
- the fallback request set via work/r23/confirm-0213/confirm_client.py (3 HTTP requests = 4 engine GENs: R1-s1's thinking
  budget gives a hold-limited first pass plus a continuation; prompts 24-33K tokens, about 4,630 generated tokens; T 1.0 /
  0.95 / 20 / min-p 0.05).

**The forced paths** (fw_harness.py TARGETS):
- MTP rejection depths 1-6 and lookup depth 7: "draft d rejected after d-1 accepted";
- full acceptance + bonus: the record's own a = T-1 windows, replayed in every replay;
- admission / eviction / in-flight copies: not a record edit; the adaptive replay AV with STRATA_ADAPT_FETCH_VERIFY=1 +
  STRATA_ADAPT_CHECKRES=1.

**The steps:**

| step | kind | env / input | r24 time |
|---|---|---|---|
| RECL | record (live) | STRATA_WINDOW_RECORD=rec/RECL.wrec | 1:46 |
| FIX | CPU: `fw_harness.py fixtures RECL fw/` -> FX.wrec (window w keeps its T rows, a = d-1, bonus = row d, then a filler window with the rest of the accepted rows and the original bonus) and FR.wrec (the same window cut to d rows + the same filler); the committed sequence unchanged | | 5 s |
| FO | replay of RECL | REPLAY=rec/RECL.wrec, RECORD=rec/FO.wrec, RECORD_LOGITS=8 | 1:45 |
| FX | replay of the fixtures | REPLAY=fw/FX.wrec, RECORD=rec/FX.wrec, LOGITS=8 | 1:45 |
| FR | replay of the split reference | REPLAY=fw/FR.wrec, RECORD=rec/FR.wrec, LOGITS=8 | 1:50 |
| FCMP | CPU: `compare FO FR FX fixtures.json` | | 5 s |
| AV | adaptive replay of REC (lookup off) | + FETCH_VERIFY, CHECKRES | 2:43 |
| RSP1 | CPU: `resplit RECL --width 1` -> N1 | | 5 s |
| N1R | replay of N1 | LOGITS=8 | 2:11 |
| WCMP | CPU: `widthcmp FO N1R` (INFO: today's width-to-width differences) | | 5 s |

- After every replay: `validate`, `fidelity` (the replay's own record = its source) and `samework` (the client's ids =
  RECL's).
- None of FO / FX / FR / N1R ran the drafter.

**What is compared** (fw_harness.py `compare`):
- Per fixture region (from the fixture to the next one in the request), per row field:
  - `g`: the replay's greedy pick, its `| g` list;
  - `lt`: the top-1 head logit, from the L lines;
  - over rows 0..a of each window.
- The numerator is FX - FR: the same consumed tokens; only the rejected rows' computation differs.
- The denominator is O - FR, with O = FO: "today's width-to-width" difference.

**The pass rule (X2, coded):**
- RATIO = D(FX, FR) / D(FO, FR) per field, with a 95 % moving-block bootstrap (blocks of 64, 1000 resamples, seed 11,
  at least 10 blocks a side).
- The whole interval <= 1.0 = PASS; the whole interval > 1.0 = FAIL.
- Straddling 1.0: decided by the point only with a half-width <= 0.10. Otherwise NOT DECIDED.
- Any field FAIL = FAIL. A region with fewer common positions than its filler's rows = NOT COVERED.
- `fix_FIX` passes even when a depth is missing (it is only named NOT COVERED).

**What it gave** (RA1/gates.txt):
- `fix_FIX` PASS: 7 of 7 depths.
- fidelity and samework PASS: 4,634 ids identical.
- `fid_N1R` PASS.
- AV HOLDS: 0 of 241,066,613 slots differ.
- **`fwc_FCMP` FAIL:**
  - lt: ratio 1.023 [0.976, 1.076] over 4,571 positions, half-width 0.050 -> FAIL by the point;
  - g: 1.073 [0.792, 1.448] NOT DECIDED;
  - WCMP: g would need about 164k positions a side.
- That FAIL is in A1's decision.txt (line 11), but **not** in its RESULT line, NOTES or any later r24 note. I found no
  follow-up. 2,660 of the 4,571 pooled positions come from the one lookup-7 region, which runs to the end of request 0.

### What a v0.2.16 fixtures gate on engine-r25p0216rr needs

**The config:**
- results/r25/port0216/r25-port0216-s2.json (P2) with `exe` = engine-r25p0216rr/strata, port 8081, logs of its own.
- Args: P2's, plus r24's held form `--pcie-frac 0.40 --adapt-swaps 0 --expert-cache 2500` (in place of `auto`; the exact7
  pin 2500, with the start lines' slot count matched across starts).
- Env: P2's env (STRATA_ADAPT_FETCH=2, DRAFT_CUM, COST_GATE, SPEC_EXACT, PREFILL_V2=1, GR_FORK=0, every v0.2.9-16 default
  pinned), plus `STRATA_DEBUG=1` as r24, plus per arm:
  - RECL: `STRATA_WINDOW_RECORD=<abs>/rec/RECL.wrec`;
  - FO / FX / FR / N1R: `STRATA_WINDOW_REPLAY=<abs source>`, `STRATA_WINDOW_RECORD=<abs>/rec/<arm>.wrec`,
    `STRATA_WINDOW_RECORD_LOGITS=8`;
  - AV (optional): `--expert-cache auto` and no `--adapt-swaps 0`, a lookup-off record REC
    (`--spec 8 --mtp-max-t 7 --suffix-draft 0`), `+ STRATA_ADAPT_FETCH_VERIFY=1 STRATA_ADAPT_CHECKRES=1`.
- No `--draft-costs`, no `--batch`, no `--pipeline-windows`, no DFlash2, no STRATA_FOLLOW: the engine refuses those.

**The server and client:**
- The port's server.py (strata-r25p0216/terminal/serve, P2's). Its hold=N:ID is recorded as tcap/tend, so the replays must
  run the same server and request set as the record. The GEN check refuses anything else.
- The client: confirm_client.py with r24's reqplan (the fallback set).

**The arms:** RECL -> FIX -> FO, FX, FR -> FCMP -> RSP1 -> N1R -> WCMP, plus AV if the admission path is to be read again.
`fw_harness.py` needs no change: the file form is r24's.

**The gate tooling:**
- r24_rules.py's form rules (record / replay / held / lookup) and its `lines` check (a start fails on `MISMATCH - not a
  faithful replay` or `ERR replay`) have to be carried into work/r25/gate-0216s2a's machinery.
- The engine check must accept engine-r25p0216rr's sha (below), with PORT_COMMITS 41 and GUARDS_RE as P2's.

**GPU time** (r24's measured steps; each start about 15 s; P2's start may differ):
- RECL + FO + FX + FR + N1R: about 9.3 min of serve work.
- With 8080's stop / start and the per-start checks: about **13-15 min with 8080 down**.
- About 18-20 min with AV (plus its record REC, about 2.5 min).
- Worst case about 1.5x (r24 planned 41 min with a 13 min worst-over for all of A1).

**The pass rule needed a decision before the gate. Karl decided (11-19): rule (c), with a premise control and a
must-fail variant.** The design is in section 4. The options as they were put:

r24's X2 rule FAILED on r24's own engine: lt by its point,
1.023 within a half-width of 0.05. With no leak, the true ratio is about 1:
- FX shares window w's width with FO and the rest with FR;
- so with TOL exactly 1.0 and "the point decides", a clean engine fails about half the time;
- g cannot be decided at this size.

**Options:**
- (a) **r24's rule unchanged.** Expect a coin flip on lt.
- (b) **"No worse than r24".** The v0.2.16 interval must overlap or lie below A1's [0.976, 1.076]: the port did not
  change the speculative-path state relative to the r24-era engine.
- (c) **(my proposal, not r24's form) an exact twin FXalt.** FX's fixture windows with the rejected rows' tokens replaced
  by other valid ids. Rows 0..d-1 of a window do not read rows d..T-1 (causal attention, the GDN recurrence runs forward,
  experts per token). So with a clean rollback FXalt's own record should be **byte-identical** to FX's at every compared
  position, and any difference is a leak of the rejected rows. This needs no statistic. It needs one more replay (about
  2 min) and a small `fw_harness.py` edit (an `fxalt` writer).
  - The unmeasured premise: the window kernels are row-independent bit for bit. The CPU expert pool's grouping by distinct
    expert could break this. If FXalt differs, the first step is to tell the two apart with a plain repeat (FX twice;
    r24's repeats were byte-identical).

## 4. The fixtures gate under rule (c) (Karl 11-19, the coordinator's decisions 11-20): the design (desk only, no gate written)

**The idea.** Two replays differ only in the tokens of rows that the record rejects:
- **FX:** r24's fixture file;
- **FXalt:** the same file with each fixture window's rejected rows (rows d..T-1) replaced by other valid ids.

Every accepted row, every bonus and every committed token are the same, and so is every other window.

**Why they should match.** A kept row (0..d-1) never reads a later row: attention is causal, the GDN recurrence runs
forward, and the experts work per token. A clean commit leaves nothing of rows d..T-1 behind. So with a clean rollback
**FX and FXalt must be byte-identical** everywhere except the replaced rows themselves.

Since commit 4 the L lines carry every logit at %.9g, the float's round-trip precision. So byte-identical records
mean **bit-identical** greedy picks and top-8 logits.

**The controls:**
- **The premise control** shows that the bits of a kept row do not move when another row of its window changes.
- **The negative control** shows that the twin comparison sees leaked rejected-row content. It uses the fault switch,
  commit 3.

### The fixtures' frozen form (decided 11-20)
**The config:** P2 (r25-port0216-s2.json) with:
- `exe` = engine-r25p0216rr/strata (the 43-commit build), port 8081;
- the lookup as served (`--spec 7`);
- **placement fixed for the whole replay:** `--adapt-swaps 0 --expert-cache 2500 --pcie-frac 0` and
  `STRATA_ADAPT_FETCH=0`;
- `STRATA_DEBUG=1` as r24;
- no `--draft-costs`;
- r24's request set (the fallback set, confirm_client.py).

**The reason: the premise** (row independence), in my reading; not measured.
- With P2's PCIe share (0.40), each layer's most-routed misses, counted over the window's rows, go over PCIe. So the
  rejected rows' routing would decide whether a kept row's expert runs on the GPU or on the CPU, and the two round
  differently. That is row coupling inside the window.
- STRATA_ADAPT_FETCH=2 would also let those rows' misses change the residency of later windows. That is a cross-window
  effect that is not a rollback leak.

In the frozen form every expert's place is fixed: VRAM pinned at 2500, the helper card's static set, and every miss on
the CPU pool. So a kept row's bits can depend only on its own inputs and the state.

The rollback being tested (the commit graph) does not depend on where the experts ran, so the frozen form tests it in
full. P2's own form is not part of the gate.

### The arms

| step | kind | input / env (beside the frozen form) | role |
|---|---|---|---|
| RECL | record (live) | `STRATA_WINDOW_RECORD=rec/RECL.wrec` | the source |
| FIX | CPU | `fw_harness.py fixtures RECL fw/` -> FX.wrec (r24's 7 forced rejections, MTP depths 1-6 + lookup 7; FR is not needed), then a new **alt writer** -> fw/FXalt.wrec (FX with each fixture window's rows d..T-1 replaced) and fw/CTLalt.wrec (RECL with every NATURAL rejection's rejected rows a+1..T-1 replaced) | |
| FO | replay | `STRATA_WINDOW_REPLAY=rec/RECL.wrec`, `STRATA_WINDOW_RECORD=rec/FO.wrec`, `STRATA_WINDOW_RECORD_LOGITS=8` | the premise control's reference |
| CTL | replay | REPLAY=fw/CTLalt.wrec, RECORD=rec/CTL.wrec, LOGITS=8 | **the premise control** |
| FX | replay | REPLAY=fw/FX.wrec, RECORD=rec/FX.wrec, LOGITS=8 | the twin |
| FXrep | replay | the same as FX, RECORD=rec/FXrep.wrec | determinism |
| FXalt | replay | REPLAY=fw/FXalt.wrec, RECORD=rec/FXalt.wrec, LOGITS=8 | the twin |
| FXf | replay, **required** | REPLAY=fw/FX.wrec, RECORD=rec/FXf.wrec, LOGITS=8, **`STRATA_WINDOW_FAULT=norollback`** | the negative control, side 1 |
| FXbroken | replay, **required** | REPLAY=fw/FXalt.wrec, RECORD=rec/FXbroken.wrec, LOGITS=8, **`STRATA_WINDOW_FAULT=norollback`** | the negative control, side 2 |
| (FXdepth) | replay, optional | REPLAY=fw/FXalt.wrec, RECORD=rec/FXdepth.wrec, LOGITS=8, `STRATA_WINDOW_FAULT=depth` | INFO |
| TWIN | CPU | the new **twincmp** over the pairs below | |

**The alt rule** (for the harness edit). In a changed window, row t (t past the kept rows) gets the request's own prompt
token at index (7919 * t + 104729 * seq) mod n. If that equals the original, it takes the next prompt index. The new ids
are ordinary text ids inside the vocabulary. Nothing else in the W line changes (src, T, T_mtp, chain_n, a, bonus,
emit), so `validate` and the engine's history checks pass unchanged.

**The engine side needs nothing more:**
- the replay feeds the rows as written and takes a and the bonus as written;
- the fault is commit 3, the %.9g L lines commit 4;
- every replay's own record carries the greedy picks (`| g`) and the top-8 logits of all T rows.

**Why the negative control is the pair FXf / FXbroken.** Under the fault, FX's replay and FXalt's replay leak the same
natural rejections (their rows are identical). So FXf and FXbroken can differ only through the fixtures' replaced rows.
Their difference is exactly "the twin comparison sees leaked rejected-row content".

FXbroken against the clean FX differs already right after the first NATURAL rejection, so it only shows that a broken
commit is visible at all. That pair is INFO.

### What is compared: twincmp, record against record
**Masked text comparison.** A record is plain text, so the comparison is masked line identity. What is masked:
- the H line (its `replay=` / `fault=` keys are checked as preconditions);
- in a changed window, the replaced rows: their tokens in the W line's rows field, their `| g` picks and their L lines.

Everything else must be identical:
- the R / P / E lines;
- the W lines' fields;
- every other row's `| g` pick;
- every other row's L line: all T rows of an unchanged window, and the kept rows of a changed one.

**The first difference.** Records are written in decode order, so twincmp names the **first** differing line (request,
window, row, field). It classifies that line:
- **before:** a line before the first changed window. Nothing differs there yet, so this is **non-determinism**.
- **in-window:** a kept row of a changed window. Its logits were computed in the same window as the replaced rows, before
  that window's commit, so **no rollback can be involved**. This is **coupling**.
- **after:** any later line, the earlier ones identical. The changed rows' content reached a later window through the
  state. This is a **rollback leak**. The frozen form closes the residency effects that could also explain it.

### The pass rule, exactly
Read in this order; the first that applies decides.
1. **NOT AVAILABLE (run again)** when any precondition fails:
   - a replay's fidelity: its own record must equal its source on the structural fields;
   - samework: the client's ids must equal RECL's;
   - an `ERR replay` or `MISMATCH - not a faithful replay` line;
   - in FXf and FXbroken (FXdepth when run): the fault's start line or H key (`fault=norollback` / `fault=depth`) is
     missing; in RECL, FO, CTL, FX, FXrep or FXalt, either is present;
   - the start lines' slot counts are not equal across the starts;
   - a start line shows a placement other than the frozen form's (a PCIe share, fetch admissions, tier swaps).
2. **NOT DECIDED (the premise fails)** when any of these holds:
   - **determinism:** FX vs FXrep is not byte-identical, or any pair below has a "before" difference;
   - **row independence:** CTL vs FO, FX vs FXalt or FXf vs FXbroken has an "in-window" difference.

   Then nothing can be attributed. The report names the first such line.
3. **NOT DECIDED (blind fixtures)** when FXf vs FXbroken has no "after" difference. Under the fault, the twin
   comparison must see the replaced rows' content in a later window.
4. **PASS** when FX vs FXalt is byte-identical at every compared line.

   **FAIL** at the first "after" difference, which the report names (request, window, row, field).

This is Karl's rule (c) with the coordinator's 11-20 decisions: PASS only if FX = FXalt byte-identical AND the premise
holds AND the twin comparison under the fault differs. A premise that fails is NOT DECIDED. A negative control that
does not differ is NOT DECIDED (blind).

**Reported beside the verdict, never deciding it:**
- **INFO:** FXbroken vs FX (expected to differ right after the first natural rejection), and FXdepth vs FX and vs FXf
  when run.
- **FLAG + INFO (parked for Karl, 11-20):** CTL vs FO "after" differences. CTL changes the rejected rows of every natural
  rejection: about 550 windows in r24's RECL (1,324 windows, 771 of them fully accepted), against 7 fixtures. An "after"
  difference there is the same rollback property failing at a natural rejection. Counting it as FAIL would be a rule
  addition, so until Karl decides, the gate raises a FLAG and names the first such line.

### Expected GPU minutes
r24's measured steps on the same request set: a record about 1:46, each replay with LOGITS=8 about 1:45-2:11, each
including a start of about 15 s. The frozen form puts every miss on the CPU, which may add about 10-30 % per step
(unmeasured). %.9g makes the L lines about a third longer, which is negligible.

| run | serve steps | serve work | with 8080 down (stop / start, per-start checks) | worst case (1.5x) |
|---|---|---|---|---|
| required | 8 (RECL, FO, CTL, FX, FXrep, FXalt, FXf, FXbroken) | about 16-19 min | **about 19-22 min** | about 33 min |
| with FXdepth | 9 | about 18-21 min | about 21-25 min | about 37 min |

The CPU steps (FIX, the alt writer, twincmp) take seconds.

**Work still needed for the gate** (not done here):
- fw_harness.py: the alt writer and twincmp (with selftests);
- the r25 gate machinery: r24_rules.py's record / replay form rules, the frozen form's pins, the fault arms' start-line /
  H-line checks, and the FLAG line;
- the engine check: engine-r25p0216rr's 43-commit sha (below), for these arms only.

## 5. The fault switch (commit 635b3dcd9): STRATA_WINDOW_FAULT=norollback|depth

DIAGNOSTIC FAULT INJECTION, in the diagnostic engine only.

**Where v0.2.16 restores a window (read before placing the fault).** A verify window computes all its T rows from the
state at its start. Verifier::commit then launches the commit graph (Verifier::capture_commit). That graph reads a
device array `commit_` = [n_keep, n_keep - 1, the kept rows' positions or -1] and makes the state that of the kept rows
only:
- **GDN:** the recurrence is replayed over the first n_keep rows (`gdn_commit_layers`, or the per-layer
  `gdn_step_norm_multi`), and the conv history is taken after them (`gdn_conv_commit*`: `*n_keep`).
- **QSA:** each layer's indexer tail is restored from the window's snapshot, then the indexer keys of the kept positions
  only are appended, their pooled blocks included (`native_qsa_indexer_append_steps*`, positions from `commit_ + 2`;
  -1 skipped, and the kernel itself checks 0 <= pos < max_cells).
- **PLE:** the history is taken at row n_keep - 1 (`copy_indexed`, `commit_ + 1`).
- **K/V cells** of rejected rows are restored by nothing: the next window starts at the first rejected position and
  writes them again.

Nothing else reads `commit_`. The host's bookkeeping advances by n_keep: positions, the PLE prev tokens, and
generate.cpp's committed count.

**The fault** sits at that one restore point, in `Verifier::commit`'s fill of `h_commit_`: n_dev =
`wfault::restored_rows(mode, n_keep, last_t_)`.
- **norollback:** n_dev = T for a window that rejected rows. Every rejected row's GDN steps, conv input, indexer keys and
  PLE history are kept.
- **depth:** n_dev = n_keep + 1. Off by one draft: the first rejected draft's state is kept.
- **Nothing rejected** (n_keep = T, prompt windows, merged first windows, one-token windows): unchanged.

The host bookkeeping stays the true one, so a replay follows its record while the device state carries rows it should
not. n_dev never exceeds the window's T, so every buffer the graph reads holds this window's data (no out-of-bounds
risk). Every stage of a layer split applies it in its own commit.

**Not covered by the fault:** `pl_commit_async` (--pipeline-windows) and the batch commits. Both are refused beside a
replay anyway.

**Under rule (c) it would show:**
- **The negative control, FXf (FX + norollback) vs FXbroken (FXalt + norollback):** both leak every natural rejection
  alike. Only FXbroken's GDN state also carries the replaced rows of the fixture windows. So the pair should first differ
  in the window after the first fixture window (an "after" difference). A window's own rows are computed before its
  commit, so the difference never shows in the fixture window itself.
- **FXbroken vs the clean FX (INFO):** they differ from the window after the first natural rejection on.

**Start-up** (strata/core/window_fault.hpp, `wfault::parse`):
- **Refused, with one line saying why:**
  - outside `--serve`: right after the options, before anything loads (exit 2);
  - in serve without STRATA_WINDOW_REPLAY (exit 2);
  - an unknown value (exit 2).
- **Beside a replay**, the replay's own refusals come first: the serial loop, no --batch / --pipeline-windows / DFlash2.
- **When accepted:**
  - one start line: `strata serve: STRATA_WINDOW_FAULT=<name>: DIAGNOSTIC FAULT INJECTION - every commit that rejects
    rows restores ... Never on the port branch or a served engine.`;
  - the replay's own record's H line carries `fault=<name>`;
  - the twin check uses that key to see which arm had it.

**Unset or empty:** nothing changes. `restored_rows(kNone, n, T) = n`; the switch is read only at start.

**Tests:** tests/program/window_fault_test.cpp (CPU, header-only) covers:
- the refusals (no replay, not serve, unknown or wrongly cased values, each with its reason);
- the accepted values;
- the restored-row rule for every T <= 16 and n_keep <= T, never past the window.

**Not tested:** the engine's own wiring of the refusal (the exit-2 lines) would need the engine binary started, which
these rules do not allow. It is checked by reading the code and by its strings in the binary.

## 5b. The L lines at %.9g (commit 4, diagnostic only)

**What changed:** `wrec::logits_line` writes each logit with `%.9g` (r24: `%.6g`).
- %.9g is FLT_DECIMAL_DIG for float: strtof reads back the same bits, and two different floats never write the same
  text.
- So two records' L lines are byte-identical exactly when the logits are bit-identical. Rule (c)'s "byte-identical" is
  exact for the greedy picks and the top-8 logits.

**What did not change:**
- the grammar: fw_harness.py reads any float, and FORMATS.md's L line keeps its shape with 9 digits instead of 6;
- records written before this commit (%.6g) are not byte-comparable with later ones;
- unset (no STRATA_WINDOW_RECORD_LOGITS): nothing changes.

**Test:** window_record_test writes six floats (0.1f, 1/3, 24.000002f, FLT_MAX, FLT_MIN and a negative one) and reads
them back bit-identical.
- 0.1f is written as 0.100000001.
- 24.000002f is written as 24.0000019; %.6g would have written 24.

## Build and test (11-19 / 11-20, all under work/r23/nogap-run.sh as user units; no GPU program ran)

**Build script:** results/r25/port/build-r25p0216rr.sh, a copy of build-r25p0216.sh with these changes:
- the worktree and branch;
- PORT_COMMITS 43 since commit 4 (41, then 42 before), and engine-r25p0216rr;
- build trees build-rr / build-rr-tests in the new worktree;
- logs in results/r25/port0216rr/;
- TEST_TARGETS for the tests mode;
- a `wrtest` mode (now window_record_test + window_fault_test).

**Syntax prechecks** (work/day-1119/rr/precheck.sh: the engine build's own c++ flags, `-fsyntax-only`, on generate.cpp,
verify.cpp and the two tests), before each commit:
- build-r25p0216rr-pre1 (waited for the 2A gap until 14:43) and build-r25p0216rr-pre2;
- build-r25p0216rr-pre3 (waited for the 2B gap until 00:10);
- build-r25p0216rr-pre4 (waited for the kldiag2 gap until 00:41).

All OK. Their 4 warnings are upstream's (unused `lay` x3, `w`), the same as stage 2's build.

**Engine, 41 commits** (11-19 14:44:29-14:50:35, rc 0):
- sha256 2a47420a363bf9a258332fedbef7fa20a74bd80fac2c03a3bb9df346454983d2;
- kept in engine-r25p0216rr/prev-41/.

**Engine, 42 commits** (11-20 00:11:06-00:17:13, rc 0):
- sha256 8e6c3208a4ed5b2a5548aa360a4b4ecf4504acfaac6567690939a89f61bb4940;
- kept in engine-r25p0216rr/prev-42/.

**Engine, 44 commits: the current one** (11-20 01:10:06-01:16:13, rc 0, `-DSTRATA_DIAG_FAULTS=ON`, configure and cache say
so; 538 warnings as stage 2): sha256 **e14b5649ca2b8bbfba4916d0c3d84d70d4fd26ebaacf0e925e939354b3c92652** (SOURCE: v0.2.16 + 44
commits, branch r25-port0216-rr d35067a2b). CPU tests at d35067a2b: window_record_test, window_fault_test and
window_fault_off_test, 3 of 3 passed (350 ctest entries).

**Engine, 43 commits** (kept in prev-43/; unit build-r25p0216rr, `engine` mode, 11-20 00:42:48-00:48:55, rc 0):
- 158/158 targets;
- 538 warnings, the same texts and counts as stage 2's build-r25.log;
- lowest MemAvailable 31,439 MB.

engine-r25p0216rr/strata **sha256 3fffe31e4979e721b105bcfbbe23eb5040250acd87be312204c1a7b6fc9fbd3c** (SOURCE: v0.2.16 + 43
commits, branch r25-port0216-rr d00095dd4, tree 877c04a2902f).

The binary carries:
- STRATA_WINDOW_RECORD, STRATA_WINDOW_REPLAY (with _DRAFT, _LOGITS) and STRATA_WINDOW_FAULT;
- the MISMATCH line, the refusal lines and the DIAGNOSTIC FAULT INJECTION line;
- the L line's format ` %d:%.9g`. prev-42 has ` %d:%.6g`.

prev-41 carries no STRATA_WINDOW_FAULT. engine-r25p0216s2 carries none of these strings.

**Tests** (unit build-r25p0216rr-tests, `tests` mode, TEST_TARGETS="window_record_test window_fault_test", rc 0, at
d00095dd4): 349 registered ctest entries (stage 2's 347 + the two).

**The CPU tests** (`wrtest` mode, ctest, CUDA_VISIBLE_DEVICES empty), 2 of 2 **Passed** at d00095dd4, as at 635b3dcd9:
- **window_record_test: ok.** 77 check sites: 8dc402a3b's 71, minus the route_trace cross-check, plus 3 for `top_k`, plus
  4 for the %.9g round trip (over six floats).
- **window_fault_test: ok.** 19 check sites; 4 of them run over the 136 (T, n_keep) cases.

Logs: results/r25/port0216rr/wrtest.log and wrtest-v.log.

**Not done here:**
- No GPU program, engine or server was started.
- The ctest CPU suite as a whole was not run.
- No live record / replay was made.
- The fault was not run.

So "unset = the port's engine" and "the fault makes FXbroken differ" rest on reading the code, not on a run.

## Open points
1. **The gate's tooling** (section 4):
   - fw_harness.py's alt writer and twincmp;
   - r24_rules.py's form rules carried into the r25 gate machinery, with the frozen form's pins;
   - the fault arms' start-line / H-line checks;
   - the CTL FLAG line.
2. **Parked for Karl:** whether CTL vs FO "after" differences at natural rejections count as FAIL. Until he decides, they
   are FLAG + INFO.
3. **Port deviations to confirm** (none changes the unset path):
   - the two start-up refusals (DFlash2 in serve; a replay beside STRATA_FOLLOW);
   - the E line's `windows=` fix;
   - the hold=N:ID -> tcap / tend mapping.
4. **One review of the four commits**, as for every stage-2 piece. The engine sha above is for the fixtures arms only;
   the daily and engine-r25p0216s2 are unchanged.

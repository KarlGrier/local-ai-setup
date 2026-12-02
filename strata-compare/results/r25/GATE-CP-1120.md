# The v0.2.16 coupling gap: work/r25/gate-0216cp/ (2026-11-20, desk; not run)

**What it is.** Karl's decision of 11-20 (~07:05): "Isolate the coupling source first, then pick the rule."
- The fixtures gate (results/r25/GATE-FX-RESULT-1120.md) came back NOT DECIDED (premise).
- In the first changed window (request 0, window 1, pos 24224), row 0's logits change when ONLY the rejected rows' tokens change.
- This gap finds WHICH part of v0.2.16's verify window does that, and OF WHICH KIND it is (Karl's question).

**The engine:** the DIAGNOSTIC engine-r25p0216rr (e14b5649ca2b, branch r25-port0216-rr, 44 commits). It is never served.
**Nothing switches.** No `.ready` is written. No engine code was changed.

**The classes used below** (Karl's rule, applied to the mechanism):
- **MODEL STATE:** a kept row's computation reads data derived from another row's tokens. A leak of this kind is a FAIL.
- **PLACEMENT:** another kernel shape, device or split computes a kept row. Its inputs and weights are its own; only the float
  addition order moves. This is rounding-level: judge it with the divergence rule.
- **CACHE:** another cache slot or resident copy serves a kept row. The bytes are the same, so it is bit-neutral.

## The desk's answer (unconfirmed static analysis; the gap measures it)

**The prime suspect is the CPU expert pool's group-size rule (#152). It is PLACEMENT, so rounding-level.** How it works:
- The pool computes each CPU expert once per window, over the nt window rows routed to it (one job per expert:
  engine/src/core/expert_source.cpp:5346-5392).
- At nt = 1 a row gets ggml's one-token dot, or the 512-bit one-token rows (engine/src/kernels/cpu/native_expert.cpp:505).
- At nt >= 2 it gets the multi-token 16-lane kernels (native_expert.cpp:553-575). The IQ4_NL down rows follow the same rule
  (native_expert.cpp:650, 672).
- The engine's own comment (native_expert.cpp:439-447): "a token's expert rows then round differently alone than in a group, so
  greedy output can depend on how many drafts a verify window held".
- So a rejected row that shares a CPU expert with row 0 turns nt from 1 to 2 (or back), and row 0's expert rows round
  differently. Nothing of the rejected row's values enters row 0's arithmetic.

**Why it fits the data:**
- In the frozen form the CPU pool runs 37-52 % of all routed entries (the fixtures gate's FX log: CUDA0 30-42 %, CUDA1 18-22 %,
  CPU 37-52 % per request). That is ~175-250 of a row's 480 (layer x expert) entries.
- One changed nt anywhere is enough to move row 0's bits.
- The size fits too: row 0's top logit is 33.137 vs 33.091, others 19.72 vs 19.86. The size fits rounding amplified over 48
  layers; the gap decides whether it is only that.

**Every other part of the window reads, by its code, only the row's own data (at a fixed T, which FX and FXalt share).**

## The suspects, their switches, their class

| key | suspect | how a rejected row could reach row 0 | existing switch (source) | class |
|---|---|---|---|---|
| **mt** | the CPU pool's group-size rule (#152) | its routing changes nt of row 0's CPU experts -> the other kernel | `STRATA_IQ_MT_MIN=1`: the multi-token kernels for every group, "output independent of the drafting" (native_expert.cpp:439-447 gate/up, :650/:672 down) | **PLACEMENT** (rounding-level) |
| **old** | the GPU experts' multi-entry kernels: CUDA0's 3238 resident, CUDA1's 3300 helper experts | a group's entries go up to 4 per pass (iq_kernels.cu:1976). Per entry, by design, "the same calls k, lane-strided the same way, summed in the same order" (row_dot_multi, iq_kernels.cu:1506-1526). sm_120 also takes the gate/up+SwiGLU kernel (iq_kernels.cu:4258). CUDA1 runs the same kernels (remote_experts.cpp:342) | `STRATA_OLD_IQ_MMVQ=1`: the per-column / per-entry kernels, "bitwise equal to the new ones" (iq_kernels.cu:3424-3425, 4222-4252) | **PLACEMENT** (rounding-level); not expected |
| **att** | the QSA split tensor-core attention (P2 sets `STRATA_QSA_SPLIT_ATTN=1`) | a row's own cells split over up to 20 blocks. The split count comes from n_q and the SM count only (qsa_prompt_attn.cu:2386-2433, :2419) | `STRATA_QSA_SPLIT_ATTN=0`: qsa_decode_attn_batch (verify.cpp:2226-2235) | row-independent by design. If it alone removes the coupling, a row reads another row's K/V: **MODEL STATE** (suspected; desk) |
| **dec** | the batched (multi-row) dense launches: the PLE projections, residual writes, QSA projections / norm-RoPE / K-V and indexer appends, the router, the combine | "every row's arithmetic is the single-token call's" | `STRATA_DEC_BATCH=0`: token by token (verify.cpp:1398) | row-wise by design. If it alone removes it, a batched kernel reads across rows: **MODEL STATE** (suspected; desk) |

**The QSA block selection** (one of Karl's typical suspects) has no switch. It is not a suspect by reading:
- The window's indexer keys are appended before the scores (verify.cpp:1937-1958, then 1972-1984).
- But each row scores only its own completed blocks.
- The incomplete tail block scores the constant `dead` key. `pooled[n_bid]` is not read there, because a later row of the window
  may already have completed that block (engine/include/strata/kernels/qsa_select.hpp:8-14).
- The top-k is per row and gives integer ids, ties to the lowest index.
- No existing switch makes the attention dense. A dense mode would be a new diagnostic commit (not made).

**Not switched here.** For each: no switch exists, or it is not active at the first changed window, or the frozen form already
removes it.

| part | why | class |
|---|---|---|
| KV streaming (`--kv-resident 32768`; the FX log: "32768 of 262144 cells per QSA layer in VRAM") | The window's selections are resolved into VRAM together (layer.cpp:1022-1027, verify.cpp:2221), so another row decides which slot holds a block. The bytes are exact copies. Nothing is evicted below 32768 cells, and request 0 is at 24224. Requests 2-3 (33404+) lie beyond: only later windows' INFO. No switch fits VRAM at 262144 cells. | CACHE (bit-neutral) |
| the expert cache | PROFILE-ranked, no eviction (the FX log), `--adapt-swaps 0`, `STRATA_ADAPT_FETCH=0`: no admission in a window. The lines gate refuses any fetch / admission line. | CACHE (frozen) |
| the device plan (E-6, verify.cpp:2330-2334) | It never applies here: `device_plan_` needs `STRATA_VERIFY_DEVICE_PLAN=1` (verify.cpp:1332-1337), which P2 does not set. | off |
| the pool's task split | pool_determinism.cpp: the same bits with any thread count and any row split | none |
| `STRATA_ROUTE_TAIL_SKIP` (expert_source.cpp:5025, 5330) | P2 pins it to 0. If on, a missed expert that every row of the window routes low would be skipped: a window-wide rule. | it would be MODEL STATE; it is off |
| the GDN recurrence and conv | Token by token from the window's untouched state (verify.cpp:1807-1840; the kernels "loop over the tokens", verify_kernels.cu:1265-1269). Row 0 reads the history and itself. | none |
| the PLE history | row by row (verify.cpp:1618-1638) | none |
| the HC read, the head, the dense mmvq | per-token arguments and sums. The head and the projections are per column at a fixed T (equal in FX and FXalt). | none |
| the int8 KV cache (`--kv int8`) | one FP16 scale per 64 values, per cell, per KV head (kv_q8.hpp): writing rows 1-3 re-scales no earlier cell | none (row-local) |
| CUDA1's helper experts | the helper claims the window's entries per expert by its slot (remote_experts.cpp:283-293) and quantizes per row (:331-340); its kernels are old's | none beyond old |
| the doorbell's Q8_K rows (`STRATA_ROUTER_Q8K=1`), quantize_q8_1_rows, the shared expert | per row; the shared expert runs n rows at a fixed T | none (row-local) |
| the pool's arithmetic under `STRATA_SPEC_EXACT=1` | Default, not WindowInvariant: `mtp.prob()` needs `h_q_`, allocated only for `STRATA_SPEC_PROB` without `STRATA_SPEC_EXACT` (mtp.cpp:707), so serve takes the Default pool (generate.cpp:22411). This is why mt is active in P2's form. | - |
| `NativeArithmetic::WindowInvariant` (generate.cpp:1630-1640) | The pool's invariant arithmetic exists, but serve picks it only under `STRATA_SPEC_PROB` (generate.cpp:22411), which also changes acceptance. Not a one-switch removal, so not used; `STRATA_IQ_MT_MIN=1` is the direct one. | - |

## The gap (prepared, not run)

**The form.** Every arm is the fixtures gate's replay arm, plus its suspect's switch set, and nothing else:
- P2's test form on engine-r25p0216rr;
- the frozen form: `--expert-cache 2500 --pcie-frac 0 --adapt-swaps 0`, `STRATA_ADAPT_FETCH=0`;
- `STRATA_DEBUG=1`;
- `STRATA_WINDOW_REPLAY` / `_RECORD`, and `_RECORD_LOGITS=8`;
- no fault key.

`configs check` also refuses a switch whose value P2 already has.

**The sources** are the fixtures gate's stored files from its run 2. They are copied into results/r25/gate-0216cp/ before the gap,
each at a sha256 pinned in the rules:
- fw/FX.wrec, fw/FXalt.wrec, fw/FXalt.changes.json (7 windows, 12 rejected rows);
- as references: rec/FX.wrec, rec/FXalt.wrec, req/RECL/rec.jsonl.

The `sources` step also checks:
- the first changed window = request 0 window 1, kept 1;
- the premise on the stored references: the rule says KEPT there.

**Do not re-run the fixtures gate before this gap.** Its driver moves results/r25/gate-0216fx away, and then this gap refuses.

**The arms** (11 required in this order, then 1 optional):

| arm | replays | switches | role |
|---|---|---|---|
| FX0 | FX | none | the baseline here. If it is bit for bit the stored FX, the stored pair's KEPT holds in this gap |
| FXmt, FXaltmt | FX, FXalt | `STRATA_IQ_MT_MIN=1` | pair **mt** (the prime suspect first) |
| FXall, FXaltall | FX, FXalt | all four | pair **all**: THE CONTROL that the premise CAN hold |
| FXold, FXaltold | FX, FXalt | `STRATA_OLD_IQ_MMVQ=1` | pair **old** |
| FXatt, FXaltatt | FX, FXalt | `STRATA_QSA_SPLIT_ATTN=0` | pair **att** |
| FXdec, FXaltdec | FX, FXalt | `STRATA_DEC_BATCH=0` | pair **dec** |
| FXallrep | FX | all four | optional INFO: determinism under the control |

**Each start is checked exactly as in the fixtures gate:**
- envchk: the switches are part of the config's env, so a missing or extra one fails;
- lines: no fault line, no PCIe / fetch line, one "replayed" line per recorded request, no MISMATCH;
- the watch: swap, MemAvailable, foreign GPU users, time limit, kernel checks;
- the record gates: rec_, fault_ (no key), fid_, rows_ (8 ids + an X line per row), same_ (the client's ids = the fixtures gate's
  RECL's).

**THE RULE (per pair).** The first changed window = the changes file's first window in decode order.

| result | meaning |
|---|---|
| **REMOVED** | Every kept row there (row 0) is byte-identical in the two records: its `g` pick, its L line (%.9g) and its X line (the full-row hash), and nothing differs before that window. That switch set removes the coupling there. |
| **... and the whole replay** (review MUST 1) | A removal is CLEAN only if the pair is identical over the whole replay (fwfx twin). Otherwise it is "REMOVED AT THE FIRST CHANGED WINDOW, THE PAIR DIFFERS LATER", with the first later difference and fwfx's class: after / ambiguous = a leak reading (the MODEL STATE kind), in-window = another source at a later changed window. If the CPU rule were the only source, a removing pair must be identical everywhere: the committed state after each changed window is then bit-equal. |
| **KEPT** | A kept row differs (g, L or X). |
| **NA** | An arm is not ok, the records are not twins, a kept row has no L / X line, or a difference comes before the first changed window (non-determinism). |

**Evidence** that the coupling is present in this gap (needed before a removal counts): FX0 is the stored FX bit for bit, or a
pair here is KEPT.

**One row, under the switch's own routing (review LOW 3).** A REMOVED rests on row 0 of one window, computed under the switch.
Rounding changes under a switch can change which experts the rejected rows share with row 0 (a trigger change). With dozens of
shared (layer, expert) pairs per window, all triggers vanishing is improbable, and MUST 1's whole-replay check corroborates it: the
6 other changed windows hold 27 more kept rows.

**INFO** (never deciding):
- the rest of a KEPT pair (fwfx twin);
- "bits": each switch's FX against the stored FX. Does the switch move any bit at all? old and dec should move none.
- FXall vs FXallrep;
- "base": the rule on the stored pair.

**The verdict (line 1)**, the first that applies:

| # | verdict | when |
|---|---|---|
| 1 | NOT AVAILABLE | a pre-gap check failed, a stop, unequal slots, or every pair NA |
| 2 | NOT DECIDED (contradiction) | a single pair REMOVED, the ALL pair KEPT |
| 3 | NOT DECIDED (no evidence in this gap) | a pair REMOVED, but nothing shows the coupling is present here |
| 4 | REMOVED AT THE FIRST CHANGED WINDOW (by \<s\>); THE PAIR DIFFERS LATER: \<class\> at \<first\> - not isolated: desk | a single pair REMOVED there, its whole replay not identical (MUST 1) |
| 5 | **ISOLATED: \<suspect\> (its class)** | every removing single pair identical over the whole replay; one clean removal, with the evidence, is enough; the ALL control need not have run |
| 6 | REMOVED AT THE FIRST CHANGED WINDOW ONLY BY ALL FOUR TOGETHER; THE PAIR DIFFERS LATER: ... | every single pair KEPT, ALL REMOVED there but not identical everywhere |
| 7 | ISOLATED TO A COMBINATION | every single pair KEPT, ALL REMOVED and identical everywhere |
| 8 | NOT ISOLATED (some single pairs not available) | ALL REMOVED, no single REMOVED, some single NA (ALL's later difference named beside it) |
| 9 | NOT ISOLATED (survives all four) | another source: desk |
| 10 | NOT AVAILABLE | no single pair removes it and ALL is NA |

Beside 4 / 5 (review LOW 4): more than one single pair REMOVED adds "[FLAG: more than one single switch removes it: desk]" to
line 1, and a FLAG line to decision.txt (two sources, or an overlap).

Line 2 answers **KARL'S QUESTION**, and only a CLEAN removal answers it:
- mt / old: PLACEMENT, rounding-level;
- att / dec: MODEL STATE suspected;
- a clean combination: each class;
- a removal whose pair differs later: not answered, the later difference's reading named (desk before any rule).

**Lines 1-4 go to Karl:** the verdict, his question, the rule per pair (with each removal's whole replay), the rest of each pair.

**Fidelity.** A replay forces the recorded windows: the rows (generate.cpp:22182), the accepted count and the bonus
(22462-22467). The engine never compares its own picks with the record. Its checks are the position and first token (22158), the
committed-row cut, which follows from the forced tokens (22488), and the MISMATCH line, which counts windows, tokens and the
finish only (22845-22857). So a switch that changes the arithmetic still follows the record. If a switched replay refuses or mismatches anyway (line_ / fid_ FAIL), its pair
is NA and named. The fallback is a NEXT gap: a fresh live RECL under that switch, `fwfx.py fixtures` on it (the same alt writer),
then its FX / FXalt pair. It is not automatic here, to keep 8080's downtime bounded.

## The minutes

| | expected (8080 down) | worst case |
|---|---|---|
| open + 11 required starts (~2 each) + end | **~24 min** | **53 min** (GAP_MAX_MIN = deadline 36 + WORST_OVER 17) |
| with the optional FXallrep | ~26 min | 53 min |

- The basis: the fixtures gate's run 2 on the same replays, a start every 1:50-1:54. The switches may add 10-50 % to the decode
  part (unmeasured; DEC_BATCH=0 the most).
- The pre-gap part (8080 serving) takes < 1 min (the dry run: 4 s).
- On a weekday, the starter must reach its first window check by **17:02**, and begin by 17:07. KARL_NIGHT_1119 ended 07:00 today.

## What ran (all CPU, at the desk; nothing on the GPU, no engine, no server)

- **gate0216cp_rules.py selftest: 59 checks, 0 failures** (11-20 11:31 after the review, via nogap-run; 56 before it).
  - On the REAL stored records, the rule gives KEPT at request 0 window 1 (pos 24224, T 4, kept 1), row 0 L/X, 5559 of 5606 rows
    differing: the fixtures gate's finding, reproduced by this code.
  - It also checks the read-only files' shas, the window rule (gate 2B's, called), the sources (pins, a changed byte, a missing
    file), the configs on the real s2, the pins, envchk, lines, the rule's classes, and decide on 22 synthetic gaps. New after the
    review: a leak under mt's switch (mt the source) is REMOVED only at the first changed window and not isolated; a combination
    whose ALL pair differs later is no combination verdict; two single removals carry the FLAG.
- **The driver's `--dry-run`: 0 refusals** (11-20 11:03, 11:08, and 11:33 after the review, via nogap-run; the 58-min window
  11:33-12:31).
  - The engine e14b5649ca2b was checked against its SHA256 file and SOURCE. buildopts PASS.
  - The sources were copied into scratch (read only from results/r25/gate-0216fx). CONFIG CHECK OK (12 arms), the pins and the
    request plan passed.
- **gap-mock-test.sh: 60 checks, ALL CHECKS PASSED** (11-20 11:31:47-11:37:18 after the review, 331 s, via nogap-run; writes
  only scratch/mock; 59 before the review).
  - 5 machinery checks (the argument check, no cd, no /tmp, critical alerts, fd 8 / 9, the window rule = gate 2B's).
  - 32 driver scenarios. One per verdict class: mt (ISOLATED, PLACEMENT), att (ISOLATED, MODEL STATE suspected), mt + att (a
    combination), another source (NOT ISOLATED), no coupling (NOT DECIDED: no evidence), a leak in the mt pair and a late
    difference in it (REMOVED AT THE FIRST CHANGED WINDOW, not isolated: LK, ND). Arms failing in each way: MISMATCH, no X
    lines, 7-id L lines, a missing switch in the engine, a PCIe probe line, unequal slots, a client failure +
    an engine restart, VmSwap, the deadline before FXold, a 0-min deadline. The machinery: a changed stored source, a bad s2, the
    engine missing, no diag build, Saturday, 17:20, the window closing in begin, a build unit, a held lock, a second instance,
    the priority hold, a kernel error, engines left, end failing, a signal.
  - 13 starter scenarios (the .ready without each key, fxr included; busy, hold, no result, engines, another instance, a changed
    snapshot, an edited driver).
  - The first run (11:02-11:07) had 58 of 59: one check's expected text was too strict (CF: the lines gate also names the fatal
    line). The check was fixed, not the gate.
- Read only: v0.2.16's verify window (engine/src/core/verify.cpp), the CPU pool (expert_source.cpp, kernels/cpu/native_expert.cpp,
  iq_avx512.cpp), the GPU grouped kernels (kernels/cuda/iq_kernels.cu), CUDA1's path (core/remote_experts.cpp), QSA (qsa_select,
  native_qsa_indexer.cu, qsa_prompt_attn.cu, layer.cpp), the GDN launcher, the replay code (program/generate.cpp), the fixtures
  gate's logs and records. Nothing was changed in any engine branch.

## The review (11-20): NOT CLEAN, 1 MUST / 4 LOW, all fixed

Notes: work/day-1118/review-s1/r0216/cp/REVIEW-NOTES.txt. The desk list, the mt switch's effect, the class reading, replay
fidelity and safety held. Each changed file is backed up as `<file>.before-review` (gate0216cp_rules.py, gap-mock-test.sh,
RUN-ORDER.txt, this note).
- **MUST 1:** a removing pair (and ALL, for the combination) is judged over the whole replay; one that differs later reads
  "REMOVED AT THE FIRST CHANGED WINDOW; THE PAIR DIFFERS LATER" and does not answer Karl's question; only a clean pair supports
  ISOLATED. Lines 1-4 go to Karl. The gate line is `twin_<s> REMOVED-FIRST` for such a pair. New selftest and mock cases (LK, ND).
- **LOW 1:** the size fits rounding; the gap decides. The device plan never applies here.
- **LOW 2:** the int8 KV scale, CUDA1's per-expert claim, the Q8_K rows and the Default arithmetic under SPEC_EXACT are in the
  "not switched" table.
- **LOW 3:** the one-row caveat is stated with the rule.
- **LOW 4:** the FLAG for more than one single removal.

## Open questions

1. **The class nuance (for Karl).** If mt carries the coupling, rejected work changes no kept row's inputs, only which kernel shape
   computes it. But the kept rows' own state bits (their K/V cells, the GDN state after the commit, the PLE history) still move at
   the rounding level, as any rounding does. The desk reads Karl's rule ("only changes cache or placement state, which can only
   move rounding") as covering this. Karl confirms.
2. **The rule after the isolation (Karl's pick).** If mt is isolated, two options:
   - rule (c) again, in a mode with `STRATA_IQ_MT_MIN=1` added to the frozen form. The exact twin becomes decidable there, and the
     rollback code is the same in every mode (measured cost of the switch: -1..-3 % decode on IQ3_S, AVX-512, the engine's own
     note);
   - rule (b).
3. **Cross-gap determinism is unmeasured.** If FX0 is not the stored FX bit for bit, the stored base cannot serve as evidence.
   Then the KEPT pairs must.
4. **`STRATA_DEC_BATCH=0` and `STRATA_OLD_IQ_MMVQ=1` are old paths on v0.2.16's verify window.** They may be slow, or may fail. A
   failure makes that pair NA; the others still decide.
5. **The dry run's per-arm plan line** lists the four suspect keys as set in each arm, P2's `STRATA_QSA_SPLIT_ATTN=1` included
   (cosmetic; labelled "suspect keys in its env").
6. **The fixtures gate's results folder must stay where it is until this gap ran** (see The sources).

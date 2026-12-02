# X2 - the old 12-wide lookup failure (desk, 2026-11-13)

**Grade: EXPLAINED.** No speculative-sampling invariant is implicated. The run that failed never drew a token from a
9- or 12-row window and never used a lookup draft. What changed was the target's numerics: `--lookup-max-t 12` reads
every request's prompt tail through 12-row windows. The tie sits in a narrow band where the engine's own window
variance at that position is ~3.7 points, larger than the test's resolution (2.3 points), and the gate compared the
draws against a 1-token-window reference.

**This does not clear wide lookup draws.** They were never sampled, so their exactness is untested rather than failed.
The test that settles both questions is at the end.

## The run

- **Where:** gap 17 part b (11-04, 06:13-06:38), item (1) "lookup windows up to 12".
- **Arms:** `P0210t-ess-L12` (essL) against `P0210t-hnospec` (no-spec reference) and `P0210t-ess` (ess, same build,
  `--lookup-max-t` off). The build is `engine-r22p0210m`, source `strata-r22p0210m` (the v0.2.10 port twin).
- **Evidence** is in `results/r22/gap17/`:
  - `decision.txt:42-51` and `gates.txt:19-20, 79-90`;
  - `sp/`: the case file, the samples, the engine logs, `logp-*` and the `analyze-own-*` tables.
- **The plan:** `work/r22/GAP17-README.md:166-203`, driver `work/r22/gap17.sh:464-468`.
- **The case:** arith-j3, T = 0.6, 4,000 samples. The prompt is "17 * 23 + 144 / 12"; the prefix ends "...144/12=1"; the
  path is "2. Sum"; the tie is '=' (28) against ' ' (220).
- **The result:**

  | arm | '=' at the tie, on path | against expected 51.6 % |
  |---|---|---|
  | essL | 55.5 % (2,137 of 3,852) | chi-square 23.1, p < 0.001 |
  | ess | 52.8 % | PASS |

  essL against hnospec: +3.6 points, p 0.0015. The exact7 pair also differed (greedy 3/5 identical, also with the
  GR_FORK=0 control), so the gate classed it WINDOW-VARIANT.

## Findings

### 1. The lookup drafter never fired, and no draw came from a 9/12-row window

- essL's 4,000 requests offered only MTP drafts:
  - every summary line reads "N MTP windows with drafts" covering all drafts, e.g. "drafts accepted 3 of 6 ... 2 MTP
    windows, 3.00 drafts per MTP window";
  - the log has no suffix-draft line (`grep -c suffix` = 0);
  - "MTP windows up to 7 tokens" (`englog-essL.txt:50`).
- The README already says so: "arith-j3's tie never sits in one, so part b's L arm checks the 12-row default's machinery,
  not a 12-row window's draws" (`GAP17-README.md:193-195`).
- So the point-mass proposal, `accept = p(d)` and the residual for copied tokens were **not exercised**. They cannot be
  what failed.

### 2. 12-row windows still ran, in the prompt read

- With `--lookup-max-t` > 0, `--spec` is raised to 12 (`strata-r22p0210m/src/program/generate.cpp:4179-4182`).
- The prompt's short read through the verify windows "takes the allowed sizes too" (`generate.cpp:16655-16661`:
  `T = graph_fits(policy.fit(min(S, b - q)))`, sizes 1-9 and 12).
- Every request after the first re-reads 37 prompt tokens (positions 71-107, "71 reused + 37 read"; `--short-read` 64 >=
  37). The arms read them in different windows:

  | arm | windows for the 37 tokens | mean of 3,999 re-reads |
  |---|---|---|
  | essL | 12 + 12 + 12 + 1 | 178.3 ms |
  | ess | 8 + 8 + 8 + 8 + 5 | 196.9 ms |
  | hnospec (suffix 0, `--spec` 7; its log says "window up to 7 tokens") | 7-row windows | 209.1 ms (4,089 re-reads) |

- The context every tie is drawn from was therefore computed through 12-row windows in essL: the KV and the GDN state.
  The verify path runs a window past 8 rows as two groups (`verify.cpp:1369`) and in chunks of `kFusedGrMaxT` columns
  (`verify.cpp:2553`). It also captured a 12-row graph and sized its buffers for 12 ("window up to 12 tokens").

### 3. The tie's state differs bitwise between arms and between window schedules

- At L = 111, the state the tie is drawn from (`STATE_HASH` lines), the arms' hash sets are disjoint:
  - essL: gdn 6bccfe40 / 586c1306 / 0388e30f / 28e0e307 ...;
  - ess: 5767ca77 / beba138d / 73942669 / e4a002e4 ...;
  - hnospec: one state for all 3,831 on-path draws (a737f025).
- The engine says it is "not bitwise window-invariant" itself (`generate.cpp:17899-17901`, gap 14).
- My pairing of each sample with its request's hash matched all 4,000 per arm on the third path token (`x2_pair.py`,
  `pair.txt`). It also shows the end-of-request hash depends on how the tie's window was resolved. In essL's main state,
  '=' = exactly the 1,688 "3 of 6" requests and ' ' = exactly the 1,003 "1 of 6". The 385 "2 of 7" requests form their
  own state, with ' ' every time.
- So the per-state shares are conditioned on what happened at the tie and are no test of p. Only the marginal is. The
  all-' ' groups are consistent with exact accept/residual: after an over-proposed '=' is rejected the residual has no
  '=', and an under-proposed ' ' is always accepted.

### 4. The engine's own window variance at this tie is the size of the failure

- Same build, same token history, the tie scored by teacher forcing:

  | decode windows | p('=') / p(' ') at T=1 | '=' share through the T=0.6 chain |
  |---|---|---|
  | 1-token (`logp-hnospec.txt`) | 0.505 / 0.486 | 51.6 % |
  | 1 then 3 (`logp-hnospec-t3.txt`) | 0.527 / 0.464 | 55.3 % |

- The gate's own diagnostic `chk2diag_p210`: 1,976.9 vs 2,116.9 expected of 3,831.
- The shift is +3.7 points. It comes from a logit-gap change of ~0.09 nats, which is within this engine's rounding
  range. essL's 55.5 % lies inside that band. ess's 52.8 % is also an exact draw from window-dependent probabilities;
  it only happened to land nearer 51.6 %.
- The reference (llama.cpp's probabilities, which match the 1-token twin: hnospec observed 51.9 %, its `hashpair`
  MATCH) describes a 1-token-window draw. No speculative arm draws the tie from that state.

### 5. The other candidate invariants

- **Proposal law vs draft selection:** the draft length comes from the cost gate and the cumulative rule, both on the
  draft side; they choose rows, not outputs. Not implicated.
- **Stopping on the sampled token:** `max_tokens` = 4, no EOS on path. Not implicated.
- **Rejected work leaking into state:** the end-state hash at L = 111 does depend on how the tie window was resolved
  (finding 3). That is path-dependent rounding of the stored state, not of the draw itself; the tie is drawn before that
  state forms, and each request re-reads from the 71-token checkpoint. It is rounding-level, not a demonstrated leak,
  but it is the same window variance, and in a chat it carries into the next turn.
- **Wrong test or reference:** yes, partly. The draws were judged against a 1-token-window reference with a resolution
  (2.3 points) finer than the engine's window variance at this tie (3.7 points). A speculative arm can fail it while
  sampling exactly.

## What would settle it (not run: GPU, a gap)

1. **The essL arm against its own target (confirms the explanation).** Teacher-force essL's config with
   `--lookup-max-t 12` and its real schedule: the 37-token re-read in 12-row windows, then the dominant decode window
   shapes. Require hashpair MATCH with the sampled states. Mix the tie's T=0.6 probabilities by the observed schedule
   shares (`pair.txt`) and compare with 55.5 %.
   - A simpler control is essL-nospec: the same config with `--spec-min-p 2`, so the re-read uses 12-row windows and the
     decode 1-token windows, against the forced T1 probability of that config. If it also lands near 55 %, the shift is
     context numerics alone.
2. **Real wide lookup draws (clears the wide verifier; the README's open item 1).** Build a case whose prompt quotes
   40-60 tokens ending just before a near-tie (the twin's 1-token p between 0.3 and 0.7), so the lookup copies 12+ tokens
   and the tie is drawn inside a 9/12-row window. Use 4,000+ samples, judged against the same build's probability in
   the same window shape (forced, hashpair MATCH), with the 1-token probability reported beside it to show the variance.
3. **The gate rule.** Either make the verify path bitwise window-invariant: every column's arithmetic independent of
   width and grouping, as GR_FORK's read already is, but the MoE grouping/placement, GDN and attention splits are not.
   Or judge a speculative arm's draws against its own-window target, with the window variance measured beside it.
   Which of the two is lossless enough is Karl's call under the 11-11 outputs-repeat rule.

**For the plan:** X10's desk analysis is unaffected. Building a wider verifier needs test 2 (plus 1 for the record) and a
decision on 3. The failure itself no longer stands unexplained.

Files: `x2_pair.py` (log/sample pairing, reads `results/r22/gap17/sp` only) and `pair.txt` (its output).

# v0.2.17 gate 2C-serve: FAIL on the tool-call count rule; everything else PASS. The evidence says chance, not the port (2026-11-20)

**The gate:** work/r26/gate-0217s2c/ (review CLEAN WITH LOWS; rules frozen 01d6446f5206).
- It ran 13:00-13:33. 8080 was down 17 min; the kernel check after is ok. Nothing switched.
- **The arms:** P2 = r26-port0217-s2.json on engine-r26p0217s2. The daily is configs/P028x.json.

| part | result |
|---|---|
| the serve suite + fence4 | PASS: 2,144 tests, 0 failed (26 skipped); keep_live 6, thinking_hold 18, undeclared 49 |
| **tool calls (rule: the port's spurious <= the daily's AND lost <= the daily's)** | **FAIL:** the daily 54 responses, 2 spurious, 0 lost; the port 54, 3 spurious, 1 "LOST?" |
| the strict undeclared rule, live | PASS: 5 of 6 out as calls, 1 no call (model), 0 strict-form calls back as text; counter and log agree |
| #6120 live (a refused undeclared call asked again) | PASS: 6 of 6 out as calls, counted as undeclared (the refused name not re-declared) |
| the mismatch guard, server pins, launcher, keep=1, continuations | PASS |
| pictures | PASS: both readers exact on the table; v0.2.17's own reader 1.81 s v mtmd 6.18 s per picture (cosine 0.9997). **FLAG (Karl decides):** log lines 3/6 + 3/6 on the own reader v 3/6 + 4/6 on mtmd |
| build / config / start checks | PASS (35 pins + 4 keys; the fork off, v2 on) |

## The "LOST?": a chance draw, misread by the client (desk investigation, the reviewer)
- **The case:** opencode o-write-test, rep 0. The reply is byte-identical to v0.2.16 run 1's (1,421 chars of reasoning).
  - The model drafts a pytest file in its thinking, including a fake chat turn: `<|im_start|>tool_call` / `<tool_call>function` / `<parameter=path>` ... `</parameter>`.
  - It then ends its own turn with its end token, still inside the thinking. The engine log says `stop, cancel=False`, with no server stop and no stop string.
- **The three parsers agree:** the recorded reasoning was fed through the port's, the daily's (P028x's tree) and stock v0.2.17's parser, with the request's own tools and four continuations.
  - All three give identical output: everything stays reasoning, no call is held, nothing is swallowed.
  - The markup sits inside the reasoning's open code fence (the quote branch).
  - Our strict rule plays no part.
- **So:**
  - no call was lost; the right class is NO CALL (the model ended in its thinking);
  - the client's LOST? (no content + call markup in the reasoning's tail) is a false positive here;
  - the same prompt and seed drew OK on the daily, on v0.2.16 run 2, and in the 4 + 4 separate repeat starts.
- **The model's habit:** rep 1 of the same prompt shows it on both arms and builds (BAD ARGS: the written file cut where the model ended its turn inside quoted markup).

## The spurious calls: the same two prompts on both builds
- **Which prompts:** j-explain-unfenced and o-test-unfenced. Both ask the model to quote markup without a fence, and both builds sometimes turn that into a call.
- **Pooled over v0.2.16 run 2 and this run:** the daily 7 of 108, the port 5 of 108.

## Reading
- The FAIL is the strict count rule (port <= daily on counts of a few in 54 sampled replies) meeting chance.
- Under the rule as written it stands; changing the rule is Karl's call.

**Proposals (Karl decides):**
1. Confirm each LOST? by replaying its reasoning through the arm's own parser, as the undeclared probe does. A reply in which the parser never holds a call counts as NO CALL; TRB / TRP stay as the INFO cross-check.
2. Judge spurious / lost by a one-sided test, or pooled over repeated runs, instead of a raw count against one daily run of 54.
3. Or keep the rule and re-run 2C-serve's tool-call part until a run passes; this costs gaps and proves little.

Measured and drafted with Claude Code.

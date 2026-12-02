# Seeded runs that don't repeat: the plan (desk first, 11-11)

**Karl 11-10:** "Reproducibility: yes, investigate. This is about my 'outputs repeat run to run' rule for the daily build, not just test method. Desk first (tomorrow): the decode-timing switch first, then timing-dependent expert placement. Then plan one short gap (don't queue it until I OK it): the same seeds 3x on the daily with the timing switch off. If that repeats, it was the test setup. If not, also try ADAPT_FETCH=0 and the old P028x engine to find what breaks it."

## What was seen (11-10)

- **The confirmation gap** (`confirm/decision.txt`, 21:42-22:09): on the daily (B = the gate's B.json, `engine-r23afetch` 153ce47d3ef0, `STRATA_ADAPT_FETCH=2`, U), the same seeded requests did not repeat across fresh starts.
  - **Short anchors:** think-s1 B1 vs B4 differ from token 163 (1,536 tokens each); code-s1 from token 49 (512 each).
  - **Long requests:** R1-s1 differs from token 18; R4-s1 from token 4; R4-s2 from token 2.
  - **The fetch-off fallback** (X28U = x28h + U on `engine-r22p028x`, fetch off): it did not repeat either (R1-s1 from token 1,122; R4 from token 4 and 2).
  - **The stored C2 runs:** the anchors also differ from the switch gap's C2.
- **The switch gap's C2 the same morning** (`switch-gap/decision.txt` C2, 10:48-11:47): B1, B2 and P gave identical ids on all 8 seeded requests (think, code, conv and prose, 2 seeds each). It used the same B recipe, but without `STRATA_DECODE_TIMING`.
- **Differences between the two runs:**
  - Every confirmation arm carried `STRATA_DECODE_TIMING=1`.
  - The confirmation's client is new (`work/r23/confirm-0213/confirm_client.py`, whose bodies come from abrun with nonce off, seed via `extra`). C2 used `c2_client.py`'s own bodies.
  - The confirmation sent six requests per start in a fixed order. C2's order and request set differed.
  - **Note:** the anchors also differ from C2's stored ids, so either the bodies differ (seed, prompt bytes or parameters), or the output really isn't repeatable. Settle the body question first.

## Desk steps (no GPU)

1. **Same bodies?** Compare the confirmation's think-s1 / code-s1 request bodies (rebuilt from `confirm/plan.json`'s sha256 by the client's code) byte for byte with C2's (`c2_client.py`): prompt, seed, sampling fields, max tokens, thinking flags, chat-cache use. A different body explains "differs from C2" but not "B1 differs from B4".
2. **`STRATA_DECODE_TIMING`:** read every place each engine reads it, at the build commits in the engines' SOURCE files. Look for:
   - device syncs or events it adds, which would change when async work lands;
   - any effect on the adapt / PCIe-share threads or on window scheduling.

   The confirmation's author found it only prints after decode. Recheck that claim against the async paths specifically.
3. **Timing-dependent expert placement:** which choices depend on wall-clock timing rather than only on the token stream?
   - adapt swaps (async, `--adapt-swaps`);
   - the PCIe share's live fraction (it "settles" per start: 0.40 in every gate start);
   - `STRATA_ADAPT_FETCH=2` admission;
   - the CPU pool's split per window;
   - the MTP draft's async pieces.

   For each, ask whether the GPU and CPU expert paths round differently. If they do, placement moves the logits, and sampling then picks a different token. exact7 pins this (`--adapt-swaps 0`, a fixed slot count), which is why the CLI path repeats.
4. **Stored evidence:** search the stored seeded runs (C2, the D1/D2 gaps, the sampled-test arms) for any case where the same build and seed repeated or failed to repeat, and list the configs of each.

## The short gap (design only: not queued until Karl's OK)

| Step | Arms (fresh server each) | Requests | Reads |
|---|---|---|---|
| 1 | The daily's served form, `STRATA_DECODE_TIMING` unset, 3 starts | The same seeded bodies, 3x each: think-s1, code-s1, R1-s1, R4-s1 | Do the ids repeat across the 3 starts? |
| 2 (only if 1 does not repeat) | The daily with `STRATA_ADAPT_FETCH=0`, 3 starts | The same | Does fetch admission break repeatability? |
| 3 (only if 2 does not repeat) | The old P028x engine `engine-r22p028x` (f4c4f654fb24) in the served form, 3 starts | The same | Did the fetch build, or something older, break it? |

- **Readings:** if step 1 repeats, the cause was the test setup (timing switch or client), and the daily's rule holds. Otherwise, steps 2 and 3 locate the break.
- **Time with 8080 down:** about 8 min for step 1, about 16 with step 2, about 24 with step 3.
- **Driver:** reuse the confirmation's machinery (`work/r23/confirm-0213/`), with its own folder, a fresh review and a `.ready` file. Run it only after Karl's OK.

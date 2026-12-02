# The strict undeclared-call rule on v0.2.16 (port of bdf2795c9)

2026-11-19. Branch r25-port0216 (worktree strata-r25p0216), on top of 004f98aaf. Commit: 981f2ab47 (one commit, code and tests).
Server side only: terminal/serve/frontend.py, terminal/serve/server.py, terminal/serve/test_undeclared_calls.py (new).
No engine, no GPU, no server started; only Python unit tests (the serve suite binds its own mock servers to
ephemeral loopback ports, as in stage 1).

## The rule (unchanged)

The config "undeclared_tool_calls": "call" (Karl 11-14, the strict form): a `<tool_call>` in the answer, in exactly the
template's form, for a tool the request did not declare, goes out as a tool call with its name as written. It is sent
only on a turn that ends on a stop. It is off with stop strings, a forced tool_choice, the MCP loop (and web search,
which runs through it) and any parser but the template's own. A cut, cancelled or failed turn gives exactly the
text and counts the parser without the switch gives. The counter is `strata:tool_calls_undeclared_total`.

## What changed against bdf2795c9, and why

1. **The key is upstream's now (#4622, 75acfca32).** v0.2.16 has its own `undeclared_tool_calls_setting`
   (server_parts/http_api.py): it returns "text" or "call" and also reads STRATA_UNDECLARED_TOOL_CALLS. Ours (a bool
   setting in server.py) is not re-added, so upstream's import is not shadowed.
   - Upstream's "call" set the parser's `deferred` (#4622: an undeclared name read as a deferred tool's, in every form
     the loose parser reads). The port removes that at both places upstream does it: the request's parser and the
     v0.2.16 tool-markup retry's parser. In the port, "call" switches on our strict rule only.
   - Small side effects of upstream's setting: `{"undeclared_tool_calls": null}` now means "not named" (the default)
     and no longer stops the start. `STRATA_UNDECLARED_TOOL_CALLS=call` in the environment also switches our rule on.
2. **The walk reads a value the way v0.2.16 reads it.** v0.2.16's `param_end` changed:
   - #4078's "the same name again is part of the value" now needs `allow_reopen`. parse_tool_call passes it for string
     parameters, so the walk does too.
   - #4701 looks past a closing sequence: while the text is still streaming, a `</parameter></function></tool_call>`
     is held. So the walk takes `final`, and finish() walks with final=True. Without this, every call with a parameter
     at the end of the output would have been text.
   - #4701's verdict can also change later: "continue" turns into "end" when a `<tool_call>` comes after it, and the
     end after 1500 characters turns into "continue" when a closing tag comes. So a decision that rests on such a
     sequence waits until a `<tool_call>` follows it or the output ends (`_close_unsettled`). Upstream's own declared
     path also decides those at finish with the whole text.
   - A parameter name that v0.2.16's `param_name` would drop or cut (null, none, function, think, parameter) is not
     the template's form here. Such a block stays text as before, instead of going out with a value silently dropped.
3. **v0.2.16's feed() runs `_prefixed` first** (#5276 misspelt openers, #5409 `<function=tools NAME>` and bare
   prefixes; it can hold a tail in `self._held`).
   - It looks back 256 characters. Inside a held block that window covers text the parser without the switch had
     already sent. Re-reading the buffer (bdf2795c9's ucuts pieces) therefore gave different text on cut turns; the
     port's fuzz found it, with 8 cut differences on 1,500 texts.
   - Now the held block's buffer is feed()'s text, exactly as a declared call's body is.
   - A block that is not a call is read again from what came: its text as it stood when it was held (`uentry`), the
     tail `_prefixed` held then (`uheld0`), and every delta since, raw (`uraw`), through feed()'s own steps (`_take`).
     That is exactly what the parser without the switch read.
   - The replay of a cut turn continues the snapshot with `_feed()` plus the text it still had to read again.
     bdf2795c9 used `feed("")`, which in v0.2.16 would put the held tail through `_prefixed` again.
   - finish() decides a held block before `_finish` appends the held tail. It walks over buffer + tail, which is what
     #4701's final read sees; that tail can contain the `<tool_call>` that settles a sequence. Then it reads the text
     of a non-call again, and decides once more after `_finish`'s #4701 final read.
4. **With recover on, `tools`, `functions` and `default_api` are not undeclared names.** #5409 reads
   `<function=tools>` as "the one declared tool that takes these parameters", and `_prefixed` can hold such a block
   back again while it is held. The daily's P028x runs with recover off, and there these are names like any other.
5. **The walk waits for a `<` or a `>`.** bdf2795c9 waited for `>` only. v0.2.16's `</<` follower (#6032 R1) ends a
   value with no `>`.
6. **abort() does nothing after finish().** v0.2.16's retry finishes a parser early, inside the loop. Without this
   guard, an error after that point would replay text that was already sent. It cannot happen with the retry off.
7. **The server hunks are bdf2795c9's own**: the `undeclared_ok` argument (after upstream's new `deferred`), the
   switch set after `stops` and before the forced opening is read, abort() in the two except blocks, the log line and
   total, the metrics row, run_with_mcp, and the start line.

## Where the rule hooks into v0.2.16's parser

- **The decision point is unchanged**: `OutputParser._feed`, content state, the `if self.schemas or
  self.declared_only` branch, where a complete `<function=NAME>` is `not self._callable(name)` (frontend.py ~2839).
  - Checked: v0.2.16's new paths before it only claim declared names. These are the invoke dialect (#5969), the R6
    `<function=NAME` + line break (#6032), the loose openers (#3441) and the bare opener. So an undeclared name in the
    template's form still reaches this point.
  - `_callable` now also returns True for a request that defers tools (#4663, Anthropic tool search), and then the
    rule never fires: upstream's deferred reading applies there, as before.
- **The new state "ucall"** sits after "content" (~2865); it walks with `strict_walk` (~1317).
- **feed()**: a two-line dispatch at the top of upstream's feed(). With the switch on it goes to `_ufeed` / `_take`
  (~2131 / ~2100), which repeat upstream's four steps. With the switch off, upstream's code runs unchanged.
- **finish()**: `finish` / `abort` wrap upstream's body, now `_finish` (~2967 / ~2989 / ~2997), with `_ucall_end` before
  it and after its #4701 final feed (~3020).

## Each hunk against upstream's current code

| Hunk | v0.2.16's code there | Result |
|---|---|---|
| `import copy` | - | added |
| the walk helpers (after function_end) | param_end has allow_reopen, final, the #4701 verdict, FOLLOWERS; param_name (R1) | **the merge's clean hunk was wrong**: it called `param_end(text, name=pname)` (no allow_reopen, never final). Rewritten: settled resume, param_name check, `_BARE_PREFIXES` |
| OutputParser fields | new `_held`, `_final`, `_scan_parts`, `deferred` | ours added beside them; bufend / mpos / upieces / ucuts replaced by uwork / uentry / uheld0 / uraw; usnap_at is now a delta count |
| `clean` | `not buf and not _held and not _scan_parts` | **merge conflict; the old line would have dropped `_held` and `_scan_parts`**. Upstream's kept, `and self.uq is None` added |
| `_ucall_take` / `_copy` / `_replay` / `_settle_undeclared` | - | re-placed after `_release`; `_replay` without feed(""); the non-call path re-reads raw deltas |
| `feed()` | `_held` + buf + `_prefixed` + `_feed()` (no delta argument) | **merge conflict; bdf2795c9's `_feed(delta)` / `_feed1(delta)` would have bypassed `_prefixed` / `_held`**. A dispatch at the top instead |
| the content hook | the same branch; invoke / R6 / loose before it; `_callable` with `deferred` | the same place; the bare-prefix exclusion added |
| the "ucall" state | the new "invoke" state beside it | after "content"; wakes on `<` or `>` |
| `finish` / `abort` / `_finish` | `_restore_scan_body`, the `_held` append, #4701's `_final` feed, the invoke text case | **merge conflict; bdf2795c9's loop after the fhold block with `feed("")` does not fit**. `_ucall_end` before `_finish` and after the `_final` feed, before the second `_restore_scan_body` |
| Service init | upstream already has `undeclared_tool_calls = "text"` (#4622, a string) | **ours (`= False`) not re-added**; a comment only |
| metrics row | - | `== "call"` (a string) |
| `run` / `_run` signature | upstream added `deferred` | `undeclared_ok` after it (keeps positional callers) |
| the request's parser | `deferred=deferred or ... == "call"` (#4622) | `deferred=deferred` (the saved resolution did the same) |
| `parser.undeclared_calls = ...` | `declared`, `ToolMarkupHold`, `cut` / `_cut`, `forced_text`, then the forced opening read | after `stops`, before all of them (`not force` is read before force is consumed) |
| the retry's parser (e05e6e0cc) | `deferred=deferred or ... == "call"` | **not in the saved resolution (made against v0.2.15)**: `deferred=deferred`, switch not set (see below) |
| abort() in `except QueueWaitExpired` / `except Exception` | the same blocks as v0.2.8 | as bdf2795c9 |
| log + total | after the new #5904 closest_declared block | as bdf2795c9 |
| run_with_mcp | web search goes through it too | `undeclared_ok=False` |
| `_main` | upstream's setting call + the new tool_markup_retry block | the start line only; **our bool setting function not re-added** |

The split server_parts/: the code touched lives only in server.py (`_run`, the metrics, run_with_mcp, `_main`) and in
frontend.py. grep finds no moved copy of any of it in server_parts/; http_api.py keeps upstream's setting, unchanged.

The saved resolution (work/day-1118/port/undecl-server-resolution.diff) matches the port's five server hunks it had.
It has no retry site and no parser part.

## Test results

All runs were Python only, under nice 19, with TMPDIR and the working folder in work/day-1119/undecl/.

- **terminal/serve/test_undeclared_calls.py: 47 tests, OK.**
  - 38 are bdf2795c9's, adapted: the setting returns strings and reads the environment; the Routes tests pin the
    retry off; the #5904 marker; #4701's hold in test_strict_call_end; the let-go cases.
  - 9 are new: values as v0.2.16 reads them (the same name again, a quoted closing sequence, a value over 4 KB),
    a long declared call after a held one, the declared reading first (#5409), the fuzz-found shapes, and "not #4622's
    deferred reading" over the server.
- **The same file with upstream's test_tool_markup_retry.py: 62 tests, OK.**
- **The full serve suite** (as the stage-1 gate runs it: `unittest discover -s terminal/serve -t terminal`, node first on
  PATH, through work/r23/nogap-run.sh; 12:07-12:21, no gap opened): **Ran 1,997 tests, OK (skipped=26), 0 failed**. Stage 1: 1,950 tests, 0 failed (skipped=26); the difference
  is the 47 new tests.
- **The switch off equals HEAD's parser** (the same OutputParser from git HEAD against the edited one, events compared
  exactly): 9,000 runs (3,000 fuzz texts x stop / length / cancel), 0 differences.
- **Fuzz, switch on against off** (scratch, work/day-1119/undecl/fuzz_undecl.py; 16,500 texts over seeds 1-9; random
  splits; recover on and off; thinking sometimes). The texts are built from v0.2.16 pieces: misspelt openers,
  `<function=tools X>`, bare prefixes, invoke, R6, `</<`, quoted closing sequences, values up to 5,000 characters,
  fences, `</think>`.

  | | cut / cancel | abort | stop with no call taken | stop, streamed ≠ whole |
  |---|---|---|---|---|
  | the port | 0 | 0 | 0 | 3 |
  | the daily's v0.2.8 parser (bdf2795c9), the same texts | 0 | 0 | 0 | 6 |
  | the port before the raw re-read (seed 1, 1,500 texts) | 8 | 4 | 7 | 13 |

  The remaining "streamed ≠ whole" cases are all upstream's own whitespace rule: the parser without the switch, after a
  declared call, shows the same thing. A space after a call and before the next tag is dropped only when it comes in
  the same delta as the tag.

## The tool-markup retry ON together with the rule (report only; nothing designed or added for it)

Observed over the mock engine (scratch, work/day-1119/undecl/retry_on_observe.py, chat completions, `exec` undeclared,
`pwsh` / `read` declared):

| Case | retry off | retry on |
|---|---|---|
| a strict undeclared call | the call `exec`, 1 pass | the same: the call comes out, so the retry does not fire (`hold.calls`) |
| the same, streamed | the call | the same |
| `</function>` left out (not the form) | text + `strata_rejected_tool_calls` | retried once: the second reply's `pwsh` call; the markup is held back and replaced |
| that, and the retry writes a strict call of another undeclared tool | text + marker | **text + marker**: the retry's own reply is read without our rule (the port's retry parser does not set it), and the retry fires only once |
| a strict call, then prose | the call | the same |
| a cut (max_tokens) inside the block | text (the replay) | the same: the retry needs a stop |
| an engine error after a held call (streamed) | the text the rule-off server sends | the same: the prose after the block releases upstream's hold |

So with both on: our rule takes the strict-form undeclared calls; the retry takes the cut and unreadable markup and
the non-strict undeclared names. Three points the owner would decide:

- **The retry's reply never gets our rule.** A strict undeclared call written in the retry goes out as text.
- **On an engine error, text can be lost.** If the error comes while upstream's hold still holds markup (no text
  after it yet), that text never reaches the client. The replayed text from `abort()` goes into the hold first. This
  is the same without our rule: the hold is upstream's.
- **Counts after a retry.** After a retry the server logs the second parser's counts; the first parser's unread count
  is added by the retry block itself.

## Open risks

- **Values pass through v0.2.16's `_prefixed`.** A held call's values are feed()'s text, as a declared call's are: a
  `<function=tools search>` inside a value reads `<function=search>`. v0.2.8 had no `_prefixed`, so there the values
  were byte for byte. If the owner wants raw values, the entry delta would need its raw text kept (not done).
- **Streaming waits longer in some #4701 cases.** A non-call block with a closing sequence followed by prose (for
  example the `</function>` left out, then text) now waits until a `<tool_call>` or the end of the output before its
  text goes out. The parser without the switch would stream it. The final text is the same. For a strict call
  nothing more would have streamed anyway.
- **The upstream whitespace rule after a call** carries over to undeclared calls, as for declared ones (the 3 fuzz
  cases).
- **Walk cost.** A held value is walked again at every new `<` or `>`. A long HTML-like value costs O(n x tags),
  as with bdf2795c9's `>`.
- **Memory.** A held block keeps its deltas (uraw) and one deep copy of the parser (usnap) per first block, as
  bdf2795c9 did.
- **Not done here:**
  - no corpus A/B (bdf2795c9's 37,776 corpus runs were not repeated);
  - no live model and no gate;
  - DETAILS.md's row for `undeclared_tool_calls` still describes #4622's "call".

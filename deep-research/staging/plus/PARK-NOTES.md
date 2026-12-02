# Deep research+ build: parked 2026-11-11 12:42

Staging only. Nothing is installed, no service was started, stopped or restarted, no network call was made except
`pip download/install anthropic` into the staging venv, and the real key file was never opened.

## What is built (sha256, first 12)

| file | sha256 | state |
|---|---|---|
| tools/plus_budget.py | e12c11dab348 | done, unit-tested. Stdlib only: settings loader and validation, prices, the ledger (file lock, reservations, month totals), key-file check by stat() only, run-state file, "parts" label, cost line |
| tools/plus_route.py | 665139f3dcac | done, tested against the mock. Claude route: site classification, OpenAI to Anthropic translation and back, thinking-block store and replay, cache placement, effort and max_tokens, reservation and lowering, SDK call (always streamed, answer buffered), sticky fallbacks |
| tools/strata-proxy.py | 6e6fd09a4628 | edited copy of tools/strata-proxy.py (c63d81d9cfff). Adds the plus hooks; the local path is unchanged. Syntax checked only, **no e2e test yet** |
| tools/research-runner.py | 63487f834d06 | edited copy (orig f7718669c6ed). Adds the plus run-state file, the start checks, the cost line in every report (md and html) and `cost` in job.json. Syntax checked only, **not tested yet** |
| tools/research-mcp.py | 822879187b2a | edited copy (orig ffad6ae919cb). Adds `research_plus` and its refusals; research_start keeps its behaviour. Syntax checked only, **not tested yet** |
| tools/tool_choice.py | 49edf589b5e5 | edited copy (orig 27934ec62511). One added sentence about research_plus. web-mcp.py shares this text |
| config/plus.json | 24dbf6f3793e | Karl's defaults (below) |
| config/pricing.json | 1835be8cdfff | Opus 5.5, Fable 5.2, Fable 5.1, from the bundled reference. Not re-checked against the live pricing page |
| tests/helpers.py | 304e54f5163f | synthetic LDR-shaped requests, test config, fake key (inside tests/tmp only) |
| tests/mock_anthropic.py | af1b656549eb | mock Messages API: SSE, errors, stalls, refusals, cache-usage simulation, emulation of the thinking history check (drop_block or 400) |
| tests/fake_qwen.py | d902f3b8848c | fake Strata/Qwen with /metrics. **Not used yet** (meant for the e2e test) |
| tests/test_unit.py | cce0e79c95ec | see below |
| tests/test_route_mock.py | 6adbd7f5913d | see below |
| requirements-plus.lock | 5fa8031b0d88 | pinned venv contents |
| orig/ | | the five originals copied at 12:2x, kept for diffs (strata-proxy, runner, mcp, tool_choice, run-ldr.sh d5bdcbeaf2b1) |

Scratch: tests/tmp/ (test ledgers, fake keys), logs/ (nogap-run logs), tmp/ and pip-cache/. All of it can be deleted;
I could not delete it myself (a safety check stopped the `rm`).

## Tests and their last results (all run through nogap-run.sh, offline)

- **tests/test_unit.py: 33/33 OK** (12:41). Covers:
  - classification: every site, lead vs subagent by research_subtopic, system marker or conv id, wrap-ups, lead vs sub compaction, conv_id equal to the proxy's own;
  - translation: system, tools sorted, tool_calls to tool_use, consecutive tool messages merged into one user message, sampling fields stripped, effort mapping, tool_choice mapping, max_tokens min and cap, no prefill;
  - the wrap-up gets its tools back with tool_choice none (stub tools after a restart);
  - cache placement for head+auto, 1h, one-shot and system modes, and after a compaction;
  - thinking store and replay: verbatim replay, strip after a compaction rewrite, the chain rule, text-keyed answers, strip mode, eviction;
  - SSE and JSON output shape: usage sent exactly once;
  - mapping of every error class to its fallback reason;
  - key-file stat checks, read_key, scrub, ANTHROPIC_* environment scrub;
  - budget: prices, worst case, max_tokens lowering, floor refusal, month cap binding, month boundary, research share, in-flight wait, 16-thread concurrency that never passes the cap, a stale reservation charged in full;
  - cost line variants;
  - the input estimate as an upper bound;
  - config validation.
- **tests/test_route_mock.py: 17/18** (12:40). Covers the real SDK against the mock:
  - a lead loop: replay accepted by the mock's history check, cache reads, a compaction rewrite with no drop and no 400, wrap-up with tools and tool_choice none;
  - report on Claude; checks and reading local;
  - non-streamed requests;
  - no run, a foreign job and a stale control file all mean no route;
  - refusal: sticky for the lead, one call only for the report;
  - 401, 402 and 403 keep the run local;
  - 429, 500 and 529 after retries, with retry-after capped;
  - an error event inside the stream, charged at the worst case;
  - read timeout;
  - connection refused;
  - run cap, month cap, max_tokens lowering;
  - key missing or empty, SDK too old;
  - stickiness survives a restart;
  - client gone;
  - max_tokens without an answer, and a cut text answer that comes back as finish "length";
  - concurrency under the cap;
  - environment key ignored, key never written.
  - **The one failure is real:** the `call_deadline_s` close comes from the ticker thread and does not interrupt a read that is blocked, so a stalled stream ends only at `read_timeout_s` (4.0 s seen against the 3.8 s asserted). It is the first item to fix.

## Routing table and defaults (config/plus.json, Karl 11-11: "Lead+report on Claude, $10")

| site | how it is recognised | goes to |
|---|---|---|
| lead_turn | tools include research_subtopic, or the lead's system prompt | **Claude** |
| lead_wrapup | tools=[] with a known lead conv id or the lead's system prompt; its stored tools are re-attached with tool_choice none | **Claude** |
| lead_compact | COMPACT_MARK and `<task>` equals the lead's task or the job's question | **Claude** |
| lead_synth | "Synthesize a comprehensive answer to:" or LDR's citation-pass answer | **Claude** |
| report_outline, report_section, report_opening, report_other | REPORT_MARK plus the next sentence | **Claude** |
| verify_citation | VERIFY_MARK, joint or per-source citation check | local |
| check_setup, check_critic, check_arith, check_consist, check_version, engine_dirs, check_verify2, check_notyet, verify_other | VERIFY_MARK plus the next sentence | local |
| sub_turn, sub_wrapup, sub_compact, extract, tried_list | subagent system prompt or conv id, EXTRACT_MARK, ... | local |
| agent_other, other (unknown) | anything else | local |

Every site's `to`, `effort` (null means LDR's own effort, passed through) and `cache` are config values.

Other defaults:
- run cap $10.00 and month cap $50.00, with month = calendar month in local time;
- min_start_usd $0.50, research_share 1.0 (no reserve for the report);
- cache TTL 5m, with the lead using head+auto: a breakpoint after system + tools + task, plus automatic caching;
- effort default medium, with the map minimal/none/off to low;
- max_tokens cap 64000 and floor 8000, minimum 32000 for lead turns and wrap-ups;
- retries 3, with retry-after waits capped at 20 s;
- connect timeout 20 s, read timeout 600 s, call deadline 1800 s (not enforced promptly yet), in-flight wait 600 s;
- thinking_replay store, using drop_block and the thinking-binding-controls-2026-08-01 beta.

Sticky rules:
- run cap, month cap, 401, 402, 403, 404, no key and no SDK keep the whole rest of the run local;
- any failure in lead_group (lead_turn, lead_wrapup, lead_synth) keeps the lead local;
- other failures move only that one call to local Qwen.

## SDK venv

- `staging/plus/.venv` is built from the same CPython 3.12.13 as the LDR venv (searxng/python/cpython-3.12.13).
- It holds anthropic 2.8.0, which sends API version 2026-10-21 and the key as `Authorization: Bearer`, plus httpx2 2.16.0, pydantic 2.14.3 and the rest listed in requirements-plus.lock.
- The wheels are in `staging/plus/wheels/`, so an install can rebuild the venv offline with `pip install --no-index --find-links wheels -r requirements-plus.lock`.
- Chosen wiring, not yet in run-ldr.sh: run the whole proxy under this venv's python with `-I`. The proxy itself is stdlib-only and inserts its own tools dir into the path.
  - Fallback: if the plus venv cannot import anthropic, run-ldr.sh falls back to the LDR venv's python, and the route then reports "SDK unavailable" because min_sdk is 2.8.0. That means local only, exactly as today.
  - LDR's venv (anthropic 1.9.0) is untouched.
- The SDK client is created with an explicit api_key and base_url (no environment or profile lookup), `open_telemetry=False`, `trust_env=False`, no redirects, and ANTHROPIC_* deleted from the environment.

Network: the runner unit has no IP or address-family restrictions, ufw is disabled, nftables.conf has empty accept chains (the live ruleset needs root to read), there is no proxy variable in the user or system environment, /etc/hosts does not block, and the proxy inherits the runner's environment without proxy variables. I expect api.anthropic.com to be reachable from the proxy; this has not been tested, by rule.

## Open questions

1. **The wrap-up's cache.** The bundled docs say a tool_choice change invalidates the messages cache tier, though tools + system stay cached. So the wrap-up with tool_choice none likely reads only tools + system, not the whole history the desk study assumed ($0.34-0.50 per open run).
2. **Lead compaction on Claude.** The desk study says it is cheaper not to compact the lead on Claude (1M context). That needs an LDR-side change, because compact_at is shared with the subagents on Qwen. Not done.
3. **A report reserve.** research_share 1.0 means the lead can use the whole $10 before the report. Does Karl want a share below 1.0?
4. **verify_other, check_verify2 and check_notyet** are local, by the checks rule. report_other (an unknown report prompt) is on Claude. Confirm.
5. **The input estimate** (2 ASCII chars per token, plus the replayed turns' output tokens) is conservative. Reservations are about 2x the real input. Is that acceptable?
6. **Claude-bound calls skip GPU holds** (test lock, yield, Strata down). The research clock still pauses whenever the gate is closed for Strata calls, exactly as today.

## Left to do, in order, before an install plan

1. Fix the call deadline so it ends a stalled stream at once, and get test_route_mock to 18/18. Option: a per-attempt read timeout that is no longer than the deadline left, or closing the underlying httpx response.
2. Proxy e2e test (`tests/test_e2e.py`, not written). Start fake_qwen, the mock and the staged proxy on test ports under the plus venv. Replay a lead/sub/extract/report/verify sequence and check:
   - which route each call takes;
   - the log fields;
   - a fallback from Claude to Strata with the event stream already open;
   - a pause holds Claude calls while a GPU test lock holds only Strata calls;
   - abort while held;
   - /_research/status shows "plus";
   - no key anywhere.
3. LDR-format check (`tests/ldr_parse.py`, under the LDR venv with `-I -B`, read-only): LDR's ChatOpenAI parses the same answer, through the original proxy with fake Qwen and through the staged proxy with the mock, into the same content, tool_calls, finish_reason and usage_metadata.
4. Runner tests under the LDR venv with paths patched to tmp:
   - plus_prepare: available, key empty, month cap, proxy without plus;
   - plus_state follows the job;
   - write_report puts the cost line in the md and html of quick, deep, plus and plus-unavailable jobs;
   - job.json `cost`.
5. MCP tests under `/usr/bin/python3 -I` with rc.JOBS patched:
   - research_plus refuses on a missing key, an empty key, the month cap or no config;
   - it queues mode "plus" when everything is available;
   - research_start is unchanged;
   - tools/list includes research_plus.
6. run-ldr.sh change (staged copy plus diff): proxy interpreter = the plus venv python `-I` when `import anthropic` works, else the LDR venv.
7. Diffs (`diffs/*.diff`), INSTALL-PLAN.md (files, commands, venv rebuild, `plus/` folder with ledger, rollback, after-install checks) and RUN-TESTS.txt.

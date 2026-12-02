# The switch: 8080 serves P3 since 2026-11-24 07:02 (Karl approved 11-23)

**The switch:**
- `served-p3.sh p3`, 07:01-07:02 at a quiet boundary.
- configs/P028x.json = P3 (70b7a1133538); the previous file is kept as configs/P028x.json.before-p3-1124-070155.
- 8080 runs engine-r26p0217s2 (f078f2684360); the research queue resumed.

## The post-switch check: PASS in every part
| check | result |
|---|---|
| config | configs/P028x.json = P3 (70b7a1133538) |
| health | ok, loaded, max_context 262144, images on |
| engine | engine-r26p0217s2/strata f078f2684360, comm strata-host |
| env (engine and server) | STRATA_GR_FORK=1, PREFILL_V2=1, POOL_DEP=1, ADAPT_FETCH=2, HC_UPMIX=1 |
| start lines | 5/5 wanted, none unwanted |
| model guard + a short answer | a DeepSeek-named request -> HTTP 400; a chat -> 200, "OK" |
| one picture | 2,031 prompt tokens (the own reader at 2,000), table 13/13 rows, 65/65 fields, first word 9.2 s |
| tool calls on 8080 | Jan's shape (j-calc): a calculate call; DS Harness's shape (d-ls): a bash call |
| chat-busy, the kernel check | PASS |
| the DeepSeek setup | 22 of 22 files as recorded (DS-FILES-1123.sha256): untouched |
| **OpenCode's shape through the LAN gateway (8460)** | **PASS** (Karl ran opencode-lan-check.ps1 on Windows, 11-24): HTTP 200, finish tool_calls, call `read`, arguments valid JSON with the required "path" |

## The served-settings diff, P028x -> P3 (work/r26/switch-p3/SETTINGS-DIFF.txt: 47 differences, 41 intended, 6 info, 0 unexpected)
**Equal:**
- the 256K context and the output rule;
- sampling T 1.0 / 0.95 / 20 / min-p 0.05;
- the helper's 3,300 slots and --expert-cache auto;
- ADAPT_FETCH=2, HC_UPMIX=1, the fork ON, v2;
- undeclared_tool_calls "call", tool_call_recovery off;
- the model id and guard, the fallback, devices, web search, MCP.

**Changed (intended):**
- the engine (v0.2.17 + our 39 commits) and its server tree;
- STRATA_POOL_DEP=1;
- the picture reader (the port's own, at ~2,000 tokens; mtmd at 1,000 before);
- 30 new upstream defaults pinned off;
- --short-read 64, --conversation-spill-mib 0;
- the drafting / user_args / tool_markup_retry keys;
- its own log (logs/engine-r26p0217-p3.log).

## Rollback and after
- **Rollback, one command:** `work/r26/switch-p3/served-p3.sh p028x` (configs/P028x.json.p028x-1123, 88e6f86797e2).
  - If a switch's end ever failed: `work/r22/port_gap4.sh end` first, then `--force`.
  - P028x stays on disk with this rollback until the v0.2.20 catch-up has landed (Karl).
- **The decode watch** (work/r26/decode-watch/): enabled, weekdays 17:40 for 5 working days (it stops itself).
  - It compares P3's real-session decode and acceptance with P028x's history, and alerts only if lower beyond noise.
  - Rollback stays Karl's call.

Measured and drafted with Claude Code.

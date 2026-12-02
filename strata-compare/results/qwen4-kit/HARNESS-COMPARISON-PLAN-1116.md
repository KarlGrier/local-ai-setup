# Qwen4 Flash: harness comparison (Karl 2026-11-16, record only - no work now)

**When:** after the Qwen4 Flash day-one config is settled (not before). Runs suit the night button ("Run GPU work
tonight"); they are long, unattended, one harness at a time.

**Harnesses:** DS Harness, OpenCode, Codex, Qwen Code; Claude Code optional (through the Anthropic endpoint).
Same server config and the same reasoning effort for all. **The Qwen Cloud Token Plan key is never used in these runs**
(local model only; DS Harness on its local provider, never the token-plan host).

**Objective part:** 5-6 tasks, each with an automatic pass/fail check, each run 2-3 times per harness:
1. a bug fix in an existing repo;
2. a feature add;
3. a small new project (like Karl's browser game);
4. a refactor;
5. a terminal / setup chore;
6. (optional sixth, same shape).

Record per run: pass/fail, wall time, tokens (prompt / output), tool-call slips (the server's undeclared counter
`strata:tool_calls_undeclared_total` plus rejected calls), compactions, how often Karl had to step in, the chat-cache hit
rate, decode tok/s.

**Subjective part:** Karl rates the finished products blind (harness hidden) through the To-rate workflow
(~/Desktop/To-rate/, import the ratings, then move to done/).

**Update (Karl 2026-11-17):**
- **Same tools for every harness where it supports them**, including a computer-use / screenshot MCP so the agent can
  open and inspect its own output (the game in a browser, a rendered page, a plot). A harness that can't take an MCP
  runs without it, and the table says so.
  - **One arm without visual inspection:** one harness runs the same tasks and repeats with the screenshot tool
    removed, to measure what the tool itself adds. Suggested: OpenCode on Linux, since its Windows twin runs with it.
  - On this PC the screenshot tool must see only a per-run virtual display (headless browser or a nested X server),
    never Karl's desktop. Its images stay in the private run records.
- **OpenCode on the Windows PC with its computer-use MCP** is its own arm (it did noticeably better on Karl's voxel tests
  with local Qwen3.8). It reaches the model through the LAN gateway (8460). Karl starts those runs on Windows; the task
  repos and check scripts go over as a frozen bundle, and the results come back the same way. The gateway refuses
  during GPU gaps, so no gap is scheduled while a Windows run is open.
- **Baseline: the current Qwen3.8 Flash** (the served daily's config) runs the same tasks, harness by harness, so the
  table shows what Qwen4 Flash adds per harness. Run it with the same harness versions as the Qwen4 runs, and close in
  time. It may start before Qwen4 ships, once the tasks and checks are frozen.
- **Size, to settle on the day:** about 6 harness arms plus the no-visual arm, times 5-6 tasks, times 2-3 repeats,
  times 2 models, is 140-250 runs. At 20-40 min a run that is several nights, so the likely cut is 2 repeats, with a
  third only where pass/fail differs between repeats.

**To settle on the day:** the task repos and their check scripts (frozen before the first run), the per-harness launch
lines (offline / sandbox rules as today), identical sampling (T 1.0 / 0.95 / 20 / min-p 0.05 from the server), a run
order that interleaves harnesses, and where the private run records live (like B1: raw records private, aggregates in
results/).

# The P3 soak: SOAK PASS (2026-11-23/24 night)

**The gate:** work/r26/gate-p3soak/ (review NOT CLEAN, 1 MUST on privacy → fixed → re-review CLEAN WITH ONE LOW; rules frozen
20127895498f).
- It ran 20:41-01:12. 8080 was down 271 min; the kernel check after is ok, and the daily is back on 8080. Nothing switched.
- **The arm:** P3's served file (configs/P028x.json.p3-1123) + its own private engine log, with ONE deviation from the served file.
- **The one deviation, the server-only debug flag: `STRATA_DEBUG=1`.**
  - It is read by the server only (terminal/serve/server.py), never by the engine, so the engine's arithmetic, kernels and speed are
    the served P3's.
  - It makes the server log the raw reply ids the corpus replayer needs to check each request.
  - Those logs stayed in the private folder; the failure scan matched only the engine's and server's own status lines.
- **The length:** 270 min of traffic (~4.7 h), shortened to fit the night (Karl asked ~5-6 h).
- **The traffic:** 6 cycles, 21 steps:
  - the B1 real-session corpus replayed 6 times (265 requests each, the agent / DS Harness and Jan sessions, + the seeded six and the
    long-research request; PRIVATE per Karl 11-13: replayed, never read; raw outputs under tmp/r24-b1-private/soak-1123/);
  - 5 picture steps;
  - 5 cold-prompt steps (200K / 128K / 16K) with warm follow-ups;
  - 5 tool-call steps (the Jan, OpenCode and DS Harness shapes).

| watched | result |
|---|---|
| errors, crashes, #879 / non-finite, fatal GPU, stalls, engine restarts | none (anchored status-line scan; content lines never matched) |
| swap | engine VmSwap max 0 kB |
| memory | MemAvailable min 21.1 GB (floor 12) |
| engine RSS | 51.7-64.8 GiB: the chat cache filling; the growth rule (4 rising 30-min maxima after the first 200K park) not tripped |
| VRAM | gpu0 15,413-15,471 MiB, gpu1 6,605-6,607 MiB: flat |
| **cache aging** | the last cycle v the first, 262 paired corpus requests (same body, same seed): **median decode ratio 1.002, median acceptance ratio 1.002** (fail under 0.92 / 0.95) |
| first hour v last hour (INFO) | 373 requests in 32 cells: decode +0.9 %, acceptance 0.697 -> 0.700 |
| kernel | kwatch quiet; the kernel check after ok |

**Verdict:** SOAK PASS. P3 ran ~4.5 h of mixed real traffic with no error, no leak and no slowdown. Nothing holds the switch.

**One gate bug (not the soak's), found and fixed 11-24:**
- **What happened:** the driver wrote its result ("DONE ... SOAK PASS"), then died inside `finish` with exit 1, which sent a
  false "not run" critical alert.
- **The cause:** its NOTES.md line (copied from the speed gate) used `$SUF`, the speed gate's part suffix. The soak never sets it, and
  under `set -u` that kills the script (the starter log: "line 137: SUF: unbound variable").
- **The fix:** one counted edit in the generator, the soak's own NOTES line (gap-soak.sh c54d1603a36a), plus an assert that the
  driver never references SUF.
- **The result is unaffected:** every gate line, the decision and the result were already written from the measurements.

Measured and drafted with Claude Code.

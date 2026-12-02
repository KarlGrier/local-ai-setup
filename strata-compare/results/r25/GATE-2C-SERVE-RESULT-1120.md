# Gate 2C-serve: PASS in every part (2026-11-20, run 2)

**The gate:** work/r25/gate-0216s2c/ (rules frozen b55216f4f4f1).
- It ran 07:05-07:36. 8080 was down 15 min; the kernel check after is ok, and the daily is back. Nothing switched.
- **The arms:** P2 (r25-port0216-s2.json on engine-r25p0216s2) beside the daily (P028x).
- **Run 1** (03:58-04:28) was FAIL (tool calls), with three parts NOT DECIDED:
  - two causes were gate bugs, both fixed and reviewed: confirm_client's rc on records without ids, and the probe reading
    /metrics instead of /metrics/prometheus;
  - the third was one "LOST?" of 54 on the port, which did not recur.
- **Run 2's first start** (07:02) refused hard because the selftest read run 1's moved folder (a critical alert was sent).
  Run 1's records were frozen as a fixture and reviewed CLEAN.

| part | result |
|---|---|
| the serve suite + fence4 | PASS: 1,997 tests, 0 failed (26 skipped); keep_live 6, thinking_hold 18, undeclared 47; fence4 at widths 1 / 2 / 7 / all |
| tool calls | PASS: the daily 54 responses, 5 spurious, 0 lost; the port 54, 2 spurious, 0 lost (rule: the port's spurious and lost <= the daily's). No LOST case, so the INFO repeat starts were skipped |
| the strict undeclared rule, live | PASS on both arms: 6 of 6 undeclared out as calls (name as written, the argument right); strata:tool_calls_undeclared_total +6; the server log agrees |
| the mismatch guard | PASS (TP and SP): a request naming deepseek-v4.1-flash -> HTTP 400 with the guard text; a normal chat answers |
| the server-process pins | PASS (TP and SP): STRATA_STREAM_WRITE_TIMEOUT_S=0, STRATA_BLOCKING_CONSOLE=1 in /proc; the launcher path carries them (a desk check) |
| keep=1's engine half | PASS: K1 continued (146 reused + 19 read); K2 not continued; K3: the engine dropped the kept session once; continuations 4 hits, 0 misses |
| the main set | PASS: 6 of 6 answered; no ids (P2 runs without STRATA_DEBUG, not needed) |
| pictures | PASS: both readers exact on the table (13/13 rows, 65/65 fields). The CPU readers alone: v0.2.16's own reader 1.82 s v mtmd 6.25 s per picture, cosine 0.9997 |
| build / config / start checks | PASS: 27 pins + 4 keys; the fork off and v2 on in every P2 start; lossless; no lost-answer line |

**What it shows:**
- The port's serve side holds on v0.2.16: the strict undeclared rule works live and keep=1 behaves.
- Switching would remove the mtmd option for good. v0.2.16's own picture reader is exact on our test and about 3.4x
  faster; the daily's exe stays as the rollback.

Measured and drafted with Claude Code.

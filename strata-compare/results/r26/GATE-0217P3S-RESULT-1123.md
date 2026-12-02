# The sampled-distribution test on P3: PASS (2026-11-23)

**The gate:** work/r26/gate-0217p3s/ (2A's sampled part retargeted to P3; review CLEAN; rules frozen f9520e5fd0b7).
- It ran 10:08-10:30. The gap's steps ended 17 min after the open; the kernel check after is ok. Nothing switched.
- **X:** P3 (r26-port0217-p3.json on engine-r26p0217s2 f078f2684360: the fork ON, POOL_DEP=1, v2 on).
- **R1 / R2:** the daily as served (P028x on engine-r23afetch), run live in the same gap, one scorer over every arm (2A's form).

| check | result |
|---|---|
| sampled distribution | **PASS:** D2(X, R1) 10.142 <= the noise bound 11.345 (the daily against its own twin R2); 80 of 80 samples scored (46,260 positions) |
| start lines (P3 served) | PASS: 5/5 wanted lines, the fork ON and v2 on in the engine and the server |
| lossless, lost answers | PASS |

P3's sampled outputs are distributed like the daily's, within the daily's own run-to-run spread.

Measured and drafted with Claude Code.

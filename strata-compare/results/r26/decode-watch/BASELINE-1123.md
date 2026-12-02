# Decode watch: P028x's history (engine-r23afetch 153ce47d3ef0, 8080's own starts, >= 64 generated)

6085 counted requests on 8 days (6 with >= 30); 500 request lines of starts with no 8080 server around them left out (tests); the pre-11-09 engine-r22p028x is not in it. Requests are dated by their engine start (a start running past midnight puts the next day's requests on the start's day).

| day | weekday | counted | decode tok/s median | acceptance median | decode in cells (v the rest) | decode overall | acceptance |
|---|---|---|---|---|---|---|---|
| 2026-11-09 | Mon | 10 | 138.9 | 0.624 | -3.4 % (n 8) | -5.3 % | -9.8 % |
| 2026-11-10 | Tue | 13 | 147.0 | 0.698 | +5.4 % (n 8) | +7.0 % | +20.3 % |
| 2026-11-11 | Wed | 475 | 166.7 | 0.745 | +6.7 % (n 379) | +5.0 % | +0.1 % |
| 2026-11-13 | Fri | 555 | 131.9 | 0.684 | -8.3 % (n 549) | -11.1 % | -5.6 % |
| 2026-11-14 | Sat | 3391 | 146.6 | 0.738 | +1.2 % (n 3384) | +4.6 % | +4.8 % |
| 2026-11-17 | Tue | 780 | 139.9 | 0.699 | -1.5 % (n 774) | -1.9 % | -0.7 % |
| 2026-11-18 | Wed | 232 | 145.6 | 0.710 | +3.9 % (n 230) | +3.8 % | +0.6 % |
| 2026-11-19 | Thu | 629 | 144.1 | 0.701 | +3.6 % (n 626) | +3.2 % | -2.2 % |

By generated length (all history days):

| generated | n | decode tok/s (median) | history | acceptance | history |
|---|---|---|---|---|---|
| 64-256 | 2081 | 145 | 145 | 0.761 | 0.761 |
| 256-1024 | 2516 | 142 | 142 | 0.694 | 0.694 |
| 1024-4096 | 852 | 146 | 146 | 0.668 | 0.668 |
| 4096+ | 636 | 168 | 168 | 0.771 | 0.771 |

By prompt size x generated length (history median decode tok/s, n):

| prompt \ generated | 64-256 | 256-1024 | 1024-4096 | 4096+ |
|---|---|---|---|---|
| 0-4K | 148.9 (12) | 179.4 (57) | 191.2 (17) | 147.2 (7) |
| 4K-16K | 157.4 (38) | 154.0 (40) | 187.5 (61) | 142.9 (26) |
| 16K-64K | 145.4 (1578) | 142.4 (1708) | 146.2 (574) | 173.9 (530) |
| 64K+ | 139.8 (453) | 139.7 (711) | 139.0 (200) | 149.5 (73) |

THE NOISE FLOORS (the history's own spread, each k-day window against the rest; the verdicts' bounds):

- 1 day(s): decode-in-cells +/- 8.3 % (windows: +6.7 %, -8.3 %, +1.2 %, -1.5 %, +3.9 %, +3.6 %); decode-overall +/- 11.1 % (windows: +5.0 %, -11.1 %, +4.6 %, -1.9 %, +3.8 %, +3.2 %); acceptance +/- 5.6 % (windows: +0.1 %, -5.6 %, +4.8 %, -0.7 %, +0.6 %, -2.2 %)
- 2 day(s): decode-in-cells +/- 4.3 % (windows: -4.1 %, -3.9 %, +1.2 %, -0.3 %, +4.3 %); decode-overall +/- 5.3 % (windows: -5.3 %, -2.2 %, +3.9 %, -0.4 %, +4.1 %); acceptance +/- 3.9 % (windows: -2.9 %, +3.4 %, +3.9 %, +0.1 %, -1.5 %)
- 3 day(s): decode-in-cells +/- 4.7 % (windows: -3.4 %, -4.7 %, +2.1 %, +4.0 %); decode-overall +/- 4.6 % (windows: +1.0 %, -3.3 %, +4.6 %, +4.0 %); acceptance +/- 6.5 % (windows: +6.5 %, +3.1 %, +3.7 %, -0.8 %)
- 4 day(s): decode-in-cells +/- 5.9 % (windows: -4.6 %, -4.4 %, +5.9 %); decode-overall +/- 8.8 % (windows: -0.7 %, -2.8 %, +8.8 %); acceptance +/- 6.8 % (windows: +6.8 %, +2.4 %, +3.8 %)
- 5 day(s): decode-in-cells +/- 5.7 % (windows: -3.9 %, -5.7 %); decode-overall +/- 5.1 % (windows: -0.7 %, -5.1 %); acceptance +/- 6.8 % (windows: +6.8 %, -0.1 %)

| stratum (sample of pool) | B usable % | H usable % | RAT usable % | ALL usable % | B2 usable % |
|---|---|---|---|---|---|
| f403 (250 of 1675) |   5.6 |   4.0 |  33.6 |  32.4 |   3.6 |
| f404 (150 of 735) |   0.7 |   0.7 |   4.0 |   4.7 |   0.7 |
| f429 (150 of 248) |  30.0 |  45.3 |  42.7 |  47.3 |  38.0 |
| f202 (80 of 122) |   0.0 |   0.0 |   0.0 |   0.0 |   0.0 |
| fnone (300 of 2541) |   6.7 |   8.7 |  34.3 |  35.7 |   6.3 |
| fother (60 of 137) |   6.7 |   5.0 |  10.0 |   6.7 |   8.3 |
| fpdf (80 of 200) |   2.5 |  13.8 |  22.5 |  20.0 |   2.5 |
| empty (40 of 488) |   5.0 |   7.5 |   5.0 |   7.5 |   5.0 |
| ok_web (170 of 14357) |  80.6 |  83.5 |  91.2 |  90.6 |  88.2 |
| ok_pdf (30 of 389) |  93.3 |  86.7 |  93.3 |  86.7 |  93.3 |

**Population estimate, all non-arXiv URLs** (each stratum's rate x its pool):
- B: usable 58.9 %
- H: usable 61.3 %
- RAT: usable 72.3 %
- ALL: usable 71.9 %
- B2: usable 64.1 %

**Population estimate, product questions (shop-7e)** (each stratum's rate x its pool):
- B: usable 50.0 %
- H: usable 49.9 %
- RAT: usable 61.0 %
- ALL: usable 60.4 %
- B2: usable 51.2 %

**Rescues on the failure list by mechanism (RAT, ALL):**
- RAT: archive 158, - 87, text 28, retry 10
- ALL: archive 144, - 109, text 27, retry 9

**Regressions (pages that worked in the test runs, usable in B, not usable in the arm):**
- H: 2 of 165
- RAT: 0 of 165
- ALL: 2 of 165
- B2: 1 of 165

**Status of the failures now (B), first status of the chain:**
- 403 430, 404 194, 200 97, 202 96, 429 67, 503 25, ReadTimeout 16, 400 12, 401 12, ConnectionError 10

**By LDR's URL type (API-type URLs go to LDR's API downloaders first in real runs; here all through HTML / PDF):**
- doi (failure list): B 0.0 % of 1, ALL 0.0 % of 1, B2 0.0 % of 1
- html (failure list): B 8.6 % of 1014, ALL 26.8 % of 1014, B2 9.3 % of 1014
- pdf (failure list): B 1.3 % of 79, ALL 19.0 % of 79, B2 1.3 % of 79
- semantic_scholar (failure list): B 0.0 % of 16, ALL 12.5 % of 16, B2 0.0 % of 16

**Seconds per URL (mean):** B 2.28, H 2.31, RAT 10.73, ALL 6.13, B2 2.30

**Failure list only, population estimate** (the 8 failure strata, pool 6,146 URLs):
- all: B 6.2 %, H 7.7 %, RAT 26.9 %, ALL 27.4 %, B2 5.9 %
- product questions (shop-7e): B 5.9 %, H 6.2 %, RAT 25.2 %, ALL 24.3 %, B2 5.4 %

**Worked pages (ok_web + ok_pdf, 200 in the sample): usable by mechanism**
- B: usable 165 of 200: - 165
- H: usable 168 of 200: - 168
- RAT: usable 183 of 200: - 178, archive 3, retry 2
- ALL: usable 180 of 200: - 173, retry 4, archive 3
- B2: usable 178 of 200: - 178

**Archive rescues: the snapshot's age at the run date** (archive-avail.json timestamps):
- RAT all: 161 rescues: < 1 month 23, 1-6 months 57, 6-12 months 41, 1-3 years 38, > 3 years 2
- RAT shop-7e: 69 rescues: < 1 month 8, 1-6 months 19, 6-12 months 15, 1-3 years 26, > 3 years 1
- ALL all: 147 rescues: < 1 month 19, 1-6 months 51, 6-12 months 38, 1-3 years 37, > 3 years 2
- ALL shop-7e: 64 rescues: < 1 month 7, 1-6 months 19, 6-12 months 13, 1-3 years 24, > 3 years 1

**Drift, B v B2 (the same URLs, B first, B2 last):**
- failure list: 1110 URLs, not usable in B -> usable in B2 18, usable in B -> not in B2 11
- worked pages: 200 URLs, not usable in B -> usable in B2 14, usable in B -> not in B2 1
- the worked pages usable only in B2, how B saw them (outcome, junk class, first status): failed/-/503 7, failed/-/429 5, failed/-/403 2

**Seconds per URL (mean), failure list v worked pages:**
- B: failure list 2.33, worked pages 2.00
- H: failure list 2.37, worked pages 1.99
- RAT: failure list 12.24, worked pages 2.36
- ALL: failure list 6.63, worked pages 3.36
- B2: failure list 2.32, worked pages 2.16

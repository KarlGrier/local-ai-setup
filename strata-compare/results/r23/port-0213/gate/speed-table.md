| arm | workload | n | tokens | decode tok/s (client) | decode tok/s (engine) | accepted / drafted | expert-cache hit % | prompt tok/s | finish | drafts per window |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|---:|
| B1a | A-edit | 1 | 725 | 168.7 | 168.4 | 540/703 (77%) | 85.2 | 2642.6 | tool_calls | 3.74 |
| B1a | B-write | 1 | 1367 | 180.3 | 180.2 | 1024/1419 (72%) | 88.4 | 1613.6 | tool_calls | 4.10 |
| B1n | W1-think | 1 | 3072 | 167.8 | 167.6 | 1996/2894 (69%) | 91.6 | 367.9 | length | 2.73 |
| B1n | W2-code | 1 | 3072 | 177.1 | 177.1 | 2251/3187 (71%) | 86.7 | 389.2 | length | 3.86 |
| B1n | W3-research | 1 | 2048 | 185.9 | 185.8 | 1592/1978 (80%) | 88.6 | 4610.4 | length | 4.32 |
| B1r | R1-verify20k | 1 | 3591 | 163.0 | 162.5 | 2538/3324 (76%) | 86.6 | 4566.1 | stop | 3.19 |
| B1r | R2-report54k | 1 | 2852 | 162.9 | 162.8 | 2087/2897 (72%) | 85.3 | 4696.0 | stop | 3.77 |
| B1r | R3-extract5k | 1 | 1139 | 182.9 | 182.7 | 868/1157 (75%) | 87.0 | 3677.5 | stop | 4.27 |
| B1r | R4-agent33k | 1 | 287 | 151.9 | 151.5 | 209/308 (68%) | 88.1 | 4427.9 | tool_calls | 3.80 |
| B2a | A-edit | 1 | 272 | 191.3 | 190.3 | 222/263 (84%) | 84.1 | 2639.5 | tool_calls | 5.16 |
| B2a | B-write | 1 | 2042 | 174.0 | 173.9 | 1444/2065 (70%) | 89.4 | 1631.8 | tool_calls | 3.45 |
| B2n | W1-think | 1 | 3072 | 195.6 | 195.5 | 2304/3196 (72%) | 91.4 | 383.6 | length | 4.24 |
| B2n | W2-code | 1 | 3072 | 180.1 | 180.0 | 2266/3157 (72%) | 88.5 | 403.1 | length | 3.92 |
| B2n | W3-research | 1 | 2048 | 183.0 | 182.8 | 1594/1989 (80%) | 88.3 | 4617.8 | length | 4.36 |
| B2r | R1-verify20k | 1 | 3614 | 164.7 | 164.5 | 2558/3319 (77%) | 86.7 | 4571.5 | stop | 3.19 |
| B2r | R2-report54k | 1 | 2601 | 154.4 | 153.9 | 1846/2630 (70%) | 84.5 | 4692.8 | stop | 3.47 |
| B2r | R3-extract5k | 1 | 1483 | 195.1 | 194.9 | 1181/1457 (81%) | 85.9 | 3695.9 | stop | 4.82 |
| B2r | R4-agent33k | 1 | 269 | 155.3 | 154.8 | 194/271 (72%) | 87.0 | 4426.9 | tool_calls | 3.61 |
| B3a | A-edit | 1 | 316 | 175.3 | 174.5 | 255/317 (80%) | 82.2 | 2630.9 | tool_calls | 5.20 |
| B3a | B-write | 1 | 2350 | 171.9 | 171.8 | 1701/2381 (71%) | 88.1 | 1621.6 | tool_calls | 3.64 |
| B3n | W1-think | 1 | 3072 | 168.2 | 167.9 | 2030/2964 (68%) | 91.3 | 366.8 | length | 2.89 |
| B3n | W2-code | 1 | 3072 | 169.6 | 169.5 | 2149/3121 (69%) | 86.5 | 395.0 | length | 3.37 |
| B3n | W3-research | 1 | 2048 | 177.8 | 177.7 | 1578/2025 (78%) | 88.4 | 4617.3 | length | 4.27 |
| B3r | R1-verify20k | 1 | 3901 | 163.3 | 162.9 | 2800/3649 (77%) | 86.2 | 4566.9 | stop | 3.35 |
| B3r | R2-report54k | 1 | 3056 | 163.1 | 163.1 | 2247/3122 (72%) | 83.9 | 4692.6 | stop | 3.85 |
| B3r | R3-extract5k | 1 | 1264 | 194.1 | 193.8 | 1002/1264 (79%) | 86.8 | 3624.2 | stop | 4.82 |
| B3r | R4-agent33k | 1 | 299 | 156.8 | 156.3 | 218/303 (72%) | 87.6 | 4423.9 | tool_calls | 3.70 |
| P1a | A-edit | 1 | 172 | 170.7 | 169.7 | 137/169 (81%) | 81.5 | 2652.0 | tool_calls | 4.83 |
| P1a | B-write | 1 | 1509 | 176.7 | 176.6 | 1077/1468 (73%) | 88.8 | 1639.4 | tool_calls | 3.40 |
| P1n | W1-think | 1 | 3072 | 171.9 | 171.7 | 2030/2888 (70%) | 91.3 | 370.4 | length | 2.81 |
| P1n | W2-code | 1 | 3072 | 176.3 | 176.3 | 2240/3115 (72%) | 87.6 | 385.5 | length | 3.73 |
| P1n | W3-research | 1 | 2048 | 181.3 | 181.1 | 1571/1967 (80%) | 88.1 | 4605.7 | length | 4.12 |
| P1r | R1-verify20k | 1 | 3834 | 161.7 | 161.5 | 2703/3505 (77%) | 86.3 | 4563.9 | stop | 3.14 |
| P1r | R2-report54k | 1 | 3751 | 160.0 | 159.6 | 2716/3775 (72%) | 84.4 | 4693.7 | stop | 3.63 |
| P1r | R3-extract5k | 1 | 1204 | 195.6 | 195.4 | 964/1188 (81%) | 86.5 | 3692.3 | stop | 4.95 |
| P1r | R4-agent33k | 1 | 364 | 147.2 | 146.8 | 263/399 (66%) | 87.2 | 4414.1 | tool_calls | 3.84 |
| P2a | A-edit | 1 | 496 | 161.3 | 161.0 | 366/508 (72%) | 85.1 | 2629.6 | tool_calls | 3.82 |
| P2a | B-write | 1 | 1384 | 191.8 | 191.6 | 1095/1463 (75%) | 88.3 | 1617.1 | tool_calls | 4.98 |
| P2n | W1-think | 1 | 3072 | 193.8 | 193.6 | 2285/3138 (73%) | 91.5 | 369.1 | length | 4.06 |
| P2n | W2-code | 1 | 3072 | 170.7 | 170.6 | 2180/3189 (68%) | 88.2 | 395.8 | length | 3.55 |
| P2n | W3-research | 1 | 2048 | 175.4 | 175.3 | 1561/2028 (77%) | 88.6 | 4609.7 | length | 4.14 |
| P2r | R1-verify20k | 1 | 3677 | 161.4 | 161.3 | 2607/3497 (75%) | 86.8 | 4569.7 | stop | 3.31 |
| P2r | R2-report54k | 1 | 2425 | 147.2 | 146.7 | 1671/2507 (67%) | 85.0 | 4691.5 | stop | 3.31 |
| P2r | R3-extract5k | 1 | 1096 | 193.5 | 193.3 | 857/1082 (79%) | 85.8 | 3616.1 | stop | 4.53 |
| P2r | R4-agent33k | 1 | 492 | 148.9 | 148.7 | 342/527 (65%) | 88.1 | 4412.7 | tool_calls | 3.44 |
| P3a | A-edit | 1 | 712 | 169.5 | 169.2 | 524/689 (76%) | 85.7 | 2632.3 | tool_calls | 3.66 |
| P3a | B-write | 1 | 1636 | 175.8 | 175.7 | 1183/1666 (71%) | 89.1 | 1618.9 | tool_calls | 3.65 |
| P3n | W1-think | 1 | 3072 | 176.5 | 176.4 | 2086/2878 (72%) | 91.1 | 371.2 | length | 2.95 |
| P3n | W2-code | 1 | 3072 | 161.5 | 161.4 | 2141/3327 (64%) | 87.6 | 380.3 | length | 3.56 |
| P3n | W3-research | 1 | 2048 | 178.1 | 177.9 | 1575/2057 (77%) | 88.0 | 4601.7 | length | 4.32 |
| P3r | R1-verify20k | 1 | 3781 | 159.7 | 159.5 | 2668/3605 (74%) | 86.4 | 4563.9 | stop | 3.29 |
| P3r | R2-report54k | 1 | 3848 | 156.1 | 156.0 | 2745/3914 (70%) | 84.7 | 4691.0 | stop | 3.54 |
| P3r | R3-extract5k | 1 | 964 | 189.5 | 188.6 | 754/949 (79%) | 86.6 | 3624.8 | stop | 4.52 |
| P3r | R4-agent33k | 1 | 417 | 148.1 | 147.8 | 295/448 (66%) | 87.2 | 4421.2 | tool_calls | 3.53 |

- B1a: experts in VRAM at start: 4585 slots / 8.75 GiB
- B1n: experts in VRAM at start: 4585 slots / 8.75 GiB
- B1r: experts in VRAM at start: 4585 slots / 8.75 GiB
- B2a: experts in VRAM at start: 4585 slots / 8.75 GiB
- B2n: experts in VRAM at start: 4585 slots / 8.75 GiB
- B2r: experts in VRAM at start: 4585 slots / 8.75 GiB
- B3a: experts in VRAM at start: 4585 slots / 8.75 GiB
- B3n: experts in VRAM at start: 4585 slots / 8.75 GiB
- B3r: experts in VRAM at start: 4585 slots / 8.75 GiB
- P1a: experts in VRAM at start: 4585 slots / 8.75 GiB
- P1n: experts in VRAM at start: 4585 slots / 8.75 GiB
- P1r: experts in VRAM at start: 4585 slots / 8.75 GiB
- P2a: experts in VRAM at start: 4585 slots / 8.75 GiB
- P2n: experts in VRAM at start: 4585 slots / 8.75 GiB
- P2r: experts in VRAM at start: 4585 slots / 8.75 GiB
- P3a: experts in VRAM at start: 4585 slots / 8.75 GiB
- P3n: experts in VRAM at start: 4585 slots / 8.75 GiB
- P3r: experts in VRAM at start: 4585 slots / 8.75 GiB

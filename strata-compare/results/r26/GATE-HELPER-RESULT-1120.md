# The helper card measured on the daily: it is worth about 10 % of decode (2026-11-20)

**The gate:** work/r26/gate-helper/ (review CLEAN WITH LOWS; rules frozen 81b1f67490d0).
- It ran 15:56-16:27. 8080 was down 29 min; the kernel check after is ok, and the daily is back. Nothing switched.
- **The arms**, all the daily's engine engine-r23afetch on configs/P028x.json's test form:
  - **H:** the daily as served, helper 3,300 slots;
  - **HH:** the helper at 1,650 slots;
  - **H0:** no helper (the 5080 alone + the CPU pool).
- **The method:** gate 2B's: 4 v 4 starts each on the seeded six, interleaved H M Z Z M H H M Z Z M H, the acceptance-adjusted metric at H's tokens per window.

| arm | decode raw | adjusted (slope 2.3 / 3.03 / 4.2) v H | main / helper / PCIe / CPU (% of routed decode entries) | VRAM (4060 Ti) |
|---|---|---|---|---|
| H (3,300) | 166.66 tok/s | - | 66.31 / 17.06 / 6.60 / 10.04 | 6,605 MiB |
| HH (1,650) | 157.64 tok/s (-5.41 %) | -5.09 / -5.14 / -5.24 % (noise 0.46 / 0.41 / 0.48 %) **SLOWER** | 69.81 / 8.96 / 8.22 / 13.02 | 3,419 MiB |
| H0 (none) | 151.94 tok/s (-8.83 %) | -9.87 / -9.69 / -9.41 % (noise 0.53 / 0.43 / 0.64 %) **SLOWER** | 74.99 / 0.00 / 9.90 / 15.11 | 15 MiB |

**About the split:**
- The main-card and CPU shares are exact (the engine's own counters).
- The helper / PCIe split is a bound: the helper's share is an upper bound and PCIe's a lower bound, because the daily's engine has no
  decode-only helper counter.
- The main card held 4,467 slots in every arm. Needles 12/12 in every arm.

**What it shows:**
- **The 4060 Ti is worth ~9.7 % of decode.** Half its slots give back about half of that, so the gain is roughly linear in slots: about
  0.3 % per 100 slots, or about 1.6 % per GiB of helper cache.
- **Without the helper, the main card's share rises** (66 → 75 %): the adaptive placement moves the hottest experts there. But CPU and
  PCIe reads also rise (10 → 15 % and 6.6 → 9.9 %), and those cost the time.
- **A rule of thumb for any future VRAM trade on the 4060 Ti:** each 100 MiB taken from the helper cache costs about 0.16 % decode. For
  example, a CUDA picture reader's 0.4-0.7 GB would cost about 0.6-1.1 % (by this slope; not measured).

Measured and drafted with Claude Code.

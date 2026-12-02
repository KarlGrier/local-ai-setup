# X11 stage 1 (gap X11S): STOP AND REPORT (2026-11-17 night)

**Karl's rule (11-17):** "If the measured costs put the realistic gain below the +3% bar, stop there and report." They
do, so X11 stops here: no stage 2, no dispatch, no X11 correctness or speed gap.

**Gap X11S:** 22:39-23:00. Engine-r24x11, shadow mode. All 49 gates PASS; 8080 down 19 min; the daily back PASS; kernel
check ok, and kcheck rc 0 after.

**Method:** the seeded six were recorded once and replayed at fixed work in two rounds, the second reversed; share pinned
0.40; 2 v 2 starts. Decision by `work/day-1117/x11/x11s_decide.py`; output in `work/day-1117/x11/x11s-decide-1117.out`.

## The measured costs (ms per window at fixed work)

| part | change | noise |
|---|---|---|
| GPU router pass (G vs off) | +0.52 % | 0.03 % |
| look-ahead thread (P vs G) | +0.22 % | 0.06 % |
| **router total** | **+0.74 %** | within the central case (<= 1.0 %) |
| shadow copies (C vs P), all extra | **+11.95 %** | 0.06 % |
| copies scaled to the real design's link share (0.824: wrong picks + CPU-miss hits) | +9.85 points | the central case allowed <= 1.2 |
| stage 1 total (C vs off) | +12.79 % | 0.01 % |

## The DRAM contention (the number the #01 plan waited for)

The CPU pool's rate over its run (the decode-bytes line, per start):

| arm | GB/s |
|---|---|
| off (X0a / X0b) | 54.79 / 54.84 |
| G | 54.76 / 55.04 |
| P | 54.27 / 54.24 |
| C (copies on) | 47.80 / 47.87 |

The copies cut the pool's rate by **about 12 %**: 11.8 % against P, 12.7 % against off. The shadow copies landed in time
99.7 % of the time, so the link kept up; the cost is the host-DRAM traffic beside the CPU experts.

## The predictor, live

Precision 47.8 % and recall 24.4 %, close to the desk numbers (45 % / 26 %). Hits by tier: 124,375 on PCIe-share
misses and 213,709 on CPU misses.

## The realistic gain

The model's +7.13 % decode at b = 3, minus the router (0.74 %) and the scaled copies (9.85 points), is **-3.46 % decode,
-3.08 % end-to-end**. With every copy counted as extra it is -4.95 % end-to-end. That is under the +3 % bar, so STOP. The
predictor works as modelled; what kills X11 is the DRAM cost of moving expert bytes over the link while the CPU pool
reads the same memory.

## What follows

- **CPU kernels:** they stay NO-GO. Karl said to decide them after X11's speed gap; their own ceiling was 2.7-2.9 %
  (X11-CPUK-1117.md), and with X11 stopped nothing raises it.
- **#01 (copy timing):**
  - ~12 % is above Karl's "about 10 % or less", so tonight's FE screen runs the second-stream variant alone.
  - The copy-engine variant is parked. It moves more misses onto the same link and would meet the same contention.
  - The number is borderline, so building it later is Karl's call.
- **Phase C:** X11 leaves the list; PHASE-C-GO-NOGO-1117.md is updated.

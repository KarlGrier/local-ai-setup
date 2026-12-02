# #01 variant 2 (copy engine): desk check, 2026-11-18. The share controller cannot rebalance, so it STAYS PARKED

**Karl 11-18:** "From FE's logs, find why the PCIe share never moved off 0.40 even with the copy hidden. If the share
controller can't rebalance, the copy-engine variant can't deliver either, so it stays parked."

**Answer:** the controller can't rebalance for a hidden copy. It never sees the copy. This is a read of the code and of
FE's own log lines; nothing was run.

## 1. What the controller reads

PcieAuto (`src/program/generate.cpp:2416`, engine-r24fe = our served code path):

- **The rule:** share = link / (link + 1.85 x CPU pool rate), rounded to 0.05 and clamped to 0.10-0.60. It updates at
  most three times, after 48, 96 and 96 decode windows.
- **Its two inputs:**
  - *link* is the start-up probe: a copy-engine `cudaMemcpyAsync` from pinned host memory (`probe_pcie_h2d_gbps`), the
    same 57.8 GB/s in every start;
  - *CPU pool rate* is the expert bytes over the pool's wall time per missed expert.
- **What it does not see:** the GPU's copy time, whether the copy overlaps the VRAM groups, and how long the GPU waits
  for the CPU rows. Hiding the copy changes neither input, so the share cannot follow it.

## 2. What FE's logs show

**The controller's lines in each start's englog:**

| arm | first reading | second reading | settled |
|---|---|---|---|
| base (FB1-4) | 45 us per missed expert (45.2 GB/s) -> 0.40 | no change | 0.40 |
| FE grid 384 (FF1-4) | 50 us (41.2 GB/s) -> 0.45 | 45 us (45.4 GB/s) -> 0.40 | 0.40 |
| FE grid 84 (FG1-4) | 50 us (40.9 GB/s) -> 0.45 | 45 us (45.2 GB/s) -> 0.40 | 0.40 |

The one move (to 0.45) came because the CPU pool was slower in FE's first 48 windows, not because the copy was hidden.

**FE itself slows the CPU pool** (the decode-bytes lines, all starts of each arm):

| arm | CPU pool rate | pool busy, % of decode |
|---|---|---|
| base, free | 54.80 GB/s | 34.7 % |
| FE 384 / 84, free | 52.39 / 52.48 GB/s (-4.4 %) | 36.6 / 36.8 % |
| base, fixed work | 54.98 GB/s | 34.4 % |
| FE 384 / 168 / 84, fixed work | 53.28 / 53.19 / 53.12 GB/s (-3.2 %) | 35.9-36.2 % |

The early copy reads host DRAM while the CPU experts are reading it, the same contention X11S measured.

**After the copy is hidden, the CPU side bounds the window.** The GPU's wait for the CPU rows rose from 15.4 µs per
layer-step (base) to 22.9 / 25.4 / 28.0 µs (grids 384 / 168 / 84). The time FE saved on the GPU now waits for the CPU.
The only way to cash it is to move misses from the CPU to PCIe, which this controller does not do for a hidden copy.

## 3. The copy-engine variant against this

- **The same controller and the same inputs give the same 0.40.**
- **Its DMA reads would slow the CPU pool**, by up to the 12 % X11S measured for extra link traffic. FE's own copy
  already costs the pool 3-4 %.
- **A slower pool is the only thing that moves the share,** at most one 0.05 step up, as in FE's first update. It would
  move because the CPU got slower, with the CPU side already the bottleneck. That is a loss, not a gain mechanism.
- **The copy engine's real advantages don't reach the window.** It takes no SMs from the VRAM groups, and it would copy
  at nearly the probe's 57.8 GB/s instead of the SM copy's 33.8 (26-28 under FE). Both only shorten the GPU side, and
  the CPU side already bounds the window.

So there is no clear reason it would move. By Karl's rule, **variant 2 stays parked**. No gain or build-cost estimate is
needed.

## 4. Backlog note (not proposed for this round)

What #01 would need to pay is a share rule that sees exposed time, for example the GPU's CPU-rows wait. That is a
controller change, not a copy variant.

**A rough ceiling, using FE's grid-84 means and treating the spans as additive:**
- Move x missed experts per layer-step from the CPU (45 µs each) to the SM copy (2.04 MB at 27.6 GB/s = 74 µs each).
- The two sides balance at x = 28 / (45 + 74) ≈ 0.24.
- That saves about 10.6 µs per layer-step: about 0.5 ms of a 20.3 ms window, about 2.5 %.
- It is an upper estimate: real steps differ, and the mean hides steps with no wait.
- It would still be under the +3 % bar, and it is smaller than the pool's measured contention losses.

It goes to results/BACKLOG-1027.md section V with this file.

# Base drift across 11-16's gaps: what explains it (desk, 2026-11-17)

Karl 11-16: "today's base moved 165.2 -> 167.0 -> 170.1 tok/s across three gaps, more than the gains we tested. From
the logged data ... find what explains that drift. Propose how to control it in future gaps ... and say how big a gain
we can reliably detect with the current method."

Data: the logged gap results only (results/r24/gaps/*/req/*/engine.out + rec.jsonl, lines/, configs/) and each start's
monitor files (bringup/out/logs/monitor-<run>-<tag>.gpu.csv / .dmon.txt / .sys.csv). Script and tables:
work/day-1117/drift/ (drift.py, starts.json, fit.txt). 17 base starts share one config (sha 3cdc4d6fcc, the served
P028x test form, share free) and one request plan (5841ad42, 6 seeded requests) across five gaps: A3 (night), A5, A3c,
A3p, GBAL; plus A3p's 4 pinned-share base starts.

## Finding: the machine did not drift; the sampled text did

- **Draft acceptance explains the drift.** Each start's decode speed is set almost entirely by how many tokens each
  verify window accepted. Served outputs differ from start to start (yesterday: 0/6 seeded requests repeat over 4
  starts), and different text drafts differently. corr(tok/s, tokens per window) = 0.984 over the 17 base starts.
- **Identical outputs give identical speed.** Starts that happened to generate byte-identical outputs for all 6
  requests repeat their speed to 0.3 %, across gaps 4-12 hours apart:
  - variant V0: 5 starts (A5/SB2, A5/SB3, A3c/FB4, A3p/FBF1, A3p/FBF3) at 165.8-166.3 tok/s;
  - variant V1: 3 starts (A5/SB1, GBAL/FB3, GBAL/FB4) at 170.3-170.8 tok/s.
  GBAL's base landed on the fast variant in 3 of 4 starts, and A3c's on slower ones.
- **A simple time model fits.** ms per window = 10.38 + 3.03 x tokens per window. The residual is 0.29 % (sd) of
  ms/window. The fit is stable when any one gap is left out: slope 2.97-3.18, held-out residuals within +-0.6 %.
- **Corrected for acceptance, the base is flat.**

| gap | n | raw tok/s | tokens / window | adjusted tok/s (at 3.5 tokens/window) |
|---|---|---|---|---|
| A3 (night) | 2 | 164.76 | 3.400 | 167.16 |
| A5 | 3 | 167.69 | 3.521 | 167.22 |
| A3c | 4 | 165.21 | 3.430 | 166.89 |
| A3p (free) | 4 | 167.05 | 3.513 | 166.75 |
| GBAL | 4 | 170.11 | 3.641 | 166.86 |

- **Nothing else in the logs explains the drift.** The residual shows no link to:
  - the 5080's busy SM clock (2715-2762 MHz), power (197-208 W) or temperature (51-54 C); correlations +-0.25 or less;
  - the settled PCIe share (0.40 in every free base start; CPU pool 45-47 us per miss);
  - order in the gap, so no warm-up effect (first starts' residuals -0.40 to +0.42);
  - page cache at start (1.7-23 GB) or MemAvailable.
  The only weak link is system CPU busy % (corr +0.59, n = 17, a 0.3 % effect at most). Expert-cache state per start
  is about the same: 192-210 k admissions at the same slots (4467, 3300).
- **The monitor has gaps.** It records only the 5080 (gpu.csv and dmon), not the 4060 Ti, and it logs no memory clock.
  Nothing points at either, but they can't be ruled out from these logs.

## What it means for this round (read-outs only; the frozen rules made yesterday's decisions)

The same correction applied to the arms (residual of ms/window against the base fit; negative = faster at equal
acceptance). It is valid only for switches that leave the drafting unchanged:

| arm | n | raw tok/s | adjusted | ms/window at equal acceptance |
|---|---|---|---|---|
| PCIE_BALANCE (A3, A3c, GBAL) | 10 | 168.48 | 167.47 | -0.32 % (A3 -0.05, A3c -0.43, GBAL -0.34) |
| PCIE_MIN1 (A3, A3c) | 6 | 168.94 | 165.98 | +0.58 % (slower) |
| BALANCE + MIN1 (GBAL) | 4 | 166.30 | 165.78 | +0.70 % (slower) |
| MIN1 at a pinned 0.40 (A3p) | 4 | 167.53 | 166.45 | +0.29 % (slower) |
| base at a pinned 0.40 (A3p) | 4 | 166.60 | 167.80 | -0.51 % (sd 0.63; about 1.5 se: not decided) |
| SPEC_COST (A5) | 3 | - | - | not valid: it changes the drafting itself |

- **BALANCE.** Its night +2.53 %, A3c's +2.63 % and GBAL's -1.72 % were all acceptance luck. At equal acceptance it is
  about 0.3 % faster, the same in all three gaps: real but small, and it makes served outputs vary more (0/36
  identical pairs).
- **MIN1.** Its night +2.70 % was luck as well; at equal acceptance it is slightly slower. Yesterday's DROPs stand.
- **No acceptance effect.** A lossless switch should not change acceptance on average, and none did: mean tokens per
  window was 3.51 for the base, 3.54 for BALANCE and 3.52 for BAL+MIN1.

## How big a gain the current method can reliably detect

The current method compares the raw mean tok/s of 4 v 4 interleaved free-running starts. The per-start spread is
1.57 % (sd, 17 base starts). The method's own noise estimate came from 4 starts and read 0.66-1.90 % yesterday, so it
can sit well below the true spread. A3c's 0.66 % is why its +2.63 % looked beyond noise.

| method | per-start sd | 3 v 3 | 4 v 4 | 6 v 6 |
|---|---|---|---|---|
| raw tok/s (current) | 1.57 % | ~4.8 % | **~3.7 %** | ~2.8 % |
| acceptance-adjusted | 0.29 % | ~0.9 % | **~0.7 %** | ~0.5 % |

(Smallest difference found 80 % of the time at 5 % two-sided, t-test.)

Raw tok/s needs about 40 starts per arm to detect 1 %, which is not practical.

## Proposals to control it (rule changes need your OK)

1. **Speed metric for switches that don't touch drafting** (placement, PCIe share, kernels, caches): compare
   acceptance-adjusted decode time, i.e. ms per window corrected to a reference tokens per window with the slope
   (about 3.0 ms per accepted token) re-fitted on each gap's own base starts. Report raw tok/s beside it.
   - The validity condition: the arm's mean tokens per window must match the base's within noise. If it doesn't, the
     switch changed the drafting, and the comparison falls back to raw tok/s.
   - Noise floor: never below 0.3 % adjusted, or 1.6 % raw, whatever 4 starts happen to show.
   - Detects about 0.7 % at 4 v 4 with the same gap time.
2. **Switches that do change drafting** (SPEC_COST, COST_GATE, draft length, drafters): acceptance is the point, so
   raw speed has to carry it. Use more and longer requests per start rather than more starts. Six requests give six
   draws of text; 2-3x the tokens per start cuts the spread by about 1.4-1.7x. Or judge those switches on a long
   end-to-end workload (B1-style replay).
3. **Keep interleaving.** It costs nothing and guards against slow drift, though none showed yesterday.
4. **Not needed, by this data:**
   - warm-up starts: no first-start effect;
   - pinned GPU clocks: identical outputs repeat to 0.3 % over 12 h with clocks free;
   - a pinned share: every free start settled at 0.40, and pinning didn't reduce the output variation (A3p: 7/36 vs
     12/36 identical pairs).
5. **Small monitor fix (optional):** add the 4060 Ti and clocks.mem to scripts/monitor.py, so a future drift question
   can rule them out too.
6. **Optional:** re-read earlier speed adoptions that were judged on raw tok/s from a few starts with this correction,
   where their logs allow it. I have not done this.

## Limits

- One request plan and one model. The fit holds over 17 starts and 5 gaps; the slope is stable to +-5 %.
- The correction assumes an arm changes time per window, not the verify cost per extra token. The bias from a changed
  slope is small, because tokens per window varies only +-0.2.
- The system CPU link is weak (n = 17). The 4060 Ti and the memory clock were not logged.

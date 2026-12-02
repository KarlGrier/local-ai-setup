# D1: two-group GPU/CPU overlap in the verify window, cost model (desk, 2026-11-18)

Idea: Fable xhigh #1 (split each verify window into a lead and a trail column group, half a layer apart, so the GPU's
dense part for one group overlaps the CPU / PCIe service of the other). Costs to charge: Pro's audit, section 6.
Desk only: nothing was built or run on a GPU, and 8080 was not touched.

## Verdict: NO-GO

- **Central prediction: +0.1 % decode, +0.1 % end-to-end.** The model only splits width-8 windows (2 % of windows).
  Splitting every window with T >= 2 gives -11 % decode on the seeded six and -13 % on the agent corpus.
- **The bar is about +3 % end-to-end.** The central case misses it by about 3 points.
- **The number that kills it:** the GPU is already **95 % busy** in today's window. It idles only **18.7 µs per layer-step**
  (0.9 ms per window). A second group costs a second dense pass of about **101-112 µs per layer** (4.8-5.4 ms per
  window) on the GPU's own clock.
- **What would have to pay for it:** the overlap can only win by taking the PCIe share's copy off the SMs. That copy
  takes 106 µs per layer-step on today's single stream.
  - The only copy-hiding method measured on this PC is FE's branch copy. It costs the other kernels 40 % of the copy
    time (grid 84).
  - At that cost, nothing is left.
- **The optimistic case clears the bar: +8.4 % decode, +7.4 % end-to-end**, splitting only windows of width 4-8. It
  needs three things:
  - a copy-engine path with zero SM cost (not built; #01 variant 2 is parked);
  - about 20 % of the second pass's weights still in L2 (unmeasured);
  - no extra DRAM contention.
- **The premise is out of date.** "The GPU runs about 190 µs, then waits about 180 µs for the CPU" held at PCIe share 0.
  Then (the 10-21 traces) the GPU waited 113-148 µs per layer for the CPU rows. Since the PCIe share and ADAPT_FETCH,
  the GPU spends that phase on the VRAM groups and the PCIe copy.

The end-to-end figures use decode = 89 % of model time over B1's corpus (X11-GONOGO-1117.md), with
end-to-end = 1 / (0.11 + 0.89 / (1 + decode gain)) - 1.

## 1. Today's window, measured (G1)

**Source:** FE gap X0a + X0b (englog_fit.py). Fixed work, the seeded six, the daily path (4467 + 3300 slots, ADAPT_FETCH=2),
the share pinned at 0.40, stamps on. 5,016 windows, 16 requests. X11S's base arms agree within 0.1 %.

| per layer-step (48 a window) | µs | how it is known |
|---|---|---|
| verify | 380.8 | measured: verify 18.28 ms / 48 |
| GPU dense part: the combine, mixer, hc reads, shared expert, router, doorbell | 186.5 | derived: verify / 48 minus the stamped MoE span |
| VRAM groups | 61.6 | measured (stamps) |
| PCIe copy (SM kernel, 33.8 GB/s; 148 µs on the 72 % of steps with blobs) | 106.0 | measured (stamps) |
| PCIe groups | 7.9 | measured (stamps) |
| GPU waits: plan 2.3, flag B 1.0, CPU rows 15.4 | 18.7 | measured (stamps) |
| CPU pool run (host side, in parallel with the VRAM groups and the copy) | 147.7 | measured (intervals line) |

- **The window:** 20.62 ms = verify 18.28 + draft 2.33; T 4.34; 3.46 tokens per window; 167.8 tok/s inside the windows.
- **The GPU is busy 95.1 % of the verify.**
- **The CPU pool is busy 34 % of decode,** at 55.0 GB/s.
- **On the GPU's own clock** (X9's XT trace: the same slice, the served placement, stamps on every window, 2,428 windows),
  the dense part is D = 133 µs at T = 1 and 209 µs at T = 7. The MoE span is 85 µs at T = 1 and 314 µs at T = 7.

## 2. What a second group costs

**Names:** A = the first ceil(T/2) columns, B = the rest (the engine's own split). Each row is one cost term.
"Measured" means read from a log or trace; "derived" means computed from measured numbers; "assumed" means no
measurement exists, so a range is used.

| cost term (Pro's list) | how it is priced (central) | T = 4 | T = 7 | status |
|---|---|---|---|---|
| dense, attention and shared weights read once per group | the fixed part of D (GPU-clock fit: 112 µs/layer at 20K context, 118 at 48K), less 10 % for L2 reuse | +100.5 | +101.4 | fit measured; L2 assumed (0-20 %) |
| state handling: B's GDN recurrence re-runs A's columns | 1.0 µs per column per layer (11-05 stage table) | +2 | +4 | measured |
| additional launches | inter-kernel gaps, one more pass | +3 | +3 | assumed (1.5-5; 11-05 profile 1.5-3.2) |
| lost reuse, VRAM experts both groups use | 5.4 µs per pass + 3.17 µs x 4.4 / 6.8 experts | +20.3 | +29.3 | measured (fit + routing) |
| lost reuse, PCIe experts both groups use (0.33 / 0.74 a step) | B hits A's admitted slot in VRAM (3.17 µs each) | in the line above | | measured counts; reuse assumed (pessimistic: re-copied, 60 µs each) |
| the second PCIe-groups pass | 6.5 µs x the steps with blobs | +4.8 | +6.2 | measured fit |
| the copy hidden on a branch: its SM cost | 0.40 x the copy (FE grid 84) | +37.5, replacing 93 | +80, replacing 200 | measured (FE: the VRAM groups beside the copy) |
| G1's GPU waits | the plan and CPU-rows waits absorbed | -18.4 | -15.3 | measured |
| lost reuse, CPU experts (0.10 / 0.11 a step) | 39.9 µs each x 0.7 (some L3 reuse) | host +3 | host +3 | count measured; L3 assumed (0.3-1.0) |
| host: the second plan, pool start, helper launch and finish | 9.2 + 7.8 + 11.6 + 3 µs | host +32 | host +32 | measured, except the 3 µs |
| host: helper experts both groups use (0.80 / 1.44 a step) | half of 7.1 µs each (a 2.04 MB read on the 4060 Ti) | host +3 | host +5 | count measured; time assumed |
| DRAM contention on the pool | +3 % of the pool | host +5 | host +8 | measured (FE 3-4 %) |
| pipeline fill / drain and the larger graph's launch | 0.10 ms per window | | | assumed (0-0.25) |

**The period per layer** is the busiest of the GPU, the host thread and the link.

| per layer-step, central | T = 4 | T = 7 |
|---|---|---|
| today (G1) | 339 | 522 |
| GPU work with two groups | 396 | 533 |
| host thread with two groups | 214 | 341 |
| link (copy) | 93 | 200 |
| window change | +15.9 % | +3.1 % |

- **The GPU binds at every width.** The host thread has about 180-190 µs to spare. That spare time is the CPU overlap Fable
  wanted, but the GPU cannot use it.
- **Multiplicity and cache state come from the traces**, at the served cache (seeded six: XT; agent corpus: B1's CAP,
  275 requests, 102,190 windows).
- **Experts that both groups use**, per layer-step, windows with T >= 2, agent corpus (the seeded six give the same
  shares within half a point):

  | tier | distinct experts | in both groups |
  |---|---|---|
  | VRAM | 18.0 | 4.58 (25 %) |
  | PCIe | 1.82 | 0.39 (21 %) |
  | helper | 4.80 | 0.79 (16 %) |
  | CPU | 4.05 | 0.12 (2.9 %) |

- **The CPU side barely duplicates.** The pool's cost is per distinct expert (7.8 µs + 39.9 µs each; extra rows cost
  nothing measurable, C1). Its fixed part is about 0 (fit: -3 + 40.3 µs per column). The GPU's dense part is the part
  that repeats.

## 3. State dependencies (engine source, strata-r24fe)

The engine already has this schedule: `--spec-split`, opt-in. Its order is
pre(0,A) pre(0,B) | post(0,A) pre(1,A) | post(0,B) pre(1,B) | ... (src/core/verify.cpp:1299-1323).

- **The layers:** 48, the pattern GDN x 3 + QSA, so 36 GDN (linear-attention / recurrent) layers and 12 QSA layers.
- **The GDN layers carry state from column to column** inside a window.
  - The conv history: B's conv reads A's qkv rows of the same layer (verify.cpp:1692).
  - The recurrent state: each group runs the recurrence "from the untouched state over tokens [0, te); outputs only
    for this group's" rows (verify.cpp:1715). So B repeats A's recurrence steps (the state-handling cost above).
- **The QSA layers carry the window's own K/V and indexer keys.**
  - B's columns attend to A's K/V of the same layer.
  - B's block scores read the indexer tail with A's keys appended.
  - Only group 0 snapshots the tail (verify.cpp:1842).
- **No cross-column state** in the MoE experts, the hyper-connection streams, the PLE rows or the router.
- **The trail group at layer L must wait for the lead's layer-L mixer** (GDN state and conv inputs, QSA K/V and indexer
  append). It never waits for the lead's experts.
- **On one GPU, pre(L,B) follows pre(L,A).** The two mixers cannot overlap each other. Only GPU against CPU / link can
  overlap.
- **The host serves the groups one after the other:** ring, plan, pool, helper, flag, per group (verify.cpp:3349-3460).
  So the second group's plan, pool start and helper launch are serial host work. The host has slack (section 2).
- **Today's `--spec-split` turns ADAPT_FETCH off** (src/program/generate.cpp:11319, fetch_off = "--spec-split") and
  refuses X11. Run as it is on the daily, it would also lose ADAPT_FETCH's +12.7 %. The model assumes a design where
  the fetch admissions work per group.
- **Rounding:** the batch shapes change, so outputs differ at rounding level (the option's own note, generate.cpp:801).
  Acceptance is the same in expectation. Off = unchanged.
- **Fable's second step does not help either.** It starts the first column early and runs MTP drafting in the GPU's
  gaps, but there are no gaps. The draft graphs are 98 % GPU-busy (r23 ANALYSIS.md section 4).

## 4. Result

Decode % / end-to-end %. Every per-width input is measured on the same slice: the seeded six use XT's widths and routing
with FE's per-width window ms. The agent corpus uses CAP's widths, routing, context and host times, with XT's GPU phases
adjusted for context, because CAP has no stamps.

| case | split every T >= 2 | split only where it pays | widths split |
|---|---|---|---|
| optimistic, seeded six | +5.6 / +5.0 | **+8.4 / +7.4** | 4-8 |
| optimistic, agent corpus | +3.8 / +3.4 | +6.8 / +6.0 | 4-8 |
| **central, seeded six** | -11.0 / -9.9 | **+0.1 / +0.1** | 8 |
| **central, agent corpus** | -12.6 / -11.4 | **0.0 / 0.0** | 8 |
| pessimistic, both | -30 / -28 | 0 / 0 | none |

**In tok/s** (today 167.8 tok/s inside the windows at fixed work):
- central: about 168 (adaptive) or 147-149 (every width split);
- optimistic, adaptive: about 182;
- pessimistic: about 117.

**The three cases:**
- **Optimistic:**
  - the copy by a copy engine with zero SM cost (link at 57.8 GB/s, 2 µs of host time per blob);
  - the second dense pass at the 11-05 profile's lowest leave-one-out intercept (96 µs), less 20 % L2 reuse, = 77 µs;
  - CPU re-reads at 30 %, no contention, no stalls, no fill.
- **Central:**
  - FE's measured branch-copy cost (f = 0.40);
  - today's GPU-clock fit less 10 % L2 reuse (101-107 µs);
  - CPU re-reads at 70 %, contention 3 %, stalls 1 %, fill 0.10 ms.
- **Pessimistic:**
  - the copy serial on the stream (as in today's `--spec-split`);
  - 118-125 µs per pass, PCIe experts re-copied, CPU re-reads at 100 %;
  - half the CPU-rows wait kept, contention 4 %, stalls 3 %, fill 0.25 ms.

**Sensitivity:** the central case with one term changed (decode / end-to-end %, adaptive).

| change | seeded six | agent corpus |
|---|---|---|
| copy SM cost f = 0 (a copy engine) | +4.7 / +4.2 (T 6-8) | +3.3 / +3.0 (T 6-8) |
| f = 0.1 | +3.1 / +2.7 | +2.0 / +1.8 |
| f = 0.2 | +1.6 / +1.4 | +0.9 / +0.8 |
| f = 0.40 (measured, FE grid 84) | +0.1 / +0.1 | 0.0 / 0.0 |
| f = 0.68 (FE grid 384) or 1 (serial) | 0 | 0 |
| L2 reuse 0.4 instead of 0.1 (f = 0.40) | +1.1 / +1.0 | +0.6 / +0.5 |
| f = 0 and L2 reuse 0.2 | +5.8 / +5.1 | +4.2 / +3.7 |

- **The copy's SM cost decides it.** The bar needs f <= about 0.08 on the seeded six. On the agent corpus even f = 0
  sits at the bar (3.0 %).
- **Every other term moves the result by about a point or less.**

## 5. The fixed-part regressions

| quantity | fit | fixed share at the mean width | data |
|---|---|---|---|
| window ms (incl. draft) | 7.9 + 2.98 T (free base), 8.0 + 2.94 T (A1 served), 8.1 + 2.87 T (fixed work) | 38-39 % | FE FB1-4 9,832 windows; A1 S1-S3 7,197; FE X0 5,016 |
| Fable's fit | 9.8 + 2.7 T | 45 % | two points, one from another report |
| GPU dense part D, GPU clock | 108 + 12.1 T + 2.0 c + 0.6 T c µs/layer (c = context / 10K; jackknife se <= 0.7) | 65 % (T 4.46, 20K); 64 % at 48K | XT, 2,428 windows |
| GPU dense + shared, 11-05 stage table | 106 + 18.3 T µs/layer (leave-one-out intercept 96-118) | 56 % | 12 requests, 5,326 windows, profile on, before ADAPT_FETCH |
| GPU-reach, host-observed | 115 + 17.9 T (agent), 107 + 17.2 T (six) µs | about 60 % | CAP 4.9 M steps / XT |
| CPU pool run | -3 + 40.3 T (agent), 6 + 37.4 T (six) µs | about 0 % | CAP / XT; C1: 7.8 + 39.9 per distinct expert |

- **Fable's window fit is corrected, not refuted.** It agrees with the measured mean within 4 % (21.3-21.6 vs 20.6 ms).
  But the fixed part is about 8.0 ms, not 9.8, and the per-column part about 2.9 ms, not 2.7.
- **The two-thirds heuristic:** the dense GPU part's fixed share is 56-65 %, just under the line. By the heuristic
  alone, the single-stream form would survive.
  - It misses the real constraint: the fixed part only matters against GPU idle time, and there is almost none.
  - The host-observed GPU-reach includes the MoE branch's overhang past the CPU rows (4-21 µs a step, XT), as Pro
    warned. The model uses the GPU-clock D.

## 6. Earlier measurements of the same schedule

- **Karl's A/Bs of `--spec-split`:**
  - tuning-log #41: T = 2 windows +30 %, T = 4 equal; "GPU does dense + GR work twice";
  - tuning-log #54: -8.5 % at 1K, +3 % at 32K (1 run); "still GPU-bound";
  - round7-summary 4b: 8 = 4 + 4 vs an unsplit 8;
  - dropped with measurements in round 8.
  - All of these ran at PCIe share 0, while the GPU still waited 34-41 % of the verify for the CPU rows. Today it
    waits 5 %.
- **The engine's option note:** "~7 % slower" (generate.cpp:801). docs/A770_SPEED_SPEC.md: -16 % on an A770.
- These agree with the central case. None is a measurement of today's daily.

## 7. If Karl ever wanted a measurement gap (not planned, not built)

Every item below is print-only, and the r24 instrumentation already writes most of it. The TRAILER stamps are indexed
layer x 2 + group, and LAYER records carry the group.

1. **The second dense pass's real cost, L2 included:** per-group D on the GPU clock, w6(l,B) - w5(l,A) and its pair,
   from a fixed-work replay with `--spec-split` against the serial window.
   - Both arms need held placement (adaptive tier off, slots pinned, share pinned), because `--spec-split` forces
     ADAPT_FETCH off.
2. **The copy's SM cost f beside dense kernels.** FE measured it only beside the VRAM groups.
   - FE's copy-start and copy-done stamps on a branch copy that overlaps the other group's mixer.
   - The dense span's growth per µs of overlapped copy.
3. **Per-group host times:** ring wait, plan, pool run, helper finish (LAYER ns), and the CPU-rows wait per group.
4. **The pool's rate under the copy pattern** (the decode-bytes line), for the DRAM contention.
5. **Widths and acceptance unchanged** (the replay's fidelity lines).

Item 2 decides it. Unless a copy path with f near 0 exists, the rest cannot reach the bar.

## For Karl

1. **NO-GO by the rule:** the central case is +0.1 % end-to-end against +3 %. My proposal is to park it in the backlog
   with section 4's sensitivity line.
2. **One link to note in the backlog:** if #01 variant 2 (the copy engine) is ever built and measured with no SM cost
   and little pool contention, this idea is worth one more desk pass, for wide windows only (T >= 6). Even then the
   agent corpus sits at the bar.
3. **No gap is proposed.**

## Files

Scripts and outputs are in work/day-1118/phaseD/D1/:
- englog_fit.py -> englog-fit.json: the FE / A1 / X11S logs and the 11-05 stage table;
- trace_split.py -> xt-split.log and cap-split.log: the X9 and B1 traces, aggregates only, run under nogap-run.sh;
- d1_model.py -> d1-model.json: the model, the cases, the sensitivity and the width fits.

The private traces were read only by trace_split.py. It prints counts, means and fits, and no ids or text.

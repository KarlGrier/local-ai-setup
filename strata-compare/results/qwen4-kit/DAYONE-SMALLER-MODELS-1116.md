# Qwen4 day one: the smaller open-weight models (Karl 11-16, record only)

2026-11-16, desk only: web search, the Hugging Face model API (read-only, no login) and the kit's own files. Nothing was
downloaded, built or run. It sits beside SHAPES.md (kit a), UPSTREAM-QWEN4.md (kit c) and
dayone-dryrun/RELEASE-DAY-ONLY.md (the release-day list). The checklist below is filled in by hand on release day,
because the HF watch (dayone.py) only reports a non-Flash Qwen4 release (Karl 11-06: "27B only / gated / nothing ->
report only").

## 1. What is public on 11-16

| item | status | source |
|---|---|---|
| "Max is only the first look at Qwen4. Smaller models in the family are coming to open source, built on the same lineage ... tuned for what small models do best." | **confirmed** (Qwen's Qwen4-Max launch post, 11-16, quoted by two outlets; the post itself is a script page we could not read directly). No names, sizes, licence or date. | orcarouter.ai, modelfit.io (both 11-16) |
| Qwen4-Max: general availability 11-16, **weights closed** (API only); 2.4T backbone, 71B active, 328B n-gram embedding; 1M context | confirmed for availability and closed weights; the figures are as reported from the launch post | modelfit.io, aitoolsreview.co.uk (11-16 update) |
| Four tiers named at Apsara (09-22): Max, Plus, Flash, 27B | **reported** from keynote coverage, not in a written Alibaba release | yottalabs.ai (11-11), aitoolsreview.co.uk, kie.ai |
| Qwen4-27B is the open-weight tier | reported (keynote coverage). Dense or MoE, size, context and licence are not stated. | same |
| Unsloth, 11-16: "Qwen announces smaller Qwen4 models will be released soon! Qwen4-27B will run on 16GB RAM setups." | third party; read as a search snippet (the post itself needs a login) | x.com/UnslothAI |
| Qwen4-Flash open weights | **not stated anywhere**. Precedent: Qwen3.8-Flash-Next was open (qwen-community-1.0). | - |
| Qwen4-Plus | named; described as a commercial API tier | kie.ai |
| A 35B-A3B-style small MoE, "27B this week", "open weights in December" | **rumour** (unsourced pages, leak posts) | stealthmodels.com, sumus.im and others |
| Hugging Face, 11-16 | **no Qwen4 repo** at Qwen, unsloth or ISTA-DASLab (model API search; the kit's HF watch, poll 774 at 08:45, says the same) | HF API |

Sources: <https://modelfit.io/blog/qwen4-max-general-availability-no-weights/>,
<https://www.orcarouter.ai/blog/qwen-4-max-vs-qwen-4-27b>, <https://aitoolsreview.co.uk/insights/qwen-4>,
<https://www.yottalabs.ai/post/qwen-4-release-date-what-is-known-how-to-prepare-2026>,
<https://kie.ai/blog/qwen-4-architecture-shift-open-weight-engineering>,
<https://x.com/UnslothAI/status/2122156142860386600>, <https://github.com/tsingletaryTT/tt-orchard/issues/579>
(a third party's stand-in list: it says no Qwen4 weights are public).

**Precedent shapes** (models we know, for guessing only):
- Qwen3.8-Flash-Next (qwen4exp): 125B backbone, 51B n-gram table, 4B MTP; ~6B active; 48 layers; n_embd 2560; 512
  experts with 10 active plus 1 shared; 262,144 context.
- Qwen3.8-27B: dense, n_embd 5120, 64 layers (upstream's split engine has a build for it, and that engine cannot start
  on our mismatched cards).
- Qwen3.6-35B-A3B (qwen35moe, its own engine path): expert shape n_embd 2048 / n_ff 512; Unsloth's UD-Q4_K_XL is
  22.85 GB.

## 2. Our compiled shape engines and what each would hold

The q4 shapes are **upstream's guesses** (include/strata/core/geometries/*.hpp, tools/q4geo_synth.py SHAPES); neither
v0.2.13 nor v0.2.14 knows a real Qwen4 shape.
- Ours were built from r23-port0213 (v0.2.13 + our commits) and passed the 11-09 shape gap: parity 83 / 1 / 1, and each
  one loads and answers.
- Each full-shape build has a 4-layer twin (-4l). The twins are for the smoke runs on synthetic files only.
- No engine is ever served.

Parameter counts come from the synth tool's tensor layout with the 248,320-token vocabulary
(work/up0214-1116/shape_params.py).
- "Active" = the routed top-k + the shared expert + every non-expert weight, with the embedding lookup left out. As a
  check, Flash-Next comes out at 125.7B / 6.67B against the published 125B / ~6B.
- Sizes are params x bpw / 8 for the backbone only. The bpw values: ~2.1 IQ2-class, 3.5 IQ3_S-class (our ISTA IQ3_S is
  3.49), 4.9 Q4-class (Flash-Next UD-Q4_K_XL measured 71.7 GiB = 4.9), 8.5 Q8_0.
- The n-gram table comes on top (Flash-Next: 51.2B params, ~29 GB at IQ4_NL) and has its own placement (SSD or RAM).

| engine | shape | layers | n_embd | experts / top-k | n_ff | total | active | IQ2 | IQ3_S | Q4 | Q8_0 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| engine-r23p0213 (and P028x's) | flash_next | 48 | 2560 | 512 / 10 | 640 | 125.7B | 6.7B | 31 GiB | 51 | 72 | 124 |
| engine-r23p0213-q4_deep | q4_deep | 64 | 2560 | 512 / 10 | 640 | 167.2B | 8.7B | 41 | 68 | 95 | 165 |
| engine-r23p0213-q4_mid | q4_mid | 48 | 3072 | 256 / 8 | 1024 | 123.1B | 10.0B | 30 | 50 | 70 | 122 |
| engine-r23p0213-q4_big | q4_big | 60 | 4096 | 512 / 10 | 1024 | 398.5B | 18.5B | 97 | 162 | 227 | 394 |
| **none (not compiled)** | q4_lite | 40 | 2048 | 256 / 8 | 512 | 35.0B | 3.3B | 9 | 14 | 20 | 35 |
| none: not a qwen4exp engine | a dense 27B | - | (5120?) | dense | - | 27B | 27B | 7 | 11 | 15 | 27 |

**The room** (day1.py, from 11-03's measurement):
- RAM tier = MemTotal 92.0 GiB - floor 12 - everything else 16.3 - headroom 5.7 = **58.0 GiB**.
- RAM + VRAM room for experts = 58.0 + 8.75 (5080) + 7.06 (4060 Ti) = **73.8 GiB**.
- "Fully in RAM beside the OS with the floors" = the whole file is at most 58.0 GiB.

So:
- **Fully in RAM:** flash_next and q4_mid up to IQ3_S; q4_deep at IQ2 only; q4_lite and a dense 27B at every quant up to
  Q8_0.
- **Within RAM + VRAM** (Karl's quant rule, the largest that fits): flash_next and q4_mid at Q4 (72 / 70 GiB, tight);
  q4_deep at IQ3_S.
- **q4_big fits nowhere** below the SSD tier.

**"Maps to" means exactly the compiled geometry.**
- The load gate (gguf_reader.hpp:805 `geometry_unsupported`, v0.2.13 = v0.2.14) wants 19 fields and the RMS epsilon
  equal to the engine's header: layers, n_embd, the GDN, attention, indexer and hyper-connection fields, and n_ff. Only
  the expert count, the experts per token and the vocabulary are read at load.
- A real model that differs in any other field needs its own engine: `tools/q4geo_synth.py --from-gguf <shard 1>
  --header H.hpp`, then work/r23/build-port0213.sh `geofile` under nogap-run (a desk / CPU step, Karl's go).
- The intake verdict in the HF watch's alert (work/qwen4-kit/intake_hook.py -> tools/qwen4_intake.py) names the case
  and the fields that block.

## 3. Per-model checklist (fill in on release; one copy per model)

```
Model: ____________   repo@commit: ____________   publisher(s): Qwen / unsloth / ISTA   licence: ______
Open weights: yes / gated / no            first seen: ____ (HF watch alert / NOTES.md line)
Architecture string: ______ (qwen4exp = our engine path; else refused at gguf_reader.hpp:681)
Intake verdict: case A / B / C  + blocking fields: ____________________________

Total parameters: ____B (backbone) + n-gram table ____B + MTP ____B        Active per token: ____B
Shape: n_embd ____  layers ____ (GDN / attention pattern ____)  experts ____  active per token ____  shared ____
       n_ff ____  hc / hc_lr ____ / ____  heads q / kv ____ / ____  vocab ____ (Flash-Next's? y/n)
Context: native ____ / extended ____ (YaRN?)        MTP / nextn in the file: y / n

Sizes (from the headers, dayone.py plan):  IQ2_XXS ____  UD-IQ3_XXS / IQ3_S ____  IQ4_XS ____  UD-Q4_K_XL ____
                                           Q6_K ____  Q8_0 ____  n-gram table ____ (placement: SSD / RAM)
Fit: fully in RAM (<= 58.0 GiB)?  ____ at ______        RAM + VRAM (<= 73.8 GiB, Karl's largest-that-fits) -> ______
     disk >= 100 GB free after the download? ____       > 60 GiB page-locked -> stressapptest first? ____
Maps to: flash_next (served engine) / q4_deep / q4_mid / q4_big / NONE -> build from its header / NOT Strata (dense)
Engine path: Strata qwen4exp / Strata other family / llama.cpp only (dayone.py dense)
Drafter: MTP in the file / separate MTP GGUF (mtp_from_gguf.py) / none
First command: dayone.py plan --repo ____ --name ____ --out results/qwen4-kit/<run>   (or: dayone.py dense ...)
```

### Filled in from what is known (11-16)

| | Qwen4-Flash | Qwen4-27B | a smaller MoE (unnamed or rumoured) | Qwen4-Plus / Max |
|---|---|---|---|---|
| open weights | not stated (Flash-Next precedent: yes) | reported yes | "smaller models ... open source" (official, plural) | Max closed (confirmed); Plus not stated |
| architecture | expected qwen4exp (Flash-Next is "the Qwen4 architecture" preview) | not stated; dense on the 3.8 precedent | ? | - |
| total / active | unknown | ~27B / 27B if dense | unknown (a rumoured "35B-A3B") | Max: 2.4T / 71B |
| experts / active | unknown | dense: none | q4_lite guess 256 / 8 | - |
| context | unknown | unknown | unknown | Max: 1M |
| sizes | Flash-Next-like: IQ3_S ~51 GiB, Q4 ~72 GiB (+ n-gram ~29 GB) | Q4 ~15 GiB, Q6 ~21, Q8_0 ~27 | q4_lite-like: Q4 ~20 GiB, Q8_0 ~35 | - |
| fully in RAM | yes at IQ3_S if Flash-Next-sized; no if q4_big-sized | yes, every quant | yes, every quant | - |
| maps to | flash_next if unchanged; q4_deep / q4_mid only if the guess is exact; q4_big would not fit | none (no dense qwen4exp engine; dayone.py dense: llama.cpp, the 5080 alone at Q3 / Q4 or the two-card split) | none: we have no q4_lite engine (build from its header) | - |

## 4. Which one first

**Qwen4-Flash, if its weights are open on day one.**
- It is the only candidate that runs on our Strata path with the expert tiers. The whole kit is built for it: dayone.py
  plan / precheck / fit, q4_rules gates, the HF watch's auto plan, the drafter fallback and the config template from
  P028x.
- It is the daily's successor: same lineage, template and tool format, and the 6-10B active class where our 40-60 tok/s
  target was measured.
- At a Flash-Next-like size it fits the way the daily does today (IQ3_S fully in RAM, Q4 in RAM + VRAM).
- The risk: a wider or deeper Flash (q4_big-sized) does not fit at any useful quant. Then the next candidate moves up.

**If the 27B comes first (the most-reported open tier), or Flash stays closed:**
- Set the 27B up only as the kit's dense path: dayone.py's header check, then `dense` (llama.cpp, a quality reference
  and a fast fallback, small download).
- It is not a Strata daily candidate on this PC: the qwen4exp engine is MoE-only, and Strata's dense path (the split
  engine) cannot start on our mismatched cards.

**A small MoE (q4_lite-like, ~35B-A3B), if one is released, is the fastest Strata candidate.**
- It fits fully in RAM even at Q8_0, with ~3B active.
- It needs an engine of its own first: we compiled q4_mid / q4_big / q4_deep, not q4_lite. A q4_lite build of
  r23-port0213 now (CPU, under nogap-run, ~0.22 GB for the engine) would only help if the real model matches upstream's
  guess exactly, so build from the real header on the day instead (Karl's go).

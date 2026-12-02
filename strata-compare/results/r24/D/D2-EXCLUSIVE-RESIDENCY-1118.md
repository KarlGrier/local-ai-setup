# D2: exclusive residency for the helper GPU's fixed experts (desk study, 2026-11-18)

Desk only. Nothing was built, and nothing ran on a GPU. The daily engine was **not running** during the study
(`pgrep -x strata-host` empty at 07:0x-07:21; both cards at 15 MiB used). So there is **no /proc/PID reading** of it.
The memory figures come from the code, the daily's own start-up log, an offline count, and one older measurement.

Labels used below:
- **[code]** read in the source;
- **[log]** printed by the daily engine at its last start;
- **[measured today]** read-only /proc/meminfo or nvidia-smi;
- **[past]** an earlier measurement in Karl's records;
- **[computed]** counted offline from the profile and the pack layout (exact, no estimate);
- **[estimate]** my judgement, with a range.

## The answer in short

1. **The helper's set is fixed for the whole session** in P028x. It is chosen once at start-up from the expert
   profile. Nothing in P028x changes it later. The one thing that could, the helper's own adaptive tier, needs
   `--remote-expert-opt`, and P028x does not pass it. **[code]**
2. **It holds 3,300 experts = 6.205 GiB (6.66 GB)**, 13.3 % of the 46.84 GiB of experts. **[computed, matches the log's
   6.21 GiB]** The members shift a little from one start to the next, because they are "the next 3,300 after CUDA0's".
   CUDA0's size varied from 4,236 to 4,585 slots over the 152 starts in the log. **[log]**
3. **The host copies are one anonymous, page-locked RAM arena** of 46.84 GiB, registered with CUDA as **one** range,
   with transparent huge pages requested. They are not mmap'd file pages. **[code + log]** So the 6.2 GiB is real,
   locked RAM, and dropping it would raise MemAvailable by about that much. But it cannot be handed back piece by
   piece without care (sections 3 and 5).
4. **Decode never reads those host bytes today.** The **prompt path does**: on every prompt chunk, every expert the
   5080 does not hold streams from the arena to the 5080, helper experts included. Small chunks also hand some of them
   to the CPU. The start-up fill of the helper reads them too. An opt-in switch already exists that takes them from the
   4060 Ti's VRAM instead (`STRATA_PREFILL_HELPER_SOURCE`). In round 19 it cost **+0.2 to +2.2 % time to first token**.
   **[code + past]**
5. **RAM freed:** 6.2 GiB with a careful design. Range: **1.0 to 6.2 GiB**. A naive in-place release inside the
   huge-page arena frees only 1.0 GiB. **[computed]** For Qwen4 this is **headroom only**: it would let an expert set
   up to about 58 + 6.2 = **64 GiB** stay in today's arena mode (with ADAPT_FETCH) instead of 58 GiB. The Qwen4 sizes in
   the kit are guesses, so I give no fit verdict.
6. **Decode effect today: about 0 %.** Possible second-order gain from more page cache: 0 to +1 %, not measured.
   **[estimate]**
7. **Effort for a minimal opt-in version** (fixed helper experts only): about 370-650 lines, 3-5 desk days, then 2
   gaps. About **1-1.5 weeks** in all, the low end of Pro's 1-3 weeks. **[estimate]**

## 1. Sources

- **Code:** `strata-r24fe` at d95b5532a. It is the daily's source (`r23-adaptfetch` f381bfdf5,
  engine-r23afetch) plus 18 commits.
  - `remote_experts.cpp/.hpp`, `remote_expert_opt.cu`, `expert_cache.cpp`, `pinned.cu` and `prefill.cpp` are
    byte-identical to the daily's source (git diff empty).
  - `generate.cpp` and `expert_source.cpp` carry r24 diagnostics only (traces and counters, no decision changes). Their
    line numbers below are r24fe's, a few lines off the daily's.
- **Log:** `logs/engine-P028x.log`. The last start is at 2026-11-18 00:45:22, lines 281202-281251. The file holds 152
  starts.
- **Offline count:** `work/day-1118/phaseD/D2/helper_set_bytes.py`. It reads `expert-profile.bin` and the pack's
  `native_experts.txt` and repeats the start-up selection. Outputs: `helper_set_bytes.out`, `helper_set_by_cuda0.out`,
  `cuda0_lend_split.out`.

## 2. Q1: is the helper's cache fixed?

**Yes, for the session.** What the code does:

- **One fill at start-up.** `RemoteExperts` is "a static, profile-filled expert tier on another CUDA device"
  (`remote_experts.hpp:18-19`).
  - `open()` walks the ranked list. It takes each pair that CUDA0 does not hold, until the slot count is reached
    (`remote_experts.cpp:160-171`).
  - It fills each slot once from `source.blob()`, the RAM arena (`:191-199`), and checks the first slot (`:201-205`).
  - The ranked list is the profile itself (`generate.cpp:7627`). The extension with unranked pairs applies only to
    `auto` or to more than one helper (`:7633-7648`), and P028x has neither.
  - `open()` is called once (`generate.cpp:7693`). Nothing reopens or refills it later. The prompt path's slot loan
    covers CUDA0 and layer-split stages only (`pf_parts`, `generate.cpp:9512-9514`).
- **The only runtime mutator is off.** `RemoteExpertOpt::adapt` swaps experts into the helper
  (`remote_expert_opt.cu:141-204`, called at `generate.cpp:11766`). It exists only with `--remote-expert-opt`
  (`generate.cpp:7619`). P028x does not pass that flag.
- **ADAPT_FETCH admits into CUDA0 only.**
  - The slots it writes are CUDA0's (`expert_source.cpp:5085-5089`).
  - It never picks an expert the helper holds. Helper experts do not count as misses (`:4925-4926`). They are left out
    of the PCIe picks (`:4982-4983`) and out of the admissions (`:5068-5069`, "r23: never an expert a helper holds").
- **CUDA0's own adaptive tier** leaves helper experts out of its candidates. This holds only with
  `STRATA_DISJOINT_ADAPT=1` (`generate.cpp:7730-7735`, `:11780`), which P028x sets.
- **Across restarts the members move.** The helper takes "the next 3,300 after CUDA0's set". CUDA0 is auto-sized from
  free VRAM. In the log, CUDA0 had 4,236 / 4,464 / 4,466 / 4,583 / 4,585 slots. The helper always printed "3300
  additional experts, 6.21 GiB" (152 of 152 starts). **[log]**

**How many and how big** (CUDA0 = the profile's first 4,466 pairs, as in the last start). **[computed]**

| item | value |
|---|---|
| helper experts | 3,300 of 24,576 (13.43 %) |
| helper bytes | 6,663,014,400 B = **6.205 GiB = 6.66 GB** (13.25 % of the arena). The log says 6.21 GiB. |
| the same for the other CUDA0 sizes in the log | 6.205-6.212 GiB |
| spread | 32 to 137 experts per layer, in 2,794 runs of adjacent expert ids |
| CUDA0 check | the first 4,466 pairs = 8.520 GiB, and the log says 8.52 GiB. The model of the selection is right. |

The 4060 Ti had 7.56 GiB free before the arena was registered (log 281204). P028x fixes the count at 3,300 slots
rather than `auto`.

## 3. Q2: where do the host copies live?

**[code]**

- **Arena mode.** P028x has no `--mmap-experts` or `--resident-*` flag. So the source is `ArenaExpertSource`
  (`generate.cpp:6650-6793`).
- **One anonymous mapping.** `PinnedArena` first tries `MAP_HUGETLB`. That fails here (vm.nr_hugepages=0). It then
  makes one `MAP_PRIVATE|MAP_ANONYMOUS` mapping, aligned to 2 MiB, with `MADV_HUGEPAGE` (`pinned.cu:242-317`).
- **One registration.** It is registered with `cudaHostRegister(PORTABLE|MAPPED)` as **a single range**, before any
  page is touched (`pinned.cu:418-450`). On Linux the whole arena is pinned (`generate.cpp:6655-6657`).
- **Size.** 46.84 GiB plus one spare blob, i.e. 23,983 pages of 2 MiB.
- **Loaded from the GGUF.** The pack has no experts.bin. The load reads the GGUF shard through the file cache
  (`expert_source.cpp:6139-6171`).
- **The start-up log says all of this** (lines 281217-281219): "read through the file cache (buffered)",
  "cudaHostRegister PORTABLE ok; MAP_HUGETLB unavailable (needed 23983 2 MiB pages, vm.nr_hugepages=0); transparent huge
  pages requested", "loaded 46.84 GiB". **[log]**

**How much of the RSS is experts:**

- **[past]** On 10-16, with C\*18 (same model, same arena, same 3,300-slot helper), VmRSS right after the load was
  52,376,748 kB = 49.95 GiB (`logs/r21/res-F-c18-b.log:14`). So the arena was about **94 % of RSS**.
- Other host memory named in today's log: K/V streaming 3.09 GiB pinned (281212), the token embedding 322 MiB, and the
  chat cache up to 12 GiB (`--chat-cache-mib 12288`, filled as conversations are parked).
- **[past]** Round 18 measured the arena's huge-page share at **0.920** of RSS (`REPORT.md:5501`).
- That record's VmPin and VmLck read 0 even though the arena is locked. NVIDIA's registration does not show there. To
  see the effect, read RssAnon, AnonHugePages and MemAvailable, not VmPin.

**What could actually go back to the OS:**

- **The helper's 6.2 GiB in the arena.**
  - It is locked anonymous memory. Freeing it raises MemAvailable by about that much.
  - It cannot be freed in place by a simple `madvise`. The whole arena is one CUDA registration, and CUDA cannot
    unregister part of a range. Dropping pages that are still pinned frees nothing. Worse, a later CPU read of them
    would see zero-filled pages: silent wrong output.
  - The huge pages are a second problem. The helper's experts are about 2 MB each and scattered (2,794 runs). Only
    **1.045 GiB** of whole 2 MiB pages lie fully inside them. **[computed]** The rest shares a huge page with a
    neighbour that stays.
- **The page-cache copy of the GGUF.** The load leaves clean, evictable file pages. They are not in RSS, they count as
  available already, and this change does not touch them.

## 4. Q3: every path that reads a helper expert's host bytes after start-up

"Today" means P028x as served.

| path | reads the helper's host bytes today? | where | if the host copy is gone | what it takes |
|---|---|---|---|---|
| **prompt chunk >= 1,792 tokens** (every expert streams) | **yes, every chunk**: every expert CUDA0 does not hold streams from the arena to the 5080 | `prefill.cpp:3428-3452` (DMA from the pinned arena), ring sizing by pinned share | the prompt cannot run | take them from the 4060 Ti's VRAM: `STRATA_PREFILL_HELPER_SOURCE=1` exists (`generate.cpp:9398-9414`, `remote_experts.cpp:394-494`). It marks them "transient" and copies them from the helper's VRAM into the stager's buffer (`remote_experts.hpp:138-156`). |
| **prompt chunk < 1,792 tokens**, staged | yes, for routed ones | `prefill.cpp:5126-5180` | same | same switch |
| **prompt CPU share** (`STRATA_PREFILL_CPU_SHARE=0.4`) | **yes**: only CUDA0-resident experts are left out of its candidates, so the CPU reads helper experts straight from the arena | `prefill.cpp:4486-4513` | wrong or no result | with the switch, helper experts are not candidates (not pinned, transient), so the GPU takes them. Speed effect on short prompts not measured. Outputs change at rounding level (CPU vs GPU math for those experts). |
| **vision prompts** | as the prompt rows above | the image tokens go through the same prompt path; strata-vision is a separate CPU process with its own GGUF mapping | as above | as above |
| **helper fill at start-up** | yes (once) | `remote_experts.cpp:191-205` | the helper cannot be filled | fill those experts from the GGUF (a file source on the shards, as `--mmap-experts` does at `generate.cpp:6549-6560`), or fill before the release |
| **helper read error in the prompt path** | yes (fallback) | `remote_experts.cpp:442-444`, `:489-493`: falls back to the arena | silent zero or crash | fall back to the GGUF file, or stop with an error |
| `--remote-expert-opt` helper tier | yes (its swaps read `source.blob`) | `remote_expert_opt.cu:186-190` | broken swaps | not in P028x: the mode must refuse it |
| **CUDA0 adaptive tier** promoting a helper expert | no, only because `STRATA_DISJOINT_ADAPT=1` | `generate.cpp:7730-7735`, `:11780` | an adapt copy from missing bytes | the mode must require DISJOINT_ADAPT=1 |
| ADAPT_FETCH PCIe share and admissions | no | `expert_source.cpp:4925-4926`, `:4982-4983`, `:5007-5008`, `:5068-5069` | nothing | nothing |
| **decode CPU pool**, verify windows | no: rows the helper claims become kind 2 and the CPU skips them | `expert_source.cpp:5143-5150`, `:5261-5271` | nothing | nothing |
| decode, helper launch or finish fails | no CPU fallback today: the window fails | `expert_source.cpp:5146-5147`, `:5379-5380` | unchanged | nothing |
| **one-token dispatch** | does not read the bytes, but calls `src->blob()` for every routed expert **before** checking ownership | `expert_source.cpp:4764-4775` | if `blob()` returns null for removed experts, it fails | move the call after the ownership checks (a few lines) |
| `STRATA_ADAPT_FETCH_VERIFY` | no: it reads back admitted CUDA0 slots against host bytes and reports any helper-held one | `generate.cpp:17424-17440` | nothing while the caches stay disjoint | nothing |
| `STRATA_ADAPT_CHECKRES` | no: residency tables only | `generate.cpp:11669-11678` | nothing | nothing |
| `STRATA_VERIFY_COMPLEMENT` | no: CUDA0 slots only | `generate.cpp:7392-7410` | nothing | nothing |
| KV / chat cache park and restore | no: KV and state arrays only | `generate.cpp:13990-14010` | nothing | nothing |
| lent-slot refills after a prompt | no: CUDA0's slots only | `generate.cpp:15597`, `:18780` | nothing, unless CUDA0 ever holds a helper expert | keep the two sets disjoint |
| CUDA0 cache reopened smaller at start | no: CUDA0 only | `generate.cpp:7203-7216` | nothing | CUDA0's fill must skip the helper set (section 6) |
| engine restart after an error | the new start fills everything again | - | the start reads those experts from the GGUF (page cache or SSD) | covered by the fill-from-file item |

So decode is clean. The prompt path and the start-up fill are the two real users. The prompt one has a ready
opt-in replacement.

## 5. Q4: the RAM freed

**[computed]** The helper's host bytes: **6.205 GiB (6.66 GB)**. It depends on the method:

| method | RAM freed | note |
|---|---|---|
| leave them out of the arena (compacted layout: no bytes for them at all) | **6.205 GiB** | the arena stays one registration and keeps its huge pages |
| keep the layout, never touch them, make the holes separate mappings | about 6.2 GiB | about 2,800 extra mappings; the neighbours of each hole lose huge pages, a small CPU-pool risk |
| load everything, then unregister, release in place and re-register | 6.198 GiB at 4 KiB granularity, but only **1.045 GiB** if the huge pages are not split | start-up peak unchanged, so **no capacity gain**; messy |

The realistic target is **6.2 GiB**. The range is 1.0-6.2 GiB, depending on the method.

**What it means for Qwen4** (`results/qwen4-kit/DAYONE-SMALLER-MODELS-1116.md`). The sizes there are guesses (the
"q4\_\*" shapes are upstream's guesses), so this is **headroom only, no fit verdict**.

- **The kit's room:** RAM tier 58.0 GiB, RAM + VRAM room 73.8 GiB (`:65-66`).
- **Today's arena mode needs all experts in RAM.** Its ceiling is the RAM tier, 58.0 GiB of experts. With D2 it would
  be about **58.0 + 6.2 = 64.2 GiB** at 3,300 slots, or about 65 GiB if the helper used its whole 7.06 GiB.
- **Above the RAM tier the kit already plans the resident RAM mode** (`--resident-budget-gib`, `day1.py:1386-1387`,
  `dayone.py:652-665`). That mode already leaves every GPU-held expert out of RAM, helpers included
  (`generate.cpp:9105-9128`). **But it turns ADAPT_FETCH off** ("the resident RAM mode", `generate.cpp:11334`).
  ADAPT_FETCH=2 was worth +12.7 % decode at adoption (`results/r23/adaptfetch/OWNER-EXCEPTION-1109.md:19`).
- **So D2's capacity value is narrow.** It keeps the arena and ADAPT_FETCH for a Qwen4 whose experts land between
  about 58 and 64 GiB. Below 58 GiB the arena fits anyway. Above 64 GiB the resident mode is needed either way.
- **The bytes, not the count, carry over.** A wider Qwen4 has bigger experts, so the helper holds fewer of them, but
  the saving in GiB stays about the same (its VRAM room).

## 6. Q5: decode effect, risk to the daily, effort

### Decode today

**About 0 %.** No decode path reads the helper's host bytes (section 4), so removing them changes no decode work.
**[code]**

Second-order effects. **[estimate]**
- 6.2 GiB more free RAM means more page cache for the n-gram table and the GGUF: 0 to +1 %, not measured.
- If the holes split huge pages next to them: up to -0.5 %. The compacted layout avoids this.

### Prompt cost

The helper copy replaces host DMA. Round 19 measured `STRATA_PREFILL_HELPER_SOURCE=1`
(`results/r19/b4-hs-ttft.md`, `round19-summary.md:47`):

| prompt size | time to first token |
|---|---|
| 8K | +2.2 % |
| 32K | +0.9 % |
| 120K | +0.2 % |

- That was C\*17 (v0.1.42). The prompt path has become faster since, so the relative cost on P028x may be larger.
  **It needs re-measuring.**
- Prompts under 1,792 tokens, where the CPU share works, were not measured.
- The 4060 Ti sits on PCIe 4.0 x4 (nvidia-smi: width 4 of 8). Its 6.2 GiB per 16K chunk takes about 0.9 s at about
  7 GB/s, against a chunk time of about 3.9 s. **[measured today + estimate]**

### Risks to the daily

While the switch is off: none, provided the default path stays byte-identical. Check with an exact7 S0-style run.

When on:
- **Silent zeros.** A read of a released anonymous page returns zeros. The design must make any stray read fail loudly
  (no bytes, `blob()` returns null).
- **The helper set changes per start.** It must be computed each start, never stored.
- **Prompt speed.** +0.2-2.2 %, as above. This fails the per-workload prompt no-loss rule unless Karl allows it.
- **Short-prompt outputs change at rounding level** (the CPU share loses those experts). exact7 then needs a new
  reference for this mode. This is the kind of change the 11-11 outputs rule allows, but Karl decides.
- **Losing the 4060 Ti mid-session.** Today a helper failure already fails the window, and a restart rebuilds from the
  file. No new failure class.
- **Memory tools.** The fit tools and guards assume the arena holds every expert. Their RAM need would be 6.2 GiB lower
  in this mode.

### Effort: a minimal opt-in

A sketch only, no code written. The switch would be a new env, e.g. `STRATA_HELPER_EXCLUSIVE=1`: arena mode, Linux,
fixed helper only.

| part | what | where | lines (est.) |
|---|---|---|---|
| A | Choose the exclusive set X **before** the arena loads. Use CUDA0's estimated size; STRATA_PIN_BY_NEED already estimates it before the load (`generate.cpp:6667-6739`). Then make CUDA0's sized slot list and its profile fill **skip X** (`:7107-7125`, `:7330-7351`). The two caches are then disjoint whatever size CUDA0 ends up. The helper takes X exactly. | generate.cpp | 80-120 |
| B | Compacted arena: a per-expert offset table, with no bytes for X. `blob`, `blob_at` and `blob_stable` return null for X. `pinned()` and `device_alias()` go through `arena_off` (today `expert_source.cpp:6339` and `:6352` use `lay.blob_offset`). The GGUF loader skips X with a destination table, like PadMap (`expert_source.hpp:1407-1413`). | expert_source.cpp/.hpp, loader | 150-250 |
| C | Fill X on the helper from the GGUF instead of the arena (`remote_experts.cpp:191-205`). Check each filled slot, or a sample. | remote_experts.cpp, generate.cpp | 60-120 |
| D | Force the helper-aware prompt source in this mode (`generate.cpp:9408-9414`). Its error fallback for X goes to the file, not the arena (`remote_experts.cpp:442-444`, `:489-493`). The CLI path either gets the same wrapper or the mode is serve-only. | generate.cpp, remote_experts.cpp | 30-60 |
| E | Guards: refuse without DISJOINT_ADAPT=1, and refuse with `--remote-expert-opt`, `--peer-device`, a layer split, `--batch`, `--mmap-experts`/`--resident-*`, STRATA_ARENA_MMAP or STRATA_PIN_BY_NEED. Move the one-token `blob()` call (`expert_source.cpp:4764`). Check before READY that every expert is either in the arena or held by the helper, and that CUDA0 holds none of X. Print the bytes saved. | generate.cpp, expert_source.cpp | 50-100 |
| F | A CPU-only unit test of the compacted map and the loader skip | tests | 50 |

Total: about 370-650 lines, 3-5 desk days including the build under nogap-run. Then two gaps:
1. **Parity and memory:** decode outputs, long prompts bit-identical to P028x, short prompts at rounding level,
   RssAnon and MemAvailable about 6.2 GiB better.
2. **Speed:** decode screen, and first token at 1K / 2K / 8K / 32K / 120K under the prompt rule.

That is about 1-1.5 weeks in all.

### Out of scope: CUDA0's entries (Pro's "dynamic main-cache")

**[log + computed]** The case against them:
- CUDA0 lends 3,297 of its 4,466 slots (6.26 GiB) to every prompt (log 281242). Their experts stream from RAM during
  the prompt and are copied back after it, so they need host copies anyway.
- Only the 1,169 never-lent hottest ones (**2.26 GiB**) could go.
- ADAPT_FETCH turns CUDA0 over fast: "1137 admissions in 6 windows (189.50 per window)" in the last start's third
  request. Each eviction would need a copy back from VRAM.
- The resident RAM mode has such an exchange (`generate.cpp:436-470`), but only for the file tier, and ADAPT_FETCH is
  off there.

Not worth it now.

## 7. What Karl must decide

1. **Now or later.** The value is Qwen4 headroom only: about 6.2 GiB, and it matters only if Qwen4's experts land
   between about 58 and 64 GiB. Decode today gains about 0 %. Parking it until Qwen4's real size is known is a fair
   choice.
2. **The prompt rule.** The only ready replacement for the host copies on the prompt path cost +0.2-2.2 % time to first
   token in round 19. That fails the per-workload prompt no-loss rule unless you grant an exception. The alternative,
   computing the helper's prompt rows on the 4060 Ti, is weeks of work.
3. **Short-prompt outputs.** They would change at rounding level in this mode (the CPU share changes), so exact7 needs
   a new reference for it.
4. **A cheap first step, if you want one.** One short gap with P028x + `STRATA_PREFILL_HELPER_SOURCE=1` (an env switch,
   no code) would measure today's prompt cost and output effect before any code is written. It needs your OK and a
   slot on the gap schedule (a GPU gap).

## Files

- `/home/USER/ai-speed-testing/strata-compare/work/day-1118/phaseD/D2/helper_set_bytes.py` (the offline count)
- `.../D2/helper_set_bytes.out`, `.../D2/helper_set_by_cuda0.out`, `.../D2/cuda0_lend_split.out` (its outputs)
- `.../D2/proc-readings-1118.txt` (today's read-only /proc/meminfo, THP settings and nvidia-smi; the engine was not
  running)

# Desk A0 (round r24, engine-speed 1111): what the served daily actually runs

2026-11-13, desk only (no GPU, no engine start). Source read at **f381bfdf5** (branch r23-adaptfetch = v0.2.8 + 31, the
served engine-r23afetch, sha256 153ce47d3ef0...), from the clean worktree strata-r23afetch or `git show f381bfdf5:path`.
"gen" = src/program/generate.cpp, "verify" = src/core/verify.cpp, "es" = src/core/expert_source.cpp, "es.hpp" =
include/strata/core/expert_source.hpp, "fgr" = src/kernels/cuda/fused_gr.cu, "mmvq" = src/kernels/cuda/native_mmvq.cu,
"mtp" = src/core/mtp.cpp, "pool" = src/kernels/cpu/pool.cpp. Line numbers are at f381bfdf5.

**Served form** (configs/P028x.json + its env, read 11-13): --spec 7, --spec-min-p 0.5, suffix drafting at its default
(--suffix-draft 3, gen:860), no --pcie-frac (so the start-up probe + PcieAuto: "--pcie-frac auto"), no --pcie-mode
(auto), --expert-cache-device1 3300 (the 4060 Ti helper), no --spec-split, no --pool-*/--host-core/--aux-cpus;
env STRATA_SPEC_EXACT=1, STRATA_COST_GATE (r12 table, `theta 3` = steps 1-3), STRATA_DRAFT_CUM=1, STRATA_GR_FORK=1,
STRATA_GR_V3=1, STRATA_MMVQ_IL=1 + _ROWS table, STRATA_ADAPT_FETCH=2, STRATA_DISJOINT_ADAPT=1, STRATA_ADAPT_ASYNC=0,
STRATA_HC_UPMIX=1, STRATA_DEFAULTS=026. Neither STRATA_QIL, STRATA_HC_PERSIST, STRATA_PCIE_MIN1, STRATA_PCIE_BALANCE nor
STRATA_SPEC_COST is set. Served engine log (logs/engine-P028x.log, last start 11-11 22:43) was read for start-up lines only.

Three helpers (forks of this desk session) did Q4/Q9, Q7/Q8/X3 and Q11; their key claims were spot-checked against the
source before going in here.

## 0. Corrections to the inputs (settled from source)

| claim (where) | at f381bfdf5 |
|---|---|
| "--spec 7: up to 7 MTP drafts per window (window up to 8)" (profile pack s.3) | **Off by one.** With suffix drafting on, gen:3778-3780 sets mtp_max_t = 7 and S = 8; S_mtp = 7 and `mtp.set_max_drafts(6)` (gen:12404-12406). MTP windows hold <= 7 rows = **<= 6 MTP drafts**; only lookup windows reach 8 rows / 7 drafts (`sfx.propose(S - 1)`, gen:16980). |
| "STRATA_SPEC_DEPTH counts positions 1-5" (pack, Pro) | The counters already cover every depth (`dp_tested[8]`, `dp_ok[8]`, gen:16246, 17269-17270); only the print stopped at 5 (gen:17948-17952). Fixed in r24-diag (section 3). They count **MTP windows only** (not lookup, not the first window), so on the served form depth 7 is always 0/0. |
| "the planner takes the last qualifying misses in routing order" (Astra) vs "already the most-routed misses, excluding helper-held" (Pro) | **Pro is right for the daily.** Astra describes the fetch-off path (base v0.2.8, or a layer where fetch cannot act). See Q10. |
| "PCIE_BALANCE is covered by --pcie-frac auto" (Fable xhigh) | **No.** PcieAuto re-prices one global share at most 3 times per process (gen:2385-2400); BALANCE picks every layer's count from fitted CPU/GPU costs every window (es.hpp:488-499). Different mechanism; it would engage on the served form (Q3). |
| "STRATA_GR_R2 is not in the code at your version" (local report) | **Right.** Absent at f381bfdf5 (Q6). |
| "STRATA_PCIE_START: v0.2.10 default" (pack) | Right, and therefore **absent** from the served v0.2.8 base (Q5). |
| "Unknown: whether pool workers spin or sleep, drafts sampled or argmax, how misses are ordered, whether SIDE_MIXER covers the side stream" (Fable xhigh) | Spin 20 ms then futex sleep (Q7); sampled for T > 0, argmax for greedy (Q9); by routing count with fetch on (Q10); the shared expert already runs on its own stream by default on CUDA (`STRATA_SH_STREAM`, verify:339-348, used at 2068) and SIDE_MIXER=2 covers the mixer's input-only work - both on. |
| "pin and spin the CPU expert pool" (Fable xhigh #7) | Already done: one pinned worker per physical core, spinning between layers (Q7). |

## 1. Answers

### Q1. STRATA_QIL - reachable only by forcing, only on the 5080, only in 2-4-row windows
- Dispatch, verify:1512-1525 (`quant_in`): `qil = STRATA_QIL set ? (value != 0) : device_is_sm75()`; it runs
  `native_quantize_q8_1_il` (q8_1 blocks + their interleaved copy in one launch) only if `qil && n >= 2 && n <= 4 &&
  g_mmvq_il()`. Otherwise `native_quantize_q8_1` and, in `mm()`, a separate `native_q8_1_interleave` before the first
  IL-supported projection (verify:1526-1537). The kernel itself refuses other widths (mmvq:3568-3570).
- **Turing default:** `device_is_sm75()` (verify:397-412) is true only on a Turing card with STRATA_SM75_PERF=1. The
  5080 (12.0) and 4060 Ti (8.9) both get **off** by default. **Forcing:** STRATA_QIL=1 (any CUDA card; not HIP).
- `n` = the group's rows = **the whole window T**: G = 2 only with --spec-split (verify:1250, 1268; `split_` default
  false, verify.hpp:688; gen:792), which the served form does not set.
- MMVQ_IL itself: `STRATA_MMVQ_IL` unset or not '0' = on (verify:173); IL kernels exist for types 23/12/13/14/11 at
  1..8 columns (mmvq:3930-3933), but 5-8 columns only with STRATA_MMVQ_IL_WIDE (mmvq:3841-3851: off), 1 column reads the
  plain q8_1 (no interleave). The 5080 (84 SMs) uses its own table key 1201 (mmvq:3866-3871), overridden for widths 2-4
  by our STRATA_MMVQ_IL_ROWS (mmvq:3795-3822, 3852-3853).
- Call sites (each saves one launch when QIL fires and an IL projection follows): GDN mixer input (verify:1567), GDN
  ssm_out input (1674, no QFUSE), QSA mixer input (1722), QSA output input (2052).
- **Reachable with the served config:** yes with STRATA_QIL=1, **on the 5080's verifier only** (the 4060 Ti only
  computes routed experts; it runs no verifier dense layers), **in windows of 2, 3 or 4 rows only** (mean T 4.40, so a
  part of the windows; the width histogram is missing - A1). Not at T = 1 or T = 5-8. Contract: the same bytes (byte
  equality); if a width-2-4 window's projection is not IL in the table, QIL writes an interleave nobody reads (small).

### Q2. STRATA_HC_PERSIST vs GR_FORK - persist would run first and replace the fork on the per-layer reads
- Served path: every verifier hyper-connection read goes through `fused_gr_read_multi` -> `fused_gr_read_multi_slice`,
  whose first non-Q8 branch is **GR_FORK** (`fk::launch_fork`, fgr:2634-2643; GR_V3 below it is masked, fgr:2645ff).
  The fork's down runs in launches of <= 4 tokens, its up at 1-8 (fgr:2570-2592). Widths 1-8.
- Per layer the verifier reads twice (`gr_read_group(0, ...)` attention half, verify:1501; `gr_read_group(1, ...)` FFN
  half, verify:2060): 96 reads per window. Inside `gr_read_group`, **`fused_gr_read_persist(fa, n, cs)` is called before
  the fork** (verify:1494, then 1496-1499).
- `fused_gr_read_persist` (fgr:3515-3527) runs when STRATA_HC_PERSIST != 0 (fgr:3367-3370), `n_tok <= max_t` from its
  start-up check, and the read is not Q8 (HC_Q8) or QFUSE - none of which the served form uses. CUDA is compiled in
  (fgr:3042, `#if __HIPCC__ || __CUDACC__`; clock64 timeouts for CUDA, fgr:3356-3361); the "(HIP)" in the comments is
  stale. Init once per verifier device (verify:790 -> fgr:3372-3513): 32-lane warps, workspace, then a random-weights
  check against the default read for T = 1..8, a barrier timeout = "not resident"; prints `strata hc: CUDA0:
  STRATA_HC_PERSIST=1: ... up to N tokens` or an "is off here" reason. 80 blocks on the 5080's 84 SMs should be resident.
- **So HC_PERSIST=1 would take effect, not be masked; it masks GR_FORK on the 96 per-layer reads at widths 1..max_t
  (expected 8).** The final output-HC read keeps the fork (verify:2432-2465 call `fused_gr_read_multi` directly).
- Contract: another summation order than the fork (fgr:3047-3049) = rounding-level, long-context checks. Two
  untested-combination notes (code reading, unconfirmed): (a) with GR_FORK=1 the init check's "default read" reference
  IS the fork read, run on a fresh `cudaMalloc` scratch (`dxn`, fgr:3429) that is not zeroed, while the fork expects
  zeroed counters (fgr:2343-2344, 2468); upstream never ran this pair. If the start line says "the check failed", suspect
  the reference before the kernel. (b) HC_PERSIST drops the fork's profile stamps 27/30 (VERIFY_PROFILE tables differ).
- Qwen4 note: the persist kernel is compiled for this file's geometry too (fgr:3067 constants from N/HC/LR); check its
  guard on the v0.2.13 port before putting it on the day-one list.

### Q3. STRATA_PCIE_MIN1 and STRATA_PCIE_BALANCE - both reachable on the served form
- Count: `pcie_ok = (pcie_num > 0 || pcie_model.on) && src->pcie_layer(l)`; `m = pcie_model.pick(nmiss, (nmiss *
  pcie_num) >> 8)` (es:4940-4942). `nmiss` = distinct misses that are not resident, not peer-held and **not
  helper-held** (es:4905-4915). The arena is pinned, so every layer is a PCIe layer (es:4680-4684, 6259-6262).
- **MIN1** (es:4943-4947): `if (env && pcie_ok && m < 1 && nmiss >= 2) m = 1`. Read once. At today's share 0.40-0.45
  (pcie_num 102-115): nmiss 2 -> 204-230 >> 8 = 0, nmiss 3 -> 306-345 >> 8 = 1. So **MIN1 changes exactly the
  layer-windows with 2 qualifying misses** (1 miss never). With fetch on, that one pick is the more-routed of the two and
  `fetch_on = m > 0 && fetch_can(l)` (es:4954) makes it an admission candidate too: MIN1 also raises admissions. Its
  comment's "the last in routing order" is the fetch-off rule. No counter or log line exists.
- **BALANCE**: `pcie_balance()` = no --pcie-frac given, native pack, no layer split (`multi_gpu` = split devices,
  gen:3600; the helper is not one), no --batch, env "1" (gen:4232-4239). Serve hooks it when n_stages == 1
  (gen:10191) -> `bal_->on = true` with mapped per-(layer, group) stamps (verify:919-928); every window the stamps feed
  the fits (verify:3377, 3493-3504). `pick()` (es.hpp:488-499): once `ready()` (ncpu >= 8 && ngpu_p >= 4, es.hpp:485)
  it minimises max(GPU g0 + g k, CPU a + c (nmiss - k) + d k) over k (the d k term is the DRAM contention of PCIe on the
  pool), and **every 64th layer with a miss moves one expert to the other side** (exploration). A request that sets its
  own share pauses it (gen:16010). **Active with the served config: yes.** PcieAuto keeps running beside it (it sets
  `pcie_num`, which is BALANCE's fallback count before `ready()` and the `pcie_num > 0` condition of `fetch_can`).
- Consequences for A3: BALANCE makes the per-layer count timing-fitted (and exploratory), so placement and admissions are
  run-dependent: free-running test only. It does not model the helper. Upstream's own note at gen:4232-4235: on a
  9950X3D with 16 workers "12.2 either way". **Serve prints nothing when BALANCE engages** (the "pcie model" line is
  CLI-only, gen:19247-19252): add a start/request line (section 4) or the arm cannot prove it ran.
- PCIe mode on the daily: `--pcie-mode auto` (gen:768) -> `set_pcie_mode(2)` (gen:10270) = "a copy kernel stages it
  inside the graph" (es.hpp:401-404; verify:2294): SM reads of the mapped pinned arena, not the copy engine. With fetch,
  `dst2` sends that same copy into the admitted slot (no extra PCIe bytes).

### Q4. STRATA_SPEC_COST - would change the window and is incoherent on top of COST_GATE + DRAFT_CUM
- What: upstream 0.2.7's cost-aware MTP window (draft_policy.hpp:78-92, draft_policy.cpp:236-261): expected tokens of
  width j from learned acceptance per probability bucket, divided by measured round time per width (EMA per context
  bucket <6K/<24K/longer), probes unmeasured widths; `set_robust(true)` (gen:12415) also changes the lookup policy's cost
  averaging. In serve its table starts cold every process (STRATA_SPEC_COST_TABLE seeding is CLI only, gen:18790-18805).
- Precedence in the served loop: **window size: SPEC_COST wins** - `if (use_mtp && spec_cost && !first_window) T =
  clamp(chain_rows, 1, S_mtp)` (gen:16966-16967) comes before the DRAFT_CUM / cost-gate branch (16968-16974). **Chain
  stop: DRAFT_CUM wins** - mtp:1792 returns `draft_cum_keep` first, the cost gate decides steps 1-3 next (1794-1795),
  and the SPEC_COST rule (`chain_rule_`) is asked only when both are off or past the gate (1793).
- So SPEC_COST=1 alone on the served env: the window follows `chain_rows`, which is updated only by rare full-chain
  calls and never reset at idx 0 (draft_policy.cpp:238-241); where it exceeds the drafts made, the window verifies filler
  rows (mtp:1843 zeroes unmade drafts) against stale q lists (written only by steps that ran, mtp:1279-1281; n_mtp =
  T-1, gen:17244). That is a **possible distribution error, not just speed** (code reading, not reproduced). It is not
  masked by gated_proposal (inactive, Q9). No guard forbids the combination.
- The meaningful arm is SPEC_COST=1 **with STRATA_COST_GATE and STRATA_DRAFT_CUM unset** (upstream's design), against
  the served pair; it is timing-fed (no run-to-run repeat), needs warm-up, and needs the sampled-distribution test first.
  Its own stop rule reads the raw top probability written before the draw (mtp:1277-1278), so no drawn-token bias.

### Q5. STRATA_PCIE_START - not in the served build
- `git grep STRATA_PCIE_START f381bfdf5` is empty. The served start share is `pcie_start_frac()` = 0.55 for a native
  non-NVFP4 pack on CUDA (defaults_026.hpp:35-39, gen:4193), then `pcie_frac_for_gbps(probe)` (gen:4215; >= 20 GB/s
  keeps it), then PcieAuto: first re-price after 48 windows, then every 96, at most 3 (gen:2385-2400).
- On the v0.2.13 port (strata-r23p0213 gen:12819-12842): CUDA default = a new start from the pool size (assumed
  min(65, 4 x workers) GB/s; link / (link + K r), rounded to 0.05, clamped), "the converged share is unchanged";
  `=old` restores the link-only start. Our port configs pin `"STRATA_PCIE_START": "old"` (P0213x*.json). **Startup
  share only** (the first ~48-240 windows of a process), which also moves which experts the CPU computes there.

### Q6. GR_R2 - absent at f381bfdf5
- Not in the code at all (`git grep STRATA_GR_R2 f381bfdf5 -- src include` empty): setting it does nothing on the daily.
  On the v0.2.13 port it lives in the v3 read (fgr:1600-1603, default 2; used at 3164), below `if (fk::kForkBuilt &&
  gr_fork)` which returns first (fgr:3135-3137): masked by GR_FORK at Flash-Next's shape, active only where the fork is
  compiled out (a new Qwen4 shape). Qwen4 day-one list, as the plan says.

### Q7. CPU pool: 15 pinned workers, one per physical core, host on CPU 0 computing too, spin 20 ms then sleep
- Count: `plan_pool_workers` = every physical core but the host's, the one-core reserve from 16 workers up, cap 32
  (include/strata/kernels/cpu/pool_plan.hpp:31-33, 76-122) -> **15**. Only `--pool-workers` (gen:3077) changes it;
  `--pool-cores` / STRATA_POOL_CORES (pool.hpp:116-122) changes placement. No per-card default touches it
  (nv_defaults / arch_defaults / defaults_026: nothing). The served config sets none (no args/env; server.py adds
  `--pool-cores` only from a `pool_cores` key, server.py:3231, 3265).
- Served log confirms: "CPU pool: 15 workers by default (16 physical cores, 32 logical processors ...)", "15 pool
  workers on logical processors 1,...,15, the host thread on 0 (draining too)", "participating threads: 16".
- **One worker per physical core**: the first allowed SMT sibling of each (package, core_id) (pool:440-485, 520-532),
  each pinned to one CPU with pthread_setaffinity_np (pool:920-930; pool_affinity_linux.hpp:60-66). CPUs 16-31 (SMT
  siblings) get no workers.
- **CCD placement**: the pool knows no CCD/L3 (it reads package, core_id, cpu_capacity only, pool:440-470). On this part
  CCD0 = CPUs 0-7 + 16-23 with the 96 MB L3 (V-cache), CCD1 = 8-15 + 24-31 (32 MB, the frequency CCD: higher
  amd_pstate_prefcore_ranking 206-236 vs 166-201). So: **host on CPU 0 (V-cache CCD), workers 1-7 on the V-cache CCD,
  8-15 on the frequency CCD.** `--pool-cores` can choose any layout for A4 without a code change.
- **Host thread**: pins itself to CPU 0 for the session (session.cpp:549-571, called at gen:8290), comm "strata-host";
  **it computes** (`host_works` default true, gen:6770; claims jobs in `run()`, pool:1418-1430; drains in `run_phase`,
  pool:1291). It waits for the GPU by a pure `_mm_pause` spin on the mapped layer flag (verify:3228-3229) and for the
  workers by a pure pause spin (pool:1128-1171); it never sleeps.
- **Wait policy (workers)**: spin on `_mm_pause` checking the clock every 1024 pauses, then after **20 ms** without work
  (`kSpinBeforeSleep`, pool.hpp:282) block on a condition_variable (futex) (pool:991-1024). STRATA_POOL_SPIN_US overrides
  the 20 ms (pool:748-749; a test knob). UMWAIT variants are MSVC-only. Decode layers are ~190 us apart and the draft gap
  ~2.3 ms, so **workers never sleep inside a request**; only after > 20 ms idle (between requests).
- **Other threads**: --aux-cpus is off (the log: "aux cpus: ... go to CPUs 16 (off at start ...)"). While off, every
  thread the host creates after pinning inherits CPU 0 - including the **per-adapt-round "strata-adapt" thread**
  (gen:17277-17280, every `adapt_every` = 4 verify rounds, gen:771) - and CUDA's driver threads float everywhere.
  aux_cpus.hpp:3-7 records on a 16-worker box: while the tier was busy the host was preempted 5x as often and its
  per-layer flag wait was 60-155 us instead of 8. `--aux-cpus auto` would move them to CPU 16 (the host core's SMT
  sibling), "no output of the engine depends on where a thread runs" (aux_cpus.hpp:18). Not in the tried list.
- Prompt path uses the same pool (prefill.cpp:2659).

### Q8. Power / idle state (read-only, nothing changed)
- cpufreq: driver **amd-pstate-epp**, `amd_pstate/status` = **active**, prefcore on; all 32 policies governor
  **performance**, EPP **performance**, boost 1, 624-5756 MHz; power-profiles-daemon profile "performance".
- cpuidle: driver acpi_idle, governor menu; on all CPUs **POLL, C1 (MWAIT, 1 us exit), C2 (18 us), C3 (350 us), none
  disabled**; pm_qos_resume_latency_us 0.
- /dev/cpu_dma_latency: root 0600; no holder among the /proc/*/fd this user can read (454 of 563 unreadable): **not
  provable** either way.
- THP: enabled **madvise**, defrag madvise, shmem never; khugepaged on (pages_to_scan 4096, 10 s). The arena asks
  MADV_HUGEPAGE only when half of it could come from free 2 MiB blocks at start (src/core/pinned.cu:262-316); the served
  log says "transparent huge pages requested (MADV_HUGEPAGE)"; how much is THP-backed is not logged. No hugetlb pages
  (vm.nr_hugepages 0: "MAP_HUGETLB unavailable (needed 23983 2 MiB pages)"). One NUMA node, SMT on.

### Q9. MTP drafts are SAMPLED from q (sampled requests); lookup drafts are one-hot; greedy requests are argmax
- Sampled request (T > 0; STRATA_SPEC_MIN_TEMP unset, so no threshold): `set_draft_sampling` turns coupled drafting on
  (mtp:674; spec_prob.hpp:67-73), STRATA_SPEC_EXACT=1 sets `ess_` (mtp:644-654). Each draft step (mtp:1271-1282) first
  takes the raw argmax and its probability (the gate's value and the lookup check's token), then `ess_draft_sample`: the
  request's own chain (penalties, top_k 20, top_p 0.95, min_p 0.05, temperature) on the draft head's logits, **a draw
  from that q on its own Philox proposal stream** (sampler.cu:1246-1256), with q kept as an exact 2^24-count list
  (sampler.hpp:99-105; sampler.cu:1145-1213). Draft-head subset ids map to full ids through `sub_to_id`
  (sampler.cu:1261-1269); tokens outside the 40,525-token subset have q = 0 and keep their full p in the residual
  (spec_exact.hpp:13-14).
- Verification (sampler.cu:1280-1338, from verify:3392-3395; set up by `ver.set_spec_window(..., mtp.ess_qlists(),
  T-1)`, gen:17243-17244): target p with the same transforms on the same grid; accept iff floor(u Q(x) / 2^64) < P(x)
  (= min(1, p/q)); on rejection draw from norm(max(P - Q, 0)); the bonus row from the request's stream. Standard
  token-level speculative sampling with the drafter's actual normalized proposal.
- Window length is fixed before any draw: DRAFT_CUM / cost gate read the raw top probabilities (mtp:1786-1796;
  draft_cum.hpp:27-32; gen:16968-16970); the lookup-vs-MTP choice compares with `ess_top(0)` (raw argmax, gen:16987).
- Greedy request: drafts are argmax, verification is exact match (verify:3387).
- **Lookup (suffix) drafts: point masses** - `ess_q_of` returns the full scale for the drafted id when there is no q list
  (sampler.cu:1272-1273), n_mtp = 0 for a lookup window (verify.hpp:179-181; spec_exact.hpp:15-16). The lookup chain
  is the same but off (--lookup-chain default 0, gen:866).
- `gated_proposal` is **inactive** on the daily: it needs `mtp.prob()` (STRATA_SPEC_PROB without SPEC_EXACT, mtp:619-620)
  and `gated_proposal_usable` (gen:2797-2810) refuses a helper GPU / adapt swaps / a PCIe share. The window logic runs the
  else branch (gen:16964ff): DRAFT_CUM's `draft_cum_T(dprob, S_mtp = 7, ...)` with the cost gate vetoing steps 1-3.
- **Block verification: not closed.** Drafts are sampled, so it applies to the MTP windows of sampled requests (most
  served traffic); no gain on greedy requests or lookup windows (one-hot q). Build constraints: the verify kernel judges
  rows independently (a warp per row), and the host infers the accepted length by token equality
  (`window[a+1] == outv[a]`, gen:17265-17266), valid only because the token-level residual never returns the draft; a
  block residual must keep that property or return the accepted length explicitly.

### Q10. Today's PCIe miss selector with the fetch patch: by accumulated routing count, helper-held excluded
es:4952-4970 (served form: `fetch_on` true in every PCIe layer with m > 0, because `fetch_can` holds: fetch_admit 2,
pcie_mode 2, no peer, pcie_num > 0, es:4688-4691; the serve start line confirms "STRATA_ADAPT_FETCH=2: the PCIe share
takes each layer's most-routed misses ...", gen:11258-11261):

```cpp
        // STRATA_ADAPT_FETCH: the share is the layer's most-routed misses, and the ones the tier would swap in are copied
        // into a slot as they are fetched (ExpertDispatch::fetch_admit)
        const bool fetch_on = m > 0 && d.fetch_can(d.layers);
        const float* use = d.usage.empty() ? nullptr : d.usage.data() + (size_t) d.layers * (size_t) d.n_expert;
        ...
                if (!skip_d[q] && e >= 0 && e < d.n_expert && d.host_res[...] < 0 &&
                    !(d.peer != nullptr && d.peer->has(d.layers, e)) && !helper_holds(e) && d.src->pinned(d.layers, e))
                    mq[nm++] = q;
            }
            std::stable_sort(mq, mq + nm, [&](int a, int b) { return use[ids[distinct[a]]] > use[ids[distinct[b]]]; });
            for (int j = 0; j < m && j < nm; ++j) pick[mq[j]] = true;
```

and at es:4996: `if ((fetch_on ? pick[q] : miss_rank >= nmiss - m) && fetches < P.staging_cap && fetches < 64)`.
- So: **with fetch on, the m picks are the layer's top-m misses by `usage`** (the adaptive tier's per-(layer, expert)
  routing counts, +1 per routed entry at es:4887-4889), stable (ties in routing order), excluding tail-skipped,
  resident, peer-held, helper-held and unpinned experts. **With fetch off: the last m misses in routing order**
  (`miss_rank >= nmiss - m`), Astra's description. The count m is unchanged by the fetch patch.
- What it does NOT use: this window's token multiplicity of each miss (how many of the window's rows route it), i.e. the
  CPU time actually saved; nor transfer vs CPU cost per expert. The picks are also the admission candidates (es:5038-5076:
  `use >= fetch_min` and `use >= victim's use + fetch_margin`), so any new order changes admissions and later residency.

### Q11. Instrumentation inventory (relevant to A1 / B1 / X6 / X9)

| env / flag | file:line | prints | how often | overhead / decision side effects |
|---|---|---|---|---|
| STRATA_DECODE_TIMING | gen:16265, 17429-17470 | ms/window = adapt wait + GPU-reach + host (plan/actq/jobs/CPU) + stage + commit + draft + adapt join; mean T; tok/window; per layer-window CPU experts, entries, VRAM hits, PCIe; swaps/window; GPU stages only with VERIFY_PROFILE | per request | **print only**: every counter is collected with it unset (verify:3222, 3262, 3319-3320; es:5343-5346; gen:17362-17365). It changes no decision and adds no sync, so it does not explain the 11-10 repeat break |
| STRATA_DEBUG | serve/server.py:5803, 5966 | raw text / ids per request | per request | Python only |
| STRATA_SPEC_DEPTH | gen:16246, 17269-17270, 17948 | accepted/tested per MTP depth (5 pairs; 7 in r24-diag) | per request | counters always on; MTP windows only |
| STRATA_VERIFY_PROFILE | verify:1040, 1051-1055, 1265; report 2512-2540 | GPU stage table (GDN/QSA x 33 stages) | per request (with DECODE_TIMING) | **changes dispatch**: turns off the shared-expert side-stream fork (verify:2068), ~25 stamp launches per layer (~1,200/window), a blocking copy per window (collect_profile 2930-2933): not a neutral baseline (the pack's "~2 % slow") |
| STRATA_ROUTE_STATS=1 | verify:1041-1049, 2124-2125; report 2543-2566 | distinct experts per layer by width | report CLI only (gen:19174) | in serve: a kernel per layer, no output |
| STRATA_VERIFY_TRACE | verify:305, 555-617, 1022-1029, 1266 | host-ns handshake ring (4096) + GPU breadcrumbs | dumped only on hang/timeout | breadcrumbs = mapped-host stamps (a PCIe write each) |
| STRATA_POOL_TRACE | es:4871-4874 | per layer phase lines + fflush | per layer | very heavy; hang hunting |
| --dump-routing FILE | gen:3039, 1220-1277, 7823-7835, flush 17767 | binary (layer, k, ids, weights); serve writes one record per row with zero weights; layer < 48 hard-coded | every layer of every window, rejected rows included | fwrite on the host thread per layer; no window/request/position id, accepted label, tier or residency |
| fetch line (ADAPT_FETCH > 0) | gen:17783-17787 | admissions / windows | per request | integer counters |
| STRATA_ADAPT_FETCH_VERIFY | gen:11257, 17047-17085 | read-back of admitted slots | every window with admissions | cudaDeviceSynchronize + scan: heavy, changes timing |
| PCIe share re-price (PcieAuto) | gen:2374-2406, 11204-11221 | CPU us per missed expert, GB/s, link -> pcie_frac | <= 3 per process | **timing-fed decision** (placement) |
| hit-rate / CUDA1 / KV streaming / suffix / chain / DRAFT_CUM lines | gen:17796-17809, 17959-17970, 17926-17940, 17942-17947, 17789-17793 | as named | per request | always on |
| STRATA_MTP_TOP2 | mtp:558-581; gen:17271-17274, 17953 | rejected / runner-up by depth | per request | blocking head-logit copy per draft step: heavy |
| STRATA_DRAFT_TIMING / STRATA_MTP_PROFILE / STRATA_COMMIT_TIMING | mtp:1612-1640, 832-866; verify:3666-3687 | draft / draft-graph / commit timing | every 300 rounds | event pairs / stamps in those graphs |
| STRATA_SPLIT_TIMING | gen:17917-17925 | per-stage waits (layer split) | per request | print only; not our form |
| STRATA_TRACE | gen:1617-1630, 12206, 15957, 16134-16142, 17743 | prompt phases, checkpoints | per prompt event | prompt side (B1 prompt boundaries) |
| PLE reader stats | src/kernels/ngram.cpp:715-729; ple_reader.hpp:30-44 | rows, row-cache hit %, SSD reads, p50/p99, blocked ms | **CLI only** (gen:19363) | collected always, never printed in serve |
| STRATA_DISPATCH_STATS | - | not at f381bfdf5 (v0.2.13 only) | - | - |

Other timing-fed decisions on the daily (relevant to repeatability, not instrumentation): PcieAuto (above), the
DraftPolicy cost EMA that chooses lookup vs MTP windows and lookup width (gen:17414-17419 -> draft_policy.cpp:154-159,
used at gen:16992-16996), and, with BALANCE or SPEC_COST, those too. Accounting caveats in today's decode-timing split:
"CPU" (`ms_run`, c3 -> c4) includes the helper's `finish()` sync (es:5321-5327; remote_experts.cpp:361-389), so part of
the 0.72 ms/window helper wait sits inside "CPU 8.62"; "plan" includes the helper's begin/staging/launch (es:5110); the
layer-0 PLE gather (verify:3304-3309) is counted in both `ms_host` and the step's `ms_pool` span.

## 2. Keep / drop / re-scope

| item | verdict | reason |
|---|---|---|
| A1 baseline diagnostic | **KEEP**, with the additions of section 4 | today's logs give sums only; widths, bytes, intervals, tails, PLE wait are missing. Never use VERIFY_PROFILE for the baseline (it changes dispatch) |
| A2 QIL | **KEEP, re-scoped** | off on both cards by default; STRATA_QIL=1 forces it; acts only in 2-4-row windows on the 5080 verifier (4 sites per layer); byte-equality contract; size it by A1's width histogram first (upper bound ~2 launches per layer in those windows) |
| A2 HC_PERSIST | **KEEP** | not masked: it runs before GR_FORK for the 96 per-layer reads at widths 1..max_t (the final mixer stays on the fork); rounding-level vs the fork + long-context checks; read its start line (max T, check result); untested with GR_FORK (init reference = the fork on an unzeroed scratch) |
| A3 PCIE_MIN1 | **KEEP** | active; changes only layer-windows with exactly 2 qualifying misses at today's share, and adds admissions there; count those layer-windows (B1 or a counter) |
| A3 PCIE_BALANCE | **KEEP, re-scoped** | it engages on the served form (no --pcie-frac, no layer split), replacing every layer's count once fitted, exploring every 64th layer; timing-fed placement and admissions, so free-running only; ignores the helper; upstream saw no gain on a 16-worker 9950X3D; **serve has no line proving it ran** - add one |
| A3 PLE row cache 1M -> 4M -> 8M | **KEEP** | `--ple-row-cache` (gen:3043), default 1<<20 rows of 90 B (gen:563); exact; but its hit rate and exposed wait are not printed in serve (section 4 E) |
| A4 worker count 8/12/15 + CCD | **KEEP, re-scoped** | today 15 workers on CPUs 1-15 (7 V-cache CCD + 8 frequency CCD) + the computing host on CPU 0; arms via `--pool-workers` / `--pool-cores` (no build). Add an **`--aux-cpus auto`** arm (the per-round strata-adapt thread and other host-made threads share CPU 0 with the host today; placement-only, outputs unchanged by design) |
| A4 governor / C-states | **DROP this round** (re-open only on evidence) | already performance governor + EPP performance + boost; workers spin 20 ms and the host never sleeps, so no C-state exit happens inside a request; only a request's first layers after > 20 ms idle can pay a C3 (350 us) wake - A1 tails would show it |
| A4 spin policy | **DROP unless A1 shows wake tails** | already spin-then-sleep at 20 ms (the hybrid policy); the only knob (STRATA_POOL_SPIN_US) can only make it sleep sooner |
| A4 hugetlbfs | **KEEP last, conditional** | 0 hugetlb pages today; reserving 23,983 x 2 MiB needs root (Karl's action, not a user-space change); THP is already requested; prior THP trial +0.01 % and bimodal |
| A5 SPEC_COST | **RE-SCOPE** | only as SPEC_COST=1 with COST_GATE and DRAFT_CUM unset vs the served pair; on top of the served env it is incoherent (stale `chain_rows`, filler rows with stale q: possible distribution error) - never run that form; cold per process; sampled-distribution test before speed |
| A5 PCIE_START | **DROP on the daily** | absent at f381bfdf5; v0.2.13 port only (pinned old there); a Qwen4-kit cold-start item |
| A5 GR_R2 | **DROP on the daily** | absent at f381bfdf5; on the v0.2.13 port masked by GR_FORK at this shape; Qwen4 day-one list with HC_PERSIST (check the persist kernel's shape guard there too) |
| B1 routing-trace capture | **KEEP** | extend `--dump-routing` (the only per-layer trace facility; it already flushes per request) to a v2 record (section 4 G) |
| C1 PCIe miss selection | **RE-SCOPE** | the daily already ranks misses by accumulated routing count with helper-held excluded; the remaining hypothesis is ranking by **this window's saved time** (token multiplicity x CPU row cost minus transfer) at a fixed count; the picks double as admission candidates, so the replay must carry admissions |
| Block verification | **KEEP, re-scoped** | drafts are sampled (SPEC_EXACT, T > 0): applies to sampled MTP windows (<= 6 drafts); nothing to gain on greedy requests or one-hot lookup windows; size the gain from A1's per-depth acceptance (+ p/q at verify rows, which no switch logs) before building |
| Suffix-tree drafting (exact single-path) | **KEEP** (no code fact against it) | lookup drafts are point masses today, the single-path rule fits that |
| CPU kernel work | **KEEP, conditional on A1** | unchanged |

## 3. The r24-diag patch: STRATA_SPEC_DEPTH through every depth

Branch **r24-diag** = f381bfdf5 + 1 commit (**fb31f7447**, KarlGrier, no trailer lines), worktree strata-r24diag
(`git -C strata worktree add -b r24-diag strata-r24diag f381bfdf5`). One file, `src/program/generate.cpp | 16
+++++++++++-----`: the per-request print now loops over `kVerifyNarrowT - 1` = 7 depths (`&& d < 8` keeps it inside
the arrays); same switch, same prefix `strata serve: spec depth: accepted/tested`, the first five pairs in their old
places. With the switch unset the code path is untouched (the print is the only code under it; counters were already
always on and nothing reads them). On the served form the 6th pair fills (MTP depth 6) and the 7th stays 0/0 (no MTP
window has 7 drafts; lookup windows, which can, are not counted - see section 4 A).

```diff
-            if (std::getenv("STRATA_SPEC_DEPTH") != nullptr)
-                std::fprintf(stderr, "strata serve: spec depth: accepted/tested %lld/%lld %lld/%lld %lld/%lld %lld/%lld %lld/%lld\n",
-                             (long long) dp_ok[0], (long long) dp_tested[0], (long long) dp_ok[1], (long long) dp_tested[1],
-                             (long long) dp_ok[2], (long long) dp_tested[2], (long long) dp_ok[3], (long long) dp_tested[3],
-                             (long long) dp_ok[4], (long long) dp_tested[4]);
+            // r24 (Karl 11-13): every draft depth a speculative window can hold (kVerifyNarrowT - 1 = 7), not only the
+            // first five; the first five pairs keep their places, so a parser of the old line still reads them
+            if (std::getenv("STRATA_SPEC_DEPTH") != nullptr) {
+                std::string dl;
+                char b[48];
+                for (int d = 0; d < (int) strata::kernels::kVerifyNarrowT - 1 && d < 8; ++d) {
+                    std::snprintf(b, sizeof b, " %lld/%lld", (long long) dp_ok[d], (long long) dp_tested[d]);
+                    dl += b;
+                }
+                std::fprintf(stderr, "strata serve: spec depth: accepted/tested%s\n", dl.c_str());
+            }
```

Build: results/r24/A0/build-r24diag.sh = work/r23/build-afetch.sh's recipe (Release, CUDA 13.3 nvcc,
`-DCMAKE_CUDA_ARCHITECTURES=89;120`, `-DSTRATA_GGML_DIR` = the pinned llama.cpp ggml, target strata, tests OFF, nice 19,
BUILD_JOBS 2, the same inline memory guard), absolute paths instead of a cd; run as the user unit build-r24diag through
work/r23/nogap-run.sh. Logs: results/r24/A0/logs/. Engine and test results: section 5.

## 4. A1: what is missing, and the minimal additions (proposed, not implemented)

Missing: (1) per-width window counts / ms / acceptance, MTP vs lookup separated (only the mean T is printed; DraftPolicy's
per-width costs and `accepted_hist` are CLI-only, gen:19165, 19178); (2) acceptance by depth for lookup windows (the only
windows with a 7th draft here); (3) bytes: CPU expert bytes, PCIe bytes, swap and admission bytes (only counts exist);
(4) real intervals: only sums, "CPU" includes the helper's finish, no per-layer start/end, no host-GPU alignment, PCIe
copy time only inside VERIFY_PROFILE's "waitB"; (5) pool phase tails (no per-layer p50/p99, wake latency, worker
imbalance); (6) exposed PLE wait (folded into host and pool spans; reader stats CLI-only); (7) for B1/X6: no window /
request / position ids, accepted labels, draft source, tier per entry, admission/swap events; (8) proof that BALANCE /
MIN1 / QIL engaged (no line or counter in serve).

Minimal additions (each behind a switch, per-request aggregates unless noted):
- **A. Widths and acceptance** (under STRATA_SPEC_DEPTH, no hot-path cost): per request `n[src][T]`, `ms[src][T]` (round0
  -> end, already computed at gen:17414-17419) and accepted-count histograms `acc[src][T][a]` for src = MTP / lookup /
  chained; lookup-window depth counters beside the MTP ones (`from_sfx` windows, gen:17267). One line per request.
- **B. Bytes** (integer adds in `expert_pool_dispatch_multi`): cpu_bytes += blob_bytes(l) x jobs; pcie_bytes += fetches x
  bb (es:5021-5034); admit count x bb flagged as the same transfer (dst2); swap bytes = swaps x bb in apply_pending.
  Printed under DECODE_TIMING as GB and GB/s over the matching interval and over the window.
- **C. Interval split + tails**: one more `now()` at es:5320-5321 to split pool-run from helper/peer finish; report the
  helper's begin apart from "plan"; per layer-step log2 histograms (1 us - 8 ms) of GPU-reach, plan, pool-run, helper
  finish -> p50/p90/p99 per request under DECODE_TIMING.
- **D. Pool wake / imbalance** (new switch, pool.cpp): host stamps the publish, each worker its first claim and finish in
  its own cache line; histograms of wake latency and tail per request; switch off = no clock reads in the worker loop.
- **E. PLE**: a separate `ms_ple` for the layer-0 gather (verify:3304-3309, 3209-3216), not also in `ms_host`; the
  PleReader per-request delta (requests, cache hits, reads, bytes, wait/submit us) printed in serve in io_report's format;
  report "exposed" as a bound unless a GPU stamp is taken at layer 0's CPU wait.
- **F. PCIe copy timing** without VERIFY_PROFILE: three GPU stamps per layer (flag B passed, fetch_blobs done, PCIe groups
  done) into a per-window buffer copied asynchronously at commit, on every Nth window.
- **G. Trace (B1/X6/X9)**: `--dump-routing` v2: per-window header (request id, window seq, pos0, T, T_mtp, chain_n,
  from_sfx) and trailer (accepted a), a tier byte per entry (`kind[]`, es:4893, + helper ownership), admission events from
  `fetch_log` (without FETCH_VERIFY's sync), swap events at apply, host-ns stamps per layer-step; one fwrite per layer as
  today. For X9 the VERIFY_TRACE host ring (verify:555-617) can be dumped per request, breadcrumbs off.
- **H. Engagement lines**: a serve start line when BALANCE is hooked plus its fitted model per request (the CLI's
  "pcie model" line, gen:19247-19252); a MIN1 counter (layer-windows where it raised m); QIL needs none (its effect is
  structural: count windows of T 2-4 from A).
- **I. Clock alignment (X9)**: per window one gpu_stamp at window start paired with the host clock at launch.
- Overhead validation: A-E and H are per-request prints over always-on or one-`now()`-per-layer-step counters; F and G
  write per window / per layer, so measure their distortion (window ms > 3 %, widths, placement, slot counts) against a
  run with them off, as the plan says.

## 5. Build and test results

- Unit build-r24diag (systemd-run --user, through work/r23/nogap-run.sh; no gap opened), 10:38:59 - 10:59:40, rc 0;
  memory guard never acted (lowest MemAvailable 86 GB). Logs: results/r24/A0/logs/.
- **engine-r24diag/strata sha256 `2a7a5006b8a2076698b8e9b2d881ff6a912d42317cd803b0aacfa71ab10264be`**; SOURCE:
  "v0.2.8 + 32 commits (branch r24-diag fb31f74472ec67a89b0201000bc598e77e5ad1a6), tree e1b5eff5e9f3...".
  Configure output identical to engine-r23afetch's (only the timing line differs); CMakeCache build type, CUDA
  archs 89;120, nvcc 13.3, STRATA_GGML_DIR, CUDA ON, tests OFF, empty CXX/CUDA flags all equal; 499 compiler warnings
  in both builds, generate.cpp's identical after the 6-line shift. **Not started** (no engine run, no GPU).
- Tests tree (same flags, tests ON, strata-r24diag/build-tests): build rc 0, 202 registered entries = 93 without the
  CUDA runtime (3 interpreted) + 109 with it (work/r23/pr-afetch-gap/pr_rules.py ctestsplit, read-only).
- **CPU ctest** (CUDA_VISIBLE_DEVICES empty, nice 19): **86 pass / 3 skip / 4 fail / 0 not run of 93**
  (results/r24/A0/ctest/: names.txt, ctest.log, junit.xml, counts.json; failures re-run with output in
  rerun-failed.log). None of the four can involve the patch - `generate.cpp.o` links only into the `strata` executable
  (build.ninja), and none of them runs it:
  - expert_parity, pool_test: "cannot read expert 0 (layer 0) from pack/full/experts.bin" - the canonical pack fixture
    is absent on this PC (the configure log says the same for the arena load test).
  - isa_guard_check: two AVX-512 functions in iq_avx512.cpp (`iq512_reference_gu_rows`, `iq512x_rows`) are not in the
    guard's allow list - a static check of libstrata_kernels_cpu.a, files unchanged since f381bfdf5.
  - cuda_spill_guard: kernel stack allowances (718 of 2198 kernels in libstrata_kernels.a "not allowed", mostly sm_89
    entries) - a static check of the CUDA libraries; it failed the same way on the upstream PR branch's CPU run 11-11
    (results/r23/pr-afetch/cpu/log.txt).
  - Skipped: native_hadamard_test, tq_cpu_parity, tq_cpu_parity_avx2 (their own skip conditions).
  No baseline ctest of the v0.2.8 line exists to diff against, so "pre-existing" rests on the dependency argument above.

## 6. Not settled here
- Live thread placement: no engine was running; pinning is from the source and the served log's start lines, not /proc.
- How much of the 46.8 GiB arena THP actually backs (not logged); whether anything holds /dev/cpu_dma_latency (454 of
  563 /proc fd dirs unreadable); MaxPayload / MaxReadReq (root only); amd_umc (module not loaded, root needed) - see
  results/r24/X3/HOST-READOUT.md.
- Window-width distribution (how much of the traffic QIL could touch) and per-depth acceptance at T 1.0: need A1.
- Two code-reading risks, not reproduced: SPEC_COST on top of COST_GATE + DRAFT_CUM (stale chain state, filler rows with
  stale q); HC_PERSIST's start-up check with GR_FORK=1 (the fork as reference on an unzeroed scratch).
- Whether BALANCE engages in serve cannot be read from today's logs (no line); MIN1 has no counter.
- The 11-10 repeatability break: STRATA_DECODE_TIMING is print-only (no decision, no sync), so it is not the cause; the
  timing-fed decisions left are PcieAuto's re-price, the DraftPolicy cost EMA (lookup vs MTP window) and the adaptive
  tier's timing - the desk check of those is still open.

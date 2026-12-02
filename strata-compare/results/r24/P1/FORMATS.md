# r24 P1 / P2: switches and file formats (engine-r24diag2)

Branch **r24-diag2** in strata-r24diag (head 6fb63f039 = r24-diag fb31f7447 + 12 commits, v0.2.8 + 44: the 10 of P1/P2
and the 2 of the review), engine **engine-r24diag2/strata**, sha256
`01afd704826765c537a2d37d854140e9a1b281c167c94e11a1fe184c4b05e7f9` (recipe results/r24/P1/build-r24diag2.sh = A0's; it
replaces the pre-review build 6a23e896...; nothing of it has run on a GPU yet - section 6).
Everything below is off unless its switch is set; unset = the r24-diag engine's behavior (no extra sync, no extra
clock read in a hot loop, the same window graphs). Reference implementations (header-only, unit-tested without a GPU):
`include/strata/program/window_record.hpp` (P2), `include/strata/core/route_trace.hpp` (G),
`include/strata/core/decode_diag.hpp` (A-F, I). The names below are exact.

## 1. Switches

| switch | group | what it adds | where | expected overhead (to be measured in A1) |
|---|---|---|---|---|
| `STRATA_SPEC_DEPTH=1` (existing) | A | after the MTP depth line: `spec depth (lookup windows): accepted/tested` (7 depths) and `windows (<src>): ...` per draft source | stderr, per request | one clock read per window (new cost under an existing switch) |
| `STRATA_DECODE_TIMING=1` (existing) | B, C, E | after the timing line: `decode bytes:`, `decode intervals per layer-step:`, `decode PLE:` | stderr, per request | C: 4 clock reads + 6 histogram adds per layer-step (~10 us/window; new cost under an existing switch); B, E: none |
| `STRATA_POOL_WAKE=1` (new) | D | `pool wake (STRATA_POOL_WAKE): ...` | stderr, per request | 2 clock reads per pool thread and phase, ~15 histogram adds per phase on the host (~20-40 us/window) |
| `STRATA_PCIE_BALANCE=1` / `STRATA_PCIE_MIN1=1` (existing, opt-in) | H | a start line each; per request `pcie model (STRATA_PCIE_BALANCE): ...` / `PCIE_MIN1: ...` | stderr | none (MIN1: one integer add where it acts) |
| `STRATA_PCIE_STAMPS=N` (new) | F | GPU stamps per layer step; every Nth window read: `pcie stamps (STRATA_PCIE_STAMPS=N): ...`; feeds the PCIe GB/s of `decode bytes` | stderr, per request; TRAILER of the v2 trace | GPU: the stamped waits BALANCE uses, +1 stamp launch per layer step, and the fused wait+copy launches (143-amdk) off as under BALANCE (~+3 launches a layer); host: a 6 KiB memset per window and, with BALANCE off, one more clock read per layer step (the step's pool time BALANCE samples) |
| `STRATA_CLOCK_PAIR=1` (new) | I | per window: GPU clock at graph start and end, host clock before launch and after sync; `clock pair (STRATA_CLOCK_PAIR): ...` | stderr, per request; TRAILER | 2 stamp launches and 2 clock reads a window |
| `--dump-routing-v2 PATH` (new option) | G | the binary trace of section 4 | file | host: one record per layer step (~1-2 us), a writer thread off the host's and workers' CPUs; a flush at each request's end |
| `STRATA_ROUTE_TRACE_CAND=M` (10..64, needs the option) | G | CAND records: each row's true-router top-M | trace | GPU: one copy kernel a layer (16 KiB/layer to mapped memory); host: a ~0.8 MiB memcpy a window |
| `STRATA_ROUTE_TRACE_NEXT=P` (1..16, needs the option) | G | NEXT records: router L+1 on layer L's MoE input, top-14 + top-P not resident | trace | GPU: one BF16 GEMV (2 MiB of router weight) + one copy a layer; host: ~0.9 MiB copies a window |
| `STRATA_WINDOW_RECORD=<path>` (new) | P2 | the window record (section 2) | file, written whole at each request's end | a string append per window |
| `STRATA_WINDOW_RECORD_LOGITS=K` (0..64) | P2 | L lines: each row's top-K head logits | record | a blocking device-to-host copy of the vocabulary per row (several ms a window): correctness runs only |
| `STRATA_WINDOW_REPLAY=<path>` (new) | P2 | replays a record (section 3) | serve | less work than live: no sampler, no drafter (see `_DRAFT`) |
| `STRATA_WINDOW_REPLAY_DRAFT=1` (new) | P2 | the replay runs the drafter and discards its drafts | serve | the drafter's cost, as live |

**"Logging off" arms must leave STRATA_DECODE_TIMING and STRATA_SPEC_DEPTH unset too**: both now collect more than
they did on r24-diag (C's clock reads and histograms, A's per-window clock read); with them unset the engine is
r24-diag's. Compare a logging arm with an off arm, never two arms that differ in these switches.

All of these are serve-side; RECORD, REPLAY and `--dump-routing-v2` refuse `--batch` and `--pipeline-windows`
(`--dump-routing-v2` also a layer split). F, I and the trace's router rows apply to a single-stage verifier only.

## 2. The window record (STRATA_WINDOW_RECORD), text, version 1

One record per line, fields separated by single blanks, `#` lines are comments, blank lines are ignored. The file is
truncated when the engine starts (one engine process per record file). Request ids `<req>` number the process's GEN
requests from 0 in arrival order (a refused GEN uses up its id); window ids `<seq>` number a request's decode windows
from 0. Requests are written when they end, in that order; a request with no decode window (cancelled during its
prompt, prefill-only) is not written.

```
# strata window record (r24 P2)
H 1 version=0.1.54 spec=8 vocab=... n_layers=48 replay=0
R <req> n=<prompt tokens> hash=<16 hex> max_new=<n> tcap=<n> tend=<id> pos0=<p> resume=<n> temp=<f> top_p=<f> top_k=<n> min_p=<f> seed=<u64> pen_n=<n> pen_rep=<f> pen_freq=<f> pen_pres=<f> spec_min_p=<f> pcie_frac=<f> replay=<0|1>
P <req> <id_0> <id_1> ... <id_n-1>
W <req> <seq> <pos0> <T> <src> <T_mtp> <chain_n> <a> <bonus> <emit> : <row_0> ... <row_T-1>
L <req> <seq> <t> <id>:<logit> <id>:<logit> ...
E <req> windows=<n> produced=<n> finish=<stop|length|cancel|nonfinite>
```

- `H 1`: the format version (must be 1); the keys after it are informational.
- `R`: `n` = the GEN's prompt length (all ids: the conversation so far + the new turn), `hash` = FNV-1a 64 over the ids
  as 4-byte little-endian int32 - the standard FNV-1a 64: offset basis 14695981039346656037 (0xcbf29ce484222325),
  prime 1099511628211, `h ^= byte; h *= prime` (`wrec::prompt_hash` = `rtrace::fnv1a_ids`; NOT the engine's older
  hash helpers, which start from 1469598103934665603); e.g. the single id 0x64636261 (bytes "abcd") -> 0xfc179f83ee0724dd,
  `max_new` / `tcap` / `tend` = the GEN's keys (tcap 0 = none, tend -1 = none), `pos0` = the first decode window's
  position (n - 1, or the merge point with STRATA_ADMIT_MERGE_FIRST). `resume` = the tokens the prompt cache reused
  (informational: it depends on the engine's cache state). Every key=value is kept; only n, hash, max_new, tcap, tend
  and pos0 are read by the replay. `n`, `hash`, `pos0` are required.
- `P`: the prompt's token ids (written always; optional when replaying: with it the replay compares every id and names
  the first difference, without it the hash decides).
- `W`, one per decode window, in order:
  - `pos0` the position of row 0; `T` the window's rows (1..16; <= the engine's `--spec` window on replay).
  - `src` the draft source: `first` (a request's first window: the last prompt token alone), `mtp` (the MTP drafter's
    drafts), `lookup` (the suffix / prompt-lookup drafter's), `chain` (MTP drafts + a `--lookup-chain` tail),
    `merged` (STRATA_ADMIT_MERGE_FIRST's first window: prompt rows; it commits all of them).
  - `T_mtp` the window's MTP part (= T for every source but chain), `chain_n` the chained tail (T_mtp + chain_n = T).
  - rows after the `:`: the T input tokens. `row_0` is the committed token fed (the previous window's bonus; the last
    prompt token for the first window), `row_1 .. row_T-1` the drafts, **rejected ones included**.
  - `a` the accepted drafts (0..T-1): rows 1..a were accepted. Row t's input ran at position pos0 + t; its output
    decided position pos0 + t + 1, i.e. whether draft row t+1 is accepted (t < a) or, for t = a, the bonus.
  - `bonus` the token the window adds after its accepted drafts (row a's output; the next window's `row_0`).
  - `emit` the rows committed to the session (<= a + 1; fewer when an end-of-turn token or the token limit falls
    inside the accepted prefix, #652's rule). Committed tokens of the window: rows 1..a then the bonus; the session's
    next position is pos0 + a + 1.
  - With STRATA_WINDOW_REPLAY also set, the line ends ` | g <g_0> ... <g_T-1>`: the head's greedy pick per row in the
    replay (the logits' argmax; diagnostics, never used).
- `L` (STRATA_WINDOW_RECORD_LOGITS=K): after a W line, one per row t: the row's top-K raw head logits, largest first
  (ties: lower id), `%.6g`. The replay ignores L lines.
- `E`: the request's decode windows, tokens handed out, finish reason (`cancel` when the client stopped it). Required
  by the replay: `windows=` must equal the request's W lines and `produced=` must be present (a hand-made file may
  write `produced=-1`: not checked); an engine always writes the real values.

## 3. The replay (STRATA_WINDOW_REPLAY)

The file is read at start (format errors stop the engine with `line N: ...`); it is read before STRATA_WINDOW_RECORD
opens its file, and the two naming the same file (by path or by identity) stop the engine at start. Each GEN takes the
**next recorded request in file order** (prefill-only GENs are not counted). The GEN's own refusals (a prompt + max_new
past the context, pictures without --vision, token ids outside the vocabulary) come first and do not move the cursor.
It is then refused with `ERR replay: <why>` (and a stderr line; the cursor does not move, so the right request can be
sent next) unless:
- its prompt has the recorded length and ids (P line) or hash (no P line);
- its `max_new`, `tcap` and `tend` equal the record's (they decide where the windows' committed rows are cut);
- the recorded request is complete: its E line exists, its `windows=` equals its W lines, it has a `produced=`; a
  truncated record (an engine that stopped mid-write, a cut file) is refused, never replayed as if whole;
- every row token and bonus is inside the engine's vocabulary;
- the recorded request passes `wrec::validate`: windows numbered 0, 1, ...; window 0 at `pos0` with `row_0` = the
  prompt's token there (= its last token unless merged), source `first` or `merged`; each next window at the previous
  `pos0 + a + 1` with `row_0` = the previous `bonus`; `0 <= a <= T-1`; `T_mtp + chain_n = T`; `emit` in -1..a+1;
  a merged window only first, with `a = T-1`; `T` <= the engine's `--spec` window.

The sampling keys of the GEN (temperature, seed, ...) are not compared: the replay does not sample. Send the same
ones anyway when STRATA_WINDOW_REPLAY_DRAFT=1 (the drafter uses them).

Per window the replay then:
1. runs the live loop's window choice (cost as live) and replaces it: T, T_mtp, chain_n and the source from the
   record, the rows exactly as recorded;
2. checks the decode is at `pos0` with `row_0` and the same merged-ness, else `ERR replay: the decode left the recorded
   history` and the engine stops (not reachable for a validated request unless STRATA_ADMIT_MERGE_FIRST differs);
3. runs the window with **no sampling** (head sampling off and no speculative-sampling q lists: the graph's greedy
   pick is computed and discarded), the PCIe share, cache, helper and adaptive tier as configured;
4. takes the outcome from the record: outputs = rows 1..a then the bonus, accepted count = `a` **as written** (also
   when the bonus equals the next draft: an edited `a` forces a rejection at that depth); commits `emit` rows by the
   live rule (end-of-turn / limit), and if the record's `emit` is >= 0 and differs, `ERR replay: the window's
   committed rows differ from the record` and the engine stops (`emit -1` in a hand-made file: not checked);
5. hands out the recorded tokens (`T` lines), as the live loop would;
6. skips the drafter (STRATA_WINDOW_REPLAY_DRAFT=1: runs it on the recorded outcome and discards its drafts).

The request ends after its last recorded window (finish = the E line's when `stop` / `cancel` / `nonfinite`, else
`length`), or earlier by the live rules (end-of-turn, limit, STOP). A record that ended in non-finite logits (finish
`nonfinite`) ends there again: the last recorded window's tokens are not handed out, DONE says nonfinite and the session
is dropped, as the live #879 path did (whether or not this replay met non-finite logits there). At the end the replayed
windows, the tokens handed out (unless `produced=-1`) and the finish are compared with the E line: stderr says
`replayed recorded request R: N windows, K tokens (finish)` when all agree, else `MISMATCH - not a faithful replay:
...` with both sides.

Notes for the harness:
- Through server.py: one HTTP request can be several GENs (e.g. the thinking budget's first pass with tcap/tend, then
  its continuation); each is its own recorded request, and they repeat in replay because the handed-out tokens repeat.
  The server sends no GEN of its own at start (checked in serve/server.py), so the first GEN is the first recorded one.
- One replay process should serve replays only: with the drafter skipped, its MTP state no longer follows the
  conversation (verification stays exact; only drafts would suffer).
- Kernel arms (placement held): `--pcie-frac` pinned (e.g. 0.40; PcieAuto and BALANCE then stay off),
  `--adapt-swaps 0` (the adaptive tier off; this also turns STRATA_ADAPT_FETCH off - its line says "the adaptive tier
  is off" - so the PCIe share takes the last misses in routing order, the fetch-off rule), a pinned `--expert-cache`
  (slots matched across arms), the helper's static cache as is. Cache-policy arms: leave the tier and the admissions on;
  the replay feeds them the recorded demand and they decide.
- Lookup off (no suffix / prompt-lookup windows; e.g. to record without the lookup drafter's timing-fed choice): run
  with `--spec 8 --mtp-max-t 7 --suffix-draft 0` in place of the served `--spec 7`. Checked in generate.cpp: with
  suffix drafting on (the default `--suffix-draft 3`) and no `--mtp-max-t`, `--spec 7` becomes `mtp_max_t = 7`,
  `spec = min(7 + 2, 8) = 8` (gen ~3819-3822); `--suffix-draft 0` skips that, so `--spec 7 --suffix-draft 0` would
  leave spec 7: the verifier (`batch_max_t()` = spec) and the drafter (`mtp_t` = spec) would be built for 7-row
  windows instead of 8. With `--spec 8 --mtp-max-t 7 --suffix-draft 0`: spec 8 (S = 8, verifier max_t 8, drafter max_t
  8) and S_mtp = min(7, 8) = 7, `set_max_drafts(6)` - the served sizes; only the lookup windows are gone. The same flags
  for its replay (the replay takes windows up to `--spec` rows).
- Fresh start, fixed request order: the prompt-cache state (and with it `resume`) then repeats; the record's
  `resume` key shows the recording run's.
- Forced-path fixtures: write a request's windows by hand (or edit a record): rejection at depth d = `a = d` and a
  bonus != `row_d+1`; full acceptance + bonus = `a = T-1`; then either end the request there (delete its later W lines)
  or rewrite the later windows from the new `pos0` / `row_0`. `wrec::committed()` gives a request's committed
  sequence: two fixtures with the same sequence must leave the same state; compare with `STRATA_WINDOW_RECORD`
  (`| g` picks) and `STRATA_WINDOW_RECORD_LOGITS=K` (top logits) on the replay, e.g. on a follow-up window.
- A replay window's time (`windows (<src>)`, decode timing) has no draft step unless `_DRAFT=1`.

## 4. The v2 routing trace (`--dump-routing-v2 PATH`)

Binary, little-endian, packed. The file starts with the 8 bytes `STRTRC2\0`; then records: `u32 type`, `u32 payload
bytes`, payload. Readers skip unknown types by length (`rtrace::read_all`, `rtrace::Rd`). Times are steady_clock
(CLOCK_MONOTONIC) ns of the engine host, GPU times %globaltimer ns. Order: FILE; per request REQUEST, RESIDENCY,
then per window [APPLY], WINDOW, LAYER x steps, TRAILER, [CAND x layers], [NEXT x (layers - 1)], [ADAPT]; REQEND.
Only serve's serial decode windows are traced (not the prompt's windows).

| type | name | payload |
|---|---|---|
| 1 | FILE | u32 version (2); i32 n_layers, n_expert, k (routed per row), max_t, n_helpers; i32 cand_m (0 off), next_k (14 / 0), next_p (0 off); i32 pcie_stamps_every, stamp_words (8 / 0), clock_pair; i32 pcie_num (share x 256 at start), pcie_mode (-1 no plan; 2 = copy kernel), fetch_admit; f32 fetch_min, fetch_margin; i32 adapt_every, adapt_swaps; f32 adapt_decay, adapt_min_gain; i32 tail_skip_rank, suffix_draft, lookup_chain, spec (S); per layer: u64 blob_bytes, i32 gu_type, i32 d_type, i32 n_ff, i32 n_embd (-1, -1, 0, 0 when not native); u32 len + text `version=... argv=... env=STRATA_...=...;...` |
| 2 | REQUEST | i64 req, host_ns, n_prompt, resume, max_new; u64 prompt_hash (as section 2); f32 temperature (0 greedy), top_p, min_p; i32 top_k; u64 seed; f32 spec_min_p, pcie_frac (the request's); i64 pos0 (first decode position); i32 n; i32 ids[n] |
| 3 | RESIDENCY | i64 req, host_ns; i32 n_layers, n_expert, n_helpers, has_usage; i32 slot[L*E] (VRAM slot, -1 none; index layer*E + expert); u8 helper_bits[L*E] (bit r: helper r holds it; helpers are static); f32 usage[L*E] if has_usage (the adaptive tier's decayed routing counts: what it and the admissions rank by) |
| 4 | WINDOW | i64 req, seq, pos0, host_ns (before the window's launch); i32 T, T_mtp, chain_n, src (0 first, 1 mtp, 2 lookup, 3 chain, 4 merged), pcie_num; f32 spec_min_p, cum_th (STRATA_DRAFT_CUM's threshold, -1 off); f32 dprob[8] (the drafter's raw top probabilities the width was chosen from); i32 rows[T] (as section 2) |
| 5 | LAYER | i64 req, seq; i32 layer, n_tok (rows of this group), row0 (its first row), k; i32 nd (distinct experts; -1 = the dispatch did not describe this layer, tier then -3; 0, like nmiss and m, when it did but had no GPU plan: has_plan 0), nmiss (qualifying misses: not resident, not on a helper / peer, not tail-skipped), m (the PCIe count), njobs (CPU jobs), fetches (PCIe blobs that flew), n_adm; u8 min1 (MIN1 raised m), fetch_on, has_plan, group; i64 ns[6] = the ring wait's start, the ring seen (verifier), the dispatch's start, its plan published + helpers begun, the pool's run start, the dispatch's end (pool + helper finish); i32 ids[n_tok*k] (entry i = row row0 + i / k, routing rank i % k); i8 tier[n_tok*k] (-3 not described, -2 tail-skipped, -1 CPU, 0 VRAM, 1 PCIe, 2 peer GPU, 3+r helper r); u8 grp[n_tok*k] (the entry's distinct-expert group in routing order, 255 none: rows per group = entries per grp); n_adm x (i32 expert admitted, i32 victim evicted, i32 slot) |
| 6 | TRAILER | i64 req, seq; i32 a, emit, bonus, T; u8 label[T], an OR of the masks 1 = the row's input committed (t < emit), 2 = its output accepted draft t+1 (t < a), 4 = its output is the bonus (t == a) (mask values, not bit indices: e.g. 3 = committed + accepted the next draft, 5 = committed bonus row, 0 = a rejected row); i32 has_clock; i64 host_launch, host_sync; u64 gpu_start, gpu_end (STRATA_CLOCK_PAIR; offset host - GPU in [host_launch - gpu_start, host_sync - gpu_end]); i32 steps (0 unless this window's STRATA_PCIE_STAMPS were read), words (8); steps x (u64 w[words], i32 np (PCIe blobs), i32 nc (CPU jobs)) - step index = layer * 2 + group; words: 0 flag A passed (plan arrived), 1 VRAM groups done / flag-B wait starts, 2 PCIe groups done / CPU-rows wait starts, 3 fetch_blobs copy done, 4 flag B passed, 5 CPU rows arrived, 6 flag-A wait starts, 7 unused; 0 = not stamped |
| 7 | CAND | i64 req, seq; i32 layer, T, M; per row: f32 logsumexp over all n_expert router logits, M x (i32 id, f32 logit) by rank (rank 0 = largest; ties: lower id) - prob = exp(logit - logsumexp) |
| 8 | NEXT | i64 req, seq; i32 layer (L: the input layer; the predictions are for L+1), T, K (14), P; per row: f32 logsumexp, K x (i32 id, f32 logit) of router L+1 applied to layer L's MoE input, then P x (i32 id, f32 logit): its top P among the experts of layer L+1 that were neither in VRAM (the window's starting residency; no admission reaches layer L+1 before layer L's dispatch) nor on a helper (-1, -inf: fewer) |
| 9 | ADAPT | i64 req, seq (the window beside which the blocking tier chose the round), host_ns; f32 decay (applied to every usage count after the round); i32 n; n x (i32 layer, i32 expert in, i32 expert out, f32 gain) |
| 10 | APPLY | i64 req, seq (the window it precedes), host_ns; i32 n; n x (i32 index = layer*E + expert, i32 slot): the copies that landed (or an overlap flip) since the last window |
| 11 | REQEND | i64 req, host_ns, windows, produced, drafts_offered, drafts_accepted, writer_wait_ns (cumulative over the process, not this request: the host's waits for a full queue of 32 windows); u32 len + finish |

Replaying the cache policy: start from RESIDENCY's slots / helpers / usage, add +1 to usage per routed entry of every
LAYER record (rejected rows included: the tier counts them), apply each LAYER's admissions (expert -> slot, victim ->
-1), each APPLY's entries and each ADAPT round's decay. The async adaptive tier (`--adapt-async`) writes no ADAPT
records (not the served form). Not covered: KV access (the trace has positions only) and the prompt's own windows.

## 5. The per-request lines (stderr)

- A `strata serve: spec depth (lookup windows): accepted/tested o/t o/t ...` (depths 1-7) and
  `strata serve: windows (<src>): T<w> <windows> <ms>ms a[<n a=0>,...,<n a=w-1>] | ...` - ms from the window's start
  (before its draft source was used) to the end of its draft and the tier's join.
- B `strata decode bytes: CPU experts X GB (Y GB/s over P ms, Z GB/s over D ms), n blob reads; PCIe share X GB (...
  over its stamped copy time, ... over the decode), n blobs, m of them admitted into VRAM slots (G GB, the same
  transfer); adaptive tier swaps G GB (host -> VRAM, chosen this request)`; P = the pool's run time (C), D = the decode.
- C `strata decode intervals per layer-step: <name> n=.. mean .. p50 .. p90 .. p99 .. max .. us; ...` for GPU-reach
  wait, plan, helper begin, pool run, helper finish, step after the ring. Percentiles from log2 histograms with 8
  sub-buckets per octave (a bucket spans <= 12.5 %; linear inside it); a request's max is its highest bucket's upper
  edge when an earlier request held the cumulative max.
- D `strata serve: pool wake (STRATA_POOL_WAKE): P phases, i idle and l late worker wake-ups; first claim after the
  publish ...; drain-end spread ...; host wait for the rest ...; phase span ...; host quantization between phases ...`
- E `strata decode PLE: the rows' gather X ms/window over n windows (counted in both 'per-layer host' and 'stage'
  above; the exposed PLE wait is at most this); reader this request: rows, row-cache hits, SSD reads (MB, mean us),
  blocked ms (submit ms)` (the reader part in the Direct mode only).
- F `strata serve: pcie stamps (STRATA_PCIE_STAMPS=N): w windows read, s layer-steps (p with PCIe blobs, u unstamped);
  plan wait ...; VRAM groups ...; flag-B wait ...; copy ...; PCIe groups ...; CPU-rows wait ...; copy rate R GB/s`.
- H `strata serve: pcie model (STRATA_PCIE_BALANCE): CPU a us + c an expert + d a PCIe one, GPU g0 us + g a PCIe
  expert; fitted / not fitted yet (... samples)`; `strata serve: PCIE_MIN1: x of this request's y decode layer-steps read 1
  expert over PCIe where the share gave 0` (x and y in the same unit: the dispatch's layer-group steps of the
  request's decode windows, one per layer and window group; the prompt's windows are in neither).
- I `strata serve: clock pair (STRATA_CLOCK_PAIR): n windows this request (N since the start); host steady_clock - GPU
  globaltimer in [lo, hi] ns (width w ns), mean per-window bound width m us` (the bounds intersect over the process;
  a negative width would mean clock drift).

## 6. Not checked without a GPU (gap A1's list)

Only the header-only parts ran (decode_diag_test, route_trace_test, window_record_test) and every source compiles
(the engine's 499 compiler warnings are the r24-diag build's, unchanged). Nothing below has executed:
1. Off = unchanged: with no new switch set, the same tokens and timing as engine-r24diag (exact7 / a short decode A/B).
2. The window-graph changes, captured only when their switch is set: F's stamped waits (+A_in, +B_out, +W_out), its
   gpu_stamp after fetch_blobs and the fused wait+copy launches turned off; I's two stamps; G's copy_rows_strided of
   the router logits into mapped memory and NEXT's BF16 GEMV of router L+1 on `mixed_` (rows 1..8). Check the start
   lines, the stamp words' order (no "unstamped" steps in the pcie stamps line), the clock-pair width, and that the
   tokens do not change with each switch on (they add GPU work only; F also changes launch fusion).
3. The serve-loop paths: the A-E/H/F/I/D lines' numbers (sanity: ms per window vs the timing line, bytes vs blob
   size x counts, pool phases = 2 x CPU layers), a `--dump-routing-v2` file read back (48 LAYER records a window
   with G = 1, REQEND per request, CAND / NEXT counts), the writer's wait (REQEND) and the flush at a request's end.
4. Record -> replay: a recorded request replayed in a fresh engine must hand out the same tokens (DONE text), commit
   the same rows, report "replayed recorded request R: N windows"; then the forced fixtures (a = d with another bonus;
   full acceptance) and the refusals (another prompt, max_new).
5. Overheads / distortion: each switch's window ms against off (the >3 % flag), widths, placement, slot counts.

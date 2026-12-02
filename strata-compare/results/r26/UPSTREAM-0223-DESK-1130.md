# Upstream v0.2.22 / v0.2.23 against P3: desk note, 2026-11-30

**Scope:** release notes and code only (Karl 11-30, item 1). No build, rebase, gap, server or GPU program; nothing sent to 8080.
- The tags were already in the repo (the tag watcher fetched them 11-29): v0.2.22 b28ca95e3 (11-25), v0.2.23 4560d0379 (11-27).
  v0.2.21..v0.2.22 is 44 commits, v0.2.22..v0.2.23 is 256.
- **P3** = branch r26-port0217 (v0.2.17 + 39), served form results/r26/port0217/r26-port0217-p3.json.
- **Engine versions:** in 0.2.22 the Qwen engine is 0.1.69. In 0.2.23 the Windows and Mac Qwen engines are 0.1.70; the Linux Qwen
  *package* stays 0.1.69 ("no changes"). The *source* does change for us: #7075 (5bafbe3bc, 11-26) edits
  engine/src/kernels/cpu/native_expert.cpp, so a v0.2.23 source build carries it.
- **ERNIE 5.5 Flash:** not supported in v0.2.23. Neither release note names it; the only "ernie" in the tree is the vendored GGUF
  converter (engine/third_party/strata-gguf-py/converter/conversion/ernie.py). No engine path. We keep waiting before the rebase.

## 1. STRATA_ALLOWED_HOSTS (#7130): not for 8080, not for the 8460 gateway; nothing to plan

- **What changed:** d86322048 (and the follow-up 4999a979a) add app/host/server/request-guard.mjs to the **desktop app's own Node
  listener**. Its Host must name this PC or a name in STRATA_ALLOWED_HOSTS; a browser's /api change needs the launch token; CORS `*`
  stays only on /v1. We don't run app/host: 8080 is terminal/serve/server.py plus the engine.
- **The 8080 server has its own Host check** (DNS rebinding: the config's `allowed_hosts`, STRATA_ALLOWED_HOSTS, or an api_key).
  - It is already in v0.2.17, so P3 runs it today.
  - v0.2.17..v0.2.23 changes no host, origin or allowed-hosts line in server.py or server_parts/http_api.py.
- **The gateway passes it by design:**
  - lan-gateway.py drops the client's Host (DROP_REQ, :83) and writes `Host: 127.0.0.1:8080` (:199);
  - its selftest checks "Host rewritten" (:1111);
  - Karl's 11-24 OpenCode-shape call through 8460 passed on P3 under this same check.
- **For the catch-up:** no STRATA_ALLOWED_HOSTS. The post-update check keeps the LAN call through 8460
  (work/r26/switch-p3/opencode-lan-check.ps1), as in the switch checklist. The variable would matter only if the desktop app itself
  were reached from the LAN, which is not our setup.

## 2. #7070 (Flash-Next sampling under MTP): P3 is not affected

- **The bug:** #6536 (d35353903, first in **v0.2.20**) made a request that names no sampling run greedy whenever the engine args
  hold `--mtp`, for every model. The fix 1e5070f73 (v0.2.22) limits that to GREEDY_FOR_DRAFTS = {qwen35moe}, i.e. Qwen3.6.
- **P3 lacks d35353903** (merge-base check; its base is v0.2.17), so it has no greedy default.
- **Even on 0.2.20 / 0.2.21 our served form would not be hit:**
  - the greedy rule needs "no layer names any sampling" (request, Chat settings, config block);
  - P3's config has a sampling block (T 1.0 / top_p 0.95 / top_k 20 / min_p 0.05);
  - every client path sends sampling anyway.
  - P3 does run `--mtp`, so without those layers it would have mattered.
- **For the catch-up:**
  - a target of v0.2.22 or later has the fix;
  - keep P3's config sampling block, as a guard against a repeat;
  - add one post-rebase check: after a request with no sampling fields, the server log must not show the one-time line
    "a request that names no sampling runs greedy on this model so its MTP drafts can run".

## 3. #7075 (STRATA_DOT_X4): matters only with OWN_CPU_QUANT=ON; price it together with that knob

- **History of the 4-row dot kernels in the native CPU expert path:**
  - v0.2.20: they arrive with the NextGen integration (7aaa789a9), on;
  - v0.2.21: opt-in (66f2ee2b0, #6552: a cold single-thread bench was slower on a DRAM-bound row);
  - v0.2.23 (5bafbe3bc): on when at least 2 tokens share an expert in one call (kDotX4MinTokens = 2), off for one token.
  - STRATA_DOT_X4=1 is on for every call; =0 is off for every call (the 0.2.21 / 0.2.22 default); STRATA_NO_DOT_X4 wins over both.
- **Upstream's exactness claim:** the forms give the same bits (dot_x4_test; cpu_dispatch_dump hashes for nt 1..8; pool_determinism
  in all three modes). Not yet checked by us.
- **Why it is inert for P3 as built today:**
  - P3 has no dot_x4 code at all;
  - in v0.2.23 the x4 choice sits inside `#if defined(STRATA_OWN_CPU_QUANT)` (native_expert.cpp :735-741 and :860-866);
  - our builds use `-DSTRATA_OWN_CPU_QUANT=OFF` (11-23 desk note), so a v0.2.23 build made our way never runs these kernels.
- **Why it would matter for our verify windows:** MTP verify and the fork check several tokens per step, so a CPU expert call carries
  nt >= 2 whenever two of the window's tokens route to the same CPU expert. The 0.2.23 default then turns x4 on there; plain
  one-token decode stays off.
- **Catch-up item, only if OWN_CPU_QUANT=ON is adopted** (backlog AC, today's step 2):
  - on the rebased ON build, run three arms (STRATA_DOT_X4=0 / the default / =1) under the 2D rule: adjusted decode, short
    follow-ups, 16K / 64K prompts;
  - exactness: upstream's same-bits claim checked by our fixtures plus twin replay, with a negative control (a deliberately broken
    x4 variant in a diag build must FAIL);
  - our CPU-pool patches (IQ_MT_MIN multi-row, POOL_DEP) must carry over.
  - If OWN_CPU_QUANT stays OFF, #7075 needs nothing.

## Other release items (for the record; no action)

| Item | What it is | For us |
|---|---|---|
| #7089 STRATA_SPLIT_LEND_RESERVE | RAM reserve of a multi-GPU **layer split** (expert_source.cpp :4143-4160, only with stage lend regions) | inert: P3 is no layer split (main card + helper slots); P3's log has no lend lines |
| #7044 conversation cache by RAM | **Control** passes `--conversation-cache-mib` | we don't run Control; check the served args in the rebase's settings diff |
| #7132 keep-alive on /v1/responses | a keep-alive every 10 s during long custom tool calls | harmless; may help Codex through the gateway |
| #7060 engine start timeout | a no-sign-of-life timer (`engine_ready_s`) instead of a fixed 15 min | harmless |
| #7241 `--tail-role-token ID` | opt-in prompt checkpoint before the trailing thinking-level turn | a possible later look for agent turns; not priced |
| `--turbo` / `--turbo-max` | skip the weakest expert picks in late layers | **excluded:** lossy |
| #7035, #7051, #7092, #7133, #7084, #7043, Inkling 0.1.71 | Inkling 2 Mini only | none |
| debug symbols kept | build only; "machine code the same" | none |

## For the catch-up list (results/BACKLOG-1027.md, section AC)

1. **Before any update:** no STRATA_ALLOWED_HOSTS needed for 8080 / 8460. Keep the LAN call through 8460 in the post-update check.
2. **#7070:** rebase to v0.2.22 or later; keep the config's sampling block; post-rebase check for the absence of the greedy-under-MTP
   log line.
3. **#7075:** DOT_X4's three arms only if OWN_CPU_QUANT=ON is adopted, with its exactness under our fixtures plus a negative control.
4. **ERNIE 5.5 Flash:** not in v0.2.23; the rebase waits.

Desk only; nothing built, run or changed in the daily.

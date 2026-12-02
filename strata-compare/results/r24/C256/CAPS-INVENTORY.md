# C256 caps inventory (2026-11-14, desk only, read-only)

Where every context cap and output cap lives on the 8080 path, for the 256K check. Target: a full 131,072-token answer must fit inside a 262,144 context. DS Harness max output 131,072. Every coding tool's compaction point must leave room for that answer and must not compact earlier than today. Jan stays as is.

Nothing was changed, started or queried. I read config files and tool code only. Chats, sessions, credentials and logs were not opened. Cap values are quoted, never other fields.

Abbreviations: `SC` = /home/USER/ai-speed-testing/strata-compare, `DSH` = /home/USER/.dsh-deepseek, `PKG` = /home/USER/.local/opt/dsh-0.2.0-rc.2/node_modules.

## 1. Strata engine context (`--max-context`)

Launch chain, the same for every app icon: jan-strata, opencode-strata, codex-strata, ds-harness open and dsh-strata all call `SC/configs/usability/bin/strata-ensure.sh:117`. That runs `SC/bringup/lib/phase_end.sh:10,22`, which reads switch-model.sh's default. Next is `SC/switch-model.sh:31` (`STRATA_CFG=${STRATA_CONFIG:-$WS/configs/P028x.json}`), then `:137` (run-strata.sh start), then `SC/run-strata.sh:36` (same default). From there, `:139` starts `server.py --config $CFG`.

**No launcher overrides the context.** Each one passes the config file as it is. The engine's `--max-context` comes only from the config's `args`. Back to Qwen (`deepseek-session.sh:286` promoted_cfg) reads the same switch-model.sh default. No user systemd unit sets STRATA_CONFIG.

| Config | file:line | Value | Role |
|---|---|---|---|
| P028x.json (served) | `SC/configs/P028x.json:22-23` | 131072 | the daily Qwen config. Engine `engine-r23afetch`, server `strata-r22p028x/serve/server.py` (:90) |
| Cstar18-single.json | `SC/configs/Cstar18-single.json:22-23` | 131072 | **auto fallback**. P028x `"fallback"` (:109): run-strata.sh:63-82 (`CFG=$fb` at :78) starts it when the 4060 Ti has too little free VRAM. Older server, see section 2 |
| P021m.json | `SC/configs/P021m.json:22-23` | 131072 | the named rollback (P028x `_comment`, run-strata.sh:36). fallback = Cstar18-single (:98) |
| P028x.json.before-afetch2-1109 / .afetch1-1109 / .afetch2-1109 | `:22-23` in each | 131072 | sources that `SC/work/r23/afetch-adopt/served-afetch.sh:19-21` copies over P028x.json (`:83`) |
| P0213x.json / P0213x-single.json / P0213x-af2.json | `:23-24` in each | 131072 | the v0.2.13 baseline candidates (not served) |
| DS41-daily.json (DeepSeek on 8080) | `SC/configs/DS41-daily.json:6-7` | 131072 | `./switch-model.sh deepseek` (switch-model.sh:35). Not Qwen |
| Cstar13-262k.json, V39W-262k.json | `:22-23` in each | 262144 | old round-11 262K tests. The one precedent: `--kv-resident 32768` kept; Cstar13-262k `_comment` (:57): 118 fewer GPU expert slots, +1.5 GiB pinned RAM, 3.4 GiB per parked 190K chat |

Notes:
- **Engine.** The trained context is 262,144: `--yarn-orig-ctx` 0 means 262144 (`SC/strata-r23afetch/src/program/generate.cpp:965`). So 262144 needs no rope extension.
- **Engine rejection rule.** The engine rejects any request where prompt + max_new + 8 > context (`CTX_SLACK`, server.py:290). The CLI form of the same check is generate.cpp:3884-3885.
- **server.py default.** With no `--max-context` in the args, the context defaults to 4096 (server.py:1013).
- **Other P028x settings tied to context size** (none of them is a cap):
  - `--kv-resident 32768` (:26-27)
  - `--chat-cache 16` / `--chat-cache-mib 12288` (:32-35)
  - `--prefill auto:16384` (:14-15)
  - `vision.max_tokens 1000` (:106). This caps image tokens per picture, not output (server.py:2730-2740).
- **What clients see.** `/health`, `/props` and the slots report the engine context (server.py:4328-4331, 7189, 7515). None of our clients reads it: each one sets its own context in its config.

## 2. Strata server output caps (`SC/strata-r22p028x/serve/server.py`, P028x's server)

| What | file:line | Value | Caps |
|---|---|---|---|
| No max_tokens sent (or 0 / -1) | server.py:21, 7714 (chat), 7987 (messages), responses.py:446-450 | "the rest of the context" | output = ctx − 8 − prompt |
| `CTX_SLACK` | server.py:290 | 8 | reserve |
| Room clamp (`fit_max_tokens`) | server.py:5109-5129. Default on: :4004; set from the config at :9124 | on (P028x does not set it) | A max_tokens bigger than the room is shortened to the room (no 400). A prompt with no room left gets a 400 |
| `answer_room` | server.py:4006, 9150 (config `"answer_room": false` turns it off); rule at :5313-5321 | on (P028x does not set it) | Only when max_tokens ≥ `ANSWER_ROOM_MIN_CAP` 1024 (:218) and there is no budget. Thinking is capped at max_new − min(max(512, max_new/4), max_new/2). **At 131,072 the thinking cap is 98,304, which leaves 32,768 for the answer.** The total output is still 131,072 |
| `ANSWER_RESERVE_MIN` | server.py:221; applied at :5330-5337 | 512 | the answer reserve when a budget is near max_tokens |
| `reasoning_budget_tokens` | server.py:4333-4348, 9256-9264; runconfig.py:28 | not set in P028x | thinking budget (none) |
| `DS41_DEFAULT_BUDGET` | server.py:219 | 32768 | DeepSeek only (thinking) |
| Shared Chat settings | server.py:8346 (`max_tokens` is a shared key), 4686-4687, 7928-7929; file path from :9293 | `SC/configs/P028x.shared-settings.json:1-6` has no max_tokens and no budget | an output default for every request that does not send its own |
| `REPEAT_STOP_TOKENS` | server.py:217 | 256 | a loop guard (256 repeats of one token), not a length cap |
| Reasoning effort | server.py:204-210 | a system sentence only | no token budget |

**Rollback and fallback servers:**
- `SC/strata-r22p021m/serve/server.py` (P021m) has the same rules: CTX_SLACK :269, ANSWER_ROOM_MIN_CAP :199, clamp :4522, answer_room :4710, :8009.
- `SC/strata-cstar18/serve/server.py` (the Cstar18-single fallback) behaves differently:
  - `fit_max_tokens` defaults to **off** (:3036, :6803). A prompt + max_tokens that does not fit gets a **400** instead of a shortened answer.
  - It has no `answer_room`.
  - ANSWER_RESERVE_MIN is at :151.

## 3. DS Harness (0.2.0-rc.2, the `ds-harness` service, DSH_HOME = `DSH`)

The live profile is `DSH/profiles/web/cordis.patch.yml`. `ds-harness:87` copies `SC/configs/usability/dsh/web.deepseek.patch.yml` there only if the live file is missing. The live file is newer than the template (it adds the Qwen Cloud provider).

| Setting | file:line | Value | Caps |
|---|---|---|---|
| strata-qwen / strata-qwen3.8-flash-next-iq3s `contextWindow` | `DSH/profiles/web/cordis.patch.yml:48` | 131072 | context |
| strata-qwen `maxTokens` | `cordis.patch.yml:49` | 65536 (was 32768 before 11-10; backup `cordis.patch.yml.before-qwen64k-1110:47`) | output. pi-ai sends `min(maxTokens, W − estimated prompt − 4096)` (`PKG/@earendil-works/pi-ai/dist/api/simple-options.js:2-8,17`) |
| strata (DeepSeek) `contextWindow` / `maxTokens` | `cordis.patch.yml:24` / `:25` | 131072 / 32768 | context / output |
| alibaba qwen4-max-preview (cloud, not 8080) | `cordis.patch.yml:71` / `:72` | 1000000 / 131072 | context / output |
| Default model | `cordis.patch.yml:79-81` | strata-qwen, xhigh | none |
| compaction-basic `headroomTokens` | `:214` (preset-standard), `:399` (preset-ptc), `:586` (preset-cordis) | 8192 (the plugin default is 65536, `PKG/@deepseek-ai/dsh-compaction-basic/lib/index.js:63`) | reserve before the trigger |
| compaction-basic `maxTokens` | `:215`, `:400`, `:587` | 32768 | the summary request's own output cap |
| `thresholdRatio` | not set; default `lib/index.js:15` | 0.8 | trigger ratio |
| `retainRatio` | not set; default `lib/index.js:17` | 0.16 | kept after compaction |
| tool-result-pruner | `:221-223`, `:406-408`, `:593-595` | 8192 / 4096 / 1024 **chars** | trims each tool result; not a token cap |
| Adapter defaults when a model omits them | `PKG/@deepseek-ai/dsh-llm-pi-ai/lib/index.js:1118-1119` | ctx 262144, maxTokens 32768 | not used (both are set) |
| Thinking budget field | `pi-ai/dist/api/openai-completions.js:722-728, 758-763` | not sent (no `thinkingTokenBudgetField` in compat) | none |

**Compaction trigger.** The formula (`lib/index.js:124-132`) is `floor(min(W × 0.8, W − reserved − headroom))`. `reserved` is the session request header's maxTokens if set, otherwise the model's configured maxTokens (`:757-758`, `:940`). `DSH/storages/workspace.json` has no cap keys.

- Qwen today: min(104,857, 131,072 − 65,536 − 8,192) = **57,344**. The 11-10 move to 64K output lowered the trigger from 90,112.
- DeepSeek today: min(104,857, 131,072 − 32,768 − 8,192) = **90,112**.
- Karl's target for Qwen (W 262,144, maxTokens 131,072, headroom 8,192): min(209,715, 122,880) = **122,880**. That is later than today's 57,344. At the trigger, pi-ai still allows 262,144 − 122,880 − 4,096 = 135,168 ≥ 131,072, and the server room is 139,256.
- Not verified: whether a single agent step (several tool results) can push past the trigger before the check runs.

**Other copies:**
- The template `SC/configs/usability/dsh/web.deepseek.patch.yml` has Qwen at :47 and :48 (131072 / 65536), DeepSeek at :24-25, and compaction at :193-194, :378-379 and :565-566. It is only used if the live file is gone.
- The old `SC/configs/usability/dsh/web.cordis.patch.yml` (`dsh-strata`, DSH_HOME ~/.dsh, which does not exist) has :23-24 at 131072 / 32768.

## 4. Jan 0.8.6 (stays as is)

| Setting | file:line | Value | Caps |
|---|---|---|---|
| Provider "Strata" (base-url 127.0.0.1:8080/v1), models strata-qwen3.8-flash-next-iq3s and deepseek-v4.1-flash | `/home/USER/.local/share/Jan/data/settings.json:10` (the `model-provider` JSON string) | no ctx_len, max_tokens or context keys (only id, name, capabilities) | none, so Jan sends no max_tokens and Strata gives the rest of the context |
| Assistant "jan" (model `*`) `max_context_tokens` / `auto_compact` | `/home/USER/.local/share/Jan/data/assistants/jan/assistant.json:30` / `:31` | 100000 / true | context limit and compaction |
| Assistant "deep-think" (model Alibaba qwen4-max-preview, not 8080) | `.../assistants/deep-think/assistant.json:33` / `:34` | 100000 / true | context limit and compaction |
| `setting-general` | `settings.json` | tokenCounterCompact true (display), stripReasoningFromContext false | none |

How Jan applies `max_context_tokens` / `auto_compact` is not verified: Jan is packed as an AppImage and I did not extract it. If Jan keeps its context at or below 100,000, an answer gets at least 162,136 tokens at 262K, compared with 31,064 at today's 131K.

## 5. Other coding tools on 8080

| Tool / setting | file:line | Value | Caps |
|---|---|---|---|
| OpenCode 2.0.30 `limit.context` / `limit.output` | `SC/configs/usability/opencode/opencode.jsonc:23` (`OPENCODE_CONFIG`, set in opencode-strata:11) | 131072 / 32768 | context / output |
| OpenCode `compaction` block | not found in opencode.jsonc. `~/.config/opencode/` holds only service.json (not read; the jsonc says that folder is not used) | defaults | compaction |
| OpenCode built-in defaults (read from the compiled bundle `~/.local/opt/opencode-2.0.30/bin/opencode`) | session-compaction `initial:{auto:!0,keep:15000}`; `B0` = (limit.input‖limit.context) − compaction.buffer (alias `compaction.reserved`) when set, otherwise − max(⌊10 %⌋, 16000 when ctx ≥ 32000) (`c5=16000`) | trigger today 131,072 − 16,000 = **115,072**; limit.output is **not** subtracted | compaction trigger |
| Codex 0.162.1 `model_context_window` | `SC/configs/usability/codex/config.toml:7`. The live copy is `/home/USER/.codex-strata/config.toml:7` (codex-strata:12 copies it only if missing; the live copy also has a trusted-project block) | 131072 | context |
| Codex auto-compact / output cap | not set in either file. The binary has `model_auto_compact_token_limit`, `model_post_turn_compact_threshold_percent` and `effective_context_window_percent`; their defaults are not verified | built-in defaults | compaction trigger |
| Codex request output cap | none in the config. `wire_api = "responses"` (:18). With no `max_output_tokens`, Strata uses shared max_tokens (none), then the rest of the context (server.py:7928-7929) | none | none |
| Karl's own Codex `~/.codex/config.toml` | no 8080 reference | none | none |
| Claude Code (`~/.claude/settings*.json`), `~/.bashrc`, `~/.profile` | no BASE_URL and no 8080 | not found | none |
| `~/.config` (browsers, Jan, sessions excluded) | only `systemd/user/strata-idle-stop.service` names 8080 (not a client) | not found | none |
| Qoder (`~/.qoder`), `~/.qmind` | no config naming 8080 (one bundled README only) | not found | none |

Not covered: the deep-research runner / LDR client caps (not a coding tool; its folders are off limits).

## 6. Against the target (131,072 answer inside 262,144)

| Place | Today | Blocks the target? |
|---|---|---|
| Strata `--max-context` (P028x.json:23) | 131072 | **Yes.** The whole window is 131,072. Cstar18-single.json:23 (auto fallback) and P021m.json:23 (rollback) would also fall back to 131K |
| Strata server (P028x's) | no output cap of its own; room clamp; answer_room | No, if the prompt is ≤ 131,064 (8 slack). answer_room limits thinking to 98,304 of a 131,072 max_tokens |
| Cstar18 fallback server | fit_max_tokens off | gives a 400 instead of shortening when prompt + max_tokens > ctx |
| DS Harness Qwen contextWindow / maxTokens (cordis.patch.yml:48 / :49) | 131072 / 65536 | **Yes, both.** At 262144 / 131072 with headroom 8192, the trigger is 122,880 (later than today's 57,344) |
| DS Harness DeepSeek (:24 / :25) | 131072 / 32768 | DeepSeek engine is 131072 (DS41-daily.json:7); separate from the Qwen target |
| OpenCode limit.output / limit.context (opencode.jsonc:23) | 32768 / 131072 | **Yes, both.** With context 262144 and no `compaction.buffer`, the trigger becomes 235,930 (only 26,214 left for an answer). `buffer` ≥ 131,080 gives a trigger ≤ 131,064, still later than today's 115,072 |
| Codex model_context_window (config.toml:7) | 131072 | **Yes** (window). The auto-compact default is unverified, so its trigger at 262144 is unknown |
| Jan (assistants max_context_tokens 100000, auto_compact) | no output cap | No; stays as is |

## 7. Pinned host K/V and the expected MemAvailable at 131,072 vs 262,144 (desk computation, 11-14)

**Attention geometry.** From the model's GGUF header (`SC/models/ISTA-GSQ-RCO/IQ3_S/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_S-00001-of-00002.gguf`, read-only, `qwen4exp.*` keys):
- block_count 48, full_attention_interval 4 → **12 full-attention (QSA) layers**. The other 36 are linear (SSM) layers, whose state does not grow with the context.
- head_count_kv 2, key_length 256, value_length 256.
- context_length **262144**: the trained length, so no YaRN is needed.

**K/V per token**, all 12 QSA layers, int8: 12 × 2 × (256 + 256) × 1 B = 12,288 B. The engine's own start line today shows 1,058 B per cell and layer, i.e. about 34 B of int8 scales on top.

| --max-context | K/V data (int8) | as the engine sizes it | in VRAM (`--kv-resident 32768`) | pinned host RAM |
|---|---|---|---|---|
| 131,072 | 1.50 GiB | **1.55 GiB** (the daily's start line: "KV streaming: 32768 of 131072 cells per QSA layer in VRAM, the K/V in 1.55 GiB of pinned RAM", `SC/logs/engine-P028x.log`, 13:01 start) | 0.375 GiB (32768 cells) | 1.55 GiB |
| 262,144 | 3.00 GiB | **3.10 GiB** (2 × 1.55) | 0.375 GiB (unchanged) | 3.10 GiB (+1.55 GiB) |

**Expected MemAvailable with the daily at 262K.** Today, with the daily (131K) loaded, MemAvailable read 35.2 GB (33.6 GiB) at 13:2x on 11-14.
- At load, 262K costs another 1.55 GiB of pinned RAM: ~32.0 GiB (~34.3 GB). That is ~22 GB above the 12 GB floor.
- The worst case is a full chat cache (`--chat-cache-mib 12288`, which holds about three parked ~190K chats at ~3.4 GiB each per the Cstar13-262k note): ~20.0 GiB (~21.5 GB). That is still above the 12 GB floor, but the margin to the 20 GB relief-restart level narrows from ~23.1 GB to ~21.5 GB.

**VRAM.** The resident K/V (32,768 cells) does not change. However, the round-11 262K test (`Cstar13-262k.json` `_comment`) recorded **118 fewer GPU expert slots** at 262K, presumably buffers that scale with the context. Today the 5080 has only ~465-504 MiB free with the daily loaded; the engine warns below 512 MiB. Gap C256 records both cards' free VRAM after each load in its MEMORY line. Each start's expert-slot counts are in its lines/TAG.json. Fewer slots would show up as a decode cost in the normal-length comparison.

# B1 replay corpus: aggregate summary (2026-11-13)

This follows Karl's instruction of 11-13 for B1 (PLAN-MAIN-1113.md B1, PLAN-EXPERIMENTAL-1113.md X6/X10): use real
local-Qwen coding sessions already on disk, exclude anything written by DeepSeek, keep the corpus local, and report only
aggregates. The sessions were picked by script. Those scripts printed only counts, ids and booleans: no chat text,
titles or file names were read into any log or into this summary. Nothing was recorded anew. No GPU or network was used.

- **Corpus (private):** `tmp/r24-b1-private/corpus/b1-corpus-1113.jsonl`, 265 requests,
  sha256 `28adb640cb481507ea0d41c5b8cd1dbcbfdb9ef25b1519e95297fe914abeb804`. The folder is mode 700 and its files 600.
  The weekly export never walks tmp/. It holds a MANIFEST.tsv, a FORMAT.txt for the B1 loader, and stats.json.
- **Not included:** the 6 seeded confirmation requests and the long-research request. The gap driver adds those.
- **B1's arm file is unchanged.** It still names the stand-in.

## Sources scanned and outcome (sessions)

| source | scanned | qualified | DeepSeek-written | non-local model | no model turn | local Qwen, no code | unparseable |
|---|---|---|---|---|---|---|---|
| DS Harness | 15 | **1** | 0 | 8 | 3 | 3 | 0 |
| Jan | 38 | **2** | 6 | 5 | 3 | 22 | 0 |
| voxel run (separate) | - | (= the DS Harness one) | | | | | |

- **The voxel run.** No separate voxel run exists in our results or notes. The model-test suite's single-turn visual
  prompts are test items, not Karl's sessions, so they are not counted. The run is Karl's DS Harness agent session
  with local Qwen (2026-11-06). The two Jan sessions are one-shot local-Qwen runs of one voxel prompt (2026-11-09),
  one at xhigh effort and one at medium.
- **How the model was checked.** Each session was checked against its recorded provider and model. Each assistant
  timestamp was also checked against the 8080 timeline, built from logs/run engine-log headers (which config served
  at the time).
  - Jan's 6 DeepSeek exclusions: 2 threads record the DeepSeek model. The other 4 record the Qwen id but were answered
    while DeepSeek served 8080 (11-06, before the model guard).
  - "Non-local" means the Qwen Cloud preview model (Alibaba provider).
  - No DS Harness session mixes local and non-local models.
- **What counted as code.** DS Harness: a write or edit tool call, or a bash command that writes a file. Jan: a
  fenced block of at least 30 lines, which is a file written in the answer. Short snippets in research answers do
  not count.
- **Single-turn sessions.** None were excluded for being single-turn. Both Jan sessions are single-turn but qualify as
  whole-file writes.

## The qualifying sessions

| | DS Harness agent session | Jan (2 sessions) | all |
|---|---|---|---|
| replay requests (model turns) | 263 (1 user request, agent loop) | 1 + 1 | 265 |
| turns that wrote or edited code | 115: 13 whole-file write calls, 15 edits, 87 file-writing bash commands | 2 (whole-file answers) | 117 (44 %) |
| compactions in the history | 6 (+1 prune), applied as they happened | 0 | |
| effort, max_tokens | xhigh, 32,768 (the original) | xhigh / medium; caps 90,112 / 36,864 (1.25 x the recorded length; Jan sent none) | |
| tools in the body | 26 (DS Harness's own schemas) | none (Jan's MCP list is not stored) | |

- **Multi-turn share:** 1 of 3 sessions, but 263 of 265 requests.
- **File-rewrite share:** 3 of 3 sessions contain whole-file writes.

## Tokens

These use the served build's tokenizer and chat template (`strata-r22p028x` serve/frontend.py and
tools/strata_tokenizer.py, tokenizer `bringup/out/r20a/pack/tokenizer`), encoded the way its server encodes a request.

| per request | n | sum | min | p10 | median | p90 | max |
|---|---|---|---|---|---|---|---|
| replay prompt, DS Harness | 263 | 15,798,689 | 6,619 | 39,646 | 60,984 | 79,931 | 90,011 |
| replay prompt, Jan | 2 | 656 | 309 | | | | 347 |
| recorded generation, DS Harness | 263 | 280,525 | 50 | 116 | 476 | 1,871 | 12,900 |
| recorded generation, Jan | 2 | 99,525 | 27,946 | | | | 71,579 |
| uncached prompt vs the previous request | 265 | 550,527 | 143 | 213 | 896 | 2,947 | 33,517 |

- **Totals:** 15.80 M replay prompt tokens (16.69 M as recorded) and 380,050 generated tokens as recorded.
- **Fidelity:**
  - DS Harness, no images in the history (65 of 263 requests): the counted prompt equals the recorded prompt
    exactly.
  - DS Harness, with images (198 requests): they carry 1-18 screenshots each. These are replaced by a text
    placeholder because B1's server runs without vision; each placeholder stands in for about 570 tokens. In total
    the replay prompts are 5.3 % shorter than recorded.
  - Jan: each prompt is 2,835 tokens short of the recorded one (the tool list that isn't stored).

## Threshold and replay time

**The 3-session threshold is met, narrowly (3 of 3 needed).** Only one session is multi-turn. The other two are
one-shot runs of the same prompt. X10's copy-window evidence would rest mostly on the one agent session, so whether
X10 is marked low-confidence anyway is Karl's call.

**One full pass of the corpus on the daily takes about 45-50 min.**
- **Recorded model time:** 50.0 min for the original runs (DS Harness 39.0 min at 119.8 generated tok/s; Jan
  8.1 + 3.0 min at 150.7 tok/s).
- **Model estimate:** 41-55 min. That is 380 K generated tokens at 165-120 tok/s, plus the 0.55 M uncached prompt
  tokens at about 3,500 tok/s.
- **The stand-in:** the 6 seeded requests add about 1.2 min per start (from the 11-10 confirmation records).

**B1's three starts (OFF1, CAP, OFF2) on the full corpus come to about 2.5 h.** The schedule allows 35-45 min, and the
arm currently allows 20 min at most.
- **Slices in recorded order** (DS Harness requests from the start, by recorded model time):

  | model time | 5 min | 10 min | 15 min | 20 min | 30 min | 39 min (all) |
  |---|---|---|---|---|---|---|
  | requests | 6 | 18 | 48 | 84 | 168 | 263 |

- **Jan one-shots:** 8.1 and 3.0 min each.
- **Lengths can vary.** Seeded replays draw fresh samples, so lengths differ from the recorded ones. The caps are the
  originals (32,768 per agent step), so per-request time limits are advisable.

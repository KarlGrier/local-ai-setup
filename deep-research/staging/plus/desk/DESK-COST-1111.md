# Deep research+ desk study: cost of the thinking calls on Claude (11-11)

Desk only: no GPU, no network, no API key. Data: our 33 Phase 5 final-setup test runs (`results/bench2/runs/*-deep-p5final/*`,
11-07 to 11-09, P028x f4c4f654fb24, final arm: deep, agents/extract/report at medium, verify/checks at xhigh, items setup
critic code fixes read claims steps; 4 open runs at 171 min (o04 o05 o06 + o01), 29 checkable at 47 min). Per-run numbers
come only from each run's own line window of `logs/llm-calls.jsonl` (marks.json `call_log_line0..1`; it equals the run's
calls.jsonl in all 33 runs), allowed fields only. Call sites were named from our own capture files (template text only;
nothing is written out but labels and counts). Karl's own research was not read; the whole-log check (section 1, 5) uses
metadata fields only.

## Bottom line

- **Thinking calls per deep run** (Qwen tokens): open (171 min) median 44 calls, 1.81M prompt (1.22-2.57M), 441K
  completion (408-473K); checkable (47 min) median 30 calls, 549K prompt, 293K completion. Reading (stays on Qwen) is
  87 % of the open runs' prompt tokens (13.1M, 517 calls).
- **Opus 5.5, 5-min TTL:** open runs **$10.39-$16.62** per run (median, low-high bound; all four $8.94-$20.29),
  checkable $4.75-$8.17, all 33 $4.87-$8.46. Fable 5.2 is about 2x: open $20.70-$33.12.
- **What drives it:** output tokens of the citation check and the other report checks, which ran at xhigh on Qwen
  (citation check 0.6-0.7x its prompt in output, the other checks 1.4-1.9x, up to 50K per call). Verify + checks =
  41-56 % of an open run's cost and 35-91 % of a checkable run's (83-87 % at the checkable median). If Claude runs them
  at medium (scaled by Qwen's own medium/xhigh ratio, 0.31), open runs cost $8.36-$12.55 and checkables $3.00-$4.74.
- **Under $4:** no open run in any variant (cheapest open run: $6.12, lean + no lead compaction, low bound). All 33:
  18 % / 0 % (low / high bound, as run); 79 % / 24 % with verify + checks at medium (those are checkables).
- **$50/month buys** (at the median): open-type runs 3.0-4.8 (Opus, 5m), 4.1-6.1 (lean build), 1.5-2.4 (Fable);
  checkable-type 6.1-10.5 (Opus), 10.5-16.6 (lean).
- **TTL: use the 5-minute TTL.** 94 % of lead-turn gaps are under 5 min (91 % of the prefix tokens at risk); the 1-hour
  TTL was cheaper in only 2 of 33 runs (h12, h13) and costs $0.66-$1.96 more per open run (every new token is written
  at $8 instead of $5). Caching overall saves only 5-11 %, because the expensive calls are one-shots.
- **Lead compaction:** keep it on the thinking side if kept, but on Claude it is cheaper to stop compacting the lead
  (1M context): on top of the wrap-up fix it saves $0.8-$1.5 per open run at the median ($2.8-$4.3 on o05, which
  compacted 6 times); the lead's input then peaks at ~201K tokens.

## 1. Classification

The proxy's cls cannot route on its own: `agent` holds lead AND subagent turns, `other` holds lead AND subagent wrap-ups,
`verify` holds the citation check AND five other report checks. Route in LDR by the middleware role
(`DeepAgentMiddleware(role="lead"|"sub")`) and by report.py's `_llm(kind)`, or in the proxy by the system prompt.

| call site (code) | proxy cls | calls in 33 runs | side | evidence / note |
|---|---|---|---|---|
| Lead turn: strategy `analyze_topic` -> `create_agent` (langgraph_agent_strategy.py ~3007-3039, role="lead"); system "You are a research assistant writing a research report." + LEAD_ADDENDUM; tools incl. `research_subtopic` (~2717) | agent | 238 | **thinking** | 1 lead conv per run (33/33); whole log: 215 lead convs, all carry research_subtopic, all start at n_msgs 2 |
| Lead wrap-up: middleware `before_model` adds WRAP_UP_LEAD, `wrap_model_call` sends tools=[] | other | 4 | **thinking** | same conv id as the lead turns (system + task kept); sent with no effort (server default) |
| Fallback synthesis: strategy `_synthesize_from_collector` (~3213), "Synthesize a comprehensive answer to:" | other | 0 | thinking | lead's answer when the agent stream fails; 1 call in our baseline arm only |
| Subagent turn: `_make_research_subtopic_tool` (~1505) -> `create_agent` (~1757, role="sub"), SUBAGENT_PROMPT; research_subtopic excluded (~1594) | agent | 1,388 | **reading** | whole log: 1,326 sub convs, none with research_subtopic; no conv has both tool sets |
| Subagent wrap-up (WRAP_UP_SUB, no tools) | other | 60 | reading | conv shared with that subagent's turns |
| Page extraction (fetch_content, lead's and subagents'; EXTRACT_MARK) | extract | 1,262 | **reading** | Karl's definition |
| Lead compaction: middleware `_summarise`, COMPACT_PROMPT, `<task>` = the question | compact | 16 (7 runs) | **thinking (recommended), or drop it on Claude** | writes the lead's memory; see section 3 |
| Subagent compaction: same, `<task>` = the subtopic | compact | 136 | reading | |
| Report outline / sections / opening: report.py `_llm` (REPORT_MARK) | report | 34 / 213 / 33 | **thinking** | final report |
| Citation check: report.py verify, VERIFY_JOINT_PROMPT | verify | 437 | **thinking** | Karl's definition |
| Setup check (setup.py SETUPCHECK_PROMPT, report.py ~680/822) | verify | 33 | thinking (flag) | judges the report against Karl's setup facts |
| Critic (advisory.py CRITIC_PROMPT) | verify | 33 | thinking (flag) | |
| Arithmetic check (checks.py ARITH_PROMPT) | verify | 33 | thinking (flag) | |
| Consistency check (CONSIST_PROMPT, CONSIST_FOCUS_PROMPT) | verify | 33 + 4 | thinking (flag) | |
| Version check (VERSION_PROMPT) + engine-dirs pick (ENGINE_DIRS_PROMPT) | verify | 6 + 4 | thinking; engine_dirs **ambiguous** | engine_dirs only picks code folders for the version check; could stay on Qwen |
| verify2 (advisory VERIFY2), not-yet FIND/JUDGE, tried MAP/MERGE | verify | 0 (off) | not-yet -> thinking, tried -> reading | all start with VERIFY_MARK |
| LDR citation-handler answer ("Using the previous knowledge and new sources...") | other | 0 | n/a | pristine LDR only (33 in our baseline arm) |
| Relevance filters, journal-quality filter (search_engine_base `_filter_for_relevance`) | other | 0 | reading if ever on | off: run-ldr.sh disables the specialised engine tools; S2's filter off per account; journal reputation off |
| Reader, item 6 (reading.py) | - | 0 | - | fetches only, no model call |

Whole-log metadata check (57,692 calls, 28,671 convs, meta_check.json): cls=other = 92 lead wrap-ups + 503 subagent
wrap-ups (conv shared with a tool-bearing conv) + 320 stand-alone calls (312 with n_msgs 1). None of the stand-alone
kind occurs in the 33 deep runs; in our baseline runs they are LDR's citation-handler answer and the fallback synthesis.

**Recommendations.** The four checks marked "flag" (setup, critic, arithmetic, consistency) plus version are report
verification, so thinking, but they are the most output-heavy group (xhigh; 1.4-1.9x their prompt in output) and the
only real choice in the list: with them on Qwen the median run drops from $10.39-$16.62 to $7.72-$11.87 (open) and
from $4.75-$8.17 to $3.93-$6.19 (checkable) (Opus, 5m). Lead compaction belongs with the lead (its notes are what the
lead remembers), or is better dropped on Claude (section 3). Subagent compaction stays with its subagent (reading).

## 2. Per-run tokens

### Qwen tokens per run by class (median over runs: calls / prompt / completion / Strata-cached)

| class | side | open (4) | checkable (29) |
|---|---|---|---|
| lead | thinking | 14 / 627K / 17K / 351K | 4 / 48K / 2K / 32K |
| compact_lead | thinking | 2 / 104K / 43K / 0 | 0 / 0 / 0 / 0 |
| report | thinking | 11 / 672K / 71K / 0 | 8 / 131K / 17K / 0 |
| verify | thinking | 12 / 286K / 122K / 0 | 15 / 264K / 196K / 0 |
| checks | thinking | 7 / 120K / 173K / 0 | 4 / 41K / 79K / 0 |
| thinking | **sum** | 44 / 1,806K / 441K / 351K | 30 / 549K / 293K / 32K |
| sub | reading | 267 / 9,895K / 196K / 7,586K | 0 / 0 / 0 / 0 |
| extract | reading | 211 / 1,577K / 218K / 0 | 3 / 21K / 2K / 0 |
| compact_sub | reading | 30 / 1,071K / 316K / 0 | 0 / 0 / 0 / 0 |
| reading | **sum** | 517 / 13,122K / 735K / 7,586K | 3 / 21K / 2K / 0 |

Strata's prefix cache already served 56 % of the lead's prompt tokens (open) and 77 % of the subagents'; one-shot
calls get none. Chars per Qwen token on the thinking prompts: lead 2.88 (tool schemas carry tokens but no chars),
lead compaction 2.93, report 3.24, verify 3.52, checks 3.42 (summary.json).

### Per run (Qwen tokens; thinking classes; Opus 5.5 cost with the 5-min TTL, low-high bound)

| run | kind | lead turns (+wrap) | lead compactions | subagents | lead prompt / compl | report prompt / compl | verify prompt / compl | checks prompt / compl | lead-compact prompt / compl | claims checked | Opus 5m |
|---|---|---|---|---|---|---|---|---|---|---|---|
| h11 | checkable | 8 (+0) | 0 | 0 | 149K / 4K | 118K / 18K | 311K / 230K | 41K / 84K | 0 / 0 | 120 of 125 | $5.36-$9.32 |
| h12 | checkable | 10 (+0) | 0 | 4 | 260K / 7K | 435K / 32K | 120K / 32K | 54K / 41K | 0 / 0 | 30 of 184 | $4.02-$6.03 |
| h13 | checkable | 14 (+0) | 0 | 4 | 416K / 6K | 347K / 34K | 180K / 42K | 65K / 42K | 0 / 0 | 32 of 161 | $4.11-$6.22 |
| h14 | checkable | 14 (+0) | 0 | 0 | 428K / 7K | 260K / 19K | 550K / 236K | 49K / 75K | 0 / 0 | 120 of 120 | $7.14-$11.65 |
| h15 | checkable | 4 (+0) | 0 | 0 | 47K / 1K | 45K / 11K | 196K / 150K | 32K / 68K | 0 / 0 | 90 of 90 | $3.47-$6.13 |
| h16 | checkable | 9 (+0) | 0 | 0 | 178K / 5K | 192K / 20K | 398K / 234K | 41K / 75K | 0 / 0 | 120 of 126 | $6.01-$10.15 |
| h17 | checkable | 8 (+0) | 0 | 0 | 112K / 3K | 94K / 11K | 250K / 133K | 29K / 82K | 0 / 0 | 77 of 77 | $3.87-$6.62 |
| h18 | checkable | 7 (+0) | 0 | 0 | 120K / 3K | 129K / 16K | 264K / 205K | 36K / 79K | 0 / 0 | 120 of 128 | $4.87-$8.46 |
| h19 | checkable | 4 (+0) | 0 | 0 | 39K / 1K | 80K / 18K | 316K / 250K | 44K / 79K | 0 / 0 | 120 of 120 | $5.27-$9.28 |
| h20 | checkable | 7 (+0) | 0 | 0 | 96K / 3K | 215K / 22K | 322K / 240K | 56K / 92K | 0 / 0 | 120 of 139 | $6.03-$10.35 |
| c03 | checkable | 3 (+0) | 0 | 0 | 31K / 782 | 55K / 13K | 246K / 121K | 33K / 40K | 0 / 0 | 101 of 101 | $3.14-$5.30 |
| c04 | checkable | 3 (+0) | 0 | 0 | 34K / 756 | 81K / 14K | 234K / 166K | 33K / 63K | 0 / 0 | 113 of 113 | $3.89-$6.76 |
| c06 | checkable | 3 (+0) | 0 | 0 | 31K / 2K | 71K / 13K | 255K / 199K | 34K / 68K | 0 / 0 | 118 of 118 | $4.30-$7.56 |
| c08 | checkable | 3 (+0) | 0 | 0 | 31K / 1K | 140K / 22K | 403K / 177K | 53K / 66K | 0 / 0 | 120 of 215 | $5.07-$8.46 |
| c10 | checkable | 3 (+0) | 0 | 0 | 30K / 732 | 54K / 10K | 297K / 144K | 29K / 65K | 0 / 0 | 106 of 106 | $3.77-$6.45 |
| c12 | checkable | 3 (+0) | 0 | 0 | 36K / 783 | 211K / 20K | 350K / 220K | 41K / 88K | 0 / 0 | 120 of 153 | $5.75-$9.77 |
| c13 | checkable | 2 (+0) | 0 | 0 | 17K / 711 | 85K / 18K | 328K / 227K | 38K / 89K | 0 / 0 | 120 of 147 | $5.18-$9.08 |
| c15 | checkable | 5 (+0) | 0 | 0 | 66K / 2K | 139K / 15K | 196K / 196K | 36K / 80K | 0 / 0 | 98 of 98 | $4.49-$7.90 |
| c18 | checkable | 4 (+0) | 0 | 0 | 46K / 1K | 131K / 15K | 256K / 216K | 33K / 78K | 0 / 0 | 109 of 109 | $4.84-$8.46 |
| c19 | checkable | 3 (+0) | 0 | 0 | 36K / 809 | 128K / 17K | 414K / 213K | 43K / 69K | 0 / 0 | 120 of 167 | $5.40-$9.12 |
| c21 | checkable | 4 (+0) | 0 | 0 | 46K / 1K | 72K / 12K | 209K / 199K | 30K / 83K | 0 / 0 | 100 of 100 | $4.26-$7.60 |
| c23 | checkable | 4 (+0) | 0 | 0 | 48K / 1K | 149K / 12K | 280K / 180K | 30K / 92K | 0 / 0 | 100 of 100 | $4.75-$8.17 |
| c26 | checkable | 11 (+0) | 0 | 0 | 269K / 5K | 141K / 16K | 353K / 193K | 43K / 96K | 0 / 0 | 120 of 132 | $5.48-$9.30 |
| c28 | checkable | 4 (+0) | 0 | 0 | 43K / 2K | 77K / 17K | 246K / 183K | 38K / 91K | 0 / 0 | 120 of 127 | $4.42-$7.80 |
| c30 | checkable | 3 (+0) | 0 | 0 | 31K / 1K | 247K / 18K | 354K / 197K | 45K / 98K | 0 / 0 | 120 of 162 | $5.76-$9.69 |
| o04 | open | 4 (+1) | 2 | 14 | 258K / 17K | 716K / 81K | 227K / 73K | 162K / 224K | 69K / 33K | 44 of 346 | $9.88-$15.84 |
| o05 | open | 20 (+1) | 6 | 11 | 1,121K / 18K | 665K / 46K | 493K / 190K | 89K / 109K | 200K / 111K | 118 of 264 | $13.07-$20.29 |
| o06 | open | 5 (+1) | 1 | 11 | 277K / 16K | 478K / 79K | 334K / 160K | 90K / 138K | 45K / 15K | 100 of 230 | $8.94-$14.48 |
| p5c1b | checkable | 8 (+0) | 1 | 5 | 201K / 6K | 391K / 25K | 193K / 41K | 56K / 41K | 31K / 3K | 30 of 163 | $4.22-$6.30 |
| p5c2 | checkable | 20 (+0) | 2 | 4 | 674K / 9K | 401K / 22K | 168K / 40K | 43K / 36K | 63K / 6K | 33 of 109 | $4.62-$6.80 |
| p5c5 | checkable | 14 (+0) | 1 | 0 | 466K / 9K | 297K / 26K | 399K / 212K | 49K / 84K | 48K / 7K | 120 of 141 | $7.01-$11.47 |
| p5c6 | checkable | 4 (+0) | 0 | 0 | 52K / 2K | 60K / 12K | 195K / 145K | 27K / 94K | 0 / 0 | 84 of 84 | $3.75-$6.65 |
| o01 | open | 20 (+1) | 3 | 9 | 977K / 46K | 680K / 62K | 238K / 85K | 149K / 208K | 139K / 54K | 53 of 258 | $10.90-$17.40 |

Report and verify sizes per call (all 33 runs): section median 21K prompt / 2.2K completion (max 65K / 8K); outline
median 7.6K (max 94,449 = the outline budget, 5 calls) / 1.6K (max 25K); opening 9.3K / 2.1K; citation-check batch
median 20.8K / 12.5K at xhigh (max 36K / 29K); setup check 10.8K / 0.4K (max 30K / 50K); arithmetic 9.8K / 28K;
consistency 10.7K / 33K; critic 9.7K / 13K.

## 3. Lead turns, gaps, compaction

Lead turns per run: 2-20 (median 4; open 4, 5, 20, 20). Lead compactions: 16, in 7 runs (o05 6, o01 3, o04 2, p5c2 2,
o06 1, p5c1b 1, p5c5 1), at lead prompts of 42-79K (median 52K); the next lead turn is still 32-80K (median 57K)
because the subagent reports that arrive with it are kept verbatim. Each one rewrites the history (cache break) and
costs a 15-61K-token compaction call with 3-25K of output.

### Start-to-start gaps between consecutive lead requests

| set | gaps | p10 | p25 | p50 | p75 | p90 | max | <= 5 min | 5-60 min | > 60 min | prefix tokens at <= 5 / 5-60 / > 60 min |
|---|---|---|---|---|---|---|---|---|---|---|---|
| all 33 runs | 209 | 5 s | 7 s | 11 s | 21 s | 71 s | 107 min | 196 | 9 | 4 | 91% / 8% / 1% |
| open | 49 | 7 s | 17 s | 45 s | 151 s | 2289 s | 107 min | 40 | 5 | 4 | 85% / 12% / 3% |
| checkable | 160 | 5 s | 6 s | 10 s | 14 s | 21 s | 28 min | 156 | 4 | 0 | 95% / 5% / 0% |
| next turn appends only (cacheable) | 193 | 5 s | 7 s | 10 s | 17 s | 33 s | 106 min | 187 | 3 | 3 | 96% / 3% / 1% |
| a lead compaction in the gap | 16 | 62 s | 123 s | 168 s | 1629 s | 2508 s | 107 min | 9 | 6 | 1 | 60% / 35% / 5% |

The 13 gaps over 5 min are the lead waiting on research_subtopic (subagents run up to 60 min). 7 of them end in a
history rewrite (the cache breaks anyway) and 4 last over an hour (both TTLs miss). Only three waits would hit with
the 1-hour TTL and miss with 5 min (h12 and h13: 27 min, 39-41K prefix; o01: 5.5 min), and the 1-hour TTL is cheaper
overall only in h12 and h13. A keep-alive (re-send the last lead request with max_tokens 0 every 4.5 min while
research_subtopic runs, a read each time) saves up to $0.16-$0.21 per run (5 runs gain); optional.

**TTL recommendation: 5 minutes** on the lead conversation, keep-alive optional. Two build points: keep the tool list on
the wrap-up turn (send tool_choice none instead of tools=[]: tools render first, so dropping them misses the whole
cache; saves $0.34-$0.50 in 3 of the 4 open runs; o01's wrap-up came 5.5 min after its last turn, a miss anyway),
and put a breakpoint at the end of system + tools + task so a compaction still reads the head.

## 4. Cost of the thinking calls

### Cost per run (median [p25-p75] min-max; share < $4; runs per $50 at the median), low / high bound


**Claude Opus 5.5**

| caching | group | low bound | high bound | < $4 (low / high) | runs per $50 (low / high) |
|---|---|---|---|---|---|
| (a) none | open (4) | $11.69 [$9.75-$13.79] $8.98-$15.02 | $18.32 [$15.64-$21.20] $14.53-$22.85 | 0% / 0% | 4.3 / 2.7 |
| (a) none | checkable (29) | $5.17 [$4.38-$5.85] $3.21-$8.57 | $8.58 [$7.10-$9.80] $5.40-$13.54 | 17% / 0% | 9.7 / 5.8 |
| (a) none | all (33) | $5.24 [$4.55-$6.36] $3.21-$15.02 | $8.94 [$7.66-$10.46] $5.40-$22.85 | 15% / 0% | 9.5 / 5.6 |
| (b) 5-min TTL | open (4) | $10.39 [$9.64-$11.45] $8.94-$13.07 | $16.62 [$15.50-$18.12] $14.48-$20.29 | 0% / 0% | 4.8 / 3.0 |
| (b) 5-min TTL | checkable (29) | $4.75 [$4.11-$5.40] $3.14-$7.14 | $8.17 [$6.65-$9.30] $5.30-$11.65 | 21% / 0% | 10.5 / 6.1 |
| (b) 5-min TTL | all (33) | $4.87 [$4.22-$5.76] $3.14-$13.07 | $8.46 [$6.76-$9.77] $5.30-$20.29 | 18% / 0% | 10.3 / 5.9 |
| (c) 1-hour TTL | open (4) | $11.39 [$10.60-$12.53] $9.60-$14.59 | $17.92 [$16.74-$19.54] $15.34-$22.25 | 0% / 0% | 4.4 / 2.8 |
| (c) 1-hour TTL | checkable (29) | $4.89 [$4.08-$5.46] $3.18-$7.32 | $8.24 [$6.73-$9.44] $5.36-$11.89 | 24% / 0% | 10.2 / 6.1 |
| (c) 1-hour TTL | all (33) | $5.03 [$4.31-$5.81] $3.18-$14.59 | $8.53 [$6.84-$9.85] $5.36-$22.25 | 21% / 0% | 9.9 / 5.9 |
| (b') 5-min + keep-alive | open (4) | $10.39 [$9.64-$11.44] $8.93-$13.05 | $16.61 [$15.49-$18.11] $14.47-$20.26 | 0% / 0% | 4.8 / 3.0 |
| (b') 5-min + keep-alive | checkable (29) | $4.75 [$3.95-$5.40] $3.14-$7.14 | $8.17 [$6.65-$9.30] $5.30-$11.65 | 28% / 0% | 10.5 / 6.1 |
| (b') 5-min + keep-alive | all (33) | $4.87 [$4.22-$5.76] $3.14-$13.05 | $8.46 [$6.76-$9.77] $5.30-$20.26 | 24% / 0% | 10.3 / 5.9 |

**Claude Fable 5.2**

| caching | group | low bound | high bound | < $4 (low / high) | runs per $50 (low / high) |
|---|---|---|---|---|---|
| (a) none | open (4) | $23.38 [$19.50-$27.58] $17.96-$30.04 | $36.65 [$31.27-$42.39] $29.06-$45.71 | 0% / 0% | 2.1 / 1.4 |
| (a) none | checkable (29) | $10.33 [$8.77-$11.70] $6.42-$17.15 | $17.16 [$14.21-$19.60] $10.80-$27.09 | 0% / 0% | 4.8 / 2.9 |
| (a) none | all (33) | $10.48 [$9.09-$12.72] $6.42-$30.04 | $17.88 [$15.32-$20.92] $10.80-$45.71 | 0% / 0% | 4.8 / 2.8 |
| (b) 5-min TTL | open (4) | $20.70 [$19.26-$22.75] $17.86-$26.02 | $33.12 [$30.97-$36.05] $28.93-$40.41 | 0% / 0% | 2.4 / 1.5 |
| (b) 5-min TTL | checkable (29) | $9.49 [$8.15-$10.80] $6.27-$14.20 | $16.34 [$13.29-$18.55] $10.60-$23.20 | 0% / 0% | 5.3 / 3.1 |
| (b) 5-min TTL | all (33) | $9.72 [$8.42-$11.52] $6.27-$26.02 | $16.90 [$13.46-$19.53] $10.60-$40.41 | 0% / 0% | 5.1 / 3.0 |
| (c) 1-hour TTL | open (4) | $22.69 [$21.18-$24.91] $19.18-$29.05 | $35.73 [$33.46-$38.88] $30.66-$44.32 | 0% / 0% | 2.2 / 1.4 |
| (c) 1-hour TTL | checkable (29) | $9.76 [$8.08-$10.92] $6.36-$14.55 | $16.48 [$13.45-$18.85] $10.72-$23.67 | 0% / 0% | 5.1 / 3.0 |
| (c) 1-hour TTL | all (33) | $9.95 [$8.61-$11.62] $6.36-$29.05 | $17.04 [$13.67-$19.70] $10.72-$44.32 | 0% / 0% | 5.0 / 2.9 |
| (b') 5-min + keep-alive | open (4) | $20.69 [$19.23-$22.73] $17.79-$25.92 | $33.11 [$30.92-$36.02] $28.85-$40.28 | 0% / 0% | 2.4 / 1.5 |
| (b') 5-min + keep-alive | checkable (29) | $9.49 [$7.78-$10.80] $6.27-$14.20 | $16.34 [$13.29-$18.55] $10.60-$23.20 | 0% / 0% | 5.3 / 3.1 |
| (b') 5-min + keep-alive | all (33) | $9.72 [$8.42-$11.52] $6.27-$25.92 | $16.90 [$13.46-$19.53] $10.60-$40.28 | 0% / 0% | 5.1 / 3.0 |

### Cost split, Opus 5.5, 5-min TTL (median per run, low-high)

| group | lead | lead compaction | report | verify | checks | total |
|---|---|---|---|---|---|---|
| open | $1.79-$2.57 | $0.85-$1.41 | $3.11-$4.42 | $2.37-$3.93 | $2.20-$4.07 | $10.39-$16.62 |
| checkable | $0.11-$0.15 | $0.00-$0.00 | $0.65-$0.96 | $3.01-$5.31 | $0.94-$1.76 | $4.75-$8.17 |

### Variants (median per run, low-high bound; 5-min TTL unless named)

| variant | model | open | checkable | all | < $4 all (low / high) |
|---|---|---|---|---|---|
| as simulated (b) | opus55 | $10.39-$16.62 | $4.75-$8.17 | $4.87-$8.46 | 18% / 0% |
| as simulated (b) | fable52 | $20.70-$33.12 | $9.49-$16.34 | $9.72-$16.90 | 0% / 0% |
| wrap-up keeps its tool list (tool_choice none) | opus55 | $10.21-$16.38 | $4.75-$8.17 | $4.87-$8.46 | 18% / 0% |
| wrap-up keeps its tool list (tool_choice none) | fable52 | $20.33-$32.64 | $9.49-$16.34 | $9.72-$16.90 | 0% / 0% |
| lead compaction stays on Qwen | opus55 | $9.54-$15.21 | $4.75-$8.17 | $4.87-$8.46 | 18% / 0% |
| lead compaction stays on Qwen | fable52 | $19.00-$30.31 | $9.49-$16.34 | $9.72-$16.90 | 0% / 0% |
| no lead compaction (Claude's 1M context; wrap-up keeps tools) | opus55 | $9.41-$14.89 | $4.75-$8.17 | $4.87-$8.46 | 18% / 0% |
| no lead compaction (Claude's 1M context; wrap-up keeps tools) | fable52 | $18.61-$29.52 | $9.49-$16.34 | $9.72-$16.90 | 0% / 0% |
| setup/critic/arith/consist/version checks stay on Qwen | opus55 | $7.72-$11.87 | $3.93-$6.19 | $4.09-$6.74 | 48% / 0% |
| setup/critic/arith/consist/version checks stay on Qwen | fable52 | $15.36-$23.63 | $7.85-$12.37 | $8.06-$13.47 | 0% / 0% |
| verify + checks on Claude at medium (Qwen xhigh completion x 0.31) | opus55 | $8.36-$12.55 | $3.00-$4.74 | $3.40-$5.02 | 79% / 24% |
| verify + checks on Claude at medium (Qwen xhigh completion x 0.31) | fable52 | $16.62-$24.98 | $6.01-$9.47 | $6.78-$9.99 | 3% / 0% |
| lean: vmed + wrap-up keeps tools | opus55 | $8.17-$12.31 | $3.00-$4.74 | $3.40-$5.02 | 79% / 24% |
| lean: vmed + wrap-up keeps tools | fable52 | $16.25-$24.50 | $6.01-$9.47 | $6.78-$9.99 | 3% / 0% |
| lean + no lead compaction | opus55 | $7.35-$10.78 | $3.00-$4.74 | $3.40-$5.02 | 82% / 24% |
| lean + no lead compaction | fable52 | $14.50-$21.29 | $6.01-$9.47 | $6.78-$9.99 | 3% / 0% |
| citation check at its 120-claim cap (runs the time plan cut) | opus55 | $12.92-$20.40 | $5.18-$9.08 | $5.36-$9.28 | 18% / 0% |
| citation check at its 120-claim cap (runs the time plan cut) | fable52 | $25.77-$40.70 | $10.36-$18.15 | $10.69-$18.54 | 0% / 0% |
| vmed + 120-claim cap | opus55 | $10.10-$15.07 | $3.00-$4.74 | $3.40-$5.10 | 70% / 24% |

1-hour minus 5-minute TTL per open run: +$0.66 to +$1.96. Caching (5m) is cheaper than no caching in 33/33 runs, but
for the lead alone it can cost more: o04's lead (4 turns, long gaps, 2 compactions) is $1.44 cached vs $1.20 uncached
(every miss is written at 1.25x).

## 5. Large calls (worst-case reservation)

- 33 runs, 1,121 thinking calls: **none over 100K Qwen tokens**; 9 (in 4 runs) over 100K at the high bound (x1.3):
  5 outline calls at the 94,449-token outline budget and 4 lead calls at 77-83K.
- Largest thinking call: outline 94,449 Qwen tokens (Claude 94-123K), up to 25K completion. Largest lead call 83,280
  (o06 wrap-up). Largest completion 49,895 (setup check at xhigh). max_tokens asked: 30,000 for agent turns and
  compaction, up to 60,000 for report / verify / checks.
- Whole proxy log (metadata only, every proxied call): lead up to 129,795 (127,106 since 11-07; 11 lead calls over
  100K since 11-07), report 121,866 (100,465 since 11-07), verify 96,031. So lead calls over 100K do happen outside
  our test runs.
- Code limits: report calls are cut at 131,072 - 8,192 - 1,024 = 121,856 tokens (report.py `_llm`); agent calls stay
  under 131,072 - 30,000 - 512 = 100,560 (middleware.py). Claude input <= 1.3 x 121,856 = ~158K.
- **Per-call reservation (uncached):** Opus 158K x $4 + 60K x $20 = $0.63 + $1.20 = **$1.83**; Fable $3.67. Costliest
  call actually seen (Opus, high bound, uncached): $1.14 (setup check, 26.5K in / 49.9K out). Without lead compaction
  the lead's input reaches ~201K (o05, high bound): $0.80 uncached + 30K x $20 = $1.40.
- Per-run maximum seen: Opus 5m $13.07 (low) / $20.29 (high), o05; $21.10 with the 120-claim citation check. Fable
  $40.41.

## 6. Assumptions

1. Thinking = lead turns + lead wrap-up + lead compaction + report (outline, sections, opening) + citation check +
   setup / critic / arithmetic / consistency / version checks (and engine_dirs). Reading = subagent turns and
   wrap-ups, all extraction, subagent compaction. Everything else does not occur in these runs.
2. Claude input = 1.0x (low) to 1.3x (high) Qwen's prompt tokens; output = 0.5x (low) to 1.0x (high) Qwen's completion
   tokens (reasoning included). The chars check (2.9-3.5 chars per Qwen token here; 3.5-4 for English on Claude, the
   newer tokenizer up to ~1.35x more) puts Claude at roughly 0.75-1.35x, so the low end of the input range is the more
   likely one.
3. The main tables apply the output range to what Qwen actually generated, including the xhigh verify / check calls
   (an "Opus at high effort" proxy). "vmed" scales those calls' completions by 0.31 first: Qwen's own medium/xhigh
   ratio on citation-check calls (completion per prompt token 0.19-0.225 at medium in our 10-18/19 *-deep-medium runs,
   0.59-0.74 at xhigh).
4. Prices per MTok: Opus 5.5 in $4, out $20, write $5 (5m) / $8 (1h), read $0.20; Fable 5.2 in $8, out $40, write $10
   / $16, read $0.20. Minimum cacheable prefix 512 tokens.
5. Lead cache (turn by turn, from start times): a request reads the previous lead request's whole input when the history
   was only appended to (checked message by message in the captures), the tool list is the same, and the previous
   request or a keep-alive started within the TTL; everything new is written. **One deviation from the brief:** the
   cached prefix is the previous request's input, not input + output, because the API writes cache entries from
   request inputs; the previous output is a write on the next turn. The brief's rule would make the lead 1-2 % cheaper
   (open median $1.79 -> $1.77, low). After a compaction only the head (system + tools + task, ~3.5K) is read.
6. Claude keeps the lead's thinking blocks in the history (Opus 5.5 preserves them), so earlier thinking (o x Qwen's
   reasoning share of each turn) is added to later lead inputs until a compaction; worth ~1.5 % of the lead cost.
7. One-shot calls (report, verify, checks, lead compaction) are separate conversations: only the prefix shared with
   the previous call of the same kind is cached (a breakpoint at its end) when >= 512 tokens and within the TTL; the
   rest is plain input. Measured shared prefixes: sections ~1.8K tokens (cached), citation check ~130 (its whole
   instruction text is ~350 tokens, under 512 even as a system block), lead compaction ~280, outline retry 94K (1 case,
   not cached by this rule).
8. Timing, turn counts, compactions and claims checked are as measured on Qwen. On Claude the lead and report stage
   would run at another speed and Qwen would be freed for the subagents. The citation check was cut by the Qwen time
   plan in 8 runs (all 4 open runs: 44 / 118 / 100 / 53 claims); the "cap120" rows scale those runs' check to the
   120-claim cap (o04 x2.7, o01 x2.3).
9. 47-min checkable runs are a different shape from Karl's 180-min deep jobs; the open rows are the closer match
   (n = 4, so treat their spread as rough).

## Files

- `map_calls.py` -> `calls_p5final.jsonl` (one row per call: allowed metadata + site label + prefix-reuse numbers; no
  text), `map_problems.txt` (empty: every log call matched a captured call, every conv id re-computed equal).
- `meta_check.py` -> `meta_check.json` (whole-log metadata check: tool sets per conv, cls=other, large calls).
- `analyze.py` -> `per_run.json` (per run: tokens by class, lead turns, gaps, compactions, costs for every model x
  bound x caching x variant), `summary.json` (medians, spreads, gaps, large calls).
- `make_tables.py` -> the tables above. CPU work ran under nogap-run.sh (`run.log`, `analyze.log`).

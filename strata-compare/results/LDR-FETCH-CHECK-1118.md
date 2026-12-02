# LDR page fetching: how it works, how well, where paid credits go, and Firecrawl Local (11-18)

Read-only check. Nothing was installed, started, stopped or changed. No paid API was called. Scripts and raw
aggregates: `work/day-1118/ldr-fetch/` (fetch_aggregate.py, tables.py, by_set.py; out/aggregate.json, out/tables.txt,
out/by_set.txt).

Labels: **[code]** = read from the installed code, **[measured]** = counted by my scripts on bench2 test runs,
**[doc]** = taken from our own write-ups, **[public]** = the project's own claims on the web.

## Short answer

- LDR fetches every page itself with `requests` (no browser). It extracts text with trafilatura and newspaper4k,
  then readability and justext, then BeautifulSoup's get_text. PDFs go through pypdf. JavaScript rendering is off
  and no Chromium is installed. **[code]**
- On 219 test runs (10-18 to 11-09; 33,409 distinct page URLs): **75.0 % came back with text, 23.2 % failed and 1.8 %
  were empty.** About **4.9 %** of the pages that came back were junk by my heuristic. So about 71 % of the pages
  were usable. **[measured]**
- Most failures were the site refusing us. Of the failures that logged an HTTP status: **403 59 %, 404 19 %,
  429 11 %, 202 (bot challenge) 7 %**. Timeouts and connection errors were rare (about 1 %). **[measured]**
- **Paid credits for page content: 0.** Every paid call is a search: Tavily basic or Exa Lite. Neither is used
  in place of a fetch. **[code]** The test runs sent 384 Tavily and 288 Exa searches, all in item 7
  (10-31 to 11-05). No test run used paid search after 11-05. **[measured]**
- **Firecrawl Local: no trial now.** (a) It cannot cut paid credits, because none go to content, and it sends search
  to Firecrawl's cloud. (b) At best it could rescue part of the ~4 % empty or junk pages and the 202 challenge
  pages, and only with a Chrome install. It has no answer to the 403s, 404s and 429s, which are most of the losses.
  It is 7 days old (merged 11-11), with no prebuilt binaries and no human review shown.

## 1. How LDR fetches pages today [code]

Paths below are in `~/ai/deep-research/.venv/lib/python3.12/site-packages/local_deep_research/` unless they say
otherwise. The local patches (`patches/ldr/0003`, `0004`, `0006`) are installed and win over upstream.

- **Who fetches.** The agents' `fetch_content` tool runs in mode `summary_focus_query`. A model call extracts what is
  relevant to a focus (`advanced_search_system/strategies/langgraph_agent_strategy.py:2112-2113`). The deep
  profile's background reader also fetches every cited page that was not opened, up to 400 a run, plus 2
  primary-source links per page (`deep/reading.py:33-35`). Both use `_fetch_raw_content`, which has a page cache for
  successes only (`advanced_search_system/tools/fetch/__init__.py:346-368`, `deep/evidence.py:149-152`).
- **Downloader.** `ContentFetcher` (`content_fetcher/fetcher.py`) sorts each URL into arXiv, PubMed, Semantic
  Scholar, bioRxiv, a direct PDF or HTML (`:77-160`). It fetches **one page at a time per process**, because of
  patch 0004's lock against the 10-18 lxml heap corruption (`:22-26, 216-224`). HTML goes to `AutoHTMLDownloader`
  (`research_library/downloaders/playwright_html.py:1226`). That calls `HTMLDownloader._fetch_html`
  (`research_library/downloaders/html.py:129-196`), a streamed `requests` GET through LDR's `SafeSession`
  (`security/safe_requests.py:444`, a `requests.Session`).
  Library: **requests 2.32.5**. httpx and aiohttp are installed but not used on this path.
- **Accepted answers.** Only an HTTP 200 with `text/html` or `application/xhtml` is accepted (`html.py:147-172`).
  Every other status fails, 202 included. So does a 200 carrying text/plain, markdown, JSON or XML.
- **Extra requests.** A success is fetched a second time for metadata (`fetcher.py:393-395` -> `html.py:252-256`). A
  failure gets one more raw GET to look for SPA signals (`playwright_html.py:1289-1298`).
- **Extraction** (`research_library/downloaders/extraction/pipeline.py`):
  - trafilatura (markdown, tables kept) and newspaper4k run one after the other; the better score wins (`:59-86`,
    `:141-154`; `trafilatura_extractor.py:22-23`);
  - if both fail: readability, then justext (`:198`), then `soup.get_text()` (`:238`);
  - at least 50 characters are needed (`:31`);
  - text under 1,000 characters gets JSON-LD / OpenGraph metadata added (`:34`).
- **PDFs.** A direct PDF link (path ends in `.pdf` or contains `/pdf/`) is downloaded whole and read with **pypdf**
  (`research_library/downloaders/base.py:342-366`). arXiv links get their PDF too. A PDF served from a URL that
  does not look like one is rejected by the HTML path ("Unexpected content type ... application/pdf"). There is no
  OCR.
- **JavaScript.** Rendering through Crawl4AI or Playwright exists, but `web.enable_javascript_rendering` defaults
  to false (`utilities/js_rendering.py:43-48`; `defaults/default_settings.json:3252-3266`). Our setup does not turn it
  on. No Chromium exists under `PLAYWRIGHT_BROWSERS_PATH=~/ai/deep-research/cache/ms-playwright` (`run-ldr.sh:83`).
  A JS-only page therefore comes back empty or short, and the tool answers "NOT RELEVANT (no extractable
  content)" (`tools/fetch/__init__.py:496-510`). No Selenium and no browser service is used.
- **Limits.**
  - Timeout: 30 s per request (`tools/fetch/__init__.py:54`).
  - Page text passed on: 120,000 characters in the deep profile; upstream is 10,000 (`tools/fetch/__init__.py:61-62`,
    `deep/__init__.py:63-64`). Extraction output: 4,000 characters.
  - Fetch guard (patch 0006): HTML over 16 MiB, or over 400,000 tags, is skipped. A log line is written after 60 s
    of parsing (`research_library/downloaders/extraction/fetch_guard.py:51-53`).
  - PDFs have no size cap of their own.
- **Retries.** HTML pages get none. PDFs get 3 attempts on 429, 503, timeouts and connection errors, with adaptive
  per-host waits (`base.py:207-315`).
- **User agents.** HTML pages are fetched with a Chrome 120 / Windows string. Academic APIs and PDFs get
  "Local-Deep-Research/1.10.7 (Academic Research Tool; ...)" (`constants.py:10-21`, `html.py:31`, `base.py:50`).
- **Proxy.** strata-proxy on 8090 gates only the model traffic (`run-ldr.sh:94-97`). Page fetches go straight to
  the web; run-ldr.sh sets no HTTP proxy.

## 2. How well it works on our test runs [measured]

**Method.** I counted results/bench2/runs only: 48 batches, 219 finished runs, 10-18 to 11-09. One unfinished
attempt folder (p7dx s2.stuck-1103) was left out. For each run I took every distinct page URL and gave it one
result: success, else empty, else failed. The sources were:

- the reader's records in `deep/evidence.jsonl` (read / unreadable, with the code's reason);
- the agents' `fetch_content` results in `capture/calls.jsonl`;
- the HTTP status lines in `research-logs.json`.

Limits of the method:

- `research-logs.json` holds the agents' lines only, not the reader's. So the HTTP split below covers about 5,600
  failed agent attempts.
- Failed primary-source follow-ups are counted only in summary.json (2,105 failed, 666 read). They are not in the
  per-URL tally.
- Baseline runs (pristine LDR) keep no page text, so junk is not measured for them.

| group (runs, dates) | page URLs | text | failed | empty | junk (of pages judged) |
|---|---|---|---|---|---|
| A baseline, pristine LDR (63, 10-18..11-09) | 897 | 83.4 % | 14.4 % | 2.2 % | not measurable |
| B deep, no paid search (117, 10-18..11-09) | 20,392 | 77.3 % | 20.9 % | 1.8 % | 4.3 % of 15,746 |
| C deep + item-7 paid route (39, 10-31..11-05) | 12,120 | 70.4 % | 27.7 % | 1.8 % | 6.1 % of 8,522 |
| **all** (219) | **33,409** | **75.0 %** | **23.2 %** | **1.8 %** | **4.9 % of 24,268** |

The question set matters more than the arm.

| deep runs by question set | URLs | text | failed | junk |
|---|---|---|---|---|
| shop-7e (product questions, 16 runs) | 7,369 | 60.8 % | 36.4 % | 9.0 % |
| holdout (18) | 1,930 | 73.2 % | 24.1 % | 9.9 % |
| screen, open questions (48) | 19,789 | 78.8 % | 19.8 % | 3.3 % |
| hard-screen + hard-holdout (65) | 1,166 | 82.3 % | 16.3 % | ~7 % |

Per-batch rows are in `out/tables.txt`. In Phase 5 (11-07 to 11-09), the deep runs gave text for 64.6-86.9 % of
URLs.

**Why pages failed (all runs).**

- 7,366 URLs failed on the HTML GET: any non-200, non-HTML or network error.
- 299 PDF links failed to download.
- 73 failed LDR's URL safety check.
- 3 were skipped by the fetch guard as too big.
- Of the failed agent HTML attempts with a logged reason: HTTP non-200 = 5,220 (93 %) and a 200 with a non-HTML type
  = 364 (6.5 %). The rest, about 47 (under 1 %), is left for timeouts, connection and SSL errors.
- The non-200 lines split into 403 = 3,073 (59 %), 404 = 1,017 (19 %), 429 = 556 (11 %), 202 = 383 (7 %) and
  other = 191.
- 202 shows up mostly on the open screen questions, from academic publisher sites.
- The non-HTML types were text/plain 201, JSON 84, application/pdf 30, atom/xml 21 and markdown 16. LDR refuses
  these even though most of them are readable text.
- PDFs: PDF-like URLs failed 31.5 % of the time (304 of 965), almost all at download (403/404/202). Only 1 PDF
  failed because no text could be extracted. arXiv: 98.8 % success (2,088 of 2,114).

**Empty.** 608 URLs (1.8 %) were static HTML with under 50 characters of text. These are typically JS-only pages.
The agents' logs also show 6,179 "would fall back to JS rendering, but it is disabled". That is 32 % of their 19,144
HTML fetches. Nearly all of these were already failures (403 and so on). By subtraction, only about 200 were pages
that loaded but looked like an SPA or were short.

**Junk heuristic** (on the kept text, after removing LDR's title/description/source header):

- tiny: body under 300 characters;
- block: captcha, robot check, "access denied" and similar, on a page under 5,000 characters;
- JS: "enable JavaScript" and similar, under 5,000 characters;
- paywall: "subscribe to continue" and similar, under 5,000 characters;
- cookie wall: under 2,500 characters;
- error page sent with a 200: under 2,500 characters;
- nav-only: at least 15 lines, at least 80 % of them with 4 words or fewer, fewer than 3 long lines, under 8,000
  characters.

Found among 24,268 pages: tiny 649, nav-only 452, block 34, cookie 31, paywall 13, JS 9, error page 8; 712 more were
thin (300-1,000 characters) but not counted as junk.

**Check of the heuristic.** On agent-fetched pages, the extraction model answered "NOT RELEVANT" for 50 % of
junk-flagged pages, against 3.5 % of the others (276/551 vs 508/14,715).

**Limits of the heuristic.** It matches English keywords only. It misses soft paywalls with a long teaser and
pages full of boilerplate that are long. It can flag a real but short page, such as an abstract or a short issue,
as tiny. No page was read by eye: printing page text was not allowed.

**Speed.** The reader averaged 1.56 s per page over 17,711 fetches, 27,595 s in all, or about 177 s per deep run. It works
in its own thread, beside the model calls.

(Not used: the test client's after-run URL check in summary.json, `citations.urls_failing`. It fires one thread per
listed URL all at once, so 45 % get no answer. Of the URLs that did answer, 17 % returned 403.)

## 3. Paid credits

- **[code]** Paid search runs only with `LDR_SEARCH_FALLBACK=1` (`search_engine_searxng.py:697-703`, patch 0005).
  bench2.py refuses an LDR that has it on, except for an item 7 run (`tools/bench2.py:193-208`). Each provider is
  called on `/search` only:
  - Tavily: `search_depth: "basic"` (1 credit). There is no `include_raw_content` and no `/extract` call
    (`tools/tavily_fallback.py:34, 119-120`).
  - Exa: type `lite` with `contents: {highlights: true}`. The highlights are part of the search price, are cut to
    2,000 characters, and serve as the snippet (`tools/exa_fallback.py:39-40, 138-139, 157`). There is no `/contents`
    call.
  - The results' URLs are still fetched by LDR itself. LDR's own Tavily and Exa engines would ask for full content
    (`search_engine_tavily.py:40, 135`; `search_engine_exa.py:127-129`), but they are switched off
    (`run-ldr.sh:110, 118-120`).
  - **So page content cost 0 credits. Every paid call is a search.**
- **[measured]** These are the test-run log lines "<provider> added N results". A search that added nothing writes no
  such line.

| batch (dates) | runs | Tavily | Exa | S2 (free) |
|---|---|---|---|---|
| p7b: screen + hard (10-31..11-01) | 3 + 5 | 89 + 32 | - | - |
| p7c: screen + hard (11-01) | 3 + 5 | - | 89 + 19 | - |
| p7a (11-01..02) | 3 + 5 | - | - | 3 + 1 |
| shop p7ex (11-02..03) | 4 | - | 120 | - |
| shop p7d (11-03..04) | 4 | 115 | - | - |
| shop p7dx (11-03..04) | 4 | 60 | 60 | - |
| screen p7d (11-05) | 3 | 88 | - | - |
| **total** | 39 | **384** | **288** (~$1.15) | 4 |

  - No run went over 30. An open or shop run sent 28-30. The two hard-five batches sent 32 Tavily and 19 Exa in all.
  - Every other batch, Phase 5 included, had 0.
  - These match ITEM7-WRITEUP.md's 455 Tavily and 292 Exa to within one each, once its discarded attempts are taken
    out (60 + 10 Tavily, 3 Exa). **[doc]**
- **Per month.**
  - The only counts-only ledger I found is `results/bench2/item7/paid-2026-10.json`. **[doc]** It covers October up to
    10-31 12:51: Tavily 2 credits (chat 2), Exa 7 searches = $0.028 (chat 6, research 1), tests 0.
  - For November, only the write-up's counter readings exist: Tavily 92 and Exa $0.916 on 11-03; Tavily 201 and Exa
    $1.01 on 11-04 at 10:0x. **[doc]**
  - The live counters are in `~/.config/deep-research/` (tavily-usage.json, exa-usage.json, paid-runs.json). The logs
    `logs/{tavily,exa}-fallback.jsonl` and `paid-route.jsonl` record query text. Under the rules I opened none of
    them, so the full November use by chat and research is not settled.
  - The test spend so far, 384 Tavily and ~$1.15 Exa, is well inside the ~850 Tavily and 2,250 Exa a month.

## 4. Firecrawl Local

**What it is [public]** (firecrawl/firecrawl PR #5685, merged 2026-11-11; README `apps/local`):

- A Rust binary with `scrape`, `crawl`, `map`, `serve`, `mcp` and `init`. It needs no database, queue or container.
  It is separate from the self-hosted Node server, which is unchanged.
- `serve` implements `/v2/scrape`, `/map`, `/crawl` and `/batch/scrape`. It listens on loopback by default and needs
  a token on any other address.
- Any other `/v2` route goes to Firecrawl's cloud. Search is one of them, along with "pages that won't load locally"
  and Alexandria data.
- Cloud forwarding: `serve` is off unless a key or `FIRECRAWL_CLOUD` is set; `FIRECRAWL_CLOUD=off` keeps everything on
  the machine.
- `mcp` runs the Node `firecrawl-mcp` package (Node 22+) against the local API. `init` edits the configs of AI coding
  tools.
- **JavaScript:** it renders in a Chrome or Chromium **already installed**, headless and sandboxed, with
  `--browser auto|never|always`. Without a browser, static pages work and JS pages come back with a warning.
- **No stealth or proxies.** When the plain fetch and the browser are both blocked, Firecrawl Cloud fetches the page
  instead. That needs the cloud on.
- PDFs and Office files are parsed locally. There are known glyph errors (ligatures, bullets).
- **Licence:** the repo is "primarily AGPL-3.0" (SDKs MIT). No separate licence for `apps/local` is shown.
- **Resources (its own single-run benchmark, against the self-hosted server, not against trafilatura):** 20 MB idle and
  594 MB peak with the browser off. It handled 56-243 pages/s on saved pages.
- **Results in that benchmark:**
  - live corpus: 99 of 104 pages correct;
  - JS pages: 25 of 29;
  - held-out sample: truth found on 127 of 300.
- **Maturity:** 7 days old, 19 commits. Only bot review is shown; human reviewers were still pending. There are no
  prebuilt binaries and nothing on crates.io; Windows is untested. Memory is not handed back after heavy runs. JSON
  output and browser actions are missing.

**Judgement for this setup.**

- **(a) Paid credits: no saving.** Content already costs 0 credits; the paid calls are searches. Firecrawl Local does
  not search locally: search goes to Firecrawl's cloud, a third paid service. Phase 5 already runs with no paid
  route.
- **(b) Page quality: small at best.** Measured losses: 23 % failed and 1.8 % empty. About 4.9 % of the pages that
  came back are junk, mostly tiny pages (2.7 %) and nav-only pages (1.9 %). The parts it could help with:
  - the 1.8 % empty pages, and some of the tiny and JS pages, by rendering in Chrome;
  - some of the 202 challenge pages (7 % of logged non-200s), which a real browser sometimes passes;
  - the 364 text/plain, JSON and markdown answers that LDR refuses. A small LDR patch could fix these too.
- **What it cannot help with offline:** 403 (59 %) and 429 (11 %) are bot blocks and rate limits, and it has no
  stealth or proxies. Its only answer is the cloud fallback, which is a paid third-party fetch that sends our URLs
  out. 404 (19 %) are dead links; nothing fixes those.
- **Rough ceiling (my estimate, not measured):** about 3-6 % more usable pages per run. The biggest share would be on product questions.
- **Fit with the rules:**
  - Fine: it runs as a normal user, binds 127.0.0.1, and needs no network changes.
  - Not available today: Rust/cargo is not installed (gcc is), and neither is Chrome or Chromium. Installing Chrome
    the usual way needs sudo. A user-level Chromium (for example Playwright's download) would avoid sudo but is still
    an install.
  - Wiring it in needs an LDR patch: LDR 1.10.7 has no Firecrawl downloader.
  - `init` and `login` must not be run, and `FIRECRAWL_CLOUD=off` must be set.
- **Cheaper first step:** LDR already ships Crawl4AI and Playwright. Turning on `web.enable_javascript_rendering` with
  a user-level Chromium would test the same idea without a new service, an AGPL binary or cloud forwarding.
  Accepting text/plain, markdown and JSON in `html.py:147-172` is a one-line class of fix.

**If a trial is wanted later**, replay the URLs our test runs already have, offline and with no model calls:
1. Take about 1,000 distinct URLs from bench2 evidence: the 403/202, empty, junk and non-HTML cases plus a random
   sample of successes. Weight the sample toward shop-7e.
2. Fetch each URL once with today's LDR path and once with Firecrawl Local, `FIRECRAWL_CLOUD=off`, first with
   `--browser never` and then with `--browser auto`. Use the same timeout (30 s) and a polite rate.
3. Measure:
   - success, failure and empty rates;
   - the junk rate by the same heuristic;
   - characters of body text;
   - agreement with LDR's text on pages both got, as a recall proxy;
   - seconds per page;
   - peak RSS and Chrome memory;
   - whether any request left the machine to Firecrawl's hosts.
4. Go on only if usable pages rise by at least 3 points with no rise in junk. A later grade test would then need a
   bench2 A/B.

## 5. Not settled

- November paid use by chat and by Karl's research. The ledgers that hold it are off limits.
- HTTP status of the reader's failures. The reader's log lines are not kept per run, so the split above covers agent
  fetches only.
- How precise the junk heuristic is. No page was inspected by eye.
- Firecrawl Local's licence for `apps/local` itself, and whether `firecrawl-mcp` works with no network on first start.

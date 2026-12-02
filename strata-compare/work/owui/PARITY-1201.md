# Jan vs Open WebUI (as Conduit sends): tool parity, 2026-12-01

Karl asked for this test before relying on Open WebUI. Script: `parity.py`. The raw tool results are in `sb-parity/`,
which is not exported. Strata had nothing else running during the test, and no paid search was used: every
`web_search` was answered by SearXNG.

**The three arms**
- **A, Jan:** Jan's four active MCP servers, started exactly as its `mcp_config.json` starts them. Every tool is
  offered under its own name. The system message is Jan's assistant instructions; its parameters are 1.0 / 0.95 / 20 /
  0.05 with reasoning effort medium; `max_tokens` is 4096. Requests go straight to Strata on 8080.
- **B, Open WebUI as Conduit sends:** a saved chat, a session id, the memory flag on, and the same four servers
  selected.
- **C, built-in web search:** Open WebUI's own `search_web` / `fetch_url` (SearXNG) in place of Jan's web server. The
  other three servers stay selected.

## Tools, arguments, results

| prompt | A Jan | B Open WebUI | same? |
|---|---|---|---|
| calculator (37.5 % of 2,846.40 + 19.99) | `calculate("37.5% of 2846.40 + 19.99")` → 1,087.39 | `calc_calculate`, same argument and result | yes |
| code (tqdm `mininterval` default) | `code_search(tqdm/tqdm, mininterval, tqdm/std.py)` → 13 hits; 2 × `code_read` | the same `code_search`; 1 × `code_read` (lines 274-292 vs 272-295) | yes (0.1 in both) |
| LDR quick start + progress | `research_quick` → job id after Jan's 25 s wait ("running"); `research_status` → "finished" | `research_quick` → job id at once ("queued"); `research_status` → "queued" | same tools and arguments; the result timing differs by design (the bridge returns at once) |
| fetch (python.org downloads) | `fetch_page` → 18,747 chars | the same `fetch_page`, same 18,747 chars | yes (3.15.2) |
| web (latest Linux kernel) | 5 × `web_search`, 3 × `fetch_page` | 1 × `web_search` + 3 × `fetch_page`, plus **2 calls to the bare name `web_search`: "Tool not found"** | same sources and answer; B lost 2 calls to the name prefix |
| web2 (Kilimanjaro) | 2 × `web_search`, 1 × `fetch_page` | 1 × `web_search` + 1 × `fetch_page`, plus **1 "Tool not found"** | same answer (5,895 m) |

Open WebUI always adds the server id in front of MCP tool names (`web_web_search`, `code_code_search`,
`research_research_quick`). 0.13.5 has no setting for this. The model sometimes called Jan's web tool by its bare
name. This happened only with `web_search`, never with the code, calculator or research tools.

The final answers were right in every arm: kernel 7.3 (18 Oct 2026), point release 7.3.7 (30 Nov 2026); Python
3.15.2; 5,895 m; 1,087.39; 0.1.

## Prompt tokens per request to Strata (same tools enabled)

| prompt | A Jan | B Open WebUI (as Conduit) | C built-in web |
|---|---|---|---|
| calculator | 3,105, 3,199 | 4,970, 5,066 | - |
| code | 3,095, 3,520, 4,556 | 4,960, 5,386, 5,886 | - |
| LDR | 3,117, 3,291, 3,581 | 4,982, 5,141, 5,287 | - |
| fetch | 3,090, 10,523 | 4,955, 12,389 | 4,327, 13,369 |
| web | 3,090, 3,889, 5,805, 6,722, 8,671, 9,480 | 4,955, 5,026, 5,886, 6,041, 7,196, 11,107 | 4,327, 4,629, 11,105 |
| web2 | 3,085, 3,678, 4,333, 5,618 | 4,950, 5,023, 5,544, 6,830 | 4,322, 4,678 |

Where B's extra ~1,865 tokens on the first request come from (calculator prompt):
- Open WebUI with memory off: 3,736, which is +631 over Jan. Open WebUI adds its own formatting and the prefixed
  names; it does not send Jan's system message.
- The memory tools plus the memory preload Conduit triggers: +1,234.

## Built-in web search vs Jan's web server (in Open WebUI)

| | Jan's `web_search` / `fetch_page` (B) | built-in `search_web` / `fetch_url` (C) |
|---|---|---|
| answers | right (3/3) | right (3/3) |
| requests / seconds (web, web2) | 6 / 15.1 s, 4 / 9.0 s | 3 / 9.0 s, 2 / 6.0 s |
| tool-name errors | 3 ("Tool not found") | 0 |
| first-request prompt | 4,955 | 4,327 (630 fewer) |
| fetched page size | capped by `max_chars`; python.org 18,747 chars | not capped; python.org 23,662 chars (+~1,000 tokens) |
| fallback when SearXNG is thin | Exa, then Tavily (paid, counted) | none |
| in Conduit | pick the tool server per chat | Conduit's own web-search toggle |

**Kept: the built-in web search.** It gave the same right answers with fewer requests, less time and fewer tokens. It
has no name errors, and Conduit's toggle switches it. Jan's web server was removed from Open WebUI's tool servers;
Jan keeps it, and the bridge still serves it on loopback. What Open WebUI loses: the paid fallback when SearXNG comes
back thin, and the `max_chars` cap on fetched pages. Open WebUI's `WEB_FETCH_MAX_CONTENT_LENGTH` could cap the
latter if wanted.

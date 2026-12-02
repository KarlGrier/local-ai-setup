# Fetch fixes (LDR patch 0007): install notes

Staged 2026-11-30 on Karl's go: "LDR patch: go. Archive fallback ON with a 12-month age limit ... text/JSON accept, 429/503
retry, and browser headers for web pages: ON. PDFs: first the short re-run of the variant ... Then one short real research
run with a product question ... Send me the result before the patch becomes the default."

The measurement behind it: strata-compare `results/r26/LDR-FETCH-RESULT-1130.md`. The failure list's usable share went from
about 6 % to about 27 %, with no regressions on pages that worked, except the PDF agent swap.

## What gets installed

| staged file | goes to | what |
|---|---|---|
| `0007-fetch-fixes.patch` | the venv's site-packages, and `patches/ldr/` | `extraction/fetch_fixes.py` (new), `downloaders/html.py` (on top of 0006), `downloaders/direct_pdf.py`, `advanced_search_system/tools/fetch/__init__.py` (on top of 0003), `deep/claims.py` (0001's file) |
| `apply.sh` | `patches/ldr/apply.sh` | knows 0007 for `apply` / `revert`; `status` rewritten (below) |

`base/` holds the five files 0007 was made from (apply.sh among them) (the installed ones on 11-30; install.sh refuses if any changed),
`site/` the files as they look after install. `scratch/make_site.py` writes html.py, direct_pdf.py and the fetch tool from
`base/` by counted edits; `make-patch.sh` writes the patch.

**apply.sh `status`** applies the whole series to copies of the pristine files and compares them with the installed ones.
The old check could not judge stacked patches (0006 + 0007 both change html.py) and exited 1 without a word. It said
"modified" until 0001 was regenerated on 11-30 (Karl's OK; staging/patch0001/, reviewed clean); it now says **"patched"**.
`apply` refuses on "modified", as before; install.sh does not use `status`.

## How to install

1. LDR must not be running (`./run-ldr.sh status`; `./run-ldr.sh stop` if needed).
2. `bash staging/fetchfix/install.sh`. It refuses unless every file is in the expected state. It backs everything up to
   `tmp/backup-fetchfix-<time>/` and writes `UNDO.sh` there, dry-runs the patch, checks the result byte for byte, and ends
   with the offline tests.
3. It is installed **OFF**. Nothing changes until ldr-web starts with `LDR_FETCH_FIXES=1`.
4. **Default since 11-30 ~16:15** (Karl's OK after the test run `fetchfix-1130-s4b`): run-ldr.sh's deep-profile block has
   `export LDR_FETCH_FIXES=${LDR_FETCH_FIXES:-1}`; the previous script is `run-ldr.sh.before-fetchfix`. The baseline profile
   (the runner's quick jobs) loads pristine LDR from baseline/site and never gets it. `LDR_FETCH_FIXES=0` in the caller's
   environment turns it off for one start.

Undo: `tmp/backup-fetchfix-<time>/UNDO.sh` while LDR is stopped.

## Settings (environment, read when ldr-web starts)

| variable | default | meaning |
|---|---|---|
| `LDR_FETCH_FIXES` | unset = off | `1` turns all of the below on |
| `LDR_FETCH_ARCHIVE_MAX_DAYS` | `365` | the archive copy's age limit (Karl: 12 months) |

## What changes with LDR_FETCH_FIXES=1

* **Web pages** (HTMLDownloader, through AutoHTMLDownloader, the class ContentFetcher uses):
  * a browser's Accept / Accept-Language / Upgrade-Insecure-Requests / Sec-Fetch-* headers beside the Chrome agent string;
  * HTTP 429 / 503 is tried up to 2 more times. Retry-After is honoured when it is 30 s or less; without it the waits are
    5 s, then 15 s. A longer Retry-After is not waited for. Timeouts and connection errors are not retried (Karl's words:
    "429/503 retry"). Note that LDR fetches one page at a time per process (patch 0004), so a retry wait holds the fetch
    queue.
  * a 200 with text/plain, text/markdown or JSON is read as text (until now LDR dropped it as "unexpected content type").
* **Archive fallback** (web pages, and PDFs on the text path the research agents use):
  * on 403 / 404 / 410, the Internet Archive's closest snapshot is read as the page, when it is at most 365 days old;
  * the text then **starts with** `[Archived copy from YYYY-MM-DD, not the live page; prices, stock and dates may be out of
    date]`;
  * archive.org gets at most one request every 2 s from the process. Availability answers are kept in memory, and
    get_metadata() reuses the archived copy rather than reading it again;
  * library downloads of PDFs as files (ContentType.PDF) never use the archive. Library downloads as text do, labelled;
  * never for a session allowed onto private addresses (the PRIVATE_ONLY egress scope) or a URL with credentials, so a
    lab host's URL never goes to archive.org;
  * when Wayback redirects to another capture, that capture's date is checked against the limit and printed in the label;
  * the fetch tool's summary mode (the research agents' default) puts the label back in front of the extraction model's
    summary. Its rules drop banners, so without this the agent would not see the label. It never touches a "NOT RELEVANT"
    answer, because LDR and deep/ test for that prefix;
  * the deep package's claim finder (deep/claims.quote_lines) skips the label line, so the label's date never becomes a
    dated claim;
  * a Wayback redirect to a page that shows no capture date is not used (its age is unknown);
  * an archived PDF over the fetch guard's 16 MiB cap is skipped and counted as a fetch-guard skip;
* **PDFs** keep LDR's own agent string. Only after a 403 is there one more call of LDR's PDF loop, with a browser's agent
  string and a PDF Accept header (`PDF_BROWSER_AFTER_403 = True`). The 11-30 re-run on 110 PDFs found 9 rescued and
  0 broken (pool-weighted +22 / −0); Chrome from the start gave +22 / −26.
* With ON, `get_metadata()` reuses the page `download()` just read, so a page is not fetched a second time and a retry or
  archive round is not repeated. A URL that keeps answering 429 / 503 records up to 3 failures in LDR's rate tracker.
* Log lines: `[FETCH-FIX] ...` at INFO in the ldr-web log and the research log.

## Tests

`tests/run-tests.sh staged|installed` runs under bwrap with LDR's workspace read-only, except `tests/out/<mode>/`, and
with no network (`--unshare-net`). It uses a 127.0.0.1 server. There are 58 checks:
- the real AutoHTMLDownloader and DirectPDFDownloader, on and off;
- the summary fetch tool with a stub model, including a NOT RELEVANT answer;
- deep/claims.quote_lines on a labelled extraction;
- the switch through the environment;
- the retry schedule;
- the 365 / 366-day boundary;
- the Wayback redirect cases;
- a live page after an archived one.

Each of these deliberately broken copies FAILs, as it must:

| broken copy | failing checks |
|---|---|
| the age cap removed | 3 |
| the label removed | 7 |
| the text branch ignoring the switch | 1 |
| the switch defaulting to on | 1 |
| the redirect re-check removed | 2 |
| the fetch tool's label line removed | 1 |
| the PDF browser retry on any failure | 1 |
| the NOT RELEVANT guard removed | 1 |
| the claims skip removed | 1 |
| the no-date redirect refusal removed | 1 |

Review 11-30: the findings are fixed (MUST 1, the summary label; SHOULD 2-7; the LOWs). Re-review: its MUST (NOT RELEVANT),
SHOULD (claims) and LOWs (a redirect without a date, the lazy import, the trap in `status`) are fixed too. A third look
covers only those changes.

# LDR fetch fixes: before / after on the fetch-failure list (2026-11-30)

**Karl 11-30, item 3:** "the LDR fetch fixes from LDR-FETCH-CHECK-1118 (browser headers, 429 retry, Archive fallback, accept
text/JSON), with a before/after on the fetch-failure list." Nothing is enabled in LDR; the installed package is untouched. The
real patch is drafted only after Karl's OK. Aggregates only below (no URL, host or page text).

**How:** work/r26/ldr-fetch/.
- **The URLs.** extract_urls.py: the 219 bench2 test runs, 22,090 URLs, 5,684 failed. sample.py: 1,310 URLs (seed 20261130),
  stratified by the failure seen in the test runs plus 200 pages that worked; 479 are from product questions (shop-7e).
- **The fetcher.** refetch.py re-fetches each URL through LDR's own HTMLDownloader / DirectPDFDownloader with the four changes
  as switches. A local per-host limiter (one request per host every 2 s) stands in for LDR's shared rate-limit table, which
  stays untouched. LDR's fetch-guard log is unchanged by the run (the 22 lines from this morning's selftest are still the only
  127.0.0.1 lines).
- **The arms.** B = LDR as it is; H = headers; RAT = retry + archive + text; ALL = all four; B2 = B again at the end (the drift
  check). They ran 09:24-11:45 under nogap-run. The speed gate's gap froze 6 B2 fetches for about 54 min. They were re-fetched:
  all 6 are 403-stratum URLs that failed in B, failed frozen and fail again, so the outcome is unchanged. The original file is
  kept as out/B2-with-frozen.jsonl.
- **Usable** = success and not junk by the 11-18 heuristic. Population estimates weight each stratum by its pool.

## The answer

| failure list (6,146 URLs in the pool) | B | H | RAT | ALL | B2 |
|---|---|---|---|---|---|
| usable, all questions | 6.2 % | 7.7 % | **26.9 %** | **27.4 %** | 5.9 % |
| usable, product questions (shop-7e) | 5.9 % | 6.2 % | **25.2 %** | **24.3 %** | 5.4 % |

- **Drift is small on the failure list** (B 6.2 % v B2 5.9 %): the fixes lift recovery from about 6 % to about 27 %.
- **All non-arXiv URLs:** B 58.9 %, H 61.3 %, RAT 72.3 %, ALL 71.9 %, B2 64.1 %. Read this against B2: B ran first and lost 14
  of the 200 worked pages to 503 / 429 at that time (B 165 usable, B2 178). The fair gain is about +8 points, from 64 to 72 %.
- **Regressions on pages that worked** (usable in B, not in the arm): RAT 0 of 165; H and ALL 2 of 165. It is the same 2 PDFs
  in both arms: the headers change swaps LDR's PDF agent string for Chrome's (details below).

| stratum (sample of pool) | B | H | RAT | ALL | B2 |
|---|---|---|---|---|---|
| f403 (250 of 1,675) | 5.6 | 4.0 | 33.6 | 32.4 | 3.6 |
| f404 (150 of 735) | 0.7 | 0.7 | 4.0 | 4.7 | 0.7 |
| f429 (150 of 248) | 30.0 | 45.3 | 42.7 | 47.3 | 38.0 |
| f202 (80 of 122) | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| no status logged (300 of 2,541) | 6.7 | 8.7 | 34.3 | 35.7 | 6.3 |
| other status (60 of 137) | 6.7 | 5.0 | 10.0 | 6.7 | 8.3 |
| failed PDF (80 of 200) | 2.5 | 13.8 | 22.5 | 20.0 | 2.5 |
| empty body (40 of 488) | 5.0 | 7.5 | 5.0 | 7.5 | 5.0 |
| worked, web (170 of 14,357) | 80.6 | 83.5 | 91.2 | 90.6 | 88.2 |
| worked, PDF (30 of 389) | 93.3 | 86.7 | 93.3 | 86.7 | 93.3 |

## Each change on its own

**Archive fallback: the big one, but the copies are often old.**
- RAT makes 283 failure-list URLs usable: 87 come back with no change needed (B itself gets about 88), and 196 are rescued by
  a mechanism. Archive accounts for 158 of those: 75 from f403, 61 with no
  status logged, 16 PDFs, 5 from f404, 1 other.
- 470 failure-list URLs have no snapshot at all. 8 Archive bodies were junk (tiny, nav or cookie page).
- **Age of the snapshot used** (the closest one at 11-30), RAT's 161 Archive rescues:

  | | < 1 month | 1-6 months | 6-12 months | 1-3 years | > 3 years |
  |---|---|---|---|---|---|
  | all questions (161) | 23 | 57 | 41 | 38 | 2 |
  | product questions (69) | 8 | 19 | 15 | 26 | 1 |

  Half of all rescues, and 61 % of product-question rescues, come from copies older than 6 months. 38 % of the product ones are
  1-3 years old. For prices, stock and current models, an old copy read as the live page can be wrong.

**Text / JSON:** 28 rescues (16 text/plain, 8 JSON, 3 markdown, 1 activity+json), on no-status and 429 URLs. No regressions, no
time cost.

**Retry (429 / 503 / timeouts):** 10 failure-list rescues plus 2 worked pages that B lost to a transient 503 / 429. Small. It
costs most of RAT's extra time: waits of 5 s and 15 s.

**Headers:**
- HTML: helps on 429 URLs (45.3 % v B 30.0 / B2 38.0) and slightly on no-status URLs.
- PDF: swapping LDR's own agent string for Chrome's rescues 9 of the 80 failed PDFs but breaks 2 of the 30 that worked (one
  403, one non-PDF reply; both fine in B and B2). Weighted by the pools, that is about +22 PDFs gained against -26 lost: **no net
  gain**.
- On top of RAT, headers add about +0.5 point on the failure list (ALL 27.4 v RAT 26.9).

**Not fixable here:** f202 (0 % in every arm; 202 replies are bot-challenge pages), most 404s (gone and not archived) and empty
bodies.

**Time:** mean seconds per failing URL: B 2.3, RAT 12.2 (retry waits plus Archive lookups spaced 2 s apart). ALL's 6.6 is
lower only because it reused RAT's cached Archive lookups. Worked pages: 2.0 v 2.4. These are per-URL times before LDR's own
parallelism.

## Proposal for the LDR patch (Karl's call; nothing drafted or enabled yet)

1. **Archive fallback ON, labelled.** The extracted text starts with "[Archived copy from YYYY-MM-DD, not the live page]" so the
   model and the report can see the date. Optionally an age cap; 12 months would drop 40 of 161 rescues (27 of 69 product ones).
   Karl to pick: label only, label + 12 months, or label + a stricter cap for product questions.
2. **Text / JSON ON.** Free rescues, no regressions.
3. **Retry ON** as measured (2 tries, Retry-After up to 30 s): small but has no regressions.
4. **HTML headers ON; the PDF agent swap only as a retry after a 403** (LDR's own string first), so the 2 working PDFs stay
   working. This variant is not measured yet: one short re-run of the PDF strata before the patch.
5. Then: the patch on a copy of LDR's downloaders, a selftest, and one LDR test run per question type before Karl's OK to enable.

Outputs: work/r26/ldr-fetch/report.md (report.py + report_extra.py), out/*.jsonl (per-URL rows, kept local).

## Afternoon (Karl's decisions, 11-30): the harness guard and the PDF re-run

**The 22 selftest lines are gone from LDR's fetch-guard log.** It was backed up first to
`~/ai/deep-research/logs/fetch-guard.jsonl.before-1130-cleanup`. The file was cut at the start of line 9,789: the same
file and mode, 9,788 lines, none for 127.0.0.1, and the kept part byte-identical to the backup.

**The harness can no longer write into LDR's folder.** `work/r26/ldr-fetch/refetch.py`, reviewed, fixed, re-reviewed CLEAN:
- every mode refuses unless `~/ai/deep-research` (LDR's logs, data dir, venv) is read-only for the process;
  `sandboxed.sh` runs it under bwrap with that folder bound read-only;
- the fetch-guard log must sit inside the harness folder;
- a changed `LOG_PATH` stops the process (exit 3) before a line is written.

The selftest scores 107/0 and runs its guard checks before any arm. Four deliberately broken copies (the sandbox check
always passing, the folder check removed, PV firing without a 403, PV not restoring the headers) all FAIL. Run outside
the sandbox, it refuses before creating anything.

**The PDF variant** (PV: LDR's own agent string first, Chrome's only after a 403), on the same 110 PDF URLs. The arms ran
in this order: B, PV, H (Chrome from the start), B2:

| PDFs (sample of pool) | B | PV | H | B2 |
|---|---|---|---|---|
| failed PDFs (80 of 200) | 2 | 11 | 11 | 2 |
| worked PDFs (30 of 389) | 28 | 28 | 26 | 28 |

- **PV:** 9 rescued, 0 broken (pool-weighted +22 / −0). All 9 come from the browser retry after a 403, which fired on 35
  PDFs.
- **H:** reproduces this morning's figures (9 rescued, 2 broken, +22 / −26).
- **Time per PDF:** B 2.6 s, PV 4.0 s (B2 4.5 s: drift in server time, not in outcomes).
- **Verdict by Karl's rule: PV RESCUES MORE THAN IT BREAKS, so it goes into the patch.**

## The LDR patch (0007): installed OFF, 11-30 14:16

`~/ai/deep-research/staging/fetchfix/`, with INSTALL.md, install.sh, tests and base/.

**What it does with `LDR_FETCH_FIXES=1`** (the switch is off by default; it is read when ldr-web starts):
- **web pages:**
  - a browser's Accept / Sec-Fetch headers;
  - HTTP 429 / 503 tried up to 2 more times. Retry-After is honoured up to 30 s, otherwise 5 s then 15 s. Timeouts are not
    retried (Karl's words: "429/503").
  - text/plain, markdown and JSON read as text;
- **the Archive fallback, on 403 / 404 / 410:**
  - used only when the snapshot is at most 365 days old. When Wayback redirects to another capture, that capture's date
    is the one checked and printed;
  - the text starts with "[Archived copy from YYYY-MM-DD, not the live page; prices, stock and dates may be out of date]";
  - the fetch tool's summary (the agents' default mode) keeps the label first, because the extraction model drops
    banners. A "NOT RELEVANT" answer is left alone, and the deep claim finder skips the label line;
  - never for a private-scope session or a URL with credentials;
- **PDFs:** LDR's own agent string first, a browser's only after a 403.

Patch 0007 changes five files:
- `extraction/fetch_fixes.py` (new);
- `downloaders/html.py` (on top of 0006);
- `downloaders/direct_pdf.py`;
- `tools/fetch/__init__.py` (on top of 0003);
- `deep/claims.py`.

`patches/ldr/apply.sh` knows it. Undo: `~/ai/deep-research/tmp/backup-fetchfix-20261130-141605/UNDO.sh` while LDR is stopped.

**Review:** one reviewer, three rounds.
1. Round 1: MUST, the extraction summary dropped the label. Plus SHOULDs: Wayback redirects, error handling, the second
   live fetch in get_metadata, the egress scope, apply.sh `status`, install.sh undo hints.
2. Round 2: MUST, "NOT RELEVANT" answers got the label. SHOULD, the claim finder took the label for a quote.
3. Round 3: CLEAN.

**Tests:** 58 checks, 0 failures, on the staged files and again on the installed package. They run under bwrap with LDR's
folder read-only and no network. Ten deliberately broken copies all FAIL: the age cap, the label, the text switch, the
default, the redirect re-check, the summary label, the PDF retry on any failure, NOT RELEVANT, the claims skip, and a
redirect without a date.

**Found on the way, not changed:** `patches/ldr/apply.sh status` had exited 1 without a word since 11-10. The new status
check now says "modified": `deep/checks.py` carries the 11-10 version-check fix that patch 0001 was never regenerated for.
Regenerating 0001 is Karl's call.

## The test run (Karl: "one short real research run with a product question"), 11-30 14:38-16:01

The run:
- Question: shop-7e s4 ("Which 4-8 TB drive gives the lowest price per TB for keeping model files I am not running ..., and
  where is it cheapest now?").
- Setup: deep profile, 20-min research budget, LDR started with `LDR_FETCH_FIXES=1` (checked in ldr-web's environment).
- Script: `staging/fetchfix/testrun.sh`. Results in `~/ai/deep-research/results/fetchfix-1130-s4b/`, every model call in
  `staging/fetchfix/capture-fetchfix-1130-s4b/`.
- Afterwards LDR and the proxy were stopped again, so the next start is the default (fixes OFF). bench.lock is free;
  kcheck ok.

**Attempt 1 (14:16) lost LDR at 14:31, not because of the patch.** The research runner's idle stop (15 min, no Jan job, no
measurement holding `run/bench.lock`) stopped LDR mid-run. Its capture already showed the label in the agent's fetch
result. testrun.sh now holds bench.lock, as bench2 does: the runner then leaves LDR up, and a Jan job waits until the run
ends.

**Run B: completed, nothing broke.**

| | run B |
|---|---|
| status | completed, 4,899 s (research 1,377 s, report + checks 3,522 s) |
| model calls | 76, all HTTP 200 with a normal finish; no effort drops; no Traceback in 9,685 log lines |
| pages fetched | 21: 16 live, 5 with an HTTP error (403 x3, 404 x2) |
| Archive fallback | 3 of the 5 rescued: diskprices.com (403; copy from 11-30, 0 days old), servermonkey.com (403; 233 days), ofzenandcomputing.com (403; 226 days). The two 404s on harddiskprices.com had no copy |
| fetch guard | 0 skipped, 1 slow: the archived diskprices.com page (2.5 MB, 82,686 tags, extraction 61.7 s) |
| deep checks | 120 claims: 80 supported, 37 partial, 3 unsupported; 64 sources cited |
| memory | lowest MemAvailable 26.5 GB |

**Where the label shows up** (counted in the capture; text not quoted here):
- the extraction model's input starts with it (4 calls, 3 pages), and the summary the agent gets starts with it after
  the "[n] title / URL" header (8 calls in the agents' tool loops);
- it reaches the report writer's and the checker's inputs (8 report-writing calls, 3 check calls);
- the final report does not copy the label line, but it uses it. It calls the April pages "archived" and "not purchase-day
  anchors because the page is an archived copy from 2026-04-18 and warns prices, stock and dates may be out of date". It
  names the same-day copy "the DiskPrices 2026-11-30 archive". Its summary says "External-drive comparisons are
  date-sensitive and partly archived".
- No claim took the label's date as a fact date (the claim finder skips the line). The checker quoted the label once,
  as the evidence for the report's "An archived April 2026 external-deal roundup ..." sentence (verdict: supported).

**Not exercised by this run:** 429/503 retries, text/JSON pages and the PDF 403 retry (none of them came up in 21
fetches). They are covered by the 58 offline checks and by the morning's measurement on the failure list.

**Not comparable:** the earlier s4 runs (bench2 shop-7e p7d/p7dx/p7ew/p7ex) had about 2.8 h of research and about 280
fetches. A 20-min run says nothing about answer quality or speed, only that the label arrives and nothing errors.

**To make it the default** (Karl's OK needed): add `export LDR_FETCH_FIXES=1` to run-ldr.sh's deep-profile block. Without
it every start stays as before.

## Karl's OK (11-30 ~16:10): the fixes are the default for deep research

- `run-ldr.sh`'s deep-profile block now has `export LDR_FETCH_FIXES=${LDR_FETCH_FIXES:-1}`. The previous script is kept as
  `run-ldr.sh.before-fetchfix`; the mode (775) is unchanged and `bash -n` passes.
- Checked without starting LDR: the deep profile gets 1, the baseline profile gets nothing, and `LDR_FETCH_FIXES=0` from the
  caller still turns it off.
- The runner's quick jobs use the baseline profile (pristine LDR from baseline/site), so quick research is unchanged.
- It takes effect at the next LDR start: the next Jan deep job or measurement.
- bench2 measurements also run the deep profile, so they fetch with the fixes from now on. When comparing with runs before
  11-30, that is one more difference (or start with `LDR_FETCH_FIXES=0`).
- **Patch 0001: regenerated and installed** (Karl said regenerate).
  - The only difference from the old 0001 is checks.py: the two 11-10 version-check fixes (1110 and 1110b), live since
    11-10 12:05.
  - claims.py stays at its pre-0007 version, so 0007 still applies on top.
  - The series applied to clean copies of the pristine files gives exactly the installed files. The check caught three
    deliberately broken copies.
  - One review: CLEAN. It re-applied the full series to a pristine copy itself: no fuzz, and every file is equal.
  - Installed 16:1x. The old patch is kept as `0001-deep-package.patch.before-versionfix1110`. `apply.sh status` now
    says **patched**, the first time since 11-10.
- **Hazards the review found around it** (none caused by the new 0001; not changed, Karl's call):
  1. `patches/ldr/make-patches.sh` would now write a broken series. It predates 0004-0007, so it would fold 0007's
     claims.py and fetch-tool changes into 0001 / 0003, and 0007 would then fail (2 hunks). It also overwrites without a
     backup, and its "not in any patch" warning can never fire. A comment in apply.sh now says not to use it.
  2. The deep/ part of the `status` check (rewritten today) only compares the files that the patched copy has. A 0001
     that leaves out a deep/*.py file would still pass as "patched" (shown with a copy without tried.py). The fix
     is to compare the two file lists as well, plus a control for that case.
  3. `deep/engines/strata.json` (enginescope's table for the version labels) is in no patch. `apply.sh revert`
     deletes it with the deep folder, and `apply` does not bring it back. The labels would then silently stop
     working. A copy exists in `staging/enginescope/deep/engines/`. This predates today.

**The three hazards: fixed 11-30 16:3x (Karl's OK; one re-review, CLEAN with LOWs):**
- **strata.json** is now a section of 0001 (22 sections). The full series on a pristine copy reproduces the installed
  package, strata.json included. A revert followed by an apply, tried on a copy, brings it back.
- **The status check** compares deep/'s file lists both ways and every file in it, not just the .py files.
  - It is tested by running the real `state()` function text with only its inputs swapped
    (`staging/patch0001/v2/controls.sh`).
  - The new check is right on 12 of 12 cases, plus the reviewer's 10 trees. The old one said "patched" on 5 broken cases.
- **make-patches.sh** is renamed to `make-patches.sh.retired-1130`. README.md and the old enginescope install notes say so.
  Those notes' make-patches step had never run, which is how strata.json was left out.
- The previous versions are kept: `0001-deep-package.patch.before-strata-json` and `apply.sh.before-statecheck`. Status
  says **patched**.
- **LOWs left as they are:**
  - `apply` itself still patches without `--no-backup-if-mismatch`. Only a fuzzy future patch would leave `.orig` files,
    which the status check would then flag.
  - Symlinks in deep/ are not compared. There are none.

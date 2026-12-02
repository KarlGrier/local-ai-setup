"""refetch.py ARM SAMPLE OUT_DIR | selftest DIR | dry - 2026-11-30 (Karl 11-30 item 3; his 11-18 backlog N2: "headers, retries,
archive fallback, text+JSON, measured on test-run links only, report before enabling"). The four LDR fetch changes as SWITCHES
around LDR's OWN downloaders (imported from LDR's venv, never edited: the installed package is not touched), re-fetching the
before/after sample of the test runs' URLs (sample.py). Run with LDR's interpreter:
  ~/ai/deep-research/.venv/bin/python -I -B refetch.py ARM SAMPLE_JSONL OUT_DIR      (under work/r23/nogap-run.sh)
ARMS: B = LDR as it is; H = headers; RAT = retry + archive + text (each triggers on its own failure class, so each rescue is
named); ALL = all four; B2 = B again after the others (the drift / bot-scoring check); PV = the PDF variant alone (Karl 11-30:
LDR's own agent string first, Chrome's only after a 403). Each URL's result -> OUT_DIR/ARM.jsonl: outcome (success / empty / failed), the junk class of the text
(the 11-18 heuristic), the text length, the HTTP status chain, the mechanism that rescued it, seconds. NEVER page text.
THE CHANGES (the draft of an LDR patch; all off in real runs until Karl's OK):
  headers - the HTML session keeps LDR's Chrome 120 user agent and adds a browser's Accept / Accept-Language /
            Upgrade-Insecure-Requests / Sec-Fetch-* set; the PDF session swaps LDR's own agent string for the same Chrome one
            and adds Accept application/pdf + Accept-Language;
  retry   - HTML: 429, 503, a timeout or a connection error is tried again up to 2 times (Retry-After when <= 30 s, else 5 s
            then 15 s; a longer Retry-After is not waited for). PDFs keep LDR's own 3 attempts;
  archive - HTML and PDF: 403 / 404 / 410 -> the Internet Archive's closest snapshot (archive.org/wayback/available, then the
            raw `id_` copy), read as the page itself; archive.org at most one request every 2 s (all threads);
  text    - a 200 with text/plain, text/markdown or JSON is read as text (wrapped in <pre> for LDR's extraction; no XML).
POLITENESS AND PRIVACY: a LOCAL per-host limiter (one request per host every 2 s) replaces LDR's AdaptiveRateLimitTracker before
any downloader exists, so LDR's shared rate-limit table is never opened, read or written; at most 6 hosts at once; LDR's
SafeSession (its URL safety checks) stays; extraction runs under one lock (lxml in threads: the 10-18 heap corruption);
the availability lookups are cached in OUT_DIR/archive-avail.json (answers only, no content); nothing is printed but counts.
LDR'S FOLDER STAYS UNTOUCHED (Karl 11-30, after the selftest's 22 lines in LDR's fetch-guard log): every mode refuses unless
/home/USER/ai/deep-research (LDR's logs, data dir and venv) is read-only for this process - run it through sandboxed.sh (bwrap
binds that folder read-only); the fetch-guard log must sit inside this harness folder; fetch_guard._append is wrapped so a
changed LOG_PATH stops the process (exit 3) before a line is written. The selftest proves both refusals (negative controls).
  bash sandboxed.sh ~/ai/deep-research/.venv/bin/python -I -B refetch.py ARM SAMPLE_JSONL OUT_DIR
"""
import concurrent.futures as cf
import html as htmllib
import json
import os
import sys
import threading
import time
from pathlib import Path
from urllib.parse import quote, urlparse

ARMS = {"B": set(), "H": {"headers"}, "RAT": {"retry", "archive", "text"}, "ALL": {"headers", "retry", "archive", "text"},
        "B2": set(),   # (review 11-30 SHOULD 3: B again after the others - the drift / bot-scoring check)
        "PV": {"pdf403"}}   # (Karl 11-30: PDFs on LDR's own agent string; Chrome's PDF headers only after a 403)
HOST_GAP_S, ARCH_GAP_S, WORKERS, TIMEOUT_S = 2.0, 2.0, 6, 30
RETRY_WAITS, RETRY_AFTER_MAX = (5.0, 15.0), 30.0
ARCHIVE_ON = (403, 404, 410)
TEXT_TYPES = ("text/plain", "text/markdown", "text/x-markdown", "application/json", "+json")
HTML_HEADERS = {"Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9", "Upgrade-Insecure-Requests": "1", "Sec-Fetch-Dest": "document",
                "Sec-Fetch-Mode": "navigate", "Sec-Fetch-Site": "none", "Sec-Fetch-User": "?1"}
PDF_HEADERS = {"Accept": "application/pdf,application/octet-stream;q=0.9,*/*;q=0.8", "Accept-Language": "en-US,en;q=0.9"}
FA = "/home/USER/ai-speed-testing/strata-compare/work/day-1118/ldr-fetch/fetch_aggregate.py"
ARCHIVE_API = "https://archive.org/wayback/available?url="     # (the selftest points these at its own 127.0.0.1 server)
ARCHIVE_RAW = "https://web.archive.org/web/{ts}id_/{url}"
LDR_WS = "/home/USER/ai/deep-research"   # (LDR's workspace: logs, data dir, venv - read-only for this process, see require_sandbox)
LDR_GUARD_LOG = LDR_WS + "/logs/fetch-guard.jsonl"   # (LDR's own: never written here; the selftest checks its size)
HERE = os.path.realpath(os.path.dirname(os.path.abspath(__file__)))   # (review 11-30 LOW 9: realpath)

TL = threading.local()
EXTRACT_LOCK = threading.Lock()


def host_key(engine_type):
    """LDR's tracker keys are html_download_<host> / pdf_download_<host>: one slot per host"""
    return engine_type.split("_download_", 1)[-1]


class LocalLimiter:
    """stands in for LDR's AdaptiveRateLimitTracker: one request per host every HOST_GAP_S; records nothing, persists nothing"""
    _lock = threading.Lock()
    _next = {}

    def __init__(self, *a, **k):
        pass

    def apply_rate_limit(self, engine_type):
        engine_type = host_key(engine_type)   # (re-review LOW 2: HTML and PDF requests to one host share its slot)
        with LocalLimiter._lock:
            now = time.monotonic()
            t = max(now, LocalLimiter._next.get(engine_type, 0.0))
            LocalLimiter._next[engine_type] = t + HOST_GAP_S
        if t > now:
            time.sleep(t - now)
        return max(0.0, t - now)

    def record_outcome(self, **kw):
        return None

    @classmethod
    def push(cls, engine_type, wait):
        engine_type = host_key(engine_type)
        with cls._lock:
            cls._next[engine_type] = max(cls._next.get(engine_type, 0.0), time.monotonic() + wait)


_ARCH_LOCK, _ARCH_NEXT = threading.Lock(), [0.0]


def arch_wait():
    with _ARCH_LOCK:
        now = time.monotonic()
        t = max(now, _ARCH_NEXT[0])
        _ARCH_NEXT[0] = t + ARCH_GAP_S
    if t > now:
        time.sleep(t - now)


def require_sandbox(probe=LDR_WS):
    """(Karl 11-30) refuse unless PROBE (LDR's workspace) and its logs/ exist and are NOT writable for this process (bwrap's
    read-only bind: sandboxed.sh); the selftest calls it on a writable folder of its own, which must be refused"""
    for p in (probe, os.path.join(probe, "logs")):
        if not os.path.isdir(p):
            raise SystemExit(f"{p} is missing - nothing run")
        if os.access(p, os.W_OK):
            raise SystemExit(f"{p} is writable for this process: run me through sandboxed.sh (LDR's folder read-only) - nothing run")
    return True


def load_ldr(guard_log):
    """import LDR's downloaders with the limiter swapped in FIRST (base.py constructs the tracker in BaseDownloader.__init__);
    (review 11-30 MUST) patch 0006's fetch-guard log goes to GUARD_LOG (this run's folder), never LDR's own logs/fetch-guard.jsonl;
    (Karl 11-30) only inside the sandbox, only to a log inside this harness folder, and a changed LOG_PATH stops the process"""
    import logging
    require_sandbox()
    guard_log = os.path.realpath(guard_log)
    if not guard_log.startswith(HERE + os.sep) or guard_log.startswith(os.path.realpath(LDR_WS) + os.sep):
        raise SystemExit(f"the fetch-guard log {guard_log} is not inside {HERE} - nothing run")
    os.environ["LDR_FETCH_GUARD_LOG"] = guard_log
    logging.getLogger("urllib3").setLevel(logging.ERROR)   # (review LOW: its header warnings name URLs)
    import local_deep_research.research_library.downloaders.base as base
    base.AdaptiveRateLimitTracker = LocalLimiter
    from local_deep_research.research_library.downloaders.html import HTMLDownloader
    from local_deep_research.research_library.downloaders.direct_pdf import DirectPDFDownloader
    from local_deep_research.research_library.downloaders.extraction import fetch_guard
    if os.path.realpath(fetch_guard.LOG_PATH) != guard_log:
        raise SystemExit(f"the fetch guard would log to {fetch_guard.LOG_PATH}, not this run's folder - nothing run")
    orig_append = fetch_guard._append

    def own_append(rec):
        if os.path.realpath(fetch_guard.LOG_PATH) != guard_log:   # (checked at every line, before anything is opened)
            sys.stderr.write("the fetch guard's log path changed away from this run's folder - stopped, nothing written\n")
            sys.stderr.flush()
            os._exit(3)
        orig_append(rec)
    fetch_guard._append = own_append
    from local_deep_research.constants import BROWSER_USER_AGENT
    from local_deep_research.security import SafeSession
    return base, HTMLDownloader, DirectPDFDownloader, fetch_guard, BROWSER_USER_AGENT, SafeSession


def texty(ct):
    return any(t in ct for t in TEXT_TYPES)


def wrap_text(text, ct):
    if "json" in ct:
        try:
            text = json.dumps(json.loads(text), indent=1, ensure_ascii=False)
        except ValueError:
            pass
    return "<html><body><pre>" + htmllib.escape(text) + "</pre></body></html>"


class Archive:
    def __init__(self, cache_path, session_factory):
        self.path, self.lock, self.mk = cache_path, threading.Lock(), session_factory
        try:
            self.avail = json.loads(Path(cache_path).read_text()) if cache_path and Path(cache_path).exists() else {}
        except ValueError:
            self.avail = {}

    def lookup(self, url):
        with self.lock:
            if url in self.avail:
                return self.avail[url]
        arch_wait()
        ts = None
        try:
            with self.mk() as s:
                r = s.get(ARCHIVE_API + quote(url, safe=""), timeout=TIMEOUT_S)
                if r.status_code == 200:
                    c = (r.json().get("archived_snapshots") or {}).get("closest") or {}
                    if c.get("available") and str(c.get("status")) == "200":
                        ts = c.get("timestamp")
                else:
                    TL.rec["chain"].append(f"api{r.status_code}")
                    return None          # (an API error is not cached: not an answer)
        except Exception as e:   # noqa: BLE001
            TL.rec["chain"].append(f"api:{type(e).__name__}")
            return None
        with self.lock:
            self.avail[url] = ts
            if self.path:
                Path(self.path).write_text(json.dumps(self.avail))
        return ts

    def fetch(self, session, url, fetch_guard, want_pdf=False):
        ts = self.lookup(url)
        if not ts:
            TL.rec["mech"] = TL.rec["mech"] or "archive-none"
            return None
        arch_wait()
        t0 = time.monotonic()
        r = session.get(ARCHIVE_RAW.format(ts=ts, url=url), timeout=TIMEOUT_S, allow_redirects=True, stream=True)
        try:
            TL.rec["chain"].append(f"arch{r.status_code}")
            if r.status_code != 200:
                return None
            r._content = fetch_guard.read_body(r, url, t0)
            if want_pdf:
                return r.content if r.content[:5] == b"%PDF-" else None
            ct = r.headers.get("content-type", "").lower()
            if "html" in ct or "xhtml" in ct:
                TL.rec["mech"] = "archive"
                TL.rec["body"] = True
                return r.text
            if texty(ct):
                TL.rec["mech"] = "archive"
                TL.rec["body"] = True
                return wrap_text(r.text, ct)
            return None
        finally:
            r.close()


def install(feat, L, archive):
    """the arm's switches on LDR's classes (this process only)"""
    base, HTMLDownloader, DirectPDFDownloader, fetch_guard, BROWSER_UA, _SafeSession = L
    import requests
    orig_extract = HTMLDownloader._extract_content

    def extract_locked(self, html, url):
        with EXTRACT_LOCK:
            return orig_extract(self, html, url)
    HTMLDownloader._extract_content = extract_locked

    def fetch_html(self, url):
        """LDR's HTMLDownloader._fetch_html (patch 0006's streamed read and fetch guard kept) + the arm's switches"""
        rec = TL.rec
        engine_type = f"html_download_{urlparse(url).netloc}"
        tries = 1 + (len(RETRY_WAITS) if "retry" in feat else 0)
        for attempt in range(tries):
            self.rate_tracker.apply_rate_limit(engine_type)
            t0 = time.monotonic()
            try:
                r = self.session.get(url, timeout=self.timeout, allow_redirects=True, stream=True)
            except fetch_guard.PageSkipped:
                raise
            except (requests.Timeout, requests.ConnectionError) as e:
                rec["chain"].append(type(e).__name__)
                if "retry" in feat and attempt < tries - 1:
                    rec["retried"] += 1
                    time.sleep(RETRY_WAITS[attempt])
                    continue
                return None
            except Exception as e:   # noqa: BLE001
                rec["chain"].append(type(e).__name__)
                return None
            try:
                st, ct = r.status_code, r.headers.get("content-type", "").lower()
                rec["chain"].append(st)
                if st == 200:
                    if "text/html" in ct or "application/xhtml" in ct:
                        r._content = fetch_guard.read_body(r, url, t0)
                        rec["body"] = True
                        if attempt:
                            rec["mech"] = "retry"
                        return r.text
                    rec["ctype"] = ct.split(";")[0].strip()
                    if "text" in feat and texty(ct):
                        r._content = fetch_guard.read_body(r, url, t0)
                        rec["body"] = True
                        rec["mech"] = "text"
                        return wrap_text(r.text, ct)
                    return None
                if st in (429, 503) and "retry" in feat and attempt < tries - 1:
                    ra = r.headers.get("retry-after", "")
                    wait = float(ra) if ra.strip().isdigit() else RETRY_WAITS[attempt]
                    if wait > RETRY_AFTER_MAX:
                        rec["chain"].append("retry-after-too-long")
                        return None
                    rec["retried"] += 1
                    LocalLimiter.push(engine_type, wait)
                    time.sleep(wait)
                    continue
                if st in ARCHIVE_ON and "archive" in feat:
                    return archive.fetch(self.session, url, fetch_guard)
                return None
            finally:
                r.close()
        return None
    HTMLDownloader._fetch_html = fetch_html

    orig_pdf = DirectPDFDownloader._download_pdf

    def download_pdf(self, url, *a, **k):
        """LDR's PDF download (its own 3 attempts); a body only when it returned bytes; + the archive switch"""
        got = orig_pdf(self, url, *a, **k)
        if got is None and "pdf403" in feat and 403 in TL.rec["chain"]:
            # (Karl 11-30: LDR's own agent string first; after a 403 ONE more try with Chrome's agent + the PDF Accept headers,
            # the session's own headers restored after it; LDR tries a 403 once; the second call is LDR's whole PDF loop, so a
            # 429 / 503 / timeout there can make up to 3 requests - review 11-30 LOW 8)
            saved = dict(self.session.headers)
            self.session.headers.update(dict(PDF_HEADERS, **{"User-Agent": BROWSER_UA}))
            try:
                got = orig_pdf(self, url, *a, **k)
            finally:
                self.session.headers.clear()
                self.session.headers.update(saved)
            if got:
                TL.rec["mech"] = "pdf403"
        if got is None and "archive" in feat and TL.rec["chain"] and TL.rec["chain"][-1] in ARCHIVE_ON:
            got = archive.fetch(self.session, url, fetch_guard, want_pdf=True)
            if got:
                TL.rec["mech"] = "archive"
        if got:
            TL.rec["body"] = True
        return got
    DirectPDFDownloader._download_pdf = download_pdf

    def prep(dl, pdf):
        if "headers" in feat:
            if pdf:
                dl.session.headers.update(dict(PDF_HEADERS, **{"User-Agent": BROWSER_UA}))
            else:
                dl.session.headers.update(HTML_HEADERS)
        dl.session.hooks.setdefault("response", []).append(
            lambda r, *a, **k: TL.rec["chain"].append(r.status_code) if pdf else None)   # (PDFs: LDR's own loop, statuses seen here)
        return dl
    return prep


def run(arm, sample, out_dir, L=None, session_factory=None, limit=None):
    feat = ARMS[arm]
    L = L or load_ldr(os.path.join(out_dir, "fetch-guard.jsonl"))
    base, HTMLDownloader, DirectPDFDownloader, _fg, _ua, SafeSession = L
    from local_deep_research.research_library.downloaders.base import ContentType
    from local_deep_research.content_fetcher.url_classifier import URLClassifier   # (review LOW: API-type URLs reported apart)
    fa_spec = __import__("importlib.util").util.spec_from_file_location("fa", FA)
    fa = __import__("importlib.util").util.module_from_spec(fa_spec)
    fa_spec.loader.exec_module(fa)
    archive = Archive(os.path.join(out_dir, "archive-avail.json"), session_factory or SafeSession)
    prep = install(feat, L, archive)
    rows = [json.loads(x) for x in open(sample)]
    if limit:
        rows = rows[:limit]
    os.makedirs(out_dir, exist_ok=True)
    out = open(os.path.join(out_dir, f"{arm}.jsonl"), "w")
    olock = threading.Lock()
    local = threading.local()

    def one(d):
        TL.rec = rec = {"chain": [], "mech": None, "retried": 0, "ctype": None, "body": False}
        pdf = d["kind"] == "pdf"
        if not hasattr(local, "dl"):
            def make(cls, is_pdf):
                dl = cls(timeout=TIMEOUT_S)
                if session_factory:   # (the selftest only: a session that may reach its 127.0.0.1 server; LDR's headers kept)
                    hs = dict(dl.session.headers)
                    dl.session = session_factory()
                    dl.session.headers.update(hs)
                return prep(dl, is_pdf)
            local.dl = {False: make(HTMLDownloader, False), True: make(DirectPDFDownloader, True)}
        for x in local.dl.values():
            x.session.cookies.clear()
        t0 = time.monotonic()
        try:
            b = local.dl[pdf].download(d["url"], ContentType.TEXT)
            text = b.decode("utf-8", errors="replace") if b else ""
        except Exception as e:   # noqa: BLE001 (a guard skip or any error: a failure, named)
            rec["chain"].append(f"exc:{type(e).__name__}")
            text = ""
        n = len(text)
        skip = getattr(local.dl[pdf], "_guard_skip", None)   # (review SHOULD 1: a fetch-guard skip is a failure, as on 11-18)
        if skip is not None:
            rec["chain"].append("guard-skip")
        outcome = "success" if n >= 50 and skip is None else ("empty" if rec["body"] and skip is None else "failed")
        junk = fa.junk_kind(text) if outcome == "success" else None
        try:
            utype = URLClassifier.classify(d["url"]).value
        except Exception:   # noqa: BLE001
            utype = "?"
        res = {"url": d["url"], "stratum": d["stratum"], "shop": d["shop"], "kind": d["kind"], "utype": utype, "arm": arm,
               "outcome": outcome,
               "junk": junk, "chars": n, "chain": [str(x) for x in rec["chain"]][:12], "mech": rec["mech"],
               "retried": rec["retried"], "ctype": rec["ctype"], "s": round(time.monotonic() - t0, 2)}
        del text
        with olock:
            out.write(json.dumps(res) + "\n")
            out.flush()
        return outcome

    c = {}
    with cf.ThreadPoolExecutor(max_workers=WORKERS) as ex:
        for oc in ex.map(one, rows):
            c[oc] = c.get(oc, 0) + 1
    out.close()
    print(f"{arm}: {len(rows)} URLs: " + ", ".join(f"{k} {v}" for k, v in sorted(c.items())))
    return 0


# ------------------------------------------------------------------------------------------------------- selftest (offline)
def selftest(d):
    """every arm against a 127.0.0.1 server (no internet): each change does what it says, B does none of them"""
    import http.server
    global ARCHIVE_API, ARCHIVE_RAW, RETRY_WAITS, HOST_GAP_S, ARCH_GAP_S
    require_sandbox()
    d = Path(d)
    d.mkdir(parents=True, exist_ok=True)
    hits = {}
    pdf = tiny_pdf("A real paragraph of document text about the measured topic, long enough to count as a page. " * 6)
    big = "<html><body><article><h1>Title</h1>" + "<p>" + ("A real paragraph of page text about the subject. " * 40) + "</p></article></body></html>"

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            p = self.path
            hits[p] = hits.get(p, 0) + 1
            n = hits[p]
            if p.startswith("/api?url="):
                url = p.split("=", 1)[1]
                ok = "gone" in url
                body = json.dumps({"archived_snapshots": {"closest": {"available": True, "status": "200", "timestamp": "20250101"}}
                                   if ok else {}})
                return self.send(200, "application/json", body)
            if p.startswith("/raw/"):
                return self.send(200, "text/html", big)
            if p == "/html":
                ua_ok = "Sec-Fetch-Mode" in self.headers and self.headers.get("Accept", "").startswith("text/html")
                return self.send(200 if ua_ok or "nohdr" not in p else 403, "text/html", big)
            if p == "/needs-headers":
                return self.send(200, "text/html", big) if self.headers.get("Sec-Fetch-Mode") == "navigate" else self.send(403, "text/html", "no")
            if p == "/text":
                return self.send(200, "text/plain; charset=utf-8", "Plain text line about the subject, long enough to count. " * 40)
            if p == "/json":
                return self.send(200, "application/json", json.dumps({"k": "A JSON value about the subject, long enough. " * 40}))
            if p == "/limited":
                return self.send(200, "text/html", big) if n >= 2 else self.send(429, "text/html", "slow down", {"Retry-After": "1"})
            if p == "/limited-long":
                return self.send(429, "text/html", "slow down", {"Retry-After": "3600"})
            if p == "/gone":
                return self.send(404, "text/html", "not here")
            if p == "/gone410":
                return self.send(410, "text/html", "gone")
            if p == "/busy":
                return self.send(200, "text/html", big) if n >= 2 else self.send(503, "text/html", "busy")
            if p == "/landing.pdf":
                return self.send(200, "text/html", big)
            if p == "/missing":
                return self.send(404, "text/html", "not here")
            if p == "/doc.pdf":
                return self.send(403, "text/html", "no")
            chrome = "Chrome/" in self.headers.get("User-Agent", "")
            if p == "/ua.pdf":       # (a PDF host that refuses LDR's own agent string, serves Chrome's)
                return self.send(200, "application/pdf", pdf) if chrome else self.send(403, "text/html", "no")
            if p == "/ldrua.pdf":    # (one that serves LDR's own agent string, refuses Chrome's: the 11-30 H regression)
                return self.send(403, "text/html", "no") if chrome else self.send(200, "application/pdf", pdf)
            if p == "/ua404.pdf":    # (review 11-30 SHOULD 3: a 404 to LDR's agent, a PDF to Chrome's - PV must NOT retry it)
                return self.send(200, "application/pdf", pdf) if chrome else self.send(404, "text/html", "no")
            return self.send(500, "text/plain", "x")

        def send(self, st, ct, body, extra=None):
            b = body if isinstance(body, bytes) else body.encode()
            self.send_response(st)
            self.send_header("Content-Type", ct)
            self.send_header("Content-Length", str(len(b)))
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(b)

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base_url = f"http://127.0.0.1:{port}"
    ARCHIVE_API = base_url + "/api?url="
    ARCHIVE_RAW = base_url + "/raw/{ts}/{url}"
    RETRY_WAITS, HOST_GAP_S, ARCH_GAP_S = (0.2, 0.2), 0.0, 0.0
    paths = {"html": "/needs-headers", "text": "/text", "json": "/json", "lim": "/limited", "limlong": "/limited-long",
             "gone": "/gone", "gonenone": "/missing", "g410": "/gone410", "busy": "/busy", "pdfland": "/landing.pdf",
             "pdf403": "/doc.pdf", "uapdf": "/ua.pdf", "ldruapdf": "/ldrua.pdf", "ua404pdf": "/ua404.pdf"}
    sample = d / "sample.jsonl"
    with open(sample, "w") as f:
        for k, p in paths.items():
            f.write(json.dumps({"url": base_url + p, "stratum": k, "shop": False, "kind": "pdf" if p.endswith(".pdf") else "web"}) + "\n")
    want = {   # arm -> stratum -> (outcome, mech)
        "B": {"html": "failed", "text": "failed", "json": "failed", "lim": "failed", "limlong": "failed", "gone": "failed",
              "gonenone": "failed", "g410": "failed", "busy": "failed", "pdfland": "failed", "pdf403": "failed"},
        "H": {"html": "success", "text": "failed", "json": "failed", "lim": "failed", "limlong": "failed", "gone": "failed",
              "gonenone": "failed", "g410": "failed", "busy": "failed", "pdfland": "failed", "pdf403": "failed"},
        "RAT": {"html": "failed", "text": "success", "json": "success", "lim": "success", "limlong": "failed", "gone": "success",
                "gonenone": "failed", "g410": "success", "busy": "success", "pdfland": "failed", "pdf403": "failed"},
        "ALL": {"html": "success", "text": "success", "json": "success", "lim": "success", "limlong": "failed", "gone": "success",
                "gonenone": "failed", "g410": "success", "busy": "success", "pdfland": "failed", "pdf403": "failed"},
    }
    for arm, ua, ldrua in (("B", "failed", "success"), ("H", "success", "failed"), ("RAT", "failed", "success"),
                           ("ALL", "success", "failed")):
        want[arm].update({"uapdf": ua, "ldruapdf": ldrua, "ua404pdf": "success" if arm in ("H", "ALL") else "failed"})
    want["B2"] = dict(want["B"])
    want["PV"] = dict(want["B"], uapdf="success")   # (PV changes only a PDF that LDR's own agent got a 403 on)
    mech = {"text": "text", "json": "text", "lim": "retry", "busy": "retry", "gone": "archive", "gonenone": "archive-none",
            "g410": "archive"}
    fails, n = [], 0
    # (each arm in its own interpreter: the class patches are per process)
    import subprocess
    # the guard's negative controls FIRST (Karl 11-30: a check that cannot fail proves nothing; review 11-30 SHOULD 1: before
    # any arm runs, and a failure stops the selftest)
    n += 1
    own = d / "writable-probe"
    (own / "logs").mkdir(parents=True, exist_ok=True)
    try:
        require_sandbox(str(own))
        fails.append("require_sandbox accepted a writable folder")
    except SystemExit:
        pass
    gd = d / "guard"
    p = subprocess.run([sys.executable, "-I", "-B", __file__, "_selftest_guard", str(gd)], capture_output=True, text=True,
                       timeout=120)
    n += 1
    own_lines = (gd / "fetch-guard.jsonl").read_text().splitlines() if (gd / "fetch-guard.jsonl").exists() else []
    if len(own_lines) != 1:
        fails.append(f"guard: the run's own log has {len(own_lines)} line(s), want 1 (the wrapper must pass a line through)")
    n += 1
    if p.returncode != 3 or (gd / "elsewhere.jsonl").exists():
        fails.append(f"guard: a changed LOG_PATH was not stopped (rc {p.returncode}, elsewhere written: "
                     f"{(gd / 'elsewhere.jsonl').exists()}) {p.stderr[-200:]}")
    for which in ("ldr", "parent"):   # (review 11-30 SHOULD 2: under LDR's folder AND outside both folders)
        n += 1
        p = subprocess.run([sys.executable, "-I", "-B", __file__, "_selftest_outside", str(d), which], capture_output=True,
                           text=True, timeout=120)
        if p.returncode == 0 or "not inside" not in p.stderr:
            fails.append(f"guard: a fetch-guard log outside the harness folder ({which}) was not refused (rc {p.returncode})")
    if fails:
        srv.shutdown()
        for f in fails:
            print("  FAIL " + f)
        print(f"refetch selftest: {n} checks, {len(fails)} failure(s) - stopped before the arms")
        return 1
    for arm in ARMS:
        hits.clear()
        od = d / arm
        size0 = os.path.getsize(LDR_GUARD_LOG) if os.path.exists(LDR_GUARD_LOG) else -1   # (run while LDR is idle)
        p = subprocess.run([sys.executable, "-I", "-B", __file__, "_selftest_arm", arm, str(sample), str(od), base_url],
                           capture_output=True, text=True, timeout=300)
        res = {}
        for line in (od / f"{arm}.jsonl").read_text().splitlines() if (od / f"{arm}.jsonl").exists() else []:
            r = json.loads(line)
            res[r["stratum"]] = r
        for st, oc in want[arm].items():
            n += 1
            got = res.get(st, {})
            ok = got.get("outcome") == oc and (oc != "success" or got.get("junk") in ("OK", "OK_thin"))
            if ok and arm in ("RAT", "ALL") and st in mech:
                ok = got.get("mech") == mech[st]
            if ok and arm == "PV" and st == "uapdf":
                ok = got.get("mech") == "pdf403" and got.get("chain", [])[:2] == ["403", "200"]
            if not ok:
                fails.append(f"{arm}/{st}: {got.get('outcome')} {got.get('mech')} {got.get('chain')} (want {oc}) {p.stderr[-200:]}")
        n += 1
        if not res or any("text" in json.dumps(r) and "chars" not in r for r in res.values()):
            fails.append(f"{arm}: no results")
        n += 1
        if (os.path.getsize(LDR_GUARD_LOG) if os.path.exists(LDR_GUARD_LOG) else -1) != size0:   # (LDR's own fetch-guard log: its size only, never its content)
            fails.append(f"{arm}: LDR's logs/fetch-guard.jsonl grew during the arm (the redirect did not take)")
        rows = (od / f"{arm}.jsonl").read_text() if (od / f"{arm}.jsonl").exists() else ""
        n += 1
        if "subject" in rows:   # (never page text in the results)
            fails.append(f"{arm}: page text in the results")
    srv.shutdown()
    for f in fails:
        print("  FAIL " + f)
    print(f"refetch selftest: {n} checks, {len(fails)} failure(s)")
    return 0 if not fails else 1


def tiny_pdf(text):
    """a one-page PDF holding TEXT (Helvetica, one line per 80 characters; no parentheses or backslashes in TEXT)"""
    lines = [text[i:i + 80] for i in range(0, len(text), 80)]
    stream = b"BT /F1 10 Tf 40 750 Td 12 TL " + b" ".join(b"(" + x.encode() + b") '" for x in lines) + b" ET"
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
            b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offs = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offs.append(len(out))
        out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    x = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % o for o in offs)
    return out + b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, x)


def _selftest_guard(d):
    """(selftest only) one line through the wrapper into this run's log, then LOG_PATH pointed elsewhere: must exit 3, unwritten"""
    require_sandbox()   # (review 11-30 LOW 7: before the folder is made)
    d = Path(d)
    d.mkdir(parents=True, exist_ok=True)
    for f in ("fetch-guard.jsonl", "elsewhere.jsonl"):   # (review 11-30 LOW 6: a second selftest starts clean)
        (d / f).unlink(missing_ok=True)
    L = load_ldr(d / "fetch-guard.jsonl")
    fg = L[3]
    fg._event("selftest", "http://127.0.0.1/guard", "selftest")
    fg.LOG_PATH = str(d / "elsewhere.jsonl")
    fg._event("selftest", "http://127.0.0.1/guard", "selftest")
    return 0   # (reached only if the wrapper did not stop the process)


def _selftest_outside(d, which):
    """(selftest only) a fetch-guard log outside the harness folder must be refused before LDR is imported: one under LDR's
    folder, one outside both folders (the harness folder's parent)"""
    load_ldr(os.path.join(LDR_WS, "logs", "never-written.jsonl") if which == "ldr"
             else os.path.join(os.path.dirname(HERE), "never-written.jsonl"))
    return 0


def _selftest_arm(arm, sample, out_dir, base_url):
    global ARCHIVE_API, ARCHIVE_RAW, RETRY_WAITS, HOST_GAP_S, ARCH_GAP_S, WORKERS
    require_sandbox()   # (review 11-30 LOW 7: before the folder is made)
    if arm == "PV":     # (review 11-30 SHOULD 4: in order on one session, so a header the 403 retry left behind shows on /ldrua.pdf)
        WORKERS = 1
    ARCHIVE_API = base_url + "/api?url="
    ARCHIVE_RAW = base_url + "/raw/{ts}/{url}"
    RETRY_WAITS, HOST_GAP_S, ARCH_GAP_S = (0.2, 0.2), 0.0, 0.0
    os.makedirs(out_dir, exist_ok=True)
    L = load_ldr(os.path.join(out_dir, "fetch-guard.jsonl"))
    SafeSession = L[5]
    return run(arm, sample, out_dir, L, session_factory=lambda: SafeSession(allow_localhost=True))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["selftest"]:
        sys.exit(selftest(a[1]))
    if a[:1] == ["_selftest_arm"]:
        sys.exit(_selftest_arm(*a[1:5]))
    if a[:1] == ["_selftest_guard"]:
        sys.exit(_selftest_guard(a[1]))
    if a[:1] == ["_selftest_outside"]:
        sys.exit(_selftest_outside(a[1], a[2]))
    if a[:1] == ["dry"]:
        L = load_ldr(os.path.join(os.path.dirname(os.path.abspath(__file__)), "scratch", "dry-fetch-guard.jsonl"))
        print("dry: LDR's downloaders imported, the tracker is", L[0].AdaptiveRateLimitTracker.__name__, "- nothing fetched")
        sys.exit(0)
    if len(a) == 3 and a[0] in ARMS:
        sys.exit(run(a[0], a[1], a[2]))
    print(__doc__)
    sys.exit(2)

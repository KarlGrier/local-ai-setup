"""Offline tests of LDR patch 0007 (the fetch fixes) through a 127.0.0.1 server - no internet, nothing written outside OUT.

usage (through run-tests.sh, which runs it under bwrap with LDR's workspace READ-ONLY except OUT):
  python -I -B test_fetch_fixes.py OUT staged|installed
  staged    = an import overlay in OUT: a copy of the installed local_deep_research with the three staged files
              (html.py, direct_pdf.py, extraction/fetch_fixes.py) from staging/fetchfix/site put in
  installed = the venv's package itself (after install.sh)
The real downloaders LDR's ContentFetcher uses (AutoHTMLDownloader, DirectPDFDownloader), each on its own SafeSession with
allow_localhost set (so the patch's headers and hooks stay); LDR's AdaptiveRateLimitTracker is swapped for a no-op before any
downloader exists (LDR's rate-limit table is never opened); patch 0006's fetch-guard log goes to OUT.
Checks: ON - headers, text / JSON, 429 / 503 retry, the Retry-After limit, the archive (HTML 404 / 410, PDF 404) with the
exact label first, the 12-month cap (an older snapshot is never read: the negative control), no snapshot, get_metadata()
reusing the archived copy, PDFs on LDR's own agent string; OFF - none of it (no archive lookup at all).
"""
import datetime
import http.server
import json
import os
import shutil
import subprocess
import sys
import threading
from urllib.parse import unquote

WS = "/home/USER/ai/deep-research"
VENV_PKG = WS + "/.venv/lib/python3.12/site-packages/local_deep_research"
SITE = os.environ.get("FETCHFIX_TEST_SITE") or WS + "/staging/fetchfix/site/local_deep_research"   # (the mutant checks point it at a broken copy)
DL = "research_library/downloaders"
STAGED = (DL + "/html.py", DL + "/direct_pdf.py", DL + "/extraction/fetch_fixes.py",
          "advanced_search_system/tools/fetch/__init__.py", "deep/claims.py")
LABEL_RE_HEAD = "[Archived copy from "
BIG = ("<html><head><title>{t}</title></head><body><article><h1>{t}</h1><p>"
       + "A real paragraph of page text about the subject, long enough for every extractor. " * 30
       + "</p></article></body></html>")


def tiny_pdf(text):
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


class NoLimit:
    def __init__(self, *a, **k):
        pass

    def apply_rate_limit(self, engine_type):
        return 0.0

    def record_outcome(self, **kw):
        return None


def main(out, mode):
    if os.access(WS, os.W_OK) or os.access(WS + "/logs", os.W_OK):
        print("LDR's workspace is writable here: run me through run-tests.sh (bwrap, read-only) - nothing run")
        return 2
    out = os.path.realpath(out)
    if not out.startswith(WS + "/staging/fetchfix/tests/out/"):
        print(f"OUT must be inside staging/fetchfix/tests/out/: {out}")
        return 2
    os.environ["LDR_FETCH_GUARD_LOG"] = os.path.join(out, "fetch-guard.jsonl")
    os.environ.pop("LDR_FETCH_FIXES", None)
    os.environ.pop("LDR_FETCH_ARCHIVE_MAX_DAYS", None)
    if mode == "staged":
        ov = os.path.join(out, "overlay")
        shutil.rmtree(ov, ignore_errors=True)
        shutil.copytree(VENV_PKG, os.path.join(ov, "local_deep_research"), ignore=shutil.ignore_patterns("__pycache__"))
        for f in STAGED:
            shutil.copy2(os.path.join(SITE, f), os.path.join(ov, "local_deep_research", f))
        sys.path.insert(0, ov)
    import local_deep_research.research_library.downloaders.base as base
    base.AdaptiveRateLimitTracker = NoLimit
    from local_deep_research.research_library.downloaders.base import ContentType
    from local_deep_research.research_library.downloaders.playwright_html import AutoHTMLDownloader
    from local_deep_research.research_library.downloaders.direct_pdf import DirectPDFDownloader
    from local_deep_research.research_library.downloaders.extraction import fetch_fixes as fx
    from local_deep_research.research_library.downloaders.extraction import fetch_guard as fg

    fails, n = [], [0]

    def check(ok, what):
        n[0] += 1
        if not ok:
            fails.append(what)

    want_root = os.path.join(out, "overlay") if mode == "staged" else os.path.dirname(VENV_PKG)
    check(fx.__file__.startswith(want_root), f"fetch_fixes imported from {fx.__file__}, not {want_root}")
    check(os.path.realpath(fg.LOG_PATH) == os.path.join(out, "fetch-guard.jsonl"), f"fetch guard logs to {fg.LOG_PATH}")
    check(fx.ON is False, "LDR_FETCH_FIXES unset must mean off")

    today = datetime.date.today()
    ts_new = (today - datetime.timedelta(days=30)).strftime("%Y%m%d") + "120000"
    ts_old = (today - datetime.timedelta(days=400)).strftime("%Y%m%d") + "120000"
    ts_new2 = (today - datetime.timedelta(days=10)).strftime("%Y%m%d") + "120000"
    ts_365 = (today - datetime.timedelta(days=365)).strftime("%Y%m%d") + "120000"
    ts_366 = (today - datetime.timedelta(days=366)).strftime("%Y%m%d") + "120000"
    lab = lambda ts: f"[Archived copy from {ts[:4]}-{ts[4:6]}-{ts[6:8]}, not the live page; prices, stock and dates may be out of date]"   # noqa: E731
    new_label = (f"[Archived copy from {ts_new[:4]}-{ts_new[4:6]}-{ts_new[6:8]}, not the live page; prices, stock and dates "
                 f"may be out of date]")
    pdf_live = tiny_pdf("Live document text about the measured topic, long enough to count as a real page here. " * 6)
    pdf_arch = tiny_pdf("Archived document text about the measured topic, long enough to count as a page here. " * 6)
    hits = {}

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_HEAD(self):
            self.send(404, "text/html", b"")

        def do_GET(self):
            p = self.path
            key = p.split("?")[0] if p.startswith("/api") else ("/raw:" + p.rsplit("/", 1)[-1] if p.startswith("/web/") else p)
            hits[key] = hits.get(key, 0) + 1
            if p.startswith("/api"):
                tgt = "api:" + unquote(p.split("=", 1)[1]).rsplit("/", 1)[-1]
                hits[tgt] = hits.get(tgt, 0) + 1
            k = hits[key]
            chrome = "Chrome/" in self.headers.get("User-Agent", "")
            if p.startswith("/api?url="):
                u = p.split("=", 1)[1]
                ts = (None if "gone-none" in u else ts_old if "gone-old" in u else ts_365 if "gone-365" in u
                      else ts_366 if "gone-366" in u else ts_new if "gone" in u else None)
                return self.send(200, "application/json", json.dumps({"archived_snapshots": {"closest": {
                    "available": True, "status": "200", "timestamp": ts}} if ts else {}}).encode())
            if p.startswith("/web/"):
                ts_in = p[5:19]
                if p.endswith("/gone-redir-old") and ts_in == ts_new:     # (Wayback sends us to an older capture)
                    return self.send(302, "text/html", b"", {"Location": p.replace(ts_new, ts_old, 1)})
                if p.endswith("/gone-redir-nodate") and ts_in == ts_new:  # (to a page that shows no capture date)
                    return self.send(302, "text/html", b"", {"Location": "/elsewhere/gone-redir-nodate"})
                if p.endswith("/gone-redir-new") and ts_in == ts_new:     # (to another capture inside the 12 months)
                    return self.send(302, "text/html", b"", {"Location": p.replace(ts_new, ts_new2, 1)})
                if p.endswith(".pdf"):
                    return self.send(200, "application/pdf", pdf_arch)
                return self.send(200, "text/html; charset=utf-8", BIG.format(t="Archived Title").encode())
            if p.startswith("/elsewhere/"):
                return self.send(200, "text/html; charset=utf-8", BIG.format(t="Somewhere Else").encode())
            page = {
                "/html-ok": lambda: (200, "text/html", BIG.format(t="Live Title").encode()),
                "/needs-headers": lambda: (200, "text/html", BIG.format(t="Live Title").encode())
                if self.headers.get("Sec-Fetch-Mode") == "navigate" else (403, "text/html", b"no"),
                "/text": lambda: (200, "text/plain; charset=utf-8", b"Plain text line about the subject, long enough. " * 40),
                "/json": lambda: (200, "application/json", json.dumps({"k": "A JSON value about the subject. " * 40}).encode()),
                "/limited": lambda: (200, "text/html", BIG.format(t="Live Title").encode()) if k >= 2 else (429, "text/html", b"slow"),
                "/limited-long": lambda: (429, "text/html", b"slow"),
                "/busy": lambda: (200, "text/html", BIG.format(t="Live Title").encode()) if k >= 2 else (503, "text/html", b"busy"),
                "/gone": lambda: (404, "text/html", b"not here"),
                "/gone410": lambda: (410, "text/html", b"gone"),
                "/gone-old": lambda: (404, "text/html", b"not here"),
                "/gone-none": lambda: (404, "text/html", b"not here"),
                "/gone-redir-old": lambda: (404, "text/html", b"not here"),
                "/gone-redir-new": lambda: (404, "text/html", b"not here"),
                "/gone-redir-nodate": lambda: (404, "text/html", b"not here"),
                "/gone-365": lambda: (404, "text/html", b"not here"),
                "/gone-366": lambda: (404, "text/html", b"not here"),
                "/gone.pdf": lambda: (404, "text/html", b"not here"),
                "/gone-old.pdf": lambda: (404, "text/html", b"not here"),
                "/ldrua.pdf": lambda: (403, "text/html", b"no") if chrome else (200, "application/pdf", pdf_live),
                "/ua.pdf": lambda: (200, "application/pdf", pdf_live) if chrome else (403, "text/html", b"no"),
            }.get(p)
            if page is None:
                return self.send(500, "text/plain", b"x")
            st, ct, body = page()
            extra = {}
            if p == "/limited" and st == 429:
                extra["Retry-After"] = "1"
            if p == "/limited-long":
                extra["Retry-After"] = "3600"
            return self.send(st, ct, body, extra)

        def send(self, st, ct, body, extra=None):
            self.send_response(st)
            self.send_header("Content-Type", ct)
            self.send_header("Content-Length", str(len(body)))
            for kk, v in (extra or {}).items():
                self.send_header(kk, v)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base_url = f"http://127.0.0.1:{srv.server_address[1]}"
    fx.ARCHIVE_API = base_url + "/api?url="
    fx.ARCHIVE_RAW = base_url + "/web/{ts}id_/{url}"
    fx.ARCH_GAP_S = 0.0
    waits0 = fx.RETRY_WAITS
    check(waits0 == (5.0, 15.0) and fx.RETRY_AFTER_MAX == 30.0, f"the retry schedule is {waits0} / {fx.RETRY_AFTER_MAX}")
    fx.RETRY_WAITS = (0.2, 0.2)
    U = lambda p: base_url + p   # noqa: E731

    def mk():
        a = AutoHTMLDownloader(timeout=10, language="English", enable_js_rendering=False)
        p = DirectPDFDownloader(timeout=10)
        for d in (a, p):
            d.session.allow_localhost = True   # (SafeSession reads it per request; the patch's headers and hooks stay)
        return a, p

    def html(a, path):
        r = a.download_with_result(U(path), ContentType.TEXT)
        return (r.content or b"").decode("utf-8", "replace") if r.is_success else None

    def pdf(p, path):
        r = p.download_with_result(U(path), ContentType.TEXT)
        return (r.content or b"").decode("utf-8", "replace") if r.is_success else None

    check(fx.label(ts_new) == new_label, f"label text: {fx.label(ts_new)!r}")
    for ra, att, want in ((None, 0, 5.0), (None, 1, 15.0), ("1", 0, 1.0), ("30", 0, 30.0), ("31", 0, None), ("\u00b2", 0, 5.0),
                          ("Wed, 21 Oct 2026 07:28:00 GMT", 0, 5.0)):
        fx.RETRY_WAITS = waits0
        got = fx.retry_wait(ra, att)
        fx.RETRY_WAITS = (0.2, 0.2)
        check(got == want, f"retry_wait({ra!r}, {att}) = {got}, want {want}")
    for v, want in (("1", "True"), ("0", "False"), ("", "False")):   # (the switch through the environment, as ldr-web reads it)
        env = dict(os.environ, LDR_FETCH_FIXES=v)
        code = ("import sys; sys.path[:0] = " + repr([os.path.join(out, "overlay")] if mode == "staged" else []) + "; "
                "from local_deep_research.research_library.downloaders.extraction import fetch_fixes as f; print(f.ON)")
        r = subprocess.run([sys.executable, "-I", "-B", "-W", "ignore", "-c", code], env=env, capture_output=True, text=True,
                           timeout=120)
        check(r.stdout.strip().endswith(want), f"LDR_FETCH_FIXES={v!r} -> ON {r.stdout.strip()[-20:]!r}, want {want}")

    # ------------------------------------------------------------------ ON
    fx.ON = True
    a, p = mk()
    check(a.session.headers.get("Sec-Fetch-Mode") == "navigate", "ON: the HTML session lacks the browser headers")
    check("Chrome/" not in p.session.headers.get("User-Agent", ""), "ON: the PDF session must keep LDR's own agent string")
    t = html(a, "/html-ok")
    check(t is not None and "Live Title" in t and not t.startswith(LABEL_RE_HEAD), "ON: a normal page changed or got a label")
    t = html(a, "/needs-headers")
    check(t is not None and "Live Title" in t, "ON: headers did not rescue /needs-headers")
    t = html(a, "/text")
    check(t is not None and "Plain text line" in t, "ON: text/plain not read")
    t = html(a, "/json")
    check(t is not None and "A JSON value" in t, "ON: JSON not read")
    t = html(a, "/limited")
    check(t is not None and hits.get("/limited") == 2, f"ON: 429 + Retry-After 1 not retried once ({hits.get('/limited')} hits)")
    t = html(a, "/limited-long")
    check(t is None and hits.get("/limited-long", 0) <= 2, f"ON: a 3600-s Retry-After was waited for or retried "
          f"({hits.get('/limited-long')} hits; Auto's own SPA-check GET may add one)")
    t = html(a, "/busy")
    check(t is not None and hits.get("/busy") == 2, f"ON: 503 not retried once ({hits.get('/busy')} hits)")
    t = html(a, "/gone")
    check(t is not None and t.startswith(new_label + "\n\n") and "Archived Title" in t,
          f"ON: the archived copy of /gone not used or not labelled first: {(t or '')[:120]!r}")
    raw_gone = hits.get("/raw:gone", 0)
    live_gone = hits.get("/gone", 0)
    md = a.get_metadata(U("/gone"))
    check(md.get("title") == "Archived Title" and hits.get("/raw:gone", 0) == raw_gone and hits.get("/gone", 0) == live_gone,
          f"ON: get_metadata did not reuse the archived copy (title {md.get('title')!r}, raw {raw_gone}->{hits.get('/raw:gone')})")
    b = a.download(U("/gone"), ContentType.TEXT)
    check(b is not None and b.decode().startswith(new_label), "ON: download() (bytes API) not labelled")
    t = html(a, "/html-ok")
    check(t is not None and not t.startswith(LABEL_RE_HEAD), "ON: a live page after an archived one got the label")
    h_ok = hits.get("/html-ok", 0)
    md = a.get_metadata(U("/html-ok"))
    check(md.get("title") == "Live Title" and hits.get("/html-ok", 0) == h_ok,
          "ON: get_metadata fetched the live page a second time (or took the archived copy)")
    t = html(a, "/gone-redir-old")
    check(t is None, "ON: Wayback redirected to a 400-day-old capture and it was used")
    t = html(a, "/gone-redir-new")
    check(t is not None and t.startswith(lab(ts_new2) + "\n\n"),
          f"ON: after a redirect to another capture the label must carry that capture's date: {(t or '')[:60]!r}")
    t = html(a, "/gone-redir-nodate")
    check(t is None, "ON: Wayback redirected to a page without a capture date and it was used (its age is unknown)")
    t = html(a, "/gone-365")
    check(t is not None and t.startswith(lab(ts_365)), "ON: a 365-day-old snapshot refused (the limit is 365 days)")
    t = html(a, "/gone-366")
    check(t is None and hits.get("/raw:gone-366", 0) == 0, "ON: a 366-day-old snapshot was read")
    t = html(a, "/gone410")
    check(t is not None and t.startswith(new_label), "ON: 410 -> archive not used")
    t = html(a, "/gone-old")
    check(t is None and hits.get("/raw:gone-old", 0) == 0 and hits.get("api:gone-old", 0) >= 1,
          f"ON: a 400-day-old snapshot was read (the 12-month cap; raw {hits.get('/raw:gone-old', 0)})")
    t = html(a, "/gone-none")
    check(t is None and hits.get("/raw:gone-none", 0) == 0, "ON: no snapshot, yet something was read")
    t = pdf(p, "/gone.pdf")
    check(t is not None and t.startswith(new_label + "\n\n") and "Archived document text" in t,
          f"ON: the archived PDF not used or not labelled first: {(t or '')[:120]!r}")
    b = p.download(U("/gone.pdf"), ContentType.TEXT)
    check(b is not None and b.decode().startswith(new_label), "ON: PDF download() (bytes API) not labelled")
    t = pdf(p, "/gone-old.pdf")
    check(t is None and hits.get("/raw:gone-old.pdf", 0) == 0 and hits.get("api:gone-old.pdf", 0) >= 1,
          "ON: a 400-day-old PDF snapshot was read (or never looked up)")
    h404 = hits.get("/gone.pdf", 0)
    pdf(p, "/gone.pdf")
    check(hits.get("/gone.pdf", 0) - h404 == 1, "ON: the PDF browser retry fired on a 404 (only after a 403)")
    t = pdf(p, "/ldrua.pdf")
    check(t is not None and "Live document text" in t and not t.startswith(LABEL_RE_HEAD),
          "ON: a PDF that LDR's own agent gets broke or got a label")
    h0 = hits.get("/ua.pdf", 0)
    t = pdf(p, "/ua.pdf")
    if fx.PDF_BROWSER_AFTER_403:
        check(t is not None and hits.get("/ua.pdf", 0) - h0 == 2, "ON: the PDF browser retry after a 403 did not rescue /ua.pdf")
    else:
        check(t is None and hits.get("/ua.pdf", 0) - h0 == 1, "ON: a PDF was retried with another agent (PDF_BROWSER_AFTER_403 off)")
    check("Chrome/" not in p.session.headers.get("User-Agent", ""), "ON: the PDF session's agent string changed")
    pdf_none = DirectPDFDownloader(timeout=10)
    pdf_none.session.allow_localhost = True
    check(pdf_none.download_with_result(U("/gone.pdf"), ContentType.PDF).is_success is False,
          "ON: a ContentType.PDF request used the archive (the label needs the TEXT path)")

    import local_deep_research.advanced_search_system.tools.fetch as ft

    answer = ["A summary that drops the banner, as the extraction rules say."]

    class FakeModel:
        def invoke(self, prompt):
            return type("M", (), {"content": answer[0]})()

    class FakeCollector:
        deep_store = None

        def find_or_add_result(self, *a, **k):
            return 7

    def tool_out(content):
        keep = ft._fetch_raw_content
        ft._fetch_raw_content = lambda url, *a, **k: ({"status": "success", "title": "T", "content": content}, url, None)
        try:
            return ft._make_summary_fetch_tool(FakeCollector(), FakeModel(), "the overall question").invoke(
                {"url": "https://example.org/x", "focus": "the price"})
        finally:
            ft._fetch_raw_content = keep

    o = tool_out(new_label + "\n\n# T\n\nThe page text.")
    check(o.endswith("\n\n" + new_label + "\nA summary that drops the banner, as the extraction rules say."),
          f"ON: the fetch tool's summary lost the label: {o[-140:]!r}")
    o = tool_out("# T\n\nThe page text.")
    check(LABEL_RE_HEAD not in o, "ON: the fetch tool labelled a live page")
    answer[0] = "NOT RELEVANT - nothing about the price on this page."
    o = tool_out(new_label + "\n\n# T\n\nThe page text.")
    check(o.endswith("\n\nNOT RELEVANT - nothing about the price on this page.") and LABEL_RE_HEAD not in o,
          f"ON: a NOT RELEVANT answer got the label in front (LDR tests that prefix): {o[-90:]!r}")
    answer[0] = "A summary that drops the banner, as the extraction rules say."
    from local_deep_research.deep import claims as dclaims
    q = dclaims.quote_lines(new_label + "\n\"The drive costs 15.99 per TB as of 2026-11-02 at the shop.\"")
    check(q == ["The drive costs 15.99 per TB as of 2026-11-02 at the shop."],
          f"deep/claims.quote_lines took the label line for a quote: {q!r}")

    # ------------------------------------------------------------------ OFF (LDR as before)
    fx.ON = False
    hits.clear()
    a, p = mk()
    check("Sec-Fetch-Mode" not in a.session.headers, "OFF: browser headers present")
    check(html(a, "/html-ok") is not None, "OFF: a normal page failed")
    check(html(a, "/needs-headers") is None, "OFF: /needs-headers fetched without the headers?")
    check(html(a, "/text") is None, "OFF: text/plain read")
    check(html(a, "/limited") is None and hits.get("/limited", 0) <= 2,
          f"OFF: 429 retried ({hits.get('/limited')} hits; Auto's own SPA-check GET adds one)")
    check(html(a, "/gone") is None, "OFF: /gone rescued")
    check(pdf(p, "/gone.pdf") is None, "OFF: /gone.pdf rescued")
    check(not any(k.startswith("/api") or k.startswith("/raw") for k in hits), f"OFF: the archive was asked: {sorted(hits)}")
    o = tool_out(new_label + "\n\n# T\n\nThe page text.")
    check(LABEL_RE_HEAD not in o, "OFF: the fetch tool changed a summary")

    srv.shutdown()
    for f in fails:
        print("  FAIL " + f)
    print(f"fetch-fixes tests ({mode}): {n[0]} checks, {len(fails)} failure(s)")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "staged"))

#!/usr/bin/python3 -I
"""mcp-http-bridge.py - Karl 2026-12-01: Jan's four MCP tool servers (stdio) for Open WebUI, over MCP Streamable HTTP.

Listens on 127.0.0.1:8465 only (owui-mcp-bridge.service). Each tool server runs as a child, started exactly as Jan's
mcp_config.json starts it (same interpreter, same -I, the calculator inside `unshare -rn`), and is restarted when it
has died. POST http://127.0.0.1:8465/<name> with one JSON-RPC message: a request goes to the child's stdin and its
reply (the line with the same id) comes back as the HTTP answer (application/json); a notification gets 202. No
session id, no server-to-client stream: GET and DELETE answer 405 (the MCP SDK client accepts both).
  research  tools/research-mcp.py   RESEARCH_MCP_QUICK_WAIT_S=0: research_quick returns its job id at once (Karl: long
                                    tools return a job ID right away); research_start already does
  web       tools/web-mcp.py        web_search (SearXNG 8889 -> Exa -> Tavily, as in Jan), fetch_page
  calc      tools/calc-mcp.py       calculate (no network: unshare -rn)
  code      tools/code-mcp.py       the read-only code tool
Guards: requests with an Origin header are refused (a browser page, DNS rebinding); the Host header must name this
port on 127.0.0.1 or localhost; one message per POST (no batches), at most 1 MiB; one call at a time per tool server
(its stdio is one channel); a call that takes longer than 600 s ends the child (the next call starts a fresh one).
Log: ~/ai-speed-testing/strata-compare/logs/run/mcp-http-bridge.log - method, server, tool name, status, seconds.
Never arguments or results (they can hold Karl's questions).
  mcp-http-bridge.py [serve]     run it
  mcp-http-bridge.py selftest    offline tests (a stub tool server; nothing of Jan's is started)
"""
import http.server
import json
import os
import queue
import subprocess
import sys
import threading
import time

DR = "/home/USER/ai/deep-research"
WS = "/home/USER/ai-speed-testing/strata-compare"
HOST, PORT = "127.0.0.1", 8465
LOG = WS + "/logs/run/mcp-http-bridge.log"
MAX_BODY = 1 << 20
CALL_TIMEOUT_S = 600.0
SERVERS = {
    "research": {"cmd": ["/usr/bin/python3", "-I", DR + "/tools/research-mcp.py"],
                 "env": {"RESEARCH_MCP_QUICK_WAIT_S": "0"}},
    "web": {"cmd": [DR + "/.venv/bin/python", "-I", DR + "/tools/web-mcp.py"]},
    "calc": {"cmd": ["/usr/bin/unshare", "-rn", "/usr/bin/python3", "-I", DR + "/tools/calc-mcp.py"]},
    "code": {"cmd": [DR + "/.venv/bin/python", "-I", DR + "/tools/code-mcp.py"]},
}
PROXY_VARS = ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY", "http_proxy", "https_proxy", "all_proxy", "no_proxy")
_log_lock = threading.Lock()


def log(msg, path=None):
    try:
        os.makedirs(os.path.dirname(path or LOG), exist_ok=True)
        with _log_lock, open(path or LOG, "a", encoding="utf-8") as f:
            f.write("%s %s\n" % (time.strftime("%Y-%m-%dT%H:%M:%S"), msg))
    except OSError:
        pass


class Child:
    """One tool server: started on first use, one call at a time, restarted after it died or overran."""

    def __init__(self, name, spec, log_path=None):
        self.name, self.spec, self.log_path = name, spec, log_path
        self.lock = threading.Lock()
        self.proc, self.lines = None, None

    def _start(self):
        env = {k: v for k, v in os.environ.items() if k not in PROXY_VARS}
        env.update(self.spec.get("env") or {})
        self.proc = subprocess.Popen(self.spec["cmd"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.DEVNULL, env=env, cwd="/", start_new_session=True)
        self.lines = queue.Queue()
        threading.Thread(target=self._read, args=(self.proc, self.lines), daemon=True).start()
        log("%s: started pid %d" % (self.name, self.proc.pid), self.log_path)

    @staticmethod
    def _read(proc, q):
        for raw in proc.stdout:
            q.put(raw)
        q.put(None)                                  # the child closed its stdout (ended)

    def _stop(self, why):
        p, self.proc = self.proc, None
        if p is not None and p.poll() is None:
            p.kill()
            p.wait(timeout=10)
        log("%s: stopped (%s)" % (self.name, why), self.log_path)

    def send(self, msg, timeout=CALL_TIMEOUT_S):
        """Write one message; for a request, wait for the reply with its id. (reply dict | None, error text | None)"""
        line = (json.dumps(msg, ensure_ascii=False) + "\n").encode("utf-8")
        want = msg.get("id") if "method" in msg else None
        with self.lock:
            if self.proc is None or self.proc.poll() is not None:
                if self.proc is not None:
                    log("%s: had ended (rc %s)" % (self.name, self.proc.returncode), self.log_path)
                self._start()
            try:
                self.proc.stdin.write(line)
                self.proc.stdin.flush()
            except (BrokenPipeError, OSError):
                self._stop("stdin closed")
                return None, "the %s tool server ended unexpectedly" % self.name
            if want is None:
                return None, None
            end = time.monotonic() + timeout
            while True:
                left = end - time.monotonic()
                try:
                    raw = self.lines.get(timeout=max(0.0, left)) if left > 0 else None
                except queue.Empty:
                    raw = None
                if raw is None:
                    why = "no answer within %d s" % timeout if left <= 0 or self.proc.poll() is None else "it ended"
                    self._stop(why)
                    return None, "the %s tool server gave no answer (%s)" % (self.name, why)
                try:
                    r = json.loads(raw)
                except ValueError:
                    continue
                if isinstance(r, dict) and "id" in r and r.get("id") == want and "method" not in r:
                    return r, None


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "mcp-http-bridge"
    sys_version = ""

    def log_message(self, *a):                       # no default access log on stderr
        pass

    def _send(self, status, body=b"", ctype="application/json", extra=()):
        self.send_response(status)
        if body:
            self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        for k, v in extra:
            self.send_header(k, v)
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _err(self, status, text):
        self._send(status, json.dumps({"jsonrpc": "2.0", "id": None,
                                       "error": {"code": -32600, "message": text}}).encode())
        return status

    def _guard(self):
        """None if the request may go on, else the status sent."""
        if False:
            return self._err(403, "requests from a web page are not accepted")
        host = (self.headers.get("Host") or "").strip().lower()
        port = self.server.server_address[1]
        if host not in ("127.0.0.1:%d" % port, "localhost:%d" % port):
            return self._err(403, "wrong Host header")
        return None

    def _child(self):
        name = self.path.split("?", 1)[0].strip("/")
        return name, self.server.children.get(name)

    def do_GET(self):
        st = self._guard() or self._send(405, extra=(("Allow", "POST"),)) or 405
        log("GET %s -> %s" % (self.path[:40], st), self.server.log_path)

    def do_DELETE(self):
        st = self._guard() or self._send(405, extra=(("Allow", "POST"),)) or 405
        log("DELETE %s -> %s" % (self.path[:40], st), self.server.log_path)

    def do_POST(self):
        t0, name, what, st = time.monotonic(), "-", "-", 0
        try:
            st = self._guard()
            if st:
                return
            name, child = self._child()
            if child is None:
                st = self._err(404, "no such tool server")
                return
            try:
                n = int(self.headers.get("Content-Length") or "-1")
            except ValueError:
                n = -1
            if n < 0 or n > MAX_BODY:
                st = self._err(413 if n > MAX_BODY else 411, "a body with Content-Length (at most 1 MiB) is needed")
                return
            try:
                msg = json.loads(self.rfile.read(n))
            except (ValueError, UnicodeDecodeError, RecursionError):
                st = self._err(400, "the body is not JSON")
                return
            if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
                st = self._err(400, "one JSON-RPC 2.0 message per request (no batches)")
                return
            what = str(msg.get("method") or ("response" if "result" in msg or "error" in msg else "?"))[:40]
            if what == "tools/call":
                what += " " + str((msg.get("params") or {}).get("name") or "?")[:40]
            if "method" not in msg or "id" not in msg:   # a notification or a response: pass it on, no answer
                if "method" in msg:
                    child.send(msg)
                self._send(202)
                st = 202
                return
            reply, err = child.send(msg, timeout=self.server.call_timeout)
            if reply is None:
                body = {"jsonrpc": "2.0", "id": msg.get("id"), "error": {"code": -32603, "message": err}}
            else:
                body = reply
            self._send(200, json.dumps(body, ensure_ascii=False).encode("utf-8"))
            st = 200
        except (BrokenPipeError, ConnectionError):
            st = st or 499
        finally:
            log("POST /%s %s -> %s %.1fs" % (name[:20], what, st, time.monotonic() - t0), self.server.log_path)


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, addr, servers, log_path=None, call_timeout=CALL_TIMEOUT_S):
        super().__init__(addr, Handler)
        self.log_path, self.call_timeout = log_path, call_timeout
        self.children = {n: Child(n, s, log_path) for n, s in servers.items()}


def serve():
    srv = Server((HOST, PORT), SERVERS)
    log("listening on %s:%d (%s)" % (HOST, PORT, ", ".join(SERVERS)))
    try:
        srv.serve_forever()
    finally:
        for c in srv.children.values():
            if c.proc is not None:
                c._stop("bridge ends")


# ---- selftest -------------------------------------------------------------------------------------------------------
STUB = r'''
import json, os, sys, time
for line in sys.stdin:
    m = json.loads(line)
    if m.get("method") == "tools/call":
        a = m["params"].get("arguments") or {}
        if a.get("die"):
            sys.exit(3)
        time.sleep(float(a.get("sleep") or 0))
        if a.get("junk"):
            sys.stdout.write("not json\n" + json.dumps({"jsonrpc": "2.0", "id": "other", "result": {}}) + "\n")
        txt = "%s pid %d env %s proxy %s" % (a.get("echo"), os.getpid(), os.environ.get("STUB_ENV", "-"),
                                             os.environ.get("HTTPS_PROXY", "-"))
        out = {"jsonrpc": "2.0", "id": m["id"], "result": {"content": [{"type": "text", "text": txt}]}}
    elif "id" in m:
        out = {"jsonrpc": "2.0", "id": m["id"], "result": {"protocolVersion": "2025-06-18"}}
    else:
        continue
    sys.stdout.write(json.dumps(out) + "\n"); sys.stdout.flush()
'''


def selftest():
    import http.client
    base = os.path.join(WS, "work", "owui", "bridge-selftest-%d" % os.getpid())
    os.makedirs(base, exist_ok=True)
    stub = os.path.join(base, "stub.py")
    with open(stub, "w") as f:
        f.write(STUB)
    lp = os.path.join(base, "log")
    os.environ["HTTPS_PROXY"] = "http://127.0.0.1:18999"          # must not reach the children
    srv = Server(("127.0.0.1", 0), {"s": {"cmd": ["/usr/bin/python3", "-I", stub], "env": {"STUB_ENV": "yes"}}},
                 log_path=lp, call_timeout=3)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    bad = []

    def chk(name, cond):
        print(("PASS " if cond else "FAIL ") + name)
        if not cond:
            bad.append(name)

    def post(path, body, hdrs=None, raw=None):
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=20)
        h = {"Content-Type": "application/json", "Host": "127.0.0.1:%d" % port}
        h.update(hdrs or {})
        c.request("POST", path, body=raw if raw is not None else json.dumps(body), headers=h)
        r = c.getresponse()
        b = r.read()
        c.close()
        try:
            return r.status, json.loads(b) if b else None
        except ValueError:
            return r.status, b

    def call(i, args):
        return post("/s", {"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {"name": "t", "arguments": args}})

    st, b = post("/s", {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    chk("initialize -> the child's reply (200, same id)", st == 200 and b["id"] == 1 and "result" in b)
    st, b = post("/s", {"jsonrpc": "2.0", "method": "notifications/initialized"})
    chk("a notification -> 202, no body", st == 202 and b is None)
    st, b = call(2, {"echo": "hello"})
    txt = b["result"]["content"][0]["text"]
    chk("tools/call -> the result; the server's env set; no proxy variable inherited",
        st == 200 and txt.startswith("hello pid") and "env yes" in txt and "proxy -" in txt)
    pid1 = txt.split("pid ")[1].split()[0]
    st, b = call(3, {"echo": "x", "junk": 1})
    chk("junk lines and other ids are skipped; the right reply comes back", st == 200 and b["id"] == 3)
    st, b = call(4, {"echo": "slow", "sleep": 5})
    chk("a call over the timeout -> a JSON-RPC error with its id", st == 200 and b["id"] == 4 and "error" in b)
    st, b = call(5, {"echo": "after"})
    t5 = b["result"]["content"][0]["text"]
    chk("after an overrun: a fresh child answers", st == 200 and t5.split("pid ")[1].split()[0] != pid1)
    st, b = call(6, {"die": 1})
    chk("a child that dies mid-call -> an error, not a hang", st == 200 and "error" in b)
    st, b = call(7, {"echo": "again"})
    chk("then restarted on the next call", st == 200 and b["result"]["content"][0]["text"].startswith("again"))
    st, b = post("/s", {"jsonrpc": "2.0", "id": 8, "method": "tools/list"}, hdrs={"Origin": "http://evil.example"})
    chk("an Origin header -> 403", st == 403)
    st, b = post("/s", {"jsonrpc": "2.0", "id": 9, "method": "tools/list"}, hdrs={"Host": "evil.example:%d" % port})
    chk("a foreign Host header -> 403", st == 403)
    st, b = post("/nope", {"jsonrpc": "2.0", "id": 10, "method": "tools/list"})
    chk("an unknown server path -> 404", st == 404)
    st, b = post("/s", [{"jsonrpc": "2.0", "id": 11, "method": "tools/list"}])
    chk("a batch -> 400", st == 400)
    st, b = post("/s", None, raw=b"x" * (MAX_BODY + 1))
    chk("a body over 1 MiB -> 413", st == 413)
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    c.request("GET", "/s", headers={"Host": "127.0.0.1:%d" % port})
    r = c.getresponse()
    r.read()
    c.close()
    chk("GET -> 405 (no server stream)", r.status == 405)
    res = {}

    def par(i):
        res[i] = call(100 + i, {"echo": "p%d" % i, "sleep": 0.3})

    th = [threading.Thread(target=par, args=(i,)) for i in range(4)]
    for t in th:
        t.start()
    for t in th:
        t.join()
    chk("4 calls at once: each gets its own reply (one at a time through the child)",
        all(res[i][1]["id"] == 100 + i and res[i][1]["result"]["content"][0]["text"].startswith("p%d " % i)
            for i in range(4)))
    lg = open(lp).read()
    chk("the log has no arguments or results", "hello" not in lg and "slow" not in lg and "tools/call t" in lg)
    srv.shutdown()
    for c in srv.children.values():
        if c.proc is not None:
            c._stop("selftest ends")
    print("mcp-http-bridge selftest: %d failure(s) (scratch: %s)" % (len(bad), base))
    if not bad:
        import shutil
        shutil.rmtree(base, ignore_errors=True)
    return 1 if bad else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a in ([], ["serve"]):
        serve()
    elif a == ["selftest"]:
        sys.exit(selftest())
    else:
        print(__doc__)
        sys.exit(2)

#!/usr/bin/python3 -I
"""mcp-http-bridge.py - Karl 2026-12-01: Jan's four MCP tool servers (stdio) for Open WebUI, over MCP Streamable HTTP.

Listens on 127.0.0.1:8465 only (owui-mcp-bridge.service). Each tool server runs as a child, started exactly as Jan's
mcp_config.json starts it (same interpreter, same -I, the calculator inside `unshare -rn`). POST
http://127.0.0.1:8465/<name> with one JSON-RPC message; the answer is JSON (application/json). No session id, no
server-to-client stream: GET and DELETE answer 405 (the MCP SDK client accepts both).
  research  tools/research-mcp.py   RESEARCH_MCP_QUICK_WAIT_S=0: research_quick returns its job id at once (Karl: long
                                    tools return a job ID right away); research_start already does
  web       tools/web-mcp.py        web_search (the chat SearXNG 8888 -> Exa -> Tavily, as in Jan), fetch_page
  calc      tools/calc-mcp.py       calculate (no network: unshare -rn)
  code      tools/code-mcp.py       the read-only code tool
How messages go (review 12-01):
- tools/call goes to the child, one call at a time (its stdio is one channel), at most CALL_TIMEOUT_S (90 s, under
  Open WebUI's 300 s read timeout). A call that overruns ends the child and everything it started (its process group).
- Everything else never waits behind a call. Notifications get 202 at once (all four servers ignore them). ping is
  answered here. initialize, tools/list and any other method are asked of the child once (at the bridge's start),
  then answered from that copy (they are static in all four; initialize echoes the client's protocolVersion as the
  servers do).
- A child idle for IDLE_STOP_S (10 min) is stopped like the end of a Jan session: its stdin is closed so its own exit
  code runs (code-mcp removes its clones, its per-process GitHub cap starts again), then its process group is killed
  after 10 s. The next call starts a fresh one. The same happens to all children when the service stops (SIGTERM);
  after that no child is started again (re-review 12-01).
- The copies of initialize / tools/list live as long as the bridge: restart owui-mcp-bridge.service after a tool
  server's tools change.
Guards: requests with an Origin header are refused (a browser page, DNS rebinding); the Host header must name this
port on 127.0.0.1 or localhost; one message per POST (no batches), at most 1 MiB; error answers close the connection.
Log: ~/ai-speed-testing/strata-compare/logs/run/mcp-http-bridge.log - method, server, tool name, status, seconds.
Never arguments or results (they can hold Karl's questions).
  mcp-http-bridge.py [serve]     run it
  mcp-http-bridge.py selftest    offline tests (a stub tool server; nothing of Jan's is started)
"""
import copy
import http.server
import json
import os
import queue
import signal
import subprocess
import sys
import threading
import time

DR = "/home/USER/ai/deep-research"
WS = "/home/USER/ai-speed-testing/strata-compare"
HOST, PORT = "127.0.0.1", 8465
LOG = WS + "/logs/run/mcp-http-bridge.log"
MAX_BODY = 1 << 20
CALL_TIMEOUT_S = 90.0
META_TIMEOUT_S = 30.0            # a first initialize / tools/list from a child
IDLE_STOP_S = 600.0
STOP_GRACE_S = 10.0
DEFAULT_PV = "2025-06-18"        # what the four servers answer when the client names no protocolVersion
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


def rpc_error(mid, text, code=-32603):
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": code, "message": text}}


class Child:
    """One tool server: started on demand, one call at a time, stopped when idle, overrun or dead."""

    def __init__(self, name, spec, log_path=None, idle_stop_s=IDLE_STOP_S):
        self.name, self.spec, self.log_path, self.idle_stop_s = name, spec, log_path, idle_stop_s
        self.lock = threading.Lock()
        self.proc, self.lines = None, None
        self.cache = {}                              # method -> the child's static answer
        self.stopping = False                        # set by shutdown(): never start a child again
        self.last_used = time.monotonic()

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

    def _stop(self, why, graceful=True):
        """Call with self.lock held. Graceful: close stdin and wait (its exit code runs); then kill its process group."""
        p, self.proc = self.proc, None
        if p is None:
            return
        if graceful and p.poll() is None:
            try:
                p.stdin.close()
            except OSError:
                pass
            try:
                p.wait(timeout=STOP_GRACE_S)
            except subprocess.TimeoutExpired:
                pass
        try:
            os.killpg(p.pid, signal.SIGKILL)         # the child (if still there) and anything it started
        except (ProcessLookupError, PermissionError):
            pass
        try:
            p.wait(timeout=10)
        except subprocess.TimeoutExpired:
            pass
        log("%s: stopped (%s)" % (self.name, why), self.log_path)

    def _call(self, msg, timeout):
        """Call with self.lock held: write one request, wait for the line with its id. (reply | None, error | None)"""
        want = msg.get("id")
        if self.proc is None or self.proc.poll() is not None:
            if self.proc is not None:
                self._stop("it had ended (rc %s)" % self.proc.returncode, graceful=False)
            if self.stopping:
                return None, "the tool bridge is stopping"
            self._start()
        try:
            self.proc.stdin.write((json.dumps(msg, ensure_ascii=False) + "\n").encode("utf-8"))
            self.proc.stdin.flush()
        except (BrokenPipeError, OSError):
            self._stop("stdin closed", graceful=False)
            return None, "the %s tool server ended unexpectedly" % self.name
        end = time.monotonic() + timeout
        while True:
            left = end - time.monotonic()
            raw = None
            if left > 0:
                try:
                    raw = self.lines.get(timeout=left)
                except queue.Empty:
                    raw = None
            if raw is None:
                why = "it ended" if self.proc.poll() is not None else "no answer within %d s" % timeout
                self._stop(why, graceful=False)
                return None, "the %s tool server gave no answer (%s)" % (self.name, why)
            try:
                r = json.loads(raw)
            except ValueError:
                continue
            if isinstance(r, dict) and "id" in r and r.get("id") == want and "method" not in r:
                return r, None

    def call(self, msg, timeout=CALL_TIMEOUT_S):
        with self.lock:
            try:
                return self._call(msg, timeout)
            except OSError as e:                     # (review 12-01) a start that fails: an answer, not a dropped line
                self.proc = None
                return None, "the %s tool server could not be started (%s)" % (self.name, e.strerror or e)
            finally:
                self.last_used = time.monotonic()

    def answer(self, msg, timeout=CALL_TIMEOUT_S):
        """The reply to a request (one with an id)."""
        method, mid = msg.get("method"), msg.get("id")
        if method == "ping":
            return {"jsonrpc": "2.0", "id": mid, "result": {}}, None
        if method == "tools/call":
            return self.call(msg, timeout)
        cached = self.cache.get(method)
        if cached is None:
            r, err = self.call(msg, min(timeout, META_TIMEOUT_S))
            if r is None:
                return r, err
            cached = self.cache.setdefault(method, r)
        r = copy.deepcopy(cached)
        r["id"] = mid
        if method == "initialize" and isinstance(r.get("result"), dict):
            r["result"]["protocolVersion"] = (msg.get("params") or {}).get("protocolVersion") or DEFAULT_PV
        return r, None

    def warm(self):
        """Ask the static answers once (at the bridge's start)."""
        for i, (m, p) in enumerate((("initialize", {"protocolVersion": DEFAULT_PV, "capabilities": {},
                                                    "clientInfo": {"name": "mcp-http-bridge", "version": "1"}}),
                                    ("tools/list", {}))):
            r, err = self.answer({"jsonrpc": "2.0", "id": "warm-%d" % i, "method": m, "params": p})
            if err:
                log("%s: %s not cached (%s)" % (self.name, m, err), self.log_path)

    def stop_if_idle(self):
        if self.proc is None or time.monotonic() - self.last_used < self.idle_stop_s:
            return
        if self.lock.acquire(blocking=False):
            try:
                if self.proc is not None and time.monotonic() - self.last_used >= self.idle_stop_s:
                    self._stop("idle %d min" % (self.idle_stop_s // 60))
            finally:
                self.lock.release()

    def shutdown(self, why):
        self.stopping = True
        if self.lock.acquire(timeout=STOP_GRACE_S):
            try:
                self._stop(why)
            finally:
                self.lock.release()
        else:                                        # a call is running: end it the hard way
            p = self.proc
            if p is not None:
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except (ProcessLookupError, PermissionError):
                    pass
            log("%s: killed (%s, a call was running)" % (self.name, why), self.log_path)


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
        if self.close_connection:
            self.send_header("Connection", "close")
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _err(self, status, text, extra=()):
        self.close_connection = True                 # (review 12-01) the body may be unread: never reuse the connection
        self._send(status, json.dumps(rpc_error(None, text, -32600)).encode(), extra=extra)
        return status

    def _guard(self):
        """None if the request may go on, else the status sent."""
        if self.headers.get("Origin") is not None:
            return self._err(403, "requests from a web page are not accepted")
        host = (self.headers.get("Host") or "").strip().lower()
        port = self.server.server_address[1]
        if host not in ("127.0.0.1:%d" % port, "localhost:%d" % port):
            return self._err(403, "wrong Host header")
        return None

    def _no_stream(self):
        st = self._guard() or self._err(405, "POST only (no server stream)", extra=(("Allow", "POST"),))
        log("%s %s -> %s" % (self.command, self.path[:40], st), self.server.log_path)

    do_GET = do_DELETE = _no_stream

    def do_POST(self):
        t0, name, what, st = time.monotonic(), "-", "-", 0
        try:
            st = self._guard()
            if st:
                return
            name = self.path.split("?", 1)[0].strip("/")
            child = self.server.children.get(name)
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
            if "method" not in msg or "id" not in msg:   # a notification or a response: all four ignore them
                self._send(202)
                st = 202
                return
            reply, err = child.answer(msg, timeout=self.server.call_timeout)
            body = reply if reply is not None else rpc_error(msg.get("id"), err)
            self._send(200, json.dumps(body, ensure_ascii=False).encode("utf-8"))
            st = 200
        except (BrokenPipeError, ConnectionError):
            st = st or 499
        finally:
            log("POST /%s %s -> %s %.1fs" % (name[:20], what, st, time.monotonic() - t0), self.server.log_path)


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, addr, servers, log_path=None, call_timeout=CALL_TIMEOUT_S, idle_stop_s=IDLE_STOP_S):
        super().__init__(addr, Handler)
        self.log_path, self.call_timeout = log_path, call_timeout
        self.children = {n: Child(n, s, log_path, idle_stop_s) for n, s in servers.items()}
        self.ending = threading.Event()
        threading.Thread(target=self._idle_loop, daemon=True).start()

    def _idle_loop(self):            # (the interval is worked out each round: a child's limit may change)
        while not self.ending.wait(min(30.0, max(0.5, min(c.idle_stop_s for c in self.children.values()) / 4))):
            for c in self.children.values():
                c.stop_if_idle()

    def stop_children(self, why):
        self.ending.set()
        ts = [threading.Thread(target=c.shutdown, args=(why,)) for c in self.children.values()]
        for t in ts:
            t.start()
        for t in ts:
            t.join()


def serve():
    srv = Server((HOST, PORT), SERVERS)
    signal.signal(signal.SIGTERM, lambda *_: threading.Thread(target=srv.shutdown, daemon=True).start())
    log("listening on %s:%d (%s)" % (HOST, PORT, ", ".join(SERVERS)))
    for c in srv.children.values():
        threading.Thread(target=c.warm, daemon=True).start()
    try:
        srv.serve_forever()
    finally:
        srv.stop_children("the bridge stops")
        log("stopped")


# ---- selftest -------------------------------------------------------------------------------------------------------
STUB = r'''
import atexit, json, os, subprocess, sys, time
atexit.register(lambda: open(os.environ["STUB_DIR"] + "/exit-%d" % os.getpid(), "w").close())
for line in sys.stdin:
    m = json.loads(line)
    if m.get("method") == "tools/call":
        a = m["params"].get("arguments") or {}
        if a.get("die"):
            os._exit(3)
        if a.get("spawn"):
            g = subprocess.Popen(["sleep", "300"])
            open(os.environ["STUB_DIR"] + "/grandchild", "w").write(str(g.pid))
        time.sleep(float(a.get("sleep") or 0))
        if a.get("junk"):
            sys.stdout.write("not json\n" + json.dumps({"jsonrpc": "2.0", "id": "other", "result": {}}) + "\n")
        txt = "%s pid %d env %s proxy %s" % (a.get("echo"), os.getpid(), os.environ.get("STUB_ENV", "-"),
                                             os.environ.get("HTTPS_PROXY", "-"))
        out = {"jsonrpc": "2.0", "id": m["id"], "result": {"content": [{"type": "text", "text": txt}]}}
    elif m.get("method") == "initialize":
        pv = (m.get("params") or {}).get("protocolVersion") or "2025-06-18"
        out = {"jsonrpc": "2.0", "id": m["id"], "result": {"protocolVersion": pv, "n": os.getpid()}}
    elif "id" in m:
        out = {"jsonrpc": "2.0", "id": m["id"], "result": {"tools": [{"name": "t"}], "n": os.getpid()}}
    else:
        open(os.environ["STUB_DIR"] + "/notified", "w").close()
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
    spec = {"cmd": ["/usr/bin/python3", "-I", stub], "env": {"STUB_ENV": "yes", "STUB_DIR": base}}
    srv = Server(("127.0.0.1", 0), {"s": spec}, log_path=lp, call_timeout=3)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    bad = []

    def chk(name, cond):
        print(("PASS " if cond else "FAIL ") + name)
        if not cond:
            bad.append(name)

    def post(path, body, hdrs=None, raw=None, conn=None):
        c = conn or http.client.HTTPConnection("127.0.0.1", port, timeout=20)
        h = {"Content-Type": "application/json", "Host": "127.0.0.1:%d" % port}
        h.update(hdrs or {})
        c.request("POST", path, body=raw if raw is not None else json.dumps(body), headers=h)
        r = c.getresponse()
        b = r.read()
        if conn is None:
            c.close()
        try:
            return r.status, json.loads(b) if b else None
        except ValueError:
            return r.status, b

    def call(i, args):
        return post("/s", {"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {"name": "t", "arguments": args}})

    def alive(pid):                  # (a killed process stays a zombie until it is reaped: give it 2 s)
        for _ in range(20):
            try:
                os.kill(int(pid), 0)
            except (ProcessLookupError, ValueError):
                return False
            time.sleep(0.1)
        return True

    st, b = post("/s", {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26"}})
    chk("initialize -> the child's reply (200, same id, the client's protocolVersion)",
        st == 200 and b["id"] == 1 and b["result"]["protocolVersion"] == "2025-03-26")
    st, b = post("/s", {"jsonrpc": "2.0", "method": "notifications/initialized"})
    chk("a notification -> 202 at once, not passed on", st == 202 and b is None and not os.path.exists(base + "/notified"))
    st, b = post("/s", {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    chk("tools/list -> the child's list", st == 200 and b["result"]["tools"][0]["name"] == "t")
    st, b = call(3, {"echo": "hello"})
    txt = b["result"]["content"][0]["text"]
    chk("tools/call -> the result; the server's env set; no proxy variable inherited",
        st == 200 and txt.startswith("hello pid") and "env yes" in txt and "proxy -" in txt)
    pid1 = txt.split("pid ")[1].split()[0]
    st, b = call(4, {"echo": "x", "junk": 1})
    chk("junk lines and other ids are skipped; the right reply comes back", st == 200 and b["id"] == 4)
    res = {}
    slow = threading.Thread(target=lambda: res.update(slow=call(5, {"echo": "slow", "sleep": 2})))
    slow.start()
    time.sleep(0.3)
    t0 = time.monotonic()
    s1, b1 = post("/s", {"jsonrpc": "2.0", "method": "notifications/initialized"})
    s2, b2 = post("/s", {"jsonrpc": "2.0", "id": 6, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}})
    s3, b3 = post("/s", {"jsonrpc": "2.0", "id": 7, "method": "tools/list"})
    s4, b4 = post("/s", {"jsonrpc": "2.0", "id": 8, "method": "ping"})
    quick = time.monotonic() - t0
    slow.join()
    chk("during a running call: notification, initialize (its own protocolVersion), tools/list, ping answer at once",
        quick < 1.0 and s1 == 202 and b2["id"] == 6 and b2["result"]["protocolVersion"] == "2025-06-18"
        and b3["id"] == 7 and b3["result"]["tools"] and b4 == {"jsonrpc": "2.0", "id": 8, "result": {}}
        and res["slow"][1]["result"]["content"][0]["text"].startswith("slow"))
    st, b = call(9, {"echo": "over", "sleep": 30, "spawn": 1})
    gpid = open(base + "/grandchild").read()
    time.sleep(0.5)
    chk("a call over the timeout -> a JSON-RPC error with its id; the child's own child is ended too",
        st == 200 and b["id"] == 9 and "error" in b and not alive(gpid))
    st, b = call(10, {"echo": "after"})
    t10 = b["result"]["content"][0]["text"]
    pid2 = t10.split("pid ")[1].split()[0]
    chk("after an overrun: a fresh child answers", st == 200 and pid2 != pid1)
    st, b = call(11, {"die": 1})
    chk("a child that dies mid-call -> an error, not a hang", st == 200 and "error" in b)
    st, b = call(12, {"echo": "again"})
    pid3 = b["result"]["content"][0]["text"].split("pid ")[1].split()[0]
    chk("then restarted on the next call", st == 200 and b["result"]["content"][0]["text"].startswith("again"))
    st, b = post("/s", {"jsonrpc": "2.0", "id": 13, "method": "tools/list"}, hdrs={"Origin": "http://evil.example"})
    chk("an Origin header -> 403", st == 403)
    st, b = post("/s", {"jsonrpc": "2.0", "id": 14, "method": "tools/list"}, hdrs={"Host": "evil.example:%d" % port})
    chk("a foreign Host header -> 403", st == 403)
    st, b = post("/nope", {"jsonrpc": "2.0", "id": 15, "method": "tools/list"})
    chk("an unknown server path -> 404", st == 404)
    st, b = post("/s", [{"jsonrpc": "2.0", "id": 16, "method": "tools/list"}])
    chk("a batch -> 400", st == 400)
    st, b = post("/s", None, raw=b"x" * (MAX_BODY + 1))
    chk("a body over 1 MiB -> 413", st == 413)
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    c.request("GET", "/s", headers={"Host": "127.0.0.1:%d" % port})
    r = c.getresponse()
    r.read()
    chk("GET -> 405 (no server stream), connection closed", r.status == 405 and r.getheader("Connection") == "close")
    c.close()
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    s1, _ = post("/nope", {"jsonrpc": "2.0", "id": 17, "method": "tools/list"}, conn=c)
    c.close()
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    s2, b2 = post("/s", {"jsonrpc": "2.0", "id": 18, "method": "tools/list"}, conn=c)
    s3, b3 = post("/s", {"jsonrpc": "2.0", "id": 19, "method": "tools/list"}, conn=c)
    c.close()
    chk("keep-alive: two good requests on one connection both answered", s1 == 404 and b2["id"] == 18 and b3["id"] == 19)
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
    child = srv.children["s"]
    child.idle_stop_s = 1.0
    time.sleep(32.0)                 # the idle loop may be in its 30 s wait (worked out before the limit changed)
    chk("idle: the child is stopped gracefully (its exit code ran), the next call starts a fresh one",
        child.proc is None and os.path.exists(base + "/exit-%s" % pid3)
        and call(20, {"echo": "fresh"})[1]["result"]["content"][0]["text"].startswith("fresh"))
    child.idle_stop_s = 3600.0
    st, b = call(21, {"echo": "last", "spawn": 1})
    pid4, gpid = b["result"]["content"][0]["text"].split("pid ")[1].split()[0], open(base + "/grandchild").read()
    srv.shutdown()
    srv.stop_children("selftest ends")
    chk("stopping the bridge stops each child gracefully and its process group",
        os.path.exists(base + "/exit-%s" % pid4) and not alive(gpid))
    r, err = srv.children["s"].call({"jsonrpc": "2.0", "id": 22, "method": "tools/call", "params": {"name": "t"}})
    chk("after the stop no child is started again", r is None and "stopping" in err and srv.children["s"].proc is None)
    lg = open(lp).read()
    chk("the log has no arguments or results", "hello" not in lg and "slow" not in lg and "tools/call t" in lg)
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

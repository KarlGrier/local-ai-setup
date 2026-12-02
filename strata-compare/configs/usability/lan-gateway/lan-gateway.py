#!/usr/bin/python3 -I
"""lan-gateway.py - Karl 2026-11-14: the second PC (Windows, home network) runs DS Harness on the local model.

Strata itself stays on 127.0.0.1:8080. This gateway listens on this PC's LAN address, port 8460, and forwards the
OpenAI and Anthropic API paths to 127.0.0.1:8080; responses (SSE streams too) pass through byte for byte.

Access: only the second PC's address (checked here; the nft rule lan8081.nft, installed by Karl with sudo, drops
everyone else at the kernel) and only with the API key (~/.config/strata-lan/lan-gateway.key, mode 600; sent as
"Authorization: Bearer" or "x-api-key"). The key is read inside this process only; it is never printed or logged.
Paths: POST /v1/chat/completions, /v1/messages, /v1/messages/count_tokens, /v1/responses (and the /v1/v1/... forms
Strata maps), GET /v1/models and /health. Everything else (the web page, /metrics, /settings, /v1/load ...) is 404.
Port (Karl 11-16): 8460, moved off 8081 - the measurement gaps run their test servers on 127.0.0.1:8081 and the r24
pre-check refuses any 8081 listener, so the gateway now keeps running during gaps and answers that a test is running.
The firewall rule's file, unit and table keep their 11-14 names (lan8081.nft, lan8081-firewall.service, strata_lan8081).

Like the other launchers: an inference request while the daily is idle-stopped starts it through strata-ensure.sh
("LAN gateway"; one start at a time). While it can't be used - Steam running, a gap or another measurement holding
the GPUs, a DeepSeek session or a switch, Stop model, the test queue, a research-queue hold - the request gets a clear
error at once: HTTP 400, code model_unavailable, the reason in the message (clients don't retry a 400). Forwarded
requests reach 8080, so the idle stop sees them; tmp/lan-gateway.state lets chat-busy.py count the second PC's whole
session as "using the model" until it has been quiet for session_s (900 s): no gap (port_gap4.sh) opens mid-session.
Karl's own switches at the main PC (Stop model, Switch to DeepSeek) wait only for a request actually running.

Commands:
  serve [--port P --allow IP --listen IP]   run it (lan-gateway.service; the three options are for tests only)
  serve-local                               (Karl 12-01) the loopback-only instance for Open WebUI (owui-gateway.service):
                                            127.0.0.1:8461, only 127.0.0.1, its own key / state / log (LOCAL_PATHS)
  make-key [--local]                        create the key file if it is missing (never printed); --local: Open WebUI's
                                            instance's key (~/.config/open-webui/gateway.key)
  set-peer IP                               the second PC's IPv4: writes ~/.config/strata-lan/lan-gateway.json, the
                                            nft rule file and the Windows DS Harness profile, restarts the service
  status                                    the service, the address, the peer, the last use
  selftest                                  offline tests (a fake upstream on 127.0.0.1, a stub strata-ensure)
Files: ~/.config/strata-lan/ (mode 700, never exported by the weekly backup): lan-gateway.key, lan-gateway.json,
lan8081.nft, windows/cordis.patch.yml. Log: logs/run/lan-gateway.log (method, path, status, sizes; never content).
"""
import asyncio
import hmac
import ipaddress
import json
import os
import pwd
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time

HOME = pwd.getpwuid(os.getuid()).pw_dir
WS = "/home/USER/ai-speed-testing/strata-compare"
CDIR = os.path.join(HOME, ".config", "strata-lan")
UNIT = "lan-gateway.service"
PATHS = {
    "key": os.path.join(CDIR, "lan-gateway.key"),
    "conf": os.path.join(CDIR, "lan-gateway.json"),
    "state": WS + "/tmp/lan-gateway.state",
    "log": WS + "/logs/run/lan-gateway.log",
    "ensure": WS + "/configs/usability/bin/strata-ensure.sh",
    "ensure_err": WS + "/tmp/lan-gateway-ensure.err",
    "steam_guard": WS + "/bringup/lib/steam-guard.sh",
    "testlock": WS + "/tmp/gpu-test.lock",
    "heavylock": WS + "/tmp/suite/heavy.lock",
    "ds_session": WS + "/tmp/ds-session",
    "hold": "/home/USER/ai/deep-research/tmp/bench2.hold",
    "run_strata": WS + "/run-strata.sh",
    "dsh_template": WS + "/configs/usability/dsh/web.deepseek.patch.yml",
}
PORT = 8460                              # (Karl 11-16) off 8081: the gaps' test servers use 127.0.0.1:8081
# Karl 12-01: Open WebUI on this PC (the backend of the iPhone app Conduit) reaches the daily through a second,
# loopback-only instance (serve-local): the same on-demand start and refusals, with its own key, port, state and log.
# Its requests reach 8080, so chat-busy.py counts them as it counts any local client (its /metrics check). Its state
# file is NOT read by chat-busy.py: no 900 s session for the phone, it counts the same as local use (Karl's item 6).
LOCAL_PORT = 8461
LOCAL_CDIR = os.path.join(HOME, ".config", "open-webui")
LOCAL_PATHS = {"key": os.path.join(LOCAL_CDIR, "gateway.key"), "state": WS + "/tmp/owui-gateway.state",
               "log": WS + "/logs/run/owui-gateway.log", "ensure_err": WS + "/tmp/owui-gateway-ensure.err",
               "who": "Open WebUI", "what": "Open WebUI on this PC (the phone; Karl 12-01)"}
LEGACY_8081 = False                      # (Karl 11-16) True only during the move: the old 8081 gateway beside 8460;
                                         # 8081 retired 11-17 after Karl confirmed 8460 from Windows (the LAN never
                                         # reaches 8081)
UPSTREAM = ("127.0.0.1", 8080)
SESSION_S = 900
MAX_HEAD = 64 * 1024
MAX_BODY = 64 * 1024 * 1024
HEAD_TIMEOUT_S = 30
BODY_IDLE_S = 60
START_TIMEOUT_S = 330                    # how long one request waits for a start (the start itself goes on)
ENSURE_CAP_S = 900                       # strata-ensure.sh's own waits end well before this
POST_PATHS = {"/v1/chat/completions", "/v1/messages", "/v1/messages/count_tokens", "/v1/responses",
              "/v1/v1/messages", "/v1/v1/messages/count_tokens"}
GET_PATHS = {"/v1/models", "/health"}
DROP_REQ = {"host", "connection", "keep-alive", "proxy-connection", "proxy-authorization", "te", "trailer", "upgrade",
            "expect", "authorization", "x-api-key", "api-key", "origin", "referer", "cookie", "content-length",
            "transfer-encoding", "forwarded", "x-forwarded-for", "x-forwarded-host", "x-forwarded-proto", "x-real-ip"}
REASONS = {200: "OK", 400: "Bad Request", 401: "Unauthorized", 403: "Forbidden", 404: "Not Found",
           405: "Method Not Allowed", 408: "Request Timeout", 413: "Payload Too Large",
           431: "Request Header Fields Too Large", 502: "Bad Gateway", 503: "Service Unavailable"}
TOKEN = re.compile(rb"[!#$%&'*+.^_`|~0-9A-Za-z-]+")          # (fullmatch: a name ending in a newline is refused)
CTL = re.compile(rb"[\x00-\x08\x0a-\x1f\x7f]")                 # control characters (tab allowed) in a header value
SERVER_SIDE = ("strata_web", "strata_mcp")                     # the main PC's web search / MCP tools stay local


class HttpError(Exception):
    def __init__(self, status, etype, msg, code=None):
        super().__init__(msg)
        self.status, self.etype, self.msg, self.code = status, etype, msg, code


def boot_id():
    try:
        with open("/proc/sys/kernel/random/boot_id", encoding="ascii") as f:
            return f.read().strip()
    except OSError:
        return ""


def first_line(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.readline().strip()
    except OSError:
        return ""


def flock_held(path, kinds):
    """Passive: is there a flock() of one of these kinds (READ / WRITE) on path? Read from /proc/locks, so this never
    takes the lock itself (a probe that takes it could make another process's non-blocking take fail)."""
    try:
        s = os.stat(path)
        with open("/proc/locks", encoding="ascii", errors="replace") as f:
            lines = f.read().splitlines()
    except OSError:
        return False
    dev = "%02x:%02x:%d" % (os.major(s.st_dev), os.minor(s.st_dev), s.st_ino)
    for ln in lines:
        f = ln.split()          # "7: FLOCK  ADVISORY  WRITE 1234 103:02:5678 0 EOF"; waiters have "->" in field 1
        if len(f) >= 6 and f[1] == "FLOCK" and f[3] in kinds and f[5] == dev:
            return True
    return False


def ds_session(path, boot):
    """The DeepSeek / Stop model launcher's marker of this boot: (state, stopped_since) or None."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            kv = dict((ln.split(" ", 1) + [""])[:2] for ln in f.read().splitlines() if ln.strip())
    except OSError:
        return None
    if not boot or kv.get("boot", "").strip() != boot:
        return None
    return kv.get("state", "").strip() or "session", kv.get("stopped_since", "").strip(), kv.get("pid", "").strip()


def err_body(path, e):
    if "/messages" in path:
        return {"type": "error", "error": {"type": e.etype, "message": e.msg}}
    d = {"message": e.msg, "type": e.etype}
    if e.code:
        d["code"] = e.code
    return {"error": d}


def json_response(status, obj, extra=()):
    b = json.dumps(obj).encode()
    h = ["HTTP/1.1 %d %s" % (status, REASONS.get(status, "Error")), "Content-Type: application/json",
         "Content-Length: %d" % len(b), "Cache-Control: no-store", "Connection: close"] + list(extra)
    return ("\r\n".join(h) + "\r\n\r\n").encode("latin-1") + b


def parse_head(raw):
    """(method, target, [(name, value)]) of a request head ending in CRLF CRLF; HttpError 400 if malformed."""
    lines = raw[:-4].split(b"\r\n")
    m = re.fullmatch(rb"([A-Z]{1,16}) (/[!-~]*) HTTP/1\.[01]", lines[0])
    if not m:
        raise HttpError(400, "invalid_request_error", "malformed request line")
    hdrs = []
    for ln in lines[1:]:
        if not ln or ln[:1] in b" \t":
            raise HttpError(400, "invalid_request_error", "malformed header line")
        name, sep, val = ln.partition(b":")
        if not sep or not TOKEN.fullmatch(name) or CTL.search(val):   # (review 11-14: no bare CR / LF / NUL)
            raise HttpError(400, "invalid_request_error", "malformed header line")
        hdrs.append((name.decode("ascii"), val.strip(b" \t").decode("latin-1")))
    return m.group(1).decode(), m.group(2).decode("ascii"), hdrs


def values(hdrs, name):
    return [v for k, v in hdrs if k.lower() == name]


def key_ok(hdrs, secret):
    good = False
    for k, v in hdrs:
        lk = k.lower()
        cand = None
        if lk == "authorization":
            m = re.match(r"(?i)^bearer\s+(\S+)\s*$", v)
            cand = m.group(1) if m else None
        elif lk in ("x-api-key", "api-key"):
            cand = v.strip()
        if cand is not None and hmac.compare_digest(cand.encode("latin-1"), secret):
            good = True
    return good


def upstream_head(method, target, hdrs, body_len, up):
    conn = {t.strip().lower() for v in values(hdrs, "connection") for t in v.split(",")}
    out = ["%s %s HTTP/1.1" % (method, target), "Host: %s:%d" % up]
    out += ["%s: %s" % (k, v) for k, v in hdrs if k.lower() not in DROP_REQ and k.lower() not in conn]
    if method == "POST" or body_len:
        out.append("Content-Length: %d" % body_len)
    out.append("Connection: close")
    return ("\r\n".join(out) + "\r\n\r\n").encode("latin-1")


def response_head(raw):
    """(status, head) of the upstream's response head, with Connection: close (the gateway closes after it)."""
    lines = raw[:-4].split(b"\r\n")
    m = re.match(rb"^HTTP/1\.[01] (\d{3})( |$)", lines[0])
    if not m:
        raise ValueError("malformed status line from 8080")
    conn = set()
    for ln in lines[1:]:
        n, _, v = ln.partition(b":")
        if n.strip().lower() == b"connection":
            conn |= {t.strip().lower() for t in v.split(b",")}
    keep = [lines[0]] + [ln for ln in lines[1:] if ln.partition(b":")[0].strip().lower()
                         not in ({b"connection", b"keep-alive"} | conn)]
    return int(m.group(1)), b"\r\n".join(keep + [b"Connection: close"]) + b"\r\n\r\n"


async def read_exact(reader, n):
    parts, left = [], n
    while left:
        b = await asyncio.wait_for(reader.read(min(left, 1 << 16)), BODY_IDLE_S)
        if not b:
            raise HttpError(400, "invalid_request_error", "the request body ended early")
        parts.append(b)
        left -= len(b)
    return b"".join(parts)


async def read_chunked(reader):
    parts, total = [], 0
    while True:
        line = await asyncio.wait_for(reader.readuntil(b"\r\n"), BODY_IDLE_S)
        size_s = line[:-2].split(b";", 1)[0].strip()
        if not re.fullmatch(rb"[0-9A-Fa-f]{1,8}", size_s):
            raise HttpError(400, "invalid_request_error", "malformed chunked body")
        size = int(size_s, 16)
        if size == 0:
            while (await asyncio.wait_for(reader.readuntil(b"\r\n"), BODY_IDLE_S)) != b"\r\n":
                pass                                        # trailers: dropped
            return b"".join(parts)
        total += size
        if total > MAX_BODY:
            raise HttpError(413, "invalid_request_error", "the request body is larger than %d MB" % (MAX_BODY >> 20))
        parts.append(await read_exact(reader, size))
        if await asyncio.wait_for(reader.readexactly(2), BODY_IDLE_S) != b"\r\n":
            raise HttpError(400, "invalid_request_error", "malformed chunked body")


async def read_body(reader, writer, hdrs):
    cl, te = values(hdrs, "content-length"), values(hdrs, "transfer-encoding")
    if cl and te:
        raise HttpError(400, "invalid_request_error", "both Content-Length and Transfer-Encoding")
    if cl and (len({v.strip() for v in cl}) != 1 or not re.fullmatch(r"\d{1,12}", cl[0].strip())):
        raise HttpError(400, "invalid_request_error", "malformed Content-Length")
    if cl and int(cl[0]) > MAX_BODY:
        raise HttpError(413, "invalid_request_error", "the request body is larger than %d MB" % (MAX_BODY >> 20))
    if te and [c.strip().lower() for c in ",".join(te).split(",") if c.strip()] != ["chunked"]:
        raise HttpError(400, "invalid_request_error", "unsupported Transfer-Encoding")
    if any(v.strip().lower() == "100-continue" for v in values(hdrs, "expect")) and (te or int(cl[0] if cl else 0)):
        writer.write(b"HTTP/1.1 100 Continue\r\n\r\n")
        await writer.drain()
    try:
        if te:
            return await read_chunked(reader)
        return await read_exact(reader, int(cl[0])) if cl else b""
    except asyncio.TimeoutError:
        raise HttpError(408, "invalid_request_error", "the request body stalled") from None
    except (asyncio.IncompleteReadError, asyncio.LimitOverrunError, ConnectionError):
        raise HttpError(400, "invalid_request_error", "the request body ended early") from None


async def drain_quietly(reader, seconds=3.0):
    """After an early error: read what the client still sends (bounded), so closing does not reset the answer."""
    end, got = time.monotonic() + seconds, 0
    try:
        while got < MAX_BODY and time.monotonic() < end:
            b = await asyncio.wait_for(reader.read(1 << 16), max(0.05, end - time.monotonic()))
            if not b:
                return
            got += len(b)
    except (asyncio.TimeoutError, ConnectionError, OSError):
        return


async def client_gone(reader):    # (a client that half-closes after sending counts as gone: Node and curl do not)
    while await reader.read(1 << 16):
        pass


async def read_head(ur):
    """(status, head) of 8080's final response head (1xx interim answers are dropped)."""
    while True:
        status, head = response_head(await ur.readuntil(b"\r\n\r\n"))
        if not 100 <= status < 200:
            return status, head


def reap(*tasks):
    for t in tasks:
        if t is None:
            continue
        if not t.done():
            t.cancel()
        elif not t.cancelled():
            t.exception()                                   # (retrieved: no "never retrieved" warning)


async def pump(ur, writer):
    n = 0
    while True:
        b = await ur.read(1 << 16)
        if not b:
            return n
        writer.write(b)
        await writer.drain()
        n += len(b)


async def http_get(host, port, path, timeout=5.0):
    """(status, body) of a small GET on 127.0.0.1, or None (nothing answers / no answer in time)."""
    try:
        r, w = await asyncio.wait_for(asyncio.open_connection(host, port), timeout)
    except (OSError, asyncio.TimeoutError):
        return None
    try:
        w.write(("GET %s HTTP/1.1\r\nHost: %s:%d\r\nConnection: close\r\n\r\n" % (path, host, port)).encode())
        data, end = b"", time.monotonic() + timeout
        while len(data) < (1 << 20):
            b = await asyncio.wait_for(r.read(1 << 16), max(0.05, end - time.monotonic()))
            if not b:
                break
            data += b
        head, _, body = data.partition(b"\r\n\r\n")
        m = re.match(rb"^HTTP/1\.[01] (\d{3})", head)
        return (int(m.group(1)), body) if m else None
    except (OSError, asyncio.TimeoutError, asyncio.IncompleteReadError):
        return None
    finally:
        w.close()


class Gateway:
    def __init__(self, paths, allow, upstream=UPSTREAM, session_s=SESSION_S, start_timeout=START_TIMEOUT_S):
        self.p, self.allow, self.up = paths, set(allow), upstream
        self.session_s, self.start_timeout = session_s, start_timeout
        self.inflight, self.last, self.boot = 0, 0.0, boot_id()
        self.starting = None

    # ---- bookkeeping --------------------------------------------------------------------------------------------
    def log(self, msg):
        try:
            os.makedirs(os.path.dirname(self.p["log"]), exist_ok=True)
            with open(self.p["log"], "a", encoding="utf-8") as f:
                f.write("%s %s\n" % (time.strftime("%Y-%m-%dT%H:%M:%S"), msg))
        except OSError:
            pass

    def write_state(self):
        d = {"boot": self.boot, "pid": os.getpid(), "inflight": self.inflight, "last": self.last,
             "session_s": self.session_s, "what": self.p.get("what", "the second PC (LAN gateway, Karl 11-14)")}
        try:
            fd, tmp = tempfile.mkstemp(dir=os.path.dirname(self.p["state"]), prefix=".lan-gateway.state.")
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(d, f)
            os.replace(tmp, self.p["state"])
        except OSError as e:
            self.log("could not write %s: %s" % (self.p["state"], e))

    def begin(self):
        self.inflight += 1
        self.last = time.time()
        self.write_state()

    def end(self):
        self.inflight = max(0, self.inflight - 1)
        self.last = time.time()
        self.write_state()

    def secret(self):
        try:
            with open(self.p["key"], "rb") as f:
                v = f.read().strip()
        except OSError:
            return None
        return v if len(v) >= 32 else None

    def daily_model(self):
        """The served model id: run-strata.sh's default config (CFG=${STRATA_CONFIG:-$WS/configs/...}) model_name."""
        rs = self.p["run_strata"]
        try:
            with open(rs, encoding="utf-8") as f:
                m = re.search(r"^CFG=\$\{STRATA_CONFIG:-\$WS/([^}]+)\}", f.read(), re.M)
            cfg = os.path.join(os.path.dirname(rs), m.group(1) if m else "configs/P028x.json")
            with open(cfg, encoding="utf-8") as f:
                return json.load(f).get("model_name")
        except (OSError, ValueError, AttributeError):
            return None

    # ---- may the model be used now? -----------------------------------------------------------------------------
    async def health(self):
        r = await http_get(self.up[0], self.up[1], "/health", 5.0)
        if r is None:
            return "down", None
        try:
            j = json.loads(r[1])
        except ValueError:
            return "loading", None
        if r[0] == 200 and isinstance(j, dict) and j.get("loaded") is True:
            want = self.daily_model()
            if want is None:                                # (review 11-14: never guess which model is the daily)
                return "unknown", j.get("model")
            return ("daily" if j.get("model") == want else "other"), j.get("model")
        return "loading", None

    async def steam(self):
        g = self.p["steam_guard"]
        if not os.path.exists(g):
            return ""
        try:
            pr = await asyncio.create_subprocess_exec(
                "/bin/bash", "-c", '. "$1" && steam_running', "_", g,
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        except OSError:
            return ""
        try:
            out, _ = await asyncio.wait_for(pr.communicate(), 10)
        except asyncio.TimeoutError:
            pr.kill()
            return ""
        return out.decode(errors="replace").strip() if pr.returncode == 0 else ""

    async def held(self, path, kinds):
        """Held at two looks 0.3 s apart (review 11-14: other launchers' momentary probes are not a holder)."""
        if not flock_held(path, kinds):
            return False
        await asyncio.sleep(0.3)
        return flock_held(path, kinds)

    async def blocker(self, st, model):
        """Why the model can't be used now (one sentence), or None."""
        ds = ds_session(self.p["ds_session"], self.boot)
        if ds and ds[0] in ("holding", "waiting", "stop-waiting", "back") and \
                not (ds[2].isdigit() and os.path.exists("/proc/" + ds[2])):
            ds = None                    # (review 11-14) a waiter killed hard left its marker: as strata-ensure's gate, go on
        if ds:
            state, since, _ = ds
            if state == "stopped":
                try:
                    at = " since " + time.strftime("%a %H:%M", time.localtime(int(since)))
                except ValueError:
                    at = ""
                return ("the model was stopped on the main PC (Stop model%s). Click Back to Qwen there (or open Jan "
                        "or DS Harness there) to bring it back." % at)
            if state in ("stop-waiting", "stopping"):
                return "the main PC is stopping the model right now (Stop model)."
            if state in ("holding", "waiting"):
                return "the main PC is switching to DeepSeek right now."
            if state == "back":
                return "the main PC is switching back to Qwen right now. Try again in a minute or two."
            if state == "up":
                return "a DeepSeek session is running on the main PC. Back to Qwen there brings Qwen back."
            return "a model switch is in progress on the main PC (%s)." % state[:40]
        hold = first_line(self.p["hold"])
        gap = hold[len("phase 4 gap: "):][:160] if hold.startswith("phase 4 gap: ") else ""
        if await self.held(self.p["testlock"], ("READ", "WRITE")):
            if gap:
                return ("a test is running on the main PC (%s). Try again later: the model is back when it ends." % gap)
            return "a test is running on the main PC (it holds the GPUs). Try again later: the model is back when it ends."
        if st == "daily":
            return None
        if st == "other":
            return "the main PC serves another model right now (%s)." % str(model)[:80]
        if st == "unknown":
            return ("the gateway can't tell which model is the daily (run-strata.sh's default config could not be "
                    "read on the main PC).")
        names = await self.steam()
        if names:
            return ("Steam is running on the main PC: quit Steam there (Steam > Exit; closing its window only hides "
                    "it), then try again. No model is started while Steam runs.")
        if await self.held(self.p["heavylock"], ("WRITE",)):
            return "the test queue on the main PC is using the GPUs. Try again when it ends."
        if gap:
            return ("a test is about to start on the main PC (%s), so the model is not started now. Try again later."
                    % gap)
        if hold:
            return "the research queue on the main PC is held (%s), so nothing starts the model now." % hold[:160]
        return None

    async def run_ensure(self):
        """strata-ensure.sh "LAN gateway" (serve-local: "Open WebUI"): (exit code, its last stderr line)."""
        err = self.p["ensure_err"]
        self.log("starting the daily through strata-ensure.sh")
        try:
            with open(err, "wb") as ef:
                pr = await asyncio.create_subprocess_exec(
                    self.p["ensure"], self.p.get("who", "LAN gateway"), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=ef)
            try:            # (review 11-14) it is not abandoned at the request's wait: later requests join it
                rc = await asyncio.wait_for(pr.wait(), ENSURE_CAP_S)
            except asyncio.TimeoutError:
                pr.kill()
                await pr.wait()
                self.log("strata-ensure.sh still running after %d s: stopped" % ENSURE_CAP_S)
                return 124, "the model did not come up within %d minutes." % (ENSURE_CAP_S // 60)
        except OSError as e:
            return 126, "the gateway could not run strata-ensure.sh (%s)." % e.strerror
        last = ""
        try:
            with open(err, encoding="utf-8", errors="replace") as f:
                lines = [ln.strip() for ln in f.read().splitlines() if ln.strip()]
            last = lines[-1] if lines else ""
        except OSError:
            pass
        last = re.sub(r"^strata:\s*", "", last)[:300]
        self.log("strata-ensure.sh exit %d%s" % (rc, (": " + last) if rc else ""))
        return rc, last

    async def ensure(self):
        """(True, None) when the daily serves 8080 and may be used; else (False, why)."""
        if await self.held(self.p["testlock"], ("READ", "WRITE")):
            # (review 11-16) a test holds the GPUs: refuse before any probe of 8080, so no /health request from the
            # LAN reaches a server under measurement (the gateway now stays up during gaps)
            why = await self.blocker("unknown", None)
            if why:
                return False, why
        st, model = await self.health()
        why = await self.blocker(st, model)
        if why:
            return False, why
        if st == "daily":
            return True, None
        if self.starting is None or self.starting.done():
            self.starting = asyncio.ensure_future(self.run_ensure())
        self.begin()                          # (review 11-14) a start for the second PC counts as use (chat-busy.py)
        try:
            rc, last = await asyncio.wait_for(asyncio.shield(self.starting), self.start_timeout)
        except asyncio.TimeoutError:
            return False, ("the model is still starting on the main PC (over %d s so far). Try again in a minute."
                           % self.start_timeout)
        finally:
            self.end()
        st, model = await self.health()
        if st == "daily":
            why = await self.blocker(st, model)
            return (False, why) if why else (True, None)
        why = await self.blocker(st, model)
        if why:
            return False, why
        return False, ("the model did not start: %s" % last if last else
                       "the model did not start (strata-ensure.sh exit %d; logs/run/strata-ensure.log on the main PC)." % rc)

    # ---- one connection = one request -----------------------------------------------------------------------------
    async def handle(self, reader, writer):
        peer = (writer.get_extra_info("peername") or ("?",))[0]
        t0, method, path, status, note, nbytes = time.monotonic(), "-", "-", 0, "", 0
        pending = False                          # a request body the client may still be sending
        sock = writer.get_extra_info("socket")
        if sock is not None:                     # (review 11-14) a second PC that sleeps mid-request is noticed in ~2 min
            try:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPIDLE, 60)
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPINTVL, 15)
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPCNT, 4)
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_USER_TIMEOUT, 120000)
            except OSError:
                pass
        try:
            try:
                raw = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), HEAD_TIMEOUT_S)
            except asyncio.LimitOverrunError:
                raise HttpError(431, "invalid_request_error", "the request head is too large") from None
            except (asyncio.TimeoutError, asyncio.IncompleteReadError, ConnectionError):
                note = "no request"
                return
            pending = True
            try:
                method, target, hdrs = parse_head(raw)
                path = target.split("?", 1)[0]
            except HttpError:
                if peer not in self.allow:
                    raise HttpError(403, "permission_error", "this address may not use the LAN gateway") from None
                raise
            if peer not in self.allow:
                note = "source not allowed"
                raise HttpError(403, "permission_error", "this address may not use the LAN gateway")
            secret = self.secret()
            if secret is None:
                raise HttpError(503, "api_error", "the LAN gateway on the main PC has no key file yet")
            if not key_ok(hdrs, secret):
                note = "wrong or missing key"
                raise HttpError(401, "authentication_error", "wrong or missing API key for the LAN gateway")
            if path not in POST_PATHS | GET_PATHS:
                raise HttpError(404, "not_found_error", "%s is not available through the LAN gateway" % path[:80])
            if (method == "POST") != (path in POST_PATHS) or method not in ("GET", "POST"):
                raise HttpError(405, "invalid_request_error", "%s %s is not available here" % (method, path[:80]))
            body = await read_body(reader, writer, hdrs)
            pending = False
            if method == "GET":
                # (re-review 11-16) under the test lock no probe reaches 8080 (a server under measurement)
                locked = await self.held(self.p["testlock"], ("READ", "WRITE"))
                st, _ = ("unknown", None) if locked else await self.health()
                if st == "daily" and not await self.blocker(st, None):
                    status, note, nbytes = await self.forward(reader, writer, method, target, hdrs, body, count=False)
                    return
                if path == "/v1/models":                # the list without loading the model
                    m = self.daily_model() or "strata"
                    writer.write(json_response(200, {"object": "list", "data": [{"id": m, "object": "model"}]}))
                    status, note = 200, "list (model not loaded)"
                else:
                    why = await self.blocker(st, None)
                    writer.write(json_response(200, {"status": "not loaded", "loaded": False,
                                                     "why": why or "idle; the next request starts it",
                                                     "service": "strata-lan-gateway"}))
                    status, note = 200, "health (model not loaded)"
                await writer.drain()
                return
            try:
                j = json.loads(body)
            except (ValueError, UnicodeDecodeError, RecursionError):   # (re-review 11-14: deep nesting)
                j = None
            side = [k for k in SERVER_SIDE if isinstance(j, dict) and k in j]
            if side:                          # (review 11-14) no web search / MCP on the main PC for the LAN
                raise HttpError(400, "invalid_request_error", "%s is not available through the LAN gateway (the main "
                                "PC's web search and MCP tools stay local)" % ", ".join(side))
            ok, why = await self.ensure()
            if not ok:
                note = "refused: " + why[:120]
                raise HttpError(400, "invalid_request_error", "The local model can't be used right now: " + why,
                                code="model_unavailable")
            status, note, nbytes = await self.forward(reader, writer, method, target, hdrs, body, count=True)
        except HttpError as e:
            status = e.status
            extra = ['WWW-Authenticate: Bearer realm="strata-lan"'] if e.status == 401 else []
            try:
                writer.write(json_response(e.status, err_body(path, e), extra))
                await writer.drain()
                if pending:                          # half-close first: the client sees the end of the answer at once
                    if writer.can_write_eof():
                        writer.write_eof()
                    await drain_quietly(reader)
            except (ConnectionError, OSError):
                pass
            note = note or e.msg[:120]
        except (ConnectionError, OSError) as e:
            note = note or "connection error: %s" % type(e).__name__
        finally:
            try:
                writer.close()
            except (ConnectionError, OSError, RuntimeError):
                pass
            if note != "no request" or status:
                self.log("%s %s %s -> %s %.1fs %dB %s" % (peer, method, path[:80], status or "-",
                                                         time.monotonic() - t0, nbytes, note))

    async def forward(self, reader, writer, method, target, hdrs, body, count):
        try:
            ur, uw = await asyncio.wait_for(asyncio.open_connection(self.up[0], self.up[1], limit=MAX_HEAD), 10)
        except (OSError, asyncio.TimeoutError):
            raise HttpError(502, "api_error", "the model on the main PC is not answering (it may have just "
                                              "stopped). Try again in a minute.") from None
        if count:
            self.begin()
        sent, status, n, note = False, 0, 0, "ok"
        gt = ht = pt = None
        try:
            uw.write(upstream_head(method, target, hdrs, len(body), self.up) + body)
            await uw.drain()
            # the client leaving at any point (also while 8080 is still reading a long prompt and has sent nothing)
            # closes 8080's connection, so Strata stops working on it. No timeout on 8080: a long prompt read sends
            # nothing for minutes.
            gt = asyncio.ensure_future(client_gone(reader))
            ht = asyncio.ensure_future(read_head(ur))
            await asyncio.wait({ht, gt}, return_when=asyncio.FIRST_COMPLETED)
            if not ht.done():
                return 0, "the client went away before the answer", 0
            status, head = ht.result()
            writer.write(head)
            await writer.drain()
            sent = True
            pt = asyncio.ensure_future(pump(ur, writer))
            await asyncio.wait({pt, gt}, return_when=asyncio.FIRST_COMPLETED)
            if pt.done():
                try:
                    n = pt.result()
                except (ConnectionError, OSError):
                    note = "the client went away"
            else:
                note = "the client went away"
            return status, note, n
        except (asyncio.IncompleteReadError, asyncio.LimitOverrunError, ValueError, ConnectionError, OSError):
            if not sent:
                raise HttpError(502, "api_error", "the model on the main PC closed the connection without an "
                                                  "answer (it may have just stopped). Try again in a minute.") from None
            return status, "8080 ended early", n
        finally:
            reap(gt, ht, pt)
            uw.close()
            if count:
                self.end()


# ---- the service -----------------------------------------------------------------------------------------------------
def load_conf(path):
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def ip_json(*args):
    try:
        return json.loads(subprocess.run(["ip", "-4", "-j"] + list(args), capture_output=True, text=True,
                                         timeout=10).stdout or "[]")
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return []


def iface_addrs():
    """[(ifname, address, prefixlen)] of this PC's IPv4 addresses (not loopback, not docker)."""
    out = []
    for i in ip_json("addr", "show"):
        n = i.get("ifname", "")
        if n == "lo" or n.startswith(("docker", "br-", "veth")):
            continue
        for a in i.get("addr_info") or []:
            if a.get("family") == "inet" and a.get("local"):
                out.append((n, a["local"], int(a.get("prefixlen") or 32)))
    return out


def fixed_first_ip(dev):
    """The interface's IPv4 address for set-peer to pin: a fixed (not DHCP "dynamic") one first."""
    for want_fixed in (True, False):
        for i in ip_json("addr", "show", "dev", dev):
            for a in i.get("addr_info") or []:
                if a.get("family") == "inet" and a.get("local") and (not a.get("dynamic")) == want_fixed:
                    return a["local"]
    return None


def default_iface():
    r = sorted(ip_json("route", "show", "default"), key=lambda x: int(x.get("metric") or 0))
    return r[0].get("dev") if r else None


def pick_iface(peer):
    """The interface whose subnet holds the peer; else the default route's."""
    if peer:
        p = ipaddress.ip_address(peer)
        for n, a, pl in iface_addrs():
            if p in ipaddress.ip_network("%s/%d" % (a, pl), strict=False):
                return n
    return default_iface()


def iface_ip(name, pin=None):
    """The interface's IPv4 address; with pin (Karl 11-14: the fixed listen_ip), that address only while it is there."""
    addrs = [a for n, a, _ in iface_addrs() if n == name]
    if pin:
        return pin if pin in addrs else None
    return addrs[0] if addrs else None


async def serve_main(opts, local=False):
    conf = load_conf(PATHS["conf"])
    paths = dict(PATHS)
    if local:                                 # (Karl 12-01) Open WebUI's instance: loopback only, its own files
        allow, port, listen, session_s = ["127.0.0.1"], LOCAL_PORT, "127.0.0.1", SESSION_S
        paths.update(LOCAL_PATHS)
    else:
        allow = [opts["allow"]] if opts.get("allow") else ([conf["peer"]] if conf.get("peer") else [])
        port = int(opts.get("port") or PORT)   # (11-16) the code's port: a stale "port" in the config (8081) is ignored
        listen = opts.get("listen")
        if opts:                              # a test run (--port / --allow / --listen): its own state file and log
            t = os.path.join(WS, "work", "lan-gateway-test", "serve-test")
            os.makedirs(t, exist_ok=True)
            paths.update(state=t + "/state", log=t + "/log", ensure_err=t + "/ensure.err")
        session_s = int(conf.get("session_s") or SESSION_S)
    gw = Gateway(paths, allow, session_s=session_s)
    gw.log("started: port %d, peer %s, session %d s" % (port, ", ".join(allow) or "none set (everyone refused)",
                                                         gw.session_s))
    said, pin = None, None if (opts or local) else conf.get("listen_ip")
    while True:
        dev = None if listen else (conf.get("listen_if") or pick_iface(allow[0] if allow else None))
        ip = listen or (iface_ip(dev, pin) if dev else None)
        if not ip:
            if said != "noaddr":
                gw.log("no IPv4 address %son %s yet: trying again every 30 s" % (pin + " " if pin else "",
                                                                            dev or "the default route"))
                said = "noaddr"
            await asyncio.sleep(30)
            continue
        try:
            server = await asyncio.start_server(gw.handle, ip, port, limit=MAX_HEAD, reuse_address=True)
        except OSError as e:
            if said != "bind":
                gw.log("cannot listen on %s:%d (%s): trying again every 30 s" % (ip, port, e.strerror))
                said = "bind"
            await asyncio.sleep(30)
            continue
        said = None
        gw.log("listening on %s:%d (%s)" % (ip, port, dev or "fixed"))
        while True:
            await asyncio.sleep(60)
            if listen:
                continue
            now = iface_ip(dev, pin)
            if now != ip:
                gw.log("the address of %s changed (%s -> %s): listening again" % (dev, ip, now or "none"))
                server.close()
                break


# ---- set-peer / make-key / status -------------------------------------------------------------------------------------
NFT = """# Karl 2026-11-14: only the second PC ({peer}) may reach the LAN gateway's port {port} (11-16: moved off 8081); this
# PC itself always may (loopback: also the test servers run-strata.sh puts on 127.0.0.1:8081; the rest of the LAN never reaches
# 8081). Made by lan-gateway.py set-peer; installed by Karl with sudo as /etc/nftables-lan8081.nft (the 11-14 name),
# loaded by lan8081-firewall.service. Only this table, nothing else.
table inet strata_lan8081
delete table inet strata_lan8081
table inet strata_lan8081 {{
\tchain input {{
\t\ttype filter hook input priority filter; policy accept;
\t\tiifname "lo" accept
\t\ttcp dport {ports} ip saddr {peer} accept
\t\ttcp dport {ports} drop
{extra}
\t}}
}}
"""

WIN_HEAD = """# DS Harness (made for 0.2.0-rc.2, the version on the main PC), profile "web", on the WINDOWS second PC: Qwen on the
# main PC through its LAN gateway (http://{ip}:{port}). Made by lan-gateway.py set-peer on {date}.
# Install: %USERPROFILE%\\.dsh\\profiles\\web\\cordis.patch.yml (rename an existing one to .bak first).
# The key: never in this file. DS Harness > Settings > Models > "Strata Qwen (main PC)" > API key: paste the contents
# of the key file there (stored write-only in DS Harness's own credential store as STRATA_LAN_API_KEY).
# Context 262,144 and output 131,072 as on the main PC. Compaction: compaction-basic headroomTokens 8,192 (below, in
# each preset) -> it compacts at floor(min(262144 x 0.8, 262144 - 131072 - 8192)) = 122,880 tokens, the same point as
# DS Harness on the main PC, so a full 131,072-token answer always fits inside the 262,144 window.
# Sampling comes from the server (T 1.0, top-p 0.95, top-k 20, min-p 0.05): this client sends none.
# The privacy settings are the main PC's: telemetry, feedback upload and DeepSeek's web search / page fetch are off.
- id: llm-pi-ai
  config:
    providers:
      strata-lan:
        displayName: Strata Qwen (main PC)
        apiKeyEnv: STRATA_LAN_API_KEY         # a reference to DS Harness's credential store, not the key
        api: openai-completions
        baseURL: http://{ip}:{port}/v1
        reasoning: medium                     # Karl's Qwen default
        compat:
          thinkingFormat: openai
          supportsDeveloperRole: true
          supportsReasoningEffort: true
          supportsUsageInStreaming: true
        models:
          - id: {model}
            name: Qwen3.8 Flash (main PC)
            contextWindow: 262144
            maxTokens: 131072
            input: [text, image]
            reasoningEfforts:
              off:
              low: low
              medium: medium
              high: high
              xhigh: xhigh
- id: agent-default-model
  config:
    provider: strata-lan
    model: {model}
    reasoningEffort: medium
"""


def windows_profile(template_path, ip, model):
    with open(template_path, encoding="utf-8") as f:
        t = f.read()
    i = t.find("\n- id: bash-sandbox")
    if i < 0 or "headroomTokens: 8192" not in t[i:]:
        raise SystemExit("set-peer: %s no longer has the expected shape (bash-sandbox, headroomTokens 8192)"
                         % template_path)
    return WIN_HEAD.format(ip=ip, port=PORT, model=model, date=time.strftime("%Y-%m-%d")) + t[i + 1:]


def nft_rule(peer, legacy=None):
    """the nft rule for the peer: the gateway's port, and while LEGACY_8081 also 8081 (the old gateway, Karl 11-16)."""
    legacy = LEGACY_8081 if legacy is None else legacy
    ports = "{ %d, 8081 }" % PORT if legacy else str(PORT)
    return NFT.format(peer=peer, port=PORT, ports=ports, extra="" if legacy else "\t\ttcp dport 8081 drop\n")


def write_private(path, text, mode=0o600):
    os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".tmp.")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)
    os.chmod(tmp, mode)
    os.replace(tmp, path)


def make_key(local=False):
    cdir, key = (LOCAL_CDIR, LOCAL_PATHS["key"]) if local else (CDIR, PATHS["key"])
    os.makedirs(cdir, mode=0o700, exist_ok=True)
    os.chmod(cdir, 0o700)
    try:
        fd = os.open(key, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        st = os.stat(key)
        print("make-key: the key file already exists (%s, mode %o, %d bytes) - left as it is"
              % (key, st.st_mode & 0o777, st.st_size))
        return 0
    with os.fdopen(fd, "w", encoding="ascii") as f:
        f.write("slk_" + secrets.token_urlsafe(32) + "\n")
    print("make-key: a new key is in %s (mode 600; not shown)" % key)
    return 0


def set_peer(peer):
    try:
        p = ipaddress.ip_address(peer)
    except ValueError:
        raise SystemExit("set-peer: %r is not an IP address" % peer)
    if p.version != 4 or not p.is_private or p.is_loopback or p.is_link_local:
        raise SystemExit("set-peer: %s is not a private IPv4 LAN address" % peer)
    mine = [a for _, a, _ in iface_addrs()]
    if str(p) in mine:
        raise SystemExit("set-peer: %s is this PC's own address" % peer)
    dev = pick_iface(str(p))
    ip = fixed_first_ip(dev) if dev else None          # (pin re-review 11-14: never pin a DHCP-only address first)
    if not ip:
        raise SystemExit("set-peer: no IPv4 address on this PC to listen on")
    gw = Gateway(PATHS, [])
    model = gw.daily_model() or "strata-qwen3.8-flash-next-iq3s"
    conf = load_conf(PATHS["conf"])
    conf.update({"peer": str(p), "listen_if": dev, "listen_ip": ip, "port": PORT, "session_s": int(conf.get("session_s") or SESSION_S),
                 "set": time.strftime("%Y-%m-%d %H:%M")})
    write_private(PATHS["conf"], json.dumps(conf, indent=1) + "\n")
    write_private(os.path.join(CDIR, "lan8081.nft"), nft_rule(p), 0o644)   # (render checked in selftest)
    write_private(os.path.join(CDIR, "windows", "cordis.patch.yml"),
                  windows_profile(PATHS["dsh_template"], ip, model), 0o600)
    print("set-peer: the second PC = %s; the gateway listens on %s:%d (%s); model id %s" % (p, ip, PORT, dev, model))
    r = subprocess.run(["systemctl", "--user", "try-restart", UNIT], capture_output=True, text=True)
    print("set-peer: %s %s" % (UNIT, "restarted (if it was running)" if r.returncode == 0 else
                               "not restarted: " + (r.stderr.strip() or "rc %d" % r.returncode)))
    return 0


def status():
    conf = load_conf(PATHS["conf"])
    act = subprocess.run(["systemctl", "--user", "is-active", UNIT], capture_output=True, text=True).stdout.strip()
    ena = subprocess.run(["systemctl", "--user", "is-enabled", UNIT], capture_output=True, text=True).stdout.strip()
    print("service: %s (%s)" % (act or "?", ena or "?"))
    print("second PC: %s" % (conf.get("peer") or "not set (lan-gateway.py set-peer IP)"))
    dev = conf.get("listen_if") or pick_iface(conf.get("peer"))
    pin = conf.get("listen_ip")
    print("listens on: %s:%d (%s%s)" % ((iface_ip(dev, pin) or "%s (not on %s now)" % (pin, dev)) if dev else "?",
                                       PORT, dev, ", fixed" if pin else ""))
    try:
        st = os.stat(PATHS["key"])
        print("key file: %s (mode %o)" % (PATHS["key"], st.st_mode & 0o777))
    except OSError:
        print("key file: missing (lan-gateway.py make-key)")
    try:
        with open(PATHS["state"], encoding="utf-8") as f:
            s = json.load(f)
        if s.get("last"):
            print("last use: %s (%d running)" % (time.strftime("%a %H:%M:%S", time.localtime(s["last"])),
                                                 int(s.get("inflight") or 0)))
    except (OSError, ValueError):
        print("last use: never")
    return 0


# ---- selftest -------------------------------------------------------------------------------------------------------
def selftest():
    import fcntl
    base = os.path.join(WS, "work", "lan-gateway-test", "selftest-%s-%d" % (time.strftime("%m%d%H%M%S"), os.getpid()))
    os.makedirs(base + "/tmp/suite", exist_ok=True)
    os.makedirs(base + "/configs", exist_ok=True)
    P = {k: base + "/" + k for k in ("key", "state", "log", "ensure_err", "testlock", "heavylock", "ds_session",
                                     "hold", "conf")}
    P.update({"ensure": base + "/ensure.sh", "steam_guard": base + "/steam-guard.sh",
              "run_strata": base + "/run-strata.sh", "dsh_template": PATHS["dsh_template"]})
    secret = "slk_" + secrets.token_urlsafe(32)
    with open(P["key"], "w") as f:
        f.write(secret + "\n")
    with open(P["run_strata"], "w") as f:
        f.write("CFG=${STRATA_CONFIG:-$WS/configs/daily.json}\n")
    with open(base + "/configs/daily.json", "w") as f:
        json.dump({"model_name": "test-daily"}, f)
    with open(P["steam_guard"], "w") as f:
        f.write('steam_running() { [ -e "%s/steam-on" ] && echo steam; }\n' % base)
    with open(P["ensure"], "w") as f:   # the stub: counts its calls, "starts" the fake (a file), rc from a file
        f.write('#!/bin/bash\necho "$1" >> "%s/ensure-calls"\nrc=$(cat "%s/ensure-rc" 2>/dev/null || echo 0)\n'
                'sleep "$(cat "%s/ensure-sleep" 2>/dev/null || echo 0)"\n'
                '[ "$rc" = 0 ] && touch "%s/up"\necho "strata: stub refusal text" >&2\nexit "$rc"\n'
                % (base, base, base, base))
    os.chmod(P["ensure"], 0o755)
    for k in ("testlock", "heavylock"):
        open(P[k], "w").close()
    seen = {}

    async def fake(reader, writer):                 # the fake 8080
        try:
            raw = await reader.readuntil(b"\r\n\r\n")
            lines = raw.decode("latin-1").split("\r\n")
            method, target = lines[0].split(" ")[:2]
            hd = {ln.split(":", 1)[0].lower(): ln.split(":", 1)[1].strip() for ln in lines[1:] if ":" in ln}
            n = int(hd.get("content-length", "0"))
            body = await reader.readexactly(n) if n else b""
            seen.update(head=hd, body=body, target=target)
            up = os.path.exists(base + "/up")
            model = open(base + "/model").read().strip() if os.path.exists(base + "/model") else "test-daily"
            if target == "/health":
                writer.write(json_response(200, {"loaded": up, "model": model}) if up else b"")
                await writer.drain()
                return
            if b'"stream": true' in body:
                writer.write(b"HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nConnection: keep-alive\r\n"
                             b"Keep-Alive: timeout=5\r\n\r\n")
                for i in range(3):
                    writer.write(b"data: {\"i\": %d}\r\n\r\n" % i)
                    await writer.drain()
                    seen.setdefault("sent_at", []).append(time.monotonic())
                    await asyncio.sleep(0.4)
                writer.write(b"data: [DONE]\r\n\r\n")
                await writer.drain()
                return
            if b'"slow": true' in body:
                try:
                    await asyncio.sleep(5)
                    writer.write(json_response(200, {"late": True}))
                    await writer.drain()
                finally:
                    seen["slow_closed"] = reader.at_eof() or writer.is_closing()
                return
            writer.write(json_response(200, {"ok": True, "len": len(body), "path": target}))
            await writer.drain()
        except (asyncio.IncompleteReadError, ConnectionError):
            seen["fake_reset"] = True
        finally:
            writer.close()

    async def req(port, method, path, body=None, key=None, hdr=None, chunked=False, raw=None, read_stream=False):
        r, w = await asyncio.open_connection("127.0.0.1", port)
        h = ["%s %s HTTP/1.1" % (method, path), "Host: x"]
        if key == "bearer":
            h.append("Authorization: Bearer " + secret)
        elif key == "x":
            h.append("x-api-key: " + secret)
        elif key:
            h.append("Authorization: Bearer " + key)
        h += hdr or []
        b = json.dumps(body).encode() if body is not None else b""
        if raw is not None:
            w.write(raw)
        elif chunked:
            h.append("Transfer-Encoding: chunked")
            w.write(("\r\n".join(h) + "\r\n\r\n").encode() + b"%x\r\n%s\r\n%x\r\n%s\r\n0\r\n\r\n"
                    % (5, b[:5], len(b) - 5, b[5:]))
        else:
            if body is not None:
                h.append("Content-Length: %d" % len(b))
            w.write(("\r\n".join(h) + "\r\n\r\n").encode() + b)
        await w.drain()
        stamps, data = [], b""
        while True:
            c = await r.read(65536)
            if not c:
                break
            stamps.append(time.monotonic())
            data += c
        w.close()
        head, _, rb = data.partition(b"\r\n\r\n")
        st = int(head.split(b" ")[1]) if head.startswith(b"HTTP/1.1") else 0
        return st, head.decode("latin-1"), rb, stamps

    async def run():
        bad = []

        def chk(name, cond):
            print(("PASS " if cond else "FAIL ") + name)
            if not cond:
                bad.append(name)

        fs = await asyncio.start_server(fake, "127.0.0.1", 0)
        fport = fs.sockets[0].getsockname()[1]
        gw = Gateway(P, ["127.0.0.1"], upstream=("127.0.0.1", fport), start_timeout=20)
        gs = await asyncio.start_server(gw.handle, "127.0.0.1", 0, limit=MAX_HEAD)
        port = gs.sockets[0].getsockname()[1]
        gw2 = Gateway(P, [], upstream=("127.0.0.1", fport))          # nobody allowed: 127.0.0.1 is a wrong source here
        gs2 = await asyncio.start_server(gw2.handle, "127.0.0.1", 0, limit=MAX_HEAD)
        port2 = gs2.sockets[0].getsockname()[1]
        open(base + "/up", "w").close()
        chat = {"model": "test-daily", "messages": [{"role": "user", "content": "hi"}]}

        st, h, b, _ = await req(port, "POST", "/v1/chat/completions", chat)
        chk("no key -> 401 (OpenAI error shape)", st == 401 and json.loads(b)["error"]["type"] == "authentication_error")
        st, h, b, _ = await req(port, "POST", "/v1/messages", chat, key="slk_wrong" + "x" * 40)
        chk("wrong key -> 401 (Anthropic error shape)", st == 401 and json.loads(b)["type"] == "error")
        st, h, b, _ = await req(port2, "POST", "/v1/chat/completions", chat, key="bearer")
        chk("wrong source address (right key) -> 403", st == 403 and "may not use" in json.loads(b)["error"]["message"])
        st, h, b, _ = await req(port2, "GET", "/v1/models", raw=b"garbage\r\n\r\n")
        chk("wrong source + malformed request -> 403", st == 403)
        seen.clear()
        st, h, b, _ = await req(port, "POST", "/v1/chat/completions", chat, key="bearer",
                                hdr=["Origin: http://evil", "Cookie: c=1", "X-Extra: kept", "Connection: X-Extra2",
                                     "X-Extra2: dropped"])
        hd = seen.get("head", {})
        chk("right key (Bearer) -> 200, body forwarded unchanged", st == 200 and seen.get("body") == json.dumps(chat).encode())
        chk("8080 sees no key, Origin or Cookie; Host rewritten; Connection: close; others kept",
            not ({"authorization", "x-api-key", "origin", "cookie", "x-extra2"} & set(hd)) and hd.get("host") ==
            "127.0.0.1:%d" % fport and hd.get("connection") == "close" and hd.get("x-extra") == "kept")
        chk("the client gets Connection: close", "connection: close" in h.lower())
        st, h, b, _ = await req(port, "POST", "/v1/messages", chat, key="x")
        chk("right key (x-api-key) on /v1/messages -> 200", st == 200 and json.loads(b)["path"] == "/v1/messages")
        seen.clear()
        st, h, b, _ = await req(port, "POST", "/v1/chat/completions", chat, key="bearer", chunked=True)
        chk("chunked request body -> forwarded whole with Content-Length",
            st == 200 and seen.get("body") == json.dumps(chat).encode())
        st, h, b, _ = await req(port, "POST", "/v1/chat/completions", chat, key="bearer",
                                hdr=["Expect: 100-continue"])
        chk("Expect: 100-continue -> 100 then 200", st == 100 and b"HTTP/1.1 200" in b)
        seen.clear()
        st, h, b, stamps = await req(port, "POST", "/v1/chat/completions", dict(chat, stream=True), key="bearer")
        chk("SSE stream passes through (4 events, keep-alive headers replaced)",
            st == 200 and b.count(b"data:") == 4 and "keep-alive" not in h.lower())
        chk("SSE stream arrives as it is made (first bytes >= 0.7 s before the end)",
            len(stamps) >= 3 and stamps[-1] - stamps[0] >= 0.7)
        for p_, m_ in (("/metrics", "GET"), ("/settings", "POST"), ("/v1/load", "POST"), ("/", "GET")):
            st, h, b, _ = await req(port, m_, p_, {} if m_ == "POST" else None, key="bearer")
            chk("%s %s -> 404" % (m_, p_), st == 404)
        st, h, b, _ = await req(port, "GET", "/v1/chat/completions", key="bearer")
        chk("GET on a POST path -> 405", st == 405)
        st, h, b, _ = await req(port, "POST", "/v1/chat/completions", key="bearer",
                                hdr=["Content-Length: %d" % (MAX_BODY + 1)])
        chk("too large a body -> 413 at once", st == 413)
        st, h, b, _ = await req(port, "POST", "/v1/chat/completions", key="bearer",
                                hdr=["Content-Length: 5", "Transfer-Encoding: chunked"])
        chk("Content-Length + Transfer-Encoding -> 400", st == 400)
        try:
            with open(P["state"]) as f:
                s = json.load(f)
        except (OSError, ValueError):
            s = {}
        chk("state file: inflight 0, last use now, this boot", s.get("inflight") == 0 and
            time.time() - s.get("last", 0) < 60 and s.get("boot") == boot_id())
        cb = os.path.join(WS, "configs/usability/bin/chat-busy.py")
        r1 = subprocess.run(["/usr/bin/python3", "-I", cb, "--port", "9", "--lan-state", P["state"],
                             "--ds-session", P["ds_session"]], capture_output=True, text=True)
        chk("chat-busy.py: a LAN session within session_s -> busy (0)", r1.returncode == 0 and "second PC" in r1.stdout)
        with open(P["ds_session"], "w") as f:
            f.write("boot %s\nstate stop-waiting\n" % boot_id())
        r2 = subprocess.run(["/usr/bin/python3", "-I", cb, "--port", "9", "--lan-state", P["state"],
                             "--ds-session", P["ds_session"]], capture_output=True, text=True)
        chk("chat-busy.py: Karl's own switch (a live ds-session marker) waits only for a running LAN request",
            r2.returncode == 2)
        os.remove(P["ds_session"])
        s["last"] = time.time() - 2000
        with open(P["state"], "w") as f:
            json.dump(s, f)
        r3 = subprocess.run(["/usr/bin/python3", "-I", cb, "--port", "9", "--lan-state", P["state"],
                             "--ds-session", P["ds_session"]], capture_output=True, text=True)
        chk("chat-busy.py: LAN quiet longer than session_s -> not busy", r3.returncode == 2)
        s.update(last=time.time() - 2000, inflight=1)
        with open(P["state"], "w") as f:
            json.dump(s, f)
        r4 = subprocess.run(["/usr/bin/python3", "-I", cb, "--port", "9", "--lan-state", P["state"],
                             "--ds-session", P["ds_session"]], capture_output=True, text=True)
        chk("chat-busy.py: a LAN request running -> busy", r4.returncode == 0)

        # the client goes away during a long non-streaming answer: 8080's connection is closed
        seen.clear()
        r, w = await asyncio.open_connection("127.0.0.1", port)
        bb = json.dumps(dict(chat, slow=True)).encode()
        w.write(("POST /v1/chat/completions HTTP/1.1\r\nHost: x\r\nAuthorization: Bearer %s\r\nContent-Length: %d"
                 "\r\n\r\n" % (secret, len(bb))).encode() + bb)
        await w.drain()
        await asyncio.sleep(0.5)
        w.close()
        await asyncio.sleep(1.0)
        chk("client gone mid-answer -> the gateway closes 8080's connection, inflight back to 0",
            gw.inflight == 0)

        # the model can't be used: clear errors, at once
        os.remove(base + "/up")
        ds_ = boot_id()

        async def refusal(expect, label):
            t = time.monotonic()
            st, h, b, _ = await req(port, "POST", "/v1/chat/completions", chat, key="bearer")
            try:
                e = json.loads(b)["error"]
            except (ValueError, KeyError):
                e = {}
            chk("%s -> 400 model_unavailable, says why, at once" % label, st == 400 and
                e.get("code") == "model_unavailable" and expect in e.get("message", "") and time.monotonic() - t < 5)
        open(base + "/steam-on", "w").close()
        await refusal("Steam is running", "Steam running, daily stopped")
        os.remove(base + "/steam-on")
        with open(P["ds_session"], "w") as f:
            f.write("boot %s\npid 1\nstate stopped\nstopped_since %d\n" % (ds_, time.time()))
        await refusal("Back to Qwen", "Stop model state")
        with open(P["ds_session"], "w") as f:
            f.write("boot %s\nstate up\n" % ds_)
        await refusal("DeepSeek session", "DeepSeek session")
        os.remove(P["ds_session"])
        with open(P["hold"], "w") as f:
            f.write("phase 4 gap: r24 A1 baseline diagnostic (since 2026-11-16 07:05)\n")
        lf = open(P["testlock"])
        fcntl.flock(lf, fcntl.LOCK_EX)
        await refusal("a test is running on the main PC (r24 A1", "a gap running (lock + hold)")
        open(base + "/up", "w").close()
        seen.clear()
        await refusal("a test is running on the main PC", "a gap holding the lock while 8080 answers")
        chk("(review 11-16) a refusal under the test lock sends nothing to 8080 (no /health probe of a measured server)",
            "target" not in seen)
        os.remove(base + "/up")
        fcntl.flock(lf, fcntl.LOCK_UN)
        lf.close()
        await refusal("about to start", "a gap's hold set, the lock not yet taken")
        with open(P["hold"], "w") as f:
            f.write("Research queue HELD - needs your check\n")
        await refusal("research queue on the main PC is held", "another hold set")
        os.remove(P["hold"])
        lf = open(P["heavylock"])
        fcntl.flock(lf, fcntl.LOCK_EX)
        await refusal("test queue", "the test queue's heavy.lock")
        fcntl.flock(lf, fcntl.LOCK_UN)
        lf.close()
        with open(base + "/ensure-rc", "w") as f:
            f.write("1")
        await refusal("stub refusal text", "strata-ensure.sh refuses (its last line passed on)")
        with open(base + "/ensure-rc", "w") as f:
            f.write("0")
        try:
            os.remove(base + "/ensure-calls")
        except OSError:
            pass
        st, h, b, _ = await req(port, "GET", "/v1/models", key="bearer")
        chk("GET /v1/models while stopped -> the list, nothing started",
            st == 200 and json.loads(b)["data"][0]["id"] == "test-daily" and not os.path.exists(base + "/ensure-calls"))
        res = await asyncio.gather(*[req(port, "POST", "/v1/chat/completions", chat, key="bearer") for _ in range(3)])
        with open(base + "/ensure-calls") as f:
            calls = f.read().split("\n")
        chk("idle-stopped: requests start the daily through strata-ensure (once for 3 at a time), then get answers",
            all(x[0] == 200 for x in res) and calls.count("LAN gateway") == 1)
        # (Karl 12-01) serve-local: Open WebUI's instance starts the daily under its own name, writes its own state
        P3 = dict(P, state=base + "/state-local", log=base + "/log-local", who=LOCAL_PATHS["who"],
                  what=LOCAL_PATHS["what"])
        gw3 = Gateway(P3, ["127.0.0.1"], upstream=("127.0.0.1", fport), start_timeout=20)
        gs3 = await asyncio.start_server(gw3.handle, "127.0.0.1", 0, limit=MAX_HEAD)
        os.remove(base + "/up")
        os.remove(base + "/ensure-calls")
        lan_state = open(P["state"]).read()
        st, h, b, _ = await req(gs3.sockets[0].getsockname()[1], "POST", "/v1/chat/completions", chat, key="bearer")
        with open(base + "/ensure-calls") as f:
            calls3 = f.read().split()
        with open(P3["state"]) as f:
            s3 = json.load(f)
        chk("serve-local: a request starts the daily as 'Open WebUI', writes its own state, not the LAN state",
            st == 200 and " ".join(calls3) == "Open WebUI" and s3.get("what") == LOCAL_PATHS["what"]
            and open(P["state"]).read() == lan_state)
        gs3.close()
        chk("serve-local: its own key, state, log and port (none shared with the LAN instance; not 8080 / 8081)",
            all(LOCAL_PATHS[k] != PATHS[k] for k in ("key", "state", "log", "ensure_err"))
            and LOCAL_PORT not in (PORT, 8080, 8081) and os.path.dirname(LOCAL_PATHS["key"]) != CDIR)
        with open(base + "/model", "w") as f:
            f.write("deepseek-v4.1-flash")
        await refusal("another model", "8080 serves another model id")
        os.remove(base + "/model")
        st, h, b, _ = await req(port, "GET", "/health", key="bearer")
        chk("GET /health forwarded while the daily serves", st == 200 and json.loads(b).get("loaded") is True)
        # review 11-14 fixes
        for lbl, extra in (("a bare LF", b"X-A: v\nOrigin: http://127.0.0.1:8080\r\n"),
                           ("a bare CR", b"X-A: v\rTransfer-Encoding: chunked\r\n"),
                           ("a NUL", b"X-A: v\x00w\r\n"), ("a name ending in LF", b"X-A\n: v\r\n")):
            seen.clear()
            st, h, b, _ = await req(port, "POST", "/v1/chat/completions", raw=b"POST /v1/chat/completions HTTP/1.1\r\n"
                                    b"Host: x\r\nAuthorization: Bearer " + secret.encode() + b"\r\n" + extra +
                                    b"Content-Length: 2\r\n\r\n{}")
            chk("a header with %s -> 400, nothing reaches 8080" % lbl, st == 400 and not seen)
        for k in SERVER_SIDE:
            seen.clear()
            st, h, b, _ = await req(port, "POST", "/v1/chat/completions", dict(chat, **{k: True}), key="bearer")
            chk("%s in the body -> 400, nothing reaches 8080" % k, st == 400 and k in b.decode() and not seen)
        with open(P["ds_session"], "w") as f:
            f.write("boot %s\npid 999999999\nstate waiting\n" % boot_id())
        st, h, b, _ = await req(port, "POST", "/v1/chat/completions", chat, key="bearer")
        chk("a dead waiter's marker (waiting, pid gone) is not a switch -> 200", st == 200)
        with open(P["ds_session"], "w") as f:
            f.write("boot %s\npid %d\nstate waiting\n" % (boot_id(), os.getpid()))
        await refusal("switching to DeepSeek", "a live waiter's marker")
        os.remove(P["ds_session"])
        lf = open(P["testlock"])                     # a momentary probe (0.1 s) is not a holder
        fcntl.flock(lf, fcntl.LOCK_EX)
        asyncio.get_running_loop().call_later(0.1, lambda: (fcntl.flock(lf, fcntl.LOCK_UN), lf.close()))
        st, h, b, _ = await req(port, "POST", "/v1/chat/completions", chat, key="bearer")
        chk("a lock held for 0.1 s only (another launcher's probe) -> not a refusal", st == 200)
        os.rename(base + "/configs/daily.json", base + "/configs/daily.json.off")
        await refusal("can't tell which model", "the daily's model id unknown")
        os.rename(base + "/configs/daily.json.off", base + "/configs/daily.json")
        os.remove(base + "/up")
        with open(base + "/ensure-sleep", "w") as f:
            f.write("3")
        try:
            os.remove(base + "/ensure-calls")
        except OSError:
            pass
        gw.start_timeout = 1.5
        ta = asyncio.ensure_future(req(port, "POST", "/v1/chat/completions", chat, key="bearer"))
        await asyncio.sleep(0.9)
        mid = gw.inflight
        st, h, b, _ = await ta
        chk("a start counts as use while it runs (inflight 1)", mid == 1)
        chk("a start longer than the request's wait -> 400 'still starting'", st == 400 and b"still starting" in b)
        st, h, b, _ = await req(port, "POST", "/v1/chat/completions", chat, key="bearer")
        with open(base + "/ensure-calls") as f:
            calls = f.read().split("\n")
        chk("the next request joins the same start (strata-ensure once) and gets its answer",
            st == 200 and calls.count("LAN gateway") == 1)
        gw.start_timeout = 20
        os.remove(base + "/ensure-sleep")
        # the Windows profile
        txt = windows_profile(PATHS["dsh_template"], "gw-test.invalid", "test-daily")
        try:
            import yaml

            class L(yaml.SafeLoader):
                pass
            L.add_multi_constructor("tag:yaml.org,2002:js", lambda ld, suf, node: ld.construct_scalar(node))
            y = yaml.load(txt, Loader=L)
            prov = y[0]["config"]["providers"]
            mdl = prov["strata-lan"]["models"][0]
            hr = [c["config"]["headroomTokens"] for e in y if str(e.get("id", "")).startswith("preset-")
                  for pl in e["config"]["plugins"] if pl.get("id") == "compaction"
                  for c in pl["config"] if c.get("id") == "compaction-basic"]
            ok_yaml = list(prov) == ["strata-lan"] and mdl["contextWindow"] == 262144 and mdl["maxTokens"] == 131072 \
                and y[1]["config"]["provider"] == "strata-lan" and len(hr) == 3 and set(hr) == {8192}
        except ImportError:
            ok_yaml = "strata-lan" in txt
        nft = nft_rule("PEER-ADDR", legacy=False)
        chk("(review 11-16) the nft rule: loopback accepted, the peer accepted on the gateway's port, everyone else "
            "dropped there, the LAN kept off 8081",
            'iifname "lo" accept' in nft and ("tcp dport %d ip saddr PEER-ADDR accept" % PORT) in nft
            and ("tcp dport %d drop" % PORT) in nft and "tcp dport 8081 drop" in nft and PORT != 8081
            and nft.index("ip saddr PEER-ADDR accept") < nft.index("tcp dport %d drop" % PORT))
        nl = nft_rule("PEER-ADDR", legacy=True)
        chk("(Karl 11-16) the transition rule: the peer accepted on both the gateway's port and 8081, everyone else "
            "dropped on both", 'iifname "lo" accept' in nl and ("tcp dport { %d, 8081 } ip saddr PEER-ADDR accept" % PORT) in nl
            and ("tcp dport { %d, 8081 } drop" % PORT) in nl
            and nl.index("ip saddr PEER-ADDR accept") < nl.index("tcp dport { %d, 8081 } drop" % PORT))
        chk("Windows profile: one provider (strata-lan), 262144 / 131072, headroom 8192, base URL, no key",
            ok_yaml and ("http://gw-test.invalid:%d/v1" % PORT) in txt and secret not in txt and "deepseek-v4.1-flash" not in txt)
        with open(P["log"]) as f:
            lg = f.read()
        chk("the log never holds the key", secret not in lg and "slk_wrong" not in lg)
        gs.close()
        gs2.close()
        fs.close()
        return bad

    bad = asyncio.run(run())
    print("lan-gateway selftest: %d failure(s) (scratch: %s)" % (len(bad), base))
    if not bad:
        shutil.rmtree(base, ignore_errors=True)
    return 1 if bad else 0


def main(a):
    if not a:
        print(__doc__)
        return 2
    if a[0] == "serve":
        opts, i = {}, 1
        while i + 1 < len(a) and a[i] in ("--port", "--allow", "--listen"):
            opts[a[i][2:]] = a[i + 1]
            i += 2
        asyncio.run(serve_main(opts))
        return 0
    if a[0] == "serve-local" and len(a) == 1:
        asyncio.run(serve_main({}, local=True))
        return 0
    if a[0] == "make-key" and a[1:] in ([], ["--local"]):
        return make_key(local=a[1:] == ["--local"])
    if a[0] == "set-peer" and len(a) == 2:
        return set_peer(a[1])
    if a[0] == "status":
        return status()
    if a[0] == "selftest":
        return selftest()
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

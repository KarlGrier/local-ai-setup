"""A stand-in for Anthropic's Messages API on 127.0.0.1 (deep research+ offline tests; nothing here uses the network).

POST /v1/messages[?beta=true]: checks the credential (Authorization: Bearer <key> or x-api-key) against the test key,
records the body and a few headers (never the credential's value: only whether it matched), then answers from a
script (push()) or, when the script is empty, with a thinking block + "claude answer N". Streamed requests get the
API's SSE events (message_start, ping, content_block_start / _delta / _stop with the thinking signature, text and
tool-input deltas, message_delta, message_stop); others get one JSON message.

Usage is simulated unless the script gives it: tokens = bytes // 4 per content position (tools, system blocks,
message blocks); each cache_control marker (and the last position with a top-level cache_control) is a breakpoint;
the longest earlier-written breakpoint prefix within 20 positions is a cache read, the rest up to the last breakpoint
a cache write, the remainder plain input.

Thinking binding (an emulation of the API's history check): each thinking block's signature records the hash of the
conversation before its turn (system, the name-sorted tool set, earlier messages without thinking / cache_control)
and the signature of the thinking block before it. A replayed block whose prefix changed, or whose predecessor was
removed from the middle, fails: with thinking.block_binding.prefix_mismatch_behavior "drop_block" (and the beta
header) it and every later thinking block are dropped and listed in input_transformations; otherwise a 400.
"""
from __future__ import annotations

import hashlib
import itertools
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BETA_BINDING = "thinking-binding-controls-2026-08-01"


def _strip(b):
    return {k: v for k, v in b.items() if k != "cache_control"} if isinstance(b, dict) else b


def _canon(o) -> str:
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def prefix_hash(body: dict, upto: int) -> str:
    """The conversation before messages[upto]: system, tool set (sorted), messages (no thinking, no markers)."""
    sysb = body.get("system")
    if isinstance(sysb, str):
        sysb = [{"type": "text", "text": sysb}]
    tools = sorted((_strip(t) for t in body.get("tools") or []), key=lambda t: t.get("name", ""))
    msgs = []
    for m in (body.get("messages") or [])[:upto]:
        c = m["content"] if isinstance(m["content"], list) else [{"type": "text", "text": m["content"]}]
        msgs.append([m["role"], [_strip(b) for b in c if b.get("type") not in ("thinking", "redacted_thinking")]])
    return hashlib.sha256(_canon([[_strip(b) for b in sysb or []], tools, msgs]).encode()).hexdigest()[:24]


def check_binding(body: dict, beta: bool) -> tuple[dict | None, list]:
    """(error body or None, input_transformations); drops failing blocks from body in place (drop_block)."""
    behavior = ((body.get("thinking") or {}).get("block_binding") or {}).get("prefix_mismatch_behavior")
    if (body.get("thinking") or {}).get("block_binding") is not None and not beta:
        return {"type": "invalid_request_error", "message": "block_binding: Extra inputs are not permitted"}, []
    trans, prev, dropping = [], None, False
    for mi, m in enumerate(body.get("messages") or []):
        if m.get("role") != "assistant" or not isinstance(m.get("content"), list):
            continue
        ph = prefix_hash(body, mi)
        keep = []
        for bi, b in enumerate(m["content"]):
            if b.get("type") != "thinking":
                keep.append(b)
                continue
            sig = str(b.get("signature") or "")
            try:
                _, p, chain, _n = sig.split("|")
            except ValueError:
                return {"type": "invalid_request_error", "message": f"messages.{mi}.content.{bi}: Invalid `signature` "
                                                                   "in `thinking` block."}, []
            ok = not dropping and p == ph and (prev is None or chain == prev)
            if ok:
                prev = sig
                keep.append(b)
                continue
            if behavior == "drop_block":
                dropping = True
                trans.append({"type": "thinking_dropped", "path": f"messages.{mi}.content.{bi}",
                              "reason": "prefix_binding_mismatch"})
                continue
            return {"type": "invalid_request_error", "message": (
                f"messages.{mi}.content.{bi}: Invalid `signature` in `thinking` block. The block is bound to a "
                "different conversation. Remove the block, or set `thinking.block_binding.prefix_mismatch_behavior`"
                " to \"drop_block\".")}, []
        m["content"] = keep
    return None, trans


def simulate_usage(body: dict, cache: dict, out_tokens: int) -> dict:
    pos = []
    for t in body.get("tools") or []:
        pos.append((t, "cache_control" in t))
    sysb = body.get("system")
    if isinstance(sysb, str):
        sysb = [{"type": "text", "text": sysb}]
    for b in sysb or []:
        pos.append((b, "cache_control" in b))
    for m in body.get("messages") or []:
        c = m["content"] if isinstance(m["content"], list) else [{"type": "text", "text": m["content"]}]
        for b in c:
            pos.append(({"role": m["role"], **b}, "cache_control" in b))
    if body.get("cache_control") and pos:
        pos[-1] = (pos[-1][0], True)
    h = hashlib.sha256()
    cum, hashes, tokens = [], [], 0
    for b, _ in pos:
        s = _canon(_strip(b)).encode()
        tokens += max(1, len(s) // 4)
        h.update(s)
        cum.append(tokens)
        hashes.append(h.hexdigest())
    bps = [i for i, (_, m) in enumerate(pos) if m]
    read = 0
    for i in reversed(bps):
        hit = next((j for j in range(i, max(-1, i - 20), -1) if hashes[j] in cache), None)
        if hit is not None:
            read = max(read, cum[hit])
            break
    write = (cum[bps[-1]] - read) if bps and cum[bps[-1]] > read else 0
    for i in bps:
        cache[hashes[i]] = True
    ttl = "1h" if (body.get("cache_control") or {}).get("ttl") == "1h" else "5m"
    return {"input_tokens": tokens - read - write, "cache_creation_input_tokens": write,
            "cache_read_input_tokens": read,
            "cache_creation": {"ephemeral_5m_input_tokens": write if ttl == "5m" else 0,
                               "ephemeral_1h_input_tokens": write if ttl == "1h" else 0},
            "output_tokens": out_tokens}


class MockAnthropic:
    def __init__(self, key: str):
        self.key = key
        self.requests: list[dict] = []
        self.script: list[dict] = []
        self.cache: dict = {}
        self.lock = threading.Lock()
        self._n = itertools.count(1)
        self.last_sig: dict = {}
        mock = self

        class H(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *a):
                pass

            def do_POST(self):
                n = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(n) if n else b"{}"
                body = json.loads(raw or b"{}")
                auth = self.headers.get("authorization") or ""
                given = auth[7:] if auth.lower().startswith("bearer ") else (self.headers.get("x-api-key") or "")
                betas = [x.strip() for x in (self.headers.get("anthropic-beta") or "").split(",") if x.strip()]
                rec = {"path": self.path, "body": json.loads(raw or b"{}"), "t": time.time(), "key_ok": given == mock.key,
                       "betas": betas, "version": self.headers.get("anthropic-version"),
                       "retry_count": self.headers.get("x-stainless-retry-count")}
                with mock.lock:
                    mock.requests.append(rec)
                    spec = {}
                    if mock.script:
                        spec = mock.script[0]
                        if int(spec.get("repeat", 1)) <= 1:
                            mock.script.pop(0)
                        else:
                            spec = dict(spec)
                            mock.script[0]["repeat"] = int(mock.script[0]["repeat"]) - 1
                    num = next(mock._n)
                if not self.path.startswith("/v1/messages"):
                    return self._json(404, {"type": "error", "error": {"type": "not_found_error", "message": "?"}})
                if not rec["key_ok"]:
                    return self._json(401, {"type": "error", "error": {"type": "authentication_error",
                                                                       "message": "invalid x-api-key"}})
                if spec.get("delay_s"):
                    time.sleep(spec["delay_s"])
                st = spec.get("status", 200)
                if st != 200:
                    return self._json(st, {"type": "error", "error": {"type": spec.get("err_type", "api_error"),
                                                                       "message": spec.get("err_msg", "mock error")}},
                                      spec.get("headers"))
                err, trans = check_binding(body, BETA_BINDING in betas)
                rec["input_transformations"] = trans
                if err:
                    return self._json(400, {"type": "error", "error": err})
                # thinking signatures: the prefix before the answer, the last thinking block kept in this request
                prev = None
                for m in body.get("messages") or []:
                    if m.get("role") == "assistant" and isinstance(m.get("content"), list):
                        for b in m["content"]:
                            if b.get("type") == "thinking":
                                prev = b["signature"]
                ph = prefix_hash(body, len(body.get("messages") or []))
                content = spec.get("content")
                if callable(content):
                    content = content(body, num)
                if content is None:
                    content = [{"type": "thinking", "thinking": ""}, {"type": "text", "text": spec.get("text", f"claude answer {num}")}]
                content = [dict(b) for b in content]
                k = 0
                for b in content:
                    if b["type"] == "thinking":
                        k += 1
                        sig = f"mocksig|{ph}|{prev or '-'}|{num}.{k}"
                        b["signature"] = sig
                        b.setdefault("thinking", "")
                        prev = sig
                stop = spec.get("stop_reason") or ("tool_use" if any(b["type"] == "tool_use" for b in content)
                                                   else "end_turn")
                with mock.lock:
                    usage = spec.get("usage") or simulate_usage(rec["body"], mock.cache, int(spec.get("out_tokens", 50)))
                rec["usage"] = usage
                msg = {"id": f"msg_mock_{num}", "type": "message", "role": "assistant", "model": body.get("model"),
                       "content": [], "stop_reason": None, "stop_sequence": None, "usage": dict(usage),
                       "input_transformations": trans}
                if not body.get("stream"):
                    msg.update(content=content, stop_reason=stop, stop_details=spec.get("stop_details"))
                    return self._json(200, msg)
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Connection", "close")
                self.end_headers()
                try:
                    start_usage = {k2: v for k2, v in usage.items()}
                    start_usage["output_tokens"] = 1
                    self._ev("message_start", {"type": "message_start", "message": {**msg, "usage": start_usage}})
                    self._ev("ping", {"type": "ping"})
                    if spec.get("stall_s"):
                        time.sleep(spec["stall_s"])
                    for i, b in enumerate(content):
                        if spec.get("error_mid") and i == 1:
                            self._ev("error", {"type": "error", "error": {"type": spec["error_mid"],
                                                                          "message": "Overloaded"}})
                            return
                        if b["type"] == "thinking":
                            self._ev("content_block_start", {"type": "content_block_start", "index": i,
                                     "content_block": {"type": "thinking", "thinking": "", "signature": ""}})
                            self._ev("content_block_delta", {"type": "content_block_delta", "index": i,
                                     "delta": {"type": "signature_delta", "signature": b["signature"]}})
                        elif b["type"] == "text":
                            self._ev("content_block_start", {"type": "content_block_start", "index": i,
                                     "content_block": {"type": "text", "text": ""}})
                            t = b["text"]
                            for part in (t[:len(t) // 2], t[len(t) // 2:]):
                                if part:
                                    self._ev("content_block_delta", {"type": "content_block_delta", "index": i,
                                             "delta": {"type": "text_delta", "text": part}})
                        elif b["type"] == "tool_use":
                            self._ev("content_block_start", {"type": "content_block_start", "index": i,
                                     "content_block": {"type": "tool_use", "id": b["id"], "name": b["name"],
                                                       "input": {}}})
                            js = json.dumps(b["input"])
                            for part in (js[:len(js) // 2], js[len(js) // 2:]):
                                if part:
                                    self._ev("content_block_delta", {"type": "content_block_delta", "index": i,
                                             "delta": {"type": "input_json_delta", "partial_json": part}})
                        self._ev("content_block_stop", {"type": "content_block_stop", "index": i})
                    self._ev("message_delta", {"type": "message_delta",
                                               "delta": {"stop_reason": stop, "stop_sequence": None,
                                                         "stop_details": spec.get("stop_details")},
                                               "usage": {"output_tokens": usage.get("output_tokens", 50)}})
                    self._ev("message_stop", {"type": "message_stop"})
                except (BrokenPipeError, ConnectionResetError):
                    pass
                self.close_connection = True

            def _ev(self, name, data):
                self.wfile.write(f"event: {name}\ndata: {json.dumps(data)}\n\n".encode())
                self.wfile.flush()

            def _json(self, code, obj, headers=None):
                data = json.dumps(obj).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                for k2, v in (headers or {}).items():
                    self.send_header(k2, v)
                self.end_headers()
                self.wfile.write(data)
                self.close_connection = True

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.server.daemon_threads = True
        self.port = self.server.server_address[1]
        self.url = f"http://127.0.0.1:{self.port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def push(self, **spec) -> None:
        with self.lock:
            self.script.append(spec)

    def clear(self) -> None:
        with self.lock:
            self.requests.clear()
            self.script.clear()
            self.cache.clear()

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()


def tool_answer(calls: list[tuple[str, str, dict]], text: str = "") -> list:
    """Content blocks: thinking, optional text, then one tool_use per (id, name, input)."""
    out = [{"type": "thinking", "thinking": ""}]
    if text:
        out.append({"type": "text", "text": text})
    for cid, name, inp in calls:
        out.append({"type": "tool_use", "id": cid, "name": name, "input": inp})
    return out


if __name__ == "__main__":          # a standalone mock for the end-to-end test: python mock_anthropic.py KEYFILE PORTFILE
    import sys
    key = open(sys.argv[1], encoding="utf-8").read().strip()
    m = MockAnthropic(key)
    with open(sys.argv[2], "w") as f:
        f.write(str(m.port))
    while True:
        time.sleep(3600)

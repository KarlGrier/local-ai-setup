#!/usr/bin/env python3
"""A fake local Qwen (Strata 8080 stand-in) for the deep research+ tests: OpenAI chat completions, streamed or not,
plus Strata's /metrics for the proxy gate. Answers from a script (POST /_fake/push {"text", "tool_calls"}), else
"local answer N". GET /_fake/requests returns what it received (bodies), POST /_fake/clear empties both.

  python fake_qwen.py PORT
"""
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(sys.argv[1])
state = {"total": 0, "busy": 0, "n": 0}
reqs: list = []
script: list = []
lock = threading.Lock()


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _send(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path.startswith("/metrics"):
            with lock:
                return self._send(200, {"live": {"state": "generating" if state["busy"] else "idle",
                                                 "queued": max(0, state["busy"] - 1)},
                                        "totals": {"requests": state["total"]}, "requests": []})
        if self.path.startswith("/_fake/requests"):
            with lock:
                return self._send(200, {"requests": list(reqs)})
        if self.path.startswith("/v1/models"):
            return self._send(200, {"data": [{"id": "strata-qwen-fake"}]})
        self._send(404, {})

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(n) or b"{}")
        if self.path == "/_fake/push":
            with lock:
                script.append(body)
            return self._send(200, {"ok": True})
        if self.path == "/_fake/clear":
            with lock:
                reqs.clear()
                script.clear()
            return self._send(200, {"ok": True})
        with lock:
            reqs.append(body)
            state["busy"] += 1
            state["n"] += 1
            num = state["n"]
            spec = script.pop(0) if script else {}
        text = spec.get("text", f"local answer {num}")
        calls = spec.get("tool_calls") or []
        finish = "tool_calls" if calls else "stop"
        usage = {"prompt_tokens": 100, "completion_tokens": 7, "total_tokens": 107,
                 "prompt_tokens_details": {"cached_tokens": 0}}
        try:
            if not body.get("stream"):
                msg = {"role": "assistant", "content": text if (text or not calls) else None}
                if calls:
                    msg["tool_calls"] = calls
                return self._send(200, {"id": f"chatcmpl-fake{num}", "object": "chat.completion", "created": int(time.time()),
                                        "model": "strata-qwen-fake",
                                        "choices": [{"index": 0, "message": msg, "finish_reason": finish}], "usage": usage})
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()

            def ev(delta, fin=None, extra=None):
                d = {"id": f"chatcmpl-fake{num}", "object": "chat.completion.chunk", "created": int(time.time()),
                     "model": "strata-qwen-fake", "choices": [{"index": 0, "delta": delta, "finish_reason": fin}]}
                d.update(extra or {})
                c = b"data: " + json.dumps(d).encode() + b"\n\n"
                self.wfile.write(b"%x\r\n%s\r\n" % (len(c), c))
                self.wfile.flush()
            ev({"role": "assistant", "content": ""})
            for part in (text[:5], text[5:]):
                if part:
                    ev({"content": part})
                    time.sleep(0.05)
            for k, c in enumerate(calls):
                ev({"tool_calls": [{"index": k, "id": c["id"], "type": "function",
                                    "function": {"name": c["function"]["name"], "arguments": ""}}]})
                ev({"tool_calls": [{"index": k, "function": {"arguments": c["function"]["arguments"]}}]})
            ev({}, finish, {"usage": usage})
            c = b"data: [DONE]\n\n"
            self.wfile.write(b"%x\r\n%s\r\n" % (len(c), c))
            self.wfile.write(b"0\r\n\r\n")
            self.wfile.flush()
        finally:
            with lock:
                state["busy"] -= 1
                state["total"] += 1


ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()

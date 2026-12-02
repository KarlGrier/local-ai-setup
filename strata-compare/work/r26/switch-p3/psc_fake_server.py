#!/usr/bin/env python3
"""psc_fake_server.py PORT MOCKDIR - the mock's stand-in for 8080 (r26 switch prep, tests only): a server.py-like process on
127.0.0.1:PORT with one "engine" child (MOCKDIR/engine/strata = a copy of bash, running `-c 'sleep 3600; true' --serve`,
the same STRATA_ environment), the engine log MOCKDIR/engine.log (an "engine started:" line + gate 2A's five wanted lines),
and the endpoints the post-switch check reads: /health, /metrics, /v1/chat/completions (the model guard's 400 for
deepseek-v4.1-flash; a short answer; a picture answered with the synthetic dashboard's own truth as its transcription; a tool
call to the request's wanted tool, streamed as OpenAI deltas). FAKE_* switches break one part each:
FAKE_GUARD=off, FAKE_PIC_TOKENS=N, FAKE_NOTOOL=1, FAKE_LOADED=0, FAKE_ABSENT_LINE=1, FAKE_BUSY=1 (/metrics answering).
Every POST's path is appended to MOCKDIR/requests.log. Nothing leaves 127.0.0.1."""
import json
import os
import shutil
import subprocess
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PORT, M = int(sys.argv[1]), Path(sys.argv[2])
MODEL = "strata-qwen3.8-flash-next-iq3s"
WS = Path("/home/USER/ai-speed-testing/strata-compare")
sys.path.insert(0, str(WS / "work/r22"))
TRUTH = json.load(open("/home/USER/ai-speed-testing/basalt-ab/results/pictures/budget/truth.json"))
(M / "engine").mkdir(parents=True, exist_ok=True)
ENG = M / "engine/strata"
if not ENG.exists():
    shutil.copy2("/usr/bin/bash", ENG)
child = subprocess.Popen([str(ENG), "-c", "sleep 3600; true", "--serve"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
import importlib.util  # noqa: E402
_s = importlib.util.spec_from_file_location("ru_fake", WS / "work/r23/port0211_rules.py")
ru = importlib.util.module_from_spec(_s)
_s.loader.exec_module(ru)
with open(M / "engine.log", "a") as f:
    f.write(f"[strata] {time.strftime('%F %T')} engine started: {ENG} --serve --max-context 262144\n")
    f.write("\n".join(ru.BASE_PRESENT) + "\n")
    if os.environ.get("FAKE_ABSENT_LINE") == "1":
        f.write("starting again without a drafter\n")


def transcription():
    rows = [f"| {r['num']} | {r['branch']} | {r['status']} | {r['duration']} | {r['tests']} |" for r in TRUTH["rows"][:13]]
    return "\n".join(["| # | branch | status | duration | tests |"] + rows + [""] + TRUTH["logs"][:6])


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path.startswith("/health"):
            return self._json(200, {"status": "ok", "max_context": 262144, "model": MODEL, "images": True, "api_key": False,
                                    "image_generation": False, "loaded": os.environ.get("FAKE_LOADED", "1") == "1", "service": "strata"})
        if self.path.startswith("/metrics"):
            st = "generating" if os.environ.get("FAKE_BUSY") == "1" else "idle"
            return self._json(200, {"live": {"state": st, "queued": 0}, "time": time.time(), "requests": []})
        self._json(404, {"error": "not found"})

    def _sse(self, chunks, usage, finish):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        for d in chunks:
            self.wfile.write(b"data: " + json.dumps({"choices": [{"index": 0, "delta": d}]}).encode() + b"\n\n")
        self.wfile.write(b"data: " + json.dumps({"choices": [{"index": 0, "delta": {}, "finish_reason": finish}]}).encode() + b"\n\n")
        self.wfile.write(b"data: " + json.dumps({"choices": [], "usage": usage}).encode() + b"\n\n")
        self.wfile.write(b"data: [DONE]\n\n")

    def do_POST(self):
        with open(M / "requests.log", "a") as f:
            f.write(self.path + "\n")
        n = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(n) or b"{}")
        if body.get("model") == "deepseek-v4.1-flash" and os.environ.get("FAKE_GUARD") != "off":
            return self._json(400, {"error": {"message": "DeepSeek isn't running - use the 'Switch to DeepSeek' desktop icon",
                                              "type": "invalid_request_error"}})
        msgs = body.get("messages") or []
        has_img = any(isinstance(m.get("content"), list) and any(p.get("type") == "image_url" for p in m["content"]) for m in msgs)
        tools = body.get("tools") or []
        if has_img:
            pt = int(os.environ.get("FAKE_PIC_TOKENS", "2031"))
            text = transcription()
            return self._sse([{"content": text[i:i + 200]} for i in range(0, len(text), 200)],
                             {"prompt_tokens": pt, "completion_tokens": 900, "total_tokens": pt + 900}, "stop")
        if tools and os.environ.get("FAKE_NOTOOL") != "1":
            names = [t["function"]["name"] for t in tools]
            pick = next((x for x in ("calculate", "bash", "read") if x in names), names[0])
            fn = next(t["function"] for t in tools if t["function"]["name"] == pick)
            req = (fn.get("parameters") or {}).get("required") or []
            props = (fn.get("parameters") or {}).get("properties") or {}
            args = {k: ("2+2" if "expr" in k else "ls" if k == "command" else "README.md" if "path" in k.lower() else "x") for k in req}
            if not args and props:
                k = next(iter(props))
                args = {k: "x"}
            a = json.dumps(args)
            deltas = [{"tool_calls": [{"index": 0, "id": "call_1", "type": "function", "function": {"name": pick, "arguments": ""}}]},
                      {"tool_calls": [{"index": 0, "function": {"arguments": a[:len(a) // 2]}}]},
                      {"tool_calls": [{"index": 0, "function": {"arguments": a[len(a) // 2:]}}]}]
            if body.get("stream"):
                return self._sse(deltas, {"prompt_tokens": 900, "completion_tokens": 30, "total_tokens": 930}, "tool_calls")
            return self._json(200, {"choices": [{"index": 0, "finish_reason": "tool_calls", "message": {"role": "assistant", "content": "",
                                    "tool_calls": [{"id": "call_1", "type": "function", "function": {"name": pick, "arguments": a}}]}}],
                                    "usage": {"prompt_tokens": 900, "completion_tokens": 30}})
        if body.get("stream"):
            return self._sse([{"content": "OK"}], {"prompt_tokens": 20, "completion_tokens": 2, "total_tokens": 22}, "stop")
        return self._json(200, {"choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": "OK"}}],
                                "usage": {"prompt_tokens": 20, "completion_tokens": 2, "total_tokens": 22}})


srv = ThreadingHTTPServer(("127.0.0.1", PORT), H)
try:
    srv.serve_forever()
finally:
    child.kill()

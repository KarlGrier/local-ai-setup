#!/usr/bin/env python3
"""sv_client.py - the identity gate's served-start client (work/r26/gate-0217id/; written 2026-11-20 at the desk, NOT RUN against
an engine; only its selftest ran, against a stub HTTP server in this process). ONE chat request to the test server, so P2's
served start (arm SV) prints every start line 2A read on its sampled arm X: the prompt (~1,300 tokens) is longer than the
config's --short-read 64, so it takes the prompt path and its plan (the v2 kernels' line); 256 tokens are generated with the
config's own sampling (the request names none: T 1.0 / 0.95 / 20 / min-p 0.05 from the config), so the exact sampler, the cost
gate and the cumulative draft length run. Stdlib only; no key, no network beyond 127.0.0.1.

  sv_client.py URL OUTDIR        -> OUTDIR/sv.json; exit 0 = a 200 with text or reasoning and a finish reason, else 1
  sv_client.py selftest SCRATCH  -> the client against stub servers (a good answer, an empty one, a 500, no server)
"""
import http.server
import json
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

TIMEOUT_S = 240
MAX_TOKENS = 256
WORDS = ("the", "pack", "holds", "five", "hundred", "and", "twelve", "experts", "per", "layer", "of", "which", "ten", "are",
         "routed", "for", "each", "token", "while", "a", "shared", "expert", "runs", "always", "beside", "them")


def prompt():
    """a fixed text of 60 numbered notes (~1,300 tokens), the same on every run"""
    lines = []
    for k in range(60):
        w = [WORDS[(k * 7 + j * 3) % len(WORDS)] for j in range(16)]
        lines.append(f"{k + 1}. Note {k + 1}: " + " ".join(w) + ".")
    return ("Here are 60 short notes about a mixture-of-experts model. Read them and then say, in two sentences, what they "
            "have in common.\n\n" + "\n".join(lines))


def request(url):
    body = {"messages": [{"role": "user", "content": prompt()}], "max_tokens": MAX_TOKENS, "stream": False}
    req = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    t0 = time.time()
    rec = {"url": url, "prompt_chars": len(body["messages"][0]["content"]), "max_tokens": MAX_TOKENS}
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
            rec["status"] = r.status
            d = json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        rec["status"], d = e.code, {}
        rec["error"] = e.read().decode("utf-8", "replace")[:400]
    except (OSError, ValueError) as e:
        rec["status"], d = None, {}
        rec["error"] = f"{type(e).__name__}: {str(e)[:300]}"
    rec["seconds"] = round(time.time() - t0, 2)
    ch = ((d.get("choices") or [{}])[0]) if isinstance(d, dict) else {}
    msg = ch.get("message") or {}
    rec["finish_reason"] = ch.get("finish_reason")
    rec["content_chars"] = len(msg.get("content") or "")
    rec["reasoning_chars"] = len(msg.get("reasoning_content") or msg.get("reasoning") or "")
    rec["usage"] = d.get("usage") if isinstance(d, dict) else None
    ok = (rec["status"] == 200 and rec["finish_reason"] in ("stop", "length")
          and (rec["content_chars"] + rec["reasoning_chars"]) > 0)
    rec["ok"] = ok
    return ok, rec


def run(url, outdir):
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    ok, rec = request(url)
    (out / "sv.json").write_text(json.dumps(rec, indent=1) + "\n")
    print(("SV ANSWER OK: " if ok else "SV ANSWER FAILED: ") + f"status {rec.get('status')}, finish {rec.get('finish_reason')}, "
          f"{rec.get('content_chars')} + {rec.get('reasoning_chars')} chars, usage {rec.get('usage')}, {rec.get('seconds')} s"
          + (f", error {rec.get('error')}" if rec.get("error") else ""))
    return 0 if ok else 1


def selftest(scratch):
    root = Path(scratch)
    root.mkdir(parents=True, exist_ok=True)
    fails = []
    replies = {}

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(n).decode())
            code, payload = replies["now"]
            replies["seen"] = body
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(payload).encode())

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    url = f"http://127.0.0.1:{srv.server_address[1]}"
    good = {"choices": [{"message": {"content": "They describe experts.", "reasoning_content": "x"}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 1300, "completion_tokens": 40}}
    cases = [("a good answer", (200, good), True),
             ("reasoning only, cut at the cap", (200, {"choices": [{"message": {"content": "", "reasoning_content": "thinking"},
                                                                     "finish_reason": "length"}]}), True),
             ("an empty answer", (200, {"choices": [{"message": {"content": ""}, "finish_reason": "stop"}]}), False),
             ("no finish reason", (200, {"choices": [{"message": {"content": "x"}, "finish_reason": None}]}), False),
             ("a 500", (500, {"error": "boom"}), False)]
    for name, rep, want in cases:
        replies["now"] = rep
        ok, rec = request(url)
        print(f"{'ok  ' if ok == want else 'FAIL'} {name} -> {ok}")
        if ok != want:
            fails.append(name)
    sent = replies.get("seen") or {}
    c1 = sent.get("max_tokens") == MAX_TOKENS and sent.get("stream") is False and not any(
        k in sent for k in ("temperature", "top_p", "top_k", "min_p")) and len(sent["messages"][0]["content"]) > 4000
    print(f"{'ok  ' if c1 else 'FAIL'} the request: {MAX_TOKENS} tokens, not streamed, no sampling field (the config's), a prompt over 4,000 characters")
    if not c1:
        fails.append("request")
    srv.shutdown()
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    ok, rec = request(f"http://127.0.0.1:{port}")
    print(f"{'ok  ' if not ok and rec.get('status') is None else 'FAIL'} no server -> not ok ({rec.get('error', '')[:60]})")
    if ok or rec.get("status") is not None:
        fails.append("no server")
    rc = run(url.replace(str(srv.server_address[1]), str(port)), root / "out")
    c2 = rc == 1 and json.loads((root / "out" / "sv.json").read_text())["ok"] is False
    print(f"{'ok  ' if c2 else 'FAIL'} run() writes sv.json and exits 1 on a failed request")
    if not c2:
        fails.append("run")
    print(f"sv_client selftest: {len(cases) + 3} checks, {len(fails)} failure(s)")
    return 1 if fails else 0


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "selftest":
        return selftest(sys.argv[2])
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    return run(sys.argv[1], sys.argv[2])


if __name__ == "__main__":
    sys.exit(main())

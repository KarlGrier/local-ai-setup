#!/usr/bin/python3 -I
"""live_test.py HOST PORT [--expect-refused] - Karl 11-14: test the LAN gateway from this PC against the live daily.

The key is read from ~/.config/strata-lan/lan-gateway.key inside this process only (never printed). Requests are tiny
(max_tokens 200) with the standard sampling (T 1.0, top-p 0.95, top-k 20, min-p 0.05). Prints status lines only:
never a key, never request or answer text beyond a length and the first event types.
--expect-refused: the source address is not allowed - every request (with the right key too) must get 403.
"""
import http.client
import json
import os
import pwd
import sys
import time

HOST, PORT = sys.argv[1], int(sys.argv[2])
REFUSED = "--expect-refused" in sys.argv
KEY = open(os.path.join(pwd.getpwuid(os.getuid()).pw_dir, ".config/strata-lan/lan-gateway.key")).read().strip()
MODEL = "strata-qwen3.8-flash-next-iq3s"
bad = 0


def call(method, path, body=None, headers=None, stream=False):
    c = http.client.HTTPConnection(HOST, PORT, timeout=600)
    t0 = time.monotonic()
    c.request(method, path, body=json.dumps(body) if body is not None else None,
              headers=dict({"Content-Type": "application/json"}, **(headers or {})))
    r = c.getresponse()
    t_head = time.monotonic() - t0
    stamps, data = [], b""
    while True:
        b = r.read1(65536) if stream else r.read()
        if not b:
            break
        stamps.append(time.monotonic() - t0)
        data += b
        if not stream:
            break
    c.close()
    return r.status, data, t_head, stamps


def chk(name, cond, detail=""):
    global bad
    print(("PASS " if cond else "FAIL ") + name + (" (%s)" % detail if detail else ""))
    bad += 0 if cond else 1


chat = {"model": MODEL, "messages": [{"role": "user", "content": "Say OK."}], "max_tokens": 200,
        "temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.05}
anth = {"model": MODEL, "messages": [{"role": "user", "content": "Say OK."}], "max_tokens": 200,
        "temperature": 1.0, "top_p": 0.95, "top_k": 20}
AH = {"x-api-key": KEY, "anthropic-version": "2023-06-01"}
BH = {"Authorization": "Bearer " + KEY}

if REFUSED:
    for label, h in (("right key", BH), ("wrong key", {"Authorization": "Bearer slk_wrong-" + "x" * 40}), ("no key", {})):
        st, d, _, _ = call("POST", "/v1/chat/completions", chat, h)
        msg = json.loads(d).get("error", {}).get("message", "") if d else ""
        chk("wrong source, %s -> 403" % label, st == 403, "%d: %s" % (st, msg[:60]))
    st, d, _, _ = call("POST", "/v1/messages", anth, AH)
    chk("wrong source, Anthropic path -> 403", st == 403 and json.loads(d).get("type") == "error", str(st))
    sys.exit(1 if bad else 0)

st, d, _, _ = call("POST", "/v1/chat/completions", chat, {})
chk("no key -> 401", st == 401, str(st))
st, d, _, _ = call("POST", "/v1/chat/completions", chat, {"Authorization": "Bearer slk_wrong-" + "x" * 40})
chk("wrong key (Bearer) -> 401", st == 401, str(st))
st, d, _, _ = call("POST", "/v1/messages", anth, {"x-api-key": "slk_wrong-" + "x" * 40, "anthropic-version": "2023-06-01"})
chk("wrong key (x-api-key, Anthropic shape) -> 401", st == 401 and json.loads(d).get("type") == "error", str(st))
st, d, _, _ = call("GET", "/metrics", None, BH)
chk("GET /metrics with the key -> 404 (not exposed)", st == 404, str(st))
st, d, _, _ = call("GET", "/v1/models", None, BH)
ids = [m.get("id") for m in json.loads(d).get("data", [])] if st == 200 else []
chk("GET /v1/models -> the daily's id", st == 200 and MODEL in ids, ",".join(map(str, ids)))
st, d, th, _ = call("POST", "/v1/chat/completions", chat, BH)
j = json.loads(d) if st == 200 else {}
chk("OpenAI chat, not streamed -> 200 with a choice", st == 200 and bool(j.get("choices")),
    "%d, %.1f s, finish %s, %s tokens" % (st, th, (j.get("choices") or [{}])[0].get("finish_reason"),
                                          (j.get("usage") or {}).get("completion_tokens")))
st, d, th, stamps = call("POST", "/v1/chat/completions", dict(chat, stream=True), BH, stream=True)
ev = d.count(b"data: ")
chk("OpenAI chat, streamed -> 200, SSE events arrive spread out, ends with [DONE]",
    st == 200 and ev >= 3 and b"[DONE]" in d and len(stamps) >= 3,
    "%d events, first bytes at %.2f s, last at %.2f s, %d reads" % (ev, stamps[0] if stamps else -1,
                                                                   stamps[-1] if stamps else -1, len(stamps)))
st, d, th, _ = call("POST", "/v1/messages", anth, AH)
j = json.loads(d) if st == 200 else {}
chk("Anthropic messages, not streamed -> 200 with content", st == 200 and j.get("type") == "message",
    "%d, %.1f s, stop %s" % (st, th, j.get("stop_reason")))
st, d, th, stamps = call("POST", "/v1/messages", dict(anth, stream=True), AH, stream=True)
chk("Anthropic messages, streamed -> 200, message_start ... message_stop, spread out",
    st == 200 and b"message_start" in d and b"message_stop" in d and len(stamps) >= 3,
    "first bytes at %.2f s, last at %.2f s, %d reads" % (stamps[0] if stamps else -1, stamps[-1] if stamps else -1,
                                                         len(stamps)))
st, d, _, _ = call("POST", "/v1/chat/completions", dict(chat, model="deepseek-v4.1-flash"), BH)
msg = json.loads(d).get("error", {}).get("message", "") if d else ""
chk("the model guard still answers through the gateway (DeepSeek's id -> 400)", st == 400 and "DeepSeek" in msg,
    "%d: %s" % (st, msg[:60]))
print("live test: %d failure(s)" % bad)
sys.exit(1 if bad else 0)

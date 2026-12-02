#!/usr/bin/python3 -I
"""hi-probe.py - Karl 12-01: where do a plain "hi"'s prompt tokens come from? Prompt token counts (Strata /metrics
metadata only) for: (a) "hi" straight to Strata, (b) through Open WebUI with no session id (no built-in tools),
(c) with a session id, no saved chat. Non-streaming, nothing saved. Uses owui-admin.py (Karl's API key; never printed)."""
import importlib.machinery
import importlib.util
import json
import sys
import time
import urllib.request

sys.dont_write_bytecode = True
SRC = "/home/USER/ai-speed-testing/strata-compare/configs/usability/open-webui/owui-admin.py"
ld = importlib.machinery.SourceFileLoader("owui_admin", SRC)
oa = importlib.util.module_from_spec(importlib.util.spec_from_loader("owui_admin", ld))
ld.exec_module(oa)
MODEL = "strata-qwen3.8-flash-next-iq3s"
_direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def metrics():
    with _direct.open("http://127.0.0.1:8080/metrics", timeout=10) as r:
        return json.loads(r.read())


def new_requests(before, wait=8):
    time.sleep(wait)
    return [r.get("prompt_total") for r in sorted(metrics().get("requests", []), key=lambda r: r.get("time") or 0)
            if r["id"] not in before]


def run(name, fn):
    before = {r["id"] for r in metrics().get("requests", [])}
    st = fn()
    print("%-45s HTTP %s  prompt tokens per request: %s" % (name, st, new_requests(before)))


def direct():
    body = json.dumps({"model": MODEL, "messages": [{"role": "user", "content": "hi"}], "max_tokens": 64}).encode()
    rq = urllib.request.Request("http://127.0.0.1:8080/v1/chat/completions", data=body, method="POST")
    rq.add_header("Content-Type", "application/json")
    with _direct.open(rq, timeout=300) as r:
        r.read()
        return r.status


def owui(extra):
    def f():
        body = {"stream": False, "model": MODEL, "messages": [{"role": "user", "content": "hi"}], "params": {},
                "features": {"memory": False, "web_search": False}}
        body.update(extra)
        st, _ = oa.api("POST", "/api/chat/completions", body, timeout=300)
        return st
    return f


run("(a) straight to Strata", direct)
run("(b) Open WebUI, no session id", owui({}))
run("(c) Open WebUI, session id, no saved chat", owui({"session_id": "claude-probe"}))

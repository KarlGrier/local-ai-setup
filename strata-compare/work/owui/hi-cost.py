#!/usr/bin/python3 -I
"""hi-cost.py LABEL [MEMORY 0|1] - Karl 12-01: how many prompt tokens a plain "hi" costs in Open WebUI.

Sends "hi" the way the web app / Conduit does: a saved chat (so title + tag tasks run, as for a real chat), a session id
(so the built-in tools are offered), background tasks requested, the features flags. Then waits until Strata is idle
and has had no new request for QUIET_S, and reads the token counts of the new requests from Strata's /metrics (metadata
only: no text). The test chat ("[Claude test] hi") is Claude's own scratch and is deleted at the end.
Writes work/owui/hi-cost-LABEL.json. Uses owui-admin.py (Karl's API key; never printed).
"""
import importlib.machinery
import importlib.util
import json
import sys
import time
import urllib.request
import uuid

sys.dont_write_bytecode = True
SRC = "/home/USER/ai-speed-testing/strata-compare/configs/usability/open-webui/owui-admin.py"
OUT = "/home/USER/ai-speed-testing/strata-compare/work/owui/hi-cost-%s.json"
ld = importlib.machinery.SourceFileLoader("owui_admin", SRC)
oa = importlib.util.module_from_spec(importlib.util.spec_from_loader("owui_admin", ld))
ld.exec_module(oa)
MODEL = "strata-qwen3.8-flash-next-iq3s"
QUIET_S = 25
_direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def metrics():
    with _direct.open("http://127.0.0.1:8080/metrics", timeout=10) as r:
        return json.loads(r.read())


def stream_completion(body, timeout=900):
    data = json.dumps(body).encode()
    rq = urllib.request.Request(oa.BASE + "/api/chat/completions", data=data, method="POST")
    rq.add_header("Content-Type", "application/json")
    rq.add_header("Authorization", "Bearer " + oa.token())
    n_chunks, usage, text_len = 0, None, 0
    with oa._opener.open(rq, timeout=timeout) as r:
        for raw in r:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            payload = line[5:].strip()
            if payload == "[DONE]":
                break
            try:
                ev = json.loads(payload)
            except ValueError:
                continue
            n_chunks += 1
            if isinstance(ev, dict) and ev.get("usage"):
                usage = ev["usage"]
            for ch in (ev.get("choices") or []) if isinstance(ev, dict) else []:
                text_len += len((ch.get("delta") or {}).get("content") or "")
    return n_chunks, usage, text_len


def main(a):
    label = a[0]
    memory = len(a) > 1 and a[1] == "1"
    before = {r["id"] for r in metrics().get("requests", [])}
    now = int(time.time())
    U, A = str(uuid.uuid4()), str(uuid.uuid4())
    umsg = {"id": U, "parentId": None, "childrenIds": [A], "role": "user", "content": "hi", "timestamp": now, "models": [MODEL]}
    amsg = {"id": A, "parentId": U, "childrenIds": [], "role": "assistant", "content": "", "model": MODEL,
            "modelName": MODEL, "modelIdx": 0, "timestamp": now, "done": False}
    chat = {"id": "", "title": "[Claude test] hi", "models": [MODEL], "params": {},
            "history": {"messages": {U: umsg, A: amsg}, "currentId": A}, "messages": [umsg, amsg],
            "tags": [], "timestamp": now * 1000}
    st, j = oa.api("POST", "/api/v1/chats/new", {"chat": chat})
    if st != 200 or not isinstance(j, dict) or not j.get("id"):
        sys.exit("hi-cost: could not create the test chat (HTTP %s)" % st)
    cid = j["id"]
    try:
        body = {"stream": True, "model": MODEL, "messages": [{"role": "user", "content": "hi"}], "params": {},
                "features": {"image_generation": False, "code_interpreter": False, "web_search": False, "memory": memory},
                "session_id": "claude-hi-cost-" + uuid.uuid4().hex[:8], "chat_id": cid, "id": A, "parent_id": U,
                "user_message_id": U,
                "background_tasks": {"title_generation": True, "tags_generation": True, "follow_up_generation": True}}
        t0 = time.time()
        n_chunks, usage, text_len = stream_completion(body)
        # background tasks run after the reply: wait until Strata is idle with no new request for QUIET_S
        last_new, seen = time.time(), set()
        while time.time() - last_new < QUIET_S and time.time() - t0 < 900:
            m = metrics()
            ids = {r["id"] for r in m.get("requests", [])} - before
            if ids - seen or (m.get("live") or {}).get("state") != "idle":
                last_new = time.time()
                seen |= ids
            time.sleep(2)
        reqs = sorted((r for r in metrics().get("requests", []) if r["id"] not in before), key=lambda r: r.get("time") or 0)
    finally:
        st_del, _ = oa.api("DELETE", "/api/v1/chats/%s" % cid)
    rows = [{k: r.get(k) for k in ("time", "prompt_total", "prompt_tokens", "prompt_read", "reused", "output_tokens",
                                    "duration_s", "finish")} for r in reqs]
    res = {"label": label, "memory_feature": memory, "stream_chunks": n_chunks, "reply_chars": text_len,
           "usage_from_stream": usage, "requests": rows, "test_chat_deleted": st_del == 200,
           "prompt_total_main": rows[0]["prompt_total"] if rows else None,
           "prompt_total_all": sum((r["prompt_total"] or 0) for r in rows)}
    with open(OUT % label, "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
